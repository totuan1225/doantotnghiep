import React, { useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../api.js'
import VideoPreview from '../pickleiq/components/VideoPreview.jsx'
import {
  filterExcludedFeedback,
  formatMatchDurationVi,
  formatTimestampLabel,
  matchTipToRallySegment,
  resolveFeedbackSeekSeconds,
  SEGMENT_BOUNDARY_EPS_S,
} from '../pickleiq/processingAdapter.js'
import {
  buildPlayerCourtRows,
  buildRallyChartSeries,
  computeCompositeScore,
  formatPreciseTime,
  summarizeShotZones,
  translateCategoryVi,
} from './studioStats.js'

const SPEED_OPTIONS = [0.25, 0.5, 0.75, 1.0, 1.5]

export default function VideoAnalysisWorkspace({
  videoId,
  clipMeta,
  clips,
  analysisResult,
  pass2Result,
  matchSummary,
  reportStats = null,
  segments,
  timelineDuration,
  localFile = null,
  initialSeekSeconds = null,
  initialTipId = null,
  onClearInitialTargets,
  onSwitchClip,
  onStartUpload,
  llmSettings = null,
  regeneratingCoaching = false,
  coachingError = '',
  coachingStatusMsg = '',
  onRegenerateCoaching,
  onOpenSettings,
}) {
  const playerRef = useRef(null)
  const [currentTime, setCurrentTime] = useState(0)
  const [mediaDuration, setMediaDuration] = useState(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const [isMuted, setIsMuted] = useState(false)
  const [playbackRate, setPlaybackRate] = useState(1.0)
  const [rallyOnlyMode, setRallyOnlyMode] = useState(true)
  const [selectedTipId, setSelectedTipId] = useState(initialTipId || null)

  // Real coach notes persisted in SQLite user_notes
  const [notes, setNotes] = useState([])
  const [noteInput, setNoteInput] = useState('')
  const [savingNote, setSavingNote] = useState(false)
  const [noteError, setNoteError] = useState('')
  const [selectedModel, setSelectedModel] = useState('')

  useEffect(() => {
    const defModel = llmSettings?.coaching_model || llmSettings?.model || ''
    if (defModel && !selectedModel) {
      setSelectedModel(defModel)
    }
  }, [llmSettings, selectedModel])

  const fps = pass2Result?.fps || 30
  const zoneStats = useMemo(() => summarizeShotZones(reportStats), [reportStats])
  const rallySeries = useMemo(
    () => buildRallyChartSeries(segments, reportStats, fps),
    [segments, reportStats, fps],
  )
  const playerRows = useMemo(() => buildPlayerCourtRows(matchSummary), [matchSummary])
  const maxRallyDur = rallySeries.length ? Math.max(...rallySeries.map((r) => r.durationSeconds), 1) : 1
  const avgMomentumAll = useMemo(() => {
    const vals = rallySeries.map((r) => r.avgVelocity).filter((v) => v !== null)
    if (!vals.length) return null
    return (vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(2)
  }, [rallySeries])
  const generalFeedback = analysisResult?.generalFeedback || []
  const videoUrl = analysisResult?.finalVideoUrl || pass2Result?.finalVideoUrl
    || pass2Result?.previewUrl || (videoId ? api.streamUrl(videoId) : null)
  const videoKind = analysisResult?.videoSourceKind || pass2Result?.previewKind || 'stream'
  const effectiveDuration = mediaDuration || timelineDuration || 0
  const totalFrames = Math.max(0, Math.round(effectiveDuration * fps))
  const currentFrame = Math.max(0, Math.round(currentTime * fps))

  const activeSegmentIndex = useMemo(
    () => segments.findIndex(
      (seg) => currentTime >= seg.startSeconds - SEGMENT_BOUNDARY_EPS_S
        && currentTime <= seg.endSeconds + SEGMENT_BOUNDARY_EPS_S,
    ),
    [segments, currentTime],
  )
  const activeSegment = activeSegmentIndex >= 0 ? segments[activeSegmentIndex] : null

  const annotatedTips = useMemo(
    () => filterExcludedFeedback(analysisResult?.timestampFeedback, pass2Result?.excludedSegments, fps)
      .sort((a, b) => a.sourceTimestampSeconds - b.sourceTimestampSeconds)
      .map((entry) => {
        if (!segments.length) return entry
        const matched = matchTipToRallySegment(segments, entry.sourceTimestampSeconds)
        return {
          ...entry,
          rallyNumber: matched?.rallyNumber ?? null,
          rallyRangeLabel: matched
            ? `${formatTimestampLabel(matched.segment.startSeconds)}–${formatTimestampLabel(matched.segment.endSeconds)}`
            : null,
        }
      }),
    [analysisResult?.timestampFeedback, pass2Result?.excludedSegments, fps, segments],
  )
  const excludedTipCount = Math.max(0, (analysisResult?.timestampFeedback?.length || 0) - annotatedTips.length)

  const selectedTip = useMemo(
    () => annotatedTips.find((t) => t.id === selectedTipId) || null,
    [annotatedTips, selectedTipId],
  )

  useEffect(() => {
    if (!videoId) {
      setNotes([])
      return undefined
    }
    let cancelled = false
    api.listNotes(videoId)
      .then((rows) => { if (!cancelled && Array.isArray(rows)) setNotes(rows) })
      .catch(() => { if (!cancelled) setNotes([]) })
    return () => { cancelled = true }
  }, [videoId])

  const seekVideo = (seconds) => {
    const video = playerRef.current
    if (!video || !Number.isFinite(seconds)) return
    const clamped = Math.max(0, effectiveDuration > 0 ? Math.min(seconds, effectiveDuration) : seconds)
    const apply = () => { video.currentTime = clamped }
    if (video.readyState >= 1) apply()
    else video.addEventListener('loadedmetadata', apply, { once: true })
    setCurrentTime(clamped)
  }

  const seekToRally = (startSeconds) => {
    if (!Number.isFinite(startSeconds)) return
    const seg = segments.find((s) => Math.abs(s.startSeconds - startSeconds) < 0.01)
    const target = seg ? Math.min(seg.endSeconds, seg.startSeconds + 0.02) : startSeconds
    seekVideo(target)
  }

  const selectFeedback = (tipId) => {
    setSelectedTipId(tipId)
    const entry = annotatedTips.find((item) => item.id === tipId)
    if (!entry) return
    let target = resolveFeedbackSeekSeconds(
      entry,
      'source',
      rallyOnlyMode && segments.length ? segments : null,
    )
    if (target !== null) {
      if (rallyOnlyMode && segments.length) {
        const matchedSeg = segments.find((s) => Math.abs(s.startSeconds - target) < 0.005)
        if (matchedSeg) target = Math.min(matchedSeg.endSeconds, matchedSeg.startSeconds + 0.02)
      }
      seekVideo(target)
    }
  }

  useEffect(() => {
    if (initialTipId && annotatedTips.some((t) => t.id === initialTipId)) {
      selectFeedback(initialTipId)
      onClearInitialTargets?.()
    } else if (Number.isFinite(initialSeekSeconds)) {
      seekToRally(initialSeekSeconds)
      onClearInitialTargets?.()
    }
  }, [initialSeekSeconds, initialTipId]) // eslint-disable-line react-hooks/exhaustive-deps

  const togglePlay = () => {
    const v = playerRef.current
    if (!v) return
    if (v.paused) v.play().catch(() => {})
    else v.pause()
  }

  const toggleMute = () => {
    const v = playerRef.current
    if (!v) return
    v.muted = !v.muted
    setIsMuted(v.muted)
  }

  const stepFrame = (deltaFrames) => {
    const v = playerRef.current
    if (!v) return
    v.pause()
    seekVideo((v.currentTime || 0) + deltaFrames / fps)
  }

  const stepSeconds = (deltaS) => {
    const v = playerRef.current
    if (!v) return
    seekVideo((v.currentTime || 0) + deltaS)
  }

  const handleScrubberClick = (event) => {
    if (!effectiveDuration) return
    const rect = event.currentTarget.getBoundingClientRect()
    const pct = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width))
    seekVideo(pct * effectiveDuration)
  }

  const handleSaveNote = async (event) => {
    event.preventDefault()
    const clean = noteInput.trim()
    if (!clean || !videoId || savingNote) return
    setSavingNote(true)
    setNoteError('')
    try {
      const res = await api.addNote(videoId, {
        text: clean,
        source: 'typed',
        scope: 'clip_local',
        video_time: Number(currentTime.toFixed(2)),
      })
      setNotes((prev) => [
        ...prev,
        { id: res?.id || `${Date.now()}`, text: clean, video_time: Number(currentTime.toFixed(2)), scope: 'clip_local' },
      ])
      setNoteInput('')
    } catch (err) {
      setNoteError(err?.message || 'Không thể lưu ghi chú.')
    } finally {
      setSavingNote(false)
    }
  }

  const handleDeleteNote = async (noteId) => {
    try {
      await api.deleteNote(noteId)
      setNotes((prev) => prev.filter((n) => n.id !== noteId))
    } catch {
      // Keep quiet if transient
    }
  }

  const teamA = matchSummary?.teamA || { label: 'Đội A', players: [], score: null }
  const teamB = matchSummary?.teamB || { label: 'Đội B', players: [], score: null }
  const compositeScore = computeCompositeScore(matchSummary)
  const readyClips = clips.filter((c) => c.status === 'ready')
  const playheadPct = effectiveDuration > 0
    ? Math.max(0, Math.min(100, (currentTime / effectiveDuration) * 100))
    : 0
  const gaugeOffset = compositeScore !== null ? `${Math.max(0, Math.min(100, compositeScore))}, 100` : '0, 100'
  const teamATotalScore = (Number(teamA.score) || 0) + (Number(teamB.score) || 0)
  const teamASharePct = teamA.score !== null && teamB.score !== null && teamATotalScore > 0
    ? Math.round((teamA.score * 100) / teamATotalScore)
    : 50

  return (
    <>
      {/* TOP TELEMETRY SUBHEADER */}
      <section style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 14 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div style={{
            width: 46, height: 46, borderRadius: 12, background: 'var(--st-surface-high)',
            color: 'var(--st-primary)', display: 'grid', placeItems: 'center',
            boxShadow: '0 0 18px -4px rgba(163, 230, 53, 0.35)',
          }}>
            <span className="material-symbols-outlined" style={{ fontSize: 26 }}>motion_photos_on</span>
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <h1 className="studio-headline" style={{ margin: 0, fontSize: 22, fontWeight: 800, letterSpacing: '-0.01em' }}>
                PHÒNG PHÂN TÍCH VIDEO AI
              </h1>
              <span className="studio-chip is-primary-solid">TRACKNET V2 + POSE</span>
              <span className="studio-chip is-cyan studio-mono">{fps} FPS</span>
            </div>
            <p style={{ margin: '3px 0 0', fontSize: 12.5, color: 'var(--st-text-dim)' }}>
              Clip: <strong style={{ color: 'var(--st-text)' }}>{clipMeta?.filename || 'Chưa chọn video'}</strong>
              {' · '}
              {segments.length} pha bóng được phân tích ({formatTimestampLabel(matchSummary?.activeDurationSeconds || 0)} / {formatTimestampLabel(effectiveDuration)})
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <div className="studio-mode-pills" role="group" aria-label="Chế độ phát video">
            <button type="button" className={rallyOnlyMode ? 'is-active' : ''} onClick={() => setRallyOnlyMode(true)}>
              Chỉ xem pha bóng
            </button>
            <button type="button" className={!rallyOnlyMode ? 'is-active' : ''} onClick={() => setRallyOnlyMode(false)}>
              Toàn bộ video
            </button>
          </div>

          {readyClips.length > 1 && (
            <select
              className="studio-clip-select"
              aria-label="Chọn clip đã phân tích"
              value={videoId || ''}
              onChange={(e) => {
                const chosen = readyClips.find((c) => c.id === e.target.value)
                if (chosen) onSwitchClip?.(chosen)
              }}
            >
              {readyClips.map((c) => (
                <option key={c.id} value={c.id}>{c.filename}</option>
              ))}
            </select>
          )}

          {videoId && (
            <a
              href={api.exportMatchJsonUrl(videoId)}
              download={`match_${videoId.slice(0, 8)}.json`}
              className="studio-btn-secondary"
              style={{ textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 6 }}
              title="Xuất kết quả phân tích trận đấu ra file JSON chuẩn giải đấu iSports"
            >
              <span className="material-symbols-outlined" style={{ fontSize: 17 }}>download</span>
              Xuất JSON Trận Đấu
            </a>
          )}

          <button type="button" className="studio-btn-primary" onClick={onStartUpload}>
            <span className="material-symbols-outlined" style={{ fontSize: 17 }}>add_circle</span>
            Phân tích video mới
          </button>
        </div>
      </section>

      {/* MAIN 12-COLUMN BENTO WORKSPACE */}
      <section className="studio-bento-12" style={{ alignItems: 'start' }}>
        {/* LEFT 8 COLS: VIDEO STAGE + SCRUBBER + RALLY CARDS + 4 TELEMETRY CARDS */}
        <div className="studio-col-8" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="studio-video-stage">
            <div className="studio-video-frame">
              <div className="studio-hud-top-left">
                <div className="studio-hud-pill">
                  <span style={{ width: 8, height: 8, borderRadius: '50%', background: activeSegment ? 'var(--st-primary)' : 'var(--st-error)' }} />
                  <span>{activeSegment ? `ĐANG XEM PHA ${activeSegmentIndex + 1}` : 'NGOÀI PHA BÓNG'}</span>
                  <span className="studio-mono" style={{ color: 'var(--st-secondary)' }}>{fps}.0 FPS</span>
                </div>
                <div className="studio-hud-pill studio-mono" style={{ color: 'var(--st-text-dim)', fontSize: 10.5 }}>
                  <span>FRAME: {currentFrame}/{totalFrames}</span>
                  <span>•</span>
                  <span style={{ color: 'var(--st-primary)' }}>TRACKING ACTIVE</span>
                </div>
              </div>

              <VideoPreview
                previewUrl={videoUrl}
                localFile={localFile}
                previewKind={videoKind}
                playerRef={playerRef}
                skipSegments={rallyOnlyMode ? segments : null}
                overlaySegments={segments}
                overlayVideoId={videoId}
                overlayFps={fps}
                onTimeChange={setCurrentTime}
                onDurationChange={setMediaDuration}
                onPlayingChange={setIsPlaying}
                playbackRate={playbackRate}
                showControls={false}
                hideCaption={true}
              />
            </div>

            {videoUrl && (
              <div className="studio-hud-transport" aria-label="Thanh điều khiển phát video">
                <div className="studio-transport-left">
                  <button
                    type="button"
                    className="studio-hud-icon-btn"
                    title={isMuted ? 'Bật tiếng' : 'Tắt tiếng'}
                    aria-label={isMuted ? 'Bật tiếng' : 'Tắt tiếng'}
                    onClick={toggleMute}
                  >
                    <span className="material-symbols-outlined" style={{ fontSize: 19 }}>
                      {isMuted ? 'volume_off' : 'volume_up'}
                    </span>
                  </button>
                  <span className="studio-mono studio-transport-time">
                    {formatTimestampLabel(currentTime)} / {formatTimestampLabel(effectiveDuration)}
                  </span>
                </div>

                <div className="studio-transport-center">
                  <button type="button" className="studio-hud-icon-btn" title="Lùi 1 frame" onClick={() => stepFrame(-1)}>
                    <span className="material-symbols-outlined" style={{ fontSize: 19 }}>skip_previous</span>
                  </button>
                  <button type="button" className="studio-hud-icon-btn" title="Lùi 1 giây" onClick={() => stepSeconds(-1)}>
                    <span className="material-symbols-outlined" style={{ fontSize: 19 }}>fast_rewind</span>
                  </button>
                  <button
                    type="button"
                    className="studio-hud-play-btn"
                    title={isPlaying ? 'Tạm dừng' : 'Phát'}
                    aria-label={isPlaying ? 'Tạm dừng' : 'Phát'}
                    onClick={togglePlay}
                  >
                    {isPlaying ? (
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                        <rect x="6" y="4" width="4.5" height="16" rx="1.2" />
                        <rect x="13.5" y="4" width="4.5" height="16" rx="1.2" />
                      </svg>
                    ) : (
                      <svg width="17" height="17" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" style={{ marginLeft: 2 }}>
                        <path d="M7.5 4.8a1 1 0 0 1 1.52-.85l11.2 7.2a1 1 0 0 1 0 1.7l-11.2 7.2A1 1 0 0 1 7.5 19.2V4.8Z" />
                      </svg>
                    )}
                  </button>
                  <button type="button" className="studio-hud-icon-btn" title="Tiến 1 giây" onClick={() => stepSeconds(1)}>
                    <span className="material-symbols-outlined" style={{ fontSize: 19 }}>fast_forward</span>
                  </button>
                  <button type="button" className="studio-hud-icon-btn" title="Tiến 1 frame" onClick={() => stepFrame(1)}>
                    <span className="material-symbols-outlined" style={{ fontSize: 19 }}>skip_next</span>
                  </button>
                </div>

                <div className="studio-transport-right" role="group" aria-label="Tốc độ phát">
                  {SPEED_OPTIONS.map((spd) => (
                    <button
                      key={spd}
                      type="button"
                      className={`studio-speed-btn${playbackRate === spd ? ' is-active' : ''}`}
                      onClick={() => setPlaybackRate(spd)}
                    >
                      {spd}x
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* MULTI-SEGMENT INTERACTIVE TIMELINE SCRUBBER */}
            <div className="studio-scrubber-bar">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                  <span className="studio-mono" style={{ color: 'var(--st-primary)', fontWeight: 700, fontSize: 16 }}>
                    {formatPreciseTime(currentTime)}
                  </span>
                  <span className="studio-mono" style={{ fontSize: 11.5, color: 'var(--st-text-dim)' }}>
                    FRAME: {currentFrame} / {totalFrames}
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 14, fontSize: 11, color: 'var(--st-text-dim)' }}>
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                    <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--st-primary)' }} />
                    Pha bóng được phân tích
                  </span>
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                    <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--st-tertiary-soft)' }} />
                    Mốc nhận xét kỹ thuật ({annotatedTips.length})
                  </span>
                </div>
              </div>

              <div
                className="studio-scrubber-track"
                onClick={handleScrubberClick}
                role="region"
                aria-label="Thanh thời gian các pha bóng"
              >
                {effectiveDuration > 0 && segments.map((seg, idx) => {
                  const leftPct = Math.max(0, Math.min(100, (seg.startSeconds / effectiveDuration) * 100))
                  const widthPct = Math.max(0.8, Math.min(100 - leftPct, ((seg.endSeconds - seg.startSeconds) / effectiveDuration) * 100))
                  const isAct = idx === activeSegmentIndex
                  return (
                    <button
                      key={`seg-${idx + 1}`}
                      type="button"
                      className={`studio-scrubber-seg ${idx % 2 === 0 ? 'is-even' : 'is-odd'}${isAct ? ' is-active' : ''}`}
                      style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                      title={`Pha ${idx + 1} (${formatTimestampLabel(seg.startSeconds)}–${formatTimestampLabel(seg.endSeconds)})`}
                      onClick={(e) => {
                        e.stopPropagation()
                        seekToRally(seg.startSeconds)
                      }}
                    >
                      {widthPct > 5 ? `Pha ${idx + 1}` : ''}
                    </button>
                  )
                })}

                {effectiveDuration > 0 && annotatedTips.map((tip) => {
                  const leftPct = Math.max(0, Math.min(100, (tip.sourceTimestampSeconds / effectiveDuration) * 100))
                  return (
                    <button
                      key={tip.id}
                      type="button"
                      className={`studio-scrubber-marker${tip.id === selectedTipId ? ' is-selected' : ''}`}
                      style={{ left: `${leftPct}%` }}
                      title={`${tip.displayLabel}${tip.playerLabel ? ` · ${tip.playerLabel}` : ''}`}
                      onClick={(e) => {
                        e.stopPropagation()
                        selectFeedback(tip.id)
                      }}
                    />
                  )
                })}

                {effectiveDuration > 0 && (
                  <div className="studio-scrubber-needle" style={{ left: `${playheadPct}%` }} />
                )}
              </div>

              <div className="studio-mono" style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10.5, color: 'var(--st-text-muted)' }}>
                <span>00:00</span>
                <span>{activeSegment ? `Đang phát: Pha ${activeSegmentIndex + 1} (${formatTimestampLabel(activeSegment.startSeconds)}–${formatTimestampLabel(activeSegment.endSeconds)})` : 'Chế độ tự động bỏ khoảng nghỉ'}</span>
                <span>{formatTimestampLabel(effectiveDuration)}</span>
              </div>
            </div>
          </div>

          {/* CLICKABLE RALLY CARDS STRIP */}
          {segments.length > 0 && (
            <div className="studio-rally-cards-row" aria-label="Danh sách các pha bóng">
              {segments.map((seg, idx) => {
                const isAct = idx === activeSegmentIndex
                const dur = Math.max(0.1, seg.endSeconds - seg.startSeconds).toFixed(1)
                return (
                  <button
                    key={`tile-${idx + 1}`}
                    type="button"
                    className={`studio-rally-tile${isAct ? ' is-active' : ''}`}
                    onClick={() => seekToRally(seg.startSeconds)}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span className={`studio-chip ${isAct ? 'is-primary-solid' : 'is-muted'}`}>PHA {idx + 1}</span>
                      <span className="studio-mono" style={{ fontSize: 11, color: 'var(--st-primary)', fontWeight: 700 }}>{dur}s</span>
                    </div>
                    <div className="studio-mono" style={{ fontSize: 12, fontWeight: 700, marginTop: 2 }}>
                      {formatTimestampLabel(seg.startSeconds)} – {formatTimestampLabel(seg.endSeconds)}
                    </div>
                  </button>
                )
              })}
            </div>
          )}

          {/* 4-COLUMN KINEMATIC TELEMETRY STRIPS */}
          <div className="studio-kpi-grid-4">
            <div className="studio-kpi-card">
              <div className="studio-kpi-head">
                <span className="studio-kpi-label">Tổng pha bóng</span>
                <span className="material-symbols-outlined" style={{ color: 'var(--st-primary)' }}>sports_score</span>
              </div>
              <div className="studio-kpi-value-row">
                <span className="studio-kpi-numeral studio-num">{matchSummary?.totalRallies ?? segments.length}</span>
                <span className="studio-mono" style={{ fontSize: 12, color: 'var(--st-secondary)' }}>pha</span>
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--st-primary)' }}>
                Thời lượng: {formatMatchDurationVi(matchSummary?.durationSeconds || effectiveDuration)}
              </div>
            </div>

            <div className="studio-kpi-card">
              <div className="studio-kpi-head">
                <span className="studio-kpi-label">Tổng cú đánh</span>
                <span className="material-symbols-outlined" style={{ color: 'var(--st-secondary)' }}>timer</span>
              </div>
              <div className="studio-kpi-value-row">
                <span className="studio-kpi-numeral studio-num">{matchSummary?.totalShots ?? '—'}</span>
                <span className="studio-mono" style={{ fontSize: 12, color: 'var(--st-secondary)' }}>cú</span>
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)' }}>
                TB {matchSummary?.avgShotsPerRally != null ? Number(matchSummary.avgShotsPerRally).toFixed(1) : '—'} cú/pha
              </div>
            </div>

            <div className="studio-kpi-card">
              <div className="studio-kpi-head">
                <span className="studio-kpi-label">Quãng đường VĐV chính</span>
                <span className="material-symbols-outlined" style={{ color: 'var(--st-tertiary-soft)' }}>directions_run</span>
              </div>
              <div className="studio-kpi-value-row">
                <span className="studio-kpi-numeral studio-num">
                  {matchSummary?.primaryPlayerDistanceMeters != null
                    ? Math.round(matchSummary.primaryPlayerDistanceMeters)
                    : '—'}
                </span>
                <span className="studio-mono" style={{ fontSize: 12, color: 'var(--st-tertiary-soft)' }}>m</span>
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)' }}>
                {matchSummary?.primaryPlayerLabel ? `Cao nhất: ${matchSummary.primaryPlayerLabel}` : 'Tọa độ sân cxy'}
              </div>
            </div>

            <div className="studio-kpi-card">
              <div className="studio-kpi-head">
                <span className="studio-kpi-label">Pha dài nhất</span>
                <span className="material-symbols-outlined" style={{ color: 'var(--st-primary)' }}>bolt</span>
              </div>
              <div className="studio-kpi-value-row">
                <span className="studio-kpi-numeral studio-num">
                  {matchSummary?.longestRallyShots > 0 ? matchSummary.longestRallyShots : '—'}
                </span>
                <span className="studio-mono" style={{ fontSize: 12, color: 'var(--st-secondary)' }}>cú</span>
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--st-secondary)' }}>
                Forward Pressure: {matchSummary?.forwardPressurePct != null ? `${Math.round(matchSummary.forwardPressurePct)}%` : '—'}
              </div>
            </div>
          </div>
        </div>

        {/* RIGHT 4 COLS: MATCH RESULTS SCOREBOARD + DIAGNOSTIC GAUGE + TIMESTAMP FEEDBACK + NOTES */}
        <div className="studio-col-4" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {/* KẾT QUẢ TRẬN ĐẤU & CHẨN ĐOÁN AI CARD */}
          <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span className="material-symbols-outlined" style={{ color: 'var(--st-primary)' }}>smart_toy</span>
                <h2 style={{ margin: 0, fontSize: 16, fontWeight: 800 }} className="studio-headline">
                  Kết Quả Trận Đấu &amp; AI
                </h2>
              </div>
              <span className="studio-chip is-primary">ĐÃ PHÂN TÍCH</span>
            </div>

            {/* CIRCULAR GAUGE */}
            <div className="studio-subcard" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
              <div className="studio-gauge-ring">
                <svg viewBox="0 0 36 36" style={{ width: '100%', height: '100%', transform: 'rotate(-90deg)' }}>
                  <path
                    d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                    fill="none" stroke="var(--st-surface-variant)" strokeWidth="3.5"
                  />
                  <path
                    d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                    fill="none" stroke="var(--st-primary)" strokeDasharray={gaugeOffset}
                    strokeLinecap="round" strokeWidth="3.5"
                  />
                </svg>
                <div style={{ position: 'absolute', textAlign: 'center' }}>
                  <div style={{ fontSize: 20, fontWeight: 800, lineHeight: 1 }} className="studio-num">
                    {compositeScore !== null ? compositeScore : '—'}
                  </div>
                  <div style={{ fontSize: 9, color: 'var(--st-text-dim)' }}>/100</div>
                </div>
              </div>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 800, color: 'var(--st-primary)', textTransform: 'uppercase' }}>
                  Hiệu suất &amp; Kết thúc pha
                </div>
                <p style={{ margin: '4px 0 0', fontSize: 12, color: 'var(--st-text-dim)', lineHeight: 1.45 }}>
                  Forward Pressure {matchSummary?.forwardPressurePct != null ? `${Math.round(matchSummary.forwardPressurePct)}%` : '—'} ·
                  Finishing {matchSummary?.finishingAbilityPct != null ? `${Math.round(matchSummary.finishingAbilityPct)}%` : '—'}
                </p>
              </div>
            </div>

            {/* TEAM A vs TEAM B SCOREBOARD */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div className="studio-team-pill-row is-a">
                <div>
                  <div style={{ fontWeight: 800, fontSize: 14 }}>{teamA.label}</div>
                  <div className="studio-mono" style={{ fontSize: 11, color: 'var(--st-text-dim)' }}>
                    {matchSummary?.switchedSides ? 'Đổi sân · Ban đầu xa' : 'Sân xa'}{teamA.players?.length ? ` · ${teamA.players.join('–')}` : ''}
                  </div>
                </div>
                <span className="studio-headline studio-num" style={{ fontSize: 24, fontWeight: 800 }}>
                  {teamA.score !== null ? teamA.score : '—'}
                </span>
              </div>

              <div className="studio-team-pill-row is-b">
                <div>
                  <div style={{ fontWeight: 800, fontSize: 14 }}>{teamB.label}</div>
                  <div className="studio-mono" style={{ fontSize: 11, color: 'var(--st-text-dim)' }}>
                    {matchSummary?.switchedSides ? 'Đổi sân · Ban đầu gần' : 'Sân gần'}{teamB.players?.length ? ` · ${teamB.players.join('–')}` : ''}
                  </div>
                </div>
                <span className="studio-headline studio-num" style={{ fontSize: 24, fontWeight: 800 }}>
                  {teamB.score !== null ? teamB.score : '—'}
                </span>
              </div>
            </div>

            <div className="studio-subcard" style={{ background: 'var(--st-surface-lowest)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, fontWeight: 700, textTransform: 'uppercase' }}>
                <span style={{ color: 'var(--st-text-dim)' }}>Tỉ trọng thắng pha (A vs B)</span>
                <span style={{ color: 'var(--st-primary)' }} className="studio-num">
                  {teamA.score !== null && teamB.score !== null ? `${teamASharePct}% / ${100 - teamASharePct}%` : 'Chưa đủ track bóng'}
                </span>
              </div>
              <div className="studio-progress-slim" style={{ marginTop: 8, height: 8 }}>
                <div style={{ width: `${teamASharePct}%`, background: 'var(--st-tertiary)' }} />
                <div style={{ width: '3px', background: 'var(--st-surface-lowest)' }} />
                <div style={{ width: `${100 - teamASharePct}%`, background: 'var(--st-primary)' }} />
              </div>
            </div>
          </div>

          {/* MỐC NHẬN XÉT KỸ THUẬT & GHI CHÚ HLV */}
          <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
                <span className="material-symbols-outlined" style={{ color: 'var(--st-primary)' }}>record_voice_over</span>
                <h3 style={{ margin: 0, fontSize: 15, fontWeight: 800 }} className="studio-headline">
                  Mốc Nhận Xét &amp; Ghi Chú HLV
                </h3>
              </div>
              <span className="studio-chip is-muted" style={{ whiteSpace: 'nowrap' }}>{annotatedTips.length} MỐC AI</span>
            </div>

            {videoId && onRegenerateCoaching && (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6, flexWrap: 'wrap' }}>
                <select
                  className="studio-mini-select studio-mono"
                  aria-label="Chọn model AI nhận xét"
                  value={selectedModel || llmSettings?.coaching_model || llmSettings?.model || 'deepseek-v4.1-flash'}
                  onChange={(e) => setSelectedModel(e.target.value)}
                >
                  {(llmSettings?.allowed_models?.length
                    ? llmSettings.allowed_models
                    : ['deepseek-v4.1-flash', 'deepseek-v4.1-flash-1017', 'mimo-v2.6-flash', 'deepseek-v4-flash-0731', 'glm-5.3-flash']
                  ).map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <button
                    type="button"
                    className="studio-btn-secondary is-accent-cyan"
                    style={{ padding: '5px 10px', fontSize: 11.5 }}
                    disabled={regeneratingCoaching}
                    onClick={() => onRegenerateCoaching(videoId, {
                      focus: analysisResult?.focus || null,
                      model: selectedModel || llmSettings?.coaching_model || llmSettings?.model || null,
                    })}
                  >
                    <span className="material-symbols-outlined" style={{ fontSize: 15 }}>auto_awesome</span>
                    {regeneratingCoaching ? 'Đang tạo AI...' : 'Tạo lại AI'}
                  </button>
                  {onOpenSettings && (
                    <button
                      type="button"
                      className="studio-btn-secondary"
                      style={{ padding: '5px 8px', fontSize: 11.5 }}
                      title="Cài đặt AI (URL, API Key, Model)"
                      onClick={onOpenSettings}
                    >
                      <span className="material-symbols-outlined" style={{ fontSize: 15 }}>tune</span>
                    </button>
                  )}
                </div>
              </div>
            )}

            {coachingError && (
              <div className="studio-callout is-error" style={{ padding: '8px 10px', fontSize: 11.5 }}>
                <span className="material-symbols-outlined" style={{ fontSize: 16 }}>error</span>
                <div style={{ flex: 1 }}>
                  <div>{coachingError}</div>
                  {onOpenSettings && (
                    <button
                      type="button"
                      className="studio-pill-btn"
                      style={{ marginTop: 6 }}
                      onClick={onOpenSettings}
                    >
                      Mở Cài đặt AI
                    </button>
                  )}
                </div>
              </div>
            )}

            {coachingStatusMsg && (
              <div className="studio-callout is-success" style={{ padding: '8px 10px', fontSize: 11.5 }}>
                <span className="material-symbols-outlined" style={{ fontSize: 16 }}>check_circle</span>
                <span>{coachingStatusMsg}</span>
              </div>
            )}

            {excludedTipCount > 0 && (
              <p className="studio-muted" style={{ fontSize: 11.5 }}>
                Đã ẩn {excludedTipCount} nhận xét cũ thuộc khoảng chờ giao bóng.
              </p>
            )}

            {annotatedTips.length > 0 ? (
              <div className="studio-tips-feed" aria-label="Danh sách mốc nhận xét kỹ thuật">
                {annotatedTips.map((tip, idx) => (
                  <button
                    key={tip.id}
                    type="button"
                    className={`studio-tip-item${tip.id === selectedTipId ? ' is-selected' : ''}${idx % 2 === 1 ? ' is-secondary' : ''}`}
                    onClick={() => selectFeedback(tip.id)}
                  >
                    <span className="studio-tip-time">{tip.displayLabel}</span>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                        <span style={{ fontSize: 12, fontWeight: 800 }}>
                          {tip.playerLabel || 'VĐV'} · {translateCategoryVi(tip.category)}
                        </span>
                        {tip.rallyNumber && (
                          <span className="studio-mono" style={{ fontSize: 10, color: 'var(--st-text-muted)' }}>
                            Pha {tip.rallyNumber}
                          </span>
                        )}
                      </div>
                      <p style={{ margin: '4px 0 0', fontSize: 12, color: 'var(--st-text-dim)', lineHeight: 1.45 }}>
                        {tip.feedback}
                      </p>
                    </div>
                  </button>
                ))}
              </div>
            ) : (
              <p style={{ margin: 0, fontSize: 12.5, color: 'var(--st-text-dim)' }}>
                Chưa có mốc nhận xét kỹ thuật nào cho trận này.
              </p>
            )}

            {selectedTip && (
              <div className="studio-subcard" style={{ borderColor: 'rgba(204,255,128,0.3)' }}>
                <div style={{ fontSize: 11.5, fontWeight: 800, color: 'var(--st-primary)' }}>
                  Đang xem mốc {selectedTip.displayLabel}{selectedTip.playerLabel ? ` · ${selectedTip.playerLabel}` : ''}
                </div>
                <div style={{ fontSize: 12.5, marginTop: 4, lineHeight: 1.5 }}>{selectedTip.feedback}</div>
              </div>
            )}

            {notes.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div className="studio-kpi-label">Ghi chú đã lưu ({notes.length})</div>
                {notes.map((n) => (
                  <div
                    key={n.id}
                    className="studio-subcard"
                    style={{ padding: '8px 10px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}
                  >
                    <button
                      type="button"
                      onClick={() => n.video_time != null && seekVideo(Number(n.video_time))}
                      style={{
                        border: 'none', background: 'none', padding: 0, color: 'inherit',
                        textAlign: 'left', cursor: n.video_time != null ? 'pointer' : 'default', flex: 1,
                      }}
                    >
                      {n.video_time != null && (
                        <span className="studio-mono" style={{ color: 'var(--st-secondary)', fontWeight: 700, fontSize: 11, marginRight: 6 }}>
                          [{formatTimestampLabel(n.video_time)}]
                        </span>
                      )}
                      <span style={{ fontSize: 12.5 }}>{n.text}</span>
                    </button>
                    <button
                      type="button"
                      aria-label="Xóa ghi chú"
                      onClick={() => handleDeleteNote(n.id)}
                      style={{ border: 'none', background: 'none', color: 'var(--st-text-muted)', cursor: 'pointer' }}
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={handleSaveNote} className="studio-note-input-bar">
              <input
                type="text"
                value={noteInput}
                onChange={(e) => setNoteInput(e.target.value)}
                placeholder={`Ghi chú tại ${formatTimestampLabel(currentTime)}...`}
              />
              <button
                type="submit"
                className="studio-btn-secondary"
                disabled={!noteInput.trim() || savingNote}
                style={{ padding: '6px 12px', color: 'var(--st-primary)' }}
              >
                {savingNote ? 'Đang lưu...' : 'Lưu'}
              </button>
            </form>
            {noteError && <p style={{ margin: 0, fontSize: 11.5, color: 'var(--st-error)' }}>{noteError}</p>}
          </div>
        </div>
      </section>

      {/* DEEP MATCH ANALYTICS: RALLY TIMELINE BAR CHART & SHOT ZONES */}
      <section className="studio-bento-12" aria-label="Phân tích diễn biến pha bóng và vùng sân">
        <div className="studio-card studio-col-8">
          <div className="studio-section-head">
            <div>
              <h2 className="studio-section-title">
                Diễn Biến Thời Lượng &amp; Nhịp Độ Từng Pha Bóng
                <span className="studio-chip is-primary" style={{ marginLeft: 10 }}>
                  {rallySeries.length} PHA ĐÃ LỌC
                </span>
              </h2>
              <p className="studio-section-desc">
                Bấm vào cột bất kỳ để tua ngay video phía trên tới đầu pha bóng tương ứng
              </p>
            </div>
            <div style={{ display: 'flex', gap: 14, fontSize: 11.5, color: 'var(--st-text-dim)' }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 10, height: 4, borderRadius: 99, background: 'var(--st-primary)' }} />
                Thời lượng pha (giây)
              </span>
            </div>
          </div>

          <div className="studio-chart-box">
            {rallySeries.length > 0 ? (
              <div className="studio-rally-bars">
                {rallySeries.map((r) => {
                  const heightPct = Math.max(18, Math.round((r.durationSeconds * 100) / maxRallyDur))
                  return (
                    <button
                      key={r.rallyNumber}
                      type="button"
                      className="studio-rally-bar-col"
                      title={`${r.label} (${r.rangeLabel}) · ${r.durationSeconds}s${r.avgVelocity ? ` · Tốc độ TB ${r.avgVelocity} m/s` : ''}`}
                      onClick={() => {
                        seekToRally(r.startSeconds)
                        window.scrollTo?.({ top: 0, behavior: 'smooth' })
                      }}
                    >
                      <span className="studio-mono" style={{ fontSize: 10.5, color: 'var(--st-primary)', fontWeight: 700 }}>
                        {r.durationSeconds}s
                      </span>
                      <div className="studio-rally-bar-track">
                        <div className="studio-rally-bar-fill" style={{ height: `${heightPct}%` }} />
                      </div>
                      <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--st-text)' }}>{r.label}</span>
                      <span className="studio-mono" style={{ fontSize: 9.5, color: 'var(--st-text-muted)' }}>
                        {formatTimestampLabel(r.startSeconds)}
                      </span>
                    </button>
                  )
                })}
              </div>
            ) : (
              <div style={{ margin: 'auto', textAlign: 'center', color: 'var(--st-text-dim)', fontSize: 13 }}>
                Clip chưa có dữ liệu đoạn pha bóng Pass 2.
              </div>
            )}
          </div>

          <div className="studio-chart-sub3">
            <div className="studio-subcard">
              <div className="studio-kpi-label">Thời lượng bóng sống</div>
              <div style={{ fontSize: 17, fontWeight: 800, marginTop: 4 }} className="studio-num">
                {formatMatchDurationVi(matchSummary?.activeDurationSeconds || 0)}
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--st-primary)', marginTop: 2 }}>
                Tự động loại bỏ thời gian nhặt bóng
              </div>
            </div>
            <div className="studio-subcard">
              <div className="studio-kpi-label">Tốc độ di chuyển sân</div>
              <div style={{ fontSize: 17, fontWeight: 800, color: 'var(--st-secondary)', marginTop: 4 }} className="studio-num">
                {avgMomentumAll !== null ? `${avgMomentumAll} m/s` : '—'}
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)', marginTop: 2 }}>
                Trung bình dọc trục sân qua Pass 2
              </div>
            </div>
            <div className="studio-subcard">
              <div className="studio-kpi-label">Cường độ trung bình</div>
              <div style={{ fontSize: 17, fontWeight: 800, color: 'var(--st-primary)', marginTop: 4 }} className="studio-num">
                {matchSummary?.avgShotsPerRally != null ? `${Number(matchSummary.avgShotsPerRally).toFixed(1)} cú / pha` : '—'}
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)', marginTop: 2 }}>
                Đo từ số lần bóng qua lưới
              </div>
            </div>
          </div>
        </div>

        <div className="studio-card studio-col-4" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 14 }}>
          <div>
            <div className="studio-section-head" style={{ marginBottom: 8 }}>
              <div>
                <h2 className="studio-section-title">Phân Bổ Vùng Đánh Bóng</h2>
                <p className="studio-section-desc">Phân bổ khu vực Kitchen · Midcourt · Baseline</p>
              </div>
              <span className="material-symbols-outlined" style={{ color: 'var(--st-secondary)' }}>donut_small</span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 12 }}>
              {[
                { label: 'Vùng Bếp (Kitchen / NVZ)', count: zoneStats.kitchen, pct: zoneStats.kitchenPct, color: 'var(--st-primary)' },
                { label: 'Vùng Chuyển Tiếp (Midcourt)', count: zoneStats.midcourt, pct: zoneStats.midcourtPct, color: 'var(--st-secondary)' },
                { label: 'Cuối Sân (Backcourt)', count: zoneStats.backcourt, pct: zoneStats.backcourtPct, color: 'var(--st-tertiary-soft)' },
              ].map((z) => (
                <div key={z.label} style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, fontWeight: 600 }}>
                    <span>{z.label}</span>
                    <span style={{ color: z.color }} className="studio-num">{z.count} ({z.pct}%)</span>
                  </div>
                  <div className="studio-progress-slim">
                    <div style={{ width: `${z.pct}%`, background: z.color }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="studio-subcard" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div>
              <div className="studio-kpi-label">Tổng điểm chạm xác thực</div>
              <div style={{ fontSize: 15, fontWeight: 800, color: 'var(--st-primary)', marginTop: 2 }} className="studio-num">
                {zoneStats.total} cú đánh có tọa độ
              </div>
            </div>
            <span className="studio-chip is-primary">PASS 2 + HOMOGRAPHY</span>
          </div>
        </div>
      </section>

      {/* COURT COVERAGE MAP + GENERAL FEEDBACK PER PLAYER */}
      <section className="studio-bento-12" aria-label="Bản đồ sân và đánh giá tổng hợp từng VĐV">
        <div className="studio-card studio-col-5" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 14 }}>
          <div className="studio-section-head" style={{ marginBottom: 4 }}>
            <div>
              <h2 className="studio-section-title">Bản Đồ Sân &amp; Cự Ly Di Chuyển</h2>
              <p className="studio-section-desc">Phân bổ quãng đường di chuyển (m) từng VĐV trên sân</p>
            </div>
            <span className="material-symbols-outlined" style={{ color: 'var(--st-primary)' }}>accessibility_new</span>
          </div>

          <div className="studio-court-split">
            <div className="studio-subcard" style={{ display: 'grid', placeItems: 'center', minHeight: 215, position: 'relative' }}>
              <svg viewBox="0 0 160 280" style={{ height: 195, width: 'auto' }} fill="none">
                <rect x="20" y="16" width="120" height="248" rx="4" stroke="#424936" strokeWidth="2" fill="#0f131c" />
                <rect x="20" y="95" width="120" height="90" fill="rgba(76, 215, 246, 0.08)" />
                <line x1="20" y1="95" x2="140" y2="95" stroke="#4cd7f6" strokeWidth="1.2" strokeDasharray="3 3" />
                <line x1="20" y1="185" x2="140" y2="185" stroke="#4cd7f6" strokeWidth="1.2" strokeDasharray="3 3" />
                <line x1="16" y1="140" x2="144" y2="140" stroke="#ccff80" strokeWidth="2.5" />
                <line x1="80" y1="16" x2="80" y2="95" stroke="#31353e" strokeWidth="1.2" />
                <line x1="80" y1="185" x2="80" y2="264" stroke="#31353e" strokeWidth="1.2" />
                <circle cx="52" cy="70" r="10" fill="rgba(249, 115, 22, 0.25)" stroke="#f97316" strokeWidth="1.5" />
                <text x="52" y="74" textAnchor="middle" fill="#ffb690" fontSize="9" fontWeight="700">P3</text>
                <circle cx="108" cy="72" r="10" fill="rgba(249, 115, 22, 0.25)" stroke="#f97316" strokeWidth="1.5" />
                <text x="108" y="76" textAnchor="middle" fill="#ffb690" fontSize="9" fontWeight="700">P4</text>
                <circle cx="52" cy="208" r="10" fill="rgba(204, 255, 128, 0.25)" stroke="#ccff80" strokeWidth="1.5" />
                <text x="52" y="212" textAnchor="middle" fill="#ccff80" fontSize="9" fontWeight="700">P1</text>
                <circle cx="108" cy="205" r="10" fill="rgba(204, 255, 128, 0.25)" stroke="#ccff80" strokeWidth="1.5" />
                <text x="108" y="209" textAnchor="middle" fill="#ccff80" fontSize="9" fontWeight="700">P2</text>
              </svg>
              <span style={{ fontSize: 10, color: 'var(--st-text-dim)', marginTop: 6 }}>
                Lưới chuẩn USAPA 13.4m × 6.1m
              </span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {playerRows.length > 0 ? playerRows.map((p) => (
                <div key={p.label} className="studio-subcard" style={{ padding: '10px 12px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 700, fontSize: 13 }}>
                      VĐV {p.label} · <span style={{ color: 'var(--st-text-dim)', fontWeight: 500 }}>{p.teamLabel}</span>
                    </span>
                    <span
                      className="studio-num"
                      style={{
                        fontWeight: 800,
                        fontSize: 13,
                        color: p.side === 'far' ? 'var(--st-tertiary-soft)' : 'var(--st-primary)',
                      }}
                    >
                      {p.distanceMeters} m
                    </span>
                  </div>
                  <div className="studio-progress-slim" style={{ marginTop: 6 }}>
                    <div
                      style={{
                        width: `${p.sharePct}%`,
                        background: p.side === 'far' ? 'var(--st-tertiary)' : 'var(--st-primary)',
                      }}
                    />
                  </div>
                </div>
              )) : (
                <p style={{ color: 'var(--st-text-dim)', fontSize: 12.5, margin: 0 }}>
                  Chưa có dữ liệu tọa độ di chuyển từng người chơi cho clip này.
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="studio-card studio-col-7" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div className="studio-section-head" style={{ marginBottom: 4 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0 }}>
              <div style={{ width: 34, height: 34, borderRadius: 10, background: 'rgba(76,215,246,0.14)', color: 'var(--st-secondary)', display: 'grid', placeItems: 'center', flex: 'none' }}>
                <span className="material-symbols-outlined">psychology</span>
              </div>
              <div>
                <h2 className="studio-section-title">Tổng Kết Huấn Luyện AI Theo Từng VĐV</h2>
                <p className="studio-section-desc">Điểm mạnh &amp; điểm trọng tâm cần cải thiện xuyên suốt trận đấu</p>
              </div>
            </div>
            <span className="studio-chip is-cyan">{generalFeedback.length} VĐV</span>
          </div>

          {generalFeedback.length > 0 ? (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: 10 }}>
              {generalFeedback.map((g) => (
                <div key={g.id} className="studio-subcard" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
                    <span className="studio-chip is-primary">{g.playerLabel}</span>
                    {g.summary && (
                      <span style={{ fontSize: 11, color: 'var(--st-text-muted)' }}>{g.summary}</span>
                    )}
                  </div>
                  {(g.takeaways || []).map((line, i) => (
                    <div key={i} style={{ fontSize: 12.5, lineHeight: 1.5, color: 'var(--st-text-dim)' }}>
                      <strong style={{ color: i === 0 ? 'var(--st-primary)' : 'var(--st-tertiary-soft)' }}>
                        {i === 0 ? 'Điểm tốt: ' : 'Cần cải thiện: '}
                      </strong>
                      {line}
                    </div>
                  ))}
                </div>
              ))}
            </div>
          ) : (
            <p style={{ margin: 0, fontSize: 13, color: 'var(--st-text-dim)' }}>
              Chưa có tổng kết theo từng VĐV cho clip này. Hãy nhấn <strong>Tạo lại AI</strong> ở bảng Mốc Nhận Xét phía trên để sinh báo cáo mới.
            </p>
          )}
        </div>
      </section>
    </>
  )
}
