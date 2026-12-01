"""Immutable user references, validated short-term tracking, and abstention.

Used only for clips explicitly confirmed by their owner. Local tracker IDs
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


def _features(frame, box, keypoints=None):
    x1, y1, x2, y2 = box
    # A second independent region distinguishes same-shirt doubles partners.
    lower_box = (x1, y1 + .50 * (y2 - y1), x2, y1 + .92 * (y2 - y1))
    return (_appearance_desc(frame, box, keypoints), _appearance_desc(frame, lower_box, None))


def _appearance_distance(a, b) -> float:
    body = .60 * _distance(a[0], b[0]) + .40 * _distance(a[1], b[1])
    # Joint HSV distribution in the shorts band distinguishes dark shorts
    # from beige ones even when both partners wear the same white jersey.
    lower_a = a[0].lower_hist if a[0] is not None else None
    lower_b = b[0].lower_hist if b[0] is not None else None
    if lower_a is not None and lower_b is not None:
        return .65 * body + .35 * float(cv2.compareHist(lower_a, lower_b, cv2.HISTCMP_BHATTACHARYYA))
    return body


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

    def new_window(self):
        self._links.clear()
        self._candidates.clear()
        self._orientation_probe = (0, -1000000)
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
                total += min(sum(_appearance_distance(d, p.features) for d,p in zip(sides[side], perm))
                             for perm in itertools.permutations(people))
            return total / len(self.people)

        margin = cost(self._near_group) - cost(1-self._near_group)
        if margin <= .12:
            self._orientation_probe = (0, frame_idx)
            return True
        count, last = self._orientation_probe
        count = count + 1 if 0 < frame_idx - last <= 2 else 1
        self._orientation_probe = (count, frame_idx)
        self._links.clear()
        self._candidates.clear()
        if count < self.REACQUIRE_FRAMES:
            return False
        self._near_group = 1-self._near_group
        self._orientation_probe = (0, frame_idx)
        for p in self.people:
            p.xy, p.last_frame = None, -1000000
            p.last_visual_frame, p.visual_streak = -1000000, 0
            p.last_box = None
        return True

    def assign(self, frame, obs, frame_idx: int):
        proposed = []
        reference_matches = set()
        valid = [o for o in obs if o.court_xy is not None]
        descriptors = [_features(frame, o.box, o.keypoints) for o in valid]
        for o in obs:
            o.slot = o.number = o.team_group = None
            o.identity_ambiguous = True
            o.identity_source = None
        if not self._check_orientation(valid, descriptors, frame_idx):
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
            if score <= self.MAX_APPEARANCE_DISTANCE and decisive:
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
            continuous = (linked and person.xy is not None and 0 < dt <= .25
                          and self._position_consistent(person,o,dt))
            if (index, person.player_id) not in reference_matches and not continuous and count < self.REACQUIRE_FRAMES:
                continue
            distances = sorted(self._person_distance(descriptors[index],p) for p in self.people if p.group==person.group)
            visual = (score <= self.MAX_APPEARANCE_DISTANCE
                      and (len(distances)==1 or distances[1]-distances[0]>=self.APPEARANCE_MARGIN))
            o.identity_source = 'reference' if (index,person.player_id) in reference_matches else ('appearance' if visual else 'continuity')
            if visual or (index,person.player_id) in reference_matches:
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


def for_video(video: dict):
    from ..player_identities import get_confirmation, reference_image, require_confirmation
    require_confirmation(video["id"])
    confirmation = get_confirmation(video["id"])
    if not confirmation:
        return None
    image = reference_image(video, confirmation["reference_frame"])
    return ConfirmedIdentityTracker(image, confirmation["players"], confirmation["reference_frame"], float(video.get("fps") or 30))
