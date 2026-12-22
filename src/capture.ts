import { Retarget } from './retarget'
import type { Backend, Channel, Observation, WorkerChannel, WorkerResponse } from './landmarks.worker'

type PendingSlot = { source: VideoFrame; time: number }
type ChannelWorker = {
  channel: WorkerChannel
  worker: Worker
  ready: boolean
  busy: boolean
  sent: number
  backend: Backend
  renderer: string
  poseModel?: string
  inferMs: number
  latest?: PendingSlot
}
type Processor = new (options: { track: MediaStreamTrack; maxBufferSize: number }) => { readable: ReadableStream<VideoFrame> }

function cameraError(error: unknown) {
  const name = error instanceof Error ? error.name : ''
  switch (name) {
    case 'NotAllowedError':
    case 'SecurityError': return 'Allow camera access in your browser’s site settings, then try again.'
    case 'NotFoundError':
    case 'OverconstrainedError': return 'Camera unavailable. Connect a camera or select another device.'
    case 'NotReadableError': return 'Could not open the camera. Close other apps using it and try again.'
    default: return error instanceof Error ? error.message : 'Could not start tracking.'
  }
}

export class Capture {
  onObservation?: (channel: Channel, data: Observation | null, frameTime: number) => void
  onTelemetry?: (info: { backend: Backend; summary: string; renderer: string; faceLatencyMs: number; poseModel: string }) => void
  mirror = true
  private _previewEnabled = true
  get previewEnabled() { return this._previewEnabled }
  set previewEnabled(v: boolean) {
    this._previewEnabled = v
    if (!v) this.clearPreviewBuffer()
  }
  preferGpu = true
  facePoints = 0
  mouthRange = 1
  mouthWidth = 1
  sensitivity = 1
  smoothing = 0.4
  enableBody = true
  enableHands = true
  running = false
  fps = 0
  faceLatencyMs = 0
  backend: Backend = 'CPU'
  backendSummary = 'CPU'
  renderer = ''
  poseModel = ''
  private video: HTMLVideoElement
  private onError: (message: string) => void
  private stream?: MediaStream
  private workers: ChannelWorker[] = []
  private tracker = new Retarget()
  private controller?: AbortController
  private frameCallback?: number
  private fallback?: number
  private previousVideoTime = -1
  private fpsStart = 0
  private frames = 0
  private previewBuffer = new Map<number, ImageBitmap | VideoFrame>()
  private previewOrder: number[] = []
  private previewCanvas?: OffscreenCanvas
  private previewCtx?: OffscreenCanvasRenderingContext2D | null
  private pinnedPreviewTime?: number
  private lastLatencySamples: number[] = []
  private lastWristsVisible = false
  private handSeenUntil = -Infinity
  private lastHandProbe = -Infinity

  constructor(video: HTMLVideoElement, onError: (message: string) => void) {
    this.video = video
    this.onError = onError
    video.muted = true
    video.playsInline = true
  }

  get face() { return this.running && this.tracker.active('face', performance.now()) }
  get body() { return this.running && this.enableBody && this.tracker.active('body', performance.now()) }
  get hands() { return this.running && this.enableBody && this.enableHands && this.tracker.active('hands', performance.now()) }
  calibrate() { return this.running && this.tracker.calibrate(performance.now()) }
  sample() { return this.tracker.sample(performance.now(), this) }

  getPreviewFrame(frameTime: number): ImageBitmap | VideoFrame | undefined {
    return this.previewBuffer.get(frameTime)
  }

  pinPreviewTime(frameTime: number | undefined) {
    this.pinnedPreviewTime = frameTime
  }

