import { Matrix4, Object3D, Quaternion, Vector3 } from 'three'
import type { Arm, Point, Rig } from './rig'

const xAxis = new Vector3(1,0,0), up = new Vector3(0,1,0), down = new Vector3(0,-1,0)
const unit = (n:number)=>Math.max(0,Math.min(1,n))
const clamp = (n:number,a:number,b:number)=>Math.max(a,Math.min(b,n))
const difference = (b:Vector3,a:Vector3)=>b.clone().sub(a)
const rotation = (axis:Vector3,angle:number)=>new Quaternion().setFromAxisAngle(axis,angle)
const world = (p:Point)=>new Vector3(p.x,-p.y,-p.z)
const inverse = (q:Quaternion)=>q.clone().invert()
const project = (v:Vector3,axis:Vector3)=>v.clone().addScaledVector(axis,-axis.dot(v))
const aim = (a:Vector3,b:Vector3)=>new Quaternion().setFromUnitVectors(a,b)
const digits = ['Thumb','Index','Middle','Ring','Pinky']

function swing(a:Vector3,b:Vector3,max:number) {
  const q = aim(a,b)
  const limit = max/Math.max(.001,2*Math.acos(clamp(q.w,-1,1)))
  return limit<1 ? new Quaternion().slerp(q,limit) : q
}

function twist(from:Vector3,to:Vector3,axis:Vector3) {
  const a = project(from,axis), b = project(to,axis)
  return Math.atan2(a.clone().cross(b).dot(axis),a.dot(b))
}

class Joint {
  node:Object3D
  origin:Vector3
  rest:Quaternion
  private velocity = new Vector3()
  constructor(root:Object3D,name:string,side:number) {
    const suffix = side>0?'L':'R'
    const node = root.getObjectByName(name+suffix) ?? root.getObjectByName(name+'.'+suffix)
    if (!node) throw new Error('Missing arm joint '+name+'.'+suffix)
    this.node = node
    this.origin = node.getWorldPosition(new Vector3())
    this.rest = node.getWorldQuaternion(new Quaternion())
  }

  // Critically damped angular spring in parent space. The rotation vector
  // follows the shorter arc and retains velocity across tracking loss.
  setWorld(parent:Quaternion,q:Quaternion,dt:number,omega:number,maxSpeed=18,targetParent=parent) {
    const local = inverse(targetParent).multiply(q)
    const current = this.node.quaternion
    if (!dt) {
      current.copy(local)
      this.velocity.set(0,0,0)
    } else {
      const error = local.multiply(inverse(current))
      const delta = new Vector3(error.x,error.y,error.z)
      const angle = 2*Math.atan2(delta.length(),Math.abs(error.w))
      delta.setLength(error.w<0?-angle:angle)
      const e = Math.exp(-omega*dt)
      const step = delta.clone().multiplyScalar(1-(1+omega*dt)*e).addScaledVector(this.velocity,dt*e)
      this.velocity.multiplyScalar((1-omega*dt)*e).addScaledVector(delta,omega*omega*dt*e)
        .clampLength(0,maxSpeed)
      const distance = Math.min(step.length(),maxSpeed*dt)
      if (distance>1e-8) current.premultiply(rotation(step.normalize(),distance)).normalize()
    }
    return parent.clone().multiply(this.node.quaternion)
  }
}

function palmBasis(index:Vector3,middle:Vector3,pinky:Vector3,side:number) {
  const mLen = middle.length()
  if (mLen < 1e-4) return null
  const y = middle.clone().negate().divideScalar(mLen)
  const x = project(difference(pinky,index).multiplyScalar(side),y)
  // Relax edge-on palm rejection so angled/non-dominant hands keep tracking fingers smoothly.
  if (x.lengthSq() < (0.09 * mLen) ** 2) return null
  x.normalize()
  const z = x.clone().cross(y)
  return new Quaternion().setFromRotationMatrix(new Matrix4().makeBasis(x,y,z)).normalize()
}

// Work in a torso-aligned frame, in centimeters relative to the shoulder.
// Hourglass bodice/bust/narrow-waist/skirt-bell profile so resting elbows drop beside the corset
// instead of hitting a phantom waist barrel while bust and skirt stay clear.
function clearance(x:number,y:number,width:number) {
  const bust = Math.exp(-(((y + 4) / 10) ** 2))
  const waistPinch = smoothstep(-8, -22, y) * (1 - smoothstep(-25, -34, y))
  const flare = unit((-y - 26) / 15)
  const radius = width + 2.8 + flare * 12.8 - waistPinch * Math.max(0, width - 7.4) + 2.0 * bust + 4.5 * unit((y - 17) / 11)
  return Math.sqrt(Math.max(0, radius * radius - x * x)) * (1 - 0.26 * flare) * unit((51 - y) / 10)
}

