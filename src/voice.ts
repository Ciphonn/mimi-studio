import { clamp, unit } from './filters'
import { Articulation } from './articulation'
import type { LipObservation } from './rig'

// Phoneme targets for the shared lip contour. Keep expression separate so
// rounded vowels, soft speech and held emotions can blend continuously.
type Recipe = {
  jaw: number
  close: number
  press: number
  rollU: number
  rollL: number
  funnel: number
  pucker: number
  stretch: number
  smile: number
  up: number
  down: number
  consonant: boolean
}

const ZERO: Recipe = {
  jaw: 0, close: 0, press: 0, rollU: 0, rollL: 0,
  funnel: 0, pucker: 0, stretch: 0, smile: 0, up: 0, down: 0, consonant: false,
}

export const VISEME_RECIPES: Record<string, Recipe> = {
  sil: ZERO,
  // Bilabial stop (M, B, P): full seal via real mouthClose + strong lip press + upper roll.
  PP: { jaw: 0.00, close: 1.00, press: 0.86, rollU: 0.36, rollL: 0.00, funnel: 0.00, pucker: 0.16, stretch: 0.00, smile: 0, up: 0.00, down: 0.00, consonant: true },
  // Labiodental fricative (F, V): tuck the lower lip up to the incisors.
  FF: { jaw: 0.00, close: 0.36, press: 0.43, rollU: 0.00, rollL: 0.17, funnel: 0.00, pucker: 0.00, stretch: 0.14, smile: 0, up: 0.34, down: 0.00, consonant: true },
  // Dental fricative (TH, DH): narrow dental gap.
  TH: { jaw: 0.14, close: 0.00, press: 0.00, rollU: 0.00, rollL: 0.00, funnel: 0.00, pucker: 0.04, stretch: 0.16, smile: 0, up: 0.18, down: 0.16, consonant: true },
  // Alveolar stop (T, D): crisp small-medium opening.
  DD: { jaw: 0.22, close: 0.00, press: 0.04, rollU: 0.00, rollL: 0.00, funnel: 0.04, pucker: 0.04, stretch: 0.16, smile: 0, up: 0.15, down: 0.16, consonant: true },
  // Velar stop (K, G): medium open back consonant.
  kk: { jaw: 0.32, close: 0.00, press: 0.00, rollU: 0.00, rollL: 0.00, funnel: 0.14, pucker: 0.10, stretch: 0.06, smile: 0, up: 0.10, down: 0.14, consonant: true },
  // Postalveolar affricate (CH, SH, J): flared rounded lip tube, clearly distinct from RR & U.
  CH: { jaw: 0.11, close: 0.00, press: 0.00, rollU: 0.08, rollL: 0.00, funnel: 0.72, pucker: 0.46, stretch: 0.00, smile: 0, up: 0.24, down: 0.18, consonant: true },
  // Sibilant fricative (S, Z): crisp clenched dental hiss, narrow vertical opening vs I.
  SS: { jaw: 0.02, close: 0.26, press: 0.18, rollU: 0.00, rollL: 0.00, funnel: 0.00, pucker: 0.00, stretch: 0.34, smile: 0, up: 0.22, down: 0.20, consonant: true },
  // Nasal / liquid (N, NG): relaxed narrow aperture.
  nn: { jaw: 0.16, close: 0.00, press: 0.00, rollU: 0.00, rollL: 0.00, funnel: 0.00, pucker: 0.05, stretch: 0.12, smile: 0, up: 0.10, down: 0.12, consonant: false },
  // Rhotic/liquid (model-en-mixed.bin aliases /l/ with /r/ into RR): gentle neutral rounding, never kiss-pucker!
  RR: { jaw: 0.22, close: 0.00, press: 0.00, rollU: 0.04, rollL: 0.00, funnel: 0.26, pucker: 0.22, stretch: 0.00, smile: 0, up: 0.08, down: 0.08, consonant: false },
  // Open vowel (Ah): relaxed lip corners and a broad lower arc.
  aa: { jaw: 0.72, close: 0.00, press: 0.00, rollU: 0.00, rollL: 0.00, funnel: 0.16, pucker: 0.00, stretch: 0.08, smile: 0, up: 0.14, down: 0.22, consonant: false },
  // Mid-front vowel (Eh): unmistakably open & mid-wide vs I and aa.
  E:  { jaw: 0.50, close: 0.00, press: 0.00, rollU: 0.00, rollL: 0.00, funnel: 0.04, pucker: 0.00, stretch: 0.34, smile: 0, up: 0.18, down: 0.18, consonant: false },
  // High-front vowel (EE): crisp horizontal pull via stretch (no forced smile).
  I:  { jaw: 0.12, close: 0.00, press: 0.00, rollU: 0.00, rollL: 0.00, funnel: 0.00, pucker: 0.00, stretch: 0.56, smile: 0, up: 0.20, down: 0.15, consonant: false },
  // Mid-back rounded vowel (Oh): relaxed oval, with the incisors covered.
  O:  { jaw: 0.60, close: 0.00, press: 0.00, rollU: 0.00, rollL: 0.00, funnel: 0.92, pucker: 0.29, stretch: 0.00, smile: 0, up: 0.00, down: 0.00, consonant: false },
  // High-back rounded vowel (OO): tight small forward pucker.
  U:  { jaw: 0.225, close: 0.00, press: 0.00, rollU: 0.00, rollL: 0.00, funnel: 0.33, pucker: 0.94, stretch: 0.00, smile: 0, up: 0.00, down: 0.00, consonant: false },
}

