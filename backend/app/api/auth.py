"""Public registration/login and current-account endpoints."""
from __future__ import annotations

import re
import sqlite3
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from .. import db
from ..api.deps import current_user
from ..config import AUTH_COOKIE_SECURE, JWT_TTL_MINUTES
from ..security import COOKIE_NAME, create_access_token, hash_password, public_user, verify_password

router = APIRouter()
_EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class RegisterPayload(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=10, max_length=128)


class LoginPayload(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


def _email(value: str) -> str:
    normalized = value.strip().lower()
    if not _EMAIL.fullmatch(normalized):
        raise HTTPException(422, "Enter a valid email address")
    return normalized


def _session_response(user: dict, response: Response) -> dict:
    token = create_access_token(user)
    response.set_cookie(
        COOKIE_NAME, token, httponly=True, secure=AUTH_COOKIE_SECURE,
        samesite="lax", max_age=JWT_TTL_MINUTES * 60, path="/api",
    )
    return {"access_token": token, "token_type": "bearer", "user": public_user(user)}


@router.post("/auth/register", status_code=201)
def register(payload: RegisterPayload, response: Response):
    email = _email(payload.email)
    user = {"id": str(uuid.uuid4()), "name": payload.name.strip(), "email": email,
            "role": "LEARNER", "status": "active"}
    if not user["name"]:
        raise HTTPException(422, "Name is required")
    # Fail before creating an account that cannot establish a session.
    create_access_token(user)
    password_hash = hash_password(payload.password)
    try:
        with db.connect() as con:
            con.execute(
                "INSERT INTO users (id, name, email, password_hash, role, status, created_at)"
                " VALUES (?,?,?,?,?,?,?)",
                (user["id"], user["name"], email, password_hash, user["role"], "active", db.now()),
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "An account with this email already exists") from exc
    return _session_response(user, response)


@router.post("/auth/login")
def login(payload: LoginPayload, response: Response):
    email = _email(payload.email)
    with db.connect() as con:
        row = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if row is None or row["status"] != "active":
            raise HTTPException(401, "Invalid email or password")
        valid, upgraded_hash = verify_password(payload.password, row["password_hash"])
        if not valid:
            raise HTTPException(401, "Invalid email or password")
        if upgraded_hash:
            con.execute("UPDATE users SET password_hash=? WHERE id=?",
                        (upgraded_hash, row["id"]))
        user = dict(row)
    return _session_response(user, response)


@router.get("/auth/me")
def me(user: dict = Depends(current_user)):
    return public_user(user)


@router.post("/auth/logout")
def logout(response: Response, user: dict = Depends(current_user)):
    with db.connect() as con:
        con.execute("UPDATE users SET auth_version=auth_version+1 WHERE id=? AND auth_version=?",
                    (user["id"], user["auth_version"]))
    response.delete_cookie(COOKIE_NAME, path="/api", httponly=True,
                           secure=AUTH_COOKIE_SECURE, samesite="lax")
    return {"ok": True}
