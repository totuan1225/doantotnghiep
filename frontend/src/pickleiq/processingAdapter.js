import { api } from '../api.js'

// confirmPlayers=true (legacy manual clients): the backend stores a 'pending'
// identity-confirmation row and does NOT queue Pass 1, so the caller must run
// the P1–P4 confirmation step (confirmPlayerIdentities + queueFirstPass) before
// any pass runs. The legacy /testing flow leaves it false and keeps the old
// upload-and-go behaviour untouched.
export async function startPickleIQAnalysis({ file, gameType, analysisType, onProgress, signal, confirmPlayers = false, automaticPlayers = false }) {
  const video = await api.uploadVideo(file, gameType, onProgress, { signal, confirmPlayers, automaticPlayers })
  await api.updateVideo(video.id, {
    coaching_focus: analysisType,
  }, { signal })
  return video
}

// ------------------------------------------------------------------
// Pre-analysis P1–P4 confirmation (X.23). The anchor is immutable once saved:
// the backend refuses to overwrite it after analysis results exist, so the
// only retry that can happen is re-queueing Pass 1 itself.

export function normalizePlayerIdentityState(raw) {
  const safe = raw && typeof raw === 'object' ? raw : {}
  const status = ['pending', 'confirmed', 'unconfirmed'].includes(safe.status) ? safe.status : 'unconfirmed'
  return {
    status,
    needsConfirmation: status === 'pending',
    referenceFrame: Number.isFinite(Number(safe.reference_frame)) ? Number(safe.reference_frame) : null,
    players: safeArray(safe.players)
      .filter((p) => p && Number.isFinite(Number(p.player_id)) && Array.isArray(p.box) && p.box.length === 4)
      .map((p) => ({ playerId: Number(p.player_id), box: p.box.map(Number) })),
  }
}

export async function getPlayerIdentityState(videoId, signal) {
  return normalizePlayerIdentityState(await api.getPlayerIdentities(videoId, { signal }))
}

export async function confirmPlayerIdentities(videoId, { referenceFrame, matchType, players }) {
  const saved = await api.confirmPlayerIdentities(videoId, {
    reference_frame: referenceFrame,
    match_type: matchType,
    players: safeArray(players).map((p) => ({ player_id: p.playerId, box: p.box })),
  })
  return normalizePlayerIdentityState(saved)
}

// Only the first queue can ever be requested here: once Pass 1 has any job
// row, a repeat call is a no-op rather than a reprocess. The confirmation
// API refuses to overwrite the anchor once results exist, so queueing again
// after that would only re-run Pass 1 pointlessly.
export async function queueFirstPass(videoId, signal) {
  const video = await api.getVideo(videoId, { signal })
  if (safeArray(video?.jobs).some((job) => job?.kind === 'pass1')) {
    return { alreadyQueued: true, jobId: latestJob(video.jobs, 'pass1')?.id || null }
  }
  const queued = await api.reprocess(videoId, 'pass1')
  return { alreadyQueued: false, jobId: queued?.job_id || null }
}

// Studio resume after a reload: a pending clip must go back to the identity
// step, never straight into Pass 1 polling (there is no job to poll yet).
export async function resumeIdentityState(videoId, signal) {
  const [video, identity] = await Promise.all([
    api.getVideo(videoId, { signal }),
    getPlayerIdentityState(videoId, signal),
  ])
  return { video, identity }
}

const ACTIVE_STATUSES = new Set(['queued', 'running'])

function latestJob(jobs, kind) {
  return (jobs || [])
    .filter((job) => job.kind === kind)
    .sort((a, b) => (b.created_at || 0) - (a.created_at || 0))[0] || null
}

function normalizeProgress(job) {
  if (job?.status === 'done') return 1
  if (!ACTIVE_STATUSES.has(job?.status)) return null
  const value = Number(job.progress)
  return Number.isFinite(value) ? Math.min(Math.max(value, 0), 1) : null
}

function normalizeJobStatus(job) {
  const status = job?.status || 'queued'
  return ['queued', 'running', 'done', 'error', 'cancelled'].includes(status) ? status : 'unknown'
}

function safeArray(value) { return Array.isArray(value) ? value : [] }

