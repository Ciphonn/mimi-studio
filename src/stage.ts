import {studioModel} from './model'
import {Voice} from './voice'
import {softScale} from './filters'
import {liveDetail} from './live-detail'
import {styleSpeech} from './face-fit'
import {Avatar} from './avatar'
import {restRig, type Rig} from './rig'
import type {Capture} from './capture'

import {expressions,Performance} from './performance'
export {expressions}
function pair(key:string,value:number){return {[key+'Left']:value,[key+'Right']:value}}
export const backgrounds=['Twilight','Midnight','Peach','Lilac','Green','Transparent']
const limit=(n:number,min:number,max:number)=>Math.min(max,Math.max(min,n))
const sky=new Image()
sky.src='/twilight.png'
function renderBackground(c:CanvasRenderingContext2D,name:string,custom?:HTMLImageElement){
  const {width:w,height:h}=c.canvas
  c.clearRect(0,0,w,h)
  if(name==='Transparent')return
  const image=name==='Custom'?custom:name==='Twilight'?sky:null
  if(image?.naturalWidth){
    const s=Math.max(w/image.naturalWidth,h/image.naturalHeight)
    const dw=s*image.naturalWidth,dh=s*image.naturalHeight
    c.drawImage(image,(w-dw)/2,(h-dh)/2,dw,dh)
    return
  }
  if(name==='Green'){c.fillStyle='#00ff00'}
  else{
    const g=c.createLinearGradient(0,0,w*.22,h)
    const stops=name==='Midnight'?['#181537','#4b408e','#ba76ac']:name==='Peach'?['#ffb6c5','#ffd4c7','#ffecbf']:['#aa93f0','#dcc1fe','#fccfee']
    stops.forEach((v,i)=>g.addColorStop(i/2,v));c.fillStyle=g
  }
  c.fillRect(0,0,w,h)
}
function sparkle(c:CanvasRenderingContext2D,t:number,name:string){
  if(name!=='Twilight' && name!=='Midnight')return
  const {width:w,height:h}=c.canvas
  const size=Math.min(w,h)/850
  c.save()
  c.fillStyle='#fffefa'
  for(let i=0;i<(name==='Twilight'?38:154);i++){
    const x=(.033+i*.618034)%1*w,y=((i*.71215+.15)%1)*h+size*7*Math.sin(t*.55+i)
    const pulse=.5+.5*Math.sin(t*(.8+(i%3)*.32)+i*3.43)
    const r=(i%5===0?4.5:1.9)*size*(.56+pulse)
    c.globalAlpha=.16+.67*pulse
    c.beginPath()
    if(i%5===0){
      c.moveTo(x-r,y)
      c.quadraticCurveTo(x,y,x,y-r*1.55)
      c.quadraticCurveTo(x,y,x+r,y)
      c.quadraticCurveTo(x,y,x,y+r*1.55)
      c.quadraticCurveTo(x,y,x-r,y)
    }else c.arc(x,y,r,0,Math.PI*2)
    c.fill()
  }
  c.restore()
}
const tiles=new Map<string,HTMLCanvasElement>()
export function preview(name:string,avatar:boolean){
  const el=document.createElement('canvas')
  el.width=180;el.height=avatar?180:136
  const c=el.getContext('2d')!
  if(avatar){
    tiles.set(name,el)
    if(tileCache.has(name))c.drawImage(tileCache.get(name)!,0,0)
  }else if(name==='Transparent'){
    for(let i=0;i<15;i++)for(let j=0;j<12;j++){
      c.fillStyle=(i+j)%2?'#fff':'#d9d1e1';c.fillRect(i*12,j*12,12,12)
    }
  }else {
    const update=()=>{renderBackground(c,name); sparkle(c,0,name)}
    update()
    if(name==='Twilight')sky.addEventListener('load',update)
  }
  return el
}

