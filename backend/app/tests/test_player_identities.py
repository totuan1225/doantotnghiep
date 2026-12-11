"""Pre-analysis P1–P4 confirmation (X.23) against a disposable database.

Covers the API contract only — validation, ownership, immutability, the job
guards and the resume-relevant shapes. No CV/GPU work runs here: the frame
endpoint is exercised with a tiny synthetic video written to a temp dir.
"""
from __future__ import annotations

import cv2
import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import db, player_identities, security
from app.api import auth, authz, media, player_identities as identity_api, rally_analysis

VIDEO = "video-1"
OTHER = "video-2"


def _write_clip(path, frames=12, w=160, h=90):
    """A real decodable clip — the frame endpoint opens it with cv2."""
    for fourcc, suffix in (("mp4v", ".mp4"), ("MJPG", ".avi")):
        candidate = path.with_suffix(suffix)
        writer = cv2.VideoWriter(str(candidate), cv2.VideoWriter_fourcc(*fourcc), 30.0, (w, h))
        if writer.isOpened():
            try:
                for i in range(frames):
                    frame = np.full((h, w, 3), i * 12 % 255, dtype=np.uint8)
                    writer.write(frame)
            finally:
                writer.release()
            return candidate
        writer.release()
    pytest.skip("no usable OpenCV video codec in this environment")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "identity.sqlite3")
    monkeypatch.setattr(security, "JWT_SECRET_KEY", "a" * 48)
    db.init_db()
    clip = _write_clip(tmp_path / "clip")
    with db.connect() as con:
        for uid in ("learner", "other"):
            con.execute(
                "INSERT INTO users(id,name,email,password_hash,role,status,created_at)"
                " VALUES(?,?,?,?,?,?,?)",
                (uid, uid, f"{uid}@example.com", security.hash_password("long-password-1"),
                 "LEARNER", "active", db.now()))
        con.execute(
            "INSERT INTO videos(id,filename,path,fps,frame_count,uploaded_at,user_id)"
            " VALUES(?,?,?,?,?,?,?)",
            (VIDEO, "clip.mp4", str(clip), 30.0, 12, db.now(), "learner"))
        con.execute(
            "INSERT INTO videos(id,filename,path,fps,frame_count,uploaded_at,user_id)"
            " VALUES(?,?,?,?,?,?,?)",
            (OTHER, "clip.mp4", str(clip), 30.0, 12, db.now(), "other"))
    app = FastAPI()
    app.middleware("http")(authz.authenticate_request)
    app.include_router(identity_api.router, prefix="/api")
    app.include_router(rally_analysis.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    # media's /videos/{id} is where Studio resume reads player_identity from.
    app.include_router(media.router, prefix="/api")
    with TestClient(app) as instance:
        yield instance


def headers(uid="learner"):
    return {"Authorization": "Bearer " + security.create_access_token(
        {"id": uid, "role": "LEARNER", "auth_version": 0})}


def box(x, w=0.08):
    return [x, 0.20, x + w, 0.85]


def payload(match_type="doubles", frame=3):
    count = 2 if match_type == "singles" else 4
    return {
        "reference_frame": frame,
        "match_type": match_type,
        "players": [{"player_id": i + 1, "box": box(0.05 + i * 0.22)} for i in range(count)],
    }


def test_unconfirmed_clip_reports_unconfirmed_and_owner_only(client):
    assert client.get(f"/api/videos/{VIDEO}/player-identities").status_code == 401
    response = client.get(f"/api/videos/{VIDEO}/player-identities", headers=headers())
    assert response.status_code == 200
    assert response.json() == {"status": "unconfirmed", "players": []}
    # A different owner sees the same clip as not found, never as someone else's anchor.
    assert client.get(f"/api/videos/{VIDEO}/player-identities", headers=headers("other")).status_code == 404


def test_confirm_requires_matching_count_and_distinct_boxes(client):
    bad_count = payload()
    bad_count["players"].pop()
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=bad_count).status_code == 422

    duplicate = payload()
    duplicate["players"][1]["box"] = list(duplicate["players"][0]["box"])
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=duplicate).status_code == 422

    tiny = payload()
    tiny["players"][0]["box"] = [0.1, 0.1, 0.105, 0.105]
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=tiny).status_code == 422

    auto = payload()
    auto["match_type"] = "auto"
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=auto).status_code == 422


def test_confirm_rejects_frame_outside_clip(client):
    body = payload(frame=99)
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=body).status_code == 422


def test_confirm_is_idempotent_then_immutable(client):
    body = payload("singles")
    first = client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=body)
    assert first.status_code == 200
    assert first.json()["status"] == "confirmed"
    assert first.json()["players"][0]["player_id"] == 1

    repeat = client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=body)
    assert repeat.status_code == 200, "the same payload must be idempotent"

    changed = payload("singles")
    changed["players"][0]["box"] = box(0.6)
    changed["players"][1]["box"] = box(0.75)
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=changed).status_code == 409

    # The confirmation also pins match_type, so a later PATCH cannot silently
    # re-interpret how many players the anchor describes.
    assert client.get(f"/api/videos/{VIDEO}/player-identities", headers=headers()).json()["status"] == "confirmed"


