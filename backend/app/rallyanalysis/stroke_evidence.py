"""Racket-contact estimates from measured image trajectories and observed pose.

No crossing counts or pose peaks are converted into hits. Local trajectory
fits infer an occluded contact position; those fits never become ball samples.
Events remain estimates with their supporting source frames attached.
"""
import hashlib
import json
import math
from collections import OrderedDict,defaultdict
from threading import Lock
import numpy as np
from .metric_evidence import observed_centre

VERSION='trajectory_pose_v1'
_cache=OrderedDict()
_lock=Lock()


def wrist_speed(player,frame,joint,by,fps,height):
    kp=player.get('kp') or [];conf=player.get('kp_conf') or []
    if len(kp)<17 or conf and conf[joint]<.4:
        return 0.
    wrist=np.asarray(kp[joint])-np.mean([kp[5],kp[6]],axis=0)
    speeds=[]
    for delta in (-max(1,round(.1*fps)),max(1,round(.1*fps))):
        other=next((p for p in by.get(frame+delta,{}).get('players',[]) if p['id']==player['id']),None)
        if other and len(other.get('kp') or [])>=17:
            confidence=other.get('kp_conf') or []
            if confidence and confidence[joint]<.4:
                continue
            points=other['kp'];previous=np.asarray(points[joint])-np.mean([points[5],points[6]],axis=0)
            speeds.append(float(np.linalg.norm(wrist-previous)/(abs(delta)/fps)/height))
    return max(speeds,default=0.)


def fit_motion(points, frame, fps):
    if len(points)<4 or points[-1][0]-points[0][0]<.1*fps:
        return None
    t=np.array([(p[0]-frame)/fps for p in points]);xy=np.array([p[1] for p in points])
    X=np.column_stack((t*t,t,np.ones(len(t))))
    coef=np.linalg.lstsq(X,xy,rcond=None)[0]
    error=float(np.sqrt(np.mean(np.sum((X@coef-xy)**2,axis=1))))
    return coef[1],coef[2],error


def candidate_contacts(entries, start, end, fps):
    by={e['f']:e for e in entries}
    points=[(e['f'],observed_centre(e)) for e in entries if observed_centre(e) is not None]
    if not points:
        return []
    frames=np.array([p[0] for p in points]);window=max(4,round(.4*fps))
    result=[]
    for f in range(start,end+1):
        entry=by.get(f)
        if entry is None or entry.get('phase_hint',{}).get('kind')=='ball_held':
            continue
        before=points[np.searchsorted(frames,f-window):np.searchsorted(frames,f)]
        after=points[np.searchsorted(frames,f+1):np.searchsorted(frames,f+window+1)]
        right=fit_motion(after,f,fps)
        if right is None:
            continue
        outgoing,po,error_o=right;speed_o=float(np.linalg.norm(outgoing))
        if speed_o<40:
            continue
        left=fit_motion(before,f,fps)
        pi=None;error_i=0.;cosine=0.
        if left is not None:
            incoming,pi,error_i=left;speed_i=float(np.linalg.norm(incoming))
            cosine=float(incoming@outgoing/max(speed_i*speed_o,1e-9))
            if cosine>.8 and .5<speed_i/speed_o<2:
                continue  # a ball passing the player on one continuous flight
        for player in entry.get('players',[]):
            kp=player.get('kp') or [];conf=player.get('kp_conf') or [];box=player.get('box')
            if (len(kp)<17 or not box or player.get('id_ambiguous')
                    or player.get('observation_source') not in ('full_frame','far_roi','player_roi')):
                continue
            height=box[3]-box[1]
            if height<20 or error_o>max(5,.065*height):
                continue
            hinge=(pi is not None and max(error_i,error_o)<=max(5,.065*height)
                   and np.linalg.norm(pi-po)<=.38*height and cosine<.6)
            contact=(pi+po)/2 if hinge else po
            for joint in (9,10):
                if conf and conf[joint]<.4:
                    continue
                wrist=np.asarray(kp[joint],float)
                if not np.isfinite(wrist).all() or np.any(wrist<=0):
                    continue
                distance=float(np.linalg.norm(contact-wrist)/height)
                if distance>(.45 if hinge else .32):
                    continue
                speed=wrist_speed(player,f,joint,by,fps,height)
                if not (.6 if hinge else 1.)<=speed<=15:
                    continue
                if not hinge and (np.linalg.norm(np.array(after[-1][1])-wrist)<.6*height or speed_o<60):
                    continue
                error=error_i+error_o if hinge else error_o
                score=(1-distance/.65)*max(.05,1-error/max(10,.13*height))*((1-cosine)/2 if hinge else .45)
                if score<.14:
                    continue
                result.append(dict(frame=f,player_id=player['id'],hand=joint,
                    side=player.get('team'),evidence_score=round(float(score),3),
                    source=VERSION,kind='direction_change' if hinge else 'outgoing_flight',
                    measured_frames=[p[0] for p in (before+after if hinge else after)],
                    contact_px=[round(float(v),2) for v in contact],
                    other_hand_speed=wrist_speed(player,f,19-joint,by,fps,height),
                    wrist_separation=float(np.linalg.norm(np.asarray(kp[9])-np.asarray(kp[10]))/height)))
    return result


