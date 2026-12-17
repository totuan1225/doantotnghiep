const TOKEN_KEY = 'pickleiq_access_token'

export const authToken = {
  get: () => window.localStorage.getItem(TOKEN_KEY),
  set: (token) => window.localStorage.setItem(TOKEN_KEY, token),
  clear: () => window.localStorage.removeItem(TOKEN_KEY),
}

const authFetch = (input, init = {}) => {
  const headers = new Headers(init.headers || {})
  const token = authToken.get()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  return window.fetch(input, { ...init, headers, credentials: 'same-origin' }).then((response) => {
    const target = String(input)
    if (response.status === 401 && token && !target.includes('/api/auth/')) {
      authToken.clear()
      window.dispatchEvent(new Event('pickleiq:unauthorized'))
    }
    return response
  })
}
const j = async (r) => {
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText)
  return r.json()
}

export const requestJson = (path, options) => authFetch(path, options).then(j)

export const api = {
  register: async (body) => { const r = await authFetch('/api/auth/register', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); const data = await j(r); authToken.set(data.access_token); return data.user },
  login: async (body) => { const r = await authFetch('/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); const data = await j(r); authToken.set(data.access_token); return data.user },
  me: () => authFetch('/api/auth/me').then(j),
  logout: async () => { try { await authFetch('/api/auth/logout', { method: 'POST' }) } finally { authToken.clear() } },
  uploadVideo: (file, matchType, onProgress, { signal, confirmPlayers = false, automaticPlayers = false } = {}) =>
    new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest()
      const form = new FormData()
      form.append('file', file)
      form.append('match_type', matchType)
      // Studio's pre-analysis P1–P4 confirmation flow: the backend stores a
      // 'pending' row and does NOT queue Pass 1 until the user confirms.
      if (confirmPlayers) form.append('confirm_players', 'true')
      if (automaticPlayers) form.append('automatic_players', 'true')
      xhr.open('POST', '/api/videos')
      const token = authToken.get()
      if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`)
      const abort = () => xhr.abort()
      signal?.addEventListener('abort', abort, { once: true })
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable && e.total > 0) onProgress?.(e.loaded / e.total)
      }
      xhr.onload = () =>
        xhr.status < 300 ? resolve(JSON.parse(xhr.responseText)) : reject(new Error(xhr.responseText))
      xhr.onerror = () => reject(new Error('upload failed'))
      xhr.onabort = () => reject(new DOMException('Upload aborted', 'AbortError'))
      xhr.onloadend = () => signal?.removeEventListener('abort', abort)
      xhr.send(form)
    }),
  listVideos: () => authFetch('/api/videos').then(j),
  deleteVideo: (id) => authFetch(`/api/videos/${id}`, { method: 'DELETE' }).then(j),
  getVideo: (id, options) => authFetch(`/api/videos/${id}`, options).then(j),
  startAutomatic: (id, options = {}) => authFetch(`/api/videos/${id}/start-automatic`, { ...options, method: 'POST' }).then(j),
  updateVideo: (id, body, options = {}) =>
    authFetch(`/api/videos/${id}`, {
      ...options, method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  reprocess: (id, which) => authFetch(`/api/videos/${id}/reprocess?which=${which}`, { method: 'POST' }).then(j),
  getPlayerIdentities: (id, options) =>
    authFetch(`/api/videos/${id}/player-identities`, options).then(j),
  suggestMatchType: (id, options) =>
    authFetch(`/api/videos/${id}/match-type-suggestion`, options).then(j),
  confirmPlayerIdentities: (id, body) =>
    authFetch(`/api/videos/${id}/player-identities`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  // <img src> can't attach a bearer header; the JWT cookie set by /api/auth/*
  // covers it (authz.token_from_request falls back to that cookie).
  playerIdentityFrameUrl: (id, frame) =>
    `/api/videos/${id}/player-identities/frame?frame=${encodeURIComponent(frame)}`,
  syncFromCloud: (id) => authFetch(`/api/videos/${id}/sync-from-cloud`, { method: 'POST' }).then(j),
  pollCloudWindows: (id) => authFetch(`/api/videos/${id}/poll-cloud-windows`, { method: 'POST' }).then(j),
  cancelJob: (jobId) => authFetch(`/api/jobs/${jobId}/cancel`, { method: 'POST' }).then(j),
  cancelVideoJobs: (id) => authFetch(`/api/videos/${id}/cancel`, { method: 'POST' }).then(j),
  streamUrl: (id) => `/api/videos/${id}/stream`,
  thumbnailUrl: (id) => `/api/videos/${id}/thumbnail`,
  exportMatchJsonUrl: (id) => `/api/videos/${id}/export-match?download=true`,

  getSelfStop: () => authFetch('/api/self-stop').then(j),
  setSelfStop: (enabled) =>
    authFetch('/api/self-stop', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ enabled }),
    }).then(j),

  getRallies: (id, options) => authFetch(`/api/videos/${id}/rallies`, options).then(j),
  getRefined: (id, regenerate = 0, options) =>
    authFetch(`/api/videos/${id}/refined${regenerate ? '?regenerate=1' : ''}`, options).then(j),
  listWindowGrades: (id) => authFetch(`/api/videos/${id}/window_grades`).then(j),
  addWindowGrade: (id, body) =>
    authFetch(`/api/videos/${id}/window_grades`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  deleteWindowGrade: (gradeId) => authFetch(`/api/window_grades/${gradeId}`, { method: 'DELETE' }).then(j),
  getGradeRecommendation: (id) => authFetch(`/api/videos/${id}/grade_recommendation`).then(j),
  writeRefineOverride: (body) =>
    authFetch('/api/refine/config/override', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  putHumanLabels: (id, labels) =>
    authFetch(`/api/videos/${id}/labels/human`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(labels),
    }).then(j),
  writeServeDataset: (id) =>
    authFetch(`/api/videos/${id}/serve_dataset`, { method: 'POST' }).then(j),

  getOverlays: (id, source, start, end) =>
    authFetch(`/api/videos/${id}/overlays?source=${source}&start=${start}&end=${end}`).then(j),

  getPlayerHeatmap: (id, range = null, signal) =>
    authFetch(`/api/videos/${id}/player-heatmap${range ? `?start_frame=${range.start}&end_frame=${range.end}` : ''}`, { signal }).then(j),

  referencePoints: () => authFetch('/api/calibration/reference_points').then(j),
  getCalibration: (videoId) =>
    authFetch(`/api/calibration${videoId ? `?video_id=${videoId}` : ''}`).then(j),
  saveCalibration: (body) =>
    authFetch('/api/calibration', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  suggestCorners: (id, frame) => authFetch(`/api/videos/${id}/suggest_corners?frame=${frame}`).then(j),
  projectCourt: (calId) => authFetch(`/api/calibration/${calId}/project`).then(j),

  listNotes: (id) => authFetch(`/api/videos/${id}/notes`).then(j),
  addNote: (id, body) =>
    authFetch(`/api/videos/${id}/notes`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  deleteNote: (noteId) => authFetch(`/api/notes/${noteId}`, { method: 'DELETE' }).then(j),

  listBallCorrections: (id) => authFetch(`/api/videos/${id}/ball_corrections`).then(j),
  addBallCorrection: (id, body) =>
    authFetch(`/api/videos/${id}/ball_corrections`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  updateBallCorrection: (cid, body) =>
    authFetch(`/api/ball_corrections/${cid}`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  deleteBallCorrection: (cid) => authFetch(`/api/ball_corrections/${cid}`, { method: 'DELETE' }).then(j),
  projectPoint: (id, x, y) => authFetch(`/api/videos/${id}/project_point?x=${x}&y=${y}`).then(j),

  generateReport: (id, aiSource) =>
    authFetch(`/api/videos/${id}/report`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ai_source: aiSource }),
    }).then(j),
  listReports: (id) => authFetch(`/api/videos/${id}/reports`).then(j),
  applySuggestions: (reportId, suggestions) =>
    authFetch(`/api/reports/${reportId}/apply_suggestions`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ suggestions }),
    }).then(j),
  getParams: () => authFetch('/api/params').then(j),
  getScoreboard: () => authFetch('/api/learning/scoreboard').then(j),
  getPendingChanges: () => authFetch('/api/pending_changes').then(j),
  approvePendingChange: (id) => authFetch(`/api/pending_changes/${id}/approve`, { method: 'POST' }).then(j),
  rejectPendingChange: (id) => authFetch(`/api/pending_changes/${id}/reject`, { method: 'POST' }).then(j),
  detectDebug: (id) => authFetch(`/api/videos/${id}/detect_debug`).then(j),
  getModels: (kind) => authFetch(`/api/models${kind ? `?kind=${kind}` : ''}`).then(j),
  promoteModel: (version) => authFetch(`/api/models/${version}/promote`, { method: 'POST' }).then(j),
  rejectModel: (version) => authFetch(`/api/models/${version}/reject`, { method: 'POST' }).then(j),
  getLearningCurve: (kind) => authFetch(`/api/models/learning_curve${kind ? `?kind=${kind}` : ''}`).then(j),

  getPass1Candidates: (id) => authFetch(`/api/rally-analysis/${id}/pass1-candidates`).then(j),
  listSelections: (id) => authFetch(`/api/rally-analysis/${id}/selections`).then(j),
  createSelections: (id, items) =>
    authFetch(`/api/rally-analysis/${id}/selections`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(items),
    }).then(j),
  processSelection: (id, selectionId) =>
    authFetch(`/api/rally-analysis/${id}/selections/${selectionId}/process`, { method: 'POST' }).then(j),
  processSelections: (id) =>
    authFetch(`/api/rally-analysis/${id}/process-selections`, { method: 'POST' }).then(j),
  processCoverageGaps: (id) =>
    authFetch(`/api/rally-analysis/${id}/process-coverage-gaps`, { method: 'POST' }).then(j),

  getCoachingReport: (id, options) => authFetch(`/api/rally-analysis/${id}/coaching-report`, options).then(j),
  getCoachingDebug: (id, focus) =>
    authFetch(`/api/rally-analysis/${id}/coaching-debug${focus ? `?focus=${focus}` : ''}`).then(j),
  getContactEvents: (id) => authFetch(`/api/rally-analysis/${id}/contact-events`).then(j),
  getReportStats: (id) => authFetch(`/api/rally-analysis/${id}/report-stats`).then(j),
  getMatchSummary: (id, options) => authFetch(`/api/rally-analysis/${id}/match-summary`, options).then(j),
  getPickleballScoreSettings: (id) => authFetch(`/api/rally-analysis/${id}/score-settings`).then(j),
  savePickleballScoreSettings: (id, settings) =>
    authFetch(`/api/rally-analysis/${id}/score-settings`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(settings),
    }).then(j),
  getGeminiScoreAnalysis: (id, scope = 'pilot') =>
    authFetch(`/api/rally-analysis/${id}/score-analysis?scope=${encodeURIComponent(scope)}`).then(j),
  startGeminiScoreAnalysis: (id, scope, force = false) =>
    authFetch(`/api/rally-analysis/${id}/score-analysis`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scope, force }),
    }).then(j),
  reviewGeminiScoreCandidate: (id, rallyId, winnerTeam) =>
    authFetch(`/api/rally-analysis/${id}/score-analysis/reviews/${encodeURIComponent(rallyId)}`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ winner_team: winnerTeam }),
    }).then(j),
  getTrajectories: (id) => authFetch(`/api/rally-analysis/${id}/trajectories`).then(j),
  generateCoachingReport: (id, options = {}) => {
    const { focus = null, model = null, strict = false, ...fetchOpts } = options || {}
    const qs = new URLSearchParams()
    if (focus) qs.set('focus', focus)
    if (model) qs.set('model', model)
    if (strict) qs.set('strict', 'true')
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return authFetch(`/api/rally-analysis/${id}/coaching-report${suffix}`, {
      ...fetchOpts, method: 'POST',
    }).then(j)
  },

  getLlmSettings: () => authFetch('/api/llm/settings').then(j),
  updateLlmSettings: (body) =>
    authFetch('/api/llm/settings', {
      method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  deleteLlmApiKey: () => authFetch('/api/llm/settings/key', { method: 'DELETE' }).then(j),
  testLlmSettings: (body = {}) =>
    authFetch('/api/llm/settings/test', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  discoverLlmModels: (body = {}) =>
    authFetch('/api/llm/models/discover', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),

  getUserProfile: () => authFetch('/api/profile').then(j),
  updateUserProfile: (body) =>
    authFetch('/api/profile', {
      method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  detectContacts: (id, options = {}) =>
    authFetch(`/api/rally-analysis/${id}/detect-contacts`, { ...options, method: 'POST' }).then(j),
  processSingleRally: (id) =>
    authFetch(`/api/rally-analysis/${id}/process-single-rally`, { method: 'POST' }).then(j),
  // Expert ground-truth labels on coaching moments (see db.coaching_marks).
  // Distinct from tip-feedback below: that rates tip COPY, these rate the PLAY
  // — and unlike tip feedback they can be recorded for moments no tip covered,
  // which is what makes detector recall measurable.
  listCoachingMarks: (id, focus) =>
    authFetch(`/api/rally-analysis/${id}/coaching-marks${focus ? `?focus=${focus}` : ''}`).then(j),
  addCoachingMark: (id, body) =>
    authFetch(`/api/rally-analysis/${id}/coaching-marks`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),
  deleteCoachingMark: (markId) =>
    authFetch(`/api/rally-analysis/coaching-marks/${markId}`, { method: 'DELETE' }).then(j),

  getTipFeedback: (id) => authFetch(`/api/rally-analysis/${id}/tip-feedback`).then(j),
  sendTipFeedback: (id, body) =>
    authFetch(`/api/rally-analysis/${id}/tip-feedback`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }).then(j),

  chat: (videoId, messages) =>
    authFetch('/api/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ video_id: videoId, messages }),
    }).then(j),
}
