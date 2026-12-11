import assert from 'node:assert/strict'
import { ballPoint, ballFrameBounds, playerFrameBounds, ballTrailOptions, displayPlayers, drawBall, drawPlayers, ensureChunks, entryAt, layoutCanvas, newCache, sanitizeBallTrail } from './src/overlayDraw.js'
import { api } from './src/api.js'
import { supportsCoarseBall } from './src/overlayDraw.js'

// Minimal recording stand-in for a CanvasRenderingContext2D.
const fakeCtx = (width = 1920, height = 1080) => {
  const calls = []
  const ctx = { globalAlpha: 1, canvas: { width, height } }
  for (const m of ['beginPath', 'moveTo', 'lineTo', 'stroke', 'fill', 'arc', 'ellipse',
                   'strokeRect', 'fillRect', 'roundRect', 'fillText', 'clearRect',
                   'save', 'restore', 'setLineDash']) {
    ctx[m] = (...args) => calls.push([m, ...args])
  }
  ctx.strokeRect = (...args) => calls.push(['strokeRect', ctx.strokeStyle, ...args])
  ctx.stroke = () => calls.push(['stroke', ctx.strokeStyle, ctx.lineWidth])
  ctx.measureText = (t) => ({ width: String(t || '').length * 16 })
  ctx.calls = calls
  return ctx
}
const count = (ctx, m) => ctx.calls.filter((c) => c[0] === m).length

// Three-image motion evidence can support a genuinely fast ball. The same
// displacement from arbitrary detections, a different segment, or a long gap
// must not weaken the usual association guard.
const fastMotion=[0,1,2].map(f=>({f,ball:[100+f*85,200,4,.9],kind:'observed',segment:'0:1',motionVerified:true}))
assert.equal(sanitizeBallTrail(fastMotion,2,{maxStepPx:65,maxGapFrames:6}).length,3)
assert.equal(sanitizeBallTrail(fastMotion.map(p=>({...p,motionVerified:false})),2,{maxStepPx:65,maxGapFrames:6}).length,1)
assert.equal(sanitizeBallTrail(fastMotion.map((p,i)=>({...p,segment:`${i}:1`})),2,{maxStepPx:65,maxGapFrames:6}).length,1)
assert.equal(ballPoint({ball_visual:{source:'motion_component_v3',status:'observed',x:10,y:20,segment:'3:1'}}).motionVerified,true)

// An accepted cutoff removes the complete tail immediately, even if the
// cache still contains observed rolling-ball points and recent flight edges.
const terminalCache = { byFrame: new Map([59,60,61].map(f => [f,
  { f, ball:[400+f,350,4,.9] }])) }
const flight=fakeCtx()
drawBall(flight,terminalCache,60,null,{...ballTrailOptions(30),ribbon:true,
  sanitizeTrail:true,minFrame:50,maxFrame:60})
assert.ok(flight.calls.some(c=>c[0]==='stroke' && c[1].startsWith('rgba(255,211,77,')))
assert.ok(!flight.calls.some(c=>c[0]==='setLineDash' && c[1].length))
const deadFlight=fakeCtx()
drawBall(deadFlight,terminalCache,61,null,{...ballTrailOptions(30),ribbon:true,
  sanitizeTrail:true,minFrame:50,maxFrame:60})
assert.equal(deadFlight.calls.length,0,'no fading tail or head survives the cutoff')

// Measured image recovery is independent of the detector's optional ball key.
const imageTrack={byFrame:new Map([
  [10,{f:10,ball_visual:{source:'motion_component_v2',status:'observed',x:100,y:100,segment:'10:1'}}],
  [13,{f:13,ball:[900,900,4,0],interp:true,ball_visual:{source:'motion_component_v2',status:'observed',x:250,y:100,segment:'10:1'}}],
])}
let imageContext=fakeCtx()
drawBall(imageContext,imageTrack,13,null,{...ballTrailOptions(30),ribbon:true,sanitizeTrail:true})
assert.ok(imageContext.calls.some(c=>c[0]==='lineTo'&&c[1]===250),'same image track can span >130px at plausible speed')
assert.deepEqual(imageContext.calls.find(c=>c[0]==='arc').slice(1,3),[250,100])
imageTrack.byFrame.get(13).ball_visual.segment='13:2'
imageContext=fakeCtx()
drawBall(imageContext,imageTrack,13,null,{...ballTrailOptions(30),ribbon:true,sanitizeTrail:true})
assert.equal(count(imageContext,'lineTo'),0,'reacquired tracks never get joined')
assert.deepEqual(imageContext.calls.find(c=>c[0]==='arc').slice(1,3),[250,100],'fresh verified head beats older chain')
const historical={byFrame:new Map([
  [10,{f:10,ball:[100,100,4,.9]}],[11,{f:11,ball:[105,100,4,.9]}],
])}
const fading=fakeCtx()
drawBall(fading,historical,18,null,{...ballTrailOptions(30),ribbon:true,sanitizeTrail:true})
assert.ok(count(fading,'lineTo')>0,'measured historical trail fades instead of vanishing at a short detector gap')
assert.equal(count(fading,'arc'),0,'fading history never adds a stale ball head')

