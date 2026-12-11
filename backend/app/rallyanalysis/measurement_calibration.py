"""Refine a nearby court calibration against paint for statistical measurement.

Never replaces the saved/global calibration or raw tracking. Separate holdout
source images must support the result; a failed fit remains unavailable.
"""
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares
from ..cv.court import COURT_W, COURT_L, NET_Y, KITCHEN

UNIT_CORNERS = np.array([[0.,0.],[1.,0.],[0.,1.],[1.,1.]])
COURT_CORNERS = UNIT_CORNERS * [COURT_W, COURT_L]


def project_template(corners, points):
    rows, values = [], []
    for (x,y),(u,v) in zip(UNIT_CORNERS,corners):
        rows.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
        values.extend([u,v])
    try:
        matrix = np.r_[np.linalg.solve(rows,values),1.].reshape(3,3)
    except np.linalg.LinAlgError:
        return None
    hom = np.column_stack((points,np.ones(len(points)))) @ matrix.T
    if np.any(np.abs(hom[:,2])<1e-8):
        return None
    return hom[:,:2]/hom[:,2:3]


def refine_from_images(images, H):
    from .metric_evidence import line_alignment
    if len(images)<4 or any(im.shape != images[0].shape for im in images):
        return None
    height,width = images[0].shape[:2]
    try:
        hom = np.column_stack((COURT_CORNERS,np.ones(4))) @ np.linalg.inv(H).T
    except (ValueError,np.linalg.LinAlgError):
        return None
    if not np.isfinite(hom).all() or np.any(np.abs(hom[:,2])<1e-8):
        return None
    old_corners = hom[:,:2]/hom[:,2:3]
    if cv2.contourArea(old_corners[[0,1,3,2]].astype(np.float32)) < .02*width*height:
        return None
    white = []
    for im in images[:3]:
        hsv = cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
        white.append((hsv[:,:,1]<80)&(hsv[:,:,2]>165))
    mask = (np.sum(white,axis=0)>=2).astype(np.uint8)
    if mask.mean()<.001:
        return None
    distance = cv2.distanceTransform(1-mask,cv2.DIST_L2,3)
    lines = [((0,y/COURT_L),(1,y/COURT_L)) for y in (0,NET_Y-KITCHEN,NET_Y+KITCHEN,COURT_L)]
    lines.extend([((x,0),(x,1)) for x in (0,1)])
    lines.extend([((.5,a/COURT_L),(.5,b/COURT_L)) for a,b in ((0,NET_Y-KITCHEN),(NET_Y+KITCHEN,COURT_L))])
    points = np.vstack([np.linspace(a,b,100)[5:-5] for a,b in lines])
    initial = (old_corners/[width,height]).ravel()
    def residual(parameters):
        xy = project_template(parameters.reshape(4,2),points)
        if xy is None or not np.isfinite(xy).all():
            return np.full(len(points)+8,1e3)
        x,y = (xy*[width,height]).T
        error = map_coordinates(distance,[y,x],order=1,mode='constant',cval=200.)
        return np.r_[error,(parameters-initial)*np.tile([width,height],4)*.03]
    fit = least_squares(residual,initial,bounds=(initial-.1,initial+.1),
                        diff_step=1e-4,loss='soft_l1',f_scale=5,max_nfev=150)
    corners = fit.x.reshape(4,2)*[width,height]
    area = cv2.contourArea(corners[[0,1,3,2]].astype(np.float32))
    old_area = cv2.contourArea(old_corners[[0,1,3,2]].astype(np.float32))
    if not fit.success or not .65 <= area/old_area <= 1.55:
        return None
    matrix = cv2.getPerspectiveTransform(corners.astype(np.float32),COURT_CORNERS.astype(np.float32))
    support = [line_alignment(im,matrix) for im in images]
    # Every line must survive the held-out source image, not just the
    # average objective used for fitting. Reject a moving camera/other court.
    if any(s is None or min(s)<.70 for s in support):
        return None
    return dict(status='passed',reason='court_lines_refined',source='image_line_refinement_v1',
                homography=matrix.tolist(),source_homography=np.asarray(H).tolist(),
                line_support=np.median(support,axis=0).round(3).tolist(),
                holdout_support=[round(float(x),3) for x in support[-1]],
                corners=corners.tolist())


@lru_cache(maxsize=24)
def _fit_video(path,mtime,size,matrix,fps,count):
    frames = sorted({min(count-1,round(3*fps)),round(count*.28),round(count*.56),round(count*.84)})
    if len(frames)<4:
        return None
    cap = cv2.VideoCapture(path);images=[]
    try:
        for frame in frames:
            cap.set(cv2.CAP_PROP_POS_FRAMES,frame)
            ok,image = cap.read()
            if not ok:
                return None
            images.append(image)
    finally:
        cap.release()
    result = refine_from_images(images,np.asarray(matrix).reshape(3,3))
    if result is not None:
        result['source_frames']=frames
    return result


def measurement_calibration(video,H):
    path = Path(video.get('path') or '')
    if H is None or not path.is_file() or not video.get('frame_count'):
        return None
    matrix = np.asarray(H,dtype=float)
    if matrix.shape!=(3,3) or not np.isfinite(matrix).all():
        return None
    stat=path.stat()
    return _fit_video(str(path),stat.st_mtime_ns,stat.st_size,tuple(matrix.ravel()),
                      float(video.get('fps') or 30),int(video['frame_count']))
