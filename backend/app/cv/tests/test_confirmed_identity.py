"""ConfirmedIdentityTracker (X.23): a user-drawn P1–P4 anchor must survive
crossings, occlusions and window boundaries — and must abstain rather than
guess when there is no evidence. Pure numpy; no model, GPU or video file."""
from __future__ import annotations

import numpy as np

from ..confirmed_identity import ConfirmedIdentityTracker
from ..players import PlayerObs

W, H = 200, 100


def _obs(box, track_id, court_xy=(0.0, 0.0), team=None):
    team = team or ("near" if box[0] < 100 else "far")
    return PlayerObs(track_id=track_id, box=box, foot_xy=(box[0], box[3]),
                     court_xy=court_xy, team=team)


# Four visually distinct players, laid out left→right at the reference frame.
BOXES = {
    1: (10.0, 20.0, 40.0, 90.0),     # red
    2: (55.0, 20.0, 85.0, 90.0),     # green
    3: (100.0, 20.0, 130.0, 90.0),   # blue
    4: (145.0, 20.0, 175.0, 90.0),   # yellow
}
COLORS = {1: (0, 0, 200), 2: (0, 180, 0), 3: (200, 0, 0), 4: (0, 200, 200)}
PLAYERS = [{"player_id": pid, "box": [x1 / W, y1 / H, x2 / W, y2 / H]}
           for pid, (x1, y1, x2, y2) in BOXES.items()]


def _reference_image():
    frame = np.zeros((H, W, 3), dtype=np.uint8)
    for pid, box in BOXES.items():
        x1, y1, x2, y2 = (int(v) for v in box)
        frame[y1:y2, x1:x2] = COLORS[pid]
    return frame


def _tracker(reference_frame=0):
    return ConfirmedIdentityTracker(_reference_image(), PLAYERS, reference_frame, fps=30)


def _frame_with(boxes_by_pid):
    frame = np.zeros((H, W, 3), dtype=np.uint8)
    for pid, box in boxes_by_pid.items():
        x1, y1, x2, y2 = (int(v) for v in box)
        frame[y1:y2, x1:x2] = COLORS[pid]
    return frame


def _settle(tracker, frame, obs, start):
    for f in range(start, start + tracker.REACQUIRE_FRAMES):
        tracker.assign(frame, obs, frame_idx=f)


def test_reference_frame_is_ground_truth_even_before_appearance():
    tracker = _tracker()
    frame = _reference_image()
    obs = [_obs(BOXES[pid], track_id=pid) for pid in (1, 2, 3, 4)]
    tracker.assign(frame, obs, frame_idx=0)
    assert [o.number for o in obs] == [1, 2, 3, 4]
    assert all(o.identity_ambiguous is False for o in obs)


def test_appearance_keeps_numbers_when_players_swap_sides():
    """The exact BUG-0015 shape: two team-mates cross. Numbers must follow the
    body, not the left/right position."""
    tracker = _tracker()
    tracker.assign(_reference_image(), [_obs(BOXES[p], p) for p in (1, 2)], frame_idx=0)

    swapped = {1: BOXES[2], 2: BOXES[1]}
    frame = _frame_with(swapped)
    # Body colour follows the body: the person now on the left is P2 (green).
    obs = [_obs(swapped[p], track_id=p + 10) for p in (1, 2)]
    _settle(tracker, frame, obs, 10)
    by_box = {o.box: o.number for o in obs}
    assert by_box[BOXES[2]] == 1, "the red player kept P1 after moving right"
    assert by_box[BOXES[1]] == 2, "the green player kept P2 after moving left"


