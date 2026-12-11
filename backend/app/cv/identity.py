"""Match-stable player identity via appearance + court-position re-ID.

ByteTrack (players.PoseTracker) hands out per-frame `track_id`s that are
appearance-blind: they break whenever two players cross/occlude or a box is
dropped for a few frames. Because official numbers were pinned to `track_id`,
that is why the displayed player numbers kept switching mid-match.

This module keeps two persistent TEAM groups (group 0 = initial near team
with slots 1..MAX_PER_TEAM; group 1 = initial far team with slots
MAX_PER_TEAM+1..2*MAX_PER_TEAM), so Player 1 & Player 2 keep their identities
even when the two teams switch ends of the court mid-match (`near` <-> `far`).

Within each side on each frame, detections are matched to the active team's
persistent identity slots combining:
  * court-space distance (dominant frame-to-frame continuity inside a rally),
  * an HSV Hue x Saturation histogram distance,
  * a Value (luminance) histogram distance + CIE L*a*b* mean color distance so
    achromatic outfits (white vs black jerseys) stay cleanly separated,
  * a dominant-colour (peak hue/sat bin) distance for solid coloured kits, and
  * a hysteresis sticky bonus for continuously tracked slots.

At the start of each Pass 2 window (`new_window()`), orientation between
court sides and the two persistent team groups (`_near_group`: 0 or 1) is
evaluated using team-level appearance matching across early frames so a court
end-switch is detected immediately without changing player IDs/numbers.
"""
from __future__ import annotations

import itertools
import logging
import math
from dataclasses import dataclass

import cv2
import numpy as np

log = logging.getLogger("cv.identity")

# Torso HSV histograms: Hue x Saturation (16x16) plus 16-bin Value luminance.
_HIST_CHANNELS = [0, 1]
_HIST_SIZE = [16, 16]
_HIST_RANGES = [0, 180, 0, 256]
_V_SIZE = [16]
_V_RANGES = [0, 256]

_HUE_BIN_W = (_HIST_RANGES[1] - _HIST_RANGES[0]) / _HIST_SIZE[0]   # 180/16
_SAT_BIN_W = (_HIST_RANGES[3] - _HIST_RANGES[2]) / _HIST_SIZE[1]   # 256/16
_MIN_DOMINANT_MASS = 0.05


@dataclass
class _Appearance:
    hs_hist: np.ndarray
    v_hist: np.ndarray
    lab_mean: np.ndarray
    dom: tuple[float, float, float] | None
    lower_hist: np.ndarray | None = None


def _torso_crop(frame: np.ndarray, box, keypoints) -> np.ndarray | None:
    """Tight torso BGR crop from shoulder+hip keypoints (COCO 5,6,11,12),
    falling back to the central chest band of the detection box."""
    h, w = frame.shape[:2]
    x1 = y1 = x2 = y2 = None
    kp = keypoints
    if kp and len(kp) >= 13:
        pts = [kp[i] for i in (5, 6, 11, 12) if kp[i][0] > 0 and kp[i][1] > 0]
        if len(pts) >= 3:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            x1, x2 = min(xs), max(xs)
            y1, y2 = min(ys), max(ys)
    # A crouched athlete can have a horizontal shoulder/hip band. Such a
    # sliver is not a useful shirt descriptor; use the measured body box.
    if x1 is None or x2-x1<4 or y2-y1<max(4,.12*(box[3]-box[1])):
        bx1, by1, bx2, by2 = box
        bw, bh = bx2 - bx1, by2 - by1
        x1, x2 = bx1 + 0.25 * bw, bx2 - 0.25 * bw
        y1, y2 = by1 + 0.20 * bh, by1 + 0.55 * bh
    xi1, yi1 = max(0, int(x1)), max(0, int(y1))
    xi2, yi2 = min(w, int(x2)), min(h, int(y2))
    if xi2 - xi1 < 4 or yi2 - yi1 < 4:
        return None
    return frame[yi1:yi2, xi1:xi2]


def _torso_hist(frame: np.ndarray, box, keypoints) -> np.ndarray | None:
    """Normalized Hue-Sat histogram of a player's torso patch, or None."""
    crop = _torso_crop(frame, box, keypoints)
    if crop is None:
        return None
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], _HIST_CHANNELS, None, _HIST_SIZE, _HIST_RANGES)
    cv2.normalize(hist, hist, alpha=1.0, norm_type=cv2.NORM_L1)
    return hist


