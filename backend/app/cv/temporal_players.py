"""Resolve short observed identity gaps using stable observations on both sides.

This is offline reconciliation, not a predicted skeleton: only an existing
neutral detection may acquire a label. Geometry and confidence stay measured.
"""
from collections import deque
import math

from .confirmed_identity import _appearance_distance, _features, _iou


class TemporalPlayerReconciler:
    def __init__(self,fps=30.):
        self.max_gap=max(1,int(.25*fps))
        self.frames=deque(maxlen=self.max_gap+4)
        self.last=None
        self.restored=0

    def observe(self,image,entry):
        f=entry['f']
        if self.last is not None and f!=self.last+1:self.frames.clear()
        self.last=f
        observations=entry.get('players',[])+entry.get('unidentified_players',[])
        features={id(p):_features(image,p['box'],p.get('kp')) for p in observations}
        self.frames.append((entry,features))
        if len(self.frames)<5:return
        rows=list(self.frames)
        def person(row,pid,anchor=False):
            return next((p for p in row[0].get('players',[]) if p['id']==pid
                         and (not anchor or p.get('identity_source')!='temporal_bracket')),None)
        current,previous=rows[-1],rows[-2]
        for end in current[0].get('players',[]):
            if end.get('identity_source')=='temporal_bracket':continue
            pid=end['id'];right=person(previous,pid,anchor=True)
            if right is None or end.get('tg')!=right.get('tg'):continue
            for i in range(len(rows)-4,0,-1):
                left=person(rows[i],pid,anchor=True);left_before=person(rows[i-1],pid,anchor=True)
                if left is None:continue
                middle=rows[i+1:-2]
                if not middle or len(middle)>self.max_gap:break
                if left_before is None:continue
                if left.get('tg')!=right.get('tg'):break
                # Confirm the same body before/after, not a lone colour hit.
                if _appearance_distance(rows[i][1][id(left)],previous[1][id(right)])>.45:break
                chosen=[]
                missing=[row for row in middle if person(row,pid) is None]
                for row in missing:
                    e,desc=row
                    ratio=(e['f']-rows[i][0]['f'])/(previous[0]['f']-rows[i][0]['f'])
                    expected=tuple(a+(b-a)*ratio for a,b in zip(left['box'],right['box']))
                    candidates=[]
                    for p in e.get('unidentified_players',[]):
                        if p.get('team')!=right.get('team') or (p.get('detection_confidence') or 0)<.25:continue
                        if any(q is not p and _iou(p['box'],q['box'])>.08
                               for q in e.get('players',[])+e.get('unidentified_players',[])):continue
                        a,b=p['box'],expected;h=max(1,b[3]-b[1])
                        if not .55<=(a[3]-a[1])/h<=1.8:continue
                        distance=math.hypot((a[0]+a[2]-b[0]-b[2])/2,a[3]-b[3])/h
                        if _iou(a,b)<.3 or distance>.4:continue
                        if max(_appearance_distance(desc[id(p)],rows[i][1][id(left)]),
                               _appearance_distance(desc[id(p)],previous[1][id(right)]))>.5:continue
                        candidates.append(p)
                    if len(candidates)!=1:break
                    chosen.append((row,candidates[0]))
                if len(chosen)!=len(missing):break
                for row,p in chosen:
                    e,desc=row
                    restored={**p,'id':pid,'num':pid,'tg':right.get('tg'),'id_ambiguous':False,
                              'identity_source':'temporal_bracket'}
                    restored.pop('reason',None)
                    e['unidentified_players']=[q for q in e.get('unidentified_players',[]) if q is not p]
                    e.setdefault('players',[]).append(restored)
                    e['visual_players']=[q for q in e.get('visual_players',[]) if q.get('id')!=pid]
                    desc[id(restored)]=desc[id(p)]
                    self.restored+=1
                break
