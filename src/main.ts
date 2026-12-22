import {t,japanese,languageControls,hardware} from './i18n'
import {
  createElement, createIcons, Camera, Crosshair, EyeOff, Image as Landscape, Maximize,
  Minimize, Minus, Plus, Rotate3D, Scan, ScanFace, Settings, Smile, Upload, Video, VideoOff, X,
} from 'lucide'
import { Monitor } from './monitor'
import { isWeakIgpu, isSoftwareRenderer } from './gpu'
import { Capture } from './capture'
import { backgrounds, expressions, preview, Stage } from './stage'

const byId = <T extends HTMLElement = HTMLElement>(id:string)=>document.getElementById(id) as T
const input = (id:string)=>byId<HTMLInputElement>(id)
const button = (id:string)=>byId<HTMLButtonElement>(id)
const canvas = byId<HTMLCanvasElement>('stage')
const feed = byId<HTMLVideoElement>('feed')
const panel = byId('panel')
const device = byId<HTMLSelectElement>('device')
const start = button('start')
const moodNames = Object.keys(expressions)
createIcons({ icons:{Camera,Crosshair,EyeOff,Image:Landscape,Maximize,Minus,Plus,Rotate3D,Scan,ScanFace,Settings,Smile,Upload,Video,X}, nameAttr:'data-icon' })

let stage:Stage
let ready = false
let pending = false
let session = 0
let timer = 0
const capture = new Capture(feed,message=>{
  pending = false
  session++
  stopMic()
  document.body.classList.remove('clean')
  updateCamera()
  notify(message)
})

const monitor=new Monitor(capture)

function notify(message:string) {
  clearTimeout(timer)
  const toast = byId('toast')
  toast.hidden = false
  toast.dataset.message=message
  toast.textContent = t(message)
  timer = window.setTimeout(()=>toast.hidden=true,message.length>60?6000:2700)
}

const channels = Array.from(document.querySelectorAll<HTMLElement>('.channels span'))
function status() {
  const live = capture.running
  const face = capture.face
  const mode = pending?'starting':live?(face?'live':'search'):'off'
  const badge = byId('status')
  if (mode!==badge.dataset.mode) {
    badge.dataset.mode = mode
    badge.querySelector('span')!.textContent = t({starting:'Starting…',search:'Searching',live:'Tracking',off:'Camera off'}[mode])
  }
  const active = [face,capture.body,capture.hands]
  channels.forEach((el,i)=>{
    const enabled = i===0 || (capture.enableBody && (i===1 || capture.enableHands))
    el.classList.toggle('active',active[i])
    const state = t(!enabled?'Off':active[i]?'Tracking':live?'Searching':'Idle')
    el.title = state
    el.setAttribute('aria-label',el.textContent+' '+state)
  })
  button('calibrate').disabled = !face
  const perfTag = live ? ` · ${hardware(capture.backendSummary)}` + (capture.fps ? ` ${capture.fps} fps` : '') + (capture.faceLatencyMs ? ` (${capture.faceLatencyMs} ms)` : '') : ''
  byId('guidance').textContent = pending ? t('Starting tracker (trying GPU acceleration first)…')
    : !live ? t('Start the camera and frame your head, shoulders and hands.')
    : !face ? t('Face the camera and check the lighting.') + perfTag
    : japanese ? 'トラッキング中' + (capture.facePoints ? '・'+capture.facePoints+'点' : '') + perfTag + '。正面を向いて力を抜き、基準姿勢を設定してください。'
    : 'Tracking' + (capture.facePoints ? ' · ' + capture.facePoints + ' pts' : '') + perfTag + '. Look straight ahead and relax before calibrating.'
}

function updateCamera() {
  const on = pending || capture.running
  start.replaceChildren(createElement(on ? VideoOff : Video),document.createElement('span'))
  start.querySelector('span')!.textContent = t(pending?'Cancel':on?'Stop camera':'Start camera')
  start.classList.toggle('on',on)
  device.disabled = pending
  input('bind').disabled = input('rehearse').disabled = !ready || on
  byId('bind-help').textContent = t(on ? 'Stop the camera to use the pose previews.' : 'Use the A-pose for a still view or preview a wave and a weight shift.')
  monitor.refresh()
  input('hands').disabled = !capture.enableBody
  input('hands').checked = capture.enableBody && capture.enableHands
  status()
}

