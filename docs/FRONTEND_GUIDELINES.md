# PickleIQ End-User Frontend Instructions

## Statistics quality (2026-12-10, X.72)

Processing completion does not certify metric accuracy. Use `metric_quality`
from the public summary and [METRIC_QUALITY.md](METRIC_QUALITY.md). Preserve
unknown/null and real zero separately, including cached/legacy responses.
Do not turn wrist peaks/net crossings into total shots, inferred rally tallies
into match scores, or tactical proxies into a /100 skill grade. Label supported
rally wins with the determined/total coverage. Distances require calibration
and measured-pose coverage, and are explicitly estimates. Export2.1 carries the
same quality and separate unverified contact candidates. Source observations
must remain available; do not invent missing values to fill a card.

## Project purpose

Build the customer-facing frontend for PickleIQ, a pickleball video-analysis application.

This frontend is separate from the existing internal/testing frontend used by the development team. Do not replace, merge with, redesign, or remove the internal testing interface unless a task explicitly requests it.

The end-user flow is:

1. Upload a pickleball video.
2. Select Singles or Doubles.
3. Select Positioning or Form analysis.
4. Start analysis.
5. View Pass 1 rally clipping progress.
6. View Pass 2 rally filtering progress.
7. View player-analysis progress while the final trimmed video plays.
8. View general coaching feedback and timestamp-specific feedback.
9. Return home and reset the flow.

## Before editing

Before making changes:

1. Inspect the repository structure.
2. Identify the framework, routing approach, styling system, state-management approach, and existing testing frontend.
3. Determine the safest location for the new end-user frontend.
4. Reuse existing project conventions when they are suitable.
5. Do not assume backend endpoints, response fields, upload contracts, or processing events that are not present in the repository.

If backend integration is unavailable, create a clearly isolated mock/demo adapter for the end-user flow. Do not disguise mock behavior as a completed production integration.

## Architecture requirements

The end-user interface must have its own clear route or entry point.

Prefer a state-driven flow with named stages:

* `upload`
* `pass1`
* `pass2`
* `analysis`
* `results`

Do not implement the entire experience as one large component.

Separate:

* screen-level components
* shared buttons
* segmented toggles
* progress displays
* video presentation
* rally markers
* timestamp feedback
* processing/API adapters
* flow state

Keep processing logic separate from visual components.

## Scope protection

Do not modify the internal testing frontend unless required to establish routing or shared infrastructure.

Do not remove existing routes, utilities, API clients, environment handling, or test tools.

Avoid broad refactors unrelated to the current screen.

## Design principles

The product should feel:

* focused
* premium
* calm
* minimal
* analytical
* slightly warm rather than cold or neon

Avoid:

* generic dashboard styling
* excessive cards
* gradients unless explicitly requested
* glassmorphism
* bright purple styling
* gaming aesthetics
* crowded navigation
* decorative background noise
* unnecessary icons
* excessive instructional copy

## Responsiveness

The current target is laptop and desktop screens.

Support a sensible minimum desktop width, but do not spend task scope building a full mobile layout unless explicitly requested.

The interface should remain usable around common laptop widths such as 1280px and 1440px.

## Accessibility

Use semantic controls.

All interactive elements must be keyboard accessible and show a visible focus state.

Do not communicate state using color alone.

Use accessible labels for icon-only controls, including the upload control.

Maintain readable contrast against the dark background.

## Implementation quality

Use the project’s existing language and type system. If the project uses TypeScript, preserve strict typing.

Do not introduce a new dependency when a small existing or native solution is sufficient.

Do not create duplicate components when an appropriate shared component already exists.

Do not use placeholder lorem ipsum.

Do not claim tests or commands passed unless they were actually run.

## Verification

For each task:

1. Run the relevant formatter or linter.
2. Run targeted tests when they exist.
3. Run a production build or typecheck when practical.
4. Inspect the changed screen at the target desktop viewport.
5. Report:

   * files changed
   * implementation decisions
   * commands run
   * any unresolved backend or asset dependencies

## Player tracking presentation

Consumer `VideoPreview` uses `drawPlayers` with `markerStyle: 'foot-ring'`: a cyan floor ellipse and a `P1`–`P4` pill below it. The marker uses both credible ankle points when available and the box foot otherwise. Visual tracking and short predictions keep their existing bounds and estimated appearance; uncertain identities receive no numbered badge in the consumer view.

The shared renderer defaults to boxes and skeletons for the internal `VideoPlayer`. Presentation changes must preserve the stored pose, physical player IDs, rally frame limits, and analysis metrics. Canvas coordinates remain in source-video pixels; `layoutCanvas` handles resizing and fullscreen letterboxing.

## Rally selection and timestamp feedback

The normal analysis workspace combines current source time, active rally, rally cards and timestamp feedback in `RallySelector`. It has no separate segmented scrubber. Each card has separate controls to select the rally and expand its actual feedback count. Feedback rows show source timestamp, physical `P1`–`P4`, text and a play action using the existing feedback seek helper. Preserve its one-second lead-in and rally-only clamping.

Group only the report entries already filtered against reviewed exclusions. Keep unmatched entries accessible under “Nhận xét ngoài pha”. Prioritize explicit player ID over display label; show a team only when the source explicitly names its members. Missing attribution stays “Chưa xác định VĐV”; never infer it from near/far or tile position. Do not duplicate timestamp feedback in the right column, which retains AI settings, regeneration and coach notes.

Hide the compact selector’s horizontal scrollbar while preserving arrows, keyboard access and “Tất cả pha”. The shared `RallyPicker` keeps its original button behavior when no feedback props are supplied. Fullscreen retains its existing native seek control and rally tray; the internal `/testing` workflow remains unchanged.
