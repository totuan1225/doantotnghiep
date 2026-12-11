"""Image-tracked boxes are bounded display estimates, not pose samples."""
import numpy as np
import pytest

from ..visual_players import VisualPlayerTracker


BOX=(40,30,65,95)
def image(color=(50,140,210)):
    frame=np.zeros((130,170,3),np.uint8)
    frame[20:110,20:110]=color
    return frame

def observation(pid=4,box=BOX):
    return {'id':pid,'num':pid,'tg':1,'box':list(box)}


class Tracker:
    def init(self,frame,box):self.box=box
    def update(self,frame):
        x,y,w,h=self.box;self.box=(x+.2,y,w,h)
        return True,self.box


@pytest.mark.parametrize('fps',[15,30,60])
def test_pixel_tracking_is_separate_from_pose_and_expires(fps):
    tracker=VisualPlayerTracker(fps,factory=Tracker)
    p=observation();original=dict(p)
    assert tracker.update(image(),[p],0)==[]
    for f in range(1,2*fps+1):
        out=tracker.update(image(),[],f)
        assert len(out)==1 and out[0]['id']==4
        assert out[0]['box'][0]>BOX[0]
        assert out[0]['display_source']=='visual_track' and out[0]['tracked_frame']==f
        assert out[0]['kp'] is None and 'cxy' not in out[0]
    assert tracker.update(image(),[],2*fps+1)==[]
    assert p==original


def test_source_gap_drops_old_image_tracker():
    tracker=VisualPlayerTracker(factory=Tracker)
    tracker.update(image(),[observation()],0)
    assert tracker.update(image(),[],2)==[]


def test_new_appearance_or_other_player_cannot_inherit_badge():
    tracker=VisualPlayerTracker(factory=Tracker)
    tracker.update(image(),[observation()],0)
    assert tracker.update(image((220,0,0)),[],1)==[]
    tracker.update(image(),[observation()],2)
    assert tracker.update(image(),[observation(3)],3)==[]
    assert 4 not in tracker.people


def test_unknown_detection_is_not_relabelled_or_duplicated():
    tracker=VisualPlayerTracker(factory=Tracker)
    tracker.update(image(),[observation()],0)
    unknown={'id':None,'box':list(BOX),'reason':'identity_uncertain'}
    assert tracker.update(image(),[unknown],1)==[]
    # An image measurement can continue after that neutral box disappears.
    assert tracker.update(image(),[],2)[0]['id']==4


def test_reacquired_detection_replaces_visual_box_and_renews_anchor():
    tracker=VisualPlayerTracker(factory=Tracker)
    tracker.update(image(),[observation()],0)
    assert tracker.update(image(),[],1)
    assert tracker.update(image(),[observation()],2)==[]
    assert tracker.update(image(),[],3)[0]['anchor_frame']==2
