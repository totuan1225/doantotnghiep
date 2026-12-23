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

VERSION='trajectory_pose_v3'
_cache=OrderedDict()
_lock=Lock()


def relative_wrist(player, joint):
    kp = player.get('kp') or []
    conf = player.get('kp_conf') or []
    if (len(kp) < 17 or player.get('id_ambiguous')
            or player.get('observation_source') not in ('full_frame','far_roi','player_roi')
            or (conf and (len(conf) <= joint or min(conf[i] for i in (5,6,joint)) < .4))):
        return None
    points = np.asarray([kp[5], kp[6], kp[joint]], dtype=float)
    if points.shape != (3, 2) or not np.isfinite(points).all() or np.any(points <= 0):
        return None
    return points[2] - points[:2].mean(axis=0)


def wrist_speed(player,frame,joint,by,fps,height):
    wrist = relative_wrist(player, joint)
    if wrist is None:
        return 0.
    speeds=[]
    for delta in (-max(1,round(.1*fps)),max(1,round(.1*fps))):
        other=next((p for p in by.get(frame+delta,{}).get('players',[]) if p['id']==player['id']),None)
        previous = relative_wrist(other, joint) if other else None
        if previous is not None:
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


def short_turn(before, after, frame, fps):
    """Recover a local reversal when a longer fit includes another impact."""
    radius = max(4, round(.20 * fps))
    left = [p for p in before if frame - p[0] <= radius]
    right = [p for p in after if p[0] - frame <= radius]
    if min(len(left), len(right)) < 3:
        return None
    if max(frame-left[-1][0], right[0][0]-frame) > max(1, round(.08*fps)):
        return None
    fits = []
    for points in (left, right):
        t = np.array([(i-frame)/fps for i, _ in points])
        if t[-1] - t[0] < .06:
            return None
        xy = np.asarray([xy for _, xy in points])
        design = np.column_stack((t, np.ones(len(t))))
        velocity, origin = np.linalg.lstsq(design, xy, rcond=None)[0]
        residual = np.linalg.norm(xy - origin - t[:, None]*velocity, axis=1)
        fits.append((velocity, origin, float(residual.max())))
    (vin, pin, err_in), (vout, pout, err_out) = fits
    a, b = np.linalg.norm(vin), np.linalg.norm(vout)
    if min(a, b) < 40 or vin @ vout >= 0:
        return None
    # A reversal of vertical motion alone is also typical of a court bounce.
    if vin[0]*vout[0] >= 0 and vin[1] > 0 > vout[1]:
        return None
    return left, right, fits


def candidate_contacts(entries, start, end, fps):
    by={e['f']:e for e in entries}
    points=[(e['f'],xy) for e in entries if (xy := observed_centre(e)) is not None]
    if not points:
        return []
    frames=np.array([p[0] for p in points]);window=max(4,round(.4*fps))
    result=[]
    for f in range(start,end+1):
        entry=by.get(f)
        if entry is None or (entry.get('phase_hint') or {}).get('kind')=='ball_held':
            continue
        before=points[np.searchsorted(frames,f-window):np.searchsorted(frames,f)]
        after=points[np.searchsorted(frames,f+1):np.searchsorted(frames,f+window+1)]
        if not after:
            continue
        # Extra context beyond the rally is for short reversals only.
        standard_after = after if f+window <= end else [p for p in after if p[0] <= end]
        right=fit_motion(standard_after,f,fps)
        left=fit_motion(before,f,fps) if right else None
        # Long fits can straddle a second hit or bounce. Keep the local
        # alternative independent; the selector still emits one contact.
        windows = [(before, standard_after, left, right, False)] if right else []
        if len(before) >= 3 and len(after) >= 3 and (entry.get('evt') or {}).get('kind') != 'bounce':
            turn = short_turn(before, after, f, fps)
            if turn:
                near_left, near_right, fits = turn
                windows.append((near_left, near_right, *fits, True))
        for fit in windows:
            result.extend(contact_at_frame(entry, by, fps, *fit))
    return result