def _dominant_color(hist: np.ndarray | None) -> tuple[float, float, float] | None:
    """(hue, sat, confidence) of the torso crop's single most common colour."""
    if hist is None:
        return None
    idx = int(np.argmax(hist))
    hi, si = idx // _HIST_SIZE[1], idx % _HIST_SIZE[1]
    hue = (hi + 0.5) * _HUE_BIN_W
    sat = (si + 0.5) * _SAT_BIN_W
    conf = float(hist[hi, si])
    return (hue, sat, conf)


def _appearance_desc(frame: np.ndarray, box, keypoints) -> _Appearance | None:
    """Extract HS histogram, V luminance histogram, normalized Lab mean, and dominant colour."""
    crop = _torso_crop(frame, box, keypoints)
    if crop is None:
        return None
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    hs_hist = cv2.calcHist([hsv], _HIST_CHANNELS, None, _HIST_SIZE, _HIST_RANGES)
    cv2.normalize(hs_hist, hs_hist, alpha=1.0, norm_type=cv2.NORM_L1)
    v_hist = cv2.calcHist([hsv], [2], None, _V_SIZE, _V_RANGES)
    cv2.normalize(v_hist, v_hist, alpha=1.0, norm_type=cv2.NORM_L1)
    lab_mean = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).mean(axis=(0, 1)).astype(np.float32) / 255.0
    # Independent hip/knee band: team-mates often wear the same shirt. Do not
    # use the background below their feet as an appearance feature.
    bx1, by1, bx2, by2 = box
    bw, bh = bx2 - bx1, by2 - by1
    h, w = frame.shape[:2]
    lower = frame[max(0, int(by1 + .55 * bh)):min(h, int(by1 + .82 * bh)),
                  max(0, int(bx1 + .22 * bw)):min(w, int(bx2 - .22 * bw))]
    lower_hist = None
    if lower.shape[0] >= 4 and lower.shape[1] >= 4:
        lower_hist = cv2.calcHist([cv2.cvtColor(lower, cv2.COLOR_BGR2HSV)], [0, 1, 2],
                                 None, [8, 4, 4], [0, 180, 0, 256, 0, 256]).reshape(-1, 1)
        cv2.normalize(lower_hist, lower_hist, alpha=1.0, norm_type=cv2.NORM_L1)
    return _Appearance(
        hs_hist=hs_hist,
        v_hist=v_hist,
        lab_mean=lab_mean,
        dom=_dominant_color(hs_hist),
        lower_hist=lower_hist,
    )


def _hue_dist(a: float, b: float) -> float:
    """Circular distance between two OpenCV hues (period 180), normalized to [0, 1]."""
    d = abs(a - b)
    return min(d, 180.0 - d) / 90.0


def _circular_ema(old: float, new: float, alpha: float, period: float = 180.0) -> float:
    """Circular EMA along shortest signed arc across 0/180 boundary."""
    d = ((new - old + period / 2.0) % period) - period / 2.0
    return (old + alpha * d) % period


@dataclass
class _Identity:
    id: int
    team: str
    hist: np.ndarray | None = None
    v_hist: np.ndarray | None = None
    lab_mean: np.ndarray | None = None
    dom_hue: float | None = None
    dom_sat: float | None = None
    dom_conf: float | None = None
    court_xy: tuple[float, float] | None = None
    prior_xy: tuple[float, float] | None = None
    last_frame: int = -1
    number: int | None = None
    group: int | None = None
    app_samples: int = 0
    reference: _Appearance | None = None

    def __post_init__(self) -> None:
        if self.group is None:
            self.group = 0 if self.team == "near" else 1