function smoothstep(e0:number,e1:number,x:number){const t=unit((x-e0)/(e1-e0||1e-6));return t*t*(3-2*t)}
function wrapPi(a:number){return Math.atan2(Math.sin(a),Math.cos(a))}

function solveArm(a:Arm,shoulder:number,torso:Quaternion,upper:number,lower:number,previous:Vector3,lag:Vector3,
  goal:Vector3,dt:number,releasing:number,prevAxis:Vector3,prevPole:Vector3) {
  const side = Math.sign(shoulder), width = Math.abs(shoulder)
  const local = inverse(torso)
  const scale = (upper+lower)/540
  const visible = unit(a.confidence*1.7)
  const hint = world(a.elbow).multiplyScalar(scale).applyQuaternion(local)
  const wrist = world(a.wrist).multiplyScalar(scale).applyQuaternion(local)
  // Fit the two measured directions to Mimi's limb lengths separately.
  // A short projected segment must not manufacture a deep elbow fold.
  const segment = difference(wrist,hint)
  if (visible && hint.length() > 8 && segment.length() > 7) {
    const trust = visible*smoothstep(.35,.9,a.elbowVis??1)
    const measured = hint.clone().setLength(upper).add(segment.setLength(lower))
    wrist.lerp(measured,trust*.82)
  }
  // Smooth hand-axis elbow assist (stronger when Pose elbow is cropped offscreen in desk webcams!).
  const handVis = smoothstep(0.12, 0.38, visible)
  if (a.hand?.length === 21 && handVis > 0) {
    const hAxis = world(a.hand[9]).sub(world(a.hand[0])).applyQuaternion(local)
    if (hAxis.lengthSq() > 1e-4) {
      hAxis.normalize()
      const elbowVis = a.elbowVis ?? 1
      const assistW = .38 * (1 - smoothstep(.12,.65,elbowVis)) * handVis
      const idealElbow = wrist.clone().addScaledVector(hAxis, -lower)
      hint.lerp(idealElbow, assistW)
    }
  }
  // The wrist alone can clear the forehead while the fingers disappear
  // into the beret. Test the swept hand at the palm and the fingertips.
  if(a.hand?.length===21 && handVis>0) {
    const axis=world(a.hand[9]).sub(world(a.hand[0])).applyQuaternion(local).normalize()
    let advance=0
    for(const length of [0,7,13]){
      const x=shoulder+wrist.x+length*axis.x, y=wrist.y+length*axis.y
      const near=(1-smoothstep(11,21,Math.abs(x)))*smoothstep(11,22,y)*(1-smoothstep(38,49,y))
      advance=Math.max(advance,near*(20-wrist.z-length*axis.z))
    }
    wrist.z+=advance*handVis
  }
  // A lowered arm hangs toward world gravity. The near arm rests on the
  // outer folds of the skirt while the far arm can swing away from it.
  const gravity = down.clone().applyQuaternion(local)
  const out = clamp(side*(gravity.x*14+lag.x),-.5,4.2)
  // As the shoulders rotate past the hips, the back of the bell
  // comes forward on one side. Ease only that resting wrist outward.
  const approach = unit(-side*xAxis.clone().applyQuaternion(torso).z*4.5)
  const sweep = 3.2*approach*approach*(3-2*approach)
  // Natural standing drape: elbows drop snug beside the corset (~8-10°), hands glide cleanly outside the skirt bell.
  const relaxed = new Vector3(side*(13.8+out*0.30+sweep*0.65),-upper-lower+4.2,2.4+lag.z)
  wrist.lerp(relaxed,1-visible)
  hint.lerp(new Vector3(side*(-5.5+out*.12),-upper+1.0,-.8+lag.z*.3),1-visible)
  // Guide the return through the same collision checks as a measured
  // reach. Direct angle interpolation can cut through the skirt.
  if (dt) wrist.lerp(goal,(1-visible)*Math.exp(-dt*(9.5+10*unit((14-side*goal.x)/8))))
  // Release a crossed arm in front of the bodice before letting it fall.
  // New landmarks replace the previous target, so retain some clearance
  // per measurement even on high refresh rate displays.
  const releaseWeight = releasing*Math.max(.74*visible,1-Math.exp(-dt*80))
  const cross = unit((14-side*goal.x)/13)*unit((2-goal.y)/11)*releaseWeight
  wrist.z += Math.max(0,43-wrist.z)*cross
  wrist.y += Math.max(0,-10-wrist.y)*cross

  // AAOS strict elbow flexion ROM [0°, 145°] determines minimum shoulder-to-wrist radius.
  const elbowMinDist = Math.sqrt(Math.max(1, upper*upper + lower*lower + 2*upper*lower*Math.cos(145*Math.PI/180)))
  const minReach = Math.max(Math.abs(upper-lower)+.1, elbowMinDist)
  const reach = upper+lower-.05
  let best = Infinity
  const elbow = new Vector3(), end = new Vector3(), test = new Vector3()
  let chosenPole = new Vector3(side*.35,-1,-.42).normalize()
  let chosenAxis = new Vector3(0,-1,0)

  // Evaluate all 5 projection steps and softmin-blend to avoid discrete 9% wrist pops!
  const stepElbows: Vector3[] = [], stepEnds: Vector3[] = [], stepCosts: number[] = []
  for (let step=0;step<=4;step++) {
    const target = wrist.clone()
    target.x *= 1-step*.09
    target.y *= 1-step*.09
    const low = unit((-target.y-24)/17)
    const outward = unit((side*target.x+width-3)/12)*low
    target.x += side*outward*Math.max(0,14.2-side*target.x)*unit((17-target.z)/12)
    const front = clearance(target.x+shoulder,target.y,width)
    target.z += unit(front/7)*Math.max(0,front-target.z)
    if (target.z < -reach * .55) target.z = -reach * .55
    if (target.lengthSq()<.001) target.z = 1
    let len = target.length()
    if (len > reach * .998) {
      const over = (len - reach * .998) / (reach * .002)
      len = reach * .998 + reach * .002 * Math.tanh(over)
    }
    target.setLength(clamp(len, minReach, reach))
    const distance = target.length(), axis = target.clone().normalize()
    const along = (upper*upper-lower*lower+distance*distance)/(2*distance)
    const radius = Math.sqrt(Math.max(0,upper*upper-along*along))
    const center = axis.clone().multiplyScalar(along)
    const carriedPole = project(prevPole.clone().applyQuaternion(aim(prevAxis, axis)), axis)
    const fallback = project(new Vector3(side*.35,-1,-.42),axis)
    if (fallback.lengthSq()<1e-6) fallback.copy(project(xAxis,axis))
    fallback.normalize()
    const fallbackMix = 0.22 + 0.42 * (1 - visible)
    const stablePole = carriedPole.lengthSq()>1e-5
      ? carriedPole.normalize().lerp(fallback, fallbackMix).normalize()
      : fallback
    const obsPole = project(hint,axis)
    // Allow rest hint (when visible === 0) to actually tuck the standing elbow neatly beside the corset!
    const obsWeight = smoothstep(upper*.04, upper*.18, obsPole.length()) * (0.68 + 0.32 * visible)
    const pole = stablePole.clone()
    if (obsPole.lengthSq()>1e-6 && obsWeight>0) {
      pole.lerp(obsPole.normalize(), obsWeight)
      if (pole.lengthSq()<1e-6) pole.copy(stablePole)
      pole.normalize()
    }
    const poleScaled = pole.clone().multiplyScalar(radius)
    const lateral = axis.clone().cross(poleScaled)

    const evalAngle = (angle:number) => {
      test.copy(center).addScaledVector(poleScaled,Math.cos(angle)).addScaledVector(lateral,Math.sin(angle))
      const backRatio = -test.z / Math.max(1, upper)
      const backPenalty = backRatio > .80 ? 60 * (backRatio - .80)**2 : 0
      let cost = 7*angle*angle+.025*test.distanceToSquared(previous)+step*step*28+backPenalty
      for (const t of [-.46,-.22,0,.33,.67,1]) {
        const f = Math.max(0,t)
        const x = shoulder+test.x*(1-Math.abs(t))+target.x*f
        const y = test.y*(1-Math.abs(t))+target.y*f
        const z = test.z*(1-Math.abs(t))+target.z*f
        const gap = clearance(x,y,width)*(t<0 ? unit(y/10+1) : 1)
        if (gap>0) cost += 4*Math.max(0,gap-z)**2
      }
      return cost
    }

    let sBest = Infinity, bestAngle = 0
    for (let i=0;i<48;i++) {
      const angle = (i%2===0?1:-1)*Math.ceil(i/2)*Math.PI/24
      const cost = evalAngle(angle)
      if (cost<sBest) { sBest = cost; bestAngle = angle }
    }
    let spanAng = Math.PI / 24
    for (let ref=0;ref<3;ref++) {
      const cL = evalAngle(bestAngle - spanAng * 0.5)
      const cR = evalAngle(bestAngle + spanAng * 0.5)
      if (cL < sBest && cL <= cR) { sBest = cL; bestAngle -= spanAng * 0.5 }
      else if (cR < sBest) { sBest = cR; bestAngle += spanAng * 0.5 }
      spanAng *= 0.5
    }
    stepElbows.push(center.clone().addScaledVector(poleScaled,Math.cos(bestAngle)).addScaledVector(lateral,Math.sin(bestAngle)))
    stepEnds.push(target)
    stepCosts.push(sBest)
    if (sBest<best) best = sBest
  }
  let wSum = 0
  elbow.set(0,0,0); end.set(0,0,0)
  for (let s=0;s<stepCosts.length;s++) {
    const w = Math.exp(-(stepCosts[s] - best) / 2.2)
    elbow.addScaledVector(stepElbows[s], w)
    end.addScaledVector(stepEnds[s], w)
    wSum += w
  }
  elbow.divideScalar(wSum); end.divideScalar(wSum)
  const endLen = clamp(end.length(), minReach, reach)
  if (end.lengthSq() > 1e-6) end.setLength(endLen)
  const finalAxis = end.clone().normalize()
  const finalAlong = (upper*upper - lower*lower + endLen*endLen) / (2*endLen)
  const finalRadius = Math.sqrt(Math.max(0, upper*upper - finalAlong*finalAlong))
  const finalPole = project(elbow, finalAxis)
  if (finalPole.lengthSq() > 1e-6) {
    finalPole.setLength(finalRadius)
    elbow.copy(finalAxis).multiplyScalar(finalAlong).add(finalPole)
    chosenPole = finalPole.clone().normalize()
    chosenAxis = finalAxis
  }
  goal.copy(end)
  previous.copy(elbow)
  if (chosenPole.lengthSq() > .5) prevPole.copy(chosenPole)
  if (chosenAxis.lengthSq() > .5) prevAxis.copy(chosenAxis)
  return {
    upper:elbow.clone().normalize().applyQuaternion(torso),
    lower:end.sub(elbow).normalize().applyQuaternion(torso),
  }
}

