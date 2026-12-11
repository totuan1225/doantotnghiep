"""Image evidence of a held ball during baseline preparation, never a flight point."""
from collections import defaultdict,deque
import math
import cv2
import numpy as np
from .court import COURT_L


class HandBallState:
    def __init__(self,fps=30.):
        self.fps=float(fps)
        self.tracks=defaultdict(lambda:deque(maxlen=max(10,math.ceil(self.fps))))
        self.last=None

    def step(self,frame,image,players):
        if self.last is not None and frame!=self.last+1:self.tracks.clear()
        self.last=frame
        found=[]
        for p in players:
            xy=p.get('cxy');box=p.get('box');kp=p.get('kp') or [];conf=p.get('kp_conf') or []
            if (not box or len(kp)<17 or not xy or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in xy)
                    or not (xy[1]<=1.5 or xy[1]>=COURT_L-1.5)):
                continue
            height=box[3]-box[1]
            if height<20:continue
            for joint in (9,10):
                wx,wy=kp[joint][:2]
                if not (wx>0 and wy>0) or conf and conf[joint]<.3:continue
                radius=max(4,round(.16*height))
                x0,y0=max(0,round(wx)-radius),max(0,round(wy)-radius)
                x1,y1=min(image.shape[1],round(wx)+radius+1),min(image.shape[0],round(wy)+radius+1)
                if x0>=x1 or y0>=y1:continue
                hsv=cv2.cvtColor(image[y0:y1,x0:x1],cv2.COLOR_BGR2HSV)
                mask=((hsv[:,:,0]>=26)&(hsv[:,:,0]<=95)&(hsv[:,:,1]>=100)&(hsv[:,:,2]>=160)).astype(np.uint8)
                count,_,stats,centres=cv2.connectedComponentsWithStats(mask)
                candidates=[]
                for i in range(1,count):
                    _,_,w,h,area=stats[i]
                    if (not max(2,.00015*height*height)<=area<=.003*height*height
                            or max(w,h)>max(6,.08*height) or max(w,h)>2.5*min(w,h)):
                        continue
                    x,y=centres[i]+[x0,y0]
                    distance=math.hypot(x-wx,y-wy)/height
                    if distance<=.13:candidates.append((distance,float(x),float(y)))
                candidates.sort()
                if not candidates or len(candidates)>1 and candidates[1][0]-candidates[0][0]<.025:continue
                _,x,y=candidates[0]
                track=self.tracks[(p['id'],joint)]
                if track and frame-track[-1][0]>max(2,round(.1*self.fps)):track.clear()
                track.append((frame,x,y,wx,wy,height))
                recent=[q for q in track if frame-q[0]<=round(.67*self.fps)]
                if (len(recent)<max(6,round(.33*self.fps))
                        or frame-recent[0][0]<.45*self.fps):continue
                offsets=np.array([[(q[1]-q[3])/q[5],(q[2]-q[4])/q[5]] for q in recent])
                excursion=max(np.ptp([q[3] for q in recent]),np.ptp([q[4] for q in recent]))/height
                ball_excursion=max(np.ptp([q[1] for q in recent]),np.ptp([q[2] for q in recent]))/height
                if offsets.std(axis=0).max()>.025 or excursion<.03 or ball_excursion<.6*excursion:continue
                found.append(dict(version=1,kind='ball_held',source='hand_colour_v1',
                                  player_id=p['id'],hand=joint,start_frame=recent[0][0],
                                  x=round(x,2),y=round(y,2)))
        # Two distinct held objects are ambiguous; do not pick an arbitrary one.
        if len(found)>1 and any(math.dist((a['x'],a['y']),(found[0]['x'],found[0]['y']))>4*image.shape[1]/1920 for a in found[1:]):
            return None
        return found[0] if found else None