  /** Detach a preview snapshot onto an OffscreenCanvas ImageBitmap so raw camera VideoFrame pools never starve! */
  private snapshotPreviewFrame(time: number, frame: VideoFrame) {
    if (!this._previewEnabled || this.previewBuffer.has(time)) return
    const fw = frame.displayWidth || frame.codedWidth || 640
    const fh = frame.displayHeight || frame.codedHeight || 360
    const s = Math.min(1, 640 / Math.max(1, fw), 360 / Math.max(1, fh))
    const tw = Math.max(16, Math.round(fw * s / 2) * 2)
    const th = Math.max(16, Math.round(fh * s / 2) * 2)
    if (!this.previewCanvas) {
      this.previewCanvas = new OffscreenCanvas(tw, th)
      this.previewCtx = this.previewCanvas.getContext('2d', { alpha: false })
    } else if (this.previewCanvas.width !== tw || this.previewCanvas.height !== th) {
      this.previewCanvas.width = tw
      this.previewCanvas.height = th
    }
    if (!this.previewCtx) return
    this.previewCtx.drawImage(frame, 0, 0, tw, th)
    this.bufferPreviewFrame(time, this.previewCanvas.transferToImageBitmap())
  }

  private bufferPreviewFrame(time: number, frame: ImageBitmap | VideoFrame) {
    if (!this._previewEnabled) { frame.close(); return }
    const existing = this.previewBuffer.get(time)
    if (existing) { frame.close(); return }
    this.previewBuffer.set(time, frame)
    this.previewOrder.push(time)
    // Pin frames still in flight inside any worker or displayed/queued by Monitor (tight cap = 10/14).
    const inFlight = new Set(this.workers.filter(w => w.busy).map(w => w.sent))
    if (this.pinnedPreviewTime !== undefined) inFlight.add(this.pinnedPreviewTime)
    let attempts = this.previewOrder.length
    while (this.previewOrder.length > 10 && attempts-- > 0) {
      const oldest = this.previewOrder.shift()!
      if (inFlight.has(oldest) && this.previewOrder.length < 14) {
        this.previewOrder.push(oldest)
        continue
      }
      const old = this.previewBuffer.get(oldest)
      if (old) {
        old.close()
        this.previewBuffer.delete(oldest)
      }
    }
  }

  private clearPreviewBuffer() {
    for (const f of this.previewBuffer.values()) f.close()
    this.previewBuffer.clear()
    this.previewOrder = []
    this.pinnedPreviewTime = undefined
  }

  async start(deviceId?: string) {
    this.stop()
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('Open this page on localhost or HTTPS to use a camera.')
    if (typeof OffscreenCanvas === 'undefined' || typeof createImageBitmap === 'undefined') {
      throw new Error('Camera tracking requires a browser with OffscreenCanvas support. Try current Chrome or Edge.')
    }
    this.controller = new AbortController()
    const { signal } = this.controller
    const cancelled = new Promise<never>((_, reject) => {
      signal.addEventListener('abort', () => reject(signal.reason), { once: true })
    })
    try {
      const camera = navigator.mediaDevices.getUserMedia({
        audio: false, video: {
          ...(deviceId ? { deviceId: { exact: deviceId } } : { facingMode: 'user' }),
          width: { ideal: 640 }, height: { ideal: 360 }, frameRate: { ideal: 30, max: 60 },
        },
      }).then(stream => {
        if (signal.aborted) {
          stream.getTracks().forEach(track => track.stop())
          return
        }
        this.stream = stream
        stream.getVideoTracks()[0].addEventListener('ended', () => this.fail('Camera disconnected. Reconnect it and try again.'), { signal })
        this.video.srcObject = stream
        return this.video.play()
      })
      await Promise.race([camera, cancelled])
      signal.throwIfAborted()
      const channels: WorkerChannel[] = ['face', 'body', 'hands']
      await Promise.race([Promise.all(channels.map(channel => this.init(channel, signal))), cancelled])
      signal.throwIfAborted()
      this.running = true
      this.frames = 0
      this.fpsStart = performance.now()
      this.reportTelemetry()
      void this.readFrames(signal)
    } catch (error) {
      if (signal.aborted) throw signal.reason
      this.stop()
      throw new Error(cameraError(error))
    }
  }

