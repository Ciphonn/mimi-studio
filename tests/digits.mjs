import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {Quaternion,Vector3,MeshBasicMaterial} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {Arms} from '../src/arms.ts'
import {restRig} from '../src/rig.ts'
import {wave} from './gestures.mjs'

const bytes=await readFile(new URL('../public/Mimi.glb',import.meta.url))
const loader=new GLTFLoader().register(()=>({name:'test',loadMaterial:async()=>new MeshBasicMaterial()}))
const {scene}=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const bone=name=>scene.getObjectByName(name)
const solver=new Arms(scene)
const digits=['Thumb','Index','Middle','Ring','Pinky']
const rig=restRig(), report=[]
const deg=q=>Math.round(q*180/Math.PI*100)/100
const all=['L','R'].flatMap(s=>digits.flatMap(d=>[1,2,3].map(n=>d+n+s)))
const rotate=(p,origin,radians,axis=new Vector3(1,0,0))=>{
 const v=new Vector3().subVectors(p,origin).applyAxisAngle(axis,radians).add(origin)
 return {x:v.x,y:v.y,z:v.z}
}
function run(hz,seconds=.4){
 for(let f=0;f<Math.ceil(seconds*hz);f++)solver.update(rig,1/hz)
 scene.updateMatrixWorld(true)
 return Object.fromEntries(all.map(k=>[k,bone(k).quaternion.clone()]))
}
const reset=()=>{rig.left=wave(-1);rig.right=wave(1)}
const wrist=[]
for(const hz of [24,60,120]){
 reset()
 run(hz,1)
 for(const [side,suffix] of [['left','R'],['right','L']]){
  for(const [i,name] of digits.entries())for(let j=0;j<3;j++){
   reset()
   const base=run(hz),target=name+(j+1)+suffix
   const hand=rig[side].hand
   const pivot=1+i*4+j
   // Rotate only the chain distal to this landmark. MCPs are fixed,
   // so wrist motion cannot masquerade as finger movement.
   for(let k=pivot+1;k<=4+i*4;k++)hand[k]=rotate(hand[k],hand[pivot],.78)
   const moved=run(hz)
   const change=k=>deg(moved[k].angleTo(base[k]))
   const spill=Math.max(...all.filter(k=>!k.startsWith(name)||!k.endsWith(suffix)).map(change))
   const proximal=Math.max(0,...Array.from({length:j},(_,a)=>change(name+(a+1)+suffix)))
   reset()
   const back=run(hz)
   const recovery=deg(back[target].angleTo(base[target]))
   report.push({hz,target,angle:change(target),spill,proximal,recovery})
  }
  reset();run(hz)
  const world=()=>bone('Hand'+suffix).getWorldQuaternion(new Quaternion())
  const before=world(),other=bone('Hand'+(suffix==='L'?'R':'L'))
  const fixed=other.getWorldQuaternion(new Quaternion())
  const hand=rig[side].hand
  rig[side].hand=hand.map(p=>rotate(p,hand[0],.72,new Vector3(0,1,0)))
  run(hz)
  wrist.push({hz,side,roll:deg(world().angleTo(before)),other:deg(fixed.angleTo(other.getWorldQuaternion(new Quaternion())))})
 }
}
const bad=report.filter(r=>r.angle<22||r.spill>.5||r.proximal>.5||r.recovery>.5)
console.log('Trials',report.length,'failures',bad.length,'min',Math.min(...report.map(r=>r.angle)),'max',Math.max(...report.map(r=>r.angle)),wrist,bad.slice(0,3))
await writeFile(new URL('../review/digits.json',import.meta.url),JSON.stringify({report,wrist},null,2)+'\n')
assert.equal(bad.length,0)
assert(wrist.every(t=>t.roll>20&&t.other<.5))
