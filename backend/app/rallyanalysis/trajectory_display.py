"""Display-only flight cutoff. Never changes rally, player or contact bounds."""
from __future__ import annotations

import math

from .active_play import _confirmed_net_crossings, _terminal_rejected, find_rally_dead_frame


def trajectory_end_frame(entries: list[dict], start: int, end: int,
                         ball_end: int, fps: float = 30.0,
                         width: int = 1920) -> int:
    """Hide dead-ball tracking, retaining the existing bound when uncertain.

    A slow point alone cannot prove rolling. Require a measured landing,
    sustained straight slow motion and no later hit or net return. Short gaps,
    fitted positions and missing detections cannot establish that evidence.
    """
    limit = min(end, max(start, ball_end))
    rate = fps if math.isfinite(fps) and fps > 0 else 30.0
    scale = width / 1920 if width > 0 else 1.0
    context = [e for e in entries if start <= e['f'] <= end]
    observed = []
    for e in sorted(context, key=lambda e: e['f']):
        b = e.get('ball')
        if (not start <= e['f'] <= end or e.get('obs') is False or e.get('interp')
                or not isinstance(b, (list, tuple)) or len(b) < 4
                or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in b[:2])
                or not isinstance(b[3], (int, float)) or not b[3] >= .65):
            continue
        observed.append(e)
    dead = find_rally_dead_frame(observed, start, end, rate, explicit_only=True)
    # Strong observations may propose a terminal event, but discarding weak
    # samples must not erase a later return or an intervening hit. Require the
    # complete track to agree; weak/fitted data can veto, never create, a cut.
    if dead is not None and find_rally_dead_frame(context, start, end, rate, explicit_only=True) == dead:
        limit = min(limit, dead)

    crossings, _ = _confirmed_net_crossings(context, rate)
    # Even a weak detected hit vetoes a rolling conclusion. Missing/fitted
    # samples can prevent a cut, but cannot create one.
    hits = [e['f'] for e in entries if (e.get('evt') or {}).get('kind') == 'hit'
            and start <= e['f'] <= end]
    landings = [e for e in observed if (e.get('evt') or {}).get('kind') == 'bounce'
                and not _terminal_rejected(e['evt']) and e['f'] <= limit]
    for landing in landings:
        f0 = landing['f']
        if f0 < limit - 2 * rate or any(f > f0 for f in hits + crossings):
            continue
        points = [e for e in observed if f0 <= e['f'] <= min(end, f0 + rate)]
        # Use a fixed evidence window, not all later pickup/retrieval motion.
        points = [e for e in points if e['f'] <= f0 + .7 * rate]
        if len(points) < max(6, math.ceil(.35 * rate)) or points[-1]['f'] - f0 < .6 * rate:
            continue
        if any(b['f'] - a['f'] > .12 * rate for a, b in zip(points, points[1:])):
            continue
        a, b = points[0], points[-1]
        dx, dy = b['ball'][0] - a['ball'][0], b['ball'][1] - a['ball'][1]
        distance = math.hypot(dx, dy)
        duration = (b['f'] - a['f']) / rate
        if not 3 * scale <= distance <= 90 * scale * duration:
            continue
        steps = [math.dist(p['ball'][:2], q['ball'][:2]) for p, q in zip(points, points[1:])]
        if sum(steps) > distance * 1.12:
            continue
        if any(step / ((q['f'] - p['f']) / rate) > 180 * scale
               for step, p, q in zip(steps, points, points[1:])):
            continue
        residual = max(math.dist(p['ball'][:2], [
            a['ball'][0] + dx * (p['f'] - f0) / (b['f'] - f0),
            a['ball'][1] + dy * (p['f'] - f0) / (b['f'] - f0),
        ]) for p in points)
        if residual <= 2.5 * scale:
            limit = min(limit, f0)
    return limit
