import React, { useEffect, useMemo, useState } from 'react'
import { api } from '../../api.js'
import { scoreDetectedRallies } from '../pickleballScoring.js'

const STORAGE_PREFIX = 'pickleiq:score-settings:v4:'
const REVIEW_PREFIX = 'pickleiq:gemini-score-review:v1:'
const DEFAULT_SETTINGS = {
  mode: 'side_out',
  startingServer: '',
  serverNumber: 2,
  startScoreA: 0,
  startScoreB: 0,
}
const GEMINI_ERROR_MESSAGES = {
  sdk_missing: 'Backend không có Gemini SDK trong môi trường Python đang chạy. Dùng npm run dev để chạy đúng backend/.venv.',
  quota_or_rate_limit: 'Google báo đã chạm hạn mức hoặc giới hạn tốc độ. Chờ hạn mức hồi phục trước khi thử lại.',
  provider_auth: 'Google từ chối API key hoặc quyền của project. Kiểm tra key và cấu hình project trên backend.',
  provider_timeout: 'Google xử lý video quá thời gian chờ. Có thể thử lại sau hoặc chỉ rà soát đoạn ngắn hơn.',
  provider_processing_timeout: 'Google chưa xử lý xong tệp video trong thời gian chờ. Không gửi lại ngay; thử pilot hoặc tăng giới hạn thời gian.',
  provider_unavailable: 'Dịch vụ Gemini đang tạm thời không khả dụng. Hãy thử lại sau.',
  provider_request_rejected: 'Google từ chối video hoặc yêu cầu. Kiểm tra định dạng, thời lượng, model và giới hạn API.',
  provider_file_failed: 'Google không xử lý được tệp video đã tải lên.',
  provider_error: 'Google không hoàn tất yêu cầu. Xem log backend để biết loại lỗi và mã HTTP đã lọc.',
}

function inferOpeningServer(summary) {
  const firstStroke = (Array.isArray(summary?.rallyMetrics) ? summary.rallyMetrics : [])
    .flatMap((rally) => Array.isArray(rally?.stroke_events) ? rally.stroke_events : [])
    .filter((event) => Number.isInteger(Number(event?.player_id)) && Number.isFinite(Number(event?.frame)))
    .sort((a, b) => Number(a.frame) - Number(b.frame))[0]
  if (!firstStroke) return null
  const player = `P${Number(firstStroke.player_id)}`
  const teamAPlayers = Array.isArray(summary?.teamA?.players) ? summary.teamA.players : []
  const teamBPlayers = Array.isArray(summary?.teamB?.players) ? summary.teamB.players : []
  const team = teamAPlayers.includes(player) ? 'team_a' : teamBPlayers.includes(player) ? 'team_b' : null
  return team ? { team, player, frame: Number(firstStroke.frame) } : null
}

