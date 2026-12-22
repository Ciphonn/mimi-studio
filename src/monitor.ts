import {t,hardware} from './i18n'
import type { Channel, Observation } from './landmarks.worker'
import type { Capture } from './capture'
import { probeGpuProfile } from './gpu'
import { matchHandIndices } from './retarget'

const facialPaths = [
  [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109,10],
  [33,160,159,158,133,153,145,144,33],[362,385,386,387,263,373,374,380,362],
  [70,63,105,66,107],[336,296,334,293,300],[168,6,1],
  [61,40,37,0,267,270,291,321,314,17,84,91,61],[78,81,13,311,308,317,14,87,78]
]
// Include hips, thighs, knees and ankles so turns and full-body depth are visible.
const armPaths = [[15,13,11,12,14,16],[11,23,24,12],[23,25,27],[24,26,28]]
const fingers = [[0,1,2,3,4],[0,5,6,7,8],[5,9,10,11,12],[9,13,14,15,16],[13,17,18,19,20],[17,0]]
type Dot = { x: number; y: number; visibility?: number }
type Entry = { data: Observation; time: number }

/** Single-source preview canvas that pairs each frame with its exact matched detections (0-px drift). */
export class Monitor {
  private root = document.querySelector<HTMLElement>('#monitor')!
  private video = this.root.querySelector('video')!
  private canvas = this.root.querySelector('canvas')!
  private ctx = this.canvas.getContext('2d')!
  private latest = new Map<Channel, Entry>()
  private timers = new Map<Channel, number>()
  private frame = 0
  private lastBgTime = -1
  private perfEl?: HTMLElement

  constructor(private capture: Capture) {
    this.video.addEventListener('resize', () => this.refresh())
    const footer = this.root.querySelector('footer')
    if (footer) {
      let badge = footer.querySelector<HTMLElement>('[data-perf]')
      if (!badge) {
        badge = document.createElement('span')
        badge.dataset.perf = '1'
        badge.className = 'perf-chip'
        badge.textContent = '…'
        footer.appendChild(badge)
      }
      this.perfEl = badge
    }
    capture.onObservation = (channel, data, frameTime) => {
      if (this.root.hidden) return
      clearTimeout(this.timers.get(channel))
      if (data) {
        this.latest.set(channel, { data, time: frameTime })
        this.timers.set(channel, window.setTimeout(() => { this.latest.delete(channel); this.schedule() }, 650))
      } else this.latest.delete(channel)
      const anchor = this.previewAnchor()
      this.capture.pinPreviewTime(anchor?.time)
      this.schedule()
    }
    capture.onTelemetry = () => {
      if (!this.perfEl) return
      const parts: string[] = [hardware(this.capture.backendSummary)]
      if (this.capture.fps > 0) parts.push(`${this.capture.fps}fps`)
      if (this.capture.faceLatencyMs > 0) parts.push(`${this.capture.faceLatencyMs}ms`)
      this.perfEl.textContent = parts.join(' ')
    }
  }

