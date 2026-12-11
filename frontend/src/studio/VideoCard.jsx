import React from 'react'
import { api } from '../api.js'

function formatDuration(seconds) {
  if (!seconds || seconds <= 0) return '—'
  const m = Math.floor(seconds / 60)
  const s = Math.round(seconds % 60)
  return `${m}:${String(s).padStart(2, '0')}`
}

function formatDateVi(ts) {
  if (!ts) return '—'
  return new Date(Number(ts) * 1000).toLocaleDateString('vi-VN', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

function statusBadge(status) {
  if (status === 'ready') return { label: 'ĐÃ XỬ LÝ', cls: 'is-primary' }
  if (status === 'needs-review') return { label: 'CHỜ TRACKING', cls: 'is-cyan' }
  if (status === 'needs-start') return { label: 'TIẾP TỤC TỰ ĐỘNG', cls: 'is-cyan' }
  return { label: 'ĐANG XỬ LÝ', cls: 'is-orange' }
}

export default function VideoCard({ clip, matchSummary, onClick }) {
  const badge = statusBadge(clip.status)
  const durationStr = formatDuration(clip.durationSeconds)
  const matchType = clip.matchType === 'singles' ? 'ĐÁNH ĐƠN · 2 VĐV' : 'ĐÁNH ĐÔI · 4 VĐV'

  const teamA = matchSummary?.team_a || matchSummary?.teamA
  const teamB = matchSummary?.team_b || matchSummary?.teamB
  const scoreA = teamA?.score ?? teamA?.total_score ?? null
  const scoreB = teamB?.score ?? teamB?.total_score ?? null
  const hasScore = scoreA !== null && scoreB !== null
  const rallyCount = matchSummary?.total_rallies || matchSummary?.totalRallies || null

  return (
    <div className="studio-video-card" onClick={onClick} role="button" tabIndex={0}>
      {/* Thumbnail */}
      <div className="studio-video-card-thumb">
        <span className={`studio-video-card-badge ${badge.cls}`}>{badge.label}</span>
        <img
          src={api.thumbnailUrl(clip.id)}
          alt={clip.filename}
          loading="lazy"
          onError={(e) => { e.target.style.display = 'none' }}
        />
        {clip.status === 'ready' && (
          <div className="studio-video-card-play">
            <span className="material-symbols-outlined">play_arrow</span>
          </div>
        )}
        <span className="studio-video-card-duration">{durationStr}</span>
      </div>

      {/* Info */}
      <div className="studio-video-card-info">
        <div className="studio-video-card-type">{matchType}</div>
        <div className="studio-video-card-title">{clip.filename}</div>
        {rallyCount && (
          <div className="studio-video-card-rallies">{rallyCount} pha bóng</div>
        )}

        {hasScore && (
          <div className="studio-video-card-score">
            <div className="studio-video-card-team">
              <span className="studio-video-card-dot is-a" />
              <span>Đội A</span>
              <span className="studio-video-card-score-num">{scoreA}</span>
            </div>
            <div className="studio-video-card-team">
              <span className="studio-video-card-dot is-b" />
              <span>Đội B</span>
              <span className="studio-video-card-score-num">{scoreB}</span>
            </div>
          </div>
        )}

        <div className="studio-video-card-footer">
          <span className="studio-video-card-date">{formatDateVi(clip.uploadedAt)}</span>
          {clip.status === 'ready' && (
            <span className="studio-video-card-link">Xem video & phân tích →</span>
          )}
        </div>
      </div>
    </div>
  )
}
