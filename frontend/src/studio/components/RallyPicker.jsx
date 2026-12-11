import React, { useEffect, useRef } from 'react'
import { formatTimestampLabel } from '../../pickleiq/processingAdapter.js'

export default function RallyPicker({ segments, activeIndex, onSelect, compact = false, keepActiveVisible = false, id,
  feedbackGroups, openFeedbackIndex, feedbackPanelId, onToggleFeedback }) {
  const listRef = useRef(null)
  useEffect(() => {
    const list = listRef.current
    const tile = list?.querySelector('[aria-current="true"]')
    if (!tile || (!compact && !keepActiveVisible)) return
    const box = list.getBoundingClientRect()
    const target = tile.getBoundingClientRect()
    const left = target.left < box.left ? target.left - box.left - 3
      : target.right > box.right ? target.right - box.right + 3 : 0
    const top = !compact ? (target.top < box.top ? target.top - box.top - 3
      : target.bottom > box.bottom ? target.bottom - box.bottom + 3 : 0) : 0
    list.scrollBy({ left, top, behavior: 'instant' })
  }, [activeIndex, compact, keepActiveVisible])
  return <div id={id} ref={listRef} className={`studio-rally-cards-row${compact ? ' is-compact' : ''}`}
    role="region" aria-label="Danh sách các pha bóng">
    {segments.map((seg, idx) => {
      const active = idx === activeIndex
      const content = <>
        <div className="studio-rally-tile-heading">
          <span className={`studio-chip ${active ? 'is-primary-solid' : 'is-muted'}`}>
            PHA {idx + 1}{active && <span aria-label="Đang xem"> ▸</span>}
          </span>
          <span className="studio-mono studio-rally-tile-duration">{Math.max(.1, seg.endSeconds - seg.startSeconds).toFixed(1)}s</span>
        </div>
        <div className="studio-mono studio-rally-tile-time">
          {formatTimestampLabel(seg.startSeconds)} – {formatTimestampLabel(seg.endSeconds)}
        </div>
      </>
      const className = `studio-rally-tile${active ? ' is-active' : ''}`
      if (!feedbackGroups) return <button key={`tile-${idx + 1}`} type="button" className={className}
        aria-current={active ? 'true' : undefined} onClick={() => onSelect(seg.startSeconds)}>{content}</button>
      const count = feedbackGroups[idx]?.length || 0
      const open = openFeedbackIndex === idx
      return <div key={`tile-${idx + 1}`} className={`${className} has-feedback-controls`}
        role="group" aria-label={`Pha ${idx + 1}`} aria-current={active ? 'true' : undefined}>
        <button type="button" className="studio-rally-tile-select" aria-label={`Xem pha ${idx + 1}`}
          onClick={() => onSelect(seg.startSeconds)}>{content}</button>
        {count ? <button type="button" className="studio-rally-tile-feedback" data-feedback-trigger
          aria-label={`Xem ${count} nhận xét của pha ${idx + 1}`} aria-expanded={open}
          aria-controls={open ? feedbackPanelId : undefined} onClick={() => onToggleFeedback(idx)}>
          <span className="studio-feedback-dot" aria-hidden="true" />
          <span>{count} nhận xét</span><span className="studio-feedback-chevron" aria-hidden="true">{open ? '▴' : '▾'}</span>
        </button> : <span className="studio-rally-tile-no-feedback">Không có nhận xét</span>}
      </div>
    })}
  </div>
}
