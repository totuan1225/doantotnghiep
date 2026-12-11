"""Raw pose retention, calibrated recovery and spectator regression, no GPU."""
from __future__ import annotations

import numpy as np
import torch
import pytest
from ultralytics.engine.results import Results

from .. import players
from ..players import PoseTracker
from ..pose_observations import PlayerContinuation, PoseDetection, decode, far_roi, ground_contact, placement, same_detection
from ..players import PlayerObs


def result(boxes):
    return Results(np.zeros((600,800,3),np.uint8),path='synthetic',names={0:'person'},
                   boxes=torch.tensor([list(b)+[.9,0] for b in boxes],dtype=torch.float32).reshape(-1,6))


def tracker(monkeypatch, responses, H=None, recover=False):
    class Model:
        def predict(self,*args,**kwargs):
            return [responses.pop(0)]
    monkeypatch.setattr(players,'_build_model',lambda _:Model())
    monkeypatch.setattr(players,'_openvino_pose_dir',lambda _:None)
    monkeypatch.setattr(players,'ultralytics_device',lambda:'cpu')
    return PoseTracker(H,track_sequence=True,recover_missing=recover)


def test_new_detection_is_kept_while_other_tracks_are_already_active(monkeypatch):
    a,b,c=(300,200,360,350),(440,200,500,350),(390,400,450,550)
    t=tracker(monkeypatch,[result([a,b]),result([a,b,c]),result([a,b,c])])
    image=np.zeros((600,800,3),np.uint8)
    assert len(t.update(image))==2
    obs=t.update(image)
    assert len(obs)==3, 'ByteTrack activation must not hide the third real detection'
    assert obs[2].track_id<0
    assert len(t.update(image))==3


def test_low_confidence_ankles_cannot_move_person_outside_court():
    kp=[[0.,0.] for _ in range(17)]
    kp[15]=kp[16]=[1000.,1000.]
    d=PoseDetection((300,200,360,350),.9,kp,[.1]*17)
    H=np.diag([.01,.01,1.])
    assert ground_contact(d)==(330.,350.)
    assert placement(d,H,800,600)[-1] is None
    d.kp_conf[15]=d.kp_conf[16]=.9
    assert placement(d,H,800,600)[-1]=='court_filter'


def test_sideline_guard_keeps_reaching_player_but_rejects_bench():
    H=np.eye(3)
    def d(x):return PoseDetection((x-.2,9.,x+.2,11.),.9,[],[])
    assert placement(d(6.3),H,20,20)[-1] is None
    assert placement(d(6.84),H,20,20)[-1]=='court_filter'


def test_roi_contains_heads_above_far_ground_plane_and_is_clipped():
    H=np.array([[.02,0.,-10.],[0.,.05,-10.],[0.,0.,1.]])
    roi=far_roi(H,1920,1080)
    assert roi is not None
    assert 0<=roi[0]<roi[2]<=1920 and 0<=roi[1]<roi[3]<=1080
    assert roi[1]<=100, 'crop must include the torso above the projected far baseline'
    assert far_roi(np.zeros((3,3)),1920,1080) is None


def test_crop_offset_preserves_missing_keypoints():
    r=result([(1,2,30,60)])
    r.keypoints=type('Keypoints',(),{'xy':torch.tensor([[[0.,0.],[4.,5.]]]),'conf':torch.tensor([[0.,.8]])})()
    d=decode(r,(100,200),'far_roi')[0]
    assert d.box==(101.,202.,130.,260.)
    assert d.keypoints==[[0.,0.],[104.,205.]]


def test_far_recovery_merges_boxes_once_and_keeps_provenance(monkeypatch):
    H=np.diag([.01,.025,1.])
    near1,near2,far1,far2=(220,400,280,550),(460,400,520,550),(300,130,360,240),(420,120,470,230)
    roi=far_roi(H,800,600)
    dx,dy=roi[:2]
    shift=lambda b:(b[0]-dx,b[1]-dy,b[2]-dx,b[3]-dy)
    t=tracker(monkeypatch,[result([near1,near2,far1]),result([shift(far1),shift(far2)])],H,recover=True)
    obs=t.update(np.zeros((600,800,3),np.uint8))
    assert len(obs)==4
    assert sum(o.observation_source=='far_roi' for o in obs)==1
    assert sum(o.team=='far' for o in obs)==2
    assert any(r['reason']=='duplicate' for r in t.last_diagnostics['rejected'])


def test_empty_frame_ages_tracks_instead_of_reusing_stale_detections(monkeypatch):
    t=tracker(monkeypatch,[result([(300,200,360,350)]),result([])])
    image=np.zeros((600,800,3),np.uint8)
    assert len(t.update(image))==1
    assert t.update(image)==[]
    t.new_sequence()
    assert t._association.tracker is None


def test_partial_near_body_in_far_crop_is_not_another_player():
    d=PoseDetection((300.,200.,350.,400.),.9,[],[],source='far_roi',truncated=True)
    assert placement(d,np.diag([.01,.02,1.]),800,600)[-1]=='crop_truncated'
    d.truncated=False
    assert placement(d,np.diag([.01,.02,1.]),800,600)[-1]=='recovery_wrong_half'
    assert same_detection((748.6,344.6,836.8,537.),(753.8,344.4,818.9,407.))


