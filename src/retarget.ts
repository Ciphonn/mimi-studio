import { fitFace } from './face-fit'
import {
  clamp, OneEuroFilter, OneEuroQuatFilter, OneEuroVec3Filter,
  smoothstep, smoothingToCutoffScale, unit, unwrapAngle, wrapPi,
} from './filters'
import { restArm, restRig, type Arm, type Point, type Rig } from './rig'
import type { Observation } from './landmarks.worker'

type Frame<C> = Extract<Observation, { channel: C }>
type Face = Frame<'face'>
type Pose = Frame<'body'>
type Hands = Frame<'hands'>
type Lm = { x: number; y: number; z: number; visibility?: number; presence?: number }

const mix = (a: number, b: number, t: number) => a + (b - a) * t
const length = (p: Point) => Math.hypot(p.x, p.y, p.z)
const scale = (p: Point, s: number) => ({ x: p.x * s, y: p.y * s, z: p.z * s })
const add = (p: Point, q: Point) => ({ x: p.x + q.x, y: p.y + q.y, z: p.z + q.z })
const between = (a: Point, b: Point, k: number) => ({ x: mix(a.x, b.x, k), y: mix(a.y, b.y, k), z: mix(a.z, b.z, k) })
const offset = (a: Point, b: Point, aspect: number) => ({ x: a.x - b.x, y: (a.y - b.y) * aspect, z: a.z - b.z })
const bounded = (v: Point, max: number) => scale(v, max / Math.max(max, length(v)))
const swap = (name: string) => name.replace(/(Left|Right)$/, s => s === 'Left' ? 'Right' : 'Left')
const imgDist = (a: Point, b: Point, aspect: number) => Math.hypot(a.x - b.x, (a.y - b.y) * aspect)

function eulerZXYToQuat(pitch: number, yaw: number, roll: number) {
  const cx = Math.cos(pitch / 2), sx = Math.sin(pitch / 2)
  const cy = Math.cos(yaw / 2), sy = Math.sin(yaw / 2)
  const cz = Math.cos(roll / 2), sz = Math.sin(roll / 2)
  return {
    x: sx * cy * cz - cx * sy * sz,
    y: cx * sy * cz + sx * cy * sz,
    z: cx * cy * sz + sx * sy * cz,
    w: cx * cy * cz - sx * sy * sz,
  }
}

function quatToEulerZXY(q: { x: number; y: number; z: number; w: number }) {
  const { x, y, z, w } = q
  const m11 = 1 - 2 * (y * y + z * z)
  const m12 = 2 * (x * y - w * z)
  const m13 = 2 * (x * z + w * y)
  const m22 = 1 - 2 * (x * x + z * z)
  const m33 = 1 - 2 * (x * x + y * y)
  const R = [
    m11, m12, m13,
    2 * (x * y + w * z), m22, 2 * (y * z - w * x),
    2 * (x * z - w * y), 2 * (y * z + w * x), m33,
  ]
  const ex = Math.asin(clamp(R[7], -1, 1))
  let ey: number, ez: number
  if (Math.abs(R[7]) < 0.9999999) {
    ey = Math.atan2(-R[6], R[8])
    ez = Math.atan2(-R[1], R[4])
  } else {
    ey = 0
    ez = Math.atan2(R[3], R[0])
  }
  return { pitch: ex, yaw: ey, roll: ez }
}

function head(face: Face) {
  const m = face.matrix, s = face.scores
  return {
    yaw: Math.atan2(-m[2], m[10]),
    pitch: Math.atan2(m[6], Math.hypot(m[4], m[5])),
    roll: Math.atan2(m[4], m[5]),
    gazeX: (s.eyeLookOutLeft ?? 0) + (s.eyeLookInRight ?? 0) - (s.eyeLookInLeft ?? 0) - (s.eyeLookOutRight ?? 0),
    gazeY: (s.eyeLookDownLeft ?? 0) + (s.eyeLookDownRight ?? 0) - (s.eyeLookUpRight ?? 0) - (s.eyeLookUpLeft ?? 0),
  }
}

function animateFace(rig: Rig, face: Face, base: Face | undefined, flip: number, gain: number) {
  rig.faceActive = true
  const h = head(face), b = base && head(base)
  // Quaternion delta avoids cross-axis twist when webcam sits above/below eye level.
  if (b) {
    const qH = eulerZXYToQuat(h.pitch, h.yaw, h.roll)
    const qB = eulerZXYToQuat(b.pitch, b.yaw, b.roll)
    const qi = { x: -qB.x, y: -qB.y, z: -qB.z, w: qB.w }
    const qD = {
      w: qi.w * qH.w - qi.x * qH.x - qi.y * qH.y - qi.z * qH.z,
      x: qi.w * qH.x + qi.x * qH.w + qi.y * qH.z - qi.z * qH.y,
      y: qi.w * qH.y - qi.x * qH.z + qi.y * qH.w + qi.z * qH.x,
      z: qi.w * qH.z + qi.x * qH.y - qi.y * qH.x + qi.z * qH.w,
    }
    const e = quatToEulerZXY(qD)
    rig.yaw = flip * clamp(e.yaw, -1.25, 1.25)
    rig.pitch = clamp(e.pitch, -0.68, 0.68)
    rig.roll = flip * clamp(e.roll, -0.72, 0.72)
  } else {
    rig.yaw = flip * clamp(h.yaw, -1.25, 1.25)
    rig.pitch = clamp(h.pitch, -0.68, 0.68)
    rig.roll = flip * clamp(h.roll, -0.72, 0.72)
  }
  rig.gazeX = flip * clamp((h.gazeX - (b?.gazeX ?? 0)) * gain, -1, 1)
  rig.gazeY = clamp((h.gazeY - (b?.gazeY ?? 0)) * gain, -1, 1)
  const v = face.contour, n = base?.contour
  const signals = v ? fitFace(face.scores, v, n) : face.scores
  const anchors = base && n ? fitFace(base.scores, n, n) : base?.scores
  if (v && n) {
    const eyes = ['Left', 'Right'].filter(k => v['lid' + k] > 0.10 && (signals['eyeBlink' + k] ?? 0) < 0.55)
    if (eyes.length) {
      const change = (axis: string) => eyes.reduce((a, k) => a + v[axis + k] - n[axis + k], 0) / eyes.length
      rig.gazeX = clamp(0.68 * rig.gazeX + 0.32 * flip * clamp(change('irisX') * 6 * gain, -1, 1), -1, 1)
      rig.gazeY = clamp(0.68 * rig.gazeY + 0.32 * clamp(change('irisY') * 8 * gain, -1, 1), -1, 1)
    }
  }
  for (const [name, value] of Object.entries(signals)) {
    const isBlink = name.startsWith('eyeBlink')
    const anchor = Math.min(0.95, anchors?.[name] ?? (isBlink ? 0.06 : 0))
    const range = (isBlink ? 0.8 : name === 'jawOpen' ? 1.0 : 1) - anchor
    rig.face[flip < 0 ? name : swap(name)] = unit((value - anchor) * gain / Math.max(0.28, range))
  }
}

type FacingState = 'FRONT' | 'SIDE_POS' | 'SIDE_NEG' | 'BACK'

function hipConfidence(p: Lm[]) {
  if (p.length < 25) return 0
  const l = p[23], r = p[24]
  if (!l || !r) return 0
  // Smooth edge ramp instead of hard 0.95 cliff so z-depth never slams when hips approach the bottom border.
  const edge = smoothstep(0.985, 0.89, Math.max(l.y, r.y)) * smoothstep(0.01, 0.05, Math.min(l.y, r.y))
  return edge * Math.min(l.visibility ?? 1, r.visibility ?? 1) * Math.min(l.presence ?? 1, r.presence ?? 1)
}

