"""Evidence-based public statistics and legacy diagnostic estimates.

Read-only aggregation over analyzable active rallies (`readiness.get_analyzable_rallies`),
Pass 2 overlays (`world` ball track, `evt` bounces/hits, player `cxy` court positions),
and `contact_events`. Computes real match metrics without any LLM calls or persistence:
- Team rally wins (`Đội A` on far court side, `Đội B` on near court side)
- Total active rallies, total shots, average shots/rally, longest rally
- Match duration and main player distance covered in court meters
- Forward Pressure (%) and Finishing Ability (%)

The public get_match_summary path uses metric_evidence: unknown is not zero,
processing complete is not metric verification, and wrist/crossing estimates
do not establish a total shot count. compute_match_summary is retained only for
diagnostics and legacy pure tests, not the API/export path (X.72).
"""
from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
import numpy as np

from .. import db
from ..cv import overlays
from ..cv.court import COURT_L, COURT_W, KITCHEN, NET_Y
from . import active_play
from .readiness import default_overlay_source, get_analyzable_rallies, _get_rallies
from .report_stats import forward_momentum_series
from .shot_context import position_samples as _position_samples

SHOT_DEBOUNCE_S = 0.35
CONTACT_CLUSTER_GAP_S = 0.45
POST_CROSSING_HIT_LAG_S = 0.25
POSITION_STRIDE_S = 0.20
MIN_STEP_M = 0.08
MAX_SPRINT_MPS = 7.5
KITCHEN_PRESSURE_DIST_M = 1.2
FORWARD_VEL_MIN_MPS = 0.35
KITCHEN_FINISH_DIST_M = 1.5
KITCHEN_FINISH_TAIL_S = 2.0


def _opposite_side(side: str) -> str:
    return "far" if side == "near" else "near"


def _kitchen_distance_m(y: float, team: str) -> float:
    """Signed distance (metres) from a player's own non-volley kitchen line."""
    if team == "near":
        return y - (NET_Y + KITCHEN)
    return (NET_Y - KITCHEN) - y


def _debounced_crossings(
    crossings: list[int],
    fps: float,
    min_gap_s: float = SHOT_DEBOUNCE_S,
) -> list[int]:
    """Suppress net-line bounce jitter by enforcing a minimum frame gap."""
    min_gap_f = max(1, int(round(min_gap_s * fps)))
    out: list[int] = []
    for f in sorted(crossings):
        if not out or (f - out[-1]) >= min_gap_f:
            out.append(f)
    return out


def _count_rally_shots(
    active_sub: list[dict],
    rally_contacts: list[dict],
    fps: float,
) -> int:
    """Diagnostic estimate only, never a verified public shot total."""
    active_sub = [e for e in active_sub if e.get('obs') is not False and not e.get('interp')]
    raw_cross, _ = active_play._confirmed_net_crossings(active_sub, fps)
    cross = _debounced_crossings(raw_cross, fps)
    if cross:
        min_hit_f = cross[-1] + int(round(POST_CROSSING_HIT_LAG_S * fps))
        has_post_hit = any(
            isinstance(e.get("evt"), dict)
            and e["evt"].get("kind") == "hit"
            and e.get("f") is not None
            and int(e["f"]) >= min_hit_f
            for e in active_sub
        )
        return len(cross) + (1 if has_post_hit else 0)

    if not rally_contacts:
        return 0
    gap_f = max(1, int(round(CONTACT_CLUSTER_GAP_S * fps)))
    clusters = 0
    last_f: int | None = None
    for cf in sorted(int(c["frame_idx"]) for c in rally_contacts if c.get("frame_idx") is not None):
        if last_f is None or (cf - last_f) > gap_f:
            clusters += 1
        last_f = cf
    return clusters


def _has_prior_in_bounce(
    evts: list[tuple[int, dict]],
    ref_frame: int,
    side: str,
    window_frames: int,
    inclusive: bool = False,
) -> bool:
    """True when an in-bounds bounce occurred on `side` shortly before `ref_frame`."""
    lo = ref_frame - window_frames
    for pf, pev in evts:
        if pf < lo or (pf > ref_frame if inclusive else pf >= ref_frame):
            continue
        if pev.get("kind") == "bounce" and pev.get("side") == side and pev.get("in") is True:
            return True
    return False


