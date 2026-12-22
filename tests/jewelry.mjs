// Cast horizontal rays from the skirt axis through every vertex of all fourteen swinging drops.
// Signed radial clearance from the outermost cloth hit, in centimetres.
// Sample the four-second movement at 30 Hz in the standard check and up to
// 60 Hz for the optional rate sweep. Measure radial depth along each ray.
import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {Ray,Vector3,MeshBasicMaterial} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {attachments} from '../src/dynamics.ts'
const hz=Number(process.env.MIMI_TRIM_RATE??60)
assert([24,30,60,120].includes(hz))
const stride=process.env.MIMI_TRIM_RATE?Math.max(1,hz/60):2
const model=await readFile(process.argv[2]||'public/Mimi.glb')
const loader=new GLTFLoader().register(parser=>({name:'Metal',loadMaterial:async i=>new MeshBasicMaterial({name:parser.json.materials[i].name})}))
const {scene}=await loader.parseAsync(model.buffer.slice(model.byteOffset,model.byteOffset+model.byteLength),'')
const torso=scene.getObjectByName('Torso')
const pelvis=scene.getObjectByName('Pelvis')
const springs=attachments(scene)
const v=()=>new Vector3(),ray=new Ray(),hit=v()
const cloth=[],probes={}
scene.traverse(m=>{
 if(!m.isSkinnedMesh||!m.skeleton.bones.includes(pelvis))return
 const {attributes:{position:pos,skinIndex},index}=m.geometry
 const pts=new Map()
 function vertex(i){
   if(!pts.has(i))pts.set(i,v())
   return pts.get(i)
 }
 const fabric=/^BODY($|_(LACE|SILK|SATIN|VELVET|VELVET_PILE)$)/.test(m.material.name)
 if(fabric){
   const triangles=[]
   for(let i=0;i<index.count;i+=3){
     const ids=[index.getX(i),index.getX(i+1),index.getX(i+2)]
     if(ids.some(j=>pos.getY(j)<-48)&&ids.every(j=>/^(Pelvis|Skirt|Dress)/.test(m.skeleton.bones[skinIndex.getX(j)].name)))triangles.push(ids.map(vertex))
   }
   cloth.push({triangles,pts,m})
 }
 // Trace both free streamers and their end caps against the pleats.
 for(let i=0;i<pos.count;i++){
   const bone=m.skeleton.bones[skinIndex.getX(i)]
   if(!/^BackTie/.test(bone.name)||pos.getY(i)>-54)continue
   const probe=probes[bone.name]??={samples:[],min:Infinity,rest:Infinity,tests:0}
   probe.samples.push({i,m})
 }
 if(!fabric){
   for(let i=0;i<pos.count;i++){
     const bone=m.skeleton.bones[skinIndex.getX(i)]
     if(!/^(Hip|Gem)(Front|Back)/.test(bone.name))continue
     // Check the entire swinging mesh, including links next to the pivot.
     const probe=probes[bone.name]??={samples:[],min:Infinity,rest:Infinity,tests:0}
     probe.samples.push({i,m})
   }
 }
})
const p=v()
// A triangle spans a contiguous arc around the waist. Include both end
// sectors and fall back to every angle if the arc could cross the origin.
const sectors=64
const azimuth=v=>Math.atan2(v.x,v.z+.35)*sectors/(2*Math.PI)
const unwrap=(x,ref)=>x-sectors*Math.round((x-ref)/sectors)
const bin=(y,t)=>y*sectors+(t+sectors)%sectors
function test(step){
 const inv=torso.matrixWorld.clone().invert(),bins=new Map()
 for(const {triangles,pts,m} of cloth){
   const transform=inv.clone().multiply(m.matrixWorld)
   for(const [i,v] of pts)m.getVertexPosition(i,v).applyMatrix4(transform)
   for(const tri of triangles){
     const [a,b,c]=tri
     const lo=Math.floor(Math.min(a.y,b.y,c.y)*4),hi=Math.floor(Math.max(a.y,b.y,c.y)*4)
     const A=azimuth(a),B=unwrap(azimuth(b),A),C=unwrap(azimuth(c),A)
     let left=Math.floor(Math.min(A,B,C)),right=Math.floor(Math.max(A,B,C))
     if(right-left>=sectors/2){left=0;right=sectors-1}
     for(let y=lo;y<=hi;y++)for(let t=left;t<=right;t++){
       const key=bin(y,t)
       if(!bins.has(key))bins.set(key,[])
       bins.get(key).push(tri)
     }
   }
 }
 for(const probe of Object.values(probes)){
   for(const {i,m} of probe.samples){
     m.getVertexPosition(i,p).applyMatrix4(m.matrixWorld).applyMatrix4(inv)
     ray.origin.set(0,p.y,-.35)
     ray.direction.subVectors(p,ray.origin).normalize()
     const radius=ray.origin.distanceTo(p)
     for(const [a,b,c] of bins.get(bin(Math.floor(4*p.y),Math.floor(azimuth(p))))||[]){
       if(Math.max(a.x*p.x,b.x*p.x,c.x*p.x)<0||Math.max((a.z+.35)*(p.z+.35),(b.z+.35)*(p.z+.35),(c.z+.35)*(p.z+.35))<0)continue
       if(!ray.intersectTriangle(a,b,c,false,hit))continue
       const margin=radius-ray.origin.distanceTo(hit)
       if(margin<probe.min){probe.min=margin;probe.worst=step}
       if(!step)probe.rest=Math.min(probe.rest,margin)
       probe.tests++
     }
   }
 }
}
for(let i=0;i<4*hz;i++){
 const t=i/hz
 torso.rotation.set(.18*Math.sin(t*3),.53*Math.sin(t*3.5),.26*Math.sin(t*5),'ZXY')
 for(const piece of springs)if(/^(Hip|Gem|Skirt|BackTie)/.test(piece.node.name))piece.update(torso,1/hz,1)
 scene.updateMatrixWorld(true)
 if(i%stride===0)test(i)
}
const report=Object.fromEntries(Object.entries(probes).map(([n,{samples,...q}])=>[n,{vertices:samples.length,...q}]))
console.table(report)
assert.equal(Object.keys(report).length,16)
let swinging=0
scene.traverse(mesh=>{
 if(!mesh.isSkinnedMesh)return
 const {skinIndex}=mesh.geometry.attributes
 for(let i=0;i<skinIndex.count;i++){
   const name=mesh.skeleton.bones[skinIndex.getX(i)].name
   if(/^(Hip|Gem)(Front|Back)/.test(name))swinging++
 }
})
const checked=Object.entries(report).reduce((n,[name,row])=>n+(name.startsWith('BackTie')?0:row.vertices),0)
assert.equal(checked,swinging,'Every vertex of every swinging drop must be included')
console.log('Hanging trim vertices',checked)
for(const [name,row] of Object.entries(report)){
 assert(row.vertices>20&&row.tests>1000&&Number.isFinite(row.rest),'Missing samples for '+name)
 assert(row.min>0,'Skirt covers hanging trim at '+name+' frame '+row.worst)
}
if(!process.argv[2]){
 const file=process.env.MIMI_TRIM_RATE?'review/jewelry-'+hz+'.json':'review/jewelry.json'
 await writeFile(file,JSON.stringify({hz,poses:4*hz/stride,unit:'cm',report},null,2)+'\n')
}
