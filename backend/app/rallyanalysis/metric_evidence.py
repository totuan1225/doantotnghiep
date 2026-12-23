"""Public statistics require evidence; processing completion is not validation.

Wrist peaks and net crossings are useful diagnostics, but neither establishes
the total number of racket contacts. Unknown totals must stay unknown, including
in exports. This module never edits source observations or cached boundaries.
"""
from __future__ import annotations

import json
import math
from bisect import bisect_left, bisect_right
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from .. import db
from ..cv.court import COURT_W, COURT_L, NET_Y, KITCHEN
from .pickleball_scoring import compute_pickleball_score


def observed_centre(entry):
    visual = entry.get('ball_visual') or {}
    if visual.get('status') == 'observed':
        values = [visual.get('x'), visual.get('y')]
    else:
        ball = entry.get('ball')
        if (not ball or len(ball) < 4 or entry.get('obs') is not True
                or entry.get('interp') or not isinstance(ball[3], (int, float))
                or ball[3] < .65):
            return None
        values = ball[:2]
    if all(isinstance(x, (int, float)) and math.isfinite(x) for x in values):
        return tuple(values)
    return None


def line_alignment(image, H):
    """Check actual court paint, not just an invertible homography."""
    try:
        inverse = np.linalg.inv(np.asarray(H, float))
    except (ValueError, np.linalg.LinAlgError):
        return None
    height, width = image.shape[:2]
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    white = ((hsv[:, :, 1] < 80) & (hsv[:, :, 2] > 170)).astype(np.uint8)
    distance = cv2.distanceTransform(1-white, cv2.DIST_L2, 3)
    lines = [((0, y), (COURT_W, y)) for y in (0, NET_Y-KITCHEN, NET_Y+KITCHEN, COURT_L)]
    lines += [((x, 0), (x, COURT_L)) for x in (0, COURT_W)]
    supports = []
    for a, b in lines:
        points = np.linspace(a, b, 100)[5:-5]
        hom = np.column_stack((points, np.ones(len(points)))) @ inverse.T
        if not np.isfinite(hom).all() or np.any(np.abs(hom[:, 2]) < 1e-8):
            return None
        pixels = np.rint(hom[:, :2]/hom[:, 2:3]).astype(int)
        valid = ((pixels[:, 0] >= 0) & (pixels[:, 0] < width)
                 & (pixels[:, 1] >= 0) & (pixels[:, 1] < height))
        if valid.mean() < .9:
            return None
        samples = pixels[valid]
        supports.append(float(np.mean(distance[samples[:, 1], samples[:, 0]] <= 4*width/1920)))
    return supports