// Measure flexion in the palm frame. Keep tight fists active even when
// fingertips curl back behind the knuckle plane (z >= 0).
function folded(p:Vector3[],i:number){
  const k=1+4*i
  const end=difference(p[k+3],p[k])
  const length=p[k+1].distanceTo(p[k])+p[k+2].distanceTo(p[k+1])+p[k+3].distanceTo(p[k+2])
  const norm=Math.max(1,length)
  // A straight digit can point at the lens. Only close it when the
  // knuckle-to-tip chord shortens, confirming an actual joint bend.
  const bend = 1-smoothstep(.66,.94,end.length()/norm)
  return bend*unit((end.y/norm+.30)*3.4)*unit((.20-end.z/norm)*4)
}

// Joint directions in the hand's rest frame. The two pairs of chains
// converge at the pads with the original phalanx lengths, without scaling.
const indexContact=[
 [[-.640,-.591,-.480],[-.495,-.76,-.44],[.066,-.94,-.336]],
 [[-.326,-.898,-.231],[-.57,.247,-.812],[.003,.992,-.097]],
]
const littleContact=[
 [[-.291,-.519,-.792],[.87,-.368,-.34],[.928,-.353,-.096]],
 [[.018,-.622,-.783],[-.237,.733,-.638],[-.635,.746,.15]],
]
const ramp=(x:number)=>{const u=unit(x);return u*u*(3-2*u)}
function contact(p:Vector3[],i:number){
  // Metric depth can fluctuate by a centimetre even with both pads touching.
  // Require neighbouring digits to be extended to avoid closing a fist on a pinch.
  const near=ramp((43-p[4].distanceTo(p[4*i+4]))/10)
  const open=i===1?1-folded(p,2):1-folded(p,3)
  return near*open*ramp((p[4*i+4].y-p[4*i+1].y+46)/25)
}

