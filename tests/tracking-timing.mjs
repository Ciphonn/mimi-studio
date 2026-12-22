// Numerical synthetic observations only. No camera, real workers, media or models.
import assert from 'node:assert/strict'
import {createServer} from 'vite'
import {wave} from './gestures.mjs'

const server=await createServer({server:{middlewareMode:true,hmr:false},optimizeDeps:{noDiscovery:true},appType:'custom'})
const [{Retarget},{Capture}]=await Promise.all([
  server.ssrLoadModule('/src/retarget.ts'),server.ssrLoadModule('/src/capture.ts'),
]).finally(()=>server.close())
const options={mirror:true,enableBody:true,enableHands:true,sensitivity:1,smoothing:.4}
function face(yaw=0,expression={}){
  const c=Math.cos(yaw),s=Math.sin(yaw)
  return {channel:'face',span:.17,center:{x:.5,y:.3,z:0},
    matrix:[c,0,-s,0,0,1,0,0,s,0,c,0,0,0,0,1],
    scores:{
      eyeBlinkLeft:.06,eyeBlinkRight:.06,eyeLookOutLeft:0,eyeLookOutRight:0,
      eyeLookInLeft:0,eyeLookInRight:0,eyeLookUpLeft:0,eyeLookDownLeft:0,
      eyeLookUpRight:0,eyeLookDownRight:0,browOuterUpLeft:0,browOuterUpRight:0,
      mouthSmileLeft:0,mouthSmileRight:0,...expression,
    }}
}
const pulse=face(.55,{eyeBlinkLeft:.87,browOuterUpLeft:.048,mouthSmileRight:.062})
function packet(track,obs,time,source=time){
  track.arrived(obs.channel,time)
  track.observe(obs,time,source)
}
const t=new Retarget()
packet(t,face(),1000)
t.sample(1001,options)
// Render missed both the onset and end of a one-frame gesture.
packet(t,pulse,1017)
packet(t,face(),1034)
const peak=t.sample(1035,options)
const decay=t.sample(1051,options)
const relaxed=t.sample(1190,options)
const quick=new Retarget()
packet(quick,face(),1000)
quick.sample(1000,options)
packet(quick,pulse,1016)
const single=quick.sample(1016,options)
packet(quick,face(),1033)
const reopened=quick.sample(1066,options)
const stale=new Retarget()
packet(stale,face(),1000)
stale.sample(1000,options)
packet(stale,pulse,1800,1033)
const delayed=stale.sample(1801,options)

const points=Array.from({length:17},()=>({x:.5,y:.3,z:0,visibility:1}))
for(const i of [11,12]){
  const x=i===11?.72:.28
  points[i]={x,y:.52,z:0,visibility:1}
  points[i+2]={x,y:.61,z:0,visibility:1}
  points[i+4]={x,y:.41,z:-.1,visibility:1}
}
function hands(count){
  const world=[wave(1).hand,wave(-1).hand].slice(0,count)
  return {channel:'hands',labels:['Left','Right'].slice(0,count),world,
    hands:world.map((hand,i)=>hand.map(()=>points[15+i]))}
}
const pair=new Retarget()
packet(pair,{channel:'body',points,world:points},1000)
packet(pair,hands(2),1000)
const both=pair.sample(1001,options)
packet(pair,hands(1),1033)
const partial=pair.sample(1034,options)
for(let i=2;i<6;i++)packet(pair,hands(1),1000+33*i)
const lost=pair.sample(1166,options)
console.log({
  coalescedBlink:peak.face.eyeBlinkLeft,coalescedBrow:peak.face.browOuterUpLeft,
  coalescedSmile:peak.face.mouthSmileRight, singleFrameBlink:single.face.eyeBlinkLeft,
  staleBlink:delayed.face.eyeBlinkLeft, visibleHands:[both,partial,lost].map(r=>+!!r.left.hand + +!!r.right.hand),
})
assert(peak.face.eyeBlinkLeft>.94 && !peak.face.eyeBlinkRight,'A brief wink between draws should still close one eye')
assert(peak.face.browOuterUpLeft>.025 && peak.face.mouthSmileRight>.04,'Subtle brow and smile excursion')
assert(!peak.yaw,'The latest head pose should win')
assert(decay.face.eyeBlinkLeft<.5 && relaxed.face.eyeBlinkLeft<.001,'A pulse must be consumed only once')
assert(single.face.eyeBlinkLeft>.94 && reopened.face.eyeBlinkLeft<.08,'60 Hz blink attack and release')
assert(!delayed.face.eyeBlinkLeft && !stale.active('face',1801) && !stale.calibrate(1801),'Expired inference should not revive a face')
assert(both.left.hand && both.right.hand && partial.left.hand && partial.right.hand,'Bridge a single missing hand packet')
assert(lost.left.hand && !lost.right.hand,'One hand must expire independently')
assert(!pair.sample(1167,{...options,enableHands:false}).left.hand,'Manual disable is immediate')