def contact_at_frame(entry, by, fps, before, after, left, right, local):
    f = entry['f']
    result = []
    outgoing,po,error_o=right;speed_o=float(np.linalg.norm(outgoing))
    if speed_o<40:
        return []
    pi=None;error_i=0.;cosine=0.
    speed_i = 0.
    if left is not None:
        incoming,pi,error_i=left;speed_i=float(np.linalg.norm(incoming))
        cosine=float(incoming@outgoing/max(speed_i*speed_o,1e-9))
        if cosine>.8 and .5<speed_i/speed_o<2:
            return []  # a ball passing the player on one continuous flight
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
        if local and (not hinge or max(error_i,error_o) > max(3,.04*height)
                      or np.linalg.norm(pi-po) > .20*height
                      or min(speed_i, speed_o) < 1.5*height):
            continue
        # Occlusion is common during the swing. Mark a long extrapolation
        # for review instead of discarding the stroke on timing alone.
        measured = observed_centre(entry)
        uncertain = (not hinge and after[0][0]-f > max(1, round(.20*fps))
                     and (measured is None or np.linalg.norm(po-measured) > .18*height))
        contact=(pi+po)/2 if hinge else po
        if local and measured is not None and np.linalg.norm(contact-measured) > .18*height:
            continue
        for joint in (9,10):
            if conf and (len(conf)<=joint or conf[joint]<.4):
                continue
            wrist=np.asarray(kp[joint],float)
            if not np.isfinite(wrist).all() or np.any(wrist<=0):
                continue
            distance=float(np.linalg.norm(contact-wrist)/height)
            if distance>(.30 if local else .45 if hinge else .32):
                continue
            speed=wrist_speed(player,f,joint,by,fps,height)
            if not (.6 if hinge and not local else 1.)<=speed<=15:
                continue
            if not hinge and (np.linalg.norm(np.array(after[-1][1])-wrist)<.6*height or speed_o<60):
                continue
            error=error_i+error_o if hinge else error_o
            score=(1-distance/.65)*max(.05,1-error/max(10,.13*height))*((1-cosine)/2 if hinge else .45)
            if score<.14:
                continue
            result.append(dict(frame=f,player_id=player['id'],hand=joint,
                side=player.get('team'),evidence_score=round(float(score),3),
                fit_window='short' if local else 'standard',
                review_reason='occluded_outgoing_flight' if uncertain else None,
                wrist_distance_heights=round(distance,3), wrist_speed_heights_s=round(speed,3),
                outgoing_gap_frames=after[0][0]-f,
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


def fast_exchange(first, second, fps):
    """Keep two rapid reversals only with a shared, measured flight."""
    a, b = sorted((first, second), key=lambda event: event['frame'])
    if (b['frame'] - a['frame'] < .22*fps or a['player_id'] == b['player_id']
            or {a.get('side'), b.get('side')} != {'near', 'far'}
            or any(e.get('kind') != 'direction_change' for e in (a,b))):
        return False
    shared = set(a['measured_frames']).intersection(b['measured_frames'])
    flight = [i for i in shared if a['frame'] < i < b['frame']]
    return len(flight) >= 3 and max(flight)-min(flight) >= .06*fps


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
            if ((gap < .40 and not fast_exchange(c, previous, fps))
                    or (c['player_id']==previous['player_id'] and gap<.65)):
                duplicate=True;break
        if not duplicate:
            event=dict(c)
            event.pop('wrist_separation',None)
            event.pop('other_hand_speed',None)
            accepted.append(event)
    return sorted(accepted,key=lambda e:e['frame'])


def recover_occluded_returns(events, by, preferences, fps):
    """Bridge a missing return between two strokes from the same court half.

    Require an observed approach ending near a rapidly moving wrist and a
    subsequent tracking gap. Alternation alone never generates a contact.
    """
    recovered = []
    for a, b in zip(events, events[1:]):
        side = a.get('side')
        if (side not in ('near', 'far') or side != b.get('side')
                or not .8 <= (b['frame']-a['frame'])/fps <= 2.4):
            continue
        opposite = 'far' if side == 'near' else 'near'
        margin = math.ceil(.4 * fps)
        possible = []
        for f in range(a['frame']+margin, b['frame']-margin+1):
            entry = by.get(f, {})
            point = observed_centre(entry)
            if (point is None or (entry.get('phase_hint') or {}).get('kind') == 'ball_held'
                    or any((by.get(i, {}).get('evt') or {}).get('kind') == 'bounce'
                           for i in range(f-round(.1*fps), f+round(.1*fps)+1))
                    or any(observed_centre(by.get(i, {})) is not None
                           for i in range(f+1, f+1+max(2, round(.15*fps))))):
                continue
            approach = [(i, xy) for i in range(f-round(.22*fps), f+1)
                        if (xy := observed_centre(by.get(i, {}))) is not None]
            if len(approach) < 4 or f-approach[0][0] < .1*fps:
                continue
            for player in entry.get('players', []):
                if player.get('team') != opposite or not player.get('box'):
                    continue
                h = player['box'][3] - player['box'][1]
                if h < 20:
                    continue
                for joint in (9, 10):
                    if (preferences.get(player['id'], joint) != joint
                            or relative_wrist(player, joint) is None):
                        continue
                    wrist = np.asarray(player['kp'][joint])
                    distances = np.linalg.norm(np.array([xy for _, xy in approach])-wrist, axis=1)/h
                    if (distances[-1] > .32 or distances[0]-distances[-1] < .3
                            or distances[-1] > distances.min()+.05):
                        continue
                    speed = wrist_speed(player, f, joint, by, fps, h)
                    if 2 <= speed <= 15:
                        possible.append(dict(frame=f, player_id=player['id'], hand=joint,
                            side=opposite, source=VERSION, kind='occluded_return',
                            review_reason='occluded_return', evidence_score=None,
                            measured_frames=[i for i, _ in approach], contact_px=list(point),
                            wrist_distance_heights=round(float(distances[-1]),3),
                            wrist_speed_heights_s=round(speed,3)))
        if len({(e['frame'], e['player_id']) for e in possible}) == 1:
            recovered.append(min(possible, key=lambda e: e['wrist_distance_heights']))
    return sorted(events + recovered, key=lambda e: e['frame'])


def detect_strokes(entries,intervals,fps):
    """Estimate recognizable contacts, retaining missing/occluded coverage."""
    digest=hashlib.sha256()
    for e in entries:
        digest.update(json.dumps((e['f'],observed_centre(e),e.get('phase_hint'),(e.get('evt') or {}).get('kind'),
            [(p.get('id'),p.get('box'),p.get('kp'),p.get('kp_conf'),p.get('observation_source'),p.get('id_ambiguous'),p.get('team'))
             for p in e.get('players',[])]),separators=(',',':')).encode())
    key=(VERSION,float(fps),tuple((i['id'],i['start_frame'],i['end_frame']) for i in intervals),digest.hexdigest())
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    candidates={};previous_end=-1
    for index, interval in enumerate(intervals):
        start=max(previous_end+1,interval['start_frame']-round(.3*fps))
        end=interval['end_frame'];previous_end=max(previous_end,end)
        context_end = end + round(.20*fps)
        if index+1 < len(intervals):
            context_end = max(end, min(context_end, intervals[index+1]['start_frame']-1))
        source=[e for e in entries if start-round(.4*fps)<=e['f']<=context_end]
        local=candidate_contacts(source,start,end,fps)
        candidates[interval['id']]=local
    independent=[event for local in candidates.values() for event in select_contacts(local,{},fps)]
    preference=hand_preferences(independent,fps)
    by = {e['f']:e for e in entries}
    result={rid:recover_occluded_returns(select_contacts(local,preference,fps),by,preference,fps)
            for rid,local in candidates.items()}
    with _lock:
        _cache[key]=result
        while len(_cache)>16:
            _cache.popitem(last=False)
    return result