async function listCameras() {
  if (!navigator.mediaDevices?.enumerateDevices) return
  try {
    const cameras = (await navigator.mediaDevices.enumerateDevices()).filter(d=>d.kind==='videoinput' && d.deviceId)
    const selected = device.value
    device.replaceChildren(new Option(t('Default camera'),''))
    cameras.forEach((d,i)=>device.add(new Option(d.label || t('Camera')+' '+(i+1),d.deviceId)))
    if (cameras.some(d=>d.deviceId===selected)) device.value = selected
  } catch {
    // Some browsers allow capture while suppressing device enumeration.
  }
}
let micRequest=0
const mic=input('mic')
const voiceStatus=byId('voice-status')
const sounds=Array.from(document.querySelectorAll<HTMLButtonElement>('[data-sound]'))
function stopMic(){
  micRequest++
  stage?.voice.stop()
  mic.checked=false
  button('voice-cal').disabled=true
  for(const el of sounds)el.setAttribute('aria-pressed','false')
  voiceStatus.textContent=t('Tap a shape to preview. Tap again to release.')
}
mic.onchange=async()=>{
  if(!mic.checked)return stopMic()
  clearBindPose()
  const request=++micRequest
  voiceStatus.textContent=t('Allow microphone access for phoneme lip sync.')
  sounds.forEach(el=>el.setAttribute('aria-pressed','false'))
  try{
    stage.voice.setSpeakerPitch(Number(byId<HTMLSelectElement>('voice-pitch').value))
    await stage.voice.start(()=>{stopMic();notify('Microphone stopped. Check your input and retry.')})
    if(request===micRequest)button('voice-cal').disabled=false
  }catch(e){
    if(request===micRequest){
      stopMic()
      notify(e instanceof Error && e.name==='NotAllowedError'?'Allow microphone access in site settings.':'Microphone unavailable. Check your input and try again.')
    }
  }
}
byId<HTMLSelectElement>('voice-pitch').onchange=()=>{
  stage?.voice.setSpeakerPitch(Number(byId<HTMLSelectElement>('voice-pitch').value))
}
button('voice-cal').onclick=()=>{
  if(stage?.voice.calibrateRoom())notify('Room noise profile updated for cleaner lip sync.')
}
for(const el of sounds)el.onclick=()=>{
  clearBindPose()
  const sound=el.dataset.sound!
  stage.voice.preview=stage.voice.preview===sound?'':sound
  for(const item of sounds)item.setAttribute('aria-pressed',String(stage.voice.preview===item.dataset.sound))
}
function stopCamera() {
  stopMic()
  session++
  byId('toast').hidden = true
  capture.stop()
  pending = false
  updateCamera()
}
async function startCamera() {
  const token = ++session
  byId('toast').hidden = true
  clearBindPose()
  pending = true
  updateCamera()
  try {
    await capture.start(device.value || undefined)
    if (token===session) void listCameras()
  } catch (error) {
    if (token===session) notify(error instanceof Error ? error.message : 'Camera unavailable.')
  } finally {
    if (token===session) {
      pending = false
      updateCamera()
    }
  }
}
start.onclick = ()=>pending || capture.running ? stopCamera() : startCamera()
device.onchange = ()=>{if (capture.running) void startCamera()}
navigator.mediaDevices?.addEventListener('devicechange',listCameras)
window.addEventListener('pagehide',stopCamera)
button('calibrate').onclick = ()=>notify(capture.calibrate()?'Neutral pose saved for this session.':'Face the camera to calibrate.')

