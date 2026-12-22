import { smoothstep, unit } from './filters'
import type { LipObservation } from './rig'

type Face = Record<string, number>
const sides = ['Left','Right'] as const
const mix = (a:number,b:number,w:number) => a+(b-a)*w

/** Audio supplies the vowel, tongue and teeth. The visible inner lip arcs
 * determine when the lips meet, independent of the language of the speaker. */
export class Articulation {
  private previous: Face = {}
  reset() { this.previous = {} }

  apply(f:Face, lips:LipObservation|undefined, dt:number, range:number,
        pucker:number, funnel:number, smileLeft:number, smileRight:number) {
    const weight = lips?.confidence ?? 0
    const gap = lips?.gap ?? 0
    const released = smoothstep(.012,.048,gap)
    const contact = 1-released
    const follow = (key:string,target:number,tau:number) => {
      const before = this.previous[key] ?? target
      const value = mix(before, target, 1-Math.exp(-dt/tau))
      this.previous[key] = value
      return value
    }

    // Feather the timbre-related motion across sounds. A late rounded
    // vowel should not pull a visible smile into a sudden pucker.
    f.mouthPucker = follow('purse',mix(f.mouthPucker,pucker,.53*weight),.038)
    const tube = follow('tube',mix(f.mouthFunnel,funnel,.48*weight),.032)
    f.teethContact = follow('teeth',f.teethContact,.024)
    f.tongueContact = follow('tongue',f.tongueContact,.020)
    for (const side of sides) {
      const smile = side==='Left'?smileLeft:smileRight
      const sk = 'mouthSmile'+side
      f[sk] = follow(sk,mix(f[sk],smile,.66*weight),.031)
      for (const stem of ['mouthStretch','mouthPress','mouthFrown']) {
        const k=stem+side
        f[k]=follow(k,f[k],.034)
      }
    }
    for (const k of ['mouthRollLower','mouthRollUpper']) f[k]=follow(k,f[k],.028)

    // Give the aperture one driver. Budget part of its height for lip motion
    // so that raising the upper lip or funnelling cannot reopen a sealed mouth.
    const audioClose = f.mouthClose
    const visible = .76*Math.tanh(4.98*range*Math.max(0,gap-.012))
    const drive = mix(f.jawOpen,visible,weight)
    const jaw = follow('jaw',drive,drive < (this.previous.jaw ?? 0) ? .014 : .023)
    const audioSeal = follow('seal',audioClose,audioClose > .65 ? .009 : .022)
    const close = mix(audioSeal,contact,weight)
    const open = mix(1-smoothstep(.58,.96,audioSeal),released,weight)
    f.mouthClose = close
    f.mouthFunnel = tube*open
    let height = .406*f.mouthFunnel
    for (const side of sides) {
      for (const stem of ['mouthUpperUp','mouthLowerDown']) {
        const k=stem+side
        f[k] = follow(k,f[k],.024)*open
        height += f[k]*(stem === 'mouthUpperUp' ? .301 : .2575)
      }
    }
    // Keep the vowel's character without a second additive jaw impulse.
    const correction = Math.min(height/1.9,.60*jaw)
    f.jawOpen = unit(jaw-weight*correction)
    if (close>.999) {
      this.previous.jaw = f.jawOpen = 0
      f.mouthClose = 1
    }
  }
}
