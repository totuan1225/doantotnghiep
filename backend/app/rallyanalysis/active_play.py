"""Active-play span trimmer over Pass 2 overlay entries.

Pure, DB-free helper that tightens a rally window `[start_frame, end_frame]`
to only the span(s) where the confirmed ball (`world` court position) is
actively inside the playing court, stripping pre-serve waiting/bouncing behind
the baseline and post-rally ball-retrieval dead time.
"""
from __future__ import annotations

import math

from ..cv.court import COURT_L, COURT_W

IN_PLAY_MARGIN_X_M = 0.5
IN_PLAY_MARGIN_Y_M = 0.0
LEAD_IN_S = 0.6
TAIL_OUT_S = 0.5
DEAD_GAP_SPLIT_S = 3.5
MIN_ACTIVE_RUN_S = 1.5
MIN_WORLD_POINTS = 5
TRACKLET_GAP_S = 0.5
MIN_TRACKLET_POINTS = 4
MIN_BLIP_DISPLACEMENT_M = 1.5
NET_CROSS_MARGIN_M = 0.4
NET_Y = COURT_L / 2.0
DEAD_PLAY_TAIL_S = 0.35
MIN_DEAD_AFTER_START_S = 1.0
OUT_EXIT_MARGIN_X_M = 0.45
OUT_EXIT_MARGIN_Y_M = 0.2
FAULT_PREFER_WINDOW_S = 0.8
# A weak live-classifier score needs independent evidence before a one-sided
# ball-retrieval interval can become a user-facing rally. Strong/unknown scores
# and missing observations remain conservative (keep, rather than invent a cut).
WEAK_LIVE_SCORE = 0.60
MIN_LIVE_OBSERVATIONS = 12


def _observed_ball_entries(entries: list[dict], start: int, end: int) -> list[dict]:
    """Real observations only; interpolated world/ball paths cannot prove play."""
    observed = {}
    for entry in entries:
        f = entry.get("f")
        if f is None or not start <= int(f) <= end:
            continue
        if entry.get("obs") is False or entry.get("interp"):
            continue
        if _world_xy(entry) is None or _ball_px(entry) is None:
            continue
        ball = entry["ball"]
        if len(ball) > 3 and isinstance(ball[3], (int, float)) and ball[3] <= 0:
            continue
        observed[int(f)] = entry
    return [observed[f] for f in sorted(observed)]


def _observed_live_evidence(entries: list[dict], start: int, end: int,
                            fps: float) -> bool | None:
    """True=flight/serve attempt; False=one-sided waiting; None=not enough data.

    This is deliberately a narrow rejection: enough real ball samples over at
    least one second, all on one side, without a flight across the net or a
    baseline strike followed by a witnessed fault/landing. No tracking is not
    evidence of dead play. A real short serve into the net must also survive.
    """
    observed = _observed_ball_entries(entries, start, end)
    if (len(observed) < MIN_LIVE_OBSERVATIONS
            or observed[-1]["f"] - observed[0]["f"] < fps):
        return None
    if _confirmed_net_crossings(observed, fps)[0]:
        return True
    sides = {1 if _world_xy(e)[1] > NET_Y else -1 for e in observed}
    if len(sides) > 1:
        # Discontinuous/occluded flight: cannot confidently call it waiting.
        return None

    # A serve fault can end on the server's side without crossing the net.
    # Require observed travel from a baseline hit before a later bounce, not
    # a pickup bounce followed by a stationary detector "hit".
    for hit in observed:
        event = hit.get("evt") or {}
        if event.get("kind") != "hit":
            continue
        xy, px = _world_xy(hit), _ball_px(hit)
        side = 1 if xy[1] > NET_Y else -1
        if (side == -1 and xy[1] > 1.5) or (side == 1 and xy[1] < COURT_L - 1.5):
            continue
        after = [e for e in observed if 0 < e["f"] - hit["f"] <= 2.5 * fps]
        for bounce in after:
            if (bounce.get("evt") or {}).get("kind") != "bounce":
                continue
            if bounce["f"] - hit["f"] < 0.15 * fps:
                continue
            flight = [e for e in after if e["f"] <= bounce["f"]]
            if any((xy[1] - _world_xy(e)[1]) * side >= 1.0
                   and math.dist(px, _ball_px(e)) >= 18.0 for e in flight):
                return True
    return False