class ArmChain {
  side:number
  clavicle:Joint
  upper:Joint
  lower:Joint
  hand:Joint
  elbowBend?:Object3D
  private foreBindLocal:Quaternion
  private elbowBindLocal?:Quaternion
  fingers:Joint[][]
  upperBind:Vector3
  lowerBind:Vector3
  palmBind:Quaternion
  torsoBind:Quaternion
  private deltoid?:Object3D
  private deltoidBind?:Quaternion
  private ulna?:Object3D
  lastElbow:Vector3
  private shoulderLocal:Vector3
  private follower:Vector3
  private goal = new Vector3()
  private roots:Vector3[]
  private lengths:number[][]
  private engagement = 0
  private confidence = 0
  private prevAxis = new Vector3(0,-1,0)
  private prevPole:Vector3
  private smoothPalm?:Quaternion
  private smoothPalmAge = 0
  roll:number
  initialized = false

  constructor(root:Object3D,side:number) {
    this.side = side
    const bone = (name:string)=>new Joint(root,name,side)
    this.clavicle = bone('Clavicle')
    this.upper = bone('UpperArm')
    this.lower = bone('Forearm')
    this.hand = bone('Hand')
    const suffix = side>0?'L':'R'
    this.elbowBend = root.getObjectByName('ElbowBend'+suffix) ?? root.getObjectByName('ElbowBend.'+suffix)
    this.deltoid = root.getObjectByName('Deltoid'+suffix) ?? root.getObjectByName('Deltoid.'+suffix)
    this.deltoidBind = this.deltoid?.quaternion.clone()
    this.ulna = root.getObjectByName('Ulna'+suffix) ?? root.getObjectByName('Ulna.'+suffix)
    this.foreBindLocal = this.lower.node.quaternion.clone()
    this.elbowBindLocal = this.elbowBend?.quaternion.clone()
    this.fingers = digits.map(name=>[1,2,3].map(i=>bone(name+i)))
    this.upperBind = difference(this.lower.origin,this.upper.origin)
    this.lowerBind = difference(this.hand.origin,this.lower.origin)
    const base = (i:number)=>difference(this.fingers[i][0].origin,this.hand.origin)
    this.palmBind = palmBasis(base(1),base(2),base(4),side) ?? new Quaternion()
    this.roots=this.fingers.map((_,i)=>base(i).applyQuaternion(inverse(this.palmBind)))
    this.lengths=this.fingers.map(([a,b,c],i)=>[a.origin.distanceTo(b.origin),b.origin.distanceTo(c.origin),i===0?1.76:1.51])
    this.torsoBind = this.clavicle.node.parent!.getWorldQuaternion(new Quaternion())
    this.lastElbow = this.upperBind.clone()
    this.prevPole = new Vector3(side*.35,-1,-.42).normalize()
    this.roll = -side*.08
    this.shoulderLocal = this.clavicle.node.parent!.worldToLocal(this.upper.origin.clone())
    this.follower = this.upper.origin.clone()
  }

