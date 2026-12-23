"""Rally Analysis & Coaching endpoints. Read-only against rally_labels,
overlays, ball_corrections/ball_tracks and calibration data — never writes
to those tables. Separate derived review tables hold coaching, Gemini score
candidates, human outcome confirmations and per-video scoring settings.

Endpoints:
  GET  /rally-analysis/health                       liveness check
  POST /rally-analysis/{video_id}/detect-contacts    pose-based contact detection -> contact_events
  GET  /rally-analysis/{video_id}/contact-events     list stored contact_events
  GET  /rally-analysis/{video_id}/readiness          per-rally Pass 2 readiness (waiting/stale/ready)
  POST /rally-analysis/{video_id}/coaching-report    generate report (1 Anthropic call) -> coaching_reports
  GET  /rally-analysis/{video_id}/coaching-report    cached report, or {"report": null}
  GET  /rally-analysis/{video_id}/coaching-debug     per-metric decision timeline (no LLM call, nothing persisted)
  GET  /rally-analysis/{video_id}/coaching-marks     expert ground-truth moment labels
  POST /rally-analysis/{video_id}/coaching-marks     store one expert verdict over a frame span
  DEL  /rally-analysis/coaching-marks/{mark_id}      remove a mark
  GET  /rally-analysis/{video_id}/report-stats       forward-momentum / kitchen-arrival / shot-zone aggregate stats
  GET  /rally-analysis/{video_id}/match-summary      match-level scoreboard, shot counts, distance & pressure metrics
  GET/POST /rally-analysis/{video_id}/score-analysis  cached Gemini candidate review / explicit async request
  PUT  /rally-analysis/{video_id}/score-analysis/reviews/{rally_id} human-reviewed winner
  GET/PUT /rally-analysis/{video_id}/score-settings  persisted scoring rule and starting state
  GET  /rally-analysis/{video_id}/trajectories       per-rally 3D ball trajectory samples (ballistic reconstruction)
  GET  /rally-analysis/{video_id}/pass1-candidates   Pass 1 rally_labels rows, as acceptable candidates
  POST /rally-analysis/{video_id}/selections         create coaching_selections rows (accept a Pass 1 rally or draw one)
  GET  /rally-analysis/{video_id}/selections         list coaching_selections with current status
  POST /rally-analysis/{video_id}/selections/{selection_id}/process   enqueue Pass 2 for one selection

Every route that can enqueue Pass 2 (process-single-rally, process-selection,
process-selections) first calls player_identities.require_confirmation: a clip
uploaded through the Studio confirmation flow must have P1–P4 confirmed before
any Pass 2 run, so the tracker has an immutable anchor to hold onto.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .. import db, llm_client, pipeline, player_identities, storage_s3
from ..config import (GEMINI_API_KEY, GEMINI_VIDEO_DAILY_CALLS_PER_PROJECT,
                      GEMINI_VIDEO_DAILY_CALLS_PER_USER, GEMINI_VIDEO_ENABLED,
                      GEMINI_VIDEO_MAX_SECONDS, GEMINI_VIDEO_MODEL,
                      RUN_PROCESSING, STORAGE_BACKEND)
from ..cv import overlays
from ..jobs import JobCancelled, gemini_runner, runner
from ..learning import params as learned_params
from ..rallyanalysis import coaching, contact_detect, gemini_video, match_summary, report_stats, trajectory, shot_review
from ..rallyanalysis.contracts import CoachingReport
from ..rallyanalysis.readiness import covers_rally, readiness_report

router = APIRouter()


class GeminiScoreAnalysisIn(BaseModel):
    scope: str = "pilot"  # first 30 seconds, then full video after reviewing the pilot
    force: bool = False


class GeminiScoreReviewIn(BaseModel):
    winner_team: str


class CoverageRegionReviewIn(BaseModel):
    start_frame: int
    end_frame: int
    classification: str
    confirmed_shots: int = 0
    note: str = ""


class ShotEventReviewIn(BaseModel):
    event_id: str
    verdict: str
    note: str = ""


class ShotEventAdditionIn(BaseModel):
    frame: int
    rally_id: str | None = None
    note: str = ""


class ShotReviewIn(BaseModel):
    snapshot: str
    events: list[ShotEventReviewIn] = Field(default_factory=list)
    additions: list[ShotEventAdditionIn] = Field(default_factory=list)
    removals: list[str] = Field(default_factory=list)
    timeline_complete: bool | None = None


class PickleballScoreSettingsIn(BaseModel):
    mode: str = "side_out"
    starting_server: str | None = None
    server_number: int = 2
    start_score_a: int = 0
    start_score_b: int = 0


def _gemini_analysis_payload(row):
    if row is None:
        return None
    out = dict(row)
    out["result"] = json.loads(out.pop("result_json") or "null")
    out["usage"] = json.loads(out.pop("usage_json") or "null")
    return out


def _attach_gemini_job_progress(payload):
    if payload and payload.get("job_id"):
        with db.connect() as con:
            job = con.execute("SELECT progress,message FROM jobs WHERE id=?", (payload["job_id"],)).fetchone()
        if job:
            payload["progress"] = job["progress"]
            payload["job_message"] = job["message"]
    return payload


def _report_payload(report: CoachingReport) -> dict:
    tips = [asdict(t) for t in report.tips]
    general = [asdict(g) for g in report.general]
    # Union: a player can carry general feedback without landing any per-shot
    # tip — they must still appear in the UI's player filter tabs.
    players = sorted({t["player_label"] for t in tips}
                     | {g["player_label"] for g in general})
    return {"video_id": report.video_id, "tips": tips, "players": players,
            "player_themes": [asdict(t) for t in report.player_themes],
            "general_feedback": general,
            "player_photos": report.player_photos or {},
            "focus": report.focus,
            "stale_reason": report.stale_reason}


@router.get("/rally-analysis/health")
def health():
    return {"status": "ok"}


@router.post("/rally-analysis/{video_id}/process-single-rally")
def process_single_rally(video_id: str):
    """Coaching-only fast path for a PRE-TRIMMED clip containing exactly one
    rally: writes a pass1-source rally label spanning the whole clip
    (replacing any prior pass1 labels for this video — that's why this must
    only be used on single-rally clips, never a full match), then submits
    Pass 2 directly via pipeline.reprocess. Pass 2 reads its processing
    windows from pass1-source rally_labels (see cv/pass2.py run_pass2), so
    this skips Pass 1's rally detection entirely while the rest of the chain
    (pass2 overlays -> contacts job -> readiness gate -> Generate report)
    runs completely unchanged. Court calibration is still required, exactly
    as for a normal Pass 2 run."""
    from .. import pipeline
    # Guard BEFORE the label rewrite: a clip still waiting for its P1–P4
    # confirmation must not get its Pass 1 labels replaced by a whole-clip
    # label just because someone hit this fast path early.
    player_identities.require_confirmation(video_id)
    with db.connect() as con:
        vrow = con.execute("SELECT frame_count FROM videos WHERE id=?", (video_id,)).fetchone()
        if vrow is None:
            raise HTTPException(status_code=404, detail="video not found")
        if not vrow["frame_count"]:
            raise HTTPException(status_code=409, detail="video has no frame_count recorded")
        con.execute("DELETE FROM rally_labels WHERE video_id=? AND source='pass1'", (video_id,))
        con.execute(
            "INSERT INTO rally_labels (id, video_id, source, start_frame, end_frame, meta)"
            " VALUES (?,?,?,?,?,?)",
            (db.new_id(), video_id, "pass1", 0, int(vrow["frame_count"]) - 1,
             db.dumps({"whole_clip_rally": True})))
    if not RUN_PROCESSING:
        # UI-only container: hand Pass 2 to the EC2 worker via S3 (same
        # path as process-selections) instead of runner.submit here.
        cloud = pipeline.queue_pass2_on_cloud(video_id, {"mode": "full_pass2"})
        return {"video_id": video_id, "rally_frames": [0, int(vrow["frame_count"]) - 1], **cloud}
    result = pipeline.reprocess(video_id, "pass2")
    return {"video_id": video_id, "rally_frames": [0, int(vrow["frame_count"]) - 1], **result}


@router.post("/rally-analysis/{video_id}/detect-contacts")
def detect_contacts(video_id: str, source: str | None = None):
    """Runs pose-only contact detection for every rally of `source` on this
    video and persists the result to contact_events (replacing any prior run
    for this video)."""
    events = contact_detect.detect_contacts_for_video(video_id, rally_source=source)
    contact_detect.save_events(video_id, events)
    return {"video_id": video_id, "source": source, "count": len(events),
            "events": [asdict(e) for e in events]}


@router.get("/rally-analysis/{video_id}/contact-events")
def list_contact_events(video_id: str):
    with db.connect() as con:
        rows = con.execute(
            "SELECT * FROM contact_events WHERE video_id=? ORDER BY frame_idx",
            (video_id,)).fetchall()
    return {"video_id": video_id, "events": db.rows_to_dicts(rows)}


@router.get("/rally-analysis/{video_id}/readiness")
def readiness(video_id: str):
    """Per-rally Pass 2 readiness, so the frontend can show a 'waiting on
    Pass 2' state instead of silently showing nothing or stale data.
    {rally_id: {"ready": bool, "reason": "pass2_not_done"|"pass2_running"|
    "overlay_stale"|"ready"}}."""
    return readiness_report(video_id)


@router.post("/rally-analysis/{video_id}/coaching-report")
def generate_coaching_report(video_id: str, source: str | None = None,
                              focus: str | None = None,
                              model: str | None = None,
                              strict: bool = False):
    """Triggers coaching report generation (OpenAI-compatible or Anthropic LLM)
    and persists it to coaching_reports, replacing any prior report for this
    video. Not run automatically anywhere — explicit user action only.
    focus overrides the video's stored coaching_focus ('form' | 'positioning');
    model overrides the configured default model; strict=true raises HTTP errors
    instead of falling back to static coaching templates."""
    if focus is not None and focus not in (coaching.FOCUS_FORM, coaching.FOCUS_POSITIONING):
        raise HTTPException(status_code=422,
                            detail="focus must be 'form' or 'positioning'")
    try:
        report = coaching.generate_coaching_report(
            video_id,
            rally_source=source,
            focus=focus,
            model=(model.strip() if model else None),
            strict=strict,
        )
    except llm_client.LLMCallError as exc:
        raise HTTPException(exc.status_code, exc.message) from exc
    return _report_payload(report)


@router.get("/rally-analysis/{video_id}/coaching-report")
def get_coaching_report(video_id: str):
    """Returns the cached report, or null if none has been generated yet —
    regeneration only happens via the POST endpoint."""
    report = coaching.get_report(video_id)
    return {"video_id": video_id, "report": _report_payload(report) if report else None}


@router.get("/rally-analysis/{video_id}/coaching-debug")
def get_coaching_debug(video_id: str, source: str | None = None, focus: str | None = None):
    """Diagnostic view into HOW a coaching decision gets made: every scored
    moment (not just the ones that made a report), each metric's raw value
    and deviation, the flag threshold, and which moments were selected as
    LLM candidates. Never calls the LLM — pure deterministic computation,
    safe to call repeatedly while iterating on thresholds/bands. See
    coaching.debug_timeline for the payload shape."""
    if focus is not None and focus not in (coaching.FOCUS_FORM, coaching.FOCUS_POSITIONING):
        raise HTTPException(status_code=422,
                            detail="focus must be 'form' or 'positioning'")
    return coaching.debug_timeline(video_id, rally_source=source, focus=focus)


@router.post("/rally-analysis/{video_id}/tip-feedback")
def submit_tip_feedback(video_id: str, payload: dict):
    """Stores one thumbs verdict for one tip: {contact_id, rating: 1|-1,
    category?, tone?, tip?}. Re-rating the same tip replaces the prior row
    (PRIMARY KEY (video_id, contact_id)); category/tone/tip text are
    snapshotted so the signal stays analyzable after the report is
    regenerated. This is the measurement layer for tip-selection quality —
    see get_tip_feedback's aggregate."""
    contact_id = payload.get("contact_id")
    rating = payload.get("rating")
    if not contact_id or rating not in (1, -1):
        raise HTTPException(status_code=422,
                            detail="contact_id and rating (1 or -1) are required")
    with db.connect() as con:
        con.execute(
            "INSERT OR REPLACE INTO tip_feedback"
            " (video_id, contact_id, rating, category, tone, tip_text, created_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (video_id, contact_id, int(rating), payload.get("category"),
             payload.get("tone"), payload.get("tip"), db.now()))
    return {"video_id": video_id, "contact_id": contact_id, "rating": rating}


