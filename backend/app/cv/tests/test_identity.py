"""Regression test for the player-identity swap bug confirmed on real data
(singles clip 9ac7be49..., near-team slot 2 -> slot 1 flip at frame 10453):
a continuously-tracked identity lost to one dormant for 1467 frames because a
single noisy torso-histogram reading outweighed a decisive position gap. The
fix (STICKY_BONUS in identity.py) must keep the recently-tracked identity
unless the challenger's cost is winning by more than the bonus can offset.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..identity import PlayerIdentityTracker, _Identity, _circular_ema, _dominant_color, _hue_dist


@dataclass
class _Obs:
    court_xy: tuple[float, float]


def test_sticky_bonus_keeps_continuously_tracked_identity():
    t = PlayerIdentityTracker()
    frame_idx = 10453

    # slot A: matched one frame ago, 0.4m from the new detection (real player).
    a = _Identity(id=1, team="near", court_xy=(0.65, 12.88), last_frame=frame_idx - 1)
    # slot B: dormant for 1467 frames, 3.1m from the new detection (stale ghost).
    b = _Identity(id=2, team="near", court_xy=(3.06, 14.18), last_frame=frame_idx - 1467)
    t._identities = [a, b]
    t._next_id = 3

    det = _Obs(court_xy=(0.24, 12.87))

    # Rig appearance so, on cost alone (pre-fix), B would win: perfect
    # appearance match to B (app=0), worst possible to A (app=1) — the exact
    # kind of single-frame histogram noise observed on the real clip.
    cost_a = t._cost(det, hist=None, dom=None, idn=a, frame_idx=frame_idx)  # -> app defaults to 1.0
    cost_b_no_bonus_equiv = 3.11 / t.POS_SCALE + 0.0  # app=0 case for B

    # With the sticky bonus, A's continuity discount must be enough to beat
    # B even though B's raw (pos+app) cost is near its floor.
    assert cost_a < cost_b_no_bonus_equiv, (
        "hysteresis bonus should let the continuously-tracked identity win "
        "over a long-dormant one even when the challenger's appearance term "
        "is as favorable as it can possibly be")


def test_sticky_bonus_decays_so_real_occlusion_recovery_still_works():
    t = PlayerIdentityTracker()
    frame_idx = 500
    # Both identities long-dormant (past STICKY_WINDOW) -> no bonus applies,
    # position/appearance alone decide, exactly as before the fix.
    a = _Identity(id=1, team="near", court_xy=(0.0, 0.0), last_frame=frame_idx - 50)
    b = _Identity(id=2, team="near", court_xy=(5.0, 5.0), last_frame=frame_idx - 50)
    t._identities = [a, b]

    det = _Obs(court_xy=(5.1, 5.1))  # clearly closer to b
    assert t._cost(det, None, None, a, frame_idx) > t._cost(det, None, None, b, frame_idx)


@dataclass
class _FullObs:
    court_xy: tuple[float, float]
    team: str
    box: tuple[float, float, float, float] = (0.0, 0.0, 10.0, 10.0)
    keypoints: list = None
    slot: int | None = None
    number: int | None = None
    track_id: int = 0


def test_max_per_team_caps_singles_at_one_identity_per_side():
    """Root-cause regression for the 'singles clip tracks 4 players' bug:
    max_per_team=1 (singles) must never create a 2nd persistent identity on
    the same side, even when a 2nd detection is real and well-separated —
    it force-binds to the existing slot (or is dropped as noise) instead,
    exactly as MAX_PER_TEAM=2 already did for a 3rd doubles detection."""
    t = PlayerIdentityTracker(max_per_team=1)
    frame = np.zeros((20, 20, 3), dtype=np.uint8)

    o1 = _FullObs(court_xy=(0.0, 0.0), team="near")
    t.assign(frame, [o1], frame_idx=0)
    assert o1.slot is not None

    # A second, clearly distinct near-side detection one frame later — in
    # doubles (max_per_team=2) this would get its own slot; in singles it
    # must not.
    o2 = _FullObs(court_xy=(8.0, 8.0), team="near")
    t.assign(frame, [o2], frame_idx=1)
    assert len(t._team_ids("near")) == 1, "singles must never grow past 1 identity per side"


def test_max_per_team_two_is_unchanged_default():
    t = PlayerIdentityTracker()  # default, same as before this change
    assert t.MAX_PER_TEAM == 2


def test_hue_dist_is_circular():
    # Red sits at both ends of OpenCV's 0-180 hue range — a naive |a-b|
    # would call these maximally different; circularly they're near-identical.
    assert _hue_dist(2.0, 178.0) < 0.05
    assert _hue_dist(0.0, 90.0) == 1.0  # opposite hues, max distance


def test_circular_ema_crosses_the_hue_boundary_correctly():
    # Averaging 2 and 178 linearly gives ~90 (a totally different colour).
    # The circular EMA must step toward the short way around (through 0/180).
    result = _circular_ema(178.0, 2.0, alpha=0.5)
    assert result < 10 or result > 170, f"expected near the 0/180 boundary, got {result}"


def test_dominant_color_none_when_hist_is_none():
    assert _dominant_color(None) is None


def test_same_kit_doubles_pair_flagged_ambiguous_on_crossing():
    """The failure case the task calls out by name: two same-team players in
    near-identical kit, crossing paths (both position and colour close) —
    must be flagged, not silently resolved to a coin-flip pick."""
    t = PlayerIdentityTracker(max_per_team=2)
    frame = np.zeros((20, 20, 3), dtype=np.uint8)

    a = _Identity(id=1, team="near", court_xy=(0.0, 0.0),
                  dom_hue=60.0, dom_sat=120.0, dom_conf=0.3, last_frame=-1)
    b = _Identity(id=2, team="near", court_xy=(0.3, 0.3),
                  dom_hue=61.0, dom_sat=118.0, dom_conf=0.3, last_frame=-1)
    t._identities = [a, b]
    t._next_id = 3

    # Two detections near BOTH identities' positions, with no usable crop
    # (keypoints=None -> _torso_hist/-dominant_color both return None for the
    # tiny synthetic frame) — position alone can't separate a 0.3m gap either.
    o1 = _FullObs(court_xy=(0.05, 0.05), team="near")
    o2 = _FullObs(court_xy=(0.25, 0.25), team="near")
    t._assign_team(frame, [o1, o2], "near", frame_idx=0)

    assert o1.slot is None and o2.slot is None
    assert o1.identity_ambiguous and o2.identity_ambiguous, (
        "a genuine near-tie between two same-team identities must be flagged")


def test_decisive_match_is_not_flagged_ambiguous():
    """Sanity check the flag isn't just always True: identities far apart in
    both position and colour must NOT be flagged."""
    t = PlayerIdentityTracker(max_per_team=2)
    frame = np.zeros((20, 20, 3), dtype=np.uint8)

    a = _Identity(id=1, team="near", court_xy=(0.0, 0.0), last_frame=-1)
    b = _Identity(id=2, team="near", court_xy=(10.0, 10.0), last_frame=-1)
    t._identities = [a, b]
    t._next_id = 3

    o1 = _FullObs(court_xy=(0.1, 0.1), team="near")
    o2 = _FullObs(court_xy=(9.9, 9.9), team="near")
    t._assign_team(frame, [o1, o2], "near", frame_idx=0)

    assert not o1.identity_ambiguous and not o2.identity_ambiguous


def _painted_frame(players_boxes_bgr: list[tuple[tuple[float, float, float, float], tuple[int, int, int]]]) -> np.ndarray:
    img = np.zeros((200, 200, 3), dtype=np.uint8)
    for (x1, y1, x2, y2), bgr in players_boxes_bgr:
        img[int(y1):int(y2), int(x1):int(x2)] = bgr
    return img


def test_court_end_switch_keeps_doubles_player_ids_and_numbers():
    """When Team 1 (white shirts, P1-P2) starts on `near` and Team 2 (black+blue,
    P3-P4) starts on `far`, switching court sides in a later window must keep
    white as P1-P2 on `far` and black+blue as P3-P4 on `near`."""
    t = PlayerIdentityTracker(max_per_team=2)
    b1, b2, b3, b4 = (20, 120, 60, 180), (120, 120, 160, 180), (20, 20, 60, 80), (120, 20, 160, 80)
    white = (225, 225, 225)
    black = (20, 20, 20)
    blue = (210, 80, 20)

    f1 = _painted_frame([(b1, white), (b2, white), (b3, black), (b4, blue)])
    for fi in range(3):
        obs = [
            _FullObs(court_xy=(1.5, 11.0), team="near", box=b1),
            _FullObs(court_xy=(4.5, 11.0), team="near", box=b2),
            _FullObs(court_xy=(1.5, 2.0), team="far", box=b3),
            _FullObs(court_xy=(4.5, 2.0), team="far", box=b4),
        ]
        t.assign(f1, obs, frame_idx=fi)
        if fi == 0:
            t.assign_numbers_at_serve(obs)
    assert [o.number for o in obs] == [1, 2, 3, 4]

    # Switch sides in next window: black + blue move to near; whites move to far.
    t.new_window()
    f2 = _painted_frame([(b1, black), (b2, blue), (b3, white), (b4, white)])
    swapped_obs = [
        _FullObs(court_xy=(1.5, 11.0), team="near", box=b1),
        _FullObs(court_xy=(4.5, 11.0), team="near", box=b2),
        _FullObs(court_xy=(1.5, 2.0), team="far", box=b3),
        _FullObs(court_xy=(4.5, 2.0), team="far", box=b4),
    ]
    t.assign(f2, swapped_obs, frame_idx=100)
    t.assign_numbers_at_serve(swapped_obs)

    assert swapped_obs[0].slot == 3 and swapped_obs[0].number == 3
    assert swapped_obs[1].slot == 4 and swapped_obs[1].number == 4
    # Identical white kits after a gap cannot establish which person is which.
    # Preserve the profiles but abstain instead of guessing from screen order.
    assert swapped_obs[2].slot is None and swapped_obs[3].slot is None
    assert swapped_obs[2].identity_ambiguous and swapped_obs[3].identity_ambiguous


def test_court_end_switch_keeps_singles_player_ids_and_hysteresis():
    """Singles P1 (white) vs P2 (blue) preserve IDs across end switch, while
    identical kits do not false-flip across windows."""
    t = PlayerIdentityTracker(max_per_team=1)
    b_near, b_far = (60, 120, 110, 180), (60, 20, 110, 80)
    white, blue = (225, 225, 225), (210, 80, 20)
    f1 = _painted_frame([(b_near, white), (b_far, blue)])
    obs1 = [
        _FullObs(court_xy=(3.0, 11.0), team="near", box=b_near),
        _FullObs(court_xy=(3.0, 2.0), team="far", box=b_far),
    ]
    t.assign(f1, obs1, frame_idx=0)
    t.assign_numbers_at_serve(obs1)
    assert [o.number for o in obs1] == [1, 2]

    t.new_window()
    f2 = _painted_frame([(b_near, blue), (b_far, white)])
    obs2 = [
        _FullObs(court_xy=(3.0, 11.0), team="near", box=b_near),
        _FullObs(court_xy=(3.0, 2.0), team="far", box=b_far),
    ]
    t.assign(f2, obs2, frame_idx=50)
    assert [o.number for o in obs2] == [2, 1]

    # Identical kits: keep previous orientation without false flipping.
    t_same = PlayerIdentityTracker(max_per_team=1)
    f_id = _painted_frame([(b_near, white), (b_far, white)])
    o_a = [_FullObs(court_xy=(3.0, 11.0), team="near", box=b_near),
           _FullObs(court_xy=(3.0, 2.0), team="far", box=b_far)]
    t_same.assign(f_id, o_a, frame_idx=0)
    t_same.new_window()
    o_b = [_FullObs(court_xy=(3.0, 11.0), team="near", box=b_near),
           _FullObs(court_xy=(3.0, 2.0), team="far", box=b_far)]
    for fi in range(1, 6):
        t_same.assign(f_id, o_b, frame_idx=fi)
    assert t_same.near_group == 0 and [o.number for o in o_b] == [1, 2]


def test_late_flip_reconciles_early_window_frames():
    """If the first frame of a swapped window only sees the near side, the next
    frame seeing both sides reconciles frame 0 cleanly via consume_reconciled()."""
    t = PlayerIdentityTracker(max_per_team=1)
    b_near, b_far = (60, 120, 110, 180), (60, 20, 110, 80)
    white, blue = (225, 225, 225), (210, 80, 20)
    f1 = _painted_frame([(b_near, white), (b_far, blue)])
    t.assign(f1, [
        _FullObs(court_xy=(3.0, 11.0), team="near", box=b_near),
        _FullObs(court_xy=(3.0, 2.0), team="far", box=b_far),
    ], frame_idx=0)

    t.new_window()
    f2 = _painted_frame([(b_near, blue), (b_far, white)])
    early_obs = [_FullObs(court_xy=(3.0, 11.0), team="near", box=b_near)]
    t.assign(f2, early_obs, frame_idx=10)
    assert early_obs[0].slot is None  # no confident wrong ID before the flip

    next_obs = [
        _FullObs(court_xy=(3.0, 11.0), team="near", box=b_near),
        _FullObs(court_xy=(3.0, 2.0), team="far", box=b_far),
    ]
    t.assign(f2, next_obs, frame_idx=11)
    rec = t.consume_reconciled()
    assert rec and rec[0][0] == 10 and early_obs[0].slot == 2
    assert [o.slot for o in next_obs] == [2, 1]


def test_partial_serve_never_duplicates_player_numbers():
    """Calling assign_numbers_at_serve when only one far player is visible
    must not assign a duplicate number=3 to slot 4 while leaving slot 3 as 3."""
    t = PlayerIdentityTracker(max_per_team=2)
    b_n1, b_n2 = (20, 120, 70, 180), (100, 120, 150, 180)
    b_f1, b_f2 = (20, 20, 70, 80), (100, 20, 150, 80)
    white, cyan, red = (225, 225, 225), (200, 200, 30), (30, 30, 210)
    # Initial frame sees both far players so slots 3 & 4 exist.
    f0 = _painted_frame([(b_n1, white), (b_n2, cyan), (b_f1, red), (b_f2, white)])
    t.assign(f0, [
        _FullObs(court_xy=(1.5, 11.0), team="near", box=b_n1),
        _FullObs(court_xy=(4.5, 11.0), team="near", box=b_n2),
        _FullObs(court_xy=(1.5, 2.0), team="far", box=b_f1),
        _FullObs(court_xy=(4.5, 2.0), team="far", box=b_f2),
    ], frame_idx=0)
    # Serve check sees only right-side far player (slot 4); must NOT overwrite number=3!
    partial = [
        _FullObs(court_xy=(1.5, 11.0), team="near", box=b_n1),
        _FullObs(court_xy=(4.5, 11.0), team="near", box=b_n2),
        _FullObs(court_xy=(4.5, 2.0), team="far", box=b_f2),
    ]
    t.assign(f0, partial, frame_idx=1)
    t.assign_numbers_at_serve(partial)
    assert partial[2].slot == 4 and partial[2].number == 4


def test_mid_window_court_switch_inside_continuous_run():
    """If teams walk across the net mid-window inside a single continuous Pass 2
    run without new_window(), appearance EMA must pause and orientation must
    flip after MID_SWITCH_FRAMES sustained multi-team frames."""
    t = PlayerIdentityTracker(max_per_team=1)
    b_near, b_far = (60, 120, 110, 180), (60, 20, 110, 80)
    white, blue = (225, 225, 225), (210, 80, 20)
    f_normal = _painted_frame([(b_near, white), (b_far, blue)])
    f_swapped = _painted_frame([(b_near, blue), (b_far, white)])

    for fi in range(0, 10):
        t.assign(f_normal, [
            _FullObs(court_xy=(3.0, 11.0), team="near", box=b_near),
            _FullObs(court_xy=(3.0, 2.0), team="far", box=b_far),
        ], frame_idx=fi)
    assert t.near_group == 0

    for fi in range(10, 10 + t.MID_SWITCH_FRAMES + 2):
        obs = [
            _FullObs(court_xy=(3.0, 11.0), team="near", box=b_near),
            _FullObs(court_xy=(3.0, 2.0), team="far", box=b_far),
        ]
        t.assign(f_swapped, obs, frame_idx=fi)
    assert t.near_group == 1
    assert [o.number for o in obs] == [2, 1]


def test_staggered_crossover_does_not_poison_team_profile():
    """When one opposing-kit player walks across before both teams settle on
    switched halves mid-window, established kit profiles must resist overwrite
    so the switch still detects cleanly once all players arrive."""
    t = PlayerIdentityTracker(max_per_team=2)
    b_n1, b_n2 = (20, 120, 70, 180), (100, 120, 150, 180)
    b_f1, b_f2 = (20, 20, 70, 80), (100, 20, 150, 80)
    white, cyan, red = (225, 225, 225), (200, 200, 30), (30, 30, 210)
    f_norm = _painted_frame([(b_n1, white), (b_n2, cyan), (b_f1, white), (b_f2, red)])
    f_stag = _painted_frame([(b_n1, white), (b_n2, red), (b_f1, white)])
    f_swap = _painted_frame([(b_n1, white), (b_n2, red), (b_f1, white), (b_f2, cyan)])

    for fi in range(0, 20):
        t.assign(f_norm, [
            _FullObs(court_xy=(1.5, 11.0), team="near", box=b_n1),
            _FullObs(court_xy=(4.5, 11.0), team="near", box=b_n2),
            _FullObs(court_xy=(1.5, 2.0), team="far", box=b_f1),
            _FullObs(court_xy=(4.5, 2.0), team="far", box=b_f2),
        ], frame_idx=fi)
    assert t.near_group == 0

    # Simulate 30 staggered frames where red enters near while cyan is temporarily missing.
    for fi in range(20, 50):
        t.assign(f_stag, [
            _FullObs(court_xy=(1.5, 11.0), team="near", box=b_n1),
            _FullObs(court_xy=(4.5, 11.0), team="near", box=b_n2),
            _FullObs(court_xy=(1.5, 2.0), team="far", box=b_f1),
        ], frame_idx=fi)

    # Once cyan appears on far, switch confirms within MID_SWITCH_FRAMES.
    for fi in range(50, 50 + t.MID_SWITCH_FRAMES + 2):
        obs = [
            _FullObs(court_xy=(1.5, 11.0), team="near", box=b_n1),
            _FullObs(court_xy=(4.5, 11.0), team="near", box=b_n2),
            _FullObs(court_xy=(1.5, 2.0), team="far", box=b_f1),
            _FullObs(court_xy=(4.5, 2.0), team="far", box=b_f2),
        ]
        t.assign(f_swap, obs, frame_idx=fi)
    assert t.near_group == 1
    assert {o.number for o in obs if o.team == "near"} == {3, 4}
    assert {o.number for o in obs if o.team == "far"} == {1, 2}


def test_legacy_tracker_checks_reused_ids_against_original_person():
    from ..players import PlayerObs
    b1, b2 = (20, 20, 60, 80), (120, 20, 160, 80)
    white, blue = (225, 225, 225), (210, 80, 20)
    frame = _painted_frame([(b1, white), (b2, blue)])
    tracker = PlayerIdentityTracker()

    def observations():
        return [PlayerObs(track_id=1, box=b1, foot_xy=(40, 80), court_xy=(1., 2.), team="far"),
                PlayerObs(track_id=2, box=b2, foot_xy=(140, 80), court_xy=(5., 2.), team="far")]

    obs = observations()
    tracker.assign(frame, obs, 0)
    assert [o.number for o in obs] == [3, 4]
    original = tracker._identities[0].reference.hs_hist.copy()
    swapped = _painted_frame([(b1, blue), (b2, white)])
    for f in range(30, 35):
        obs = observations()  # same track IDs, different bodies
        tracker.assign(swapped, obs, f)
    assert [o.number for o in obs] == [4, 3]
    tracker.assign_numbers_at_serve(obs)  # first serve was detected after crossing
    assert [o.number for o in obs] == [4, 3]
    assert np.array_equal(tracker._identities[0].reference.hs_hist, original)


def test_legacy_ambiguous_frame_does_not_update_profile():
    from ..players import PlayerObs
    b1, b2 = (20, 20, 60, 80), (120, 20, 160, 80)
    frame = _painted_frame([(b1, (225, 225, 225)), (b2, (225, 225, 225))])
    tracker = PlayerIdentityTracker()
    def observations():
        return [PlayerObs(track_id=i+1, box=box, foot_xy=(40,80), court_xy=(i*4., 2.), team="far")
                for i, box in enumerate((b1,b2))]
    tracker.assign(frame, observations(), 0)
    hist = [p.hist.copy() for p in tracker._identities]
    tracker.new_window()
    obs = observations()
    tracker.assign(frame, obs, 100)
    assert all(o.slot is None and o.identity_ambiguous for o in obs)
    assert all(np.array_equal(p.hist, old) for p, old in zip(tracker._identities, hist))


if __name__ == "__main__":
    test_sticky_bonus_keeps_continuously_tracked_identity()
    test_sticky_bonus_decays_so_real_occlusion_recovery_still_works()
    test_max_per_team_caps_singles_at_one_identity_per_side()
    test_max_per_team_two_is_unchanged_default()
    test_hue_dist_is_circular()
    test_circular_ema_crosses_the_hue_boundary_correctly()
    test_dominant_color_none_when_hist_is_none()
    test_same_kit_doubles_pair_flagged_ambiguous_on_crossing()
    test_decisive_match_is_not_flagged_ambiguous()
    test_court_end_switch_keeps_doubles_player_ids_and_numbers()
    test_court_end_switch_keeps_singles_player_ids_and_hysteresis()
    test_late_flip_reconciles_early_window_frames()
    test_partial_serve_never_duplicates_player_numbers()
    test_mid_window_court_switch_inside_continuous_run()
    test_staggered_crossover_does_not_poison_team_profile()
    print("identity self-check OK")