// A skipped peak should respect the same calibration, side mapping and
// limited replay window as a normal observation.
const reversed=new Retarget()
const noMirror={...options,mirror:false}
for(let time=1000;time<=1150;time+=30)packet(reversed,face(),time)
packet(reversed,pulse,1160)
assert(reversed.calibrate(1160))
packet(reversed,face(),1170)
assert(!reversed.sample(1171,noMirror).face.eyeBlinkRight,'Do not replay pre-calibration peaks')
packet(reversed,pulse,1180)
packet(reversed,face(),1197)
const eye=reversed.sample(1198,noMirror).face
assert(eye.eyeBlinkRight>.94 && !eye.eyeBlinkLeft,'Skipped gesture should follow mirror control')
packet(reversed,pulse,1210)
packet(reversed,face(),1243)
assert(reversed.sample(1360,noMirror).face.eyeBlinkRight<.001,'Discard old peaks after a stall')

// Exercise the worker queue with a deterministic clock. Frame B waits in
// the pending slot while frame A stalls. Completing A drains B immediately,
// but must not give A the fresh timestamp of B.
let worker,now=1000
globalThis.performance={now:()=>now}
globalThis.window=globalThis
globalThis.document={baseURI:'https://example.test/'}
const sent=[]
globalThis.Worker=class {
  constructor(){worker=this}
  postMessage(packet){
    if ('channel' in packet) this.onmessage({data:{ready:true}})
    else sent.push(packet.time)
  }
  terminate(){}
}
const capture=new Capture({},message=>{throw new Error(message)})
capture.controller=new AbortController()
await capture.init('face',capture.controller.signal)
capture.running=true
const synthetic={displayHeight:540,displayWidth:960,clone(){return this},close(){}}
capture.process(synthetic)
now=1790
capture.process(synthetic)
now=1800
worker.onmessage({data:{result:pulse}})
assert.deepEqual(sent,[1000,1790])
assert(!capture.face,'Stalled worker result inherited the queued frame timestamp')
now=1810
worker.onmessage({data:{result:face()}})
assert(capture.face && !capture.sample().face.eyeBlinkLeft,'Fresh queued result should recover directly')
capture.stop()

// Brief asymmetric movements should survive a single skipped display frame.
// An expired or sub-threshold change should not produce a second expression.
for(const name of ['noseSneerLeft','eyeWideRight','mouthDimpleRight','mouthFrownRight',
                   'mouthUpperUpLeft','mouthLowerDownRight','cheekSquintRight']){
  const tracker=new Retarget()
  const neutral=face(0,{[name]:.04})
  packet(tracker,neutral,2000)
  assert(tracker.calibrate(2000))
  tracker.sample(2001,options)
  packet(tracker,face(0,{[name]:.082}),2017)
  packet(tracker,neutral,2033)
  assert(tracker.sample(2034,options).face[name]>.024,name+' lost during skipped draw')
  assert(tracker.sample(2220,options).face[name]<.003,name+' did not decay')
  packet(tracker,face(0,{[name]:.049}),2240)
  packet(tracker,neutral,2255)
  assert(tracker.sample(2256,options).face[name]<.002,name+' replayed noise')
}

// With 120 ms inference at 8 Hz the measurement must survive the next
// display frames without fluttering back to the audio-only shape.
const slowFace = new Retarget()
const observed = {...face(),contour:{width:.54,gap:.1}}
for(let i=0;i<8;i++){
 const now=2000+i*125
 packet(slowFace,observed,now,now-120)
 assert.equal(slowFace.sample(now+120,options).lips.confidence,1)
}
assert.ok((slowFace.sample(3100,options).lips?.confidence??0)<.01)
assert.equal(slowFace.sample(3115,options).lips?.confidence??0,0)
console.log('Passed slow inference hold and expiry')
