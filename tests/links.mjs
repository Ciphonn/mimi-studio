// Evaluate the skinned metal, including the chain's sewn link and the
// independently moving pendant. All world-space distances are in cm.
import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {Vector3,MeshBasicMaterial} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {attachments} from '../src/dynamics.ts'
const model=await readFile(process.argv[2]||'public/Mimi.glb')
const loader=new GLTFLoader().register(parser=>({name:'Metal',loadMaterial:async i=>new MeshBasicMaterial({name:parser.json.materials[i].name})}))
const {scene}=await loader.parseAsync(model.buffer.slice(model.byteOffset,model.byteOffset+model.byteLength),'')
const torso=scene.getObjectByName('Torso')
const pelvis=scene.getObjectByName('Pelvis')
const pieces=attachments(scene).filter(s=>/^(Hip|Gem)(Front|Back)/.test(s.node.name))
assert.equal(pieces.length,14)
const v=()=>new Vector3()
const sample=(mesh,i)=>mesh.getVertexPosition(i,v()).applyMatrix4(mesh.matrixWorld)
const log={}
for(const {node} of pieces){
  const centre=node.getWorldPosition(v())
  let near=Infinity,far=0,seat=Infinity,root,tip,stitch
  scene.traverse(mesh=>{
    if(!mesh.isSkinnedMesh||!mesh.skeleton.bones.includes(node))return
    const {skinIndex,skinWeight}=mesh.geometry.attributes
    for(let i=0;i<skinIndex.count;i++){
      const joint=mesh.skeleton.bones[skinIndex.getX(i)]
      if(joint!==node&&joint!==pelvis)continue
      const dist=sample(mesh,i).distanceTo(centre)
      if(joint===node){
        assert(skinWeight.getX(i)>.999)
        if(dist<near){near=dist;root=()=>sample(mesh,i)}
        if(dist>far){far=dist;tip=()=>sample(mesh,i)}
      }else if(dist<seat){seat=dist;stitch=()=>sample(mesh,i)}
    }
  })
  const localTip=pelvis.worldToLocal(tip())
  const restGap=stitch().distanceTo(root())
  const record=log[node.name]={near,far,seat,restGap,maxGap:0,range:0,stretch:0}
  record.measure=()=>{
    record.maxGap=Math.max(record.maxGap,root().distanceTo(stitch()))
    record.range=Math.max(record.range,pelvis.worldToLocal(tip()).distanceTo(localTip))
    record.stretch=Math.max(record.stretch,Math.abs(node.getWorldPosition(v()).distanceTo(tip())-far))
  }
}
const gems={}
scene.traverse(m=>{
  if(!m.isSkinnedMesh||m.material.name!=='BODY_GEM')return
  const {skinIndex}=m.geometry.attributes
  for(let i=0;i<skinIndex.count;i++){
    const name=m.skeleton.bones[skinIndex.getX(i)].name
    if(!name.startsWith('Gem'))continue
    const crystal=gems[name]??={points:[],center:new Vector3(),samples:[]}
    const point=new Vector3()
    crystal.points.push(point)
    crystal.samples.push(()=>point.copy(sample(m,i)))
  }
})
assert.equal(Object.keys(gems).length,10)
// A positive gap on the axis through the centres separates the full
// convex hulls, including triangle interiors, for the sampled instant.
function separate(){
  for(const {samples,points,center} of Object.values(gems)){
    center.setScalar(0)
    for(const measure of samples)center.add(measure())
    center.divideScalar(points.length)
  }
  for(const [name,a] of Object.entries(gems)){
    for(const [other,b] of Object.entries(gems)){
      if(other===name||name.at(-1)!==other.at(-1)||name.slice(0,7)!==other.slice(0,7))continue
      const axis=b.center.clone().sub(a.center).normalize()
      const gap=Math.min(...b.points.map(p=>p.dot(axis)))-Math.max(...a.points.map(p=>p.dot(axis)))
      const row=log[name]
      if(gap<(row.minimumCrystalGapCm??Infinity)){
        row.closestCrystal=other
        row.minimumCrystalGapCm=gap
      }
    }
  }
}
for(let i=0;i<240;i++){
  const t=i/60
  torso.rotation.set(.18*Math.sin(t*3),.53*Math.sin(t*3.5),.26*Math.sin(t*5),'ZXY')
  for(const piece of pieces)piece.update(torso,1/60,1)
  scene.updateMatrixWorld(true)
  for(const rec of Object.values(log))rec.measure()
  separate()
}
console.table(Object.fromEntries(Object.entries(log).map(([n,{measure,...rec}])=>[n,Object.fromEntries(Object.entries(rec).map(([k,x])=>[k,typeof x==='number'?+x.toFixed(4):x]))])))
for(const [name,r] of Object.entries(log)){
  if(name.startsWith('Gem'))assert(r.minimumCrystalGapCm>0,'Crystal separation '+name)
  assert(r.near<.24&&r.seat<.32&&r.maxGap<.44,'Open chain at '+name)
  assert(r.stretch<.0001&&r.range>.1,'Pendant deformation or no swing at '+name)
}
if(!process.argv[2])await writeFile('review/links.json',JSON.stringify(log,null,2)+'\n')
