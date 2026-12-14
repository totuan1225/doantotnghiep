import React, { useEffect, useMemo, useState } from 'react'
import { scoreDetectedRallies } from '../pickleballScoring.js'

const STORAGE_PREFIX = 'pickleiq:score-settings:v2:'
const DEFAULT_SETTINGS = {
  mode: 'side_out',
  startingServer: '',
  serverNumber: 2,
  startScoreA: 0,
  startScoreB: 0,
}

function loadSettings(videoId) {
  if (!videoId || typeof localStorage === 'undefined') return DEFAULT_SETTINGS
  try {
    const saved = JSON.parse(localStorage.getItem(`${STORAGE_PREFIX}${videoId}`) || 'null')
    return saved && typeof saved === 'object' ? { ...DEFAULT_SETTINGS, ...saved } : DEFAULT_SETTINGS
  } catch {
    return DEFAULT_SETTINGS
  }
}

const controlStyle = {
  minHeight: 34,
  borderRadius: 8,
  border: '1px solid var(--st-border)',
  background: 'var(--st-surface-lowest)',
  color: 'var(--st-text)',
  padding: '5px 9px',
  fontSize: 12,
}

export default function PickleballScoreCalculator({ videoId, summary }) {
  const [settings, setSettings] = useState(() => loadSettings(videoId))
  const result = useMemo(() => scoreDetectedRallies(summary, settings), [summary, settings])
  const isDoubles = summary?.matchType !== 'singles'

  useEffect(() => {
    setSettings(loadSettings(videoId))
  }, [videoId])

  useEffect(() => {
    if (!videoId || typeof localStorage === 'undefined') return
    try { localStorage.setItem(`${STORAGE_PREFIX}${videoId}`, JSON.stringify(settings)) } catch { /* storage may be disabled */ }
  }, [videoId, settings])

  const update = (key, value) => setSettings((current) => ({ ...current, [key]: value }))
  const scoreLabel = (value) => Number.isInteger(value) ? value : '—'
  let statusText = 'Chưa có pha nào đủ bằng chứng để tính điểm.'
  if (result.needsStartingServer) {
    statusText = 'Chọn đội đang giao ở pha đầu video để tính luật đổi giao bóng.'
  } else if (!result.hasCalculatedScore && result.rallyCount > 0) {
    statusText = 'Chưa tính được điểm: pha đầu chưa xác định đội thắng. Chọn đội giao bóng không có nghĩa là chọn đội thắng pha.'
  } else if (result.mode === 'side_out' && result.firstUnknownIndex >= 0) {
    statusText = `Tạm tính đến trước pha ${result.firstUnknownIndex + 1}; chưa thể cập nhật điểm sau pha chưa rõ này.`
  } else if (result.firstUnknownIndex >= 0) {
    statusText = `Có ${result.rallyCount - result.determinedRallies}/${result.rallyCount} pha chưa xác định; điểm dưới đây chỉ cộng các pha có bằng chứng.`
  } else if (result.fullDetectedCoverage && result.fullClipCoverage) {
    statusText = 'Đã tính hết các pha phát hiện và không có hoạt động ngoài danh sách pha cần rà soát.'
  } else if (result.fullDetectedCoverage) {
    statusText = 'Đã tính hết các pha được phát hiện; vẫn cần rà soát khả năng video bị bỏ sót pha.'
  }

  return (
    <section className="studio-subcard" aria-label="Tính điểm pickleball" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
        <strong>Tính điểm theo luật pickleball</strong>
        <span className="studio-chip is-cyan">{result.hasCalculatedScore ? 'TẠM TÍNH' : 'CHƯA TÍNH'}</span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <label style={{ fontSize: 11, color: 'var(--st-text-dim)' }} htmlFor="score-rule-mode">Luật</label>
        <select id="score-rule-mode" value={settings.mode} onChange={(event) => update('mode', event.target.value)} style={controlStyle}>
          <option value="side_out">Đổi giao bóng (side-out)</option>
          <option value="rally">Tính điểm mỗi pha (rally)</option>
        </select>

        <label style={{ fontSize: 11, color: 'var(--st-text-dim)' }} htmlFor="score-start-a">Điểm đầu clip</label>
        <input id="score-start-a" aria-label="Điểm đầu clip đội A" type="number" min="0" value={settings.startScoreA}
          onChange={(event) => update('startScoreA', event.target.value)} style={{ ...controlStyle, width: 54 }} />
        <span aria-hidden="true">–</span>
        <input aria-label="Điểm đầu clip đội B" type="number" min="0" value={settings.startScoreB}
          onChange={(event) => update('startScoreB', event.target.value)} style={{ ...controlStyle, width: 54 }} />

        <label style={{ fontSize: 11, color: 'var(--st-text-dim)' }} htmlFor="score-start-server">Đội giao đầu video</label>
        <select id="score-start-server" value={settings.startingServer} onChange={(event) => update('startingServer', event.target.value)} style={controlStyle}>
          <option value="">Chọn đội</option>
          <option value="team_a">Đội A</option>
          <option value="team_b">Đội B</option>
        </select>

        {isDoubles && settings.mode === 'side_out' && (
          <>
            <label style={{ fontSize: 11, color: 'var(--st-text-dim)' }} htmlFor="score-start-server-number">Người giao</label>
            <select id="score-start-server-number" value={settings.serverNumber}
              onChange={(event) => update('serverNumber', Number(event.target.value))} style={controlStyle}>
              <option value={1}>Thứ nhất</option>
              <option value={2}>Thứ hai</option>
            </select>
          </>
        )}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18, padding: '5px 0' }} aria-live="polite">
        <strong style={{ fontSize: 14 }}>Đội A</strong>
        <span className="studio-headline studio-num" style={{ fontSize: 28, fontWeight: 850 }}>{scoreLabel(result.teamAScore)}</span>
        <span style={{ color: 'var(--st-text-dim)' }}>:</span>
        <span className="studio-headline studio-num" style={{ fontSize: 28, fontWeight: 850 }}>{scoreLabel(result.teamBScore)}</span>
        <strong style={{ fontSize: 14 }}>Đội B</strong>
      </div>
      <div style={{ color: 'var(--st-text-dim)', fontSize: 11.5, lineHeight: 1.5 }}>{statusText}</div>
      <div style={{ color: 'var(--st-tertiary-soft)', fontSize: 11 }}>
        Điểm đầu clip đang đặt {settings.startScoreA || 0}–{settings.startScoreB || 0}; cấu hình được lưu trên trình duyệt này.
      </div>
    </section>
  )
}
