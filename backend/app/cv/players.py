"""Player detection / tracking / team + number assignment.

YOLO11-pose observations plus per-sequence ByteTrack association. Raw boxes
remain visible before track confirmation; a calibrated far-court crop can
recover small players. Official numbers belong to the match-long identity
tracker and never change at a later serve.
"""
from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from . import court
from .identity import PlayerIdentityTracker
from .pose_observations import ObservationAssociator, PlayerContinuation, decode, far_roi, same_detection, placement
from ..config import DATA_DIR, POSE_MODEL, HW_PRECISION, HW_OPENVINO_ENABLED
from .device import ultralytics_device

log = logging.getLogger("cv.players")

# Resolved once: passing the bare name "bytetrack.yaml" makes ultralytics
# re-glob its whole package tree to find it on EVERY .track() call (measured:
# ~29% of total Pass 2 time going into ultralytics.utils.checks.check_file's
# recursive glob, called once per frame). An absolute path hits check_file's
# Path.exists() fast path instead.
def _bytetrack_yaml() -> str:
    import ultralytics
    return str(Path(ultralytics.__file__).parent / "cfg" / "trackers" / "bytetrack.yaml")


_BYTETRACK_YAML = _bytetrack_yaml()


def _build_model(name: str):
    """Construct a FRESH YOLO-pose model. Each PoseTracker gets its own instance
    (not a shared singleton): ByteTrack state lives on the model's predictor, so
    two trackers sharing one model object would corrupt each other's track state
    — the failure mode that once wedged tracking mid-clip and made detection stop
    returning players. Per-instance models make that class of bug impossible even
    when passes/windows/jobs overlap. Ultralytics caches the weights file on
    disk, so re-loads are cheap after the first (auto-)download."""
    from ultralytics import YOLO

    return YOLO(name)


# (imgsz, precision) -> exported OpenVINO model dir (or None if OV/GPU/the
# hardware profile disables it). The export is size- and precision-specific
# (static input shape) and cached to disk, so it runs at most once per
# (imgsz, precision) ever, and the in-process dict avoids re-checking each window.
_OV_CACHE: dict[tuple[int, str], str | None] = {}


def _openvino_pose_dir(imgsz: int) -> str | None:
    """Export yolo11n-pose to OpenVINO at `imgsz` (once, cached under
    data/models/pose) and return the model dir — this is what lets pose run on the
    Intel Arc GPU, which ultralytics' torch path can't drive (device='xpu' throws
    inside .track(), so it silently falls back to CPU at ~6x the latency). Returns
    None when OpenVINO isn't installed, the export fails, or the active hardware
    profile turns OpenVINO off (non-Intel machines), so the caller keeps the
    torch model."""
    if not HW_OPENVINO_ENABLED:
        return None
    key = (imgsz, HW_PRECISION)
    if key in _OV_CACHE:
        return _OV_CACHE[key]
    result: str | None = None
    try:
        import openvino  # noqa: F401  (presence check)
        from ultralytics import YOLO

        # Leaf dir MUST keep the '_openvino_model' suffix — that's how ultralytics
        # recognises the format; size + precision are encoded in the parent path.
        dst = (DATA_DIR / "models" / "pose" / str(imgsz) / HW_PRECISION /
               f"{Path(POSE_MODEL).stem}_openvino_model")
        if not (dst / "metadata.yaml").exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            src = Path(YOLO(POSE_MODEL).export(format="openvino", imgsz=imgsz,
                                                half=(HW_PRECISION == "fp16")))
            if src.resolve() != dst.resolve():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.move(str(src), str(dst))
        result = str(dst)
        log.info("pose: using OpenVINO model %s on the Intel Arc GPU", dst.name)
    except Exception as exc:  # noqa: BLE001
        log.warning("OpenVINO pose unavailable (%s) — falling back to torch/CPU", exc)
    _OV_CACHE[key] = result
    return result


