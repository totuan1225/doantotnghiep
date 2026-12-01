import assert from 'node:assert/strict'
import { ballFrameBounds, ballTrailOptions, displayPlayers, drawBall, drawPlayers, ensureChunks, entryAt, layoutCanvas, newCache, sanitizeBallTrail } from './src/overlayDraw.js'
import { api } from './src/api.js'

// Minimal recording stand-in for a CanvasRenderingContext2D.
const fakeCtx = (width = 1920, height = 1080) => {
  const calls = []
  const ctx = { globalAlpha: 1, canvas: { width, height } }
  for (const m of ['beginPath', 'moveTo', 'lineTo', 'stroke', 'fill', 'arc',
                   'strokeRect', 'fillRect', 'roundRect', 'fillText', 'clearRect',
                   'save', 'restore', 'setLineDash']) {
    ctx[m] = (...args) => calls.push([m, ...args])
  }
  ctx.strokeRect = (...args) => calls.push(['strokeRect', ctx.strokeStyle, ...args])
  ctx.measureText = (t) => ({ width: String(t || '').length * 16 })
  ctx.calls = calls
  return ctx
}
const count = (ctx, m) => ctx.calls.filter((c) => c[0] === m).length

const cache = { fetched: new Set(), byFrame: new Map() }
const kp = Array.from({ length: 17 }, () => [50, 50])
cache.byFrame.set(100, { f: 100, players: [{ box: [1, 2, 11, 22], team: 'near', num: 1, kp }] })
cache.byFrame.set(140, { f: 140, ball: [30, 40, 8] })
cache.byFrame.set(142, { f: 142, ball: [35, 45, 8], evt: { kind: 'bounce', in: true } })

// entryAt looks back up to 8 frames (pass1 is subsampled), no further.
assert.equal(entryAt(cache, 100)?.f, 100)
assert.equal(entryAt(cache, 108)?.f, 100)
assert.equal(entryAt(cache, 109), null)

// Players fall back up to 90 frames and render faded when stale.
let g = fakeCtx()
drawPlayers(g, cache, 100, entryAt(cache, 100))
assert.equal(count(g, 'strokeRect'), 1)
assert.deepEqual(g.calls.find((c) => c[0] === 'fillText').slice(1, 2), ['P1'])
assert.equal(g.globalAlpha, 1)

g = fakeCtx()
drawPlayers(g, cache, 189, entryAt(cache, 189))   // stale fallback, still drawn
assert.equal(count(g, 'strokeRect'), 1)
g = fakeCtx()
drawPlayers(g, cache, 191, entryAt(cache, 191))   // beyond the 90-frame window
assert.equal(count(g, 'strokeRect'), 0)

// Pose skeleton: one line per edge, one joint dot per detected keypoint + 1 pill fill.
g = fakeCtx()
drawPlayers(g, cache, 100, entryAt(cache, 100))
assert.equal(count(g, 'lineTo'), 14)
assert.equal(count(g, 'roundRect'), 1)
assert.equal(count(g, 'arc'), 17)
assert.equal(count(g, 'fill'), 18) // 17 keypoint dots + 1 rounded player number pill
g = fakeCtx()
drawPlayers(g, cache, 100, { f: 100, players: [{ box: [1, 2, 11, 22], team: 'far' }] })
assert.equal(count(g, 'lineTo'), 0)   // no keypoints -> box + badge only, no crash
const edgeBadge = g.calls.find((c) => c[0] === 'roundRect')
assert.ok(edgeBadge && edgeBadge[2] >= 4, 'top-edge badge must clamp inside canvas instead of clipping off-screen')
assert.ok(edgeBadge[1] >= 4, 'left-edge badge must clamp inside canvas')

// Ball: trail covers the last 24 frames; the event marker adds its label.
g = fakeCtx()
drawBall(g, cache, 145, entryAt(cache, 145))
assert.equal(count(g, 'arc'), 3)                  // two trail dots + one event ring
assert.deepEqual(g.calls.find((c) => c[0] === 'fillText').slice(1, 2), ['bounce'])
g = fakeCtx()
drawBall(g, cache, 200, entryAt(cache, 200))      // trail window passed
assert.equal(count(g, 'arc'), 0)

// events:false (user-side overlay) keeps the trail, drops the ring and label.
g = fakeCtx()
drawBall(g, cache, 145, entryAt(cache, 145), { events: false })
assert.equal(count(g, 'arc'), 2)
assert.equal(count(g, 'fillText'), 0)