def test_confirm_refuses_while_a_job_is_running(client):
    with db.connect() as con:
        con.execute(
            "INSERT INTO jobs(id,video_id,kind,status,created_at,updated_at)"
            " VALUES('job','" + VIDEO + "','pass1','running',1,1)")
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=payload()).status_code == 409


def test_confirm_refuses_after_results_exist(client):
    with db.connect() as con:
        con.execute(
            "INSERT INTO coaching_reports(video_id,tips_json,created_at) VALUES(?,?,?)",
            (VIDEO, db.dumps([]), db.now()))
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=payload()).status_code == 409


def test_reference_frame_serves_a_jpeg_for_the_owner_only(client):
    ok = client.get(f"/api/videos/{VIDEO}/player-identities/frame?frame=2", headers=headers())
    assert ok.status_code == 200
    assert ok.headers["content-type"] == "image/jpeg"
    assert ok.content[:2] == b"\xff\xd8"
    assert "no-store" in ok.headers["cache-control"]

    assert client.get(f"/api/videos/{VIDEO}/player-identities/frame?frame=2", headers=headers("other")).status_code == 404
    assert client.get(f"/api/videos/{VIDEO}/player-identities/frame?frame=999", headers=headers()).status_code == 422
    # Legacy <img> auth: the JWT cookie set at login also authorises the image.
    login = client.post("/api/auth/login", json={"email": "learner@example.com", "password": "long-password-1"})
    assert login.status_code == 200
    client.cookies.set("pickleiq_session", login.json()["access_token"])
    assert client.get(f"/api/videos/{VIDEO}/player-identities/frame?frame=1").status_code == 200
    client.cookies.clear()


def test_require_confirmation_blocks_pending_but_not_legacy_clips(client):
    with db.connect() as con:
        con.execute(
            "INSERT INTO player_identity_confirmations(video_id,status,updated_at)"
            " VALUES(?,'pending',?)", (VIDEO, db.now()))
    with pytest.raises(Exception) as pending:
        player_identities.require_confirmation(VIDEO)
    assert getattr(pending.value, "status_code", None) == 409

    # A clip with no row predates the confirmation flow; it must keep working.
    player_identities.require_confirmation(OTHER)


def test_pass2_entry_points_are_guarded_before_side_effects(client):
    with db.connect() as con:
        con.execute(
            "INSERT INTO player_identity_confirmations(video_id,status,updated_at)"
            " VALUES(?,'pending',?)", (VIDEO, db.now()))
        con.execute(
            "INSERT INTO rally_labels(id,video_id,source,start_frame,end_frame,meta)"
            " VALUES('r1',?,'pass1',0,5,'{}')", (VIDEO,))

    # process-single-rally must refuse BEFORE it rewrites Pass 1 labels.
    response = client.post(f"/api/rally-analysis/{VIDEO}/process-single-rally", headers=headers())
    assert response.status_code == 409
    with db.connect() as con:
        rows = con.execute(
            "SELECT start_frame,end_frame FROM rally_labels WHERE video_id=? AND source='pass1'",
            (VIDEO,)).fetchall()
    assert [(r["start_frame"], r["end_frame"]) for r in rows] == [(0, 5)], "labels were rewritten before the guard"

    # process-selections must refuse before it backfills a user_drawn label.
    # (Two user-drawn spans far enough apart that the merge can't collapse them.)
    drawn = [{"source": "user_drawn", "start_frame": 1, "end_frame": 4},
             {"source": "user_drawn", "start_frame": 5000, "end_frame": 5004}]
    assert client.post(f"/api/rally-analysis/{VIDEO}/selections", headers=headers(), json=drawn).status_code == 200
    assert client.post(f"/api/rally-analysis/{VIDEO}/process-selections", headers=headers()).status_code == 409
    with db.connect() as con:
        count = con.execute(
            "SELECT COUNT(*) FROM rally_labels WHERE video_id=? AND source='pass1'", (VIDEO,)).fetchone()[0]
    assert count == 1, "a refused process-selections must not have backfilled a label"


def test_video_detail_exposes_the_confirmation_state(client):
    body = payload("singles")
    assert client.put(f"/api/videos/{VIDEO}/player-identities", headers=headers(), json=body).status_code == 200
    # The /videos/{id} payload is what Studio resume reads; it must carry the
    # same shape as the dedicated endpoint.
    detail = client.get(f"/api/videos/{VIDEO}", headers=headers()).json()
    assert detail["player_identity"]["status"] == "confirmed"
    assert detail["player_identity"]["reference_frame"] == 3
    assert [p["player_id"] for p in detail["player_identity"]["players"]] == [1, 2]
    # ...and the confirmation pins match_type so Pass 2 caps identities right.
    assert detail["match_type"] == "singles"
    # Re-PATCHing the same value stays allowed (idempotent UI saves)...
    same = client.patch(f"/api/videos/{VIDEO}", headers=headers(), json={"match_type": "singles"})
    assert same.status_code == 200
    # ...but switching formats would desync the anchor from the cap.
    changed = client.patch(f"/api/videos/{VIDEO}", headers=headers(), json={"match_type": "doubles"})
    assert changed.status_code == 409