@dataclass
class PlayerObs:
    track_id: int
    box: tuple[float, float, float, float]  # x1,y1,x2,y2 pixels
    foot_xy: tuple[float, float]            # pixel point on the ground
    court_xy: tuple[float, float] | None    # metres via homography
    keypoints: list[list[float]] = field(default_factory=list)
    # Per-keypoint confidence (COCO-17 order, same indices as `keypoints`),
    # straight from YOLO's r.keypoints.conf — previously discarded entirely,
    # which meant nothing downstream could tell a confident detection from a
    # low-confidence guess at an occluded joint (see rallyanalysis/coaching.py
    # and contact_detect.py, both of which only checked x,y > 0). Purely
    # additive: existing `keypoints` xy behaviour is unchanged.
    kp_conf: list[float] = field(default_factory=list)
    team: str | None = None                 # 'near' | 'far'
    number: int | None = None
    slot: int | None = None                 # persistent match-stable identity id
    team_group: int | None = None           # persistent team id (0=initial near, 1=initial far)
    # True when identity.py's assignment for this detection this frame was a
    # near-tie against another identity on the same team (position AND
    # colour both failed to separate them decisively) — e.g. same-kit
    # doubles partners crossing. slot/number are still the tracker's best
    # guess, but callers that care about identity confidence (not just pose
    # confidence) should treat this frame's slot as uncertain rather than
    # authoritative. See identity.py's _match/AMBIGUITY_MARGIN.
    identity_ambiguous: bool = False
    detection_confidence: float | None = None
    observation_source: str = 'full_frame'
    identity_source: str | None = None
    participant: bool | None = None  # False: rejected by a closed match roster.


