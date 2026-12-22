import {BufferAttribute,Mesh,type Object3D} from 'three'
import {MeshoptSimplifier as simplify} from 'meshoptimizer'

// Change only the triangle index while streaming. Keep every morph, skin
// weight and animated attachment, and restore the source indices on stop.
export async function liveDetail(scene:Object3D){
 const swaps:Array<(active:boolean)=>void>=[]
 if(simplify.supported){
  await simplify.ready
  const done=new Set()
  scene.traverse(o=>{
   if(!(o instanceof Mesh)||o.morphTargetInfluences)return
   const g=o.geometry, index=g.index, pos=g.attributes.position
   if(done.has(g)||!index||index.count<5600||!pos||pos.isInterleavedBufferAttribute)return
   const name=o.material.name
   if(!/^(Locks|Roots|BODY_METAL|BODY_LACE|BODY_SILK|BeretVelvet|Satin|BODY_VELVET_PILE)$/.test(name))return
   done.add(g)
   const hair=name==='Locks'||name==='Roots'
   const fringe=hair&&/^Swing(Fringe|Sweep|Curl)/.test(o.name)
   const ratio=fringe ? .4 : hair ? .23 : .48
   const [reduced]=simplify.simplify(new Uint32Array(index.array),pos.array,3,3*Math.floor(index.count*ratio/3),fringe ? .001 : hair ? .003 : .0012)
   if(reduced.length<3||reduced.length>=index.count)return
   const fast=new BufferAttribute(reduced,1)
   swaps.push(active=>g.setIndex(active?fast:index))
   if(hair&&!fringe)for(const child of o.children)if(child instanceof Mesh&&child.geometry===g)
    swaps.push(active=>{child.visible=!active})
  })
 }
 let state=false
 return (active:boolean)=>{
  if(active===state)return
  state=active
  for(const swap of swaps)swap(active)
 }
}
