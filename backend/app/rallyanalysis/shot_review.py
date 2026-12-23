"""Human event review for exact, timeline-complete shot counts."""
from __future__ import annotations

import hashlib
import json
from collections import Counter

from .. import db

from .stroke_evidence import VERSION as DETECTOR_VERSION


def _digest(value) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def manual_event_id(frame: int, rally_id: str | None) -> str:
    return "manual-" + _digest([frame, rally_id])[:24]


def snapshot(summary: dict) -> tuple[str, list[dict]]:
    """Return an invalidation key and the current rally/gap event candidates."""
    events: list[dict] = []
    for rally in summary.get("rally_metrics", []):
        rally_id = str(rally.get("rally_id"))
        for event in rally.get("stroke_events", []):
            frame = int(event["frame"])
            player_id = event.get("player_id")
            source = str(event.get("source") or DETECTOR_VERSION)
            event_id = "det-" + _digest([rally_id, frame, player_id, source])[:24]
            events.append({
                "event_id": event_id, "frame": frame, "rally_id": rally_id,
                "player_id": player_id, "source": source,
                "evidence_score": event.get("evidence_score"), "scope": "rally",
                "review_reason": event.get("review_reason"),
            })
    coverage = summary.get("rally_coverage") or {}
    for region in coverage.get("candidates", []):
        region_id = str(region.get("review_id") or "")
        for event in region.get("contact_candidates", []):
            frame = int(event["frame"])
            player_id = event.get("player_id")
            source = str(event.get("source") or DETECTOR_VERSION)
            event_id = "gap-" + _digest([region_id, frame, player_id, source])[:24]
            events.append({
                "event_id": event_id, "frame": frame, "rally_id": None,
                "player_id": player_id, "source": source,
                "evidence_score": event.get("evidence_score"), "scope": "unassigned_activity",
                "region_id": region_id,
            })
        # Older region reviews stored a human-confirmed count, but no frame.
        # Keep those explicitly identified as legacy evidence until a reviewer
        # can replace them with frame-specific events.
        manual = region.get("manual_review") or {}
        for index in range(int(manual.get("confirmed_shots") or 0)):
            event_id = "legacy-gap-" + _digest([region_id, index])[:24]
            events.append({
                "event_id": event_id, "frame": None, "rally_id": None,
                "player_id": None, "source": "legacy_region_count",
                "evidence_score": None, "scope": "unassigned_activity",
                "region_id": region_id, "legacy_confirmed": True,
            })
    events.sort(key=lambda item: (item["frame"] is None, item["frame"] or 0, item["event_id"]))
    identity = {
        "detector": DETECTOR_VERSION,
        "events": [(e["event_id"], e["frame"], e["rally_id"], e["scope"]) for e in events],
        "rallies": [(str(r.get("rally_id")), r.get("start_frame"), r.get("end_frame"), r.get("confirmed_shots"))
                    for r in summary.get("rally_metrics", [])],
        "coverage": [(c.get("review_id"), c.get("first_crossing_frame"),
                      c.get("last_crossing_frame"), c.get("pass2_status"))
                     for c in coverage.get("candidates", [])],
    }
    return _digest(identity), events