def test_occluded_overlap_is_unlabelled_not_guessed():
    tracker = _tracker()
    tracker.assign(_reference_image(), [_obs(BOXES[p], p) for p in (1, 2)], frame_idx=0)

    # Two boxes partially covering each other, both drawn with P1's colour.
    # Without the overlap guard the clean P1 match would also be handed to the
    # occluded detection; with it, both stay unknown.
    overlapping = {1: BOXES[1], 2: (30.0, 20.0, 60.0, 90.0)}
    frame = np.zeros((H, W, 3), dtype=np.uint8)
    for box in overlapping.values():
        x1, y1, x2, y2 = (int(v) for v in box)
        frame[y1:y2, x1:x2] = COLORS[1]
    obs = [_obs(overlapping[p], track_id=p + 10) for p in (1, 2)]
    tracker.assign(frame, obs, frame_idx=11)
    assert all(o.slot is None for o in obs), "an occluded frame must not invent an ID"
    assert all(o.identity_ambiguous for o in obs)


def test_new_window_keeps_identity_but_drops_continuity_links():
    tracker = _tracker()
    tracker.assign(_reference_image(), [_obs(BOXES[p], p) for p in (1, 2, 3, 4)], frame_idx=0)
    tracker.new_window()

    # Fresh ByteTrack IDs at the next window — same bodies, same numbers.
    frame = _reference_image()
    obs = [_obs(BOXES[pid], track_id=100 + pid) for pid in (1, 2, 3, 4)]
    _settle(tracker, frame, obs, 500)
    assert [o.number for o in obs] == [1, 2, 3, 4]


def test_frames_without_a_decisive_match_abstain():
    tracker = _tracker()
    tracker.assign(_reference_image(), [_obs(BOXES[p], p) for p in (1, 2)], frame_idx=0)

    # P1's box filled with a colour none of the four anchors wear, far from
    # the last known position: no appearance match, no continuity -> unknown.
    frame = np.zeros((H, W, 3), dtype=np.uint8)
    x1, y1, x2, y2 = (int(v) for v in BOXES[1])
    frame[y1:y2, x1:x2] = (128, 128, 128)
    obs = [_obs(BOXES[1], track_id=7)]
    tracker.assign(frame, obs, frame_idx=12)
    assert obs[0].slot is None and obs[0].number is None


def test_assign_numbers_at_serve_never_renumbers():
    tracker = _tracker()
    frame = _reference_image()
    obs = [_obs(BOXES[1], 1), _obs(BOXES[2], 2)]
    tracker.assign(frame, obs, frame_idx=0)
    # A serve-formation frame that calls assign_numbers_at_serve must not
    # re-derive numbers from screen order (the old bug's other half).
    tracker.assign_numbers_at_serve(obs)
    assert [o.number for o in obs] == [1, 2]


def test_detections_without_court_position_are_never_identified():
    tracker = _tracker()
    obs = [PlayerObs(track_id=1, box=BOXES[1], foot_xy=(0, 0), court_xy=None, team="near")]
    tracker.assign(_reference_image(), obs, frame_idx=0)
    assert obs[0].slot is None


def test_singles_anchor_uses_one_slot_per_side():
    players = [PLAYERS[0], PLAYERS[1]]
    tracker = ConfirmedIdentityTracker(_reference_image(), players, 0, fps=30)
    assert [p.player_id for p in tracker.people] == [1, 2]
    # Singles: one player per side, so P1 and P2 are on opposite teams.
    assert [p.group for p in tracker.people] == [0, 1]
    # Doubles: P1/P2 share the near team, P3/P4 the far team.
    doubles = _tracker()
    assert [p.group for p in doubles.people] == [0, 0, 1, 1]


def test_one_decisive_frame_cannot_create_a_new_identity_link():
    tracker = _tracker()
    obs = [_obs(BOXES[3], 99, team="far")]
    tracker.assign(_reference_image(), obs, frame_idx=100)
    assert obs[0].slot is None
    # A noisy next frame breaks the evidence rather than pinning P3 to tid=99.
    tracker.assign(np.zeros((H, W, 3), dtype=np.uint8), obs, frame_idx=101)
    assert obs[0].slot is None
    tracker.assign(_reference_image(), obs, frame_idx=102)
    assert obs[0].slot is None
    _settle(tracker, _reference_image(), obs, 103)
    assert obs[0].number == 3


