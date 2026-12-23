"""Tests for shot_review workflow, API endpoints, and BUG-0100 removals."""
from __future__ import annotations

from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ... import db
from ...api import rally_analysis as api_rally
from .. import shot_review


def _sample_summary(gap_reviewed: bool = True, extra_frame: int | None = None) -> dict:
    events = [
        {"frame": 100, "player_id": 1, "source": "trajectory_pose_v2", "evidence_score": 0.9},
        {"frame": 140, "player_id": 2, "source": "trajectory_pose_v2", "evidence_score": 0.6},
    ]
    if extra_frame is not None:
        events.append({"frame": extra_frame, "player_id": 3, "source": "trajectory_pose_v2", "evidence_score": 0.7})
    return {
        "total_rallies": 2,
        "total_shots": len(events),
        "avg_shots_per_rally": 1.0,
        "longest_rally_shots": 2,
        "rally_metrics": [
            {"rally_id": "1", "start_frame": 90, "end_frame": 200, "detected_shots": len(events), "stroke_events": events},
            {"rally_id": "2", "start_frame": 300, "end_frame": 400, "detected_shots": 0, "stroke_events": []},
        ],
        "rally_coverage": {
            "candidates": [
                {
                    "review_id": "gap-1",
                    "start_frame": 210,
                    "end_frame": 280,
                    "first_crossing_frame": 220,
                    "last_crossing_frame": 260,
                    "pass2_status": "processed",
                    "contact_candidates": [],
                    "manual_review": {"classification": "non_play", "confirmed_shots": 0} if gap_reviewed else None,
                }
            ]
        },
        "metric_quality": {"shots": {"status": "estimated", "source": "trajectory_pose_v2"}},
    }


def _setup_app(tmp_path, monkeypatch, summary_box: dict) -> TestClient:
    test_db = tmp_path / "shot_review_test.db"
    monkeypatch.setattr(db, "DB_PATH", test_db)
    db.init_db()
    with db.connect() as con:
        con.execute(
            "INSERT INTO videos(id, filename, path, fps, frame_count, uploaded_at)"
            " VALUES('vid-1', 'clip.mp4', '/tmp/clip.mp4', 30.0, 500, 1700000000.0)"
        )

    monkeypatch.setattr(
        api_rally.match_summary,
        "get_match_summary",
        lambda video_id, rally_source=None: summary_box["current"],
    )

    app = FastAPI()

    @app.middleware("http")
    async def attach_user(request, call_next):
        request.state.user = SimpleNamespace(id="user-1")
        request.state._user_dict = {"id": "user-1"}
        # Endpoint uses request.state.user["id"]
        request.state.user = {"id": "user-1"}
        return await call_next(request)

    app.include_router(api_rally.router, prefix="/api")
    return TestClient(app)


def test_shot_review_lifecycle_confirm_reject_add_remove_and_verify(tmp_path, monkeypatch):
    summary_box = {"current": _sample_summary(gap_reviewed=True)}
    client = _setup_app(tmp_path, monkeypatch, summary_box)

    res = client.get("/api/rally-analysis/vid-1/shot-review")
    assert res.status_code == 200
    body = res.json()
    snap = body["snapshot"]
    assert body["state"]["status"] == "review_required"
    assert body["state"]["candidate_count"] == 2
    ev1, ev2 = body["events"][0]["event_id"], body["events"][1]["event_id"]

    # Cannot complete timeline before all candidates are reviewed.
    incomplete = client.put("/api/rally-analysis/vid-1/shot-review", json={
        "snapshot": snap,
        "events": [{"event_id": ev1, "verdict": "confirmed"}],
        "timeline_complete": True,
    })
    assert incomplete.status_code == 409

    # Confirm 1, reject 1, add 2 manual shots (one in rally 2, one wrong frame to remove next).
    saved = client.put("/api/rally-analysis/vid-1/shot-review", json={
        "snapshot": snap,
        "events": [
            {"event_id": ev1, "verdict": "confirmed"},
            {"event_id": ev2, "verdict": "rejected"},
        ],
        "additions": [
            {"frame": 320, "rally_id": "2", "note": "missed shot"},
            {"frame": 350, "rally_id": "2", "note": "accidental add"},
        ],
        "timeline_complete": False,
    })
    assert saved.status_code == 200
    saved_body = saved.json()
    manual_events = [e for e in saved_body["events"] if e["scope"] == "manual_added"]
    assert len(manual_events) == 2

    # Cannot remove a detector candidate via removals.
    bad_remove = client.put("/api/rally-analysis/vid-1/shot-review", json={
        "snapshot": snap,
        "removals": [ev1],
    })
    assert bad_remove.status_code == 422

    # Remove the accidental manual addition and complete timeline.
    wrong_id = next(e["event_id"] for e in manual_events if e["frame"] == 350)
    verified = client.put("/api/rally-analysis/vid-1/shot-review", json={
        "snapshot": snap,
        "removals": [wrong_id],
        "timeline_complete": True,
    })
    assert verified.status_code == 200
    vbody = verified.json()
    assert vbody["state"]["status"] == "verified"
    assert vbody["state"]["exact_total_shots"] == 2
    assert [e["frame"] for e in vbody["events"] if e["scope"] == "manual_added"] == [320]

    # Summary reflects verified counts (1 confirmed in rally 1 + 1 added in rally 2 = 2).
    summary = shot_review.attach_to_summary("vid-1", _sample_summary(gap_reviewed=True))
    assert summary["total_shots"] == 2
    assert summary["avg_shots_per_rally"] == 1.0
    assert summary["longest_rally_shots"] == 1
    assert summary["metric_quality"]["shots"]["status"] == "verified"
    assert [r["detected_shots"] for r in summary["rally_metrics"]] == [1, 1]


def test_shot_review_blocks_unreviewed_gap_and_stale_snapshot(tmp_path, monkeypatch):
    summary_box = {"current": _sample_summary(gap_reviewed=False)}
    client = _setup_app(tmp_path, monkeypatch, summary_box)

    body = client.get("/api/rally-analysis/vid-1/shot-review").json()
    snap = body["snapshot"]
    events_payload = [{"event_id": e["event_id"], "verdict": "confirmed"} for e in body["events"]]

    # All candidates reviewed, but activity gap is unreviewed -> 409 on timeline_complete=True.
    res = client.put("/api/rally-analysis/vid-1/shot-review", json={
        "snapshot": snap,
        "events": events_payload,
        "timeline_complete": True,
    })
    assert res.status_code == 409

    # Candidates change -> stale snapshot rejected with 409.
    summary_box["current"] = _sample_summary(gap_reviewed=True, extra_frame=180)
    stale = client.put("/api/rally-analysis/vid-1/shot-review", json={
        "snapshot": snap,
        "events": events_payload,
    })
    assert stale.status_code == 409
