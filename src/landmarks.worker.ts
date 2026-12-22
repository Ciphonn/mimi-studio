import { contours } from './face-fit'
import { probeGpuProfile } from './gpu'
import {
  FaceLandmarker, FilesetResolver, HandLandmarker, PoseLandmarker,
  type NormalizedLandmark as Landmark,
} from '@mediapipe/tasks-vision'

// MediaPipe 1.5 includes a periodic SDK metrics uploader. Scope this fetch
// policy to the dedicated worker so only our own origin serves requests.
const fetchAsset = self.fetch.bind(self)
self.fetch = async (input, init) => {
  const url = new URL(input instanceof Request ? input.url : input, self.location.href)
  if (url.origin !== self.location.origin) throw new TypeError('Only local tracking assets are allowed')
  return fetchAsset(input, { ...init, mode: 'same-origin', redirect: 'error' })
}

export type WorkerChannel = 'face' | 'body' | 'hands' | 'bodyHands'
export type Channel = 'face' | 'body' | 'hands'
export type Backend = 'GPU' | 'CPU'

export type Observation =
  | { channel: 'face'; xy?: Float32Array; contour?: Record<string, number>; matrix: number[]; scores: Record<string, number>; center: Landmark; span: number }
  | { channel: 'body'; points: Landmark[]; world: Landmark[] }
  | { channel: 'hands'; hands: Landmark[][]; world: Landmark[][]; labels: string[] }

export type WorkerResponse =
  | { ready: true; backend: Backend; renderer: string; poseModel?: string }
  | { error: string }
  | { demote: 'CPU' | 'lite'; reason: string }
  | { result: Observation | null; frameTime: number; backend: Backend; inferMs?: number; poseModel?: string }
  | { results: { body: Observation | null; hands: Observation | null; handsRan: boolean }; frameTime: number; backend: Backend; inferMs?: number; poseModel?: string }

type Frame = ImageBitmap | VideoFrame
type Packet =
  | { channel: WorkerChannel; base: string; preferGpu?: boolean; forceLite?: boolean }
  | { frame: Frame; time: number; enableBody?: boolean; enableHands?: boolean }

let workerChannel: WorkerChannel = 'face'
let activeBackend: Backend = 'CPU'
let activeRenderer = 'CPU'
let activePoseModel = ''
let assetBase = ''
let preferGpu = true
let isWeakIgpu = false

let faceDetector: FaceLandmarker | undefined
let poseDetector: PoseLandmarker | undefined
let handDetector: HandLandmarker | undefined
let scaleCanvas: OffscreenCanvas | undefined
let scaleCtx: OffscreenCanvasRenderingContext2D | null = null
let lastHandProbe = -Infinity
let lastBodyActive = false
let gpuLost = false
let frameCount = 0
let inferWindow: number[] = []
let downgradedToLite = false
let initReady = false

function probeGpu(): { gpu: boolean; weakIgpu: boolean; renderer: string } {
  if (!preferGpu || gpuLost || typeof OffscreenCanvas === 'undefined') {
    return { gpu: false, weakIgpu: false, renderer: 'CPU (disabled)' }
  }
  return probeGpuProfile()
}

function makeTaskCanvas() {
  const c = new OffscreenCanvas(1, 1)
  // The first context request sets the preference for this canvas. MediaPipe
  // reuses it for inference. The earlier hardware probe owns a separate canvas.
  if (!c.getContext('webgl2', { powerPreference: 'high-performance', antialias: false })) {
    throw new Error('GPU_INIT_FAILED:WebGL2 unavailable')
  }
  c.addEventListener?.('webglcontextlost', () => {
    gpuLost = true
  })
  return c
}

function frameSize(frame: Frame) {
  if ('displayWidth' in frame) {
    return { width: frame.displayWidth || frame.codedWidth, height: frame.displayHeight || frame.codedHeight }
  }
  return { width: frame.width, height: frame.height }
}

