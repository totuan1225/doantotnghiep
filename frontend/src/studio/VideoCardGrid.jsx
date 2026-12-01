import React, { useMemo, useState } from 'react'
import VideoCard from './VideoCard.jsx'

const FILTER_TABS = [
  { id: 'all', label: 'Tất cả' },
  { id: 'ready', label: 'Đã phân tích' },
  { id: 'pending', label: 'Chưa phân tích' },
]

export default function VideoCardGrid({
  clips,
  summaryMap = {},
  onSelectClip,
  onStartUpload,
}) {
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return clips.filter((c) => {
      if (q && !c.filename.toLowerCase().includes(q) && !c.id.toLowerCase().includes(q)) return false
      if (filter === 'ready' && c.status !== 'ready') return false
      if (filter === 'pending' && c.status === 'ready') return false
      return true
    })
  }, [clips, search, filter])

  const counts = useMemo(() => ({
    all: clips.length,
    ready: clips.filter((c) => c.status === 'ready').length,
    pending: clips.filter((c) => c.status !== 'ready').length,
  }), [clips])

  return (
    <section style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h1 className="studio-headline" style={{ margin: 0, fontSize: 22, fontWeight: 800 }}>
            Video Pickleball Đã Phân Tích
          </h1>
          <p style={{ margin: '4px 0 0', fontSize: 13, color: 'var(--st-text-dim)' }}>
            Chọn video để xem phân tích AI, biểu đồ pha bóng và nhận xét HLV
          </p>
        </div>
        <button type="button" className="studio-btn-primary" onClick={onStartUpload}>
          <span className="material-symbols-outlined" style={{ fontSize: 18 }}>add</span>
          Tải Video Mới
        </button>
      </div>

      {/* Search + Filters */}
      <div className="studio-card" style={{ padding: '14px 18px', display: 'flex', flexWrap: 'wrap', gap: 14, alignItems: 'center' }}>
        <div className="studio-search-box" style={{ flex: '1 1 260px' }}>
          <span className="material-symbols-outlined">search</span>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Tìm kiếm trận, đội, vòng đấu..."
          />
        </div>

        <div className="studio-mode-pills" role="group" aria-label="Bộ lọc trạng thái">
          {FILTER_TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={filter === tab.id ? 'is-active' : ''}
              onClick={() => setFilter(tab.id)}
            >
              {tab.label} ({counts[tab.id]})
            </button>
          ))}
        </div>
      </div>

      {/* Grid */}
      {filtered.length === 0 ? (
        <div className="studio-card" style={{ textAlign: 'center', padding: 32 }}>
          <p style={{ margin: 0, color: 'var(--st-text-dim)', fontSize: 14 }}>
            {clips.length === 0
              ? 'Chưa có video nào. Hãy tải video đầu tiên.'
              : 'Không tìm thấy video phù hợp với bộ lọc.'}
          </p>
        </div>
      ) : (
        <div className="studio-video-grid">
          {filtered.map((clip) => (
            <VideoCard
              key={clip.id}
              clip={clip}
              matchSummary={summaryMap[clip.id] || null}
              onClick={() => onSelectClip(clip, { openVideo: true })}
            />
          ))}
        </div>
      )}
    </section>
  )
}