  update(a:Arm,dt:number) {
    const side = this.side
    const parent = this.clavicle.node.parent!.getWorldQuaternion(new Quaternion())
    const torso = parent.clone().multiply(inverse(this.torsoBind))
    const anchor = this.shoulderLocal.clone().applyMatrix4(this.clavicle.node.parent!.matrixWorld)
    this.follower.lerp(anchor,this.initialized ? 1-Math.exp(-dt*9) : 1)
    const lag = difference(this.follower,anchor).applyQuaternion(inverse(torso)).clampLength(0,3)
    const step = this.initialized ? dt : 0
    const drive = unit(a.confidence*1.7)
    const deficit = Math.max(0,drive-this.engagement)
    const span = dt*76, decay = Math.exp(-span)
    this.engagement += (drive-this.engagement)*(1-decay)
    const ramp = 1-deficit*(1-decay)*(2-.5*deficit*(1+decay))/span
    const releasing = Math.max(1-drive,unit((this.confidence-a.confidence)*10))
    this.confidence += (a.confidence-this.confidence)*(this.initialized ? 1-Math.exp(-dt*7) : 1)
    const {upper,lower} = solveArm(a,this.upper.origin.x,torso,this.upperBind.length(),this.lowerBind.length(),this.lastElbow,lag,this.goal,step,releasing,this.prevAxis,this.prevPole)
    const handDrive = a.hand ? 1 : 0
    // 2:1 Scapulohumeral rhythm (clavicle rises ~1/3 of elevation above 30°) + subtle protraction across chest.
    const upperLocal = upper.clone().applyQuaternion(inverse(torso))
    const elev = Math.acos(clamp(-upperLocal.y, -1, 1))
    const scapElev = 0.22 * Math.max(0, elev - 0.60)
    const lift = clamp(-a.shrug*.0025 + Math.min(0.60, scapElev), -.22, .62)
    const protract = clamp((-side * upperLocal.x * 0.09 + Math.max(0, upperLocal.z - 0.15) * 0.12) * drive, -0.12, 0.16)
    // Right-hand rule around +Y: negative side angle protracts (+X right arm moves forward +Z)!
    const shoulder = torso.clone().multiply(rotation(new Vector3(0,1,0),-side*protract)).multiply(rotation(new Vector3(0,0,1),side*lift)).multiply(this.clavicle.rest)
    const shoulderQ = this.clavicle.setWorld(parent,shoulder,step,17+drive*54,4*ramp)
    const restUpper = this.upperBind.clone().normalize().applyQuaternion(torso)
    const upperDelta = aim(restUpper,upper).multiply(torso)
    const restLower = this.lowerBind.clone().normalize().applyQuaternion(upperDelta)
    // Remove the small sideways splay from the A-pose before bending.
    // The shortest arc now runs from the actual upper arm to the forearm.
    const hinge = aim(upper,lower)
    const foreDelta = hinge.multiply(aim(restLower,upper)).multiply(upperDelta)
    const straight = aim(down.clone().applyQuaternion(this.palmBind).applyQuaternion(foreDelta),lower)
    const palmDelta = straight.multiply(foreDelta)
    const carried = palmDelta.clone().multiply(this.palmBind)
    const points = a.hand?.length===21 ? a.hand.map(world) : undefined
    const rawObserved = points && palmBasis(points[5],points[9],points[17],side)
    // SLERP-damped palm frame holds cleanly up to 300 ms across edge-on rejects (prevents wrist snaps & finger dropouts).
    let observed:Quaternion|null = null
    if (rawObserved) {
      this.smoothPalmAge = 0
      if (!this.smoothPalm || !step) this.smoothPalm = rawObserved.clone()
      else this.smoothPalm.slerp(rawObserved, 1 - Math.exp(-step * 14))
      observed = this.smoothPalm.clone()
    } else if (this.smoothPalm && this.smoothPalmAge < 0.30) {
      this.smoothPalmAge += step
      observed = this.smoothPalm.clone()
    } else {
      this.smoothPalm = undefined
      this.smoothPalmAge = 0
    }
    const hanging = new Vector3(side*.39,-1,.18).applyQuaternion(torso).lerp(down,.17).normalize()
    let bend = swing(lower,hanging,.46*(1-drive)), targetRoll = -side*.08
    if (observed) {
      const desired = down.clone().applyQuaternion(observed)
      // Compute targetRoll & update this.roll FIRST so palmX/palmZ match the applied twist identically!
      if (desired.dot(lower) > -0.82) {
        const measured = xAxis.clone().applyQuaternion(observed).applyQuaternion(aim(desired,lower))
        const rawRoll = side*twist(xAxis.clone().applyQuaternion(carried),measured,lower)
        const prevSideRoll = side * this.roll
        const deltaRoll = Math.abs(rawRoll)<2.35 ? rawRoll-prevSideRoll : wrapPi(rawRoll - prevSideRoll)
        targetRoll = side * clamp(prevSideRoll + deltaRoll, -1.83, 1.83)
      } else {
        targetRoll = this.roll
      }
    }
    const rate = observed ? 38 : 10
    this.roll += clamp((targetRoll-this.roll)*(1-Math.exp(-rate*dt)),-dt*16,dt*16)
    if (observed) {
      const desired = down.clone().applyQuaternion(observed)
      // Elliptical anatomical wrist ROM cone in the live rolled palm frame (flex ±54°, radial 16°, ulnar 24°).
      const palmX = project(xAxis.clone().applyQuaternion(carried).applyQuaternion(rotation(lower, this.roll)), lower)
      if (palmX.lengthSq() > 1e-6) {
        palmX.normalize()
        const palmZ = palmX.clone().cross(lower).normalize()
        const fwd = Math.max(0.05, desired.dot(lower))
        const rawDev = Math.atan2(desired.dot(palmX), fwd)
        const rawFlex = Math.atan2(desired.dot(palmZ), fwd)
        const ulnarMax = 0.42, radialMax = 0.28
        const maxDev = rawDev >= 0 ? (side > 0 ? ulnarMax : radialMax) : (side > 0 ? radialMax : ulnarMax)
        const maxFlex = 0.94
        const u = rawDev / maxDev, v = rawFlex / maxFlex
        const r = Math.hypot(u, v)
        const s = r > 1e-6 ? Math.tanh(r) / r : 1
        const dev = u * s * maxDev
        const flex = v * s * maxFlex
        const clampedDir = lower.clone()
          .addScaledVector(palmX, Math.tan(dev))
          .addScaledVector(palmZ, Math.tan(flex))
          .normalize()
        bend = aim(lower, clampedDir)
      } else {
        bend = swing(lower, desired, 0.90)
      }
    }
    // Transfer most of the palm roll upstream of the wrist.
    const sleeve = upperDelta.clone().multiply(this.upper.rest)
    const upperQ = this.upper.setWorld(shoulderQ,sleeve,step,14+drive*68,9*ramp)
    if(this.deltoid && this.deltoidBind){
      this.deltoid.quaternion.copy(this.deltoidBind).slerp(this.upper.node.quaternion,.5)
    }
    const foreQ = rotation(lower,this.roll*.72).multiply(foreDelta).multiply(this.lower.rest)
    const lowerQ = this.lower.setWorld(upperQ,foreQ,step,12+drive*68,14.5*ramp,sleeve)
    // Half-angle volume-preserving elbow helper keeps bent elbows round at 95-140 deg flexion.
    if (this.elbowBend && this.elbowBindLocal) {
      // Keep pronation out of the point of the elbow. Interpolate only swing.
      const delta = inverse(this.foreBindLocal).multiply(this.lower.node.quaternion)
      delta.copy(aim(up,up.clone().applyQuaternion(delta)))
      // The proximal glove follows only the swing of the forearm. A gradual
      // blend down to the radius carries the rotation of the palm to the wrist.
      this.ulna?.quaternion.copy(this.elbowBindLocal).multiply(delta).normalize()
      this.elbowBend.quaternion.copy(this.elbowBindLocal).multiply(new Quaternion().slerp(delta, 0.5)).normalize()
    }
    const handDelta = bend.multiply(rotation(lower,this.roll)).multiply(palmDelta)
    const tracked = !!observed || (drive===1 && !releasing)
    const wristSpeed = tracked ? (18-10*unit(lowerQ.angleTo(foreQ)*2))*ramp : 18
    const wristParent = foreQ
    const handQ = this.hand.setWorld(lowerQ,handDelta.multiply(this.hand.rest),step,13+handDrive*63,wristSpeed,wristParent)
    const palm = handQ.clone().multiply(inverse(this.hand.rest)).multiply(this.palmBind)
    // Transform FRESH finger points by rawObserved (NOT lagged smoothPalm!) to prevent phantom splay/claw curl.
    const fingerFrame = rawObserved ?? observed
    if (fingerFrame && points) {
      const toPalm = inverse(fingerFrame)
      points.forEach(p=>p.applyQuaternion(toPalm))
    }
    // Find camera scale using the wrist and all four knuckles. The
    // detector's depth can be uncertain when the hand faces the camera.
    let image:Vector3[]|undefined
    if(fingerFrame && a.handImage?.length===21){
      let projected=0,measured=0
      for(let i=1;i<=4;i++){
        const v=this.roots[i].clone().applyQuaternion(fingerFrame)
        projected+=Math.hypot(v.x,v.y)
        const p=a.handImage[1+4*i]
        measured+=Math.hypot(p.x,p.y)
      }
      if(measured>.035)image=a.handImage.map(p=>world(p).multiplyScalar(projected/measured))
    }
    for (let i=0;i<5;i++) this.digit(i,handQ,palm,fingerFrame ? points : undefined,step,image,fingerFrame??undefined)
    this.initialized = true
  }

