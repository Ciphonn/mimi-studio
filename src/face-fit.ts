import type { Point } from './rig'
type Scores=Record<string,number>
const clamp=(x:number)=>Math.min(1,Math.max(0,x))
const fade=(x:number,a:number,b:number)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
const mean=(v:number[])=>v.reduce((a,b)=>a+b,0)/v.length
const dot=(a:Point,b:Point)=>a.x*b.x+a.y*b.y+a.z*b.z
const unit=(v:Point)=>{const n=Math.max(.00001,Math.sqrt(dot(v,v)));return {x:v.x/n,y:v.y/n,z:v.z/n}}
const cross=(a:Point,b:Point)=>({x:a.y*b.z-a.z*b.y,y:a.z*b.x-a.x*b.z,z:a.x*b.y-a.y*b.x})
const eyes=[
 {side:'Right',upper:[33,246,161,160,159,158,157,173,133],lower:[33,7,163,144,145,153,154,155,133],iris:468,cheek:[50,101,118,119,120,123,147,187,203,205,206,207,213,216,234,36,142,100,126,117]},
 {side:'Left',upper:[362,398,384,385,386,387,388,466,263],lower:[362,382,381,380,374,373,390,249,263],iris:473,cheek:[280,330,347,348,349,352,376,411,423,425,426,427,433,436,454,266,371,329,355,346]},
]
const innerTop=[78,191,80,81,82,13,312,311,310,415,308]
const innerBottom=[78,95,88,178,87,14,317,402,318,324,308]
const outerTop=[61,185,40,39,37,0,267,269,270,409,291]
const outerBottom=[61,146,91,181,84,17,314,405,321,375,291]

// Project every point into an eye-aligned 3D frame before measuring contours.
// The rig uses normalized distances. The local preview uses a separate 2D projection.
export function contours(p:Point[],aspect:number){
 if(p.length<478)return
 const delta=(a:Point,b:Point)=>({x:a.x-b.x,y:(a.y-b.y)*aspect,z:a.z-b.z})
 const along=unit(delta(p[263],p[33])),normal=unit(cross(along,delta(p[152],p[10])))
 const down=cross(normal,along), scale=dot(delta(p[263],p[33]),along)
 if(scale<.015)return
 const xyz=p.map(v=>{const q=delta(v,p[1]);return [dot(q,along)/scale,dot(q,down)/scale,dot(q,normal)/scale]})
 if(!xyz.every(a=>a.every(Number.isFinite)))return
 const x=(i:number)=>xyz[i][0],y=(i:number)=>xyz[i][1],z=(i:number)=>xyz[i][2]
 const width=(a:number,b:number)=>Math.max(.03,x(b)-x(a))
 const v:Scores={points:p.length}
 // Use a trimmed face envelope as a scale reference for cheek depth.
 const depths=xyz.slice(0,468).map(q=>q[2]).sort((a,b)=>a-b)
 const center=depths[234]
 for(const {side,upper,lower,iris,cheek} of eyes){
  const span=width(upper[0],upper[8])
  const lid=mean(upper.slice(1,8).map((a,k)=>Math.max(0,y(lower[k+1])-y(a))))/span
  // Distances in the head's coordinate system avoid apparent lift on a tilted head.
  const left=side==='Left'
  const inner=left?[336,296,285,295]:[107,66,55,65]
  const outer=left?[334,293,300,282,283]:[105,63,70,52,53]
  const anchor=(y(upper[0])+y(upper[8]))*.5
  v['arch'+side]=anchor-mean(outer.map(y))
  v['forehead'+side]=anchor-mean(inner.map(y))
  v['corner'+side]=(y(13)+y(14))*.5-y(left?291:61)
  v['lid'+side]=lid
  v['cheek'+side]=mean(cheek.map(y))
  v['depth'+side]=mean(cheek.map(z))-center
  const ring=[iris,iris+1,iris+2,iris+3,iris+4]
  v['irisX'+side]=(mean(ring.map(x))-(x(upper[0])+x(upper[8]))/2)/span
  v['irisY'+side]=(mean(ring.map(y))-(mean(upper.map(y))+mean(lower.map(y)))/2)/span
  const start=side==='Left'?6:1
  const band=(ids:number[])=>mean(ids.slice(start,start+4).map(y))
  v['top'+side]=band(outerTop)-y(0)
  v['base'+side]=band(outerBottom)-y(17)
  v['lift'+side]=y(0)-y(side==='Left'?291:61)
 }
 const gap=innerTop.slice(1,-1).map((a,k)=>Math.max(0,y(innerBottom[k+1])-y(a)))
 v.gap=mean(gap.slice(1,8))*.78+mean(gap)*.22
 v.width=width(61,291)
 v.round=mean(gap.slice(3,6))-.5*mean([gap[1],gap[7]])
 v.offset=(x(61)+x(291))/2
 return v
}

