"""Three-frame image recovery for display; predictions only locate search ROIs.

Every emitted centre comes from a small bright moving component in the CURRENT
image. No fitted/extrapolated point is output through a detector dropout.
"""
from __future__ import annotations

from collections import deque
import math

import cv2
import numpy as np


def corroborated_search_anchor(entry, scale):
    """Two agreeing model views may open a seed ROI, never supply a point."""
    hint=entry.get('ball_search') or {}
    if not isinstance(hint,dict):return None
    others=hint.get('alternates') or []
    if not isinstance(others,list):return None
    valid=[h for h in [hint]+others[:2] if isinstance(h,dict)
           and h.get('source')=='tracknet_v2'
           and all(isinstance(h.get(k),(int,float)) and math.isfinite(h[k]) for k in ('x','y','confidence'))
           and h['confidence']>=.65]
    for a in valid:
        for b in valid:
            if ((a.get('region')=='far_court') != (b.get('region')=='far_court')
                    and math.dist((a['x'],a['y']),(b['x'],b['y']))<=12*scale):
                return b['x'],b['y']
    return None


class BallVisualRecovery:
    def __init__(self, fps=30, homography=None):
        self.fps=float(fps)
        self.frames=deque(maxlen=3)
        self.history=deque(maxlen=2)
        self.pending=None
        self.segment=0
        self.segment_start=0
        self.motion_history=deque(maxlen=2)
        self.motion_entries=deque(maxlen=3)
        self.motion_segment=0
        self.motion_key=None
        self.search=None
        if homography is not None:
            from .ball_motion_search import BallMotionSearch
            self.search=BallMotionSearch(fps,homography)

    def push(self, frame_index, image, entry):
        if self.frames and frame_index!=self.frames[-1][0]+1:
            self.frames.clear();self.history.clear();self.pending=None
            self.motion_history.clear();self.motion_key=None
            self.motion_entries.clear()
            if self.search:self.search.reset()
        self.frames.append((frame_index,image,cv2.cvtColor(image,cv2.COLOR_BGR2GRAY),entry))
        if len(self.frames)==3:
            self._step(*self.frames)
            if self.search:
                recovered=self.search.step(*self.frames)
                if recovered and any((e.get('ball_visual') or {}).get('status')!='observed' for _,e,_,_ in recovered):
                    visual=self.frames[1][3].get('ball_visual') or {}
                    # A current accepted observation can confirm two earlier
                    # missing images, but a competing blob cannot replace it.
                    if (visual.get('status')!='observed'
                            or math.dist((visual['x'],visual['y']),recovered[-1][2:4]) <= 10*image.shape[1]/1920):
                        self._accept_search(recovered)
                else:
                    self._follow_search()

    def _follow_search(self):
        # Follow only after a three-image acquisition. Coordinates still come
        # from today's component; prediction only selects its search vicinity.
        if len(self.motion_history)!=2 or self.search.current is None:return
        f,entry,candidates=self.search.current
        if (entry.get('ball_visual') or {}).get('source')=='manual':return
        a,b=self.motion_history;gap=f-b[0]
        if not 0<gap<=max(2,round(.18*self.fps)):return
        dt=b[0]-a[0]
        predicted=(b[1]+(b[1]-a[1])*gap/dt,b[2]+(b[2]-a[2])*gap/dt)
        scale=self.frames[1][1].shape[1]/1920
        ranked=sorted((math.dist(p[:2],predicted),p) for p in candidates)
        if not ranked or ranked[0][0]>14*scale:return
        if len(ranked)>1 and ranked[1][0]-ranked[0][0]<4*scale:return
        _,p=ranked[0]
        visual=entry.get('ball_visual') or {}
        if visual.get('status')=='observed' and math.dist((visual['x'],visual['y']),p[:2])>10*scale:return
        self._accept_search([(f,entry,p[0],p[1])])

    def _accept_search(self, points):
        # Past measured points are backfilled only after image confirmation.
        # Reuse a short nearby track; a distant reacquisition starts a new one.
        first=points[0]
        scale=self.frames[1][1].shape[1]/1920
        attached=self.search.attached_frames(list(self.motion_entries)+points,scale)
        if attached:
            for f,entry,_,_ in self.motion_entries:
                if f in attached and (entry.get('ball_visual') or {}).get('source')=='motion_component_v3':
                    entry['ball_visual']={'status':'uncertain','source':'motion_component_v3','rejected':'player_attachment'}
            self.motion_history.clear();self.motion_entries.clear();self.motion_key=None
            return
        # Keep seeded recovery independent: a new global hypothesis must never
        # disturb an existing detector-supported track or its pending point.
        anchors=[e['ball_visual']['segment'] for _,e,x,y in points
                 if (e.get('ball_visual') or {}).get('status')=='observed'
                 and e['ball_visual'].get('segment') is not None
                 and math.dist((x,y),(e['ball_visual']['x'],e['ball_visual']['y']))<=10*scale]
        overlap=any(f==old[0] and math.dist((x,y),old[1:3])<=12*scale
                    for f,_,x,y in points for old in self.motion_history)
        continuing=(overlap or self.motion_history and 0 <= first[0]-self.motion_history[-1][0] <= max(1,round(.12*self.fps))
                    and math.dist(first[2:4],self.motion_history[-1][1:3]) <= 105*scale*(first[0]-self.motion_history[-1][0]+1)*30/self.fps)
        if anchors:
            self.motion_key=anchors[-1]
        elif not continuing:
            self.motion_segment+=1;self.motion_key=f'm{first[0]}:{self.motion_segment}'
            self.motion_history.clear()
            self.motion_entries.clear()
        for f,entry,x,y in points:
            existing=entry.get('ball_visual') or {}
            if existing.get('source')=='manual':continue
            if existing.get('status')!='observed':
                entry['ball_visual']={'status':'observed','source':'motion_component_v3',
                                     'x':round(x,2),'y':round(y,2),'segment':self.motion_key}
            if not self.motion_history or f>self.motion_history[-1][0]:self.motion_history.append((f,x,y))
            if not self.motion_entries or f>self.motion_entries[-1][0]:self.motion_entries.append((f,entry,x,y))

    def _step(self, before, current, after):
        f,image,gray,entry=current
        visual=entry.get('ball_visual') or {}
        if visual.get('source')=='manual':
            self.history.clear();self.pending=None
            return
        entry['ball_visual']={'status':'uncertain','source':'motion_component_v2'}
        h,w=gray.shape;scale=w/1920
        raw=entry.get('ball')
        measured=(isinstance(raw,(list,tuple)) and len(raw)>3
                  and all(isinstance(v,(int,float)) and math.isfinite(v) for v in (raw[0],raw[1],raw[3]))
                  and raw[3]>=.65 and not entry.get('interp'))
        if self.history and f-self.history[-1][0]>max(2,round(.18*self.fps)):
            self.history.clear();self.pending=None
        predicted=None
        if self.history:
            last=self.history[-1]
            vx=vy=0.
            if len(self.history)==2:
                a,b=self.history;dt=b[0]-a[0]
                vx=(b[1]-a[1])/dt;vy=(b[2]-a[2])/dt
            gap=f-last[0]
            predicted=(last[1]+vx*gap,last[2]+vy*gap)
        seeds=[]
        if measured:seeds.append((raw[0],raw[1],max(16,round(24*scale))))
        # Search proposals cannot disturb an existing seeded image history.
        anchor=corroborated_search_anchor(entry,scale) if not measured and not self.history else None
        if anchor:seeds.append((*anchor,max(16,round(24*scale))))
        if predicted:
            radius=max(22,round((24+8*(f-self.history[-1][0]))*scale))
            seeds.append((*predicted,min(round(90*scale),radius)))
        candidates=[]
        foreground=None
        for sx,sy,radius in seeds:
            x0,y0=max(0,round(sx)-radius),max(0,round(sy)-radius)
            x1,y1=min(w,round(sx)+radius+1),min(h,round(sy)+radius+1)
            if x0>=x1 or y0>=y1:continue
            roi=image[y0:y1,x0:x1];g=gray[y0:y1,x0:x1]
            hsv=cv2.cvtColor(roi,cv2.COLOR_BGR2HSV)
            # Two-sided difference rejects the previous ball's empty position,
            # static lines, and much of the net. White/blurred balls are allowed.
            motion=(cv2.subtract(g,before[2][y0:y1,x0:x1])>18)&(cv2.subtract(g,after[2][y0:y1,x0:x1])>18)
            bright=(hsv[:,:,2]>max(155,float(np.median(hsv[:,:,2]))+18))
            appearance=((hsv[:,:,0]>=18)&(hsv[:,:,0]<=100)&(hsv[:,:,1]>=20))|((hsv[:,:,1]<100)&(hsv[:,:,2]>185))
            mask=(motion&bright&appearance).astype(np.uint8)
            n,_,stats,centres=cv2.connectedComponentsWithStats(mask)
            for i in range(1,n):
                left,top,cw,ch,area=map(int,stats[i])
                if not max(2,3*scale*scale)<=area<=400*scale*scale:continue
                if max(cw,ch)>max(12,40*scale) or max(cw,ch)>5*max(1,min(cw,ch)):continue
                if left==0 or top==0 or left+cw>=x1-x0 or top+ch>=y1-y0:continue
                x,y=map(float,centres[i]+[x0,y0])
                if not self.history:
                    from .ball_motion_search import large_motion_regions
                    if foreground is None:foreground=large_motion_regions(before[2],gray,after[2],scale)
                    if foreground[min(h-1,round(y)),min(w-1,round(x))]:continue
                near_raw=math.dist((x,y),raw[:2]) if measured else math.inf
                near_hint=math.dist((x,y),anchor) if anchor else math.inf
                near_prediction=math.dist((x,y),predicted) if predicted else math.inf
                if not measured and predicted and near_prediction>14*scale:continue
                if not self.history and near_raw>14*scale and near_hint>10*scale:continue
                if self.history and near_prediction>90*scale and near_raw>12*scale:continue
                # No cold acquisition on heads/feet or an isolated shirt patch.
                on_body=False
                inside_player=False
                for p in (entry.get('players',[])+entry.get('unidentified_players',[])
                          +entry.get('visual_players',[])
                          +[{'box':box} for box in entry.get('ball_exclusion_boxes',[])]):
                    box=p.get('box')
                    if box and box[0]<=x<=box[2] and box[1]<=y<=box[3]:
                        inside_player=True
                        frac=(y-box[1])/max(1,box[3]-box[1])
                        if frac<.25 or frac>.8:on_body=True
                if on_body and not self.history:continue
                if inside_player and (not measured or not self.history or near_prediction>14*scale):continue
                from .ball_motion_search import wrist_component_supported
                if not wrist_component_supported(image,entry,x,y):continue
                if anchor and not measured:
                    from .ball_motion_search import far_motion_supported, wrist_component_supported
                    if (not far_motion_supported(before[2],gray,after[2],x,y,scale)
                            or not wrist_component_supported(image,entry,x,y)):
                        continue
                score=(near_raw/(20*scale) if measured else 1.0)
                if predicted:score+=min(near_prediction/(40*scale),3.)
                if not any(math.dist((x,y),(c[1],c[2]))<8*scale for c in candidates):
                    candidates.append((score,x,y))
        candidates.sort()
        if not candidates or (len(candidates)>1 and candidates[1][0]-candidates[0][0]<.25):return
        _,x,y=candidates[0]
        if predicted and math.dist((x,y),predicted)>60*scale:
            self.history.clear();self.pending=(f,x,y,entry)
            return
        if not self.history:
            if self.pending:
                pf,px,py,pe=self.pending
                if f-pf<=max(2,round(.1*self.fps)) and 1*scale<=math.dist((px,py),(x,y))<=90*scale*(f-pf):
                    self.segment+=1
                    self.segment_start=pf
                    pe['ball_visual']=self._point(px,py)
                    self.history.append((pf,px,py))
                else:
                    self.pending=(f,x,y,entry);return
            else:
                self.pending=(f,x,y,entry);return
        self.pending=None
        self.history.append((f,x,y))
        entry['ball_visual']=self._point(x,y)

    def _point(self,x,y):
        return {'status':'observed','source':'motion_component_v2',
                'x':round(x,2),'y':round(y,2),'segment':f'{self.segment_start}:{self.segment}'}
