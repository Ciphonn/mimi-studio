import assert from 'node:assert/strict'
import {Performance,expressions} from '../src/performance.ts'
const p=new Performance()
for(const pose of Object.keys(expressions)){
 for(const dt of [1/24,1/30,1/60,1/120]){
  p.reset()
  for(let i=0;i<2/dt;i++){
   const f={jawOpen:(1+Math.cos(i*dt*11))/2,eyeBlinkRight:1,eyeBlinkLeft:0,mouthSmileLeft:.21}
   p.track(f)
   p.layer(f,pose,.77,dt)
   p.finish(f,dt)
   assert.equal(f.eyeBlinkRight,1)
   for(const [k,v] of Object.entries(f))assert(Number.isFinite(v)&&v>=0&&v<=1,pose+': '+k+' '+v)
  }
 }
}
const pose=(name,effects=true)=>{
 p.reset()
 const f={}
 p.layer(f,name,1,0)
 p.finish(f,0,effects)
 return f
}
assert(pose('Cry').tears>.99)
assert.equal(pose('Cry',false).tears,0)
assert.equal(pose('Sad').tears,0)
assert(pose('Angry').lidSlantLeft>.9)
assert(pose('Smile').cheekLiftLeft>.5)
assert(Math.abs(pose('Surprise').roundOpen-.889819)<1e-5) // Approved 2× pose with pucker .39 and funnel .49
assert(pose('Joy').laughOpen>.9)
assert(pose('Wink').eyeBlinkLeft===1&&pose('Wink').eyeBlinkRight===0)
assert(pose('Smirk').mouthSmileRight>pose('Smirk').mouthSmileLeft)
const a={mouthSmileLeft:.1},b={mouthSmileLeft:.25}
p.layer(a,'Smile',.8,0)
p.layer(b,'Smile',.8,0)
assert(a.mouthSmileLeft<b.mouthSmileLeft)
console.log('Passed 12 poses, 4 frame rates, blink independence, corrective activation and preset response')