  private reportTelemetry() {
    const face = this.workers.find(w => w.channel === 'face')
    const body = this.workers.find(w => w.channel === 'body')
    const hands = this.workers.find(w => w.channel === 'hands')
    const list = [face, body, hands].filter(Boolean) as ChannelWorker[]
    const gpuCount = list.filter(w => w.backend === 'GPU').length
    this.backend = gpuCount > 0 ? 'GPU' : 'CPU'
    if (gpuCount === list.length && list.length > 0) this.backendSummary = 'GPU'
    else if (gpuCount === 0) this.backendSummary = 'CPU'
    else this.backendSummary = `F:${face?.backend ?? 'CPU'} B:${body?.backend ?? 'CPU'} H:${hands?.backend ?? 'CPU'}`
    this.renderer = face?.renderer || body?.renderer || hands?.renderer || ''
    this.poseModel = body?.poseModel || this.poseModel
    this.onTelemetry?.({
      backend: this.backend,
      summary: this.backendSummary,
      renderer: this.renderer,
      faceLatencyMs: this.faceLatencyMs,
      poseModel: this.poseModel,
    })
  }

  private init(channel: WorkerChannel, signal: AbortSignal, retry = true, forceCpu = false, forceLite = false): Promise<void> {
    return new Promise<void>((resolve, reject) => {
      const worker = new Worker(new URL('./landmarks.worker.ts', import.meta.url), { type: 'module' })
      const entry: ChannelWorker = { channel, worker, ready: false, busy: false, sent: -Infinity, backend: forceCpu ? 'CPU' : 'GPU', renderer: '', inferMs: 0 }
      this.workers.push(entry)
      let ready = false
      let demoting = false
      const timeout = window.setTimeout(() => problem('Model initialization timed out'), 35000)
      signal.addEventListener('abort', () => clearTimeout(timeout), { once: true })
      const problem = (reason: string) => {
        if (signal.aborted || demoting) return
        console.error('Tracking worker', channel, reason)
        const message = ready
          ? 'The ' + channel + ' tracker stopped processing frames. Start the camera again.'
          : reason.includes('timed out')
            ? 'The ' + channel + ' tracker took too long to start. Try starting the camera again.'
            : 'Could not load the ' + channel + ' tracker. Reload the studio and start the camera again.'
        if (this.running) this.fail(message)
        else reject(new Error(message))
      }
      const respawn = (cpu: boolean, lite: boolean) => {
        if (signal.aborted || demoting) return
        demoting = true
        entry.ready = false
        clearTimeout(timeout)
        entry.latest?.source.close()
        worker.terminate()
        this.workers = this.workers.filter(w => w !== entry)
        if (channel === 'face') {
          this.lastLatencySamples = []
          this.faceLatencyMs = 0
        }
        const next = this.init(channel, signal, false, cpu, lite)
        if (!ready) resolve(next)
        else void next.then(() => this.reportTelemetry()).catch(err => this.fail(String(err)))
      }
      worker.onerror = event => {
        if (signal.aborted || demoting) return
        if (!ready && retry) {
          event.preventDefault()
          clearTimeout(timeout)
          worker.terminate()
          this.workers = this.workers.filter(w => w !== entry)
          resolve(this.init(channel, signal, false, forceCpu, forceLite))
          return
        }
        problem(event.message || 'Worker module failed to load')
      }
      worker.onmessage = ({ data }: MessageEvent<WorkerResponse>) => {
        if (signal.aborted || demoting) return
        if ('demote' in data) {
          respawn(data.demote === 'CPU' || forceCpu, data.demote === 'lite' || forceLite)
          return
        }
        if ('error' in data) return problem(data.error)
        if ('ready' in data) {
          ready = true
          entry.ready = true
          entry.backend = data.backend ?? 'CPU'
          entry.renderer = data.renderer ?? ''
          entry.poseModel = data.poseModel
          clearTimeout(timeout)
          resolve()
          return
        }
        entry.busy = false
        const now = performance.now()
        const sourceTime = ('frameTime' in data && typeof data.frameTime === 'number') ? data.frameTime : entry.sent
        if ('inferMs' in data && typeof data.inferMs === 'number') entry.inferMs = data.inferMs
        if ('poseModel' in data && data.poseModel) entry.poseModel = data.poseModel
        if ('backend' in data && data.backend && data.backend !== entry.backend) {
          entry.backend = data.backend
          this.reportTelemetry()
        }
        if (entry.latest && (entry.backend === 'GPU' || entry.channel === 'face')) {
          const { source, time } = entry.latest
          entry.latest = undefined
          // A queued face older than one camera interval is already obsolete
          // on a slow device. Wait for the next frame instead of adding a second lag.
          const maxAge = channel === 'face' ? 47 : Math.max(100, entry.inferMs * 1.35)
          if (now - time < maxAge && this.enabled(channel)) {
            if (this._previewEnabled) {
              try { this.snapshotPreviewFrame(time, source) } catch {}
            }
            entry.sent = time
            entry.busy = true
            void this.submit(entry, signal, source)
          }
          source.close()
        } else if (entry.backend === 'CPU') {
          // Check BOTH Body and Hands (not just entry.latest) so queued peer work is never stranded.
          this.dispatchPendingCpu(now, signal)
        }

        if ('results' in data) {
          const { body, hands, handsRan } = data.results
          this.tracker.arrived('body', now)
          if (this.enableBody) {
            this.onObservation?.('body', body, sourceTime)
            if (body) this.tracker.observe(body, now, sourceTime)
          } else {
            this.onObservation?.('body', null, sourceTime)
          }
          if (handsRan) {
            this.tracker.arrived('hands', now)
            if (this.enableBody && this.enableHands) {
              this.onObservation?.('hands', hands, sourceTime)
              if (hands) { this.handSeenUntil = now + 1500; this.tracker.observe(hands, now, sourceTime) }
            } else {
              this.onObservation?.('hands', null, sourceTime)
            }
          }
          return
        }

        const logical = channel as Channel
        this.tracker.arrived(logical, now)
        const active = this.enabled(channel)
        this.onObservation?.(logical, active ? data.result : null, sourceTime)
        if (data.result?.channel === 'face') this.facePoints = data.result.contour?.points ?? 0
        if (channel === 'body') {
          if (data.result?.channel === 'body') {
            const p = data.result.points
            const inFrame = (i: number) => {
              const q = p[i]
              return !!q && (q.visibility ?? 1) >= 0.25 && q.x >= -0.08 && q.x <= 1.08 && q.y >= -0.08 && q.y <= 1.08
            }
            this.lastWristsVisible = inFrame(15) || inFrame(16) || inFrame(13) || inFrame(14)
          } else {
            this.lastWristsVisible = false
          }
        }
        if (channel === 'hands' && data.result) {
          this.handSeenUntil = now + 1500
        }
        if (data.result && active) this.tracker.observe(data.result, now, sourceTime)
        if (channel === 'face') {
          const lat = Math.max(0, now - sourceTime)
          this.lastLatencySamples.push(lat)
          if (this.lastLatencySamples.length > 12) this.lastLatencySamples.shift()
          const sorted = [...this.lastLatencySamples].sort((a, b) => a - b)
          this.faceLatencyMs = Math.round(sorted[Math.floor(sorted.length / 2)])
          this.frames++
          if (now - this.fpsStart >= 650) {
            this.fps = Math.round(this.frames * 1000 / (now - this.fpsStart))
            this.frames = 0
            this.fpsStart = now
            this.reportTelemetry()
          }
        }
      }
      worker.postMessage({
        channel,
        base: new URL(import.meta.env.BASE_URL, document.baseURI).href,
        preferGpu: this.preferGpu && !forceCpu,
        forceLite,
      })
    })
  }

