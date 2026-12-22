import { Object3D, Quaternion, Vector3 } from 'three'

const up = new Vector3(0, 1, 0)
const clamp = (x: number, min: number, max: number) => Math.max(min, Math.min(max, x))

class Joint {
  node: Object3D
  position: Vector3
  rotation: Quaternion
  local: Quaternion

  constructor(scene: Object3D, name: string, side: string) {
    const node = scene.getObjectByName(name + side) ?? scene.getObjectByName(name + '.' + side)
    if (!node?.parent) throw new Error('Missing leg joint ' + name + '.' + side)
    this.node = node
    this.position = node.getWorldPosition(new Vector3())
    this.rotation = node.getWorldQuaternion(new Quaternion()).normalize()
    this.local = node.quaternion.clone()
  }

  setWorld(rotation: Quaternion) {
    const parent = this.node.parent!.getWorldQuaternion(new Quaternion()).normalize()
    this.node.quaternion.copy(parent.invert().multiply(rotation)).normalize()
  }

  aim(rest: Vector3, direction: Vector3) {
    this.setWorld(new Quaternion().setFromUnitVectors(rest, direction.normalize()).multiply(this.rotation))
  }
}

class Chain {
  thigh: Joint
  shin: Joint
  boot: Joint
  upper: number
  lower: number
  reach: number
  upperAxis: Vector3
  lowerAxis: Vector3
  pole: Vector3
  restRel: Vector3
  plantedPos: Vector3
  plantedYaw = 0
  swingStartPos: Vector3
  swingStartYaw = 0
  swingEndPos: Vector3
  swingEndYaw = 0
  targetPos: Vector3
  targetRot: Quaternion

  constructor(scene: Object3D, side: string) {
    this.thigh = new Joint(scene, 'Thigh', side)
    this.shin = new Joint(scene, 'Shin', side)
    this.boot = new Joint(scene, 'Boot', side)
    const a = this.thigh.position, b = this.shin.position, c = this.boot.position
    this.upper = a.distanceTo(b)
    this.lower = b.distanceTo(c)
    // Retain slight knee flexion in the sculpt to avoid straight-leg buckling singularity.
    this.reach = a.distanceTo(c)
    this.upperAxis = b.clone().sub(a).normalize()
    this.lowerAxis = c.clone().sub(b).normalize()
    this.pole = b.clone().sub(a).projectOnPlane(c.clone().sub(a)).normalize()
    this.restRel = c.clone()
    this.plantedPos = c.clone()
    this.swingStartPos = c.clone()
    this.swingEndPos = c.clone()
    this.targetPos = c.clone()
    this.targetRot = this.boot.rotation.clone()
  }

  initPivot(pivot: Vector3) {
    this.restRel.copy(this.boot.position).sub(pivot)
  }

  applyPlanted() {
    this.targetPos.copy(this.plantedPos)
    this.targetRot.copy(new Quaternion().setFromAxisAngle(up, this.plantedYaw)).multiply(this.boot.rotation)
  }

  beginStep(pivot: Vector3, destYaw: number) {
    this.swingStartPos.copy(this.plantedPos)
    this.swingStartYaw = this.plantedYaw
    this.swingEndYaw = destYaw
    this.swingEndPos.copy(pivot).add(this.restRel.clone().applyAxisAngle(up, destYaw))
  }

  updateSwing(t: number, liftHeight: number) {
    const u = t * t * (3 - 2 * t)
    this.targetPos.lerpVectors(this.swingStartPos, this.swingEndPos, u)
    this.targetPos.y += liftHeight * Math.sin(t * Math.PI)
    const yaw = this.swingStartYaw + (this.swingEndYaw - this.swingStartYaw) * u
    this.targetRot.copy(new Quaternion().setFromAxisAngle(up, yaw)).multiply(this.boot.rotation)
  }

  finishStep() {
    this.plantedPos.copy(this.swingEndPos)
    this.plantedYaw = this.swingEndYaw
    this.applyPlanted()
  }

