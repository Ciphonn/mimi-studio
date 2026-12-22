// Compare the unprojected small-angle solver with a damped oscillator.
// The fabric stop is exercised independently by jewelry.mjs on skinned points.
import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {MeshBasicMaterial,Vector3} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {attachments} from '../src/dynamics.ts'
const bytes=await readFile(process.argv[2]||'public/Mimi.glb')
const loader=new GLTFLoader().register(()=>({name:'Trim',loadMaterial:async()=>new MeshBasicMaterial()}))
const {scene}=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const report={}
for(const piece of attachments(scene)){
  if(!/^(BackTie|Gem|Hip|SwingDrop)/.test(piece.node.name))continue
  const {length,stiffness,drag}=piece.response
  const w=Math.sqrt(981/length+stiffness-(drag/2)**2)
  const first=(Math.PI/2+Math.atan(drag/(2*w)))/w
  const down=new Vector3(0,-1,0)
  const anchor=piece.node.getWorldPosition(new Vector3())
  const [link]=piece.links
  const steps={}
  for(const hz of [24,30,60,120]){
    link.step(anchor,down,0,1,piece.response)
    link.dir.applyAxisAngle(new Vector3(0,0,1),.055)
    let previous=link.dir.x
    for(let i=1;i<hz;i++){
      const x=link.step(anchor,down,1/hz,1,piece.response).x
      if(x<=0){steps[hz]=(i-1+previous/(previous-x))/hz;break}
      previous=x
    }
    assert(Math.abs(steps[hz]-first)<.009,piece.node.name+' first crossing at '+hz+' Hz')
  }
  report[piece.node.name]={equivalentLengthCm:length,expectedSeconds:first,...steps}
}
console.table(report)
assert.equal(Object.keys(report).length,20)
const length=name=>report['SwingDrop'+name].equivalentLengthCm
assert(length('Ear1')>length('Hat0') && length('Hat0')>length('Hat1'))
assert(Math.abs(length('Ear1')-length('Ear-1'))<.001,'Unequal earrings')
for(const side of ['L','R']){
  assert(report['BackTie'+side].equivalentLengthCm>12)
  for(const end of ['Front','Back']){
    const a=report['Gem'+end+'Outer'+side],b=report['Gem'+end+'Inner'+side]
    assert(a.equivalentLengthCm>b.equivalentLengthCm && a[60]>b[60])
  }
}
if(!process.argv[2])await writeFile('review/pendulum.json',JSON.stringify({method:'Release of unconstrained trim response at 0.055 rad. Seconds until first crossing, by solver updates per second.',report},null,2)+'\n')
