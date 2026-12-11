"""Reacquire a ball from consistent, image-supported motion components.

The court homography limits the search area, never supplies a flight position
or height. Every returned point is an actual current-image component centre.
"""
from collections import deque
import math

import cv2
import numpy as np

from .court import COURT_L, COURT_W


def far_motion_supported(before, gray, after, x, y, scale):
    """Reject weak moving texture before a far-court cold start.

    Wind and compression can move a few bright edge pixels coherently. A
    newly exposed ball must brighten its small centre in both neighbours;
    four plausible centroids alone do not establish an independent object.
    This gate never changes existing detector-supported observations.
    """
    radius=max(1,round(scale))
    h,w=gray.shape
    ix,iy=round(x),round(y)
    region=np.s_[max(0,iy-radius):min(h,iy+radius+1),
                 max(0,ix-radius):min(w,ix+radius+1)]
    centre=gray[region].astype(np.int16)
    delta=np.minimum(centre-before[region],centre-after[region])
    return bool(delta.size and delta.mean()>=32 and delta.max()>=55)


def large_motion_regions(before, gray, after, scale):
    """A small bright fragment of a moving person is still part of that person.

    Build the parent foreground before colour/brightness fragments it. This
    also covers distant people the pose model did not detect.
    """
    motion=(np.maximum(cv2.absdiff(gray,before),cv2.absdiff(gray,after))>18).astype(np.uint8)
    size=max(3,2*round(scale)+1)
    motion=cv2.morphologyEx(motion,cv2.MORPH_CLOSE,np.ones((size,size),np.uint8))
    count,labels,stats,_=cv2.connectedComponentsWithStats(motion)
    large=np.zeros(count,bool)
    if count>1:
        large[1:]=((stats[1:,cv2.CC_STAT_WIDTH]>70*scale)
                   |(stats[1:,cv2.CC_STAT_HEIGHT]>70*scale)
                   |(stats[1:,cv2.CC_STAT_AREA]>900*scale*scale))
    return large[labels]


def wrist_component_supported(image, entry, x, y):
    """A white hand/paddle glint cannot cold-start a ball near the wrist.

    A chromatic yellow/lime ball can still pass a racket at contact. Existing
    detector-supported observations are independent of this search-only gate.
    """
    scale=image.shape[1]/1920
    near=False
    for p in entry.get('players',[]):
        kp=p.get('kp') or []
        for joint in (9,10):
            if len(kp)>joint and len(kp[joint])>=2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in kp[joint][:2]):
                if math.dist((x,y),kp[joint][:2])<=45*scale:near=True
    if not near:return True
    radius=max(2,round(3*scale));h,w=image.shape[:2]
    ix,iy=round(x),round(y)
    patch=image[max(0,iy-radius):min(h,iy+radius+1),max(0,ix-radius):min(w,ix+radius+1)]
    if not patch.size:return False
    hsv=cv2.cvtColor(patch,cv2.COLOR_BGR2HSV)
    chromatic=(hsv[:,:,0]>=22)&(hsv[:,:,0]<=95)&(hsv[:,:,1]>=100)&(hsv[:,:,2]>=160)
    return int(np.count_nonzero(chromatic))>=max(2,round(3*scale*scale))