@pytest.mark.parametrize('match_type',['auto','singles','doubles'])
def test_confirmation_upload_accepts_auto_and_never_starts_jobs(client,tmp_path,monkeypatch,match_type):
    monkeypatch.setattr(media,'VIDEO_DIR',tmp_path/'uploads')
    monkeypatch.setattr(media,'STORAGE_BACKEND','local')
    monkeypatch.setattr(media,'RUN_PROCESSING',True)
    def forbidden(*args,**kwargs):raise AssertionError('Pass 1 before identity confirmation')
    monkeypatch.setattr(media.pipeline,'start_processing',forbidden)
    path=_write_clip(tmp_path/'new-clip')
    response=client.post('/api/videos',headers=headers(),data={'match_type':match_type,'confirm_players':'true'},
                         files={'file':(path.name,path.read_bytes(),'video/mp4')})
    assert response.status_code==200,response.text
    uploaded=response.json()
    assert uploaded['match_type']==match_type
    assert uploaded['awaiting_player_confirmation'] and uploaded['job_id'] is None
    vid=uploaded['id']
    assert client.get(f'/api/videos/{vid}/player-identities',headers=headers()).json()['status']=='pending'
    with db.connect() as con:assert not con.execute('SELECT 1 FROM jobs WHERE video_id=?',(vid,)).fetchone()
    # Auto is resolved to a concrete roster only when the owner confirms it.
    saved=client.put(f'/api/videos/{vid}/player-identities',headers=headers(),json=payload('doubles' if match_type=='auto' else match_type))
    assert saved.status_code==200,saved.text


def test_format_suggestion_is_read_only_owned_and_explicit_formats_skip_cv(client,monkeypatch):
    from app.cv import match_type_preview
    calls=[]
    monkeypatch.setattr(match_type_preview,'suggest',lambda video:calls.append(video['id']) or {'status':'detected','match_type':'doubles','sampled_frames':12})
    with db.connect() as con:con.execute("UPDATE videos SET match_type='auto' WHERE id=?",(VIDEO,))
    result=client.get(f'/api/videos/{VIDEO}/match-type-suggestion',headers=headers())
    assert result.status_code==200 and result.json()['match_type']=='doubles'
    assert calls==[VIDEO]
    assert client.get(f'/api/videos/{VIDEO}/match-type-suggestion',headers=headers('other')).status_code==404
    with db.connect() as con:
        assert con.execute('SELECT match_type FROM videos WHERE id=?',(VIDEO,)).fetchone()[0]=='auto'
        assert not con.execute('SELECT 1 FROM jobs WHERE video_id=?',(VIDEO,)).fetchone()
    client.put(f'/api/videos/{VIDEO}/player-identities',headers=headers(),json=payload('singles'))
    result=client.get(f'/api/videos/{VIDEO}/match-type-suggestion',headers=headers()).json()
    assert result['match_type']=='singles' and result['status']=='selected'
    assert calls==[VIDEO]


def test_pass1_never_changes_format_after_identity_confirmation(client):
    from app.cv.pass1 import _auto_detect_match_type
    assert client.put(f'/api/videos/{VIDEO}/player-identities',headers=headers(),json=payload('singles')).status_code==200
    assert _auto_detect_match_type(VIDEO,[(2,2,4)]*10)=='singles'
    with db.connect() as con:
        assert con.execute('SELECT match_type FROM videos WHERE id=?',(VIDEO,)).fetchone()[0]=='singles'


def test_pass1_still_detects_legacy_auto_and_corrects_unconfirmed_format(client):
    from app.cv.pass1 import _auto_detect_match_type
    with db.connect() as con:con.execute("UPDATE videos SET match_type='auto' WHERE id=?",(VIDEO,))
    assert _auto_detect_match_type(VIDEO,[(1,1,2)]*10)=='singles'
    assert _auto_detect_match_type(VIDEO,[(2,2,4)]*10)=='doubles'


def test_auto_suggestion_busy_and_missing_calibration_allow_manual_fallback(client,monkeypatch):
    from app import pipeline
    with db.connect() as con:
        con.execute("UPDATE videos SET match_type='auto' WHERE id=?",(VIDEO,))
        con.execute("INSERT INTO jobs(id,video_id,kind,status,created_at,updated_at) VALUES('busy',?,'pass1','running',1,1)",(OTHER,))
    busy=client.get(f'/api/videos/{VIDEO}/match-type-suggestion',headers=headers()).json()
    assert busy['match_type'] is None and busy['reason']=='busy'
    with db.connect() as con:con.execute("DELETE FROM jobs WHERE id='busy'")
    monkeypatch.setattr(pipeline,'effective_calibration',lambda _: (None,None,None))
    result=client.get(f'/api/videos/{VIDEO}/match-type-suggestion',headers=headers()).json()
    assert result['match_type'] is None and result['reason']=='calibration_required'