function loadSettings(videoId, inferredServer) {
  if (!videoId || typeof localStorage === 'undefined') {
    return { ...DEFAULT_SETTINGS, startingServer: inferredServer || '' }
  }
  try {
    const saved = JSON.parse(localStorage.getItem(`${STORAGE_PREFIX}${videoId}`) || 'null')
    return saved && typeof saved === 'object'
      ? { ...DEFAULT_SETTINGS, ...saved, startingServer: saved.startingServer || inferredServer || '' }
      : { ...DEFAULT_SETTINGS, startingServer: inferredServer || '' }
  } catch {
    return { ...DEFAULT_SETTINGS, startingServer: inferredServer || '' }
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
  const openingServer = useMemo(() => inferOpeningServer(summary), [summary])
  const [settings, setSettings] = useState(() => loadSettings(videoId, null))
  const [settingsReady, setSettingsReady] = useState(false)
  const [scope, setScope] = useState('pilot')
  const [analysis, setAnalysis] = useState(null)
  const [analysisError, setAnalysisError] = useState('')
  const [consented, setConsented] = useState(false)
  const [reviewed, setReviewed] = useState(() => {
    try { return JSON.parse(localStorage.getItem(`${REVIEW_PREFIX}${videoId}`) || '{}') } catch { return {} }
  })
  const [submitting, setSubmitting] = useState(false)
  const isDoubles = summary?.matchType !== 'singles'

  const approvedEvidence = Object.entries(reviewed)
    .filter(([, winner]) => ['team_a', 'team_b'].includes(winner))
    .map(([rally_id, winner]) => ({ rally_id, winner, source: 'human_confirmed_gemini_candidate' }))
  const scoredSummary = useMemo(() => ({
    ...summary,
    outcomeEvidence: [...(summary?.outcomeEvidence || []).filter((item) => !reviewed[item.rally_id]), ...approvedEvidence],
  }), [summary, reviewed])
  const result = useMemo(() => scoreDetectedRallies(scoredSummary, settings), [scoredSummary, settings])

  useEffect(() => {
    let active = true
    setSettingsReady(false)
    // The first tracked contact can be a return, so it is only a hint below;
    // it must never silently initialize the serving side.
    setSettings(loadSettings(videoId, null))
    api.getPickleballScoreSettings(videoId).then(({ settings: saved }) => {
      if (!active) return
      if (saved) {
        setSettings({
          mode: saved.mode,
          startingServer: saved.starting_server || '',
          serverNumber: Number(saved.server_number) || 2,
          startScoreA: saved.start_score_a ?? 0,
          startScoreB: saved.start_score_b ?? 0,
        })
      }
      setSettingsReady(true)
    }).catch(() => { if (active) setSettingsReady(true) })
    return () => { active = false }
  }, [videoId, openingServer?.team])

  useEffect(() => {
    if (!videoId || !settingsReady) return
    const timer = window.setTimeout(() => {
      api.savePickleballScoreSettings(videoId, {
        mode: settings.mode,
        starting_server: settings.startingServer || null,
        server_number: Number(settings.serverNumber) === 1 ? 1 : 2,
        start_score_a: Math.max(0, Number.parseInt(settings.startScoreA, 10) || 0),
        start_score_b: Math.max(0, Number.parseInt(settings.startScoreB, 10) || 0),
      }).catch((error) => setAnalysisError(error.message || 'Không lưu được luật và điểm đầu ván.'))
    }, 400)
    return () => window.clearTimeout(timer)
  }, [videoId, settingsReady, settings])

  useEffect(() => {
    try { setReviewed(JSON.parse(localStorage.getItem(`${REVIEW_PREFIX}${videoId}`) || '{}')) }
    catch { setReviewed({}) }
  }, [videoId])

  useEffect(() => {
    let active = true
    let timer
    const refresh = async () => {
      try {
        const response = await api.getGeminiScoreAnalysis(videoId, scope)
        if (!active) return
        setAnalysis(response.analysis)
        if (Object.keys(response.reviews || {}).length) setReviewed(response.reviews)
        setAnalysisError('')
        if (response.analysis?.status === 'queued' || response.analysis?.status === 'running') {
          timer = window.setTimeout(refresh, 2500)
        }
      } catch (error) {
        if (active) setAnalysisError(error.message || 'Không tải được trạng thái Gemini.')
      }
    }
    if (videoId) refresh()
    return () => { active = false; window.clearTimeout(timer) }
  }, [videoId, scope])

  useEffect(() => {
    try { localStorage.setItem(`${REVIEW_PREFIX}${videoId}`, JSON.stringify(reviewed)) } catch { /* storage may be disabled */ }
  }, [videoId, reviewed])

  useEffect(() => {
    if (!videoId || typeof localStorage === 'undefined') return
    try { localStorage.setItem(`${STORAGE_PREFIX}${videoId}`, JSON.stringify(settings)) } catch { /* storage may be disabled */ }
  }, [videoId, settings])

  const update = (key, value) => setSettings((current) => ({ ...current, [key]: value }))
  const scoreLabel = (value) => Number.isInteger(value) ? value : '—'
  const startGemini = async (requestedScope) => {
    setSubmitting(true)
    setAnalysisError('')
    try {
      const response = await api.startGeminiScoreAnalysis(videoId, requestedScope)
      setScope(requestedScope)
      setAnalysis(response.analysis)
    } catch (error) {
      setAnalysisError(error.message || 'Không thể bắt đầu phân tích Gemini.')
    } finally {
      setSubmitting(false)
    }
  }
  const reviewCandidate = async (event, winner) => {
    const rallyId = String(event.rally_id)
    const previous = reviewed[rallyId]
    setReviewed((current) => ({ ...current, [rallyId]: winner }))
    try {
      await api.reviewGeminiScoreCandidate(videoId, rallyId, winner)
    } catch (error) {
      setReviewed((current) => {
        const next = { ...current }
        if (previous) next[rallyId] = previous
        else delete next[rallyId]
        return next
      })
      setAnalysisError(error.message || 'Không lưu được xác nhận pha bóng.')
    }
  }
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

      {openingServer && (
        <div style={{ color: 'var(--st-text-dim)', fontSize: 11.5 }}>
          AI nhận diện cú chạm đầu được ghi nhận: {openingServer.player} · {openingServer.team === 'team_a' ? 'Đội A' : 'Đội B'}.
          {' '}Đây là gợi ý đội giao đầu, chưa xác nhận đội thắng pha.
        </div>
      )}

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

      <div style={{ borderTop: '1px solid var(--st-border)', paddingTop: 10, display: 'flex', flexDirection: 'column', gap: 9 }}>
        <strong style={{ fontSize: 12 }}>Rà soát kết thúc pha bằng Gemini</strong>
        <label style={{ display: 'flex', gap: 8, alignItems: 'flex-start', color: 'var(--st-text-dim)', fontSize: 11.5, lineHeight: 1.45 }}>
          <input type="checkbox" checked={consented} onChange={(event) => setConsented(event.target.checked)} />
          Tôi đồng ý gửi video tới Google Gemini để phân tích. Hạn mức và cách Google xử lý dữ liệu phụ thuộc gói API.
        </label>
        <div style={{ color: 'var(--st-text-dim)', fontSize: 11 }}>
          Bản thử chỉ gửi 30 giây đầu. Phân tích toàn video gửi video gốc; token và chi phí phụ thuộc thời lượng, model và hạn mức của máy chủ.
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button type="button" disabled={!consented || submitting || analysis?.status === 'running' || analysis?.status === 'queued'}
            onClick={() => startGemini('pilot')} style={controlStyle}>
            {submitting && scope === 'pilot' ? 'Đang gửi…' : 'Thử 30 giây đầu'}
          </button>
          <button type="button" disabled={!consented || submitting || analysis?.status === 'running' || analysis?.status === 'queued'
            || !((analysis?.scope === 'pilot' && analysis?.status === 'ready') || (analysis?.scope === 'full' && analysis?.status === 'error'))}
            onClick={() => startGemini('full')} style={controlStyle}>
            {analysis?.scope === 'full' && analysis?.status === 'error' ? 'Thử lại toàn video' : 'Phân tích toàn video'}
          </button>
          {analysis?.status === 'ready' && (
            <span style={{ color: 'var(--st-text-dim)', fontSize: 11, alignSelf: 'center' }}>
              {analysis.usage?.total_tokens != null ? `${Number(analysis.usage.total_tokens).toLocaleString()} token` : 'Đã lưu kết quả'}
              {' · '}không tự áp dụng vào tỉ số
            </span>
          )}
        </div>
        {analysis?.status === 'queued' || analysis?.status === 'running' ? (
          <div style={{ color: 'var(--st-secondary)', fontSize: 11.5 }}>
            Gemini đang {analysis.status === 'queued' ? 'chờ xử lý' : 'xem video'}
            {Number.isFinite(analysis.progress) ? ` · ${Math.round(analysis.progress * 100)}%` : ''}
            {analysis.job_message ? ` · ${analysis.job_message}` : ''}…
          </div>
        ) : null}
        {analysis?.status === 'error' && (
          <div style={{ color: 'var(--st-tertiary-soft)', fontSize: 11.5 }}>
            Phân tích lỗi ({analysis.error_code || 'unknown'}):{' '}
            {GEMINI_ERROR_MESSAGES[analysis.error_code] || 'Kiểm tra log backend trước khi thử lại.'}
            {' '}Thử lại sẽ dùng thêm hạn mức.
          </div>
        )}
        {analysisError && <div role="alert" style={{ color: 'var(--st-tertiary-soft)', fontSize: 11.5 }}>{analysisError}</div>}
        {(analysis?.result?.events || []).filter((event) => event.rally_id).map((event) => (
          <div key={event.rally_id} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap', padding: '7px 9px', border: '1px solid var(--st-border)', borderRadius: 8 }}>
            <span style={{ fontSize: 11.5 }}>
              Pha {summary?.rallyMetrics?.findIndex((row) => String(row.rally_id) === String(event.rally_id)) + 1 || '?'}
              {Number.isFinite(event.terminal_seconds) ? ` · ${event.terminal_seconds.toFixed(1)}s` : ''}
              {' · '}Gemini gợi ý {event.winner_team === 'team_a' ? 'Đội A thắng' : event.winner_team === 'team_b' ? 'Đội B thắng' : 'chưa rõ'}
              {event.decisive_evidence ? ` · ${event.decisive_evidence}` : ''}
              {reviewed[event.rally_id] ? ` · Đã xác nhận: ${reviewed[event.rally_id] === 'team_a' ? 'Đội A' : 'Đội B'}` : ''}
            </span>
            <div style={{ display: 'flex', gap: 5 }}>
              <button type="button" onClick={() => reviewCandidate(event, 'team_a')} style={controlStyle}>
                Đội A thắng
              </button>
              <button type="button" onClick={() => reviewCandidate(event, 'team_b')} style={controlStyle}>
                Đội B thắng
              </button>
            </div>
          </div>
        ))}
        {(analysis?.result?.events || []).filter((event) => !event.rally_id).map((event, index) => (
          <div key={`unmapped-${index}`} style={{ color: 'var(--st-tertiary-soft)', fontSize: 11.5, padding: '7px 9px', border: '1px solid var(--st-border)', borderRadius: 8 }}>
            Gemini nghi có pha chưa nằm trong danh sách
            {Number.isFinite(event.start_seconds) ? ` · khoảng ${event.start_seconds.toFixed(1)}s` : ''}
            {event.decisive_evidence ? ` · ${event.decisive_evidence}` : ''}
            {' · '}chưa cộng vào tỉ số
          </div>
        ))}
      </div>
    </section>
  )
}