function toggle(id:string,update:(checked:boolean)=>void) {
  const el = input(id)
  const apply = ()=>{update(el.checked);updateCamera()}
  el.onchange = apply
  apply()
}
function slider(id:string,update:(value:number)=>void,suffix='%') {
  const el = input(id)
  const output = document.querySelector<HTMLOutputElement>('output[for="'+id+'"]')!
  const apply = ()=>{
    update(el.valueAsNumber)
    output.value = el.value+suffix
  }
  el.oninput = apply
  apply()
}
function setAngle(degrees:number) {
  input('angle').value = String(degrees)
  input('angle').dispatchEvent(new Event('input'))
}
function clearBindPose() {
  input('rehearse').checked = stage.rehearsing = false
  if (!input('bind').checked) return
  input('bind').checked = false
  stage.setBindPose(false)
}
function bindControls() {
  input('idle').checked = stage.idle
  toggle('body',v=>capture.enableBody=v)
  toggle('hands',v=>capture.enableHands=v)
  toggle('mirror',v=>capture.mirror=v)
  toggle('gpu',v=>{
    const changed=capture.preferGpu!==v
    capture.preferGpu=v
    if(changed&&capture.running)void startCamera()
  })
  toggle('preview',()=>{})
  toggle('idle',v=>stage.idle=v)
  input('bind').disabled = true
  input('bind').onchange = ()=>{
    if(input('bind').checked)stopMic()
    input('rehearse').checked = stage.rehearsing = false
    stage.setBindPose(input('bind').checked)
  }
  input('rehearse').onchange = ()=>{
    if(input('rehearse').checked)stopMic()
    input('bind').checked=false
    stage.setBindPose(false)
    stage.rehearsing=input('rehearse').checked
    if(stage.rehearsing)stage.rehearsalTime=0
  }
  slider('strength',v=>stage.strength=v/100)
  toggle('effects',v=>stage.effects=v)
  slider('sensitivity',v=>capture.sensitivity=v/100)
  slider('mouth',v=>capture.mouthRange=v/100)
  slider('mouth-width',v=>capture.mouthWidth=v/100)
  slider('smoothing',v=>capture.smoothing=v/100)
  slider('physics',v=>stage.physics=v/100)
  slider('angle',v=>{
    stage.orbit(v)
    document.querySelectorAll<HTMLElement>('[data-angle]').forEach(el=>{
      el.classList.toggle('selected',Number(el.dataset.angle)===v)
    })
  },'°')
  document.querySelectorAll<HTMLElement>('[data-angle]').forEach(el=>{
    el.onclick = ()=>setAngle(Number(el.dataset.angle))
  })
  button('center').onclick = ()=>{clearBindPose();stage.reset();setAngle(0)}
  button('in').onclick = ()=>stage.magnify(1.13)
  button('out').onclick = ()=>stage.magnify(1/1.13)
}

const titles:Record<string,string> = {
  expressions:'Expressions',background:'Background',settings:'Settings',tracking:'Tracking',orbit:'Orbit camera',
}
let opened = ''
const toggles = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-panel]'))
function openPanel(name='') {
  opened = name===opened ? '' : name
  if(opened!=='tracking'&&stage?.voice.preview){
    stage.voice.preview=''
    sounds.forEach(el=>el.setAttribute('aria-pressed','false'))
  }
  panel.hidden = !opened
  panel.querySelector('h2')!.textContent = t(titles[opened]??'')
  for (const id of Object.keys(titles)) byId(id).hidden = opened!==id
  for (const trigger of toggles) {
    const selected = trigger.dataset.panel===opened
    trigger.classList.toggle('selected',selected)
    trigger.setAttribute('aria-expanded',String(selected))
  }
  panel.scrollTop = 0
  if (opened==='settings') void listCameras()
}
for (const el of toggles) {
  el.setAttribute('aria-controls','panel')
  el.onclick = ()=>openPanel(el.dataset.panel)
}
openPanel()
button('close').onclick = ()=>{
  const back = toggles.find(el=>el.dataset.panel===opened)
  openPanel()
  back?.focus()
}
canvas.addEventListener('pointerdown',()=>{if (opened) openPanel()})