def test_p3_p4_follow_bodies_after_track_id_reuse_and_crossing():
    tracker = _tracker()
    obs = [_obs(BOXES[p], p, team="far") for p in (3, 4)]
    tracker.assign(_reference_image(), obs, frame_idx=0)
    swapped = {3: BOXES[4], 4: BOXES[3]}
    # ByteTrack IDs now belong to the opposite physical person.
    obs = [_obs(swapped[p], 7 - p, team="far") for p in (3, 4)]
    _settle(tracker, _frame_with(swapped), obs, 30)
    assert [o.number for o in obs] == [3, 4]
    tracker.new_window()
    _settle(tracker, _frame_with(swapped), obs, 300)
    tracker.assign_numbers_at_serve(obs)
    assert [o.number for o in obs] == [3, 4]


def test_continuity_and_reference_do_not_drift_after_many_windows():
    tracker = _tracker()
    reference = [p.features[0].hs_hist.copy() for p in tracker.people]
    for wi in range(10):
        tracker.new_window()
        obs = [_obs(BOXES[p], 100 + p, team="far") for p in (3, 4)]
        _settle(tracker, _reference_image(), obs, 100 + wi * 30)
        assert [o.number for o in obs] == [3, 4]
    assert all(np.array_equal(p.features[0].hs_hist, original)
               for p, original in zip(tracker.people, reference))


def test_single_shirt_view_cannot_turn_near_player_into_opponent():
    tracker = _tracker()
    tracker.assign(_reference_image(), [_obs(BOXES[p],p) for p in (1,2,3,4)],0)
    # P2's front appears like P4. The far team hasn't changed ends.
    frame = _frame_with({1:BOXES[1],4:BOXES[2],3:BOXES[3]})
    obs = [_obs(BOXES[2],2,team='near'), _obs(BOXES[3],3,team='far')]
    _settle(tracker,frame,obs,100)
    assert obs[0].number is None
    assert obs[1].number == 3


def test_complete_teams_can_switch_ends_without_renumbering_people():
    tracker = _tracker()
    tracker.assign(_reference_image(), [_obs(BOXES[p],p) for p in (1,2,3,4)],0)
    tracker.new_window()
    swapped={1:BOXES[3],2:BOXES[4],3:BOXES[1],4:BOXES[2]}
    obs=[_obs(swapped[p],100+p,team='far' if p<=2 else 'near') for p in (1,2,3,4)]
    for f in range(100,108):
        tracker.assign(_frame_with(swapped),obs,f)
    assert [o.number for o in obs] == [1,2,3,4]
    assert [o.team_group for o in obs] == [0,0,1,1]


def test_brief_appearance_noise_uses_continuity_but_expires(monkeypatch):
    tracker=_tracker()
    obs=[_obs(BOXES[1],1)]
    tracker.assign(_reference_image(),obs,0)
    monkeypatch.setattr(tracker,'_person_distance',lambda descriptor,p:.65 if p.player_id==1 else .70)
    monkeypatch.setattr(tracker,'_scores',lambda descriptor,people:sorted((.65 if p.player_id==1 else .70,p.player_id,p) for p in people))
    for f in range(1,5):
        tracker.assign(_reference_image(),obs,f)
        assert obs[0].number==1 and obs[0].identity_source=='continuity'
    tracker.assign(_reference_image(),obs,6)
    assert obs[0].number is None, 'weak appearance cannot perpetuate an old ID indefinitely'


def test_verified_extra_view_does_not_overwrite_owner_reference():
    tracker=_tracker()
    obs=[_obs(BOXES[p],p) for p in (1,2,3,4)]
    for o in obs:o.detection_confidence=.9
    tracker.assign(_reference_image(),obs,0)
    original=tracker.people[0].features[0].v_hist.copy()
    frame=_reference_image()
    x1,y1,x2,y2=map(int,BOXES[1])
    frame[y1:y2,x1:x2]=(0,0,180)
    for f in range(1,16):
        tracker.assign(frame,obs,f)
    assert obs[0].number==1
    assert tracker.people[0].samples
    assert np.array_equal(tracker.people[0].features[0].v_hist,original)