def is_supported_rally_span(entries: list[dict], start: int, end: int, fps: float,
                             mean_p_live: float | None = None) -> bool:
    """Reject only weak automatic candidates with positive waiting evidence."""
    return not (mean_p_live is not None and math.isfinite(mean_p_live)
                and mean_p_live < WEAK_LIVE_SCORE
                and _observed_live_evidence(entries, start, end, fps) is False)


def _is_in_court_xy(
    x: float,
    y: float,
    mx: float = IN_PLAY_MARGIN_X_M,
    my: float = IN_PLAY_MARGIN_Y_M,
) -> bool:
    """True when court-plane point `(x, y)` lies inside court bounds + margin."""
    return (-mx <= x <= COURT_W + mx) and (-my <= y <= COURT_L + my)


def _world_xy(entry: dict) -> tuple[float, float] | None:
    """Extract finite `(x, y)` court coordinates from an overlay entry."""
    world = entry.get("world")
    if not isinstance(world, (list, tuple)) or len(world) < 2:
        return None
    cx, cy = world[0], world[1]
    if cx is None or cy is None:
        return None
    try:
        fx, fy = float(cx), float(cy)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(fx) and math.isfinite(fy)):
        return None
    return fx, fy


def _ball_px(entry: dict) -> tuple[float, float] | None:
    """Extract finite `(x, y)` image coordinates from an overlay entry."""
    ball = entry.get("ball")
    if not isinstance(ball, (list, tuple)) or len(ball) < 2:
        return None
    bx, by = ball[0], ball[1]
    if bx is None or by is None:
        return None
    try:
        fx, fy = float(bx), float(by)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(fx) and math.isfinite(fy)):
        return None
    return fx, fy


def _in_play_world_point(entry: dict) -> bool:
    """True when entry carries a finite court-plane `world` ball position
    inside the playing court (+ lateral margin, strict baseline Y bounds)."""
    xy = _world_xy(entry)
    if xy is None:
        return False
    return _is_in_court_xy(xy[0], xy[1], IN_PLAY_MARGIN_X_M, IN_PLAY_MARGIN_Y_M)


def _count_net_crossings(run: list[tuple[int, float, float]]) -> int:
    """Count transitions between near and far court sides across a world track."""
    crosses = 0
    last_side = 0
    for _f, _x, y in run:
        if y < NET_Y - NET_CROSS_MARGIN_M:
            side = -1
        elif y > NET_Y + NET_CROSS_MARGIN_M:
            side = 1
        else:
            continue
        if last_side != 0 and side != last_side:
            crosses += 1
        last_side = side
    return crosses


def _confirmed_net_crossings(sub: list[dict], fps: float) -> tuple[list[int], bool]:
    """Identify confirmed net-crossing frames requiring >= 2 observed ball points on each side."""
    pts: list[tuple[int, float, float, float, float]] = []
    for e in sub:
        raw_f = e.get("f")
        if raw_f is None:
            continue
        wxy = _world_xy(e)
        bxy = _ball_px(e)
        if wxy is None or bxy is None:
            continue
        if not _is_in_court_xy(wxy[0], wxy[1], mx=0.6, my=0.5):
            continue
        pts.append((int(raw_f), wxy[0], wxy[1], bxy[0], bxy[1]))
    pts.sort(key=lambda t: t[0])

    near_ys = [p[4] for p in pts if p[2] > NET_Y + 0.5]
    far_ys = [p[4] for p in pts if p[2] < NET_Y - 0.5]
    near_larger_by = (
        (sum(near_ys) / len(near_ys)) >= (sum(far_ys) / len(far_ys))
        if (near_ys and far_ys)
        else True
    )

    crossings: list[int] = []
    committed_side = 0
    committed_pt: tuple[int, float, float, float, float] | None = None
    pending_side = 0
    pending_pts: list[tuple[int, float, float, float, float]] = []

    for pt in pts:
        _f, _x, y, _bx, _by = pt
        if y < NET_Y - NET_CROSS_MARGIN_M:
            side = -1
        elif y > NET_Y + NET_CROSS_MARGIN_M:
            side = 1
        else:
            continue

        if committed_side == 0:
            pending_pts = pending_pts + [pt] if side == pending_side else [pt]
            pending_side = side
            if len(pending_pts) >= 2:
                committed_side = side
                committed_pt = pending_pts[-1]
                pending_side = 0
                pending_pts = []
        elif side == committed_side:
            committed_pt = pt
            pending_side = 0
            pending_pts = []
        else:
            pending_pts = pending_pts + [pt] if side == pending_side else [pt]
            pending_side = side
            if len(pending_pts) >= 2 and committed_pt is not None:
                first_new = pending_pts[0]
                dt = (first_new[0] - committed_pt[0]) / fps
                dy = abs(first_new[2] - committed_pt[2])
                dby = first_new[4] - committed_pt[4]
                expected_sign = (1 if side == 1 else -1) * (1 if near_larger_by else -1)
                b_disp = math.hypot(first_new[3] - committed_pt[3], dby)
                if dy >= 1.0 and b_disp >= 18.0 and dt <= 3.0 and (dby * expected_sign) >= -15.0:
                    crossings.append(first_new[0])
                committed_side = side
                committed_pt = pending_pts[-1]
                pending_side = 0
                pending_pts = []

    return crossings, near_larger_by


