import assert from 'node:assert/strict'
import {
  buildRallySegments,
  estimateAnalysisTotalSeconds,
  findActiveRallySegment,
  filterExcludedFeedback,
  formatMatchDurationVi,
  formatTimestampLabel,
  matchTipToRallySegment,
  loadClipResults,
  listPastClips,
  resumeAutomaticProcessing,
  normalizeAnalysisPreparationState,
  normalizeAnalysisResult,
  normalizeMatchSummary,
  normalizePass1ProcessingState,
  normalizePass2ProcessingState,
  normalizePlayerIdentityState,
  remainingAnalysisSeconds,
  resolveFeedbackSeekSeconds,
  resolveRallySkipTarget,
} from './src/pickleiq/processingAdapter.js'
import {
  buildPlayerCourtRows,
  buildRallyChartSeries,
  computeCompositeScore,
  formatPreciseTime,
  summarizeShotZones,
  translateCategoryVi,
} from './src/studio/studioStats.js'
import { api } from './src/api.js'

// Cached advice must not bring the viewer back to a rejected pre-serve wait.
const waiting = [{ start_frame: 2197, end_frame: 2357, reason: 'no_live_play_evidence' }]
const cachedTips = [{ sourceTimestampSeconds: 78.03 }, { sourceTimestampSeconds: 80 }]
assert.deepEqual(filterExcludedFeedback(cachedTips, waiting, 30), [cachedTips[1]])
assert.deepEqual(filterExcludedFeedback(cachedTips, waiting.map((s) => ({
  ...s, start_frame: s.start_frame * 2, end_frame: s.end_frame * 2,
})), 60), [cachedTips[1]])
assert.deepEqual(filterExcludedFeedback(cachedTips, [], 30), cachedTips)

// Exercise the actual saved-results loader: a positive waiting rejection must
// stay empty, while the established no-serve fallback remains available.
const originalApi = { ...api }
// Separate serves must stay separate after backend padding normalization.
const separateServes = buildRallySegments([{ refinedSegments: [
  { start_frame: 6539, end_frame: 7345, ball_end_frame: 7219 },
  { start_frame: 7348, end_frame: 7796, ball_end_frame: 7685 },
] }], 30)
assert.equal(separateServes.length, 2)
assert.ok(separateServes[0].endSeconds < separateServes[1].startSeconds)
// Video-reviewed boundaries: split the two serves inside old tile 11, keep
// the continuous 15/16 exchange as one span, and omit the reviewed fault.
const reviewedSegments = buildRallySegments([{ refinedSegments: [
  { start_frame: 6539, end_frame: 6780, ball_end_frame: 6765, player_end_frame: 6765 },
  { start_frame: 6978, end_frame: 7240, ball_end_frame: 7219, player_end_frame: 7219 },
  { start_frame: 9070, end_frame: 9325, ball_end_frame: 9315, player_end_frame: 9315 },
] }], 30)
assert.equal(reviewedSegments.length, 3)
assert.equal(findActiveRallySegment(reviewedSegments, 305), reviewedSegments[2])
assert.equal(findActiveRallySegment(reviewedSegments, 320), null)
assert.deepEqual(filterExcludedFeedback([{ sourceTimestampSeconds: 320 }, { sourceTimestampSeconds: 305 }],
  [{ start_frame: 9544, end_frame: 9914, reason: 'reviewed_serve_fault_and_retrieval' }], 30),
  [{ sourceTimestampSeconds: 305 }])
