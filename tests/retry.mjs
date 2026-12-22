import {createServer} from 'vite'
import {chromium} from 'playwright'
import {files} from './fixtures.mjs'
import assert from 'node:assert/strict'
const args=['--use-fake-device-for-media-stream','--enable-unsafe-swiftshader']
const browser=await chromium.launch({channel:'chrome',args}).catch(()=>chromium.launch({args}))
const server=await createServer({server:{host:'127.0.0.1',port:0,hmr:false}})
await server.listen()
try{
for(const permanent of [false,true]){
 const p=await browser.newPage()
 const errors=[]
 let requests=0
 p.on('console',m=>{if(m.text().includes('Tracking worker'))errors.push(m.text())})
 await p.route('**/testcamera',route=>route.fulfill({contentType:'text/html',body:'<video muted autoplay></video>'}))
 await p.route('**/sample.jpg',route=>route.fulfill({contentType:'image/jpeg',body:files.get('portrait.jpg')}))
 await p.route('**/landmarks.worker.ts?*',route=>{
   requests++
   return permanent||requests===1?route.fulfill({status:504,body:''}):route.continue()
 })
 await p.goto(server.resolvedUrls.local[0]+'testcamera')
 const result=await p.evaluate(async()=>{
   const {Capture}=await import('/src/capture.ts')
   let calls=0,error='',stream
   const camera=document.querySelector('video')
   navigator.mediaDevices.getUserMedia=async()=>{
     calls++
     const c=document.createElement('canvas')
     c.width=960;c.height=540
     const ctx=c.getContext('2d')
     const pic=new Image()
     pic.src='/sample.jpg'
     await pic.decode()
     stream=c.captureStream(30)
     const interval=setInterval(()=>{
       if(stream.getTracks()[0].readyState==='ended')return clearInterval(interval)
       ctx.drawImage(pic,0,0,820,660,145,0,670,540)
     },35)
     return stream
   }
   const capture=new Capture(camera,m=>error=m)
   try{
     await capture.start()
     for(let j=0;j<200&&!capture.face;j++)await new Promise(r=>setTimeout(r,60))
   }catch(e){error=e.message}
   const sample={error,calls,face:capture.face,live:capture.running,stopped:stream.getTracks()[0].readyState==='ended'}
   capture.stop()
   return {...sample,ended:stream.getTracks()[0].readyState}
 })
 console.log({permanent,requests,...result})
 assert.equal(result.calls,1)
 assert.equal(result.ended,'ended')
 if(permanent){
   assert.match(result.error,/Could not load the (face|body|hands) tracker/)
   assert(result.stopped&&!result.live&&requests<=6)
 }else{
   assert.equal(result.error,'')
   assert.equal(requests,4)
   assert(result.face&&result.live&&!result.stopped)
 }
 await p.close()
}
}finally{await browser.close();await server.close()}
