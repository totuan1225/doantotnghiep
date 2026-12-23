"""Align observations to playback without altering clips or granting gap points."""
from bisect import bisect_left, bisect_right

from .serve_detector import detect_serves, formation_at


def build_timeline(summary, entries, fps):
    rows = summary['rally_metrics']
    formations, contacts = detect_serves(entries, summary, fps)
    starts = [row['start_frame'] for row in rows]
    assigned = [[] for row in rows]
    regions = summary['rally_coverage'].get('candidates', [])
    barriers = [dict(frame=c.get('first_crossing_frame', c['start_frame']), source=c['status'])
                for c in regions if c.get('status') != 'excluded_non_play']
    for contact in contacts:
        f = contact['frame']
        region = next((c for c in regions if c['start_frame'] <= f <= c['end_frame']), None)
        if region and region['status'] == 'excluded_non_play':
            continue
        index = bisect_right(starts, f+round(1.8*fps))-1
        if index >= 0 and f <= min(starts[index]+3.1*fps, rows[index]['end_frame']) and not region:
            assigned[index].append(contact)
            continue
        # A separate serve inside a merged segment or outside playback needs
        # an outcome of its own. Merge a nearby coverage alert only once.
        gap = next((g for g in barriers if not g.get('serve') and
                    0 <= g['frame']-f <= 1.8*fps), None)
        if gap is None:
            gap = dict(frame=f, source='extra_serve')
            barriers.append(gap)
        gap.update(frame=f, serve=contact)
    serves = []
    for i, group in enumerate(assigned):
        serves.append(group[0] if group else formation_at(formations, starts[i], fps))
        for extra in group[1:]:
            if extra['frame']-group[0]['frame'] >= 2*fps:
                barriers.append(dict(frame=extra['frame'], source='extra_serve', serve=extra))
    frames = [e['f'] for e in entries]
    links = []
    for i in range(len(rows)-1):
        start = min(rows[i]['end_frame'], rows[i].get('measurement_end_frame') or rows[i]['end_frame'])
        end = max(starts[i+1], (serves[i+1] or {}).get('frame', 0))
        between = [start, *frames[bisect_left(frames, start):bisect_right(frames, end)], end]
        continuous = start < end and max(b-a for a,b in zip(between, between[1:])) < fps
        if not continuous:
            barriers.append(dict(frame=end, source='tracking_gap'))
        links.append(continuous and not any(starts[i] <= g['frame'] <= end for g in barriers))
    return serves, sorted(barriers, key=lambda g: g['frame']), links