const predictionCache = { byFrame: new Map([
  [10, { f: 10, players: [{ id: 4, num: 4, box: [10, 10, 30, 60], kp }] }],
  [11, { f: 11, players: [{ id: 4, num: 4, box: [12, 10, 32, 60], kp }] }],
]) }
const empty = { f: 13, players: [] }
const beforePrediction = JSON.stringify([...predictionCache.byFrame])
let shown = displayPlayers(predictionCache, 13, empty, { maxPredictionFrames: 6 })
assert.deepEqual(shown[0].box, [16, 10, 36, 60])
assert.equal(shown[0].display_source, 'predicted')
assert.equal(shown[0].kp, null)
assert.equal(displayPlayers(predictionCache, 18, { f: 18, players: [] }, { maxPredictionFrames: 6 }).length, 0)
assert.equal(displayPlayers(predictionCache, 13, empty, { maxPredictionFrames: 6, minFrame: 12 }).length, 0)
assert.equal(displayPlayers(predictionCache, 13, { f: 13, players: [],
  unidentified_players: [{ box: [15, 10, 35, 60], reason: 'identity_uncertain' }] }, { maxPredictionFrames: 6 }).length, 1)
assert.equal(JSON.stringify([...predictionCache.byFrame]), beforePrediction)
g = fakeCtx()
drawPlayers(g, predictionCache, 13, empty, { maxPredictionFrames: 6, showUnknownLabels: false })
assert.ok(g.calls.some((c) => c[0] === 'setLineDash' && c[1].length === 2))
assert.equal(count(g, 'arc'), 0)

// minFrame and staleLookback keep pre-rally / dead-time skeletons & trails hidden.
assert.equal(entryAt(cache, 105, { minFrame: 101 }), null)
assert.equal(entryAt(cache, 105, { minFrame: 100 })?.f, 100)
assert.equal(entryAt(cache, 106, { maxLookback: 4 }), null)
g = fakeCtx()
drawBall(g, cache, 145, entryAt(cache, 145), { events: false, minFrame: 142 })
assert.equal(count(g, 'arc'), 1) // frame 140 dropped, frame 142 kept
g = fakeCtx()
drawPlayers(g, cache, 109, entryAt(cache, 109), { staleLookback: 4, minFrame: 100 })
assert.equal(count(g, 'strokeRect'), 0) // frame 100 is 9 frames back > staleLookback 4
g = fakeCtx()
drawPlayers(g, cache, 102, entryAt(cache, 102, { minFrame: 101 }), { staleLookback: 4, minFrame: 101 })
assert.equal(count(g, 'strokeRect'), 0) // frame 100 < minFrame 101 -> never drawn

// maxFrame and maxStaleFrames hide the ball trajectory as soon as a rally fails/ends.
g = fakeCtx()
drawBall(g, cache, 145, entryAt(cache, 145), { events: false, minFrame: 140, maxFrame: 144 })
assert.equal(count(g, 'arc'), 0) // frame 145 > maxFrame 144 -> ball hidden
g = fakeCtx()
drawBall(g, cache, 144, entryAt(cache, 144), { events: false, minFrame: 140, maxFrame: 144, maxStaleFrames: 4 })
assert.equal(count(g, 'arc'), 2) // frame 144 <= maxFrame and latest 142 is 2 frames back <= 4
g = fakeCtx()
drawBall(g, cache, 148, entryAt(cache, 148), { events: false, minFrame: 140, maxFrame: 160, maxStaleFrames: 4 })
assert.equal(count(g, 'arc'), 0) // latest 142 is 6 frames back > maxStaleFrames 4

