// Optional integrated rehearsal. All rendering and inference run in the app.
// Only the browser's camera source is replaced with a known canvas stream.
import assert from 'node:assert/strict'
import {readFile,mkdtemp,rm} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {spawnSync} from 'node:child_process'
import {chromium} from 'playwright'
import {createServer,preview} from 'vite'
import {files} from './fixtures.mjs'

const production = process.argv.includes('--production')
const server = production ? await preview({
  preview:{host:'127.0.0.1',port:0},
  build:{outDir:process.env.MIMI_DIST || 'dist'},
}) : await createServer({
  server:{host:'127.0.0.1',port:0,hmr:false},
  cacheDir:'node_modules/.vite-performance',
})
let browser
const handsVisible = process.argv.includes('--hands')
const cameraFile=process.argv.includes('--camera-file')
let folder
try {
  if (!production) await server.listen()
  const args = ['--enable-gpu','--enable-unsafe-swiftshader','--use-fake-device-for-media-stream']
  // Exercise Chrome's video capture pipeline independently of canvas
  // invalidation and GPU scheduling. Never use a physical camera in tests.
  if(cameraFile) {
    folder=await mkdtemp(join(tmpdir(),'mimi-test-'))
    const video=join(folder,'input.y4m')
    const crop=handsVisible?'crop=640:624:0:280,scale=554:540':'crop=820:660:0:0,scale=670:540'
    const proc=spawnSync('ffmpeg',['-loglevel','error','-loop','1','-framerate','30','-i','pipe:0',
      '-vf',crop+",pad=960:540:(ow-iw)/2:0:color=0x303038,crop=860:540:'50+50*sin(t*PI)':0,pad=960:540:50:0:color=0x303038",
      '-pix_fmt','yuv420p','-frames:v','60',video],{input:files.get(handsVisible?'woman_hands.jpg':'portrait.jpg')})
    assert.equal(proc.status,0,proc.error?.message||proc.stderr.toString())
    args.push('--use-fake-ui-for-media-stream','--use-file-for-fake-video-capture='+video)
  }
  if (process.platform==='linux' && process.env.DISPLAY) args.push('--use-angle=gl')
  browser = await chromium.launch({channel:'chrome',args}).catch(()=>chromium.launch({args}))
  const page = await browser.newPage({viewport:{width:1280,height:720}})
  const errors = []
  page.on('pageerror',e=>errors.push(e.message))
  await page.route('**/test-portrait.jpg',r=>r.fulfill({
    contentType:'image/jpeg',body:files.get(handsVisible?'woman_hands.jpg':'portrait.jpg'),
  }))
  await page.addInitScript(({handsVisible,cameraFile})=>{
    const sample = window.sample = {received:{face:0,body:0,hands:0},infer:{face:[],body:[],hands:[]},backends:{},poseModel:'',source:0,draw:0,latency:[],measuring:false}
    // The default sky is composited once per actual rendered stage frame.
    const paint = CanvasRenderingContext2D.prototype.drawImage
    CanvasRenderingContext2D.prototype.drawImage = function(...args) {
      if (this.canvas.id==='sky') sample.draw++
      return paint.apply(this,args)
    }
    const send = Worker.prototype.postMessage
    Worker.prototype.postMessage = function(data,...rest) {
      if (data.frame) this.sampleTime = data.time
      if (data.channel && data.base) this.addEventListener('message',e=>{
        if (e.data?.backend) sample.backends[data.channel]=e.data.backend
        if (e.data?.poseModel) sample.poseModel=e.data.poseModel
        if(data.channel==='face' && e.data?.result && sample.measuring)
          sample.latency.push(performance.now()-(e.data.frameTime ?? this.sampleTime))
        if ('inferMs' in (e.data||{})) sample.infer[data.channel]?.push(e.data.inferMs)
        if ('result' in e.data) sample.received[data.channel]++
      })
      return send.call(this,data,...rest)
    }
    if(cameraFile)return
    navigator.mediaDevices.getUserMedia = async ()=>{
      const canvas = document.createElement('canvas')
      canvas.width=960
      canvas.height=540
      const ctx=canvas.getContext('2d')
      const image=new Image()
      image.src='/test-portrait.jpg'
      await image.decode()
      const stream=canvas.captureStream(30)
      const draw=setInterval(()=>{
        if (stream.getTracks()[0].readyState==='ended') return clearInterval(draw)
        ctx.fillStyle='#303038'
        ctx.fillRect(0,0,960,540)
        const drift = Math.sin(performance.now()*.002)*50
        if (handsVisible) ctx.drawImage(image,0,280,640,625,203+drift,0,554,540)
        else ctx.drawImage(image,0,0,820,660,145+drift,0,670,540)
        sample.source++
      },1000/30)
      return stream
    }
  },{handsVisible,cameraFile})
  const models=[]
  page.on('response',r=>{
    const path=new URL(r.url()).pathname
    if(path.endsWith('.glb'))models.push([path,r.ok()])
  })
  await page.goto(server.resolvedUrls.local[0])
  await page.waitForSelector('#start:enabled',{timeout:45000})
  assert.deepEqual(models,[['/Mimi.glb',true]])
  await page.evaluate(()=>{
    document.querySelector('#rotate').click()
    document.querySelector('#bind').click()
    document.querySelector('#start').click()
  })
  await page.waitForSelector('#status[data-mode=live]',{timeout:30000})
  await page.waitForTimeout(1600)
  const report=await page.evaluate(async()=>{
    const gl=document.querySelector('#stage').getContext('webgl2')
    const ext=gl.getExtension('WEBGL_debug_renderer_info')
    const renderer=ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)
    const sample=window.sample
    const initial={...sample.received}, startSource=sample.source, start=performance.now()
    const initialDraw=sample.draw
    sample.measuring=true
    await new Promise(resolve=>{
      const frame=()=>{
        if (performance.now()-start<5000) requestAnimationFrame(frame)
        else resolve()
      }
      requestAnimationFrame(frame)
    })
    const seconds=(performance.now()-start)/1000
    const rate=count=>Math.round(10*count/seconds)/10
    const inferenceHz=Object.fromEntries(Object.keys(initial).map(channel=>[channel,rate(sample.received[channel]-initial[channel])]))
    const bind=document.querySelector('#bind')
    const poseCleared=bind.disabled && !bind.checked
    const ms=sample.latency.sort((a,b)=>a-b)
    const quantile=(arr,q)=>arr.length?Math.round(arr[Math.floor(arr.length*q)]):null
    const faceProcessingMs={valid:ms.length,median:quantile(ms,.5),p95:quantile(ms,.95)}
    const inferMs=Object.fromEntries(Object.entries(sample.infer).map(([ch,a])=>{
      const s=[...a].sort((x,y)=>x-y)
      return [ch,{n:s.length,p50:quantile(s,.5),p95:quantile(s,.95)}]
    }))
    return {renderer,backends:sample.backends,poseModel:sample.poseModel,faceProcessingMs,inferMs,drawHz:rate(sample.draw-initialDraw),sourcePaintHz:rate(sample.source-startSource),inferenceHz,poseCleared}
  })
  if(cameraFile)delete report.sourcePaintHz
  console.log('1280 × 720 studio, 960 × 540 synthetic source',{handsVisible,cameraFile,...report})
  assert(report.faceProcessingMs.valid>0,'No successful face result')
  assert(report.poseCleared,'Camera did not release the A-pose')
  assert(report.drawHz>0 && Object.values(report.inferenceHz).every(n=>n>0),'A worker or rendering stalled')
  if (production) await checkControls(page)
  else await page.evaluate(()=>document.querySelector('#start').click())
  assert.deepEqual(errors,[])
} finally {
  await browser?.close()
  if(folder)await rm(folder,{recursive:true,force:true})
  if (server.close) await server.close()
  else server.httpServer.close()
}

