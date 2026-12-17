"""Export statistics with measurement quality and separate pose candidates.

Does NOT include fake tournament or external metadata (no Aura Sports, no Bảng F).
Captures real video specs, court calibration, match type, rallies, contact events,
player kinematics, and AI coaching feedbacks.
"""
from __future__ import annotations

import datetime
import json
import logging
from typing import Any

from . import db
from .rallyanalysis.match_summary import get_match_summary
from .rallyanalysis.readiness import get_analyzable_rallies

log = logging.getLogger("match_export")


def build_isports_match_json(video_id: str, host_base_url: str = "") -> dict[str, Any]:
    """Builds an authentic, comprehensive match export JSON directly from PickleIQ's database."""
    with db.connect() as con:
        vrow = con.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()
        if not vrow:
            raise ValueError(f"Video {video_id} not found")

        video = dict(vrow)
        fps = float(video.get("fps") or 30.0)
        frame_count = int(video.get("frame_count") or 0)
        duration_sec = round(frame_count / fps, 3) if fps > 0 else 0.0

        # Contact events
        contact_rows = con.execute(
            "SELECT * FROM contact_events WHERE video_id=? ORDER BY frame_idx ASC",
            (video_id,)
        ).fetchall()
        all_contacts = [dict(r) for r in contact_rows]

        # Coaching report if generated
        coaching_row = con.execute(
            "SELECT tips_json FROM coaching_reports WHERE video_id=?",
            (video_id,)
        ).fetchone()
        coaching_tips = []
        if coaching_row and coaching_row["tips_json"]:
            try:
                coaching_tips = json.loads(coaching_row["tips_json"])
            except Exception:
                coaching_tips = []

    # Group contacts by rally_id
    contacts_by_rally: dict[str, list[dict]] = {}
    player_shot_counts: dict[str, int] = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    for c in all_contacts:
        rid = c.get("rally_id")
        if rid:
            contacts_by_rally.setdefault(rid, []).append(c)
        pid = c.get("player_id")
        p_label = f"P{pid}" if pid else "P1"
        if p_label in player_shot_counts:
            player_shot_counts[p_label] += 1

    # Fetch real match summary from PickleIQ
    try:
        summary = get_match_summary(video_id)
    except Exception as exc:
        log.warning("get_match_summary failed for %s: %s", video_id, exc)
        summary = {}

    team_near = summary.get("team_b") or {}  # Team Near
    team_far = summary.get("team_a") or {}   # Team Far

    analyzable_rallies = get_analyzable_rallies(video_id)
    if 'rally_metrics' in summary:
        analyzable_rallies = [dict(id=r['rally_id'],start_frame=r['start_frame'],
                                  end_frame=r['end_frame'],metric_quality=r)
                              for r in summary['rally_metrics']]
    rally_count = len(analyzable_rallies)

    base = host_base_url.rstrip("/") if host_base_url else ""
    up_ts = video.get("uploaded_at") or db.now()
    if isinstance(up_ts, (int, float)):
        created_at_str = datetime.datetime.fromtimestamp(up_ts, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    else:
        created_at_str = str(up_ts)

    # Build real rallies & shots
    rallies_payload = []
    for r_idx, r in enumerate(analyzable_rallies):
        rid = r.get("id") or f"r{r_idx}"
        sf = int(r.get("start_frame") or 0)
        ef = int(r.get("end_frame") or 0)
        start_time_s = round(sf / fps, 3)
        end_time_s = round(ef / fps, 3)

        rally_contacts = contacts_by_rally.get(rid, [])
        shots_payload = []
        for s_idx, c in enumerate(rally_contacts):
            pid_raw = c.get("player_id") or 1
            p_label = f"P{pid_raw}"
            c_time_s = round(float(c.get("timestamp_s") or (c.get("frame_idx", 0) / fps)), 3)
            side = c.get("shot_side")
            stroke_type = "forehand" if side == "right" else "backhand" if side == "left" else None
            conf = round(float(c['confidence']), 3) if c.get('confidence') is not None else None

            shot_item = {
                "verificationStatus": "unverified",
                "evidenceSource": "wrist_speed_peak",
                "shotIndex": s_idx,
                "player": p_label,
                "team": c.get("team") or ("near" if pid_raw in (1, 2) else "far"),
                "frame": c.get("frame_idx"),
                "timestampSec": c_time_s,
                "strokeType": stroke_type,
                "strokeSide": side,
                "isServe": bool(c.get("is_serve")),
                "courtCoordinatesMetres": {
                    "x": round(float(c.get("court_x") or 0.0), 2),
                    "y": round(float(c.get("court_y") or 0.0), 2),
                },
                "confidence": conf,
            }
            shots_payload.append(shot_item)

        rallies_payload.append({
            "metricQuality": r.get('metric_quality'),
            "rallyId": r_idx + 1,
            "startFrame": sf,
            "endFrame": ef,
            "startTimeSec": start_time_s,
            "endTimeSec": end_time_s,
            "durationSec": round(end_time_s - start_time_s, 3),
            "shotCount": None,
            "shots": [],
            "contactCandidateCount": len(shots_payload),
            "contactCandidates": shots_payload,
        })

    # Player metrics
    player_distances = summary.get("player_distances_m") or {}
    fwd_pressure = summary.get("forward_pressure_pct")
    fin_ability = summary.get("finishing_ability_pct")

    players_payload = {}
    for p_label in ["P1", "P2", "P3", "P4"]:
        dist = player_distances.get(p_label)
        team_side = "near" if p_label in ("P1", "P2") else "far"
        players_payload[p_label] = {
            "player": p_label,
            "team": team_side,
            "distanceCoveredMeters": round(dist, 1) if dist is not None else None,
            "totalShots": None,
            "contactCandidateCount": player_shot_counts.get(p_label, 0),
            "forwardPressurePct": fwd_pressure,
            "finishingAbilityPct": fin_ability,
        }

    # Authentic PickleIQ JSON Export
    return {
        "system": "PickleIQ AI Video Analytics",
        "version": "2.1",
        "video": {
            "id": video["id"],
            "filename": video.get("filename") or f"video_{video_id[:8]}.mp4",
            "matchType": video.get("match_type") or "doubles",
            "coachingFocus": video.get("coaching_focus") or "positioning",
            "analyzedAt": created_at_str,
            "status": summary.get('status', 'needs_review'),
            "specs": {
                "fps": round(fps, 2),
                "resolution": f"{video.get('width', 1920)}x{video.get('height', 1080)}",
                "frameCount": frame_count,
                "durationSeconds": duration_sec,
            },
            "streamUrl": f"{base}/api/videos/{video_id}/stream",
            "thumbnailUrl": f"{base}/api/videos/{video_id}/thumbnail",
        },
        "court": {
            "standard": "USA Pickleball",
            "dimensionsMetres": "13.41 x 6.10",
            "nonVolleyZoneKitchenMetres": 2.13,
            "calibrationStatus": ((summary.get('metric_quality') or {}).get('calibration') or {}).get('status','unknown'),
        },
        "matchSummary": {
            "totalRallies": summary.get('total_rallies',rally_count),
            "processedRallies": summary.get('processed_rallies'),
            "totalShots": summary.get('total_shots'),
            "metricQuality": summary.get('metric_quality'),
            "rallyCoverage": summary.get('rally_coverage'),
            "scoreKind": summary.get('score_kind','unknown'),
            "determinedRallies": summary.get('determined_rallies',0),
            "outcomeEvidence": summary.get('outcome_evidence',[]),
            "pickleballScore": summary.get('pickleball_score'),
            "pickleballScoreSettings": summary.get('pickleball_score_settings'),
            "teamNear": {
                "label": "Đội Sân Gần (Near)",
                "color": "Green (#3fa34d)",
                "players": ["P1", "P2"],
                "score": team_near.get("score"),
            },
            "teamFar": {
                "label": "Đội Sân Xa (Far)",
                "color": "Orange (#f0883e)",
                "players": ["P3", "P4"],
                "score": team_far.get("score"),
            },
            "tacticalHighlights": {
                "forwardPressurePct": fwd_pressure,
                "finishingAbilityPct": fin_ability,
            },
            "playerMetrics": players_payload,
        },
        "rallies": rallies_payload,
        "coachingFeedback": coaching_tips,
    }
