from __future__ import annotations

import sqlite3
import asyncio

import pytest
from fastapi import HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from app import db, security
from app.api.auth import LoginPayload, RegisterPayload, login, register
from app.api.authz import _resource_video_id, authenticate_request


@pytest.fixture
def auth_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "auth.sqlite3")
    monkeypatch.setattr(security, "JWT_SECRET_KEY", "a" * 48)
    db.init_db()
    return db.DB_PATH


def test_register_and_login_create_learner_and_issue_bearer_cookie(auth_db):
    response = Response()
    created = register(RegisterPayload(name="Test Player", email="PLAYER@example.com",
                                       password="long-password-1"), response)

    assert created["user"]["role"] == "LEARNER"
    assert created["user"]["email"] == "player@example.com"
    assert created["token_type"] == "bearer"
    assert security.COOKIE_NAME in response.headers["set-cookie"]
    with db.connect() as con:
        row = con.execute("SELECT * FROM users WHERE email=?", ("player@example.com",)).fetchone()
    assert row["password_hash"] != "long-password-1"
    assert "password_hash" not in created["user"]

    logged_in = login(LoginPayload(email="player@example.com", password="long-password-1"), Response())
    assert logged_in["user"]["id"] == created["user"]["id"]


def test_duplicate_email_and_bad_credentials_are_rejected(auth_db):
    register(RegisterPayload(name="Test", email="same@example.com", password="long-password-1"), Response())
    with pytest.raises(HTTPException) as duplicate:
        register(RegisterPayload(name="Other", email="SAME@example.com", password="long-password-2"), Response())
    assert duplicate.value.status_code == 409

    with pytest.raises(HTTPException) as invalid_login:
        login(LoginPayload(email="same@example.com", password="wrong-password"), Response())
    assert invalid_login.value.status_code == 401


def test_legacy_bcrypt_password_is_upgraded_on_login(auth_db):
    old_hash = PasswordHash((BcryptHasher(),)).hash("legacy-password-1")
    with db.connect() as con:
        con.execute(
            "INSERT INTO users (id,name,email,password_hash,role,status,created_at)"
            " VALUES (?,?,?,?,?,?,?)",
            ("legacy-user", "Legacy", "legacy@example.com", old_hash,
             "LEARNER", "active", db.now()),
        )

    result = login(LoginPayload(email="legacy@example.com", password="legacy-password-1"), Response())
    with db.connect() as con:
        updated = con.execute("SELECT password_hash FROM users WHERE id='legacy-user'").fetchone()[0]
    assert result["user"]["id"] == "legacy-user"
    assert updated != old_hash
    assert updated.startswith("$argon2")


def test_expired_or_unsigned_session_is_rejected(auth_db):
    import jwt
    from fastapi import HTTPException

    expired = jwt.encode({"sub": "u1", "role": "LEARNER", "exp": 1},
                         security.JWT_SECRET_KEY, algorithm=security.JWT_ALGORITHM)
    with pytest.raises(HTTPException) as caught:
        security.decode_access_token(expired)
    assert caught.value.status_code == 401
    with pytest.raises(HTTPException):
        security.decode_access_token("not-a-token")
    wrong_signature = jwt.encode({"sub": "u1", "role": "LEARNER", "exp": 4_000_000_000},
                                 "b" * 48, algorithm=security.JWT_ALGORITHM)
    with pytest.raises(HTTPException) as signature_error:
        security.decode_access_token(wrong_signature)
    assert signature_error.value.status_code == 401


def test_child_resource_routes_resolve_back_to_video_owner(auth_db):
    with db.connect() as con:
        con.execute(
            "INSERT INTO videos (id,filename,path,uploaded_at,user_id) VALUES (?,?,?,?,?)",
            ("video-1", "match.mp4", "", db.now(), "user-a"),
        )
        con.execute(
            "INSERT INTO user_notes (id,video_id,text,source,scope,created_at)"
            " VALUES (?,?,?,?,?,?)",
            ("note-1", "video-1", "note", "typed", "global", db.now()),
        )
    assert _resource_video_id("/api/notes/note-1", {}, {}) == "video-1"
    assert _resource_video_id("/api/videos/video-1/stream", {}, {}) == "video-1"


def test_existing_video_rows_are_backfilled_to_legacy_owner_idempotently(tmp_path, monkeypatch):
    path = tmp_path / "old.sqlite3"
    monkeypatch.setattr(db, "DB_PATH", path)
    with sqlite3.connect(path) as con:
        con.execute("CREATE TABLE videos (id TEXT PRIMARY KEY, filename TEXT NOT NULL, path TEXT NOT NULL, uploaded_at REAL NOT NULL)")
        con.execute("INSERT INTO videos VALUES ('old-video','old.mp4','old.mp4',1)")

    db.init_db()
    db.init_db()
    with db.connect() as con:
        row = con.execute("SELECT id,user_id FROM videos WHERE id='old-video'").fetchone()
    assert row["user_id"] == "legacy"
    assert list(tmp_path.glob("old.pre-auth-*.sqlite3"))


