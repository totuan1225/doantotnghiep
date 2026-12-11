"""Image-supported refinement for the ball overlay, separate from analytics.

A local colour component can improve a coarse heatmap's pixel centre. Missing
or ambiguous evidence stays uncertain; it never becomes a new detection or a
physics measurement. In particular a jersey/line cannot fill a tracking gap.
"""
from __future__ import annotations

import math

import cv2
import numpy as np


def localize_ball(frame: np.ndarray, ball, *, manual=False) -> dict:
    result = {'status': 'uncertain', 'source': 'local_color_v1'}
    if (not isinstance(ball, (list, tuple)) or len(ball) < 2
            or any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in ball[:2])):
        return result
    h, w = frame.shape[:2]
    x, y = map(float, ball[:2])
    if manual:
        return {'status': 'observed', 'source': 'manual', 'x': x, 'y': y}
    scale = max(.25, w / 1920)
    radius = max(8, round(24 * scale))
    ix, iy = round(x), round(y)
    x0, y0 = max(0, ix-radius), max(0, iy-radius)
    x1, y1 = min(w, ix+radius+1), min(h, iy+radius+1)
    if x1 <= x0 or y1 <= y0:
        return result
    hsv = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    # Yellow/lime ball surface; white court paint, black shadows, and a large
    # yellow shirt fail the colour/area/border gates rather than becoming ball.
    mask = cv2.inRange(hsv, np.array([18, 45, 145]), np.array([95, 255, 255]))
    count, labels, stats, centres = cv2.connectedComponentsWithStats(mask)
    candidates = []
    for i in range(1, count):
        left, top, cw, ch, area = map(int, stats[i])
        if not max(2, 3*scale*scale) <= area <= 170*scale*scale:
            continue
        if max(cw, ch) > max(5, 28*scale) or max(cw,ch) > 6*max(1,min(cw,ch)):
            continue
        if left == 0 or top == 0 or left+cw >= x1-x0 or top+ch >= y1-y0:
            continue
        cx, cy = centres[i] + np.array([x0,y0])
        distance = math.hypot(cx-x,cy-y)
        # A tiny coloured speck far from the peak is not strong enough to
        # relocate a ball (e.g. an isolated shirt highlight).
        if area < 20*scale*scale and distance > 6*scale:
            continue
        if distance <= 10*scale:
            candidates.append((distance,float(cx),float(cy)))
    candidates.sort()
    if not candidates:
        return result
    best = candidates[0]
    if len(candidates)>1 and candidates[1][0]-best[0] < 5*scale:
        return result
    return {**result, 'status': 'observed', 'x': round(best[1],2), 'y': round(best[2],2)}