function torsoMetrics(pose: Pose, aspect: number) {
  const p = pose.points as Lm[]
  const w = pose.world as Lm[]
  const center = between(p[11], p[12], 0.5)
  const s2d = offset(p[11], p[12], aspect)
  const s3d = offset(w[11], w[12], 1)
  const rawSpan = Math.hypot(s2d.x, s2d.y)
  const cS = Math.min(p[11].visibility ?? 1, p[12].visibility ?? 1) * Math.min(p[11].presence ?? 1, p[12].presence ?? 1)
  const cH = hipConfidence(p)
  // Shoulder ordering in the image is the independent front/back cue.
  // World landmarks can suddenly exchange left and right in a desk crop.
  const shoulderYaw = Math.atan2(s3d.z, s3d.x)
  let hipYaw: number | null = null
  let torsoHeight = 0
  let bodyPitch = 0
  if (cH >= 0.40 && w.length >= 25) {
    const h3d = offset(w[23], w[24], 1)
    hipYaw = Math.atan2(h3d.z, h3d.x)
    const hipMid2 = between(p[23], p[24], 0.5)
    torsoHeight = imgDist(center, hipMid2, aspect)
    const shMid3 = between(w[11], w[12], 0.5)
    const hipMid3 = between(w[23], w[24], 0.5)
    const ux = shMid3.x - hipMid3.x, uy = shMid3.y - hipMid3.y, uz = shMid3.z - hipMid3.z
    const fLen = Math.hypot(s3d.x, s3d.z)
    if (fLen > 0.04) {
      // Forward torso vector faces the camera (-Z in MediaPipe world coords)!
      const fx = s3d.z / fLen, fz = -s3d.x / fLen
      bodyPitch = clamp(Math.atan2(ux * fx + uz * fz, Math.max(0.05, -uy)), -0.65, 0.75)
    }
  }
  const horiz = Math.hypot(s3d.x, s3d.z)
  const lean = horiz > 0.03 ? Math.atan2(s3d.y, horiz) : Math.atan2(s2d.y, Math.max(0.05, Math.abs(s2d.x)))
  const earsMidY = ((p[7]?.y ?? center.y) + (p[8]?.y ?? center.y)) / 2
  const neck = (center.y - earsMidY) * aspect
  const dzHead = (p.length > 8 && w.length > 8) ? ((w[7].z + w[8].z) / 2 - w[0].z) : 0.1
  return {
    center,
    dx: p[11].x - p[12].x,
    rawSpan,
    cS,
    cH,
    shoulderYaw,
    hipYaw,
    torsoHeight,
    bodyPitch,
    lean,
    neck,
    dzHead,
    noseVis: p[0]?.visibility ?? 0,
  }
}

// Strict anatomical hand matching with palm/finger scale filter + temporal stickiness
// (kills giant hip->ankle leg hallucinations AND 1-hand L<->R swaps across turns).
function matchHands(
  pose: Pose,
  frame: Hands | undefined,
  aspect: number,
  span: number,
  facingBack: number,
  prevWrists?: { 11?: Point; 12?: Point },
) {
  const map = new Map<number, { image: Point[]; world: Point[]; index: number }>()
  if (!frame) return map
  const { hands, labels } = frame
  const denom = Math.max(0.08, span)
  const p = pose.points as Lm[]
  const hipY = p.length >= 25 ? Math.max(p[23].y, p[24].y) : 1.0
  const shY = Math.min(p[11].y, p[12].y)
  const torsoH = Math.max(0.12, hipY - shY)
  const shMid = between(p[11], p[12], 0.5)
  const validHips = p.length >= 25 && hipConfidence(p) >= 0.35
  const hipMid = validHips ? between(p[23], p[24], 0.5) : null
  const torsoRef = hipMid ? Math.max(0.12, imgDist(shMid, hipMid, aspect)) : denom * 1.45

  function validZone(i: number, hand: Hands['hands'][number]) {
    const wy = hand[0].y
    const poseWrist = p[i + 4]
    // Only check thigh/hip zone when hips are genuinely visible (desk webcams hallucinate offscreen hips!).
    if (validHips && wy > hipY + torsoH * 0.25 && (poseWrist?.y ?? 0) < hipY + torsoH * 0.08) return false
    // 360°-yaw-invariant anatomical palm/finger scale filter (keeps small distant hands, kills giant hip->ankle leg phantoms!).
    const palmLen = imgDist(hand[0], hand[9], aspect)
    const handLen = Math.max(
      imgDist(hand[0], hand[4], aspect),
      imgDist(hand[0], hand[8], aspect),
      imgDist(hand[0], hand[12], aspect),
      imgDist(hand[0], hand[16], aspect),
      imgDist(hand[0], hand[20], aspect),
    )
    const poseWristZ = pose.world[i + 4]?.z ?? 0
    // Desk webcams often lack hips and place raised hands closer to the lens — avoid dropping close hands!
    const reachBoost = (!validHips || poseWristZ < -0.15) ? 1.55 : 1.0
    if (palmLen > 1e-4 && (palmLen < 0.025 * torsoRef || palmLen > 0.38 * torsoRef * reachBoost)) return false
    if (handLen > 1e-4 && handLen > 0.65 * torsoRef * reachBoost) return false
    const maxTipY = Math.max(hand[8].y, hand[12].y, hand[16].y, hand[20].y)
    if (validHips && maxTipY > hipY + torsoH * 0.42 && (poseWrist?.y ?? 0) < hipY + torsoH * 0.12) return false
    return true
  }

  function cost(i: number, hand: Hands['hands'][number]) {
    const wrist = p[i + 4], shoulder = p[i]
    if (!validZone(i, hand)) return Infinity
    const errSh = Math.hypot(shoulder.x - hand[0].x, (shoulder.y - hand[0].y) * aspect) / denom
    // Full straight horizontal T-pose reaches ~1.5-1.8x shoulderSpan; keep room while errW + palm/tip gates kill phantoms.
    if (errSh > 2.05) return Infinity
    const wVis = unit(((wrist?.visibility ?? 0) - 0.15) * 1.4)
    const errW = wrist ? Math.hypot(wrist.x - hand[0].x, (wrist.y - hand[0].y) * aspect) / denom : errSh
    if (wVis > 0.25 && errW > 0.60) return Infinity
    const sameSide = labels[hands.indexOf(hand)] === (i === 11 ? 'Left' : 'Right')
    // Reduce handedness label bonus when back-facing (MediaPipe handedness assumes front palm).
    let bonus = sameSide ? 0.18 * (1 - 0.7 * facingBack) : 0
    if (prevWrists) {
      const key = i as 11 | 12
      const other = (i === 11 ? 12 : 11) as 11 | 12
      const prevSame = prevWrists[key]
      const prevOther = prevWrists[other]
      if (prevSame && imgDist(hand[0], prevSame, aspect) / denom < 0.35) bonus += 0.20
      else if (prevOther && imgDist(hand[0], prevOther, aspect) / denom < 0.35 && (!prevSame || imgDist(hand[0], prevSame, aspect) / denom > 0.50)) {
        bonus -= 0.45
      }
    }
    return mix(0.65 * errSh, errW, wVis) - bonus
  }

  const ids = [11, 12]
  // Losing one hand must not discard the other in an Infinity + cost tie.
  const score = (i: number, n: number) => Math.min(3,cost(i,hands[n]))
  if (hands.length === 2 && score(11,0)+score(12,1)>score(12,0)+score(11,1)) ids.reverse()
  if (hands.length === 1 && cost(11, hands[0]) > cost(12, hands[0])) ids.reverse()
  const maxCost = validHips ? 0.68 : 0.85
  hands.forEach((hand, i) => {
    if (cost(ids[i], hand) < maxCost) map.set(ids[i], { image: hand, world: frame.world[i], index: i })
  })
  return map
}