@lru_cache(maxsize=24)
def _alignment(path, mtime, size, matrix, fps, count):
    cap = cv2.VideoCapture(path)
    samples = []
    try:
        for frame in sorted({min(count-1, round(3*fps)), count//2, max(0, count-round(2*fps))}):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
            ok, image = cap.read()
            if ok:
                support = line_alignment(image, np.asarray(matrix).reshape(3, 3))
                if support is not None:
                    samples.append(support)
    finally:
        cap.release()
    if len(samples) < 2:
        return dict(status='unknown', reason='court_lines_not_visible')
    # Both baselines and all other lines must agree across source samples.
    support = np.median(samples, axis=0)
    passed = bool(np.all(support >= .60))
    return dict(status='passed' if passed else 'rejected',
                reason='court_lines_aligned' if passed else 'court_lines_misaligned',
                line_support=[round(float(v), 3) for v in support], source='image_court_lines_v1')


def calibration_quality(video, H):
    path = Path(video.get('path') or '')
    if H is None or not path.is_file() or not video.get('frame_count'):
        return dict(status='unknown', reason='calibration_unverified')
    matrix = np.asarray(H, dtype=float)
    if matrix.shape != (3,3) or not np.isfinite(matrix).all():
        return dict(status='unknown', reason='calibration_invalid')
    stat = path.stat()
    quality = _alignment(str(path), stat.st_mtime_ns, stat.st_size,
                         tuple(matrix.ravel()), float(video.get('fps') or 30), int(video['frame_count']))
    if quality['status'] != 'passed':
        from .measurement_calibration import measurement_calibration
        refined = measurement_calibration(video,matrix)
        if refined is not None:
            return refined
    return quality


def canonical_context(video_id, rallies, entries, fps, reader=None):
    """Same active/reviewed ball bounds as playback/heatmap; no regeneration."""
    from ..refine.config import load_config, override_path
    from ..refine.refine import resolve_path
    from .player_heatmap import intervals_for
    path = resolve_path(load_config(override_path()).out_dir)/f'{video_id}.json'
    records = json.loads(path.read_text(encoding='utf8')).get('records', []) if path.exists() else []
    with db.connect() as con:
        labels = [dict(r) for r in con.execute('SELECT * FROM rally_labels WHERE video_id=?', (video_id,))]
    if reader is not None:
        # Reviews can authorize a tail using a larger processed context.
        # Supply that context, including excluded prep, rather than only the
        # final selected intervals (which would make a valid review stale).
        end = max([r['end_frame'] for r in rallies] + [r['end_frame'] for r in labels] + [0])
        entries = reader.read_range(0, end+round(3*fps))
    intervals = intervals_for(records, labels, entries, fps) if records else []
    cutoffs = {a: b for a, b in intervals}
    terminals = []
    for record in records:
        diag = record.get('diagnostics') or {}
        evidence = diag.get('phase_terminal') or {}
        if (record.get('verdict') == 'rally' and diag.get('phase_policy_version') == 2
                and evidence.get('version') == 1 and evidence.get('source') == 'image_net_fault_v1'):
            terminals.append(evidence)
    return {r['id']: min(r['end_frame'], cutoffs.get(r['start_frame'], r['end_frame'])) for r in rallies}, terminals


def terminal_winner(entries, start, end, terminals):
    """A validated same-side net failure, never a last-position guess."""
    by_frame = {e['f']: e for e in entries}
    for evidence in terminals:
        if evidence.get('version') != 1 or evidence.get('source') not in ('image_net_fault_v1','image_dead_roll_v1'):
            continue
        frame, impact = evidence.get('frame'), evidence.get('impact_frame')
        if (type(frame) is not int or type(impact) is not int
                or not start < impact < frame <= end):
            continue
        floor = observed_centre(by_frame.get(frame, {}))
        tape = observed_centre(by_frame.get(impact, {}))
        if floor is None or tape is None:
            continue
        # This source's documented classifier observes a near-side failure.
        # The opposite physical half wins; roster mapping happens afterward.
        failed=evidence.get('failed_side','near')
        return ('near' if failed=='far' else 'far'), frame, evidence['source']
    return None, None, 'terminal_not_confirmed'


def observed_event_winner(entries, start, end, calibration, fps):
    """Infer only clear bounce terminals from measured pixels and checked paint.

    Event ``in``/``side`` fields were projected with the saved calibration and
    can be wrong when that calibration is off. Reproject observed event frames
    with the independently paint-checked measurement homography instead.
    """
    if calibration.get('status') != 'passed' or not calibration.get('homography'):
        return None, None, 'terminal_not_confirmed'
    H = np.asarray(calibration['homography'], dtype=float)
    timeline = []
    for entry in sorted(entries, key=lambda row: row.get('f', -1)):
        frame = entry.get('f')
        event = entry.get('evt') or {}
        if (type(frame) is not int or not start < frame <= end
                or event.get('kind') not in ('hit', 'bounce')):
            continue
        pixel = observed_centre(entry)
        if pixel is None or entry.get('interp') or entry.get('obs') is not True:
            continue
        projected = H @ np.array([pixel[0], pixel[1], 1.0])
        if not np.isfinite(projected).all() or abs(projected[2]) < 1e-8:
            continue
        x, y = (projected[:2] / projected[2]).tolist()
        if abs(y - NET_Y) < .45:
            side = None
        else:
            side = 'near' if y > NET_Y else 'far'
        timeline.append((frame, event, side, x, y))

    # An out bounce scores against the last team to touch the ball. Require a
    # measured hit on a clearly identifiable half; use the corrected court
    # plane to decide that the landing was genuinely outside a boundary.
    last_hit_side = None
    for index, (frame, event, side, x, y) in enumerate(timeline):
        if event.get('kind') == 'hit':
            last_hit_side = side
            continue
        if event.get('kind') != 'bounce':
            continue
        if (x < -.20 or x > COURT_W + .20 or y < -.20 or y > COURT_L + .20):
            later = timeline[index + 1:]
            resumed = any(item[1].get('kind') == 'hit' for item in later)
            resumed_crossing = any(item[2] is not None and side is not None and item[2] != side
                                   for item in later)
            if last_hit_side is not None and not resumed and not resumed_crossing:
                winner = 'far' if last_hit_side == 'near' else 'near'
                return winner, frame, 'observed_recalibrated_out_bounce_v1'
        # A legal in-court bounce is not terminal by itself. A repeated
        # observed bounce on the same half, without a measured hit between,
        # establishes a double-bounce loss.
        if side is None:
            continue
        terminal_evidence = event.get('terminal_evidence') or {}
        if terminal_evidence.get('valid') is False:
            continue
        prior = next((item for item in reversed(timeline[:index])
                      if item[1].get('kind') in ('hit', 'bounce')), None)
        safe_fps = float(fps) if fps and fps > 0 else 30.0
        if (prior and prior[1].get('kind') == 'bounce' and prior[2] == side
                and .15 <= (frame - prior[0]) / safe_fps <= 2.5):
            resumed = any(item[1].get('kind') == 'hit' or item[2] not in (None, side)
                          for item in timeline[index + 1:])
            if not resumed:
                winner = 'far' if side == 'near' else 'near'
                return winner, frame, 'observed_same_side_double_bounce_v1'
    return None, None, 'terminal_not_confirmed'


def compute_evidence_summary(video, rallies, overlays_by_rally, cutoffs, terminals, calibration,
                             stroke_source=None, review_intervals=None):
    from .match_summary import _anchor_team_rosters, _position_samples, _player_motion_metrics
    fps = float(video.get('fps') or 30)
    anchor_a, anchor_b = _anchor_team_rosters(rallies, overlays_by_rally)
    wins = dict(team_a=0, team_b=0)
    outcomes, distances, rows = [], {}, []
    tracked = {}
    expected_frames = 0
    correction = None
    if calibration.get('homography') is not None and calibration.get('source_homography') is not None:
        correction = np.asarray(calibration['homography']) @ np.linalg.inv(np.asarray(calibration['source_homography']))
    switched = False
    expected = {pid for pid in anchor_a | anchor_b}
    measurement_ends={r['id']:cutoffs.get(r['id'],r['end_frame']) for r in rallies}
    for rally in rallies:
        applicable=[e['frame'] for e in terminals if rally['start_frame']<e.get('frame',-1)<=measurement_ends[rally['id']]]
        if applicable:
            measurement_ends[rally['id']]=min(applicable)
    from .stroke_evidence import VERSION, detect_strokes
    source=stroke_source if stroke_source is not None else sorted(
        {e['f']:e for sub in overlays_by_rally.values() for e in sub}.values(),key=lambda e:e['f'])
    review_intervals=list(review_intervals or [])
    source_frames=sorted(e['f'] for e in source if type(e.get('f')) is int)
    processed_review_intervals=[]
    for window in review_intervals:
        lo=bisect_left(source_frames,window['start_frame'])
        hi=bisect_right(source_frames,window['end_frame'])
        if lo<hi:
            processed_review_intervals.append(window)
    intervals=[dict(id=r['id'],start_frame=r['start_frame'],end_frame=measurement_ends[r['id']]) for r in rallies]
    intervals.extend(processed_review_intervals)
    strokes=detect_strokes(source,sorted(intervals,key=lambda item:(item['start_frame'],item['end_frame'])),fps)
    unassigned_contacts=[]
    for window in processed_review_intervals:
        review_id=window['id']
        for event in strokes.get(review_id,[]):
            unassigned_contacts.append(dict(
                review_id=review_id, start_frame=window['start_frame'], end_frame=window['end_frame'],
                frame=event['frame'], player_id=event.get('player_id'),
                evidence_score=event.get('evidence_score'), source=event.get('source'),
                review_status='candidate_not_counted'))
    for rally in rallies:
        rid = rally['id']; start, end = rally['start_frame'], rally['end_frame']
        canonical_end=cutoffs.get(rid,end)
        cut = measurement_ends[rid]
        entries = [e for e in overlays_by_rally.get(rid, []) if start <= e['f'] <= cut]
        winner, terminal, reason = terminal_winner(entries, start, cut, terminals)
        if winner is None:
            winner, terminal, reason = observed_event_winner(entries, start, cut, calibration, fps)
        positions = _position_samples(entries)
        votes = {'team_a': {'near': 0, 'far': 0}, 'team_b': {'near': 0, 'far': 0}}
        for pid, samples in positions.items():
            key = 'team_a' if pid in anchor_a else 'team_b' if pid in anchor_b else None
            if key:
                for sample in samples:
                    side = sample[3] if sample[3] in ('near', 'far') else ('near' if sample[2] >= NET_Y else 'far')
                    votes[key][side] += 1
        # Do not default a missing/ambiguous team to an arbitrary court half.
        a, b = votes['team_a'], votes['team_b']
        swap = a['near'] > a['far'] and b['far'] > b['near']
        normal = a['far'] > a['near'] and b['near'] > b['far']
        switched |= swap
        mapping = {'near': 'team_a', 'far': 'team_b'} if swap else {'near': 'team_b', 'far': 'team_a'}
        if winner is not None and (swap or normal):
            wins[mapping[winner]] += 1
            outcomes.append(dict(rally_id=rid, frame=terminal, winner=mapping[winner], source=reason))
        else:
            winner = None
        measured = []
        for e in entries:
            players = [p for p in e.get('players', []) if p.get('observation_source') in ('full_frame','far_roi','player_roi')
                       and not p.get('id_ambiguous') and p.get('cxy')
                       and all(isinstance(v,(int,float)) and math.isfinite(v) for v in p['cxy'])]
            if correction is not None:
                corrected = []
                for player in players:
                    point = correction @ [*player['cxy'],1.]
                    if np.isfinite(point).all() and abs(point[2])>1e-8:
                        corrected.append(dict(player,cxy=(point[:2]/point[2]).tolist()))
                players = corrected
            measured.append(dict(f=e['f'], players=players))
        measured_positions = _position_samples(measured)
        span = cut-start+1
        expected_frames += max(0,span)
        if calibration.get('status') == 'passed':
            for pid in expected:
                samples = measured_positions.get(pid, [])
                tracked.setdefault(pid,set()).update(s[0] for s in samples)
                # Split at missing pose before applying stride/jitter caps.
                runs = []
                for sample in samples:
                    if not runs or sample[0]-runs[-1][-1][0] > .25*fps:
                        runs.append([])
                    runs[-1].append(sample)
                values = [_player_motion_metrics(run, fps) for run in runs]
                distances[pid] = distances.get(pid, 0.) + sum(v[0] for v in values)
        rows.append(dict(rally_id=rid, start_frame=start, end_frame=end, ball_end_frame=canonical_end,
                         measurement_end_frame=cut,
                         detected_shots=len(strokes.get(rid,[])),stroke_events=strokes.get(rid,[]),
                         outcome_status='supported' if winner is not None else 'unknown',
                         shot_status='estimated' if strokes.get(rid) else 'unknown', reason=reason,
                         observed_ball_frames=sum(observed_centre(e) is not None for e in entries)))
    valid_distances = {f'P{p}': round(d,1) for p,d in distances.items() if len(tracked.get(p,()))>=6}
    coverage = {f'P{p}':round(len(frames)/max(1,expected_frames),3) for p,frames in tracked.items()}
    primary = max(valid_distances, key=valid_distances.get) if valid_distances else None
    total = len(rallies); determined = len(outcomes)
    # A reviewed count replaces the estimate. It does not provide contact
    # timestamps, so keep the raw events and detected_shots for auditing.
    counts = []
    for rally, row in zip(rallies, rows):
        count = rally.get('confirmed_shots')
        if count is not None:
            row.update(confirmed_shots=count, shot_status='human_counted')
        row['shot_count'] = row['detected_shots'] if count is None else count
        counts.append(row['shot_count'])
    reviewed = sum('confirmed_shots' in row for row in rows)
    recognized=sum(counts)
    known_shots = recognized > 0 or reviewed == total > 0
    overall='estimated' if recognized and valid_distances else 'partial' if recognized or valid_distances else 'needs_review'
    quality = dict(version=1, status=overall,
                   shots=dict(status='estimated' if known_shots else 'unknown',
                              human_counted_rallies=reviewed,
                              reason='selected_rally_spans_only' if recognized else 'racket_contacts_not_fully_verified',
                              source=VERSION, scope='selected_rally_spans',
                              rallies_with_events=sum(c>0 for c in counts),total_rallies=total,
                              unassigned_activity_regions=len(review_intervals),
                              unassigned_regions_with_pass2=len(processed_review_intervals),
                              unassigned_contact_candidates=len(unassigned_contacts)),
                   outcomes=dict(status='supported' if total and determined==total else 'partial' if determined else 'unknown',
                                 confirmed=determined, total=total),
                   distance=dict(status=('estimated' if coverage[primary]>=.85 else 'partial') if valid_distances else 'unknown',
                                 coverage=coverage.get(primary,0.),
                                 reason='measured_positions' if valid_distances else
                                 ('pose_coverage_insufficient' if calibration.get('status')=='passed' else calibration.get('reason','calibration_unverified'))),
                   calibration=calibration,
                   skill=dict(status='unavailable',reason='no_validated_skill_scale'))
    pb_score = compute_pickleball_score(
        [next((o['winner'] for o in outcomes if o['rally_id'] == r['id']), None) for r in rallies],
        match_type=video.get('match_type') or 'doubles',
    )
    return dict(video_id=video['id'], status=overall, match_type=video.get('match_type'),
                pickleball_score=dict(
                    team_a=pb_score.team_a_score,
                    team_b=pb_score.team_b_score,
                    serving_team=pb_score.serving_team,
                    server_number=pb_score.server_number,
                    status=pb_score.status,
                ),
                team_a=dict(label='Đội A',side='far',players=[f'P{p}' for p in sorted(anchor_a)], score=wins['team_a'] if determined else None),
                team_b=dict(label='Đội B',side='near',players=[f'P{p}' for p in sorted(anchor_b)], score=wins['team_b'] if determined else None),
                score_kind='supported_rally_wins', switched_sides=switched,
                total_rallies=total, determined_rallies=determined, unknown_rallies=total-determined,
                total_shots=recognized if known_shots else None,
                shot_count_kind='reviewed_and_detected' if reviewed else 'detected_contacts',
                avg_shots_per_rally=round(recognized/total,1) if known_shots else None,
                longest_rally_shots=max(counts) if known_shots else None,
                duration_seconds=round(float(video.get('frame_count') or 0)/fps,1),
                active_duration_seconds=round(sum(r['end_frame']-r['start_frame'] for r in rallies)/fps,1),
                longest_segment_seconds=round(max((r['end_frame']-r['start_frame'] for r in rallies),default=0)/fps,1),
                primary_player_id=int(primary[1:]) if primary else None, primary_player_label=primary,
                primary_player_distance_m=valid_distances.get(primary), player_distances_m=valid_distances,
                player_tracking_coverage=coverage,
                forward_pressure_pct=None, finishing_ability_pct=None,
                metric_quality=quality, outcome_evidence=outcomes, rally_metrics=rows,
                unassigned_contact_candidates=unassigned_contacts)