def _approach_source_side(
    w_pts: list[tuple[int, float, float]],
    ref_frame: int,
    fps: float,
) -> str | None:
    """Infer which court side the ball approached from before `ref_frame`."""
    lo = ref_frame - int(round(1.2 * fps))
    prev = [p for p in w_pts if lo <= p[0] < ref_frame]
    if len(prev) < 2:
        return None
    y_start, y_end = prev[0][2], prev[-1][2]
    if y_start < NET_Y - 0.5 and y_end > NET_Y:
        return "far"
    if y_start > NET_Y + 0.5 and y_end < NET_Y:
        return "near"
    return None


def _event_side(ev: dict, f: int, w_pts: list[tuple[int, float, float]]) -> str | None:
    side = ev.get("side")
    if side in ("near", "far"):
        return side
    w_before = next((p for p in reversed(w_pts) if p[0] <= f), None)
    if w_before is not None:
        return "near" if w_before[2] >= NET_Y else "far"
    return None


def _resolve_bounce_outcome(
    evts: list[tuple[int, dict]],
    f: int,
    ev: dict,
    w_pts: list[tuple[int, float, float]],
    prior_win_f: int,
    dead_f: int | None,
) -> tuple[str | None, str, int | None] | None:
    side = _event_side(ev, f, w_pts)
    if side not in ("near", "far"):
        return None
    opp = _opposite_side(side)
    if ev.get("in") is False:
        if _has_prior_in_bounce(evts, f, side, prior_win_f):
            return opp, "winner_in_then_out", dead_f
        return side, "opponent_out", dead_f
    return opp, "double_bounce_winner", dead_f


def infer_rally_outcome(
    sub: list[dict],
    start_frame: int,
    end_frame: int,
    fps: float,
) -> tuple[str | None, str, int | None]:
    """Infer winning side ('far' | 'near' | None), outcome reason, and dead frame."""
    sub = [e for e in sub if e.get('obs') is not False and not e.get('interp')]
    safe_fps = float(fps) if fps and fps > 0 else 30.0
    dead_f = active_play.find_rally_dead_frame(sub, start_frame, end_frame, safe_fps)
    cut_f = dead_f if dead_f is not None else end_frame

    evts: list[tuple[int, dict]] = []
    w_pts: list[tuple[int, float, float]] = []
    for e in sorted(sub, key=lambda item: int(item.get("f", 0))):
        raw_f = e.get("f")
        if raw_f is None:
            continue
        f = int(raw_f)
        if f > cut_f + 3:
            continue
        if isinstance(e.get("evt"), dict):
            evts.append((f, e["evt"]))
        wxy = active_play._world_xy(e)
        if wxy is not None:
            w_pts.append((f, wxy[0], wxy[1]))

    if not w_pts and not evts:
        return None, "no_ball_data", dead_f

    prior_win_f = int(round(1.5 * safe_fps))

    # 1. Exact bounce event at or within ±4 frames of the detected dead frame.
    if dead_f is not None:
        for f, ev in evts:
            if abs(f - dead_f) > 4 or ev.get("kind") != "bounce":
                continue
            resolved = _resolve_bounce_outcome(evts, f, ev, w_pts, prior_win_f, dead_f)
            if resolved is not None:
                return resolved

        # 2. Expanded window: last bounce within 0.4s before dead_f (tracker lag).
        lag_f = int(round(0.4 * safe_fps))
        for f, ev in reversed(evts):
            if ev.get("kind") != "bounce":
                continue
            if dead_f - lag_f <= f <= dead_f + 4:
                resolved = _resolve_bounce_outcome(evts, f, ev, w_pts, prior_win_f, dead_f)
                if resolved is not None:
                    return resolved

    # 3. Explicit terminal fault/out/net event near dead_f or end_frame.
    anchor_f = dead_f if dead_f is not None else end_frame
    term_win_f = int(round(0.5 * safe_fps))
    for f, ev in reversed(evts):
        kind = ev.get("kind")
        if kind in ("out", "net", "fault") and anchor_f - term_win_f <= f <= anchor_f + 4:
            side = _event_side(ev, f, w_pts)
            if side in ("near", "far"):
                return _opposite_side(side), f"opponent_{kind}", dead_f

    # 4. If dead_f was not detected, still accept a clear out-of-bounds bounce
    # within the final 1.0s of the rally.
    if dead_f is None:
        tail_win_f = int(round(1.0 * safe_fps))
        for f, ev in reversed(evts):
            if ev.get("kind") == "bounce" and ev.get("in") is False and f >= end_frame - tail_win_f:
                resolved = _resolve_bounce_outcome(evts, f, ev, w_pts, prior_win_f, dead_f)
                if resolved is not None:
                    return resolved

    # The final position can be an occlusion, an airborne exit or a carried
    # ball. None proves a point outcome; preserve unknown without a terminal.
    return None, "undetermined", dead_f