/** Shared helper for Monitor so yellow hand overlays strictly match Retarget's accepted hands. */
export function matchHandIndices(pose: Pose, frame: Hands, aspect: number): Set<number> {
  const p = pose.points as Lm[]
  const shMid = between(p[11], p[12], 0.5)
  const hipMid = p.length >= 25 ? between(p[23], p[24], 0.5) : null
  const span = Math.max(0.08, imgDist(p[11], p[12], aspect), hipMid ? imgDist(shMid, hipMid, aspect) * 0.5 : 0)
  const m = matchHands(pose, frame, aspect, span, 0)
  return new Set(Array.from(m.values()).map(v => v.index))
}

function reconstructDepth(
  deltaXY: { x: number; y: number },
  rawWorldDz: number,
  boneLen: number,
  visibility: number,
): number {
  const planarSq = deltaXY.x * deltaXY.x + deltaXY.y * deltaXY.y
  const geomMag = Math.sqrt(Math.max(0, boneLen * boneLen - planarSq))
  const worldZ = clamp(rawWorldDz * 1180, -boneLen * 0.96, boneLen * 0.96)
  // Continuous soft sign avoids ±24 discrete flips (~18.7 cm Z teleports) AND stops straight arms bowing in Z!
  const softSign = Math.tanh(worldZ / 36)
  const foreshorten = unit(geomMag / Math.max(1, boneLen * 0.45))
  const zGeom = softSign * geomMag
  const visW = unit((visibility - 0.15) * 1.4)
  return clamp(mix(worldZ, mix(worldZ, zGeom, 0.55 * foreshorten * Math.abs(softSign)), visW), -boneLen * 0.92, boneLen * 0.92)
}

function buildArm(
  pose: Pose,
  i: number,
  hand: { image: Point[]; world: Point[] } | undefined,
  aspect: number,
  span: number,
  flip: number,
  shrug: number,
  facingBack: number,
  handBlend: number,
  relTurn: number,
  bank: ArmFilterBank,
): Arm {
  const p = pose.points as Lm[], w = pose.world as Lm[]
  const ruler = Math.max(0.08, span)
  const toLocal = (point: Point, anchor: Point, k: number) => {
    const v = scale(offset(point, anchor, aspect), k)
    v.x *= flip
    return v
  }
  const UPPER_LEN = 291, LOWER_LEN = 249
  const elbowXY = toLocal(p[i + 2], p[i], 460 / ruler)
  const wristXY = toLocal(p[i + 4], p[i], 460 / ruler)
  const inView = (q: Lm) => smoothstep(-.12,.035,Math.min(q.x,1-q.x,q.y,1-q.y))
  const elbowVis = (p[i+2].visibility ?? 0)*inView(p[i+2])
  const wristVis = (p[i+4].visibility ?? 0)*inView(p[i+4])
  const upperZ = reconstructDepth(elbowXY, w[i + 2].z - w[i].z, UPPER_LEN, elbowVis)
  const lowerDeltaXY = { x: wristXY.x - elbowXY.x, y: wristXY.y - elbowXY.y }
  const lowerZ = reconstructDepth(lowerDeltaXY, w[i + 4].z - w[i + 2].z, LOWER_LEN, p[i + 4].visibility ?? 1)

  const poseConf = unit((0.6 * elbowVis + 0.4 * wristVis - 0.14) * 1.6) * (1 - 0.30 * facingBack)
  const confidence = mix(poseConf, 1, handBlend)
  const poseElbow = bounded({ x: elbowXY.x, y: elbowXY.y, z: upperZ }, UPPER_LEN)
  const poseWrist = { x: wristXY.x, y: wristXY.y, z: clamp(upperZ + lowerZ, -420, 320) }

  let fingers = null
  let handElbow = bank.lastHandElbow
  let handWrist = bank.lastHandWrist
  if (hand) {
    const palm = length(offset(hand.world[9], hand.world[0], 1))
    fingers = hand.world.map(q => {
      const v = scale(offset(q, hand.world[0], 1), 84 / Math.max(palm, 0.018))
      v.x *= flip
      return bounded(v, 240)
    })
    const palmCenter = toLocal(hand.image[0], p[i], 460 / ruler)
    // Don't copy garbage offscreen Pose Z when elbow/wrist is cropped out of desk webcam!
    const zEst = elbowVis >= 0.35 ? clamp(poseWrist.z, -380, 260) : -125
    handWrist = bounded({ ...palmCenter, z: zEst }, UPPER_LEN + LOWER_LEN)
    const side = (i === 11 ? 1 : -1) * flip
    const bend = Math.sqrt(Math.max(0, ((UPPER_LEN + LOWER_LEN) * 0.5) ** 2 - (length(handWrist) / 2) ** 2))
    const cT = Math.cos(-relTurn * flip), sT = Math.sin(-relTurn * flip)
    const gx = side * bend * 0.55
    const guess = add(scale(handWrist, 0.5), { x: gx * cT, y: bend * 0.72, z: -gx * sT + bend * 0.42 })
    // Align elbow behind wrist->knuckle axis when Pose elbow is cropped/low-vis!
    const hDirRaw = offset(hand.world[9], hand.world[0], 1)
    hDirRaw.x *= flip
    const hLen = length(hDirRaw)
    const palmElbow = hLen > 1e-4 ? add(handWrist, scale(hDirRaw, -LOWER_LEN / hLen)) : guess
    const fallbackEl = between(guess, palmElbow, unit((0.55 - elbowVis) * 2.2))
    let he = between(fallbackEl, poseElbow, unit((elbowVis - 0.32) * 2.6))
    he = add(handWrist, bounded(offset(he, handWrist, 1), LOWER_LEN))
    handElbow = bounded(he, UPPER_LEN)
    bank.lastHandElbow = handElbow
    bank.lastHandWrist = handWrist
  }

  // Smooth position blend eliminates binary snaps when hands flicker in/out!
  const hb = handElbow && handWrist ? handBlend : 0
  // In-frame elbow stays independent from palm rotation and finger tracking.
  const elbow = hb > 0 ? between(poseElbow, handElbow!, hb*(1-smoothstep(.34,.73,elbowVis))) : poseElbow
  let wrist = hb > 0 ? between(poseWrist, handWrist!, hb) : poseWrist
  wrist = add(elbow, bounded(offset(wrist, elbow, 1), LOWER_LEN))
  // Mimi's shoulder pivots span 25.12 cm for a 45.87 cm arm. Map
  // near-centre wrists relative to the sternum so bringing the hands
  // together does not force the two forearms to cross prematurely.
  const facing = smoothstep(.62,.95,Math.cos(relTurn))
  const mid = (p[11].x+p[12].x)*.5
  const x = hand ? mix(p[i+4].x,hand.image[0].x,hb) : p[i+4].x
  const centerX = flip*(x-mid)/ruler
  const side = (i===11?1:-1)*flip
  const pivot = 148*side*Math.cos(relTurn)
  const inner = 1-smoothstep(.23,.63,Math.abs(centerX))
  const reliability = Math.max(hb, smoothstep(.3,.8,wristVis))
  wrist.x = mix(wrist.x,centerX*402-pivot,inner*facing*reliability)

  return {
    elbow,
    wrist,
    hand: fingers,
    confidence,
    shrug,
    elbowVis,
    handImage: hand?.image.map(q => toLocal(q, hand.image[0], 1)),
  }
}