  excess(torso: Object3D) {
    void torso
    const hip = this.thigh.node.getWorldPosition(new Vector3())
    const ankle = this.targetPos
    const dx = hip.x - ankle.x, dz = hip.z - ankle.z
    const maxRise = Math.sqrt(Math.max(0, this.reach * this.reach - dx * dx - dz * dz))
    return hip.y - ankle.y - maxRise
  }

  solve(kneeYaw: number) {
    const hip = this.thigh.node.getWorldPosition(new Vector3())
    const axis = this.targetPos.clone().sub(hip)
    const distance = clamp(axis.length(), Math.abs(this.upper - this.lower) + 0.2, this.reach)
    axis.normalize()
    const along = (this.upper ** 2 - this.lower ** 2 + distance ** 2) / (2 * distance)
    const radius = Math.sqrt(Math.max(0, this.upper ** 2 - along ** 2))
    const pole = this.pole.clone().applyAxisAngle(up, kneeYaw).projectOnPlane(axis)
    if (pole.lengthSq() > 1e-10) pole.normalize()
    else pole.set(0, 0, 1)
    const knee = hip.clone().addScaledVector(axis, along).addScaledVector(pole, radius)
    this.thigh.aim(this.upperAxis, knee.clone().sub(hip))
    this.shin.aim(this.lowerAxis, this.targetPos.clone().sub(knee))
    this.boot.setWorld(this.targetRot)
  }

  reset() {
    this.plantedPos.copy(this.boot.position)
    this.plantedYaw = 0
    this.swingStartPos.copy(this.boot.position)
    this.swingEndPos.copy(this.boot.position)
    this.swingStartYaw = this.swingEndYaw = 0
    this.targetPos.copy(this.boot.position)
    this.targetRot.copy(this.boot.rotation)
    for (const joint of [this.thigh, this.shin, this.boot]) joint.node.quaternion.copy(joint.local)
  }
}

/** Standing lower-body IK with true single-foot-planted alternating pivot steps for full 360° turns. */
export class Legs {
  private chains: Chain[]
  private stanceCenter: Vector3
  private kneeYawL = 0
  private kneeYawR = 0
  private feetYaw = 0
  private lastTargetYaw = 0
  private yawRateEma = 0
  private settleTimer = 0
  private stepFoot: number | null = null
  private lastStepped = 1
  private stepProgress = 0
  private stepDuration = 0.22

  constructor(scene: Object3D) {
    this.chains = [new Chain(scene, 'L'), new Chain(scene, 'R')]
    this.stanceCenter = this.chains[0].boot.position.clone().add(this.chains[1].boot.position).multiplyScalar(0.5)
    for (const chain of this.chains) chain.initPivot(this.stanceCenter)
  }

  reset() {
    this.kneeYawL = 0
    this.kneeYawR = 0
    this.feetYaw = 0
    this.lastTargetYaw = 0
    this.yawRateEma = 0
    this.settleTimer = 0
    this.stepFoot = null
    this.lastStepped = 1
    this.stepProgress = 0
    this.stepDuration = 0.22
    for (const chain of this.chains) chain.reset()
  }

