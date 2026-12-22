import {Object3D, Quaternion, Vector3, Mesh, SkinnedMesh} from 'three'

// Blender is authored in centimetres. Directions and acceleration are integrated
// in world space so gravity is independent of head, shoulder and camera rotation.
const DOWN=new Vector3(0,-1,0), Y=new Vector3(0,1,0)
const GRAVITY=981
const clamp=(x:number,a:number,b:number)=>Math.min(b,Math.max(a,x))
const dotStep=(v:Vector3,n:Vector3)=>v.addScaledVector(n,-v.dot(n))
function cone(axis:Vector3,angle:number,d:Vector3){
  const dot=clamp(d.dot(axis),-1,1)
  if(dot>=Math.cos(angle))return false
  dotStep(d,axis)
  if(d.lengthSq()<1e-9)d.set(1,0,0).applyQuaternion(new Quaternion().setFromUnitVectors(DOWN,axis))
  d.setLength(Math.sin(angle)).addScaledVector(axis,Math.cos(angle))
  return true
}

// Rounded contact transition. Keeping the unconstrained spring separate
// from the projected geometry avoids velocity impulses at a moving stop.
function softCeiling(value:number,limit:number,band:number){
  const overlap=Math.max(0,band-Math.abs(value-limit))
  return Math.min(value,limit)-overlap*overlap/(4*band)
}

class Pendulum {
  dir=new Vector3()
  velocity=new Vector3()
  base=new Vector3()
  speed=new Vector3()
  accel=new Vector3()
  lastForce=new Vector3()
  ready=false
  reset(){
    this.ready=false
    this.velocity.setScalar(0)
    this.speed.setScalar(0)
    this.accel.setScalar(0)
  }
  step(anchor:Vector3,rest:Vector3,dt:number,amount:number,p:Response){
    const {length,stiffness,drag,limit,inertia}=p
    const force=DOWN.clone().multiplyScalar(GRAVITY/length).addScaledVector(rest,stiffness)
    if(!this.ready||dt<=0||dt>.30){
      this.reset()
      this.dir.copy(force).normalize()
      this.base.copy(anchor)
      this.lastForce.copy(force)
      this.ready=true
    }else{
      // Lower-cutoff differentiator absorbs 7 fps webcam step-jumps inside 30/60 fps rendering without 0.8G ringing spikes.
      const v=anchor.clone().sub(this.base).divideScalar(dt).clampLength(0,120)
      this.base.copy(anchor)
      const dv=v.sub(this.speed).multiplyScalar(1-Math.exp(-dt*10))
      this.speed.add(dv)
      this.accel.lerp(dv.divideScalar(dt),1-Math.exp(-dt*14)).clampLength(0,750)
      const measured=this.accel
      force.addScaledVector(measured,-inertia*amount/length)
      // Evaluate forces at both ends of each interval. Using the newest
      // measured acceleration for an entire slow frame leads the performer.
      const n=Math.ceil(dt*240), h=dt/n, decay=Math.exp(-drag*h/2)
      const axis=this.dir, vel=this.velocity
      const tangent=dotStep(this.lastForce.clone(),axis), old=new Vector3()
      for(let i=0;i<n;i++){
        // Symmetric half kicks with exact drag. Transport tangent velocity
        // along the arc so normalizing the rod doesn't dissipate energy.
        vel.multiplyScalar(decay).addScaledVector(tangent,h/2).clampLength(0,10)
        const speed=vel.length(), angle=speed*h, c=Math.cos(angle), s=Math.sin(angle)
        old.copy(axis)
        axis.multiplyScalar(c).addScaledVector(vel,speed>1e-9?s/speed:h).normalize()
        vel.multiplyScalar(c).addScaledVector(old,-speed*s)
        dotStep(tangent.lerpVectors(this.lastForce,force,(i+1)/n),axis)
        vel.addScaledVector(tangent,h/2).multiplyScalar(decay).clampLength(0,10)
        dotStep(vel,axis)
      }
      this.lastForce.copy(force)
    }
    if(cone(rest,limit,this.dir)){
      // Only cancel the outward velocity, so fabric can still slide along a stop.
      const inward=dotStep(rest.clone(),this.dir).normalize()
      this.velocity.addScaledVector(inward,-Math.min(0,this.velocity.dot(inward)))
    }
    return this.dir
  }
}