  private digit(i:number,hand:Quaternion,palm:Quaternion,points:Vector3[]|undefined,dt:number,image?:Vector3[],view?:Quaternion) {
    let parent = hand, previous = down, curl = 0, pipBend = 0
    const first = 1+4*i
    const rotations:Quaternion[]=[]
    const ray=new Vector3()
    let spread = this.side*(i-2.5)*.06
    const grip=points&&i!==0 ? folded(points,i) : 0
    const pinch=points&&(i===0||i===1)?contact(points,1):0
    const pinky=points&&(i===0||i===4)?contact(points,4)*(1-pinch):0
    const oppose=points&&i===0 ? ramp((this.side*points[4].x+66)/23)*
      Math.max(folded(points,1),folded(points,2),folded(points,3),folded(points,4)) : 0
    const tuck=points&&i===0 ? ramp((this.side*points[4].x+44)/38)*(1-oppose) : 0
    for (let j=0;j<3;j++) {
      const joint = this.fingers[i][j]
      const base = inverse(this.palmBind).multiply(joint.rest)
      const rest = up.clone().applyQuaternion(base)
      const v = points && difference(points[first+j+1],points[first+j]).normalize()
      let pose:Quaternion
      if (i===0) {
        // The thumb has a saddle joint and opposes the other four digits.
        if(v){
          // A depth inversion can push the thumb through the back of the hand.
          // Keep its base on the radial side. Preserve extension when upright.
          if(j===0){
            v.x=this.side*Math.min(this.side*v.x,-.24)
            v.z=Math.min(v.z,-.12)
          }else if(v.z>0 && this.side*v.x<.16){
            v.x-=this.side*.6*v.z
            v.z*=.2
          }
          if(oppose>0){
            const arc=j===0?new Vector3(-.28*this.side,-.34,-.90):
              j===1?new Vector3(.27*this.side,-.50,-.83):new Vector3(.73*this.side,-.64,-.24)
            // With two fingers raised the thumb reaches farther across to the ring.
            const reach=folded(points!,3)*(1-Math.max(folded(points!,1),folded(points!,2)))
            if(reach>0){
              const across=j===0?new Vector3(-.19*this.side,-.49,-.89):
                j===1?new Vector3(.30*this.side,-.48,-.79):new Vector3(.54*this.side,-.63,-.42)
              arc.lerp(across,reach)
            }
            // Oppose over the folded fingers instead of driving the pad into them.
            if(j===0)arc.z-=.22
            if(j===1)arc.z-=.27+.25*reach+.30*(1-folded(points!,4))*(1-reach)
            if(j===2)arc.z-=.16+.49*reach+.38*(1-folded(points!,4))*(1-reach)
            v.lerp(arc.normalize(),oppose*.97)
          }
          if(tuck>0){
            const arc=j===0?new Vector3(-.15*this.side,-.72,-.67):
              j===1?new Vector3(.68*this.side,-.73,-.28):new Vector3(.92*this.side,-.38,-.12)
            v.lerp(arc,tuck)
          }
          pose=swing(rest,v.normalize(),2.04)
        }else {
          // Opposed thumb rests alongside the index when no gesture is posed.
          const arc=j===0?new Vector3(-.31*this.side,-.85,-.39):
            j===1?new Vector3(-.09*this.side,-.94,-.32):new Vector3(.12*this.side,-.99,-.10)
          pose=aim(rest,arc.normalize())
        }
      } else {
        if (v) {
          if (!j) {
            spread = clamp(Math.atan2(v.x,Math.max(.14,-v.y)),-.36,.36)
            curl = clamp(Math.atan2(-v.z,Math.hypot(v.x,v.y)),-.21,1.54)
            // Collateral ligaments tighten in flexion, preventing splayed fists (single damping pass).
            spread *= 1 - 0.80 * unit(curl / 1.45)
            if(i===1)spread=this.side*Math.min(-.025,spread*this.side)
            if(i===2)spread=this.side*clamp(this.side*spread,.014,.065)
          } else {
            const hinge = new Vector3(Math.cos(spread),Math.sin(spread),0)
            const localBend = twist(previous,v,hinge)
            if (j===1) {
              pipBend = clamp(localBend, 0, 1.83) // PIP strict [0°, 105°]
              curl += pipBend
            } else {
              // FDP tendon coupling: DIP naturally follows ~0.68 * PIP, smoothing noisy fingertip occlusion.
              const dipMeas = clamp(localBend, 0, 1.40)
              const coupled = clamp(0.68 * pipBend, 0, 1.40)
              // A strong isolated tip bend should survive the noise prior even
              // with a straight middle joint. Keep the prior for small jitter.
              const independent = ramp((dipMeas - coupled - .12) / .52)
              const prior = (pinch || pinky) ? 0 : .58 * (1 - .72 * independent)
              curl += dipMeas + (coupled - dipMeas) * prior
            }
          }
          previous = v
        } else curl += [.105+i*.041,.084+i*.039,.035+i*.023][j]
        const goal=[1.52,3.30,4.53][j]+(i-2)*-.006
        if(j===0)spread=spread*(1-grip)+grip*this.side*(i-2.5)*.018
        const flex=curl+(goal-curl)*grip*.88
        pose = rotation(new Vector3(0,0,1),spread).multiply(rotation(xAxis,flex)).multiply(aim(rest,down))
      }
      if(pinch||pinky){
        const contactWeight=Math.max(pinch,pinky)
        const row=(pinch>=pinky?indexContact:littleContact)[i===0?0:1][j]
        const target=new Vector3(row[0]*this.side,row[1],row[2]).normalize()
        // Swing around the current direction and leave the phalanx roll intact.
        const actual=rest.clone().applyQuaternion(pose)
        pose.premultiply(aim(actual,target).slerp(new Quaternion(),1-contactWeight))
      }
      ray.addScaledVector(rest.clone().applyQuaternion(pose),this.lengths[i][j])
      rotations.push(pose.multiply(base))
    }
    // Correct the projected direction of the whole digit at its base.
    // The same rotation is applied to all links, preserving every bend,
    // segment length and the 3D contact solution when the pads touch.
    const correction=new Quaternion()
    if(image&&view&&Math.max(pinch,pinky)<1&&ray.lengthSq()>.1){
      const origin=this.roots[i].clone().applyQuaternion(view)
      const direction=ray.clone().applyQuaternion(view)
      const target=difference(image[first+3],origin)
      const reach=direction.length()
      const zz=reach*reach-target.x**2-target.y**2
      const depth=Math.sign(direction.z)*Math.sqrt(Math.max(0,zz))
      target.z=.67*direction.z+.33*depth
      if(target.lengthSq()>.1){
        const inv=inverse(view)
        const w=(1-Math.max(pinch,pinky))*(i===0 ? .88-.78*oppose-.4*tuck : .82-.50*grip)
        correction.copy(swing(ray.normalize(),target.applyQuaternion(inv).normalize(),i===0 ? .38 : i===2 ? .08 : .14))
          .slerp(new Quaternion(),1-w)
      }
    }
    for(let j=0;j<3;j++){
      const joint=this.fingers[i][j]
      const q = palm.clone().multiply(correction).multiply(rotations[j])
      // Follow the measured relative flexion, independent of wrist lag.
      const basis = j ? palm.clone().multiply(correction).multiply(rotations[j-1]) : hand
      parent = joint.setWorld(parent,q,dt,points ? 62 : 20,20,basis)
    }
  }
}

export class Arms {
  private left:ArmChain
  private right:ArmChain
  constructor(root:Object3D) {
    this.left = new ArmChain(root,-1)
    this.right = new ArmChain(root,1)
  }
  update(r:Rig,dt:number) {
    const step = clamp(dt,1/240,.1)
    this.left.update(r.left,step)
    this.right.update(r.right,step)
  }
}
