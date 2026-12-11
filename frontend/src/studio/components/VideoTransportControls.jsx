import React from 'react'
import { formatTimestampLabel } from '../../pickleiq/processingAdapter.js'

const SPEED_OPTIONS = [.25, .5, .75, 1, 1.5]
export default function VideoTransportControls({ currentTime, duration, isPlaying, isMuted, playbackRate,
  onTogglePlay, onToggleMute, onStepFrame, onStepSeconds, onRateChange, children }) {
  return <div className="studio-hud-transport" aria-label="Thanh điều khiển phát video">
    <div className="studio-transport-left">
      <button type="button" className="studio-hud-icon-btn" title={isMuted ? 'Bật tiếng' : 'Tắt tiếng'}
        aria-label={isMuted ? 'Bật tiếng' : 'Tắt tiếng'} onClick={onToggleMute}>
        <span className="material-symbols-outlined" aria-hidden="true">{isMuted ? 'volume_off' : 'volume_up'}</span>
      </button>
      <span className="studio-mono studio-transport-time">{formatTimestampLabel(currentTime)} / {formatTimestampLabel(duration)}</span>
    </div>
    <div className="studio-transport-center">
      <button type="button" className="studio-hud-icon-btn" title="Lùi 1 frame" aria-label="Lùi 1 frame" onClick={() => onStepFrame(-1)}>
        <span className="material-symbols-outlined" aria-hidden="true">skip_previous</span>
      </button>
      <button type="button" className="studio-hud-icon-btn" title="Lùi 1 giây" aria-label="Lùi 1 giây" onClick={() => onStepSeconds(-1)}>
        <span className="material-symbols-outlined" aria-hidden="true">fast_rewind</span>
      </button>
      <button type="button" className="studio-hud-play-btn" title={isPlaying ? 'Tạm dừng' : 'Phát'}
        aria-label={isPlaying ? 'Tạm dừng' : 'Phát'} onClick={onTogglePlay}>
        {isPlaying ? <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <rect x="6" y="4" width="4.5" height="16" rx="1.2" /><rect x="13.5" y="4" width="4.5" height="16" rx="1.2" />
        </svg> : <svg width="17" height="17" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" style={{ marginLeft: 2 }}>
          <path d="M7.5 4.8a1 1 0 0 1 1.52-.85l11.2 7.2a1 1 0 0 1 0 1.7l-11.2 7.2A1 1 0 0 1 7.5 19.2V4.8Z" />
        </svg>}
      </button>
      <button type="button" className="studio-hud-icon-btn" title="Tiến 1 giây" aria-label="Tiến 1 giây" onClick={() => onStepSeconds(1)}>
        <span className="material-symbols-outlined" aria-hidden="true">fast_forward</span>
      </button>
      <button type="button" className="studio-hud-icon-btn" title="Tiến 1 frame" aria-label="Tiến 1 frame" onClick={() => onStepFrame(1)}>
        <span className="material-symbols-outlined" aria-hidden="true">skip_next</span>
      </button>
    </div>
    <div className="studio-transport-right" role="group" aria-label="Tốc độ phát">
      {SPEED_OPTIONS.map(speed => <button key={speed} type="button"
        className={`studio-speed-btn${playbackRate === speed ? ' is-active' : ''}`}
        aria-label={`Tốc độ ${speed}x`} aria-pressed={playbackRate === speed} onClick={() => onRateChange(speed)}>{speed}x</button>)}
    </div>
    {children}
  </div>
}