export function normalizePass1ProcessingState(video, rallies) {
  const job = latestJob(video.jobs, 'pass1')
  const status = normalizeJobStatus(job)
  const retainedRallies = safeArray(rallies?.pass1)
    .filter((rally) => rally && Number.isFinite(Number(rally.start_frame))
      && Number.isFinite(Number(rally.end_frame)))
    .map((rally) => ({
      ...rally,
      id: rally.id || `${rally.start_frame}:${rally.end_frame}`,
    }))

  const fps = Number(video?.fps) > 0 ? Number(video.fps) : 30
  return {
    jobId: job?.id || null,
    status,
    progress: normalizeProgress(job),
    message: job?.message || '',
    previewUrl: null,
    previewKind: 'original-local',
    retainedRallies,
    fps,
    durationSeconds: Number(video?.frame_count) > 0 ? Number(video.frame_count) / fps : null,
    error: status === 'error' || status === 'cancelled'
      ? job?.message || `Pass 1 ${status}.`
      : status === 'unknown' ? 'Pass 1 returned an unknown processing status.' : null,
  }
}

export async function getPass1ProcessingState(videoId, signal) {
  let video = await api.getVideo(videoId, { signal })

  if (video.s3_key && video.run_processing === false) {
    await api.pollCloudWindows(videoId)
    await api.syncFromCloud(videoId)
    video = await api.getVideo(videoId, { signal })
  }

  const rallies = await api.getRallies(videoId, { signal })
  return normalizePass1ProcessingState(video, rallies)
}

export async function retryPass1Processing(videoId) {
  return api.reprocess(videoId, 'pass1')
}

// Pass 2 is never auto-chained after Pass 1 (see pipeline.start_processing) —
// someone has to review Pass 1's candidates and explicitly queue Pass 2 for
// the ones to keep (the internal dev tool's Coaching Selections step does
// this; PickleIQ's RallyReviewScreen is the consumer-facing equivalent).
// keptRallyIds are rally_labels ids the user chose to keep; drawnRanges are
// user-marked {start_frame, end_frame} spans Pass 1 missed. Safe to call more
// than once for the same video (e.g. a retry after a network error): skips
// creating selections again if any already exist, and treats "no pending
// selections to process" as success rather than an error.
export async function submitRallySelections(videoId, { keptRallyIds = [], drawnRanges = [] } = {}) {
  const items = [
    ...safeArray(keptRallyIds).filter(Boolean).map((id) => ({ source: 'pass1_accepted', rally_label_id: id })),
    ...safeArray(drawnRanges).map((r) => ({ source: 'user_drawn', start_frame: r.start_frame, end_frame: r.end_frame })),
  ]
  if (!items.length) throw new Error('Select at least one rally before continuing.')
  const existing = await api.listSelections(videoId).catch(() => ({ selections: [] }))
  if (!(existing.selections || []).length) {
    await api.createSelections(videoId, items)
  }
  try {
    await api.processSelections(videoId)
  } catch (error) {
    if (!/no pending selections/i.test(error.message || '')) throw error
  }
}

function normalizeDecision(verdict) {
  if (verdict === 'rally') return 'kept'
  if (verdict === 'rejected') return 'rejected'
  return 'unknown'
}

function normalizePass2Sections(pass1Rallies, windows) {
  const classified = new Map(safeArray(windows).map((window) => [
    `${window.pass1_start_frame}:${window.pass1_end_frame}`,
    window,
  ]))

  const candidates = safeArray(pass1Rallies).map((rally) => {
    const window = classified.get(`${rally.start_frame}:${rally.end_frame}`)
    return {
      id: rally.id || `${rally.start_frame}:${rally.end_frame}`,
      startFrame: rally.start_frame,
      endFrame: rally.end_frame,
      decision: normalizeDecision(window?.ai_verdict),
      rejectionReason: window?.rejection_reason || null,
      refinedSegments: window?.segments || [],
    }
  })

  for (const window of safeArray(windows)) {
    const key = `${window.pass1_start_frame}:${window.pass1_end_frame}`
    if (!candidates.some((section) => `${section.startFrame}:${section.endFrame}` === key)) {
      candidates.push({
        id: key,
        startFrame: window.pass1_start_frame,
        endFrame: window.pass1_end_frame,
        decision: normalizeDecision(window.ai_verdict),
        rejectionReason: window.rejection_reason || null,
        refinedSegments: window.segments || [],
      })
    }
  }

  return candidates.filter((item) => Number.isFinite(Number(item.startFrame))
    && Number.isFinite(Number(item.endFrame)))
    .sort((a, b) => Number(a.startFrame) - Number(b.startFrame))
}