// sanitizeTrail drops isolated TrackNet shoe/shoulder jumps and bridges 1-frame glitches.
const glitchCache = { fetched: new Set(), byFrame: new Map() }
glitchCache.byFrame.set(4951, { f: 4951, ball: [1181, 405, 8] })
glitchCache.byFrame.set(4954, { f: 4954, ball: [896, 236, 8] })  // jump > 280px
glitchCache.byFrame.set(4958, { f: 4958, ball: [1106, 521, 8] }) // jump > 350px
glitchCache.byFrame.set(4960, { f: 4960, ball: [1181, 401, 8] }) // jump > 140px
glitchCache.byFrame.set(4963, { f: 4963, ball: [967, 304, 8] })
glitchCache.byFrame.set(4964, { f: 4964, ball: [968, 304, 8] })
glitchCache.byFrame.set(4965, { f: 4965, ball: [986, 300, 8] })
glitchCache.byFrame.set(4966, { f: 4966, ball: [1005, 296, 8] })
g = fakeCtx()
drawBall(g, glitchCache, 4960, entryAt(glitchCache, 4960), { events: false, maxStaleFrames: 4, sanitizeTrail: true })
assert.equal(count(g, 'arc'), 0) // pure glitches with no coherent chain -> draw nothing
g = fakeCtx()
drawBall(g, glitchCache, 4966, entryAt(glitchCache, 4966), { events: false, maxStaleFrames: 4, sanitizeTrail: true })
assert.equal(count(g, 'arc'), 4) // only 4963..4966 smooth chain drawn, glitches dropped

const midOutlierCache = { fetched: new Set(), byFrame: new Map() }
midOutlierCache.byFrame.set(100, { f: 100, ball: [500, 300, 8] })
midOutlierCache.byFrame.set(101, { f: 101, ball: [512, 304, 8] })
midOutlierCache.byFrame.set(102, { f: 102, ball: [900, 600, 8] }) // single-frame glitch
midOutlierCache.byFrame.set(103, { f: 103, ball: [536, 312, 8] })
g = fakeCtx()
drawBall(g, midOutlierCache, 103, entryAt(midOutlierCache, 103), { events: false, maxStaleFrames: 4, sanitizeTrail: true })
assert.equal(count(g, 'arc'), 3) // 100, 101, 103 coherent chain drawn; glitch at 102 bypassed

// layoutCanvas matches the video's letterboxed content box, not the element.
// Display-only gap estimates keep short occlusions without inventing future
// observations or changing the cached geometry. Durations scale with fps.
for (const fps of [25, 30, 60]) {
  const opts = ballTrailOptions(fps)
  const gap = Math.floor(.2 * fps)
  const points = [0, 1, gap + 1].map((f) => ({ f, ball: [100 + f * 2, 100, 4] }))
  const optsForFilter = { ...opts, maxStepPx: 65 * 30 / fps }
  assert.equal(sanitizeBallTrail(points, gap + 1, optsForFilter).length, 3)
  const longGap = [points[0], points[1], { f: gap + 2, ball: [120, 100, 4] }]
  assert.ok(sanitizeBallTrail(longGap, gap + 2, optsForFilter).length < 3)
  const c = { byFrame: new Map(points.map((p) => [p.f, p])) }
  c.byFrame.set(gap + 2, { f: gap + 2, ball: [130, 100, 4] })
  const before = JSON.stringify([...c.byFrame])
  const ctx = fakeCtx()
  drawBall(ctx, c, gap + 1, null, { ...opts, ribbon: true, sanitizeTrail: true })
  assert.equal(count(ctx, 'arc'), 1, 'only newest point gets a marker')
  assert.ok(ctx.calls.some((x) => x[0] === 'setLineDash' && x[1].length === 2))
  assert.ok(ctx.calls.filter((x) => x[0] === 'lineTo').every((x) => x[1] <= 100 + (gap + 1) * 2))
  assert.equal(JSON.stringify([...c.byFrame]), before)
  const expired = fakeCtx()
  drawBall(expired, c, gap + 3 + opts.maxStaleFrames, null, { ...opts, ribbon: true, sanitizeTrail: true })
  assert.equal(count(expired, 'arc'), 0)
}
// A real reversal at a hit/bounce is retained, while a shoe/shoulder jump is
// rejected even with the user's wider short-gap limit.
const turn = [
  { f: 10, ball: [300, 200] }, { f: 11, ball: [320, 200], evt: { kind: 'hit' } },
  { f: 12, ball: [305, 195] }, { f: 13, ball: [900, 600] }, { f: 14, ball: [280, 190] },
]
assert.deepEqual(sanitizeBallTrail(turn, 14, ballTrailOptions(30)).map(p => p.f), [10, 11, 12, 14])
const scaledCtx = fakeCtx()
scaledCtx.canvas.getBoundingClientRect = () => ({ width: 640 })
drawBall(scaledCtx, { byFrame: new Map(turn.map(p => [p.f, p])) }, 14, null,
  { ...ballTrailOptions(30), ribbon: true, sanitizeTrail: true })