const tileCache=new Map<string,HTMLCanvasElement>()
export class Stage {
  canvas:HTMLCanvasElement
  ctx:CanvasRenderingContext2D
  skyLayer=document.createElement("canvas")
  backdrop=document.createElement('canvas')
  avatar:Avatar
  idle=!matchMedia('(prefers-reduced-motion: reduce)').matches
  expression='Natural'
  scene='Twilight'
  rehearsing=false; rehearsalTime=0
  physics=1
  zoom=1; x=0; y=0
  private performance=new Performance()
  strength=1; effects=true
  private custom?:HTMLImageElement
  private mouseX=0;private mouseY=0;private lookAt=0
  private lookX=0;private lookY=0
  private pointers=new Map<number,{x:number;y:number}>()
  constructor(canvas:HTMLCanvasElement){
    this.canvas=canvas
    this.avatar=new Avatar(canvas)
    this.ctx=this.skyLayer.getContext('2d')!
    this.skyLayer.id='sky'
    this.skyLayer.style.cssText='position:fixed;inset:0;width:100%;height:100%;pointer-events:none'
    canvas.before(this.skyLayer)
    this.resize()
    sky.addEventListener('load',()=>this.refresh())
    window.addEventListener('resize',()=>this.resize())
    canvas.onwheel=e=>{e.preventDefault();this.magnify(Math.exp(-.001*e.deltaY))}
    canvas.onpointerdown=e=>{
      canvas.setPointerCapture(e.pointerId)
      this.pointers.set(e.pointerId,{x:e.clientX,y:e.clientY})
    }
    canvas.onlostpointercapture=e=>this.pointers.delete(e.pointerId)
    canvas.onpointermove=e=>{
      const p=this.pointers.get(e.pointerId)
      if(p){
        if(this.pointers.size===1){
          this.x=limit(this.x+(e.clientX-p.x)/innerWidth,-.46,.46)
          this.y=limit(this.y+(e.clientY-p.y)/innerHeight,-.43,.56)
        }else{
          const q=[...this.pointers.values()].find(j=>j!==p)!
          this.magnify(Math.hypot(q.x-e.clientX,q.y-e.clientY)/Math.max(1,Math.hypot(q.x-p.x,q.y-p.y)))
        }
        p.x=e.clientX;p.y=e.clientY
      }else{
        this.mouseX=limit(e.clientX/innerWidth*2-1,-1,1)
        this.mouseY=limit(e.clientY/innerHeight*2-.9,-1,1)
        this.lookAt=performance.now()
      }
    }
    canvas.onpointerleave=()=>{this.lookAt=-10000}
  }
  private detail?:(active:boolean)=>void
  async load(){
    const url=await studioModel()
    try { await this.avatar.load(url) } finally { if(url.startsWith('blob:'))URL.revokeObjectURL(url) }
    this.detail=await liveDetail(this.avatar.scene).catch(()=>undefined)
    const a=this.avatar
    a.setView(180,180,26,.5,.54)
    for(const [name,face] of Object.entries(expressions)){
      const preview={...face}
      new Performance().finish(preview,0)
      a.draw({...restRig(),face:preview},0,0,0)
      const cell=tiles.get(name)??document.createElement('canvas')
      cell.width=cell.height=180
      cell.getContext('2d')!.drawImage(this.canvas,0,0)
      tileCache.set(name,cell)
    }
    this.resize()
  }
  private framing?:{x:number;y:number;zoom:number}
  setBindPose(on:boolean){
    if(on===this.avatar.bindPose)return
    if(on){
      this.framing={x:this.x,y:this.y,zoom:this.zoom}
      this.x=this.y=0;this.zoom=1
    }else if(this.framing){
      Object.assign(this,this.framing)
      this.framing=undefined
    }
    this.avatar.setBindPose(on)
  }
  voice=new Voice()
  fullView=false
  orbit(degrees:number){this.avatar.yaw=degrees*Math.PI/180}
  snapshot(){
    const c=document.createElement('canvas')
    c.width=this.canvas.width;c.height=this.canvas.height
    const g=c.getContext('2d')!
    g.drawImage(this.skyLayer,0,0)
    this.avatar.renderer.render(this.avatar.scene,this.avatar.camera)
    g.drawImage(this.canvas,0,0)
    return c
  }
  magnify(ratio:number){this.zoom=limit(this.zoom*ratio,this.avatar.bindPose?.73:.32,this.avatar.bindPose?4:2.25)}
  reset(){this.x=this.y=0;this.zoom=1;this.orbit(0)}
  private resize(){
    const dpr=Math.min(2,window.devicePixelRatio)
    this.skyLayer.width=this.backdrop.width=Math.round(innerWidth*dpr)
    this.skyLayer.height=this.backdrop.height=Math.round(innerHeight*dpr)
    this.refresh()
  }
  refresh(scene=this.scene,custom?:HTMLImageElement){
    if(custom)this.custom=custom
    this.scene=scene
    document.body.classList.toggle('check',scene==='Transparent')
    document.body.classList.toggle('dark',!['Twilight','Midnight'].includes(scene))
    renderBackground(this.backdrop.getContext('2d')!,scene,this.custom)
  }
  draw(time:number,dt:number,camera:Capture){
    this.detail?.(camera.running)
    const c=this.ctx,w=this.skyLayer.width,h=this.skyLayer.height
    if(this.scene==='Transparent')c.clearRect(0,0,w,h)
    else c.drawImage(this.backdrop,0,0)
    const t=this.idle?time:0
    sparkle(c,t,this.scene)
    if(this.avatar.bindPose){
      const span=Math.max(192*h/Math.max(h-198, h*.65),90*h/w)/this.zoom
      this.avatar.setView(w,h,span,.5+this.x,.5-68/span-15/h+this.y)
      this.avatar.draw(restRig(),0,dt,0)
      return
    }
    if(this.rehearsing&&!camera.running&&!this.voice.active){
      this.rehearsalTime+=dt
      const span=Math.max(188*h/Math.max(h-198,h*.65),110*h/w)/this.zoom
      this.avatar.setView(w,h,span,.5+this.x,.5-68/span-15/h+this.y)
      this.avatar.draw(rehearse(this.rehearsalTime),this.rehearsalTime,dt,this.physics)
      return
    }
    const r=camera.running?camera.sample():restRig()
    // Keep the manual layer out of the tracker's running filter.
    const rig={...r,face:{...r.face}}
    if(!camera.running&&this.idle&&!this.voice.preview){
      const follow=limit(2.9-(performance.now()-this.lookAt)/1000,0,1)
      const ease=1-Math.exp(-dt*6)
      this.lookX+=(follow*this.mouseX-this.lookX)*ease
      this.lookY+=(follow*this.mouseY-this.lookY)*ease
      rig.yaw=Math.sin(t*.74)*.013+this.lookX*.096
      rig.pitch=Math.sin(t*1.7)*.009+this.lookY*.048
      rig.roll=.012*Math.sin(t*.84)+.006*Math.sin(t*1.32)
      rig.lean=.006*Math.cos(t*.82)
      rig.gazeX=.66*this.lookX+.1*Math.sin(t*.95)
      rig.gazeY=.61*this.lookY+.05*Math.sin(t*1.01)
      rig.y=4.5*Math.sin(t*1.92)
      const a=Math.abs(t%8.7-3.58), b=Math.abs(t%8.7-7.88)
      const blink=limit(1.35-Math.min(a,b)*11.7,0,1)
      rig.face={...pair('eyeBlink',blink),...pair('mouthSmile',.16+.095*Math.sin(t*1.7)),browOuterUpLeft:.12+.1*Math.sin(t*1.22)}
    }
    // Run camera mouth styling ONLY when voice phoneme lip sync is off so emotions stay clean.
    if((camera.running)&&!this.voice.active&&!this.voice.preview)styleSpeech(rig.face,camera.mouthRange)
    if(camera.running)this.performance.track(rig.face)
    this.performance.layer(rig.face,this.expression,this.strength,dt)
    this.voice.apply(rig.face,dt,camera.mouthRange,rig.lips)
    this.performance.finish(rig.face,dt,this.effects,
      this.voice.preview ? undefined : rig.lips,camera.mouthRange,camera.mouthWidth)
    // Single softScale pass (retarget emits raw clamped ratio). Keep full headroom in both portrait & fullView!
    const rawZ=rig.z??1
    const zScale=camera.running?softScale(rawZ,this.fullView?.42:.48,this.fullView?1.52:1.45):1
    const baseSpan=this.fullView?Math.max(192*h/Math.max(h-198,h*.65),90*h/w)/this.zoom:(w/h<.8?Math.min(104,63*h/w):65)/this.zoom
    const span=baseSpan/zScale
    // Portrait: guarantee top >= 30 cm above origin (hat+beret clear).
    // FullView: anchor near boots at default/far zoom, rise cleanly toward head as user walks close so beret never clips!
    const portraitCy=limit(30/span,.145,.72)+(w/h<.8?.05:0)
    const footAnchor=.5-68/baseSpan-15/h
    const closeBias=limit((zScale-1)/.52,0,1)
    const fullCy=limit(Math.max(footAnchor*(1-closeBias)+.38*closeBias,30/span),.32,.92)
    const finalCy=this.fullView?fullCy:portraitCy
    this.avatar.setView(w,h,span,.5+this.x,finalCy+this.y)
    this.avatar.draw(rig,t,dt,this.physics)
  }
}