try {
  api.listVideos = async () => [{ id: 'pending' }, { id: 'confirmed' }]
  api.getCoachingReport = async () => ({ report: null })
  api.getVideo = async (id) => ({ jobs: [], player_identity: { status: id } })
  api.listSelections = async () => ({ selections: [] })
  const clips = await listPastClips()
  assert.ok(clips.every(c => c.status === 'needs-start' && c.resumeStage === 'pass1'))
  let started = null
  api.startAutomatic = async (id) => { started = id; return { job_id: 'first' } }
  assert.deepEqual(await resumeAutomaticProcessing('pending'), { job_id: 'first' })
  assert.equal(started, 'pending')
} finally {
  Object.assign(api, originalApi)
}
try {
  api.getCoachingReport = async () => ({ report: { tips: [] } })
  api.getVideo = async () => ({ fps: 30, jobs: [{ kind: 'pass2', status: 'done' }] })
  api.getRallies = async () => ({ pass1: [{ start_frame: 0, end_frame: 300 }] })
  api.streamUrl = () => '/synthetic-video'
  let reason = 'no_live_play_evidence'
  api.getRefined = async () => ({ windows: [{
    pass1_start_frame: 0, pass1_end_frame: 300,
    ai_verdict: 'rejected', rejection_reason: reason,
  }], excluded_rallies: waiting })
  const rejected = await loadClipResults('synthetic')
  assert.deepEqual(rejected.pass2Result.keptSections, [])
  assert.deepEqual(rejected.pass2Result.excludedSegments, waiting)
  reason = 'no_serve'
  assert.equal((await loadClipResults('synthetic')).pass2Result.keptSections.length, 1)
} finally {
  Object.assign(api, originalApi)
}

const video = { fps: 30, jobs: [{ id: 'p1', kind: 'pass1', status: 'done', progress: 4 }] }
const pass1 = normalizePass1ProcessingState(video, { pass1: [] })
assert.equal(pass1.status, 'done')
assert.deepEqual(pass1.retainedRallies, [])
assert.equal(pass1.progress, 1)

const retained = normalizePass1ProcessingState(video, { pass1: [
  { start_frame: 10, end_frame: 40 },
  { start_frame: 'bad', end_frame: 80 },
] })
assert.deepEqual(retained.retainedRallies.map((item) => item.id), ['10:40'])

const unknown = normalizePass1ProcessingState({ jobs: [{ kind: 'pass1', status: 'mystery' }] }, {})
assert.equal(unknown.status, 'unknown')
assert.match(unknown.error, /unknown processing status/)

const pass2 = normalizePass2ProcessingState(
  { fps: 0, jobs: [{ kind: 'pass2', status: 'done' }] },
  { pass1: [] },
  { windows: [
    { pass1_start_frame: 90, pass1_end_frame: 120, ai_verdict: 'rejected' },
    { pass1_start_frame: 30, pass1_end_frame: 60, ai_verdict: 'rally' },
    { pass1_start_frame: 150, pass1_end_frame: 180, ai_verdict: 'surprise' },
  ] },
  null,
)
assert.deepEqual(pass2.sections.map((item) => item.decision), ['kept', 'rejected', 'unknown'])
assert.equal(pass2.classificationComplete, false)
assert.match(pass2.error, /classifications were unavailable/)

// Test zeroKept scenario (all windows rejected by serve-gate/refine)
const pass2ZeroKept = normalizePass2ProcessingState(
  { fps: 30, jobs: [{ kind: 'pass2', status: 'done' }] },
  { pass1: [] },
  { windows: [
    { pass1_start_frame: 0, pass1_end_frame: 300, ai_verdict: 'rejected', rejection_reason: 'no_serve' },
    { pass1_start_frame: 600, pass1_end_frame: 900, ai_verdict: 'rejected', rejection_reason: 'too_short' },
  ] },
  null,
)
assert.equal(pass2ZeroKept.status, 'done')
assert.equal(pass2ZeroKept.classificationComplete, true)
assert.equal(pass2ZeroKept.keptSections.length, 0)
assert.equal(pass2ZeroKept.sections.length, 2)
// Fallback mapping test:
const fallbackSections = pass2ZeroKept.sections.map((s) => ({
  ...s,
  decision: 'kept',
  refinedSegments: [{
    start_frame: s.startFrame,
    end_frame: s.endFrame,
    start_s: Number(s.startFrame) / 30,
    end_s: Number(s.endFrame) / 30,
  }],
}))
assert.equal(fallbackSections.length, 2)
assert.equal(fallbackSections.every((s) => s.decision === 'kept'), true)
assert.equal(fallbackSections[0].refinedSegments[0].end_s, 10)


