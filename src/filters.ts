// Velocity-adaptive filtering, continuous angle unwrapping, and smooth ROM math.
// Zero external dependencies so this runs identically in workers, main thread, and Node tests.

export type Vec3Like = { x: number; y: number; z: number }
export type QuatLike = { x: number; y: number; z: number; w: number }

export const clamp = (x: number, min: number, max: number) => Math.max(min, Math.min(max, x))
export const unit = (x: number) => clamp(x, 0, 1)

export function smoothstep(edge0: number, edge1: number, x: number) {
  const t = unit((x - edge0) / (edge1 - edge0 || 1e-6))
  return t * t * (3 - 2 * t)
}

export function wrapPi(angle: number) {
  return Math.atan2(Math.sin(angle), Math.cos(angle))
}

export function unwrapAngle(raw: number, prevUnwrapped: number, maxStep = Infinity) {
  const prevWrapped = wrapPi(prevUnwrapped)
  let delta = wrapPi(raw - prevWrapped)
  if (Number.isFinite(maxStep)) delta = clamp(delta, -maxStep, maxStep)
  return prevUnwrapped + delta
}

/** C1 soft-clamp with smoothstep transition band of width `band` inside each boundary. */
export function softClamp(value: number, min: number, max: number, band = 0) {
  if (band <= 0) return clamp(value, min, max)
  if (value <= min) return min
  if (value >= max) return max
  const half = Math.min(band, (max - min) * 0.45)
  if (value < min + half) {
    const t = (value - min) / half
    return min + half * t * t * (3 - 2 * t)
  }
  if (value > max - half) {
    const t = (max - value) / half
    return max - half * t * t * (3 - 2 * t)
  }
  return value
}

/** Asymmetric hyperbolic soft-knee around 1.0 for smooth distance/scale bounds. */
export function softScale(s: number, min = 0.38, max = 1.65) {
  if (!Number.isFinite(s) || s <= 0) return 1
  if (s >= 1) return 1 + (max - 1) * Math.tanh((s - 1) / Math.max(0.05, max - 1))
  return 1 - (1 - min) * Math.tanh((1 - s) / Math.max(0.05, 1 - min))
}

function alpha(dt: number, cutoffHz: number) {
  const tau = 1 / (2 * Math.PI * Math.max(1e-4, cutoffHz))
  return 1 / (1 + tau / Math.max(1e-5, dt))
}

/** Casiez et al. (CHI 2012) One-Euro Filter for low-jitter, low-lag scalar signals. */
export class OneEuroFilter {
  private xPrev?: number
  private dxPrev = 0

  constructor(
    public minCutoff = 1.0,
    public beta = 0.05,
    public dCutoff = 1.0,
  ) {}

  get value() {
    return this.xPrev
  }

  reset(x?: number) {
    this.xPrev = x
    this.dxPrev = 0
  }

  filter(x: number, dt: number, minCutoff = this.minCutoff, beta = this.beta, dCutoff = this.dCutoff) {
    if (!Number.isFinite(x)) return this.xPrev ?? 0
    if (this.xPrev === undefined || dt <= 0 || dt > 0.5) {
      this.xPrev = x
      this.dxPrev = 0
      return x
    }
    const dx = Math.abs((x - this.xPrev) / dt)
    const ad = alpha(dt, dCutoff)
    const edx = ad * dx + (1 - ad) * this.dxPrev
    this.dxPrev = edx
    const cutoff = minCutoff + beta * edx
    const a = alpha(dt, cutoff)
    const out = a * x + (1 - a) * this.xPrev
    this.xPrev = out
    return out
  }
}

/** Axis-specialized 3D One-Euro filter allowing stronger denoising on monocular Z depth. */
export class OneEuroVec3Filter {
  private fx: OneEuroFilter
  private fy: OneEuroFilter
  private fz: OneEuroFilter

  constructor(
    xyMinCutoff = 0.9,
    xyBeta = 0.012,
    zMinCutoff = 0.42,
    zBeta = 0.002,
    dCutoff = 1.0,
    zDCutoff = 0.75,
  ) {
    this.fx = new OneEuroFilter(xyMinCutoff, xyBeta, dCutoff)
    this.fy = new OneEuroFilter(xyMinCutoff, xyBeta, dCutoff)
    this.fz = new OneEuroFilter(zMinCutoff, zBeta, zDCutoff)
  }