export function normalizePass2ProcessingState(video, rallies, refined, pass1Result) {
  const job = latestJob(video.jobs, 'pass2')
  const status = normalizeJobStatus(job)
  const sections = normalizePass2Sections(
    pass1Result?.retainedRallies || safeArray(rallies?.pass1),
    safeArray(refined?.windows),
  )
  const keptSections = sections.filter((section) => section.decision === 'kept')
  const rejectedSections = sections.filter((section) => section.decision === 'rejected')
  const unknownSections = sections.filter((section) => section.decision === 'unknown')
  const partial = Boolean(refined.partial)
  const incompleteError = status === 'done' && !partial && unknownSections.length > 0
    ? 'Pass 2 finished, but some rally classifications were unavailable.'
    : null

  return {
    jobId: job?.id || null,
    status,
    progress: normalizeProgress(job),
    message: job?.message || '',
    previewUrl: pass1Result?.previewUrl || null,
    previewKind: pass1Result?.previewUrl ? 'pass1-output' : 'original-local',
    sections,
    keptSections,
    rejectedSections,
    excludedSegments: safeArray(refined?.excluded_rallies),
    unknownSections,
    classificationComplete: !partial && unknownSections.length === 0,
    finalVideoUrl: null,
    fps: video.fps || pass1Result?.fps || 30,
    durationSeconds: Number(video?.frame_count) > 0
      ? Number(video.frame_count) / (Number(video.fps) > 0 ? Number(video.fps) : 30)
      : pass1Result?.durationSeconds || null,
    partial,
    error: (typeof refined?.error === 'string' ? refined.error : null) || (status === 'error' || status === 'cancelled'
      ? job?.message || `Pass 2 ${status}.`
      : status === 'unknown' ? 'Pass 2 returned an unknown processing status.' : incompleteError),
  }
}

export async function getPass2ProcessingState(videoId, pass1Result, signal) {
  let video = await api.getVideo(videoId, { signal })

  if (video.s3_key && video.run_processing === false) {
    await api.pollCloudWindows(videoId)
    await api.syncFromCloud(videoId)
    video = await api.getVideo(videoId, { signal })
  }

  const [rallies, refined] = await Promise.all([
    api.getRallies(videoId, { signal }),
    api.getRefined(videoId, 0, { signal }),
  ])
  return normalizePass2ProcessingState(video, rallies, refined, pass1Result)
}

export async function retryPass2Processing(videoId) {
  return api.reprocess(videoId, 'pass2')
}

function normalizeAnalysisStatus(status) {
  if (status === 'queued') return 'queued'
  if (status === 'running') return 'processing'
  if (status === 'done') return 'ready'
  if (status === 'error' || status === 'cancelled') return 'failed'
  return 'failed'
}

export function normalizeAnalysisPreparationState(video) {
  const job = latestJob(video.jobs, 'contacts')
  const status = normalizeAnalysisStatus(job?.status)
  return {
    jobId: job?.id || null,
    status,
    progress: normalizeProgress(job),
    message: job?.message || '',
    estimatedSecondsRemaining: null,
    error: status === 'failed' ? job?.message || 'Player preparation failed.' : null,
  }
}

export async function getAnalysisPreparationState(videoId, signal) {
  let video = await api.getVideo(videoId, { signal })
  if (video.s3_key && video.run_processing === false) {
    await api.pollCloudWindows(videoId)
    await api.syncFromCloud(videoId)
    video = await api.getVideo(videoId, { signal })
  }
  return normalizeAnalysisPreparationState(video)
}

export function formatTimestampLabel(seconds) {
  const safeSeconds = Math.max(0, Math.round(Number(seconds) || 0))
  const minutes = Math.floor(safeSeconds / 60)
  const remainder = safeSeconds % 60
  return `${minutes}:${String(remainder).padStart(2, '0')}`
}

export function formatMatchDurationVi(seconds) {
  const num = Number(seconds)
  if (!Number.isFinite(num) || num <= 0) return '—'
  const rounded = Math.round(num)
  if (rounded < 60) return `${rounded} giây`
  const mins = Math.floor(rounded / 60)
  const rem = rounded % 60
  return rem === 0 ? `${mins} phút` : `${mins} phút ${String(rem).padStart(2, '0')} giây`
}

function toFiniteOrNull(value) {
  if (value === null || value === undefined || value === '') return null
  const num = Number(value)
  return Number.isFinite(num) ? num : null
}

function normalizeTeamSummary(rawTeam, defaultLabel, defaultSide) {
  const players = safeArray(rawTeam?.players).filter((p) => typeof p === 'string' && p)
  return {
    label: rawTeam?.label || defaultLabel,
    side: rawTeam?.side || defaultSide,
    players,
    score: toFiniteOrNull(rawTeam?.score),
  }
}