def _terminal_rejected(event: dict) -> bool:
    evidence = event.get('terminal_evidence')
    return isinstance(evidence, dict) and evidence.get('version') == 1 and evidence.get('valid') is False


def find_rally_dead_frame(
    entries: list[dict],
    start_frame: int,
    end_frame: int,
    fps: float = 30.0,
    *, explicit_only: bool = False,
) -> int | None:
    """Return the frame when a rally visibly fails (double bounce, out bounce, dead roll, or exit)."""
    safe_fps = float(fps) if fps and fps > 0 else 30.0
    sub = sorted(
        (e for e in entries if e.get("f") is not None and start_frame <= int(e["f"]) <= end_frame),
        key=lambda e: int(e["f"]),
    )
    if not sub:
        return None

    cross_frames, near_larger_by = _confirmed_net_crossings(sub, safe_fps)
    by_f = {int(e["f"]): e for e in sub}

    def crossings_after(f: int) -> int:
        cutoff = f + int(round(0.15 * safe_fps))
        return sum(1 for cf in cross_frames if cf > cutoff)

    evts = [(int(e["f"]), e["evt"]) for e in sub if isinstance(e.get("evt"), dict)
            and not _terminal_rejected(e['evt'])]
    fault_cands: list[int] = []
    heuristic_cands: list[int] = []

    # 1. Double bounce on same side without intervening hit or deep opposite-side crossing.
    last_bounce: tuple[int, str | None] | None = None
    for f, ev in evts:
        kind = ev.get("kind")
        side = ev.get("side")
        if kind == "hit":
            last_bounce = None
        elif kind == "bounce":
            if last_bounce is not None and side and last_bounce[1] == side:
                dt = (f - last_bounce[0]) / safe_fps
                deep_opp = False
                for mf in range(last_bounce[0] + 1, f):
                    me = by_f.get(mf)
                    if not me or _ball_px(me) is None:
                        continue
                    wxy = _world_xy(me)
                    if wxy is None:
                        continue
                    if (side == "near" and wxy[1] < NET_Y - 2.0) or (side == "far" and wxy[1] > NET_Y + 2.0):
                        deep_opp = True
                        break
                if 0.15 <= dt <= 2.5 and not deep_opp and crossings_after(f) < 2:
                    fault_cands.append(f)
            last_bounce = (f, side)

    # 2. Out-of-bounds bounce with no rally resuming and no immediate fast return toward the net.
    for f, ev in evts:
        if ev.get("kind") != "bounce" or ev.get("in") is not False:
            continue
        # An out-bounce estimate is not terminal if the detector later records
        # a racket hit in the same rally window. This catches false out
        # projections followed by a live return (original1 around frame 12634
        # had a hit at 12660, but the old gate cut at the earlier bounce).
        resume_hi = min(end_frame, f + int(round(1.25 * safe_fps)))
        if any(event.get("kind") == "hit" and f < ef <= resume_hi
               for ef, event in evts):
            continue
        if crossings_after(f) >= 2:
            continue
        fast_return = False
        cy0 = ev.get("cy")
        if cy0 is None:
            w0 = _world_xy(by_f.get(f, {}))
            cy0 = w0[1] if w0 else None
        b0 = _ball_px(by_f.get(f, {}))
        if b0 is None:
            for df in (-1, 1, -2, 2):
                b0 = _ball_px(by_f.get(f + df, {}))
                if b0 is not None:
                    break
        if cy0 is not None:
            near_side = float(cy0) > NET_Y
            exp_sign = (-1 if near_side else 1) * (1 if near_larger_by else -1)
            ret_cnt = 0
            hi = min(end_frame, f + int(round(0.65 * safe_fps)))
            for nf in range(f + 1, hi + 1):
                ne = by_f.get(nf)
                if not ne:
                    continue
                nw = _world_xy(ne)
                nb = _ball_px(ne)
                if nw is None or nb is None:
                    continue
                px_ok = True if b0 is None else ((nb[1] - b0[1]) * exp_sign >= 45.0)
                if px_ok and _is_in_court_xy(nw[0], nw[1], mx=0.5, my=0.0):
                    if (near_side and (float(cy0) - nw[1]) >= 3.5) or (
                        (not near_side) and (nw[1] - float(cy0)) >= 3.5
                    ):
                        ret_cnt += 1
                        if ret_cnt >= 3:
                            fast_return = True
                            break
        if not fast_return:
            fault_cands.append(f)

    # 3 & 4. Motion / court-exit dead-play heuristics (require >= 1 confirmed net crossing).
    if cross_frames:
        obs_ball: list[tuple[int, float, float]] = []
        for e in sub:
            f = int(e["f"])
            if f < cross_frames[0]:
                continue
            bxy = _ball_px(e)
            if bxy is not None:
                obs_ball.append((f, bxy[0], bxy[1]))

        max_seq_gap = max(2, int(round(0.4 * safe_fps)))
        seqs: list[list[tuple[int, float, float]]] = []
        for pt in obs_ball:
            if seqs and (pt[0] - seqs[-1][-1][0]) <= max_seq_gap and math.hypot(
                pt[1] - seqs[-1][-1][1], pt[2] - seqs[-1][-1][2]
            ) <= 80.0:
                seqs[-1].append(pt)
            else:
                seqs.append([pt])

        roll_win_frames = max(6, int(round(0.6 * safe_fps)))
        for seq in seqs:
            if len(seq) < 6:
                continue
            for i in range(len(seq)):
                f0 = seq[i][0]
                if crossings_after(f0) >= 2:
                    continue
                j = i
                while j < len(seq) and (seq[j][0] - f0) < roll_win_frames:
                    j += 1
                if j >= len(seq):
                    break
                win = seq[i : j + 1]
                if len(win) < 5:
                    continue
                dt_f = win[-1][0] - win[0][0]
                if dt_f <= 0:
                    continue
                avg_spd = math.hypot(win[-1][1] - win[0][1], win[-1][2] - win[0][2]) / dt_f
                max_step = max(
                    math.hypot(win[k][1] - win[k - 1][1], win[k][2] - win[k - 1][2])
                    / max(1, win[k][0] - win[k - 1][0])
                    for k in range(1, len(win))
                )
                w0 = _world_xy(by_f[win[0][0]])
                w1 = _world_xy(by_f[win[-1][0]])
                if w0 is None or w1 is None:
                    continue
                w_spd = math.hypot(w1[0] - w0[0], w1[1] - w0[1]) / (dt_f / safe_fps)
                is_near = (w0[1] + w1[1]) * 0.5 >= NET_Y
                init_step = math.hypot(win[1][1] - win[0][1], win[1][2] - win[0][2]) / max(1, win[1][0] - win[0][0])
                if (is_near and init_step <= 8.5 and avg_spd <= 6.0 and max_step <= 16.5 and w_spd <= 3.8) or (
                    (not is_near) and init_step <= 5.0 and avg_spd <= 3.5 and max_step <= 8.0 and w_spd <= 2.0
                ):
                    heuristic_cands.append(f0)
                    break

        last_cf = cross_frames[-1]
        post_w: list[tuple[int, float, float]] = []
        for e in sub:
            f = int(e["f"])
            if f < last_cf:
                continue
            wxy = _world_xy(e)
            if wxy is not None:
                post_w.append((f, wxy[0], wxy[1]))
        for idx, (f, x, y) in enumerate(post_w):
            if not _is_in_court_xy(x, y, OUT_EXIT_MARGIN_X_M, OUT_EXIT_MARGIN_Y_M):
                in_later = sum(
                    1 for p in post_w[idx + 1 :] if _is_in_court_xy(p[1], p[2], mx=0.3, my=0.0)
                )
                if in_later < 5:
                    heuristic_cands.append(f)
                    break

    min_dead_f = start_frame + int(round(MIN_DEAD_AFTER_START_S * safe_fps))
    fault_cands = [f for f in fault_cands if f >= min_dead_f]
    heuristic_cands = [] if explicit_only else [f for f in heuristic_cands if f >= min_dead_f]
    if not fault_cands and not heuristic_cands:
        return None
    if fault_cands and heuristic_cands:
        earliest_fault = min(fault_cands)
        earliest_heur = min(heuristic_cands)
        if earliest_fault <= earliest_heur + int(round(FAULT_PREFER_WINDOW_S * safe_fps)):
            return earliest_fault
        return earliest_heur
    return min(fault_cands) if fault_cands else min(heuristic_cands)