  refresh() {
    const c = this.capture
    const show = document.querySelector<HTMLInputElement>('#preview')!.checked
    c.previewEnabled = show
    this.root.hidden = !c.running || !show
    this.root.classList.toggle('mirrored', c.mirror)
    if (this.root.hidden) {
      this.latest.clear()
      this.timers.forEach(id => clearTimeout(id))
      this.timers.clear()
      cancelAnimationFrame(this.frame)
      this.frame = 0
      this.lastBgTime = -1
      this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height)
      return
    }
    if (!c.enableBody) this.latest.delete('body')
    if (!c.enableBody || !c.enableHands) this.latest.delete('hands')
    const aspect = this.video.videoWidth / this.video.videoHeight || 16 / 9
    this.root.style.setProperty('--ratio', String(aspect))
    this.canvas.width = 640
    this.canvas.height = Math.round(640 / aspect)
    this.paint()
  }

  private schedule() {
    if (!this.frame) this.frame = requestAnimationFrame(() => { this.frame = 0; this.paint() })
  }

  private updateBadges(acceptedHandsCount?: number) {
    for (const key of ['face', 'body', 'hands'] as const) {
      const label = this.root.querySelector<HTMLElement>('[data-track="' + key + '"]')!
      const entry = this.latest.get(key)
      const count = key === 'hands' && entry?.data.channel === 'hands'
        ? (acceptedHandsCount ?? entry.data.hands.length)
        : Number(!!entry)
      const enabled = key === 'face' || (this.capture.enableBody && (key === 'body' || this.capture.enableHands))
      label.dataset.count = String(count)
      label.hidden = !enabled
      if (key === 'hands') label.textContent = t(count === 1 ? '1 hand' : count === 2 ? '2 hands' : 'Hands')
    }
  }

  // Use the most recent measurement with a matching camera frame. A late
  // face worker should not hide the hands or freeze the whole inset.
  private previewAnchor() {
    return Array.from(this.latest.values()).sort((a,b)=>b.time-a.time)
      .find(entry=>this.capture.getPreviewFrame(entry.time))
  }

  private paint() {
    const g = this.ctx, w = this.canvas.width, h = this.canvas.height
    const face = this.latest.get('face')
    const body = this.latest.get('body')
    const hands = this.latest.get('hands')
    const aspect = h / Math.max(1, w)
    const accepted = hands?.data.channel === 'hands' && body?.data.channel === 'body'
      ? matchHandIndices(body.data, hands.data, aspect)
      : null
    const visibleHands = hands?.data.channel === 'hands'
      ? (accepted ? accepted.size : hands.data.hands.length)
      : 0

    // Prefer the exact captured video frame belonging to the newest available face (or body) result
    // so the pink/mint/gold skeleton sits pixel-locked on the performer even during rapid motion.
    const anchor = this.previewAnchor()
    this.capture.pinPreviewTime(anchor?.time)
    this.updateBadges(hands && anchor && Math.abs(hands.time-anchor.time)<365 ? visibleHands : 0)
    const bgFrame = anchor ? this.capture.getPreviewFrame(anchor.time) : undefined
    // Never draw stale landmarks over an unmatched live <video> frame — keep the last synced canvas frame!
    if (anchor && !bgFrame) return
    g.clearRect(0, 0, w, h)
    if (bgFrame) {
      try {
        g.drawImage(bgFrame as CanvasImageSource, 0, 0, w, h)
        this.lastBgTime = anchor!.time
      } catch {
        return
      }
    } else if (!anchor && this.video.readyState >= 2) {
      g.drawImage(this.video, 0, 0, w, h)
    }

    g.lineJoin = g.lineCap = 'round'
    function trace(points: Dot[], paths: number[][], color: string, width: number, r: number, alpha = 1) {
      if (alpha <= 0.05) return
      g.save()
      g.globalAlpha = alpha
      const good = (d: Dot) => d && (paths !== armPaths || (d.visibility ?? 1) > 0.30)
      const seen = new Set<number>()
      g.beginPath()
      for (const path of paths) {
        let pen = false
        for (const i of path) {
          const d = points[i]
          if (!good(d)) { pen = false; continue }
          if (pen) g.lineTo(d.x * w, d.y * h)
          else g.moveTo(d.x * w, d.y * h)
          pen = true
          seen.add(i)
        }
      }
      g.strokeStyle = '#281739ab'; g.lineWidth = width + 2; g.stroke()
      g.strokeStyle = color; g.lineWidth = width; g.stroke()
      if (r) {
        g.beginPath()
        for (const i of seen) {
          const { x, y } = points[i]
          g.moveTo(w * x + r, h * y); g.arc(w * x, h * y, r, 0, Math.PI * 2)
        }
        g.fillStyle = 'white'; g.fill(); g.strokeStyle = '#392041'; g.lineWidth = 1.5; g.stroke()
      }
      g.restore()
    }

    // Cross-channel skew gating sized for 4.5 Hz CPU body cadence (~222 ms period):
    // full opacity up to 140 ms, gentle linear fade 140..380 ms, hidden beyond 380 ms.
    const skewAlpha = (entry: Entry | undefined) => {
      if (!entry || !anchor) return 0
      const skew = Math.abs(entry.time - anchor.time)
      if (skew <= 140) return 1
      if (skew >= 380) return 0
      return 1 - (skew - 140) / 240
    }

    if (body?.data.channel === 'body') trace(body.data.points, armPaths, '#6bffdf', 3.5, 5.2, skewAlpha(body))
    if (face?.data.channel === 'face' && face.data.xy) {
      const a = skewAlpha(face)
      const p = face.data.xy
      const dots = Array.from({ length: p.length / 2 }, (_, i) => ({ x: p[i * 2], y: p[i * 2 + 1] }))
      if (a > 0.05) {
        if (!probeGpuProfile().weakIgpu) {
          g.save(); g.globalAlpha = a; g.fillStyle = '#fff9'
          g.beginPath()
          for (const d of dots) g.rect(w * d.x - 0.7, h * d.y - 0.7, 1.4, 1.4)
          g.fill()
          g.restore()
        }
        trace(dots, facialPaths, '#ff9ed2', 2.2, 0, a)
        trace(dots, [[468], [473]], '#fff', 1, 2.8, a)
      }
    }
    if (hands?.data.channel === 'hands') {
      const ha = skewAlpha(hands)
      hands.data.hands.forEach((hand, i) => {
        if (accepted && !accepted.has(i)) return
        trace(hand, fingers, '#ffe380', 3.2, 4.0, ha)
      })
    }
  }
}
