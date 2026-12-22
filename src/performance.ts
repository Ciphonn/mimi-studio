import type {Rig} from './rig'
type Face=Rig['face']
const pair=(k:string,v:number)=>({[k+'Left']:v,[k+'Right']:v})
const unit=(v:number)=>Math.min(1,Math.max(v,0))
function rise(v:number,a:number,b:number){const x=unit((v-a)/(b-a));return x*x*(3-2*x)}
const sides=['Left','Right']
export const expressions:Record<string,Face>={
 Natural:{},
 Smile:{...pair('mouthSmile',.88),...pair('cheekSquint',.43),jawOpen:.31,browOuterUpRight:.33},
 Wink:{eyeBlinkLeft:1,...pair('mouthSmile',.79),jawOpen:.44,browOuterUpRight:.65,eyeWideRight:.27},
 Joy:{...pair('eyeBlink',1),...pair('cheekSquint',.86),...pair('mouthSmile',1),jawOpen:.72,browInnerUp:.28},
 Surprise:{...pair('eyeWide',.96),jawOpen:.70,mouthFunnel:.49,mouthPucker:.39,browInnerUp:.85,...pair('browOuterUp',.73)},
 Pout:{...pair('browDown',.53),...pair('mouthFrown',.55),...pair('eyeSquint',.47),cheekPuff:.78,mouthPucker:.59},
 Sad:{...pair('mouthFrown',.84),browInnerUp:.95,...pair('eyeSquint',.34),jawOpen:.10},
 Angry:{...pair('browDown',1),...pair('eyeSquint',.36),noseSneerLeft:.48,...pair('mouthFrown',.84),jawOpen:.41},
 Cry:{...pair('mouthFrown',.89),browInnerUp:1,...pair('eyeSquint',.64),jawOpen:.42,tears:1,mouthPucker:.18},
 Shy:{...pair('mouthSmile',.44),browInnerUp:.62,...pair('eyeSquint',.38),flush:1},
 Smirk:{mouthSmileRight:1,mouthDimpleRight:.57,mouthLeft:.18,browOuterUpRight:.95,browDownLeft:.64,eyeSquintLeft:.46},
 Fear:{browInnerUp:1,...pair('eyeWide',.72),...pair('mouthFrown',.56),...pair('mouthStretch',.36),jawOpen:.56}
}