type Response={length:number;stiffness:number;drag:number;limit:number;inertia:number}
const preset=(length:number,stiffness:number,drag:number,limit:number,inertia:number):Response=>({length,stiffness,drag,limit,inertia})
// Physical length, restoring stiffness, damping, angular stop, inertia.
// Short stiff pieces intentionally travel far less than hanging metal or cloth.
const recipes:[RegExp,Response][]=[
  [/^SwingDropEar/,preset(7.8,0,8.0,1.38,.65)],
  [/^SwingDropHat0/,preset(4.55,0,9.8,1.28,.58)],
  [/^SwingDropHat/,preset(2.76,0,13.0,1.28,.52)],
  [/^SwingHatBow/,preset(5,210,14.5,.22,.62)],
  [/^SwingFringe/,preset(10,180,13.0,.16,.62)],
  [/^SwingSweep/,preset(12,95,9.5,.24,.76)],
  [/^SwingCurl1$/,preset(8.9,82,10.5,.34,.68)],
  [/^SwingCurl-1$/,preset(14,72,9.0,.38,.78)],
  [/^Bow\.?[LR]/,preset(16,42,8.8,.30,.80)],
  [/^Skirt[0-7]$/,preset(22,16,5.8,.42,1.35)],
  [/^Puff/,preset(8,95,10.5,.28,.72)],
  [/^CuffOuter/,preset(9,26,8.2,1.82,.75)],
  [/^CuffInner/,preset(7,34,9.2,1.73,.70)],
  [/^BackTie/,preset(10,28,7.8,.48,.95)],
  [/^Gem(Front|Back)Inner/,preset(4.25,16,10.0,.52,.75)],
  [/^GemFrontLong/,preset(9.6,12,7.6,.58,.85)],
  [/^Gem(Front|Back)Outer/,preset(6.2,16,8.8,.52,.78)],
  [/^Hip(Front|Back)/,preset(5.7,8,9.2,.56,.78)],
  [/^Bodice/,preset(10,360,16,.05,.65)]
]
// A gathered ponytail moves as one bundle through the shoulder. The
// exposed outer ends flex more freely than the dense core below it.
const tie=preset(17,40,7.5,.92,.92)
const gather=preset(17,14,6.2,1.00,1.05)
const tailPresets=[
  [tie,gather,preset(17,8,5.6,1.04,1.15)],
  [tie,gather,preset(17,6,5.4,1.06,1.20)]
]

// Conservative lateral reach of each 17 cm section (with sleeve margin).
// Floor at -0.58 so link 1 glides smoothly behind the shoulder without snapping past cone.
const span=[14,23,18],back=[-1,-1,1]
function contactLimit(i:number,depth:number,across:number,lift:number){
  const width=-softCeiling(-across,0,.49)
  const room=(back[i]-depth-width*span[i]-5*lift)/17
  return softCeiling(-softCeiling(-room,.58,.38),.53,.2)
}