/** Downscale input onto a cached OffscreenCanvas so upload/readback stays fast. */
function downscale(frame: Frame, maxW: number, maxH: number): Frame | OffscreenCanvas {
  const { width, height } = frameSize(frame)
  if (!width || !height || (width <= maxW && height <= maxH)) return frame
  const s = Math.min(maxW / width, maxH / height)
  const tw = Math.max(16, Math.round(width * s / 2) * 2)
  const th = Math.max(16, Math.round(height * s / 2) * 2)
  if (!scaleCanvas) {
    scaleCanvas = new OffscreenCanvas(tw, th)
    scaleCtx = scaleCanvas.getContext('2d', { alpha: false, desynchronized: true })
  } else if (scaleCanvas.width !== tw || scaleCanvas.height !== th) {
    scaleCanvas.width = tw
    scaleCanvas.height = th
  }
  if (!scaleCtx) return frame
  scaleCtx.drawImage(frame, 0, 0, tw, th)
  return scaleCanvas
}

async function createFace(files: Awaited<ReturnType<typeof FilesetResolver.forVisionTasks>>, delegate: Backend) {
  return FaceLandmarker.createFromOptions(files, {
    baseOptions: { modelAssetPath: assetBase + 'models/face_landmarker.task', delegate },
    runningMode: 'VIDEO',
    canvas: delegate === 'GPU' ? makeTaskCanvas() : undefined,
    numFaces: 1,
    outputFaceBlendshapes: true,
    outputFacialTransformationMatrixes: true,
    minFaceDetectionConfidence: 0.45,
    minFacePresenceConfidence: 0.45,
    minTrackingConfidence: 0.45,
  })
}

async function createPose(files: Awaited<ReturnType<typeof FilesetResolver.forVisionTasks>>, delegate: Backend, preferLite = false) {
  const order = preferLite ? ['pose_landmarker_lite'] : ['pose_landmarker_full', 'pose_landmarker_lite']
  for (const name of order) {
    try {
      const model = await PoseLandmarker.createFromOptions(files, {
        baseOptions: { modelAssetPath: assetBase + 'models/' + name + '.task', delegate },
        runningMode: 'VIDEO',
        canvas: delegate === 'GPU' ? makeTaskCanvas() : undefined,
        numPoses: 1,
        outputSegmentationMasks: false,
        minPoseDetectionConfidence: 0.4,
        minPosePresenceConfidence: 0.4,
        minTrackingConfidence: 0.45,
      })
      activePoseModel = name
      return model
    } catch (e) {
      if (name === 'pose_landmarker_lite') throw e
    }
  }
  throw new Error('No pose model available')
}

async function createHands(files: Awaited<ReturnType<typeof FilesetResolver.forVisionTasks>>, delegate: Backend) {
  return HandLandmarker.createFromOptions(files, {
    baseOptions: { modelAssetPath: assetBase + 'models/hand_landmarker.task', delegate },
    runningMode: 'VIDEO',
    canvas: delegate === 'GPU' ? makeTaskCanvas() : undefined,
    numHands: 2,
    minHandDetectionConfidence: 0.42,
    minHandPresenceConfidence: 0.38,
    minTrackingConfidence: 0.40,
  })
}

function closeAll() {
  try { faceDetector?.close() } catch {}
  try { poseDetector?.close() } catch {}
  try { handDetector?.close() } catch {}
  faceDetector = poseDetector = handDetector = undefined
}

async function buildDetectors(channel: WorkerChannel, delegate: Backend, preferLite = false) {
  closeAll()
  const freshFiles = () => FilesetResolver.forVisionTasks(assetBase + 'wasm', true)
  if (channel === 'face') {
    faceDetector = await createFace(await freshFiles(), delegate)
  } else if (channel === 'body') {
    poseDetector = await createPose(await freshFiles(), delegate, preferLite)
  } else if (channel === 'hands') {
    handDetector = await createHands(await freshFiles(), delegate)
  } else {
    poseDetector = await createPose(await freshFiles(), delegate, preferLite)
    handDetector = await createHands(await freshFiles(), delegate)
  }
  activeBackend = delegate
  frameCount = 0
  inferWindow = []
}

