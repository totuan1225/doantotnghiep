import React, { useEffect, useId, useMemo, useRef, useState } from 'react'
import RallyPicker from './RallyPicker.jsx'
import RallyFeedbackList from './RallyFeedbackList.jsx'
import { groupRallyFeedback } from '../rallyFeedback.js'
import { formatPreciseTime } from '../studioStats.js'
import { formatTimestampLabel } from '../../pickleiq/processingAdapter.js'

export default function RallySelector({ segments, activeIndex, onSelect, currentTime = 0,
  tips = [], selectedTipId, onSelectFeedback }) {
  const [expanded, setExpanded] = useState(false)
  const [feedbackRally, setFeedbackRally] = useState(null)
  const panelId = useId()
  const feedbackId = useId()
  const panelRef = useRef(null)
  const feedback = useMemo(() => groupRallyFeedback(tips, segments.length), [tips, segments.length])
  const active = segments[activeIndex]
  useEffect(() => {
    if (!selectedTipId) {
      setFeedbackRally(null)
      return
    }
    const index = feedback.groups.findIndex(group => group.some(tip => tip.id === selectedTipId))
    setFeedbackRally(index >= 0 ? index : feedback.unmatched.some(tip => tip.id === selectedTipId) ? 'unmatched' : null)
  }, [selectedTipId, feedback])
  const openedTips = feedbackRally === 'unmatched' ? feedback.unmatched : feedback.groups[feedbackRally]
  const feedbackTitle = feedbackRally === 'unmatched' ? 'Nhận xét ngoài pha' : `Nhận xét kỹ thuật · Pha ${feedbackRally + 1}`
  const closeFeedback = () => {
    const trigger = panelRef.current?.querySelector('[data-feedback-trigger][aria-expanded="true"]')
    setFeedbackRally(null)
    trigger?.focus({ preventScroll: true })
  }
  const scroll = direction => {
    const list = panelRef.current?.querySelector('.studio-rally-cards-row')
    list?.scrollBy({ left: direction * list.clientWidth * .8, behavior: 'smooth' })
  }
  return <section ref={panelRef} className={`studio-rally-selector${expanded ? ' is-expanded' : ''}`} aria-label="Chọn pha bóng">
    <div className="studio-rally-selector-heading">
      <strong>{segments.length} pha bóng</strong>
      <div className="studio-rally-selector-actions">
        {!expanded && <>
          <button type="button" aria-label="Cuộn pha về trước" onClick={() => scroll(-1)}>‹</button>
          <button type="button" aria-label="Cuộn pha về sau" onClick={() => scroll(1)}>›</button>
        </>}
        <button type="button" aria-expanded={expanded} aria-controls={panelId} onClick={() => setExpanded(value => !value)}>
          {expanded ? 'Thu gọn' : 'Tất cả pha'} <span aria-hidden="true">{expanded ? '▴' : '▾'}</span>
        </button>
      </div>
    </div>
    <div className="studio-rally-status">
      <span className="studio-rally-current-time studio-mono">{formatPreciseTime(currentTime)}</span>
      <span>{active ? `Đang phát: Pha ${activeIndex + 1} (${formatTimestampLabel(active.startSeconds)}–${formatTimestampLabel(active.endSeconds)})`
        : segments.length ? 'Đang ở ngoài pha bóng' : 'Chưa có pha bóng'}</span>
    </div>
    <RallyPicker id={panelId} segments={segments} activeIndex={activeIndex} onSelect={onSelect}
      compact={!expanded} keepActiveVisible feedbackGroups={feedback.groups}
      openFeedbackIndex={feedbackRally} feedbackPanelId={feedbackId}
      onToggleFeedback={index => setFeedbackRally(current => current === index ? null : index)} />
    {feedback.unmatched.length > 0 && <button type="button" className="studio-rally-unmatched"
      data-feedback-trigger aria-expanded={feedbackRally === 'unmatched'}
      aria-controls={feedbackRally === 'unmatched' ? feedbackId : undefined}
      onClick={() => setFeedbackRally(current => current === 'unmatched' ? null : 'unmatched')}>
      Nhận xét ngoài pha ({feedback.unmatched.length}) <span aria-hidden="true">{feedbackRally === 'unmatched' ? '▴' : '▾'}</span>
    </button>}
    {openedTips?.length > 0 && <RallyFeedbackList id={feedbackId} title={feedbackTitle}
      tips={openedTips} selectedTipId={selectedTipId} onSelect={onSelectFeedback} onClose={closeFeedback} />}
    {!tips.length && <p className="studio-rally-no-feedback">Chưa có nhận xét kỹ thuật cho clip này.</p>}
  </section>
}