function closeUp(face: Face, aspect: number): Pose {
  const { center, span } = face
  const points = Array.from({ length: 17 }, () => ({ ...center, visibility: 0 }))
  for (const index of [11, 12]) {
    const x = center.x + (index === 11 ? 1 : -1) * span * 1.08
    points[index] = { ...center, x, y: center.y + span * 1.25 / aspect, visibility: 1 }
  }
  return { channel: 'body', points, world: points }
}

type ArmFilterBank = {
  elbow: OneEuroVec3Filter
  wrist: OneEuroVec3Filter
  shrug: OneEuroFilter
  confidence: OneEuroFilter
  hand: OneEuroVec3Filter[]
  handImage: OneEuroFilter[]
  lastElbow?: Point
  lastWrist?: Point
  lastHandElbow?: Point
  lastHandWrist?: Point
  handBlend: number
}

function makeArmFilterBank(): ArmFilterBank {
  return {
    elbow: new OneEuroVec3Filter(1.25, 0.020, 0.45, 0.0025, 1.0, 0.75),
    wrist: new OneEuroVec3Filter(1.35, 0.024, 0.45, 0.0025, 1.0, 0.75),
    shrug: new OneEuroFilter(0.8, 0.02, 1.0),
    confidence: new OneEuroFilter(1.2, 0.08, 1.0),
    hand: Array.from({ length: 21 }, () => new OneEuroVec3Filter(1.3, 0.018, 0.85, 0.008, 1.0, 0.9)),
    handImage: Array.from({ length: 42 }, () => new OneEuroFilter(1.4, 0.02, 1.0)),
    handBlend: 0,
  }
}

function resetArmFilters(bank: ArmFilterBank) {
  bank.elbow.reset(); bank.wrist.reset(); bank.shrug.reset(); bank.confidence.reset()
  bank.hand.forEach(f => f.reset()); bank.handImage.forEach(f => f.reset())
  bank.lastElbow = bank.lastWrist = bank.lastHandElbow = bank.lastHandWrist = undefined
  bank.handBlend = 0
}

// Split planar XY (fast real jumping-jack arm raises with zero chord lag) vs depth Z (tight against monocular flips).
function clampArmDelta(cur: Point, prev: Point | undefined, maxXY: number, maxZ: number): Point {
  if (!prev) return cur
  let dx = cur.x - prev.x, dy = cur.y - prev.y, dz = cur.z - prev.z
  const dxy = Math.hypot(dx, dy)
  if (dxy > maxXY && dxy > 1e-6) {
    const k = maxXY / dxy
    dx *= k; dy *= k
  }
  dz = clamp(dz, -maxZ, maxZ)
  return { x: prev.x + dx, y: prev.y + dy, z: prev.z + dz }
}

export class Retarget {
  private latestFace?: Face
  private lipTime = -Infinity
  private lipFreshMs = 90
  private relaxedWidths:number[] = []
  private recentFace: { time: number; face: Face }[] = []
  private latestPose?: Pose
  private latestHands?: Hands
  private neutralFace?: Face
  private neutralPose?: Pose
  private neutralSpan = 0
  private neutralFaceSpan = 0
  private neutralTorsoHeight = 0
  private neutralTurn = 0
  private neutralCenter?: Point
  private neutralNeck = 0
  private neutralLean = 0
  private neutralBodyPitch = 0
  private calibrated = false
  private lastDraw = 0
  private lastBodyTime = -Infinity
  private previous = restRig()
  private expires = { face: -Infinity, body: -Infinity, hands: -Infinity }
  private lastHand = { left: -Infinity, right: -Infinity }
  private handPacket = -Infinity
  private previousFace?: Face
  private previousMirror?: boolean
  private lastPacket = { face: 0, body: 0, hands: 0 }
  private intervals = { face: 120, body: 120, hands: 120 }

  // 360° orientation state machine & continuous phase unwrapping (raw camera space).
  private facing: FacingState = 'FRONT'
  private backActive = false
  private psiUnwrapped = 0
  private psiVel = 0
  private hipPsiUnwrapped = 0
  private lastValidZ = 1
  private lastHandWrists: { 11?: { p: Point; t: number }; 12?: { p: Point; t: number } } = {}
  private lastHeadLocal = { yaw: 0, pitch: 0, roll: 0 }

  // Velocity-adaptive One-Euro filter banks.
  private headQFilter = new OneEuroQuatFilter(1.15, 0.055, 1.0)
  private gazeXFilter = new OneEuroFilter(0.85, 4.5, 1.0)
  private gazeYFilter = new OneEuroFilter(0.85, 4.5, 1.0)
  private xFilter = new OneEuroFilter(0.75, 0.009, 1.0)
  private yFilter = new OneEuroFilter(0.75, 0.009, 1.0)
  private zFilter = new OneEuroFilter(0.42, 0.006, 0.72)
  private leanFilter = new OneEuroFilter(0.78, 0.055, 1.0)
  private turnFilter = new OneEuroFilter(0.85, 0.075, 1.0)
  private hipYawFilter = new OneEuroFilter(0.70, 0.055, 1.0)
  private pitchBodyFilter = new OneEuroFilter(0.65, 0.04, 1.0)
  private faceFilters = new Map<string, OneEuroFilter>()
  private armFilters = { left: makeArmFilterBank(), right: makeArmFilterBank() }

  aspect = 1

  resetFilters() {
    this.headQFilter.reset()
    this.gazeXFilter.reset(); this.gazeYFilter.reset()
    this.xFilter.reset(); this.yFilter.reset(); this.zFilter.reset(1)
    this.leanFilter.reset(); this.turnFilter.reset()
    this.hipYawFilter.reset(); this.pitchBodyFilter.reset()
    this.faceFilters.clear()
    resetArmFilters(this.armFilters.left)
    resetArmFilters(this.armFilters.right)
    this.lastHeadLocal = { yaw: 0, pitch: 0, roll: 0 }
    this.lastBodyTime = -Infinity
    this.lastValidZ = 1
    this.lastHandWrists = {}
    this.previous = restRig()
  }

  private getFaceFilter(key: string) {
    let f = this.faceFilters.get(key)
    if (!f) {
      if (key.startsWith('eyeBlink')) f = new OneEuroFilter(3.8, 15.0, 2.2)
      else if (/^(jaw|mouth)/.test(key)) f = new OneEuroFilter(3.2, 16.0, 2.2)
      else f = new OneEuroFilter(3.0, 14.0, 2.2)
      this.faceFilters.set(key, f)
    }
    return f
  }

  arrived(channel: Observation['channel'], time: number) {
    const previous = this.lastPacket[channel]
    this.lastPacket[channel] = time
    if (!previous) return
    const gap = Math.min(600, time - previous)
    const average = this.intervals[channel]
    this.intervals[channel] = mix(average, gap, gap > average ? 0.65 : 0.15)
  }