export function normalizeMatchSummary(raw, fallback = {}) {
  const safe = raw && typeof raw === 'object' ? raw : {}
  const quality = safe.metric_quality?.version === 1 ? safe.metric_quality : null
  const knownShots = ['verified', 'estimated'].includes(quality?.shots?.status)
  const knownDistance = ['measured', 'estimated'].includes(quality?.distance?.status)
  const knownOutcomes = ['supported', 'partial'].includes(quality?.outcomes?.status)
  const fallbackRallies = toFiniteOrNull(fallback?.totalRallies)
  const fallbackDuration = toFiniteOrNull(fallback?.durationSeconds)
  const totalRallies = toFiniteOrNull(safe.total_rallies) ?? fallbackRallies ?? 0
  const determinedRallies = knownOutcomes ? (toFiniteOrNull(safe.determined_rallies) ?? 0) : 0
  const totalShots = knownShots ? toFiniteOrNull(safe.total_shots) : null
  const avgShotsPerRally = knownShots ? toFiniteOrNull(safe.avg_shots_per_rally) : null
  const longestRallyShots = knownShots ? toFiniteOrNull(safe.longest_rally_shots) : null
  const rawDuration = toFiniteOrNull(safe.duration_seconds)
  const durationSeconds = (rawDuration !== null && rawDuration > 0) ? rawDuration : fallbackDuration

  return {
    videoId: safe.video_id || null,
    statusLabel: quality?.status === 'verified' ? 'ĐÃ XÁC MINH' : 'CHƯA ĐỦ DỮ LIỆU',
    metricQuality: quality,
    scoreKind: safe.score_kind || 'unknown',
    matchType: safe.match_type || null,
    rallyMetrics: safeArray(safe.rally_metrics),
    outcomeEvidence: safeArray(safe.outcome_evidence),
    rallyCoverage: safe.rally_coverage && typeof safe.rally_coverage === 'object'
      ? safe.rally_coverage : null,
    pickleballScore: safe.pickleball_score && typeof safe.pickleball_score === 'object'
      ? safe.pickleball_score : null,
    teamA: normalizeTeamSummary({ ...safe.team_a, score: knownOutcomes ? safe.team_a?.score : null }, 'Đội A', 'far'),
    teamB: normalizeTeamSummary({ ...safe.team_b, score: knownOutcomes ? safe.team_b?.score : null }, 'Đội B', 'near'),
    switchedSides: Boolean(safe.switched_sides),
    totalRallies,
    determinedRallies,
    totalShots,
    avgShotsPerRally,
    longestRallyShots,
    longestSegmentSeconds: toFiniteOrNull(safe.longest_segment_seconds),
    durationSeconds,
    activeDurationSeconds: toFiniteOrNull(safe.active_duration_seconds),
    primaryPlayerId: knownDistance ? toFiniteOrNull(safe.primary_player_id) : null,
    primaryPlayerLabel: knownDistance && typeof safe.primary_player_label === 'string' ? safe.primary_player_label : null,
    primaryPlayerDistanceMeters: knownDistance ? toFiniteOrNull(safe.primary_player_distance_m) : null,
    playerDistancesMeters: knownDistance && safe.player_distances_m && typeof safe.player_distances_m === 'object'
      ? Object.fromEntries(
          Object.entries(safe.player_distances_m)
            .filter(([, v]) => toFiniteOrNull(v) !== null)
            .map(([k, v]) => [k, Number(v)]),
        )
      : {},
    forwardPressurePct: null,
    finishingAbilityPct: null,
  }
}

const timestampLabel = formatTimestampLabel

