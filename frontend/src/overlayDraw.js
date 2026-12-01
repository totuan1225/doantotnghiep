// Overlay chunk cache + canvas drawing shared by the dev tool's VideoPlayer
// and the user-facing pickleiq VideoPreview. Both draw stored pass1/pass2
// metadata onto a canvas over the ORIGINAL video — no video file is edited.
import { api } from './api.js'

export const CHUNK = 900 // must match backend overlays.CHUNK_FRAMES

// COCO-17 skeleton edges (YOLO11-pose keypoint indices)
const SKELETON = [
  [5, 7], [7, 9], [6, 8], [8, 10],          // arms
  [5, 6], [5, 11], [6, 12], [11, 12],       // torso
  [11, 13], [13, 15], [12, 14], [14, 16],   // legs
  [0, 5], [0, 6],                           // head to shoulders
]

export const newCache = () => ({ fetched: new Set(), byFrame: new Map() })

export function ensureChunks(c, videoId, source, frame, lookbackFrames = 24) {
  const ci = Math.floor(frame / CHUNK)
  const first = Math.floor(Math.max(0, frame - lookbackFrames) / CHUNK)
  for (let idx = first; idx <= ci + 1; idx++) {
    if (c.fetched.has(idx)) continue
    c.fetched.add(idx)
    api.getOverlays(videoId, source, idx * CHUNK, (idx + 1) * CHUNK - 1)
      .then((r) => r.entries.forEach((e) => c.byFrame.set(e.f, e)))
      .catch(() => c.fetched.delete(idx))
  }
}

// Inclusive SOURCE-frame bounds, independent of playback padding/auto-skip.
// Unknown and empty metadata both hide the ball until a valid span is known.
export function ballFrameBounds(segments, frame, fps = 30) {
  for (const seg of segments || []) {
    const spans = seg.ballSpans || [{
      startFrame: Math.ceil(seg.startSeconds * fps - 1e-6),
      endFrame: Math.floor((seg.ballEndSeconds ?? seg.endSeconds) * fps + 1e-6),
    }]
    for (const span of spans) {
      if (Number.isFinite(span.startFrame) && Number.isFinite(span.endFrame)
          && frame >= span.startFrame && frame <= span.endFrame) return span
    }
  }
  return null
}

export function ballTrailOptions(fps = 30) {
  const rate = Number.isFinite(fps) && fps > 0 ? fps : 30
  return {
    trailFrames: Math.max(1, Math.round(rate * .55)),
    maxGapFrames: Math.max(1, Math.floor(rate * .2 + 1e-6)),
    maxStaleFrames: Math.max(1, Math.floor(rate * .2 + 1e-6)),
    fps: rate,
  }
}

// Nearest entry at or just before the current frame (pass1 is subsampled).
export function entryAt(c, frame, { minFrame = -Infinity, maxLookback = 8 } = {}) {
  for (let d = 0; d <= maxLookback; d++) {
    const f = frame - d
    if (f < minFrame) break
    const e = c.byFrame.get(f)
    if (e) return e
  }
  return null
}

// Size/position the overlay canvas to EXACTLY cover the video's rendered
// (letterboxed) content box. Everything is drawn on this one canvas, so this
// is what keeps it aligned with the video in EVERY mode — especially
// fullscreen, where the video is object-fit:contain and the wrapper is larger
// than the video, so a canvas that merely filled the wrapper would stretch the
// overlay (visible first on the long, precise court lines).
export function layoutCanvas(v, cv, boxRef) {
  if (!v || !cv || !v.videoWidth || !v.clientWidth) return
  const scale = Math.min(v.clientWidth / v.videoWidth, v.clientHeight / v.videoHeight)
  const dw = Math.round(v.videoWidth * scale)
  const dh = Math.round(v.videoHeight * scale)
  const left = Math.round(v.offsetLeft + (v.clientWidth - dw) / 2)
  const top = Math.round(v.offsetTop + (v.clientHeight - dh) / 2)
  const box = `${left},${top},${dw},${dh}`
  if (box === boxRef.current) return   // avoid reflow when unchanged
  boxRef.current = box
  cv.style.left = `${left}px`
  cv.style.top = `${top}px`
  cv.style.width = `${dw}px`
  cv.style.height = `${dh}px`
}

