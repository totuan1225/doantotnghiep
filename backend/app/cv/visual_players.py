"""Bounded image tracking for display, never pose/identity measurements.

MIL is initialized only when an attributed detector observation goes missing.
It follows current pixels; appearance, motion, overlap and source-time gates
prevent a stale badge from being carried through an occlusion or a long gap.
"""
from __future__ import annotations

import cv2
import numpy as np

from .confirmed_identity import _appearance_distance, _features
from .pose_observations import overlap


class VisualPlayerTracker:
    def __init__(self, fps=30., factory=None):
        self.fps = float(fps) if fps and fps > 0 else 30.
        self.factory = factory or cv2.TrackerMIL_create
        self.people = {}
        self.last_frame = None

    def update(self, frame, observations: list[dict], frame_idx: int) -> list[dict]:
        if self.last_frame is not None and frame_idx != self.last_frame + 1:
            self.people.clear()
        self.last_frame = frame_idx
        h,w = frame.shape[:2]
        visible = {p.get('num',p.get('id')):p for p in observations
                   if p.get('num',p.get('id')) is not None
                   and not p.get('id_ambiguous') and not p.get('reason')}
        out = []
        for pid,s in list(self.people.items()):
            if pid in visible:
                continue
            age = (frame_idx-s['anchor_frame'])/self.fps
            if not 0 < age <= 2.:
                del self.people[pid]
                continue
            if s['tracker'] is None:
                s['tracker'] = self.factory()
                x1,y1,x2,y2 = map(int,s['box'])
                s['tracker'].init(s['image'],(x1,y1,x2-x1,y2-y1))
                s['image'] = None
            ok,box = s['tracker'].update(frame)
            x,y,bw,bh = map(float,box)
            candidate = (x,y,x+bw,y+bh)
            old = s['box']
            motion = np.hypot((candidate[0]+candidate[2]-old[0]-old[2])/2,candidate[3]-old[3])
            if (not ok or not np.all(np.isfinite(candidate)) or bw<8 or bh<24
                    or x<0 or y<0 or x+bw>w or y+bh>h
                    or motion/max(1.,old[3]-old[1]) > .08+3/self.fps):
                del self.people[pid]
                continue
            features = _features(frame,candidate)
            if (_appearance_distance(features,s['anchor_features'])>.55
                    or _appearance_distance(features,s['features'])>.45):
                del self.people[pid]
                continue
            collisions = [p for p in observations if overlap(candidate,p['box'])>.08]
            if any(p.get('num',p.get('id')) is not None and
                   p.get('num',p.get('id')) != pid for p in collisions):
                del self.people[pid]
                continue
            s['box'],s['features'] = candidate,features
            # Unknown observations remain neutral; do not label them through
            # another track or render a second box over their real geometry.
            if collisions or any(overlap(candidate,p['box'])>.08 for p in out):
                continue
            out.append({'id':pid,'num':pid,'tg':s['player'].get('tg'),
                        'team':s['player'].get('team'),'box':[round(v,1) for v in candidate],
                        'kp':None,'display_source':'visual_track',
                        'anchor_frame':s['anchor_frame'],'tracked_frame':frame_idx,
                        'expires_frame':s['anchor_frame']+int(2*self.fps)})
        for pid,p in visible.items():
            box = p.get('box')
            if not box or any(q is not p and overlap(box,q['box'])>.08 for q in observations):
                self.people.pop(pid,None)
                continue
            x,y,xx,yy = box
            if not (0<=x<xx<=w and 0<=y<yy<=h and xx-x>=8 and yy-y>=24):
                continue
            features = _features(frame,box)
            self.people[pid] = dict(player=p,box=tuple(box),image=frame,
                                   anchor_frame=frame_idx,anchor_features=features,
                                   features=features,tracker=None)
        return out