def test_ankle_projection_noise_cannot_break_a_stable_body_link(monkeypatch):
    tracker=_tracker()
    obs=[_obs(BOXES[1],1)]
    tracker.assign(_reference_image(),obs,0)
    monkeypatch.setattr(tracker,'_person_distance',lambda descriptor,p:.65 if p.player_id==1 else .70)
    monkeypatch.setattr(tracker,'_scores',lambda descriptor,people:sorted((.65 if p.player_id==1 else .70,p.player_id,p) for p in people))
    obs[0].court_xy=(5.,5.)
    tracker.assign(_reference_image(),obs,1)
    assert obs[0].number==1 and obs[0].identity_source=='continuity'
    tracker.new_window()
    tracker.assign(_reference_image(),obs,100)
    assert obs[0].number is None, 'pixel continuity must not leak through a window gap'


def _score_scene(monkeypatch, scores):
    from .. import confirmed_identity as module
    tracker=_tracker()
    for p in tracker.people:p.features=p.player_id
    monkeypatch.setattr(module,'_features',lambda image,box,keypoints=None:box[0])
    monkeypatch.setattr(module,'_appearance_distance',lambda descriptor,reference:scores[descriptor].get(reference,1.))
    return tracker


def test_team_assignment_resolves_p4_local_colour_tie_and_rejects_pedestrian(monkeypatch):
    scores={100.:{3:.39,4:.59},145.:{3:.41,4:.36},180.:{3:.61,4:.56}}
    tracker=_score_scene(monkeypatch,scores)
    obs=[_obs(BOXES[3],3,(1.,1.),'far'),_obs(BOXES[4],4,(4.,2.),'far'),
         _obs((180.,10.,198.,50.),20,(6.,-1.),'far')]
    _settle(tracker,_reference_image(),obs,100)
    assert [o.number for o in obs]==[3,4,None]
    assert obs[2].participant is False
    assert not tracker.is_candidate(obs[2],103)
    # The same clearly tracked P4 may run outside the initial court region.
    for f in range(103,130):
        obs[1].court_xy=(4.+(f-102)*.1,2.)
        tracker.assign(_reference_image(),obs[:2],f)
        assert obs[1].number==4


def test_joint_assignment_cannot_force_ids_on_a_truly_ambiguous_team(monkeypatch):
    tracker=_score_scene(monkeypatch,{100.:{3:.4,4:.41},145.:{3:.4,4:.41}})
    obs=[_obs(BOXES[3],3,(1.,1.),'far'),_obs(BOXES[4],4,(4.,2.),'far')]
    _settle(tracker,_reference_image(),obs,100)
    assert all(o.number is None for o in obs)


def test_new_person_with_reused_track_cannot_teleport_into_visible_roster(monkeypatch):
    tracker=_score_scene(monkeypatch,{100.:{3:.1,4:.7},145.:{3:.7,4:.1},180.:{3:.1,4:.7}})
    obs=[_obs(BOXES[3],3,(1.,1.),'far'),_obs(BOXES[4],4,(4.,2.),'far')]
    _settle(tracker,_reference_image(),obs,100)
    stranger=_obs((180.,10.,198.,50.),3,(6.,-1.),'far')
    tracker.assign(_reference_image(),[stranger],103)
    assert stranger.number is None and stranger.participant is False


def test_cutoff_alone_cannot_turn_an_appearance_tie_into_an_identity(monkeypatch):
    tracker=_score_scene(monkeypatch,{100.:{3:.59,4:.61}})
    obs=[_obs(BOXES[3],3,(1.,1.),'far')]
    _settle(tracker,_reference_image(),obs,100)
    assert obs[0].number is None


