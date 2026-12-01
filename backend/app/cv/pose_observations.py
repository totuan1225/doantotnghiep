"""Decode/filter real pose observations without discarding unconfirmed tracks."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

from . import court
from .exclusions import in_excluded


@dataclass
class PoseDetection:
    box: tuple
    confidence: float
    keypoints: list
    kp_conf: list
    source: str = 'full_frame'
    truncated: bool = False


def decode(result, offset=(0, 0), source='full_frame') -> list[PoseDetection]:
    if result.boxes is None:
        return []
    boxes = result.boxes.xyxy.cpu().numpy()
    scores = result.boxes.conf.cpu().numpy()
    kp = result.keypoints.xy.cpu().numpy() if result.keypoints is not None else None
    kc = (result.keypoints.conf.cpu().numpy()
          if result.keypoints is not None and result.keypoints.conf is not None else None)
    dx, dy = offset
    detections = []
    for i, box in enumerate(boxes):
        points = kp[i].copy() if kp is not None else np.empty((0, 2))
        if points.size:
            valid = np.all(points > 0, axis=1)
            points[valid] += (dx, dy)  # Missing [0,0] keypoints must stay missing.
        global_box = tuple(float(x) for x in box + (dx, dy, dx, dy))
        h,w = result.orig_shape
        truncated = source=='far_roi' and crop_truncated(global_box,(dx,dy,dx+w,dy+h))
        detections.append(PoseDetection(global_box,
                                        float(scores[i]), points.tolist(),
                                        kc[i].tolist() if kc is not None else [], source,truncated))
    return detections


def ground_contact(d: PoseDetection) -> tuple[float, float]:
    x1, _, x2, y2 = d.box
    fallback = ((x1+x2)/2, y2)
    if len(d.keypoints) < 17 or len(d.kp_conf) < 17:
        return fallback
    reliable = [i for i in (15,16) if d.kp_conf[i] >= .35
                and all(np.isfinite(v) and v > 0 for v in d.keypoints[i])]
    if len(reliable) == 2 or (len(reliable) == 1 and d.kp_conf[reliable[0]] >= .55):
        return tuple(float(v) for v in np.mean([d.keypoints[i] for i in reliable], axis=0))
    return fallback


def placement(d: PoseDetection, H, width: int, height: int):
    x1,y1,x2,y2 = d.box
    foot = ground_contact(d)
    if d.truncated:
        return foot,None,None,'crop_truncated'
    if in_excluded((x1+x2)/2, (y1+y2)/2, width, height):
        return foot, None, None, 'exclusion_center'
    if H is None:
        return foot, None, None, None
    xy = court.img_to_court(H, np.array([foot]))[0]
    # Preserve X.27's spectator guard; recovery does not widen the court.
    if not (np.all(np.isfinite(xy)) and -.45 <= xy[0] <= court.COURT_W+.45
            and -1.8 <= xy[1] <= court.COURT_L+2.2):
        return foot, None, None, 'court_filter'
    xy = tuple(float(v) for v in xy)
    if d.source=='far_roi' and xy[1] >= court.NET_Y:
        return foot,None,None,'recovery_wrong_half'
    return foot, xy, court.side_of_net(xy[1]), None


def overlap(a, b) -> float:
    w = max(0., min(a[2],b[2])-max(a[0],b[0]))
    h = max(0., min(a[3],b[3])-max(a[1],b[1]))
    inter = w*h
    return inter/max(1., (a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter)


def crop_truncated(box, roi):
    return any((box[0]<=roi[0]+2,box[1]<=roi[1]+2,box[2]>=roi[2]-2,box[3]>=roi[3]-2))


def same_detection(a,b):
    inter = max(0.,min(a[2],b[2])-max(a[0],b[0]))*max(0.,min(a[3],b[3])-max(a[1],b[1]))
    small = min((a[2]-a[0])*(a[3]-a[1]),(b[2]-b[0])*(b[3]-b[1]))
    return overlap(a,b)>.35 or inter/max(1.,small)>.75


class ObservationAssociator:
    """Keep all observations and attach IDs only where ByteTrack confirms them."""
    def __init__(self):
        self.tracker=None
        self.synthetic=-1

    def assign(self,detections,frame):
        ids=np.arange(self.synthetic,self.synthetic-len(detections),-1,dtype=int)
        self.synthetic-=len(detections)
        if self.tracker is None:
            import yaml
            import ultralytics
            from ultralytics.trackers.byte_tracker import BYTETracker
            path=Path(ultralytics.__file__).parent/'cfg/trackers/bytetrack.yaml'
            self.tracker=BYTETracker(SimpleNamespace(**yaml.safe_load(path.read_text(encoding='utf-8'))))
        from ultralytics.engine.results import Boxes
        rows=np.array([[*d.box,d.confidence,0.] for d in detections],dtype=np.float32).reshape(-1,6)
        for track in self.tracker.update(Boxes(rows,frame.shape[:2]),frame):
            index=int(track[-1])
            if 0<=index<len(ids):ids[index]=int(track[4])
        return ids


def far_roi(H, width: int, height: int):
    """Project the far court plus room above the ground plane for heads."""
    if H is None:
        return None
    points = np.array([[[-.45,-1.8],[court.COURT_W+.45,-1.8],
                        [court.COURT_W+.45,court.NET_Y+.2],[-.45,court.NET_Y+.2]]],np.float32)
    try:
        pixels = cv2.perspectiveTransform(points, np.linalg.inv(H))[0]
    except (np.linalg.LinAlgError, cv2.error):
        return None
    if not np.all(np.isfinite(pixels)):
        return None
    lo, hi = pixels.min(axis=0), pixels.max(axis=0)
    span = hi-lo
    pad_x = max(20., .05*span[0])
    x1,y1 = np.floor(lo-(pad_x,max(64.,.75*span[1]))).astype(int)
    x2,y2 = np.ceil(hi+(pad_x,16.)).astype(int)
    x1,y1,x2,y2 = max(0,x1),max(0,y1),min(width,x2),min(height,y2)
    if x2-x1 < 64 or y2-y1 < 64:
        return None
    return tuple(int(v) for v in (x1,y1,x2,y2))