@router.get("/rally-analysis/{video_id}/tip-feedback")
def get_tip_feedback(video_id: str):
    """{ratings: {contact_id: 1|-1}, summary: {helpful, not_helpful}} — the
    ratings map restores button state in the UI; the summary is the report-
    level hit-rate that turns tip-selection changes into a measurable number
    instead of vibes."""
    with db.connect() as con:
        rows = con.execute(
            "SELECT contact_id, rating FROM tip_feedback WHERE video_id=?",
            (video_id,)).fetchall()
    ratings = {r["contact_id"]: r["rating"] for r in rows}
    return {"video_id": video_id, "ratings": ratings,
            "summary": {"helpful": sum(1 for v in ratings.values() if v == 1),
                         "not_helpful": sum(1 for v in ratings.values() if v == -1)}}


# --------------------------------------------------- expert coaching marks ---
# Ground-truth labels on coaching MOMENTS (see db.coaching_marks). Deliberately
# separate from tip_feedback above: that rates tip COPY for tips the LLM chose
# to surface, so it can never tell us about a moment the detector missed. These
# marks rate the PLAY over a frame span, including spans nothing flagged, which
# is what makes precision AND recall measurable (backend/scripts/eval_coaching.py).
#
# Spikes to review come from the existing coaching-debug endpoint (its shots[]
# carry contact_id + start_frame/end_frame) — no separate listing endpoint.

