// Body/arm directions are screen-space AFTER mirroring. Face blendshape suffixes are anatomical (eyeBlinkRight = Mimi's right = viewer's left).
export type Point = { x:number; y:number; z:number }
// Distances in outer eye-corner spans, before blendshape filtering.
export type LipObservation = { gap:number; confidence:number; width?:number; restWidth?:number }
export type Arm = {
  // offsets from this shoulder in avatar units, x right, y down, z away from viewer
  elbow:Point; wrist:Point;
  // 21 ordered MediaPipe points relative to wrist in same units. Wrist to middle MCP ~84
  hand:Point[] | null;
  handImage?:Point[]; // wrist-relative 2D observations in aspect-corrected camera coordinates
  shrug:number; // vertical shoulder offset in avatar units
  confidence:number; // 0..1 (0 = relax arm)
  elbowVis?:number; // 0..1 Pose elbow visibility (low when cropped at bottom of desk webcam)
}
export type Rig = {
  yaw:number; pitch:number; roll:number; // radians positive looking right, down, clockwise
  lean:number; turn:number; // torso roll and unwrapped yaw (supports full 360°), radians
  x:number; y:number; // torso translation in avatar units
  z?:number; // normalized inverse depth scale (Z0/Z): 1 = neutral, >1 closer, <1 farther
  hipsYaw?:number; // unwrapped hip yaw in radians (optional)
  bodyPitch?:number; // sagittal forward/back torso tilt in radians (optional)
  bodyConfidence?:number; // 0..1 overall body detection strength (optional)
  facingBack?:number; // 0..1 smooth back-facing factor (optional)
  faceActive?:boolean; // true when face transform matrix provides live world-space yaw
  lips?:LipObservation
  gazeX:number; gazeY:number; // -1..1 positive right/down
  face:Record<string,number>; // raw MediaPipe names (e.g. eyeBlinkLeft), 0..1, default missing to 0
  left:Arm; right:Arm;
}
export function restArm(side:number):Arm {
  return {elbow:{x:side*62,y:288,z:0},wrist:{x:side*48,y:535,z:-12},hand:null,shrug:0,confidence:0}
}
export function restRig():Rig {
  return {yaw:0,pitch:0,roll:0,lean:0,turn:0,x:0,y:0,z:1,hipsYaw:0,bodyPitch:0,bodyConfidence:0,facingBack:0,gazeX:0,gazeY:0,face:{},left:restArm(-1),right:restArm(1)}
}
