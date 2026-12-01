import React, { useState } from 'react'

const NAV_ITEMS = [
  { id: 'overview', label: 'Tổng quan', icon: 'dashboard' },
  { id: 'profile', label: 'Hồ sơ VĐV', icon: 'person' },
  { id: 'coaching', label: 'HLV AI', icon: 'smart_toy', badge: 'Thử nghiệm' },
  { id: 'video', label: 'Phân tích trận đấu', icon: 'analytics' },
]

const SPORT_SECTIONS = [
  {
    id: 'pickleball',
    label: 'Pickleball',
    icon: 'sports_tennis',
    active: true,
    children: [
      { id: 'sport-pb-info', label: 'Thông tin chung', icon: 'info' },
      { id: 'sport-pb-videos', label: 'Video đã phân tích', icon: 'video_library' },
      { id: 'sport-pb-gallery', label: 'Kho ảnh', icon: 'photo_library' },
    ],
  },
  {
    id: 'badminton',
    label: 'Cầu lông',
    icon: 'sports',
    comingSoon: true,
    children: [],
  },
  {
    id: 'football',
    label: 'Bóng đá',
    icon: 'sports_soccer',
    comingSoon: true,
    children: [],
  },
]

const BOTTOM_ITEMS = [
  { id: 'player-matching', label: 'Player Matching', icon: 'group_work', comingSoon: true },
  { id: 'tournament', label: 'Tournament', icon: 'emoji_events', comingSoon: true },
]