def _player_motion_metrics(
    samples: list[tuple[int, float, float, str | None]],
    fps: float,
) -> tuple[float, int, int, str]:
    """Compute distance covered (m), forward-pressure steps, total steps, and side."""
    if len(samples) < 2 or fps <= 0:
        inferred = next((t for _f, _x, _y, t in samples if t in ("near", "far")), None)
        if inferred is None and samples:
            inferred = "near" if samples[0][2] >= NET_Y else "far"
        return 0.0, 0, 0, inferred or "near"

    stride_f = max(1, int(round(POSITION_STRIDE_S * fps)))
    pts = [samples[0]]
    for s in samples[1:]:
        if s[0] - pts[-1][0] >= stride_f:
            pts.append(s)
    if pts[-1][0] != samples[-1][0]:
        pts.append(samples[-1])

    team = next((t for _f, _x, _y, t in samples if t in ("near", "far")), None)
    if team is None:
        team = "near" if samples[0][2] >= NET_Y else "far"

    dist = 0.0
    fp_steps = 0
    tot_steps = 0
    for (f0, x0, y0, _), (f1, x1, y1, _) in zip(pts, pts[1:]):
        dt = (f1 - f0) / fps
        if dt <= 0 or dt > 1.0:
            continue
        step = math.hypot(x1 - x0, y1 - y0)
        spd = step / dt
        if step >= MIN_STEP_M and spd <= MAX_SPRINT_MPS:
            dist += step

        mid_y = 0.5 * (y0 + y1)
        dist_k = _kitchen_distance_m(mid_y, team)
        fwd_v = (-(y1 - y0) / dt) if team == "near" else ((y1 - y0) / dt)
        tot_steps += 1
        if dist_k <= KITCHEN_PRESSURE_DIST_M or fwd_v >= FORWARD_VEL_MIN_MPS:
            fp_steps += 1

    return dist, fp_steps, tot_steps, team


def _infer_sample_team(samples: list[tuple[int, float, float, str | None]]) -> str:
    team = next((t for _f, _x, _y, t in samples if t in ("near", "far")), None)
    if team is not None:
        return team
    return "near" if samples[0][2] >= NET_Y else "far"


def _anchor_team_rosters(
    rallies: list[dict],
    overlays_by_rally: dict[str, list[dict]],
) -> tuple[set[int], set[int]]:
    """Anchor persistent Team A (initial far) and Team B (initial near) player
    IDs from the earliest rally with detected players on court."""
    team_a: set[int] = set()
    team_b: set[int] = set()
    for r in rallies:
        rid = str(r["id"])
        start_f, end_f = int(r["start_frame"]), int(r["end_frame"])
        sub = [
            e for e in overlays_by_rally.get(rid, [])
            if e.get("f") is not None and start_f <= int(e["f"]) <= end_f
        ]
        by_pid = _position_samples(sub)
        if not by_pid:
            continue
        for pid, samples in by_pid.items():
            side = _infer_sample_team(samples)
            if side == "far":
                team_a.add(int(pid))
            else:
                team_b.add(int(pid))
        if team_a and team_b:
            break
    return team_a, team_b


