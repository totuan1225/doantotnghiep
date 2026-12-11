import React, { useCallback, useEffect, useId, useRef, useState } from 'react'
import { formatTimestampLabel } from '../../pickleiq/processingAdapter.js'
import { resolvePlaybackSeek } from '../playbackSeek.js'
import VideoTransportControls from './VideoTransportControls.jsx'
import RallyPicker from './RallyPicker.jsx'

export default function FullscreenPlaybackControls({ playerRef, scrubbingRef, segments, activeIndex,
  rallyOnly, onSeek, onSelectRally, onExit, ...transport }) {
  const rootRef = useRef(null)
  const toggleRef = useRef(null)
  const timerRef = useRef(null)
  const seekRafRef = useRef(null)
  const transactionRef = useRef(null)
  const hoverRef = useRef(false)
  const latest = useRef(null)
  const [visible, setVisible] = useState(true)
  const [panelOpen, setPanelOpen] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [draft, setDraft] = useState(0)
  const [hoverTime, setHoverTime] = useState(null)
  const panelId = useId()
  latest.current = { ...transport, panelOpen, segments, rallyOnly, onSeek, onExit }

  const wake = useCallback(() => {
    if (!rootRef.current) return
    clearTimeout(timerRef.current)
    setVisible(true)
    timerRef.current = setTimeout(() => {
      const root = rootRef.current
      const figure = playerRef.current?.closest('figure')
      const top = figure?.querySelector('.pickleiq-video-controls-overlay')
      if (!root || playerRef.current?.paused || transactionRef.current || latest.current.panelOpen
          || hoverRef.current || root.querySelector(':focus-visible')
          || top?.matches(':hover') || top?.querySelector(':focus-visible')) return
      setVisible(false)
    }, 3000)
  }, [playerRef])

  useEffect(() => { wake() }, [transport.isPlaying, panelOpen, dragging, wake])
  useEffect(() => {
    const figure = playerRef.current?.closest('figure')
    if (figure) figure.dataset.controlsHidden = String(!visible)
    return () => { if (figure) delete figure.dataset.controlsHidden }
  }, [playerRef, visible])

  useEffect(() => {
    const video = playerRef.current
    const figure = video?.closest('figure')
    if (!figure) return undefined
    const pointerDown = event => {
      wake()
      if (event.target === video) figure.focus({ preventScroll: true })
    }
    const keyboard = event => {
      wake()
      const props = latest.current
      if (event.key === 'Escape' && document.fullscreenElement === figure) {
        event.preventDefault()
        props.onExit()
        return
      }
      if (event.altKey || event.ctrlKey || event.metaKey
          || event.target.closest('input,select,textarea,button,[contenteditable="true"]')) return
      if (event.code === 'Space') { event.preventDefault(); props.onTogglePlay() }
      else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        event.preventDefault()
        const target = resolvePlaybackSeek(video.currentTime + (event.key === 'ArrowLeft' ? -5 : 5),
          props.duration, props.segments, props.rallyOnly)
        if (target !== null) props.onSeek(target)
      } else if (event.key.toLowerCase() === 'f') { event.preventDefault(); props.onExit() }
    }
    figure.addEventListener('pointermove', wake)
    figure.addEventListener('pointerdown', pointerDown)
    figure.addEventListener('keydown', keyboard)
    return () => {
      figure.removeEventListener('pointermove', wake)
      figure.removeEventListener('pointerdown', pointerDown)
      figure.removeEventListener('keydown', keyboard)
      clearTimeout(timerRef.current)
      cancelAnimationFrame(seekRafRef.current)
      const tx = transactionRef.current
      transactionRef.current = null
      tx?.cleanup?.()
      scrubbingRef.current = false
      // Exiting fullscreen during a drag restores the starting state. A clip
      // change/unmount must never start playback on the new source.
      if (tx && tx.video.isConnected && tx.video.src === tx.src) {
        tx.video.currentTime = tx.start
        if (tx.resume) tx.video.play().catch(() => {})
      }
      delete figure.dataset.controlsHidden
    }
  }, [playerRef, scrubbingRef, wake])

  const beginDrag = event => {
    const video = playerRef.current
    if (!video || transactionRef.current) return
    const input = event.currentTarget
    const release = () => finishDrag(false)
    const cancel = () => finishDrag(true)
    const cleanup = () => {
      document.removeEventListener('pointerup', release, true)
      document.removeEventListener('pointercancel', cancel, true)
    }
    transactionRef.current = { video, input, cleanup, src: video.src, start: video.currentTime, resume: !video.paused }
    document.addEventListener('pointerup', release, true)
    document.addEventListener('pointercancel', cancel, true)
    scrubbingRef.current = true
    setDraft(video.currentTime)
    setDragging(true)
    video.pause()
    // Native range owns its thumb capture. A second explicit capture/lost
    // handler can cancel the native drag before its input event is delivered.
    wake()
  }
  const changeSeek = event => {
    const seconds = Number(event.currentTarget.value)
    if (!transactionRef.current) {
      const target = resolvePlaybackSeek(seconds, transport.duration, segments, rallyOnly)
      if (target !== null) onSeek(target)
      wake()
      return
    }
    setDraft(seconds)
    cancelAnimationFrame(seekRafRef.current)
    seekRafRef.current = requestAnimationFrame(() => {
      if (transactionRef.current) latest.current.onSeek(seconds)
    })
  }
  const finishDrag = (cancelled = false) => {
    const tx = transactionRef.current
    if (!tx) return
    cancelAnimationFrame(seekRafRef.current)
    const seconds = cancelled ? tx.start : Number(tx.input.value)
    const props = latest.current
    const target = cancelled ? tx.start : resolvePlaybackSeek(seconds, props.duration, props.segments, props.rallyOnly)
    if (tx.video.src === tx.src && target !== null) props.onSeek(target)
    tx.cleanup()
    transactionRef.current = null
    scrubbingRef.current = false
    setDragging(false)
    setHoverTime(null)
    if (tx.resume && tx.video.src === tx.src) tx.video.play().catch(() => {})
    wake()
  }
  const shownTime = dragging ? draft : transport.currentTime
  const progress = transport.duration > 0 ? Math.max(0, Math.min(100, shownTime / transport.duration * 100)) : 0
  const tooltip = dragging ? draft : hoverTime
  const tooltipPosition = transport.duration > 0 ? Math.max(3, Math.min(97, tooltip / transport.duration * 100)) : 0

  return <div ref={rootRef} className={`studio-fullscreen-ui${visible ? '' : ' is-hidden'}`}
    data-visible={visible} onPointerEnter={() => { hoverRef.current = true; wake() }}
    onPointerLeave={() => { hoverRef.current = false; setHoverTime(null); wake() }}
    onFocusCapture={wake} onBlurCapture={() => queueMicrotask(wake)}>
    {panelOpen && <section className="studio-fullscreen-rallies" aria-label="Bảng chọn pha bóng">
      <div className="studio-fullscreen-rallies-heading">
        <strong>Chọn pha bóng <span>({segments.length})</span></strong>
        <button type="button" className="studio-fs-action" aria-label="Đóng bảng pha bóng"
          onClick={() => { setPanelOpen(false); toggleRef.current?.focus({ preventScroll: true }) }}>Đóng ✕</button>
      </div>
      <RallyPicker id={panelId} segments={segments} activeIndex={activeIndex} onSelect={onSelectRally} compact />
    </section>}
    <div className="studio-fullscreen-seek">
      {tooltip !== null && <output className="studio-fullscreen-seek-tooltip" style={{ left: `${tooltipPosition}%` }}>
        {formatTimestampLabel(tooltip)}
      </output>}
      <input type="range" min="0" max={transport.duration || 1} step="0.01"
        value={Math.min(transport.duration || 1, Math.max(0, shownTime))} disabled={!(transport.duration > 0)}
        style={{ '--seek-progress': `${progress}%` }} aria-label="Tua video"
        aria-valuetext={`${formatTimestampLabel(shownTime)} / ${formatTimestampLabel(transport.duration)}`}
        onPointerDown={beginDrag} onChange={changeSeek}
        onPointerMove={event => {
          const rect = event.currentTarget.getBoundingClientRect()
          setHoverTime(Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)) * transport.duration)
        }} onPointerLeave={() => setHoverTime(null)} />
    </div>
    <VideoTransportControls {...transport} currentTime={shownTime}>
      <div className="studio-fullscreen-actions">
        <button ref={toggleRef} type="button" className={`studio-fs-action${panelOpen ? ' is-active' : ''}`}
          aria-label="Pha bóng" aria-expanded={panelOpen} aria-controls={panelOpen ? panelId : undefined}
          disabled={!segments.length} onClick={() => setPanelOpen(open => !open)}>
          Pha bóng ({segments.length}) <span aria-hidden="true">{panelOpen ? '▾' : '▴'}</span>
        </button>
        <button type="button" className="studio-fs-action" aria-label="Thoát toàn màn hình" title="Thoát toàn màn hình (Esc)"
          onClick={onExit}><span className="material-symbols-outlined" aria-hidden="true">fullscreen_exit</span></button>
      </div>
    </VideoTransportControls>
  </div>
}