def _has_explicit_dead_ball_event(entries: list[dict], frame: int,
                                 start_frame: int, end_frame: int,
                                 fps: float) -> bool:
    """Whether a proposed trim is backed by an event, rather than ball-motion
    heuristics alone. A temporary tracking dropout or slow rolling estimate is
    not enough to end a user-facing rally clip."""
    events = sorted(
        [(int(e["f"]), e["evt"]) for e in entries
         if e.get("f") is not None and start_frame <= int(e["f"]) <= end_frame
         and isinstance(e.get("evt"), dict)],
        key=lambda item: item[0],
    )
    for f, event in events:
        if _terminal_rejected(event):
            continue
        if f == frame and event.get("kind") == "bounce" and event.get("in") is False:
            return True

    last_bounce: tuple[int, str | None] | None = None
    for f, event in events:
        if _terminal_rejected(event):
            continue
        kind, side = event.get("kind"), event.get("side")
        if kind == "hit":
            last_bounce = None
        elif kind == "bounce":
            if (f == frame and last_bounce is not None and side
                    and last_bounce[1] == side
                    and 0.15 <= (f - last_bounce[0]) / fps <= 2.5):
                return True
            last_bounce = (f, side)
    return False


def trim_active_play_spans_with_ball_end(
    entries: list[dict],
    start_frame: int,
    end_frame: int,
    fps: float = 30.0,
    *,
    mean_p_live: float | None = None,
) -> list[tuple[int, int, int]]:
    """Tighten `[start_frame, end_frame]` to active spans `(start, end, ball_end)`.

    `ball_end` marks the last frame where the ball is actively in play (cutting
    off ball trajectory rendering immediately when a rally fails or exits court).
    """
    if end_frame <= start_frame:
        return []

    safe_fps = float(fps) if fps and fps > 0 else 30.0
    by_frame: dict[int, tuple[int, float, float]] = {}
    for e in entries:
        raw_f = e.get("f")
        if raw_f is None:
            continue
        f = int(raw_f)
        if start_frame <= f <= end_frame:
            wxy = _world_xy(e)
            if wxy is not None and _is_in_court_xy(wxy[0], wxy[1], IN_PLAY_MARGIN_X_M, IN_PLAY_MARGIN_Y_M):
                by_frame[f] = (f, wxy[0], wxy[1])
    in_pts = [by_frame[f] for f in sorted(by_frame)]
    if len(in_pts) < MIN_WORLD_POINTS:
        return [(start_frame, end_frame, end_frame)]

    # Strip tiny stationary tracklets (e.g. 2-3 frame false/parked ball detections)
    # that would otherwise bridge a multi-second dead gap between dead ball rolling
    # and the actual serve.
    tracklet_gap = max(1, int(round(TRACKLET_GAP_S * safe_fps)))
    tracklets: list[list[tuple[int, float, float]]] = []
    cur_tr: list[tuple[int, float, float]] = [in_pts[0]]
    for pt in in_pts[1:]:
        if pt[0] - cur_tr[-1][0] > tracklet_gap:
            tracklets.append(cur_tr)
            cur_tr = [pt]
        else:
            cur_tr.append(pt)
    tracklets.append(cur_tr)

    filtered_pts: list[tuple[int, float, float]] = []
    for tr in tracklets:
        if len(tr) >= MIN_TRACKLET_POINTS:
            filtered_pts.extend(tr)
        elif len(tr) >= 2 and math.hypot(tr[-1][1] - tr[0][1], tr[-1][2] - tr[0][2]) >= MIN_BLIP_DISPLACEMENT_M:
            filtered_pts.extend(tr)
    if len(filtered_pts) >= MIN_WORLD_POINTS:
        in_pts = filtered_pts

    split_gap = max(1, int(round(DEAD_GAP_SPLIT_S * safe_fps)))
    runs: list[list[tuple[int, float, float]]] = []
    cur_run: list[tuple[int, float, float]] = [in_pts[0]]
    for pt in in_pts[1:]:
        if pt[0] - cur_run[-1][0] >= split_gap:
            runs.append(cur_run)
            cur_run = [pt]
        else:
            cur_run.append(pt)
    runs.append(cur_run)

    # When splitting yields multiple runs and at least one crosses the net, drop
    # one-sided dead-ball runs (ball rolling/bouncing before serve or after point).
    if len(runs) > 1:
        cross_counts = [_count_net_crossings(r) for r in runs]
        if any(c > 0 for c in cross_counts):
            runs = [r for r, c in zip(runs, cross_counts) if c > 0]

    min_run = max(1, int(round(MIN_ACTIVE_RUN_S * safe_fps)))
    valid = [r for r in runs if (r[-1][0] - r[0][0]) >= min_run]
    if not valid:
        valid = [max(runs, key=lambda r: r[-1][0] - r[0][0])]

    lead = int(round(LEAD_IN_S * safe_fps))
    tail = int(round(TAIL_OUT_S * safe_fps))
    expanded: list[tuple[int, int]] = []
    for run in valid:
        a = max(start_frame, run[0][0] - lead)
        b = min(end_frame, run[-1][0] + tail)
        if b > a:
            expanded.append((a, b))

    merged: list[tuple[int, int]] = []
    for a, b in expanded:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))

    dead_tail = int(round(DEAD_PLAY_TAIL_S * safe_fps))
    with_ball_end: list[tuple[int, int, int]] = []
    for span_idx, (a, b) in enumerate(merged):
        explicit_only = any(_terminal_rejected(e.get('evt') or {}) for e in entries)
        dead_f = find_rally_dead_frame(entries, a, b, safe_fps, explicit_only=explicit_only)
        if (dead_f is not None
                and not _has_explicit_dead_ball_event(entries, dead_f, a, b, safe_fps)):
            # Motion/rolling/exit heuristics are useful diagnostics, but can
            # mistake a missed ball or a tracking gap for the point ending.
            # Keep playback through the refined window unless an event confirms
            # a fault or double bounce.
            dead_f = None
        if dead_f is not None:
            ball_end = dead_f
            span_end = min(b, dead_f + dead_tail)
        else:
            last_in = max((pt[0] for pt in in_pts if a <= pt[0] <= b), default=b)
            ball_end = min(b, last_in)
            # A missing ball track is not evidence that the rally ended. Keep
            # the final span through the Pass 1/refined boundary unless a dead
            # ball event above positively identifies the point's end. This
            # avoids cutting a live rally when ball detection briefly drops it.
            span_end = end_frame if span_idx == len(merged) - 1 else b
        span_end = max(a + 1, span_end)
        ball_end = max(a, min(ball_end, span_end))
        if ball_end < span_end:
            from .flight_bounds import observed_flight_end
            terminal = find_rally_dead_frame(entries, a, span_end, safe_fps, explicit_only=True)
            if terminal is not None and not _has_explicit_dead_ball_event(entries, terminal, a, span_end, safe_fps):
                terminal = None
            ball_end = observed_flight_end(entries, a, span_end, ball_end, safe_fps, terminal=terminal)
        if is_supported_rally_span(entries, a, span_end, safe_fps, mean_p_live):
            with_ball_end.append((a, span_end, ball_end))
    return with_ball_end