class PlayerIdentityTracker:
    """Persistent match-long team & player identity slots.

    Call `assign()` every tracked frame, `new_window()` at each Pass 2 window
    boundary, and `assign_numbers_at_serve()` at serve frames. Once anchored,
    `id` and `number` remain pinned to the physical athlete even when teams
    switch ends of the court (`near` <-> `far`).
    """

    POS_SCALE = 2.0
    APP_W = 1.5
    COLOR_W = 0.5
    MATCH_MAX = 2.2
    HIST_ALPHA = 0.12
    AMBIGUITY_MARGIN = 0.3
    STICKY_BONUS = 0.6
    STICKY_WINDOW = 10    # frames

    # Window orientation detection: keep the previous end orientation unless the
    # opposite team-to-side pairing beats it by >= SWITCH_MARGIN on average over
    # multi-team probe frames (never freezes or flip-flops on identical kits).
    ORI_PROBE_FRAMES = 5
    ORI_IMMEDIATE_MARGIN = 0.30
    ORI_SWITCH_MARGIN = 0.22
    # Also handle court-end switches that happen *inside* a single continuous
    # merged Pass 2 window (e.g. players cross sides between back-to-back rallies)
    # without poisoning appearance profiles while walking across.
    MID_SWITCH_FRAMES = 15
    MID_SWITCH_MARGIN = 0.25
    EMA_PAUSE_MARGIN = 0.08
    EMA_LOCK_SAMPLES = 15
    MAX_EMA_APP_DIST = 0.75

    def __init__(self, max_per_team: int = 2) -> None:
        self.MAX_PER_TEAM = max_per_team
        self._identities: list[_Identity] = []
        self._next_id = 1
        self._near_group = 0  # 0 => team starting near stays group 0; 1 => teams switched sides
        self._anchored_groups: set[int] = set()
        self._win_probe_cnt = 0
        self._win_margin_sum = 0.0
        self._win_locked = True
        self._win_flipped = False
        self._mid_flip_streak = 0
        self._mid_flip_sum = 0.0
        self._win_buffer: list[tuple[int, list, list, list[_Appearance | None], list, list[_Appearance | None]]] = []
        # ByteTrack IDs are stable only within one Pass 2 sequence. They are a
        # strong short-term anchor through crossings, but must be discarded at
        # each window boundary.
        self._track_slots: dict[int, int] = {}
        self._pending_tracks: dict[int, tuple[int, int, int]] = {}

    @property
    def _serve_anchored(self) -> bool:
        return len(self._anchored_groups) >= 2

    @property
    def near_group(self) -> int:
        return self._near_group

    @property
    def window_locked(self) -> bool:
        return self._win_locked

    @property
    def window_flipped(self) -> bool:
        return self._win_flipped

    def _side_group(self, team: str) -> int:
        return self._near_group if team == "near" else (1 - self._near_group)

    def _group_ids(self, group: int) -> list[_Identity]:
        return [idn for idn in self._identities if idn.group == group]

    def _team_ids(self, team: str) -> list[_Identity]:
        return self._group_ids(self._side_group(team))

    def _alloc_slot_id(self, group: int) -> int:
        used = {idn.id for idn in self._identities}
        base = 1 if group == 0 else (self.MAX_PER_TEAM + 1)
        for cand in range(base, base + self.MAX_PER_TEAM):
            if cand not in used:
                return cand
        while self._next_id in used:
            self._next_id += 1
        val = self._next_id
        self._next_id += 1
        return val

    def _has_both_team_profiles(self) -> bool:
        g0 = [i for i in self._group_ids(0) if i.hist is not None]
        g1 = [i for i in self._group_ids(1) if i.hist is not None]
        return bool(g0 and g1)

    def new_window(self) -> None:
        """Start a fresh Pass 2 window: keep match-long identities & numbers,
        clear court positions, and re-verify court-end orientation (`near` vs `far`)
        once both teams have established appearance profiles."""
        for idn in self._identities:
            # Keep only the previous window's final court point as a weak
            # reacquisition hint. It must never outweigh a clear appearance
            # match, and is replaced at the next boundary.
            idn.prior_xy = idn.court_xy
            idn.court_xy = None
            idn.last_frame = -1
        self._win_probe_cnt = 0
        self._win_margin_sum = 0.0
        self._win_flipped = False
        self._mid_flip_streak = 0
        self._mid_flip_sum = 0.0
        self._win_buffer.clear()
        self._track_slots.clear()
        self._pending_tracks.clear()
        self._win_locked = not self._has_both_team_profiles()

    def _app_dist(self, desc: _Appearance | None, dom: tuple[float, float, float] | None,
                  idn: _Identity) -> float:
        """Team/player appearance dissimilarity combining HS, V, Lab, and dominant hue/sat."""
        if desc is None or idn.hist is None:
            return 1.0
        d_hs = float(cv2.compareHist(idn.hist, desc.hs_hist, cv2.HISTCMP_BHATTACHARYYA))
        if idn.v_hist is not None and idn.lab_mean is not None:
            d_v = float(cv2.compareHist(idn.v_hist, desc.v_hist, cv2.HISTCMP_BHATTACHARYYA))
            d_lab = float(np.linalg.norm(idn.lab_mean - desc.lab_mean))
            base = 0.45 * d_hs + 0.35 * d_v + 0.70 * d_lab
        else:
            base = d_hs
        if (dom is not None and idn.dom_hue is not None
                and dom[2] >= _MIN_DOMINANT_MASS and idn.dom_conf >= _MIN_DOMINANT_MASS):
            hue_d = _hue_dist(dom[0], idn.dom_hue)
            sat_d = abs(dom[1] - idn.dom_sat) / 256.0
            base += 0.35 * (0.7 * hue_d + 0.3 * sat_d)
        return base

    def _reference_dist(self, desc: _Appearance | None, idn: _Identity) -> float:
        """Compare to the original person, never an EMA contaminated by a swap."""
        ref = idn.reference
        if desc is None or ref is None:
            return self._app_dist(desc, desc.dom if desc else None, idn)
        hs = float(cv2.compareHist(ref.hs_hist, desc.hs_hist, cv2.HISTCMP_BHATTACHARYYA))
        val = float(cv2.compareHist(ref.v_hist, desc.v_hist, cv2.HISTCMP_BHATTACHARYYA))
        lab = float(np.linalg.norm(ref.lab_mean - desc.lab_mean))
        torso = .30 * hs + .30 * val + .55 * lab
        if ref.lower_hist is not None and desc.lower_hist is not None:
            lower = float(cv2.compareHist(ref.lower_hist, desc.lower_hist, cv2.HISTCMP_BHATTACHARYYA))
            return .70 * torso + .30 * lower
        return torso

    def _team_appearance_cost(self, group: int, descs: list[_Appearance | None]) -> float:
        idents = [i for i in self._group_ids(group) if i.hist is not None]
        valid = [d for d in descs if d is not None]
        if not idents or not valid:
            return 1.0
        if len(idents) == 1:
            return sum(self._app_dist(d, d.dom, idents[0]) for d in valid) / len(valid)
        n_d, n_i = len(valid), len(idents)
        if n_d <= n_i:
            best = min(
                sum(self._app_dist(valid[d], valid[d].dom, idents[p[d]]) for d in range(n_d)) / n_d
                for p in itertools.permutations(range(n_i), n_d)
            )
        else:
            best = min(
                sum(self._app_dist(valid[p[i]], valid[p[i]].dom, idents[i]) for i in range(n_i)) / n_i
                for p in itertools.permutations(range(n_d), n_i)
            )
        return best

    def _probe_orientation(self, near_descs: list[_Appearance | None],
                           far_descs: list[_Appearance | None]) -> float | None:
        has_near = any(d is not None for d in near_descs)
        has_far = any(d is not None for d in far_descs)
        if not (has_near and has_far and self._has_both_team_profiles()):
            return None
        cur_near = self._near_group
        cur_far = 1 - cur_near
        cost_same = (
            self._team_appearance_cost(cur_near, near_descs)
            + self._team_appearance_cost(cur_far, far_descs)
        )
        cost_flip = (
            self._team_appearance_cost(cur_far, near_descs)
            + self._team_appearance_cost(cur_near, far_descs)
        )
        margin = cost_same - cost_flip

        if not self._win_locked:
            self._win_margin_sum += margin
            self._win_probe_cnt += 1
            avg_margin = self._win_margin_sum / self._win_probe_cnt

            if avg_margin >= self.ORI_IMMEDIATE_MARGIN:
                self._near_group = cur_far
                self._win_flipped = True
                self._win_locked = True
                self._mid_flip_streak = 0
                self._mid_flip_sum = 0.0
                log.info("identity: court end switch detected (margin=+%.3f, near_group=%d)",
                         avg_margin, self._near_group)
            elif self._win_probe_cnt >= self.ORI_PROBE_FRAMES:
                if avg_margin >= self.ORI_SWITCH_MARGIN:
                    self._near_group = cur_far
                    self._win_flipped = True
                    log.info("identity: court end switch confirmed over %d frames (margin=+%.3f, near_group=%d)",
                             self._win_probe_cnt, avg_margin, self._near_group)
                self._win_locked = True
                self._mid_flip_streak = 0
                self._mid_flip_sum = 0.0
            return margin

        # Continuous guard inside locked/merged windows: if players swap ends mid-window,
        # require sustained multi-frame evidence before flipping `_near_group`.
        if margin >= self.MID_SWITCH_MARGIN:
            self._mid_flip_streak += 1
            self._mid_flip_sum += margin
            if self._mid_flip_streak >= self.MID_SWITCH_FRAMES:
                avg_mid = self._mid_flip_sum / self._mid_flip_streak
                self._near_group = cur_far
                self._mid_flip_streak = 0
                self._mid_flip_sum = 0.0
                for idn in self._identities:
                    idn.court_xy = None
                    idn.last_frame = -1
                log.info("identity: mid-window court end switch confirmed over %d frames (margin=+%.3f, near_group=%d)",
                         self.MID_SWITCH_FRAMES, avg_mid, self._near_group)
        else:
            self._mid_flip_streak = 0
            self._mid_flip_sum = 0.0
        return margin

    def assign(self, frame: np.ndarray, obs: list, frame_idx: int) -> None:
        """Set `o.slot`, `o.number`, and `o.team_group` on each on-court obs."""
        for o in obs:
            o.slot = o.number = None
            o.team_group = None
            o.identity_ambiguous = True
        near_dets = sorted((o for o in obs if o.team == "near" and o.court_xy is not None),
                           key=lambda o: o.court_xy[0])
        far_dets = sorted((o for o in obs if o.team == "far" and o.court_xy is not None),
                          key=lambda o: o.court_xy[0])
        near_descs = [_appearance_desc(frame, o.box, o.keypoints) for o in near_dets]
        far_descs = [_appearance_desc(frame, o.box, o.keypoints) for o in far_dets]

        reconcile_needed = False
        was_locked = self._win_locked
        margin = self._probe_orientation(near_descs, far_descs)
        if not was_locked:
            if len(self._win_buffer) < 24:
                self._win_buffer.append((frame_idx, list(obs), near_dets, near_descs, far_dets, far_descs))
            if self._win_locked and self._win_flipped and len(self._win_buffer) > 1:
                reconcile_needed = True

        if reconcile_needed:
            self._reconcile_buffer_locked()
            self._win_buffer.clear()
            return

        # Freeze appearance EMA whenever the opposite court orientation already
        # fits better (`margin > EMA_PAUSE_MARGIN`) so crossover frames do not
        # overwrite established team profiles before the switch confirms.
        freeze_ema = margin is not None and margin > self.EMA_PAUSE_MARGIN
        # Resolve detections whose ByteTrack ID was already linked to a
        # persistent slot in this sequence before matching by side/appearance.
        # A player's current court side can change; that must not change their
        # identity. Synthetic negative IDs are deliberately not cached.
        by_slot = {idn.id: idn for idn in self._identities}
        claimed: set[int] = set()
        for o in obs:
            tid = getattr(o, "track_id", 0)
            slot = self._track_slots.get(tid) if tid > 0 else None
            idn = by_slot.get(slot)
            if idn is None or slot in claimed or o.court_xy is None:
                continue
            desc = _appearance_desc(frame, o.box, o.keypoints)
            own = self._reference_dist(desc, idn)
            rivals = [self._reference_dist(desc, other) for other in self._group_ids(idn.group)
                      if other.id != slot]
            age = frame_idx - idn.last_frame
            distance = math.dist(o.court_xy, idn.court_xy) if idn.court_xy is not None else float('inf')
            if (age < 0 or age > 8 or distance > .6 + .2 * age
                    or own > .65 or (rivals and min(rivals) + .08 < own)):
                self._track_slots.pop(tid, None)
                continue
            self._update(idn, o, desc.hs_hist if desc else None, desc.dom if desc else None,
                         frame_idx, desc=desc, update_appearance=not freeze_ema, team=o.team)
            o.slot, o.number, o.team_group = idn.id, idn.number, idn.group
            o.identity_ambiguous = False
            claimed.add(slot)

        near_dets = [o for o in near_dets if o.slot is None]
        near_descs = [_appearance_desc(frame, o.box, o.keypoints) for o in near_dets]
        far_dets = [o for o in far_dets if o.slot is None]
        far_descs = [_appearance_desc(frame, o.box, o.keypoints) for o in far_dets]
        if near_dets:
            self._assign_team_descs(near_dets, near_descs, "near", frame_idx,
                                    freeze_ema=freeze_ema, exclude_slots=claimed)
        if far_dets:
            self._assign_team_descs(far_dets, far_descs, "far", frame_idx,
                                    freeze_ema=freeze_ema, exclude_slots=claimed)
        for o in obs:
            if (getattr(o, "track_id", 0) > 0 and o.slot is not None and not o.identity_ambiguous
                    and o.court_xy is not None):
                self._track_slots[o.track_id] = o.slot
        if self._win_locked and self._win_buffer:
            self._win_buffer.clear()

    def _reconcile_buffer_locked(self) -> None:
        """Re-assign every buffered early-window frame under the newly locked
        court orientation so frames 0..k stay consistent before flush."""
        self._track_slots.clear()
        for idn in self._identities:
            idn.court_xy = None
            idn.last_frame = -1
        out: list[tuple[int, list]] = []
        for f_idx, all_obs, n_dets, n_descs, f_dets, f_descs in self._win_buffer:
            for o in all_obs:
                if o.court_xy is not None:
                    o.slot = None
                    o.number = None
                    if hasattr(o, "team_group"):
                        o.team_group = None
            if n_dets:
                self._assign_team_descs(n_dets, n_descs, "near", f_idx)
            if f_dets:
                self._assign_team_descs(f_dets, f_descs, "far", f_idx)
            for o in all_obs:
                if (getattr(o, "track_id", 0) > 0 and o.slot is not None and not o.identity_ambiguous
                        and o.court_xy is not None):
                    self._track_slots[o.track_id] = o.slot
            out.append((f_idx, all_obs))
        self._reconciled = out

    def consume_reconciled(self) -> list[tuple[int, list]]:
        """Pop early-window `(frame_idx, obs)` pairs re-assigned after a late flip."""
        items = getattr(self, "_reconciled", [])
        self._reconciled = []
        return items

    def reassign_for_locked_orientation(self, frame: np.ndarray, obs: list, frame_idx: int) -> None:
        """Re-run matching on a single frame using locked orientation."""
        for o in obs:
            if o.court_xy is not None:
                o.slot = None
                o.number = None
                if hasattr(o, "team_group"):
                    o.team_group = None
        for team in ("near", "far"):
            dets = sorted((o for o in obs if o.team == team and o.court_xy is not None),
                          key=lambda o: o.court_xy[0])
            if dets:
                descs = [_appearance_desc(frame, o.box, o.keypoints) for o in dets]
                self._assign_team_descs(dets, descs, team, frame_idx)

    def _assign_team(self, frame, dets, team, frame_idx) -> None:
        descs = [_appearance_desc(frame, o.box, o.keypoints) for o in dets]
        self._assign_team_descs(dets, descs, team, frame_idx)

    def _assign_team_descs(self, dets, descs: list[_Appearance | None],
                           team: str, frame_idx: int, freeze_ema: bool = False,
                           exclude_slots: set[int] | None = None) -> None:
        for o in dets:
            o.identity_ambiguous = True
        group = self._side_group(team)
        # A track-ID-resolved identity is already occupied in this frame.
        # Never let a second detection reuse that slot via appearance matching.
        blocked = exclude_slots or set()
        idents = [idn for idn in self._group_ids(group) if idn.id not in blocked]
        hists = [d.hs_hist if d is not None else None for d in descs]
        doms = [d.dom if d is not None else None for d in descs]
        matched: set[int] = set()
        pairs, ambiguous = self._match(dets, hists, doms, idents, frame_idx, descs=descs)
        allow_app_ema = (not freeze_ema and not ambiguous) and (self._win_locked or not self._has_both_team_profiles())

        other_idents = [o_id for o_id in self._group_ids(1 - group) if o_id.hist is not None]
        for di, ii in pairs:
            if (ambiguous or self._cost(dets[di], hists[di], doms[di], idents[ii], frame_idx, desc=descs[di]) > self.MATCH_MAX
                    or (idents[ii].reference is not None and self._reference_dist(descs[di], idents[ii]) > .65)):
                continue
            idn = idents[ii]
            own = self._reference_dist(descs[di], idn)
            rivals = [self._reference_dist(descs[di], other) for other in self._group_ids(group)
                      if other.id != idn.id and other.reference is not None]
            if idn.reference is not None and rivals and min(rivals) + .08 < own:
                continue
            tid = getattr(dets[di], "track_id", 0)
            if tid > 0 and idn.reference is not None:
                previous = self._pending_tracks.get(tid)
                count = (previous[2] + 1 if previous and previous[0] == idn.id
                         and 0 < frame_idx - previous[1] <= 2 else 1)
                self._pending_tracks[tid] = (idn.id, frame_idx, count)
                if count < 3:
                    continue
            do_ema = allow_app_ema
            if (do_ema and idents[ii].app_samples >= self.EMA_LOCK_SAMPLES
                    and descs[di] is not None and idents[ii].hist is not None):
                d_own = self._app_dist(descs[di], doms[di], idents[ii])
                d_other = min(
                    (self._app_dist(descs[di], doms[di], o_id) for o_id in other_idents),
                    default=9.9,
                )
                if d_own > self.MAX_EMA_APP_DIST or (other_idents and d_other + 0.10 < d_own):
                    do_ema = False
            self._update(idents[ii], dets[di], hists[di], doms[di], frame_idx,
                         desc=descs[di], update_appearance=do_ema, team=team)
            dets[di].slot = idents[ii].id
            dets[di].number = idents[ii].number
            if hasattr(dets[di], "team_group"):
                dets[di].team_group = idents[ii].group
            dets[di].identity_ambiguous = ambiguous
            matched.add(di)

        for di, o in enumerate(dets):
            if di in matched:
                continue
            if len(self._group_ids(group)) < self.MAX_PER_TEAM:
                sid = self._alloc_slot_id(group)
                idn = _Identity(id=sid, team=team, group=group, number=sid)
                self._identities.append(idn)
                self._update(idn, o, hists[di], doms[di], frame_idx,
                             desc=descs[di], update_appearance=True, team=team)
                o.slot = idn.id
                o.number = idn.number
                if hasattr(o, "team_group"):
                    o.team_group = idn.group
                o.identity_ambiguous = False

    def _cost(self, o, hist, dom, idn: _Identity, frame_idx: int,
              desc: _Appearance | None = None) -> float:
        pos = 0.0
        if idn.court_xy is not None and (idn.reference is None or idn.last_frame < 0 or 0 <= frame_idx - idn.last_frame <= 8):
            pos = math.hypot(o.court_xy[0] - idn.court_xy[0],
                             o.court_xy[1] - idn.court_xy[1]) / self.POS_SCALE
        elif idn.prior_xy is not None and idn.reference is None:
            # Rally windows are separated by dead time; use endpoint proximity
            # only as a capped tie-breaker during reacquisition.
            distance = math.hypot(o.court_xy[0] - idn.prior_xy[0],
                                  o.court_xy[1] - idn.prior_xy[1])
            pos = min(0.60, distance / 8.0)
        app = 1.0
        if hist is not None and idn.hist is not None:
            if desc is not None and idn.v_hist is not None and idn.lab_mean is not None:
                d_hs = float(cv2.compareHist(idn.hist, hist, cv2.HISTCMP_BHATTACHARYYA))
                d_v = float(cv2.compareHist(idn.v_hist, desc.v_hist, cv2.HISTCMP_BHATTACHARYYA))
                d_lab = float(np.linalg.norm(idn.lab_mean - desc.lab_mean))
                app = 0.60 * d_hs + 0.25 * d_v + 0.35 * d_lab
            else:
                app = float(cv2.compareHist(idn.hist, hist, cv2.HISTCMP_BHATTACHARYYA))
        if idn.reference is not None:
            app = self._reference_dist(desc, idn)
        cost = pos + self.APP_W * app
        if (idn.reference is None and dom is not None and idn.dom_hue is not None
                and dom[2] >= _MIN_DOMINANT_MASS and idn.dom_conf >= _MIN_DOMINANT_MASS):
            hue_d = _hue_dist(dom[0], idn.dom_hue)
            sat_d = abs(dom[1] - idn.dom_sat) / 256.0
            cost += self.COLOR_W * (0.7 * hue_d + 0.3 * sat_d)
        if idn.last_frame >= 0:
            age = frame_idx - idn.last_frame
            if age < self.STICKY_WINDOW:
                cost -= self.STICKY_BONUS * (1.0 - age / self.STICKY_WINDOW)
        return cost

    def _match(self, dets, hists, doms, idents, frame_idx: int,
               descs: list[_Appearance | None] | None = None) -> tuple[list[tuple[int, int]], bool]:
        """Minimum-cost injective matching of dets <-> idents."""
        n_d, n_i = len(dets), len(idents)
        if not n_d or not n_i:
            return [], False
        cost = [[
            self._cost(dets[d], hists[d], doms[d], idents[i], frame_idx,
                       desc=descs[d] if descs else None)
            for i in range(n_i)
        ] for d in range(n_d)]
        best: list[tuple[int, int]] | None = None
        best_c: float | None = None
        second_c: float | None = None
        if n_d <= n_i:
            perms = itertools.permutations(range(n_i), n_d)
        else:
            perms = itertools.permutations(range(n_d), n_i)
        for perm in perms:
            if n_d <= n_i:
                c = sum(cost[d][perm[d]] for d in range(n_d))
                pairs = [(d, perm[d]) for d in range(n_d)]
            else:
                c = sum(cost[perm[i]][i] for i in range(n_i))
                pairs = [(perm[i], i) for i in range(n_i)]
            if best_c is None or c < best_c:
                second_c = best_c
                best_c, best = c, pairs
            elif second_c is None or c < second_c:
                second_c = c
        ambiguous = second_c is not None and (second_c - best_c) < self.AMBIGUITY_MARGIN
        return best or [], ambiguous

    def _update(self, idn: _Identity, o, hist, dom, frame_idx: int,
                desc: _Appearance | None = None, update_appearance: bool = True,
                team: str | None = None) -> None:
        idn.court_xy = o.court_xy
        idn.last_frame = frame_idx
        if team is not None:
            idn.team = team
        # The original appearance is immutable across windows and re-acquisition.
        # EMA is only a short bootstrap, never an authority that can replace it.
        if not update_appearance or idn.app_samples >= self.EMA_LOCK_SAMPLES:
            return
        if desc is not None and idn.reference is None:
            idn.reference = desc
        if hist is not None:
            idn.hist = hist.copy() if idn.hist is None else (
                (1.0 - self.HIST_ALPHA) * idn.hist + self.HIST_ALPHA * hist)
            idn.app_samples += 1
        if desc is not None:
            idn.v_hist = desc.v_hist.copy() if idn.v_hist is None else (
                (1.0 - self.HIST_ALPHA) * idn.v_hist + self.HIST_ALPHA * desc.v_hist)
            idn.lab_mean = desc.lab_mean.copy() if idn.lab_mean is None else (
                (1.0 - self.HIST_ALPHA) * idn.lab_mean + self.HIST_ALPHA * desc.lab_mean)
        if dom is not None:
            hue, sat, conf = dom
            if idn.dom_hue is None:
                idn.dom_hue, idn.dom_sat, idn.dom_conf = hue, sat, conf
            else:
                idn.dom_hue = _circular_ema(idn.dom_hue, hue, self.HIST_ALPHA)
                idn.dom_sat = (1.0 - self.HIST_ALPHA) * idn.dom_sat + self.HIST_ALPHA * sat
                idn.dom_conf = (1.0 - self.HIST_ALPHA) * idn.dom_conf + self.HIST_ALPHA * conf

    def assign_numbers_at_serve(self, obs: list) -> None:
        """Keep the numbers allocated at first identification, including before
        the first detected serve. A serve formation cannot rename a person."""
        by_id = {idn.id: idn for idn in self._identities}
        for o in obs:
            idn = by_id.get(o.slot)
            if idn is not None:
                o.number = idn.number
        for group in (0, 1):
            if len(self._group_ids(group)) == self.MAX_PER_TEAM:
                self._anchored_groups.add(group)