def hand_preferences(candidates,fps):
    """Infer a persistent racket hand from independent strong contact windows.

    Catching/feeding with the free hand cannot dominate through hundreds of
    adjacent samples of the same gesture. Ambiguous hand use stays unknown.
    """
    votes=defaultdict(lambda:defaultdict(list))
    for c in sorted(candidates,key=lambda c:-c['evidence_score']):
        group=votes[c['player_id']][c['hand']]
        if all(abs(c['frame']-other['frame'])>.5*fps for other in group):
            group.append(c)
    chosen={}
    for pid,hands in votes.items():
        sums={j:sum(c['evidence_score'] for c in hands[j]) for j in (9,10)}
        best=max(sums,key=sums.get);other=19-best
        if len(hands[best])>=5 and sums[best]>1.5*sums[other]:
            chosen[pid]=best
    return chosen


def select_contacts(candidates,preferences,fps):
    accepted=[]
    for c in sorted(candidates,key=lambda c:-c['evidence_score']):
        hand=preferences.get(c['player_id'])
        if hand is not None and c['hand']!=hand:
            # A two-handed stroke can still supply a candidate on the racket
            # hand. A nearby free hand alone does not establish paddle contact.
            continue
        duplicate=False
        for previous in accepted:
            gap=abs(c['frame']-previous['frame'])/fps
            if gap<.40 or c['player_id']==previous['player_id'] and gap<.65:
                duplicate=True;break
        if not duplicate:
            event=dict(c)
            event.pop('wrist_separation',None)
            event.pop('other_hand_speed',None)
            accepted.append(event)
    return sorted(accepted,key=lambda e:e['frame'])


def detect_strokes(entries,intervals,fps):
    """Estimate recognizable contacts, retaining missing/occluded coverage."""
    digest=hashlib.sha256()
    for e in entries:
        digest.update(json.dumps((e['f'],observed_centre(e),e.get('phase_hint'),
            [(p.get('id'),p.get('box'),p.get('kp'),p.get('kp_conf'),p.get('observation_source'),p.get('id_ambiguous'),p.get('team'))
             for p in e.get('players',[])]),separators=(',',':')).encode())
    key=(VERSION,float(fps),tuple((i['id'],i['start_frame'],i['end_frame']) for i in intervals),digest.hexdigest())
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    candidates={};all_candidates=[];previous_end=-1
    for interval in intervals:
        start=max(previous_end+1,interval['start_frame']-round(.3*fps))
        end=interval['end_frame'];previous_end=end
        source=[e for e in entries if start-round(.4*fps)<=e['f']<=end]
        local=candidate_contacts(source,start,end,fps)
        candidates[interval['id']]=local;all_candidates.extend(local)
    independent=[event for local in candidates.values() for event in select_contacts(local,{},fps)]
    preference=hand_preferences(independent,fps)
    result={rid:select_contacts(local,preference,fps) for rid,local in candidates.items()}
    with _lock:
        _cache[key]=result
        while len(_cache)>16:
            _cache.popitem(last=False)
    return result