def player_end_frame(entries: list[dict], start: int, end: int, fps: float) -> int:
    """Hide people at a confirmed point end, never at a ball tracking dropout.

    Unlike ball_end, a last observed in-court ball cannot cut this interval.
    Without a confirmed terminal event the accepted rally boundary remains.
    """
    explicit_only = any(_terminal_rejected(e.get('evt') or {}) for e in entries)
    dead = find_rally_dead_frame(entries, start, end, fps, explicit_only=explicit_only)
    if dead is not None and _has_explicit_dead_ball_event(entries, dead, start, end, fps):
        return max(start, min(end, dead))
    return end


def trim_active_play_spans(
    entries: list[dict],
    start_frame: int,
    end_frame: int,
    fps: float = 30.0,
    *,
    mean_p_live: float | None = None,
) -> list[tuple[int, int]]:
    """Tighten `[start_frame, end_frame]` to active in-court play span(s).

    Falls back to `[(start_frame, end_frame)]` whenever fewer than
    `MIN_WORLD_POINTS` confirmed in-court `world` detections exist (e.g.
    `PASS2_BALL=0`, synthetic pose-only data, or sparse far-court ball tracks).
    """
    return [
        (a, b)
        for a, b, _ball_end in trim_active_play_spans_with_ball_end(
            entries, start_frame, end_frame, fps, mean_p_live=mean_p_live)
    ]


