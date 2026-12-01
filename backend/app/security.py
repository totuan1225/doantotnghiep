"""Password hashing and stateless JWT helpers for application accounts."""
from __future__ import annotations

import time
from typing import Any

import jwt
from fastapi import HTTPException, Request
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from .config import JWT_SECRET_KEY, JWT_TTL_MINUTES

PASSWORD_HASH = PasswordHash.recommended()
LEGACY_BCRYPT = PasswordHash((BcryptHasher(),))
JWT_ALGORITHM = "HS256"
COOKIE_NAME = "pickleiq_session"


def hash_password(password: str) -> str:
    return PASSWORD_HASH.hash(password)


def verify_password(password: str, encoded: str) -> tuple[bool, str | None]:
    """Verify current hashes and upgrade a valid legacy BCrypt hash."""
    try:
        valid, replacement = PASSWORD_HASH.verify_and_update(password, encoded)
        if valid:
            return True, replacement
    except Exception:
        pass
    try:
        valid, _ = LEGACY_BCRYPT.verify_and_update(password, encoded)
    except Exception:
        return False, None
    return (True, hash_password(password)) if valid else (False, None)


def create_access_token(user: dict[str, Any]) -> str:
    if not JWT_SECRET_KEY or len(JWT_SECRET_KEY) < 32:
        raise HTTPException(status_code=503, detail="JWT secret is not configured")
    now = int(time.time())
    return jwt.encode(
        {"sub": user["id"], "role": user["role"], "iat": now,
         "exp": now + JWT_TTL_MINUTES * 60, "ver": user.get("auth_version", 0)},
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    if not JWT_SECRET_KEY or len(JWT_SECRET_KEY) < 32:
        raise HTTPException(status_code=503, detail="JWT secret is not configured")
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="Session expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid session") from exc


def token_from_request(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return request.cookies.get(COOKIE_NAME)


def public_user(row: dict[str, Any]) -> dict[str, Any]:
    return {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}
