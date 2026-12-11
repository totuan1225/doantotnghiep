"""Read-only pre-confirmation format suggestion; never creates an anchor/job."""
import logging
import threading

import cv2
import numpy as np

from .. import db

log=logging.getLogger('cv.match_type_preview')
_preview_lock=threading.Lock()


def classify_samples(samples):
    valid=[(near,far) for near,far in samples if near>=1 and far>=1]
    if len(valid)<max(3,(len(samples)+1)//2):
        return None
    doubles=sum(near>=2 or far>=2 for near,far in valid)
    if doubles>=2 and doubles/len(valid)>=.25:
        return 'doubles'
    if len(valid)>=4 and doubles==0:
        return 'singles'
    return None


def suggest(video):
    unknown={'status':'unknown','match_type':None,'sampled_frames':0}
    with db.connect() as con:
        if con.execute("SELECT 1 FROM jobs WHERE status IN ('queued','running') LIMIT 1").fetchone():
            return {**unknown,'reason':'busy'}
    if not _preview_lock.acquire(blocking=False):
        return {**unknown,'reason':'busy'}
    try:
        from ..pipeline import effective_calibration
        from .players import PoseTracker
        H,_,_=effective_calibration(video['id'])
        if H is None:
            return {**unknown,'reason':'calibration_required'}
        count=int(video.get('frame_count') or 0)
        if count<=0:
            return {**unknown,'reason':'insufficient_evidence'}
        fps=float(video.get('fps') or 30)
        end=min(count-1,int(60*fps))
        start=min(int(2*fps),end//2)
        frames=sorted(set(np.linspace(start,end,12,dtype=int).tolist()))
        tracker=PoseTracker(H,track_sequence=False,imgsz=1920,recover_missing=False)
        cap=cv2.VideoCapture(video['path'])
        samples=[]
        try:
            for f in frames:
                cap.set(cv2.CAP_PROP_POS_FRAMES,f)
                ok,image=cap.read()
                if not ok:continue
                obs=tracker.update(image)
                samples.append((sum(o.team=='near' for o in obs),sum(o.team=='far' for o in obs)))
        finally:
            cap.release()
        detected=classify_samples(samples)
        return {'status':'detected' if detected else 'unknown','match_type':detected,
                'sampled_frames':len(samples),'reason':None if detected else 'insufficient_evidence'}
    except Exception:
        log.exception('Format preview unavailable for video %s',video['id'])
        return {**unknown,'reason':'unavailable'}
    finally:
        _preview_lock.release()