export function normalizeAnalysisResult(report, finalVideoUrl = null) {
  const safeReport = report && typeof report === 'object' ? report : {}
  // {player_label: jpeg_b64} -> {player_label: "data:image/jpeg;base64,..."}
  // once here, so every consumer just drops it straight into an <img src>.
  const playerPhotos = Object.fromEntries(
    Object.entries(safeReport.player_photos || {})
      .filter(([, b64]) => typeof b64 === 'string' && b64)
      .map(([label, b64]) => [label, `data:image/jpeg;base64,${b64}`]))

  const generalEntries = safeArray(safeReport.general_feedback).length
    ? safeArray(safeReport.general_feedback)
    : safeArray(safeReport.player_themes).map((entry) => ({ ...entry, theme: entry?.theme || '' }))
  const generalFeedback = generalEntries.filter((entry) => entry && typeof entry === 'object').map((entry, index) => {
    const playerLabel = entry.player_label || `Player ${index + 1}`
    // Legacy shape (older cached reports, pre-Key-Takeaways): {praise,
    // improve} instead of {summary, takeaways} — degrade rather than show
    // nothing, same fallback the backend applies on its own legacy rows.
    const takeaways = safeArray(entry.takeaways).length
      ? safeArray(entry.takeaways).filter(Boolean)
      : [entry.praise, entry.improve].filter(Boolean)
    return {
      id: `general-${entry.player_id ?? index}`,
      playerId: entry.player_id ?? null,
      playerLabel,
      photo: playerPhotos[playerLabel] || null,
      summary: entry.summary || entry.theme || '',
      takeaways,
    }
  })
  const tipIdCounts = new Map()
  const timestampFeedback = safeArray(safeReport.tips)
    .filter((tip) => tip && typeof tip === 'object' && tip.timestamp_s !== null
      && tip.timestamp_s !== '' && Number.isFinite(Number(tip.timestamp_s)))
    .map((tip, index) => {
      const sourceTimestampSeconds = Math.max(0, Number(tip.timestamp_s))
      const displayLabel = timestampLabel(sourceTimestampSeconds)
      const baseId = String(tip.contact_id || `tip-${index}`)
      const occurrence = tipIdCounts.get(baseId) || 0
      tipIdCounts.set(baseId, occurrence + 1)
      const playerLabel = tip.player_label || null
      return {
        id: occurrence ? `${baseId}-${occurrence + 1}` : baseId,
        timestampSeconds: sourceTimestampSeconds,
        timestampLabel: displayLabel,
        displayLabel,
        displayTimestampSeconds: null,
        sourceTimestampSeconds,
        timeline: 'source',
        feedback: tip.tip || '',
        category: tip.category || null,
        tone: tip.tone || null,
        playerId: tip.player_id ?? null,
        playerLabel,
        playerPhoto: playerLabel ? playerPhotos[playerLabel] || null : null,
      }
    })
    .sort((a, b) => a.sourceTimestampSeconds - b.sourceTimestampSeconds)
  return {
    status: 'completed',
    progress: 1,
    estimatedSecondsRemaining: null,
    finalVideoUrl,
    finalVideoTimeline: null,
    generalFeedback,
    timestampFeedback,
    playerPhotos,
    resultId: safeReport.video_id || null,
    focus: safeReport.focus || null,
    players: safeArray(safeReport.players),
    rawReport: safeReport,
    error: null,
  }
}

export async function generatePlayerAnalysis(videoId, finalVideoUrl, signal) {
  try {
    const report = await api.generateCoachingReport(videoId, { signal })
    return normalizeAnalysisResult(report, finalVideoUrl)
  } catch (generationError) {
    if (generationError.name === 'AbortError') throw generationError
    const cached = await api.getCoachingReport(videoId, { signal }).catch(() => null)
    if (cached?.report) return normalizeAnalysisResult(cached.report, finalVideoUrl)
    throw generationError
  }
}

// ------------------------------------------------------------------
// Home page "Past Clips" — browse every video this user has ever uploaded
// and jump straight back into it, without losing your place if you clicked
// off mid-pipeline. Four states per clip: 'ready' (has a coaching report —
// jump to results), 'needs-review' (Pass 1 finished but nobody ever
// submitted rally selections for it — e.g. the tab was closed/refreshed
// mid-review, so Pass 2 never got queued and never will on its own; jump
// back into RallyReviewScreen), 'processing' (still mid-pipeline — clicking
// it resumes the exact screen it's currently on; resumeStage says which:
// 'pass1' | 'pass2' | 'analysis', see selectPastClip). Each video costs a
// couple of extra requests (report, and for non-ready ones, jobs +
// selections) since none of that rides along with /videos; fine at the
// scale of one user's own history.
export async function resumeAutomaticProcessing(videoId, signal) {
  return api.startAutomatic(videoId, { signal })
}