_VERDICTS = ("bad", "fine", "good")
_SOURCES = ("spike", "freeform")
_FOCUSES = ("form", "positioning")


@router.get("/rally-analysis/{video_id}/coaching-marks")
def list_coaching_marks(video_id: str, focus: str | None = None):
    """All expert marks for this clip, optionally one focus. Ordered by start
    frame so the UI can render them along the timeline directly."""
    sql = "SELECT * FROM coaching_marks WHERE video_id=?"
    args: list = [video_id]
    if focus is not None:
        if focus not in _FOCUSES:
            raise HTTPException(status_code=422, detail=f"focus must be one of {_FOCUSES}")
        sql += " AND focus=?"
        args.append(focus)
    with db.connect() as con:
        rows = con.execute(sql + " ORDER BY start_frame", args).fetchall()
    return {"video_id": video_id, "marks": db.rows_to_dicts(rows)}


@router.post("/rally-analysis/{video_id}/coaching-marks")
def add_coaching_mark(video_id: str, payload: dict):
    """Stores one expert verdict over a frame span:
    {player_id, focus, start_frame, end_frame, verdict, source,
     rally_id?, metric?, note?, spike_id?}.

    A spike-sourced mark re-marked later REPLACES the earlier verdict for that
    spike (one expert opinion per spike), while freeform marks always append —
    an expert may legitimately mark several distinct spans in one stretch."""
    try:
        player_id = int(payload["player_id"])
        start_frame = int(payload["start_frame"])
        end_frame = int(payload["end_frame"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=422,
                            detail="player_id, start_frame and end_frame are required integers")
    focus, verdict = payload.get("focus"), payload.get("verdict")
    source = payload.get("source", "freeform")
    if focus not in _FOCUSES:
        raise HTTPException(status_code=422, detail=f"focus must be one of {_FOCUSES}")
    if verdict not in _VERDICTS:
        raise HTTPException(status_code=422, detail=f"verdict must be one of {_VERDICTS}")
    if source not in _SOURCES:
        raise HTTPException(status_code=422, detail=f"source must be one of {_SOURCES}")
    spike_id = payload.get("spike_id")
    if source == "spike" and not spike_id:
        raise HTTPException(status_code=422, detail="a spike-sourced mark needs spike_id")
    if end_frame < start_frame:
        raise HTTPException(status_code=422, detail="end_frame must be >= start_frame")

    mark_id = db.new_id()
    with db.connect() as con:
        if source == "spike":
            con.execute("DELETE FROM coaching_marks WHERE video_id=? AND spike_id=?",
                        (video_id, spike_id))
        con.execute(
            "INSERT INTO coaching_marks (id, video_id, rally_id, player_id, focus,"
            " start_frame, end_frame, verdict, metric, note, source, spike_id, created_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (mark_id, video_id, payload.get("rally_id"), player_id, focus,
             start_frame, end_frame, verdict, payload.get("metric"),
             payload.get("note"), source, spike_id if source == "spike" else None,
             db.now()))
    return {"id": mark_id, "video_id": video_id, "verdict": verdict, "source": source}


@router.delete("/rally-analysis/coaching-marks/{mark_id}")
def delete_coaching_mark(mark_id: str):
    with db.connect() as con:
        con.execute("DELETE FROM coaching_marks WHERE id=?", (mark_id,))
    return {"deleted": True}


