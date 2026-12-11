import React, { useEffect, useMemo, useState } from 'react'
import { api } from '../api.js'
import { formatMatchDurationVi } from '../pickleiq/processingAdapter.js'
import { computeCompositeScore } from './studioStats.js'

const DEFAULT_PROFILE = {
  display_name: 'Vận Động Viên PickleIQ',
  club: 'CLB Pickleball Local',
  dominant_hand: 'right',
  skill_level: 'DUPR 3.5+',
  preferred_mode: 'doubles',
  bio: 'Theo dõi kỹ thuật di chuyển, bám vùng bếp (NVZ) và phối hợp đồng đội qua video.',
}

function formatDateVi(ts) {
  if (!ts) return '—'
  return new Date(Number(ts) * 1000).toLocaleDateString('vi-VN', {
    day: '2-digit', month: '2-digit', year: 'numeric',
  })
}

function statusChipInfo(status) {
  if (status === 'ready') return { label: 'ĐÃ XỬ LÝ', cls: 'is-primary' }
  if (status === 'needs-start' || status === 'needs-identity') return { label: 'TIẾP TỤC TỰ ĐỘNG', cls: 'is-cyan' }
  if (status === 'needs-review') return { label: 'CHỜ TRACKING', cls: 'is-cyan' }
  return { label: 'ĐANG XỬ LÝ', cls: 'is-orange' }
}

function initialsFromName(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean)
  if (parts.length >= 2) return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return 'PQ'
}

