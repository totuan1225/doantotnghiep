# Pass 1 & Pass 2 — Current Detection Spec

> Update 2026-12-10 ([X.72](tasks/X.72.md)): job DONE chỉ xác nhận xử lý xong.
> Public match summary dùng canonical ball/review bounds, không đoán winner từ
> vị trí cuối hoặc tổng cú từ crossing/pose peaks. Unknown giữnull cùng quality;
> image terminals có provenance và measured centres mới tham gia tally từng pha.
> Calibration/pose coverage gate quãng đường, bỏ điểm kỹ năng chưa được validation.
> Xem [hợp đồng thống kê](METRIC_QUALITY.md), gồm giới hạn chưa có shot ground truth
> và export-match2.1 tách contactCandidates khỏi verified shots.

> Update 2026-12-10 ([X.70](tasks/X.70.md)): Pass 2 may add an image-derived
> `phase_hint` (version1, `ball_held`, `hand_colour_v1`, player/hand/start_frame/
> measured x,y). It is semantic possession evidence, never a ball-flight point
> or a replacement for pose/world. Refine localizes formation compensation to
> each contact's preceding1s, excludes held contacts (including ballistic
> fallbacks), and cannot merge across confirmed possession. Measured tape/mesh
> plus same-side net failure can end a point with .35s playback tail; missing
> ball data alone cannot. Version2 refine diagnostics carry serve/terminal
> evidence; API, readiness and heatmap share bounds before manual/review authority.
> Legacy cached artifacts retain their established interpretation. See the
> [boundary contract](PASS1_PASS2_RALLY_BOUNDARIES.md) for thresholds and limits.