const VISEME_NAMES = ['aa', 'E', 'I', 'O', 'U', 'PP', 'SS', 'TH', 'DD', 'FF', 'kk', 'nn', 'RR', 'CH', 'sil'] as const
const VOICED_NAMES = VISEME_NAMES.slice(0, 14)

const FRIENDLY_LABELS: Record<string, string> = {
  sil: 'Quiet', aa: 'A', E: 'E', I: 'I', O: 'O', U: 'U',
  PP: 'M/B/P', FF: 'F/V', TH: 'TH', DD: 'T/D', kk: 'K/G',
  CH: 'CH/SH', SS: 'S/Z', nn: 'N/L', RR: 'R/L',
}

type Face = Record<string, number>
type HeadAudioEvent = { event: string; viseme?: number | null; distances?: ArrayLike<number>; db?: number; active?: boolean; inactive?: boolean; t?: number }
type Detector = AudioWorkletNode & {
  onvalue: ((key: string, val: number) => void) | null
  onviseme: ((ev: HeadAudioEvent) => void) | null
  onvad: ((ev: HeadAudioEvent) => void) | null
  onended: ((ev: HeadAudioEvent) => void) | null
  loadModel: (url: string) => Promise<void>
  update: (dt: number) => void
  calibrate: () => void
}

/** Shared Top-K sharpened Mahalanobis distance decoder (used identically in live Voice & tests). */
export function decodeVisemeDistances(
  distances: ArrayLike<number>,
  protoVisemes: readonly number[],
): Float32Array {
  const minDist = new Float32Array(15).fill(Infinity)
  const count = Math.min(distances.length, protoVisemes.length)
  for (let r = 0; r < count; r++) {
    const v = protoVisemes[r]
    if (v >= 0 && v < 15 && distances[r] < minDist[v]) minDist[v] = distances[r]
  }
  let best = Infinity
  for (let i = 0; i < 15; i++) if (minDist[i] < best) best = minDist[i]
  const out = new Float32Array(15)
  if (!Number.isFinite(best)) { out[14] = 1; return out }

  // Bounded temperature (NOT scale-invariant!) so well-separated winners stay crisp & full-amplitude.
  const sorted = Array.from(minDist).filter(Number.isFinite).sort((a, b) => a - b)
  const gap = Math.max(0.5, (sorted[2] ?? best + 2) - best)
  const temp = clamp(gap * 0.28, 0.55, 3.8)

  const probs = new Float32Array(15)
  let top = 0
  for (let i = 0; i < 15; i++) {
    const d = minDist[i] - best
    if (!Number.isFinite(d)) continue
    const p = Math.exp(-d / temp)
    probs[i] = p
    if (p > top) top = p
  }
  // Keep top-3 candidates and discard runners-up < 18% of winner, then sharpen (p^2.2).
  const ranked = Array.from({ length: 15 }, (_, i) => i).sort((a, b) => probs[b] - probs[a])
  const allowed = new Set(ranked.slice(0, 3))
  let sum = 0
  for (let i = 0; i < 15; i++) {
    if (!allowed.has(i) || probs[i] < top * 0.18) continue
    const s = Math.pow(probs[i], 2.2)
    out[i] = s
    sum += s
  }
  if (sum <= 1e-6) { out[ranked[0]] = 1; return out }
  for (let i = 0; i < 15; i++) out[i] /= sum
  return out
}