export async function listPastClips() {
  const videos = await api.listVideos().catch(() => [])
  const withStatus = await Promise.all(safeArray(videos).map(async (v) => {
    const fps = Number(v.fps) > 0 ? Number(v.fps) : 30
    const durationSeconds = Number(v.frame_count) > 0 ? Number(v.frame_count) / fps : null
    const base = {
      id: v.id,
      filename: v.filename || v.id,
      uploadedAt: Number(v.uploaded_at) || 0,
      matchType: v.match_type || null,
      durationSeconds,
    }
    const reportResp = await api.getCoachingReport(v.id).catch(() => null)
    if (reportResp?.report) {
      return { ...base, status: 'ready', ready: true, statusLabel: 'Feedback ready' }
    }
    const [videoDetail, selectionsResp] = await Promise.all([
      api.getVideo(v.id).catch(() => null),
      api.listSelections(v.id).catch(() => null),
    ])
    const jobs = videoDetail?.jobs || []
    const pass1Job = jobs.find((job) => job.kind === 'pass1')
    if (!pass1Job && !jobs.length) {
      return { ...base, status: 'needs-start', ready: true, resumeStage: 'pass1', statusLabel: 'Tiếp tục tự động' }
    }
    const hasSelections = safeArray(selectionsResp?.selections).length > 0
    const needsReview = pass1Job?.status === 'done' && !hasSelections
    if (needsReview) {
      return { ...base, status: 'needs-review', ready: true, statusLabel: 'Needs review' }
    }
    // Pipeline stage this clip is currently sitting at, so re-clicking it
    // lands on the same screen it was on rather than a dead "still
    // processing" row — light heuristic from jobs already fetched above
    // (no extra requests); selectPastClip double-checks Pass 2's actual
    // classification state before committing to 'analysis', since job
    // status alone can't see whether classification really finished.
    const pass2Job = jobs.find((job) => job.kind === 'pass2')
    const resumeStage = pass1Job?.status !== 'done' ? 'pass1'
      : pass2Job?.status !== 'done' ? 'pass2' : 'analysis'
    return { ...base, status: 'processing', ready: true, resumeStage, statusLabel: 'Still processing' }
  }))
  return withStatus.sort((a, b) => b.uploadedAt - a.uploadedAt)
}

// Reconstructs a RallyReviewScreen-ready pass1Result for a clip whose Pass 1
// finished but was never reviewed (see listPastClips' 'needs-review'
// status) — same shape Pass1Screen hands off on live completion, plus a
// previewUrl (api.streamUrl) since there's no local File object to fall
// back on. That previewUrl rides along through pass1Result into
// Pass2Screen/AnalysisScreen too (they already read pass1Result.previewUrl
// the same way Pass1Screen does), so video playback keeps working for the
// rest of the pipeline without any further wiring. Returns null if Pass 1
// somehow isn't actually done/has no rallies after all (caller should
// treat that as "nothing to resume").
export async function resumeReviewState(videoId) {
  const pass1State = await getPass1ProcessingState(videoId)
  if (pass1State.status !== 'done' || !pass1State.retainedRallies.length) return null
  return { ...pass1State, previewUrl: api.streamUrl(videoId) }
}

// Reconstructs a ResultsScreen-ready {analysisResult, pass2Result} pair for
// a PAST clip directly from its id — no local File object, no live
// upload/pass1/pass2 session needed. Video playback uses api.streamUrl
// (works for any video regardless of session) rather than previewUrl/
// localFile, which only exist during the tab that did the actual upload.
// Returns null if this clip has no report yet (caller should keep it
// non-clickable in the list rather than calling this at all, but this is
// the authoritative check).
export async function loadClipResults(videoId) {
  const reportResp = await api.getCoachingReport(videoId).catch(() => null)
  if (!reportResp?.report) return null
  const streamUrl = api.streamUrl(videoId)
  const pass2State = await getPass2ProcessingState(videoId, null).catch(() => null)
  const fps = pass2State?.fps || 30
  const keptSections = (pass2State?.keptSections && pass2State.keptSections.length > 0)
    ? pass2State.keptSections
    : (pass2State?.sections || []).filter((s) => s.rejectionReason !== 'no_live_play_evidence').map((s) => ({
        ...s,
        decision: 'kept',
        refinedSegments: (s.refinedSegments && s.refinedSegments.length > 0)
          ? s.refinedSegments
          : [{
              start_frame: s.startFrame,
              end_frame: s.endFrame,
              start_s: Number(s.startFrame) / fps,
              end_s: Number(s.endFrame) / fps,
            }],
      }))
  return {
    videoId,   // ResultsScreen fetches this clip's pass2 overlays with it
    // finalVideoTimeline: 'source' — streamUrl serves the exact same
    // untrimmed original video, so tip timestamps land where they should
    // (see resolveFeedbackSeekSeconds). ResultsScreen now defaults to
    // 'source' anyway; this stays explicit about which cut this URL is.
    analysisResult: {
      ...normalizeAnalysisResult(reportResp.report, streamUrl),
      finalVideoTimeline: 'source',
      keptSections,
    },
    pass2Result: {
      ...(pass2State || { keptSections, rejectedSections: [], fps }),
      keptSections,
      previewUrl: streamUrl,
      previewKind: 'stream',
    },
  }
}

