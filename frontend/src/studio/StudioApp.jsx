import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../api.js'
import {
  buildRallySegments,
  getPass2ProcessingState,
  listPastClips,
  loadClipResults,
  normalizeMatchSummary,
  resumeReviewState,
  submitRallySelections,
} from '../pickleiq/processingAdapter.js'
import ClipsLibrary from './ClipsLibrary.jsx'
import OverviewDashboard from './OverviewDashboard.jsx'
import PipelineWorkflow from './PipelineWorkflow.jsx'
import SettingsPage from './SettingsPage.jsx'
import Sidebar from './Sidebar.jsx'
import VideoAnalysisWorkspace from './VideoAnalysisWorkspace.jsx'
import VideoCardGrid from './VideoCardGrid.jsx'

export default function StudioApp({ user, onLogout, onOpenAdmin, onSwitchToTesting, canManageSettings = false }) {
  const [activeNav, setActiveNav] = useState('overview') // 'overview' | 'video' | 'clips' | 'pipeline'
  const [clips, setClips] = useState([])
  const [clipsLoaded, setClipsLoaded] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [matchFilter, setMatchFilter] = useState('all') // 'all' | 'doubles' | 'singles'

  const [activeVideoId, setActiveVideoId] = useState(null)
  const [activeLocalFile, setActiveLocalFile] = useState(null)
  const [clipData, setClipData] = useState(null)
  const [rawSummary, setRawSummary] = useState(null)
  const [reportStats, setReportStats] = useState(null)
  const [loadingClip, setLoadingClip] = useState(false)
  const [deletingId, setDeletingId] = useState(null)
  const [bannerError, setBannerError] = useState('')

  const [resumeSession, setResumeSession] = useState(null)
  const [videoSeekTarget, setVideoSeekTarget] = useState(null)
  const [videoTipTarget, setVideoTipTarget] = useState(null)
  const [summaryMap, setSummaryMap] = useState({})

  const [llmSettings, setLlmSettings] = useState(null)
  const [userProfile, setUserProfile] = useState(null)
  const [regeneratingCoaching, setRegeneratingCoaching] = useState(false)
  const [coachingError, setCoachingError] = useState('')
  const [coachingStatusMsg, setCoachingStatusMsg] = useState('')

  const hydrateReadyClip = useCallback(async (videoId, localFileOverride = null) => {
    if (!videoId) return
    setLoadingClip(true)
    setBannerError('')
    setCoachingError('')
    setCoachingStatusMsg('')
    setActiveVideoId(videoId)
    setActiveLocalFile(localFileOverride)
    setReportStats(null)
    try {
      // Fetch video + rallies + match summary immediately so playback and
      // coaching feedback aren't stalled behind heavy per-frame report stats.
      const statsPromise = api.getReportStats(videoId).catch(() => null)
      const [loaded, summary] = await Promise.all([
        loadClipResults(videoId),
        api.getMatchSummary(videoId).catch(() => null),
      ])
      setClipData(loaded)
      setRawSummary(summary)
      setLoadingClip(false)
      statsPromise.then((stats) => {
        setActiveVideoId((cur) => {
          if (cur === videoId) setReportStats(stats)
          return cur
        })
      })
    } catch (err) {
      setBannerError(err?.message || 'Không thể tải dữ liệu phân tích của video.')
      setLoadingClip(false)
    }
  }, [])

  const refreshClipsList = useCallback(async ({ autoSelectFirst = false } = {}) => {
    try {
      const list = await listPastClips()
      setClips(list)
      setClipsLoaded(true)
      // Fetch match summaries for video card grid (best-effort per clip)
      const readyIds = list.filter((c) => c.status === 'ready').map((c) => c.id)
      Promise.all(
        readyIds.map((id) =>
          api.getMatchSummary(id).then((s) => [id, s]).catch(() => null)
        )
      ).then((results) => {
        const map = {}
        for (const r of results) {
          if (r) map[r[0]] = r[1]
        }
        setSummaryMap(map)
      })
      if (autoSelectFirst && list.length > 0) {
        const firstReady = list.find((c) => c.status === 'ready')
        if (firstReady) {
          await hydrateReadyClip(firstReady.id)
        }
      }
    } catch {
      setClipsLoaded(true)
    }
  }, [hydrateReadyClip])

  useEffect(() => {
    refreshClipsList({ autoSelectFirst: true })
    if (canManageSettings) api.getLlmSettings().then(setLlmSettings).catch(() => null)
    api.getUserProfile().then(setUserProfile).catch(() => null)
  }, [canManageSettings, refreshClipsList])

  const handleUpdateProfile = useCallback(async (nextProfile) => {
    const saved = await api.updateUserProfile(nextProfile)
    setUserProfile(saved)
    return saved
  }, [])

  const handleRegenerateCoaching = useCallback(async (targetVideoId, { focus = null, model = null } = {}) => {
    const vid = targetVideoId || activeVideoId
    if (!vid) return
    setRegeneratingCoaching(true)
    setCoachingError('')
    setCoachingStatusMsg('')
    try {
      await api.generateCoachingReport(vid, { focus, model, strict: true })
      const refreshed = await loadClipResults(vid)
      setClipData(refreshed)
      setCoachingStatusMsg(
        `Đã cập nhật nhận xét AI bằng model ${model || llmSettings?.coaching_model || llmSettings?.model || 'mặc định'}.`,
      )
    } catch (err) {
      setCoachingError(err?.message || 'Không thể tạo lại nhận xét AI.')
    } finally {
      setRegeneratingCoaching(false)
    }
  }, [activeVideoId, llmSettings])

  const filteredClips = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    return clips.filter((c) => {
      if (q && !c.filename.toLowerCase().includes(q) && !c.id.toLowerCase().includes(q)) return false
      return true
    })
  }, [clips, searchQuery])

  const activeClip = useMemo(
    () => clips.find((c) => c.id === activeVideoId) || null,
    [clips, activeVideoId],
  )

  const keptSections = clipData?.analysisResult?.keptSections || clipData?.pass2Result?.keptSections || []
  const fps = clipData?.pass2Result?.fps || 30
  const segments = useMemo(() => buildRallySegments(keptSections, fps), [keptSections, fps])
  const timelineDuration = useMemo(() => {
    const fallbackEnd = segments.length ? segments[segments.length - 1].endSeconds : 0
    return clipData?.pass2Result?.durationSeconds || fallbackEnd
  }, [clipData?.pass2Result?.durationSeconds, segments])

  const matchSummary = useMemo(() => {
    const norm = normalizeMatchSummary(rawSummary, {
      totalRallies: segments.length,
      durationSeconds: timelineDuration,
    })
    return { ...norm, rawMatchType: rawSummary?.match_type || null }
  }, [rawSummary, segments.length, timelineDuration])

  const visibleClips = useMemo(() => {
    if (matchFilter === 'all') return filteredClips
    return filteredClips.filter((c) => c.matchType === matchFilter)
  }, [filteredClips, matchFilter])

  const handleSelectClip = async (clip, { openVideo = false } = {}) => {
    setBannerError('')
    try {
      if (clip.status === 'ready') {
        await hydrateReadyClip(clip.id)
        setActiveNav(openVideo ? 'video' : 'overview')
        return
      }
      if (clip.status === 'needs-identity') {
        // Studio upload whose P1–P4 anchor was never saved, so Pass 1 was
        // deliberately never queued — go back to that step instead of
        // polling a job that doesn't exist.
        setResumeSession({ videoId: clip.id, stage: 'identity', pass1Output: null, pass2Output: null })
        setActiveNav('pipeline')
        return
      }
      if (clip.status === 'needs-review') {
        const resumed = await resumeReviewState(clip.id)
        if (!resumed || !resumed.retainedRallies?.length) {
          setBannerError('Clip này chưa có dữ liệu pha bóng Pass 1 để phân tích.')
          return
        }
        const allIds = resumed.retainedRallies.map((r) => r.id).filter(Boolean)
        await submitRallySelections(clip.id, { keptRallyIds: allIds, drawnRanges: [] })
        setResumeSession({ videoId: clip.id, stage: 'pass2', pass1Output: resumed, pass2Output: null })
        setActiveNav('pipeline')
        return
      }
      if (clip.status === 'processing') {
        if (clip.resumeStage === 'identity') {
          setResumeSession({ videoId: clip.id, stage: 'identity', pass1Output: null, pass2Output: null })
          setActiveNav('pipeline')
          return
        }
        if (clip.resumeStage === 'pass1') {
          setResumeSession({ videoId: clip.id, stage: 'pass1', pass1Output: null, pass2Output: null })
          setActiveNav('pipeline')
          return
        }
        const pass2State = await getPass2ProcessingState(clip.id, null)
        const pass2Ready = pass2State.status === 'done' && pass2State.classificationComplete && pass2State.keptSections.length > 0
        if (clip.resumeStage === 'pass2' || !pass2Ready) {
          setResumeSession({ videoId: clip.id, stage: 'pass2', pass1Output: { previewUrl: api.streamUrl(clip.id) }, pass2Output: null })
          setActiveNav('pipeline')
          return
        }
        setResumeSession({
          videoId: clip.id,
          stage: 'analysis',
          pass1Output: { previewUrl: api.streamUrl(clip.id) },
          pass2Output: { ...pass2State, previewUrl: api.streamUrl(clip.id), previewKind: 'stream' },
        })
        setActiveNav('pipeline')
      }
    } catch (e) {
      setBannerError(e?.message || 'Không thể mở video đã chọn.')
    }
  }

  const handleNavigate = (navId) => {
    if (navId === 'pipeline') setResumeSession(null)
    if (navId === 'settings') {
      setActiveNav('settings')
      return
    }
    setActiveNav(navId)
  }

  const handleDeleteClip = async (clip) => {
    if (!window.confirm(`Xóa vĩnh viễn video "${clip.filename}"?`)) return
    setDeletingId(clip.id)
    setBannerError('')
    try {
      await api.deleteVideo(clip.id)
      const nextList = clips.filter((c) => c.id !== clip.id)
      setClips(nextList)
      if (activeVideoId === clip.id) {
        const nextReady = nextList.find((c) => c.status === 'ready')
        if (nextReady) await hydrateReadyClip(nextReady.id)
        else {
          setActiveVideoId(null)
          setClipData(null)
          setRawSummary(null)
          setReportStats(null)
        }
      }
    } catch (e) {
      setBannerError(e?.message || 'Không thể xóa video.')
    } finally {
      setDeletingId(null)
    }
  }

  const openVideoAt = (seekSeconds = null, tipId = null) => {
    setVideoSeekTarget(seekSeconds)
    setVideoTipTarget(tipId)
    setActiveNav('video')
  }

  const startFreshUpload = () => {
    setResumeSession(null)
    setActiveNav('pipeline')
  }

  const readyClips = clips.filter((c) => c.status === 'ready')
  const readyPct = clips.length ? Math.round((readyClips.length * 100) / clips.length) : 100

  return (
    <div className="studio-root">
      {/* LEFT PERSISTENT SIDEBAR */}
      <Sidebar
        activeNav={activeNav}
        onNavigate={handleNavigate}
        clips={clips}
        readyPct={readyPct}
        readyCount={readyClips.length}
        totalCount={clips.length}
        llmSettings={llmSettings}
        canManageSettings={canManageSettings}
        onOpenSettings={() => setActiveNav('settings')}
        onStartUpload={startFreshUpload}
        onSwitchToTesting={onSwitchToTesting}
      />

      {/* MAIN CONTENT COLUMN */}
      <div className="studio-body-wrap">
        <header className="studio-topbar">
          <div className="studio-topbar-left">
            <div className="studio-search-box">
              <span className="material-symbols-outlined">search</span>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Tìm video trận đấu theo tên hoặc mã..."
              />
            </div>

            <div className="studio-mode-pills" role="group" aria-label="Bộ lọc chế độ">
              {[
                { id: 'all', label: 'Tất cả' },
                { id: 'doubles', label: 'Đánh đôi (4 VĐV)' },
                { id: 'singles', label: 'Đánh đơn (2 VĐV)' },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  className={matchFilter === opt.id ? 'is-active' : ''}
                  onClick={() => setMatchFilter(opt.id)}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <div className="studio-topbar-right">
            <div className="studio-live-pill">
              <span className="studio-live-dot" />
              <span>LIVE LOCAL</span>
            </div>

            {readyClips.length > 0 && (
              <select
                className="studio-clip-select"
                aria-label="Chọn clip hiện tại"
                value={activeVideoId || ''}
                onChange={(e) => {
                  const chosen = readyClips.find((c) => c.id === e.target.value)
                  if (chosen) hydrateReadyClip(chosen.id)
                }}
              >
                {readyClips.map((c) => (
                  <option key={c.id} value={c.id}>{c.filename}</option>
                ))}
              </select>
            )}

            {activeNav !== 'overview' && activeNav !== 'pipeline' && !activeNav.startsWith('sport-') && (
              <button type="button" className="studio-btn-primary" onClick={startFreshUpload}>
                <span className="material-symbols-outlined" style={{ fontSize: 16 }}>add</span>
                Phân tích mới
              </button>
            )}

            <div className="studio-account-chip">
              {onOpenAdmin && <button type="button" className="studio-account-logout" onClick={onOpenAdmin}>Quản trị</button>}
              <div className="studio-account-avatar" aria-hidden="true">
                {(user?.name || 'P').trim().slice(0, 1).toUpperCase()}
              </div>
              <div className="studio-account-label">
                <span className="studio-account-name">{user?.name || 'Tài khoản'}</span>
                <span className="studio-account-role">{user?.role || 'LEARNER'}</span>
              </div>
              <button type="button" className="studio-account-logout" onClick={onLogout}>
                Đăng xuất
              </button>
            </div>
          </div>
        </header>

        <main className="studio-main">
          {bannerError && (
            <div className="studio-card" style={{ borderColor: 'rgba(255,180,171,0.4)', color: 'var(--st-error)', padding: '12px 16px' }}>
              {bannerError}
            </div>
          )}

          {activeNav === 'overview' && (
            <OverviewDashboard
              clips={visibleClips}
              activeClip={activeClip}
              matchSummary={matchSummary}
              clipData={clipData}
              segments={segments}
              timelineDuration={timelineDuration}
              loadingClip={loadingClip || !clipsLoaded}
              deletingId={deletingId}
              llmSettings={llmSettings}
              userProfile={userProfile}
              onUpdateProfile={handleUpdateProfile}
              onSelectClip={handleSelectClip}
              onOpenVideoWorkspace={(seekSec) => openVideoAt(seekSec ?? null, null)}
              onDeleteClip={handleDeleteClip}
              onOpenSettings={() => setActiveNav('settings')}
            />
          )}

          {activeNav === 'video' && (
            <VideoAnalysisWorkspace
              videoId={activeVideoId}
              clipMeta={activeClip}
              clips={clips}
              analysisResult={clipData?.analysisResult}
              pass2Result={clipData?.pass2Result}
              matchSummary={matchSummary}
              reportStats={reportStats}
              segments={segments}
              timelineDuration={timelineDuration}
              localFile={activeLocalFile}
              initialSeekSeconds={videoSeekTarget}
              initialTipId={videoTipTarget}
              onClearInitialTargets={() => {
                setVideoSeekTarget(null)
                setVideoTipTarget(null)
              }}
              onSwitchClip={(clip) => hydrateReadyClip(clip.id)}
              onStartUpload={startFreshUpload}
              llmSettings={llmSettings}
              regeneratingCoaching={regeneratingCoaching}
              coachingError={coachingError}
              coachingStatusMsg={coachingStatusMsg}
              onRegenerateCoaching={handleRegenerateCoaching}
              onOpenSettings={() => setActiveNav('settings')}
            />
          )}

          {activeNav === 'clips' && (
            <ClipsLibrary
              clips={visibleClips}
              activeVideoId={activeVideoId}
              deletingId={deletingId}
              onSelectClip={handleSelectClip}
              onDeleteClip={handleDeleteClip}
              onStartUpload={startFreshUpload}
            />
          )}

          {activeNav === 'sport-pb-videos' && (
            <VideoCardGrid
              clips={visibleClips}
              summaryMap={summaryMap}
              onSelectClip={handleSelectClip}
              onStartUpload={startFreshUpload}
            />
          )}

          {activeNav === 'sport-pb-info' && (
            <div className="studio-card" style={{ padding: 32, textAlign: 'center' }}>
              <span className="material-symbols-outlined" style={{ fontSize: 48, color: 'var(--st-primary)', marginBottom: 16 }}>sports_tennis</span>
              <h2 className="studio-section-title">Pickleball — Thông Tin Chung</h2>
              <p style={{ color: 'var(--st-text-dim)', fontSize: 14, maxWidth: 480, margin: '12px auto 0' }}>
                Tổng hợp thống kê chung về các video Pickleball đã phân tích.
                Hiện có <strong style={{ color: 'var(--st-primary)' }}>{clips.filter(c => c.status === 'ready').length}</strong> video đã sẵn sàng
                và <strong>{clips.length}</strong> video tổng cộng.
              </p>
            </div>
          )}

          {activeNav === 'sport-pb-gallery' && (
            <div className="studio-card" style={{ padding: 32, textAlign: 'center' }}>
              <span className="material-symbols-outlined" style={{ fontSize: 48, color: 'var(--st-secondary)', marginBottom: 16 }}>photo_library</span>
              <h2 className="studio-section-title">Kho Ảnh Pickleball</h2>
              <p style={{ color: 'var(--st-text-dim)', fontSize: 14 }}>
                Tính năng kho ảnh đang được phát triển. Sắp ra mắt!
              </p>
            </div>
          )}

          {(activeNav === 'profile' || activeNav === 'coaching') && (
            <OverviewDashboard
              clips={visibleClips}
              activeClip={activeClip}
              matchSummary={matchSummary}
              clipData={clipData}
              segments={segments}
              timelineDuration={timelineDuration}
              loadingClip={loadingClip || !clipsLoaded}
              deletingId={deletingId}
              llmSettings={llmSettings}
              userProfile={userProfile}
              onUpdateProfile={handleUpdateProfile}
              onSelectClip={handleSelectClip}
              onOpenVideoWorkspace={(seekSec) => openVideoAt(seekSec ?? null, null)}
              onDeleteClip={handleDeleteClip}
              onOpenSettings={() => setActiveNav('settings')}
            />
          )}

          {activeNav === 'pipeline' && (
            <PipelineWorkflow
              resumeSession={resumeSession}
              onPipelineComplete={async (newVideoId, localFile) => {
                setResumeSession(null)
                await refreshClipsList()
                await hydrateReadyClip(newVideoId, localFile || null)
                setActiveNav('video')
              }}
              onBackToOverview={() => setActiveNav('overview')}
            />
          )}

          {activeNav === 'settings' && canManageSettings && (
            <SettingsPage
              llmSettings={llmSettings}
              onSettingsUpdated={(saved) => {
                setLlmSettings(saved)
                setCoachingError('')
              }}
              onBack={() => setActiveNav(activeVideoId ? 'video' : 'overview')}
            />
          )}
        </main>
      </div>
    </div>
  )
}