@router.get("/rally-analysis/{video_id}/report-stats")
def get_report_stats(video_id: str, source: str | None = None):
    """Aggregate coaching-report stats (forward momentum, kitchen arrival,
    shot counts by side/zone), restricted to rallies readiness.
    get_analyzable_rallies() currently clears. Computed fresh each call
    (cheap aggregation, no LLM call) — nothing is persisted."""
    return report_stats.get_report_stats(video_id, rally_source=source)


@router.get("/rally-analysis/{video_id}/match-summary")
def get_match_summary(video_id: str, source: str | None = None):
    """Aggregate match-level scoreboard and tactical metrics (team rally wins,
    rallies, shots, avg/longest rally, duration, primary player distance,
    Forward Pressure, Finishing Ability) over analyzable active rallies."""
    return shot_review.attach_to_summary(
        video_id, match_summary.get_match_summary(video_id, rally_source=source))


@router.get("/rally-analysis/{video_id}/shot-review")
def get_shot_review(video_id: str, source: str | None = None):
    summary = match_summary.get_match_summary(video_id, rally_source=source)
    return shot_review.review_state(video_id, summary)


@router.put("/rally-analysis/{video_id}/shot-review")
def put_shot_review(video_id: str, request: Request, body: ShotReviewIn,
                    source: str | None = None):
    if any(item.verdict not in ("confirmed", "rejected") for item in body.events):
        raise HTTPException(422, "event verdict must be 'confirmed' or 'rejected'")
    summary = match_summary.get_match_summary(video_id, rally_source=source)
    current = shot_review.review_state(video_id, summary)
    if body.snapshot != current["snapshot"]:
        raise HTTPException(409, "Shot candidates changed; reload the review before saving.")
    candidates = {event["event_id"]: event for event in current["events"]
                  if event.get("scope") != "manual_added"}
    manual_added_ids = {event["event_id"] for event in current["events"]
                        if event.get("scope") == "manual_added"}
    if any(item.event_id not in candidates for item in body.events):
        raise HTTPException(422, "Review contains an unknown shot candidate.")
    if any(event_id not in manual_added_ids for event_id in body.removals):
        raise HTTPException(422, "Removal contains an unknown manual shot.")
    rally_ranges = {str(row["rally_id"]): (int(row["start_frame"]), int(row["end_frame"]))
                    for row in summary.get("rally_metrics", [])}
    vrow = db.connect()
    try:
        video = vrow.execute("SELECT frame_count FROM videos WHERE id=?", (video_id,)).fetchone()
    finally:
        vrow.close()
    frame_count = int(video["frame_count"] or 0) if video else 0
    for item in body.additions:
        if item.frame < 0 or (frame_count and item.frame >= frame_count):
            raise HTTPException(422, "added shot frame is outside the video")
        if item.rally_id is not None:
            span = rally_ranges.get(item.rally_id)
            if span is None or not span[0] <= item.frame <= span[1]:
                raise HTTPException(422, "added shot must fall inside its rally")
    with db.connect() as con:
        for event_id in body.removals:
            con.execute(
                "DELETE FROM shot_event_reviews WHERE video_id=? AND snapshot=? AND event_id=? AND verdict='added'",
                (video_id, body.snapshot, event_id),
            )
        for item in body.events:
            event = candidates[item.event_id]
            con.execute(
                "INSERT INTO shot_event_reviews(video_id,snapshot,event_id,frame,rally_id,verdict,note,reviewed_by,updated_at)"
                " VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(video_id,snapshot,event_id) DO UPDATE SET"
                " verdict=excluded.verdict,note=excluded.note,reviewed_by=excluded.reviewed_by,updated_at=excluded.updated_at",
                (video_id, body.snapshot, item.event_id, event.get("frame"), event.get("rally_id"),
                 item.verdict, item.note.strip(), request.state.user["id"], db.now()),
            )
        for item in body.additions:
            event_id = shot_review.manual_event_id(item.frame, item.rally_id)
            con.execute(
                "INSERT INTO shot_event_reviews(video_id,snapshot,event_id,frame,rally_id,verdict,note,reviewed_by,updated_at)"
                " VALUES(?,?,?,?,?,'added',?,?,?) ON CONFLICT(video_id,snapshot,event_id) DO UPDATE SET"
                " note=excluded.note,reviewed_by=excluded.reviewed_by,updated_at=excluded.updated_at",
                (video_id, body.snapshot, event_id, item.frame, item.rally_id,
                 item.note.strip(), request.state.user["id"], db.now()),
            )
        if body.timeline_complete is not None:
            # Completion is accepted only after every detector candidate and
            # every known unassigned activity region has a human disposition.
            saved_ids = {row["event_id"] for row in con.execute(
                "SELECT event_id FROM shot_event_reviews WHERE video_id=? AND snapshot=?",
                (video_id, body.snapshot)).fetchall()}
            required_ids = {event["event_id"] for event in candidates.values()
                            if not event.get("legacy_confirmed")}
            gaps_done = all(region.get("manual_review") is not None for region in
                            (summary.get("rally_coverage") or {}).get("candidates", []))
            if body.timeline_complete and (not required_ids.issubset(saved_ids) or not gaps_done):
                raise HTTPException(409, "Review all shot candidates and activity regions before completing the timeline.")
            con.execute(
                "INSERT INTO shot_review_completions(video_id,snapshot,timeline_complete,reviewed_by,updated_at)"
                " VALUES(?,?,?,?,?) ON CONFLICT(video_id,snapshot) DO UPDATE SET"
                " timeline_complete=excluded.timeline_complete,reviewed_by=excluded.reviewed_by,updated_at=excluded.updated_at",
                (video_id, body.snapshot, int(body.timeline_complete), request.state.user["id"], db.now()),
            )
    return shot_review.review_state(video_id, summary)


