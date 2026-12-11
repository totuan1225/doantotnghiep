import React, { useEffect, useId, useMemo, useState } from 'react'
import { api } from '../../api.js'
import { buildHeatmapModel, createHeatmapImage, heatColor } from '../playerHeatmapAdapter.js'

const ZONES = [['kitchen', 'Gần lưới'], ['midcourt', 'Chuyển tiếp'], ['backcourt', 'Cuối sân'], ['outside', 'Ngoài biên']]
const seconds = value => Number(value || 0).toLocaleString('vi-VN', { maximumFractionDigits: 2 })

export default function PlayerHeatmap({ videoId, activeSegment, fps = 30 }) {
  const [scope, setScope] = useState('match')
  const [playerId, setPlayerId] = useState(1)
  const [hidden, setHidden] = useState(false)
  const [retry, setRetry] = useState(0)
  const [state, setState] = useState({})
  const [cell, setCell] = useState(null)
  const mapId = useId()
  const clipId = useId().replace(/:/g, '')
  const start = activeSegment ? Math.round(activeSegment.startSeconds * fps) : null
  const end = activeSegment ? Math.max(start, Math.round(activeSegment.endSeconds * fps)) : null
  const key = `${videoId}:${scope}:${scope === 'rally' ? `${start}:${end}` : 'all'}:${retry}`
  useEffect(() => {
    const controller = new AbortController()
    let live = true
    setCell(null)
    if (!videoId || (scope === 'rally' && start === null)) return () => controller.abort()
    setState({ key, loading: true })
    api.getPlayerHeatmap(videoId, scope === 'rally' ? { start, end } : null, controller.signal)
      .then(data => {
        if (!live) return
        setState({ key, data })
        setPlayerId(current => data.players.some(p => p.playerId === current && p.bins.length)
          ? current : (data.players.find(p => p.bins.length)?.playerId ?? data.players[0]?.playerId ?? 1))
      }).catch(error => {
        if (live && error.name !== 'AbortError') setState({ key, error: error.message })
      })
    return () => { live = false; controller.abort() }
  }, [videoId, scope, scope === 'rally' ? start : null, scope === 'rally' ? end : null, retry])
  const data = state.key === key ? state.data : null
  const model = useMemo(() => data ? buildHeatmapModel(data) : null, [data])
  const player = model?.players.find(p => p.playerId === playerId)
  const heatmapImage = useMemo(() => model ? createHeatmapImage(model, player) : null, [model, player])
  const noRally = scope === 'rally' && !activeSegment
  const grid = model?.grid
  const court = model?.court
  const width = grid ? grid.cols * grid.binSizeMeters : 0
  const height = grid ? grid.rows * grid.binSizeMeters : 0
  const x = value => value - grid.minX
  const y = value => value - grid.minY
  const selectCell = event => {
    const svg = event.currentTarget
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse())
    const next = [Math.max(0, Math.min(grid.cols - 1, Math.floor(point.x / grid.binSizeMeters))),
      Math.max(0, Math.min(grid.rows - 1, Math.floor(point.y / grid.binSizeMeters)))]
    setCell(current => current?.[0] === next[0] && current?.[1] === next[1] ? current : next)
  }
  const moveCell = event => {
    const delta = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key]
    if (!delta) return
    event.preventDefault()
    setCell(current => [Math.max(0, Math.min(grid.cols - 1, (current?.[0] ?? Math.floor(grid.cols / 2)) + delta[0])),
      Math.max(0, Math.min(grid.rows - 1, (current?.[1] ?? Math.floor(grid.rows / 2)) + delta[1]))])
  }
  return <div className="studio-player-heatmap">
    <div className="studio-heatmap-header">
      <div>
        <h2 className="studio-section-title">Heatmap vị trí VĐV</h2>
        <p className="studio-section-desc">Xanh → vàng → đỏ: thời gian hiện diện tăng dần</p>
      </div>
      <button type="button" className="studio-btn-secondary" aria-expanded={!hidden} aria-controls={mapId} onClick={() => setHidden(value => !value)}>
        {hidden ? 'Hiện bản đồ' : 'Ẩn bản đồ'}
      </button>
    </div>
    <div className="studio-heatmap-filters">
      <div className="studio-mode-pills" role="group" aria-label="Chọn VĐV heatmap">
        {(data?.players || [{ playerId: 1 }, { playerId: 2 }]).map(p => <button type="button" key={p.playerId}
          aria-pressed={playerId === p.playerId} className={playerId === p.playerId ? 'is-active' : ''}
          onClick={() => { setPlayerId(p.playerId); setCell(null) }}>P{p.playerId}</button>)}
      </div>
      <div className="studio-mode-pills" role="group" aria-label="Phạm vi heatmap">
        <button type="button" aria-pressed={scope === 'match'} className={scope === 'match' ? 'is-active' : ''} onClick={() => setScope('match')}>Toàn trận</button>
        <button type="button" aria-pressed={scope === 'rally'} className={scope === 'rally' ? 'is-active' : ''} onClick={() => setScope('rally')}>Pha đang xem</button>
      </div>
    </div>
    <div id={mapId} hidden={hidden}>
      {noRally ? <p className="studio-heatmap-empty" role="status">Đang ngoài pha bóng. Chọn một pha để xem heatmap.</p>
        : state.key === key && state.error ? <div className="studio-heatmap-empty" role="alert">
          Không tải được heatmap. <button type="button" onClick={() => setRetry(value => value + 1)}>Thử lại</button>
        </div> : !model ? <p className="studio-heatmap-empty" role="status">Đang tổng hợp vị trí VĐV…</p>
          : data.status === 'processing' ? <p className="studio-heatmap-empty" role="status">Video đang được phân tích. Thử lại khi hoàn tất. <button type="button" onClick={() => setRetry(value => value + 1)}>Tải lại</button></p>
            : !player?.bins.length ? <p className="studio-heatmap-empty" role="status">Chưa đủ tọa độ sân hợp lệ cho P{playerId} trong phạm vi này. Không tạo bản đồ từ khung dự đoán.</p>
              : <>
                <div className="studio-heatmap-body">
                  <div className="studio-heatmap-court">
                    <svg viewBox={`0 0 ${width} ${height}`} role="img" tabIndex={0} aria-label={`Heatmap P${playerId}. Dùng phím mũi tên để xem thời gian từng ô.`}
                      onPointerMove={selectCell} onKeyDown={moveCell}>
                      <title>Heatmap vị trí P{playerId} · sân xa ở trên, sân gần ở dưới</title>
                      <defs>
                        <clipPath id={clipId}><rect width={width} height={height} rx=".15" /></clipPath>
                      </defs>
                      <rect width={width} height={height} rx=".15" fill="#121d2a" />
                      <rect x={x(0)} y={y(0)} width={court.width} height={court.length} fill="#17354a" />
                      {heatmapImage && <image href={heatmapImage} width={width} height={height} preserveAspectRatio="none" clipPath={`url(#${clipId})`} />}
                      <g fill="none" stroke="#ddeaf3" strokeWidth=".04">
                        <rect x={x(0)} y={y(0)} width={court.width} height={court.length} />
                        {[court.netY - court.kitchen, court.netY + court.kitchen].map(line => <path key={line} d={`M${x(0)} ${y(line)}H${x(court.width)}`} />)}
                        <path d={`M${x(court.width / 2)} ${y(0)}V${y(court.netY - court.kitchen)}M${x(court.width / 2)} ${y(court.netY + court.kitchen)}V${y(court.length)}`} />
                        <path d={`M${x(-.2)} ${y(court.netY)}H${x(court.width + .2)}`} stroke="#ccff80" strokeWidth=".08" />
                      </g>
                      <g fill="#ddeaf3" fontSize=".6" textAnchor="middle">
                        <text x={width / 2} y="1.15">Sân xa</text>
                        <text x={width / 2} y={height - .7}>Sân gần</text>
                      </g>
                      {cell && <rect x={cell[0] * grid.binSizeMeters} y={cell[1] * grid.binSizeMeters} width={grid.binSizeMeters} height={grid.binSizeMeters} fill="none" stroke="white" strokeWidth=".05" />}
                    </svg>
                    <span className="studio-heatmap-cell-info" aria-live="polite">{cell ? `${seconds(player.raw[cell[1] * grid.cols + cell[0]])} giây tại ô đang chọn` : 'Di chuột hoặc dùng phím mũi tên để xem từng ô'}</span>
                  </div>
                  <div className="studio-heatmap-details">
                    <strong>P{playerId} · Thời gian theo vùng</strong>
                    {ZONES.map(([id, label]) => {
                      const pct = player.observedSeconds ? 100 * player.zoneSeconds[id] / player.observedSeconds : 0
                      return <div className="studio-heatmap-zone" key={id}>
                        <div><span>{label}</span><strong>{Math.round(pct)}%</strong></div>
                        <div className="studio-heatmap-track"><span style={{ width: `${pct}%` }} /></div>
                      </div>
                    })}
                    <div className="studio-heatmap-coverage">
                      <div><strong>Độ bao phủ dữ liệu</strong><strong>{Math.round(player.coverage * 100)}%</strong></div>
                      <span>{seconds(player.observedSeconds)} / {seconds(data.expectedSeconds)} giây có vị trí hợp lệ</span>
                    </div>
                    <p className="studio-heatmap-note">{player.coverage < .6 ? 'Tracking còn thiếu nhiều. ' : ''}Vùng trống có thể do thiếu tracking. Tỉ lệ vùng tính trên thời gian có dữ liệu.</p>
                    <div className="studio-heatmap-legend"><div style={{ background: `linear-gradient(90deg, ${[0, .25, .5, .75, 1].map(heatColor).join(', ')})` }} /><span>Ít thời gian</span><span>Nhiều thời gian</span></div>
                    <p className="studio-heatmap-note">Ô 0,5 × 0,5m · Thang màu chung P1–P{data.players.length} · Làm mượt để hiển thị</p>
                  </div>
                </div>
                <p className="studio-heatmap-note">Chỉ tính vị trí đo trong các khoảng pha được phân tích; ranh giới bóng sống là ước lượng. Vùng ngoài vạch sân là khoảng lùi cứu bóng.</p>
              </>}
    </div>
  </div>
}
