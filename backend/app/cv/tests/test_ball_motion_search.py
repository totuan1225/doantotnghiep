import cv2
import numpy as np
import pytest


def test_white_shoe_fragment_of_large_moving_foreground_is_not_a_ball():
    from app.cv.ball_motion_search import large_motion_regions
    images=[]
    for f in range(3):
        image=np.full((240,480),60,np.uint8)
        cv2.rectangle(image,(100+f*8,50),(135+f*8,150),130,-1)
        cv2.circle(image,(120+f*8,147),3,240,-1)
        images.append(image)
    large=large_motion_regions(*images,1.)
    assert large[147,128]
    assert not large[200,200]


def test_coherent_flickering_white_background_cannot_cold_start_ball():
    H=np.array([[6.1/960,0,0],[0,13.4/540,-150*13.4/540],[0,0,1.]])
    tracker=BallVisualRecovery(30,homography=H);entries=[]
    for f in range(12):
        image=np.full((540,960,3),(70,70,70),np.uint8)
        # Bright texture stays at the same locations, while small lighting
        # changes travel coherently. A 12-level pixel mask alone admits it.
        for x in range(220,340,9):cv2.circle(image,(x,100),2,(180,180,180),-1)
        cv2.circle(image,(220+f*9,100),2,(205,205,205),-1)
        e={'f':f};entries.append(e);tracker.push(f,image,e)
    assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in entries)


@pytest.mark.parametrize('speed',[3,9])
def test_small_white_far_ball_requires_four_measured_images_without_a_model_seed(speed):
    # Far baseline projects to y=150; this ball is airborne above it. Its
    # negative ground-plane Y cannot be used to reject an image observation.
    H=np.array([[6.1/960,0,0],[0,13.4/540,-150*13.4/540],[0,0,1.]])
    tracker=BallVisualRecovery(30,homography=H)
    entries=[]
    for f in range(12):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        x=220+f*speed
        cv2.circle(image,(x,100),2,(235,235,235),-1)
        entry={'f':f};entries.append(entry);tracker.push(f,image,entry)
        if f<4:assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in entries)
    found=[e for e in entries if (e.get('ball_visual')or{}).get('status')=='observed']
    assert len(found)>=6
    assert all(abs(e['ball_visual']['x']-(220+e['f']*speed))<1 for e in found)


def test_stationary_white_sign_and_model_hints_without_image_ball_do_not_create_flight():
    H=np.array([[6.1/960,0,0],[0,13.4/540,-150*13.4/540],[0,0,1.]])
    tracker=BallVisualRecovery(30,homography=H);entries=[]
    for f in range(10):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        cv2.circle(image,(240,100),3,(240,240,240),-1)
        e={'f':f,'ball_search':dict(source='tracknet_v2',x=240+f*9,y=100,confidence=.99)}
        entries.append(e);tracker.push(f,image,e)
    assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in entries)


def test_rejected_person_boxes_block_airborne_white_glints_without_adding_roster_slots():
    H=np.array([[6.1/960,0,0],[0,13.4/540,-150*13.4/540],[0,0,1.]])
    tracker=BallVisualRecovery(30,homography=H);entries=[]
    for f in range(12):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        x=220+f*9;cv2.circle(image,(x,100),3,(235,235,235),-1)
        e={'f':f,'players':[],'ball_exclusion_boxes':[[x-25,60,x+25,140]]}
        entries.append(e);tracker.push(f,image,e)
    assert all(not e['players'] and (e.get('ball_visual')or{}).get('status')!='observed' for e in entries)

from app.cv.ball_recovery import BallVisualRecovery


def run(*,fps=30,players=False,outside=False,ambiguous=False,stationary=False,manual=False):
    H=np.diag([6.1/960,13.4/540,1.])
    if outside:H[0,2]=6.2-200*6.1/960 if outside=='edge' else 100
    tracker=BallVisualRecovery(fps,homography=H)
    entries=[]
    for f in range(10):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        x=200 if stationary else 200+round(f*8*30/fps)
        cv2.circle(image,(x,200),3,(40,245,220),-1)
        if ambiguous:cv2.circle(image,(x,250),3,(40,245,220),-1)
        entry={'f':f}
        if players:entry['players']=[{'box':[150,140,400,270]}]
        if manual:entry['ball_visual']={'source':'manual','status':'observed','x':7,'y':9}
        entries.append(entry);tracker.push(f,image,entry)
    return entries


@pytest.mark.parametrize('fps',[25,30,60])
def test_ball_can_be_reacquired_without_detector_or_fitted_coordinates(fps):
    entries=run(fps=fps)
    observed=[e for e in entries if (e.get('ball_visual')or{}).get('status')=='observed']
    assert len(observed)>=5
    for e in observed:
        assert abs(e['ball_visual']['x']-(200+round(e['f']*8*30/fps)))<1
        assert 'ball' not in e
    assert any(e['ball_visual']['source']=='motion_component_v3' for e in observed)


@pytest.mark.parametrize('defect',['players','outside','ambiguous','stationary'])
def test_person_background_clutter_and_slow_object_cannot_start_flight(defect):
    entries=run(**{defect:True})
    assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in entries)