  observe(frame: Observation, time: number, sourceTime = time) {
    const hold = clamp(2.8 * this.intervals[frame.channel], frame.channel === 'hands' ? 220 : 320, 720)
    if (time - sourceTime >= hold) return
    if (frame.channel === 'body') {
      const p = frame.points as Lm[]
      const shSpan = imgDist(p[11], p[12], this.aspect)
      const faceTinyCollapse = this.active('face', time) && this.latestFace
        && shSpan < this.latestFace.span * 0.45
        && Math.abs(this.psiUnwrapped - this.neutralTurn) < 0.7
        && this.facing === 'FRONT'
      if (faceTinyCollapse || shSpan < 0.015) return
    }
    this.expires[frame.channel] = sourceTime + hold
    if (frame.channel === 'face') {
      this.latestFace = frame
      this.lipTime = sourceTime
      // A CPU inference can itself take longer than the default hold.
      // Allow one normal observation period, bounded by tracker expiry.
      const latency = clamp(time - sourceTime, 0, 145)
      this.lipFreshMs = Math.min(255, hold - 65, latency + Math.max(90, this.intervals.face * 1.1))
      // Learn only from relaxed, front-facing observations. Freeze after
      // acquisition so a held smile or vowel never becomes the new neutral.
      const c = frame.contour, s = frame.scores
      if (!this.neutralFace && this.relaxedWidths.length < 15 && c &&
          c.width > .36 && c.width < .75 && c.gap < .024 && frame.span > .075 &&
          Math.abs(head(frame).yaw) < .32 && Math.max(s.jawOpen ?? 0, s.mouthPucker ?? 0,
            s.mouthFunnel ?? 0, s.mouthSmileLeft ?? 0, s.mouthSmileRight ?? 0,
            s.mouthStretchLeft ?? 0, s.mouthStretchRight ?? 0) < .13) {
        this.relaxedWidths.push(c.width)
        this.relaxedWidths.sort((a,b)=>a-b)
      }
      this.recentFace.push({ time, face: frame })
      while (this.recentFace.length > 20) this.recentFace.shift()
    } else if (frame.channel === 'body') {
      this.latestPose = frame
      if (!this.neutralPose) {
        this.neutralPose = frame
        const m = torsoMetrics(frame, this.aspect)
        // Lower floor to 0.04 so distant performers (~0.06 span) are never corrupted!
        this.neutralSpan = Math.max(.04,m.rawSpan / Math.max(.60,Math.abs(Math.cos(m.shoulderYaw)),this.supportFront(m,this.latestFace)))
        this.neutralCenter = m.center
        this.neutralNeck = m.neck
        this.neutralLean = m.lean
        this.neutralBodyPitch = m.bodyPitch
        if (m.torsoHeight > 0.08) this.neutralTorsoHeight = m.torsoHeight
        this.psiUnwrapped = this.supportFront(m,this.latestFace)>.6 ? clamp(m.shoulderYaw,-.32,.32) : m.shoulderYaw
        this.hipPsiUnwrapped = this.psiUnwrapped + clamp(wrapPi((m.hipYaw ?? this.psiUnwrapped)-this.psiUnwrapped),-.36,.36)
      }
    } else {
      this.latestHands = frame
      this.handPacket = time
    }
  }

  active(channel: Observation['channel'], time: number) {
    return time < this.expires[channel]
  }

  calibrate(time: number) {
    if (!this.latestFace || !this.active('face', time)) return false
    const last = this.recentFace.at(-1)!.time
    const windowFrames = this.recentFace.filter(x => last - x.time < 1000)
    // Prefer neutral eyes-open, mouth-closed, front-facing frames if available in history.
    const clean = windowFrames.filter(x => {
      const s = x.face.scores
      const h = head(x.face)
      return (s.eyeBlinkLeft ?? 0) < 0.30 && (s.eyeBlinkRight ?? 0) < 0.30
        && (s.jawOpen ?? 0) < 0.16 && Math.abs(h.yaw) < 0.28
    })
    const frames = clean.length >= 2 ? clean : windowFrames.filter(x => last - x.time < 500)
    const pool = frames.length ? frames : [this.recentFace.at(-1)!]
    const median = (read: (f: Face) => number) => pool.map(x => read(x.face))
      .sort((a, b) => a - b)[Math.floor((pool.length - 1) / 2)]
    const scores: Record<string, number> = {}
    for (const key in this.latestFace.scores) scores[key] = median(f => f.scores[key])
    // Sign-aligned quaternion average guarantees an orthonormal neutral rotation (never sheared matrix median!).
    const qs = pool.map(x => { const h = head(x.face); return eulerZXYToQuat(h.pitch, h.yaw, h.roll) })
    const refQ = qs[0]
    let sx = 0, sy = 0, sz = 0, sw = 0
    for (const q of qs) {
      const sign = (q.x * refQ.x + q.y * refQ.y + q.z * refQ.z + q.w * refQ.w) < 0 ? -1 : 1
      sx += q.x * sign; sy += q.y * sign; sz += q.z * sign; sw += q.w * sign
    }
    const qn = Math.hypot(sx, sy, sz, sw) || 1
    const avgE = quatToEulerZXY({ x: sx / qn, y: sy / qn, z: sz / qn, w: sw / qn })
    const cy = Math.cos(avgE.yaw), sY = Math.sin(avgE.yaw)
    const cp = Math.cos(avgE.pitch), sp = Math.sin(avgE.pitch)
    const cr = Math.cos(avgE.roll), sr = Math.sin(avgE.roll)
    const matrix = this.latestFace.matrix.slice()
    matrix[2] = -sY * cp; matrix[10] = cy * cp
    matrix[4] = cp * sr; matrix[5] = cp * cr; matrix[6] = sp
    const contour = this.latestFace.contour && Object.fromEntries(
      Object.keys(this.latestFace.contour).map(k => [k, median(f => f.contour?.[k] ?? this.latestFace!.contour![k])])
    )
    this.neutralFace = { ...this.latestFace, matrix, scores, contour }
    const fh = head(this.neutralFace)
    this.neutralFaceSpan = Math.max(0.04, this.neutralFace.span / Math.max(0.68, Math.cos(fh.yaw) * Math.cos(fh.pitch)))
    this.previousFace = undefined

    if (this.active('body', time) && this.latestPose) {
      this.neutralPose = this.latestPose
      const m = torsoMetrics(this.latestPose, this.aspect)
      this.neutralTurn = this.supportFront(m,this.latestFace)>.6 ? clamp(m.shoulderYaw,-.32,.32) : m.shoulderYaw
      this.psiUnwrapped = this.supportFront(m,this.latestFace)>.6 ? clamp(m.shoulderYaw,-.32,.32) : m.shoulderYaw
      this.hipPsiUnwrapped = this.psiUnwrapped + clamp(wrapPi((m.hipYaw ?? this.psiUnwrapped)-this.psiUnwrapped),-.36,.36)
      this.psiVel = 0
      this.facing = 'FRONT'
      this.backActive = false
      this.neutralSpan = Math.max(.04,m.rawSpan / Math.max(.60,Math.abs(Math.cos(m.shoulderYaw)),this.supportFront(m,this.latestFace)))
      this.neutralCenter = m.center
      this.neutralNeck = m.neck
      this.neutralLean = m.lean
      this.neutralBodyPitch = m.bodyPitch
      this.neutralTorsoHeight = m.torsoHeight > 0.08 ? m.torsoHeight : 0
    }
    this.resetFilters()
    this.calibrated = true
    return true
  }

  private expression(time: number, latest: Face) {
    if (!this.previousFace) return latest
    let scores: Record<string, number> | undefined
    for (let i = this.recentFace.length - 2; i >= 0; i--) {
      const point = this.recentFace[i]
      if (point.time <= this.lastDraw || time - point.time > 72) break
      for (const [key, value] of Object.entries(point.face.scores)) {
        if (!/^(eyeBlink|eyeSquint|eyeWide|brow|mouthSmile|mouthDimple|mouthFrown|mouthUpperUp|mouthLowerDown|cheekSquint|noseSneer)/.test(key)) continue
        const baseline = Math.max(this.previousFace.scores[key] ?? 0, latest.scores[key] ?? 0)
        if (value > baseline + 0.01) {
          scores ??= { ...latest.scores }
          scores[key] = Math.max(scores[key] ?? 0, value)
        }
      }
    }
    return scores ? { ...latest, scores } : latest
  }

