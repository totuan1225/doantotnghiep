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
  const showSparseNote = !loading && (summary?.totalRallies || 0) > 0 && (summary?.determinedRallies || 0) === 0
  const coverageCandidates = summary?.rallyCoverage?.candidates || []
  const coverageNotProcessed = coverageCandidates.filter((candidate) => ['not_processed','partial'].includes(candidate.pass2_status)).length
  const confirmedGapShots = Number(summary?.metricQuality?.shots?.manual_confirmed_gap_shots || 0)
  const reviewedRegions = Number(summary?.rallyCoverage?.reviewed_candidate_count || 0)
  const excludedRegions = Number(summary?.rallyCoverage?.excluded_non_play_region_count || 0)

  return (
    <section className="pickleiq-match-card" aria-labelledby="pickleiq-match-results-title">
      <header className="pickleiq-match-header">
        <span className="pickleiq-match-status-dot" aria-hidden="true" />
        <h2 id="pickleiq-match-results-title" className="pickleiq-match-title">
          KẾT QUẢ TRẬN ĐẤU
        </h2>
        <span className="pickleiq-match-badge">
          {loading ? 'ĐANG TÍNH...' : (summary?.statusLabel || 'CHƯA ĐỦ DỮ LIỆU')}
        </span>
      </header>

      <div className="pickleiq-match-divider" />

      <p className="pickleiq-match-note">Số pha thắng có bằng chứng: {summary?.determinedRallies ?? 0}/{summary?.totalRallies ?? 0} pha. Chưa phải điểm số trận đấu.</p>
      <div className="pickleiq-match-teams" aria-label="Số pha thắng có bằng chứng">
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
          <span className="pickleiq-match-metric-label">Pha bóng phát hiện</span>
          <span className="pickleiq-match-metric-value">{totalRalliesText}</span>
        </div>
        <div className="pickleiq-match-metric-tile">
          <span className="pickleiq-match-metric-label">Cú đánh ước tính{confirmedGapShots ? ' + xác nhận thủ công' : ' trong pha đã nhận diện'}</span>
          <span className="pickleiq-match-metric-value">{totalShotsText}</span>
        </div>
        <div className="pickleiq-match-metric-tile">
          <span className="pickleiq-match-metric-label">TB cú / pha đã nhận diện</span>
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
          <dt>Thời lượng video</dt>
          <dd>{durationText}</dd>
        </div>
        <div
          className="pickleiq-match-detail-row"
          title={summary?.primaryPlayerLabel ? `VĐV di chuyển nhiều nhất: ${summary.primaryPlayerLabel}` : undefined}
        >
          <dt>Quãng đường cao nhất (ước tính)</dt>
          <dd>{distanceText}</dd>
        </div>
        <div className="pickleiq-match-detail-row">
          <dt>Cú đánh ước tính</dt>
          <dd>{summary?.totalShots != null ? totalShotsText : 'Chưa xác định'}</dd>
        </div>
        <div className="pickleiq-match-detail-row">
          <dt>Hiệu chỉnh sân</dt>
          <dd>{summary?.metricQuality?.calibration?.status === 'passed' ? 'Đã kiểm tra' : 'Cần kiểm tra'}</dd>
        </div>
      </dl>

      {showSparseNote && (
        <p className="pickleiq-match-note">
          Chưa đủ bằng chứng để xác định tổng cú đánh và kết quả toàn trận.
        </p>
      )}
      {(summary?.totalShots != null || coverageCandidates.length > 0) && (
        <p className="pickleiq-match-note">
          {summary?.totalShots != null
            ? confirmedGapShots
              ? `Đã cộng ${confirmedGapShots} cú đánh được xác nhận thủ công ngoài pha; tổng còn là ước tính.`
              : 'Chỉ tính ứng viên trong các pha đã nhận diện; chưa xác nhận tổng cú đánh toàn video.'
            : 'Có hoạt động ngoài các pha đã nhận diện; chưa thể chốt tổng cú đánh.'}
          {coverageCandidates.length > 0
            ? reviewedRegions
              ? ` Đã phân loại ${reviewedRegions}/${coverageCandidates.length} vùng; ${excludedRegions} vùng được loại khỏi thi đấu${coverageNotProcessed ? `, ${coverageNotProcessed} vùng chưa chạy Pass 2.` : '.'}`
              : ` Còn ${coverageCandidates.length} vùng hoạt động cần rà${coverageNotProcessed ? `, ${coverageNotProcessed} vùng chưa chạy Pass 2.` : '.'}`
            : ''}
        </p>
      )}
    </section>
  )
}
