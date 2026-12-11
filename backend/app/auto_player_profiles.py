"""Machine-selected references, separate from owner-confirmed identities."""
from __future__ import annotations

import itertools
import logging
import math

import numpy as np

from . import db

log = logging.getLogger('auto_player_profiles')
VERSION = 'auto-anchor-v1'


def begin(video_id, match_type=None, *, con):
    con.execute("INSERT OR IGNORE INTO player_identity_profiles"
                "(video_id,status,match_type,algorithm_version,updated_at) VALUES(?,'collecting',?,?,?)",
                (video_id, match_type, VERSION, db.now()))


def get(video_id):
    with db.connect() as con:
        row = con.execute('SELECT * FROM player_identity_profiles WHERE video_id=?', (video_id,)).fetchone()
    if row is None:
        return None
    return {'source':'automatic', 'status':row['status'], 'reference_frame':row['reference_frame'],
            'match_type':row['match_type'], 'players':db.loads(row['players_json'], []),
            'quality':db.loads(row['quality_json'], {}), 'version':row['algorithm_version']}


def ordered_observations(obs, match_type):
    """Name people by initial court position ONCE, only on a clear full roster."""
    from .cv.pose_observations import overlap
    per_team = 1 if match_type == 'singles' else 2
    if len(obs) != per_team*2:
        return None
    for o in obs:
        if (o.team not in ('near','far') or o.court_xy is None
                or not all(math.isfinite(v) for v in (*o.box,*o.court_xy))
                or (o.detection_confidence or 0) < .55):
            return None
        if any(q is not o and overlap(o.box,q.box) > .08 for q in obs):
            return None
    sides = [[o for o in obs if o.team == side] for side in ('near','far')]
    if any(len(side) != per_team for side in sides):
        return None
    return [o for side in sides for o in sorted(side,key=lambda o:o.box[0])]


def stable_sequence(samples, match_type):
    """Three independent observations must support the same distinct people."""
    from .cv.confirmed_identity import _features, _appearance_distance
    if len(samples) != 3:
        return None
    first = ordered_observations(samples[0][1],match_type)
    if first is None:
        return None
    ref = [_features(samples[0][0],o.box,o.keypoints) for o in first]
    previous = first
    for image, observations in samples[1:]:
        current = ordered_observations(observations,match_type)
        if current is None:
            return None
        # Position cannot silently exchange identities through a crossing.
        for group in ('near','far'):
            indices = [i for i,o in enumerate(first) if o.team == group]
            candidates = [o for o in current if o.team == group]
            options = []
            for perm in itertools.permutations(candidates):
                scores = [_appearance_distance(ref[i],_features(image,o.box,o.keypoints)) for i,o in zip(indices,perm)]
                if all(score < .45 and math.dist(previous[i].court_xy,o.court_xy)<.5
                       for i,o,score in zip(indices,perm,scores)):
                    options.append((sum(scores),perm))
            options.sort(key=lambda v:v[0])
            if not options or (len(options)>1 and options[1][0]-options[0][0]<.08):
                return None
            for i,o in zip(indices,options[0][1]):
                current[i] = o
        previous = current
    return first


def ensure(video, H, windows, params, handle=None):
    """Best-effort initialization inside the existing Pass 2 job, never a gate."""
    from .player_identities import get_confirmation
    existing = get(video['id'])
    manual = get_confirmation(video['id'])
    if existing is None or existing['status']=='ready' or (manual and manual['status']=='confirmed'):
        return existing
    if H is None:
        with db.connect() as con:
            con.execute("UPDATE player_identity_profiles SET status='uncertain',updated_at=? WHERE video_id=? AND status!='ready'",
                        (db.now(),video['id']))
        return get(video['id'])
    from .cv import overlays
    from .cv.players import PoseTracker
    from .cv.video_io import iter_frames
    from .api.player_identities import ConfirmationIn, validate_confirmation
    count = int(video.get('frame_count') or 0)
    match_type = video.get('match_type')
    target = 'singles' if match_type=='singles' else 'doubles'
    spans = [(w[0],w[1]) for w in windows]
    entries = overlays.read_range(video['id'],'pass1',0,max(0,count-1))
    expected = 2 if target=='singles' else 4
    candidates = [e['f'] for e in entries if len(e.get('players',[]))==expected
                  and any(a<=e['f'] and e['f']+2<=b for a,b in spans)]
    if not candidates:
        candidates = [int(a) for a,b in spans if a+2<=b]
    # Search across rallies, rather than restricting identity to frame zero.
    indices = np.linspace(0,max(0,len(candidates)-1),min(16,len(candidates)),dtype=int)
    selected = sorted({int(candidates[i]) for i in indices})
    try:
        tracker = None
        for f in selected:
            if handle:
                handle.raise_if_cancelled()
                handle.update(message='Đang tự nhận diện vận động viên…')
            if tracker is None:
                tracker = PoseTracker(H,track_sequence=False,recover_missing=True,
                                      imgsz=int(params.get('pose_imgsz',1920)),
                                      conf=float(params.get('pose_conf',.25)),
                                      max_per_team=1 if target=='singles' else 2)
            samples = [(image,tracker.update(image)) for _,image in iter_frames(video['path'],start_frame=f,end_frame=f+3)]
            roster = stable_sequence(samples,target)
            if roster is None:
                continue
            h,w = samples[0][0].shape[:2]
            players = [{'player_id':i+1,'box':[float(v)/(w if j%2==0 else h) for j,v in enumerate(o.box)]}
                       for i,o in enumerate(roster)]
            try:
                players = validate_confirmation(ConfirmationIn(reference_frame=f,match_type=target,players=players))
            except Exception:
                continue
            with db.connect() as con:
                # Reprocess/resume never replaces a ready profile or a manual anchor.
                if con.execute("SELECT 1 FROM player_identity_confirmations WHERE video_id=? AND status='confirmed'",(video['id'],)).fetchone():
                    return get(video['id'])
                con.execute("UPDATE player_identity_profiles SET status='ready',reference_frame=?,match_type=?,"
                            "players_json=?,quality_json=?,updated_at=? WHERE video_id=? AND status!='ready'",
                            (f,target,db.dumps(players),db.dumps({'validated_frames':3,'min_confidence':min(o.detection_confidence for o in roster)}),db.now(),video['id']))
                if match_type in (None,'','auto'):
                    con.execute('UPDATE videos SET match_type=? WHERE id=?',(target,video['id']))
            return get(video['id'])
    except Exception as exc:
        from .jobs import JobCancelled
        if isinstance(exc,JobCancelled):
            raise
        log.warning('Automatic references unavailable for %s: %s',video['id'],type(exc).__name__)
    with db.connect() as con:
        con.execute("UPDATE player_identity_profiles SET status='uncertain',updated_at=? WHERE video_id=? AND status!='ready'",
                    (db.now(),video['id']))
    return get(video['id'])