export default function Sidebar({
  activeNav,
  onNavigate,
  clips = [],
  readyPct = 100,
  readyCount = 0,
  totalCount = 0,
  llmSettings = null,
  canManageSettings = false,
  onOpenSettings,
  onStartUpload,
  onSwitchToTesting,
}) {
  const [expanded, setExpanded] = useState({ pickleball: true })

  const toggleSection = (id) => {
    setExpanded((prev) => ({ ...prev, [id]: !prev[id] }))
  }

  const readyClipsCount = clips.filter((c) => c.status === 'ready').length

  return (
    <aside className="studio-sidebar" aria-label="Điều hướng chính PickleIQ Studio">
      <div>
        {/* Brand */}
        <div className="studio-brand-bar">
          <div className="studio-brand-mark">
            <span className="material-symbols-outlined">sports_tennis</span>
          </div>
          <div className="studio-brand-title">
            <span className="studio-brand-name">PICKLEIQ</span>
            <span className="studio-brand-sub">KINEMATIC VISION</span>
          </div>
        </div>

        <div className="studio-sidebar-pill">
          <span>PHÂN TÍCH AI</span>
          <span>V2.0 PRO</span>
        </div>

        {/* Main Nav */}
        <nav className="studio-nav">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`studio-nav-btn${activeNav === item.id ? ' is-active' : ''}`}
              onClick={() => onNavigate(item.id)}
            >
              <span className="studio-nav-btn-left">
                <span className="material-symbols-outlined">{item.icon}</span>
                <span>{item.label}</span>
              </span>
              {item.badge && (
                <span className="studio-nav-badge is-experiment">{item.badge}</span>
              )}
            </button>
          ))}
        </nav>

        {/* Divider */}
        <div className="studio-sidebar-divider" />

        {/* Sport Sections */}
        <nav className="studio-nav">
          {SPORT_SECTIONS.map((sport) => (
            <div key={sport.id}>
              <button
                type="button"
                className={`studio-nav-btn studio-sport-btn${
                  sport.active && expanded[sport.id] ? ' is-expanded' : ''
                }${sport.comingSoon ? ' is-disabled' : ''}`}
                onClick={() => {
                  if (!sport.comingSoon) toggleSection(sport.id)
                }}
                disabled={sport.comingSoon}
              >
                <span className="studio-nav-btn-left">
                  <span className="material-symbols-outlined">{sport.icon}</span>
                  <span>{sport.label}</span>
                </span>
                {sport.comingSoon ? (
                  <span className="studio-nav-badge is-coming-soon">Sắp ra mắt</span>
                ) : (
                  <span className="material-symbols-outlined studio-chevron">
                    {expanded[sport.id] ? 'expand_less' : 'expand_more'}
                  </span>
                )}
              </button>

              {/* Submenu */}
              {sport.active && expanded[sport.id] && sport.children.length > 0 && (
                <div className="studio-sport-submenu">
                  {sport.children.map((child) => (
                    <button
                      key={child.id}
                      type="button"
                      className={`studio-nav-btn studio-sub-btn${activeNav === child.id ? ' is-active' : ''}`}
                      onClick={() => onNavigate(child.id)}
                    >
                      <span className="studio-nav-btn-left">
                        <span className="material-symbols-outlined" style={{ fontSize: 18 }}>{child.icon}</span>
                        <span>{child.label}</span>
                      </span>
                      {child.id === 'sport-pb-videos' && readyClipsCount > 0 && (
                        <span className="studio-nav-badge">{readyClipsCount}</span>
                      )}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
        </nav>

        {/* Divider */}
        <div className="studio-sidebar-divider" />

        {/* Bottom items */}
        <nav className="studio-nav">
          {BOTTOM_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className="studio-nav-btn is-disabled"
              disabled
            >
              <span className="studio-nav-btn-left">
                <span className="material-symbols-outlined">{item.icon}</span>
                <span>{item.label}</span>
              </span>
              <span className="studio-nav-badge is-coming-soon">Sắp ra mắt</span>
            </button>
          ))}

          {/* Upload button */}
          <button
            type="button"
            className={`studio-nav-btn${activeNav === 'pipeline' ? ' is-active' : ''}`}
            onClick={onStartUpload}
          >
            <span className="studio-nav-btn-left">
              <span className="material-symbols-outlined">add_circle</span>
              <span>Tải Video Mới</span>
            </span>
          </button>

          {canManageSettings && (
            <button
              type="button"
              className={`studio-nav-btn${activeNav === 'settings' ? ' is-active' : ''}`}
              onClick={onOpenSettings}
            >
              <span className="studio-nav-btn-left">
                <span className="material-symbols-outlined">settings</span>
                <span>Cài đặt</span>
              </span>
            </button>
          )}
        </nav>
      </div>

      {/* Footer */}
      <div className="studio-sidebar-footer">
        <div className="studio-telemetry-card">
          <div className="studio-telemetry-head">
            <span style={{ color: 'var(--st-text-dim)' }}>BACKEND TRACKNET</span>
            <span style={{ color: 'var(--st-primary)' }} className="studio-num">{readyPct}%</span>
          </div>
          <div className="studio-telemetry-bar">
            <span style={{ width: `${readyPct}%` }} />
          </div>
          <span style={{ fontSize: 10.5, color: 'var(--st-text-dim)' }}>
            {readyCount}/{totalCount} clip sẵn sàng · Local API 8420
          </span>
        </div>
        {canManageSettings && <button
          type="button"
          className="studio-telemetry-card"
          onClick={onOpenSettings}
          style={{ width: '100%', textAlign: 'left', cursor: 'pointer', color: 'inherit', marginTop: 8 }}
        >
          <div className="studio-telemetry-head">
            <span style={{ color: 'var(--st-text-dim)' }}>AI COACHING ENGINE</span>
            <span style={{ color: llmSettings?.effective_provider ? 'var(--st-primary)' : 'var(--st-tertiary-soft)' }}>
              {llmSettings?.effective_provider === 'openai'
                ? 'OPENAI'
                : llmSettings?.effective_provider === 'anthropic'
                  ? 'CLAUDE'
                  : 'CHƯA CÀI'}
            </span>
          </div>
          <span className="studio-mono" style={{ fontSize: 10.5, color: 'var(--st-secondary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {llmSettings?.effective_provider === 'openai'
              ? (llmSettings.coaching_model || llmSettings.model)
              : 'Bấm để cấu hình URL / Key / Model'}
          </span>
        </button>}

        {onSwitchToTesting && (
          <button
            type="button"
            className="studio-testing-btn"
            onClick={onSwitchToTesting}
            style={{ marginTop: 8, width: '100%' }}
          >
            Testing
          </button>
        )}
      </div>
    </aside>
  )
}
