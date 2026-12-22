import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {MeshBasicMaterial, Vector3} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {createServer} from 'vite'
import {Arms} from '../src/arms.ts'
import {attachments} from '../src/dynamics.ts'
import {restRig} from '../src/rig.ts'
import {wave,reach} from './gestures.mjs'

const server=await createServer({server:{middlewareMode:true,hmr:false},optimizeDeps:{noDiscovery:true},appType:'custom'})
const {Avatar}=await server.ssrLoadModule('/src/avatar.ts').finally(()=>server.close())
const file=await readFile(process.argv[2]||'public/Mimi.glb')
const loader=new GLTFLoader().register(parser=>({name:'NoTextures',loadMaterial:async i=>{
  const m=new MeshBasicMaterial()
  m.name=parser.json.materials[i].name
  return m
}}))
const {scene}=await loader.parseAsync(file.buffer.slice(file.byteOffset,file.byteOffset+file.byteLength),'')
const get=name=>scene.getObjectByName(name)
const torso=get('Torso')
const actor={
  scene,torso,head:get('Head'),legRig:get('LegRig'),pelvis:get('Pelvis'),
  reachArms:['L','R'].map(side=>[side,get('UpperArm'+side)]),bindRotations:new Map(['L','R'].map(s=>{const arm=get('UpperArm'+s);return [arm,arm.quaternion.clone()]})),
  springs:attachments(scene),arms:new Arms(scene),drivers:[],renderer:{render:()=>scene.updateMatrixWorld(true)}
}
const ribbons=actor.springs.filter(s=>s.node.name.startsWith('Cuff'))
const v=()=>new Vector3(), position=node=>node.getWorldPosition(v()), down=new Vector3(0,-1,0)
const vertices=(m,i)=>m.getVertexPosition(i,v()).applyMatrix4(m.matrixWorld)
// Sample the free cloth through glTF skinning, independently from the
// simulation direction. The sewn end belongs partly to the sleeve.
assert.equal(ribbons.length,4)
for(const s of ribbons){
  const name=s.node.name
  const p=position(s.node)
  const side=name.slice(-1),upper=get('UpperArm'+side),elbow=get('Forearm'+side),hand=get('Hand'+side)
  const list=[]
  scene.traverse(m=>{
    if(!m.isSkinnedMesh)return
    const {skinIndex,skinWeight}=m.geometry.attributes
    const j=m.skeleton.bones.indexOf(s.node)
    if(j<0)return
    for(let i=0;i<skinIndex.count;i++){
      for(let k=0;k<4;k++)if(skinIndex.getComponent(i,k)===j && skinWeight.getComponent(i,k)>.001){
        const pt=vertices(m,i)
        list.push({m,i,w:skinWeight.getComponent(i,k),d:pt.distanceTo(p)})
      }
    }
  })
  assert(list.length>30,name+' missing weighted silk')
  list.sort((a,b)=>a.d-b.d)
  const sample=list.filter(x=>x.d>list.at(-1).d-.7)
  const read=()=>sample.reduce((a,{m,i})=>a.add(vertices(m,i)),v()).divideScalar(sample.length)
  Object.assign(s,{p,list,upper,elbow,hand,name,read})
}
// Capsule clearance from the shoulder, elbow and wrist joint positions, cm.
// Keep the partially sewn transition in the report separately from free silk.
const distance=(p,a,b)=>{
  const ab=b.clone().sub(a)
  const t=p.clone().sub(a).dot(ab)/ab.lengthSq()
  return p.distanceTo(a.clone().addScaledVector(ab,Math.max(0,Math.min(t,1))))
}
const report={}
function sample(label,settled) {
  for(const s of ribbons){
    const {upper,elbow,hand,list,name}=s
    const a=position(upper),b=position(elbow),c=position(hand)
    const axis=s.read().sub(position(s.node))
    const rec=report[name]??={forearm:Infinity,upper:Infinity,seam:Infinity,maxStep:0,minLength:Infinity,maxLength:0}
    for(const {m,i,w} of list){
      const pt=vertices(m,i)
      if(w<.99){
        rec.seam=Math.min(rec.seam,distance(pt,a,b),distance(pt,b,c))
        continue
      }
      rec.forearm=Math.min(rec.forearm,distance(pt,b,c))
      rec.upper=Math.min(rec.upper,distance(pt,a,b))
    }
    rec.minLength=Math.min(rec.minLength,axis.length())
    rec.maxLength=Math.max(rec.maxLength,axis.length())
    if(s.previous)rec.maxStep=Math.max(rec.maxStep,s.previous.angleTo(axis))
    s.previous=axis
    if(settled){
      rec[label]=axis.angleTo(down)*180/Math.PI
      if(label==='still')s.initial=axis
      if(label==='return')rec.returnError=axis.distanceTo(s.initial)
    }
  }
}
function run(r,label,n=90){
  for(let i=0;i<n;i++){
    Avatar.prototype.draw.call(actor,{...restRig(),...r},i/60,1/60,1)
    sample(label,i===n-1)
  }
}
run({},'still')
run({left:wave(-1),right:wave()},'wave')
run({left:reach(-1),right:reach()},'reach')
run({left:wave(-1),right:reach(),lean:.39,turn:-.49},'lean')
run({left:reach(-1),right:wave(),lean:-.42,turn:.49},'turn')
run({},'return')
console.table(Object.fromEntries(Object.entries(report).map(([name,row])=>
  [name,Object.fromEntries(Object.entries(row).map(([key,val])=>[key,+val.toFixed(3)]))])))
for(const [name,r] of Object.entries(report)){
  assert(r.forearm>2.95 && r.upper>3.15,name+' entered the arm capsules')
  assert(r.still<36 && r.wave<48 && r.reach<65,name+' tips failed to hang downward')
  assert(r.maxLength-r.minLength<.003 && r.returnError<.05,name+' stretched or failed to settle')
  assert(r.maxStep<.75,name+' flipped in one frame')
}
for(const side of ['L','R']){
  const inner=report['CuffInner'+side],outer=report['CuffOuter'+side]
  assert(outer.still>inner.still+2 && outer.maxLength>inner.maxLength,'Ribbon fan collapsed')
}

// Translate the performer with arms fixed. A rigidly parented ribbon would
// not deflect, and an undamped one would still move after stopping.
const axes=ribbons.map(s=>s.read().sub(position(s.node)).normalize())
const peak=axes.map(()=>0)
for(let frame=0;frame<180;frame++){
  torso.position.x=frame<60?6*Math.sin(frame*Math.PI/30):0
  for(const [i,s] of ribbons.entries()){
    s.update(torso,1/60,1)
    s.node.updateWorldMatrix(true,false)
    const angle=axes[i].angleTo(s.read().sub(position(s.node)))
    peak[i]=Math.max(peak[i],angle)
    if(frame===179){
      assert(peak[i]>.012 && peak[i]<.45,s.name+' missing or excessive inertial response')
      assert(angle<.006,s.name+' still oscillates after stopping')
    }
  }
}
for(const [i,s] of ribbons.entries())report[s.name].peakInertiaRad=peak[i]
if(!process.argv[2])await writeFile('review/ribbons.json',JSON.stringify({frames:540,unit:'cm, degrees unless specified',report},null,2)+'\n')