  update(torso: Object3D, dt: number, hipsYawOverride?: number) {
    const step = clamp(dt, 0, 0.1)
    let targetYaw: number
    if (hipsYawOverride !== undefined && Number.isFinite(hipsYawOverride)) {
      targetYaw = hipsYawOverride
    } else {
      const forward = new Vector3(0, 0, 1).applyQuaternion(torso.quaternion)
      const wrapped = Math.atan2(forward.x, forward.z)
      const prevW = Math.atan2(Math.sin(this.feetYaw), Math.cos(this.feetYaw))
      targetYaw = this.feetYaw + Math.atan2(Math.sin(wrapped - prevW), Math.cos(wrapped - prevW))
    }

    // Frame-rate-independent settle timer based on EMA-smoothed angular velocity (rad/s).
    const rawRate = step > 0 ? Math.abs(targetYaw - this.lastTargetYaw) / step : 0
    this.yawRateEma = this.yawRateEma * 0.72 + rawRate * 0.28
    if (this.yawRateEma < 0.25) this.settleTimer += step
    else this.settleTimer = 0
    this.lastTargetYaw = targetYaw

    const [c0, c1] = this.chains
    const deadband = 0.72
    const turnedFromZero = Math.abs(c0.plantedYaw) > 0.01 || Math.abs(c1.plantedYaw) > 0.01

    if (this.stepFoot === null) {
      const avgYaw = 0.5 * (c0.plantedYaw + c1.plantedYaw)
      const diff = targetYaw - avgYaw
      const err0 = Math.abs(targetYaw - c0.plantedYaw)
      const err1 = Math.abs(targetYaw - c1.plantedYaw)
      const maxErr = Math.max(err0, err1)
      if (Math.abs(diff) > deadband || (turnedFromZero && this.settleTimer > 0.35 && maxErr > 0.08)) {
        // Alternate feet, preferring whichever lags further behind targetYaw.
        let pick: number
        if (Math.abs(err0 - err1) > 0.06) pick = err0 > err1 ? 0 : 1
        else pick = 1 - this.lastStepped
        const rawDest = Math.abs(diff) > deadband
          ? targetYaw - Math.sign(diff) * 0.14
          : targetYaw
        // Cap single-step stride to ±45° so fast 90° turns take 2 crisp steps without crossing shins.
        const destYaw = this.chains[pick].plantedYaw + clamp(rawDest - this.chains[pick].plantedYaw, -0.78, 0.78)
        this.stepFoot = pick
        this.stepProgress = 0
        this.stepDuration = clamp(0.24 - Math.min(0.10, this.yawRateEma * 0.03), 0.12, 0.24)
        this.chains[pick].beginStep(this.stanceCenter, destYaw)
      } else {
        c0.applyPlanted()
        c1.applyPlanted()
      }
    }

    let yaw0 = c0.plantedYaw, yaw1 = c1.plantedYaw
    if (this.stepFoot !== null) {
      const moving = this.stepFoot
      const planted = 1 - moving
      // Stance foot stays 100% locked in world XZ (0.00 cm ice-skating).
      this.chains[planted].applyPlanted()
      this.stepProgress += step / this.stepDuration
      if (this.stepProgress >= 1) {
        this.chains[moving].finishStep()
        yaw0 = c0.plantedYaw
        yaw1 = c1.plantedYaw
        this.lastStepped = moving
        this.stepFoot = null
        this.stepProgress = 0
      } else {
        const t = clamp(this.stepProgress, 0, 1)
        const u = t * t * (3 - 2 * t)
        const mc = this.chains[moving]
        mc.updateSwing(t, 4.6)
        const swingYaw = mc.swingStartYaw + (mc.swingEndYaw - mc.swingStartYaw) * u
        if (moving === 0) yaw0 = swingYaw
        else yaw1 = swingYaw
      }
    }

    this.feetYaw = 0.5 * (yaw0 + yaw1)
    torso.position.y -= Math.max(0, c0.excess(torso), c1.excess(torso))

    // Per-chain knee yaw follows its own foot to avoid tibial torsion during split-stance pivots.
    const kEase = 1 - Math.exp(-Math.max(0, step) / 0.083)
    const desiredL = yaw0 + clamp(targetYaw - yaw0, -0.52, 0.52) * 0.30
    const desiredR = yaw1 + clamp(targetYaw - yaw1, -0.52, 0.52) * 0.30
    this.kneeYawL += (desiredL - this.kneeYawL) * kEase
    this.kneeYawR += (desiredR - this.kneeYawR) * kEase
    c0.solve(this.kneeYawL)
    c1.solve(this.kneeYawR)
  }
}