def test_api_middleware_hides_another_users_video(auth_db):
    for user_id, email in (("user-a", "a@example.com"), ("user-b", "b@example.com")):
        with db.connect() as con:
            con.execute(
                "INSERT INTO users (id,name,email,password_hash,role,status,created_at)"
                " VALUES (?,?,?,?,?,?,?)",
                (user_id, user_id, email, "hash", "LEARNER", "active", db.now()),
            )
            con.execute(
                "INSERT INTO videos (id,filename,path,uploaded_at,user_id) VALUES (?,?,?,?,?)",
                (f"video-{user_id}", "match.mp4", "", db.now(), user_id),
            )

    token = security.create_access_token({"id": "user-a", "role": "LEARNER"})

    def make_request(video_id):
        return Request({
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": "GET", "scheme": "http", "path": f"/api/videos/{video_id}",
            "raw_path": f"/api/videos/{video_id}".encode(), "query_string": b"",
            "headers": [(b"authorization", f"Bearer {token}".encode())],
            "server": ("test", 80), "client": ("test", 1234), "root_path": "",
        })

    async def next_ok(_request):
        return JSONResponse({"ok": True})

    async def request_api(method, path, headers):
        return Request({
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": method, "scheme": "http", "path": path,
            "raw_path": path.encode(), "query_string": b"", "headers": headers,
            "server": ("test", 80), "client": ("test", 1234), "root_path": "",
        })

    own = asyncio.run(authenticate_request(make_request("video-user-a"), next_ok))
    other = asyncio.run(authenticate_request(make_request("video-user-b"), next_ok))
    admin_only = asyncio.run(authenticate_request(
        asyncio.run(request_api("GET", "/api/models", [
            (b"authorization", f"Bearer {token}".encode()),
        ])), next_ok,
    ))
    cookie_write = asyncio.run(authenticate_request(
        asyncio.run(request_api("POST", "/api/videos/video-user-a", [
            (b"cookie", f"{security.COOKIE_NAME}={token}".encode()),
        ])), next_ok,
    ))
    assert own.status_code == 200
    assert other.status_code == 404
    assert admin_only.status_code == 403
    assert cookie_write.status_code == 401


def test_logout_revokes_token_and_allows_new_login(auth_db):
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    credentials = dict(email="logout@example.com", password="long-password-1")
    created = register(RegisterPayload(name="Player", **credentials), Response())
    headers = {"Authorization": "Bearer " + created["access_token"]}
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    new = login(LoginPayload(**credentials), Response())
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + new["access_token"]}).status_code == 200


def test_mark_owner_and_unavailable_gemini_video(auth_db, monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.api import rally_analysis as api

    client = TestClient(app)
    for key in ("GEMINI_VIDEO_ENABLED", "GEMINI_API_KEY", "RUN_PROCESSING"):
        monkeypatch.setattr(api, key, True)
    monkeypatch.setattr(api.gemini_video, "require_sdk", lambda: None)
    with db.connect() as con:
        con.execute("INSERT INTO videos(id,filename,path,uploaded_at,user_id) VALUES('v','v.mp4','',0,'owner')")
        con.execute("INSERT INTO coaching_marks(id,video_id,player_id,focus,start_frame,end_frame,verdict,source,created_at)"
                    " VALUES('m','v',1,'form',0,10,'good','freeform',0)")
    for uid, role, status in [('other', 'COACH', 404), ('owner', 'LEARNER', 200)]:
        with db.connect() as con:
            con.execute("INSERT INTO users(id,name,email,password_hash,role,status,created_at)"
                        " VALUES(?,?,?,'hash',?,'active',0)", (uid, uid, uid+'@example.com', role))
        token = security.create_access_token(dict(id=uid, role=role))
        client.headers["Authorization"] = f"Bearer {token}"
        assert client.delete("/api/rally-analysis/coaching-marks/m").status_code == status
    with pytest.raises(HTTPException) as exc:
        api.start_gemini_score_analysis("v", Request({"type": "http"}), api.GeminiScoreAnalysisIn())
    assert exc.value.status_code == 409
    with db.connect() as con:
        assert con.execute("SELECT count(*) FROM coaching_marks").fetchone()[0] == 0
        assert con.execute("SELECT count(*) FROM gemini_video_usage").fetchone()[0] == 0
        assert con.execute("SELECT count(*) FROM gemini_score_analyses").fetchone()[0] == 0


def test_apply_params_requires_admin(monkeypatch):
    from app.api import chat

    monkeypatch.setattr(chat, "_tool_apply_params", lambda updates, reason: "applied")
    args = ("v", "apply_params", {"updates": {}, "is_admin": True})
    assert chat._dispatch(*args) == "Administrator role required"
    assert chat._dispatch(*args, is_admin=True) == "applied"


def test_upload_probe_runs_outside_event_loop(tmp_path, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api import media

    app = FastAPI()
    app.include_router(media.router)

    @app.middleware("http")
    async def owner(request, call_next):
        request.state.user = {"id": "owner"}
        return await call_next(request)

    def probe(stream, dest, filename):
        with pytest.raises(RuntimeError, match="no running event loop"):
            asyncio.get_running_loop()
        raise ValueError("invalid test clip")

    monkeypatch.setattr(media, "VIDEO_DIR", tmp_path)
    monkeypatch.setattr(media, "STORAGE_BACKEND", "local")
    monkeypatch.setattr(media, "_write_upload_and_probe", probe)
    response = TestClient(app).post("/videos", files={"file": ("clip.mp4", b"test")})
    assert response.status_code == 400
    assert response.json()["detail"] == "invalid test clip"