// Preserve smaller live changes even while a held pose supplies the baseline.
// A blink always has enough travel left to shut the eye. Lip seal stays independent.
export class Performance {
 private weights:Face={}
 private wet=0
 private clock=0
 private spread?:number
 private aperture?:number
 private pose=0
 reset(){
  this.weights={};this.wet=0;this.clock=0;this.pose=0
  this.spread=this.aperture=undefined
 }
 layer(f:Face,preset:string,amount:number,dt:number){
  const target=expressions[preset]??expressions.Natural
  const a=dt===0?1:1-Math.exp(-dt*16)
  this.pose+=a*((preset==='Natural'?0:amount)-this.pose)
  for(const k of Object.keys({...this.weights,...target})){
   const old=this.weights[k]??0
   const v=old+a*((target[k]??0)*amount-old)
   if(v<.0001){delete this.weights[k];continue}
   this.weights[k]=v
   f[k]=v+(1-v)*(f[k]??0)
  }
 }
 // Combine continuous muscle cues only on live observations. Do not feed these
 // corrections back into calibration or use character poses as detection labels.
 track(f:Face){
  const get=(k:string)=>unit(f[k]||0)
  const jaw=get('jawOpen'),inner=get('browInnerUp')
  const grin=(get('mouthSmileLeft')+get('mouthSmileRight'))*.5
  for(const side of sides){
   const v=(k:string)=>get(k+side)
   const down=v('browDown'),wide=v('eyeWide')
   const tension=rise(down,.13,.59)*(1-rise(grin,.46,.76))
   const pinch=inner*rise(down,.08,.45)
   const upper=unit(Math.max(inner*wide,pinch*1.34))
   const scrunch=unit(tension*(1-inner)+v('noseSneer')*.52)*(1-rise(grin,.42,.74))
   const severity=unit(.93*scrunch+.88*upper)
   f['mouthSmile'+side]=v('mouthSmile')*(1-.94*severity)
   // The resting contour has upturned corners. Relax those while speaking.
   f['mouthFrown'+side]=unit(v('mouthFrown')+.23*rise(jaw,.035,.26)*(1-grin)+.71*severity)
   f['browDown'+side]=unit(down*1.35+.18*scrunch)
   f['eyeWide'+side]=unit(1.32*wide+.24*inner*(1-grin))
   f['cheekSquint'+side]=unit(v('cheekSquint')+.13*scrunch)
  }
  f.jawOpen=unit(jaw*(1.4-.32*jaw))
  f.mouthPucker=unit(get('mouthPucker')+.23*get('mouthFunnel')*(1-grin))
 }
 finish(f:Face,dt:number,fx=true,lips?:Rig['lips'],heightGain=1,widthGain=1){
  const get=(k:string)=>unit(f[k]||0)
  const avg=(k:string)=>(get(k+'Left')+get(k+'Right'))*.5
  const joy=avg('mouthSmile'),sad=avg('mouthFrown'),anger=avg('browDown')
  const inner=get('browInnerUp'),purse=get('mouthPucker'),wide=avg('eyeWide')
  // Limit simultaneous inward pull on pursed and funnelled lips.
  const funnel=Math.min(get('mouthFunnel'),1.63-.92*purse)
  f.mouthFunnel=funnel
  const round=unit(purse+.62*funnel)
  const fear=inner*wide, sorrow=rise(inner,.14,.82)*rise(sad,.09,.56)*(1-wide)
  const open=get('jawOpen')*(1-get('mouthClose'))
  const wet=Math.max(get('tears'),rise(sorrow,.48,.84)*rise(avg('eyeSquint'),.42,.73))
  this.clock+=dt
  this.wet=!fx?0:dt===0?wet:this.wet+(wet-this.wet)*(1-Math.exp(-dt*(wet>this.wet?3.1:1.8)))
  f.tears=this.wet
  f.tearPhase=(this.clock*.53)%1
  f.flush=fx?unit(get('flush')+.44*joy+.37*anger+.55*this.wet):0
  f.lipTremble=fx?unit(this.wet+fear*.52)*(.52+.34*Math.sin(this.clock*46)+.14*Math.sin(this.clock*73))*(1-get('mouthClose')):0
  f.roundOpen=rise(open,.09,.65)*rise(round,.17,.83)
  f.laughOpen=rise(open,.15,.67)*rise(joy,.32,.9)*(1-round)
  f.chinTense=rise(sad,.15,.75)*(.38+.62*inner)*(1-round)
  for(const side of sides){
   const v=(k:string)=>get(k+side)
   const smile=v('mouthSmile'),frown=v('mouthFrown'),down=v('browDown')
   const cheek=v('cheekSquint'),squint=v('eyeSquint')
   const blink=rise(v('eyeBlink'),.05,.93)
   const lift=unit(.79*smile+.55*cheek+.24*v('noseSneer'))
   const scowl=rise(down,.18,.83)*(1-smile*.92)*(1-inner*.8)
   f['browPinch'+side]=scowl
   f['lidSlant'+side]=scowl*(1-blink)
   f['browSorrow'+side]=unit(sorrow+.45*fear+.65*inner*frown+.46*get('flush')*inner)
   f['lidDroop'+side]=sorrow*(1-blink)
   f['lidArc'+side]=blink*(.28+.72*smile)*(1-sorrow)
   f['cheekLift'+side]=lift
   f['irisTight'+side]=rise(v('eyeWide'),.22,.84)*(1-blink)
   f['eyeBlink'+side]=blink
   f['eyeWide'+side]=v('eyeWide')*(1-squint*.8)
   f['eyeSquint'+side]=unit(.84*squint+.11*scowl)*(1-.58*v('eyeWide'))
   f['cheekSquint'+side]=unit(.73*cheek+.37*lift)*(1-.88*blink)
   f['mouthSmile'+side]=smile*(1-.93*frown)*(1-.46*round)
   f['mouthFrown'+side]=frown*(1-.75*smile)
   f['browDown'+side]=down*(1-.75*smile)*(1-inner*.65)
   f['mouthStretch'+side]=v('mouthStretch')*(1-.86*smile)*(1-round)
  }
  // Both mic and webcam-only modes finish here. Fit the final mesh after all
  // expressive/phonetic layers, before placing the tongue and incisors.
  const weight=(lips?.confidence??0)*(1-this.pose)
  if(lips && lips.width && lips.width>.16 && lips.width<1.1 && weight>.001){
   const base=lips.restWidth??.55
   // The measured corners are outside the lip opening. On strongly
   // pursed lips the visible aperture recedes inside those corners.
   const delta=lips.width/base-1
   const inset=Math.min(.135,Math.max(0,-delta)*.92)*rise(round,.34,.87)
   const span=1+widthGain*(delta-inset)
   const gap=Math.max(0,lips.gap-.012)
   const target=heightGain*3.54*(gap+.009*rise(gap,0,.034))/base
   const smooth=(prev:number|undefined,x:number,tau:number)=>
    prev===undefined||dt<=0?x:x+(prev-x)*Math.exp(-dt/tau)
   this.spread=smooth(this.spread,span,.026)
   // Keep true contacts immediate. Use a soft limit only at the end of travel.
   this.aperture=gap===0?0:smooth(this.aperture,target,target < (this.aperture??0) ? .014 : .019)
   const h=this.aperture, w=this.spread
   const goal=h<1.30?h:1.30+.66*Math.tanh((h-1.30)/.66)
   const width=3.54*(w>1.25?1.25+.14*Math.tanh((w-1.25)/.14):Math.max(.48,w))
   const blend=(k:string,x:number)=>{f[k]=unit(get(k)+(x-get(k))*weight)}
   // Linear deltas measured from Mimi's Smile mesh (mean inner separation
   // over 21 samples). Reserve jaw travel even on a strongly rounded vowel.
   const add=.3655*funnel+.56*avg('mouthUpperUp')+.4594*avg('mouthLowerDown')+
    .1209*f.roundOpen+.2238*f.laughOpen
   const k=Math.min(1,.60*goal/Math.max(.0001,add))
   const seal=1-rise(gap,0,.011)
   // The avatar attenuates the jaw quadratically while sealing.
   const jaw=unit((goal-add*k-.0106*(1-seal))/(1.7831*Math.max(.35,(1-seal)**2)))
   blend('mouthClose',seal)
   blend('jawOpen',jaw)
   for(const name of ['mouthFunnel','mouthUpperUpLeft','mouthUpperUpRight','mouthLowerDownLeft',
                       'mouthLowerDownRight','roundOpen','laughOpen'])blend(name,k*get(name))
   // Measure the corner span contributed by the other shapes. Remove excess
   // pursing before stretching so a wide vowel does not fight a tight pucker.
   const fixed=3.54-.146*get('jawOpen')*(1-get('mouthClose'))**2-.72*get('mouthFunnel')
    +.6936*avg('mouthSmile')+.305*avg('mouthDimple')-.1236*avg('mouthFrown')
    -.1076*avg('mouthPress')+.0478*avg('noseSneer')+.234*f.laughOpen-.49*f.roundOpen
   const pull=width-fixed
   const stretch=unit(pull/1.0186)
   const skew=(get('mouthStretchLeft')-get('mouthStretchRight'))*.5
   const side=Math.sign(skew)*Math.min(Math.abs(skew),stretch,1-stretch)
   blend('mouthPucker',-pull/1.98)
   blend('mouthStretchLeft',stretch+side)
   blend('mouthStretchRight',stretch-side)
  }else{
   this.aperture=this.spread=undefined
  }
  // Drive the inner contours in the same units as the baked mouth. A narrow
  // vowel hides the incisors. Keep the tongue beneath the teeth as the jaw shuts.
  const jaw=get('jawOpen')*(1-get('mouthClose'))**2
  const upper=avg('mouthUpperUp'),lower=avg('mouthLowerDown')
  const space=1.9*jaw+.406*get('mouthFunnel')+.602*upper+.515*lower+.147*f.roundOpen+.243*f.laughOpen
  const baseline=.201*jaw+.114*f.laughOpen+.224*upper
  const contact=get('teethContact')
  const cover=rise(round,.18,.67)*(1-contact)
  const dental=Math.min((.305+.164*contact)*space,baseline+.133*contact+.078*joy*rise(space,.065,.48))*(1-cover)
  f.dentalShow=unit((dental-baseline)/.27)
  f.dentalCover=unit((baseline-dental)/.26)
  f.tongueTip=unit(Math.min(get('tongueContact'),Math.max(0,.37*space-dental)/.19))
 }
}
