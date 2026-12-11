"""Observed slow ground roll after a far-side failure at the net face.

The evidence is a sustained measured roll, not the absence of detections or
the final image position. Opposing-player proximity/continued flight veto it.
"""
import math
import numpy as np
from .metric_evidence import observed_centre


def far_net_dead_roll(entries,start,end,fps,net):
    if not net:
        return None
    scale=net['width']/1920
    def level(point):return point[2]-(net['slope']*point[1]+net['intercept'])
    points=[(e['f'],*observed_centre(e)) for e in entries
            if start<=e['f']<=end and observed_centre(e) is not None]
    by={e['f']:e for e in entries}
    for index,p in enumerate(points):
        frame,x,y=p
        if frame-start<fps or not net['x0']<=x<=net['x1']:
            continue
        if not net['ground_offset']-35*scale<=level(p)<=net['ground_offset']+5*scale:
            continue
        before=[q for q in points[max(0,index-math.ceil(1.2*fps)):index] if 0<frame-q[0]<=1.2*fps]
        roll=[q for q in points[index:] if 0<=q[0]-frame<=fps]
        if len(before)<5 or len(roll)<8 or roll[-1][0]-frame<.65*fps:
            continue
        if not any(level(q)<-15*scale for q in before):
            continue
        if any(level(q)>level(p)+5*scale for q in before[-math.ceil(.5*fps):]):
            continue
        if any(b[0]-a[0]>.2*fps for a,b in zip(roll,roll[1:])):
            continue
        if level(roll[-1])>level(p)-15*scale or any(level(q)>net['ground_offset']+15*scale for q in roll):
            continue
        times=np.array([(q[0]-frame)/fps for q in roll]);xy=np.array([q[1:] for q in roll])
        design=np.column_stack((times,np.ones(len(times))))
        coef=np.linalg.lstsq(design,xy,rcond=None)[0]
        residual=float(np.sqrt(np.mean(np.sum((design@coef-xy)**2,axis=1))))
        speed=float(np.linalg.norm(coef[0]))
        if residual>3*scale or not 15*scale<speed<180*scale:
            continue
        later=[q for q in points if frame<q[0]<=frame+1.25*fps]
        if any(level(q)>net['ground_offset']+25*scale or level(q)<-15*scale for q in later):
            continue
        # A near-side player could have played a legal volley at the same
        # image location. Require the net-face failure to be unopposed.
        opposing=False
        for q in before[-math.ceil(.5*fps):]+roll:
            for player in by.get(q[0],{}).get('players',[]):
                kp=player.get('kp') or [];box=player.get('box')
                if player.get('team')!='near' or len(kp)<17 or not box:
                    continue
                height=box[3]-box[1]
                if any(math.dist(kp[j],q[1:])<.45*height for j in (9,10)):
                    opposing=True
        if opposing:
            continue
        impact=next((q for q in before if level(q)>2*scale),None)
        if impact is None:
            continue
        return dict(version=1,source='image_dead_roll_v1',failed_side='far',
                    frame=frame,impact_frame=impact[0],roll_end_frame=roll[-1][0],
                    measured_frames=[q[0] for q in roll],residual_px=round(residual,2))
    return None
