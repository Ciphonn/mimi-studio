import { registerHooks } from 'node:module'
import assert from 'node:assert/strict'
registerHooks({resolve(id,context,next){return next(id.startsWith('./')&&!id.endsWith('.ts')?id+'.ts':id,context)}})
const {Articulation}=await import('../src/articulation.ts')
const {Performance}=await import('../src/performance.ts')
const vowel=()=>({jawOpen:.62,mouthFunnel:.81,mouthPucker:.32,mouthClose:0,mouthRollLower:0,mouthRollUpper:0,
 teethContact:.3,tongueContact:.43,...Object.fromEntries(['Left','Right'].flatMap(side=>
 ['mouthUpperUp','mouthLowerDown','mouthSmile','mouthFrown','mouthPress','mouthStretch'].map(k=>[k+side,.13])))})
for(const hz of [24,30,48,60,120]){
 const filter=new Articulation(),perf=new Performance()
 const draw=(gap,confidence=1,sound=vowel())=>{
   filter.apply(sound,gap===undefined?undefined:{gap,confidence},1/hz,1,0,0,.2,.2)
   perf.finish(sound,1/hz)
   for(const [k,x] of Object.entries(sound))assert(Number.isFinite(x)&&x>=0&&x<=1,k)
   return sound
 }
 const opened=draw(.19)
 assert(opened.jawOpen>.22)
 const hit=draw(.001)
 assert.equal(hit.mouthClose,1)
 for(const key of ['jawOpen','mouthUpperUpLeft','mouthLowerDownRight','mouthFunnel','dentalShow','tongueTip','roundOpen','laughOpen'])assert.equal(hit[key],0,key)
 const released=draw(.14)
 assert(released.jawOpen>0 && released.jawOpen<opened.jawOpen)
 const stale=draw(0,0)
 assert.equal(stale.mouthClose,0)
 for(let i=0;i<hz;i++)draw(undefined)
 assert(draw(undefined).jawOpen>.6)
 for(let i=0;i<Math.ceil(hz*.08);i++)draw(undefined,0,{...vowel(),jawOpen:0,mouthClose:1})
 assert.equal(draw(undefined,0,{...vowel(),jawOpen:0,mouthClose:1}).mouthClose,1)
 filter.reset()
 assert.equal(draw(undefined).jawOpen,.62)
}
console.log('Passed lip contact, release, stale frames, mic-only fallback and reset from 24 to 120 Hz')
