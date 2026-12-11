import cv2
import numpy as np
import pytest

from app.cv.ball_recovery import BallVisualRecovery


def test_unrecognised_moving_person_with_coloured_paddle_cannot_seed_ball():
    tracker=BallVisualRecovery(30);entries=[]
    for f in range(10):
        x=200+f*8
        image=np.full((540,960,3),(60,60,60),np.uint8)
        cv2.rectangle(image,(x-15,130),(x+20,230),(130,130,130),-1)
        cv2.circle(image,(x,200),3,(40,245,220),-1)
        e={'f':f,'ball':[x,200,None,.95]};entries.append(e);tracker.push(f,image,e)
    assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in entries)


def test_duplicate_source_images_do_not_discard_separate_measured_anchors():
    tracker=BallVisualRecovery(30);entries=[]
    for f in range(12):
        x=200+f*8
        image=np.full((540,960,3),(145,100,70),np.uint8)
        if f not in (2,3):cv2.circle(image,(x,200),3,(235,235,235),-1)
        e={'f':f,'ball':[x,200,None,.9]};entries.append(e);tracker.push(f,image,e)
    assert entries[1]['ball_visual']['status']=='observed'
    assert entries[4]['ball_visual']['status']=='observed'
    assert all(entries[f]['ball_visual']['status']=='uncertain' for f in (2,3))


def test_strong_raw_peaks_cannot_cold_start_on_white_paddle_at_wrist():
    tracker=BallVisualRecovery(30);entries=[]
    for f in range(10):
        x=200+f*8
        image=np.full((540,960,3),(145,100,70),np.uint8)
        cv2.circle(image,(x,200),3,(235,235,235),-1)
        kp=[[0,0] for _ in range(17)];kp[9]=[x+10,200];kp[10]=[x+30,220]
        e={'f':f,'ball':[x,200,None,.95],'players':[{'kp':kp}]}
        entries.append(e);tracker.push(f,image,e)
    assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in entries)


def test_seeded_image_history_cannot_switch_to_a_white_wrist_glint():
    tracker=BallVisualRecovery(30);entries=[]
    for f in range(12):
        x=200+f*8
        image=np.full((540,960,3),(145,100,70),np.uint8)
        cv2.circle(image,(x,200),3,(40,245,220) if f<5 else (235,235,235),-1)
        e={'f':f,'ball':[x,200,None,.95]}
        if f>=5:
            kp=[[0,0] for _ in range(17)];kp[9]=[x+10,200];kp[10]=[x+30,220]
            e['players']=[{'kp':kp}]
        entries.append(e);tracker.push(f,image,e)
    assert entries[3]['ball_visual']['status']=='observed'
    assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in entries[5:])


@pytest.mark.parametrize('defect',[None,'no_image','disagree','body','one_view'])
def test_agreeing_model_views_only_open_roi_for_independently_measured_ball(defect):
    tracker=BallVisualRecovery(30);entries=[]
    for f in range(10):
        x=200+f*8
        image=np.full((540,960,3),(145,100,70),np.uint8)
        if defect!='no_image':cv2.circle(image,(x,200),3,(235,235,235),-1)
        hint=dict(source='tracknet_v2',x=x,y=200,confidence=.8)
        if defect!='one_view':hint['alternates']=[dict(source='tracknet_v2',region='far_court',x=x+(70 if defect=='disagree' else 1),y=201,confidence=.75)]
        e={'f':f,'ball_search':hint}
        if defect=='body':e['players']=[{'box':[150,130,400,280]}]
        entries.append(e);tracker.push(f,image,e)
    found=[e for e in entries if (e.get('ball_visual')or{}).get('status')=='observed']
    if defect is None:
        assert len(found)>=5
        assert all(abs(e['ball_visual']['x']-(200+e['f']*8))<1 and 'ball' not in e for e in found)
    else:assert not found


def sequence(missing=(), stationary=False, players=False, fps=30):
    tracker=BallVisualRecovery(fps);entries=[]
    for f in range(9):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        x=200 if stationary else 200+f*8
        cv2.circle(image,(x,200),3,(40,245,220),-1)
        e={'f':f,'ball':[x,200,None,.9]}
        if f in missing:e.pop('ball')
        if players:e['players']=[{'box':[170,140,300,205]}]
        entries.append(e);tracker.push(f,image,e)
    return tracker,entries


@pytest.mark.parametrize('fps',[25,30,60])
def test_real_image_fills_detector_gap_without_altering_analytical_ball(fps):
    tracker,entries=sequence(missing=(3,4),fps=fps)
    for f in (2,3,4,5):
        visual=entries[f]['ball_visual']
        assert visual['status']=='observed'
        assert abs(visual['x']-(200+f*8))<1
        assert abs(visual['y']-200)<1
    assert 'ball' not in entries[3] and 'ball' not in entries[4]
    assert len(tracker.frames)<=3


def test_stationary_object_is_not_promoted_to_a_ball_track():
    _,entries=sequence(stationary=True)
    assert all((e.get('ball_visual') or {}).get('status')!='observed' for e in entries)


def test_cold_foot_blob_cannot_seed_track():
    _,entries=sequence(players=True)
    assert all((e.get('ball_visual') or {}).get('status')!='observed' for e in entries)


def test_raw_coordinates_do_not_paint_a_ball_over_empty_images():
    tracker=BallVisualRecovery(30);entries=[]
    for f in range(6):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        e=dict(f=f,ball=[200+f*10,200,None,.99]);entries.append(e);tracker.push(f,image,e)
    assert all((e.get('ball_visual') or {}).get('status')!='observed' for e in entries)


def test_reacquisition_after_source_gap_has_a_different_segment():
    tracker,first=sequence()
    old=first[4]['ball_visual']['segment']
    later=[]
    for f in range(20,26):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        x=400+(f-20)*8;cv2.circle(image,(x,200),3,(40,245,220),-1)
        e=dict(f=f,ball=[x,200,None,.9]);later.append(e);tracker.push(f,image,e)
    assert later[3]['ball_visual']['status']=='observed'
    assert later[3]['ball_visual']['segment']!=old
