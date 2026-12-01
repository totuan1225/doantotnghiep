import React, { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react'
import { api } from '../api.js'
import SelfStopToggle from '../pickleiq/components/SelfStopToggle.jsx'
import VideoPreview from '../pickleiq/components/VideoPreview.jsx'
import {
  buildRallySegments,
  estimateAnalysisTotalSeconds,
  formatTimestampLabel,
  generatePlayerAnalysis,
  getAnalysisPreparationState,
  getPass1ProcessingState,
  getPass2ProcessingState,
  remainingAnalysisSeconds,
  resumeIdentityState,
  retryAnalysisPreparation,
  retryPass1Processing,
  retryPass2Processing,
  startPickleIQAnalysis,
  submitRallySelections,
} from '../pickleiq/processingAdapter.js'
import useProcessingPolling from '../pickleiq/useProcessingPolling.js'
import PlayerIdentityConfirmation from './PlayerIdentityConfirmation.jsx'

const GAME_OPTIONS = [
  { value: 'auto', label: 'Tự động (Auto)' },
  { value: 'doubles', label: 'Đánh đôi (4 VĐV)' },
  { value: 'singles', label: 'Đánh đơn (2 VĐV)' },
]

const FOCUS_OPTIONS = [
  { value: 'positioning', label: 'Vị trí & Chiến thuật' },
  { value: 'form', label: 'Form & Động tác' },
]

// 'identity' (X.23) sits between upload and Pass 1: a Studio clip is only
// queued once the user has confirmed which physical person is P1–P4 on a
// real frame. The anchor is immutable after that, so it never re-runs on a
// resume of an already-confirmed clip.
const STAGES = [
  { id: 'upload', label: '1. Tải Video' },
  { id: 'identity', label: '2. Xác Nhận P1–P4' },
  { id: 'pass1', label: '3. Tìm Pha Bóng' },
  { id: 'pass2', label: '4. Tracking Chi Tiết' },
  { id: 'analysis', label: '5. Tổng Hợp AI' },
]

const ACCEPTED_VIDEO = 'video/mp4,video/quicktime,video/webm,video/x-msvideo,video/x-matroska'

function Pass1Step({ videoId, localFile, externalError = '', onRetryQueue = null, onComplete, onCancel }) {
  const playerRef = useRef(null)
  const completedRef = useRef(false)
  const [retrying, setRetrying] = useState(false)
  const loadState = useCallback((sig) => getPass1ProcessingState(videoId, sig), [videoId])
  const { processing, loadError, refresh } = useProcessingPolling(loadState, {
    status: 'queued', progress: null, message: '', previewUrl: null,
    previewKind: 'original-local', retainedRallies: [], fps: 30, error: null,
  })

  useEffect(() => {
    completedRef.current = false
  }, [videoId])

  useEffect(() => {
    if (!completedRef.current && processing.status === 'done' && processing.retainedRallies.length > 0) {
      completedRef.current = true
      onComplete(processing)
    }
  }, [processing, onComplete])

  const retry = async () => {
    if (retrying) return
    if (externalError && onRetryQueue) {
      setRetrying(true)
      try { await onRetryQueue() } finally { setRetrying(false) }
      return
    }
    if (loadError && !processing.error) { refresh(); return }
    try {
      setRetrying(true)
      completedRef.current = false
      await retryPass1Processing(videoId)
      refresh({ reset: true })
    } finally {
      setRetrying(false)
    }
  }

  const error = externalError || processing.error || loadError
  const zeroRallies = processing.status === 'done' && processing.retainedRallies.length === 0
  const pct = processing.progress !== null ? Math.round(processing.progress * 100) : null

  return (
    <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h2 className="studio-section-title">Bước 2: Phát Hiện Các Pha Bóng (Pass 1)</h2>
          <p className="studio-section-desc">{processing.message || 'Hệ thống đang quét video để tách các pha bóng diễn ra trên sân...'}</p>
        </div>
        <button type="button" className="studio-btn-secondary" onClick={onCancel}>Quay lại</button>
      </div>

      {error || zeroRallies ? (
        <div className="studio-subcard" style={{ borderColor: 'rgba(255,180,171,0.35)' }}>
          <p style={{ margin: '0 0 12px', color: 'var(--st-error)', fontWeight: 600 }}>
            {error || 'Pass 1 hoàn tất nhưng không tìm thấy pha bóng nào đủ điều kiện.'}
          </p>
          <button type="button" className="studio-btn-primary" onClick={retry} disabled={retrying}>
            {retrying ? 'Đang thử lại...' : (externalError ? 'Thử chuyển tiếp sang Pass 2' : 'Thử lại Pass 1')}
          </button>
        </div>
      ) : (
        <>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 6 }}>
              <span style={{ color: 'var(--st-primary)', fontWeight: 700 }}>Đang xử lý Pass 1</span>
              <span className="studio-mono">{pct !== null ? `${pct}%` : 'Đang quét...'}</span>
            </div>
            <div className={`studio-progress-track${pct === null ? ' is-indeterminate' : ''}`}>
              <span style={pct !== null ? { width: `${pct}%` } : undefined} />
            </div>
          </div>

          <VideoPreview
            previewUrl={processing.previewUrl || (!localFile ? api.streamUrl(videoId) : null)}
            localFile={localFile}
            previewKind={processing.previewKind}
            playerRef={playerRef}
            hideCaption={true}
          />
        </>
      )}
    </div>
  )
}