def test_unconfirmed_detector_id_does_not_break_a_measured_body_link():
    tracker=_tracker()
    obs=[_obs(BOXES[p],p,team='far') for p in (3,4)]
    tracker.assign(_reference_image(),obs,0)
    for f in range(1,8):
        obs[1].track_id=-f
        tracker.assign(_reference_image(),obs,f)
        assert obs[1].number==4
    tracker.new_window()
    tracker.assign(_reference_image(),obs,100)
    assert obs[1].number is None


def test_horizontal_pose_torso_keeps_a_real_appearance_descriptor():
    from ..identity import _torso_crop
    image=_reference_image()
    kp=[[20,50] for _ in range(17)]
    kp[6]=[35,50];kp[12]=[35,51]
    patch=_torso_crop(image,BOXES[1],kp)
    assert patch is not None and patch.shape[0]>=4


def test_noisy_foot_near_net_cannot_move_a_continuous_athlete_to_opponents():
    from ..court import NET_Y
    tracker=_tracker()
    obs=[_obs(BOXES[3],3,(1.,2.),'far'),_obs(BOXES[4],4,(3.,NET_Y-.1),'far')]
    tracker.assign(_reference_image(),obs,0)
    obs[1].court_xy=(3.,NET_Y+.1);obs[1].team='near'
    assert tracker.is_candidate(obs[1],1)
    tracker.assign(_reference_image(),obs,1)
    assert obs[1].number==4 and obs[1].team=='far'
    assert obs[1].court_xy==(3.,NET_Y+.1), 'preserve the measured coordinates'


def test_strong_measured_reacquisition_bridges_short_detector_gap_but_expires():
    tracker=_tracker()
    obs=[_obs(BOXES[p],p,team='far') for p in (3,4)]
    tracker.assign(_reference_image(),obs,0)
    obs[1].track_id=-9
    tracker.assign(_reference_image(),obs,10)
    assert obs[1].number==4
    tracker.assign(_reference_image(),obs,30)
    assert obs[1].number==4
    tracker.assign(_reference_image(),obs,60)
    assert obs[1].number is None


def _weak_end_switch_scene(monkeypatch, matrix=None):
    from types import SimpleNamespace
    from .. import confirmed_identity as module
    tracker = _tracker()
    # One distinctive kit and three similar kits: averaging the complete
    # roster dilutes a real end switch below the original strong margin.
    matrix = matrix or [
        [.655, .512, .533, .534], [.537, .430, .406, .348],
        [.428, .593, .520, .620], [.551, .373, .335, .433],
    ]
    profiles = {id(p.features): i for i, p in enumerate(tracker.people)}
    monkeypatch.setattr(module, '_appearance_distance', lambda descriptor, profile: matrix[descriptor][profiles[id(profile)]])
    monkeypatch.setattr(module, '_legacy_distance', lambda descriptor, profile: matrix[descriptor][profiles[id(profile)]])
    observations = [SimpleNamespace(team=side) for side in ('near', 'near', 'far', 'far')]
    return tracker, observations, list(range(4))


def test_distinctive_reference_witness_confirms_end_switch_with_similar_kits(monkeypatch):
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch)
    references = [p.features for p in tracker.people]
    for f in range(100, 107):
        assert tracker._check_orientation(observations, descriptors, f) is False
        assert tracker._near_group == 0
    assert tracker._check_orientation(observations, descriptors, 107) is True
    assert tracker._near_group == 1
    tracker.new_window()
    assert tracker._near_group == 1
    assert all(p.features is reference for p, reference in zip(tracker.people, references))
    # The same physical roster can switch back without changing any IDs.
    for o in observations:
        o.team = 'far' if o.team == 'near' else 'near'
    for f in range(200, 208):
        tracker._check_orientation(observations, descriptors, f)
    assert tracker._near_group == 0
    assert [p.player_id for p in tracker.people] == [1, 2, 3, 4]


