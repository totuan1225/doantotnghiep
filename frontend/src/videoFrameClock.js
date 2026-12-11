// The compositor's mediaTime describes the image on screen. currentTime can
// already be halfway into the next frame (or at a pending seek target).
export function sourceFrame(time, fps = 30) {
  if (!Number.isFinite(time) || time < 0) return null
  return Math.floor(time * (Number.isFinite(fps) && fps > 0 ? fps : 30) + 1e-3)
}

export function videoFrameClock(video) {
  let time = video.paused && video.readyState >= 2 ? video.currentTime : null
  let handle = null, stopped = false
  const presented = typeof video.requestVideoFrameCallback === 'function'
  const next = (_now, metadata) => {
    if (stopped) return
    time = metadata.mediaTime
    handle = video.requestVideoFrameCallback(next)
  }
  const reset = () => { time = null }
  const seeked = () => {
    // A paused seek has a decoded image when seeked fires; some browsers do
    // not issue another compositor callback until playback resumes.
    if (video.paused && video.readyState >= 2 && time == null) time = video.currentTime
  }
  video.addEventListener('seeking', reset)
  video.addEventListener('emptied', reset)
  video.addEventListener('seeked', seeked)
  if (presented) handle = video.requestVideoFrameCallback(next)
  return {
    read: () => video.seeking ? null : presented ? time : video.currentTime,
    stop() {
      stopped = true
      if (handle != null) video.cancelVideoFrameCallback?.(handle)
      video.removeEventListener('seeking', reset)
      video.removeEventListener('emptied', reset)
      video.removeEventListener('seeked', seeked)
    },
  }
}
