import assert from 'node:assert/strict'
import { sourceFrame, videoFrameClock } from './src/videoFrameClock.js'

for (const fps of [25,30,60]) {
  assert.equal(sourceFrame(100/fps,fps),100)
  assert.equal(sourceFrame(100.8/fps,fps),100)
  assert.equal(sourceFrame(100/fps - 1e-7,fps),100)
}
assert.equal(sourceFrame(null),null)
assert.equal(sourceFrame(NaN),null)
const listeners=new Map()
let callback, cancelled=null
const video={currentTime:10.02,paused:true,readyState:2,seeking:false,
  addEventListener:(e,fn)=>listeners.set(e,fn), removeEventListener:e=>listeners.delete(e),
  requestVideoFrameCallback:fn=>{callback=fn;return 7},cancelVideoFrameCallback:id=>{cancelled=id},
}
const clock=videoFrameClock(video)
assert.equal(clock.read(),10.02)
callback(0,{mediaTime:10})
assert.equal(clock.read(),10,'wall/current time cannot move overlay ahead of decoded frame')
video.seeking=true;listeners.get('seeking')()
assert.equal(clock.read(),null)
video.currentTime=3.02;video.seeking=false;listeners.get('seeked')()
assert.equal(sourceFrame(clock.read()),90,'paused seek has a decoded image')
callback(0,{mediaTime:3})
assert.equal(clock.read(),3)
clock.stop();assert.equal(cancelled,7);assert.equal(listeners.size,0)
const fallback=videoFrameClock({...video,requestVideoFrameCallback:null})
assert.equal(fallback.read(),3.02)
fallback.stop()
console.log('Video frame clock fixtures passed')
