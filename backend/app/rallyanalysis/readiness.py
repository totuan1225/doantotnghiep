"""Pass 2 readiness gating (patch): nothing else in this package checked that
Pass 2 actually finished for a video, or that its overlay data still covers a
rally's CURRENT start/end frame. rally_labels can change after Pass 2 last
ran (segmentation is under active development on another branch), and
run_pass2 clears the pass2 overlay source at the start of its run — so a
rally can silently be analyzed against a stale or half-written overlay if
nothing checks (a) the most recent jobs row for this video's Pass 2, and
(b) that overlay coverage still reaches both ends of the rally's current
frame range.

Read-only against jobs, overlays, rally_labels — same read pattern the rest
of rallyanalysis/ uses. Writes nothing."""
from __future__ import annotations

import json

from .. import db
from ..cv.overlays import OverlayReader
from .active_play import is_supported_rally_span, trim_active_play_spans

# A rally's overlay coverage must reach within this many frames of both
# start_frame and end_frame to count as "still covers this rally" — Pass 2
# doesn't necessarily emit an entry for every single frame, so requiring
# exact edge frames would false-negative on healthy data.
COVERAGE_TOLERANCE_FRAMES = 15  # ~0.5s at 30fps

REASON_NOT_DONE = "pass2_not_done"
REASON_RUNNING = "pass2_running"
REASON_STALE = "overlay_stale"
REASON_READY = "ready"


def default_overlay_source(video_id: str) -> str:
    """Pass 2 overlays carry stable identity slots; prefer them, fall back to
    Pass 1 spot-check overlays if Pass 2 hasn't run."""
    with db.connect() as con:
        row = con.execute(
            "SELECT 1 FROM overlays WHERE video_id=? AND source='pass2' LIMIT 1",
            (video_id,)).fetchone()
    return "pass2" if row else "pass1"


def _refined_rallies(
    video_id: str,
    overlay_source: str = "pass2",
    reader: OverlayReader | None = None,
) -> list[dict] | None:
    """Active-play trimmed rallies from data/refine/<video_id>.json.

    None means missing/partial/zero-kept refine (X.06's Pass 1 fallback).
    [] means kept candidates were positively filtered as non-play; falling back
    to the raw windows here would resurrect the waiting intervals.
    """
    try:
        from ..refine.config import load_config, override_path
        from ..refine.refine import resolve_path

        cfg = load_config(override_path())
        path = resolve_path(cfg.out_dir) / f"{video_id}.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if data.get("partial"):
        return None

    records = data.get("records") or []
    kept = [
        r for r in records
        if r.get("verdict") == "rally"
        and r.get("refined_start_frame") is not None
        and r.get("refined_end_frame") is not None
    ]
    if not kept:
        return None

    with db.connect() as con:
        vrow = con.execute("SELECT fps FROM videos WHERE id=?", (video_id,)).fetchone()
        p1_rows = db.rows_to_dicts(con.execute(
            "SELECT id, start_frame, end_frame, meta FROM rally_labels"
            " WHERE video_id=? AND source='pass1'",
            (video_id,),
        ).fetchall())
    fps = float(vrow["fps"]) if vrow and vrow["fps"] else 30.0
    ov_reader = reader or OverlayReader(video_id, overlay_source)
    drawn_ids = {r["id"] for r in p1_rows if db.loads(r.get("meta"), {}).get("user_drawn")}
    from .refined_bounds import record_frame_limits, adjust_record_spans
    limits=record_frame_limits(kept,fps,drawn_ids)

    spans_by_wid: dict[str, list[tuple[int, int, bool]]] = {}
    order: list[str] = []
    for index,r in enumerate(kept):
        wid = str(r.get("pass1_window_id") or f"{r['pass1_start_frame']}:{r['pass1_end_frame']}")
        if wid not in spans_by_wid:
            spans_by_wid[wid] = []
            order.append(wid)
        sf,ef=limits[index]
        entries = ov_reader.read_range(sf, ef)
        live_score = None if wid in drawn_ids else (r.get("confidence") or {}).get("mean_p_live")
        # Keep each original ordinal even if an earlier automatic segment is
        # rejected, so existing contacts still refer to the same rally IDs.
        spans = [(a,b,b) for a,b in trim_active_play_spans(entries,sf,ef,fps)]
        if wid not in drawn_ids:
            spans = adjust_record_spans(r,spans,fps)
        spans_by_wid[wid].extend(
            (a, b, is_supported_rally_span(entries, a, b, fps, live_score))
            for a, b, _ in spans)

    out: list[dict] = []
    for wid in order:
        spans = sorted(spans_by_wid[wid])
        if len(spans) == 1:
            a, b, supported = spans[0]
            if supported:
                out.append({"id": wid, "window_id": wid, "source": "refined", "start_frame": a, "end_frame": b})
        else:
            for k, (a, b, supported) in enumerate(spans):
                if supported:
                    out.append({"id": f"{wid}_s{k}", "window_id": wid, "source": "refined", "start_frame": a, "end_frame": b})

    from .reviewed_spans import apply_reviews
    out = apply_reviews(out, p1_rows, context_reader=ov_reader)
    # Keep the public readiness contract unchanged; display cutoffs belong to API.
    counts = {}
    for label in p1_rows:
        meta = db.loads(label.get('meta'), {})
        reviews = meta.get('shot_count_reviews') if isinstance(meta, dict) else None
        if not isinstance(reviews, list):
            continue
        for review in reviews:
            if (isinstance(review, dict) and review.get('source') == 'human'
                    and all(type(review.get(k)) is int for k in ('start_frame', 'end_frame', 'shots'))
                    and review['shots'] >= 0):
                counts[label['id'], review['start_frame'], review['end_frame']] = review['shots']
    for r in out:
        count = counts.get((r['window_id'], r['start_frame'], r['end_frame']))
        if count is not None:
            r['confirmed_shots'] = count
    out = [{key: r[key] for key in ('id', 'source', 'start_frame', 'end_frame', 'confirmed_shots')
            if key in r} for r in out]

    for r in p1_rows:
        meta = db.loads(r.get("meta"), {})
        if isinstance(meta, dict) and meta.get("user_drawn"):
            out.append({
                "id": r["id"],
                "source": "pass1",
                "start_frame": r["start_frame"],
                "end_frame": r["end_frame"],
            })
    return sorted(out, key=lambda r: r["start_frame"])