export async function retryAnalysisPreparation(videoId, signal) {
  return api.detectContacts(videoId, { signal })
}

// ------------------------------------------------------------------
// Rally-only playback: the results/analysis player shows the ORIGINAL
// video but auto-skips the dead time between kept rallies, so the user
// experiences a "cropped" video without any server-side re-encode and
// every tip timestamp stays on the source timeline.
// Each segment is padded slightly so contacts right on a rally boundary
// (and the moment of the serve) aren't skipped over.
const SEGMENT_PAD_S = 0.75

export function buildRallySegments(sections, fps) {
  const safeFps = Number(fps) > 0 ? Number(fps) : 30
  const spans = []
  for (const section of safeArray(sections)) {
    const refined = safeArray(section?.refinedSegments).filter(
      (seg) => Number.isFinite(Number(seg?.start_frame))
        && Number.isFinite(Number(seg?.end_frame))
        && Number(seg.end_frame) > Number(seg.start_frame),
    )
    if (refined.length) {
      for (const seg of refined) {
        const startSeconds = Math.max(0, Number(seg.start_frame) / safeFps)
        const endSeconds = Number(seg.end_frame) / safeFps
        const rawBallEnd = seg?.ball_end_frame != null && Number.isFinite(Number(seg.ball_end_frame))
          ? Number(seg.ball_end_frame) / safeFps
          : endSeconds
        const displayEnd = seg?.trajectory_end_frame != null && Number.isFinite(Number(seg.trajectory_end_frame))
          ? Number(seg.trajectory_end_frame) / safeFps : rawBallEnd
        const ballEndSeconds = Math.min(endSeconds, Math.max(startSeconds, Math.min(rawBallEnd, displayEnd)))
        const playerEnd = seg?.player_end_frame != null && Number.isFinite(Number(seg.player_end_frame))
          ? Math.min(Number(seg.end_frame), Math.max(Number(seg.start_frame), Number(seg.player_end_frame)))
          : Number(seg.end_frame)
        spans.push({ startSeconds, endSeconds, ballEndSeconds, playerSpans: [{
          startFrame: Math.max(0, Math.ceil(Number(seg.start_frame))), endFrame: Math.floor(playerEnd),
        }], ballSpans: [{
          startFrame: Math.max(0, Math.ceil(Number(seg.start_frame))),
          endFrame: Math.floor(ballEndSeconds * safeFps + 1e-6),
        }] })
      }
      continue
    }
    if (Number.isFinite(Number(section?.startFrame)) && Number.isFinite(Number(section?.endFrame))) {
      const startSeconds = Math.max(0, Number(section.startFrame) / safeFps - SEGMENT_PAD_S)
      const endSeconds = Number(section.endFrame) / safeFps + SEGMENT_PAD_S
      if (endSeconds > startSeconds) spans.push({ startSeconds, endSeconds, ballEndSeconds: Number(section.endFrame) / safeFps,
        playerSpans: [{ startFrame: Math.max(0, Math.ceil(Number(section.startFrame))), endFrame: Math.floor(Number(section.endFrame)) }],
        ballSpans: [{ startFrame: Math.max(0, Math.ceil(Number(section.startFrame))), endFrame: Math.floor(Number(section.endFrame)) }] })
    }
  }
  spans.sort((a, b) => a.startSeconds - b.startSeconds)
  const merged = []
  for (const span of spans) {
    const last = merged[merged.length - 1]
    if (last && span.startSeconds <= last.endSeconds) {
      last.endSeconds = Math.max(last.endSeconds, span.endSeconds)
      last.ballSpans.push(...span.ballSpans)
      last.playerSpans.push(...span.playerSpans)
      last.ballEndSeconds = Math.max(
        last.ballEndSeconds ?? last.endSeconds,
        span.ballEndSeconds ?? span.endSeconds,
      )
    } else {
      merged.push({ ...span })
    }
  }
  return merged
}

export const SEGMENT_BOUNDARY_EPS_S = 0.08

export function filterExcludedFeedback(feedback, excludedSegments, fps) {
  const safeFps = Number(fps) > 0 ? Number(fps) : 30
  return safeArray(feedback).filter((entry) => !safeArray(excludedSegments).some((span) => {
    if (span?.start_frame == null || span?.end_frame == null || entry?.sourceTimestampSeconds == null) return false
    const start = Number(span?.start_frame)
    const end = Number(span?.end_frame)
    const timestamp = Number(entry?.sourceTimestampSeconds)
    return Number.isFinite(start) && Number.isFinite(end) && Number.isFinite(timestamp)
      && timestamp >= start / safeFps && timestamp <= end / safeFps
  }))
}

