import fs from 'node:fs'
import {registerHooks} from 'node:module'
registerHooks({resolve(k,ctx,next){return next(k.startsWith('./')&&!k.endsWith('.ts')?k+'.ts':k,ctx)}})
const {Performance,expressions}=await import('../src/performance.ts')
const {Voice,VISEME_RECIPES}=await import('../src/voice.ts')
function pose(name,sound='',v=new Voice(),first=true,range=1){
 const p=new Performance(),f={}
 p.layer(f,name,1,0)
 if(sound){
  v.preview=sound
  if(first)for(let j=0;j<28;j++)v.apply({},1/60,range)
  v.apply(f,1/60,range)
 }
 p.finish(f,0,true)
 f.jawOpen=(f.jawOpen??0)*(1-(f.mouthClose??0))**2
 for(const s of ['Left','Right'])for(const k of ['eyeWide','eyeSquint'])f[k+s]*=1-(f['eyeBlink'+s]||0)
 return f
}
const poses={},motion={}
const sounds=Object.keys(VISEME_RECIPES)
for(const k in expressions){
 if(k!=='Natural')poses[k]=pose(k)
 for(const s of sounds)motion[k+'_'+s]=pose(k,s)
}
for(const s of sounds.slice(1))poses['Voice '+s]=pose('Natural',s)
for(const a of sounds)for(const b of sounds){
 if(a===b)continue
 const v=new Voice()
 pose('Natural',a,v)
 for(let i=0;i<12;i++)motion[a+'-'+b+'-'+i]=pose('Natural',b,v,false)
}
fs.mkdirSync('review',{recursive:true})
fs.writeFileSync('review/controls.json',JSON.stringify(poses,null,1))
fs.writeFileSync('review/motion.json',JSON.stringify(motion))
