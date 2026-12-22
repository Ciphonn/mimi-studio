// Release the four hanging ornaments from a known angle in a rotated rig.
// Compare the order and times of the first downward crossing at two rates.
import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {Vector3,Quaternion,MeshBasicMaterial} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {attachments} from '../src/dynamics.ts'
const model=await readFile('public/Mimi.glb')
const loader=new GLTFLoader().register(()=>({name:'DropTest',loadMaterial:async()=>new MeshBasicMaterial()}))
const {scene}=await loader.parseAsync(model.buffer.slice(model.byteOffset,model.byteOffset+model.byteLength),'')
const torso=scene.getObjectByName('Torso')
const head=scene.getObjectByName('Head')
const jewels=attachments(scene).filter(s=>s.node.name.startsWith('SwingDrop'))
assert.equal(jewels.length,4)
torso.rotation.z=.084
head.rotation.set(.042,.16,-.129)
const down=new Vector3(0,-1,0)
const reports={}
for(const fps of [30,120]){
 const log=reports[fps]={}
 for(const jewel of jewels){
   jewel.reset()
   jewel.update(torso,0,1)
   const axis=new Vector3(0,0,1)
   const initial=jewel.node.getWorldPosition(new Vector3())
   jewel.links[0].dir.copy(down).applyAxisAngle(axis,.19)
   let cross=null,min=1,drift=0,err=0,prev=Math.sin(.19)
   for(let frame=1;frame<=fps*3;frame++){
     jewel.update(torso,1/fps,1)
     const dir=down.clone().applyQuaternion(jewel.node.getWorldQuaternion(new Quaternion()))
     if(dir.x<0&&cross===null)cross=(frame-1+prev/(prev-dir.x))/fps
     prev=dir.x
     min=Math.min(min,dir.x)
     drift=Math.max(drift,initial.distanceTo(jewel.node.getWorldPosition(new Vector3())))
     if(frame>=fps*2.8)err=Math.max(err,dir.angleTo(down))
   }
   log[jewel.node.name]={firstVerticalSeconds:cross,overshootRadians:Math.asin(-min),anchorDriftCm:drift,residualRadians:err}
   assert(cross!==null&&min<-.025&&min>-.19,'Free oscillation '+jewel.node.name)
   assert(err<.001&&drift<.0001,'Attachment settling '+jewel.node.name)
 }
 assert(log.SwingDropHat1.firstVerticalSeconds<log.SwingDropHat0.firstVerticalSeconds)
 assert(log.SwingDropHat0.firstVerticalSeconds<log.SwingDropEar1.firstVerticalSeconds)
}
for(const name of Object.keys(reports[30])){
 assert(Math.abs(reports[30][name].firstVerticalSeconds-reports[120][name].firstVerticalSeconds)<.008)
}
console.table(reports[120])
await writeFile('review/drop.json',JSON.stringify(reports,null,2)+'\n')