class PoseTracker:
    """Stateful per-sequence tracker. Call update() with frames in order.

    `track_sequence=True` (Pass 2): frames are consecutive, so ByteTrack runs
    and gives stable IDs for player-number assignment. The tracker is RESET on
    the first frame of this instance so the model
    never leaks ByteTrack state across windows/passes — that leak wedged
    tracking mid-clip and made detection stop returning players.

    `track_sequence=False` (Pass 1 spot checks, ~2 s apart): ByteTrack cannot
    associate across such gaps, so we reset every call and only use detections
    + court positions (IDs are irrelevant to the serve-formation check)."""

    def __init__(self, H: np.ndarray | None, track_sequence: bool = True,
                 conf: float = 0.25, imgsz: int = 640,
                 model_name: str | None = None, max_per_team: int = 2,
                 recover_missing: bool | None = None, fps: float = 30.):
        self.H = H
        self._device_ok = True
        # Official numbers now ride on match-stable identity slots (see identity.py),
        # not on the fragile ByteTrack track_id — that is what stopped the numbers
        # switching whenever a track_id churned on a crossing/occlusion/dropout.
        # max_per_team: 1 for singles (one player per side), 2 for doubles/unset
        # — see run_pass2, which resolves this from videos.match_type. Caps the
        # number of persistent identities identity.py will ever create per side,
        # so a singles clip can no longer accumulate phantom 3rd/4th players.
        self.identity = PlayerIdentityTracker(max_per_team=max_per_team)
        self._track_sequence = track_sequence
        self._conf = float(conf)
        self._imgsz = int(imgsz)
        self._frame_no = 0  # monotonic frame counter for the identity tracker
        self._syn = -1  # synthetic ids for detections ByteTrack hasn't confirmed
        self._max_per_team = max_per_team
        self._recover_missing = track_sequence if recover_missing is None else recover_missing
        self._association = ObservationAssociator()
        self.continuation = PlayerContinuation(fps)
        self.last_diagnostics = {}
        # Prefer the OpenVINO GPU model (~6x faster on the Arc iGPU); fall back to
        # the torch weights if OpenVINO/GPU isn't available. Either way this is a
        # FRESH per-tracker instance -> own ByteTrack state (see _build_model).
        # ByteTrack itself runs in python, so .track() works on both backends.
        ov_dir = _openvino_pose_dir(self._imgsz) if model_name is None else None
        if ov_dir:
            from ultralytics import YOLO
            self._model = YOLO(ov_dir)
            self._device = "intel:gpu"
            self._half = False  # precision is already baked into the OV export
        else:
            self._model = _build_model(model_name or POSE_MODEL)
            self._device = ultralytics_device()
            self._half = HW_PRECISION == "fp16" and self._device != "cpu"

    def update(self, frame: np.ndarray, *, frame_idx: int | None = None,
               assign_identity: bool = True) -> list[PlayerObs]:
        # Keep raw detections before ByteTrack. Ultralytics .track() can return
        # result[idx] containing only activated tracks and hide a visible player.
        result = self._predict(frame, self._imgsz)
        detections = decode(result)
        h_px,w_px = frame.shape[:2]
        source_frame = self._frame_no if frame_idx is None else frame_idx
        if self._track_sequence and assign_identity and hasattr(self.identity,'observe_orientation'):
            roster=[]
            for d in detections:
                foot,xy,team,reason=placement(d,self.H,w_px,h_px)
                if not reason:
                    roster.append(SimpleNamespace(box=d.box,court_xy=xy,team=team,keypoints=d.keypoints))
            self.identity.observe_orientation(frame,roster,source_frame)
        if self._track_sequence or not assign_identity:
            matches = self.continuation.matches(detections,frame,source_frame)
        else:
            matches = {}
        accepted = []
        continued = {}
        rejected = []
        def keep(candidates,merge=False,links=None):
            for i,d in enumerate(candidates):
                pid = (links or {}).get(i)
                foot,xy,team,reason = placement(d,self.H,w_px,h_px,continuing=pid is not None)
                if hasattr(self.identity,'resolve_team') and xy is not None:
                    team=self.identity.resolve_team(SimpleNamespace(box=d.box,court_xy=xy,team=team),source_frame)
                if reason:
                    rejected.append({'box':d.box,'reason':reason,'source':d.source})
                elif (hasattr(self.identity,'is_candidate') and xy is not None
                      and not self.identity.is_candidate(SimpleNamespace(box=d.box,court_xy=xy,team=team),source_frame)):
                    rejected.append({'box':d.box,'reason':'outside_roster','source':d.source})
                elif merge and any(same_detection(d.box,other[0].box) for other in accepted):
                    rejected.append({'box':d.box,'reason':'duplicate','source':d.source})
                elif merge and len(accepted) >= 2*self._max_per_team:
                    rejected.append({'box':d.box,'reason':'capacity','source':d.source})
                else:
                    if pid is not None:
                        continued[len(accepted)] = pid
                    accepted.append((d,foot,xy,team))
        keep(detections,links=matches)
        roi = None
        if self._recover_missing and sum(team=='far' for _,_,_,team in accepted) < self._max_per_team:
            roi = far_roi(self.H,w_px,h_px)
            if roi is not None:
                x1,y1,x2,y2 = roi
                recovered = self._predict(frame[y1:y2,x1:x2],min(1280,self._imgsz))
                keep(decode(recovered,(x1,y1),'far_roi'),merge=True)
        player_rois = []
        if self._recover_missing and (self._track_sequence or not assign_identity) and len(accepted) < 2*self._max_per_team:
            for old_box, crop in self.continuation.recovery_rois(w_px,h_px,source_frame):
                if any(same_detection(old_box,d.box) for d,_,_,_ in accepted):
                    continue
                x1,y1,x2,y2 = crop
                recovered = decode(self._predict(frame[y1:y2,x1:x2],min(1280,self._imgsz)),
                                   (x1,y1),'player_roi')
                # Compare against ALL observations to avoid assigning a missing
                # person's membership to a second crop of somebody already seen.
                pool = [d for d,_,_,_ in accepted] + recovered
                links = self.continuation.matches(pool,frame,source_frame)
                offset = len(accepted)
                linked = [(d,links[offset+i]) for i,d in enumerate(recovered) if offset+i in links]
                keep([d for d,_ in linked],merge=True,links={i:pid for i,(_,pid) in enumerate(linked)})
                player_rois.append(crop)
        ids = self._track_ids(accepted,frame)
        out = [PlayerObs(track_id=int(tid), box=d.box, foot_xy=foot, court_xy=xy, team=team,
                         keypoints=d.keypoints, kp_conf=d.kp_conf,
                         detection_confidence=d.confidence, observation_source=d.source)
               for tid,(d,foot,xy,team) in zip(ids,accepted)]
        self.last_diagnostics = {'raw':len(detections),'accepted':len(out),'roi':roi,
                                 'player_rois':player_rois, 'continued':len(continued),
                                 'rejected':rejected,'unconfirmed':int(sum(i<0 for i in ids))}
        if self._track_sequence and assign_identity:
            self.identity.assign(frame,out,self._frame_no if frame_idx is None else frame_idx)
            self.continuation.observe(frame,out,source_frame,continued)
            out = [o for o in out if o.participant is not False]
        self._frame_no += 1
        return out

    def _predict(self, image, imgsz):
        from ultralytics.cfg import DEFAULT_CFG_DICT
        precision_key = 'quantize' if 'quantize' in DEFAULT_CFG_DICT else 'half'
        use_half = self._half and self._device_ok
        precision = {precision_key:(16 if use_half else None) if precision_key=='quantize' else use_half}
        kwargs = dict(classes=[0],conf=self._conf,imgsz=imgsz,verbose=False)
        try:
            res = self._model.predict(image,device=self._device if self._device_ok else 'cpu',
                                      **precision,**kwargs)
        except Exception:
            if self._device_ok and self._device not in ("cpu",):
                log.warning("tracker failed on %s, falling back to CPU", self._device)
                self._device_ok = False
                precision[precision_key] = None if precision_key=='quantize' else False
                res = self._model.predict(image,device='cpu',**precision,**kwargs)
            else:
                raise
        return res[0]

    def _track_ids(self, accepted, frame):
        ids = np.arange(self._syn,self._syn-len(accepted),-1,dtype=int)
        self._syn -= len(accepted)
        if not self._track_sequence:
            return ids
        return self._association.assign([d for d,_,_,_ in accepted],frame)

    def new_sequence(self) -> None:
        """Start a fresh tracking sequence for the next Pass 2 window WITHOUT
        rebuilding the model. The next update() re-inits ByteTrack via
        a fresh ByteTrack instance, exactly as a brand-new sequence would, so
        IDs/numbers don't leak between windows — but the OpenVINO-compiled model
        is kept, avoiding a ~5 s GPU recompile per window. The isolation that the
        per-instance-model rule protects is still intact: each run owns its own
        PoseTracker; nothing is shared across passes/jobs (that sharing was the
        old mid-clip wedging bug), only across one run's sequential windows."""
        self._syn = -1
        self._association = ObservationAssociator()
        self.continuation = PlayerContinuation(self.continuation.fps)
        # Identity slots PERSIST across windows so a player keeps the same number
        # for the whole match; we only forget last positions (they walk around
        # between rallies) so the window re-acquires on appearance. See identity.py.
        self.identity.new_window()

    def assign_numbers_at_serve(self, obs: list[PlayerObs]) -> None:
        """Anchor numbers once; later serves never renumber physical people."""
        self.identity.assign_numbers_at_serve(obs)