  private async readFrames(signal: AbortSignal) {
    const Processor = (window as Window & { MediaStreamTrackProcessor?: Processor }).MediaStreamTrackProcessor
    if (!Processor || typeof VideoFrame === 'undefined') return this.schedule()
    try {
      const track = this.stream!.getVideoTracks()[0]
      const reader = new Processor({ track, maxBufferSize: 1 }).readable.getReader()
      signal.addEventListener('abort', () => void reader.cancel().catch(() => {}), { once: true })
      while (!signal.aborted) {
        const { done, value } = await reader.read()
        if (done) break
        try {
          if (!signal.aborted) this.process(value)
        } finally {
          value.close()
        }
      }
    } catch {
      // Some browsers expose this API only to dedicated workers.
    }
    if (!signal.aborted) this.schedule()
  }

  private schedule() {
    if (typeof this.video.requestVideoFrameCallback === 'function') {
      this.frameCallback = this.video.requestVideoFrameCallback(this.tick)
    } else {
      this.fallback = requestAnimationFrame(this.tick)
    }
  }

  private tick = () => {
    if (!this.running) return
    this.schedule()
    const video = this.video
    if (video.readyState < 2 || video.currentTime === this.previousVideoTime) return
    this.previousVideoTime = video.currentTime
    this.process()
  }

