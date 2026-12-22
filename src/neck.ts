import {Quaternion,Vector3} from 'three'

// Measured in the torso frame. Independent pitch and roll limits allow the
// chin to dive into the neckband on diagonal turns. Pitch the whole skull
// about a horizontal axis, retaining its heading, roll and facial weights.
export function clearCollar(rotation:Quaternion) {
  const forward=new Vector3(0,0,1).applyQuaternion(rotation)
  const start=.42, travel=.10
  if(forward.y>=-Math.sin(start))return rotation
  const over=Math.atan2(-forward.y,Math.hypot(forward.x,forward.z))-start
  const axis=new Vector3(-forward.z,0,forward.x)
  if(axis.lengthSq()<1e-12)axis.set(-1,0,0)
  const lift=over-travel*Math.tanh(over/travel)
  return rotation.premultiply(new Quaternion().setFromAxisAngle(axis.normalize(),lift))
}
