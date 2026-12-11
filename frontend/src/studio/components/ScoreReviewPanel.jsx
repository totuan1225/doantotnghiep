import React, { useEffect, useMemo, useState } from 'react'

const STORAGE_PREFIX = 'pickleiq:score-review:v1:'

function readReview(videoId) {
  if (!videoId || typeof localStorage === 'undefined') return null
  try {
    const value = JSON.parse(localStorage.getItem(`${STORAGE_PREFIX}${videoId}`) || 'null')
    return value?.version === 1 ? value : null
  } catch {
    return null
  }
}

function teamName(team) {
  return team === 'team_a' ? 'Đội A' : team === 'team_b' ? 'Đội B' : 'Chưa rõ'
}

function runSideOutScore(sequence, settings, matchType) {
  let a = Number(settings.startScoreA)
  let b = Number(settings.startScoreB)
  let serving = settings.servingTeam
  let serverNumber = matchType === 'doubles' ? Number(settings.serverNumber) : 1
  for (const winner of sequence) {
    if (winner === serving) {
      if (serving === 'team_a') a += 1
      else b += 1
    } else if (matchType === 'doubles' && serverNumber === 1) {
      serverNumber = 2
    } else {
      serving = serving === 'team_a' ? 'team_b' : 'team_a'
      serverNumber = 1
    }
  }
  return { a, b, serving, serverNumber }
}

function runRallyScore(sequence, settings) {
  let a = Number(settings.startScoreA)
  let b = Number(settings.startScoreB)
  for (const winner of sequence) {
    if (winner === 'team_a') a += 1
    else if (winner === 'team_b') b += 1
  }
  return { a, b, serving: null, serverNumber: null }
}

function SmallButton({ active, children, onClick, title }) {
  return (
    <button type="button" title={title} onClick={onClick} style={{
      border: `1px solid ${active ? 'var(--st-primary)' : 'var(--st-border)'}`,
      borderRadius: 7, padding: '5px 9px', cursor: 'pointer',
      color: active ? 'var(--st-surface-lowest)' : 'var(--st-text-dim)',
      background: active ? 'var(--st-primary)' : 'var(--st-surface-high)',
      fontSize: 11, fontWeight: 750,
    }}>{children}</button>
  )
}