async function initialize(channel: WorkerChannel, base: string, wantGpu = true, forceLite = false) {
  workerChannel = channel
  assetBase = base
  preferGpu = wantGpu
  downgradedToLite = forceLite
  const probe = probeGpu()
  isWeakIgpu = probe.weakIgpu
  activeRenderer = probe.renderer
  // Weak iGPUs (e.g. Intel UHD TGL GT1) stall up to 5.5s on MediaPipe WebGL2 alongside Three.js;
  // starting all 3 workers directly on CPU (pose_lite) gives Three.js 100% of the iGPU (~23+ fps)
  // and keeps Face steady at ~30 ms with zero demotion blackout.
  // Discrete/strong GPUs (RTX/Radeon/Apple/Arc/Iris Xe) stay 100% GPU + pose_full!
  const useGpu = probe.gpu && !probe.weakIgpu
  if (useGpu) {
    try {
      await buildDetectors(channel, 'GPU', forceLite)
      return
    } catch {
      // ModuleFactory is single-use per worker realm — ask Capture to respawn a clean CPU worker.
      throw new Error('GPU_INIT_FAILED:' + probe.renderer)
    }
  }
  await buildDetectors(channel, 'CPU', forceLite || (isWeakIgpu && channel === 'body'))
  if (isWeakIgpu && channel === 'body') downgradedToLite = true
}

function runFace(frame: Frame, time: number): Observation | null {
  if (!faceDetector) return null
  const { width, height } = frameSize(frame)
  const aspect = height / Math.max(1, width)
  const input = downscale(frame, activeBackend === 'CPU' ? 480 : 640, activeBackend === 'CPU' ? 270 : 360)
  const res = faceDetector.detectForVideo(input as TexImageSource, time)
  const matrix = res.facialTransformationMatrixes[0]?.data
  const shapes = res.faceBlendshapes[0]?.categories
  const landmarks = res.faceLandmarks[0]
  if (!matrix || !shapes || !landmarks) return null
  const scores: Record<string, number> = {}
  for (const { categoryName, score } of shapes) scores[categoryName] = score
  const contour = contours(landmarks, aspect)
  const xy = new Float32Array(landmarks.length * 2)
  for (let i = 0; i < landmarks.length; i++) {
    xy[2 * i] = landmarks[i].x
    xy[2 * i + 1] = landmarks[i].y
  }
  return {
    channel: 'face',
    xy,
    matrix,
    scores,
    contour,
    center: landmarks[168],
    span: Math.abs(landmarks[454].x - landmarks[234].x),
  }
}

function runPose(frame: Frame, time: number): { obs: Observation | null; wristsVisible: boolean } {
  if (!poseDetector) return { obs: null, wristsVisible: true }
  const input = downscale(frame, activeBackend === 'CPU' ? 384 : 512, activeBackend === 'CPU' ? 216 : 288)
  const res = poseDetector.detectForVideo(input as TexImageSource, time)
  const points = res.landmarks[0]
  const world = res.worldLandmarks[0]
  if (!points || !world) return { obs: null, wristsVisible: false }
  const maxVis = Math.max(points[11]?.visibility ?? 0, points[12]?.visibility ?? 0)
  const minPres = Math.min(points[11]?.presence ?? 1, points[12]?.presence ?? 1)
  if (maxVis < 0.30 || minPres < 0.25) return { obs: null, wristsVisible: false }
  const inFrame = (i: number) => {
    const p = points[i]
    if (!p) return false
    return (p.visibility ?? 1) >= 0.28 && p.x >= -0.08 && p.x <= 1.08 && p.y >= -0.08 && p.y <= 1.08
  }
  const wristsVisible = inFrame(15) || inFrame(16) || inFrame(13) || inFrame(14)
  return { obs: { channel: 'body', points, world }, wristsVisible }
}

function runHands(frame: Frame, time: number): Observation | null {
  if (!handDetector) return null
  const input = downscale(frame, activeBackend === 'CPU' ? 384 : 512, activeBackend === 'CPU' ? 216 : 288)
  const res = handDetector.detectForVideo(input as TexImageSource, time)
  if (!res.landmarks.length) return null
  return {
    channel: 'hands',
    labels: res.handedness.map(list => list[0]?.categoryName ?? 'Right'),
    hands: res.landmarks,
    world: res.worldLandmarks,
  }
}

