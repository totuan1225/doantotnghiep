import React, { useEffect, useMemo, useRef, useState } from 'react'
import Header from './components/Header.jsx'
import Footer from './components/Footer.jsx'
import MatchResultsCard from './components/MatchResultsCard.jsx'
import PrimaryButton from './components/PrimaryButton.jsx'
import RallyTimeline from './components/RallyTimeline.jsx'
import TimestampFeedback from './components/TimestampFeedback.jsx'
import VideoPreview from './components/VideoPreview.jsx'
import { api } from '../api.js'
import {
  buildRallySegments, filterExcludedFeedback, formatTimestampLabel, matchTipToRallySegment,
  normalizeMatchSummary, resolveFeedbackSeekSeconds, SEGMENT_BOUNDARY_EPS_S,
} from './processingAdapter.js'

export default function ResultsScreen({ videoId, analysisResult, pass2Result, localFile, onHome, onPastClips, onTesting }) {
  const [selectedFeedbackId, setSelectedFeedbackId] = useState(null)
  const [currentTime, setCurrentTime] = useState(0)
  const [mediaDuration, setMediaDuration] = useState(null)
  const [rawSummary, setRawSummary] = useState(null)
  const [summaryLoading, setSummaryLoading] = useState(false)
  const playerRef = useRef(null)

  useEffect(() => {
    if (!videoId) {
      setRawSummary(null)
      setSummaryLoading(false)
      return undefined
    }
    const controller = new AbortController()
    setSummaryLoading(true)
    api.getMatchSummary(videoId, { signal: controller.signal })
      .then((data) => setRawSummary(data))
      .catch((err) => {
        if (err?.name !== 'AbortError') setRawSummary(null)
      })
      .finally(() => {
        if (!controller.signal.aborted) setSummaryLoading(false)
      })
    return () => controller.abort()
  }, [videoId])
  const timestampFeedback = useMemo(
    () => filterExcludedFeedback(analysisResult?.timestampFeedback, pass2Result?.excludedSegments, pass2Result?.fps)
      .sort((a, b) => a.sourceTimestampSeconds - b.sourceTimestampSeconds),
    [analysisResult?.timestampFeedback, pass2Result?.excludedSegments, pass2Result?.fps],
  )
  const videoUrl = analysisResult?.finalVideoUrl || pass2Result?.finalVideoUrl
    || pass2Result?.previewUrl || null
  const videoKind = analysisResult?.videoSourceKind || pass2Result?.previewKind || 'original-local'
  // "Cropped" playback without a re-encode: skip the dead time between kept
  // rallies on the original video. Only applies while the displayed video is
  // on the source timeline — a real trimmed export would need remapping.
  const keptSections = analysisResult?.keptSections || pass2Result?.keptSections || []
  const fps = pass2Result?.fps || 30
  const skipSegments = useMemo(
    () => buildRallySegments(keptSections, fps),
    [keptSections, fps],
  )
  // Every video this screen can show is the untrimmed original: either the
  // local File, or api.streamUrl, which serves that same upload (media.py
  // stream_video) — 'stream'/'pass1-output' are just labels for where the URL
  // came from, not different cuts. So the displayed timeline is 'source'
  // unless a real re-encode declares otherwise. The old gate ("no server URL
  // at all") silently disabled rally-only playback AND tip seeking for past
  // clips and resumed sessions, which stream instead of holding a File.
  const displayedTimeline = analysisResult?.finalVideoTimeline || 'source'
  const onSourceTimeline = displayedTimeline === 'source'

  const timelineDuration = useMemo(() => {
    const fallbackEnd = skipSegments.length ? skipSegments[skipSegments.length - 1].endSeconds : 0
    return pass2Result?.durationSeconds || mediaDuration || fallbackEnd
  }, [pass2Result?.durationSeconds, mediaDuration, skipSegments])

  const analyzedTotalSeconds = useMemo(
    () => skipSegments.reduce((sum, seg) => sum + Math.max(0, seg.endSeconds - seg.startSeconds), 0),
    [skipSegments],
  )

  const activeSegmentIndex = useMemo(
    () => skipSegments.findIndex(
      (seg) => currentTime >= seg.startSeconds - SEGMENT_BOUNDARY_EPS_S
        && currentTime <= seg.endSeconds + SEGMENT_BOUNDARY_EPS_S,
    ),
    [skipSegments, currentTime],
  )

  const timelineSections = useMemo(
    () => skipSegments.map((seg, idx) => ({
      id: `rally-${idx + 1}`,
      startFrame: seg.startSeconds * fps,
      endFrame: seg.endSeconds * fps,
      decision: 'kept',
      label: `Pha ${idx + 1}`,
    })),
    [skipSegments, fps],
  )

  const annotatedFeedback = useMemo(
    () => timestampFeedback.map((entry) => {
      if (!onSourceTimeline || !skipSegments.length) return entry
      const matched = matchTipToRallySegment(skipSegments, entry.sourceTimestampSeconds)
      return {
        ...entry,
        rallyNumber: matched?.rallyNumber ?? null,
        rallyRangeLabel: matched
          ? `${formatTimestampLabel(matched.segment.startSeconds)}–${formatTimestampLabel(matched.segment.endSeconds)}`
          : null,
      }
    }),
    [timestampFeedback, onSourceTimeline, skipSegments],
  )

  const timelineMarkers = useMemo(
    () => annotatedFeedback.map((entry) => ({
      id: entry.id,
      timestampSeconds: entry.sourceTimestampSeconds,
      label: `${entry.playerLabel ? `${entry.playerLabel} · ` : ''}${entry.displayLabel}${entry.rallyNumber ? ` (Pha ${entry.rallyNumber})` : ''}`,
      selected: entry.id === selectedFeedbackId,
    })),
    [annotatedFeedback, selectedFeedbackId],
  )

  const seekVideo = (seconds) => {
    const video = playerRef.current
    if (!video || !Number.isFinite(seconds)) return
    const apply = () => { video.currentTime = seconds }
    if (video.readyState >= 1) apply()
    else video.addEventListener('loadedmetadata', apply, { once: true })
    setCurrentTime(seconds)
  }

  const selectFeedback = (feedbackId) => {
    setSelectedFeedbackId(feedbackId)
    const entry = annotatedFeedback.find((item) => item.id === feedbackId)
    if (!entry || !playerRef.current) return
    let seekSeconds = resolveFeedbackSeekSeconds(
      entry,
      displayedTimeline,
      onSourceTimeline ? skipSegments : null,
    )
    if (seekSeconds !== null) {
      if (onSourceTimeline && skipSegments.length) {
        const matchedSeg = skipSegments.find((s) => Math.abs(s.startSeconds - seekSeconds) < 0.005)
        if (matchedSeg) seekSeconds = Math.min(matchedSeg.endSeconds, matchedSeg.startSeconds + 0.02)
      }
      seekVideo(seekSeconds)
    }
  }

  const seekToRally = (startSeconds) => {
    if (!Number.isFinite(startSeconds)) return
    const seg = skipSegments.find((s) => Math.abs(s.startSeconds - startSeconds) < 0.01)
    const target = seg ? Math.min(seg.endSeconds, seg.startSeconds + 0.02) : startSeconds
    seekVideo(target)
  }

  const playerCount = analysisResult?.generalFeedback?.length || 0
  const activeSegment = activeSegmentIndex >= 0 ? skipSegments[activeSegmentIndex] : null
  const matchSummary = useMemo(
    () => normalizeMatchSummary(rawSummary, {
      totalRallies: skipSegments.length,
      durationSeconds: timelineDuration,
    }),
    [rawSummary, skipSegments.length, timelineDuration],
  )
  const footerRight = matchSummary.totalRallies > 0
    ? `${matchSummary.totalRallies} PHA BÓNG`
    : `${playerCount} PLAYERS`

  return (
    <div className="pickleiq-page">
      <Header onHome={onHome} onPastClips={onPastClips} onTesting={onTesting} />
      <main className="pickleiq-results-main" aria-labelledby="pickleiq-results-title">
        <h1 id="pickleiq-results-title">Results</h1>
        <div className="pickleiq-results-divider" />
        <div className="pickleiq-results-layout">
          <div className="pickleiq-results-left">
            <MatchResultsCard summary={matchSummary} loading={summaryLoading} />
          </div>
          <div className="pickleiq-results-right">
            <VideoPreview previewUrl={videoUrl} localFile={localFile}
              previewKind={videoKind} playerRef={playerRef}
              skipSegments={onSourceTimeline ? skipSegments : null}
              overlaySegments={onSourceTimeline ? skipSegments : []}
              overlayVideoId={onSourceTimeline ? videoId : null}
              overlayFps={fps}
              onTimeChange={setCurrentTime}
              onDurationChange={setMediaDuration} />
            {onSourceTimeline && skipSegments.length > 0 && (
              <section className="pickleiq-analyzed-segments" aria-label="Các đoạn được chọn để phân tích">
                <div className="pickleiq-analyzed-header">
                  <span className="pickleiq-results-section-label">
                    ĐOẠN ĐƯỢC PHÂN TÍCH · {skipSegments.length} PHA ({formatTimestampLabel(analyzedTotalSeconds)} / {formatTimestampLabel(timelineDuration)})
                  </span>
                  <span className={`pickleiq-analyzed-status ${activeSegment ? 'is-in-rally' : 'is-dead-time'}`}>
                    {activeSegment
                      ? `Đang xem Pha ${activeSegmentIndex + 1} (${formatTimestampLabel(activeSegment.startSeconds)}–${formatTimestampLabel(activeSegment.endSeconds)})`
                      : 'Ngoài pha bóng (tự động bỏ qua)'}
                  </span>
                </div>
                <RallyTimeline
                  sections={timelineSections}
                  fps={fps}
                  durationSeconds={timelineDuration}
                  onSeek={seekToRally}
                  showBackdrop={false}
                  currentTimeSeconds={currentTime}
                  activeSegmentIndex={activeSegmentIndex}
                  markers={timelineMarkers}
                  onMarkerClick={selectFeedback}
                />
                <div className="pickleiq-rally-chip-list" aria-label="Danh sách các pha bóng được phân tích">
                  {skipSegments.map((seg, idx) => {
                    const isActive = idx === activeSegmentIndex
                    const rangeText = `${formatTimestampLabel(seg.startSeconds)}–${formatTimestampLabel(seg.endSeconds)}`
                    return (
                      <button
                        key={`rally-chip-${idx + 1}`}
                        type="button"
                        className={`pickleiq-rally-chip${isActive ? ' is-active' : ''}`}
                        aria-current={isActive ? 'true' : undefined}
                        onClick={() => seekToRally(seg.startSeconds)}
                      >
                        Pha {idx + 1} · {rangeText}
                      </button>
                    )
                  })}
                </div>
              </section>
            )}
            {annotatedFeedback.length > 0 && (
              <p className="pickleiq-results-section-label pickleiq-timestamps-heading">MỐC NHẬN XÉT KỸ THUẬT</p>
            )}
            <TimestampFeedback entries={annotatedFeedback} selectedId={selectedFeedbackId}
              onSelect={selectFeedback} />
          </div>
        </div>
        <div className="pickleiq-results-cta">
          <PrimaryButton onClick={onHome}>Back to Home</PrimaryButton>
        </div>
      </main>
      <Footer left="ANALYSIS COMPLETE" right={footerRight} />
    </div>
  )
}
