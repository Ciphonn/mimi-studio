export type GpuProfile = { gpu: boolean; weakIgpu: boolean; renderer: string }

const SOFTWARE_RE = /swiftshader|llvmpipe|software|lavapipe|basic render/i
const WEAK_IGPU_RE = /intel.*(uhd|hd graphics|\bgt1\b)|mali-|adreno 5/i

let cached: GpuProfile | undefined

export function isWeakIgpu(renderer: string) {
  return WEAK_IGPU_RE.test(renderer)
}

export function isSoftwareRenderer(renderer: string) {
  return SOFTWARE_RE.test(renderer)
}

/** Probe WebGL2 renderer class once per realm (window or worker). */
export function probeGpuProfile(): GpuProfile {
  if (cached) return cached
  if (typeof OffscreenCanvas === 'undefined') {
    cached = { gpu: false, weakIgpu: false, renderer: 'CPU (no OffscreenCanvas)' }
    return cached
  }
  try {
    const probe = new OffscreenCanvas(1, 1)
    const gl = probe.getContext('webgl2', { powerPreference: 'high-performance' })
    if (!gl) {
      cached = { gpu: false, weakIgpu: false, renderer: 'CPU (no WebGL2)' }
      return cached
    }
    const ext = gl.getExtension('WEBGL_debug_renderer_info')
    const renderer = String(ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER))
    const profile = {
      gpu: !isSoftwareRenderer(renderer),
      weakIgpu: isWeakIgpu(renderer),
      renderer,
    }
    gl.getExtension('WEBGL_lose_context')?.loseContext()
    cached = profile
    return profile
  } catch {
    cached = { gpu: false, weakIgpu: false, renderer: 'CPU (probe failed)' }
    return cached
  }
}