// Combine local contour changes with the neural expression scores, relative
// to the user's median neutral pose. Preserve left and right independently.
export function fitFace(raw:Scores,v:Scores,base?:Scores){
 const s={...raw}
 const d=(k:string,fallback=0)=>v[k]-(base?.[k]??fallback)
 const gap=clamp((d('gap',.006)-.002)*4.2)
 const round=clamp(-d('width',.49)*6)
 // Teeth can show in a broad smile while the skeletal jaw angle stays small.
 // Require separation along the inside lip contours to keep closed smiles sealed.
 const grin=fade(Math.min(s.mouthSmileLeft||0,s.mouthSmileRight||0),.32,.9)
 const aperture=clamp(.55*gap+.45*(s.jawOpen||0)+.14*grin*fade(gap,.07,.43))
 s.jawOpen=aperture
 s.mouthClose=(s.mouthClose||0)*(1-clamp(gap*5))
 s.mouthFunnel=clamp(.68*s.mouthFunnel+.32*round*clamp(v.round*12))*clamp(gap*6)
 s.mouthPucker=clamp(.8*s.mouthPucker+.2*round)
 for(const side of ['Left','Right']){
  const lid=v['lid'+side],neutral=Math.max(.125,base?.['lid'+side]??.235)
  const close=clamp((.74-lid/neutral)/.53)
  const blink='eyeBlink'+side
  const neural=s[blink]||0
  // Cheek lift can register as both squint and blink. Remove the shared
  // component only on an open, smiling eye. Keep wink peaks between draws.
  const squint=fade(s['eyeSquint'+side]||0,.12,.55)*fade(s['mouthSmile'+side]||0,.24,.8)
  const shared=squint*fade(lid/neutral,.32,.62)*(1-fade(neural,.33,.68))
  s[blink]=Math.max(.9*neural,.48*close+.52*neural,close>.96?1:0)*(1-.66*shared)
  if(!base){
   // Without a neutral take, avoid reading resting brow and lid tension as a scowl.
   for(const k of ['browDown','eyeSquint'])s[k+side]=clamp(((s[k+side]||0)-.27)/.73)
   continue
  }
  const raise=clamp(-d('cheek'+side)*21)
  if(Number.isFinite(base['arch'+side])&&Number.isFinite(v['arch'+side])){
   const arch=d('arch'+side),inner=d('forehead'+side)
   s['browOuterUp'+side]=Math.max(s['browOuterUp'+side]||0,clamp((arch-.006)*11.8))
   const furrow=clamp((inner-arch-.009)*23)
   s.browInnerUp=Math.max(s.browInnerUp||0,clamp((inner-.007)*16),furrow)
   s['noseSneer'+side]=Math.max(s['noseSneer'+side]||0,clamp((-inner-.012)*22)*fade(s['eyeSquint'+side]||0,.32,.68))
   s['browDown'+side]=Math.max(s['browDown'+side]||0,clamp((-inner-.006)*17))
  }
  s['cheekSquint'+side]=clamp(.55*s['cheekSquint'+side]+.65*raise)
  s['mouthSmile'+side]=clamp(.82*s['mouthSmile'+side]+.18*clamp(d('lift'+side)*10+raise*.32))
  // Geometric corner droop recovers scowls/angry shouts while suppressing false frowns on O/U/PP shapes.
  const rounded=clamp((s.mouthPucker||0)+.68*(s.mouthFunnel||0))
  const droop=clamp(-(Number.isFinite(base['corner'+side])?d('corner'+side):d('lift'+side))*15)*(1-.75*rounded)*(1-.75*(s.mouthClose||0))
  s['mouthFrown'+side]=clamp(1.15*(s['mouthFrown'+side]||0)+.93*droop*(1-fade(s['mouthSmile'+side]||0,.35,.70)))
  s['mouthUpperUp'+side]=.65*s['mouthUpperUp'+side]+.35*clamp(-d('top'+side)*22)
  s['mouthLowerDown'+side]=.65*s['mouthLowerDown'+side]+.35*clamp(d('base'+side)*22)
  s['eyeWide'+side]=Math.max(s['eyeWide'+side]||0,.94*clamp((lid/neutral-1.03)*3.3))
  s['mouthStretch'+side]=.75*s['mouthStretch'+side]+.25*clamp(d('width')*6)
 }
 if(base){
  s.cheekPuff=.74*s.cheekPuff+.26*clamp(-(d('depthLeft')+d('depthRight'))*10)
  s.mouthLeft=.72*s.mouthLeft+.28*clamp(d('offset')*10)
  s.mouthRight=.72*s.mouthRight+.28*clamp(-d('offset')*10)
 }
 return s
}

