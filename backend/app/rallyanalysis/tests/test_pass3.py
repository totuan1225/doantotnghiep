from app.rallyanalysis.pickleball_scoring import apply_clip_score, reconcile_doubles
from app.rallyanalysis.serve_detector import detect_serves
from app.rallyanalysis.serve_transition import transition
from app.rallyanalysis.scoring_timeline import build_timeline

A, B = 'team_a', 'team_b'
TEAMS = {A: dict(players=['P3', 'P4']), B: dict(players=['P1', 'P2'])}
SETTINGS = dict(mode='side_out', starting_server=A, server_number=2, start_score_a=0, start_score_b=0)
COVERAGE = dict(status='no_unassigned_activity_detected', candidates=[])


def sequence(offset=0, near=False, incoming=False, moving=True):
    poses = [(1, 1, 9), (2, 5, 13.9), (3, 1, 0), (4, 5, 0)]
    if near:
        poses = [(1, 1, 14), (2, 5, 14), (3, 1, 0), (4, 5, 4)]
    entries = []
    for i in range(-20, 31):
        players = []
        for pid, x, y in poses:
            hand = [100, 200] if (pid == (2 if near else 3)) else [600, 200]
            players.append(dict(id=pid, cxy=[x, y], observation_source='full_frame',
                                box=[0, 100, 60, 200], kp=[hand]*17))
        entry = dict(f=i+offset, players=players)
        if i >= 0 or incoming:
            factor = -1 if near else 1
            step = abs(i) if moving else 0
            entry.update(obs=True, ball=[100+factor*step*6, 200+factor*step*6, None, .95])
        entries.append(entry)
    return entries


def test_serve_rejects_return_and_preparation():
    for near in (True, False):
        _, serves = detect_serves(sequence(near=near), TEAMS, 30)
        assert len(serves) == 1 and serves[0]['player_id'] == (2 if near else 3)
        assert not detect_serves(sequence(near=near, incoming=True), TEAMS, 30)[1]
        assert not detect_serves(sequence(near=near, moving=False), TEAMS, 30)[1]


def test_service_rules():
    a = dict(team=A, player_id=3, court='right')
    assert transition(a, dict(a, court='left')) == A
    assert transition(a, dict(a, player_id=4, court='left')) == B
    assert transition(a, dict(a, team=B, player_id=1)) == B
    assert transition(a, dict(a, player_id=None)) is None
    assert transition(a, a) is None


def test_conflicting_review_blocks_first_point():
    summary = {key: val.copy() for key, val in TEAMS.items()}
    summary.update(match_type='doubles', rally_coverage=COVERAGE, metric_quality={'outcomes': {}},
                   rally_metrics=[dict(rally_id='r1', start_frame=20, end_frame=50),
                                  dict(rally_id='r2', start_frame=80, end_frame=110)],
                   outcome_evidence=[])
    apply_clip_score(summary, SETTINGS, [dict(rally_id='r1', winner_team=A)],
                     entries=sequence(20)+sequence(80, near=True), calibration={'status':'passed'})
    assert summary['pickleball_score']['stop_reason'] == 'conflict'
    assert summary['pickleball_score']['team_a'] is None
    assert summary['determined_rallies'] == 0
    assert len(summary['rally_metrics'][0]['outcome_sources']) == 2


def test_unknown_initial_turn_and_later_observation():
    rows = [dict(rally_id=str(i), start_frame=i*40, end_frame=i*40+30,
                 outcome_sources=[], serve=serve) for i, serve in enumerate([
                     dict(team=A, player_id=3, court='right'), None,
                     dict(team=B, player_id=2, court='right')])]
    evidence = {'0': dict(winner=A), '2': dict(winner=B)}
    score = reconcile_doubles(rows, evidence, dict(SETTINGS, starting_server=None), COVERAGE, [])
    assert (score['team_a'], score['team_b']) == (1, 1)
    assert evidence['1']['winner'] == B
    assert rows[0]['score_after']['server_number'] == 2