  private resolveCandidates(rawPsi: number, predW: number, allowXSwap: boolean) {
    const candidates = [rawPsi, Math.atan2(-Math.sin(rawPsi), Math.cos(rawPsi))]
    if (allowXSwap) {
      candidates.push(Math.atan2(Math.sin(rawPsi), -Math.cos(rawPsi)))
      candidates.push(Math.atan2(-Math.sin(rawPsi), -Math.cos(rawPsi)))
    }
    return candidates.reduce((best, c) =>
      Math.abs(wrapPi(c - predW)) < Math.abs(wrapPi(best - predW)) ? c : best, candidates[0])
  }

  private supportFront(m: ReturnType<typeof torsoMetrics>, face: Face | undefined) {
    if (!face || face.span < .025 || m.cS < .35 || m.dx <= 0) return 0
    // A wide, level pair of shoulders under a frontal face contradicts
    // an edge-on 3D estimate. Release the constraint for genuine turns.
    const front = 1-smoothstep(.44,1.03,Math.abs(head(face).yaw))
    return front*smoothstep(1.32,2.12,m.dx/face.span)
  }

  private updateTurn360(m: ReturnType<typeof torsoMetrics>, faceActive: boolean, faceYaw: number, dt: number) {
    const spanRef = Math.max(0.10, this.neutralSpan || m.rawSpan || 0.25)
    const deltaX = m.dx / spanRef
    const cFace = faceActive ? 1 : m.noseVis

    // Hysteresis on backEvidence prevents chattering around ±95°.
    if (!this.backActive) {
      if (deltaX < -0.14 && (cFace < 0.42 || m.dzHead < -0.018)) this.backActive = true
    } else {
      if (deltaX > -0.02 || cFace > 0.58) this.backActive = false
    }

    const predicted = this.psiUnwrapped + this.psiVel * Math.min(dt, 0.1)
    const predW = wrapPi(predicted)
    let rawPsi = m.shoulderYaw

    // Run Z-flip disambiguation across BOTH side profiles (±70..105°) AND back-facing!
    if (this.backActive || Math.abs(deltaX) < 0.45 || this.facing !== 'FRONT') {
      rawPsi = this.resolveCandidates(m.shoulderYaw, predW, this.backActive && Math.cos(m.shoulderYaw) > 0)
    } else if (faceActive && Math.abs(faceYaw) < 0.95) {
      const faceW = smoothstep(1.05, 0.45, Math.abs(faceYaw)) * 0.22
      const targetYaw = faceYaw + (this.calibrated ? this.neutralTurn : 0)
      rawPsi = wrapPi(rawPsi + faceW * wrapPi(targetYaw - rawPsi))
    }

    const front = this.supportFront(m,faceActive ? this.latestFace : undefined)
    if (front > 0) {
      const stable = clamp(Math.atan2(Math.sin(m.shoulderYaw),Math.abs(Math.cos(m.shoulderYaw))),-.50,.50)
      const center = this.calibrated ? this.neutralTurn : 0
      const supported = center + .42*(stable-center) + .09*faceYaw
      rawPsi = wrapPi(rawPsi + front*wrapPi(supported-rawPsi))
      if (front > .8) { this.facing='FRONT'; this.backActive=false }
    }
    const prevWrapped = wrapPi(this.psiUnwrapped)
    if (this.facing === 'FRONT') {
      if (Math.abs(deltaX) < 0.36 || Math.abs(prevWrapped) > 1.12) {
        this.facing = (Math.sin(rawPsi) >= 0 || this.psiVel > 0.15) ? 'SIDE_POS' : 'SIDE_NEG'
      }
    } else if (this.facing === 'SIDE_POS' || this.facing === 'SIDE_NEG') {
      if (this.backActive) this.facing = 'BACK'
      else if (deltaX > 0.42 && cFace > 0.52 && Math.abs(wrapPi(rawPsi)) < 1.05) this.facing = 'FRONT'
    } else if (this.facing === 'BACK') {
      // Never deadlock in BACK when face is absent — allow exiting on positive shoulder crossing!
      if (cFace > 0.45 || deltaX > 0.12) {
        this.facing = Math.sin(rawPsi) >= 0.2 ? 'SIDE_POS' : Math.sin(rawPsi) <= -0.2 ? 'SIDE_NEG' : (this.psiVel >= 0 ? 'SIDE_POS' : 'SIDE_NEG')
      }
    }

    const maxStep = Math.max(0.22, 10.0 * Math.min(0.12, Math.max(0.008, dt)))
    const nextUnwrapped = unwrapAngle(rawPsi, this.psiUnwrapped, maxStep)
    const dPsi = nextUnwrapped - this.psiUnwrapped
    this.psiUnwrapped = nextUnwrapped
    this.psiVel = mix(this.psiVel, dPsi / Math.max(0.008, dt), 0.28)

    if (m.hipYaw !== null && m.cH >= 0.45) {
      let rawHip = m.hipYaw
      if (this.backActive || Math.abs(deltaX) < 0.45 || this.facing !== 'FRONT') {
        rawHip = this.resolveCandidates(m.hipYaw, wrapPi(this.hipPsiUnwrapped + this.psiVel * Math.min(dt, 0.1)), this.backActive && Math.cos(m.hipYaw) > 0)
      }
      this.hipPsiUnwrapped = unwrapAngle(rawHip, this.hipPsiUnwrapped, maxStep)
      const diff = this.hipPsiUnwrapped - this.psiUnwrapped
      this.hipPsiUnwrapped = this.psiUnwrapped + clamp(diff, -0.58, 0.58)
    } else {
      const diff = this.psiUnwrapped - this.hipPsiUnwrapped
      const maxTwist = 0.52
      if (diff > maxTwist) this.hipPsiUnwrapped = this.psiUnwrapped - maxTwist
      else if (diff < -maxTwist) this.hipPsiUnwrapped = this.psiUnwrapped + maxTwist
    }
    return this.psiUnwrapped
  }

  /** Raw clamped pinhole Z ratio (single softScale pass is applied in stage.ts only!). */
  private estimateDepth(faceActive: boolean, pose: Pose | undefined, m: ReturnType<typeof torsoMetrics> | undefined) {
    let weightedLog = 0
    let totalW = 0

    if (faceActive && this.latestFace) {
      const fh = head(this.latestFace)
      const wf = this.latestFace.span / Math.max(0.80, Math.cos(fh.yaw) * Math.cos(fh.pitch))
      if (!this.neutralFaceSpan && this.calibrated) this.neutralFaceSpan = Math.max(0.04, wf)
      if (this.neutralFaceSpan > 0.03) {
        const w = smoothstep(0.58, 0.22, Math.abs(fh.yaw)) * 1.15
        if (w > 0.02) {
          weightedLog += w * Math.log(clamp(wf / this.neutralFaceSpan, 0.25, 3.0))
          totalW += w
        }
      }
    }

    if (pose && m) {
      // Use UNWRAPPED/stabilized turn and drop shoulder-span cue cleanly before profile (eliminates phantom turn zoom!).
      const relTurn = this.psiUnwrapped - this.neutralTurn
      const absCos = Math.abs(Math.cos(relTurn))
      const ws = m.rawSpan / Math.max(0.78, absCos)
      if (this.neutralSpan > 0.03 && m.cS > 0.25) {
        const fade = smoothstep(0.68, 0.90, absCos)
        const w = m.cS * fade * fade * 1.0
        if (w > 0.02) {
          weightedLog += w * Math.log(clamp(ws / this.neutralSpan, 0.25, 3.0))
          totalW += w
        }
      }

      if (m.torsoHeight > 0.06 && m.cH >= 0.30) {
        const ht = m.torsoHeight / Math.max(0.65, Math.cos(m.bodyPitch))
        if (!this.neutralTorsoHeight) {
          const curScale = totalW > 0.05 ? Math.exp(weightedLog / totalW) : 1
          this.neutralTorsoHeight = ht / clamp(curScale, 0.45, 2.0)
        }
        const w = m.cH * m.cS * 1.35
        weightedLog += w * Math.log(clamp(ht / this.neutralTorsoHeight, 0.25, 3.0))
        totalW += w
      }
    }

    // Never snap back to 1.0 when cues briefly clip near the camera edge!
    if (totalW < 0.02) return this.lastValidZ
    const zOut = clamp(Math.exp(weightedLog / totalW), 0.25, 3.0)
    if (totalW >= 0.08) this.lastValidZ = zOut
    return zOut
  }

