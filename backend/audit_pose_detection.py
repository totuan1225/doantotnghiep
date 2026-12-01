"""Read-only GPU/CPU pose audit: raw detections and each existing filter gate."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

import cv2
import numpy as np

from app import db
from app.config import POSE_MODEL, HW_PRECISION
from app.cv import court
from app.cv.device import ultralytics_device
from app.cv.exclusions import in_excluded
from app.pipeline import effective_calibration


def main():
    from ultralytics import YOLO
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('video_id')
    ap.add_argument('--frames', default='3455,3539')
    ap.add_argument('--conf', type=float, default=.25)
    ap.add_argument('--imgsz', type=int, default=1920)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with db.connect() as con:
        video = dict(con.execute('SELECT * FROM videos WHERE id=?', (args.video_id,)).fetchone())
    H, _, _ = effective_calibration(args.video_id)
    device = ultralytics_device()
    model = YOLO(POSE_MODEL)
    cap = cv2.VideoCapture(video['path'])
    evidence = []
    try:
        for f in map(int, args.frames.split(',')):
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, image = cap.read()
            if not ok:
                raise ValueError(f'Cannot decode {f}')
            start = time.perf_counter()
            result = model.predict(image, device=device, half=HW_PRECISION=='fp16' and device!='cpu',
                                   imgsz=args.imgsz, conf=args.conf, classes=[0], verbose=False)[0]
            elapsed = time.perf_counter()-start
            rows = []
            for i, box in enumerate(result.boxes.xyxy.cpu().numpy()):
                x1,y1,x2,y2 = map(float,box)
                kp = result.keypoints.xy[i].cpu().numpy() if result.keypoints is not None else None
                kc = result.keypoints.conf[i].cpu().numpy() if result.keypoints is not None and result.keypoints.conf is not None else None
                foot = ((x1+x2)/2,y2)
                if kp is not None and len(kp)>=17 and np.all(kp[15:17]>0):
                    foot = tuple(float(x) for x in kp[15:17].mean(axis=0))
                xy = court.img_to_court(H,np.array([foot]))[0] if H is not None else None
                reason = 'accepted'
                if in_excluded((x1+x2)/2,(y1+y2)/2,video['width'],video['height']):
                    reason = 'exclusion_center'
                elif xy is not None and not (-.45<=xy[0]<=court.COURT_W+.45 and -1.8<=xy[1]<=court.COURT_L+2.2):
                    reason = 'court_filter'
                row = {'box':[round(x,1) for x in box.tolist()], 'conf':float(result.boxes.conf[i]),
                       'reason':reason, 'court_xy':xy.tolist() if xy is not None else None,
                       'kp':kp.tolist() if kp is not None else [], 'kp_conf':kc.tolist() if kc is not None else []}
                rows.append(row)
                color=(0,255,0) if reason=='accepted' else (0,0,255)
                cv2.rectangle(image,(int(x1),int(y1)),(int(x2),int(y2)),color,2)
                cv2.putText(image,f'{i}: {row["conf"]:.2f} {reason}',(int(x1),max(15,int(y1)-5)),0,.48,color,1)
            cv2.imwrite(str(args.output/f'frame-{f}.jpg'),image)
            evidence.append({'frame':f,'device':device,'elapsed':elapsed,'detections':rows})
            print(json.dumps({'frame':f,'seconds':round(elapsed,3),'raw':len(rows),
                              'accepted':[{'box':r['box'],'conf':round(r['conf'],3)} for r in rows if r['reason']=='accepted']}),flush=True)
    finally:
        cap.release()
    (args.output/'raw.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
