"""Authentication and authorization dependencies shared by FastAPI routes."""
from __future__ import annotations

from fastapi import HTTPException, Request

from .. import db
from ..security import decode_access_token, token_from_request


def current_user(request: Request) -> dict:
    cached = getattr(request.state, "user", None)
    if cached:
        return cached
    token = token_from_request(request)
    if not token:
        raise HTTPException(401, "Authentication required")
    claims = decode_access_token(token)
    with db.connect() as con:
        row = con.execute(
            "SELECT id, name, email, role, status, auth_version FROM users WHERE id=?", (claims.get("sub"),)
        ).fetchone()
    if (row is None or row["status"] != "active" or claims.get("role") != row["role"]
            or claims.get("ver", 0) != row["auth_version"]):
        raise HTTPException(401, "Invalid session")
    user = dict(row)
    request.state.user = user
    return user


def require_role(*roles: str):
    def dependency(request: Request) -> dict:
        user = current_user(request)
        if user["role"] not in roles:
            raise HTTPException(403, "Insufficient role")
        return user
    return dependency