function Pass2Step({ videoId, localFile, pass1Result, onComplete, onCancel }) {
  const playerRef = useRef(null)
  const [retrying, setRetrying] = useState(false)
  const loadState = useCallback((sig) => getPass2ProcessingState(videoId, pass1Result, sig), [videoId, pass1Result])
  const { processing, loadError, refresh } = useProcessingPolling(loadState, {
    status: 'queued', progress: null, message: '', previewUrl: null,
    previewKind: 'original-local', sections: [], keptSections: [], classificationComplete: false, fps: 30, error: null,
  })

  useEffect(() => {
    if (processing.status === 'done' && processing.classificationComplete && processing.keptSections.length > 0) {
      onComplete(processing)
    }
  }, [processing, onComplete])

  const useFallbackRallies = () => {
    const rawRallies = processing.sections?.length ? processing.sections : (pass1Result?.retainedRallies || [])
    const fps = processing.fps || 30
    const fallbackSections = rawRallies.map((s) => {
      const startFrame = s.startFrame ?? s.start_frame
      const endFrame = s.endFrame ?? s.end_frame
      return {
        ...s,
        id: s.id || `${startFrame}:${endFrame}`,
        startFrame,
        endFrame,
        decision: 'kept',
        refinedSegments: s.refinedSegments?.length ? s.refinedSegments : [{
          start_frame: startFrame, end_frame: endFrame,
          start_s: Number(startFrame) / fps, end_s: Number(endFrame) / fps,
        }],
      }
    })
    onComplete({ ...processing, keptSections: fallbackSections, sections: fallbackSections })
  }

  const zeroKept = processing.status === 'done' && processing.classificationComplete && processing.keptSections.length === 0
  const error = processing.error || loadError
  const pct = processing.progress !== null ? Math.round(processing.progress * 100) : null
  const fps = processing.fps || pass1Result?.fps || 30
  const displaySections = processing.sections?.length
    ? processing.sections
    : (pass1Result?.retainedRallies || []).map((r) => ({
      id: r.id,
      startFrame: r.start_frame,
      endFrame: r.end_frame,
      decision: 'unknown',
    }))

  return (
    <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h2 className="studio-section-title">Bước 3: Tracking Người Chơi &amp; Bóng TrackNetV2 (Pass 2)</h2>
          <p className="studio-section-desc">
            {processing.message || `Tự động phân tích toàn bộ ${displaySections.length} pha bóng vừa phát hiện (YOLO Pose & TrackNetV2)...`}
          </p>
        </div>
        <button type="button" className="studio-btn-secondary" onClick={onCancel}>Quay lại</button>
      </div>

      {displaySections.length > 0 && (
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }} aria-label="Danh sách các pha đang phân tích">
          {displaySections.map((sec, idx) => {
            const startS = Number(sec.startFrame ?? sec.start_frame ?? 0) / fps
            const endS = Number(sec.endFrame ?? sec.end_frame ?? 0) / fps
            const cls = sec.decision === 'kept' ? 'is-primary' : sec.decision === 'rejected' ? 'is-muted' : 'is-cyan'
            const stateTxt = sec.decision === 'kept' ? 'Hợp lệ' : sec.decision === 'rejected' ? 'Loại' : 'Đang xử lý'
            return (
              <span key={sec.id || idx} className={`studio-chip ${cls} studio-mono`}>
                Pha {idx + 1}: {formatTimestampLabel(startS)}–{formatTimestampLabel(endS)} · {stateTxt}
              </span>
            )
          })}
        </div>
      )}

      {error ? (
        <div className="studio-subcard">
          <p style={{ color: 'var(--st-error)', margin: '0 0 12px' }}>{error}</p>
          <button
            type="button"
            className="studio-btn-primary"
            disabled={retrying}
            onClick={async () => {
              setRetrying(true)
              try { await retryPass2Processing(videoId); refresh({ reset: true }) } finally { setRetrying(false) }
            }}
          >
            Thử lại Pass 2
          </button>
        </div>
      ) : zeroKept ? (
        <div className="studio-subcard" style={{ borderColor: 'rgba(76, 215, 246, 0.35)' }}>
          <p style={{ margin: '0 0 12px', fontSize: 13.5, color: 'var(--st-text-dim)' }}>
            Serve-gate chưa tự xác nhận pha giao bóng, nhưng dữ liệu tracking đã xử lý xong. Bạn có thể tiếp tục với các pha đã chọn.
          </p>
          <button type="button" className="studio-btn-primary" onClick={useFallbackRallies}>
            Tiếp tục phân tích với các pha bóng đã chọn
          </button>
        </div>
      ) : (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 6 }}>
            <span style={{ color: 'var(--st-secondary)', fontWeight: 700 }}>Pass 2 đang chạy</span>
            <span className="studio-mono">{pct !== null ? `${pct}%` : 'Đang xử lý...'}</span>
          </div>
          <div className={`studio-progress-track${pct === null ? ' is-indeterminate' : ''}`}>
            <span style={pct !== null ? { width: `${pct}%` } : undefined} />
          </div>
        </div>
      )}

      <VideoPreview
        previewUrl={processing.previewUrl || (!localFile ? api.streamUrl(videoId) : null)}
        localFile={localFile}
        previewKind={processing.previewKind}
        playerRef={playerRef}
        hideCaption={true}
      />
    </div>
  )
}

