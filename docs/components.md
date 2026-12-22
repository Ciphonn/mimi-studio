# Components and asset boundaries

The public repository contains Mimi’s project files and the runtime data used by Studio. It does not grant a general license to redistribute character art, talent material or third-party components. Keep the original notices with each dependency and confirm permissions before external distribution.

| Component | Location and origin |
|---|---|
| MediaPipe Tasks Vision | Version in package-lock.json. The paired browser module and WASM are in public/wasm with [LICENSE](../public/wasm/LICENSE) and [NOTICE](../public/wasm/NOTICE). |
| Google task models | public/models contains [Face](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task), [Hand](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task), [Pose Lite](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task) and [Pose Full](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task). Verify local hashes in tests/tracking.sha256. |
| Microphone processing | [HeadAudio](https://github.com/met4citizen/HeadAudio/tree/9f7654914559cf3beaf731117d2efa91958ef640), mixed English model, worklet and processor. See the [MIT license](../public/voice/LICENSE). |
| Rendering and UI | Three.js, meshoptimizer, Lucide and Fontsource variable Nunito Sans and Quicksand. Use npm ci and retain the notices supplied with those packages. |
| Build and verification | Vite, TypeScript, Playwright and pngjs are locked by npm. Blender, Python, NumPy, SciPy and FFmpeg are separate tools. |
| Test media | [fixtures.mjs](../tests/fixtures.mjs) fetches two checksum-pinned Google samples for testing. Synthetic speech is generated locally. No talent recordings are required. |
| PDF text | The Japanese guide embeds a subset of the IPA proportional Gothic font. |

To update vision dependencies, copy the matching vision_wasm_module_internal.js and .wasm together from the installed SDK. Review any changed runtime, notice or model before updating checksums. Rerun both CPU fallback and supported GPU paths. Test a cold load and a failed worker startup. Never suppress failures by accepting a new digest without verifying its source.

Keep generated projects, user concepts, recordings, local logs and generated reviews outside commits. Check the staged list and inspect embedded data in Blender, GLB and images before sharing. A file inside public will ship in the website build.