function mark(group:string,value:string) {
  byId(group).querySelectorAll('button').forEach(el=>{
    const active = el.value===value
    el.classList.toggle('selected',active)
    el.setAttribute('aria-pressed',String(active))
  })
}
function choose(group:string,value:string) {
  if (group==='moods') {
    clearBindPose()
    stage.expression = value
  }
  else stage.refresh(value)
  mark(group,value)
}
function tile(group:string,name:string,art:HTMLElement) {
  const el = document.createElement('button')
  el.value = name
  art.setAttribute('aria-hidden','true')
  el.append(art,t(name))
  el.onclick = ()=>choose(group,name)
  byId(group).append(el)
}
function populate() {
  moodNames.forEach(name=>tile('moods',name,preview(name,true)))
  backgrounds.forEach(name=>tile('scenes',name,preview(name,false)))
  mark('moods',stage.expression)
  mark('scenes',stage.scene)
}
input('import').onchange = async ()=>{
  const file = input('import').files?.[0]
  if (!file) return
  input('import').value=''
  if (!/^image\/(png|jpeg|webp)$/.test(file.type)) return notify('Choose a PNG, JPEG or WebP image.')
  const url = URL.createObjectURL(file)
  try {
    const image = new Image()
    image.src = url
    await image.decode()
    stage.refresh('Custom',image)
    byId('scenes').querySelector('[value=Custom]')?.remove()
    tile('scenes','Custom',image)
    mark('scenes','Custom')
  } catch {
    notify('The background could not be read. Try another image.')
  } finally { URL.revokeObjectURL(url) }
}

let snapshotPending = false
button('photo').onclick = ()=>{ snapshotPending = true }
function saveSnapshot() {
  snapshotPending = false
  stage.snapshot().toBlob(blob=>{
    if (!blob) return notify('Snapshot unavailable. Please try again.')
    const link = document.createElement('a')
    link.download = 'Mimi-'+new Date().toISOString().slice(0,19).replaceAll(':','-')+'.png'
    link.href = URL.createObjectURL(blob)
    link.click()
    window.setTimeout(()=>URL.revokeObjectURL(link.href),10000)
    notify('Snapshot download started')
  })
}
button('expand').hidden = !document.fullscreenEnabled
button('expand').onclick = async ()=>{
  try {
    if (document.fullscreenElement) await document.exitFullscreen()
    else await document.documentElement.requestFullscreen()
  } catch { notify('Fullscreen unavailable in this window.') }
}
document.addEventListener('fullscreenchange',()=>{
  const el = button('expand')
  el.replaceChildren(createElement(document.fullscreenElement?Minimize:Maximize))
  fullscreenLabel(el)
})
function hideControls() {
  openPanel()
  document.body.classList.toggle('clean')
}
button('hide').onclick = hideControls
let lastTap = -Infinity
canvas.addEventListener('pointerup',e=>{
  const now = performance.now()
  if (now-lastTap<330 && document.body.classList.contains('clean')) hideControls()
  lastTap = now
})
window.addEventListener('keydown',e=>{
  if (!ready || e.repeat || e.metaKey || e.ctrlKey || e.altKey || e.target instanceof HTMLSelectElement) return
  const key = e.key.toLowerCase()
  if (key==='escape') {
    if (document.body.classList.contains('clean')) hideControls()
    else if (opened) button('close').click()
  }
  if (key==='h') hideControls()
  if (key==='f') button('expand').click()
  if (key==='s') button('photo').click()
  if (/^[1-9]$/.test(key)) choose('moods',moodNames[Number(key)-1])
  if (key==='0') button('center').click()
  if (key==='+' || key==='=') button('in').click()
  if (key==='-') button('out').click()
})