function AnalysisStep({ videoId, localFile, pass2Result, onComplete, onCancel }) {
  const startedRef = useRef(false)
  const ctrlRef = useRef(null)
  const [gen, setGen] = useState({ status: 'idle', error: null })
  const loadState = useCallback((sig) => getAnalysisPreparationState(videoId, sig), [videoId])
  const { processing: prep, loadError, refresh } = useProcessingPolling(loadState, {
    status: 'queued', progress: null, message: '', error: null,
  })
  const [elapsed, setElapsed] = useState(0)
  const startedAt = useMemo(() => Date.now(), [])
  useEffect(() => {
    const t = window.setInterval(() => setElapsed((Date.now() - startedAt) / 1000), 1000)
    return () => window.clearInterval(t)
  }, [startedAt])

  const preservedUrl = pass2Result?.finalVideoUrl || pass2Result?.previewUrl || (!localFile ? api.streamUrl(videoId) : null)
  const keptSections = pass2Result?.keptSections || []
  const skipSegments = useMemo(() => buildRallySegments(keptSections, pass2Result?.fps), [keptSections, pass2Result?.fps])
  const estRemain = remainingAnalysisSeconds(estimateAnalysisTotalSeconds(keptSections.length), elapsed)

  const runGen = useCallback(async (retryContacts = false) => {
    if (startedRef.current) return
    startedRef.current = true
    const ctrl = new AbortController()
    ctrlRef.current = ctrl
    setGen({ status: 'processing', error: null })
    try {
      if (retryContacts) await retryAnalysisPreparation(videoId, ctrl.signal)
      const res = await generatePlayerAnalysis(videoId, preservedUrl, ctrl.signal)
      setGen(res)
    } catch (e) {
      if (e?.name !== 'AbortError') setGen({ status: 'failed', error: e?.message || 'Không thể tạo báo cáo AI.' })
    } finally {
      startedRef.current = false
    }
  }, [videoId, preservedUrl])

  useEffect(() => () => ctrlRef.current?.abort(), [])
  useEffect(() => {
    if (prep.status === 'ready' && gen.status === 'idle') runGen(false)
  }, [prep.status, gen.status, runGen])
  useEffect(() => {
    if (gen.status === 'completed') onComplete(gen)
  }, [gen, onComplete])

  const err = gen.error || (gen.status !== 'processing' ? (prep.error || loadError) : null)

  return (
    <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h2 className="studio-section-title">Bước 4: Tính Điểm Chạm Bóng &amp; Báo Cáo Kỹ Thuật AI</h2>
          <p className="studio-section-desc">
            {gen.status === 'processing'
              ? 'Đang tổng hợp nhận xét AI và chấm lỗi kỹ thuật...'
              : prep.message || 'Đang nhận diện điểm tiếp xúc vợt và góc khớp...'}
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          {estRemain !== null && !err && (
            <span className="studio-chip is-cyan studio-mono">Còn ~{Math.round(estRemain)}s</span>
          )}
          <button type="button" className="studio-btn-secondary" onClick={onCancel}>Quay lại</button>
        </div>
      </div>

      {err ? (
        <div className="studio-subcard">
          <p style={{ color: 'var(--st-error)', margin: '0 0 12px' }}>{err}</p>
          <button
            type="button"
            className="studio-btn-primary"
            onClick={() => {
              if (loadError && !prep.error) { refresh(); return }
              runGen(prep.status === 'failed')
            }}
          >
            Thử lại bước phân tích
          </button>
        </div>
      ) : (
        <div className="studio-progress-track is-indeterminate"><span /></div>
      )}

      <VideoPreview
        previewUrl={preservedUrl}
        localFile={localFile}
        previewKind={pass2Result?.previewKind || 'original-local'}
        skipSegments={skipSegments}
        hideCaption={true}
      />
    </div>
  )
}

