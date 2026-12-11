import React from 'react'
import { feedbackPlayerLabel } from '../rallyFeedback.js'
import { translateCategoryVi } from '../studioStats.js'

export default function RallyFeedbackList({ id, title, tips, selectedTipId, onSelect, onClose }) {
  return <section id={id} className="studio-rally-feedback-panel" aria-label={title}>
    <button type="button" className="studio-rally-feedback-heading" aria-expanded="true"
      aria-controls={`${id}-list`} onClick={onClose}>
      <strong>{title}</strong><span aria-hidden="true">⌃</span>
    </button>
    <div id={`${id}-list`} className="studio-rally-feedback-list">
      {tips.map(tip => <button key={tip.id} type="button"
        className={`studio-rally-feedback-item${tip.id === selectedTipId ? ' is-selected' : ''}`}
        aria-pressed={tip.id === selectedTipId}
        aria-label={`Xem nhận xét ${feedbackPlayerLabel(tip)} lúc ${tip.displayLabel}`}
        disabled={!Number.isFinite(tip.sourceTimestampSeconds)} onClick={() => onSelect(tip.id)}>
        <span className="studio-rally-feedback-time studio-mono">{tip.displayLabel}</span>
        <span className="studio-rally-feedback-player">{feedbackPlayerLabel(tip)}</span>
        <span className="studio-rally-feedback-content">{tip.feedback}
          {tip.category && <small>{translateCategoryVi(tip.category)}</small>}
        </span>
        <svg className="studio-rally-feedback-play" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
          <path d="M5 3v10l8-5z" fill="currentColor" />
        </svg>
      </button>)}
    </div>
  </section>
}