export default function OverviewDashboard({
  clips,
  activeClip,
  matchSummary,
  clipData,
  segments,
  timelineDuration,
  loadingClip,
  deletingId,
  llmSettings = null,
  userProfile = null,
  onUpdateProfile,
  onSelectClip,
  onOpenVideoWorkspace,
  onDeleteClip,
  onOpenSettings,
}) {
  const profile = userProfile || DEFAULT_PROFILE
  const [editing, setEditing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [saveMsg, setSaveMsg] = useState('')
  const [saveErr, setSaveErr] = useState('')
  const [draft, setDraft] = useState(profile)

  useEffect(() => {
    setDraft(userProfile || DEFAULT_PROFILE)
  }, [userProfile])

  const compositeScore = useMemo(() => computeCompositeScore(matchSummary), [matchSummary])
  const teamA = matchSummary?.teamA || { label: 'Đội A', players: [], score: null }
  const teamB = matchSummary?.teamB || { label: 'Đội B', players: [], score: null }
  const scoreAvailable = teamA.score !== null && teamB.score !== null

  const readyClipsCount = useMemo(() => clips.filter((c) => c.status === 'ready').length, [clips])
  const doublesCount = useMemo(() => clips.filter((c) => c.matchType !== 'singles').length, [clips])
  const singlesCount = useMemo(() => clips.filter((c) => c.matchType === 'singles').length, [clips])
  const totalPlaySeconds = useMemo(
    () => clips.reduce((sum, c) => sum + (Number(c.durationSeconds) > 0 ? Number(c.durationSeconds) : 0), 0),
    [clips],
  )

  const handleSaveProfile = async (e) => {
    e?.preventDefault?.()
    if (!onUpdateProfile) return
    setSaving(true)
    setSaveMsg('')
    setSaveErr('')
    try {
      await onUpdateProfile(draft)
      setEditing(false)
      setSaveMsg('Đã cập nhật hồ sơ cá nhân.')
    } catch (err) {
      setSaveErr(err?.message || 'Không thể lưu hồ sơ cá nhân.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      {/* 1. USER PROFILE HERO CARD (CLEAN PERSONAL HUB — NO UPLOAD CLUTTER) */}
      <section className="studio-card studio-hero-banner" aria-label="Trang cá nhân vận động viên">
        <div className="studio-hero-glow-a" />
        <div className="studio-hero-glow-b" />

        <div className="studio-hero-id">
          <div className="studio-hero-avatar" style={{ fontWeight: 800, fontSize: 20, letterSpacing: '0.03em' }}>
            {initialsFromName(profile.display_name)}
          </div>
          <div className="studio-hero-meta">
            <div className="studio-hero-title-row">
              <h1 className="studio-hero-title">{profile.display_name}</h1>
              <span className="studio-chip is-cyan">
                {profile.dominant_hand === 'left' ? 'TAY TRÁI' : 'TAY PHẢI'}
              </span>
              <span className="studio-chip is-primary">{profile.skill_level}</span>
              <span className="studio-chip is-muted">
                {profile.preferred_mode === 'singles' ? 'ĐÁNH ĐƠN' : 'ĐÁNH ĐÔI'}
              </span>
            </div>
            <p style={{ margin: 0, fontSize: 12.5, color: 'var(--st-text-dim)', lineHeight: 1.5 }}>
              <strong style={{ color: 'var(--st-text)' }}>{profile.club}</strong>
              {profile.bio ? ` · ${profile.bio}` : ''}
            </p>
          </div>
        </div>

        <div className="studio-hero-right">
          {onOpenSettings && (
            <button
              type="button"
              className="studio-btn-secondary"
              onClick={onOpenSettings}
              title="Cấu hình mô hình & API AI"
            >
              <span className="material-symbols-outlined" style={{ fontSize: 17 }}>smart_toy</span>
              {llmSettings?.effective_provider === 'openai'
                ? llmSettings.model
                : llmSettings?.effective_provider === 'anthropic'
                  ? 'Claude (.env)'
                  : 'Cài đặt AI'}
            </button>
          )}
          <button
            type="button"
            className="studio-btn-secondary is-accent-cyan"
            onClick={() => {
              setSaveMsg('')
              setSaveErr('')
              setEditing((prev) => !prev)
            }}
          >
            <span className="material-symbols-outlined" style={{ fontSize: 17 }}>edit</span>
            {editing ? 'Đóng chỉnh sửa' : 'Chỉnh sửa hồ sơ'}
          </button>
          {activeClip && (
            <button type="button" className="studio-btn-primary" onClick={() => onOpenVideoWorkspace()}>
              <span className="material-symbols-outlined" style={{ fontSize: 18 }}>smart_display</span>
              Phân tích Video AI
            </button>
          )}
        </div>
      </section>

      {saveMsg && (
        <div className="studio-callout is-success">
          <span className="material-symbols-outlined" style={{ fontSize: 18 }}>check_circle</span>
          <span>{saveMsg}</span>
        </div>
      )}
      {saveErr && (
        <div className="studio-callout is-error">
          <span className="material-symbols-outlined" style={{ fontSize: 18 }}>error</span>
          <span>{saveErr}</span>
        </div>
      )}

      {/* INLINE PROFILE EDITOR */}
      {editing && (
        <form className="studio-card" onSubmit={handleSaveProfile} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <h2 className="studio-section-title" style={{ margin: 0 }}>Cập Nhật Hồ Sơ Cá Nhân</h2>
            <span style={{ fontSize: 11.5, color: 'var(--st-text-dim)' }}>Lưu trực tiếp vào SQLite cục bộ</span>
          </div>

          <div className="studio-form-row-2">
            <label className="studio-field">
              <span className="studio-field-label">Tên vận động viên</span>
              <input
                type="text"
                required
                className="studio-input"
                value={draft.display_name || ''}
                onChange={(e) => setDraft((p) => ({ ...p, display_name: e.target.value }))}
                placeholder="VD: Tuấn Nguyễn"
              />
            </label>
            <label className="studio-field">
              <span className="studio-field-label">CLB / Nhóm sân</span>
              <input
                type="text"
                className="studio-input"
                value={draft.club || ''}
                onChange={(e) => setDraft((p) => ({ ...p, club: e.target.value }))}
                placeholder="CLB Pickleball..."
              />
            </label>
          </div>

          <div className="studio-form-row-2">
            <label className="studio-field">
              <span className="studio-field-label">Tay thuận &amp; Thể thức sở trường</span>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                <select
                  className="studio-select"
                  value={draft.dominant_hand || 'right'}
                  onChange={(e) => setDraft((p) => ({ ...p, dominant_hand: e.target.value }))}
                >
                  <option value="right">Tay phải</option>
                  <option value="left">Tay trái</option>
                </select>
                <select
                  className="studio-select"
                  value={draft.preferred_mode || 'doubles'}
                  onChange={(e) => setDraft((p) => ({ ...p, preferred_mode: e.target.value }))}
                >
                  <option value="doubles">Đánh đôi (4 VĐV)</option>
                  <option value="singles">Đánh đơn (2 VĐV)</option>
                </select>
              </div>
            </label>
            <label className="studio-field">
              <span className="studio-field-label">Trình độ / Mục tiêu</span>
              <input
                type="text"
                className="studio-input"
                value={draft.skill_level || ''}
                onChange={(e) => setDraft((p) => ({ ...p, skill_level: e.target.value }))}
                placeholder="DUPR 3.5+, ổn định third shot drop..."
              />
            </label>
          </div>

          <label className="studio-field">
            <span className="studio-field-label">Ghi chú luyện tập / Tiểu sử</span>
            <textarea
              rows={2}
              className="studio-textarea"
              value={draft.bio || ''}
              onChange={(e) => setDraft((p) => ({ ...p, bio: e.target.value }))}
            />
          </label>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
            <button type="button" className="studio-btn-secondary" onClick={() => setEditing(false)}>Hủy</button>
            <button type="submit" className="studio-btn-primary" disabled={saving}>
              {saving ? 'Đang lưu...' : 'Lưu hồ sơ'}
            </button>
          </div>
        </form>
      )}

      {/* 2. 4-CARD PERSONAL SUMMARY ACROSS RECORDED MATCHES */}
      <section className="studio-kpi-grid-4" aria-label="Tổng hợp hoạt động cá nhân">
        <div className="studio-kpi-card">
          <div className="studio-kpi-head">
            <span className="studio-kpi-label">Trận đã phân tích</span>
            <span className="studio-kpi-icon material-symbols-outlined">video_library</span>
          </div>
          <div className="studio-kpi-value-row">
            <span className="studio-kpi-numeral studio-num">{readyClipsCount}</span>
            <span style={{ fontSize: 12, color: 'var(--st-text-dim)', fontWeight: 600 }}>
              / {clips.length} video
            </span>
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--st-primary)' }}>
            Sẵn sàng xem video &amp; nhận xét AI
          </div>
        </div>

        <div className="studio-kpi-card">
          <div className="studio-kpi-head">
            <span className="studio-kpi-label">Phân bố thể thức</span>
            <span className="studio-kpi-icon is-cyan material-symbols-outlined">groups</span>
          </div>
          <div className="studio-kpi-value-row">
            <span className="studio-kpi-numeral studio-num">{doublesCount}</span>
            <span style={{ fontSize: 12, color: 'var(--st-secondary)', fontWeight: 700 }}>
              đôi · {singlesCount} đơn
            </span>
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)' }}>
            Tự động phân biệt trận 2 hoặc 4 VĐV
          </div>
        </div>

        <div className="studio-kpi-card">
          <div className="studio-kpi-head">
            <span className="studio-kpi-label">Tổng thời lượng ghi hình</span>
            <span className="studio-kpi-icon material-symbols-outlined">schedule</span>
          </div>
          <div className="studio-kpi-value-row">
            <span style={{ fontSize: 22, fontWeight: 800 }} className="studio-num">
              {totalPlaySeconds > 0
                ? formatMatchDurationVi(totalPlaySeconds)
                : formatMatchDurationVi(matchSummary?.durationSeconds || timelineDuration)}
            </span>
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--st-text-dim)' }}>
            Tính từ tất cả video đã tải lên
          </div>
        </div>

        <div className="studio-kpi-card">
          <div className="studio-kpi-head">
            <span className="studio-kpi-label">Trận đang chọn gần nhất</span>
            <span className="studio-kpi-icon is-orange material-symbols-outlined">analytics</span>
          </div>
          <div className="studio-kpi-value-row">
            <span className="studio-kpi-numeral studio-num">
              {compositeScore !== null ? compositeScore : '—'}
            </span>
            <span style={{ fontSize: 12, color: 'var(--st-text-dim)', fontWeight: 600 }}>
              /100 · {scoreAvailable ? `${teamA.score}-${teamB.score}` : 'Chờ KPI'}
            </span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 11.5, gap: 6 }}>
            <span style={{ color: 'var(--st-text-dim)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {loadingClip ? 'Đang tải...' : (activeClip?.filename || `${segments.length} pha bóng`)}
            </span>
            {activeClip && (
              <button
                type="button"
                className="studio-pill-btn is-selected"
                style={{ flex: 'none' }}
                onClick={() => onOpenVideoWorkspace()}
              >
                Xem chi tiết →
              </button>
            )}
          </div>
        </div>
      </section>

      {/* 3. CLEAN MATCH HISTORY LIST (NO UPLOAD BUTTON CLUTTER) */}
      <section className="studio-card" aria-label="Lịch sử trận đấu của bạn">
        <div className="studio-section-head">
          <div>
            <h2 className="studio-section-title">Lịch Sử Trận Đấu &amp; Phiên Đã Lưu ({clips.length})</h2>
            <p className="studio-section-desc">
              Chọn trận bất kỳ để mở phòng Phân Tích Video AI (biểu đồ từng pha, bản đồ sân, cự ly VĐV &amp; nhận xét HLV)
            </p>
          </div>
          <span className="studio-chip is-muted">{readyClipsCount} TRẬN HOÀN TẤT</span>
        </div>

        {clips.length === 0 ? (
          <div className="studio-subcard" style={{ textAlign: 'center', padding: 28 }}>
            <p style={{ margin: 0, color: 'var(--st-text-dim)', fontSize: 13.5 }}>
              Chưa có trận đấu nào. Bạn có thể tải trận đấu mới từ mục <strong>Tải Video Mới</strong> ở menu bên trái.
            </p>
          </div>
        ) : (
          <div className="studio-table-wrap">
            <table className="studio-table">
              <thead>
                <tr>
                  <th>Video / Trận Đấu</th>
                  <th>Thể Thức</th>
                  <th>Thời Lượng</th>
                  <th>Ngày Tải Lên</th>
                  <th>Trạng Thái AI</th>
                  <th>Thao Tác</th>
                </tr>
              </thead>
              <tbody>
                {clips.map((clip) => {
                  const isSelected = activeClip?.id === clip.id
                  const chip = statusChipInfo(clip.status)
                  return (
                    <tr
                      key={clip.id}
                      style={isSelected ? { background: 'rgba(204, 255, 128, 0.05)' } : undefined}
                    >
                      <td>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                          <span
                            style={{
                              width: 8,
                              height: 8,
                              borderRadius: '50%',
                              background: isSelected ? 'var(--st-primary)' : 'var(--st-surface-variant)',
                              flex: 'none',
                            }}
                          />
                          <div>
                            <div style={{ fontWeight: 700, color: isSelected ? 'var(--st-primary)' : 'var(--st-text)' }}>
                              {clip.filename}
                            </div>
                            <div className="studio-mono" style={{ fontSize: 10.5, color: 'var(--st-text-muted)' }}>
                              {clip.id}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td style={{ color: 'var(--st-text-dim)', fontSize: 12.5 }}>
                        {clip.matchType === 'singles' ? 'Đánh đơn' : 'Đánh đôi'}
                      </td>
                      <td className="studio-mono" style={{ color: 'var(--st-text-dim)', fontSize: 12 }}>
                        {clip.durationSeconds ? formatMatchDurationVi(clip.durationSeconds) : '—'}
                      </td>
                      <td style={{ color: 'var(--st-text-dim)' }}>{formatDateVi(clip.uploadedAt)}</td>
                      <td>
                        <span className={`studio-chip ${chip.cls}`}>{chip.label}</span>
                      </td>
                      <td style={{ textAlign: 'right' }}>
                        <div style={{ display: 'inline-flex', gap: 8, alignItems: 'center' }}>
                          <button
                            type="button"
                            className="studio-btn-secondary"
                            style={{ padding: '6px 11px', fontSize: 12 }}
                            onClick={() => onSelectClip(clip, { openVideo: true })}
                          >
                            {clip.status === 'ready' ? 'Phân tích video' : 'Tiếp tục xử lý'}
                          </button>
                          {clip.status === 'ready' && (
                            <a
                              href={api.exportMatchJsonUrl(clip.id)}
                              download={`match_${clip.id.slice(0, 8)}.json`}
                              className="studio-btn-secondary"
                              style={{ padding: '6px 11px', fontSize: 12, textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 4, color: '#3fa34d', borderColor: '#3fa34d55' }}
                              title="Tải file JSON chuẩn giải đấu của trận này"
                            >
                              <span className="material-symbols-outlined" style={{ fontSize: 15 }}>download</span>
                              Xuất JSON
                            </a>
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
    </>
  )
}