if __name__ == "__main__":
    # 1. Fallback when < MIN_WORLD_POINTS world points exist
    no_world = [{"f": f, "players": []} for f in range(100, 200)]
    assert trim_active_play_spans(no_world, 100, 200, 30.0) == [(100, 200)]
    assert trim_active_play_spans(no_world, 200, 200, 30.0) == []

    # 2. Pre-serve behind baseline (y > COURT_L) & post-rally off-court (x > COURT_W + 1) stripped
    pre_serve = [{"f": f, "world": [3.0, COURT_L + 0.8]} for f in range(0, 60)]
    in_play = [{"f": f, "world": [3.0, 6.0]} for f in range(60, 150)]
    post_dead = [{"f": f, "world": [COURT_W + 1.5, 5.0]} for f in range(150, 240)]
    trimmed = trim_active_play_spans(pre_serve + in_play + post_dead, 0, 240, 30.0)
    assert trimmed == [(42, 164)], trimmed  # 60 - 18 = 42, 149 + 15 = 164

    # 3. Dead gap >= 3.5s (105 frames @ 30fps) splits into two runs; short <1.5s blip dropped
    r1 = [{"f": f, "world": [2.0, 5.0]} for f in range(30, 100)]     # 70 frames (>= 45)
    blip = [{"f": f, "world": [2.0, 5.0]} for f in range(220, 230)]   # 10 frames (< 45), gap 120 >= 105
    r2 = [{"f": f, "world": [4.0, 8.0]} for f in range(350, 430)]    # 80 frames (>= 45), gap 120 >= 105
    split = trim_active_play_spans(r1 + blip + r2, 0, 500, 30.0)
    assert split == [(12, 114), (332, 444)], split

    # 4. When all runs are shorter than MIN_ACTIVE_RUN_S (but >= MIN_WORLD_POINTS), keep longest
    short_a = [{"f": f, "world": [2.0, 4.0]} for f in range(20, 26)]   # 6 pts, span 5
    short_b = [{"f": f, "world": [2.0, 4.0]} for f in range(160, 180)] # 20 pts, span 19
    kept_short = trim_active_play_spans(short_a + short_b, 0, 200, 30.0)
    assert kept_short == [(142, 194)], kept_short

    # 5. Pre-serve one-sided dead ball + 2-frame bridge blip + active net-crossing rally
    dead_roll = [{"f": f, "world": [3.0, 10.0]} for f in range(20, 72)]
    bridge_blip = [{"f": 144, "world": [1.5, 13.3]}, {"f": 145, "world": [1.5, 13.3]}]
    rally_near = [{"f": f, "world": [3.0, 11.0 - (f - 200) * 0.25]} for f in range(200, 230)]
    rally_far = [{"f": f, "world": [3.0, 3.5 + (f - 230) * 0.2]} for f in range(230, 270)]
    only_rally = trim_active_play_spans(dead_roll + bridge_blip + rally_near + rally_far, 0, 300, 30.0)
    assert only_rally == [(182, 284)], only_rally  # 200 - 18 = 182, 269 + 15 = 284

    def _lerp_track(f0, f1, x0, y0, x1, y1, bx0, by0, bx1, by1):
        n = max(1, f1 - f0)
        return [
            {
                "f": f0 + k,
                "world": [x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n],
                "ball": [bx0 + (bx1 - bx0) * k / n, by0 + (by1 - by0) * k / n, None, 0.9],
            }
            for k in range(n + 1)
        ]

    # 6. Double bounce on near side stops ball at 2nd bounce (dead retrieval stripped)
    t6 = _lerp_track(20, 50, 3.0, 2.5, 3.0, 9.5, 1000, 240, 1000, 500)
    t6 += _lerp_track(51, 140, 3.0, 9.6, 3.0, 10.8, 1000, 505, 1000, 550)
    by_f6 = {e["f"]: e for e in t6}
    by_f6[65]["evt"] = {"kind": "bounce", "in": True, "side": "near", "cx": 3.0, "cy": 9.8}
    by_f6[85]["evt"] = {"kind": "bounce", "in": True, "side": "near", "cx": 3.0, "cy": 10.0}
    res6 = trim_active_play_spans_with_ball_end(list(by_f6.values()), 0, 160, 30.0)
    assert len(res6) == 1 and res6[0][2] == 85 and res6[0][1] == 95, res6

    # 7a. Out-of-bounds bounce with no fast return stops ball immediately at bounce OUT
    t7 = _lerp_track(20, 50, 3.0, 9.5, 6.4, 3.5, 1000, 480, 1300, 300)
    t7 += _lerp_track(51, 120, 6.4, 3.4, 5.2, 1.5, 1300, 302, 1220, 260)
    by_f7 = {e["f"]: e for e in t7}
    by_f7[55]["evt"] = {"kind": "bounce", "in": False, "side": "far", "cx": 6.4, "cy": 3.3}
    res7a = trim_active_play_spans_with_ball_end(list(by_f7.values()), 0, 140, 30.0)
    assert len(res7a) == 1 and res7a[0][2] == 55 and res7a[0][1] == 65, res7a

    # 7b. False OUT near deep baseline immediately returned hard toward net does NOT trigger fault
    t7b = _lerp_track(20, 45, 2.0, 2.5, 1.0, 13.4, 900, 240, 750, 660)
    t7b += _lerp_track(46, 75, 1.2, 10.5, 2.5, 3.0, 790, 520, 980, 250)
    by_f7b = {e["f"]: e for e in t7b}
    by_f7b[45]["evt"] = {"kind": "bounce", "in": False, "side": "near", "cx": 1.0, "cy": 13.4}
    res7b = trim_active_play_spans_with_ball_end(list(by_f7b.values()), 0, 100, 30.0)
    assert len(res7b) == 1 and res7b[0][2] == 75, res7b

    # 8. Near-side dead slow roll after last crossing stops ball at roll start
    t8 = _lerp_track(20, 45, 3.0, 2.5, 3.0, 9.0, 1000, 216, 1020, 566)   # live shot (~14.0 px/f)
    t8 += _lerp_track(46, 120, 3.0, 9.0, 3.3, 10.2, 1020, 580, 1045, 605) # dead roll (< 1 px/f)
    res8 = trim_active_play_spans_with_ball_end(t8, 0, 130, 30.0)
    assert len(res8) == 1 and res8[0][2] == 46 and res8[0][1] == 56, res8

    # 9. Out-of-court sail after last net crossing stops ball at sustained court exit
    t9 = _lerp_track(20, 50, 3.0, 2.5, 5.5, 10.5, 1000, 240, 1350, 520)
    t9 += _lerp_track(51, 90, 7.2, 11.2, 7.5, 12.5, 1480, 560, 1520, 620)
    res9 = trim_active_play_spans_with_ball_end(t9, 0, 110, 30.0)
    assert len(res9) == 1 and res9[0][2] == 51 and res9[0][1] == 61, res9

    print("active_play self-check OK")