export function findActiveRallySegment(segments, currentSeconds, eps = SEGMENT_BOUNDARY_EPS_S) {
  if (!safeArray(segments).length || !Number.isFinite(currentSeconds)) return null
  for (const segment of segments) {
    if (currentSeconds >= segment.startSeconds - eps && currentSeconds <= segment.endSeconds + eps) {
      return segment
    }
  }
  return null
}

export function matchTipToRallySegment(segments, timestampSeconds, toleranceSeconds = 0.6) {
  const list = safeArray(segments)
  const ts = Number(timestampSeconds)
  if (!list.length || !Number.isFinite(ts)) return null
  for (let i = 0; i < list.length; i += 1) {
    const seg = list[i]
    if (ts >= seg.startSeconds && ts <= seg.endSeconds) {
      return { segmentIndex: i, rallyNumber: i + 1, segment: seg }
    }
  }
  let best = null
  let bestDist = Infinity
  for (let i = 0; i < list.length; i += 1) {
    const seg = list[i]
    const dist = ts < seg.startSeconds ? seg.startSeconds - ts
      : ts > seg.endSeconds ? ts - seg.endSeconds : 0
    if (dist <= toleranceSeconds && dist < bestDist) {
      bestDist = dist
      best = { segmentIndex: i, rallyNumber: i + 1, segment: seg }
    }
  }
  return best
}

// Returns where playback should jump given the current position:
// null = inside a rally (or no segments — leave playback alone),
// a number = seek to that second, 'end' = past the last rally (stop).
export function resolveRallySkipTarget(segments, currentSeconds, eps = SEGMENT_BOUNDARY_EPS_S) {
  if (!safeArray(segments).length || !Number.isFinite(currentSeconds)) return null
  for (const segment of segments) {
    if (currentSeconds < segment.startSeconds - eps) return segment.startSeconds
    if (currentSeconds <= segment.endSeconds) return null
  }
  return 'end'
}

// ------------------------------------------------------------------
// Analysis time estimate: neither the contacts job nor the coaching LLM
// call reports fine-grained progress, so the countdown is a heuristic —
// a base cost for contact detection plus a per-rally cost for the
// keyframe + LLM work, clamped to a sane range, counting down with a
// floor so it never claims "0 seconds" while still running.
const ANALYSIS_BASE_S = 60
const ANALYSIS_PER_RALLY_S = 15
const ANALYSIS_MIN_TOTAL_S = 90
const ANALYSIS_MAX_TOTAL_S = 300
const ANALYSIS_FLOOR_S = 10

export function estimateAnalysisTotalSeconds(keptRallyCount) {
  const count = Number.isFinite(Number(keptRallyCount)) ? Math.max(0, Number(keptRallyCount)) : 0
  const total = ANALYSIS_BASE_S + ANALYSIS_PER_RALLY_S * count
  return Math.min(Math.max(total, ANALYSIS_MIN_TOTAL_S), ANALYSIS_MAX_TOTAL_S)
}

export function remainingAnalysisSeconds(totalSeconds, elapsedSeconds) {
  if (!Number.isFinite(totalSeconds) || !Number.isFinite(elapsedSeconds)) return null
  return Math.max(totalSeconds - elapsedSeconds, ANALYSIS_FLOOR_S)
}

// Seeking exactly to a flagged instant drops the viewer into the middle of
// the moment with no lead-up. Back the SEEK target off by this much (never
// the displayed label — that still names the actual instant) so there's a
// beat to see the moment develop before it happens.
const SEEK_BUFFER_S = 1.0

export function resolveFeedbackSeekSeconds(entry, displayedTimeline, segments = null) {
  if (!entry || !displayedTimeline || entry.timeline !== displayedTimeline) return null
  const seconds = displayedTimeline === 'trimmed'
    ? entry.displayTimestampSeconds
    : entry.sourceTimestampSeconds
  if (!Number.isFinite(seconds) || seconds < 0) return null
  const rawSeek = Math.max(0, seconds - SEEK_BUFFER_S)
  if (displayedTimeline === 'source' && Array.isArray(segments) && segments.length > 0) {
    const matched = matchTipToRallySegment(segments, seconds)
    if (matched) return Math.max(matched.segment.startSeconds, rawSeek)
  }
  return rawSeek
}
