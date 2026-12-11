import numpy as np
import pytest

from app.cv.ball_tracknet import TrackNetBall,far_court_search_roi


def test_roi_peak_is_mapped_to_source_pixels_without_changing_detector_peak():
    tracker=object.__new__(TrackNetBall)
    tracker.last_peak=(800.,400.,.7)
    original=tracker.last_peak
    def infer(frames):
        assert len(frames)==3 and all(frame.shape==(50,100,3) for frame in frames)
        tracker.last_peak=(20.,10.,.4)
        return None # below the analytical detector threshold, valid search hint
    tracker.infer_triplet=infer
    frames=[np.zeros((300,500,3),np.uint8) for _ in range(3)]
    hint=tracker.infer_roi_triplet(frames,(100,50,200,100))
    assert (hint['x'],hint['y'],hint['confidence'])==(120.,60.,.4)
    assert tracker.last_peak==original
    assert tracker.infer_roi_triplet(frames,(100,100,100,100)) is None


def test_roi_failure_preserves_full_frame_diagnostics():
    tracker=object.__new__(TrackNetBall);tracker.last_peak=(10,20,.8)
    def fail(frames):
        tracker.last_peak=(1,1,.9)
        raise RuntimeError('model failure')
    tracker.infer_triplet=fail
    with pytest.raises(RuntimeError):tracker.infer_roi_triplet([np.zeros((50,50,3),np.uint8)]*3,(0,0,40,40))
    assert tracker.last_peak==(10,20,.8)


def test_search_crop_is_clamped_and_invalid_calibration_is_skipped():
    assert far_court_search_roi(np.zeros((3,3)),1920,1080) is None
    H=np.diag([6.1/1920,13.4/1080,1.])
    roi=far_court_search_roi(H,1920,1080)
    assert roi[0]==0 and roi[2]==1920
    assert 0<=roi[1]<roi[3]<=1080
    assert roi[1]==0 # high lobs above the far baseline remain searchable
