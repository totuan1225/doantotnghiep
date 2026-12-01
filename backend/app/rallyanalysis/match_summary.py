"""Match-level scoreboard and tactical summary (X.13).

Read-only aggregation over analyzable active rallies (`readiness.get_analyzable_rallies`),
Pass 2 overlays (`world` ball track, `evt` bounces/hits, player `cxy` court positions),
and `contact_events`. Computes real match metrics without any LLM calls or persistence:
- Team rally wins (`Đội A` on far court side, `Đội B` on near court side)
- Total active rallies, total shots, average shots/rally, longest rally
- Match duration and main player distance covered in court meters
- Forward Pressure (%) and Finishing Ability (%)

Degrades honestly to `None` on sparse clips where ball trajectories or court
projections are missing, rather than fabricating placeholder values.
"""
from __future__ import annotations

import math

from .. import db
from ..cv import overlays
from ..cv.court import COURT_L, COURT_W, KITCHEN, NET_Y
from . import active_play
from .coaching import merge_singles_players
from .readiness import default_overlay_source, get_analyzable_rallies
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
    """Count distinct shots in a rally using net crossings (+ terminal hit) or contact clusters."""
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


def infer_rally_outcome(
    sub: list[dict],
    start_frame: int,
    end_frame: int,
    fps: float,
) -> tuple[str | None, str, int | None]:
    """Infer winning side ('far' | 'near' | None), outcome reason, and dead frame."""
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
            side = ev.get("side")
            if side not in ("near", "far"):
                w_before = next((p for p in reversed(w_pts) if p[0] <= f), None)
                side = ("near" if w_before[2] >= NET_Y else "far") if w_before else None
            if side not in ("near", "far"):
                continue
            opp = _opposite_side(side)
            if ev.get("in") is False:
                if _has_prior_in_bounce(evts, f, side, prior_win_f):
                    return opp, "winner_in_then_out", dead_f
                return side, "opponent_out", dead_f
            return opp, "double_bounce_winner", dead_f

    # 2. Fallback from the final confirmed ball position in court coordinates.
    if w_pts:
        f_last, lx, ly = w_pts[-1]
        side = "near" if ly >= NET_Y else "far"
        opp = _opposite_side(side)
        in_court = (-0.2 <= lx <= COURT_W + 0.2) and (-0.2 <= ly <= COURT_L + 0.2)
        if not in_court:
            if _has_prior_in_bounce(evts, f_last, side, prior_win_f, inclusive=True):
                return opp, "winner_exit", dead_f
            src = _approach_source_side(w_pts, f_last, safe_fps)
            if src == opp or src is None:
                return side, "opponent_exit_out", dead_f
            return opp, "self_exit_error", dead_f
        return opp, "in_court_dead_winner", dead_f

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
    """Fetch analyzable rallies, Pass 2 overlays, and contacts to build the match summary."""
    overlay_source = overlay_source or rally_source or default_overlay_source(video_id)
    reader = overlays.OverlayReader(video_id, overlay_source)
    rallies = get_analyzable_rallies(
        video_id, rally_source=rally_source, overlay_source=overlay_source, reader=reader
    )
    ready_rally_ids = {r["id"] for r in rallies}

    with db.connect() as con:
        vrow = con.execute(
            "SELECT fps, frame_count, match_type FROM videos WHERE id=?", (video_id,)
        ).fetchone()
        contacts = db.rows_to_dicts(
            con.execute(
                "SELECT * FROM contact_events WHERE video_id=? ORDER BY frame_idx",
                (video_id,),
            ).fetchall()
        )

    fps = float(vrow["fps"]) if vrow and vrow["fps"] else 30.0
    frame_count = int(vrow["frame_count"]) if vrow and vrow["frame_count"] else 0
    match_type = vrow["match_type"] if vrow else None
    contacts = [c for c in contacts if c["rally_id"] in ready_rally_ids]
    contacts = merge_singles_players(contacts, match_type)

    overlays_by_rally: dict[str, list[dict]] = {}
    for r in rallies:
        overlays_by_rally[str(r["id"])] = reader.read_range(
            int(r["start_frame"]), int(r["end_frame"])
        )

    summary = compute_match_summary(
        video_id=video_id,
        rallies=rallies,
        overlays_by_rally=overlays_by_rally,
        contacts=contacts,
        fps=fps,
        frame_count=frame_count,
        match_type=match_type,
    )
    summary.pop("_has_motion_series", None)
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
