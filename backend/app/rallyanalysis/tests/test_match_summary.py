"""Pure-function tests for match_summary.py; no DB or external packages."""
from __future__ import annotations

from ...cv.court import COURT_L, COURT_W, NET_Y
from ..match_summary import (
    _count_rally_shots,
    _debounced_crossings,
    _player_motion_metrics,
    compute_match_summary,
    infer_rally_outcome,
)


def test_debounced_crossings_filters_gaps_and_sorts():
    assert _debounced_crossings([60, 34, 30, 90, 61], 30.0) == [30, 60, 90]
    assert _debounced_crossings([8, 8, 9], 30.0, min_gap_s=0.0) == [8, 9]


def test_count_rally_shots_crossings_and_trailing_hit_cutoff():
    # Two observed points per court side confirm the crossing at frame 4.
    track = [
        {"f": f, "world": [3.0, y], "ball": [500, by]}
        for f, y, by in [(0, 2.0, 100), (1, 2.5, 110), (4, 10.0, 180), (5, 10.5, 190)]
    ]
    track += [{"f": 11, "evt": {"kind": "hit"}}, {"f": 12, "evt": {"kind": "hit"}}]
    assert _count_rally_shots(track, [], 30.0) == 2
    track[-2]["f"] = 11  # earlier than crossing + 0.25s (8 frames)
    track[-1]["f"] = 11
    assert _count_rally_shots(track, [], 30.0) == 1


def test_count_rally_shots_falls_back_to_contact_clusters_without_track():
    contacts = [{"frame_idx": f} for f in [20, 25, 30, 50, 55]]
    assert _count_rally_shots([], contacts, 30.0) == 2
    assert _count_rally_shots([], [], 30.0) == 0


def test_infer_rally_outcome_bounce_rules():
    db = [
        {"f": 10, "world": [3, 2]}, {"f": 12, "world": [3, 2.5]},
        {"f": 25, "world": [3, 9]}, {"f": 28, "world": [3, 9.5], "evt": {"kind": "bounce", "side": "near", "in": True}},
        {"f": 45, "world": [3, 10.8], "evt": {"kind": "bounce", "side": "near", "in": True}},
    ]
    assert infer_rally_outcome(db, 0, 60, 30.0)[:2] == ("far", "double_bounce_winner")

    out = [
        {"f": 5, "world": [3, 10]}, {"f": 7, "world": [3, 9.5]},
        {"f": 20, "world": [3, 3]}, {"f": 35, "world": [3, -0.5], "evt": {"kind": "bounce", "side": "far", "in": False}},
    ]
    assert infer_rally_outcome(out, 0, 50, 30.0)[:2] == ("far", "opponent_out")
    ito = [
        {"f": 15, "world": [3, 3], "evt": {"kind": "bounce", "side": "far", "in": True}},
        {"f": 40, "world": [3, -0.4], "evt": {"kind": "bounce", "side": "far", "in": False}},
    ]
    assert infer_rally_outcome(ito, 0, 60, 30.0)[:2] == ("near", "winner_in_then_out")


def test_last_position_does_not_prove_outcome_and_missing_data_stays_unknown():
    exiting = [{"f": 1, "world": [3, 9]}, {"f": 2, "world": [3, 10]}, {"f": 30, "world": [3, COURT_L + 1]}]
    assert infer_rally_outcome(exiting, 0, 40, 30.0)[:2] == (None, "undetermined")
    dead = [{"f": 1, "world": [3, 2]}, {"f": 2, "world": [3, 3]}, {"f": 30, "world": [3, 4]}]
    assert infer_rally_outcome(dead, 0, 40, 30.0)[:2] == (None, "undetermined")
    assert infer_rally_outcome([], 0, 40, 30.0)[:2] == (None, "no_ball_data")


def test_player_motion_stride_jitter_and_teleport_cap():
    # Dense 0.1s samples are subsampled at 0.2s; sub-deadzone steps add no distance.
    dense = [(f, 3.0, 10.0 - 0.01 * f, "near") for f in [0, 3, 6, 9, 10]]
    dist, _fp, total, side = _player_motion_metrics(dense, 30.0)
    assert side == "near" and total == 2
    assert dist == 0.0
    teleport = [(0, 3.0, 10.0, "near"), (30, 3.0, 0.0, "near")]
    assert _player_motion_metrics(teleport, 30.0)[0] == 0.0


def test_player_motion_forward_velocity_and_kitchen_pressure_both_sides():
    near = [(0, 3, 12, "near"), (30, 3, 11, "near")]
    far = [(0, 3, 1, "far"), (30, 3, 2, "far")]
    assert _player_motion_metrics(near, 30.0)[1:3] == (1, 1)
    assert _player_motion_metrics(far, 30.0)[1:3] == (1, 1)
    near_kitchen = [(0, 3, NET_Y + 1, "near"), (30, 3, NET_Y + 1.1, "near")]
    assert _player_motion_metrics(near_kitchen, 30.0)[1:3] == (1, 1)


def _player(pid: int, team: str, y: float) -> dict:
    return {"id": pid, "team": team, "cxy": [3.0, y]}


