import { resolveRallySkipTarget } from '../pickleiq/processingAdapter.js'

// Commit a source-time seek without letting rally-only auto-skip fight a drag.
// Preview may show any frame while paused; only the commit snaps dead time.
export function resolvePlaybackSeek(seconds, duration, segments, rallyOnly) {
  if (!Number.isFinite(seconds)) return null
  const end = Number.isFinite(duration) && duration > 0 ? duration : Infinity
  const clamped = Math.max(0, Math.min(end, seconds))
  if (!rallyOnly || !segments?.length) return clamped
  const target = resolveRallySkipTarget(segments, clamped)
  if (typeof target === 'number') {
    const seg = segments.find(s => s.startSeconds === target)
    return Math.min(end, seg ? Math.min(seg.endSeconds, target + .02) : target)
  }
  if (target === 'end') {
    const last = segments[segments.length - 1]
    return Math.min(end, Math.max(last.startSeconds, last.endSeconds - .02))
  }
  return clamped
}