let demoteSent = false
/** Runtime latency watchdog: request a fresh CPU (or pose_lite) worker realm — never rebuild in-place! */
function checkWatchdog(inferMs: number) {
  if (demoteSent) return
  frameCount++
  // Skip first 2 frames so cold-start shader compilation never triggers false demotion.
  if (frameCount <= 2) return
  inferWindow.push(inferMs)
  if (inferWindow.length > 5) inferWindow.shift()
  const sorted = [...inferWindow].sort((a, b) => a - b)
  const med = sorted[Math.floor(sorted.length / 2)]

  if (activeBackend === 'GPU') {
    const stallThreshold = workerChannel === 'face' ? 180 : 120
    const singleSpike = workerChannel === 'face' ? 950 : 750
    if ((inferWindow.length >= 3 && med > stallThreshold) || inferMs > singleSpike) {
      demoteSent = true
      send({ demote: 'CPU', reason: `${activeRenderer} ${med}ms` })
    }
  } else if (workerChannel === 'body' && !downgradedToLite && inferWindow.length >= 4 && med > 110) {
    demoteSent = true
    send({ demote: 'lite', reason: `CPU pose_full ${med}ms` })
  }
}

const send = (message: WorkerResponse) => self.postMessage(message)

self.onmessage = async ({ data }: MessageEvent<Packet>) => {
  try {
    if ('base' in data) {
      initReady = false
      await initialize(data.channel, data.base, data.preferGpu ?? true, data.forceLite ?? false)
      initReady = true
      send({ ready: true, backend: activeBackend, renderer: activeRenderer, poseModel: activePoseModel || undefined })
      return
    }
    if (!initReady) return
    if (gpuLost && activeBackend === 'GPU' && !demoteSent) {
      demoteSent = true
      send({ demote: 'CPU', reason: 'webglcontextlost' })
      return
    }
    const { frame, time } = data
    const t0 = performance.now()
    if (workerChannel === 'face') {
      const result = runFace(frame, time)
      const inferMs = Math.round(performance.now() - t0)
      send({ result, frameTime: time, backend: activeBackend, inferMs })
      checkWatchdog(inferMs)
    } else if (workerChannel === 'body') {
      const result = runPose(frame, time).obs
      const inferMs = Math.round(performance.now() - t0)
      send({ result, frameTime: time, backend: activeBackend, inferMs, poseModel: activePoseModel })
      checkWatchdog(inferMs)
    } else if (workerChannel === 'hands') {
      const result = runHands(frame, time)
      const inferMs = Math.round(performance.now() - t0)
      send({ result, frameTime: time, backend: activeBackend, inferMs })
      checkWatchdog(inferMs)
    } else {
      const wantBody = data.enableBody !== false
      const wantHands = wantBody && data.enableHands !== false
      let body: Observation | null = null
      let hands: Observation | null = null
      let handsRan = false
      let wristsVisible = false
      if (wantBody) {
        const pose = runPose(frame, time)
        body = pose.obs
        wristsVisible = pose.wristsVisible
        lastBodyActive = !!body
      }
      if (wantHands) {
        const needProbe = time - lastHandProbe >= 333
        if ((lastBodyActive && wristsVisible) || needProbe) {
          handsRan = true
          lastHandProbe = time
          hands = runHands(frame, time)
        }
      }
      const inferMs = Math.round(performance.now() - t0)
      send({ results: { body, hands, handsRan }, frameTime: time, backend: activeBackend, inferMs, poseModel: activePoseModel })
      checkWatchdog(inferMs)
    }
  } catch (error) {
    const msg = String(error)
    if (!demoteSent && (msg.includes('GPU_INIT_FAILED') || (activeBackend === 'GPU' && !('base' in data)))) {
      demoteSent = true
      send({ demote: 'CPU', reason: msg })
      return
    }
    send({ error: msg })
  } finally {
    if ('frame' in data) data.frame.close()
  }
}