def compute_match_summary(
    video_id: str,
    rallies: list[dict],
    overlays_by_rally: dict[str, list[dict]],
    contacts: list[dict],
    fps: float,
    frame_count: int = 0,
    match_type: str | None = None,
) -> dict:
    """Pure aggregator producing the match summary dictionary (no DB calls)."""
    safe_fps = float(fps) if fps and fps > 0 else 30.0
    team_scores = {"team_a": 0, "team_b": 0}
    shots_per_rally: list[int] = []
    dists_by_p: dict[int, float] = {}
    fp_by_p: dict[int, list[int]] = {}
    team_counts: dict[int, dict[str, int]] = {}
    anchor_a, anchor_b = _anchor_team_rosters(rallies, overlays_by_rally)
    switched_sides = False

    determined_rallies = 0
    winner_finishes = 0
    kitchen_att_rallies = 0
    kitchen_win_hits = 0

    for r in rallies:
        rid = str(r["id"])
        start_f = int(r["start_frame"])
        end_f = int(r["end_frame"])
        raw_entries = overlays_by_rally.get(rid, [])
        sub = [
            e for e in raw_entries
            if e.get("f") is not None and start_f <= int(e["f"]) <= end_f
        ]

        winner, reason, dead_f = infer_rally_outcome(sub, start_f, end_f, safe_fps)
        cut_f = dead_f if dead_f is not None else end_f
        active_sub = [e for e in sub if int(e["f"]) <= cut_f + 3]

        r_contacts = [
            c for c in contacts
            if c.get("frame_idx") is not None and start_f <= int(c["frame_idx"]) <= cut_f
        ]
        shots_per_rally.append(_count_rally_shots(active_sub, r_contacts, safe_fps))

        by_pid = _position_samples(active_sub)
        rally_side_votes = {"team_a": {"far": 0, "near": 0}, "team_b": {"far": 0, "near": 0}}
        kitchen_end = {"far": False, "near": False}
        tail_lo = cut_f - int(round(KITCHEN_FINISH_TAIL_S * safe_fps))

        for pid, samples in by_pid.items():
            if not samples:
                continue
            d, fp_n, tot_n, side = _player_motion_metrics(samples, safe_fps)
            dists_by_p[pid] = dists_by_p.get(pid, 0.0) + d
            cur_fp = fp_by_p.get(pid)
            if cur_fp is None:
                fp_by_p[pid] = [fp_n, tot_n]
            else:
                cur_fp[0] += fp_n
                cur_fp[1] += tot_n

            # Preserve weighted side counts via forward-momentum sample length
            t_map = team_counts.setdefault(pid, {"far": 0, "near": 0})
            t_map[side] += len(samples)
            if int(pid) in anchor_a:
                rally_side_votes["team_a"][side] += len(samples)
            elif int(pid) in anchor_b:
                rally_side_votes["team_b"][side] += len(samples)

            # Reuse forward_momentum_series to confirm sample continuity wasn't needed?
            # Tail kitchen check: average own-kitchen distance over the last 2.0s.
            tail = [s for s in samples if s[0] >= tail_lo]
            if tail:
                avg_y = sum(s[2] for s in tail) / len(tail)
                if _kitchen_distance_m(avg_y, _infer_sample_team(samples)) <= KITCHEN_FINISH_DIST_M:
                    kitchen_end[side] = True

        # Map physical court half in this rally to persistent Team A / Team B.
        a_votes = rally_side_votes["team_a"]
        b_votes = rally_side_votes["team_b"]
        a_near = a_votes["near"] - a_votes["far"]
        b_far = b_votes["far"] - b_votes["near"]
        is_swapped_rally = (a_near + b_far) > 0
        if is_swapped_rally:
            switched_sides = True
        side_to_team = (
            {"far": "team_b", "near": "team_a"}
            if is_swapped_rally
            else {"far": "team_a", "near": "team_b"}
        )

        if winner is not None:
            team_scores[side_to_team[winner]] += 1
            determined_rallies += 1
            if "winner" in reason:
                winner_finishes += 1

        if winner is not None and (kitchen_end["far"] or kitchen_end["near"]):
            kitchen_att_rallies += 1
            if kitchen_end[winner]:
                kitchen_win_hits += 1

    if anchor_a or anchor_b:
        far_players = sorted(f"P{pid}" for pid in anchor_a)
        near_players = sorted(f"P{pid}" for pid in anchor_b)
    else:
        far_players = sorted(
            f"P{pid}" for pid, counts in team_counts.items() if counts["far"] >= counts["near"]
        )
        near_players = sorted(
            f"P{pid}" for pid, counts in team_counts.items() if counts["near"] > counts["far"]
        )

    total_rallies = len(rallies)
    total_shots = sum(shots_per_rally)
    avg_shots = round(total_shots / total_rallies, 1) if total_rallies > 0 else 0.0
    longest_rally_shots = max(shots_per_rally) if shots_per_rally else 0

    active_duration_s = round(
        sum(max(0, int(r["end_frame"]) - int(r["start_frame"])) for r in rallies) / safe_fps, 1
    )
    duration_seconds = round(frame_count / safe_fps, 1) if frame_count > 0 else active_duration_s

    primary_player_id: int | None = None
    primary_player_label: str | None = None
    primary_player_distance_m: float | None = None
    if dists_by_p:
        best_pid, best_dist = max(dists_by_p.items(), key=lambda kv: (kv[1], -kv[0]))
        if best_dist > 0:
            primary_player_id = int(best_pid)
            primary_player_label = f"P{best_pid}"
            primary_player_distance_m = round(best_dist, 1)

    tot_fp_steps = sum(v[0] for v in fp_by_p.values())
    tot_motion_steps = sum(v[1] for v in fp_by_p.values())
    forward_pressure_pct = (
        max(0, min(100, round(100.0 * tot_fp_steps / tot_motion_steps)))
        if tot_motion_steps > 0
        else None
    )

    finishing_ability_pct: int | None = None
    if determined_rallies > 0:
        winner_rate = 100.0 * winner_finishes / determined_rallies
        if kitchen_att_rallies > 0:
            kitchen_conv = 100.0 * kitchen_win_hits / kitchen_att_rallies
            finishing_ability_pct = max(0, min(100, round(0.5 * winner_rate + 0.5 * kitchen_conv)))
        else:
            finishing_ability_pct = max(0, min(100, round(winner_rate)))

    return {
        "video_id": video_id,
        "status": "analyzed",
        "match_type": match_type,
        "team_a": {
            "label": "Đội A",
            "side": "far",
            "players": far_players,
            "score": team_scores["team_a"] if determined_rallies > 0 else None,
        },
        "team_b": {
            "label": "Đội B",
            "side": "near",
            "players": near_players,
            "score": team_scores["team_b"] if determined_rallies > 0 else None,
        },
        "switched_sides": switched_sides,
        "total_rallies": total_rallies,
        "determined_rallies": determined_rallies,
        "total_shots": total_shots,
        "avg_shots_per_rally": avg_shots,
        "longest_rally_shots": longest_rally_shots,
        "duration_seconds": duration_seconds,
        "active_duration_seconds": active_duration_s,
        "primary_player_id": primary_player_id,
        "primary_player_label": primary_player_label,
        "primary_player_distance_m": primary_player_distance_m,
        "forward_pressure_pct": forward_pressure_pct,
        "finishing_ability_pct": finishing_ability_pct,
        "player_distances_m": {f"P{pid}": round(d, 1) for pid, d in sorted(dists_by_p.items())},
        # Keep forward_momentum_series referenced cleanly if callers inspect velocities later
        "_has_motion_series": bool(forward_momentum_series([], safe_fps) == []),
    }


