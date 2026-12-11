import assert from 'node:assert/strict'
import { resolvePlaybackSeek } from './src/studio/playbackSeek.js'

const segments = [{ startSeconds: 10, endSeconds: 20 }, { startSeconds: 30, endSeconds: 40 }]
assert.equal(resolvePlaybackSeek(25, 60, segments, false), 25, 'full-video mode can seek into dead time')
assert.equal(resolvePlaybackSeek(25, 60, segments, true), 30.02, 'rally-only commit goes to the next rally')
assert.equal(resolvePlaybackSeek(15, 60, segments, true), 15, 'live source seconds are preserved')
assert.equal(resolvePlaybackSeek(60, 60, segments, true), 39.98, 'end seek stays at last rally rather than restarting')
assert.equal(resolvePlaybackSeek(-5, 60, segments, true), 10.02)
assert.equal(resolvePlaybackSeek(-5, 60, segments, false), 0)
assert.equal(resolvePlaybackSeek(100, 60, [], false), 60)
assert.equal(resolvePlaybackSeek(5, 60, [], true), 5)
assert.equal(resolvePlaybackSeek(NaN, 60, segments, true), null)
console.log('Playback seek fixtures passed')
