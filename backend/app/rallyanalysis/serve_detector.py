"""Find doubles serves in measured Pass 2 frames, including outside playback."""
from collections import Counter
from math import dist, isfinite

from ..cv.court import COURT_L, COURT_W, NET_Y
from .metric_evidence import observed_centre


def _formation(entry, roster):
    players = {}
    for p in entry.get('players') or []:
        xy = p.get('cxy')
        if (p.get('id') not in roster or p.get('id_ambiguous')
                or p.get('observation_source') not in ('full_frame', 'far_roi', 'player_roi')
                or not xy or len(xy) != 2 or not all(isinstance(x, (float, int)) and isfinite(x) for x in xy)):
            continue
        players[p['id']] = p
    if len(players) != 4:
        return
    back = [p for p in players.values() if abs(p['cxy'][1] - NET_Y) >= COURT_L/2 - 0.85]
    if len(back) != 3:
        return
    team = Counter(roster[p['id']] for p in back).most_common(1)[0][0]
    servers = [p for p in back if roster[p['id']] == team]
    receiver = next(p for p in back if roster[p['id']] != team)
    rx, ry = receiver['cxy']
    near = ry < NET_Y
    if abs(rx - COURT_W/2) < .35:
        return
    for pid, player in players.items():
        expected_near = near if roster[pid] == team else not near
        if (player['cxy'][1] > NET_Y) != expected_near:
            return
    right = (rx < COURT_W/2) == near
    return (team, 'near' if near else 'far', 'right' if right else 'left'), servers, rx


def detect_serves(entries, teams, fps):
    roster = {int(pid[1:]): team for team in ('team_a', 'team_b')
              for pid in teams[team]['players'] if isinstance(pid, str) and pid[1:].isdigit()}
    if len(roster) != 4 or Counter(roster.values()) != {'team_a': 2, 'team_b': 2}:
        return {}, []
    formations, contacts = {}, []
    ball = {e['f']: observed_centre(e) for e in entries}
    by_frame = {e['f']: e for e in entries}
    for entry in entries:
        result = _formation(entry, roster)
        if not result:
            continue
        key, servers, rx = result
        frame = entry['f']
        formations[frame] = key
        centre = ball[frame]
        raw = entry.get('ball')
        candidate = centre is None
        if (candidate and raw and len(raw) >= 4 and not entry.get('interp')
                and all(isinstance(raw[i], (int, float)) and isfinite(raw[i]) for i in (0, 1, 3))
                and raw[3] >= .75):
            centre = raw[:2]
        if centre is None:
            continue
        for p in servers:
            box, kp, confidence = p.get('box'), p.get('kp'), p.get('kp_conf')
            if not box or len(box) != 4 or not kp or len(kp) < 11:
                continue
            height = box[3] - box[1]
            x = p['cxy'][0]
            if height <= 0 or (x - COURT_W/2)*(rx - COURT_W/2) > .15:
                continue
            hands = [kp[i][:2] for i in (9, 10) if kp[i] and len(kp[i]) >= 2
                     and (not confidence or (len(confidence) > i and confidence[i] >= .25))]
            if not hands:
                continue
            separation = min(dist(centre, hand) for hand in hands)/height
            if separation > .6:
                continue
            # Observe actual departure towards the diagonal court. A player
            # holding the ball at the baseline is not enough.
            direction = 1 if rx > x else -1
            ahead = [ball.get(f) for f in range(frame+1, frame+1+round(fps*.8))]
            away = [point for point in ahead if point and
                    (point[0]-centre[0])*direction > .28*height and
                    (key[1] == 'far' or point[1] < centre[1]-.25*height)]
            if len(away) < 3 or dist(away[0], away[-1]) < .22*height:
                continue
            sign = 1 if key[1] == 'far' else -1
            if sum((point[1]-centre[1])*sign > .7*height for point in away) < 2:
                continue
            incoming = [ball.get(f) for f in range(frame-round(.95*fps), frame)]
            if sum((point[1]-centre[1])*sign > .55*height
                   for point in incoming if point) >= 3:
                continue
            later = by_frame.get(frame+max(1, round(.16*fps)), {})
            pose = next((q.get('kp') for q in later.get('players', [])
                         if q.get('id') == p['id'] and not q.get('id_ambiguous')), None)
            if candidate and (separation > .4 or not pose or len(pose) < 11 or not any(
                    pose[i] and kp[i] and dist(kp[i][:2], pose[i][:2]) > .16*height
                    for i in (9, 10))):
                continue
            contacts.append(dict(frame=frame, team=key[0], side=key[1], court=key[2],
                                 player_id=p['id'], wrist_distance=round(separation, 3),
                                 contact_source='motion_candidate' if candidate else 'observed',
                                 source='observed_departure'))
    groups = []
    for contact in contacts:
        if not groups or contact['frame'] - groups[-1][-1]['frame'] > fps*.7:
            groups.append([])
        groups[-1].append(contact)
    serves = []
    for group in groups:
        best = min(group, key=lambda c: c['wrist_distance'])
        if len({c['player_id'] for c in group}) != 1:
            continue
        support = formation_at(formations, best['frame'], fps)
        if support and all(support[k] == best[k] for k in ('team', 'side', 'court')):
            serves.append(best)
    return formations, serves


def formation_at(formations, frame, fps):
    keys = [formations[f] for f in range(frame-round(.32*fps), frame+round(.32*fps)+1)
            if f in formations]
    if len(keys) < max(3, round(.24*fps)):
        return
    key, votes = Counter(keys).most_common(1)[0]
    if votes >= .8*len(keys):
        return dict(frame=frame, team=key[0], side=key[1], court=key[2],
                    player_id=None, source='formation_only')