async function readPrototypeMap(url: string) {
  const res = await fetch(url)
  if (!res.ok) return []
  const buf = await res.arrayBuffer()
  const view = new DataView(buf)
  const map: number[] = []
  for (let off = 0; off + 368 <= buf.byteLength; off += 368) {
    map.push(view.getUint8(off + 7))
  }
  return map
}

export class Voice {
  private articulation = new Articulation()
  private generation = 0
  private stream?: MediaStream
  private ctx?: AudioContext
  private analyser?: AnalyserNode
  private fftBuf?: Uint8Array<ArrayBuffer>
  private detector?: Detector
  private prototypeVisemes: number[] = []
  private targets: Record<string, number> = {}
  private smoothed: Record<string, number> = {}
  private speechActivity = 0
  private lastDb = -60
  private dbHistory: { t: number; db: number }[] = []
  private peakHold: { key: string; started: number; until: number } | null = null
  private refractoryUntil = 0
  private sibilantActive = false
  private lastFrameTime = -Infinity
  private vadOpen = false
  private calibrated = false
  private rawRms = 0
  speakerMeanHz = 165
  preview = ''
  label = 'Quiet'
  dominant = 'sil'
  level = 0
  get weights(): Readonly<Record<string, number>> { return this.smoothed }
  get active() { return !!this.detector }
  get isCalibrated() { return this.calibrated }

  stop() {
    this.articulation.reset()
    this.generation++
    this.stream?.getTracks().forEach(t => t.stop())
    this.stream = undefined
    try { this.detector?.port.close() } catch {}
    this.detector = undefined
    this.analyser = undefined
    this.fftBuf = undefined
    void this.ctx?.close().catch(() => {})
    this.ctx = undefined
    this.prototypeVisemes = []
    this.targets = {}
    this.smoothed = {}
    this.speechActivity = 0
    this.lastDb = -60
    this.rawRms = 0
    this.dbHistory = []
    this.peakHold = null
    this.refractoryUntil = 0
    this.sibilantActive = false
    this.lastFrameTime = -Infinity
    this.vadOpen = false
    this.calibrated = false
    this.preview = ''
    this.label = 'Quiet'
    this.dominant = 'sil'
    this.level = 0
  }

  calibrateRoom() {
    if (!this.detector) return false
    this.detector.calibrate()
    this.calibrated = true
    return true
  }

  setSpeakerPitch(hz: number) {
    this.speakerMeanHz = clamp(hz, 75, 360)
    const param = this.detector?.parameters.get('speakerMeanHz')
    if (param && this.ctx) param.setValueAtTime(this.speakerMeanHz, this.ctx.currentTime)
  }