def test_two_overlapping_full_frame_detections_are_not_merged(monkeypatch):
    # Model NMS already accepted both real bodies. Our ROI merge rule must not
    # run a second, stricter NMS over that original observation set.
    t=tracker(monkeypatch,[result([(300,200,380,350),(320,200,400,350)])])
    obs=t.update(np.zeros((600,800,3),np.uint8))
    assert len(obs)==2


def painted(box, color=(40,180,240)):
    image=np.zeros((600,800,3),np.uint8)
    x1,y1,x2,y2=map(int,box)
    image[y1:y2,x1:x2]=color
    return image


@pytest.mark.parametrize('fps',[15,30,60])
def test_confirmed_athlete_can_stay_outside_sideline_on_real_observations(fps):
    state=PlayerContinuation(fps)
    H=np.diag([.01,.02,1.])
    start=(590,350,640,500)
    def observation(box):
        return PlayerObs(1,box,((box[0]+box[2])/2,box[3]),(6.2,10.),
                         slot=1,number=1,team='near',detection_confidence=.9)
    state.observe(painted(start),[observation(start)],0)
    # Walk across the strict 0.45 m limit, then stay there longer than any
    # prediction TTL. Every renewal is a new source-frame observation.
    for f in range(1,2*fps):
        box=(590+min(f,12)*5,350,640+min(f,12)*5,500)
        d=PoseDetection(box,.9,[],[])
        frame=painted(box)
        links=state.matches([d],frame,f)
        assert links=={0:1}
        assert placement(d,H,800,600,continuing=True)[-1] is None
        if f>=12:
            assert placement(d,H,800,600)[-1]=='court_filter'
        state.observe(frame,[observation(box)],f,links)


def test_continuation_rejects_spectator_changed_appearance_gap_and_overlap():
    box=(640,350,690,500)
    state=PlayerContinuation()
    d=PoseDetection(box,.9,[],[])
    assert state.matches([d],painted(box),1)=={}, 'outside strangers cannot seed a participant'
    o=PlayerObs(1,box,(665,500),(6.65,10),slot=1,detection_confidence=.9)
    state.observe(painted(box),[o],1)
    assert state.matches([d],painted(box,(220,10,10)),2)=={}
    assert state.matches([d,d],painted(box),2)=={}, 'overlap cannot transfer membership'
    assert state.matches([d],painted(box),20)=={}, 'source-frame gap expires continuity'


def test_player_roi_marks_truncated_body_and_preserves_missing_keypoints():
    r=result([(1,2,30,60)])
    d=decode(r,(100,200),'player_roi')[0]
    assert d.truncated
    assert placement(d,np.eye(3),800,600,continuing=True)[-1]=='crop_truncated'


def test_two_similar_candidates_cannot_claim_one_border_membership():
    state=PlayerContinuation()
    box=(640,350,690,500)
    o=PlayerObs(1,box,(665,500),(6.65,10),slot=1,detection_confidence=.9)
    state.observe(painted(box),[o],1)
    left,right=(610,350,650,500),(680,350,720,500)
    image=painted(left)+painted(right)
    assert state.matches([PoseDetection(left,.9,[],[]),PoseDetection(right,.9,[],[])],image,6)=={}


def test_uncertain_identity_cannot_seed_outside_participant_admission():
    state=PlayerContinuation()
    box=(640,350,690,500)
    o=PlayerObs(1,box,(665,500),(6.65,10),slot=1,identity_ambiguous=True,detection_confidence=.9)
    state.observe(painted(box),[o],1)
    assert state.matches([PoseDetection(box,.9,[],[])],painted(box),2)=={}


def test_live_tracker_keeps_border_athlete_and_reset_drops_admission(monkeypatch):
    start=(625,350,675,500)
    outside=(635,350,685,500)
    responses=[result([start]),result([outside]),result([outside])]
    t=tracker(monkeypatch,responses,np.diag([.01,.02,1.]))
    class Identity:
        def assign(self,frame,obs,f):
            for o in obs:o.slot=1
        def new_window(self):pass
    t.identity=Identity()
    assert len(t.update(painted(start),frame_idx=1))==1
    assert len(t.update(painted(outside),frame_idx=2))==1
    assert t.last_diagnostics['continued']==1
    t.new_sequence()
    assert t.update(painted(outside),frame_idx=3)==[]


def test_live_orientation_sees_roster_before_individual_membership_filter(monkeypatch):
    boxes=[(300,130,360,240),(420,120,470,230),(220,400,280,550),(460,400,520,550)]
    t=tracker(monkeypatch,[result(boxes)],np.diag([.01,.025,1.]))
    events=[]
    class Identity:
        def observe_orientation(self,frame,roster,f):events.append(('roster',len(roster)))
        def is_candidate(self,o,f):
            events.append(('admit',o.box))
            return o.box!=boxes[0]
        def assign(self,frame,obs,f):
            for i,o in enumerate(obs):o.slot=i+1
        def new_window(self):pass
    t.identity=Identity()
    output=t.update(np.zeros((600,800,3),np.uint8),frame_idx=100)
    assert events[0]==('roster',4)
    assert len(output)==3
    assert any(r['reason']=='outside_roster' for r in t.last_diagnostics['rejected'])