export function sanitizeBallTrail(
  rawTrail,
  frame,
  { maxStaleFrames = 4, maxStepPx = 65, maxJumpPx = 130, maxGapFrames = 4 } = {},
) {
  if (!rawTrail.length) return []
  const chains = []
  for (const pt of rawTrail) {
    let bestIdx = -1
    let bestDf = Infinity
    for (let i = 0; i < chains.length; i++) {
      const last = chains[i][chains[i].length - 1]
      const df = pt.f - last.f
      if (df >= 1 && df <= maxGapFrames) {
        const dist = Math.hypot(pt.ball[0] - last.ball[0], pt.ball[1] - last.ball[1])
        if (dist <= maxJumpPx && dist / df <= maxStepPx && df < bestDf) {
          bestDf = df
          bestIdx = i
        }
      }
    }
    if (bestIdx >= 0) chains[bestIdx].push(pt)
    else chains.push([pt])
  }

  const freshMulti = chains.filter(
    (ch) => ch.length >= 2 && frame - ch[ch.length - 1].f <= maxStaleFrames,
  )
  if (freshMulti.length) {
    freshMulti.sort((a, b) => (a[a.length - 1].f - b[b.length - 1].f) || (a.length - b.length))
    return freshMulti[freshMulti.length - 1]
  }
  const freshWorldSingle = chains.filter(
    (ch) => ch.length === 1 && ch[0].hasWorld && frame - ch[0].f <= maxStaleFrames,
  )
  if (freshWorldSingle.length) {
    freshWorldSingle.sort((a, b) => a[0].f - b[0].f)
    return freshWorldSingle[freshWorldSingle.length - 1]
  }
  return []
}

function drawBallRibbon(g, trail, frame, trailFrames, maxGapFrames) {
  // Convert CSS pixels to source pixels: line weight stays readable when the
  // same source video is shown in a small panel or fullscreen.
  const cssWidth = g.canvas?.getBoundingClientRect?.().width || g.canvas?.width || 1920
  const unit = (g.canvas?.width || 1920) / Math.max(1, cssWidth)
  g.save()
  g.lineCap = 'round'
  g.lineJoin = 'round'
  for (let i = 1; i < trail.length; i++) {
    const a = trail[i - 1], b = trail[i]
    const gap = b.f - a.f
    if (gap > maxGapFrames) continue
    const age = (frame - (a.f + b.f) / 2) / (trailFrames + 1)
    const opacity = Math.max(.04, 1 - age) ** 1.4
    const width = unit * (.7 + 1.5 * Math.max(0, 1 - age))
    // A gap is a display estimate between real observations, never a new
    // measurement. Keep the turn at contacts/bounces; no spline overshoot.
    g.setLineDash(gap > 1 ? [3 * unit, 3 * unit] : [])
    g.beginPath()
    g.moveTo(a.ball[0], a.ball[1])
    g.lineTo(b.ball[0], b.ball[1])
    g.lineWidth = width + 1.2 * unit
    g.strokeStyle = `rgba(24,19,25,${.65 * opacity})`
    g.stroke()
    g.lineWidth = width
    g.strokeStyle = `rgba(255,112,100,${opacity * (gap > 1 ? .55 : .95)})`
    g.stroke()
  }
  const head = trail[trail.length - 1]
  const freshness = Math.max(.15, 1 - (frame - head.f) / (maxGapFrames + 1))
  g.setLineDash([])
  g.beginPath()
  g.arc(head.ball[0], head.ball[1], 3 * unit, 0, Math.PI * 2)
  g.fillStyle = `rgba(255,112,100,${freshness})`
  g.fill()
  g.strokeStyle = `rgba(255,255,255,${freshness})`
  g.lineWidth = 1.2 * unit
  g.stroke()
  g.restore()
}