const coarse = { byFrame:new Map([0,1,2].map(f=>[f,{f,ball:[100+f*5,100,4,.9],ball_visual:{status:'uncertain'}}])) }
assert.equal(supportsCoarseBall(coarse,coarse.byFrame.get(2)),true)
assert.equal(supportsCoarseBall(coarse,coarse.byFrame.get(2),{minFrame:1}),false)
coarse.byFrame.get(2).ball[3]=.54
assert.equal(supportsCoarseBall(coarse,coarse.byFrame.get(2)),false)
for(const e of coarse.byFrame.values()) e.ball=[100,100,4,.9]
assert.equal(supportsCoarseBall(coarse,coarse.byFrame.get(2)),false)

// Dense fit-filled points must not become measured anchors or a solid ball.
assert.equal(ballPoint({ball:[10,20,4,0],world:[3,4],obs:true}),null)
assert.equal(ballPoint({ball:[10,20,4,.9],interp:true}),null)
assert.equal(ballPoint({ball:[10,20,4,.9],obs:false}).kind,'observed', 'world reconstruction flag is independent')
assert.equal(ballPoint({ball:[10,20,4]}).kind,'uncertain')
assert.deepEqual(ballPoint({ball:[10,20,4,.9],ball_visual:{status:'observed',x:12,y:18}}).ball,[12,18,4,.9])
const dense = {byFrame:new Map([
  [10,{f:10,ball:[100,100,4,.9]}],
  [11,{f:11,ball:[700,700,4,0],interp:true}],
  [12,{f:12,ball:[110,100,4,.9]}],
])}
let provenance=fakeCtx()
drawBall(provenance,dense,12,null,{...ballTrailOptions(30),ribbon:true,sanitizeTrail:true})
assert.ok(provenance.calls.filter(c=>c[0]==='lineTo').every(c=>c[1]<=110 && c[2]===100))
assert.ok(!provenance.calls.some(c=>c[0]==='setLineDash' && c[1].length>0), 'flight edges use solid strokes even when provenance is uncertain')
assert.equal(count(provenance,'fill'),1)
provenance=fakeCtx()
drawBall(provenance,dense,11,null,{...ballTrailOptions(30),ribbon:true,sanitizeTrail:true})
assert.equal(count(provenance,'fill'),0,'no filled marker on a predicted/stale position')
assert.equal(count(provenance,'arc'),0,'a stale marker cannot sit behind a fast moving ball')
assert.ok(provenance.calls.filter(c=>c[0]==='arc').every(c=>c[1]===100))
provenance=fakeCtx()
drawBall(provenance,{byFrame:new Map([[11,dense.byFrame.get(11)]])},11,null,
  {...ballTrailOptions(30),ribbon:true,sanitizeTrail:true})
assert.equal(count(provenance,'stroke'),0,'estimate alone cannot draw a flight')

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
drawPlayers(g, cache, 100, { f: 100, players: [{ box: [1, 2, 11, 22], num: 1, kp, kp_conf: Array(17).fill(.1) }] })
assert.equal(count(g, 'strokeRect'), 1)
assert.equal(count(g, 'arc'), 0) // uncertain joints cannot become a confident skeleton
assert.equal(count(g, 'lineTo'), 0)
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
const visual = { id: 4, num: 4, box: [10, 10, 30, 60], display_source: 'visual_track',
  anchor_frame: 1, tracked_frame: 13, expires_frame: 61, kp }
const visualEntry = { f: 13, players: [], visual_players: [visual] }
assert.equal(displayPlayers(predictionCache, 13, visualEntry, { minFrame: 10 }).length, 1)
assert.equal(displayPlayers(predictionCache, 14, visualEntry).length, 0)
assert.equal(displayPlayers(predictionCache, 13, { ...visualEntry, visual_players: [{ ...visual, expires_frame: 12 }] }).length, 0)
g = fakeCtx()
drawPlayers(g, predictionCache, 13, visualEntry, { minFrame: 10, maxFrame: 15 })
assert.equal(count(g, 'strokeRect'), 1)
assert.equal(count(g, 'lineTo'), 0)
assert.equal(count(g, 'arc'), 0) // even malformed visual payload cannot introduce pose
const beforePrediction = JSON.stringify([...predictionCache.byFrame])
const playerSegments = [{ startSeconds: 0, endSeconds: 10,
  ballSpans: [{ startFrame: 10, endFrame: 11 }],
  playerSpans: [{ startFrame: 10, endFrame: 15 }, { startFrame: 20, endFrame: 25 }] }]