const report = normalizeAnalysisResult({
  general_feedback: 'unexpected',
  tips: [
    { contact_id: 'late', timestamp_s: 307, tip: 'Late' },
    { contact_id: 'invalid', timestamp_s: 'not-a-time', tip: 'Invalid' },
    { contact_id: 'early', timestamp_s: 12.4, tip: 'Early' },
    { contact_id: 'early', timestamp_s: 18, tip: 'Second early tip' },
    { contact_id: 'missing', timestamp_s: null, tip: 'Missing timestamp' },
  ],
  players: null,
})
assert.deepEqual(report.timestampFeedback.map((item) => item.id), ['early', 'early-2', 'late'])
assert.deepEqual(report.generalFeedback, [])
assert.equal(report.timestampFeedback[0].sourceTimestampSeconds, 12.4)
assert.equal(resolveFeedbackSeekSeconds(report.timestampFeedback[0], 'source'), 11.4)
assert.equal(resolveFeedbackSeekSeconds(report.timestampFeedback[0], 'trimmed'), null)

const nearStartReport = normalizeAnalysisResult({
  tips: [{ contact_id: 'start', timestamp_s: 0.5, tip: 'Near start' }],
})
assert.equal(nearStartReport.timestampFeedback[0].sourceTimestampSeconds, 0.5)
assert.equal(resolveFeedbackSeekSeconds(nearStartReport.timestampFeedback[0], 'source'), 0)

// Key Takeaways (summary + takeaways) is the current shape; a legacy
// {praise, improve} report (pre-dating this feature) degrades to a 2-item
// takeaways list instead of showing nothing. Player photos attach by
// player_label to both general feedback entries and matching timestamp tips.
const withTakeaways = normalizeAnalysisResult({
  general_feedback: [
    { player_id: 1, player_label: 'Player 1', summary: 'Strong session overall.',
      takeaways: ['Great footwork', 'Watch paddle prep', ''] },
    { player_id: 2, player_label: 'Player 2', praise: 'Solid net play', improve: 'Move your feet' },
  ],
  player_photos: { 'Player 1': 'AAAA', 'Player 2': 'BBBB' },
  tips: [{ contact_id: 't1', timestamp_s: 5, tip: 'Nice recovery', player_label: 'Player 1' }],
})
assert.deepEqual(withTakeaways.generalFeedback[0].takeaways, ['Great footwork', 'Watch paddle prep'])
assert.equal(withTakeaways.generalFeedback[0].summary, 'Strong session overall.')
assert.equal(withTakeaways.generalFeedback[0].photo, 'data:image/jpeg;base64,AAAA')
assert.deepEqual(withTakeaways.generalFeedback[1].takeaways, ['Solid net play', 'Move your feet'])
assert.equal(withTakeaways.generalFeedback[1].summary, '')
assert.equal(withTakeaways.timestampFeedback[0].playerPhoto, 'data:image/jpeg;base64,AAAA')

const failedAnalysis = normalizeAnalysisPreparationState({
  jobs: [{ kind: 'contacts', status: 'unexpected' }],
})
assert.equal(failedAnalysis.status, 'failed')
assert.ok(failedAnalysis.error)

// Rally-only playback: segments are second-based, padded 0.75s, merged when
// overlapping, and skip resolution jumps gaps / stops after the last rally.
const segments = buildRallySegments([
  { startFrame: 300, endFrame: 600 },   // 10s–20s
  { startFrame: 630, endFrame: 900 },   // 21s–30s — padded spans touch the first rally's, so they merge
  { startFrame: 3000, endFrame: 3300 }, // 100s–110s
  { startFrame: 'bad', endFrame: 3600 },
], 30)
assert.equal(segments.length, 2)
assert.equal(segments[0].startSeconds, 9.25)
assert.equal(segments[0].endSeconds, 30.75)
assert.equal(segments[1].startSeconds, 99.25)
assert.equal(resolveRallySkipTarget(segments, 2), 9.25)       // before first rally -> jump in
assert.equal(resolveRallySkipTarget(segments, 15), null)      // inside a rally -> play on
assert.equal(resolveRallySkipTarget(segments, 50), 99.25)     // dead time -> next rally
assert.equal(resolveRallySkipTarget(segments, 120), 'end')    // past last rally -> stop
assert.equal(resolveRallySkipTarget([], 50), null)            // no segments -> never touch playback

