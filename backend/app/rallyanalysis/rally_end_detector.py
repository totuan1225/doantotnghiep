"""Check measured terminal events beyond the cut, stopping before the next serve."""
from bisect import bisect_left, bisect_right

from .metric_evidence import observed_event_winner, terminal_winner


def extended_outcomes(rows, serves, entries, fps, calibration, terminals, barriers):
    frames = [e['f'] for e in entries]
    outcomes = {}
    for i, row in enumerate(rows):
        serve = serves[i]
        if not serve:
            continue
        start = row['start_frame']
        cut = row.get('measurement_end_frame') or row['end_frame']
        end = cut + round(4*fps)
        if i+1 < len(rows):
            following = rows[i+1]['start_frame']
            end = min(end, following-1, (serves[i+1] or {}).get('frame', following)-1)
        end = min([end]+[g['frame']-1 for g in barriers if g['frame'] >= start])
        if end <= cut:
            continue
        window = entries[bisect_left(frames, start):bisect_right(frames, end)]
        winner, frame, source = terminal_winner(window, start, end, terminals)
        if not winner:
            winner, frame, source = observed_event_winner(window, start, end, calibration, fps)
        if not winner or frame <= cut:
            continue
        # Do not join a later unrelated event over an untracked interval.
        tail = [cut]+[e['f'] for e in window if cut < e['f'] <= frame]
        if any(b-a > .25*fps for a,b in zip(tail, tail[1:])):
            continue
        other = 'team_b' if serve['team'] == 'team_a' else 'team_a'
        outcomes[row['rally_id']] = dict(rally_id=row['rally_id'], frame=frame,
            winner=serve['team'] if winner == serve['side'] else other, source=source)
    return outcomes


def serve_fault(serve, entries, fps, calibration):
    """Only a clearly illegal first measured landing can end a serve here."""
    import numpy as np
    from ..cv.court import COURT_W, COURT_L, NET_Y, KITCHEN
    from .metric_evidence import observed_centre

    if not serve or not serve.get('player_id') or calibration.get('status') != 'passed':
        return
    matrix = calibration.get('homography')
    if matrix is None:
        return
    start = serve['frame']
    last = start
    count = 0
    for entry in entries:
        f = entry['f']
        if f <= start:
            continue
        if f > start + 1.65*fps:
            break
        event = entry.get('evt') or {}
        if event.get('kind') == 'hit' and f > start+.18*fps:
            return
        pixel = observed_centre(entry)
        if f-last > .35*fps:
            return
        if pixel:
            count += 1
            last = f
        if event.get('kind') != 'bounce':
            continue
        if (not pixel or entry.get('interp') or entry.get('obs') is not True
                or count < .35*(f-start) or f-start < .3*fps
                or (event.get('terminal_evidence') or {}).get('valid') is False):
            return
        point = np.asarray(matrix) @ [*pixel, 1.]
        if not np.isfinite(point).all() or abs(point[2]) < 1e-8:
            return
        x, y = point[:2]/point[2]
        near = serve['side'] == 'near'
        depth = NET_Y-y if near else y-NET_Y
        expected_left = (serve['court'] == 'right') == near
        margin = .25
        if depth <= margin:
            return
        wrong_box = (x-COURT_W/2)*(1 if expected_left else -1) > margin
        if (wrong_box or depth < KITCHEN-margin or depth > COURT_L/2+margin
                or x < -margin or x > COURT_W+margin):
            return dict(frame=f, source='observed_serve_fault',
                        winner='team_b' if serve['team'] == 'team_a' else 'team_a')
        return