@router.put("/rally-analysis/{video_id}/coverage-reviews")
def put_coverage_region_review(video_id: str, body: CoverageRegionReviewIn):
    """Save a human decision for a Pass 1 activity region outside a rally."""
    if body.start_frame < 0 or body.end_frame < body.start_frame:
        raise HTTPException(422, "invalid frame range")
    if body.classification not in ("play", "non_play"):
        raise HTTPException(422, "classification must be 'play' or 'non_play'")
    if body.confirmed_shots < 0 or (body.classification == "non_play" and body.confirmed_shots):
        raise HTTPException(422, "non-play regions cannot add confirmed shots")
    summary = match_summary.get_match_summary(video_id)
    candidate = next((item for item in (summary.get("rally_coverage") or {}).get("candidates", [])
                      if item.get("start_frame") == body.start_frame
                      and item.get("end_frame") == body.end_frame), None)
    if candidate is None:
        raise HTTPException(404, "coverage region not found")
    with db.connect() as con:
        con.execute(
            "INSERT INTO coverage_region_reviews"
            " (video_id,start_frame,end_frame,classification,confirmed_shots,note,updated_at)"
            " VALUES (?,?,?,?,?,?,?) ON CONFLICT(video_id,start_frame,end_frame) DO UPDATE SET"
            " classification=excluded.classification,confirmed_shots=excluded.confirmed_shots,"
            " note=excluded.note,updated_at=excluded.updated_at",
            (video_id, body.start_frame, body.end_frame, body.classification,
             body.confirmed_shots, body.note.strip(), db.now()))
    return {"video_id": video_id, "start_frame": body.start_frame,
            "end_frame": body.end_frame, "classification": body.classification,
            "confirmed_shots": body.confirmed_shots}


@router.get("/rally-analysis/{video_id}/score-settings")
def get_pickleball_score_settings(video_id: str):
    with db.connect() as con:
        row = con.execute("SELECT mode,starting_server,server_number,start_score_a,start_score_b"
                          " FROM pickleball_score_settings WHERE video_id=?", (video_id,)).fetchone()
    return {"video_id": video_id, "settings": dict(row) if row else None}


@router.put("/rally-analysis/{video_id}/score-settings")
def put_pickleball_score_settings(video_id: str, request: Request, body: PickleballScoreSettingsIn):
    if body.mode not in ("side_out", "rally"):
        raise HTTPException(422, "mode must be 'side_out' or 'rally'")
    if body.starting_server not in (None, "team_a", "team_b"):
        raise HTTPException(422, "starting_server must be team_a, team_b, or null")
    if body.server_number not in (1, 2):
        raise HTTPException(422, "server_number must be 1 or 2")
    if not (0 <= body.start_score_a <= 99 and 0 <= body.start_score_b <= 99):
        raise HTTPException(422, "starting scores must be between 0 and 99")
    with db.connect() as con:
        con.execute(
            "INSERT INTO pickleball_score_settings(video_id,mode,starting_server,server_number,start_score_a,start_score_b,updated_by,updated_at)"
            " VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(video_id) DO UPDATE SET"
            " mode=excluded.mode,starting_server=excluded.starting_server,server_number=excluded.server_number,"
            " start_score_a=excluded.start_score_a,start_score_b=excluded.start_score_b,"
            " updated_by=excluded.updated_by,updated_at=excluded.updated_at",
            (video_id, body.mode, body.starting_server, body.server_number,
             body.start_score_a, body.start_score_b, request.state.user["id"], db.now()),
        )
    return {"video_id": video_id, "settings": body.model_dump()}


@router.get("/rally-analysis/{video_id}/score-analysis")
def get_gemini_score_analysis(video_id: str, scope: str = "pilot"):
    if scope not in ("pilot", "full"):
        raise HTTPException(422, "scope must be 'pilot' or 'full'")
    with db.connect() as con:
        row = con.execute(
            "SELECT * FROM gemini_score_analyses WHERE video_id=? AND scope=?",
            (video_id, scope),
        ).fetchone()
        reviews = con.execute(
            "SELECT rally_id,winner_team FROM gemini_score_reviews WHERE video_id=?",
            (video_id,),
        ).fetchall()
    return {"video_id": video_id, "analysis": _attach_gemini_job_progress(_gemini_analysis_payload(row)),
            "reviews": {r["rally_id"]: r["winner_team"] for r in reviews}}


@router.put("/rally-analysis/{video_id}/score-analysis/reviews/{rally_id}")
def review_gemini_score_candidate(video_id: str, rally_id: str, body: GeminiScoreReviewIn,
                                  request: Request):
    if body.winner_team not in ("team_a", "team_b"):
        raise HTTPException(422, "winner_team must be 'team_a' or 'team_b'")
    with db.connect() as con:
        rows = con.execute(
            "SELECT result_json FROM gemini_score_analyses WHERE video_id=? AND result_json IS NOT NULL",
            (video_id,),
        ).fetchall()
        if not rows:
            raise HTTPException(409, "Chưa có kết quả Gemini để xác nhận.")
        if not any(
            str(event.get("rally_id")) == rally_id
            for row in rows for event in json.loads(row["result_json"]).get("events", [])
        ):
            raise HTTPException(404, "Không tìm thấy pha bóng trong kết quả Gemini.")
        con.execute(
            "INSERT INTO gemini_score_reviews(video_id,rally_id,winner_team,reviewed_by,updated_at)"
            " VALUES(?,?,?,?,?) ON CONFLICT(video_id,rally_id) DO UPDATE SET"
            " winner_team=excluded.winner_team,reviewed_by=excluded.reviewed_by,updated_at=excluded.updated_at",
            (video_id, rally_id, body.winner_team, request.state.user["id"], db.now()),
        )
    return {"video_id": video_id, "rally_id": rally_id, "winner_team": body.winner_team}


