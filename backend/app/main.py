"""FastAPI entry point. Run with:
    uvicorn app.main:app --port 8420
"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import db
from .api import admin, analyze, annotate, auth, authz, chat, media, models, player_identities, rally_analysis, settings
from .config import RUN_PROCESSING, STORAGE_BACKEND
from .jobs import gemini_runner, runner
from .learning import params as learned_params

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(name)s %(levelname)s %(message)s")

app = FastAPI(title="Pickleball Rally Detection")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

app.middleware("http")(authz.authenticate_request)


@app.on_event("startup")
def startup() -> None:
    db.init_db()
    _bootstrap_admin()
    learned_params.ensure_default_version()
    # Jobs that were queued/running when the previous process died can never
    # finish — mark them so the UI offers a clean retry instead of a stuck bar.
    with db.connect() as con:
        con.execute(
            "UPDATE jobs SET status='error', message='server restarted mid-job',"
            " updated_at=? WHERE status IN ('queued','running')", (db.now(),))
        con.execute(
            "UPDATE gemini_score_analyses SET status='error',error_code='server_restarted',updated_at=?"
            " WHERE status IN ('queued','running')", (db.now(),))
    runner.start()
    gemini_runner.start()
    # EC2-worker-only: discovers videos a RUN_PROCESSING=0 UI-only container
    # uploaded to S3 and starts processing them on THIS instance — see
    # cloud_ingest.py for why this is needed (the S3-upload Lambda trigger
    # only powers the instance on; nothing else ever told it which video).
    # Never runs on a UI-only container (RUN_PROCESSING=0) — that container
    # has no business discovering/starting CV work, only uploading/syncing.
    if RUN_PROCESSING and STORAGE_BACKEND == "s3":
        from . import cloud_ingest
        cloud_ingest.start()


app.include_router(media.router, prefix="/api")
app.include_router(player_identities.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(annotate.router, prefix="/api")
app.include_router(analyze.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(models.router, prefix="/api")
app.include_router(rally_analysis.router, prefix="/api")
app.include_router(settings.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"ok": True}


def _bootstrap_admin() -> None:
    from .config import BOOTSTRAP_ADMIN_EMAIL, BOOTSTRAP_ADMIN_NAME, BOOTSTRAP_ADMIN_PASSWORD
    if not (BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD):
        return
    import re
    from .security import hash_password
    email = BOOTSTRAP_ADMIN_EMAIL.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise RuntimeError("BOOTSTRAP_ADMIN_EMAIL must be a valid email")
    if len(BOOTSTRAP_ADMIN_PASSWORD) < 10:
        raise RuntimeError("BOOTSTRAP_ADMIN_PASSWORD must contain at least 10 characters")
    with db.connect() as con:
        existing = con.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if existing:
            return
        con.execute(
            "INSERT INTO users (id,name,email,password_hash,role,status,created_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (db.new_id(), BOOTSTRAP_ADMIN_NAME or "PickleIQ Admin", email,
             hash_password(BOOTSTRAP_ADMIN_PASSWORD), "ADMIN", "active", db.now()),
        )


# Serve the built frontend when it exists (production mode); during
# development the Vite dev server proxies /api here instead.
_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():
    # SPA entry points must survive direct navigation and browser refresh.
    from fastapi.responses import FileResponse

    @app.get('/admin', include_in_schema=False)
    @app.get('/admin/', include_in_schema=False)
    @app.get('/testing', include_in_schema=False)
    @app.get('/testing/', include_in_schema=False)
    def spa_entry():
        return FileResponse(_dist / 'index.html')

    app.mount("/", StaticFiles(directory=_dist, html=True), name="frontend")