// Refined segments override coarse Pass 1 spans with zero extra padding and preserve splits.
const refinedSegments = buildRallySegments([
  {
    startFrame: 1797,
    endFrame: 3684,
    refinedSegments: [
      { start_frame: 1875, end_frame: 2555 },
      { start_frame: 2854, end_frame: 3306 },
    ],
  },
], 30)
assert.equal(refinedSegments.length, 2)
assert.equal(refinedSegments[0].startSeconds, 62.5)
assert.equal(refinedSegments[0].endSeconds, 2555 / 30)
assert.equal(refinedSegments[1].startSeconds, 2854 / 30)
assert.equal(refinedSegments[1].endSeconds, 110.2)
assert.equal(findActiveRallySegment(refinedSegments, 60), null)
assert.deepEqual(findActiveRallySegment(refinedSegments, 70), refinedSegments[0])
assert.equal(findActiveRallySegment(refinedSegments, 90), null)
assert.deepEqual(findActiveRallySegment(refinedSegments, 100), refinedSegments[1])
assert.equal(findActiveRallySegment(refinedSegments, 120), null)

// Analysis countdown: heuristic total clamped to [90, 300], remaining floors at 10.
assert.equal(estimateAnalysisTotalSeconds(0), 90)
assert.equal(estimateAnalysisTotalSeconds(4), 120)
assert.equal(estimateAnalysisTotalSeconds(100), 300)
assert.equal(remainingAnalysisSeconds(120, 30), 90)
assert.equal(remainingAnalysisSeconds(120, 500), 10)
assert.equal(remainingAnalysisSeconds(null, 30), null)

// Rally attribution & seek clamping:
assert.equal(formatTimestampLabel(101.57), '1:42')
assert.equal(formatTimestampLabel(5.0), '0:05')
assert.equal(matchTipToRallySegment(refinedSegments, 70).rallyNumber, 1)
assert.equal(matchTipToRallySegment(refinedSegments, 100.9).rallyNumber, 2)
assert.equal(matchTipToRallySegment(refinedSegments, 90), null)
assert.equal(matchTipToRallySegment(refinedSegments, 110.5, 0.6).rallyNumber, 2)
// Near start of rally (62.8 -> rawSeek 61.8) clamps into segment start (62.5) when segments provided:
const nearRallyStart = { timeline: 'source', sourceTimestampSeconds: 62.8 }
assert.equal(resolveFeedbackSeekSeconds(nearRallyStart, 'source'), 61.8)
assert.equal(resolveFeedbackSeekSeconds(nearRallyStart, 'source', refinedSegments), 62.5)

// ball_end_frame maps to clamped ballEndSeconds (defaults to endSeconds when omitted):
const withBallEnd = buildRallySegments([
  {
    startFrame: 0,
    endFrame: 367,
    refinedSegments: [
      { start_frame: 18, end_frame: 255, ball_end_frame: 245 },
      { start_frame: 792, end_frame: 1148 },
    ],
  },
], 30)
assert.equal(withBallEnd[0].endSeconds, 255 / 30)
assert.equal(withBallEnd[0].ballEndSeconds, 245 / 30)
assert.equal(withBallEnd[1].ballEndSeconds, 1148 / 30)
// Playback padding/merge must never turn the dead gap into a live-ball span.
assert.deepEqual(segments[0].ballSpans, [
  { startFrame: 300, endFrame: 600 }, { startFrame: 630, endFrame: 900 },
])
assert.deepEqual(withBallEnd[0].ballSpans, [{ startFrame: 18, endFrame: 245 }])
const flightOnly = buildRallySegments([{ refinedSegments: [{ start_frame: 18, end_frame: 255,
  ball_end_frame: 245, player_end_frame: 250, trajectory_end_frame: 220 }] }],30)