// A repeatable input for inspecting the live solver from any camera angle.
// No animation frames or vertex positions are stored in the app.
function rehearse(time:number):Rig{
  const t=time%9,r=restRig(),{sin,cos,PI}=Math
  const ease=(a:number,b:number,x:number)=>{
    const f=Math.max(0,Math.min(1,(x-a)/(b-a)))
    return f*f*(3-2*f)
  }
  const phase=2*PI*(t-4)/5
  const weight=ease(4,4.7,t)*ease(8.7,8,t)
  const lift=ease(.3,1.24,t)*ease(3.96,3.09,t)
  const swing=sin((t-1.3)*8)*ease(1.14,1.62,t)*ease(3.18,2.69,t)
  const blink=Math.max(...[.34,3.84,6.24].map(c=>ease(.138,.026,Math.abs(t-c))))
  r.roll=.16*lift+.29*sin(phase*1.5)*weight
  r.yaw=-.19*lift+.48*sin(phase*1.5+.4)*weight
  r.pitch=.17*cos(phase*2.3)*weight
  r.lean=.27*sin(phase*1.5)*weight
  r.turn=.44*sin(phase)*weight
  r.x=112*sin(phase)*weight
  r.y=43*(1-cos(2*phase))*weight
  r.face={...pair('eyeBlink',blink),...pair('mouthSmile',.2+.54*lift),jawOpen:.43*lift,
    eyeBlinkRight:Math.max(blink,ease(.33,.12,Math.abs(t-2.32)))}
  const a=.27*swing
  const points=[[0,0],[23,-20],[43,-39],[57,-61],[67,-75],[28,-77],[36,-111],[40,-133],[44,-151],
    [0,-84],[0,-121],[0,-145],[0,-166],[-20,-78],[-26,-112],[-30,-134],[-33,-152],[-39,-71],[-49,-98],[-55,-116],[-60,-131]]
  r.left={elbow:{x:-74-131*lift,y:285-143*lift,z:-135*lift},
    wrist:{x:-55-(84+53*swing)*lift,y:522-625*lift,z:-46-124*lift-149*sin(PI*lift)},
    hand:points.map(([x,y])=>({x:x*cos(a)-y*sin(a),y:y*cos(a)+x*sin(a),z:0})),
    confidence:lift,shrug:0}
  return r
}
