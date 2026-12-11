import React from 'react'

function formatDateVi(ts) {
  if (!ts) return '—'
  return new Date(Number(ts) * 1000).toLocaleDateString('vi-VN', {
    day: '2-digit', month: '2-digit', year: 'numeric',
  })
}

function statusMeta(status) {
  if (status === 'ready') return { label: 'ĐÃ XỬ LÝ', cls: 'is-primary' }
  if (status === 'needs-start' || status === 'needs-identity') return { label: 'TIẾP TỤC TỰ ĐỘNG', cls: 'is-cyan' }
  if (status === 'needs-review') return { label: 'CHỜ TRACKING', cls: 'is-cyan' }
  return { label: 'ĐANG XỬ LÝ', cls: 'is-orange' }
}

export default function ClipsLibrary({
  clips,
  activeVideoId,
  deletingId,
  onSelectClip,
  onDeleteClip,
  onStartUpload,
}) {
  return (
    <section className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div className="studio-section-head">
        <div>
          <h1 className="studio-headline" style={{ margin: 0, fontSize: 22, fontWeight: 800 }}>
            Kho Video &amp; Phiên Phân Tích ({clips.length})
          </h1>
          <p className="studio-section-desc">
            Quản lý tất cả video Pickleball đã tải lên · Mở lại bảng tổng quan, xem video tracking hoặc tiếp tục xử lý
          </p>
        </div>
        <button type="button" className="studio-btn-primary" onClick={onStartUpload}>
          <span className="material-symbols-outlined" style={{ fontSize: 18 }}>add_circle</span>
          Tải Video Mới
        </button>
      </div>

      {clips.length === 0 ? (
        <div className="studio-subcard" style={{ textAlign: 'center', padding: 32 }}>
          <p style={{ margin: '0 0 14px', color: 'var(--st-text-dim)' }}>Chưa có video nào trong cơ sở dữ liệu.</p>
          <button type="button" className="studio-btn-primary" onClick={onStartUpload}>Tải Video Đầu Tiên</button>
        </div>
      ) : (
        <div className="studio-table-wrap">
          <table className="studio-table">
            <thead>
              <tr>
                <th>Tên Clip</th>
                <th>Ngày Tải</th>
                <th>Trạng Thái</th>
                <th>Hành Động</th>
              </tr>
            </thead>
            <tbody>
              {clips.map((clip) => {
                const chip = statusMeta(clip.status)
                const active = clip.id === activeVideoId
                return (
                  <tr key={clip.id} style={active ? { background: 'rgba(204,255,128,0.05)' } : undefined}>
                    <td>
                      <div style={{ fontWeight: 700 }}>{clip.filename}</div>
                      <div className="studio-mono" style={{ fontSize: 10.5, color: 'var(--st-text-muted)' }}>
                        {clip.id}
                      </div>
                    </td>
                    <td style={{ color: 'var(--st-text-dim)' }}>{formatDateVi(clip.uploadedAt)}</td>
                    <td><span className={`studio-chip ${chip.cls}`}>{chip.label}</span></td>
                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'inline-flex', gap: 8 }}>
                        {clip.status === 'ready' ? (
                          <>
                            <button
                              type="button"
                              className="studio-btn-secondary"
                              onClick={() => onSelectClip(clip, { openVideo: false })}
                            >
                              Tổng quan
                            </button>
                            <button
                              type="button"
                              className="studio-btn-primary"
                              onClick={() => onSelectClip(clip, { openVideo: true })}
                            >
                              Mở Video AI
                            </button>
                          </>
                        ) : (
                          <button
                            type="button"
                            className="studio-btn-secondary is-accent-cyan"
                            onClick={() => onSelectClip(clip, { openVideo: false })}
                          >
                            Tiếp tục ({clip.resumeStage === 'review' ? 'tracking tự động' : (clip.resumeStage || 'phân tích tiếp')})
                          </button>
                        )}
                        <button
                          type="button"
                          className="studio-btn-danger"
                          disabled={deletingId === clip.id}
                          onClick={() => onDeleteClip(clip)}
                        >
                          {deletingId === clip.id ? 'Đang xóa…' : 'Xóa'}
                        </button>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