// The cuff bone points straight down, but the two silk streamers fan out
// at different angles. Read the actual free edge from the weighted geometry.
class Ribbon{
  axis=DOWN.clone()
  upper:Object3D
  elbow:Object3D
  hand:Object3D
  private previous=new Vector3()
  private lastTarget=new Vector3()
  length:number
  outer:boolean
  constructor(node:Object3D,scene:Object3D){
    const side=node.name.slice(-1)
    this.outer=node.name.startsWith('CuffOuter')
    this.upper=node.parent!
    this.elbow=scene.getObjectByName('Forearm'+side)!
    this.hand=scene.getObjectByName('Hand'+side)!
    const anchor=node.getWorldPosition(new Vector3()),tips:Vector3[]=[]
    let longest=0
    scene.traverse(mesh=>{
      if(!(mesh instanceof SkinnedMesh))return
      const joint=mesh.skeleton.bones.findIndex(b=>b===node)
      if(joint<0)return
      const {skinIndex,skinWeight}=mesh.geometry.attributes
      for(let i=0;i<skinIndex.count;i++){
        if(skinIndex.getX(i)!==joint||skinWeight.getX(i)<.99)continue
        const offset=mesh.getVertexPosition(i,new Vector3()).applyMatrix4(mesh.matrixWorld).sub(anchor)
        tips.push(offset)
        longest=Math.max(longest,offset.length())
      }
    })
    if(longest){
      this.axis.setScalar(0)
      for(const tip of tips)if(tip.length()>longest-.72)this.axis.add(tip)
      this.axis.normalize()
    }
    this.length=longest
  }
  constrain(anchor:Vector3,d:Vector3,dt:number){
    const shoulder=this.upper.getWorldPosition(new Vector3())
    const bend=this.elbow.getWorldPosition(new Vector3())
    const wrist=this.hand.getWorldPosition(new Vector3())
    const along=bend.clone().sub(shoulder).normalize()
    const out=dotStep(anchor.clone().sub(bend),along).normalize()
    const away=out.clone().cross(along).multiplyScalar(this.upper.name.endsWith('L')?1:-1)
    const folded=clamp((.94-wrist.clone().sub(bend).normalize().dot(along))*.72,0,1)
    const sideways=d.dot(away)
    const front=d.dot(out)
    // A fold lifts the streamers off the elbow. Once clear of the
    // forearm, let the silk drape around the side of the cuff. A little
    // compliance in the stop preserves movement along the cloth.
    const edge=(this.outer?.14:.27)+folded*(this.outer?.48:.46)
    const tilt=-softCeiling(-sideways,-edge,.19)+.12*Math.tanh(3*(sideways-away.dot(DOWN)))
    const support=Math.max(.05,(this.outer?.23:.192)-tilt*(this.outer?.92:.79))
    const radial=-softCeiling(-front,-support,.18)+.13*Math.tanh(3*(front-out.dot(DOWN)))
    const local=new Vector3(d.dot(along),radial,tilt).normalize()
    if(!dt||dt>.30||this.previous.lengthSq()<.01)this.previous.copy(local)
    else{
      // Exact first-order response to a target travelling along a line.
      const t=16*dt, alpha=-Math.expm1(-t), end=1-alpha/t
      this.previous.multiplyScalar(1-alpha).addScaledVector(this.lastTarget,alpha-end).addScaledVector(local,end).normalize()
    }
    this.lastTarget.copy(local)
    return d.copy(along).multiplyScalar(this.previous.x).addScaledVector(out,this.previous.y).addScaledVector(away,this.previous.z).normalize()
  }
}