def test_gap_blocks_inference_and_merges_outside_serve():
    summary = dict(TEAMS, rally_metrics=[dict(start_frame=20, end_frame=50),
                                         dict(start_frame=250, end_frame=280)],
                   rally_coverage=dict(candidates=[dict(status='confirmed_play', start_frame=130,
                                                        end_frame=160, first_crossing_frame=140)]))
    _, gaps, links = build_timeline(summary, sequence(20)+sequence(120)+sequence(250), 30)
    assert links == [False]
    assert len([g for g in gaps if g.get('serve')]) == 1
    assert gaps[0]['frame'] == 120 and gaps[0]['source'] == 'confirmed_play'


def test_extra_serve_fault_enters_score_once_but_not_playback_counts():
    summary = {key: val.copy() for key, val in TEAMS.items()}
    gap = dict(status='confirmed_play', start_frame=115, first_crossing_frame=130, end_frame=141)
    summary.update(match_type='doubles', rally_coverage=dict(status='reviewed', candidates=[gap]),
                   metric_quality={'outcomes': {}}, rally_metrics=[
                       dict(rally_id='r1', start_frame=20, end_frame=50),
                       dict(rally_id='r2', start_frame=170, end_frame=200)],
                   outcome_evidence=[dict(rally_id='r1', winner=B), dict(rally_id='r2', winner=B)])
    # A loses the initial serve. B's first server lands in the kitchen.
    # B's second server wins the next point. No duplicate coverage turn.
    extra = sequence(115, near=True)
    extra[35]['evt'] = dict(kind='bounce')
    last = sequence(170, near=True)
    for e in last:
        e['players'][1]['kp'] = [[600, 200]]*17
    entries = sequence(20)+[dict(f=i) for i in range(51,95)]+extra+last
    calibration = dict(status='passed', homography=[[.01,0,0],[0,.01,5],[0,0,1]])
    apply_clip_score(summary, SETTINGS, [], entries=entries, calibration=calibration)
    score = summary['pickleball_score']
    assert (score['total_turns'], score['total_rallies']) == (3, 2)
    assert (score['through_turn'], score['through_rally']) == (3, 2)
    assert (score['team_a'], score['team_b']) == (0, 1)
    assert summary['determined_rallies'] == 2


def test_no_assumption_after_missing_tracking():
    rows = [dict(rally_id=str(i), start_frame=i*40, end_frame=i*40+30,
                 outcome_sources=[], serve=None) for i in range(2)]
    score = reconcile_doubles(rows, {'0': dict(winner=A), '1': dict(winner=A)},
                              SETTINGS, COVERAGE, [dict(frame=35, source='tracking_gap')])
    assert score['through_rally'] == 1 and score['team_a'] == 1
    assert score['stop_reason'] == 'coverage'



def test_missing_opening_server_uses_observed_serve_not_formation():
    for moving in (True, False):
        summary = {key: val.copy() for key, val in TEAMS.items()}
        summary.update(match_type='doubles', rally_coverage=COVERAGE, metric_quality={'outcomes': {}},
                       rally_metrics=[dict(rally_id='r1', start_frame=20, end_frame=50)],
                       outcome_evidence=[dict(rally_id='r1', winner=A)])
        apply_clip_score(summary, None, [], entries=sequence(20, moving=moving),
                         calibration={'status':'passed'})
        score = summary['pickleball_score']
        if moving:
            assert score['starting_server'] == A and score['team_a'] == 1
            assert score['server_number'] is None
        else:
            assert score['stop_reason'] == 'starting_server' and score['team_a'] is None


def test_extended_outcome_stops_at_next_start(monkeypatch):
    from app.rallyanalysis import rally_end_detector as detector
    rows = [dict(start_frame=0, end_frame=35, measurement_end_frame=20, rally_id='a'),
            dict(start_frame=40, end_frame=70, rally_id='b')]
    def fake(entries, start, end, calibration, fps):
        assert end == 39 and entries[-1]['f'] == 39
        return 'near', 32, 'double_bounce'
    monkeypatch.setattr(detector, 'observed_event_winner', fake)
    result = detector.extended_outcomes(rows, [dict(side='near', team=A), None],
                                        [dict(f=f) for f in range(71)], 30, {}, [], [])
    assert result['a']['winner'] == A