assert.equal(scaledCtx.calls.find(c => c[0] === 'arc')[3], 9, '3 CSS pixel marker on a 1/3 scale video')
const ballSegments = [{ startSeconds: 0, endSeconds: 20, ballEndSeconds: 19,
  ballSpans: [{ startFrame: 10, endFrame: 20 }, { startFrame: 25, endFrame: 30 }] }]
for (const f of [9, 21, 24, 31]) assert.equal(ballFrameBounds(ballSegments, f), null)
for (const f of [10, 19, 20, 25, 30]) assert.ok(ballFrameBounds(ballSegments, f))
assert.equal(ballFrameBounds(null, 10), null)
assert.equal(ballFrameBounds([], 10), null)
assert.equal(ballFrameBounds([{ startSeconds: 110 / 30, ballEndSeconds: 364 / 30 }], 365), null)
// Chunk boundaries: cold seeks fetch the previous tail, retry failures, never
// request negative chunks, and don't duplicate pending requests.
const savedGetOverlays = api.getOverlays
try {
  const requested = []
  api.getOverlays = async (_id, _source, start) => {
    requested.push(start)
    if (start === 0 && requested.filter((s) => s === 0).length === 1) throw Error('transient')
    return { entries: [{ f: start }] }
  }
  const c = newCache()
  ensureChunks(c, 'v', 'pass2', 900, 17)
  ensureChunks(c, 'v', 'pass2', 901, 17)
  await new Promise((r) => setTimeout(r, 0))
  assert.deepEqual(requested, [0, 900, 1800])
  ensureChunks(c, 'v', 'pass2', 900, 17)
  await new Promise((r) => setTimeout(r, 0))
  assert.deepEqual(requested, [0, 900, 1800, 0])
  assert.ok(c.byFrame.has(0))
  requested.length = 0
  ensureChunks(newCache(), 'v', 'pass2', 0)
  await new Promise((r) => setTimeout(r, 0))
  assert.ok(requested.every((start) => start >= 0))
} finally { api.getOverlays = savedGetOverlays }

const video = { videoWidth: 1920, videoHeight: 1080, clientWidth: 800, clientHeight: 600,
                offsetLeft: 0, offsetTop: 0 }
const canvas = { style: {} }
const boxRef = { current: '' }
layoutCanvas(video, canvas, boxRef)
assert.deepEqual(canvas.style, { left: '0px', top: '75px', width: '800px', height: '450px' })
canvas.style = {}
layoutCanvas(video, canvas, boxRef)                // unchanged box -> no reflow
assert.deepEqual(canvas.style, {})

// Players that switched court ends keep their persistent team colour (Blue P1-P2, Orange P3-P4).
g = fakeCtx()
drawPlayers(g, cache, 100, {
  f: 100,
  players: [
    { box: [10, 10, 30, 50], team: 'far', id: 1, num: 1, tg: 0 },
    { box: [40, 100, 70, 160], team: 'near', id: 3, num: 3, tg: 1 },
  ],
})
const boxColors = g.calls.filter((c) => c[0] === 'strokeRect').map((c) => c[1])
assert.deepEqual(boxColors, ['rgba(88,166,255,0.95)', 'rgba(255,146,72,0.95)'])
assert.ok(
  g.calls.some((c) => c[0] === 'fillText' && c[1] === 'P1'),
  'Team 1 P1 rendered on far court',
)

// Uncertain detections keep a neutral box and never display a borrowed P-ID.
g = fakeCtx()
drawPlayers(g, cache, 200, {
  f: 200,
  unidentified_players: [{ box: [10, 10, 40, 90], reason: 'identity_uncertain', track_id: 3 }],
})
assert.equal(count(g, 'strokeRect'), 1)
assert.ok(g.calls.some((c) => c[0] === 'fillText' && c[1] === 'P?'))
assert.ok(!g.calls.some((c) => c[0] === 'fillText' && c[1] === 'P3'))

// End-user view can hide the unknown badge without assigning a number.
g = fakeCtx()
drawPlayers(g, cache, 200, {
  f: 200, players: [],
  unidentified_players: [{ box: [10, 10, 40, 90], reason: 'identity_uncertain', track_id: 3 }],
}, { showUnknownLabels: false })
assert.equal(count(g, 'strokeRect'), 1)
assert.equal(count(g, 'fillText'), 0)

console.log('Overlay draw fixtures passed')