// Limit additive mouth targets in the authored anime rig. Lip separation,
// lateral stretch and funnel all affect the same vertices. Also shape rounded
// O/U, wide E/I, and bilabial M/B/P closures cleanly when using camera-only fallback.
export function styleSpeech(f:Scores,strength=1){
 const get=(k:string)=>clamp(f[k]||0)
 const open=get('jawOpen')*(1-get('mouthClose'))
 const rawPucker=get('mouthPucker'), rawFunnel=get('mouthFunnel')
 const rounded=clamp(rawPucker+.68*rawFunnel)
 const press=Math.max(get('mouthPressLeft'),get('mouthPressRight'))
 const sealed=fade(.055-open,.01,.05)*clamp(press*1.8+get('mouthRollLower')*1.2)
 // Allow expressive open shouts/gasps without double-gaining moderate speech.
 const jaw=.90*Math.tanh(1.08*open*strength)*(1-sealed)*(1-sealed)
 f.jawOpen=jaw
 f.mouthClose=sealed
 f.mouthFunnel=Math.min(.88,rawFunnel*.96)*clamp(open*5.5)
 f.mouthPucker=Math.min(.88,rawPucker*.95)
 for(const key of ['jawLeft','jawRight','jawForward','mouthLeft','mouthRight'])f[key]=get(key)*.38
 const neg=clamp(Math.max(get('mouthFrownLeft'),get('mouthFrownRight'))*1.4)
 for(const side of ['Left','Right']){
  const smile=get('mouthSmile'+side),frown=get('mouthFrown'+side)
  // Never inject smile onto an angry/sad open mouth or rounded vowel.
  const openLift=.03*jaw*fade(smile,.15,.45)*(1-neg)*(1-rounded)
  f['mouthSmile'+side]=Math.min(.92,smile*(1-.78*rounded)*(1-.85*sealed)*(1-neg*.85)+openLift)
  f['mouthFrown'+side]=Math.min(.95,frown*(1-.28*smile))
  f['mouthDimple'+side]=get('mouthDimple'+side)*.45
  f['mouthStretch'+side]=get('mouthStretch'+side)*.62*(1-.82*rounded)
  f['mouthPress'+side]=Math.max(get('mouthPress'+side),sealed*.65)
  for(const key of ['mouthUpperUp','mouthLowerDown'])
    f[key+side]=get(key+side)*.42*clamp(open*5.5)*(1-.45*jaw)
 }
}