  private pickNextCpuWorker(candidates: ChannelWorker[], time: number): ChannelWorker | undefined {
    if (!candidates.length) return undefined
    // Share one CPU lane between Body and Hands (~2:1 ratio favoring Body) while Face runs in its own lane.
    let best: ChannelWorker | undefined
    let bestRatio = -1
    for (const w of candidates) {
      const targetGap = w.channel === 'body' ? 160 : (this.lastWristsVisible ? 260 : 360)
      const ratio = (time - w.sent) / targetGap
      if (ratio > bestRatio) {
        bestRatio = ratio
        best = w
      }
    }
    return best
  }

  private dispatchPendingCpu(now: number, signal: AbortSignal) {
    if (this.workers.some(w => w.backend === 'CPU' && w.channel !== 'face' && w.busy)) return
    // On weak-iGPU CPU mode, probe absent wrists at 1 Hz (950 ms) to save 15W TDP headroom for Face & Three.js.
    const handAllowed = (w: ChannelWorker) =>
      w.channel !== 'hands' || now <= this.handSeenUntil || (this.body && this.lastWristsVisible) || now - this.lastHandProbe >= 950
    const pending = this.workers.filter(w =>
      w.backend === 'CPU' && w.channel !== 'face' && w.ready && !w.busy && w.latest && this.enabled(w.channel) && handAllowed(w))
    const picked = this.pickNextCpuWorker(pending, now)
    if (!picked?.latest) return
    const { source, time } = picked.latest
    picked.latest = undefined
    if (now - time < 120) {
      if (picked.channel === 'hands') this.lastHandProbe = now
      if (this._previewEnabled) {
        try { this.snapshotPreviewFrame(time, source) } catch {}
      }
      picked.sent = time
      picked.busy = true
      void this.submit(picked, signal, source)
    }
    source.close()
  }

  private process(source?: VideoFrame) {
    const vw = source ? source.displayWidth : this.video.videoWidth
    const vh = source ? source.displayHeight : this.video.videoHeight
    if (vw > 0 && vh > 0) this.tracker.aspect = vh / vw
    const time = performance.now()
    const freeWorkers: ChannelWorker[] = []
    const readyCpuHeavy: ChannelWorker[] = []
    const cpuHeavyBusy = this.workers.some(w => w.backend === 'CPU' && w.channel !== 'face' && w.busy)

    for (const entry of this.workers) {
      const isCpuHeavy = entry.backend === 'CPU' && entry.channel !== 'face'
      // Match 30 fps camera cadence and pace slow workers dynamically to avoid queue backlog.
      const minGap = entry.channel === 'face'
        ? 30
        : entry.channel === 'body'
          ? (entry.backend === 'CPU' ? 110 : Math.max(33, Math.min(120, Math.round(entry.inferMs * 1.2))))
          : (entry.backend === 'CPU' ? 140 : 40)
      if (!entry.ready || !this.enabled(entry.channel) || time - entry.sent < minGap) continue

      // Smart hand gating: 3 Hz probe on GPU, 1 Hz probe on CPU when wrists aren't in view (saves 15W TDP!).
      const probeGap = entry.backend === 'CPU' ? 950 : 333
      if (entry.channel === 'hands' && time > this.handSeenUntil && (!this.body || !this.lastWristsVisible)) {
        if (time - this.lastHandProbe < probeGap) continue
      } else if (entry.channel === 'hands' && entry.backend === 'GPU') {
        this.lastHandProbe = time
      }

      if (entry.busy || (isCpuHeavy && cpuHeavyBusy)) {
        if (source) {
          entry.latest?.source.close()
          entry.latest = { source: source.clone(), time }
        }
        continue
      }
      if (isCpuHeavy) readyCpuHeavy.push(entry)
      else freeWorkers.push(entry)
    }

    // GPU workers (RTX/Radeon/Apple/Arc/Iris Xe) + CPU Face run freely; CPU Body/Hands share 1 lane.
    const pickedCpu = this.pickNextCpuWorker(readyCpuHeavy, time)
    const readyWorkers = pickedCpu ? [...freeWorkers, pickedCpu] : freeWorkers
    if (!readyWorkers.length) return
    if (pickedCpu?.channel === 'hands') this.lastHandProbe = time

    if (source) {
      if (this._previewEnabled) {
        try { this.snapshotPreviewFrame(time, source) } catch {}
      }
      for (const entry of readyWorkers) {
        entry.sent = time
        entry.busy = true
        void this.submit(entry, this.controller!.signal, source)
      }
    } else {
      // Atomic single master bitmap capture for non-MSTP browsers (zero cross-worker skew!).
      void this.dispatchMasterBitmap(readyWorkers, time, this.controller!.signal)
    }
  }