def test_manual_visual_position_is_authoritative_without_raw_detector_ball():
    entries=run(manual=True)
    assert all(e['ball_visual']=={'source':'manual','status':'observed','x':7,'y':9} for e in entries)


def test_feet_just_outside_sideline_do_not_start_an_unseeded_track():
    assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in run(outside='edge'))


def test_global_search_cannot_disrupt_an_existing_seeded_image_track():
    import copy
    plain=BallVisualRecovery(30)
    search=BallVisualRecovery(30,homography=np.diag([6.1/960,13.4/540,1.]))
    before=[];after=[]
    for f in range(15):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        x=200+f*8
        cv2.circle(image,(x,200),3,(40,245,220),-1)
        # Another fast chromatic component must not alter the known ball.
        cv2.circle(image,(500-f*9,300),3,(40,245,220),-1)
        a={'f':f,'ball':[x,200,None,.9]};b=copy.deepcopy(a)
        before.append(a);after.append(b)
        plain.push(f,image,a);search.push(f,image,b)
    for a,b in zip(before,after):
        if (a.get('ball_visual')or{}).get('status')=='observed':
            assert a['ball_visual']==b['ball_visual']


@pytest.mark.parametrize('mode',['white_proposal','fitted_roi','sparse','fast'])
def test_short_blur_or_model_proposal_requires_real_image_components(mode):
    tracker=BallVisualRecovery(30,homography=np.diag([6.1/960,13.4/540,1.]))
    entries=[]
    for f in range(11):
        x=200+f*(40 if mode=='fast' else 8)
        image=np.full((540,960,3),(145,100,70),np.uint8)
        if not (mode=='sparse' and f==2):
            cv2.circle(image,(x,200),3,(230,230,230) if mode in ('white_proposal','fitted_roi') else (40,245,220),-1)
        entry={'f':f}
        if mode=='white_proposal':entry['ball_search']={'source':'tracknet_v2','x':x,'y':200,'confidence':.4}
        if mode=='fitted_roi':entry.update(ball=[x,200,None,0],interp=True)
        entries.append(entry);tracker.push(f,image,entry)
    observed=[e for e in entries if (e.get('ball_visual')or{}).get('status')=='observed']
    assert len(observed)>=5
    for e in observed:
        assert abs(e['ball_visual']['x']-(200+e['f']*(40 if mode=='fast' else 8)))<1
        assert e['ball_visual']['source']=='motion_component_v3'
    if mode=='sparse':assert entries[2]['ball_visual']['status']=='uncertain'
    if mode=='fitted_roi':assert all(e['interp'] and e['ball'][3]==0 for e in entries)


def test_a_proposal_cannot_paint_ball_on_empty_images():
    tracker=BallVisualRecovery(30,homography=np.diag([6.1/960,13.4/540,1.]))
    entries=[]
    for f in range(9):
        image=np.full((540,960,3),(145,100,70),np.uint8)
        e={'f':f,'ball_search':{'source':'tracknet_v2','x':200+f*8,'y':200,'confidence':.99}}
        entries.append(e);tracker.push(f,image,e)
    assert all((e.get('ball_visual')or{}).get('status')!='observed' for e in entries)


@pytest.mark.parametrize('attached',[True,False])
def test_wrist_highlight_is_rejected_but_a_ball_passing_the_hand_survives(attached):
    tracker=BallVisualRecovery(30,homography=np.diag([6.1/960,13.4/540,1.]))
    entries=[]
    for f in range(12):
        x=200+f*8
        image=np.full((540,960,3),(145,100,70),np.uint8)
        cv2.circle(image,(x,200),3,(40,245,220),-1)
        wx=x+25 if attached else 350
        kp=[[0,0] for _ in range(17)];kp[9]=[wx,200];kp[10]=[wx+10,220]
        e={'f':f,'players':[{'id':1,'box':[wx-10,130,wx+70,250],'kp':kp,'kp_conf':[1]*17}]}
        entries.append(e);tracker.push(f,image,e)
    count=sum((e.get('ball_visual')or{}).get('status')=='observed' for e in entries)
    assert count==0 if attached else count>=5


@pytest.mark.parametrize('white',[True,False])
def test_white_paddle_glint_is_ambiguous_near_wrist_but_yellow_ball_is_supported(white):
    tracker=BallVisualRecovery(30,homography=np.diag([6.1/960,13.4/540,1.]))
    entries=[]
    for f in range(10):
        x=200+f*8;wx=x+20+(2 if f%2 else -2)
        image=np.full((540,960,3),(145,100,70),np.uint8)
        cv2.circle(image,(x,200),3,(230,230,230) if white else (40,245,220),-1)
        kp=[[0,0] for _ in range(17)];kp[9]=[wx,200];kp[10]=[wx+20,220]
        entry={'f':f,'ball_search':{'source':'tracknet_v2','x':x,'y':200,'confidence':.4},
               'players':[{'id':1,'box':[wx+10,130,wx+70,250],'kp':kp,'kp_conf':[1]*17}]}
        entries.append(entry);tracker.push(f,image,entry)
    count=sum((e.get('ball_visual')or{}).get('status')=='observed' for e in entries)
    assert count==0 if white else count>=5