def review_state(video_id: str, summary: dict) -> dict:
    current_snapshot, events = snapshot(summary)
    with db.connect() as con:
        rows = con.execute(
            "SELECT event_id,frame,rally_id,verdict,note,reviewed_by,updated_at"
            " FROM shot_event_reviews WHERE video_id=? AND snapshot=?",
            (video_id, current_snapshot),
        ).fetchall()
        completion = con.execute(
            "SELECT timeline_complete,reviewed_by,updated_at FROM shot_review_completions"
            " WHERE video_id=? AND snapshot=?", (video_id, current_snapshot),
        ).fetchone()
    saved = {row["event_id"]: dict(row) for row in rows}
    for event in events:
        event["review"] = ({"verdict": "confirmed", "legacy": True}
                            if event.get("legacy_confirmed") else saved.get(event["event_id"]))
    candidate_ids = {e["event_id"] for e in events if not e.get("legacy_confirmed")}
    for event_id, row in saved.items():
        if row["verdict"] == "added" and event_id not in {e["event_id"] for e in events}:
            events.append({
                "event_id": event_id, "frame": row["frame"], "rally_id": row["rally_id"],
                "player_id": None, "source": "human_added", "evidence_score": None,
                "scope": "manual_added", "review": row,
            })
    reviewed_ids = {event_id for event_id in candidate_ids if event_id in saved}
    all_candidates_reviewed = reviewed_ids == candidate_ids
    coverage_candidates = (summary.get("rally_coverage") or {}).get("candidates", [])
    all_activity_regions_reviewed = all(c.get("manual_review") is not None for c in coverage_candidates)
    timeline_complete = bool(completion and completion["timeline_complete"])
    counted = Counter(e['rally_id'] for e in events
                      if (e.get('review') or {}).get('verdict') in ('confirmed', 'added'))
    counts_agree = all(counted[str(r['rally_id'])] == r['confirmed_shots']
                       for r in summary.get('rally_metrics', []) if 'confirmed_shots' in r)
    verified = timeline_complete and all_candidates_reviewed and all_activity_regions_reviewed and counts_agree
    confirmed = sum(
        1 for event in events
        if ((event.get("legacy_confirmed") and not event.get("review")) or
            (event.get("review") or {}).get("verdict") in ("confirmed", "added"))
    )
    state = {
        "status": "verified" if verified else "review_required",
        "snapshot": current_snapshot,
        "candidate_count": len(candidate_ids),
        "reviewed_candidate_count": len(reviewed_ids),
        "unreviewed_candidate_count": len(candidate_ids - reviewed_ids),
        "timeline_complete": timeline_complete,
        "all_activity_regions_reviewed": all_activity_regions_reviewed,
        "exact_total_shots": confirmed if verified else None,
        "reviewed_by": completion["reviewed_by"] if completion else None,
        "updated_at": completion["updated_at"] if completion else None,
    }
    return {"state": state, "events": events, "snapshot": current_snapshot}


def attach_to_summary(video_id: str, summary: dict) -> dict:
    review = review_state(video_id, summary)
    summary["shot_review"] = {"status": review["state"]["status"],
                              "snapshot": review["snapshot"],
                              "candidate_count": review["state"]["candidate_count"],
                              "reviewed_candidate_count": review["state"]["reviewed_candidate_count"],
                              "unreviewed_candidate_count": review["state"]["unreviewed_candidate_count"],
                              "timeline_complete": review["state"]["timeline_complete"],
                              "exact_total_shots": review["state"]["exact_total_shots"]}
    if review["state"]["status"] == "verified":
        accepted = [e for e in review["events"] if
                    (e.get("legacy_confirmed") and not e.get("review")) or
                    (e.get("review") or {}).get("verdict") in ("confirmed", "added")]
        total = len(accepted)
        counts: dict[str, int] = {}
        for event in accepted:
            if event.get("rally_id") is not None:
                key = str(event["rally_id"])
                counts[key] = counts.get(key, 0) + 1
        per_rally = summary.get("rally_metrics", [])
        for row in per_rally:
            row["shot_count"] = row["detected_shots"] = counts.get(str(row.get("rally_id")), 0)
            row["shot_status"] = "verified"
        summary["total_shots"] = total
        rally_count = int(summary.get("total_rallies") or 0)
        summary["avg_shots_per_rally"] = round(total / rally_count, 1) if rally_count else None
        summary["longest_rally_shots"] = max(counts.values(), default=0) if rally_count else None
        quality = summary.get("metric_quality", {}).get("shots", {})
        quality.update(status="verified", source="human_event_review",
                       reason="all_candidates_and_full_timeline_reviewed",
                       scope="full_video")
    return summary