def get_match_summary(
    video_id: str,
    rally_source: str | None = None,
    overlay_source: str | None = None,
) -> dict:
    """Public statistics: canonical spans and explicit measurement evidence."""
    overlay_source = overlay_source or rally_source or default_overlay_source(video_id)
    reader = overlays.OverlayReader(video_id, overlay_source)
    analyzable = get_analyzable_rallies(
        video_id, rally_source=rally_source, overlay_source=overlay_source, reader=reader
    )
    ready_ids = {r['id'] for r in analyzable}
    rallies = _get_rallies(video_id, overlay_source=overlay_source, reader=reader) if rally_source is None else analyzable

    with db.connect() as con:
        vrow = con.execute(
            "SELECT * FROM videos WHERE id=?", (video_id,)
        ).fetchone()

    fps = float(vrow["fps"]) if vrow and vrow["fps"] else 30.0
    frame_count = int(vrow["frame_count"]) if vrow and vrow["frame_count"] else 0
    match_type = vrow["match_type"] if vrow else None

    overlays_by_rally: dict[str, list[dict]] = {}
    for r in rallies:
        overlays_by_rally[str(r["id"])] = reader.read_range(
            int(r["start_frame"]), int(r["end_frame"])
        ) if r['id'] in ready_ids else []

    from .metric_evidence import canonical_context, calibration_quality, compute_evidence_summary
    from ..refine.io_loaders import load_homography
    video = dict(vrow) if vrow else dict(id=video_id, fps=fps, frame_count=frame_count, match_type=match_type)
    entries = sorted({e['f']:e for sub in overlays_by_rally.values() for e in sub}.values(), key=lambda e:e['f'])
    cutoffs, terminals = canonical_context(video_id, rallies, entries, fps, reader=reader)
    try:
        matrix = load_homography(video_id)
    except (ValueError, TypeError):
        matrix = None
    calibration = calibration_quality(video, matrix)
    if calibration.get('status')=='passed':
        from .image_terminals import far_net_dead_roll
        from ..refine.phase_geometry import geometry_for_video
        net=geometry_for_video(video,np.asarray(calibration.get('homography',matrix)))
        for rally in rallies:
            proof=far_net_dead_roll(overlays_by_rally.get(rally['id'],[]),rally['start_frame'],
                                    cutoffs[rally['id']],fps,net)
            if proof is not None:
                terminals.append(proof)
    from ..cv.overlays import OverlayReader
    from .rally_coverage import audit_rally_coverage
    pass1_entries = OverlayReader(video_id, 'pass1').read_range(0, max(0, frame_count - 1))
    checked_homography = calibration.get('homography') if calibration.get('status') == 'passed' else None
    coverage = audit_rally_coverage(rallies, pass1_entries, frame_count, fps,
                                    homography=checked_homography)
    review_intervals=[]
    for index,candidate in enumerate(coverage.get('candidates', [])):
        review_id=f"coverage_candidate_{index + 1}"
        candidate['review_id']=review_id
        review_intervals.append(dict(id=review_id,
            # Keep detector windows to the uncovered evidence cluster itself;
            # the wider UI window is padded and may overlap a selected rally.
            start_frame=candidate['first_crossing_frame'],
            end_frame=candidate['last_crossing_frame']))
    # Read through the actual clip end. Contact candidates in unassigned
    # activity are review-only and must never inflate rally shot totals.
    source_end=max(frame_count-1,max([r['end_frame'] for r in rallies]+[0]))
    source=reader.read_range(0,source_end)
    coverage_reader=overlays.OverlayReader(video_id,'pass2_coverage')
    coverage_source=coverage_reader.read_range(0,source_end)
    coverage_source_frames=sorted(entry['f'] for entry in coverage_source if type(entry.get('f')) is int)
    source_by_frame={entry['f']:entry for entry in source if type(entry.get('f')) is int}
    source_by_frame.update({entry['f']:entry for entry in coverage_source if type(entry.get('f')) is int})
    source=sorted(source_by_frame.values(),key=lambda entry:entry['f'])
    summary = compute_evidence_summary(video, rallies, overlays_by_rally, cutoffs, terminals,
        calibration,stroke_source=source,review_intervals=review_intervals)
    summary['processed_rallies'] = len(analyzable)
    with db.connect() as con:
        region_reviews = con.execute(
            "SELECT start_frame,end_frame,classification,confirmed_shots,note"
            " FROM coverage_region_reviews WHERE video_id=?", (video_id,)).fetchall()
    region_review_map = {(r['start_frame'], r['end_frame']): dict(r) for r in region_reviews}
    contacts_by_review={}
    for event in summary.pop('unassigned_contact_candidates', []):
        contacts_by_review.setdefault(event['review_id'], []).append(event)
    for candidate in coverage.get('candidates', []):
        candidate['contact_candidates']=contacts_by_review.get(candidate.get('review_id'), [])
        candidate['contact_candidate_count']=len(candidate['contact_candidates'])
        lo=bisect_left(coverage_source_frames,candidate['start_frame'])
        hi=bisect_right(coverage_source_frames,candidate['end_frame'])
        observed_frames=hi-lo
        expected_frames=max(1,candidate['end_frame']-candidate['start_frame']+1)
        candidate['pass2_observed_frames']=observed_frames
        candidate['pass2_frame_coverage']=round(observed_frames/expected_frames,3)
        candidate['pass2_status']=('processed' if observed_frames/expected_frames >= .8
                                   else 'partial' if observed_frames else 'not_processed')
        review = region_review_map.get((candidate['start_frame'], candidate['end_frame']))
        if review:
            candidate['manual_review'] = review
            candidate['status'] = 'confirmed_play' if review['classification'] == 'play' else 'excluded_non_play'
            for event in candidate['contact_candidates']:
                event['review_status'] = ('manually_confirmed' if review['classification'] == 'play'
                                          else 'excluded_non_play')
    candidate_list = coverage.get('candidates', [])
    reviewed_count = sum(c.get('manual_review') is not None for c in candidate_list)
    unreviewed_candidates = [c for c in candidate_list if not c.get('manual_review')]
    confirmed_gap_shots = sum(int(c['manual_review']['confirmed_shots'])
                              for c in candidate_list if c.get('manual_review'))
    if candidate_list and reviewed_count == len(candidate_list):
        coverage['status'] = 'reviewed'
    coverage['reviewed_candidate_count'] = reviewed_count
    coverage['unreviewed_candidate_count'] = len(unreviewed_candidates)
    coverage['confirmed_play_region_count'] = sum(
        c.get('manual_review', {}).get('classification') == 'play' for c in candidate_list)
    coverage['excluded_non_play_region_count'] = sum(
        c.get('manual_review', {}).get('classification') == 'non_play' for c in candidate_list)
    if confirmed_gap_shots:
        summary['total_shots'] = int(summary.get('total_shots') or 0) + confirmed_gap_shots
        total_rallies = int(summary.get('total_rallies') or 0)
        summary['avg_shots_per_rally'] = round(summary['total_shots'] / total_rallies, 1) if total_rallies else None
        shot_quality = summary['metric_quality']['shots']
        shot_quality['scope'] = 'selected_rally_spans_plus_human_reviewed_gap_shots'
        shot_quality['reason'] = 'human_confirmed_gap_shots_added'
        shot_quality['manual_confirmed_gap_shots'] = confirmed_gap_shots
        shot_quality['unassigned_activity_regions'] = len(unreviewed_candidates)
        shot_quality['unassigned_contact_candidates'] = sum(
            c.get('contact_candidate_count', 0) for c in unreviewed_candidates)
    if reviewed_count:
        summary['metric_quality']['shots']['reviewed_activity_regions'] = reviewed_count
    summary['rally_coverage'] = coverage
    summary['metric_quality']['outcomes']['rally_coverage'] = coverage['status']
    # A complete-looking winner list is not a final match score until the
    # full-video Pass 1 timeline has been checked for omitted rallies.
    score = summary.get('pickleball_score')
    with db.connect() as con:
        settings_row = con.execute(
            "SELECT mode,starting_server,server_number,start_score_a,start_score_b"
            " FROM pickleball_score_settings WHERE video_id=?", (video_id,),
        ).fetchone()
        reviews = con.execute(
            "SELECT rally_id,winner_team FROM gemini_score_reviews WHERE video_id=?", (video_id,),
        ).fetchall()
    review_map = {r['rally_id']: r['winner_team'] for r in reviews}
    existing_evidence = {str(o['rally_id']): o for o in summary.get('outcome_evidence', [])}
    for rally_id, winner in review_map.items():
        existing_evidence[str(rally_id)] = {
            'rally_id': str(rally_id), 'winner': winner,
            'source': 'human_reviewed_gemini_candidate',
        }
    summary['outcome_evidence'] = sorted(
        existing_evidence.values(),
        key=lambda o: next((i for i, r in enumerate(summary.get('rally_metrics', []))
                            if str(r.get('rally_id')) == str(o.get('rally_id'))), 10**9),
    )

    # Score is calculated in the backend from explicitly selected rules and
    # persisted human-reviewed outcomes. The browser may still show an
    # unpersisted preview while the user edits its score settings.
    from .pickleball_scoring import compute_pickleball_score
    settings = dict(settings_row) if settings_row else {
        'mode': 'side_out', 'starting_server': None, 'server_number': 2,
        'start_score_a': 0, 'start_score_b': 0,
    }
    winner_by_rally = {str(o['rally_id']): o.get('winner') for o in summary['outcome_evidence']}
    ordered_winners = [winner_by_rally.get(str(r.get('rally_id'))) for r in summary.get('rally_metrics', [])]
    pb_score = compute_pickleball_score(
        ordered_winners,
        initial_serving_team=settings['starting_server'] or 'team_a',
        match_type=match_type or 'doubles',
        initial_team_a_score=int(settings['start_score_a']),
        initial_team_b_score=int(settings['start_score_b']),
        initial_server_number=int(settings['server_number']),
        mode=settings['mode'],
    )
    starting_server_missing = settings['mode'] == 'side_out' and not settings['starting_server']
    clip_covered = coverage.get('status') == 'no_unassigned_activity_detected'
    score_status = pb_score.status
    if starting_server_missing:
        score_status = 'unknown'
    elif pb_score.status == 'verified' and not clip_covered:
        score_status = 'partial'
    summary['pickleball_score'] = {
        'team_a': None if starting_server_missing or pb_score.status == 'unknown' else pb_score.team_a_score,
        'team_b': None if starting_server_missing or pb_score.status == 'unknown' else pb_score.team_b_score,
        'serving_team': settings['starting_server'] if starting_server_missing else pb_score.serving_team,
        'server_number': pb_score.server_number,
        'status': score_status,
        'mode': settings['mode'],
        'determined_rallies': pb_score.determined_rallies,
        'total_rallies': pb_score.total_rallies,
        'settings_required': starting_server_missing,
        'coverage_complete': clip_covered,
    }
    summary['pickleball_score_settings'] = settings if settings_row else None
    return summary


