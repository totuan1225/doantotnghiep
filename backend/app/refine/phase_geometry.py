"""Measured net geometry and conservative same-side net-fault evidence."""
from functools import lru_cache
from pathlib import Path
import math
import cv2
import numpy as np
from ..cv.court import COURT_W,NET_Y


def measure_net(image,H):
    """Locate tape above mesh, rather than treating a court line as the net."""
    h,w=image.shape[:2];scale=w/1920
    try:
        inv=np.linalg.inv(np.asarray(H,dtype=float))
        p=np.asarray([inv@[x,NET_Y,1.] for x in (0.,COURT_W)])
        p=p[:,:2]/p[:,2:3]
        left,right=sorted(p[:,0]);gy=float(p[:,1].mean())
    except (ValueError,np.linalg.LinAlgError):return None
    if not np.isfinite(p).all() or right-left<.15*w:return None
    x0,x1=max(0,math.ceil(left+.08*(right-left))),min(w,math.floor(right-.08*(right-left)))
    lo,hi=max(30,round(gy-.14*h)),min(h-round(.13*h),round(gy+.025*h))
    if lo>=hi or x0>=x1:return None
    gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    hsv=cv2.cvtColor(image,cv2.COLOR_BGR2HSV)
    edges=cv2.Canny(gray,45,110)>0
    points=[]
    pad=max(4,round(4*scale));depth=max(12,round(26*scale))
    for a,b in zip(np.linspace(x0,x1,6,dtype=int)[:-1],np.linspace(x0,x1,6,dtype=int)[1:]):
        best=None
        for y in range(lo,hi):
            white=float(((hsv[y,a:b,1]<80)&(hsv[y,a:b,2]>150)).mean())
            below=float(edges[y+pad:y+depth,a:b].mean())
            above=float(edges[y-depth:y-pad,a:b].mean())
            score=white*(below+.01)/(above+.01)
            if white>=.4 and below>=.12 and score>=1.5 and (best is None or score>best[0]):best=(score,(a+b)/2,y)
        if best:points.append(best)
    if len(points)<3:return None
    xx=np.array([p[1] for p in points]);yy=np.array([p[2] for p in points])
    slope,intercept=np.polyfit(xx,yy,1)
    if abs(slope)>.08 or np.max(np.abs(yy-(slope*xx+intercept)))>5*scale:return None
    top=float(slope*((x0+x1)/2)+intercept)
    ground=None
    for delta in range(round(.035*h),round(.12*h)):
        y=round(top+delta)
        if y+16>=h:break
        if float(edges[y:y+16,x0:x1].mean())<.15:
            ground=delta-2*scale;break
    if ground is None:return None
    return dict(version=1,source='image_net_mesh_v1',width=w,height=h,
                x0=float(left),x1=float(right),slope=float(slope),intercept=float(intercept),
                ground_offset=float(ground),support=len(points))


@lru_cache(maxsize=16)
def _video_geometry(path,mtime,size,matrix,fps,frame_count):
    cap=cv2.VideoCapture(path);found=[]
    H=np.asarray(matrix).reshape(3,3)
    try:
        for f in sorted({min(frame_count-1,round(3*fps)),frame_count//2,max(0,frame_count-round(2*fps))}):
            cap.set(cv2.CAP_PROP_POS_FRAMES,f);ok,image=cap.read()
            if ok:
                net=measure_net(image,H)
                if net:found.append(net)
    finally:cap.release()
    # Fixed-camera geometry needs agreement in separate source images.
    for candidate in found:
        centre=(candidate['x0']+candidate['x1'])/2;scale=candidate['width']/1920
        close=[n for n in found if abs((n['slope']-candidate['slope'])*centre+n['intercept']-candidate['intercept'])<=6*scale
               and abs(n['ground_offset']-candidate['ground_offset'])<=10*scale]
        if len(close)>=2:return candidate
    return None


def geometry_for_video(video,H):
    path=Path(video.get('path') or '')
    if H is None or not path.is_file() or not video.get('frame_count'):return None
    stat=path.stat()
    return _video_geometry(str(path),stat.st_mtime_ns,stat.st_size,tuple(np.asarray(H).ravel()),
                           float(video.get('fps') or 30),int(video['frame_count']))


def net_faults(td):
    """Near-side shot fails to clear measured tape and falls back to its floor.

    Missing samples alone cannot create a fault. Opposing racket proximity or
    a later measured flight clearing the net vetoes the interpretation.
    """
    net=getattr(td,'net_geometry',None);xy=getattr(td,'observed_px',None)
    if not net or xy is None:return []
    rate=td.fps;scale=net['width']/1920
    good=np.flatnonzero(np.isfinite(xy).all(axis=1))
    points=[(int(i),float(xy[i,0]),float(xy[i,1])) for i in good
            if net['x0']-20*scale<=xy[i,0]<=net['x1']+20*scale]
    def tape(x):return net['slope']*x+net['intercept']
    result=[]
    for k,p in enumerate(points):
        i,x,y=p;level=y-tape(x)
        if not 2*scale<level<net['ground_offset']-15*scale:continue
        before=[q for q in points[max(0,k-math.ceil(.6*rate)):k] if 0<i-q[0]<=.5*rate]
        after=[q for q in points[k+1:k+math.ceil(rate)] if 0<q[0]-i<=.85*rate]
        if len(before)<3 or len(after)<4:continue
        if not any(q[2]-tape(q[1])>net['ground_offset']+35*scale for q in before):continue
        nearby=[q for q in before+after if abs(q[0]-i)<=.25*rate]
        if any(q[2]-tape(q[1])<level-3*scale for q in nearby):continue
        floor=next((q for q in after if q[2]-tape(q[1])>=net['ground_offset']+2*scale),None)
        if floor is None:continue
        chain=[q for q in before if q[0]>=i-.35*rate]+[p]+[q for q in after if q[0]<=floor[0]]
        if (any(b[0]-a[0]>.4*rate for a,b in zip(chain,chain[1:]))
                or any(q[2]<tape(q[1])+2*scale for q in chain)
                or max(q[1] for q in chain)-min(q[1] for q in chain)>90*scale):continue
        # An opponent close enough to volley makes an unseen net clearance
        # plausible; do not turn a tracking dropout into a terminal event.
        opposing=False
        for pid,positions in td.players.items():
            boxes=td.player_box.get(pid);kp=td.player_kp.get(pid)
            if boxes is None or kp is None:continue
            for q in chain:
                qi=q[0]
                if not np.isfinite(positions[qi]).all() or positions[qi,1]>=NET_Y:continue
                if not np.isfinite(boxes[qi]).all():continue
                height=boxes[qi,3]-boxes[qi,1]
                if height<=0:continue
                for joint in (9,10):
                    wrist=kp[qi,joint]
                    if np.isfinite(wrist).all() and math.dist(wrist,(q[1],q[2]))<=.65*height:
                        opposing=True
        if opposing:continue
        later=[q for q in points if floor[0]<q[0]<=floor[0]+1.2*rate]
        if sum(q[2]<tape(q[1])-8*scale for q in later)>=2:continue
        f=td.f0+floor[0]
        if result and f-result[-1]['frame']<rate:continue
        result.append(dict(version=1,source='image_net_fault_v1',frame=f,
                           approach_frame=td.f0+before[0][0],impact_frame=td.f0+i,
                           tape_y=round(tape(x),2),ground_y=round(tape(x)+net['ground_offset'],2)))
    return result