export default function PipelineWorkflow({
  resumeSession = null,
  onPipelineComplete,
  onBackToOverview,
}) {
  const fileInputId = useId()
  const initialStage = resumeSession?.stage === 'review' ? 'pass2' : (resumeSession?.stage || 'upload')
  // ResumeSession can land directly on the identity step; the effect below
  // only fires for resumeSession, so a plain upload start stays on 'upload'.
  const [stage, setStage] = useState(initialStage)
  const [file, setFile] = useState(null)
  const [videoRecord, setVideoRecord] = useState(resumeSession?.videoId ? { id: resumeSession.videoId } : null)
  const [gameType, setGameType] = useState('auto')
  const [focus, setFocus] = useState('positioning')
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')
  const [autoQueueError, setAutoQueueError] = useState('')
  const [pass1Out, setPass1Out] = useState(resumeSession?.pass1Output || null)
  const [pass2Out, setPass2Out] = useState(resumeSession?.pass2Output || null)
  // frame_count/match_type for the identity step's frame slider and default
  // match type; the confirmation component reads the anchor itself.
  const [videoMeta, setVideoMeta] = useState(null)

  const proceedToPass2 = useCallback(async (vid, p1Out) => {
    setAutoQueueError('')
    const allIds = (p1Out?.retainedRallies || []).map((r) => r.id).filter(Boolean)
    if (!allIds.length) {
      setAutoQueueError('Pass 1 chưa phát hiện được pha bóng nào trong clip này.')
      return
    }
    try {
      await submitRallySelections(vid, { keptRallyIds: allIds, drawnRanges: [] })
      setPass1Out(p1Out)
      setStage('pass2')
    } catch (e) {
      setPass1Out(p1Out)
      setAutoQueueError(e?.message || 'Không thể tự động chuyển toàn bộ pha sang Pass 2.')
    }
  }, [])

  useEffect(() => {
    if (resumeSession?.videoId) {
      const nextStage = resumeSession.stage === 'review' ? 'pass2' : resumeSession.stage
      setStage(nextStage)
      setVideoRecord({ id: resumeSession.videoId })
      setPass1Out(resumeSession.pass1Output || null)
      setPass2Out(resumeSession.pass2Output || null)
      setAutoQueueError('')
      setFile(null)
      if (resumeSession.stage === 'review' && resumeSession.pass1Output) {
        proceedToPass2(resumeSession.videoId, resumeSession.pass1Output)
      }
    }
  }, [resumeSession, proceedToPass2])

  // A resume whose Pass 1 was never queued lands on the identity step — the
  // upload path is the only other place that reaches it, so check here rather
  // than trusting the caller's stage alone.
  useEffect(() => {
    if (!resumeSession?.videoId || resumeSession.stage !== 'identity') return
    let cancelled = false
    resumeIdentityState(resumeSession.videoId)
      .then(({ video }) => { if (!cancelled) setVideoMeta(video) })
      .catch((e) => { if (!cancelled) setAutoQueueError(e?.message || 'Không đọc được trạng thái xác nhận danh tính.') })
    return () => { cancelled = true }
  }, [resumeSession])

  const startUpload = async () => {
    if (!file || uploading) return
    if (gameType === 'auto') {
      setUploadError('Chọn Đánh đơn hoặc Đánh đôi trước khi tải lên — bước xác nhận P1–P4 cần biết số người trên sân.')
      return
    }
    setUploading(true)
    setUploadError('')
    try {
      // Studio uploads ALWAYS go through the confirmation step: the backend
      // stores a 'pending' row and does not queue Pass 1 until the user has
      // anchored P1–P4 on a real frame (task X.23).
      const uploaded = await startPickleIQAnalysis({
        file, gameType, analysisType: focus, confirmPlayers: true,
      })
      setVideoRecord(uploaded)
      setVideoMeta(uploaded)
      setStage('identity')
    } catch (e) {
      setUploadError(e?.message || 'Không thể tải video lên máy chủ.')
    } finally {
      setUploading(false)
    }
  }

  const identityConfirmed = async () => {
    // The confirmation component has already saved the anchor and queued
    // Pass 1. Pass1Step polls a job row that the queue call created just
    // before this fired; if that write hasn't landed yet the first poll sees
    // no job and would render as "queued" — harmless, it re-polls in 3 s.
    setStage('pass1')
  }

  const activeIdx = STAGES.findIndex((s) => s.id === stage)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h1 className="studio-headline" style={{ margin: 0, fontSize: 22, fontWeight: 800 }}>
            Tải Video &amp; Phân Tích Pickleball AI
          </h1>
          <p style={{ margin: '4px 0 0', fontSize: 13, color: 'var(--st-text-dim)' }}>
            Quy trình 5 bước: Tải video → Xác nhận P1–P4 → Tìm pha bóng → Tracking TrackNetV2 &amp; YOLO Pose → Tổng Hợp AI
          </p>
        </div>
        <button type="button" className="studio-btn-secondary" onClick={onBackToOverview}>
          ← Về Tổng quan
        </button>
      </div>

      <div className="studio-stepper" role="list" aria-label="Tiến trình xử lý">
        {STAGES.map((st, idx) => (
          <div
            key={st.id}
            className={`studio-step-pill${idx === activeIdx ? ' is-active' : idx < activeIdx ? ' is-done' : ''}`}
          >
            <span className="material-symbols-outlined" style={{ fontSize: 17 }}>
              {idx < activeIdx ? 'check_circle' : idx === activeIdx ? 'pending' : 'radio_button_unchecked'}
            </span>
            <span>{st.label}</span>
          </div>
        ))}
      </div>

      {stage === 'upload' && (
        <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <SelfStopToggle />
          </div>

          <label htmlFor={fileInputId} className="studio-upload-zone">
            <input
              id={fileInputId}
              type="file"
              accept={ACCEPTED_VIDEO}
              className="studio-upload-hidden"
              disabled={uploading}
              onChange={(e) => {
                const chosen = e.target.files?.[0] || null
                setFile(chosen)
                setUploadError('')
                e.target.value = ''
              }}
            />
            <div style={{
              width: 56, height: 56, borderRadius: 16,
              background: 'rgba(204, 255, 128, 0.14)', color: 'var(--st-primary)',
              display: 'grid', placeItems: 'center',
            }}>
              <span className="material-symbols-outlined" style={{ fontSize: 30 }}>cloud_upload</span>
            </div>
            <div style={{ fontSize: 16, fontWeight: 800 }}>
              {file ? file.name : 'Chọn hoặc kéo thả video Pickleball vào đây'}
            </div>
            <div style={{ fontSize: 12.5, color: 'var(--st-text-dim)' }}>
              Hỗ trợ MP4, MOV, WebM, AVI, MKV · Khuyến nghị góc máy thấy rõ toàn sân
            </div>
          </label>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 14 }}>
            <div className="studio-subcard">
              <div className="studio-kpi-label" style={{ marginBottom: 8 }}>Thể thức thi đấu</div>
              <div className="studio-mode-pills">
                {GAME_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    className={gameType === opt.value ? 'is-active' : ''}
                    onClick={() => setGameType(opt.value)}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="studio-subcard">
              <div className="studio-kpi-label" style={{ marginBottom: 8 }}>Trọng tâm phân tích</div>
              <div className="studio-mode-pills">
                {FOCUS_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    className={focus === opt.value ? 'is-active' : ''}
                    onClick={() => setFocus(opt.value)}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {uploadError && <p style={{ margin: 0, color: 'var(--st-error)', fontSize: 13 }}>{uploadError}</p>}

          <div style={{ display: 'flex', justifyContent: 'flex-end', alignItems: 'center', gap: 10 }}>
            {gameType === 'auto' && (
              <span style={{ marginRight: 'auto', fontSize: 12.5, color: 'var(--st-text-dim)' }}>
                Bước xác nhận P1–P4 cần chọn rõ Đơn hoặc Đôi; “Tự động” chưa hỗ trợ bước này.
              </span>
            )}
            <button type="button" className="studio-btn-secondary" onClick={onBackToOverview}>Hủy</button>
            <button
              type="button"
              className="studio-btn-primary"
              disabled={!file || uploading || gameType === 'auto'}
              onClick={startUpload}
            >
              <span className="material-symbols-outlined" style={{ fontSize: 18 }}>rocket_launch</span>
              {uploading ? 'Đang tải video lên...' : 'Bắt Đầu Phân Tích'}
            </button>
          </div>
        </div>
      )}

      {stage === 'identity' && videoRecord?.id && (
        <PlayerIdentityConfirmation
          videoId={videoRecord.id}
          frameCount={videoMeta?.frame_count}
          initialMatchType={videoMeta?.match_type || gameType}
          onConfirmed={identityConfirmed}
          onCancel={onBackToOverview}
        />
      )}

      {stage === 'pass1' && videoRecord?.id && (
        <Pass1Step
          videoId={videoRecord.id}
          localFile={file}
          externalError={autoQueueError}
          onRetryQueue={pass1Out ? () => proceedToPass2(videoRecord.id, pass1Out) : null}
          onComplete={(out) => proceedToPass2(videoRecord.id, out)}
          onCancel={onBackToOverview}
        />
      )}

      {stage === 'pass2' && videoRecord?.id && (
        <Pass2Step
          videoId={videoRecord.id}
          localFile={file}
          pass1Result={pass1Out}
          onComplete={(out) => { setPass2Out(out); setStage('analysis') }}
          onCancel={onBackToOverview}
        />
      )}

      {stage === 'analysis' && videoRecord?.id && (
        <AnalysisStep
          videoId={videoRecord.id}
          localFile={file}
          pass2Result={pass2Out}
          onComplete={() => onPipelineComplete(videoRecord.id, file)}
          onCancel={onBackToOverview}
        />
      )}
    </div>
  )
}
