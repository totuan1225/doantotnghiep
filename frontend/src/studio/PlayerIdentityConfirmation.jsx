import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../api.js'
import {
  confirmPlayerIdentities,
  getPlayerIdentityState,
  queueFirstPass,
} from '../pickleiq/processingAdapter.js'

// One-time, human-verified P1–P4 anchors (task X.23 / BUG-0015). The person
// draws each player's box on a real frame; the backend stores that frame +
// box as an immutable profile the Pass 2 tracker re-identifies against, so a
// player keeps their number even when two team-mates cross or swap sides.
// Nothing here runs model inference — the anchor is what the user drew.

const PLAYER_COLORS = {
  1: '#ccff80',
  2: '#4cd7f6',
  3: '#ffb690',
  4: '#c7b9ff',
}

// Doubles: P1/P2 are one team, P3/P4 the other. Singles: P1 and P2 are the
// two opposing sides, so the label has to follow the chosen format.
function teamLabel(playerId, count) {
  if (count === 2) return playerId === 1 ? 'Đội A' : 'Đội B'
  return playerId <= 2 ? 'Đội A' : 'Đội B'
}

function emptyBoxes(count) {
  return Object.fromEntries(Array.from({ length: count }, (_, i) => [i + 1, null]))
}

function boxError(box) {
  if (!box) return null
  const [x1, y1, x2, y2] = box
  if (!(x2 - x1 > 0) || !(y2 - y1 > 0)) return 'Khoanh từ trên-trái xuống dưới-phải.'
  if (x2 - x1 < 0.015 || y2 - y1 < 0.025) return 'Vùng chọn quá nhỏ — khoanh đủ thân người.'
  return null
}

function overlapError(boxes, count) {
  for (let a = 1; a <= count; a += 1) {
    for (let b = a + 1; b <= count; b += 1) {
      const A = boxes[a]
      const B = boxes[b]
      if (!A || !B) continue
      const w = Math.max(0, Math.min(A[2], B[2]) - Math.max(A[0], B[0]))
      const h = Math.max(0, Math.min(A[3], B[3]) - Math.max(A[1], B[1]))
      const areaA = (A[2] - A[0]) * (A[3] - A[1])
      const areaB = (B[2] - B[0]) * (B[3] - B[1])
      if (w * h > 0.55 * Math.min(areaA, areaB)) {
        return `P${a} và P${b} đang chồng lên cùng một người.`
      }
    }
  }
  return null
}

function normalizeBox(x1, y1, x2, y2) {
  const clamp = (v) => Math.min(1, Math.max(0, v))
  return [clamp(Math.min(x1, x2)), clamp(Math.min(y1, y2)), clamp(Math.max(x1, x2)), clamp(Math.max(y1, y2))]
}