export default function ScoreReviewPanel({ videoId, summary, fps = 30, onSeek }) {
  const rallies = Array.isArray(summary?.rallyMetrics) ? summary.rallyMetrics : []
  const coverage = summary?.rallyCoverage
  const gaps = Array.isArray(coverage?.candidates) ? coverage.candidates : []
  const matchType = summary?.matchType
  const [savedForVideo, setSavedForVideo] = useState(null)
  const [review, setReview] = useState(null)
  const sourceSignature = JSON.stringify({
    rallies: rallies.map((r) => [r.start_frame, r.end_frame]),
    coverageSource: coverage?.source || null,
    gaps: gaps.map((gap) => [gap.id, gap.crossing_count, gap.first_crossing_frame, gap.last_crossing_frame]),
  })

  useEffect(() => {
    if (!videoId || !summary?.rallyCoverage || !rallies.length) return
    const base = {
      version: 1, outcomes: {}, gaps: {}, coverageConfirmed: false,
      startScoreA: '0', startScoreB: '0', servingTeam: '', serverNumber: matchType === 'singles' ? '1' : '2',
      scoringMode: '',
      sourceSignature,
    }
    const saved = readReview(videoId)
    if (saved) {
      base.startScoreA = saved.startScoreA ?? base.startScoreA
      base.startScoreB = saved.startScoreB ?? base.startScoreB
      base.servingTeam = saved.servingTeam ?? base.servingTeam
      base.serverNumber = saved.serverNumber ?? base.serverNumber
      base.scoringMode = saved.scoringMode ?? base.scoringMode
      const validOutcomeKeys = new Set(rallies.map((r) => `${r.start_frame}:${r.end_frame}`))
      base.outcomes = Object.fromEntries(Object.entries(saved.outcomes || {}).filter(([key]) => validOutcomeKeys.has(key)))
      const validGapIds = new Set(gaps.map((gap) => gap.id))
      base.gaps = Object.fromEntries(Object.entries(saved.gaps || {}).filter(([key]) => validGapIds.has(key)))
      if (saved.sourceSignature === sourceSignature) {
        base.coverageConfirmed = Boolean(saved.coverageConfirmed)
      }
    }
    setReview(base)
    setSavedForVideo(videoId || null)
  }, [videoId, matchType, sourceSignature, Boolean(summary?.rallyCoverage), rallies.length])

  useEffect(() => {
    if (!videoId || savedForVideo !== videoId || !review || typeof localStorage === 'undefined') return
    try { localStorage.setItem(`${STORAGE_PREFIX}${videoId}`, JSON.stringify(review)) } catch { /* storage may be disabled */ }
  }, [videoId, savedForVideo, review])

  const suggested = useMemo(() => Object.fromEntries(
    (summary?.outcomeEvidence || []).map((item) => [item.rally_id, item.winner]),
  ), [summary?.outcomeEvidence])

  if (!review || savedForVideo !== videoId) return null

  const setOutcome = (key, winner) => setReview((old) => ({
    ...old, outcomes: { ...old.outcomes, [key]: winner },
  }))
  const setGapDecision = (gap, decision) => setReview((old) => {
    const current = old.gaps[gap.id] || {}
    return { ...old, gaps: { ...old.gaps, [gap.id]: {
      ...current, decision,
      winners: decision === 'missing_rally' ? (current.winners?.length ? current.winners : ['']) : [],
    } } }
  })
  const setGapCount = (gap, count) => setReview((old) => {
    const current = old.gaps[gap.id] || {}
    const winners = [...(current.winners || [])]
    while (winners.length < count) winners.push('')
    return { ...old, gaps: { ...old.gaps, [gap.id]: { ...current, decision: 'missing_rally', winners: winners.slice(0, count) } } }
  })
  const setGapWinner = (gap, index, winner) => setReview((old) => {
    const current = old.gaps[gap.id] || { decision: 'missing_rally', winners: [] }
    const winners = [...(current.winners || [])]
    winners[index] = winner
    return { ...old, gaps: { ...old.gaps, [gap.id]: { ...current, decision: 'missing_rally', winners } } }
  })

  const detected = rallies.map((rally, index) => {
    const key = `${rally.start_frame}:${rally.end_frame}`
    return { kind: 'detected', key, frame: rally.start_frame, index, rally,
      winner: review.outcomes[key] || '', suggestion: suggested[rally.rally_id] || '' }
  })
  const inserted = gaps.flatMap((gap) => {
    const state = review.gaps[gap.id]
    if (state?.decision !== 'missing_rally') return []
    return (state.winners || []).map((winner, index) => ({
      kind: 'missing', key: `${gap.id}:${index}`, frame: gap.start_frame,
      gap, index, winner,
    }))
  })
  const ordered = [...detected, ...inserted].sort((a, b) => a.frame - b.frame
    || Number(b.kind === 'missing') - Number(a.kind === 'missing'))
  const allRalliesDecided = detected.length > 0 && detected.every((r) => ['team_a', 'team_b'].includes(r.winner))
  const allGapsReviewed = coverage?.status === 'no_unassigned_activity_detected'
    || (coverage?.status === 'review_required' && gaps.length > 0 && gaps.every((gap) => {
      const state = review.gaps[gap.id]
      if (state?.decision === 'no_rally') return true
      return state?.decision === 'missing_rally' && state.winners?.length > 0
        && state.winners.every((winner) => winner === 'team_a' || winner === 'team_b')
    }))
  const startA = Number(review.startScoreA)
  const startB = Number(review.startScoreB)
  const startStateValid = Number.isInteger(startA) && startA >= 0 && Number.isInteger(startB) && startB >= 0
    && ['side_out', 'rally'].includes(review.scoringMode)
    && (review.scoringMode === 'rally' || ['team_a', 'team_b'].includes(review.servingTeam))
    && (review.scoringMode === 'rally' || matchType !== 'doubles' || ['1', '2'].includes(String(review.serverNumber)))
  const canPublishScore = matchType && coverage?.status !== 'unavailable' && allRalliesDecided
    && allGapsReviewed && review.coverageConfirmed && startStateValid
  const score = canPublishScore
    ? review.scoringMode === 'rally'
      ? runRallyScore(ordered.map((item) => item.winner), review)
      : runSideOutScore(ordered.map((item) => item.winner), review, matchType)
    : null
  const unknownRallies = detected.filter((item) => !['team_a', 'team_b'].includes(item.winner)).length
  const unreviewedGaps = gaps.filter((gap) => !['no_rally', 'missing_rally'].includes(review.gaps[gap.id]?.decision)).length

  const rowStyle = { padding: '9px 10px', border: '1px solid var(--st-border)', borderRadius: 8,
    display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap' }
  const muted = { fontSize: 11, color: 'var(--st-text-dim)' }

  return (
    <section className="studio-subcard" aria-label="Rà soát pha và tính tỷ số" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
        <strong>Tính tỷ số từ video</strong>
        <span className="studio-chip is-cyan">
          {review.scoringMode === 'rally' ? 'Rally scoring' : review.scoringMode === 'side_out' ? 'Side-out' : 'Chưa chọn luật'}
          {' · '}{matchType === 'singles' ? 'Đơn' : matchType === 'doubles' ? 'Đôi' : 'Chưa rõ thể thức'}
        </span>
      </div>
      <div style={muted}>
        AI đề xuất đội thắng từ các sự kiện bóng quan sát được. Xem lại các pha chưa rõ và các khoảng ngoài danh sách pha; lỗi kết thúc pha vẫn được tính.
      </div>

      <div style={{ ...rowStyle, justifyContent: 'flex-start' }}>
        <label style={muted}>Cách tính điểm <select value={review.scoringMode}
          onChange={(e) => setReview((old) => ({ ...old, scoringMode: e.target.value }))}>
          <option value="">Chọn luật</option><option value="side_out">Side-out</option><option value="rally">Rally scoring</option>
        </select></label>
        <label style={muted}>Điểm đầu Đội A <input type="number" min="0" value={review.startScoreA}
          onChange={(e) => setReview((old) => ({ ...old, startScoreA: e.target.value }))} style={{ width: 52, marginLeft: 5 }} /></label>
        <label style={muted}>Điểm đầu Đội B <input type="number" min="0" value={review.startScoreB}
          onChange={(e) => setReview((old) => ({ ...old, startScoreB: e.target.value }))} style={{ width: 52, marginLeft: 5 }} /></label>
        {review.scoringMode === 'side_out' && <label style={muted}>Đội giao hiện tại lúc đầu clip <select value={review.servingTeam}
          onChange={(e) => setReview((old) => ({ ...old, servingTeam: e.target.value }))}>
          <option value="">Chọn đội</option><option value="team_a">Đội A</option><option value="team_b">Đội B</option>
        </select></label>}
        {review.scoringMode === 'side_out' && matchType === 'doubles' && <label style={muted}>Người giao lúc đầu clip <select value={review.serverNumber}
          onChange={(e) => setReview((old) => ({ ...old, serverNumber: e.target.value }))}>
          <option value="1">Số 1</option><option value="2">Số 2</option>
        </select></label>}
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        <div style={{ ...muted, fontWeight: 750 }}>KẾT QUẢ {detected.length} PHA ĐÃ PHÁT HIỆN · {unknownRallies} CHƯA XÁC NHẬN</div>
        {detected.map((item) => {
          const suggestion = item.suggestion
          const seconds = item.frame / Math.max(1, fps)
          return <div key={item.key} style={rowStyle}>
            <button type="button" onClick={() => onSeek?.(seconds)} style={{ border: 0, background: 'transparent', color: 'var(--st-text)', cursor: 'pointer', padding: 0, fontSize: 12, fontWeight: 750 }}>
              Pha {item.index + 1} · {Math.floor(seconds / 60)}:{String(Math.floor(seconds % 60)).padStart(2, '0')}
            </button>
            <div style={{ display: 'flex', alignItems: 'center', gap: 5, flexWrap: 'wrap' }}>
              {suggestion && <span style={muted}>AI: {teamName(suggestion)}</span>}
              <SmallButton active={item.winner === 'team_a'} onClick={() => setOutcome(item.key, 'team_a')}>Đội A thắng</SmallButton>
              <SmallButton active={item.winner === 'team_b'} onClick={() => setOutcome(item.key, 'team_b')}>Đội B thắng</SmallButton>
              <SmallButton active={item.winner === 'unknown'} onClick={() => setOutcome(item.key, 'unknown')}>Chưa rõ</SmallButton>
            </div>
          </div>
        })}
      </div>

      {coverage?.status === 'unavailable' && <div role="status" style={{ ...muted, color: 'var(--st-error, #f87171)' }}>
        Không có dữ liệu Pass 1 toàn video để kiểm tra pha bị bỏ sót; chưa thể xác nhận tỷ số.
      </div>}
      {gaps.length > 0 && <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        <div style={{ ...muted, fontWeight: 750 }}>KIỂM TRA {gaps.length} KHOẢNG CÓ DẤU HIỆU BÓNG NGOÀI 24 PHA</div>
        {gaps.map((gap) => {
          const state = review.gaps[gap.id] || {}
          return <div key={gap.id} style={{ ...rowStyle, alignItems: 'flex-start' }}>
            <button type="button" onClick={() => onSeek?.(gap.start_seconds)} style={{ border: 0, background: 'transparent', color: 'var(--st-text)', cursor: 'pointer', padding: 0, textAlign: 'left', fontSize: 12 }}>
              {gap.start_seconds.toFixed(1)}–{gap.end_seconds.toFixed(1)} giây · {gap.crossing_count} dấu cắt sân
            </button>
            <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap' }}>
              <SmallButton active={state.decision === 'no_rally'} onClick={() => setGapDecision(gap, 'no_rally')}>Đã xem: không có pha</SmallButton>
              <SmallButton active={state.decision === 'missing_rally'} onClick={() => setGapDecision(gap, 'missing_rally')}>Có pha bị bỏ sót</SmallButton>
            </div>
            {state.decision === 'missing_rally' && <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 6 }}>
              <label style={muted}>Số pha thật trong khoảng này <select value={state.winners?.length || 1} onChange={(e) => setGapCount(gap, Number(e.target.value))}>
                {[1, 2, 3, 4].map((n) => <option key={n} value={n}>{n}</option>)}
              </select></label>
              {(state.winners || []).map((winner, index) => <div key={index} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span style={muted}>Pha thêm {index + 1}:</span>
                <SmallButton active={winner === 'team_a'} onClick={() => setGapWinner(gap, index, 'team_a')}>Đội A</SmallButton>
                <SmallButton active={winner === 'team_b'} onClick={() => setGapWinner(gap, index, 'team_b')}>Đội B</SmallButton>
              </div>)}
            </div>}
          </div>
        })}
      </div>}

      <label style={{ ...rowStyle, justifyContent: 'flex-start', cursor: 'pointer', fontSize: 12 }}>
        <input type="checkbox" checked={Boolean(review.coverageConfirmed)}
          onChange={(e) => setReview((old) => ({ ...old, coverageConfirmed: e.target.checked }))} />
        Tôi đã rà toàn bộ video, kể cả các khoảng giữa pha, và danh sách pha đã đầy đủ.
      </label>

      <div aria-live="polite" style={{ ...rowStyle, background: 'var(--st-surface-lowest)' }}>
        <div>
          <strong>{score ? `Tỷ số đã xác nhận: ${score.a} – ${score.b}` : 'Chưa đủ dữ liệu để chốt tỷ số'}</strong>
          <div style={muted}>
            {score ? (score.serving ? `Đang giao: ${teamName(score.serving)}${matchType === 'doubles' ? ` · người giao ${score.serverNumber}` : ''}` : 'Đã cộng điểm theo rally scoring')
              : `Còn ${unknownRallies} pha chưa chốt, ${unreviewedGaps} khoảng chưa rà; cần chọn luật và trạng thái điểm đầu clip.`}
          </div>
        </div>
        <span style={muted}>Lưu trên trình duyệt này</span>
      </div>
    </section>
  )
}
