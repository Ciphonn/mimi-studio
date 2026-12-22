import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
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
const dir = name=>new Vector3(0,1,0).applyQuaternion(bone(name).getWorldQuaternion(new Quaternion()))
const upper=point('UpperArmL').distanceTo(point('ForearmL'))
const lower=point('ForearmL').distanceTo(point('HandL'))
const reachHeight=point('UpperArmL').y+.68*(upper+lower)
// Approximate the skirt's widening rings in the model's frontal plane,
// including the glove's inner and outer knuckles as well as the wrist.
function clearsSkirt(suffix) {
  for(const name of ['Hand','Thumb3','Index1','Pinky1','Index3','Middle3','Pinky3']){
    const p=point(name+suffix)
    if(p.y>=-52 || p.y < -73)continue
    const radius=16+Math.min(10,-p.y-52)
    assert(Math.hypot(p.x,p.z/.76)>radius+1,name+suffix+' intersects skirt')
  }
}
const run = (frames=30)=>{
  for(let i=0;i<frames;i++)solver.update(rig,1/60)
  scene.traverse(node=>{
    if(node.isBone) assert(Math.abs(node.quaternion.length()-1)<1e-4,node.name+' quaternion')
  })
  for(const suffix of ['L','R']){
    const elbow=point('Forearm'+suffix)
    assert(Math.abs(elbow.distanceTo(point('UpperArm'+suffix))-upper)<.01,'Upper length')
    assert(Math.abs(elbow.distanceTo(point('Hand'+suffix))-lower)<.01,'Forearm length')
  }
}
run()
const relaxed=point('HandL')
for(const side of ['L','R'])clearsSkirt(side)
assert(point('HandL').y < -60,'Resting arms')
rig.right=wave(1)
rig.left=wave(-1)
run()
const wrist=point('HandL'),middle=point('Middle1L')
assert(wrist.y>-13 && wrist.z>10,'Wave reaches face level')
assert(middle.y>wrist.y+6,'Palm points up')
assert(dir('Index1L').y>.85,'Finger points up')
assert(wrist.clone().multiply(new Vector3(-1,1,1)).distanceTo(point('HandR'))<.1,'Symmetric solve')
rig.right=wave(1,true)
run()
assert(dir('Index1L').z>.8 && dir('Index2L').y<-.8,'Independent finger articulation')
assert(dir('Index2R').y>.8,'Unaffected opposite hand')
rig.left=reach(-1)
run()
assert(point('HandR').y>reachHeight,'Overhead reach')
rig.right={...wave(),wrist:{x:-208,y:-190,z:45}}
run()
assert(point('HandL').z>13,'Avoid head penetration')
rig.right={...wave(),elbow:{x:-102,y:-211,z:0},wrist:{x:-246,y:-434,z:0}}
run()
const glove=point('HandL'),joint=point('ForearmL')
assert(glove.z>17 && joint.z>12,'A cross-face wave clears the forehead and hat')
const torso=bone('Torso')
let previous=point('ForearmL')
for(let i=0;i<180;i++){
  const t=i/22
  torso.rotation.set(0,Math.sin(t)*.6,Math.cos(t)*.3,'ZXY')
  rig.right.wrist={x:260*Math.sin(t),y:310*Math.cos(t),z:-120-60*Math.cos(2*t)}
  run(1)
  const current=point('ForearmL')
  assert(previous.distanceTo(current)<6,'Elbow jumped between poses')
  previous=current
}
// A dropped camera frame can remove all targets at once. Exercise both
// sides of the waist and check that a release accelerates before settling.
torso.rotation.set(0,0,0)
Object.assign(rig,restRig())
const crossed={...wave(),elbow:{x:-100,y:200,z:-100},wrist:{x:-300,y:273,z:-14}}
for(const [hz,pose] of [[30,reach(1)],[60,{...wave(1,true),shrug:-30}],[120,crossed]]){
  rig.right=pose
  run(60)
  const hand=point('HandL'), shoulder=point('UpperArmL'), finger=bone('Index2L').quaternion.clone()
  rig.right=restRig().right
  let first
  for(let i=0;i<1.5*hz;i++){
    solver.update(rig,1/hz)
    clearsSkirt('L')
    const delta=hand.distanceTo(point('HandL'))
    hand.copy(point('HandL'))
    if(i===0){
      first=delta
      assert(first>0 && first<3,'Release starts slowly')
      assert(shoulder.distanceTo(point('UpperArmL'))<.55,'Shoulder eases down')
      assert(finger.angleTo(bone('Index2L').quaternion)<.18,'Finger retains curl initially')
    }
    if(i===2)assert(delta>first,'Hand accelerates during release')
    if(i===Math.floor(.6*hz))assert(hand.distanceTo(relaxed)<5,'Wrist drops promptly')
  }
  assert(hand.distanceTo(relaxed)<.2,'Release converges to rest at '+hz+' Hz')
}
rig.right={...restRig().right,confidence:1}
run()
clearsSkirt('L')
// A fading observation still carries joint positions. Reproduce the
// tracker's 180 ms decay separately from a hard stop.
rig.right=crossed
run(60)
for(let i=1;i<=120;i++){
  const arm=restRig().right
  arm.confidence=Math.exp(-i/(120*.18))
  for(const joint of ['elbow','wrist'])for(const axis of ['x','y','z']){
    arm[joint][axis]+=(crossed[joint][axis]-arm[joint][axis])*arm.confidence
  }
  rig.right=arm
  solver.update(rig,1/120)
  clearsSkirt('L')
}
rig.right=wave()
run(10)
assert(point('HandL').distanceTo(wrist)<2,'Reacquiring a wave responds within 170 ms')
console.log('Arm checks passed. Rest, wave, curl, symmetry, reach, head and skirt clearance, joint stability, tracking loss.')
