"""Immutable user references, validated short-term tracking, and abstention.

Used for owner confirmations and validated automatic references. Local tracker IDs
never create or renumber a person. Uncertain observations have no player ID.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import itertools
import math

import cv2
import numpy as np

from .identity import _Appearance, _appearance_desc


def _distance(a: _Appearance | None, b: _Appearance | None) -> float:
    if a is None or b is None:
        return 1.0
    return (.30 * cv2.compareHist(a.hs_hist, b.hs_hist, cv2.HISTCMP_BHATTACHARYYA)
            + .30 * cv2.compareHist(a.v_hist, b.v_hist, cv2.HISTCMP_BHATTACHARYYA)
            + .55 * float(np.linalg.norm(a.lab_mean - b.lab_mean)))


def _kit_features(frame, box, keypoints=None):
    """Independent full-shirt and footwear cues, without a court-side prior."""
    height, width = frame.shape[:2]
    x1, y1, x2, y2 = box
    bw, bh = x2-x1, y2-y1
    def patch(lo, hi):
        return frame[max(0,int(y1+lo*bh)):min(height,int(y1+hi*bh)),
                     max(0,int(x1+.08*bw)):min(width,int(x2-.08*bw))]
    shirt = patch(.17,.60)
    shirt_hist = None
    if shirt.shape[0]>=4 and shirt.shape[1]>=4:
        # The central torso misses a stripe/panel on the side of a white kit.
        shirt_hist = cv2.calcHist([cv2.cvtColor(shirt,cv2.COLOR_BGR2HSV)], [0,1],
                                 None,[8,4],[0,180,0,256]).reshape(-1,1)
        cv2.normalize(shirt_hist,shirt_hist,alpha=1.,norm_type=cv2.NORM_L1)
    shoes = patch(.86,1.)
    shoe_hist = None
    ankles = (not keypoints or len(keypoints)<17 or any(
        x1<=keypoints[i][0]<=x2 and y1+.70*bh<=keypoints[i][1]<=y2+4 for i in (15,16)))
    if (0<=y1<y2<=height and 0<=x1<x2<=width and bh>=40 and ankles
            and shoes.shape[0]>=4 and shoes.shape[1]>=4):
        hsv=cv2.cvtColor(shoes,cv2.COLOR_BGR2HSV)
        sat,value=hsv[:,:,1],hsv[:,:,2]
        # Court-coloured pixels contribute no light/grey evidence. Keep dark
        # pixels even under a colour cast; do not use the area below the box.
        counts=np.array([np.count_nonzero(value<95),
                         np.count_nonzero((sat<75)&(value>=95)&(value<=155)),
                         np.count_nonzero((sat<75)&(value>155))],dtype=np.float32)
        if counts.sum()>=max(8,.06*value.size):
            shoe_hist=(counts/counts.sum()).reshape(-1,1)
    return shirt_hist,shoe_hist


def _features(frame, box, keypoints=None):
    x1, y1, x2, y2 = box
    # A second independent region distinguishes same-shirt doubles partners.
    lower_box = (x1, y1 + .50 * (y2 - y1), x2, y1 + .92 * (y2 - y1))
    return (_appearance_desc(frame, box, keypoints), _appearance_desc(frame, lower_box, None),
            *_kit_features(frame,box,keypoints))


def _legacy_distance(a, b) -> float:
    body = .60 * _distance(a[0], b[0]) + .40 * _distance(a[1], b[1])
    # Joint HSV distribution in the shorts band distinguishes dark shorts
    # from beige ones even when both partners wear the same white jersey.
    lower_a = a[0].lower_hist if a[0] is not None else None
    lower_b = b[0].lower_hist if b[0] is not None else None
    if lower_a is not None and lower_b is not None:
        body = .65 * body + .35 * float(cv2.compareHist(lower_a, lower_b, cv2.HISTCMP_BHATTACHARYYA))
    return body


def _appearance_distance(a, b) -> float:
    body=_legacy_distance(a,b)
    # Old two-region descriptors remain readable. Missing/cropped footwear
    # contributes no evidence, rather than looking like a dark shoe.
    total,weight=.55*body,.55
    for index,w in ((2,.15),(3,.30)):
        if len(a)>index and len(b)>index and a[index] is not None and b[index] is not None:
            total+=w*float(cv2.compareHist(a[index],b[index],cv2.HISTCMP_BHATTACHARYYA))
            weight+=w
    return total/weight


def _iou(a, b) -> float:
    x = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    y = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    intersection = x * y
    return intersection / max(1, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - intersection)


@dataclass
class _Person:
    player_id: int
    group: int
    reference_box: tuple
    features: tuple
    xy: tuple | None = None
    last_frame: int = -1000000
    last_visual_frame: int = -1000000
    visual_streak: int = 0
    samples: list = field(default_factory=list)
    last_box: tuple | None = None


class ConfirmedIdentityTracker:
    MAX_APPEARANCE_DISTANCE = .60
    APPEARANCE_MARGIN = .08
    REACQUIRE_FRAMES = 3

    def __init__(self, reference_image, players: list[dict], reference_frame: int, fps: float = 30):
        h, w = reference_image.shape[:2]
        self.reference_frame = reference_frame
        self.fps = fps if fps > 0 else 30
        # Team grouping comes from the confirmation contract, not from screen
        # order: singles = one player per side (P1 near, P2 far); doubles =
        # P1/P2 share the near team, P3/P4 the far team (see X.23 and the
        # confirm endpoint's player_id ordering).
        singles = len(players) == 2
        self.people = []
        for player in players:
            box = tuple(v * (w if i % 2 == 0 else h) for i, v in enumerate(player["box"]))
            features = _features(reference_image, box)
            if features[0] is None or features[1] is None:
                raise ValueError("Vùng xác nhận người chơi không đủ rõ để tạo hồ sơ.")
            group = (player["player_id"] - 1) if singles else (player["player_id"] - 1) // 2
            self.people.append(_Person(player["player_id"], group, box, features))
        self._links: dict[int, int] = {}
        self._candidates: dict[int, tuple[int, int, tuple, int]] = {}
        self._near_group = 0
        self._orientation_probe = (0, -1000000)
        self._orientation_witness_frame = -1000000
        self._prepared_orientation_frame = -1
        self._prepared_orientation_ready = True

    def new_window(self):
        self._links.clear()
        self._candidates.clear()
        self._orientation_probe = (0, -1000000)
        self._orientation_witness_frame = -1000000
        self._prepared_orientation_frame = -1
        for person in self.people:
            person.xy = None
            person.last_frame = -1000000
            person.last_visual_frame = -1000000
            person.visual_streak = 0
            person.last_box = None

    def consume_reconciled(self):
        return []

    def assign_numbers_at_serve(self, obs):
        # Confirmation is the only authority for official numbers.
        return

    @staticmethod
    def _person_distance(descriptor, person):
        return min(_appearance_distance(descriptor, features)
                   for features in [person.features, *person.samples])

    def _scores(self,descriptor,people):
        original=sorted((_appearance_distance(descriptor,p.features),p.player_id,p) for p in people)
        # A clear owner reference must not become ambiguous merely because
        # additional view samples resemble another kit in a different pose.
        if original[0][0]<=self.MAX_APPEARANCE_DISTANCE and (len(original)==1 or original[1][0]-original[0][0]>=self.APPEARANCE_MARGIN):
            return original
        return sorted((self._person_distance(descriptor,p),p.player_id,p) for p in people)

    @staticmethod
    def _position_consistent(person, observation, dt):
        if person.xy is not None and math.dist(observation.court_xy,person.xy)<=.35+5*dt:
            return True
        # A noisy ankle can jump in homography space while the same observed
        # body barely moves. Require box overlap as independent evidence.
        return person.last_box is not None and _iou(observation.box,person.last_box)>.35

    def is_candidate(self, observation, frame_idx):
        """Once a whole team is visible, a distant newcomer cannot join it."""
        if observation.team not in ('near','far') or observation.court_xy is None:
            return False
        side=self.resolve_team(observation,frame_idx)
        group = self._near_group if side=='near' else 1-self._near_group
        people = [p for p in self.people if p.group==group]
        recent = [p for p in people if p.xy is not None and 0<(frame_idx-p.last_frame)/self.fps<=.5]
        return len(recent)<len(people) or any(
            self._position_consistent(p,observation,(frame_idx-p.last_frame)/self.fps) for p in recent)

    def resolve_team(self, observation, frame_idx):
        """A noisy foot at the net cannot move a continuous body to the other team."""
        from .court import NET_Y
        if observation.court_xy is None or abs(observation.court_xy[1]-NET_Y)>.5:
            return observation.team
        nearby=sorted(((_iou(observation.box,p.last_box),p.player_id,p) for p in self.people
                       if p.last_box is not None and 0<(frame_idx-p.last_frame)/self.fps<=.25),reverse=True)
        if nearby and nearby[0][0]>.35 and (len(nearby)==1 or nearby[0][0]-nearby[1][0]>.15):
            return 'near' if nearby[0][2].group==self._near_group else 'far'
        return observation.team

    def _joint_proposals(self, valid, descriptors, frame_idx):
        """Compare complete one-to-one alternatives, including extra detections.

        A teammate's clear observation can resolve a local colour tie, but
        near-tied complete assignments still abstain. No slot is forced full.
        """
        result=[]
        for side in ('near','far'):
            group=self._near_group if side=='near' else 1-self._near_group
            people=[p for p in self.people if p.group==group]
            choices=[]
            for person in people:
                edges=[None]
                for i,o in enumerate(valid):
                    if o.team!=side or not self.is_candidate(o,frame_idx):
                        continue
                    if any(q is not o and _iou(o.box,q.box)>.08 for q in valid):
                        continue
                    scores={p.player_id:score for score,_,p in self._scores(descriptors[i],people)}
                    score=scores[person.player_id]
                    dt=(frame_idx-person.last_frame)/self.fps
                    if person.xy is not None and 0<dt<=.5 and not self._position_consistent(person,o,dt):
                        continue
                    if score>self.MAX_APPEARANCE_DISTANCE:
                        continue
                    # Only bounded measured continuity can break a mild tie.
                    linked=self._links.get(getattr(o,'track_id',0))==person.player_id
                    credit=.06 if linked and person.xy is not None and 0<dt<=.25 else 0.
                    edges.append((i,score,score-credit))
                choices.append(edges)
            options=[]
            for assignment in itertools.product(*choices):
                indices=[edge[0] for edge in assignment if edge is not None]
                if len(indices)!=len(set(indices)):
                    continue
                options.append((len(indices),sum(edge[2] for edge in assignment if edge is not None),assignment))
            options.sort(key=lambda item:(-item[0],item[1]))
            count,cost,best=options[0]
            for position,(person,edge) in enumerate(zip(people,best)):
                if edge is None:
                    continue
                alternatives=[v for n,v,a in options if n==count and a[position]!=edge]
                if alternatives and min(alternatives)-cost<self.APPEARANCE_MARGIN:
                    continue
                if not alternatives:
                    def decisive(candidate,owner):
                        scores={p.player_id:score for score,_,p in self._scores(descriptors[candidate[0]],people)}
                        return min((score-scores[owner.player_id] for pid,score in scores.items()
                                    if pid!=owner.player_id),default=1.)>=self.APPEARANCE_MARGIN
                    witness=count==len(people) and any(
                        other is not person and other_edge is not None and decisive(other_edge,other)
                        for other,other_edge in zip(people,best))
                    if not decisive(edge,person) and not witness:
                        continue
                result.append((edge[1],edge[0],person))
        return result

    def _check_orientation(self, valid, descriptors, frame_idx):
        """A different-shirt view cannot move one person to the opposing team.

        Only a sustained, complete two-team observation can confirm an end
        switch. During that transition all attribution pauses, not the video.
        """
        size = len(self.people) // 2
        sides = {side:[descriptors[i] for i,o in enumerate(valid) if o.team == side]
                 for side in ('near','far')}
        if any(len(ds) != size for ds in sides.values()):
            self._orientation_probe = (0, frame_idx)
            return True

        def cost(near_group):
            total = 0.
            for side, group in (('near',near_group),('far',1-near_group)):
                people = [p for p in self.people if p.group == group]
                total += min(sum(_legacy_distance(d, p.features) for d,p in zip(sides[side], perm))
                             for perm in itertools.permutations(people))
            return total / len(self.people)

        opposite_cost = cost(1-self._near_group)
        margin = cost(self._near_group) - opposite_cost
        # A mean colour cost alone can reverse teams when three players wear
        # similar kits. Both paths need unique immutable-reference witnesses;
        # a conflicting witness vetoes the whole orientation change.
        votes = set()
        for observation, descriptor in zip(valid, descriptors):
            scores = sorted((_legacy_distance(descriptor, p.features), p.player_id, p)
                            for p in self.people)
            score, _, person = scores[0]
            if (score <= min(.50, self.MAX_APPEARANCE_DISTANCE)
                    and scores[1][0] - score >= self.APPEARANCE_MARGIN):
                votes.add(person.group if observation.team == 'near' else 1-person.group)
        if self._near_group in votes:
            self._orientation_witness_frame = frame_idx
        if (margin <= .02 or opposite_cost > self.MAX_APPEARANCE_DISTANCE
                or votes != {1-self._near_group}):
            self._orientation_probe = (0, frame_idx)
            return True
        # Require the previous end's direct reference evidence to expire.
        # Three similar kits may briefly agree on the wrong orientation while
        # a distinctive athlete is between clear views. This is source time,
        # not player labels or detector track continuity, and resets on gaps.
        if 0 <= (frame_idx-self._orientation_witness_frame)/self.fps <= .5:
            self._orientation_probe = (0, frame_idx)
            self._links.clear()
            self._candidates.clear()
            return False
        # A distinctive kit can establish a real switch even if similar kits
        # dilute the complete-roster mean below the original strong margin.
        required = (self.REACQUIRE_FRAMES if margin > .12 else
                    max(self.REACQUIRE_FRAMES, math.ceil(.25 * self.fps)))
        count, last = self._orientation_probe
        count = count + 1 if 0 < frame_idx - last <= 2 else 1
        self._orientation_probe = (count, frame_idx)
        self._links.clear()
        self._candidates.clear()
        if count < required:
            return False
        self._near_group = 1-self._near_group
        self._orientation_probe = (0, frame_idx)
        self._orientation_witness_frame = frame_idx
        for p in self.people:
            p.xy, p.last_frame = None, -1000000
            p.last_visual_frame, p.visual_streak = -1000000, 0
            p.last_box = None
        return True

    def observe_orientation(self, frame, observations, frame_idx):
        """Observe a complete geometric roster before identity-based admission.

        A provisional within-team match must not hide an athlete needed to
        recognise a real end switch. This grants no individual membership.
        Partial primary detections leave the final ROI-enriched check to assign.
        """
        if self._prepared_orientation_frame == frame_idx:
            return self._prepared_orientation_ready
        valid=[o for o in observations if o.court_xy is not None and o.team in ('near','far')]
        size=len(self.people)//2
        if any(sum(o.team==side for o in valid)!=size for side in ('near','far')):
            return None
        self._prepared_orientation_ready=self._check_orientation(
            valid,[_features(frame,o.box,o.keypoints) for o in valid],frame_idx)
        self._prepared_orientation_frame=frame_idx
        return self._prepared_orientation_ready

    def assign(self, frame, obs, frame_idx: int):
        proposed = []
        reference_matches = set()
        joint_matches = set()
        for o in obs:o.team=self.resolve_team(o,frame_idx)
        valid = [o for o in obs if o.court_xy is not None]
        descriptors = [_features(frame, o.box, o.keypoints) for o in valid]
        for o in obs:
            o.slot = o.number = o.team_group = None
            o.identity_ambiguous = True
            o.identity_source = None
            o.participant = False
        orientation_ready=(self._prepared_orientation_ready if self._prepared_orientation_frame==frame_idx
                           else self._check_orientation(valid, descriptors, frame_idx))
        if not orientation_ready:
            # These observations already passed geometric/membership admission.
            # Pause attribution, not retention of measured bodies: a later
            # replay needs their pose to recognise this same end switch.
            for o in valid:o.participant=True
            return
        for index, o in enumerate(valid):
            group = self._near_group if o.team == 'near' else 1-self._near_group
            if o.team not in ('near','far'):
                continue
            people = [p for p in self.people if p.group == group]
            scores = self._scores(descriptors[index],people)
            score, _, person = scores[0]
            decisive = len(scores) == 1 or scores[1][0] - score >= self.APPEARANCE_MARGIN
            reference_overlap = sorted(((_iou(o.box, p.reference_box), p.player_id, p) for p in self.people), reverse=True)
            if (frame_idx == self.reference_frame and reference_overlap[0][0] >= .40
                    and reference_overlap[0][0] - reference_overlap[1][0] > .15):
                # Exact frame selected by a person is a ground-truth anchor.
                person = reference_overlap[0][2]
                proposed.append((0.0, index, person))
                reference_matches.add((index, person.player_id))
                continue
            overlapping = any(other is not o and _iou(o.box, other.box) > .08 for other in valid)
            if overlapping:
                # Break continuity at an occlusion: blindly carrying ByteTrack's
                # IDs through it is exactly how a swapped track gets cemented.
                self._links.pop(getattr(o, "track_id", 0), None)
                continue
            if not self.is_candidate(o,frame_idx):
                continue
            dt=(frame_idx-person.last_frame)/self.fps
            plausible=person.xy is None or not 0<dt<=.5 or self._position_consistent(person,o,dt)
            if score <= self.MAX_APPEARANCE_DISTANCE and decisive and plausible:
                proposed.append((score, index, person))
                continue
            linked = next((p for p in self.people if p.player_id == self._links.get(getattr(o, "track_id", 0))), None)
            if linked is None or linked.xy is None:
                continue
            dt = (frame_idx - linked.last_frame) / self.fps
            own_score = self._person_distance(descriptors[index], linked)
            # Short, unoccluded continuity may bridge a same-kit appearance tie,
            # but cannot override a clearly better match to another person.
            visual_age = (frame_idx-linked.last_visual_frame)/self.fps
            appearance_limit = self.MAX_APPEARANCE_DISTANCE + (.12 if 0 < visual_age <= .15 else 0)
            if (0 < dt <= .25 and self._position_consistent(linked,o,dt)
                    and own_score <= appearance_limit and own_score <= score + .035):
                proposed.append((own_score, index, linked))
        if not reference_matches:
            joint = self._joint_proposals(valid,descriptors,frame_idx)
            joint_matches={(i,p.player_id) for _,i,p in joint}
            indices={i for _,i,_ in joint}
            slots={p.player_id for _,_,p in joint}
            proposed=[v for v in proposed if v[1] not in indices and v[2].player_id not in slots]+joint
        # One slot per frame. Competing near-tied detections remain unlabelled.
        claimed = set()
        next_candidates = {}
        for score, index, person in sorted(proposed, key=lambda p: p[0]):
            if person.player_id in claimed:
                continue
            rivals = [p for p in proposed if p[2].player_id == person.player_id and p[1] != index]
            if rivals and min(p[0] for p in rivals) - score < .035:
                continue
            o = valid[index]
            tid = getattr(o, "track_id", 0)
            # A one-frame colour reading is not a new identity anchor. Require
            # a short, spatially plausible tracklet; bypass only on the exact
            # owner-confirmed reference frame or a validated existing link.
            previous = self._candidates.get(person.player_id)
            count = 1
            if previous:
                old_tid, old_frame, xy, old_count = previous
                dt = (frame_idx - old_frame) / self.fps
                if (tid == old_tid and 0 < dt <= .25
                        and math.dist(o.court_xy, xy) <= .35 + 5 * dt):
                    count = old_count + 1
            next_candidates[person.player_id] = (tid, frame_idx, o.court_xy, count)
            linked = tid > 0 and self._links.get(tid) == person.player_id
            dt = (frame_idx - person.last_frame) / self.fps
            strong_motion=False
            if person.last_box is not None and score<=.50 and 0<dt<=.75:
                a,b=o.box,person.last_box
                travel=math.hypot((a[0]+a[2]-b[0]-b[2])/2,a[3]-b[3])/max(1,b[3]-b[1])
                strong_motion=travel<=.15+2*dt
            measured_link=((index,person.player_id) in joint_matches and person.last_box is not None
                           and (_iou(o.box,person.last_box)>.35 or strong_motion) and score<=self.MAX_APPEARANCE_DISTANCE)
            continuous = ((linked or measured_link) and person.xy is not None and 0 < dt <= (.75 if strong_motion else .25)
                          and self._position_consistent(person,o,dt))
            if (index, person.player_id) not in reference_matches and not continuous and count < self.REACQUIRE_FRAMES:
                continue
            distances = sorted(self._person_distance(descriptors[index],p) for p in self.people if p.group==person.group)
            visual = (score <= self.MAX_APPEARANCE_DISTANCE
                      and (len(distances)==1 or distances[1]-distances[0]>=self.APPEARANCE_MARGIN))
            joint_visual=(index,person.player_id) in joint_matches and score<=self.MAX_APPEARANCE_DISTANCE
            o.identity_source = ('reference' if (index,person.player_id) in reference_matches else
                                 'appearance' if visual else 'team_appearance' if joint_visual else 'continuity')
            if visual or joint_visual or (index,person.player_id) in reference_matches:
                person.visual_streak = person.visual_streak+1 if 0 < frame_idx-person.last_visual_frame <= 2 else 1
                person.last_visual_frame = frame_idx
                reference_score = _appearance_distance(descriptors[index],person.features)
                rival_reference = min((_appearance_distance(descriptors[index],p.features)
                                       for p in self.people if p.group==person.group and p.player_id!=person.player_id),default=2.)
                # New view samples require sustained clear association. The
                # owner reference is never overwritten, including after gaps.
                if (person.visual_streak>=12 and len(person.samples)<4 and continuous
                        and reference_score<=.60 and reference_score+.12<=rival_reference
                        and (len(distances)==1 or distances[1]-distances[0]>=.15)
                        and score>=.08 and (getattr(o,'detection_confidence',None) or 0)>=.5):
                    person.samples.append(descriptors[index])
            o.slot = o.number = person.player_id
            o.team_group = person.group
            o.identity_ambiguous = False
            o.participant = True
            person.xy, person.last_frame = o.court_xy, frame_idx
            person.last_box = o.box
            if getattr(o, "track_id", 0) > 0:
                self._links[o.track_id] = person.player_id
            claimed.add(person.player_id)
        self._candidates = next_candidates
        # An uncertain frame must not leave a trusted track anchor behind.
        for o in valid:
            if o.slot is None:
                self._links.pop(getattr(o, "track_id", 0), None)
                # Neutral pose is reserved for plausible on-court participants
                # or a nearby observed athlete, not every baseline pedestrian.
                from .court import COURT_W, COURT_L
                x,y=o.court_xy
                near_known=any(p.xy is not None and 0<=(frame_idx-p.last_frame)/self.fps<=.5
                               and self._position_consistent(p,o,max(0,(frame_idx-p.last_frame)/self.fps))
                               for p in self.people)
                o.participant=self.is_candidate(o,frame_idx) and (near_known or 0<=x<=COURT_W and 0<=y<=COURT_L)


def for_video(video: dict):
    from ..player_identities import get_confirmation, reference_image, require_confirmation
    require_confirmation(video["id"])
    confirmation = get_confirmation(video["id"])
    if not confirmation or confirmation['status'] != 'confirmed':
        from ..auto_player_profiles import get
        confirmation = get(video['id'])
        if not confirmation or confirmation['status'] != 'ready':
            return None
    image = reference_image(video, confirmation["reference_frame"])
    return ConfirmedIdentityTracker(image, confirmation["players"], confirmation["reference_frame"], float(video.get("fps") or 30))