class BallMotionSearch:
    def __init__(self, fps, homography):
        self.fps = float(fps)
        self.H = np.asarray(homography, dtype=np.float64)
        self.recent = deque(maxlen=4)
        self.last_frame = None
        self.current = None
        self.far_pixels = None
        try:
            inv=np.linalg.inv(self.H)
            corners=[]
            for x,y in ((0,0),(COURT_W,0),(0,COURT_L/2),(COURT_W,COURT_L/2)):
                p=inv @ [x,y,1]
                corners.append(p[:2]/p[2])
            corners=np.asarray(corners)
            if np.isfinite(corners).all():
                self.far_pixels=(float(corners[:,0].min()),float(corners[:,0].max()),
                                 float(corners[:2,1].max()),float(corners[:,1].max()))
        except (ValueError,np.linalg.LinAlgError):
            pass

    def reset(self):
        self.recent.clear()
        self.last_frame = None
        self.current = None

    def attached_frames(self, points, scale):
        """A paddle/hand highlight follows a wrist; a flying ball separates.

        Return only frames in measured near-wrist pairs, so rejecting an
        attached highlight cannot erase a previous independent ball flight.
        """
        wrists={}
        for f,entry,x,y in points:
            for p in entry.get('players',[]):
                kp=p.get('kp') or []
                conf=p.get('kp_conf') or []
                for joint in (9,10):
                    if len(kp)<=joint or len(kp[joint])<2:continue
                    if len(conf)>joint and conf[joint]<.3:continue
                    wx,wy=kp[joint][:2]
                    if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (wx,wy)):continue
                    if math.hypot(x-wx,y-wy)<=70*scale:
                        wrists.setdefault((p.get('id'),joint),[]).append((f,x-wx,y-wy))
        rejected=set()
        for samples in wrists.values():
            samples=sorted(set(samples))
            for a,b in zip(samples,samples[1:]):
                df=b[0]-a[0]
                if (0<df<=max(2,round(.1*self.fps))
                        and math.dist(a[1:],b[1:])<=3*scale*df*30/self.fps):
                    rejected.update((a[0],b[0]))
        return rejected

    def step(self, before, current, after):
        f, image, gray, entry = current
        h, w = gray.shape
        scale = w / 1920
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        # Cold search uses chromatic balls, not arbitrary white net/line flecks.
        chromatic = ((hsv[:, :, 0] >= 18) & (hsv[:, :, 0] <= 95)
                & (hsv[:, :, 1] >= 45) & (hsv[:, :, 2] >= 150)
                )
        appearance=chromatic.copy()
        far_mask=np.zeros((h,w),bool)
        if self.far_pixels is not None:
            left,right,_,bottom=self.far_pixels
            x0,x1=max(0,int(left-40*scale)),min(w,math.ceil(right+40*scale))
            y1=min(h,math.ceil(bottom))
            if x0<x1 and y1>0:far_mask[:y1,x0:x1]=True
            # Desaturated balls against the far background need no guessed
            # coordinate, but must survive four-image validation below.
            appearance |= far_mask & (hsv[:,:,1]<100) & (hsv[:,:,2]>=170)
        # A weak/fitted coordinate only opens a small search area for a
        # blurred white component. It never supplies an emitted coordinate.
        raw = entry.get('ball')
        seeds = []
        if (isinstance(raw, (list, tuple)) and len(raw) > 3
                and all(isinstance(v, (int, float)) and math.isfinite(v) for v in raw[:2])
                and (entry.get('interp') or isinstance(raw[3], (int, float)) and raw[3] >= .35)):
            seeds.append(raw[:2])
        proposal = entry.get('ball_search') or {}
        if not isinstance(proposal,dict):proposal={}
        alternates=proposal.get('alternates') or []
        for hint in [proposal]+(alternates[:2] if isinstance(alternates,list) else []):
            if (isinstance(hint,dict) and hint.get('source') == 'tracknet_v2'
                    and all(isinstance(hint.get(k), (int, float)) and math.isfinite(hint[k])
                            for k in ('x', 'y', 'confidence')) and hint['confidence'] >= .35):
                seeds.append((hint['x'], hint['y']))
        for sx, sy in seeds:
            radius = max(16, round(32*scale))
            x, y = round(sx), round(sy)
            y0, y1 = max(0,y-radius), min(h,y+radius+1)
            x0, x1 = max(0,x-radius), min(w,x+radius+1)
            if x0 < x1 and y0 < y1:
                appearance[y0:y1,x0:x1] |= ((hsv[y0:y1,x0:x1,1] < 100)
                                           & (hsv[y0:y1,x0:x1,2] >= 170))
        mask = (appearance & (cv2.subtract(gray, before[2]) > 12)
                & (cv2.subtract(gray, after[2]) > 12)).astype(np.uint8)
        if far_mask.any():
            mask[far_mask & large_motion_regions(before[2],gray,after[2],scale)]=0
        for p in (entry.get('players', []) + entry.get('unidentified_players', [])
                  + entry.get('visual_players', [])
                  + [{'box':box} for box in entry.get('ball_exclusion_boxes', [])]):
            box = p.get('box')
            if not box:
                continue
            x0, y0, x1, y1 = box
            margin = max(2, round(4 * scale))
            mask[max(0, int(y0)-margin):min(h, math.ceil(y1)+margin),
                 max(0, int(x0)-margin):min(w, math.ceil(x1)+margin)] = 0
        count, _, stats, centres = cv2.connectedComponentsWithStats(mask)
        candidates = []
        for i in range(1, count):
            left, top, cw, ch, area = map(int, stats[i])
            if not max(2, 3*scale*scale) <= area <= 150*scale*scale:
                continue
            if max(cw, ch) > max(9, 32*scale) or max(cw, ch) > 5*max(1, min(cw, ch)):
                continue
            x, y = map(float, centres[i])
            q = self.H @ [x, y, 1]
            if not np.isfinite(q).all() or abs(q[2]) < 1e-9:
                continue
            cx, cy = q[:2] / q[2]
            # With no trusted detector anchor, never cold-start on feet along
            # the neighbouring sideline or the walkway behind the baseline.
            # Existing seeded tracking still handles a live ball leaving court.
            in_court=0 <= cx <= COURT_W and 0 <= cy <= COURT_L
            airborne=(self.far_pixels is not None
                      and self.far_pixels[0]-40*scale <= x <= self.far_pixels[1]+40*scale
                      and 0 <= y < self.far_pixels[2])
            if in_court or airborne:
                if not wrist_component_supported(image,entry,x,y):continue
                if (far_mask[min(h-1,round(y)),min(w-1,round(x))]
                        and not far_motion_supported(before[2],gray,after[2],x,y,scale)):
                    continue
                is_colour=bool(chromatic[min(h-1,round(y)),min(w-1,round(x))])
                candidates.append((x, y, area, is_colour, bool(far_mask[min(h-1,round(y)),min(w-1,round(x))])))
        # A cluttered image is ambiguous. Do not pick the first arbitrary blob.
        if len(candidates) > 24:
            candidates = []
        if self.last_frame is not None and f != self.last_frame+1:
            self.reset()
        self.last_frame = f
        self.current = (f, entry, candidates)
        # Short occlusion/blur can remove one image component. Keep measured
        # anchors, without inventing a component in the missing frame.
        if not candidates:
            return None
        if self.recent and f-self.recent[-1][0] > max(2, round(.07*self.fps)):
            self.recent.clear()
        self.recent.append((f, entry, candidates))
        if len(self.recent) < 3:
            return None
        a, b, c = list(self.recent)[-3:]
        dt1, dt2 = b[0]-a[0], c[0]-b[0]
        tracks = []
        unit = scale * 30 / self.fps
        for pa in a[2]:
            for pb in b[2]:
                v1 = np.subtract(pb[:2], pa[:2]) / dt1
                speed = float(np.linalg.norm(v1))
                # Slow retrieval/rolling cannot cold-start a flight track.
                far_slow=pa[4] and pb[4]
                if not (2 if far_slow else 5)*unit <= speed <= 105*unit:
                    continue
                for pc in c[2]:
                    v2 = np.subtract(pc[:2], pb[:2]) / dt2
                    speed2 = float(np.linalg.norm(v2))
                    residual = float(np.linalg.norm(v2-v1)) / ((dt1+dt2)/2)
                    if (not (2 if far_slow and pc[4] else 5)*unit <= speed2 <= 105*unit
                            or residual > 16*scale*(30/self.fps)**2
                            or np.dot(v1, v2) < .7*speed*speed2
                            or max(pa[2], pb[2], pc[2]) > 5*min(pa[2], pb[2], pc[2])):
                        continue
                    cautious=not (pa[3] and pb[3] and pc[3]) or min(speed,speed2)<5*unit
                    prefix=None
                    if cautious:
                        if len(self.recent)<4:continue
                        previous=self.recent[0]
                        dt0=a[0]-previous[0]
                        if not 0<dt0<=max(2,round(.1*self.fps)):continue
                        matches=[]
                        for p0 in previous[2]:
                            v0=np.subtract(pa[:2],p0[:2])/dt0
                            s0=float(np.linalg.norm(v0))
                            if (2*unit<=s0<=105*unit and np.dot(v0,v1)>.85*s0*speed
                                    and np.linalg.norm(v1-v0)/((dt0+dt1)/2)<=8*unit*unit
                                    and max(p0[2],pa[2])<=3*min(p0[2],pa[2])):
                                matches.append(p0)
                        if len(matches)!=1:continue
                        prefix=(previous,matches[0])
                    tracks.append((residual, (pa, pb, pc),prefix))
        tracks.sort(key=lambda t: t[0])
        if not tracks:
            return None
        if len(tracks) > 1 and tracks[1][0] - tracks[0][0] < 3*scale:
            return None
        result=[(row[0],row[1],pt[0],pt[1]) for row,pt in zip((a,b,c),tracks[0][1])]
        if tracks[0][2] is not None:
            row,pt=tracks[0][2];result.insert(0,(row[0],row[1],pt[0],pt[1]))
        return result
