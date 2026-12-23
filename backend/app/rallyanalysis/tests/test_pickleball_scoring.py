"""Tests for standard Pickleball side-out scoring."""
from app.rallyanalysis.pickleball_scoring import compute_pickleball_score


def test_doubles_initial_0_0_2_side_out_and_scoring():
    # Start: team_a serving at 0-0-2.
    # R1: team_a wins -> 1-0-2
    # R2: team_b wins -> immediate side-out (since server 2), team_b serves at 0-1-1
    # R3: team_b wins -> 1-1-1
    # R4: team_a wins -> team_b moves to server 2 (1-1-2)
    # R5: team_b wins -> 2-1-2 (team_b has 2, team_a has 1)
    # R6: team_a wins -> side-out to team_a at 1-2-1
    state = compute_pickleball_score(
        ['team_a', 'team_b', 'team_b', 'team_a', 'team_b', 'team_a'],
        initial_serving_team='team_a',
        match_type='doubles',
    )
    assert state.team_a_score == 1
    assert state.team_b_score == 2
    assert state.serving_team == 'team_a'
    assert state.server_number == 1
    assert state.status == 'verified'
    assert state.determined_rallies == 6
    assert state.total_rallies == 6


def test_partial_when_chain_has_unknown_rally():
    state = compute_pickleball_score(
        ['team_a', None, 'team_b'],
        initial_serving_team='team_a',
        match_type='doubles',
    )
    assert state.team_a_score == 1
    assert state.team_b_score == 0
    assert state.status == 'partial'
    assert state.determined_rallies == 2
    assert state.total_rallies == 3


def test_singles_side_out():
    state = compute_pickleball_score(
        ['team_a', 'team_b', 'team_b'],
        initial_serving_team='team_a',
        match_type='singles',
    )
    assert state.team_a_score == 1
    assert state.team_b_score == 1
    assert state.serving_team == 'team_b'
    assert state.server_number == 1
    assert state.status == 'verified'


def test_clip_score_separates_reviewed_wins_from_consecutive_points():
    from app.rallyanalysis.pickleball_scoring import apply_clip_score
    summary = dict(rally_metrics=[dict(rally_id=str(i), end_frame=i*10) for i in (1, 2, 3)],
                   outcome_evidence=[dict(rally_id='3', winner='team_b')],
                   team_a={}, team_b={}, metric_quality={'outcomes': {}},
                   rally_coverage=dict(status='reviewed', candidates=[]))
    settings = dict(mode='side_out', starting_server='team_a', server_number=2,
                    start_score_a=0, start_score_b=0)
    reviews = [dict(rally_id=i, winner_team='team_a') for i in ('1', 'stale')]
    apply_clip_score(summary, settings, reviews)
    assert summary['determined_rallies'] == 2
    assert summary['team_a']['score'] == summary['team_b']['score'] == 1
    score = summary['pickleball_score']
    assert (score['team_a'], score['team_b'], score['through_rally']) == (1, 0, 1)
    assert score['stop_reason'] == 'winner'
    reviews.append(dict(rally_id='2', winner_team='team_b'))
    gap = dict(start_frame=15, status='confirmed_play')
    summary['rally_coverage']['candidates'].append(gap)
    apply_clip_score(summary, settings, reviews)
    assert summary['pickleball_score']['stop_reason'] == 'coverage'
    assert summary['pickleball_score']['through_rally'] == 1
    gap['status'] = 'excluded_non_play'
    apply_clip_score(summary, settings, reviews)
    assert summary['pickleball_score']['status'] == 'verified'
    assert summary['pickleball_score']['team_b'] == 1
    apply_clip_score(summary, None, reviews)
    assert summary['pickleball_score']['team_a'] is None


def test_confirmed_play_gap_checks_next_rally_and_stops_at_last():
    from app.rallyanalysis.pickleball_scoring import reconcile_doubles

    rows = [dict(rally_id=i, start_frame=i*10, end_frame=i*10+9) for i in range(2)]
    result = reconcile_doubles(rows, {str(i): dict(winner='team_a') for i in range(2)},
        dict(starting_server='team_a', server_number=1, start_score_a=0, start_score_b=0),
        {}, [dict(frame=5, source='confirmed_play')])
    assert result['through_rally'] == 1
    assert result['stop_reason'] == 'coverage'