  private animateBody(
    rig: Rig,
    pose: Pose,
    hands: Hands | undefined,
    flip: number,
    faceActive: boolean,
    faceYaw: number,
    dt: number,
  ) {
    const m = torsoMetrics(pose, this.aspect)
    const neutralCenter = this.neutralCenter ?? m.center
    const rawTurn = this.updateTurn360(m, faceActive, faceYaw, dt)
    const relTurn = rawTurn - (this.calibrated ? this.neutralTurn : 0)
    rig.turn = flip * relTurn
    rig.hipsYaw = flip * (this.hipPsiUnwrapped - (this.calibrated ? this.neutralTurn : 0))
    // Offscreen hips are missing information, not a backward bend.
    const hipTrust = smoothstep(.38,.8,m.cH)
    rig.bodyPitch = hipTrust*clamp(m.bodyPitch - this.neutralBodyPitch, -.39, .60)
    rig.bodyConfidence = m.cS
    rig.facingBack = smoothstep(-0.15, -0.58, Math.cos(rawTurn))

    const zScale = this.estimateDepth(faceActive, pose, m)
    rig.z = zScale
    // Live depth-scaled ruler so leaning closer doesn't blow arm reach outward!
    const liveSpan = m.rawSpan / Math.max(0.75, Math.abs(Math.cos(relTurn)))
    const baseSpan = Math.max(0.12, this.neutralSpan || m.rawSpan || 0.25)
    const ruler = mix(baseSpan, Math.max(0.10, liveSpan), 0.65)
    const movement = scale(offset(m.center, neutralCenter, this.aspect), 438 / baseSpan)
    rig.x = flip * clamp(movement.x, -480, 480)
    rig.y = clamp(movement.y, -260, 260)

    const lean = clamp(m.lean - (this.calibrated ? this.neutralLean : 0), -0.72, 0.72)
    rig.lean = flip * clamp(0.78 * lean, -0.55, 0.55)

    const now = this.lastDraw || 0
    const prevW: { 11?: Point; 12?: Point } = {}
    for (const k of [11, 12] as const) {
      const rec = this.lastHandWrists[k]
      if (rec && now - rec.t < 180) prevW[k] = rec.p
    }
    const assignment = matchHands(pose, hands, this.aspect, Math.max(0.08, m.rawSpan, 0.55 * ruler), rig.facingBack, prevW)
    for (const side of [-1, 1]) {
      const i = (side * flip === 1 ? 11 : 12) as 11 | 12
      const shrug = clamp((m.neck - this.neutralNeck) * (300 / ruler) + side * flip * lean * 48, -50, 50)
      const armKey = side < 0 ? 'left' : 'right'
      const hand = assignment.get(i)
      if (hand) this.lastHandWrists[i] = { p: hand.image[0], t: now }
      else if (this.lastHandWrists[i] && now - this.lastHandWrists[i]!.t >= 180) delete this.lastHandWrists[i]
      const bank = this.armFilters[armKey]
      const targetBlend = hand ? 1 : 0
      const tau = targetBlend > bank.handBlend ? 0.06 : 0.12
      bank.handBlend += (targetBlend - bank.handBlend) * (1 - Math.exp(-dt / tau))
      rig[armKey] = buildArm(pose, i, hand, this.aspect, ruler, flip, shrug, rig.facingBack, bank.handBlend, relTurn, bank)
    }
  }

  private applyFilters(next: Rig, dtMs: number, smoothing: number, faceActive: boolean, bodyActive: boolean) {
    const dt = clamp(dtMs / 1000, 1 / 240, 0.12)
    const faceDt = Math.max(1 / 240, dtMs / 1000)
    if (smoothing <= 0.001) {
      for (const k of Object.keys(this.previous.face)) {
        if (!(k in next.face)) next.face[k] = 0
      }
      this.previous = next
      return next
    }
    const cutoffScale = smoothingToCutoffScale(smoothing)
    const fScale = faceActive ? cutoffScale : cutoffScale * 0.35
    const bScale = bodyActive ? cutoffScale : cutoffScale * 0.30

    if (faceDt > 0.25 && !faceActive) {
      this.headQFilter.reset({ x: 0, y: 0, z: 0, w: 1 })
      next.pitch = next.yaw = next.roll = 0
    } else {
      const qRaw = eulerZXYToQuat(next.pitch, next.yaw, next.roll)
      const qFilt = this.headQFilter.filter(qRaw, faceDt, 1.15 * fScale, 0.055 * fScale)
      const hFilt = quatToEulerZXY(qFilt)
      next.pitch = hFilt.pitch
      next.yaw = hFilt.yaw
      next.roll = hFilt.roll
    }

    next.gazeX = this.gazeXFilter.filter(next.gazeX, dt, 0.85 * fScale, 4.5 * fScale)
    next.gazeY = this.gazeYFilter.filter(next.gazeY, dt, 0.85 * fScale, 4.5 * fScale)

    next.x = this.xFilter.filter(next.x, dt, 0.75 * bScale, 0.009 * bScale)
    next.y = this.yFilter.filter(next.y, dt, 0.75 * bScale, 0.009 * bScale)
    next.z = this.zFilter.filter(next.z ?? 1, dt, 0.42 * cutoffScale, 0.006 * cutoffScale)
    next.lean = this.leanFilter.filter(next.lean, dt, 0.78 * bScale, 0.055 * bScale)
    const prevTurn = this.previous.turn
    const rawTurnFilt = this.turnFilter.filter(next.turn, dt, 0.85 * bScale, 0.075 * bScale)
    // Hard turn-rate limiter (~485°/s) guarantees zero single-frame torso whips.
    next.turn = prevTurn + clamp(rawTurnFilt - prevTurn, -8.5 * dt, 8.5 * dt)
    next.hipsYaw = this.hipYawFilter.filter(next.hipsYaw ?? 0, dt, 0.70 * bScale, 0.055 * bScale)
    next.bodyPitch = this.pitchBodyFilter.filter(next.bodyPitch ?? 0, dt, 0.65 * bScale, 0.04 * bScale)

    const keys = new Set([...Object.keys(this.previous.face), ...Object.keys(next.face)])
    for (const key of keys) {
      const target = next.face[key] ?? 0
      const flt = this.getFaceFilter(key)
      const before = flt.value ?? 0
      let scale = fScale
      if (key.startsWith('eyeBlink') && target > before + 0.25) scale *= 2.0
      if (faceDt > 0.15 && target < 0.01) {
        flt.reset(0)
        next.face[key] = 0
      } else {
        next.face[key] = clamp(flt.filter(target, faceDt, flt.minCutoff * scale, flt.beta * scale), 0, 1)
      }
    }

    const maxArmXY = clamp(2400 * dt, 42, 240)
    const maxArmZ = clamp(750 * dt, 14, 75)
    for (const side of ['left', 'right'] as const) {
      const a = next[side]
      const bank = this.armFilters[side]
      // Reject Z teleports while letting planar XY track fast arm raises with zero chord lag!
      const elIn = clampArmDelta(a.elbow, bank.lastElbow, maxArmXY, maxArmZ)
      const wrIn = clampArmDelta(a.wrist, bank.lastWrist, maxArmXY, maxArmZ)
      bank.lastElbow = elIn
      bank.lastWrist = wrIn
      a.elbow = bank.elbow.filter(elIn, dt, bScale, bScale * 0.75)
      a.wrist = bank.wrist.filter(wrIn, dt, bScale, bScale * 0.75)
      a.shrug = bank.shrug.filter(a.shrug, dt, 0.8 * bScale, 0.02 * bScale)
      a.confidence = clamp(bank.confidence.filter(a.confidence, dt, 1.2 * bScale, 0.08 * bScale), 0, 1)
      if (a.hand && a.hand.length === 21) {
        a.hand = a.hand.map((p, i) => bank.hand[i].filter(p, dt, fScale, fScale * 0.85))
      } else {
        bank.hand.forEach(f => f.reset())
      }
      if (a.handImage && a.handImage.length === 21) {
        a.handImage = a.handImage.map((p, i) => ({
          x: bank.handImage[2 * i].filter(p.x, dt, 1.4 * fScale, 0.02 * fScale),
          y: bank.handImage[2 * i + 1].filter(p.y, dt, 1.4 * fScale, 0.02 * fScale),
          z: p.z,
        }))
      } else {
        bank.handImage.forEach(f => f.reset())
      }
    }

    this.previous = next
    return next
  }