@router.post("/rally-analysis/{video_id}/score-analysis")
def start_gemini_score_analysis(video_id: str, request: Request, body: GeminiScoreAnalysisIn):
    """Explicitly sends a pilot or full video to Gemini; GET is always cached/read-only."""
    if body.scope not in ("pilot", "full"):
        raise HTTPException(422, "scope must be 'pilot' or 'full'")
    if not GEMINI_VIDEO_ENABLED or not GEMINI_API_KEY:
        raise HTTPException(503, "Gemini chưa được cấu hình trên máy chủ.")
    if not RUN_PROCESSING:
        raise HTTPException(409, "Phân tích Gemini cần worker xử lý video đang bật.")

    with db.connect() as con:
        video = con.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()
        if video is None:
            raise HTTPException(404, "video not found")
        existing = con.execute(
            "SELECT * FROM gemini_score_analyses WHERE video_id=? AND scope=?",
            (video_id, body.scope),
        ).fetchone()
        if existing and existing["status"] in ("queued", "running"):
            return {"video_id": video_id, "analysis": _attach_gemini_job_progress(_gemini_analysis_payload(existing)), "cached": True}
        if existing and existing["status"] == "ready" and not body.force:
            return {"video_id": video_id, "analysis": _attach_gemini_job_progress(_gemini_analysis_payload(existing)), "cached": True}

        # Fail before reserving a daily provider call or creating an async job.
        try:
            gemini_video.require_sdk()
        except gemini_video.GeminiVideoError as exc:
            raise HTTPException(503, str(exc)) from exc

        now = db.now()
        since = now - 86400
        con.execute("BEGIN IMMEDIATE")
        per_user = con.execute(
            "SELECT COUNT(*) FROM gemini_video_usage WHERE user_id=? AND created_at>=?",
            (request.state.user["id"], since),
        ).fetchone()[0]
        per_project = con.execute(
            "SELECT COUNT(*) FROM gemini_video_usage WHERE created_at>=?", (since,),
        ).fetchone()[0]
        if per_user >= GEMINI_VIDEO_DAILY_CALLS_PER_USER:
            raise HTTPException(429, "Đã đạt giới hạn Gemini 24 giờ của tài khoản.")
        if per_project >= GEMINI_VIDEO_DAILY_CALLS_PER_PROJECT:
            raise HTTPException(429, "Đã đạt giới hạn Gemini 24 giờ của máy chủ.")
        vrow = dict(video)
        fps = float(vrow.get("fps") or 30.0)
        duration = float(vrow.get("frame_count") or 0) / fps
        if body.scope == "full" and not vrow.get("frame_count"):
            raise HTTPException(409, "Video thiếu thời lượng để kiểm tra giới hạn gửi Gemini.")
        if body.scope == "full" and duration > GEMINI_VIDEO_MAX_SECONDS:
            raise HTTPException(413, f"Video dài hơn giới hạn cấu hình {GEMINI_VIDEO_MAX_SECONDS} giây.")
        # Use canonical stored rally boundaries as temporal hints for Gemini.
        from ..cv.overlays import OverlayReader
        from ..rallyanalysis.readiness import _get_rallies
        canonical = _get_rallies(video_id, reader=OverlayReader(video_id, "pass2"))
        if not canonical:
            raise HTTPException(409, "Chưa có pha Pass 1/Pass 2 để đối chiếu.")

        usage_id = db.new_id()
        con.execute(
            "INSERT INTO gemini_video_usage(id,video_id,user_id,scope,model,created_at) VALUES(?,?,?,?,?,?)",
            (usage_id, video_id, request.state.user["id"], body.scope,
             GEMINI_VIDEO_MODEL, now),
        )
        con.execute(
            "INSERT INTO gemini_score_analyses(video_id,scope,status,model,prompt_version,result_json,usage_json,error_code,requested_by,updated_at)"
            " VALUES(?,?, 'queued', ?,?,NULL,NULL,NULL,?,?)"
            " ON CONFLICT(video_id,scope) DO UPDATE SET status='queued', model=excluded.model,"
            " prompt_version=excluded.prompt_version,"
            " job_id=NULL, result_json=NULL, usage_json=NULL, error_code=NULL,"
            " requested_by=excluded.requested_by, updated_at=excluded.updated_at",
            (video_id, body.scope, GEMINI_VIDEO_MODEL, gemini_video.PROMPT_VERSION,
             request.state.user["id"], now),
        )

    video_path = Path(vrow.get("path") or "")
    if not video_path.is_file() and STORAGE_BACKEND == "s3" and vrow.get("s3_key"):
        video_path = storage_s3.download_to_scratch(vrow["s3_key"], video_id)
    if not video_path.is_file():
        with db.connect() as con:
            con.execute("UPDATE gemini_score_analyses SET status='error',error_code='video_unavailable',updated_at=? WHERE video_id=? AND scope=?",
                        (db.now(), video_id, body.scope))
        raise HTTPException(409, "Video gốc chưa sẵn sàng trên worker.")

    def run_review(handle):
        try:
            with db.connect() as con:
                con.execute("UPDATE gemini_score_analyses SET status='running',updated_at=? WHERE video_id=? AND scope=?",
                            (db.now(), video_id, body.scope))
            handle.update(progress=0.05, message="Đang tải video lên Gemini")
            result, usage = gemini_video.analyze_video(
                video_path, body.scope, canonical, fps, GEMINI_VIDEO_MODEL,
                progress_callback=lambda progress, message: handle.update(
                    progress=progress, message=message,
                ),
            )
            handle.update(progress=0.95, message="Đang lưu bằng chứng và mức sử dụng")
            with db.connect() as con:
                con.execute(
                    "UPDATE gemini_score_analyses SET status='ready',result_json=?,usage_json=?,error_code=NULL,updated_at=? WHERE video_id=? AND scope=?",
                    (db.dumps(result), db.dumps(usage), db.now(), video_id, body.scope),
                )
                con.execute(
                    "UPDATE gemini_video_usage SET prompt_tokens=?,output_tokens=? WHERE id=?",
                    (usage.get("prompt_tokens"), usage.get("output_tokens"), usage_id),
                )
            handle.update(progress=1, message="Gemini đã hoàn tất; các kết quả đang ở trạng thái chờ xác nhận")
        except gemini_video.GeminiVideoError as exc:
            with db.connect() as con:
                con.execute("UPDATE gemini_score_analyses SET status='error',error_code=?,updated_at=? WHERE video_id=? AND scope=?",
                            (exc.code, db.now(), video_id, body.scope))
            raise
        except JobCancelled:
            with db.connect() as con:
                con.execute("UPDATE gemini_score_analyses SET status='cancelled',error_code='cancelled',updated_at=? WHERE video_id=? AND scope=?",
                            (db.now(), video_id, body.scope))
            raise
        except Exception:
            with db.connect() as con:
                con.execute("UPDATE gemini_score_analyses SET status='error',error_code='internal_error',updated_at=? WHERE video_id=? AND scope=?",
                            (db.now(), video_id, body.scope))
            raise

    job_id = gemini_runner.submit(video_id, f"score_analysis_{body.scope}", run_review)
    with db.connect() as con:
        con.execute("UPDATE gemini_score_analyses SET job_id=?,updated_at=? WHERE video_id=? AND scope=?",
                    (job_id, db.now(), video_id, body.scope))
        row = con.execute("SELECT * FROM gemini_score_analyses WHERE video_id=? AND scope=?",
                          (video_id, body.scope)).fetchone()
    return {"video_id": video_id, "analysis": _attach_gemini_job_progress(_gemini_analysis_payload(row)), "cached": False}


