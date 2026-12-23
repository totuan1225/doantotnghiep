"""Request-wide JWT, role, and resource-owner checks for the existing API."""
from __future__ import annotations

import json
import re
import sqlite3

from fastapi import Request
from fastapi.responses import JSONResponse

from .. import db
from ..security import decode_access_token, token_from_request

_VIDEO_PATH = re.compile(r"^/api/(?:videos|rally-analysis)/([^/]+)")
_CHILD_RESOURCES = (
    ("jobs", "jobs", "video_id"),
    ("reports", "reports", "video_id"),
    ("window_grades", "window_grades", "video_id"),
    ("notes", "user_notes", "video_id"),
    ("ball_corrections", "ball_corrections", "video_id"),
    ("coaching-marks", "coaching_marks", "video_id"),
    ("calibration", "calibrations", "video_id"),
)


def _error(status_code: int, detail: str):
    return JSONResponse({"detail": detail}, status_code=status_code)


def _resource_video_id(path: str, query: dict[str, str], body: dict) -> str | None:
    match = _VIDEO_PATH.match(path)
    if match and match.group(1) != "health" and match.group(1) != "coaching-marks":
        return match.group(1)
    if path == "/api/chat":
        return body.get("video_id")
    if path == "/api/calibration/reference_points":
        return None
    if path == "/api/calibration":
        return query.get("video_id") or body.get("video_id")
    parts = path.strip("/").split("/")
    if len(parts) == 4 and parts[1:3] == ["rally-analysis", "coaching-marks"]:
        parts.pop(1)
    if len(parts) >= 3 and parts[0] == "api":
        resource, resource_id = parts[1], parts[2]
        for route_name, table, _ in _CHILD_RESOURCES:
            if resource == route_name and resource_id and resource_id not in ("cancel", "project"):
                try:
                    with db.connect() as con:
                        row = con.execute(f"SELECT video_id FROM {table} WHERE id=?", (resource_id,)).fetchone()
                    return row["video_id"] if row else "__missing__"
                except sqlite3.OperationalError:
                    return "__missing__"
    return None


def _video_owner(video_id: str) -> str | None:
    if video_id == "__missing__":
        return None
    with db.connect() as con:
        row = con.execute("SELECT user_id FROM videos WHERE id=?", (video_id,)).fetchone()
    return row["user_id"] if row else None


async def authenticate_request(request: Request, call_next):
    path = request.url.path
    if (request.method == "OPTIONS" or path in ("/api/health", "/api/rally-analysis/health")
            or path.startswith("/api/auth/")):
        return await call_next(request)
    if not path.startswith("/api/"):
        return await call_next(request)

    authorization = request.headers.get("authorization", "")
    token = token_from_request(request)
    if not token:
        return _error(401, "Authentication required")
    if not authorization.lower().startswith("bearer ") and request.method not in ("GET", "HEAD"):
        return _error(401, "Bearer token required for write requests")
    try:
        claims = decode_access_token(token)
    except Exception as exc:
        status_code = getattr(exc, "status_code", 401)
        detail = getattr(exc, "detail", "Invalid session")
        return _error(status_code, detail)

    with db.connect() as con:
        row = con.execute("SELECT id, name, email, role, status, auth_version FROM users WHERE id=?",
                          (claims.get("sub"),)).fetchone()
    if (row is None or row["status"] != "active" or row["role"] != claims.get("role")
            or claims.get("ver", 0) != row["auth_version"]):
        return _error(401, "Invalid session")
    user = dict(row)
    request.state.user = user

    body: dict = {}
    if path == "/api/chat" or path in ("/api/calibration",):
        try:
            raw = await request.body()
            body = json.loads(raw) if raw else {}
            request._body = raw
        except (ValueError, TypeError):
            body = {}

    video_id = _resource_video_id(path, dict(request.query_params), body)
    if video_id:
        owner = _video_owner(video_id)
        if owner is None:
            return _error(404, "Resource not found")
        if owner == "legacy":
            if user["role"] != "ADMIN":
                return _error(404, "Resource not found")
        elif owner != user["id"] and user["role"] != "ADMIN":
            return _error(404, "Resource not found")
        return await call_next(request)

    # Safe account-facing routes. All other unscoped operations affect shared
    # model/configuration state and are restricted to administrators.
    if path in ("/api/videos", "/api/profile", "/api/calibration/reference_points"):
        return await call_next(request)
    if user["role"] != "ADMIN":
        return _error(403, "Administrator role required")
    return await call_next(request)