if __name__ == "__main__":
    # Self-check without DB: shot debouncing, fallback contact clustering,
    # rally outcomes, motion/distance/Forward Pressure, and sparse degradation.
    assert _debounced_crossings([30, 34, 60, 90], 30.0) == [30, 60, 90]

    # 1. Double bounce on near side -> far ('Đội A') wins via double_bounce_winner
    fps_t = 30.0
    near_double = [
        {"f": 10, "world": [3.0, 2.0, None], "ball": [500, 200]},
        {"f": 12, "world": [3.0, 2.5, None], "ball": [500, 215]},
        {"f": 25, "world": [3.0, 9.0, None], "ball": [500, 420]},
        {"f": 28, "world": [3.0, 9.5, None], "ball": [500, 435], "evt": {"kind": "bounce", "side": "near", "in": True}},
        {"f": 45, "world": [3.0, 10.8, None], "ball": [500, 480], "evt": {"kind": "bounce", "side": "near", "in": True}},
    ]
    w_db, r_db, df_db = infer_rally_outcome(near_double, 0, 60, fps_t)
    assert w_db == "far" and r_db == "double_bounce_winner" and df_db == 45, (w_db, r_db, df_db)

    # 2. Immediate out bounce on far side without prior in-bounce -> far receives opponent's out -> far wins
    far_out = [
        {"f": 5, "world": [3.0, 10.0, None], "ball": [500, 450]},
        {"f": 7, "world": [3.0, 9.5, None], "ball": [500, 430]},
        {"f": 20, "world": [3.0, 3.0, None], "ball": [500, 240]},
        {"f": 35, "world": [3.0, -0.5, None], "ball": [500, 150], "evt": {"kind": "bounce", "side": "far", "in": False}},
    ]
    w_fo, r_fo, df_fo = infer_rally_outcome(far_out, 0, 50, fps_t)
    assert w_fo == "far" and r_fo == "opponent_out" and df_fo == 35, (w_fo, r_fo, df_fo)

    # 3. Prior IN bounce then bounced OUT -> winner_in_then_out for hitting team
    in_then_out = [
        {"f": 15, "world": [3.0, 3.0, None], "ball": [500, 240], "evt": {"kind": "bounce", "side": "far", "in": True}},
        {"f": 40, "world": [3.0, -0.4, None], "ball": [500, 150], "evt": {"kind": "bounce", "side": "far", "in": False}},
    ]
    w_ito, r_ito, _ = infer_rally_outcome(in_then_out, 0, 60, fps_t)
    assert w_ito == "near" and r_ito == "winner_in_then_out", (w_ito, r_ito)

    # 4. End-to-end pure compute_match_summary check (2 rallies)
    def _mk_player(pid: int, side: str, x: float, y: float) -> dict:
        return {"id": pid, "team": side, "cxy": [x, y], "box": [0, 0, 10, 20]}

    rally1_entries = [
        {"f": f, "world": [3.0, 2.0 + (f / 45.0) * 8.5, None], "ball": [500, 200 + f * 6],
         "players": [_mk_player(3, "far", 3.0, min(4.2, 1.0 + f * 0.08)), _mk_player(1, "near", 3.0, 12.0)]}
        for f in range(0, 46)
    ]
    rally1_entries[25]["evt"] = {"kind": "bounce", "side": "near", "in": True}
    rally1_entries[45]["evt"] = {"kind": "bounce", "side": "near", "in": True}
    # Add opposing direction first so net crossing counts >= 1 + final bounce winner
    rally1_entries[0]["world"] = [3.0, 10.0, None]
    rally1_entries[1]["world"] = [3.0, 9.6, None]
    rally1_entries[2]["world"] = [3.0, 2.2, None]
    rally1_entries[3]["world"] = [3.0, 2.5, None]
    rally1_entries[2]["ball"] = [500, 210]
    rally1_entries[3]["ball"] = [500, 220]

    rally2_entries = []  # sparse rally: falls back cleanly to contact clusters & returns no fake score
    summary = compute_match_summary(
        video_id="v_test",
        rallies=[{"id": "r1", "start_frame": 0, "end_frame": 50}, {"id": "r2", "start_frame": 100, "end_frame": 160}],
        overlays_by_rally={"r1": rally1_entries, "r2": rally2_entries},
        contacts=[{"frame_idx": 110}, {"frame_idx": 114}, {"frame_idx": 140}],
        fps=30.0,
        frame_count=180,
        match_type="singles",
    )
    assert summary["total_rallies"] == 2
    assert summary["determined_rallies"] == 1
    assert summary["team_a"]["score"] == 1 and summary["team_b"]["score"] == 0
    assert summary["total_shots"] >= 3 and summary["longest_rally_shots"] >= 2
    assert summary["primary_player_label"] == "P3" and summary["primary_player_distance_m"] > 2.0
    assert 0 <= summary["forward_pressure_pct"] <= 100
    assert 0 <= summary["finishing_ability_pct"] <= 100

    # 5. Totally empty/sparse match degrades honestly (scores & finishing = None)
    sparse = compute_match_summary("v_empty", [{"id": "r1", "start_frame": 0, "end_frame": 30}], {}, [], 30.0, 90, "singles")
    assert sparse["team_a"]["score"] is None and sparse["team_b"]["score"] is None
    assert sparse["finishing_ability_pct"] is None and sparse["primary_player_distance_m"] is None
    print("match_summary self-check OK")