  reset(v?: Vec3Like) {
    this.fx.reset(v?.x)
    this.fy.reset(v?.y)
    this.fz.reset(v?.z)
  }

  filter(
    v: Vec3Like,
    dt: number,
    xyScale = 1,
    zScale = 1,
  ): Vec3Like {
    return {
      x: this.fx.filter(v.x, dt, this.fx.minCutoff * xyScale, this.fx.beta * xyScale),
      y: this.fy.filter(v.y, dt, this.fy.minCutoff * xyScale, this.fy.beta * xyScale),
      z: this.fz.filter(v.z, dt, this.fz.minCutoff * zScale, this.fz.beta * zScale),
    }
  }
}

function normQ(q: QuatLike): QuatLike {
  const len = Math.hypot(q.x, q.y, q.z, q.w)
  if (len < 1e-8) return { x: 0, y: 0, z: 0, w: 1 }
  return { x: q.x / len, y: q.y / len, z: q.z / len, w: q.w / len }
}

function slerpQ(a: QuatLike, b: QuatLike, t: number): QuatLike {
  let dot = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w
  let bx = b.x, by = b.y, bz = b.z, bw = b.w
  if (dot < 0) {
    dot = -dot
    bx = -bx; by = -by; bz = -bz; bw = -bw
  }
  dot = clamp(dot, -1, 1)
  if (dot > 0.9995) {
    return normQ({
      x: a.x + (bx - a.x) * t,
      y: a.y + (by - a.y) * t,
      z: a.z + (bz - a.z) * t,
      w: a.w + (bw - a.w) * t,
    })
  }
  const theta = Math.acos(dot)
  const sinTheta = Math.sin(theta)
  const s0 = Math.sin((1 - t) * theta) / sinTheta
  const s1 = Math.sin(t * theta) / sinTheta
  return normQ({
    x: s0 * a.x + s1 * bx,
    y: s0 * a.y + s1 * by,
    z: s0 * a.z + s1 * bz,
    w: s0 * a.w + s1 * bw,
  })
}

/** Geodesic shortest-arc SLERP One-Euro filter for head and palm orientations. */
export class OneEuroQuatFilter {
  private qPrev?: QuatLike
  private speedPrev = 0

  constructor(
    public minCutoff = 1.1,
    public beta = 0.05,
    public dCutoff = 1.0,
  ) {}

  reset(q?: QuatLike) {
    this.qPrev = q ? normQ(q) : undefined
    this.speedPrev = 0
  }

  filter(qRaw: QuatLike, dt: number, minCutoff = this.minCutoff, beta = this.beta): QuatLike {
    const q = normQ(qRaw)
    if (!this.qPrev || dt <= 0 || dt > 0.5) {
      this.qPrev = q
      this.speedPrev = 0
      return q
    }
    const p = this.qPrev
    let dot = p.x * q.x + p.y * q.y + p.z * q.z + p.w * q.w
    const sign = dot < 0 ? -1 : 1
    dot = clamp(Math.abs(dot), 0, 1)
    // Numerically stable small-angle geodesic distance via atan2 of delta quaternion.
    const dx = q.x * sign * p.w - q.w * sign * p.x - q.y * sign * p.z + q.z * sign * p.y
    const dy = q.y * sign * p.w - q.w * sign * p.y - q.z * sign * p.x + q.x * sign * p.z
    const dz = q.z * sign * p.w - q.w * sign * p.z - q.x * sign * p.y + q.y * sign * p.x
    const angle = 2 * Math.atan2(Math.hypot(dx, dy, dz), dot)
    const speed = angle / dt
    const ad = alpha(dt, this.dCutoff)
    const eSpeed = ad * speed + (1 - ad) * this.speedPrev
    this.speedPrev = eSpeed
    const cutoff = minCutoff + beta * eSpeed
    const a = alpha(dt, cutoff)
    const out = slerpQ(p, q, a)
    this.qPrev = out
    return out
  }
}

/** Smoothly map a 0..1 user smoothing slider to One-Euro frequency & responsiveness multipliers. */
export function smoothingToCutoffScale(smoothing: number) {
  // smoothing = 0 -> very fast (4.5x higher cutoff, minimal lag)
  // smoothing = 0.4 (default) -> ~1.0x reference tuning
  // smoothing = 1.0 -> heavily damped (~0.32x cutoff)
  const s = unit(smoothing)
  return Math.exp((0.4 - s) * 2.1)
}