def _get_rallies(
    video_id: str,
    overlay_source: str | None = None,
    reader: OverlayReader | None = None,
) -> list[dict]:
    """Human labels win when present (ground truth), else Pass 2, else
    active-play refined rallies, else Pass 1."""
    with db.connect() as con:
        rows = db.rows_to_dicts(con.execute(
            "SELECT id, source, start_frame, end_frame FROM rally_labels WHERE video_id=?",
            (video_id,)).fetchall())
    by_source: dict[str, list[dict]] = {"human": [], "pass2": [], "pass1": []}
    for r in rows:
        if r["source"] in by_source:
            by_source[r["source"]].append(r)
    for src in ("human", "pass2"):
        if by_source[src]:
            return sorted(by_source[src], key=lambda r: r["start_frame"])
    refined = _refined_rallies(
        video_id, overlay_source=overlay_source or "pass2", reader=reader
    )
    if refined is not None:
        return refined
    if by_source["pass1"]:
        return sorted(by_source["pass1"], key=lambda r: r["start_frame"])
    return []


def _latest_pass2_job_status(video_id: str) -> str | None:
    """Status of the MOST RECENT pass2 jobs row for this video, or None if no
    pass2 job has ever been submitted."""
    with db.connect() as con:
        row = con.execute(
            "SELECT status FROM jobs WHERE video_id=? AND kind='pass2'"
            " ORDER BY created_at DESC LIMIT 1",
            (video_id,)).fetchone()
    return row["status"] if row else None


def _pass2_ready_reason(video_id: str) -> str | None:
    """None if Pass 2 is done (ready so far, pending overlay-coverage check);
    otherwise the reason it isn't."""
    status = _latest_pass2_job_status(video_id)
    if status is None:
        return REASON_NOT_DONE
    if status == "running":
        return REASON_RUNNING
    if status != "done":
        return REASON_NOT_DONE
    return None


def covers_rally(entries: list[dict], start_frame: int, end_frame: int,
                  tolerance: int = COVERAGE_TOLERANCE_FRAMES) -> bool:
    """True if entries is non-empty and its frame coverage reaches within
    `tolerance` frames of both start_frame and end_frame."""
    if not entries:
        return False
    frames = [e["f"] for e in entries]
    lo, hi = min(frames), max(frames)
    return lo <= start_frame + tolerance and hi >= end_frame - tolerance


def get_analyzable_rallies(video_id: str, rally_source: str | None = None,
                            overlay_source: str | None = None,
                            reader: OverlayReader | None = None) -> list[dict]:
    """Rallies (id, start_frame, end_frame, ...) that are safe to analyze
    right now: Pass 2 done (not running/missing/errored) AND overlay
    coverage still reaches both ends of the rally's current frame range.
    Rallies failing either check are excluded entirely, not partially
    included."""
    overlay_source = overlay_source or default_overlay_source(video_id)
    ov_reader = reader or OverlayReader(video_id, overlay_source)
    if rally_source is not None:
        with db.connect() as con:
            rows = db.rows_to_dicts(con.execute(
                "SELECT id, start_frame, end_frame FROM rally_labels"
                " WHERE video_id=? AND source=? ORDER BY start_frame",
                (video_id, rally_source)).fetchall())
    else:
        rows = _get_rallies(video_id, overlay_source=overlay_source, reader=ov_reader)

    if _pass2_ready_reason(video_id) is not None:
        return []

    out = []
    for r in rows:
        entries = ov_reader.read_range(r["start_frame"], r["end_frame"])
        if covers_rally(entries, r["start_frame"], r["end_frame"]):
            out.append(r)
    return out


def readiness_report(video_id: str, overlay_source: str | None = None) -> dict:
    """{rally_id: {"ready": bool, "reason": "pass2_not_done"|"pass2_running"|
    "overlay_stale"|"ready"}} for every rally currently selected by
    _get_rallies (human > pass2 > pass1 override order)."""
    overlay_source = overlay_source or default_overlay_source(video_id)
    ov_reader = OverlayReader(video_id, overlay_source)
    rallies = _get_rallies(video_id, overlay_source=overlay_source, reader=ov_reader)
    pass2_reason = _pass2_ready_reason(video_id)

    report: dict[str, dict] = {}
    for r in rallies:
        if pass2_reason is not None:
            report[r["id"]] = {"ready": False, "reason": pass2_reason}
            continue
        entries = ov_reader.read_range(r["start_frame"], r["end_frame"])
        if covers_rally(entries, r["start_frame"], r["end_frame"]):
            report[r["id"]] = {"ready": True, "reason": REASON_READY}
        else:
            report[r["id"]] = {"ready": False, "reason": REASON_STALE}
    return report


if __name__ == "__main__":
    # ponytail self-check: coverage tolerance math, no DB.
    entries = [{"f": f} for f in range(100, 201)]
    assert covers_rally(entries, 100, 200) is True
    assert covers_rally(entries, 100, 250) is False   # far short of end_frame
    assert covers_rally(entries, 90, 200, tolerance=15) is True  # within tolerance
    assert covers_rally([], 100, 200) is False
    print("readiness self-check OK")