  async start(lost: () => void) {
    const input = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      video: false,
    })
    try {
      await this.startWithStream(input, lost, true)
    } catch (e) {
      input.getTracks().forEach(t => t.stop())
      throw e
    }
  }

  async startWithStream(input: MediaStream, lost: () => void, ownsTracks = false) {
    this.stop()
    const id = this.generation
    const ctx = this.ctx = new AudioContext()
    const base = '/voice/'
    // Load the public worklet library verbatim in development and production.
    const moduleUrl = new URL(base + 'headaudio.min.mjs', location.origin).href
    const modelUrl = base + 'model-en-mixed.bin'
    try {
      const resumed = ctx.resume()
      if (id !== this.generation) {
        if (ownsTracks) input.getTracks().forEach(t => t.stop())
        return
      }
      this.stream = ownsTracks ? input : undefined
      const [lib, protoMap] = await Promise.all([
        import(/* @vite-ignore */ moduleUrl),
        readPrototypeMap(modelUrl),
        ctx.audioWorklet.addModule(base + 'headworklet.min.mjs'),
        resumed,
      ])
      if (id !== this.generation) return
      this.prototypeVisemes = protoMap
      // silSensitivity MUST be passed in initial parameterData (headworklet typo blocks runtime updates).
      const node: Detector = new lib.HeadAudio(ctx, {
        visemeMinMs: 0,
        visemeRampMs: 30,
        visemeEasingSharpness: 4,
        visemeMaxs: Array(15).fill(1),
        processorOptions: {
          visemeEventsEnabled: true,
          vadEventsEnabled: true,
        },
        parameterData: {
          vadMode: 1,
          vadGateActiveDb: -42,
          vadGateActiveMs: 10,
          vadGateInactiveDb: -55,
          vadGateInactiveMs: 55,
          silMode: 1,
          silSensitivity: 1.08,
          speakerMeanHz: this.speakerMeanHz,
        },
      })
      await node.loadModel(modelUrl)
      if (id !== this.generation) return
      const fail = () => { if (id === this.generation) { this.stop(); lost() } }
      node.onprocessorerror = fail
      const track = input.getAudioTracks()[0]
      if (track) track.addEventListener('ended', fail, { once: true })

      // Parallel non-pre-emphasized AnalyserNode with wide dB headroom so loud speech never clips S/Z ratio.
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 512
      analyser.minDecibels = -85
      analyser.maxDecibels = -10
      analyser.smoothingTimeConstant = 0.25
      this.analyser = analyser
      this.fftBuf = new Uint8Array(new ArrayBuffer(analyser.frequencyBinCount))

      node.onvad = ev => {
        if (id !== this.generation) return
        if (typeof ev.db === 'number' && Number.isFinite(ev.db)) {
          const now = performance.now()
          this.dbHistory.push({ t: now, db: ev.db })
          while (this.dbHistory.length > 0 && now - this.dbHistory[0].t > 120) this.dbHistory.shift()
          this.lastDb = ev.db
          this.level = unit((ev.db + 52) / 30)
        }
        if (ev.active) this.vadOpen = true
        if (ev.inactive) this.vadOpen = false
      }

      node.onended = () => {
        if (id !== this.generation) return
        this.vadOpen = false
        this.dbHistory = []
        for (const k of VOICED_NAMES) this.targets[k] = 0
        this.targets.sil = 1
      }

      node.onviseme = ev => {
        if (id !== this.generation) return
        this.ingestVisemeEvent(ev)
      }

      node.onvalue = (key, val) => {
        if (id !== this.generation || this.prototypeVisemes.length > 0) return
        this.targets[key.slice(7)] = val
      }

      const source = ctx.createMediaStreamSource(input)
      source.connect(node)
      source.connect(analyser)
      this.detector = node
    } catch (e) {
      if (id !== this.generation) return
      this.stop()
      throw e
    }
  }

  /** Detect high-frequency sibilance (3.8–8.5 kHz vs 0.18–2 kHz) to rescue S/Z/SH misses in HeadAudio. */
  private sampleSpectrum(): { sibilant: number; lowRms: number; highRms: number } {
    if (!this.analyser || !this.fftBuf || !this.ctx) return { sibilant: 0, lowRms: 0, highRms: 0 }
    this.analyser.getByteFrequencyData(this.fftBuf)
    const binHz = this.ctx.sampleRate / this.analyser.fftSize
    let low = 0, lowN = 0, high = 0, highN = 0
    for (let i = 1; i < this.fftBuf.length; i++) {
      const f = i * binHz
      const v = this.fftBuf[i] / 255
      if (f >= 180 && f <= 2000) { low += v * v; lowN++ }
      else if (f >= 3800 && f <= 8500) { high += v * v; highN++ }
    }
    const lowRms = Math.sqrt(low / Math.max(1, lowN))
    const highRms = Math.sqrt(high / Math.max(1, highN))
    const ratio = highRms / Math.max(0.06, lowRms)
    const sibilant = highRms > 0.11 && ratio > 1.05 ? unit((ratio - 1.02) * 1.45) : 0
    return { sibilant, lowRms, highRms }
  }

  private ingestVisemeEvent(ev: HeadAudioEvent) {
    const now = performance.now()
    this.lastFrameTime = now
    this.vadOpen = ev.viseme !== 14 && ev.viseme !== null
    const dists = ev.distances
    let probs: Float32Array
    if (dists && dists.length && this.prototypeVisemes.length > 0) {
      probs = decodeVisemeDistances(dists, this.prototypeVisemes)
    } else {
      probs = new Float32Array(15)
      if (typeof ev.viseme === 'number' && ev.viseme >= 0 && ev.viseme < 15) probs[ev.viseme] = 1
      else probs[14] = 1
    }

    // Check energy dip over ~28–64 ms window; never latch PP/FF over strong unvoiced high-band sibilance!
    const spec = this.sampleSpectrum()
    this.rawRms = spec.lowRms
    const refDb = this.dbHistory.find(h => now - h.t >= 28 && now - h.t <= 64)?.db ?? this.lastDb
    const dbDrop = refDb - this.lastDb
    if (this.peakHold && now >= this.peakHold.until) {
      this.peakHold = null
      this.refractoryUntil = now + 45
    }
    if (!this.peakHold && now >= this.refractoryUntil && spec.sibilant < 0.42) {
      if (ev.viseme === 5 || (probs[5] > 0.25 && dbDrop > 4.5)) {
        this.peakHold = { key: 'PP', started: now, until: now + 52 }
      } else if (ev.viseme === 9 || (probs[9] > 0.28 && dbDrop > 4.0)) {
        this.peakHold = { key: 'FF', started: now, until: now + 44 }
      }
    }

    for (let i = 0; i < 15; i++) this.targets[VISEME_NAMES[i]] = probs[i]

    // High-band sibilant rescue for S/Z (including word-initial unvoiced "S-top") when HeadAudio misses fricatives.
    const sibilantHit = !this.peakHold && ((spec.sibilant > 0.35 && this.vadOpen) || (spec.sibilant > 0.45 && spec.highRms > 0.14))
    if (sibilantHit) {
      this.vadOpen = true
      const att = 1 - 0.75 * spec.sibilant
      for (const k of VOICED_NAMES) if (k !== 'SS') this.targets[k] = (this.targets[k] ?? 0) * att
      this.targets.SS = Math.max(this.targets.SS ?? 0, Math.min(0.95, spec.sibilant * 0.92))
      this.targets.sil = (this.targets.sil ?? 0) * att
    }

    if (this.peakHold && now < this.peakHold.until) {
      const pk = this.peakHold.key
      for (const k of VISEME_NAMES) this.targets[k] = k === pk ? 0.96 : 0
    } else if ((this.targets.sil ?? 0) > 0.58) {
      for (const k of VOICED_NAMES) this.targets[k] *= 0.15
    }
  }

  apply(f: Face, dt: number, range: number, lips?: LipObservation) {
    if (!this.detector && !this.preview) return
    const step = clamp(dt, 0.001, 0.08)
    this.detector?.update(Math.min(74, step * 1000))

    const now = performance.now()
    // Also poll spectrum at frame rate so pure unvoiced "SSS" bursts trigger immediately even if HeadAudio emits no event.
    // Guard PP/FF against weak plosive/F spikes, and clear stale SS immediately once sibilance ends.
    if (this.detector && !this.preview) {
      const spec = this.sampleSpectrum()
      this.rawRms = spec.lowRms
      if (spec.sibilant > 0.45 && spec.highRms > 0.14) {
        if (this.peakHold?.key === 'PP' && spec.sibilant > 0.62 && spec.highRms > 0.18) this.peakHold = null
        else if (this.peakHold?.key === 'FF' && (this.targets.FF ?? 0) <= 0.35 && spec.sibilant > 0.62) this.peakHold = null
        this.sibilantActive = true
        this.lastFrameTime = now
        this.vadOpen = true
        const att = 1 - 0.78 * spec.sibilant
        for (const k of VOICED_NAMES) if (k !== 'SS') this.targets[k] = (this.targets[k] ?? 0) * att
        this.targets.SS = Math.max(this.targets.SS ?? 0, Math.min(0.95, spec.sibilant * 0.92))
        this.targets.sil = (this.targets.sil ?? 0) * att
      } else if (this.sibilantActive && spec.sibilant < 0.30) {
        this.sibilantActive = false
        this.targets.SS = 0
        if (!this.vadOpen) {
          for (const k of VOICED_NAMES) this.targets[k] = 0
          this.targets.sil = 1
        }
      } else if (now - this.lastFrameTime > 140 && !this.vadOpen) {
        for (const k of VOICED_NAMES) this.targets[k] = 0
        this.targets.sil = 1
      }
    }

    const sealingNow = !this.preview && !!this.peakHold && now < this.peakHold.until && this.peakHold.key === 'PP'
    const crispClosure = !this.preview && ((this.targets.FF ?? 0) > 0.45 || (this.targets.SS ?? 0) > 0.45)

    // Asymmetric attack-release envelopes. During active PP seal (or crisp FF/SS), bypass slow vowel tail
    // so jawOpen snaps cleanly to 0.00–0.02 instead of floating at 0.07!
    let voicedTotal = 0
    let peak = 0.045
    let dominant = 'sil'
    const blend = { jaw: 0, close: 0, press: 0, rollU: 0, rollL: 0, funnel: 0, pucker: 0, stretch: 0, smile: 0, up: 0, down: 0 }

    for (const key of VOICED_NAMES) {
      const rec = VISEME_RECIPES[key]
      const target = this.preview ? Number(key === this.preview) : (this.targets[key] ?? 0)
      const current = this.smoothed[key] ?? 0
      const tau = target > current
        ? (this.preview ? 0.022 : key === 'PP' ? 0.009 : rec.consonant ? 0.018 : 0.032)
        : (this.preview ? 0.030 : sealingNow ? 0.013 : crispClosure ? 0.016 : rec.consonant ? 0.044 : 0.068)
      const w = current + (target - current) * (1 - Math.exp(-step / tau))
      this.smoothed[key] = w < 0.003 ? 0 : w
      if (w <= 0) continue
      if (w > peak) { peak = w; dominant = key }
      voicedTotal += w
      blend.jaw += rec.jaw * w
      blend.close += rec.close * w
      blend.press += rec.press * w
      blend.rollU += rec.rollU * w
      blend.rollL += rec.rollL * w
      blend.funnel += rec.funnel * w
      blend.pucker += rec.pucker * w
      blend.stretch += rec.stretch * w
      blend.smile += rec.smile * w
      blend.up += rec.up * w
      blend.down += rec.down * w
    }

    const activeSpeech = this.preview ? 1 : unit(voicedTotal * 1.45)
    const actTau = activeSpeech > this.speechActivity ? 0.022 : 0.17
    this.speechActivity += (activeSpeech - this.speechActivity) * (1 - Math.exp(-step / actTau))

    this.dominant = dominant
    this.label = FRIENDLY_LABELS[dominant] ?? dominant

    // Normalize shape ratios safely so sparse frames keep crisp full amplitudes.
    const norm = Math.max(0.42, voicedTotal)
    // Crossfade articulation details with the same envelopes as the lips.
    // F/V rests against the top teeth, TH brings the tongue toward them.
    const weight = (sound: string) => (this.smoothed[sound] ?? 0) / norm
    f.teethContact = unit(weight('FF') + .84 * weight('SS') + .39 * weight('I') + .18 * weight('E') + .35 * weight('CH'))
    f.tongueContact = unit(weight('TH') + .42 * weight('DD') + .26 * weight('nn'))
    const envLevel = this.preview ? 1 : Math.max(this.level, unit((this.rawRms - 0.10) / 0.52))
    const loudness = this.preview ? 1 : (0.86 + 0.14 * envLevel)
    const jawV = clamp((blend.jaw / norm) * range * loudness, 0, 0.72)
    const closeV = clamp(blend.close / norm, 0, 1)
    const pressV = clamp(blend.press / norm, 0, 0.90)
    const rollUV = clamp(blend.rollU / norm, 0, 0.45)
    const rollLV = clamp(blend.rollL / norm, 0, 0.25)
    const funnelV = clamp((blend.funnel / norm) * Math.min(1.12, range), 0, 0.96)
    const puckerV = clamp((blend.pucker / norm) * Math.min(1.12, range), 0, 0.95)
    const rounded = clamp(puckerV * 0.95 + funnelV * 0.55, 0, 1)
    const seal = clamp(closeV + 0.65 * pressV, 0, 1)
    const stretchV = clamp((blend.stretch / norm) * (1 - 0.85 * rounded), 0, 0.62)
    const upV = clamp(blend.up / norm, 0, 0.36)
    const downV = clamp(blend.down / norm, 0, 0.30)

    // Selective Hybrid Emotion + Phoneme Fusion:
    // Negative emotions (frown / angry browDown) block smiling and survive speech!
    const s = this.speechActivity
    const camJaw = this.preview ? 0 : (f.jawOpen ?? 0)
    const camPucker = this.preview ? 0 : (f.mouthPucker ?? 0)
    const camFunnel = this.preview ? 0 : (f.mouthFunnel ?? 0)
    const camSmileL = this.preview ? 0 : Math.min(0.88, f.mouthSmileLeft ?? 0)
    const camSmileR = this.preview ? 0 : Math.min(0.88, f.mouthSmileRight ?? 0)
    const camFrownL = this.preview ? 0 : (f.mouthFrownLeft ?? 0)
    const camFrownR = this.preview ? 0 : (f.mouthFrownRight ?? 0)
    const camPuff = this.preview ? 0 : (f.cheekPuff ?? 0)
    const negAffect = this.preview ? 0 : clamp((Math.max(camFrownL, camFrownR, f.browDownLeft ?? 0, f.browDownRight ?? 0) - 0.16) * 1.55, 0, 1)

    // Avatar.draw applies the close envelope once, after the final pose.
    f.jawOpen = Math.max(jawV, camJaw * (1 - 0.88 * s))
    f.mouthClose = Math.max(closeV, this.preview ? 0 : (f.mouthClose ?? 0) * (1 - s))
    f.mouthPucker = Math.max(puckerV, camPucker * (1 - 0.82 * s))
    f.mouthFunnel = Math.max(funnelV, camFunnel * (1 - 0.82 * s))
    f.mouthRollUpper = rollUV
    f.mouthRollLower = rollLV
    f.cheekPuff = camPuff * (1 - 0.9 * s)

    for (const [side, camSmile, camFrown] of [
      ['Left', camSmileL, camFrownL],
      ['Right', camSmileR, camFrownR],
    ] as const) {
      f['mouthPress' + side] = pressV
      f['mouthStretch' + side] = Math.max(stretchV, (this.preview ? 0 : (f['mouthStretch' + side] ?? 0)) * (1 - s))
      // Smile only shines through non-rounded, non-sealed, non-angry moments.
      const compatibleSmile = camSmile * (1 - 0.90 * rounded) * (1 - 0.92 * seal) * (1 - negAffect)
      f['mouthSmile' + side] = Math.max((blend.smile / norm) * (1 - negAffect), compatibleSmile)
      // Preserve angry/sad frowns while speaking (only lightly duck during extreme rounding/seal).
      f['mouthFrown' + side] = camFrown * (1 - 0.45 * rounded) * (1 - 0.35 * seal)
      f['mouthUpperUp' + side] = Math.max(upV, (this.preview ? 0 : (f['mouthUpperUp' + side] ?? 0)) * (1 - 0.7 * s))
      f['mouthLowerDown' + side] = Math.max(downV, (this.preview ? 0 : (f['mouthLowerDown' + side] ?? 0)) * (1 - 0.7 * s))
    }
    // Smoothly attenuate lateral jaw skew proportional to speech activity (no hard cliff!).
    for (const k of ['jawLeft', 'jawRight', 'jawForward', 'mouthLeft', 'mouthRight', 'mouthShrugUpper', 'mouthShrugLower']) {
      f[k] = (f[k] ?? 0) * (1 - s)
    }
    if (this.preview) this.articulation.reset()
    else this.articulation.apply(f, lips, step, range, camPucker, camFunnel, camSmileL, camSmileR)
  }
}