async function launch() {
  stage = new Stage(canvas)
  bindControls()
  await stage.load()
  populate()
  ready = true
  updateCamera()
  start.disabled = button('photo').disabled = button('whole').disabled = false
  const whole=button('whole')
  whole.onclick=()=>{
    clearBindPose()
    stage.fullView=!stage.fullView
    stage.reset()
    setAngle(0)
    whole.setAttribute('aria-pressed',String(stage.fullView))
    whole.textContent=t(stage.fullView?'Portrait':'Full model')
    if(stage.fullView && opened!=='orbit')openPanel('orbit')
    else if(!stage.fullView && opened==='orbit')openPanel()
  }
  let last = performance.now(), lastStatus = 0, time = 0
  let slowSince = 0, nextDraw = 0, emaDrawMs = 8
  // Leave room for landmark inference on integrated graphics. Poll the
  // preceding draw without blocking the camera worker or queuing stale poses.
  const gl=stage.avatar.renderer.getContext() as WebGL2RenderingContext
  let fence:WebGLSync|null=null, fencedAt=0
  function draw(now:number) {
    const pace=capture.running && (isWeakIgpu(capture.renderer)||isSoftwareRenderer(capture.renderer))
    if(fence){
      if(pace && now-fencedAt<120 && gl.clientWaitSync(fence,0,0)===gl.TIMEOUT_EXPIRED){
        requestAnimationFrame(draw)
        return
      }
      gl.deleteSync(fence)
      fence=null
    }
    // Only throttle rendering to 30 fps when actual WebGL render time is overloaded (>24 ms for >1 s),
    // never just because CPU tracking runs at 7-9 fps!
    if (emaDrawMs > 24) {
      slowSince ||= now
      if (now-slowSince>1000 && !nextDraw) nextDraw = now
    } else { slowSince = 0; nextDraw = 0 }
    if (nextDraw) {
      if (now+2<nextDraw) {
        requestAnimationFrame(draw)
        return
      }
      nextDraw = Math.max(nextDraw+1000/30,now+16)
    }
    const dt = Math.min(.08,Math.max(.001,(now-last)/1000))
    last = now
    time += dt
    const tDraw0 = performance.now()
    stage.draw(time,dt,capture)
    if(pace){
      fence=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0)
      fencedAt=now
      gl.flush()
    }
    emaDrawMs = emaDrawMs * 0.85 + (performance.now() - tDraw0) * 0.15
    if (snapshotPending) saveSnapshot()
    const audio=stage.voice
    if(audio.preview||audio.active||!mic.checked){
      const message=voiceMessage()
      if(voiceStatus.textContent!==message)voiceStatus.textContent=message
      byId('whole').parentElement!.classList.toggle('listening',audio.active)
    }
    if (now-lastStatus>220 && capture.running) {
      status()
      lastStatus = now
    }
    requestAnimationFrame(draw)
  }
  draw(performance.now())
  byId('loading').hidden = true
}
function fullscreenLabel(el:HTMLElement){
  const label=document.fullscreenElement?'Exit fullscreen':'Fullscreen'
  el.setAttribute('aria-label',t(label))
  el.title=t(label+' (F)')
}
function voiceMessage(){
  const audio=stage?.voice
  if(audio?.preview)return t('Preview')+' · '+t(audio.label)+' · '+t('Tap again to release')
  if(audio?.active)return t('Mic on')+' · '+t(audio.label)
  if(mic.checked)return t('Allow microphone access for phoneme lip sync.')
  return t('Tap a shape to preview. Tap again to release.')
}
languageControls(()=>{
  for(const el of document.querySelectorAll<HTMLButtonElement>('#moods button,#scenes button')){
    el.lastChild!.nodeValue=t(el.value)
  }
  panel.querySelector('h2')!.textContent=t(titles[opened]??'')
  button('whole').textContent=t(stage?.fullView?'Portrait':'Full model')
  fullscreenLabel(button('expand'))
  delete byId('status').dataset.mode
  voiceStatus.textContent=voiceMessage()
  const toast=byId('toast')
  if(toast.dataset.message)toast.textContent=t(toast.dataset.message)
  const retry=byId('loading').querySelector('button')
  if(retry){
    retry.textContent=t('Try again')
    byId('loading').firstChild!.nodeValue=t('Mimi could not load. Check WebGL 2 and hardware acceleration.')
  }
  if(device.options[0])device.options[0].textContent=t('Default camera')
  if(opened==='settings')void listCameras()
  updateCamera()
})
launch().catch(error=>{
  console.error(error)
  const retry = document.createElement('button')
  retry.className='action'
  retry.textContent=t('Try again')
  retry.onclick=()=>location.reload()
  byId('loading').replaceChildren(t('Mimi could not load. Check WebGL 2 and hardware acceleration.'),retry)
})
