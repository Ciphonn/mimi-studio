// Drive the same analytic motion through every attachment at several refresh
// rates. Compare world-space directions at common timestamps (one per 1/6 s).
import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {MeshBasicMaterial,Quaternion,Vector3} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {attachments} from '../src/dynamics.ts'
const bytes=await readFile('public/Mimi.glb')
const loader=new GLTFLoader().register(()=>({name:'Rates',loadMaterial:async()=>new MeshBasicMaterial()}))
const {scene}=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const torso=scene.getObjectByName('Torso'),head=scene.getObjectByName('Head')
const origin=torso.position.clone()
const springs=attachments(scene)
function record(hz){
 const samples={}
 const variable=hz==='variable'
 if(variable)hz=30
 for(const s of springs)s.reset()
 let previous=0
 for(let frame=0;frame<=hz*6;frame++){
   const t=frame/hz+(variable?[0,-.012,.009,.002,-.004][frame%5]:0),a=Math.min(1,t)**2*(3-2*Math.min(1,t))
   torso.position.copy(origin).addScaledVector(new Vector3(4*Math.sin(t*4),.8*Math.sin(5*t),1.8*Math.cos(4*t)),a)
   torso.rotation.set(.08*a*Math.sin(4*t),.27*a*Math.sin(4.5*t),.15*a*Math.sin(4*t),'ZXY')
   head.rotation.set(.09*a*Math.sin(5*t),.37*a*Math.sin(4.8*t),-.16*a*Math.sin(4.4*t),'ZXY')
   const dt=t-previous
   previous=t
   for(const s of springs)s.update(torso,frame?dt:0,1)
   if(frame%(hz/6))continue
   for(const {node,points,tail,ribbon} of springs){
     const q=node.getWorldQuaternion(new Quaternion())
     const dir=tail?points[2].clone().add(new Vector3(0,-51,0)).normalize():ribbon?ribbon.axis.clone():new Vector3(0,-1,0)
     ;(samples[node.name]??=[]).push(dir.applyQuaternion(q))
   }
 }
 return samples
}
const ref=record(240)
const report={}
for(const hz of [24,30,60,120,'variable']){
 const obs=record(hz)
 const rows=Object.entries(ref).map(([name,row])=>{
   const angles=row.map((x,i)=>x.angleTo(obs[name][i])*180/Math.PI)
   return [name,{peak:Math.max(...angles),rms:Math.sqrt(angles.reduce((s,x)=>s+x*x,0)/angles.length)}]
 })
 const rms=Math.sqrt(rows.reduce((s,[,x])=>s+x.rms*x.rms,0)/rows.length)
 const worst=rows.sort((a,b)=>b[1].peak-a[1].peak)[0]
 console.log(hz,rms,worst)
 report[hz]={rms,worst,attachments:Object.fromEntries(rows)}
 assert.equal(rows.length,47)
 assert(rms<(hz==='variable'?.045:.025) && worst[1].peak<(hz==='variable'?.25:.1),'Attachment drift at '+hz)
}
await writeFile(process.argv[2]??"review/rates.json",JSON.stringify({unit:'degrees',referenceHz:240,report},null,2)+'\n')