def test_compute_match_summary_multi_rally_and_sparse_degradation():
    rallies = [{"id": "a", "start_frame": 0, "end_frame": 60}, {"id": "b", "start_frame": 60, "end_frame": 120}]
    # Positions without terminal proof cannot create a winner.
    overlays = {
        "a": [{"f": 1, "world": [3, 2]}, {"f": 2, "world": [3, 3]}, {"f": 30, "world": [3, 4], "players": [_player(1, "far", 2), _player(2, "near", 11)]}],
        "b": [{"f": 61, "world": [3, COURT_L + 1]}, {"f": 90, "world": [3, COURT_L + 2], "players": [_player(1, "far", 2), _player(2, "near", 11)]}],
    }
    contacts = [{"frame_idx": f} for f in [5, 10, 20, 70, 75, 90]]
    got = compute_match_summary("v", rallies, overlays, contacts, 30.0, frame_count=300, match_type="singles")
    assert got["total_rallies"] == 2 and got["determined_rallies"] == 0
    assert got["team_a"]["score"] is None and got["team_b"]["score"] is None
    assert got["total_shots"] == 3 and got["avg_shots_per_rally"] == 1.5
    assert got["longest_rally_shots"] == 2 and got["duration_seconds"] == 10.0
    assert got["active_duration_seconds"] == 4.0
    assert got["team_a"]["players"] == ["P1"] and got["team_b"]["players"] == ["P2"]
    assert got["forward_pressure_pct"] is None

    empty = compute_match_summary("empty", [], {}, [], 30.0)
    assert empty["team_a"]["score"] is None and empty["team_b"]["score"] is None
    assert empty["primary_player_distance_m"] is None
    assert empty["forward_pressure_pct"] is None and empty["finishing_ability_pct"] is None
    sparse = compute_match_summary("sparse", [{"id": "s", "start_frame": 0, "end_frame": 30}], {"s": []}, [], 30.0)
    assert sparse["determined_rallies"] == 0
    assert sparse["team_a"]["score"] is None and sparse["finishing_ability_pct"] is None


def test_compute_match_summary_tracks_team_scores_across_side_switch():
    rallies = [{"id": "r1", "start_frame": 0, "end_frame": 60}, {"id": "r2", "start_frame": 60, "end_frame": 120}]
    # The roster survives a side switch even when outcomes are unknown.
    overlays = {
        "r1": [
            {"f": 1, "world": [3, 2]},
            {"f": 2, "world": [3, 3], "players": [
                _player(1, "near", 11), _player(2, "near", 11),
                _player(3, "far", 2), _player(4, "far", 2),
            ]},
            {"f": 30, "world": [3, 4]},
        ],
        "r2": [
            {"f": 61, "world": [3, 11]},
            {"f": 62, "world": [3, 10], "players": [
                _player(1, "far", 2), _player(2, "far", 2),
                _player(3, "near", 11), _player(4, "near", 11),
            ]},
            {"f": 90, "world": [3, 9.5]},
        ],
    }
    got = compute_match_summary("sw", rallies, overlays, [], 30.0, frame_count=120, match_type="doubles")
    assert got["switched_sides"] is True
    assert got["team_a"]["players"] == ["P3", "P4"] and got["team_a"]["score"] is None
    assert got["team_b"]["players"] == ["P1", "P2"] and got["team_b"]["score"] is None


def test_infer_rally_outcome_handles_terminal_net_and_tail_out_without_dead_frame():
    # Terminal net fault near end_frame gives point to opposite side.
    sub_net = [
        {"f": 10, "world": [3.0, 4.0]},
        {"f": 55, "world": [3.0, 6.5], "evt": {"kind": "net", "side": "far"}},
    ]
    winner, reason, _ = infer_rally_outcome(sub_net, 0, 60, 30.0)
    assert winner == "near"
    assert reason == "opponent_net"

    # Out-of-bounds bounce in final 1.0s when dead_f is None still resolves.
    sub_out = [
        {"f": 10, "world": [3.0, 10.0]},
        {"f": 48, "world": [7.2, 11.0], "evt": {"kind": "bounce", "side": "near", "in": False}},
    ]
    winner2, reason2, _ = infer_rally_outcome(sub_out, 0, 60, 30.0)
    assert winner2 == "near"
    assert reason2 == "opponent_out"


if __name__ == "__main__":
    import sys

    mod = sys.modules[__name__]
    failures = 0
    for name in dir(mod):
        if name.startswith("test_"):
            try:
                getattr(mod, name)()
                print(f"ok  {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL {name}: {exc}")
    sys.exit(1 if failures else 0)


def test_gap_shots_preserve_unknown_total_and_include_known_zero():
    from app.rallyanalysis.match_summary import _add_gap_shots

    for total, expected in [(None, None), (0, 3), (5, 8)]:
        summary = dict(total_shots=total, total_rallies=2, avg_shots_per_rally=None,
                       metric_quality={'shots': {}})
        _add_gap_shots(summary, 3, [])
        assert summary['total_shots'] == expected
        assert summary['avg_shots_per_rally'] == (expected / 2 if expected else None)
        assert summary['metric_quality']['shots']['manual_confirmed_gap_shots'] == 3
