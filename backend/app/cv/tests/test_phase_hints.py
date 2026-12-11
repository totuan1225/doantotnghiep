import cv2
import numpy as np
import pytest
from app.cv.phase_hints import HandBallState


@pytest.mark.parametrize('fps',[25,30,60])
def test_measured_coloured_ball_moves_with_baseline_free_hand_before_release(fps):
    tracker=HandBallState(fps);found=[]
    for f in range(round(fps)):
        x=200+round(f*15/fps)
        image=np.full((540,960,3),(145,100,70),np.uint8)
        cv2.circle(image,(x,192),3,(40,245,220),-1)
        kp=[[1,1] for _ in range(17)];kp[9]=[x,200];kp[10]=[x+45,220]
        p=dict(id=2,cxy=[4,14],box=[150,100,260,300],kp=kp,kp_conf=[1]*17)
        hint=tracker.step(f,image,[p])
        if f/fps<.45:assert hint is None
        if hint:found.append(hint)
    assert found and all(h['kind']=='ball_held' and h['hand']==9 and h['player_id']==2 for h in found)


@pytest.mark.parametrize('defect',['background','flying','midcourt','white','large','paddle'])
def test_unattached_background_flight_midcourt_and_paddle_are_not_possession(defect):
    tracker=HandBallState(30)
    for f in range(35):
        x=200+round(f*.5);ball_x=200 if defect=='background' else x+(f*3 if defect=='flying' else 40 if defect=='paddle' else 0)
        image=np.full((540,960,3),(145,100,70),np.uint8)
        cv2.circle(image,(ball_x,192),15 if defect=='large' else 3,(235,235,235) if defect=='white' else (40,245,220),-1)
        kp=[[1,1] for _ in range(17)];kp[9]=[x,200];kp[10]=[x+70,220]
        p=dict(id=2,cxy=[4,8 if defect=='midcourt' else 14],box=[150,100,260,300],kp=kp,kp_conf=[1]*17)
        assert tracker.step(f,image,[p]) is None
