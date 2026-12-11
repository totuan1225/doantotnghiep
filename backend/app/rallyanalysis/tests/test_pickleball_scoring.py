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
