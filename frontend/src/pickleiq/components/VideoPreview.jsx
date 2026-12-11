import React, { useEffect, useRef, useState } from 'react'
import { findActiveRallySegment, resolveRallySkipTarget, SEGMENT_BOUNDARY_EPS_S } from '../processingAdapter.js'
import { ballFrameBounds, playerFrameBounds, ballTrailOptions, drawBall, drawPlayers, ensureChunks, entryAt, layoutCanvas, newCache } from '../../overlayDraw.js'
import { sourceFrame, videoFrameClock } from '../../videoFrameClock.js'

export default function VideoPreview({ previewUrl, localFile, previewKind, playerRef,
  skipSegments = null, overlaySegments = null, overlayVideoId = null, overlayFps = 30,
  onTimeChange = null, onDurationChange = null,
  showControls = true, playbackRate = 1, onPlayingChange = null,
  hideCaption = false, className = '', renderFullscreenControls = null,
  seekInteractionRef = null, onMutedChange = null }) {
  const [localUrl, setLocalUrl] = useState(null)
  const videoUrl = previewUrl || localUrl
  const figureRef = useRef(null)
  const internalRef = useRef(null)
  const canvasRef = useRef(null)
  const skipSegmentsRef = useRef(skipSegments)
  skipSegmentsRef.current = skipSegments
  const overlaySegmentsRef = useRef(overlaySegments)
  overlaySegmentsRef.current = overlaySegments
  const onTimeChangeRef = useRef(onTimeChange)
  onTimeChangeRef.current = onTimeChange
  const onDurationChangeRef = useRef(onDurationChange)
  onDurationChangeRef.current = onDurationChange
  const onPlayingChangeRef = useRef(onPlayingChange)
  onPlayingChangeRef.current = onPlayingChange
  const lastSkipRef = useRef({ target: null, at: 0 })
  const applyRallySkipRef = useRef(null)
  const [showOverlay, setShowOverlay] = useState(true)
  const [showBall, setShowBall] = useState(true)
  const showBallRef = useRef(showBall)
  showBallRef.current = showBall
  const [isFs, setIsFs] = useState(false)
  const [mediaError, setMediaError] = useState('')
  const [isBuffering, setIsBuffering] = useState(false)
  const isBufferingRef = useRef(isBuffering)
  isBufferingRef.current = isBuffering

  useEffect(() => {
    setMediaError('')
    setIsBuffering(false)
  }, [videoUrl])

  useEffect(() => {
    const v = internalRef.current
    if (v && Number.isFinite(Number(playbackRate)) && Number(playbackRate) > 0) {
      v.playbackRate = Number(playbackRate)
    }
  }, [playbackRate, videoUrl])

  useEffect(() => {
    if (!localFile) {
      setLocalUrl(null)
      return undefined
    }
    const nextUrl = URL.createObjectURL(localFile)
    setLocalUrl(nextUrl)
    return () => URL.revokeObjectURL(nextUrl)
  }, [localFile])

  // Pass 2 detections drawn on a canvas over the original video — same stored
  // metadata the dev tool's Task 2 tab renders (see overlayDraw.js), minus the
  // debug layers. Only valid because every screen that passes overlayVideoId
  // plays the SOURCE timeline, so frame = currentTime * fps lines up.
  useEffect(() => {
    if (!overlayVideoId || !showOverlay || !videoUrl) return undefined
    const cache = newCache()
    const boxRef = { current: '' }
    const fps = overlayFps || 30
    const ballOptions = ballTrailOptions(fps)
    const clock = videoFrameClock(internalRef.current)
    let raf
    const tick = () => {
      raf = requestAnimationFrame(tick)
      const v = internalRef.current
      const cv = canvasRef.current
      if (!v || !cv || !v.videoWidth) return
      if (cv.width !== v.videoWidth || cv.height !== v.videoHeight) {
        cv.width = v.videoWidth
        cv.height = v.videoHeight
      }
      layoutCanvas(v, cv, boxRef)
      const g = cv.getContext('2d')
      g.clearRect(0, 0, cv.width, cv.height)
      // currentTime moves to the seek target before the browser replaces the
      // displayed image. Avoid drawing target-frame detections over the old
      // decoded frame while seeking or buffering.
      if (v.seeking || v.readyState < 2 || isBufferingRef.current) return
      const segments = skipSegmentsRef.current
      let activeSeg = null
      if (segments?.length) {
        activeSeg = findActiveRallySegment(segments, v.currentTime)
        if (!activeSeg) {
          if (!v.paused && !v.seeking) {
            applyRallySkipRef.current?.(v, { allowRestartFromEnd: false })
          }
          return
        }
      }
      const mediaTime = clock.read()
      const frame = sourceFrame(mediaTime, fps)
      if (frame == null) return
      cv.dataset.sourceFrame = String(frame)
      ensureChunks(cache, overlayVideoId, 'pass2', frame, ballOptions.trailFrames)
      const minFrame = activeSeg ? Math.floor(activeSeg.startSeconds * fps) : -Infinity
      const ballBounds = ballFrameBounds(overlaySegmentsRef.current ?? segments, frame, fps)
      const playerBounds = playerFrameBounds(overlaySegmentsRef.current ?? segments, frame, fps)
      const entry = entryAt(cache, frame, { minFrame, maxLookback: 4 })
      if (ballBounds && showBallRef.current) drawBall(g, cache, frame, entry, {
        events: false,
        minFrame: ballBounds.startFrame,
        maxFrame: ballBounds.endFrame,
        ...ballOptions,
        sanitizeTrail: true,
        ribbon: true,
      })
      if (playerBounds) drawPlayers(g, cache, frame, entryAt(cache, frame, { minFrame: playerBounds.startFrame, maxLookback: 4 }), {
        markerStyle: 'foot-ring',
        staleLookback: 4, minFrame: playerBounds.startFrame, maxFrame: playerBounds.endFrame, showUnknownLabels: false,
        maxPredictionFrames: Math.max(1, Math.floor(fps * .2)) })
    }
    raf = requestAnimationFrame(tick)
    return () => { cancelAnimationFrame(raf); clock.stop() }
  }, [overlayVideoId, overlayFps, showOverlay, videoUrl])

  // Fullscreen the FIGURE WRAPPER (video + canvas together), not the raw <video> —
  // otherwise the browser's native fullscreen shows only the video and the
  // overlay canvas (a sibling) disappears. The native fullscreen button on the
  // <video> controls is disabled via controlsList="nofullscreen".
  useEffect(() => {
    const onFs = () => {
      const active = document.fullscreenElement || document.webkitFullscreenElement
      setIsFs(active === figureRef.current)
      // If native video element was somehow directly promoted to fullscreen
      // (e.g. browser shortcut or context menu), transfer it to the figure wrapper:
      if (active === internalRef.current && figureRef.current) {
        document.exitFullscreen?.().then(() => {
          figureRef.current?.requestFullscreen?.()
        }).catch(() => { })
      }
    }
    document.addEventListener('fullscreenchange', onFs)
    document.addEventListener('webkitfullscreenchange', onFs)
    return () => {
      document.removeEventListener('fullscreenchange', onFs)
      document.removeEventListener('webkitfullscreenchange', onFs)
    }
  }, [])

  const exitFullscreen = () => {
    if (!(document.fullscreenElement || document.webkitFullscreenElement)) return
    if (document.exitFullscreen) document.exitFullscreen().catch(() => { })
    else if (document.webkitExitFullscreen) document.webkitExitFullscreen()
  }

  const toggleFullscreen = () => {
    const active = document.fullscreenElement || document.webkitFullscreenElement
    if (active) {
      exitFullscreen()
    } else if (figureRef.current) {
      if (figureRef.current.requestFullscreen) figureRef.current.requestFullscreen().catch(() => { })
      else if (figureRef.current.webkitRequestFullscreen) figureRef.current.webkitRequestFullscreen()
    }
  }

  const setRefs = (node) => {
    internalRef.current = node
    if (playerRef) playerRef.current = node
  }

  const applyRallySkip = (video, { allowRestartFromEnd = false } = {}) => {
    const segments = skipSegmentsRef.current
    if (!video || !segments?.length || video.seeking || seekInteractionRef?.current) return false
    const target = resolveRallySkipTarget(segments, video.currentTime)
    if (target === 'end') {
      if (allowRestartFromEnd) {
        const first = segments[0]
        const safeStart = Math.min(first.endSeconds, first.startSeconds + 0.02)
        lastSkipRef.current = { target: first.startSeconds, at: performance.now() }
        video.currentTime = safeStart
        return true
      }
      video.pause()
      return true
    }
    if (typeof target === 'number' && target - video.currentTime > SEGMENT_BOUNDARY_EPS_S) {
      const now = performance.now()
      if (lastSkipRef.current.target === target && now - lastSkipRef.current.at < 350) {
        return false
      }
      lastSkipRef.current = { target, at: now }
      const seg = segments.find((s) => s.startSeconds === target)
      const safeTarget = seg ? Math.min(seg.endSeconds, target + 0.02) : target
      video.currentTime = safeTarget
      return true
    }
    return false
  }
  applyRallySkipRef.current = applyRallySkip

  const onSeeked = () => {
    lastSkipRef.current = { target: null, at: 0 }
    const video = internalRef.current
    if (video) {
      // Seeking can emit `waiting` before this event. If the target frame is
      // already available, clear that transient banner here too; a paused
      // player may not emit another `timeupdate` or `playing` event afterward.
      if (video.readyState >= 2) setIsBuffering(false)
      onTimeChangeRef.current?.(video.currentTime)
    }
  }

  const onPlay = () => {
    const video = internalRef.current
    if (!video) return
    setMediaError('')
    if (Number.isFinite(Number(playbackRate)) && Number(playbackRate) > 0) {
      video.playbackRate = Number(playbackRate)
    }
    applyRallySkip(video, { allowRestartFromEnd: true })
    onPlayingChangeRef.current?.(!video.paused)
    onTimeChangeRef.current?.(video.currentTime)
  }

  const onPlaying = () => {
    const video = internalRef.current
    setMediaError('')
    setIsBuffering(false)
    if (video) onPlayingChangeRef.current?.(!video.paused)
  }

  const onPauseOrEnd = () => {
    const video = internalRef.current
    setIsBuffering(false)
    if (!video) return
    onPlayingChangeRef.current?.(false)
    onTimeChangeRef.current?.(video.currentTime)
  }

  const onTimeUpdate = () => {
    const video = internalRef.current
    if (!video) return
    setIsBuffering(false)
    if (!video.paused) {
      applyRallySkip(video, { allowRestartFromEnd: false })
    }
    onPlayingChangeRef.current?.(!video.paused)
    onTimeChangeRef.current?.(video.currentTime)
  }

  const onLoadedMetadata = () => {
    const video = internalRef.current
    if (!video) return
    setMediaError('')
    if (Number.isFinite(Number(playbackRate)) && Number(playbackRate) > 0) {
      video.playbackRate = Number(playbackRate)
    }
    if (Number.isFinite(video.duration) && video.duration > 0) {
      onDurationChangeRef.current?.(video.duration)
    }
    onPlayingChangeRef.current?.(!video.paused)
    onTimeChangeRef.current?.(video.currentTime)
  }

  const onVideoError = () => {
    const video = internalRef.current
    const code = video?.error?.code
    const msg = code === 2
      ? 'Mất kết nối hoặc gián đoạn khi tải luồng video từ máy chủ.'
      : code === 3
        ? 'Trình duyệt gặp lỗi khi giải mã luồng video MP4/H.264.'
        : code === 4
          ? 'Trình duyệt không hỗ trợ định dạng hoặc codec của video này.'
          : 'Không thể phát video lúc này.'
    setIsBuffering(false)
    setMediaError(msg)
    onPlayingChangeRef.current?.(false)
  }

  const retryVideoLoad = () => {
    const video = internalRef.current
    if (!video) return
    const resumeAt = Number.isFinite(video.currentTime) && video.currentTime > 0 ? video.currentTime : null
    setMediaError('')
    setIsBuffering(true)
    video.load()
    if (resumeAt !== null) {
      video.addEventListener('loadedmetadata', () => {
        try { video.currentTime = resumeAt } catch {}
        video.play().catch(() => {})
      }, { once: true })
    } else {
      video.play().catch(() => {})
    }
  }

  const skipping = Boolean(skipSegments?.length)
  return (
    <figure ref={figureRef} tabIndex={renderFullscreenControls ? 0 : undefined}
      className={`pickleiq-video-preview${isFs ? ' is-fullscreen' : ''}${className ? ` ${className}` : ''}`}>
      {videoUrl ? (
        <video ref={setRefs} src={videoUrl} controls={showControls} controlsList="nofullscreen" preload="metadata"
          onLoadedMetadata={onLoadedMetadata} onLoadedData={() => setIsBuffering(false)}
          onCanPlay={() => setIsBuffering(false)}
          onWaiting={() => { if (!internalRef.current?.paused) setIsBuffering(true) }}
          onStalled={() => { if (!internalRef.current?.paused) setIsBuffering(true) }}
          onPlay={onPlay} onPlaying={onPlaying} onPause={onPauseOrEnd} onEnded={onPauseOrEnd}
          onTimeUpdate={onTimeUpdate} onSeeked={onSeeked} onError={onVideoError}
          onVolumeChange={() => onMutedChange?.(Boolean(internalRef.current?.muted))}
          onClick={() => {
            if (showControls) return
            const v = internalRef.current
            if (!v) return
            if (v.paused) v.play().catch(() => {})
            else v.pause()
          }}
          onDoubleClick={toggleFullscreen}
          style={!showControls ? { cursor: 'pointer' } : undefined}
          aria-label="Video preview" />
      ) : (
        <div className="pickleiq-video-placeholder" role="img" aria-label="Video preview unavailable" />
      )}
      {overlayVideoId && videoUrl && (
        <>
          {showOverlay && <canvas ref={canvasRef} className="pickleiq-video-overlay" />}
        </>
      )}
      {videoUrl && mediaError && (
        <div className="pickleiq-video-status-banner" role="alert">
          <span>{mediaError}</span>
          <button type="button" className="pickleiq-video-retry-btn" onClick={retryVideoLoad}>
            Thử tải lại video
          </button>
        </div>
      )}
      {videoUrl && !mediaError && isBuffering && (
        <div className="pickleiq-video-status-banner" style={{ pointerEvents: 'none', background: 'rgba(6, 9, 16, 0.45)' }}>
          <span>Đang đệm khung hình video...</span>
        </div>
      )}
      {videoUrl && (
        <div className="pickleiq-video-controls-overlay">
          {overlayVideoId && (
            <button type="button" className="pickleiq-video-overlay-toggle pickleiq-ball-toggle"
              aria-pressed={showBall}
              title="Hiện hoặc ẩn đường bóng"
              disabled={!showOverlay}
              onClick={() => setShowBall((on) => !on)}>
              {showBall ? 'Ẩn đường bóng' : 'Hiện đường bóng'}
            </button>
          )}
          {overlayVideoId && (
            <button type="button" className="pickleiq-video-overlay-toggle"
              aria-pressed={showOverlay}
              onClick={() => setShowOverlay((on) => !on)}>
              {showOverlay ? 'Hide tracking' : 'Show tracking'}
            </button>
          )}
          <button type="button" className="pickleiq-video-fs-toggle"
            aria-label={isFs ? 'Exit fullscreen' : 'Fullscreen with tracking'}
            title={isFs ? 'Thu nhỏ (Thoát toàn màn hình)' : 'Phóng to toàn màn hình (giữ khung cử động)'}
            onClick={toggleFullscreen}>
            {isFs ? '✕' : '⛶'}
          </button>
        </div>
      )}
      {videoUrl && isFs && renderFullscreenControls?.({ onExit: exitFullscreen })}
      {!hideCaption && skipping && videoUrl ? (
        <figcaption>Rally-only playback — dead time between rallies is skipped</figcaption>
      ) : !hideCaption && previewKind === 'original-local' && videoUrl ? (
        <figcaption>Original video preview</figcaption>
      ) : null}
    </figure>
  )
}
