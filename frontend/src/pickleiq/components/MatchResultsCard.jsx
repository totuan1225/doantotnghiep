import React from 'react'
import { formatMatchDurationVi } from '../processingAdapter.js'

function formatTeamSubtitle(team, defaultSideLabel) {
  const players = Array.isArray(team?.players) && team.players.length > 0
    ? team.players.join('–')
    : null
  return players ? `${defaultSideLabel} · ${players}` : defaultSideLabel
}

export default function MatchResultsCard({ summary, loading = false }) {
  const teamA = summary?.teamA || { label: 'Đội A', players: [], score: null }
  const teamB = summary?.teamB || { label: 'Đội B', players: [], score: null }

  const totalRalliesText = summary?.totalRallies != null ? String(summary.totalRallies) : '—'
  const totalShotsText = summary?.totalShots != null ? String(summary.totalShots) : '—'
  const avgShotsText = summary?.avgShotsPerRally != null
    ? Number(summary.avgShotsPerRally).toFixed(1)
    : '—'
  const longestText = summary?.longestRallyShots != null && summary.longestRallyShots > 0
    ? `${summary.longestRallyShots} cú`
    : '—'

  const durationText = formatMatchDurationVi(summary?.durationSeconds)
  const distanceText = summary?.primaryPlayerDistanceMeters != null
    ? `${Math.round(summary.primaryPlayerDistanceMeters)} m`
    : '—'
  const forwardPressureText = summary?.forwardPressurePct != null
    ? `${Math.round(summary.forwardPressurePct)}%`
    : '—'
  const finishingAbilityText = summary?.finishingAbilityPct != null
    ? `${Math.round(summary.finishingAbilityPct)}%`
    : '—'

  const showSparseNote = !loading && (summary?.totalRallies || 0) > 0 && (summary?.determinedRallies || 0) === 0

  return (
    <section className="pickleiq-match-card" aria-labelledby="pickleiq-match-results-title">
      <header className="pickleiq-match-header">
        <span className="pickleiq-match-status-dot" aria-hidden="true" />
        <h2 id="pickleiq-match-results-title" className="pickleiq-match-title">
          KẾT QUẢ TRẬN ĐẤU
        </h2>
        <span className="pickleiq-match-badge">
          {loading ? 'ĐANG TÍNH...' : (summary?.statusLabel || 'ĐÃ PHÂN TÍCH')}
        </span>
      </header>

      <div className="pickleiq-match-divider" />

      <div className="pickleiq-match-teams" aria-label="Tỉ số các đội theo số pha thắng">
        <div className="pickleiq-team-row is-team-a">
          <div className="pickleiq-team-identity">
            <span className="pickleiq-team-dot" aria-hidden="true" />
            <div className="pickleiq-team-text">
              <span className="pickleiq-team-name">{teamA.label || 'Đội A'}</span>
              <span className="pickleiq-team-sub">{formatTeamSubtitle(teamA, 'Sân xa')}</span>
            </div>
          </div>
          <span className="pickleiq-team-score">
            {teamA.score !== null && teamA.score !== undefined ? teamA.score : '—'}
          </span>
        </div>

        <div className="pickleiq-team-row is-team-b">
          <div className="pickleiq-team-identity">
            <span className="pickleiq-team-dot" aria-hidden="true" />
            <div className="pickleiq-team-text">
              <span className="pickleiq-team-name">{teamB.label || 'Đội B'}</span>
              <span className="pickleiq-team-sub">{formatTeamSubtitle(teamB, 'Sân gần')}</span>
            </div>
          </div>
          <span className="pickleiq-team-score">
            {teamB.score !== null && teamB.score !== undefined ? teamB.score : '—'}
          </span>
        </div>
      </div>

      <div className="pickleiq-match-divider" />

      <div className="pickleiq-match-metrics-grid" aria-label="Thống kê pha bóng và cú đánh">
        <div className="pickleiq-match-metric-tile">
          <span className="pickleiq-match-metric-label">Tổng pha bóng</span>
          <span className="pickleiq-match-metric-value">{totalRalliesText}</span>
        </div>
        <div className="pickleiq-match-metric-tile">
          <span className="pickleiq-match-metric-label">Tổng cú đánh</span>
          <span className="pickleiq-match-metric-value">{totalShotsText}</span>
        </div>
        <div className="pickleiq-match-metric-tile">
          <span className="pickleiq-match-metric-label">TB cú / pha</span>
          <span className="pickleiq-match-metric-value">{avgShotsText}</span>
        </div>
        <div className="pickleiq-match-metric-tile">
          <span className="pickleiq-match-metric-label">Pha dài nhất</span>
          <span className="pickleiq-match-metric-value">{longestText}</span>
        </div>
      </div>

      <div className="pickleiq-match-divider" />

      <dl className="pickleiq-match-details" aria-label="Chỉ số thi đấu tổng hợp">
        <div className="pickleiq-match-detail-row">
          <dt>Thời lượng thi đấu</dt>
          <dd>{durationText}</dd>
        </div>
        <div
          className="pickleiq-match-detail-row"
          title={summary?.primaryPlayerLabel ? `VĐV di chuyển nhiều nhất: ${summary.primaryPlayerLabel}` : undefined}
        >
          <dt>Quãng đường VĐV chính</dt>
          <dd>{distanceText}</dd>
        </div>
        <div className="pickleiq-match-detail-row">
          <dt>Forward Pressure</dt>
          <dd>{forwardPressureText}</dd>
        </div>
        <div className="pickleiq-match-detail-row">
          <dt>Finishing Ability</dt>
          <dd>{finishingAbilityText}</dd>
        </div>
      </dl>

      {showSparseNote && (
        <p className="pickleiq-match-note">
          Clip chưa đủ dữ liệu quỹ đạo bóng để tính tỉ số và khả năng dứt điểm.
        </p>
      )}
    </section>
  )
}