async function checkControls(page) {
  const input = await page.evaluateHandle(()=>document.querySelector('#feed').srcObject)
  await page.click('[data-lang=ja]')
  assert.equal(await page.innerText('#start'),'カメラ停止')
  await page.click('[data-lang=en]')
  assert.equal(await page.innerText('#start'),'Stop camera')
  assert(await page.evaluate(stream=>stream.active && stream===document.querySelector('#feed').srcObject,input))
  await input.dispose()
  await page.click('nav [data-panel=tracking]')
  await page.click('#body')
  assert(await page.isDisabled('#hands') && !await page.isChecked('#hands'))
  await page.click('#body')
  assert(await page.isEnabled('#hands') && await page.isChecked('#hands'))
  await page.click('#calibrate')
  await page.click('[data-panel=settings]')
  await page.click('#preview')
  assert(!await page.isVisible('#feed'))
  await page.click('#preview')
  assert(await page.isVisible('#feed'))
  await page.click('#mirror')
  assert.equal(await page.evaluate(()=>document.querySelector('#feed').style.transform),'')
  await page.click('#hide')
  assert(await page.isVisible('#sky') && !await page.isVisible('#feed'))
  await page.keyboard.press('h')
  await page.click('[data-panel=background]')
  await page.setInputFiles('#import',{name:'custom.jpg',mimeType:'image/jpeg',buffer:files.get('portrait.jpg')})
  await page.waitForSelector('[value=Custom][aria-pressed=true]')
  await page.click('[value=Twilight]')
  await page.click('[value=Custom]')
  await page.click('[value=Transparent]')
  const download=page.waitForEvent('download')
  await page.click('#photo')
  const png=await readFile(await (await download).path())
  if(process.env.MIMI_SNAPSHOT) await (await import("node:fs/promises")).writeFile(process.env.MIMI_SNAPSHOT,png)
  const alpha=await page.evaluate(async src=>{
    const image=new Image()
    image.src=src
    await image.decode()
    const canvas=document.createElement('canvas')
    canvas.width=image.width
    canvas.height=image.height
    const ctx=canvas.getContext('2d',{willReadFrequently:true})
    ctx.drawImage(image,0,0)
    // A moving head can put the exact centre pixel between the neck and hair.
    const data=ctx.getImageData(0,0,image.width,image.height).data
    let clear=0,solid=0
    for(let i=3;i<data.length;i+=4){
      if(data[i]===0)clear++
      if(data[i]===255)solid++
    }
    return {clear:4*clear/data.length,solid:4*solid/data.length}
  },'data:image/png;base64,'+png.toString('base64'))
  console.log('Snapshot area fractions',alpha)
  assert(alpha.clear>.20 && alpha.solid>.08,'PNG should contain the model and a transparent background')
  await page.click('#start')
  assert(!await page.isVisible('#feed'))
  await page.click('[data-panel=expressions]')
  await page.keyboard.press('3')
  assert(await page.isVisible('[value=Wink][aria-pressed=true]'))
  await page.click('#rotate')
  await page.click('#rehearse')
  assert(await page.isChecked('#rehearse'))
  await page.click('[data-angle="90"]')
  await page.waitForTimeout(360)
  await page.click('#bind')
  assert(!await page.isChecked('#rehearse'))
  await page.click('[data-angle="180"]')
  await page.click('#center')
  assert(!await page.isChecked('#bind'))
  assert.equal(await page.inputValue('#angle'),'0')
  if (await page.isVisible('#expand')) {
    await page.keyboard.press('f')
    await page.waitForFunction(()=>document.fullscreenElement!==null)
    await page.keyboard.press('f')
    await page.waitForFunction(()=>!document.fullscreenElement)
  }
  console.log('Production controls and transparent snapshot passed')
}