def is_serve_formation(obs: list[PlayerObs]) -> bool:
    """Sparse spot-check used by Pass 1 and the rally-start logic.
    Serve-receive: everyone on their own half, at least one player per side
    near their baseline, and (doubles) at most one far-forward player per
    side — 'one up, rest back'."""
    placed = [o for o in obs if o.court_xy is not None]
    near = [o for o in placed if o.team == "near"]
    far = [o for o in placed if o.team == "far"]
    if not near or not far or len(placed) < 2:
        return False

    def side_ok(players, is_near: bool) -> bool:
        depths = []  # distance behind own kitchen line (positive = deeper)
        for o in players:
            y = o.court_xy[1]
            depths.append((y - (court.NET_Y + court.KITCHEN)) if is_near
                          else ((court.NET_Y - court.KITCHEN) - y))
        deep = sum(1 for d in depths if d > 1.0)
        up = sum(1 for d in depths if d <= 1.0)
        # Someone must be back near the baseline; at most one may be up.
        return deep >= 1 and up <= 1 and max(depths) > 3.0

    return side_ok(near, True) and side_ok(far, False)


def is_serve_receive_formation(obs: list[PlayerObs], behind_m: float = 0.75) -> bool:
    """Stricter serve-start gate: a genuine serve-receive shape must exist —
    a SERVER standing behind one baseline and the DIAGONAL (cross-court)
    RECEIVER standing behind the opposite baseline. In pickleball the serve is
    always struck from behind the baseline into the diagonally opposite service
    court, so this pair is the defining signature of a point about to start and
    rejects mid-point / between-point stances that the looser 'one up, rest
    back' check lets through.

    `behind_m` = metres inside a baseline still counted as 'behind' it (players
    toe the line, and the far foot point is noisy). Returns True as soon as one
    valid server+diagonal-receiver pair is found."""
    placed = [o for o in obs if o.court_xy is not None]
    near_deep = [o for o in placed if o.team == "near" and o.court_xy[1] > court.COURT_L - behind_m]
    far_deep = [o for o in placed if o.team == "far" and o.court_xy[1] < behind_m]
    if not near_deep or not far_deep:
        return False
    mid = court.COURT_W / 2.0
    # Server and receiver must sit on OPPOSITE halves of the centre line — that
    # is what makes it a cross-court (diagonal) serve rather than straight-ahead.
    for s in near_deep:
        for r in far_deep:
            if (s.court_xy[0] - mid) * (r.court_xy[0] - mid) < 0:
                return True
    return False