> Update 2026-12-09 ([X.66](tasks/X.66.md), [DEC-0030](tracking/DECISIONS.md#dec-0030)):
> An audited `analysis_review.context_span` may extend outside its coarse
> Pass 1 label only when the caller verifies a Pass 2 overlay entry for every
> frame in that context. Metadata alone, endpoints, or a track with gaps cannot
> authorize this extension. `/refined`, readiness and heatmap use the same
> validation; overlaps, stale source spans and manual-label precedence remain
> protected. This enables scoped recovery of processed tails without changing
> automatic rally thresholds or treating an unobserved ball as observed.

> Update 2026-12-07 ([X.57](tasks/X.57.md), [DEC-0027](tracking/DECISIONS.md#dec-0027)):
> Individual matching adds a full-width shirt HS histogram and a three-bin
> footwear luminance histogram, with available weights 0.55/0.15/0.30 for
> legacy/shirt/footwear cues. Clipped, tiny or missing-ankle footwear adds no
> evidence. Immutable references and one-to-one/occlusion/motion gates remain.
> Team orientation keeps the legacy descriptors and observes a complete
> geometric roster before identity-dependent admission, at most once per source
> frame. Attribution probes retain admitted measured poses as unidentified.
> Offline repair v15 can restore observations from a verified earlier snapshot
> of the same video/calibration/ball frames, without inference or restoring old
> IDs/authority. Individuals and all derived results are rebuilt before scoped
> publication; uncertain observations are not assigned a forced identity.

> Update 2026-12-07 ([X.56](tasks/X.56.md), [DEC-0026](tracking/DECISIONS.md#dec-0026)):
> Court orientation can also use a weaker positive complete-roster margin
> (>0.02) when unique immutable-reference witnesses unanimously support the
> opposite end, with cost <=0.60 and a continuous streak of at least 0.25 s.
> Both strong and weak paths require unanimous unique reference witnesses;
> a conflicting witness vetoes the switch even when the mean cost is strong.
> Current-end reference evidence remains a veto for 0.5 s of source time;
> an opposite proposal during this interval abstains. Windows clear this
> short memory, and sustained true switches can still change orientation.
> Track IDs and newly assigned within-team labels cannot confirm a switch.
> Profiles and physical P1–P4 remain immutable across windows. Ambiguous frames
> abstain from attribution. Offline repair v14 retains unchanged contact IDs
> and rebuilds contacts/coaching from corrected observations on a snapshot.

> BUG-0046 / 2026-12-03 / [DEC-0021](tracking/DECISIONS.md#dec-0021): recovery ảnh thêm source `motion_component_v3`. Bắt lại không cần raw seed sau ba điểm chuyển động có ảnh trong sân, theo tiếp chỉ khi tìm thấy component ảnh; history độc lập giữ điểm seeded cũ. Trường `ball_search` có source/x/y/confidence và tùy chọn alternates cho ROI sân xa của cùng TrackNetV2, chỉ là gợi ý tìm ảnh, không dùng cho contact/world/event. Mẫu mới đọc được cùng v2/legacy; không đổi giới hạn pha/người/trajectory_end hoặc màu/nét. Không vẽ tọa độ fit vào khoảng mất dài.

> X.69 / 2026-12-09 / [DEC-0031](tracking/DECISIONS.md#dec-0031): cold search sân xa mở phần ảnh phía trên baseline, không loại bóng bay bằng tọa độ chiếu xuống mặt đất. Bóng trắng/chậm cần bốn điểm ảnh, kiểm contrast hai phía và loại foreground chuyển động lớn/người kể cả không thuộc roster (`ball_exclusion_boxes`, chỉ search). Hai peak TrackNet full/far cùng mạnh và đồng thuận chỉ mở ROI cho seeded image recovery. `ball_end_frame`/`trajectory_end_frame` được mở trong phạm vi pha đã chấp nhận khi có observed-flight tiếp diễn; out-bounce trước cutoff chặn đoạn nảy/nhặt. Không đổi playback/player bounds, raw/world/contact hoặc các guards vẽ vệt.

> Follow-up 2026-12-03: [DEC-0019](tracking/DECISIONS.md#dec-0019) thêm negative terminal evidence v1 cho double bounce thiếu bằng chứng hoặc có observed return; legacy không có evidence giữ hành vi cũ. Review extension có context được giới hạn trong cửa sổ đã xử lý. BallVisualRecovery có source motion_component_v2 và segment; điểm lấy từ ảnh có thể vẽ dù raw ball thiếu, không thay raw analytics hoặc ngoại suy marker.

> Update 2026-12-03: [DEC-0018](tracking/DECISIONS.md#dec-0018), [X.39](tasks/X.39.md). Overlay có thể bổ sung ball_visual {status, source, x?, y?} cho tâm vẽ 2D từ ảnh. Không thay ball/world/evt hoặc metrics. Renderer không dùng interp/confidence=0 làm điểm đo; điểm coarse cần hỗ trợ chuyển động để vẽ nét đứt và không ngoại suy đầu bóng. VideoPreview ưu tiên frame compositor qua mediaTime.

> Update 2026-12-02: [DEC-0017](tracking/DECISIONS.md#dec-0017) bổ sung review ranh giới theo video trong meta Pass 1, dùng chung API/readiness. Correction chỉ áp dụng khi source span khớp, có provenance; không biến thành nhãn human hoặc chính sách loại mọi pha lỗi. [BUG-0041](tracking/BUGS.md).
>
> Update 2026-12-07: [X.51](tasks/X.51.md), BUG-0061. Review cắt đầu/đuôi hoặc tách candidate xuất cả các khoảng nguồn bị bỏ vào `excluded_rallies` (frame inclusive), để ẩn nhận xét cache trong đoạn trả bóng/chờ giao. Không loại các khoảng trống chưa thuộc candidate và không thay timestamp của các frame còn lại. Contacts/coaching đã lưu phải dựng lại khi áp dụng correction; heatmap đọc cùng review. Automatic segmentation vẫn có thể gộp động tác trả bóng vào đầu pha; correction theo video không đồng nghĩa detector đã phân biệt đúng mọi trường hợp.
>
> Update 2026-12-02 ([X.25 / BUG-0040](tasks/X.25.md), [DEC-0016](tracking/DECISIONS.md#dec-0016)):
> API and readiness share padding bounds for neighboring accepted refine records.
> A small post-roll overlap cannot join independently validated serves: the next
> record needs a near-start serve contact, strong formation/contact and confirmed
> flight/landing, and the preceding raw live segment must already have ended.
> Manual ranges, tracking gaps, uncertain metadata and large overlaps are preserved.
> Rally IDs retain their ordinal positions; contacts are rebuilt when an old
> overlap caused duplication, preserving IDs for unchanged events.

> Update 2026-12-02 ([X.38](tasks/X.38.md), [DEC-0015](tracking/DECISIONS.md#dec-0015)):
> Fixed-reference tracking compares one-to-one team assignments, including
> extra detections, and requires an alternative-assignment margin. A clear
> teammate can resolve a local appearance tie; threshold pruning alone cannot
> create certainty. `identity_source=team_appearance` records this evidence.
> A recently complete roster rejects distant newcomers before pose recovery;
> true participants may continue outside court lines. Rejected nonparticipants
> are omitted from both identified and neutral pose output. Neutral outside
> observations need recent physical continuity. Saved automatic references can
> be rebuilt through `stage_existing` without fabricating a human confirmation.
> Offline `temporal_bracket` reconciliation may relabel an existing neutral
> detection across at most 0.25 s, requiring two stable frames on each side,
> unique same-team geometry/appearance and no overlapping body. It preserves
> measured pose/confidence and never creates a body for a detection-free gap.

> Update 2026-12-02 ([X.37](tasks/X.37.md), [DEC-0014](tracking/DECISIONS.md#dec-0014)):
> Studio now has four stages: upload → Pass 1 → automatic tracking → AI summary.
> It uploads with `automatic_players=true`; Auto, Singles and Doubles all queue
> immediately without drawing boxes. The manual `confirm_players` API remains
> compatible; it is no longer part of the main Studio flow described below.
> POST `/videos/{id}/start-automatic` resumes an untouched pending clip atomically
> and returns the existing first job on repeat calls. It preserves confirmed
> references and rejects overwriting stored results without a corresponding job.
> A separate additive `player_identity_profiles` table stores machine references
> (`collecting`, `ready`, `uncertain`), version and quality. Before Pass 2, up to
> 16 frames inside Pass 1 rallies are checked with three consecutive observations.
> A clear complete roster is named once; manual references take precedence and
> ready automatic references are reused. Ambiguity uses the existing automatic
> tracker without sending the user to a drawing screen. Video detail and cloud
> results carry this profile separately from owner confirmations. Missing fields
> in legacy results remain supported; invalid new profiles are rejected before
> writes, and conflicting owner-confirmed mappings cannot be overwritten.

> Update 2026-12-02 ([X.36](tasks/X.36.md), [DEC-0013](tracking/DECISIONS.md#dec-0013)):
> local Studio upload accepts `match_type=auto` with `confirm_players=true`;
> it returns match_type and creates a pending confirmation without any job.
> GET `/videos/{id}/match-type-suggestion` is owned/read-only: up to 12 calibrated
> pose spot checks suggest singles/doubles before Pass 1. Sparse/busy/unavailable
> input returns unknown, requiring manual format choice. The owner still draws
> and confirms exactly 2/4 identities before processing; a late suggestion cannot
> override manual editing. Once confirmed, Pass 1 cannot change the pinned format.
> Legacy unconfirmed Auto detection remains available during Pass 1.

> Supplement 2026-12-02 ([X.35 P4/7370](tasks/X.35.md), [DEC-0012](tracking/DECISIONS.md#dec-0012)):
> optional `visual_players` holds display-only MIL image tracking when a
> previously attributed person loses detector pose. Each box carries
> `display_source=visual_track`, `anchor_frame`, `tracked_frame`, `expires_frame`.
> Motion/appearance/overlap gates and a 2 s anchor limit apply; source gaps
> discard the tracker, and real detections take precedence. Unknown detections
> are never relabelled through it. These boxes have no pose or court coordinates
> and never enter players/contacts/metrics/coaching. Canvas draws them dashed
> only at tracked_frame, inside playerSpans, without skeleton or stale replay.

> Update 2026-12-02 ([X.35](tasks/X.35.md), [DEC-0011](tracking/DECISIONS.md#dec-0011)):
> court margins and exclusion polygons restrict initial participant admission.
> An attributed athlete can continue outside them on fresh, unique detections
> with appearance and motion evidence, renewing within 0.25 s of source time.
> Ambiguous/overlapping detections cannot renew membership. A dynamic player
> ROI may recover real observations (`observation_source=player_roi`); cropped
> bodies and duplicates are rejected. Membership resets between sequences.
> Refined rallies and windows.segments optionally provide `player_end_frame`:
> a confirmed terminal event, or the accepted end_frame when no event proves
> the point ended. This is independent of ball_end_frame (which may reflect
> missing ball samples). The adapter keeps inclusive source `playerSpans`
> separate from ballSpans and playback padding/merging. Consumer box, pose and
> display prediction stop outside these spans in both playback modes; legacy
> results fall back to end_frame. Internal testing continues showing raw data.
> Pose rendering respects kp_conf >= 0.35 when confidence is present. Repair v9
> stages and publishes one clip with a new identity_version and rollback;
> existing geometry, source media and ball/world/events remain unchanged.

> Update 2026-12-01 ([X.32](tasks/X.32.md), [DEC-0009](tracking/DECISIONS.md#dec-0009)):
> pose inference keeps raw observations before ByteTrack association so a new
> visible person is not hidden while awaiting track confirmation. When the far
> court lacks detections, a calibrated crop with headroom can recover small
> players; truncated/duplicate/wrong-half crops are rejected. Ankle confidence
> selects foot projection. The consumer canvas hides unknown badges and can
> draw a short dashed prediction (at most 0.2 s of source time), without pose
> or metric attribution. Debug keeps uncertainty visible. Optional provenance:
> `observation_source`, `detection_confidence`, `identity_source`.

> Update 2026-12-01 ([X.23](tasks/X.23.md), [DEC-0008](tracking/DECISIONS.md#dec-0008)):
> P1–P4 identify physical people throughout a clip. Serve formation, local
> ByteTrack IDs, left/right order, and court-end changes never renumber them.
> Confirmed tracking keeps immutable frame/box references, validates a new
> track over multiple frames, and verifies both teams before switching court
> orientation. Legacy tracking also retains its original appearance baseline.
> Only attributed observations appear in `players`; `unidentified_players`
> preserves box, court position, keypoints and local track ID without borrowing
> a player ID. Consumers exclude these observations from individual metrics;
> the canvas renders a neutral `P?`. Repaired overlays additionally carry an
> `identity_version`. Offline legacy repair stages on a SQLite snapshot and
> atomically publishes the clip's identity, overlays, contacts and coaching;
> it preserves source video, ball/world/events and rally labels.

> Update 2026-11-30 ([X.25](tasks/X.25.md), BUG-0026): the existing refined
> active-play view additionally rejects weak automatic pre-serve candidates
> when real ball observations demonstrate one-sided waiting/retrieval. Missing
> tracking remains conservative; interpolation alone cannot establish live
> play. Human/user-drawn selection is preserved. `/refined` supplies optional
> `excluded_rallies` frame spans to hide cached timestamp tips from rejected
> waits; neither stored labels nor reports are rewritten. The older detection
> overview below predates the refined playback view.

Pickleball rally detection. Two-pass CV pipeline. This document reflects the
**current** state of the code (post the detection-quality + learning-loop work).
Hand this to another agent as the source of truth for how detection works.

> **Current focus (2026-07-07): detection accuracy, not rally segmentation.**
> **Pass 1 is the SOLE source of rally start/end** — it emits generous,
> recall-favouring windows (padded + merged). **Pass 2 no longer computes rally
> boundaries**; it only produces the accurate per-frame player/ball detection
> overlay *inside* each Pass 1 window. The rally-decision code (`rally_logic`,
> terminal-event end detection, learned start/end offsets, serve-vs-pass
> rejection, the trained `rally_end`/`serve_start` model hooks) is left in the
> tree but **not called** — it can be switched back on later. The report /
> auto-learn boundary-offset loop is correspondingly **paused** (the offsets are
> applied nowhere, so reports are informational and don't auto-mutate params).

## Orchestration
- `backend/app/pipeline.py` runs everything. On upload / reprocess it loads the
  latest global `LearnedParams` (`learning/params.py`) **and** the effective
  court calibration (clip-local override else newest global), then runs Pass 1,
  which chains Pass 2. Every run uses the newest params, so accumulated lessons
  apply to every future clip.
- Both passes take the same `params` dict; all thresholds below are keys in it
  and are **globally learnable/tunable** (see "Learnable state").
- Calibration = a homography (image px → court metres) + estimated focal length.
  Pass 2 **requires** it; Pass 1 uses it for its primary signal, else falls back.

---

## PASS 1 — coarse gate (`backend/app/cv/pass1.py :: run_pass1`)

**Goal:** cheaply answer "is a rally roughly happening here?" over 100% of the
footage. Runs at low resolution (`p1_scale`=0.4) and reduced frame rate
(`p1_frame_step`=3). Output = the **authoritative** rally `(start,end)` windows
→ `rally_labels source='pass1'`.

**Boundaries (loosened for recall).** Pass 1 is now the sole boundary source, so
`close_rally` pads each raw window by `p1_pad_s` per side and **merges** it into
the previous window when the padded windows touch (within `p1_merge_gap_s`).
Windows shorter than `p1_min_rally_s` (on their *raw* length) are still dropped
as blips. Net effect: generous windows that fully contain each rally, at the
cost of loose edges and occasional under-segmentation (two close rallies bridged
into one) — an accepted trade-off while the focus is detection, not
segmentation. (This folds the old Pass-2 pad+merge step into Pass 1.)

**Signals**
1. **Net crossings (PRIMARY, needs calibration).** A fast, ball-sized, size-
   consistent blob is matched frame-to-frame (`_match_fast`), projected to court
   coords, and flagged when its court-Y sign flips across the net line. The gate
   stays open while `(frame - last_cross) <= p1_cross_window_s`.
   *(This window is now its own learnable param — it used to be hard-floored at
   2.0 s, which blocked learning a shorter window.)*
2. **Motion energy vs adaptive baseline (FALLBACK, no calibration).** Mean
   frame-diff **inside the court ROI mask** vs a slow EMA baseline; fires when
   `motion > max(p1_motion_floor, baseline * p1_motion_ratio)` and a fast blob
   was seen within `p1_ball_recent_s`. Baseline adapts only during dead time.
3. **Sparse serve-formation pose spot-checks** every `p1_spot_check_s`
   (`is_serve_formation`) — logged, not part of the active/dead flip.

**Court ROI mask** (`_court_mask`): all Pass 1 signals are restricted to the
court region + margin, so neighbouring courts / spectators can't drive the gate.
*(Note: Pass 1's ball detector does NOT receive player boxes — it's a gate, not
a precise tracker.)*

**Windowing:** active↔dead flips use **hysteresis** (`p1_on_s`/`p1_off_s`
sustained sample counts). On close, windows shorter than `p1_min_rally_s` are
dropped.

**Trace:** per-sample features (`me` motion, `mt` threshold, `ball`, `cross`,
`sf`, players) are written to the `pass1` overlay — training data for a future
learned gate classifier (`backend/scripts/train_gate.py`).

---

## PASS 2 — detection / visualization only (`backend/app/cv/pass2.py :: run_pass2`)

**Goal:** inside each Pass 1 rally window only (~20% of frames), at full frame
rate, produce an **accurate per-frame detection overlay** of player location and
ball position. **Pass 2 emits NO `rally_labels`** — it clears any stale
`source='pass2'` rows and writes only the rich per-frame `pass2` overlay. Rally
start/end come entirely from Pass 1.

**Window building.** Pass 2 still reconstructs the region to process by merging
consecutive Pass 1 windows (raw gap ≤ `p1_merge_gap_s`) and padding by
`p1_pad_s` — but this only defines *where detection runs*, not any boundary
output. (Pass 1 already pads/merges its emitted windows; this is just the
processing extent.)

**What was removed / disabled here:** `rally_logic.detect_rallies`,
terminal-event end detection, `start_offset_frames`/`end_offset_frames`,
serve-vs-pass rejection, and the `model_registry` live-bundle load. `detect_events`
still runs but with `model=None`, producing bounce/hit markers **purely as
overlay annotations**.

**Per-frame, per window:**
- **Players:** `PoseTracker` (YOLO11-pose + ByteTrack) → court positions +
  per-frame mean player speed. Serve-formation spot-check → `serve_frames`.
- **Ball observation, in priority order:**
  1. user `ball_corrections` for that frame (confidence 1.0);
  2. **TrackNet** triplet **if `TRACKNET_ENABLED` + weights present** — off by
     default in the code (`config.py`'s `TRACKNET_ENABLED` default), but
     **enabled on the EC2 worker since 2026-07-21** (`restart-ec2.sh` sets
     `TRACKNET_ENABLED=1`) now that fine-tuned weights for this camera setup
     exist. Pretrained tennis weights genuinely didn't transfer (~5× slower,
     no gain) — that finding stands — but the fine-tuned checkpoint is a
     different measurement: on the same real clip that showed ~0.5% ball-
     observation with the classical detector, TrackNet gave ~34% (2525/7413
     frames), real arcs forming in every window (vs. 0 previously) and
     `net_crossings_per_10s` up to ~31 where it was 0.0 everywhere before —
     4 of that clip's 13 Pass 1 windows went from rejected to kept `rally`
     verdicts on that ball evidence alone, no Stage B/C thresholds touched.
     Weights sync from S3 the same way calibration does — see
     `storage_s3.upload_tracknet_weights`/`download_tracknet_weights` and
     `cloud_ingest._sync_tracknet_weights`. Re-run
     `backend/scripts/upload_tracknet_weights.py` to ship an updated
     checkpoint; the EC2 worker picks it up on its next ~20s poll tick;
  3. **classical `MotionBallDetector`** run **PERMISSIVE** (no player-box
     exclusion) + a **`TrajectoryBallSelector`** (`ball_track.py`): the selector
     scores each raw blob by fit to the recent ball trajectory and applies the
     velocity-aware foot/shoe suppression (a blob on a foot is kept only if it
     moves ≥ `ball_hit_speed_px`). The **court-region filter** (`_in_court_region`
     — rejects plane-projections > ~2.5 m/3 m outside the court) still applies.
- **Arc-fit noise filter** (`ball_filter.refine_track`, Stage 3-4, batch per
  window): segments the window's per-frame selected picks at time gaps
  (`ball_arc_gap_frames`) and sharp turns, RANSAC-fits a quadratic to each
  segment of `≥ ball_arc_min_pts=4` points, and drops points that end up on no
  fitted arc as noise. **2026-07-20 fix:** the caller (`pass2.py`) used to
  prune every non-arc point unconditionally, including when the window fit
  ZERO arcs at all (real detections too few/scattered — at ~60fps,
  `ball_arc_gap_frames=10` is under 0.2s, so a genuinely sparse far-baseline
  track easily never clusters 4 points that close together) — that silently
  wiped every real per-frame detection in the window, turning "sparse but
  real" into "no ball ever" with no trace. Verified on a real EC2 clip: every
  one of 13 windows logged `0 arcs`, and the overlay had **0/7413** entries
  with any ball position despite 13-50 raw candidates logged per window.
  Downstream this reads to refine's Stage B as a fixed, content-independent
  low `P(live)` ceiling — the actual cause of a "same p_live_max across
  rallies of very different length" report (see
  `PASS1_PASS2_RALLY_BOUNDARIES.md` for the refine-side symptom). Fixed by
  only pruning off-arc points when `refined.arcs` is non-empty — with zero
  arcs there is no fitted trajectory to judge "off-arc" against, so the raw
  per-frame picks are left in place instead.
- **Kalman smoothing** (`smooth_track`, `max_gap` ≈ 0.4 s, `ball_kalman_gate2`
  outlier rejection) bridges short gaps and rejects physically-irregular jumps.
- **3D reconstruction** (`reconstruct_world`): apparent ball diameter → height
  above the court plane; homography → court x/y. **This size→depth step is the
  system's biggest noise source for the far-baseline ball** (few px wide).
- **Player numbering:** a serve-formation spot-check still calls
  `assign_numbers_at_serve` so players get stable 1–4 numbers in the overlay
  (visualization only — it drives no rally decision).

**Bounce/hit markers** (`bounce.py :: detect_events`, `model=None`): local
**height minima** near the court plane (bounce) + sharp court-depth-velocity
reversals (hit), with the phantom-out guard (an out-of-court bounce is emitted
only for a **real, height-known** detection within `out_max_dist_m` of a line).
These are written to the overlay **purely as visual annotations** — they no
longer drive any rally end. The trained `rally_end` model is **not** loaded.

**No rally decisions.** `rally_logic.detect_rallies`, `detect_start`/`detect_end`,
serve-vs-pass rejection, and the `start_offset_frames`/`end_offset_frames`
corrections are **not called** (the code remains in the tree, disabled). Pass 2
writes no `rally_labels`.

**Output** per window: the per-frame `pass2` overlay only (players, ball, world
x/y/height, pspeed, bounce/hit events). This still feeds discrepancy-report
feature traces and future model training; it just carries no boundary decision.

---

## Learnable / trainable state
- **`LearnedParams`** (`learning/params.py`) — 28 global, versioned, clamped
  scalar params (all keys referenced above). Tuned by the discrepancy-report
  loop and the auto-on-label-save learner, validated before commit.
  - Pass 1 gate: `p1_frame_step, p1_scale, p1_motion_ratio, p1_motion_floor,
    p1_ball_recent_s, p1_ball_speed_px, p1_on_s, p1_off_s, p1_pad_s,
    p1_merge_gap_s, p1_cross_window_s, p1_min_rally_s, p1_spot_check_s`
  - Pass 2 ball/bounce: `bounce_max_height_m, hit_min_height_m, player_radius_m,
    min_event_gap_s, net_fail_height_m, out_max_dist_m`
  - Rally start/end **(currently INERT — the rally-decision code that reads
    these isn't called):** `serve_speed_mps, serve_behind_margin_m,
    serve_formation_lookback_s, confirm_window_s, player_active_mps,
    p2_reject_passes`
  - Learned boundary bias **(currently INERT — applied nowhere while Pass 2 does
    not refine boundaries):** `start_offset_frames, end_offset_frames`
  - **Active recall levers now:** `p1_pad_s`, `p1_merge_gap_s`, `p1_min_rally_s`,
    `p1_cross_window_s` shape how loose/generous the Pass 1 windows are.
- **`rally_end` model** (BounceGRU) — model registry (`learning/model_registry.py`),
  shadow→live; used by `detect_events` when promoted. Trained by
  `backend/scripts/train_bounce.py`. Cold-start guard: needs ≥3 labeled clips to
  validate/promote.
- **`serve_start` model** — hook threaded into `detect_start`, not yet built.
- **TrackNet** — off by default in code; **on for the EC2 worker** since
  2026-07-21 now that a fine-tuned checkpoint exists (see the Pass 2 ball-
  observation section above). Fine-tuning on the user's `ball_corrections` /
  `FeatureTraces` was the anticipated path and is what actually happened.

## Known limitations / open problems
- **Far-side ball** (size→depth noise) → end detection mostly falls back to
  `coarse_gate`; the pretrained TrackNet didn't fix this, but the **fine-tuned**
  checkpoint measurably does (see above) — a global offset still doesn't.
- Classical-detector residual noise can still fabricate a "return", so the pass-
  rejection occasionally keeps a between-point ball movement (false-positive
  rally). The report's gate-tightening learning reduces these over time.
- Fault endings with **no ball signature** (foot faults, kitchen/service-motion
  faults) are out of scope in v1.

## Key files
- `backend/app/cv/pass1.py` — Pass 1 gate
- `backend/app/cv/pass2.py` — Pass 2 orchestration, window building, ball filters
- `backend/app/cv/ball_coarse.py` — classical detector + player-box exclusion
- `backend/app/cv/ball_tracknet.py` — TrackNet (off by default in code; on for
  the EC2 worker via `TRACKNET_ENABLED=1` — see `scripts/restart-ec2.sh`)
- `backend/app/cv/bounce.py` — world reconstruction, `detect_events`, phantom-out guard, BounceGRU
- `backend/app/cv/rally_logic.py` — `detect_rallies`, `detect_start`/`_find_start`, `detect_end`, serve-vs-pass
- `backend/app/cv/court.py` — geometry, homography, `in_court`, `side_of_net`
- `backend/app/cv/players.py` — YOLO pose, `is_serve_formation`
- `backend/app/learning/params.py` — the tunable params
- `backend/app/pipeline.py` — orchestration

## Hiển thị đường bóng — cập nhật X.34 (2026-12-01)

**Cập nhật thay thế X.39 / BUG-0045 (2026-12-03):** refined API thêm `trajectory_end_frame` trong `rallies` và `windows[].segments`. Đây là giới hạn vệt bay inclusive, tối đa `ball_end_frame`, được tính khi đọc từ terminal quan sát hợp lệ hoặc đuôi chậm/thẳng sau landing có đủ mẫu và không có hit/return tiếp diễn. Không sửa start/end, player_end, raw overlays hoặc contact. Thiếu chứng cứ giữ ball_end cũ. Frontend dùng giá trị nhỏ hơn cho ballSpans, dừng toàn bộ vệt ngay frame sau cutoff; bản API cũ thiếu trường vẫn đọc được. Theo yêu cầu người dùng, ribbon hiện dùng **nét liền vàng hổ phách viền tối**, đuôi 0,45 s; uncertainty chỉ giảm opacity, vẫn giữ provenance và không nối qua mất dài/khác segment. Các dòng nét đứt/0,55 s bên dưới là thiết kế lịch sử X.34.

- Trên timeline nguồn, giới hạn bóng dùng các khoảng frame inclusive từ `ball_end_frame`, độc lập với tự bỏ khoảng nghỉ của playback. Chế độ toàn video vẫn tắt bóng ngoài các khoảng này; không dùng playback padding làm thời gian bóng sống.
- Frontend giữ `ballSpans` riêng khi gộp các đoạn phát; metadata rỗng/chưa tải không cho phép vẽ bóng không giới hạn. Không áp frame nguồn lên video đã cắt.
- Vệt người dùng dài 0,55 giây; nối giữa hai điểm hợp lệ tối đa 0,20 giây, có giới hạn bước nhảy và tốc độ. Nối qua điểm thiếu dùng nét đứt, chỉ phục vụ hiển thị; không ghi thành quan sát hoặc dùng cho metrics/contact/report. Mất dấu dài thì ngắt, không ngoại suy qua cuối pha.
- Vệt gọn, đuôi nhỏ/mờ dần và một marker mới nhất; debug `/testing` giữ event/kiểu vẽ cũ. Chi tiết và bằng chứng: [X.34](tasks/X.34.md).