// Ball trail from recent entries — red so it contrasts with the (often yellow)
// pickleball itself; current position gets a white outline. `events` adds the
// bounce/hit ring + label, which linger a few frames so they're visible at
// speed — dev-tool only; the user-facing overlay shows the bare trail.
// Connects consecutive ball positions into a smooth trajectory path so the
// flight line ("đường đi của bóng") is clearly visible.
export function drawBall(
  g,
  c,
  frame,
  entry,
  { events = true, minFrame = -Infinity, maxFrame = Infinity, maxStaleFrames = 24,
    sanitizeTrail = false, trailFrames = 24, maxGapFrames = 4, fps = 30, ribbon = false } = {},
) {
  if (frame < minFrame || frame > maxFrame) return
  let trail = []
  for (let d = trailFrames; d >= 0; d--) {
    const f = frame - d
    if (f < minFrame || f > maxFrame) continue
    const e = c.byFrame.get(f)
    if (e?.ball && Number.isFinite(e.ball[0]) && Number.isFinite(e.ball[1])) {
      trail.push({
        d,
        f: e.f,
        ball: e.ball,
        evt: e.evt,
        hasWorld: Boolean(e.world && e.world[0] != null && e.world[1] != null),
        isNow: d === 0 || (entry && e.f === entry.f),
      })
    }
  }
  if (!trail.length) return
  if (sanitizeTrail) {
    const scale = g?.canvas?.width > 0 ? g.canvas.width / 1920 : 1
    trail = sanitizeBallTrail(trail, frame, {
      maxStaleFrames,
      maxGapFrames,
      maxStepPx: 65 * scale * 30 / fps,
      maxJumpPx: 130 * scale,
    })
    if (!trail.length) return
    const lastIdx = trail.length - 1
    trail = trail.map((pt, idx) => ({
      ...pt,
      isNow: idx === lastIdx && (frame - pt.f <= 2 || Boolean(entry && pt.f === entry.f)),
    }))
  } else if (frame - trail[trail.length - 1].f > maxStaleFrames) {
    return
  }

  if (ribbon) {
    drawBallRibbon(g, trail, frame, trailFrames, maxGapFrames)
    return
  }

  // 1. Draw continuous trajectory path connecting consecutive points (bridges up to 4 frames)
  for (let i = 1; i < trail.length; i++) {
    const p0 = trail[i - 1]
    const p1 = trail[i]
    if (p1.f - p0.f <= maxGapFrames) {
      const a = Math.max(0.2, 1 - (p0.d + p1.d) / 56)
      // Glowing trajectory trail ribbon
      g.beginPath()
      g.moveTo(p0.ball[0], p0.ball[1])
      g.lineTo(p1.ball[0], p1.ball[1])
      g.strokeStyle = `rgba(255,45,60,${0.35 * a})`
      g.lineWidth = 6
      g.lineCap = 'round'
      g.stroke()

      // Core trajectory line
      g.beginPath()
      g.moveTo(p0.ball[0], p0.ball[1])
      g.lineTo(p1.ball[0], p1.ball[1])
      g.strokeStyle = `rgba(255,90,95,${0.85 * a})`
      g.lineWidth = 3
      g.lineCap = 'round'
      g.stroke()
    }
  }

  // 2. Draw trail dots and current ball marker
  for (const pt of trail) {
    const { d, ball, isNow } = pt
    const a = 1 - d / 28
    g.fillStyle = isNow ? 'rgba(255,45,60,0.95)' : `rgba(255,45,60,${0.45 * a})`
    g.beginPath()
    g.arc(ball[0], ball[1], Math.max(4, (ball[2] || 7) / 2 + 1), 0, Math.PI * 2)
    g.fill()
    if (isNow) {
      g.strokeStyle = 'rgba(255,255,255,0.95)'
      g.lineWidth = 2.5
      g.stroke()
    }
  }

  // 3. Event markers (hit/bounce rings and text)
  if (events) {
    for (const pt of trail) {
      if (pt.evt && frame - pt.f <= 45) {
        const { evt, ball } = pt
        g.strokeStyle = evt.kind === 'bounce'
          ? (evt.in ? 'rgba(0,229,255,0.95)' : 'rgba(255,255,255,0.95)')
          : 'rgba(229,165,58,0.95)'
        g.lineWidth = 4
        g.beginPath(); g.arc(ball[0], ball[1], 16, 0, Math.PI * 2); g.stroke()
        g.fillStyle = g.strokeStyle
        g.font = 'bold 17px system-ui'
        g.fillText(evt.kind === 'bounce' ? (evt.in ? 'bounce' : 'bounce OUT') : 'hit',
          ball[0] + 20, ball[1] - 10)
      }
    }
  }
}