function FrameSurface({ imageUrl, boxes, activePlayer, count, onDraw, onPickPlayer, loading }) {
  const wrapRef = useRef(null)
  const dragRef = useRef(null)
  const [draft, setDraft] = useState(null)
  const [imageReady, setImageReady] = useState(false)

  useEffect(() => { setImageReady(false) }, [imageUrl])

  const pointFromEvent = useCallback((event) => {
    const rect = wrapRef.current?.getBoundingClientRect()
    if (!rect || rect.width === 0 || rect.height === 0) return null
    return [
      (event.clientX - rect.left) / rect.width,
      (event.clientY - rect.top) / rect.height,
    ]
  }, [])

  const start = (event) => {
    // The P1–P4 picker sits on top of the image; a press there is a pick, not
    // a drag start (otherwise every switch would draw a stray box).
    if (event.target.closest?.('.studio-identity-picks')) return
    if (loading || !activePlayer) return
    const p = pointFromEvent(event)
    if (!p) return
    event.currentTarget.setPointerCapture?.(event.pointerId)
    dragRef.current = p
    setDraft([p[0], p[1], p[0], p[1]])
  }

  const move = (event) => {
    if (!dragRef.current) return
    const p = pointFromEvent(event)
    if (!p) return
    const [sx, sy] = dragRef.current
    setDraft(normalizeBox(sx, sy, p[0], p[1]))
  }

  const finish = (event) => {
    if (!dragRef.current) return
    const p = pointFromEvent(event)
    const startPoint = dragRef.current
    dragRef.current = null
    setDraft(null)
    if (!p || !activePlayer) return
    const box = normalizeBox(startPoint[0], startPoint[1], p[0], p[1])
    if (boxError(box)) return   // a stray click must not wipe a good box
    onDraw(activePlayer, box)
  }

  const cancel = () => {
    dragRef.current = null
    setDraft(null)
  }

  const shownBoxes = draft && activePlayer
    ? { ...boxes, [activePlayer]: draft }
    : boxes

  return (
    <div
      ref={wrapRef}
      className={`studio-identity-surface${activePlayer ? ' is-drawing' : ''}`}
      onPointerDown={start}
      onPointerMove={move}
      onPointerUp={finish}
      onPointerLeave={cancel}
      aria-label="Khung hình để khoanh vị trí P1 đến P4"
    >
      <img
        src={imageUrl}
        alt="Khung hình gốc để khoanh P1–P4"
        draggable={false}
        onLoad={() => setImageReady(true)}
        onError={() => setImageReady(true)}
        style={{ opacity: imageReady ? 1 : 0.35 }}
      />
      <svg viewBox="0 0 1 1" preserveAspectRatio="none" aria-hidden="true">
        {Array.from({ length: count }, (_, i) => i + 1).map((pid) => {
          const box = shownBoxes[pid]
          if (!box) return null
          const [x1, y1, x2, y2] = box
          return (
            <g key={pid}>
              <rect
                x={x1} y={y1} width={x2 - x1} height={y2 - y1}
                fill="transparent" stroke={PLAYER_COLORS[pid]} strokeWidth={0.004}
              />
              <text
                x={x1 + 0.006} y={Math.max(0.03, y1 - 0.012)}
                fill={PLAYER_COLORS[pid]} fontSize={0.028} fontWeight={700}
                style={{ paintOrder: 'stroke', stroke: '#0a0e16', strokeWidth: 0.004 }}
              >
                P{pid}
              </text>
            </g>
          )
        })}
      </svg>
      {!loading && (
        <div className="studio-identity-picks" role="group" aria-label="Chọn Player để khoanh">
          {Array.from({ length: count }, (_, i) => i + 1).map((pid) => (
            <button
              key={pid}
              type="button"
              className={`studio-identity-pick${activePlayer === pid ? ' is-active' : ''}`}
              style={{ '--pid-color': PLAYER_COLORS[pid] }}
              aria-pressed={activePlayer === pid}
              onClick={(event) => { event.stopPropagation(); onPickPlayer(pid) }}
            >
              P{pid}{boxes[pid] ? ' ✓' : ''}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

// Starting point for keyboard-only entry: a plausible full-body box the user
// then nudges, instead of four zeroes that collapse to a zero-area box.
const DEFAULT_BOX = [0.38, 0.22, 0.52, 0.88]

function CoordinateInputs({ box, onChange, disabled }) {
  // Empty until a box exists; the first edit seeds from DEFAULT_BOX so the
  // four fields never show numbers for a region that isn't drawn yet.
  const values = box || DEFAULT_BOX
  const fields = [
    { key: 'x1', label: 'Trái %', index: 0 },
    { key: 'y1', label: 'Trên %', index: 1 },
    { key: 'x2', label: 'Phải %', index: 2 },
    { key: 'y2', label: 'Dưới %', index: 3 },
  ]
  return (
    <div className="studio-identity-coords">
      {fields.map(({ key, label, index }) => (
        <label key={key}>
          <span>{label}</span>
          <input
            type="number"
            inputMode="decimal"
            min={0}
            max={100}
            step={0.5}
            disabled={disabled}
            value={box ? Math.round(values[index] * 1000) / 10 : ''}
            placeholder="—"
            onChange={(event) => {
              const raw = Number(event.target.value)
              if (!Number.isFinite(raw)) return
              const next = [...values]
              next[index] = Math.min(100, Math.max(0, raw)) / 100
              onChange(normalizeBox(next[0], next[1], next[2], next[3]))
            }}
          />
        </label>
      ))}
    </div>
  )
}

export default function PlayerIdentityConfirmation({ videoId, frameCount, initialMatchType, onConfirmed, onCancel }) {
  const [matchType, setMatchType] = useState(
    initialMatchType === 'singles' || initialMatchType === 'doubles' ? initialMatchType : '',
  )
  const [referenceFrame, setReferenceFrame] = useState(0)
  const [boxes, setBoxes] = useState(emptyBoxes(4))
  const [activePlayer, setActivePlayer] = useState(1)
  const [loadingState, setLoadingState] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [alreadyConfirmed, setAlreadyConfirmed] = useState(null)
  const [formatMessage, setFormatMessage] = useState('')
  const manualFormatRef = useRef(false)

  const [resolvedFrameCount, setResolvedFrameCount] = useState(Number(frameCount) || 0)
  const lastFrame = Math.max(0, (resolvedFrameCount || 1) - 1)
  const count = matchType === 'singles' ? 2 : 4

  useEffect(() => {
    if (Number(frameCount) > 0) { setResolvedFrameCount(Number(frameCount)); return }
    // Resume path has no video row in hand; fetch it so the frame slider has
    // a real range instead of a single-frame stub.
    let cancelled = false
    api.getVideo(videoId)
      .then((video) => { if (!cancelled) setResolvedFrameCount(Number(video?.frame_count) || 0) })
      .catch(() => null)
    return () => { cancelled = true }
  }, [videoId, frameCount])

  useEffect(() => {
    let cancelled = false
    setLoadingState(true)
    getPlayerIdentityState(videoId)
      .then((state) => {
        if (cancelled) return
        if (state.status === 'confirmed') {
          setAlreadyConfirmed(state)
          setMatchType(state.players.length === 2 ? 'singles' : 'doubles')
          setReferenceFrame(state.referenceFrame ?? 0)
          const restored = emptyBoxes(4)
          for (const p of state.players) restored[p.playerId] = p.box
          setBoxes(restored)
        }
      })
      .catch((e) => { if (!cancelled) setError(e?.message || 'Không đọc được trạng thái xác nhận.') })
      .finally(() => { if (!cancelled) setLoadingState(false) })
    return () => { cancelled = true }
  }, [videoId])

  useEffect(() => {
    if (initialMatchType !== 'auto' || loadingState || alreadyConfirmed) return undefined
    let cancelled = false
    const controller = new AbortController()
    setFormatMessage('Đang nhận diện thể thức thi đấu…')
    api.suggestMatchType(videoId, { signal: controller.signal }).then((result) => {
      if (cancelled || manualFormatRef.current) return
      if (result.match_type === 'singles' || result.match_type === 'doubles') {
        setMatchType(result.match_type)
        setFormatMessage(`Gợi ý tự động: ${result.match_type === 'singles' ? 'Đánh đơn (2 VĐV)' : 'Đánh đôi (4 VĐV)'}. Bạn có thể đổi nếu chưa đúng.`)
      } else {
        setFormatMessage('Chưa nhận diện chắc chắn thể thức. Hãy chọn Đánh đơn hoặc Đánh đôi bên dưới.')
      }
    }).catch((e) => {
      if (!cancelled && !manualFormatRef.current && e.name !== 'AbortError') {
        setFormatMessage('Chưa nhận diện được thể thức. Bạn vẫn có thể chọn Đánh đơn hoặc Đánh đôi bên dưới.')
      }
    })
    return () => { cancelled = true; controller.abort() }
  }, [videoId, initialMatchType, loadingState, alreadyConfirmed])

  // Shrinking to singles must drop P3/P4 so the payload can't carry a stale box.
  useEffect(() => {
    setBoxes((current) => {
      const next = emptyBoxes(4)
      for (let pid = 1; pid <= count; pid += 1) next[pid] = current[pid] || null
      return next
    })
    setActivePlayer((pid) => (pid > count ? 1 : pid))
  }, [count])

  const frameUrl = useMemo(
    () => api.playerIdentityFrameUrl(videoId, referenceFrame),
    [videoId, referenceFrame],
  )

  // The resume flow may land on a clip whose frame count is still unknown
  // (video row fetch above); the slider would then be a dead 0..0 control.
  const frameRangeReady = resolvedFrameCount > 0

  // Already-anchored clip resumed after Pass 1 was never queued: finish the
  // interrupted queue instead of asking the user to draw the same boxes again.
  const resumeQueue = async () => {
    setSaving(true)
    setError('')
    try {
      await queueFirstPass(videoId)
      onConfirmed?.()
    } catch (e) {
      setError(e?.message || 'Không thể bắt đầu phân tích cho clip này.')
    } finally {
      setSaving(false)
    }
  }

  const boxIssues = useMemo(() => {
    for (let pid = 1; pid <= count; pid += 1) {
      const issue = boxError(boxes[pid])
      if (issue) return `P${pid}: ${issue}`
    }
    return overlapError(boxes, count)
  }, [boxes, count])

  const complete = matchType && Array.from({ length: count }, (_, i) => boxes[i + 1]).every(Boolean)

  const drawBox = (pid, box) => {
    manualFormatRef.current = true
    setFormatMessage('')
    setBoxes((current) => ({ ...current, [pid]: box }))
    setError('')
    // Auto-advance so four boxes is four drags without extra clicks.
    setActivePlayer((current) => {
      for (let step = 1; step <= count; step += 1) {
        const candidate = ((current - 1 + step) % count) + 1
        if (candidate !== pid && !boxes[candidate]) return candidate
      }
      return current
    })
  }

  const changeFrame = (next) => {
    const frame = Math.min(lastFrame, Math.max(0, Math.round(Number(next) || 0)))
    setReferenceFrame(frame)
    // Boxes are pixel-normalized for ONE frame; a different frame invalidates
    // them, so make that explicit instead of silently saving a mismatched pair.
    setBoxes(emptyBoxes(4))
    setActivePlayer(1)
    setError('')
  }

  const save = async () => {
    if (!matchType) { setError('Chọn thể thức đánh đơn hoặc đánh đôi trước khi xác nhận.'); return }
    if (!complete || boxIssues) { setError(boxIssues || 'Khoanh đủ người chơi trước khi xác nhận.'); return }
    setSaving(true)
    setError('')
    let saved = null
    try {
      saved = await confirmPlayerIdentities(videoId, {
        referenceFrame,
        matchType,
        players: Array.from({ length: count }, (_, i) => ({ playerId: i + 1, box: boxes[i + 1] })),
      })
      // Show the anchor as locked even if the queue below fails, so a retry
      // goes through the idempotent resume path instead of redrawing.
      setAlreadyConfirmed(saved)
    } catch (e) {
      setError(e?.message || 'Không lưu được xác nhận danh tính.')
      setSaving(false)
      return
    }
    try {
      // Queue Pass 1 here, not in the caller: a saved-but-unqueued anchor is
      // exactly the interrupted state the resume path has to repair, so the
      // two steps stay in one place.
      await queueFirstPass(videoId)
      onConfirmed?.()
    } catch (e) {
      setError(`Đã lưu xác nhận P1–P4, nhưng chưa bắt đầu được phân tích: ${e?.message || 'lỗi không rõ'}. Bấm “Tiếp tục phân tích” để thử lại.`)
    } finally {
      setSaving(false)
    }
  }

  if (loadingState) {
    return (
      <div className="studio-card">
        <p style={{ margin: 0, color: 'var(--st-text-dim)' }}>Đang đọc trạng thái xác nhận danh tính…</p>
      </div>
    )
  }

  // A pending anchor can only be drawn once we know the clip's frame range;
  // without it the slider would point at a frame that may not exist.
  if (!alreadyConfirmed && !frameRangeReady) {
    return (
      <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <h2 className="studio-section-title">Xác nhận P1–P4 trước khi phân tích</h2>
        <p style={{ margin: 0, color: 'var(--st-error)' }} role="alert">
          {error || 'Không đọc được thông tin clip để chọn khung hình.'}
        </p>
        <button type="button" className="studio-btn-secondary" onClick={onCancel}>Quay lại</button>
      </div>
    )
  }

  return (
    <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap' }}>
        <div>
          <h2 className="studio-section-title">Xác nhận P1–P4 trước khi phân tích</h2>
          <p className="studio-section-desc">
            Chọn một khung hình rõ mặt và khoanh đủ từng người chơi theo đúng thứ tự. Hệ thống sẽ giữ nguyên
            số hiệu này cho cả clip, kể cả khi hai đồng đội đổi chỗ hoặc che nhau.
          </p>
        </div>
        <button type="button" className="studio-btn-secondary" onClick={onCancel}>Quay lại</button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 12 }}>
        <div className="studio-subcard">
          <div className="studio-kpi-label" style={{ marginBottom: 8 }}>Thể thức (bắt buộc)</div>
          <div className="studio-mode-pills">
            {[
              { value: 'singles', label: 'Đánh đơn (P1–P2)' },
              { value: 'doubles', label: 'Đánh đôi (P1–P4)' },
            ].map((opt) => (
              <button
                key={opt.value}
                type="button"
                className={matchType === opt.value ? 'is-active' : ''}
                aria-pressed={matchType === opt.value}
                disabled={Boolean(alreadyConfirmed)}
                onClick={() => { manualFormatRef.current = true; setFormatMessage(''); setMatchType(opt.value) }}
              >
                {opt.label}
              </button>
            ))}
          </div>
          {formatMessage && <p role="status" style={{ margin: '8px 0 0', fontSize: 12.5, color: 'var(--st-text-dim)' }}>{formatMessage}</p>}
        </div>
        <div className="studio-subcard">
          <label className="studio-kpi-label" htmlFor="identity-frame-input" style={{ display: 'block', marginBottom: 8 }}>
            Khung hình gốc
          </label>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <input
              id="identity-frame-input"
              type="range"
              min={0}
              max={lastFrame}
              step={1}
              value={referenceFrame}
              disabled={Boolean(alreadyConfirmed) || !frameRangeReady}
              onChange={(event) => changeFrame(event.target.value)}
              style={{ flex: 1 }}
            />
            <input
              className="studio-mono"
              type="number"
              min={0}
              max={lastFrame}
              step={1}
              value={referenceFrame}
              disabled={Boolean(alreadyConfirmed) || !frameRangeReady}
              onChange={(event) => changeFrame(event.target.value)}
              aria-label="Số khung hình"
              style={{ width: 92 }}
            />
          </div>
          <p style={{ margin: '8px 0 0', fontSize: 12, color: 'var(--st-text-dim)' }}>
            {frameRangeReady
              ? 'Đổi khung sẽ xoá các vùng đã khoanh để tránh lệch toạ độ.'
              : 'Đang đọc số khung hình của clip…'}
          </p>
        </div>
      </div>

      {alreadyConfirmed ? (
        <div className="studio-subcard">
          <p style={{ margin: 0, color: 'var(--st-secondary)', fontWeight: 700 }}>
            Clip này đã xác nhận P1–{alreadyConfirmed.players.length} ở khung {alreadyConfirmed.referenceFrame}.
          </p>
          <p style={{ margin: '6px 0 0', fontSize: 13, color: 'var(--st-text-dim)' }}>
            Danh tính đã dùng để phân tích nên không tự thay đổi. Bạn có thể tiếp tục bước tiếp theo.
          </p>
          {error && <p style={{ margin: '8px 0 0', color: 'var(--st-error)', fontSize: 13 }} role="alert">{error}</p>}
          <button type="button" className="studio-btn-primary" style={{ marginTop: 12 }} disabled={saving} onClick={resumeQueue}>
            {saving ? 'Đang bắt đầu…' : 'Tiếp tục phân tích'}
          </button>
        </div>
      ) : (
        <>
          <FrameSurface
            imageUrl={frameUrl}
            boxes={boxes}
            activePlayer={activePlayer}
            count={count}
            onDraw={drawBox}
            onPickPlayer={setActivePlayer}
            loading={!matchType}
          />
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', fontSize: 12.5, color: 'var(--st-text-dim)' }}>
            <span>
              {matchType
                ? `Đang khoanh P${activePlayer} — kéo chuột trên ảnh, hoặc nhập toạ độ bên dưới.`
                : 'Chọn thể thức đánh đơn/đôi để bắt đầu khoanh người.'}
            </span>
            <button type="button" className="studio-btn-secondary" disabled={!matchType} onClick={() => { setBoxes(emptyBoxes(4)); setActivePlayer(1); setError('') }}>
              Xoá tất cả vùng
            </button>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 12 }}>
            {Array.from({ length: count }, (_, i) => i + 1).map((pid) => (
              <div key={pid} className="studio-subcard" style={{ borderColor: boxes[pid] ? `${PLAYER_COLORS[pid]}55` : undefined }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                  <strong style={{ color: PLAYER_COLORS[pid] }}>P{pid}</strong>
                  <span style={{ fontSize: 12, color: 'var(--st-text-dim)' }}>{teamLabel(pid, count)}</span>
                </div>
                <CoordinateInputs
                  box={boxes[pid]}
                  disabled={false}
                  onChange={(box) => setBoxes((current) => ({ ...current, [pid]: box }))}
                />
                <p style={{ margin: '6px 0 0', fontSize: 11, color: 'var(--st-text-muted)' }}>
                  {boxes[pid] ? 'Vùng đã khoanh. Có thể kéo lại trên ảnh để thay.' : 'Bấm "Vẽ" rồi kéo trên ảnh, hoặc chỉnh 4 ô % này.'}
                </p>
                <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
                  <button
                    type="button"
                    className={`studio-btn-secondary${activePlayer === pid ? ' is-active' : ''}`}
                    aria-pressed={activePlayer === pid}
                    onClick={() => setActivePlayer(pid)}
                  >
                    {activePlayer === pid ? 'Đang vẽ' : 'Vẽ'}
                  </button>
                  <button
                    type="button"
                    className="studio-btn-secondary"
                    disabled={!boxes[pid]}
                    onClick={() => setBoxes((current) => ({ ...current, [pid]: null }))}
                  >
                    Xoá
                  </button>
                </div>
              </div>
            ))}
          </div>

          {(error || boxIssues) && (
            <p style={{ margin: 0, color: 'var(--st-error)', fontSize: 13 }} role="alert">
              {error || boxIssues}
            </p>
          )}

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="studio-btn-primary" disabled={saving || !complete || Boolean(boxIssues)} onClick={save}>
              {saving ? 'Đang lưu…' : 'Xác nhận & Bắt đầu phân tích'}
            </button>
          </div>
        </>
      )}
    </div>
  )
}