  sample(time: number, options: { mirror: boolean; enableBody: boolean; enableHands: boolean; smoothing: number; sensitivity: number }) {
    const dtMs = this.lastDraw ? Math.max(0, time - this.lastDraw) : 16.67
    const dtSec = clamp(dtMs / 1000, 1 / 240, 0.12)
    const rig = restRig(), flip = options.mirror ? -1 : 1
    const face = this.active('face', time)
    const body = options.enableBody && this.active('body', time)
    const hands = options.enableBody && options.enableHands && this.active('hands', time) ? this.latestHands : undefined

    let rawFaceYaw = 0
    if (face && this.latestFace) {
      animateFace(rig, this.expression(time, this.latestFace), this.neutralFace, flip, options.sensitivity)
      // A short closure can last just one frame. Keep its measured timing
      // separate from the One Euro filters used by the rest of the face.
      const gap = this.latestFace.contour?.gap
      if (gap !== undefined && Number.isFinite(gap)) {
        const age = time - this.lipTime
        const fadeEnd = Math.min(this.lipFreshMs + 100, this.expires.face - this.lipTime)
        const confidence = (1 - smoothstep(this.lipFreshMs, fadeEnd, age)) *
          (1 - smoothstep(.75, 1.16, Math.abs(head(this.latestFace).yaw))) *
          smoothstep(.027, .075, this.latestFace.span)
        const rest = clamp(this.neutralFace?.contour?.gap ?? .006, 0, .018)
        const width = this.latestFace.contour?.width
        const n = this.relaxedWidths.length
        const learned = n ? mix(.55, this.relaxedWidths[n >> 1], Math.min(1,n/6)) : .55
        const base = this.neutralFace?.contour?.width
        const restWidth = base && base > .32 && base < .82 ? base : learned
        rig.lips = { gap: Math.max(0, gap - rest), confidence, width, restWidth }
      }
      rawFaceYaw = head(this.latestFace).yaw - (this.neutralFace ? head(this.neutralFace).yaw : 0)
      this.lastHeadLocal = { yaw: rig.yaw, pitch: rig.pitch, roll: rig.roll }
    } else if (body || (this.lastBodyTime > 0 && time - this.lastBodyTime < 1200)) {
      const decay = Math.exp(-dtSec / 0.22)
      this.lastHeadLocal.yaw *= decay
      this.lastHeadLocal.pitch *= decay
      this.lastHeadLocal.roll *= decay
      rig.yaw = this.lastHeadLocal.yaw
      rig.pitch = this.lastHeadLocal.pitch
      rig.roll = this.lastHeadLocal.roll
    }
    this.previousFace = face ? this.latestFace : undefined

    if (body && this.latestPose) {
      this.lastBodyTime = time
      this.animateBody(rig, this.latestPose, hands, flip, face, rawFaceYaw, dtSec)
    } else if (hands && face && this.latestFace) {
      this.lastBodyTime = time
      const shoulders = closeUp(this.latestFace, this.aspect)
      this.animateBody(rig, shoulders, hands, flip, face, rawFaceYaw, dtSec)
    } else if (options.enableBody && this.lastBodyTime > 0) {
      // CRITICAL 360° FIX: Hold pose cleanly across transient side-profile dropouts (<1.2s)
      // instead of slamming turn/hips/x/z to 0°! After 1.2s decay smoothly & keep psiUnwrapped synced.
      const absentMs = time - this.lastBodyTime
      if (absentMs < 1200) {
        rig.turn = this.previous.turn
        rig.hipsYaw = this.previous.hipsYaw
        rig.bodyPitch = this.previous.bodyPitch
        rig.facingBack = this.previous.facingBack
        rig.x = this.previous.x
        rig.y = this.previous.y
        rig.z = this.previous.z
        rig.lean = this.previous.lean
        rig.left = { ...this.previous.left, hand: null, handImage: undefined }
        rig.right = { ...this.previous.right, hand: null, handImage: undefined }
      } else {
        const decay = Math.exp(-dtSec / 0.85)
        rig.turn = this.previous.turn * decay
        rig.hipsYaw = (this.previous.hipsYaw ?? 0) * decay
        rig.bodyPitch = (this.previous.bodyPitch ?? 0) * decay
        rig.facingBack = (this.previous.facingBack ?? 0) * decay
        rig.x = this.previous.x * decay
        rig.y = this.previous.y * decay
        rig.z = mix(1, this.previous.z ?? 1, decay)
        rig.lean = this.previous.lean * decay
        this.psiUnwrapped = rig.turn * flip + (this.calibrated ? this.neutralTurn : 0)
        this.hipPsiUnwrapped = (rig.hipsYaw ?? 0) * flip + (this.calibrated ? this.neutralTurn : 0)
      }
    } else {
      rig.z = this.estimateDepth(face, undefined, undefined)
      if (!body && !hands && this.previous.left.confidence < 0.01) resetArmFilters(this.armFilters.left)
      if (!body && !hands && this.previous.right.confidence < 0.01) resetArmFilters(this.armFilters.right)
    }

    const handHoldMs = Math.min(310, Math.max(120, 1.4 * this.intervals.hands))
    for (const side of ['left', 'right'] as const) {
      const prior = this.previous[side]
      if (rig[side].hand) this.lastHand[side] = this.handPacket
      else if (hands && prior.hand && this.previousMirror === options.mirror && time - this.lastHand[side] < handHoldMs) {
        if (rig[side].confidence < 0.5) rig[side] = { ...prior }
        else { rig[side].hand = prior.hand; rig[side].handImage = prior.handImage }
      }
    }
    this.previousMirror = options.mirror
    const out = this.applyFilters(rig, dtMs, unit(options.smoothing), face, body || !!hands)
    this.lastDraw = time
    return out
  }
}