function drawPlayerBadge(g, x1, y1, x2, label, borderColor, scale, badgeAlpha) {
  const cw = g?.canvas?.width || 1280
  const ch = g?.canvas?.height || 720
  const fontSize = Math.round(Math.max(18, Math.min(44, 22 * scale)))
  const padX = Math.round(10 * scale)
  const badgeH = Math.round(fontSize + 12 * scale)

  g.save?.()
  g.globalAlpha = badgeAlpha
  g.font = `800 ${fontSize}px "Plus Jakarta Sans", "Inter", system-ui, sans-serif`
  const measured = typeof g.measureText === 'function' ? g.measureText(label)?.width : 0
  const textW = Math.max(measured || label.length * fontSize * 0.68, fontSize * 1.15)
  const badgeW = Math.round(textW + padX * 2)
  const centerX = (x1 + x2) / 2
  const bx = Math.round(Math.max(4, Math.min(cw - badgeW - 4, centerX - badgeW / 2)))
  const gap = Math.round(5 * scale)
  const preferredY = Math.round(y1 - badgeH - gap)
  const by = preferredY >= 4 ? preferredY : Math.round(Math.min(ch - badgeH - 4, Math.max(4, y1 + 4)))

  g.fillStyle = 'rgba(10, 14, 22, 0.94)'
  g.strokeStyle = borderColor
  g.lineWidth = Math.max(2.5, Math.round(2.5 * scale))
  if (typeof g.roundRect === 'function') {
    g.beginPath()
    g.roundRect(bx, by, badgeW, badgeH, Math.round(7 * scale))
    g.fill()
    g.stroke()
  } else if (typeof g.fillRect === 'function') {
    g.fillRect(bx, by, badgeW, badgeH)
  }

  g.fillStyle = '#ffffff'
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  g.fillText(label, Math.round(bx + badgeW / 2), Math.round(by + badgeH / 2 + 0.5))
  g.restore?.()
}

// Players: pass2 has them every frame; pass1 only at sparse spot-checks, so
// fall back to the most recent entry that carried players (faded).
const boxOverlap = (a, b) => {
  const w = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0]))
  const h = Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]))
  const area = w * h
  return area / Math.max(1, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - area)
}

// Display-only predictions never enter overlay data, contacts or coaching.
export function displayPlayers(c, frame, entry, { minFrame = -Infinity, maxPredictionFrames = 0 } = {}) {
  const observed = [...(entry?.players || []), ...(entry?.unidentified_players || [])]
  const present = new Set(observed.filter((p) => !p.id_ambiguous && !p.reason).map((p) => p.num ?? p.id))
  const candidates = new Map()
  for (let d = 1; d <= maxPredictionFrames && frame - d >= minFrame; d++) {
    for (const p of c.byFrame.get(frame - d)?.players || []) {
      const id = p.num ?? p.id
      if (id == null || present.has(id) || candidates.has(id) || p.id_ambiguous || p.reason) continue
      candidates.set(id, { p, f: frame - d })
    }
  }
  const predicted = []
  for (const [id, { p, f }] of candidates) {
    let dx = 0; let dy = 0
    for (let d = 1; d <= 3 && f - d >= minFrame; d++) {
      const prev = c.byFrame.get(f - d)?.players?.find((q) => (q.num ?? q.id) === id && !q.id_ambiguous && !q.reason)
      if (!prev) continue
      dx = ((p.box[0] + p.box[2] - prev.box[0] - prev.box[2]) / 2) * (frame - f) / d
      dy = ((p.box[1] + p.box[3] - prev.box[1] - prev.box[3]) / 2) * (frame - f) / d
      break
    }
    if (Math.hypot(dx, dy) > .35 * (p.box[3] - p.box[1])) continue
    const box = p.box.map((v, i) => v + (i % 2 === 0 ? dx : dy))
    // An unknown/crossing body is not a license to attach a remembered ID.
    if ([...observed, ...predicted].some((q) => boxOverlap(q.box, box) > .05 || boxOverlap(q.box, p.box) > .05)) continue
    predicted.push({ ...p, box, kp: null, kp_conf: null, display_source: 'predicted', observed_frame: f })
  }
  return [...observed, ...predicted]
}

