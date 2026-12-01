import { formatTimestampLabel } from '../pickleiq/processingAdapter.js'

export function computeCompositeScore(summary) {
  if (!summary) return null
  const rawFp = summary.forwardPressurePct
  const rawFa = summary.finishingAbilityPct
  const fp = rawFp !== null && rawFp !== undefined && rawFp !== '' && Number.isFinite(Number(rawFp))
    ? Number(rawFp) : null
  const fa = rawFa !== null && rawFa !== undefined && rawFa !== '' && Number.isFinite(Number(rawFa))
    ? Number(rawFa) : null
  if (fp !== null && fa !== null) return Math.round((fp + fa) / 2)
  if (fp !== null) return Math.round(fp)
  if (fa !== null) return Math.round(fa)
  return null
}

export function summarizeShotZones(reportStats) {
  const counts = { kitchen: 0, midcourt: 0, backcourt: 0 }
  const shotCounts = reportStats?.shot_counts
  if (shotCounts && typeof shotCounts === 'object') {
    for (const sides of Object.values(shotCounts)) {
      if (!sides || typeof sides !== 'object') continue
      for (const zones of Object.values(sides)) {
        if (!zones || typeof zones !== 'object') continue
        for (const [zoneName, bucket] of Object.entries(zones)) {
          if (!bucket || typeof bucket !== 'object') continue
          const sum = (Number(bucket.serve) || 0) + (Number(bucket.non_serve) || 0)
          if (zoneName === 'kitchen') counts.kitchen += sum
          else if (zoneName === 'midcourt') counts.midcourt += sum
          else if (zoneName === 'backcourt') counts.backcourt += sum
        }
      }
    }
  }
  const total = counts.kitchen + counts.midcourt + counts.backcourt
  return {
    ...counts,
    total,
    kitchenPct: total > 0 ? Math.round((counts.kitchen * 100) / total) : 0,
    midcourtPct: total > 0 ? Math.round((counts.midcourt * 100) / total) : 0,
    backcourtPct: total > 0 ? Math.round((counts.backcourt * 100) / total) : 0,
  }
}

export function buildRallyChartSeries(segments, reportStats, fps = 30) {
  const list = Array.isArray(segments) ? segments : []
  const safeFps = Number(fps) > 0 ? Number(fps) : 30
  const rallyRows = reportStats?.rallies ? Object.values(reportStats.rallies) : []

  return list.map((seg, idx) => {
    const startFrame = Math.round(seg.startSeconds * safeFps)
    const endFrame = Math.round(seg.endSeconds * safeFps)
    const matchedStats = rallyRows.find(
      (r) => Math.abs(Number(r.start_frame) - startFrame) <= safeFps * 2
        || Math.abs(Number(r.end_frame) - endFrame) <= safeFps * 2,
    ) || rallyRows[idx] || null

    let avgVelocity = null
    if (matchedStats?.forward_momentum) {
      let sumV = 0
      let cntV = 0
      for (const pts of Object.values(matchedStats.forward_momentum)) {
        for (const pt of Array.isArray(pts) ? pts : []) {
          if (Number.isFinite(Number(pt?.velocity_y))) {
            sumV += Math.abs(Number(pt.velocity_y))
            cntV += 1
          }
        }
      }
      if (cntV > 0) avgVelocity = Number((sumV / cntV).toFixed(2))
    }

    const durationSeconds = Math.max(0.1, Number((seg.endSeconds - seg.startSeconds).toFixed(1)))
    return {
      rallyNumber: idx + 1,
      label: `Pha ${idx + 1}`,
      startSeconds: seg.startSeconds,
      endSeconds: seg.endSeconds,
      durationSeconds,
      rangeLabel: `${formatTimestampLabel(seg.startSeconds)}–${formatTimestampLabel(seg.endSeconds)}`,
      avgVelocity,
    }
  })
}

export function buildPlayerCourtRows(summary) {
  const distances = summary?.playerDistancesMeters || {}
  const teamAPlayers = new Set(summary?.teamA?.players || [])
  const teamBPlayers = new Set(summary?.teamB?.players || [])
  const entries = Object.entries(distances)
    .filter(([, dist]) => Number.isFinite(Number(dist)))
    .map(([label, dist]) => {
      const side = teamAPlayers.has(label) ? 'far'
        : teamBPlayers.has(label) ? 'near' : 'unknown'
      return {
        label,
        distanceMeters: Number(Number(dist).toFixed(1)),
        teamLabel: side === 'far' ? (summary?.teamA?.label || 'Đội A')
          : side === 'near' ? (summary?.teamB?.label || 'Đội B') : '—',
        sideLabel: side === 'far' ? 'Sân xa' : side === 'near' ? 'Sân gần' : 'Chưa rõ',
        side,
      }
    })
    .sort((a, b) => b.distanceMeters - a.distanceMeters)

  const maxDist = entries.length ? Math.max(...entries.map((e) => e.distanceMeters), 0.1) : 1
  return entries.map((item) => ({
    ...item,
    sharePct: Math.round((item.distanceMeters * 100) / maxDist),
  }))
}

export function translateCategoryVi(category) {
  switch (String(category || '').toLowerCase()) {
    case 'footwork': return 'Bộ chân & Di chuyển'
    case 'paddle_prep': return 'Chuẩn bị mặt vợt'
    case 'contact_point': return 'Điểm tiếp xúc bóng'
    case 'follow_through': return 'Hoàn tất cú đánh'
    case 'net_position': return 'Chiếm lĩnh vạch bếp'
    case 'transition': return 'Vùng chuyển tiếp'
    case 'court_coverage': return 'Bao quát sân'
    case 'team_spacing': return 'Cự ly đồng đội'
    default: return category || 'Kỹ thuật chung'
  }
}

export function formatPreciseTime(seconds) {
  const safe = Math.max(0, Number(seconds) || 0)
  const mins = Math.floor(safe / 60)
  const rem = safe - mins * 60
  const whole = Math.floor(rem)
  const ms = Math.round((rem - whole) * 100)
  const msText = ms === 100 ? '00' : String(ms).padStart(2, '0')
  return `${String(mins).padStart(2, '0')}:${String(whole).padStart(2, '0')}.${msText}`
}
