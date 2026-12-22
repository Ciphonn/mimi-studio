// Sweep a settled pose through the earring stops. A sharp clamp changes
// angular velocity instantaneously even if the performer leans smoothly.
import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {Vector3,MeshBasicMaterial,Quaternion} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {attachments} from '../src/dynamics.ts'
const bytes=await readFile(process.argv[2]??'public/Mimi.glb')
const loader=new GLTFLoader().register(()=>({name:'Stops',loadMaterial:async()=>new MeshBasicMaterial()}))
const {scene}=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const torso=scene.getObjectByName('Torso'),head=scene.getObjectByName('Head')
const report={}
for(const piece of attachments(scene).filter(p=>p.node.name.startsWith('SwingDrop'))){
  const ear=piece.node.name.startsWith('SwingDropEar')
  const down=new Vector3(0,-1,0)
  let last,velocity,peak=0,free=0,travel=0
  for(let i=-550;i<=550;i++){
    const angle=i*.001
    head.rotation.set(ear?0:angle,0,ear?angle:0)
    piece.update(torso,0,1)
    const q=piece.node.getWorldQuaternion(new Quaternion())
    const d=down.clone().applyQuaternion(q)
    if(Math.abs(angle)<=.10)free=Math.max(free,d.angleTo(down))
    travel=Math.max(travel,d.angleTo(down))
    if(last){
      const speed=d.clone().sub(last).multiplyScalar(1000)
      if(velocity)peak=Math.max(peak,speed.distanceTo(velocity))
      velocity=speed
    }
    last=d
  }
  head.rotation.set(0,0,0)
  report[piece.node.name]={peakSpeedChange:peak,maxFreeErrorRad:free,maxContactAngleRad:travel}
}
console.table(report)
assert.equal(Object.keys(report).length,4)
for(const result of Object.values(report)){
  assert(result.maxFreeErrorRad<1e-6)
  assert(result.maxContactAngleRad>.15)
  assert(result.peakSpeedChange<.025)
}
if(!process.argv[2])await writeFile('review/stops.json',JSON.stringify({stepRadians:.001,report},null,2)+'\n')
