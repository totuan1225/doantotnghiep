import React, { useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../api.js'
import VideoPreview from '../pickleiq/components/VideoPreview.jsx'
import VideoTransportControls from './components/VideoTransportControls.jsx'
import RallySelector from './components/RallySelector.jsx'
import PlayerHeatmap from './components/PlayerHeatmap.jsx'
import FullscreenPlaybackControls from './components/FullscreenPlaybackControls.jsx'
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
  summarizeShotZones,
} from './studioStats.js'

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
  onRefreshMatchSummary,
  onOpenSettings,
}) {
  const playerRef = useRef(null)
  const scrubbingRef = useRef(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [mediaDuration, setMediaDuration] = useState(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const [isMuted, setIsMuted] = useState(false)
  const [playbackRate, setPlaybackRate] = useState(1.0)
  const [rallyOnlyMode, setRallyOnlyMode] = useState(true)
  const [selectedTipId, setSelectedTipId] = useState(initialTipId || null)
  const [coverageJobBusy, setCoverageJobBusy] = useState(false)
  const [coverageJobMessage, setCoverageJobMessage] = useState('')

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
  const playerRows = useMemo(() => buildPlayerCourtRows(matchSummary), [matchSummary])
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

  // A report selection belongs to this visit to a clip. Explicit initial
  // targets are applied below, after this reset, when navigating from a tip.
  useEffect(() => { setSelectedTipId(null) }, [videoId])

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

  const runCoveragePass2 = async () => {
    if (!videoId || coverageJobBusy) return
    setCoverageJobBusy(true)
    setCoverageJobMessage('Đang đưa các vùng cần rà vào hàng đợi Pass 2…')
    try {
      const result=await api.processCoverageGaps(videoId)
      if (result.status==='already_covered') {
        setCoverageJobMessage('Các vùng nghi vấn đã có dữ liệu Pass 2.')
        await onRefreshMatchSummary?.(videoId)
        setCoverageJobBusy(false)
        return
      }
      setCoverageJobMessage(`Đã đưa ${result.windows || 0} vùng vào hàng đợi Pass 2 bổ sung.`)
    } catch (error) {
      setCoverageJobMessage(error?.message || 'Không thể chạy Pass 2 bổ sung.')
      setCoverageJobBusy(false)
    }
  }

  useEffect(() => {
    if (!coverageJobBusy || !videoId || !onRefreshMatchSummary) return undefined
    let cancelled=false
    const poll=async () => {
      try {
        const summary=await onRefreshMatchSummary(videoId)
        if (cancelled) return
        const candidates=summary?.rally_coverage?.candidates || []
        const pending=candidates.filter((candidate) => candidate.pass2_status !== 'processed').length
        if (candidates.length===0 || pending===0) {
          setCoverageJobMessage('Pass 2 bổ sung đã hoàn tất. Đang cập nhật thống kê…')
          setCoverageJobBusy(false)
        } else {
          const ready=candidates.length-pending
          setCoverageJobMessage(`Pass 2 bổ sung đang chạy: ${ready}/${candidates.length} vùng đã có dữ liệu.`)
        }
      } catch {
        // A transient summary read should not cancel the background job.
      }
    }
    const timer=window.setInterval(poll,5000)
    poll()
    return () => { cancelled=true; window.clearInterval(timer) }
  }, [coverageJobBusy,videoId,onRefreshMatchSummary])

  const teamA = matchSummary?.teamA || { label: 'Đội A', players: [], score: null }
  const teamB = matchSummary?.teamB || { label: 'Đội B', players: [], score: null }
  const readyClips = clips.filter((c) => c.status === 'ready')
  const teamATotalScore = (Number(teamA.score) || 0) + (Number(teamB.score) || 0)
  const teamASharePct = teamA.score !== null && teamB.score !== null && teamATotalScore > 0
    ? Math.round((teamA.score * 100) / teamATotalScore)
    : 50
  const coverageCandidates = matchSummary?.rallyCoverage?.candidates || []
  const uncoveredNotProcessed = coverageCandidates.filter((candidate) => ['not_processed','partial'].includes(candidate.pass2_status)).length
  const confirmedGapShots = Number(matchSummary?.metricQuality?.shots?.manual_confirmed_gap_shots || 0)
  const reviewedCoverageRegions = Number(matchSummary?.rallyCoverage?.reviewed_candidate_count || 0)
  const excludedCoverageRegions = Number(matchSummary?.rallyCoverage?.excluded_non_play_region_count || 0)

  const transportProps = {
    currentTime, duration: effectiveDuration, isPlaying, isMuted, playbackRate,
    onTogglePlay: togglePlay, onToggleMute: toggleMute, onStepFrame: stepFrame,
    onStepSeconds: stepSeconds, onRateChange: setPlaybackRate,
  }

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
      <section className="studio-bento-12 studio-analysis-layout" style={{ alignItems: 'start' }}>
        {/* LEFT: VIDEO STAGE + RALLY FEEDBACK SELECTOR */}
        <div className="studio-col-8 studio-analysis-stack">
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
                seekInteractionRef={scrubbingRef}
                onMutedChange={setIsMuted}
                renderFullscreenControls={({ onExit }) => (
                  <FullscreenPlaybackControls key={videoId} playerRef={playerRef} scrubbingRef={scrubbingRef}
                    {...transportProps} segments={segments} activeIndex={activeSegmentIndex}
                    rallyOnly={rallyOnlyMode} onSeek={seekVideo} onSelectRally={seekToRally} onExit={onExit} />
                )}
                showControls={false}
                hideCaption={true}
              />
            </div>

            {videoUrl && <VideoTransportControls {...transportProps} />}

          </div>

          {/* CLICKABLE RALLY CARDS STRIP */}
          {(segments.length > 0 || annotatedTips.length > 0 || videoUrl) && <RallySelector key={videoId}
            segments={segments} activeIndex={activeSegmentIndex} onSelect={seekToRally}
            currentTime={currentTime} tips={annotatedTips} selectedTipId={selectedTipId} onSelectFeedback={selectFeedback} />}

          <div className="studio-card">
            <PlayerHeatmap key={videoId} videoId={videoId} activeSegment={activeSegment} fps={fps} />

            <div className="studio-chart-sub3">
              <div className="studio-subcard">
                <div className="studio-kpi-label">Thời lượng đoạn phân tích</div>
                <div style={{ fontSize: 17, fontWeight: 800, marginTop: 4 }} className="studio-num">
                  {formatMatchDurationVi(matchSummary?.activeDurationSeconds || 0)}
                </div>
                <div style={{ fontSize: 11.5, color: 'var(--st-primary)', marginTop: 2 }}>
                  Tổng thời gian các đoạn được giữ
                </div>
              </div>
              <div className="studio-subcard">
                <div className="studio-kpi-label">Kết quả pha xác định</div>
                <div style={{ fontSize: 17, fontWeight: 800, color: 'var(--st-secondary)', marginTop: 4 }} className="studio-num">
                  {matchSummary?.determinedRallies ?? 0} / {segments.length} pha
                </div>
                <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)', marginTop: 2 }}>
                  Chỉ tính pha có bằng chứng kết thúc
                </div>
              </div>
              <div className="studio-subcard">
                <div className="studio-kpi-label">Cường độ trung bình</div>
                <div style={{ fontSize: 17, fontWeight: 800, color: 'var(--st-primary)', marginTop: 4 }} className="studio-num">
                  {matchSummary?.avgShotsPerRally != null ? `${Number(matchSummary.avgShotsPerRally).toFixed(1)} cú / pha` : '—'}
                </div>
                <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)', marginTop: 2 }}>
                  {matchSummary?.avgShotsPerRally != null ? 'Từ cú chạm bóng đã xác nhận' : 'Chưa xác nhận đủ các cú chạm bóng'}
                </div>
              </div>
            </div>
          </div>

          <div className="studio-card studio-court-distances" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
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

        </div>

        {/* RIGHT 4 COLS: MATCH RESULTS SCOREBOARD + DIAGNOSTIC GAUGE + TIMESTAMP FEEDBACK + NOTES */}
        <div className="studio-col-4 studio-analysis-stack">
          {/* KẾT QUẢ TRẬN ĐẤU & CHẨN ĐOÁN AI CARD */}
          <div className="studio-card studio-match-results" aria-label="Kết quả trận đấu" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span className="material-symbols-outlined" style={{ color: 'var(--st-primary)' }}>smart_toy</span>
                <h2 style={{ margin: 0, fontSize: 16, fontWeight: 800 }} className="studio-headline">
                  Kết Quả Trận Đấu &amp; AI
                </h2>
              </div>
              <span className="studio-chip">{matchSummary?.statusLabel || 'ĐANG KIỂM TRA'}</span>
            </div>
            <p className="studio-match-quality-note" style={{ margin: 0, fontSize: 12, lineHeight: 1.6, color: 'var(--st-text-dim)' }}>
              Đã xử lý video. Tổng cú đánh và kết quả toàn trận cần đủ bằng chứng trước khi công bố.
              {matchSummary?.metricQuality?.calibration?.status !== 'passed' && ' Cần kiểm tra hiệu chỉnh sân để tính quãng đường.'}
            </p>

            <div className="studio-kpi-grid-4 studio-match-kpis">
              <div className="studio-kpi-card">
                <div className="studio-kpi-head">
                  <span className="studio-kpi-label">Pha bóng phát hiện</span>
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
                  <span className="studio-kpi-label">Cú đánh ước tính</span>
                  <span className="material-symbols-outlined" style={{ color: 'var(--st-secondary)' }}>timer</span>
                </div>
                <div className="studio-kpi-value-row">
                  <span className="studio-kpi-numeral studio-num">{matchSummary?.totalShots ?? '—'}</span>
                  <span className="studio-mono" style={{ fontSize: 12, color: 'var(--st-secondary)' }}>cú</span>
                </div>
                <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)' }}>
                  {matchSummary?.avgShotsPerRally != null
                    ? confirmedGapShots
                      ? `Có ${confirmedGapShots} cú xác nhận ngoài pha · TB ${Number(matchSummary.avgShotsPerRally).toFixed(1)} cú/pha`
                      : `Trong ${matchSummary?.totalRallies ?? 0} pha đã nhận diện · TB ${Number(matchSummary.avgShotsPerRally).toFixed(1)} cú/pha`
                    : 'Chưa xác định đủ cú chạm bóng'}
                  {Number(matchSummary?.rallyCoverage?.candidate_count || 0) > 0
                    ? reviewedCoverageRegions
                      ? ` · Đã phân loại ${reviewedCoverageRegions} vùng, loại ${excludedCoverageRegions} vùng nghỉ/chuẩn bị`
                      : ` · Còn ${matchSummary.rallyCoverage.candidate_count} vùng hoạt động ngoài pha cần rà${uncoveredNotProcessed ? `, ${uncoveredNotProcessed} vùng chưa chạy Pass 2` : ''}`
                    : ' · Chưa xác minh là tổng cú đánh toàn video'}
                </div>
                {uncoveredNotProcessed > 0 && (
                  <div style={{ marginTop: 7 }}>
                    <button type="button" className="studio-btn-secondary is-accent-cyan" disabled={coverageJobBusy}
                      onClick={runCoveragePass2}>
                      {coverageJobBusy ? 'Đang chạy Pass 2 bổ sung…' : `Phân tích bổ sung ${uncoveredNotProcessed} vùng`}
                    </button>
                    {coverageJobMessage && <div style={{ marginTop: 5, fontSize: 11, color: 'var(--st-secondary)' }}>{coverageJobMessage}</div>}
                  </div>
                )}
              </div>

              <div className="studio-kpi-card">
                <div className="studio-kpi-head">
                  <span className="studio-kpi-label">VĐV di chuyển nhiều nhất</span>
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
                  {matchSummary?.primaryPlayerLabel ? `Ước tính: ${matchSummary.primaryPlayerLabel}` : 'Chưa đủ dữ liệu đo quãng đường'}
                </div>
              </div>

              <div className="studio-kpi-card">
                <div className="studio-kpi-head">
                  <span className="studio-kpi-label">Đoạn phát dài nhất</span>
                  <span className="material-symbols-outlined" style={{ color: 'var(--st-primary)' }}>bolt</span>
                </div>
                <div className="studio-kpi-value-row">
                  <span className="studio-kpi-numeral studio-num">
                    {matchSummary?.longestSegmentSeconds > 0 ? Number(matchSummary.longestSegmentSeconds).toFixed(1) : '—'}
                  </span>
                  <span className="studio-mono" style={{ fontSize: 12, color: 'var(--st-secondary)' }}>giây</span>
                </div>
                <div style={{ fontSize: 11.5, color: 'var(--st-secondary)' }}>
                  Theo thời gian của đoạn phát
                </div>
              </div>
            </div>

            <div className="studio-subcard" style={{ fontSize: 12, lineHeight: 1.6 }}>
              <strong>Số pha thắng có bằng chứng</strong>
              <div style={{ color: 'var(--st-text-dim)' }}>
                Xác định {matchSummary?.determinedRallies ?? 0} / {matchSummary?.totalRallies ?? segments.length} pha.
                {' '}Đây là số pha thắng, không phải điểm trận đấu.
              </div>
            </div>

            <div className="studio-kpi-label" style={{ marginTop: 2 }}>SỐ PHA THẮNG ĐƯỢC AI XÁC ĐỊNH</div>
            {/* Rally wins are evidence counts, kept separate from the rules-based score above. */}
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
                <span style={{ color: 'var(--st-text-dim)' }}>Tỷ lệ pha thắng đã xác định</span>
                <span style={{ color: 'var(--st-primary)' }} className="studio-num">
                  {teamATotalScore > 0 ? `${teamASharePct}% / ${100 - teamASharePct}%` : 'Chưa xác định'}
                </span>
              </div>
              <div className="studio-progress-slim" style={{ marginTop: 8, height: 8, visibility: teamATotalScore > 0 ? 'visible' : 'hidden' }}>
                <div style={{ width: `${teamASharePct}%`, background: 'var(--st-tertiary)' }} />
                <div style={{ width: '3px', background: 'var(--st-surface-lowest)' }} />
                <div style={{ width: `${100 - teamASharePct}%`, background: 'var(--st-primary)' }} />
              </div>
            </div>
          </div>

          {/* CÀI ĐẶT NHẬN XÉT & GHI CHÚ HLV */}
          <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
                <span className="material-symbols-outlined" style={{ color: 'var(--st-primary)' }}>record_voice_over</span>
                <h3 style={{ margin: 0, fontSize: 15, fontWeight: 800 }} className="studio-headline">
                  Cài Đặt AI &amp; Ghi Chú HLV
                </h3>
              </div>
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
          <div className="studio-card studio-shot-zones" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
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
            <div className="studio-coaching-summary" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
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
                <div className="studio-player-feedback-grid">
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
          </div>

        </div>
      </section>


    </>
  )
}