@router.get("/rally-analysis/{video_id}/trajectories")
def get_trajectories(video_id: str, source: str | None = None):
    """Per-rally ball trajectory samples for the 3D trajectory view:
    {video_id, rallies: [{rally_id, points: [{frame, x, y, height_m,
    confidence, player_id}]}]}. height_m comes from the ballistic
    reconstruction (refine/ballistic.py); confidence and player_id are
    documented in rallyanalysis/trajectory.py. Computed fresh each call
    (nothing persisted), restricted to rallies readiness clears."""
    return trajectory.get_video_trajectories(video_id, rally_source=source)


# ------------------------------------------------- coaching selections ---
# User-driven coaching selection: a manual range does NOT need to trace back
# to a rally_labels row (see coaching_selections.source='user_drawn'). Pass 2
# for these ranges runs via pipeline._build_do_pass2_range under a
# selection-specific overlay source, never "pass2" itself.

class SelectionIn(BaseModel):
    source: str                       # 'pass1_accepted' | 'user_drawn'
    rally_label_id: str | None = None  # required when source='pass1_accepted'
    start_frame: int | None = None     # required when source='user_drawn'
    end_frame: int | None = None


@router.get("/rally-analysis/{video_id}/pass1-candidates")
def pass1_candidates(video_id: str):
    """Pass 1 rally_labels rows for this video, for the UI to offer as
    acceptable selections."""
    with db.connect() as con:
        rows = con.execute(
            "SELECT id, start_frame, end_frame, meta FROM rally_labels"
            " WHERE video_id=? AND source='pass1' ORDER BY start_frame",
            (video_id,)).fetchall()
    return {"video_id": video_id, "candidates": [
        {"id": r["id"], "start_frame": r["start_frame"], "end_frame": r["end_frame"],
         "meta": db.loads(r["meta"], {})} for r in rows]}


@router.post("/rally-analysis/{video_id}/selections")
def create_selections(video_id: str, items: list[SelectionIn]):
    """Creates one coaching_selections row per item. Each item is either
    {source: 'pass1_accepted', rally_label_id} — start/end are looked up from
    that rally_labels row — or {source: 'user_drawn', start_frame,
    end_frame}. Rows start 'pending'; nothing is enqueued until /process."""
    created = []
    with db.connect() as con:
        for item in items:
            if item.source == "pass1_accepted":
                if not item.rally_label_id:
                    raise HTTPException(400, "rally_label_id required for source='pass1_accepted'")
                row = con.execute(
                    "SELECT start_frame, end_frame FROM rally_labels WHERE id=? AND video_id=?",
                    (item.rally_label_id, video_id)).fetchone()
                if row is None:
                    raise HTTPException(404, f"rally_label {item.rally_label_id} not found for this video")
                start_frame, end_frame, rally_label_id = row["start_frame"], row["end_frame"], item.rally_label_id
            elif item.source == "user_drawn":
                if item.start_frame is None or item.end_frame is None:
                    raise HTTPException(400, "start_frame and end_frame required for source='user_drawn'")
                if item.end_frame <= item.start_frame:
                    raise HTTPException(400, f"end_frame must be after start_frame ({item.start_frame})")
                start_frame, end_frame, rally_label_id = item.start_frame, item.end_frame, None
            else:
                raise HTTPException(400, "source must be 'pass1_accepted' or 'user_drawn'")

            selection_id = db.new_id()
            con.execute(
                "INSERT INTO coaching_selections (id, video_id, start_frame, end_frame, source,"
                " status, rally_label_id, overlay_source, error_message, created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (selection_id, video_id, start_frame, end_frame, item.source, "pending",
                 rally_label_id, None, None, db.now()))
            created.append(selection_id)
    return {"video_id": video_id, "created": created}


@router.get("/rally-analysis/{video_id}/selections")
def list_selections(video_id: str):
    with db.connect() as con:
        rows = con.execute(
            "SELECT * FROM coaching_selections WHERE video_id=? ORDER BY created_at",
            (video_id,)).fetchall()
    return {"video_id": video_id, "selections": db.rows_to_dicts(rows)}