  private async dispatchMasterBitmap(entries: ChannelWorker[], time: number, signal: AbortSignal) {
    // Mark workers busy BEFORE the first await so a concurrent tick never double-dispatches.
    for (const entry of entries) {
      entry.sent = time
      entry.busy = true
    }
    let master: ImageBitmap | undefined
    try {
      master = await createImageBitmap(this.video)
      if (signal.aborted) {
        for (const entry of entries) if (this.workers.includes(entry)) entry.busy = false
        return
      }
      if (this._previewEnabled) {
        const prev = await createImageBitmap(master)
        if (signal.aborted) {
          prev.close()
          for (const entry of entries) if (this.workers.includes(entry)) entry.busy = false
          return
        }
        this.bufferPreviewFrame(time, prev)
      }
      for (const entry of entries) {
        if (!this.workers.includes(entry) || !entry.ready) continue
        const clone = await createImageBitmap(master)
        if (signal.aborted || !this.workers.includes(entry) || !entry.ready) {
          clone.close()
          if (this.workers.includes(entry)) entry.busy = false
          continue
        }
        entry.worker.postMessage({
          frame: clone,
          time,
          enableBody: this.enableBody,
          enableHands: this.enableHands,
        }, [clone])
      }
    } catch {
      for (const entry of entries) if (this.workers.includes(entry)) entry.busy = false
      if (!signal.aborted) this.fail('The video feed stopped. Restart the camera to reconnect.')
    } finally {
      master?.close()
    }
  }

  private enabled(channel: WorkerChannel) {
    if (channel === 'face') return true
    if (channel === 'hands') return this.enableBody && this.enableHands
    return this.enableBody
  }

  private async submit(entry: ChannelWorker, signal: AbortSignal, source?: VideoFrame) {
    let frame: ImageBitmap | VideoFrame | undefined
    try {
      frame = source ? source.clone() : await createImageBitmap(this.video)
      if (signal.aborted) return
      entry.worker.postMessage({
        frame,
        time: entry.sent,
        enableBody: this.enableBody,
        enableHands: this.enableHands,
      }, [frame])
    } catch {
      if (!this.workers.includes(entry)) return
      entry.busy = false
      if (!signal.aborted) this.fail('The video feed stopped. Restart the camera to reconnect.')
    } finally {
      frame?.close()
    }
  }

  private fail(message: string) {
    this.stop(new Error(message))
    this.onError(message)
  }

  stop(reason?: Error) {
    this.facePoints = 0
    this.faceLatencyMs = 0
    this.lastLatencySamples = []
    this.lastWristsVisible = false
    this.handSeenUntil = -Infinity
    this.lastHandProbe = -Infinity
    this.running = false
    this.controller?.abort(reason)
    this.controller = undefined
    if (this.frameCallback !== undefined) this.video.cancelVideoFrameCallback(this.frameCallback)
    if (this.fallback !== undefined) cancelAnimationFrame(this.fallback)
    this.frameCallback = this.fallback = undefined
    this.previousVideoTime = -1
    this.workers.forEach(entry => {
      entry.latest?.source.close()
      entry.worker.terminate()
    })
    this.workers = []
    this.clearPreviewBuffer()
    this.stream?.getTracks().forEach(track => track.stop())
    this.stream = undefined
    this.video.srcObject = null
    this.tracker = new Retarget()
    this.fps = 0
  }
}
