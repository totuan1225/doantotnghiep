"""Extend a display bound only with coherent, independently measured flight."""
from __future__ import annotations

import math


def observed_flight_end(entries, start, end, ball_end, fps=30., *, terminal=None):
    """A last in-court world sample does not end a visible airborne ball.

    Image observations can outlive world reconstruction. They may extend the
    ball display within the accepted rally, never its playback/player bounds.
    A nearby out bounce already at the old bound blocks retrieval/second-bounce
    tracks even when the world-based terminal validator rejected that event.
    """
    rate = float(fps) if fps and math.isfinite(fps) and fps > 0 else 30.
    if ball_end >= end or terminal is not None and terminal <= ball_end:
        return ball_end
    recent_out = any(
        max(start, ball_end-round(.25*rate)) <= e.get('f', -1) <= ball_end
        and (e.get('evt') or {}).get('kind') == 'bounce'
        and (e.get('evt') or {}).get('in') is False
        for e in entries)
    if recent_out:
        return ball_end
    limit = min(end, terminal) if terminal is not None else end
    points = []
    for entry in entries:
        frame = entry.get('f')
        visual = entry.get('ball_visual') or {}
        if (type(frame) is int and start <= frame <= limit
                and visual.get('status') == 'observed'
                and visual.get('source') in ('motion_component_v2', 'motion_component_v3', 'manual')
                and all(isinstance(visual.get(k), (int, float)) and math.isfinite(visual[k])
                        for k in ('x', 'y'))):
            points.append((frame, visual['x'], visual['y']))
    points.sort()
    result = ball_end
    for a, b, c in zip(points, points[1:], points[2:]):
        da, db = b[0]-a[0], c[0]-b[0]
        if not 0 < da <= .2*rate or not 0 < db <= .2*rate or c[0] <= ball_end:
            continue
        va=((b[1]-a[1])/da,(b[2]-a[2])/da)
        vb=((c[1]-b[1])/db,(c[2]-b[2])/db)
        sa, sb = math.hypot(*va), math.hypot(*vb)
        unit=30/rate
        if (not 4*unit <= sa <= 180*unit or not 4*unit <= sb <= 180*unit
                or va[0]*vb[0]+va[1]*vb[1] < .7*sa*sb
                or math.dist(va,vb)/((da+db)/2) > 16*unit*unit):
            continue
        result=max(result,c[0])
    # A witnessed final flight followed by a confirmed terminal includes the
    # landing, even if the landing's raw detector sample itself is missing.
    if result > ball_end and terminal is not None and terminal-result <= .2*rate:
        result=limit
    return min(end,result)