export class Attachment{
  node:Object3D
  rest:Quaternion
  bindWorld:Quaternion
  links=[new Pendulum()]
  points=[new Vector3(),new Vector3(),new Vector3()]
  ribbon?:Ribbon
  private elbow?:Object3D
  private curl?:Object3D
  private thighs:Object3D[]=[]
  private outwardDir:Vector3
  private neutral:number[]=[]
  tail:boolean
  outer:boolean
  response?:Response
  constructor(node:Object3D,response?:Response){
    this.node=node
    if(node.name==="SwingDropEar-1")this.curl=node.parent?.getObjectByName("SwingCurl-1")
    this.outwardDir=new Vector3(node.position.x,0,node.position.z)
    if(this.outwardDir.lengthSq()<1e-4)this.outwardDir.set(0,0,1)
    else this.outwardDir.normalize()
    this.rest=node.quaternion.clone()
    this.bindWorld=node.getWorldQuaternion(new Quaternion())
    this.response=response
    this.tail=node.name.startsWith('SwingTail')
    this.outer=node.name.endsWith('Outer')
    if(/^Skirt[0-7]$/.test(node.name)){
      let root:Object3D=node
      while(root.parent)root=root.parent
      for(const nm of ['ThighL','Thigh.L','ThighR','Thigh.R']){
        const th=root.getObjectByName(nm)
        if(th)this.thighs.push(th)
      }
    }
    if(this.tail){
      this.links.push(new Pendulum(),new Pendulum())
      const torso=node.parent?.parent
      this.elbow=torso?.getObjectByName(node.position.x>0?'ForearmL':'ForearmR')
      // Compensate the rounded stop at bind so the silhouette stays authored.
      this.neutral=span.map((_,i)=>softCeiling(0,contactLimit(i,node.position.z,0,0),.52))
    }
  }
  reset(){
    this.node.quaternion.copy(this.rest)
    for(const link of this.links)link.reset()
    for(const point of this.points)point.setScalar(0)
  }
  update(torso:Object3D,dt:number,amount:number){
    const node=this.node
    const parent=node.parent!.getWorldQuaternion(new Quaternion())
    const bind=parent.clone().multiply(this.rest)
    const motion=bind.clone().multiply(this.bindWorld.clone().invert())
    const anchor=node.getWorldPosition(new Vector3())
    if(this.tail){
      // Constrain the swing relative to the back, not the camera. Tips have
      // more inertia than roots, but keep a clear corridor behind the shoulders.
      const chest=torso.getWorldQuaternion(new Quaternion())
      const rotation=chest.clone().invert().multiply(motion)
      const f=new Vector3(0,0,1).applyQuaternion(rotation)
      const yaw=Math.atan2(f.x,f.z)
      // Keep the hair tie glued closely to the satin tie ring (.78 slerp instead of .555!).
      const direction=chest.clone().multiply(new Quaternion().setFromAxisAngle(Y,yaw*.34)).slerp(motion,.78)
      const inverse=direction.clone().invert()
      const local=(p:Vector3)=>p.applyQuaternion(chest.clone().invert())
      const forward=new Vector3(0,0,1).applyQuaternion(chest)
      const torsoW=torso.getWorldPosition(new Vector3())
      const root=local(anchor.clone().sub(torsoW))
      const side=Math.sign(node.position.x)
      const across=new Vector3(side,0,0).applyQuaternion(direction).dot(forward)
      const neutralWeight=Math.exp(-4*across**2-.01*(root.z-node.position.z)**2)
      // A raised arm brings the puff sleeve into the path of the locks.
      const height=this.elbow?local(this.elbow.getWorldPosition(new Vector3()).sub(torsoW)).y:-45
      const lift=clamp((height+26)/16,0,1)
      const rest=DOWN.clone().applyQuaternion(direction)
      let previous=rest
      let cursor=anchor.clone()
      const options=tailPresets[+this.outer]
      for(let i=0;i<3;i++){
        const axis=i===0?rest:previous.clone().lerp(DOWN,.24).normalize()
        const d=this.links[i].step(cursor,axis,dt,amount,options[i])
        const segment=d.clone()
        // Test the leading edge of the flare against the shoulder plane.
        const depth=root.z+cursor.clone().sub(anchor).dot(forward)
        const maxZ=contactLimit(i,depth,across,lift)
        const proposed=segment.dot(forward)
        // Keep 4 mm for the puff at the second link. The tie stays pinned.
        const room=i===1 ? .024 : 0
        const z=clamp(softCeiling(proposed,maxZ,.52)-this.neutral[i]*neutralWeight-room,-.99999,.99999)
        if(Math.abs(proposed-z)>1e-9){
          segment.addScaledVector(forward,-proposed).setLength(Math.sqrt(1-z*z)).addScaledVector(forward,z)
          // Remove outward momentum progressively as the lock touches the back.
          const speed=this.links[i].velocity
          const normal=dotStep(forward.clone(),d).normalize()
          const contact=clamp((proposed-maxZ+.52)/1.04,0,1)
          speed.addScaledVector(normal,-Math.max(0,speed.dot(normal))*(1-Math.exp(-32*dt*contact)))
        }
        // A short bend radius at the tie avoids folding the highlight
        // strips back over the scalp on abrupt turns.
        const angle=segment.angleTo(previous),limit=i===0?.56:.54
        if(angle>limit-.46)cone(previous,softCeiling(angle,limit,.46),segment)
        previous=segment
        cursor.addScaledVector(segment,17)
        this.points[i].copy(cursor).sub(anchor).applyQuaternion(inverse)
        this.points[i].y+=17*(i+1)
      }
      node.quaternion.copy(parent).invert().multiply(direction)
      return
    }
    if(this.ribbon){
      const rest=this.ribbon.axis.clone().applyQuaternion(motion)
      const step=this.links[0].ready?dt:0
      const dir=this.links[0].step(anchor,rest,dt,amount,this.response!)
      const target=this.ribbon.constrain(anchor,dir.clone(),step)
      const swing=new Quaternion().setFromUnitVectors(rest,target)
      node.quaternion.copy(parent).invert().multiply(swing).multiply(bind)
      return
    }
    const rest=DOWN.clone().applyQuaternion(motion)
    const d=this.links[0].step(anchor,rest,dt,amount,this.response!)
    const target=d.clone()
    const local=target.applyQuaternion(motion.clone().invert())
    if(node.name.startsWith('SwingDropEar')){
      // Tighter inward stop after ear tuck surgery so earring never swings into jaw.
      const side=Math.sign(node.position.x)
      local.x=-side*softCeiling(-side*local.x,.18,.045)
      local.y=softCeiling(local.y,-.42,.064)
      if(this.curl){
        const reach=DOWN.clone().applyQuaternion(this.curl.quaternion).z
        local.normalize()
        const stop=1.25*reach-.24
        const z=-softCeiling(-local.z,-stop,.045)
        local.setZ(0).setLength(Math.sqrt(1-z*z)).setZ(z)
      }
    }else if(node.name.startsWith('SwingCurl')){
      const side=Math.sign(node.position.x)
      // Flare SwingCurl1 slightly outward so it never brushes inside the cheek.
      local.x=-side*softCeiling(-side*local.x,side>0?-.04:.003,.025)
      local.z=-softCeiling(-local.z,-.021,.027)
      // The longer left lock crosses the shoulder. Keep it in front of the
      // bodice on a nod, and behind the sleeve on a deep reverse turn.
      if(side<0){
        const inv=torso.getWorldQuaternion(new Quaternion()).invert()
        const root=anchor.clone().sub(torso.getWorldPosition(new Vector3())).applyQuaternion(inv)
        const toward=rest.clone().applyQuaternion(inv).z
        local.z+=clamp((-toward-.08)*.7,0,.22)*clamp((root.z-3)/3,0,1)
        local.x-=clamp((-root.z-4)*.055,0,.24)
        // As the curl passes the shoulder it has to run along the
        // outer sleeve before it can fall back in front of the chest.
        const sideways=Math.exp(-((root.z-.3)**2)/11.6)
        const clearance=clamp((-root.x-7.1)/1.85,0,1)
        local.x-=.153*sideways*clearance*clearance*(3-2*clearance)
        const above=clamp((root.z-5.2)/2.86,0,1)
        local.z+=.137*above*above*(3-2*above)
        // The rolled edge at the left of the jabot projects farther
        // than the chest. Guide the cheek lock over its outside edge
        // as its root comes forward and down in front of the shoulder.
        const nearBow=clamp((root.z-7.2)/1.8,0,1)
        const outside=clamp((-root.x-4.65)/1.85,0,1)
        local.x-=.063*nearBow*nearBow*(3-2*nearBow)*outside*outside*(3-2*outside)
        local.normalize()
        // The short locks behind the stud share this pivot. Limit the
        // shoulder response before those locks can sweep through the ear.
        const z=softCeiling(local.z,.214,.04)
        local.setZ(0).setLength(Math.sqrt(1-z*z)).setZ(z)
      }
    }else if(/^SwingFringe|^SwingSweep/.test(node.name)){
      local.z=-softCeiling(-local.z,.011,.011)
    }else if(/^Skirt[0-7]$/.test(node.name)){
      // Radial outward-only stop + dynamic thigh push so skirt flows freely outward without piercing thighs!
      const out=this.outwardDir
      const push=local.dot(out)
      local.addScaledVector(out,-softCeiling(-push,0.0,.04)-push)
      local.normalize()
      if(this.thighs.length){
        const worldDir=local.clone().applyQuaternion(motion).normalize()
        const tip=anchor.clone().addScaledVector(worldDir,17)
        for(const th of this.thighs){
          const tp=th.getWorldPosition(new Vector3())
          const thDir=DOWN.clone().applyQuaternion(th.getWorldQuaternion(new Quaternion()))
          const along=clamp(tip.clone().sub(tp).dot(thDir),0,30)
          const closest=tp.clone().addScaledVector(thDir,along)
          const delta=tip.clone().sub(closest)
          const minR=8.2
          const dLen=delta.length()
          if(dLen<minR&&dLen>1e-4){
            delta.normalize().multiplyScalar(minR-dLen)
            const corrected=tip.add(delta).sub(anchor).normalize().applyQuaternion(motion.clone().invert())
            local.copy(corrected)
          }
        }
      }
    }else if(/^(Gem|Hip)/.test(node.name)){
      // Use each pendant's actual radial vector from spine centerline (matches draped swags!).
      const push=local.dot(this.outwardDir)
      const hip=node.name.startsWith('Hip')
      local.addScaledVector(this.outwardDir,-softCeiling(-push,hip?-.032:.006,.046)-push)
    }else if(/^Bow\.?[LR]/.test(node.name)){
      // The pleated hem rides up the rising lace during a sideways lean.
      // Shorten the inward arc smoothly as it leaves the centre front.
      const side=softCeiling(Math.abs(local.x),.111,.026)
      const slide=clamp((side-.041)/.047,0,1)
      const stop=-.051-.043*slide*slide*(3-2*slide)
      const depth=-softCeiling(-local.z,stop,.031)
      local.set(Math.sign(local.x)*side,-Math.sqrt(Math.max(0,1-side*side-depth*depth)),depth)
    }else if(/^BackTie/.test(node.name)){
      // A rear ribbon can lift off the pleat. Inward travel stops at the fold.
      local.z=softCeiling(local.z,-.017,.034)
    }else if(node.name.startsWith('SwingDropHat')){
      local.z=-softCeiling(-local.z,.16,.049)
    }
    target.normalize().applyQuaternion(motion)
    const swing=new Quaternion().setFromUnitVectors(rest,target)
    node.quaternion.copy(parent).invert().multiply(swing).multiply(bind)
  }
}
// Approximate a rigid pendant as a physical pendulum. A shell with uniform
// surface density has equivalent length I / (m * distance to the centroid).
// Use surface areas rather than vertex counts so extra facets on gemstones
// do not change the mass. Work once, at bind, in world centimetres.
function measureTrim(scene:Object3D,pieces:Attachment[]){
  const data=new Map(pieces.filter(p=>/^(Hip|Gem|BackTie|SwingDrop|Skirt|Bow\.?[LR])/.test(p.node.name)).map(p=>[p.node,
    {p,origin:p.node.getWorldPosition(new Vector3()),first:new Vector3(),second:0}]))
  const a=new Vector3(),b=new Vector3(),c=new Vector3(),u=new Vector3(),v=new Vector3()
  scene.traverse(mesh=>{
    if(!(mesh instanceof Mesh)||!mesh.geometry.index)return
    // Head drops have one rigid transform and several material primitives.
    // The skirt has one armature and a different bone for each pendant.
    const rigid=data.get(mesh)??(mesh.parent?data.get(mesh.parent):undefined)
    const byBone=mesh instanceof SkinnedMesh?mesh.skeleton.bones.map((bone:Object3D)=>data.get(bone)):undefined
    if(!rigid&&!byBone?.some(Boolean))return
    const {attributes:{skinIndex},index}=mesh.geometry
    for(let k=0;k<index.count;k+=3){
      const i=index.getX(k),rec=rigid??byBone?.[skinIndex.getX(i)]
      if(!rec)continue
      const j=index.getX(k+1),l=index.getX(k+2)
      if(!rigid&&(byBone?.[skinIndex.getX(j)]!==rec||byBone?.[skinIndex.getX(l)]!==rec))continue
      mesh.getVertexPosition(i,a).applyMatrix4(mesh.matrixWorld).sub(rec.origin)
      mesh.getVertexPosition(j,b).applyMatrix4(mesh.matrixWorld).sub(rec.origin)
      mesh.getVertexPosition(l,c).applyMatrix4(mesh.matrixWorld).sub(rec.origin)
      const area=u.subVectors(b,a).cross(v.subVectors(c,a)).length()*.5
      rec.first.addScaledVector(u.copy(a).add(b).add(c),area/3)
      // For a vertical drop average inertia about the two horizontal
      // swing axes. Exclude each axis's parallel component of radius.
      if(rigid)for(const point of [a,b,c]){point.x*=Math.SQRT1_2;point.z*=Math.SQRT1_2}
      rec.second+=area*(a.lengthSq()+b.lengthSq()+c.lengthSq()+a.dot(b)+a.dot(c)+b.dot(c))/6
    }
  })
  for(const {p,first,second} of data.values()){
    const length=second/first.length()
    if(Number.isFinite(length)&&length>0)p.response={...p.response!,length}
  }
}
export function attachments(scene:Object3D){
  const result:Attachment[]=[]
  scene.updateMatrixWorld(true)
  scene.traverse(node=>{
    if(node.parent?.name.startsWith('Swing'))return
    const recipe=recipes.find(([pattern])=>pattern.test(node.name))
    if(recipe||node.name.startsWith('SwingTail'))result.push(new Attachment(node,recipe?.[1]))
  })
  for(const piece of result)if(piece.node.name.startsWith('Cuff')){
    piece.ribbon=new Ribbon(piece.node,scene)
    if(piece.ribbon.length)piece.response={...piece.response!,length:piece.ribbon.length}
  }
  // Always solve the moving hair before its dependent pendant, even
  // when a GLB exporter changes the order of the head's children.
  const drop=result.findIndex(p=>p.node.name==='SwingDropEar-1')
  if(drop>=0&&drop<result.findIndex(p=>p.node.name==='SwingCurl-1')){
    result.push(...result.splice(drop,1))
  }
  measureTrim(scene,result)
  return result
}