def test_positive_team_margin_without_a_unique_witness_cannot_flip_ends(monkeypatch):
    matrix = [[.48,.45,.41,.43], [.48,.43,.42,.40], [.40,.43,.47,.45], [.43,.40,.45,.47]]
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch, matrix)
    for f in range(100, 130):
        assert tracker._check_orientation(observations, descriptors, f) is True
    assert tracker._near_group == 0


def test_conflicting_reference_witnesses_cannot_confirm_a_weak_switch(monkeypatch):
    matrix = [[.60,.20,.31,.40], [.60,.40,.36,.35], [.10,.60,.40,.40], [.60,.36,.35,.50]]
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch, matrix)
    for f in range(100, 130):
        tracker._check_orientation(observations, descriptors, f)
    assert tracker._near_group == 0


def test_incomplete_team_resets_the_weak_orientation_probe(monkeypatch):
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch)
    for f in range(100, 107):
        tracker._check_orientation(observations, descriptors, f)
    tracker._check_orientation(observations[:3], descriptors[:3], 107)
    for f in range(108, 115):
        tracker._check_orientation(observations, descriptors, f)
        assert tracker._near_group == 0
    tracker._check_orientation(observations, descriptors, 115)
    assert tracker._near_group == 1


def test_weak_switch_observation_streak_scales_with_fps(monkeypatch):
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch)
    tracker.fps = 60
    for f in range(100, 114):
        tracker._check_orientation(observations, descriptors, f)
        assert tracker._near_group == 0
    tracker._check_orientation(observations, descriptors, 114)
    assert tracker._near_group == 1



def test_strong_mean_margin_cannot_override_a_conflicting_reference(monkeypatch):
    matrix = [[.70,.70,.10,.70], [.70,.70,.70,.10], [.40,.70,.10,.70], [.70,.10,.70,.70]]
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch, matrix)
    # Three of four appearance costs favour the other end; the remaining
    # distinctive reference still says that its physical team did not move.
    for f in range(100, 130):
        assert tracker._check_orientation(observations, descriptors, f) is True
    assert tracker._near_group == 0


def test_strong_unanimous_reference_switch_still_confirms_in_three_frames(monkeypatch):
    matrix = [[.70,.70,.10,.70], [.70,.70,.70,.10], [.10,.70,.70,.70], [.70,.10,.70,.70]]
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch, matrix)
    for f in (100,101):
        assert tracker._check_orientation(observations, descriptors, f) is False
    assert tracker._check_orientation(observations, descriptors, 102) is True
    assert tracker._near_group == 1


def test_recent_reference_witness_blocks_a_brief_reverse_until_source_time_expires(monkeypatch):
    matrix = [[.70,.70,.10,.70], [.70,.70,.70,.10], [.40,.70,.10,.70], [.70,.10,.70,.70]]
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch, matrix)
    tracker._check_orientation(observations, descriptors, 100)
    # The clear current-end witness disappears from this pose, while three
    # similar kits make a strong, misleading opposite-end mean.
    matrix[2] = [.10,.70,.70,.70]
    for f in range(101, 116):
        assert tracker._check_orientation(observations, descriptors, f) is False
        assert tracker._near_group == 0
    # A sustained actual switch remains possible after the evidence expires.
    for f in (116,117):
        assert tracker._check_orientation(observations, descriptors, f) is False
    assert tracker._check_orientation(observations, descriptors, 118) is True
    assert tracker._near_group == 1


def test_new_window_discards_orientation_witness_but_preserves_physical_roster(monkeypatch):
    matrix = [[.70,.70,.10,.70], [.70,.70,.70,.10], [.40,.70,.10,.70], [.70,.10,.70,.70]]
    tracker, observations, descriptors = _weak_end_switch_scene(monkeypatch, matrix)
    tracker._check_orientation(observations, descriptors, 100)
    tracker.new_window()
    matrix[2] = [.10,.70,.70,.70]
    for f in (101,102,103):
        tracker._check_orientation(observations, descriptors, f)
    assert tracker._near_group == 1
    assert [p.player_id for p in tracker.people] == [1,2,3,4]