assert.deepEqual(flightOnly[0].ballSpans, [{ startFrame: 18, endFrame: 220 }])
assert.deepEqual(flightOnly[0].playerSpans, [{ startFrame: 18, endFrame: 250 }])
assert.equal(flightOnly[0].endSeconds,255/30, 'stopping flight cannot shorten playback')
for (const terminal of [null, 'invalid', 999]) {
  const segment=buildRallySegments([{ refinedSegments: [{ start_frame:18,end_frame:255,
    ball_end_frame:245,trajectory_end_frame:terminal }] }],30)[0]
  assert.equal(segment.ballSpans[0].endFrame,245)
}
const overlappingPlayback = buildRallySegments([{ refinedSegments: [
  { start_frame: 100, end_frame: 200, ball_end_frame: 170 },
  { start_frame: 190, end_frame: 300, ball_end_frame: 280 },
] }], 30)
assert.equal(overlappingPlayback.length, 1)
assert.deepEqual(overlappingPlayback[0].ballSpans, [{ startFrame: 100, endFrame: 170 }, { startFrame: 190, endFrame: 280 }])
assert.equal(buildRallySegments([{ refinedSegments: [{ start_frame: 100, end_frame: 200, ball_end_frame: null }] }], 30)[0].ballEndSeconds, 200 / 30)
assert.deepEqual(buildRallySegments([{ refinedSegments: [
  { start_frame: 100, end_frame: 200, ball_end_frame: 150, player_end_frame: 180 },
  { start_frame: 190, end_frame: 300, ball_end_frame: 280 },
] }], 30)[0].playerSpans, [{ startFrame: 100, endFrame: 180 }, { startFrame: 190, endFrame: 300 }])

// Repeating-decimal rally starts quantized slightly early stay inside segment (no infinite seek loop):
assert.deepEqual(findActiveRallySegment(refinedSegments, 95.13), refinedSegments[1]) // 2854/30 = 95.1333
assert.deepEqual(findActiveRallySegment(refinedSegments, 95.09), refinedSegments[1]) // within EPS=0.08s
assert.equal(resolveRallySkipTarget(refinedSegments, 95.13), null)
assert.equal(resolveRallySkipTarget(refinedSegments, 95.09), null)
assert.equal(resolveRallySkipTarget(refinedSegments, 95.0), 2854 / 30) // genuine dead time skips

// Match summary formatter & normalizer fixtures (X.13):
assert.equal(formatMatchDurationVi(null), '—')
assert.equal(formatMatchDurationVi(0), '—')
assert.equal(formatMatchDurationVi(45.2), '45 giây')
assert.equal(formatMatchDurationVi(180.7), '3 phút 01 giây')
assert.equal(formatMatchDurationVi(420), '7 phút')

const fullSummary = normalizeMatchSummary({
  video_id: 'v1',
  team_a: { label: 'Đội A', side: 'far', players: ['P3', 'P4'], score: 5 },
  team_b: { label: 'Đội B', side: 'near', players: ['P1', 'P2'], score: 3 },
  total_rallies: 8,
  determined_rallies: 8,
  total_shots: 42,
  avg_shots_per_rally: 5.2,
  longest_rally_shots: 14,
  duration_seconds: 180.7,
  primary_player_id: 3,
  primary_player_label: 'P3',
  primary_player_distance_m: 70.3,
  forward_pressure_pct: 64,
  finishing_ability_pct: 68,
})
assert.equal(fullSummary.statusLabel, 'CHƯA ĐỦ DỮ LIỆU')
assert.equal(fullSummary.teamA.score, null)
assert.equal(fullSummary.teamB.score, null)
assert.deepEqual(fullSummary.teamA.players, ['P3', 'P4'])
assert.equal(fullSummary.totalRallies, 8)
assert.equal(fullSummary.totalShots, null)
assert.equal(fullSummary.avgShotsPerRally, null)
assert.equal(fullSummary.longestRallyShots, null)
assert.equal(fullSummary.primaryPlayerDistanceMeters, null)
assert.equal(fullSummary.forwardPressurePct, null)
assert.equal(fullSummary.finishingAbilityPct, null)

const supportedSummary = normalizeMatchSummary({ total_rallies:24, determined_rallies:2,
  total_shots:131, primary_player_distance_m:190,
  team_a:{score:1},team_b:{score:1},longest_segment_seconds:23.3,
  metric_quality:{version:1,status:'needs_review',shots:{status:'unknown'},
    distance:{status:'unknown'},outcomes:{status:'partial'}} })
assert.equal(supportedSummary.teamA.score,1)
assert.equal(supportedSummary.determinedRallies,2)
assert.equal(supportedSummary.totalShots,null)
assert.equal(supportedSummary.primaryPlayerDistanceMeters,null)
assert.equal(supportedSummary.longestSegmentSeconds,23.3)

