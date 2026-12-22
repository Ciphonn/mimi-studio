import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {Vector3,Quaternion,MeshBasicMaterial} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {Arms} from '../src/arms.ts'
import {restRig} from '../src/rig.ts'
import {wave,reach} from './gestures.mjs'

const model = await readFile(process.argv[2] || 'public/Mimi.glb')
// Keep the skeleton regression independent of DOM image decoding.
const loader = new GLTFLoader().register(()=>({name:'ArmTests',loadMaterial:async()=>new MeshBasicMaterial()}))
const {scene} = await loader.parseAsync(model.buffer.slice(model.byteOffset,model.byteOffset+model.byteLength),'')
const solver = new Arms(scene)
const rig = restRig()
const bone = name=>scene.getObjectByName(name)
const point = name=>bone(name).getWorldPosition(new Vector3())
// Walk the actual triangle adjacency from each fingertip, rather than infer
// continuity from the skeleton. All four fingers must share a single palm.
const v=()=>new Vector3(),q=()=>new Quaternion()
const meshes=[]
scene.traverse(m=>{if(m.isSkinnedMesh&&m.skeleton.bones.includes(bone('HandL')))meshes.push(m)})
function surface(side,thumb=false){
 const names=thumb?['Thumb']:['Index','Middle','Ring','Pinky']
 const tips=names.map(n=>bone(n+'3'+side))
 const mesh=meshes.find(m=>m.geometry.attributes.skinIndex.array.some(i=>m.skeleton.bones[i]===tips[0]))
 const {geometry:{index,attributes:{skinIndex,skinWeight}}}=mesh
 const tri=[],stars=new Map()
 for(let i=0;i<index.count;i+=3){
   const row=[index.getX(i),index.getX(i+1),index.getX(i+2)]
   if(!row.some(j=>/^(Hand|Thumb|Index|Middle|Ring|Pinky)/.test(mesh.skeleton.bones[skinIndex.getX(j)].name)))continue
   for(const j of row){
     if(!stars.has(j))stars.set(j,[])
     stars.get(j).push(row)
   }
 }
 const tipId=j=>tips.indexOf(mesh.skeleton.bones[skinIndex.getX(j)])
 const seed=[...stars.keys()].find(j=>tipId(j)===0)
 assert.notEqual(seed,undefined)
 const seen=new Set(),keys=new Set([seed]),slots=new Map()
 for(const j of keys)for(const row of stars.get(j)){
    if(seen.has(row))continue
    seen.add(row)
    for(const k of row)keys.add(k)
    tri.push(row)
 }
 for(const [i,n] of names.entries())assert([...keys].some(j=>tipId(j)===i),n+' is separate from the palm')
 const pts=[]
 for(const j of keys){
   const weights=[]
   for(let k=0;k<4;k++){
     const w=skinWeight.getComponent(j,k)
     if(!w)continue
     const id=skinIndex.getComponent(j,k)
     weights.push([id,w])
     slots.set(id,q())
   }
   const p=v()
   pts[j]={p,weights}
 }
 const world=()=>{for(const j of keys)mesh.getVertexPosition(j,pts[j].p).applyMatrix4(mesh.matrixWorld)}
 world()
 const dir=(a,b,c)=>b.clone().sub(a).cross(c.clone().sub(a))
 const normal=ids=>dir(...ids.map(j=>pts[j].p))
 const data=tri.map(ids=>{
   const n=normal(ids),area=n.length()
   const w=new Map()
   for(const j of ids)for(const [k,t] of pts[j].weights)w.set(k,(w.get(k)||0)+t/3)
   return {ids,n:n.normalize(),area,w}
 })
 const bind=new Map([...slots.keys()].map(i=>[i,mesh.skeleton.bones[i].getWorldQuaternion(q()).invert()]))
 const stats={};let min=Infinity,flips=0,worst='',samples=0
 return {sample(step){
   world()
   for(const [i,r] of slots)mesh.skeleton.bones[i].getWorldQuaternion(r).multiply(bind.get(i))
   for(const {ids,n,area,w} of data){
     const rot=v()
     for(const [k,t] of w)rot.addScaledVector(n.clone().applyQuaternion(slots.get(k)),t)
     const now=normal(ids)
     const ratio=now.dot(rot.normalize())/area
     assert(Number.isFinite(ratio))
     if(ratio<0){flips++;const key=[...w.keys()].map(k=>mesh.skeleton.bones[k].name).sort().join(",");stats[key]=(stats[key]||0)+1}
     if(ratio<min){
       min=ratio
       worst=step+' '+ids.join(' ')+' '+[...w.keys()].map(k=>mesh.skeleton.bones[k].name).join(',')
     }
     samples++
   }
 },report(){return {side,component:thumb?'thumb':'palm and four fingers',vertices:keys.size,triangles:tri.length,samples,min,flips,stats,worst}}}
}
const hands=['L','R'].flatMap(s=>[surface(s),surface(s,true)])
for(let i=0;i<144;i++){
 const fist=i>=30&&i<92
 rig.right=wave(1,fist)
 rig.left=wave(-1,fist)
 solver.update(rig,1/60)
 scene.updateMatrixWorld(true)
 if(i%4===0||i===143)for(const hand of hands)hand.sample(i)
}
const report=hands.map(h=>h.report())
console.log(report)
for(const {min,flips,component} of report){
 assert(flips===0&&min>.05,'Collapsed or inverted glove triangles in '+component)
}
if(!process.argv[2])await writeFile('review/gloves.json',JSON.stringify({method:'Signed triangle area relative to bind, projected on the weighted bone-rotated rest normal. Wave, fist, wave.',report},null,2)+'\n')