assert.deepEqual(playerFrameBounds(playerSegments, 13), { startFrame: 10, endFrame: 15 })
assert.equal(ballFrameBounds(playerSegments, 13), null) // ball dropout cannot hide athletes
assert.equal(playerFrameBounds(playerSegments, 16), null) // merged playback gap
assert.equal(playerFrameBounds([], 13), null)
g = fakeCtx()
drawPlayers(g, predictionCache, 16, null, { minFrame: 10, maxFrame: 15, maxPredictionFrames: 6 })
assert.equal(count(g, 'strokeRect'), 0) // no prediction beyond rally end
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
  assert.ok(!ctx.calls.some((x) => x[0] === 'setLineDash' && x[1].length > 0))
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

// Consumer rings follow credible feet, keep labels below, and never draw pose.
const ringOptions = { markerStyle: 'foot-ring', showUnknownLabels: false, minFrame: 100, maxFrame: 110 }
const ringPose = Array.from({ length: 17 }, () => [0, 0])
ringPose[15] = [130, 380]
ringPose[16] = [180, 390]
const ringPlayer = { id: 1, num: 1, box: [100, 100, 220, 400], kp: ringPose, kp_conf: Array(17).fill(.9) }
const ringEntry = { f: 100, players: [ringPlayer] }
const ringCache = { byFrame: new Map([[100, ringEntry]]) }
const ringBefore = JSON.stringify(ringEntry)
g = fakeCtx()
drawPlayers(g, ringCache, 100, ringEntry, ringOptions)
assert.equal(count(g, 'ellipse'), 1)
assert.equal(count(g, 'strokeRect'), 0)
assert.equal(count(g, 'lineTo'), 0)
assert.equal(count(g, 'arc'), 0)
assert.deepEqual(g.calls.find(c => c[0] === 'ellipse').slice(1, 3), [155, 390])
const ringShape = g.calls.find(c => c[0] === 'ellipse')
const ringPill = g.calls.find(c => c[0] === 'roundRect')
assert.ok(ringPill[2] > ringShape[2] + ringShape[4], 'name pill sits below the ring')
assert.deepEqual(g.calls.find(c => c[0] === 'fillText').slice(1, 2), ['P1'])
assert.equal(JSON.stringify(ringEntry), ringBefore, 'display changes never rewrite observations')

// Missing/uncertain or implausible ankles use the box foot, including estimates.
for (const changed of [
  { kp: null }, { kp_conf: Array(17).fill(.1) },
  { kp: ringPose.map((p, i) => i === 16 ? [2000, 2000] : p) },
  { display_source: 'predicted' },
]) {
  g = fakeCtx()
  drawPlayers(g, ringCache, 100, { f: 100, players: [{ ...ringPlayer, ...changed }] }, ringOptions)
  assert.deepEqual(g.calls.find(c => c[0] === 'ellipse').slice(1, 3), [160, 400])
}
g = fakeCtx()
drawPlayers(g, predictionCache, 13, visualEntry,
  { markerStyle: 'foot-ring', showUnknownLabels: false, minFrame: 10, maxFrame: 15 })
assert.equal(count(g, 'ellipse'), 1)
assert.equal(count(g, 'strokeRect'), 0)
assert.ok(g.calls.some(c => c[0] === 'setLineDash' && c[1].length === 2))
assert.ok(g.calls.some(c => c[0] === 'fillText' && c[1] === 'P4'))
for (const identity of [{ num: 9, id: 9 }, { id_ambiguous: true }, { reason: 'identity_uncertain' }]) {
  g = fakeCtx()
  drawPlayers(g, ringCache, 100, { f: 100, players: [{ ...ringPlayer, ...identity }] }, ringOptions)
  assert.equal(count(g, 'ellipse'), 1)
  assert.equal(count(g, 'fillText'), 0, 'uncertain IDs cannot acquire a Player N label')
}
for (const frame of [99, 111]) {
  g = fakeCtx()
  drawPlayers(g, ringCache, frame, ringEntry, ringOptions)
  assert.equal(count(g, 'ellipse'), 0, 'no markers outside this rally')
}
for (const box of [[100, 100, NaN, 400], [100, 100, 80, 400], [100, 100, 220, 100]]) {
  g = fakeCtx()
  drawPlayers(g, ringCache, 100, { f: 100, players: [{ ...ringPlayer, box }] }, ringOptions)
  assert.equal(count(g, 'ellipse'), 0)
}
g = fakeCtx()
drawPlayers(g, ringCache, 100, { f: 100, players: [
  { id: 1, box: [0, 750, 100, 1070] },
  { id: 4, box: [1880, 750, 1919, 1070] },
] }, ringOptions)
for (const [, x, y, w, h] of g.calls.filter(c => c[0] === 'roundRect')) {
  assert.ok(x >= 0 && y >= 0 && x + w <= 1920 && y + h <= 1080, 'edge labels stay in the canvas')
}

console.log('Overlay draw fixtures passed')