export function drawPlayers(g, c, frame, entry, { staleLookback = 90, minFrame = -Infinity, showUnknownLabels = true, maxPredictionFrames = 0 } = {}) {
  let pentry = entry
  let stale = false
  if (!pentry?.players && !pentry?.unidentified_players) {
    for (let d = 1; d <= staleLookback; d++) {
      const f = frame - d
      if (f < minFrame) break
      const e = c.byFrame.get(f)
      if (e?.players || e?.unidentified_players) { pentry = e; stale = true; break }
    }
  }
  if (!pentry?.players && !pentry?.unidentified_players) return
  const scale = Math.max(0.85, (g?.canvas?.width || 1280) / 1280)
  const lineW = Math.max(2.5, Math.min(4.5, 2.8 * scale))
  const boxW = Math.max(3, Math.min(5, 3.2 * scale))
  const jointR = Math.max(3, Math.min(5.5, 3.2 * scale))
  const baseAlpha = stale ? 0.45 : 1.0
  const badgeAlpha = stale ? 0.88 : 1.0

  const current = maxPredictionFrames > 0 && pentry.f !== frame ? { players: [] } : pentry
  const players = displayPlayers(c, frame, current, { minFrame, maxPredictionFrames })
  const isDoubles = players.some((q) => (q.num ?? q.id ?? 0) >= 3)
  for (const p of players) {
    const [x1, y1, x2, y2] = p.box
    const pid = p.num ?? p.id
    const isTeam1 = p.tg != null
      ? p.tg === 0
      : (isDoubles && pid != null ? pid <= 2 : p.team === 'near')
    const unknown = p.id_ambiguous || p.reason === 'identity_uncertain' || pid == null
    const color = unknown ? 'rgba(180,185,195,0.95)' : (isTeam1 ? 'rgba(88,166,255,0.95)' : 'rgba(255,146,72,0.95)')
    const label = unknown ? 'P?' : (p.num != null ? `P${p.num}` : (p.id != null ? `#${p.id}` : 'P?'))

    const predicted = p.display_source === 'predicted'
    g.globalAlpha = predicted ? .5 : baseAlpha
    g.setLineDash?.(predicted ? [7, 5] : [])
    g.strokeStyle = color
    g.lineWidth = boxW
    g.strokeRect(x1, y1, x2 - x1, y2 - y1)

    // Pose skeleton (YOLO11-pose keypoints; [0,0] = joint not detected)
    if (!predicted && p.kp?.length >= 17) {
      const ok = (i) => p.kp[i][0] > 1 && p.kp[i][1] > 1
      g.strokeStyle = color
      g.fillStyle = color
      g.lineWidth = lineW
      for (const [a, b] of SKELETON) {
        if (ok(a) && ok(b)) {
          g.beginPath()
          g.moveTo(p.kp[a][0], p.kp[a][1])
          g.lineTo(p.kp[b][0], p.kp[b][1])
          g.stroke()
        }
      }
      for (let i = 0; i < 17; i++) {
        if (ok(i)) {
          g.beginPath()
          g.arc(p.kp[i][0], p.kp[i][1], jointR, 0, Math.PI * 2)
          g.fill()
        }
      }
    }

    if (!unknown || showUnknownLabels) {
      drawPlayerBadge(g, x1, y1, x2, label, color, scale, predicted ? .6 : badgeAlpha)
    }
  }
  g.globalAlpha = 1.0
  g.setLineDash?.([])
}
