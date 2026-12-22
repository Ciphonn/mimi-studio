import assert from 'node:assert/strict'
import {Performance} from '../src/performance.ts'
function pose(gap,width,h=1,w=1,base=.55,confidence=1,round=false){
 const p=new Performance()
 let f
 for(let i=0;i<30;i++){
  f={jawOpen:.35,mouthFunnel:round?.57:0,mouthPucker:round?.64:0,mouthSmileLeft:.12,mouthSmileRight:.16,
    mouthUpperUpLeft:.12,mouthUpperUpRight:.11,mouthLowerDownLeft:.05,mouthLowerDownRight:.08}
  p.finish(f,1/60,true,{gap,width,restWidth:base,confidence},h,w)
 }
 const avg=k=>((f[k+'Right']||0)+(f[k+'Left']||0))*.5
 const jaw=f.jawOpen*(1-(f.mouthClose||0))**2
 const height=1.7831*jaw+.0106*(1-(f.mouthClose||0))+.3655*f.mouthFunnel+.56*avg('mouthUpperUp')+.4594*avg('mouthLowerDown')+.1209*f.roundOpen+.2238*f.laughOpen
 const span=3.54-.146*jaw-1.98*f.mouthPucker-.72*f.mouthFunnel+.6936*avg('mouthSmile')+1.0186*avg('mouthStretch')+.234*f.laughOpen-.49*f.roundOpen
 for(const v of Object.values(f))assert(Number.isFinite(v)&&v>=0&&v<=1)
 return {height,span}
}
const near=(x,y)=>assert(Math.abs(x-y)<.001,[x,y].join(' vs '))
for(const width of [.42,.55,.65]){
 let previous=-1
 for(const gap of [0,.03,.05,.09,.14,.23,.31]){
  const a=pose(gap,width)
  assert(a.height>previous)
  previous=a.height
  near(a.span,3.54*width/.55)
  near(a.height,pose(gap,width,1,.65).height)
 }
 near(pose(0,width,1,1,.55,1,true).height,0)
}
for(const base of [.46,.55,.67]){
 near(pose(.12,base,1,1,base).span,3.54)
 near(pose(.12,base,1,.4,base).span,3.54)
}
assert(pose(.12,.64,1,1.25).span>pose(.12,.64).span)
assert(pose(.12,.46,1,1.25).span<pose(.12,.46).span)
assert(pose(.12,.55,1.25).height>pose(.12,.55).height)
assert.deepEqual(pose(.12,.4,1,1,.55,0),pose(.31,.67,1,1,.55,0))
console.log('Passed independent width/height sweeps, neutral widths, sealed vowels and confidence loss')
