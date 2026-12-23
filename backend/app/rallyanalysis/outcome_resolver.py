"""Combine independent observations. Keep conflicts visible for audit."""
from bisect import bisect_left, bisect_right

from .rally_end_detector import extended_outcomes, serve_fault
from .scoring_timeline import build_timeline
from .serve_transition import transition


def resolve(summary, evidence, entries, fps, calibration, terminals):
    rows = summary['rally_metrics']
    serves, barriers, links = build_timeline(summary, entries, fps)
    extended = extended_outcomes(rows, serves, entries, fps, calibration, terminals, barriers)
    frames = [e['f'] for e in entries]

    def check_fault(serve, end):
        if not serve or not serve.get('player_id'):
            return
        window = entries[bisect_left(frames, serve['frame']):bisect_right(frames, end)]
        return serve_fault(serve, window, fps, calibration)

    extras = []
    for gap in barriers:
        if gap['source'] != 'confirmed_play' or not gap.get('serve'):
            continue
        proof = check_fault(gap['serve'], gap['frame']+round(1.65*fps))
        if not proof or any(row['start_frame'] <= proof['frame'] and row['end_frame'] >= gap['frame']
                            for row in rows):
            continue
        rid = f"outside:{gap['frame']}"
        evidence[rid] = dict(proof, rally_id=rid)
        extras.append(dict(rally_id=rid, start_frame=gap['frame'], end_frame=proof['frame'],
                           serve=gap['serve'], outcome_sources=[evidence[rid]]))
        gap['resolved'] = True
    for i, row in enumerate(rows):
        rid = str(row['rally_id'])
        row['serve'] = serves[i]
        fault = check_fault(serves[i], row['end_frame'])
        if fault:
            fault['rally_id'] = rid
        observations = [o for o in (evidence.get(rid), extended.get(rid), fault) if o]
        if i < len(links) and links[i]:
            inferred = transition(serves[i], serves[i+1])
            if inferred:
                observations.append(dict(rally_id=rid, winner=inferred,
                    frame=serves[i+1]['frame'], source='serve_transition'))
        row['outcome_sources'] = observations
        if len({o['winner'] for o in observations}) > 1:
            row['score_conflict'] = True
            evidence.pop(rid, None)
        elif observations:
            evidence[rid] = observations[0]
    return [g for g in barriers if not g.get('resolved')], extras