@router.post("/rally-analysis/{video_id}/selections/{selection_id}/process")
def process_selection(video_id: str, selection_id: str):
    """Enqueues Pass 2 for one selection. If it's a Pass 1-accepted rally and
    the normal 'pass2' overlay source already covers its exact range, skip
    reprocessing entirely (avoid wasted compute) and mark it ready
    immediately. Otherwise runs Pass 2 fresh under a selection-specific
    overlay source (see pipeline._build_do_pass2_range) — job kind is keyed
    on selection_id so two different selections on the same video never
    supersede each other in the queue (jobs.py's superseding logic keys on
    (video_id, kind))."""
    player_identities.require_confirmation(video_id)
    with db.connect() as con:
        sel = con.execute(
            "SELECT * FROM coaching_selections WHERE id=? AND video_id=?",
            (selection_id, video_id)).fetchone()
    if sel is None:
        raise HTTPException(404, "selection not found")

    if sel["source"] == "pass1_accepted":
        existing = overlays.read_range(video_id, "pass2", sel["start_frame"], sel["end_frame"])
        if covers_rally(existing, sel["start_frame"], sel["end_frame"]):
            with db.connect() as con:
                con.execute(
                    "UPDATE coaching_selections SET status='ready', overlay_source='pass2',"
                    " error_message=NULL WHERE id=?", (selection_id,))
            return {"video_id": video_id, "selection_id": selection_id, "status": "ready",
                    "reused_existing_pass2": True}

    overlay_source = f"pass2_range_{selection_id}"
    version, params = learned_params.get_latest()
    with db.connect() as con:
        con.execute(
            "UPDATE coaching_selections SET status='pending', overlay_source=?,"
            " error_message=NULL WHERE id=?", (overlay_source, selection_id))
    job_id = runner.submit(
        video_id, f"pass2_range_{selection_id}",
        pipeline._build_do_pass2_range(video_id, params, selection_id,
                                        sel["start_frame"], sel["end_frame"], overlay_source))
    return {"video_id": video_id, "selection_id": selection_id, "job_id": job_id,
            "status": "queued", "reused_existing_pass2": False}


@router.post("/rally-analysis/{video_id}/process-selections")
def process_selections(video_id: str):
    """Enqueues Pass 2 for every 'pending'/'failed' coaching_selections row on
    this video in ONE job (pipeline._build_do_pass2_selections), instead of
    the one-job-per-selection path above — a video with a dozen accepted
    rallies used to queue a dozen separate Pass 2 jobs.

    User-drawn selections get backfilled with a rally_labels row here (once,
    if missing) so contacts/coaching-report/readiness — all keyed off
    rally_labels — see them exactly like an accepted Pass 1 candidate.
    Tagged meta.user_drawn=True so refine/keep-drop (which grades Pass 1's
    OWN confidence in a candidate) skips them — see
    refine/io_loaders.load_pass1_windows."""
    # Before the user_drawn backfill: refusing here leaves no partial rows.
    player_identities.require_confirmation(video_id)
    with db.connect() as con:
        sels = db.rows_to_dicts(con.execute(
            "SELECT * FROM coaching_selections WHERE video_id=? AND status IN ('pending','failed')"
            " ORDER BY start_frame", (video_id,)).fetchall())
    if not sels:
        raise HTTPException(400, "no pending selections to process")

    with db.connect() as con:
        for s in sels:
            if s["source"] == "user_drawn" and not s["rally_label_id"]:
                rid = db.new_id()
                con.execute(
                    "INSERT INTO rally_labels (id, video_id, source, start_frame, end_frame, meta)"
                    " VALUES (?,?,?,?,?,?)",
                    (rid, video_id, "pass1", s["start_frame"], s["end_frame"],
                     db.dumps({"user_drawn": True})))
                con.execute("UPDATE coaching_selections SET rally_label_id=? WHERE id=?",
                            (rid, s["id"]))
                s["rally_label_id"] = rid

    if not RUN_PROCESSING:
        # Must not runner.submit on a UI-only container — that was running
        # Pass 2 on the Mac (CPU) while EC2 sat idle. Hand the selection
        # payloads to the worker via S3; cloud_ingest rebuilds the rows and
        # enqueues the real job there.
        cloud = pipeline.queue_pass2_on_cloud(video_id, {
            "mode": "selections",
            "selections": [
                {"id": s["id"], "source": s["source"],
                 "start_frame": s["start_frame"], "end_frame": s["end_frame"],
                 "rally_label_id": s["rally_label_id"]}
                for s in sels
            ],
        })
        with db.connect() as con:
            con.executemany(
                "UPDATE coaching_selections SET status='processing', error_message=NULL"
                " WHERE id=?", [(s["id"],) for s in sels])
        return {"video_id": video_id, "selection_ids": [s["id"] for s in sels], **cloud}

    version, params = learned_params.get_latest()
    job_id = runner.submit(video_id, "pass2",
                           pipeline._build_do_pass2_selections(video_id, params, sels))
    return {"video_id": video_id, "job_id": job_id,
            "selection_ids": [s["id"] for s in sels]}


@router.post("/rally-analysis/{video_id}/process-coverage-gaps")
def process_coverage_gaps(video_id: str):
    """Run Pass 2 only for full-video Pass 1 activity not covered by rally spans."""
    player_identities.require_confirmation(video_id)
    windows=pipeline._coverage_gap_windows(video_id)
    if not windows:
        return {"video_id":video_id,"status":"already_covered","windows":0}

    with db.connect() as con:
        active=con.execute(
            "SELECT id,status FROM jobs WHERE video_id=? AND kind='pass2_coverage'"
            " AND status IN ('queued','running') ORDER BY created_at DESC LIMIT 1",
            (video_id,)).fetchone()
    if active:
        return {"video_id":video_id,"job_id":active['id'],"status":active['status'],
                "windows":len(windows)}

    if not RUN_PROCESSING:
        cloud=pipeline.queue_pass2_on_cloud(video_id,{"mode":"coverage","windows":windows})
        return {"video_id":video_id,"status":"queued","windows":len(windows),**cloud}

    _version,params=learned_params.get_latest()
    params=pipeline._with_hw_overrides(params)
    job_id=runner.submit(video_id,"pass2_coverage",
        pipeline._build_do_pass2_coverage(video_id,params,windows))
    return {"video_id":video_id,"job_id":job_id,"status":"queued","windows":len(windows)}
