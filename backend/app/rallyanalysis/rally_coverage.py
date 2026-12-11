"""Flag Pass 1 ball activity that falls outside selected rally intervals.

This is a review aid, not an automatic rally counter. Pass 1 crossings can be
false positives, so uncovered activity must be inspected before a final match
score is published.
"""
from __future__ import annotations

import numpy as np
from ..cv.court import COURT_L, COURT_W, NET_Y


def audit_rally_coverage(rallies, pass1_entries, frame_count, fps, homography=None):
    safe_fps = float(fps) if fps and fps > 0 else 30.0
    frame_count = max(0, int(frame_count or 0))
    margin = max(1, round(.35 * safe_fps))
    merge_gap = max(1, round(.8 * safe_fps))
    intervals = sorted(
        (max(0, int(r['start_frame']) - margin),
         min(max(0, frame_count - 1), int(r['end_frame']) + margin))
        for r in rallies
    )

    uncovered = []
    matrix = np.asarray(homography, dtype=float) if homography is not None else None
    if matrix is not None and (matrix.shape != (3, 3) or not np.isfinite(matrix).all()):
        matrix = None
    if matrix is not None:
        # Pass 1's saved ``cross`` bit uses the processing homography. Rebuild
        # side changes from measured image points using the paint-checked
        # measurement homography, and ignore points outside the actual court.
        side_points = []
        for entry in pass1_entries:
            frame, ball = entry.get('f'), entry.get('ball')
            if type(frame) is not int or not isinstance(ball, (list, tuple)) or len(ball) < 2:
                continue
            point = matrix @ np.array([ball[0], ball[1], 1.0])
            if not np.isfinite(point).all() or abs(point[2]) < 1e-8:
                continue
            x, y = point[:2] / point[2]
            if not (-.3 <= x <= COURT_W + .3 and -.3 <= y <= COURT_L + .3):
                continue
            side = 'near' if y > NET_Y + .3 else 'far' if y < NET_Y - .3 else None
            if side:
                side_points.append((frame, side))
        previous = None
        for frame, side in side_points:
            if (previous and previous[1] != side
                    and frame - previous[0] <= round(.75 * safe_fps)):
                if not any(start <= frame <= end for start, end in intervals):
                    uncovered.append(frame)
            previous = (frame, side)
    else:
        for entry in pass1_entries:
            frame = entry.get('f')
            if type(frame) is not int or not entry.get('cross'):
                continue
            if not any(start <= frame <= end for start, end in intervals):
                uncovered.append(frame)

    groups = []
    for frame in sorted(set(uncovered)):
        if not groups or frame - groups[-1][-1] > merge_gap:
            groups.append([])
        groups[-1].append(frame)

    # Require repeated crossings spanning time. A single bad projection or a
    # one-frame flicker must not create a phantom score event.
    candidates = []
    min_crossings = 3
    min_span = max(1, round(.25 * safe_fps))
    pad = round(.5 * safe_fps)
    for group in groups:
        if len(group) < min_crossings or group[-1] - group[0] < min_span:
            continue
        start = max(0, group[0] - pad)
        end = min(max(0, frame_count - 1), group[-1] + pad)
        candidates.append({
            'id': f'{start}:{end}',
            'start_frame': start,
            'end_frame': end,
            'start_seconds': round(start / safe_fps, 2),
            'end_seconds': round(end / safe_fps, 2),
            'crossing_count': len(group),
            'first_crossing_frame': group[0],
            'last_crossing_frame': group[-1],
            'status': 'unreviewed',
            'source': 'pass1_reprojected_side_changes_v1' if matrix is not None else 'pass1_unassigned_crossings_v1',
        })

    return {
        'status': ('unavailable' if not pass1_entries else
                   'review_required' if candidates else 'no_unassigned_activity_detected'),
        'verified': False,
        'candidate_count': len(candidates),
        'candidates': candidates,
        'source': 'pass1_reprojected_side_changes_v1' if matrix is not None else 'pass1_unassigned_crossings_v1',
    }
