// Real model smoke test. No webcam access. Read TRACKING.md for fixture sources.
import assert from 'node:assert/strict'
import { chromium } from 'playwright'
import { createServer } from 'vite'

import { files } from './fixtures.mjs'

const server = await createServer({
  server:{host:'127.0.0.1',port:0,hmr:false},
  cacheDir:'node_modules/.vite-capture-test',
})
let browser
try {
  await server.listen()
  const url = server.resolvedUrls.local[0]
  const options = {args:['--enable-unsafe-swiftshader','--use-fake-device-for-media-stream']}
  browser = await chromium.launch({...options,channel:'chrome'}).catch(()=>chromium.launch(options))
  const page = await browser.newPage()
  const errors = []
  page.on('pageerror',error=>errors.push(error.message))
  await page.route('**/*',route=>{
    const request = route.request().url()
    if (!request.startsWith(url)) {
      errors.push('Unexpected network access '+request)
      return route.abort()
    }
    const file = files.get(request.slice(url.length))
    if (file) return route.fulfill({contentType:'image/jpeg',body:file})
    if (request===url+'test') return route.fulfill({contentType:'text/html',body:'<video autoplay muted playsinline></video>'})
    return route.continue()
  })
  await page.goto(url+'test')
  const rig = await page.evaluate(async()=>{
    const {Retarget} = await import('/src/retarget.ts')
    const track = new Retarget()
    const sample = (time,mirror=true)=>track.sample(time,{mirror,enableBody:true,enableHands:true,smoothing:0,sensitivity:1})
    const push = (time,blink=0,pitch=0,yaw=0,z=0)=>{
      const a=Math.cos(pitch),b=Math.sin(pitch),c=Math.cos(yaw),d=Math.sin(yaw),e=Math.cos(z),f=Math.sin(z)
      track.observe({
        channel:'face',center:{x:.5,y:.3,z:0},span:.17,
        matrix:[c*e-b*d*f,c*f+b*d*e,-a*d,0,-a*f,a*e,b,0,d*e+b*c*f,d*f-b*c*e,a*c,0,0,0,0,1],
        scores:{
          eyeBlinkLeft:blink,eyeBlinkRight:0,eyeLookOutLeft:0,eyeLookOutRight:0,eyeLookInLeft:0,eyeLookInRight:0,
          eyeLookUpLeft:0,eyeLookUpRight:0,eyeLookDownLeft:0,eyeLookDownRight:0,
          browOuterUpRight:blink*.045,mouthSmileLeft:blink*.075,
        },
      },time)
    }
    // A single outlier at the instant of calibration should be ignored.
    for (let t=0;t<240;t+=40) push(t)
    push(240,1)
    track.calibrate(240)
    push(280,1,.27,.37,-.45)
    return [sample(300),sample(430,false),sample(2000)]
  })
  const [mirrored,unmirrored,lost]=rig
  assert(Math.abs(mirrored.pitch-.27)<.001 && Math.abs(mirrored.yaw+.37)<.001 && Math.abs(mirrored.roll+.45)<.001,'Combined head rotations')
  assert(mirrored.face.eyeBlinkLeft>.99 && !mirrored.face.eyeBlinkRight && mirrored.face.browOuterUpRight>.04,'Blink isolation and small brow movement')
  assert(unmirrored.face.eyeBlinkRight>.99 && unmirrored.face.mouthSmileRight>.07 && unmirrored.yaw>.36,'Mirror swap')
  assert(lost.face.eyeBlinkRight<.001 && Math.abs(lost.yaw)<.001,'Lost face decay')
  const result = await page.evaluate(async()=>{
    const {Capture} = await import('/src/capture.ts')
    const camera = document.querySelector('video')
    const canvas = document.createElement('canvas')
    canvas.width = 960
    canvas.height = 540
    const ctx = canvas.getContext('2d')
    const capture = new Capture(camera,message=>{throw Error(message)})
    const portrait = new Image(), hands = new Image()
    portrait.src = '/portrait.jpg'
    hands.src = '/woman_hands.jpg'
    await Promise.all([portrait.decode(),hands.decode()])
    let draw = ()=>ctx.drawImage(portrait,0,0,820,660,145,0,670,540)
    const paint = setInterval(()=>{
      ctx.fillStyle = 'black'
      ctx.fillRect(0,0,960,540)
      draw()
    },33)

    const check = (ok,message)=>{if (!ok) throw Error(message)}
    const until = async (condition,message)=>{
      const start = performance.now()
      for (;;) {
        const rig = capture.sample()
        if (condition(rig)) return rig
        check(performance.now()-start<12000,message)
        await new Promise(resolve=>setTimeout(resolve,20))
      }
    }
    let grant
    navigator.mediaDevices.getUserMedia = ()=>new Promise(resolve=>{grant=resolve})
    const pending = capture.start().catch(e=>e.name)
    capture.stop()
    const late = canvas.captureStream(30)
    grant(late)
    check(await pending==='AbortError' && late.getTracks()[0].readyState==='ended','Late permission leak')
    navigator.mediaDevices.getUserMedia = async ()=>{throw new DOMException('Denied','NotAllowedError')}
    const denied = await capture.start().catch(e=>e.message)
    check(denied?.includes('Allow camera')&&!capture.running,'Permission handling')
    navigator.mediaDevices.getUserMedia = async options=>{
      check(!options.audio,'Unexpected audio request')
      return canvas.captureStream(30)
    }
    await capture.start()
    const stream = camera.srcObject
    const smile = await until(r=>capture.body && capture.face && capture.fps && r.face.mouthSmileLeft>.8,'Face and pose inference')
    const fps = capture.fps
    check(Object.keys(smile.face).length===52,'Missing face channels')
    check(capture.calibrate(),'Neutral calibration')
    await until(r=>Math.abs(r.yaw)<.01 && r.face.mouthSmileLeft<.12,'Neutral correction')
    draw = ()=>ctx.drawImage(portrait,0,0,820,660,248,0,670,540)
    await until(r=>r.x < -45,'Mirrored torso translation')
    capture.mirror = false
    await until(r=>r.x > 45,'Unmirrored torso translation')
    capture.mirror = true
    draw = ()=>ctx.drawImage(hands,0,280,640,625,203,0,554,540)
    const wave = await until(r=>capture.hands && r.left.hand?.length===21 && r.right.hand?.length===21 && r.roll>.3,'Hand articulation and head roll')
    check(wave.left.hand.every(p=>Number.isFinite(p.x+p.y+p.z)),'Bad hand geometry')
    capture.enableHands = false
    check(!capture.hands && !capture.sample().left.hand,'Disable hands')
    capture.enableBody = false
    await until(r=>r.left.confidence<.02 && r.right.confidence<.02,'Disable body')
    draw = ()=>{}
    await until(r=>!capture.face && Math.abs(r.roll)<.01 && r.face.mouthPucker<.04,'Tracking loss')
    check(!capture.calibrate(),'Calibration with no face')
    capture.stop()
    clearInterval(paint)
    check(!capture.running && !camera.srcObject && stream.getTracks()[0].readyState==='ended','Camera cleanup')
    return {shapes:Object.keys(smile.face).length,faceFpsAtFirstMeasurement:fps,handPoints:wave.left.hand.length+wave.right.hand.length}
  })
  assert.deepEqual(errors,[])
  console.log('Capture checks passed',result)
} finally {
  await browser?.close()
  await server.close()
}