def test_white_shirt_teammates_keep_identity_from_shoes_when_positions_change():
    from ..confirmed_identity import _features, _appearance_distance
    # Same central shirt and shorts, with opposite shoe luminance and a side
    # panel that the central torso patch cannot see.
    image=np.full((180,240,3),(155,95,55),dtype=np.uint8)
    boxes=[(20.,10.,85.,170.),(145.,10.,210.,170.)]
    def paint(frame,box,dark):
        x,y,x2,y2=map(int,box)
        frame[y:y2,x:x2]=(155,95,55)
        frame[y+20:y+85,x+8:x2-8]=(225,225,225)
        frame[y+85:y+125,x+12:x2-12]=(25,25,25)
        frame[y2-22:y2,x+12:x2-12]=(25,25,25) if dark else (235,235,235)
        if dark:frame[y+23:y+83,x2-18:x2-8]=(20,25,210)
    paint(image,boxes[0],False);paint(image,boxes[1],True)
    profiles=[_features(image,box) for box in boxes]
    moved=image.copy();paint(moved,boxes[0],True);paint(moved,boxes[1],False)
    descriptors=[_features(moved,box) for box in boxes]
    assert _appearance_distance(descriptors[0],profiles[1])+.08<_appearance_distance(descriptors[0],profiles[0])
    assert _appearance_distance(descriptors[1],profiles[0])+.08<_appearance_distance(descriptors[1],profiles[1])
    # Independent kit evidence must not modify the team-orientation cues.
    assert all(len(p)==4 for p in profiles)


def test_cropped_or_missing_ankles_cannot_supply_a_shoe_descriptor():
    from ..confirmed_identity import _features
    frame=np.full((100,100,3),200,dtype=np.uint8)
    assert _features(frame,(10.,10.,60.,120.))[3] is None
    assert _features(frame,(10.,10.,60.,90.),[[0.,0.] for _ in range(17)])[3] is None


def test_extended_features_read_legacy_two_region_descriptors():
    from ..confirmed_identity import _features, _appearance_distance
    descriptor=_features(_reference_image(),BOXES[1])
    assert _appearance_distance(descriptor,descriptor[:2])==0.


def test_prepared_roster_and_assign_count_each_source_frame_only_once():
    tracker=_tracker()
    swapped={1:BOXES[3],2:BOXES[4],3:BOXES[1],4:BOXES[2]}
    frame=_frame_with(swapped)
    observations=[_obs(swapped[p],p+10,team='far' if p<3 else 'near') for p in (1,2,3,4)]
    for f in (100,101):
        assert tracker.observe_orientation(frame,observations,f) is False
        assert tracker.observe_orientation(frame,observations,f) is False
        tracker.assign(frame,observations,f)
        assert tracker._near_group==0
        assert all(o.number is None for o in observations)
        assert all(o.participant is True for o in observations)
    assert tracker.observe_orientation(frame,observations,102) is True
    for f in (102,103,104):tracker.assign(frame,observations,f)
    assert tracker._near_group==1
    assert [o.number for o in observations]==[1,2,3,4]


def test_partial_primary_roster_leaves_roi_enriched_orientation_streak_intact():
    tracker=_tracker()
    swapped={1:BOXES[3],2:BOXES[4],3:BOXES[1],4:BOXES[2]}
    frame=_frame_with(swapped)
    observations=[_obs(swapped[p],p+10,team='far' if p<3 else 'near') for p in (1,2,3,4)]
    for f in (100,101,102):
        assert tracker.observe_orientation(frame,observations[:3],f) is None
        tracker.assign(frame,observations,f)
    assert tracker._near_group==1