const fallbackSummary = normalizeMatchSummary(null, { totalRallies: 2, durationSeconds: 428.9 })
assert.equal(fallbackSummary.totalRallies, 2)
assert.equal(fallbackSummary.durationSeconds, 428.9)
assert.equal(fallbackSummary.teamA.score, null)
assert.equal(fallbackSummary.teamB.score, null)
assert.equal(fallbackSummary.finishingAbilityPct, null)

// Studio helpers fixtures (X.14):
assert.equal(computeCompositeScore({ forwardPressurePct: 64, finishingAbilityPct: 68 }), null)
assert.equal(computeCompositeScore({ forwardPressurePct: 45, finishingAbilityPct: null }), null)
assert.equal(computeCompositeScore({ forwardPressurePct: null, finishingAbilityPct: null }), null)

const zoneAgg = summarizeShotZones({
  shot_counts: {
    1: { left: { kitchen: { serve: 0, non_serve: 6 }, midcourt: { serve: 0, non_serve: 2 } } },
    3: { right: { backcourt: { serve: 1, non_serve: 1 } } },
  },
})
assert.deepEqual(zoneAgg, {
  kitchen: 6, midcourt: 2, backcourt: 2, total: 10,
  kitchenPct: 60, midcourtPct: 20, backcourtPct: 20,
})

const chartSeries = buildRallyChartSeries(
  [{ startSeconds: 0.6, endSeconds: 8.5 }, { startSeconds: 26.4, endSeconds: 38.3 }],
  { rallies: { r1: { start_frame: 18, end_frame: 255, forward_momentum: { 1: [{ velocity_y: -1.5 }, { velocity_y: 0.5 }] } } } },
  30,
)
assert.equal(chartSeries.length, 2)
assert.equal(chartSeries[0].label, 'Pha 1')
assert.equal(chartSeries[0].durationSeconds, 7.9)
assert.equal(chartSeries[0].avgVelocity, 1)

const courtRows = buildPlayerCourtRows({
  teamA: { label: 'Đội A', players: ['P3', 'P4'] },
  teamB: { label: 'Đội B', players: ['P1', 'P2'] },
  playerDistancesMeters: { P1: 55.6, P3: 70.3 },
})
assert.equal(courtRows[0].label, 'P3')
assert.equal(courtRows[0].side, 'far')
assert.equal(courtRows[0].sharePct, 100)
assert.equal(courtRows[1].label, 'P1')
assert.equal(courtRows[1].side, 'near')

assert.equal(translateCategoryVi('footwork'), 'Bộ chân & Di chuyển')
assert.equal(formatPreciseTime(3.42), '00:03.42')

// P1–P4 confirmation state (X.23): a pending anchor is what blocks Pass 1,
// an unconfirmed/absent row is the legacy path, and malformed player rows
// must not leak into the drawing UI.
assert.deepEqual(normalizePlayerIdentityState({ status: 'unconfirmed', players: [] }), {
  status: 'unconfirmed', needsConfirmation: false, referenceFrame: null, players: [],
})
const pendingIdentity = normalizePlayerIdentityState({ status: 'pending', updated_at: 1 })
assert.equal(pendingIdentity.needsConfirmation, true)
assert.equal(pendingIdentity.status, 'pending')
const confirmedIdentity = normalizePlayerIdentityState({
  status: 'confirmed',
  reference_frame: 120,
  players: [
    { player_id: 1, box: [0.1, 0.2, 0.2, 0.9] },
    { player_id: '2', box: [0.3, 0.2, 0.4, 0.9] },
    { player_id: 3, box: [0.1, 0.2] },              // malformed -> dropped
    { player_id: 9, box: [0.5, 0.2, 0.6, 0.9] },    // outside 1..4 is kept as-is; backend validates
  ],
})
assert.deepEqual(confirmedIdentity.players.map((p) => p.playerId), [1, 2, 9])
assert.deepEqual(confirmedIdentity.players[0].box, [0.1, 0.2, 0.2, 0.9])
assert.equal(confirmedIdentity.referenceFrame, 120)
assert.equal(confirmedIdentity.needsConfirmation, false)
assert.equal(normalizePlayerIdentityState({ status: 'mystery' }).status, 'unconfirmed')
assert.equal(normalizePlayerIdentityState(null).status, 'unconfirmed')

console.log('PickleIQ integration fixtures passed')
