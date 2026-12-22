import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {Vector3,MeshBasicMaterial} from 'three'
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
const torso=bone('Torso')
// The tracker can recover the shoulder, elbow, wrist and fingers together.
// Their separate angular limits must not add up to a teleport at the distal middle finger bone.
const snapshot=side=>{
  const elbow=point('Forearm'+side),wrist=point('Hand'+side)
  const tip=point('Middle3'+side),palm=point('Middle1'+side).sub(wrist)
  const bend=palm.angleTo(wrist.clone().sub(elbow))*180/Math.PI
  return {elbow,wrist,tip,bend}
}
const run=(hz,n)=>{for(let i=0;i<n;i++)solver.update(rig,1/hz)}
const results=[]
for(const hz of [30,60,120]){
  for(const pose of [wave,reach]){
    rig.left=pose(-1)
    rig.right=pose(1)
    run(hz,hz)
    const targets=['L','R'].map(snapshot)
    Object.assign(rig,restRig())
    run(hz,.4*hz)
    const prior=['L','R'].map(snapshot)
    rig.left=pose(-1)
    rig.right=pose(1)
    const record={hz,pose:pose.name,firstTipSpeed:0,firstWristSpeed:0,maxFlexion:0,settled:0}
    for(let i=0;i<hz*.35;i++){
      run(hz,1)
      const now=['L','R'].map(snapshot)
      for(const [j,p] of now.entries()){
        if(!i){
          record.firstTipSpeed=Math.max(record.firstTipSpeed,hz*p.tip.distanceTo(prior[j].tip))
          record.firstWristSpeed=Math.max(record.firstWristSpeed,hz*p.wrist.distanceTo(prior[j].wrist))
        }
        record.maxFlexion=Math.max(record.maxFlexion,p.bend)
        if(i+1===Math.ceil(hz*.3))record.settled=Math.max(record.settled,p.tip.distanceTo(targets[j].tip))
      }
    }
    results.push(record)
  }
}

// Recreate the capture filter's 180 ms fade and 54 ms return while the
// torso is moving through the gesture. Measure the palm in forearm space.
function lean(t){
  torso.rotation.set(0,.55*Math.sin(3*t),-.83*.4*Math.sin(5*t),'ZXY')
  for(const side of [-1,1]){
    const key=side<0?'left':'right'
    const pose=wave(side),arm=restRig()[key]
    arm.confidence=t<.2?1:t<.8?Math.exp(-(t-.2)/.18):1-Math.exp(-(t-.8)/.054)
    for(const joint of ['elbow','wrist'])for(const k of ['x','y','z']){
      arm[joint][k]+=(pose[joint][k]-arm[joint][k])*arm.confidence
    }
    if(t<=.2||t>=.8)arm.hand=pose.hand
    rig[key]=arm
  }
}
const bends=[]
for(const hz of [30,60,120]){
  lean(0)
  run(hz,hz)
  let bend=0
  for(let i=0;i<1.6*hz;i++){
    lean(i/hz)
    run(hz,1)
    bend=Math.max(bend,snapshot('L').bend,snapshot('R').bend)
  }
  bends.push(bend)
}
console.table(results)
console.log('Peak wrist flexion on return while leaning, degrees',bends)

// From rest, speed divided by the frame interval approximates onset
// acceleration (cm/s²). Limit it independently of render frequency.
for(const r of results){
  const label=r.pose+' at '+r.hz+' Hz'
  assert(r.firstTipSpeed*r.hz<23000 && r.firstWristSpeed*r.hz<14500,'Abrupt recovery during '+label)
  assert(r.maxFlexion<58,'Wrist overflexed during '+label)
  assert(r.settled<.5,'Finger still >5 mm from target after 300 ms during '+label)
}
for(const bend of bends)assert(bend<45,'Palm overcompensated for forearm lag while leaning')
