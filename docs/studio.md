# Rehearse in Studio

Open [Studio](https://mimi-studio-celeste-7n3k.ciphonn.chatgpt.site) or run `npm run dev` and use the printed localhost URL. Choose **English** or **日本語** at the upper left. The initial choice follows the browser language. An explicit choice is remembered on that origin when local storage is available. Keep machine keys independent of translations.

## Quick rehearsal

1. With the camera off, use Full model and Orbit camera. Inspect the A-pose and the wave. Sweep through the profiles. Choose Portrait and try the expressions at half strength, then at full strength.
2. Choose Natural. Start camera in even light. Keep your head, shoulders and hands in frame. In Tracking, calibrate facing straight ahead, eyes open, shoulders relaxed and lips gently closed. Recalibrate after changing device or restarting.
3. Wink each eye, raise one brow, look sideways, smile, purse and open. Lean and shrug. Wave each hand, close it, then extend one finger at a time. Repeat with the opposite hand. Check left and right after changing Mirror input.
4. Under Tracking, hold a speech shape by selecting it. Select it again to release. Enable Phoneme mic lip sync and allow audio. Calibrate room noise during silence. Try “Mimi, meet me by the blue moon” and “あ、い、う、え、お。みみ、もう一度。” Look for a full M seal, a wide I and rounded U. Test a smile during speech. Compare with mic off. The audio model was trained for English. Ask Japanese speakers to judge timing and vowels.
5. Try a custom background, then Transparent and Snapshot. Check the saved PNG edges. If tracking fails or looks off, please send us a short screen recording.

## Troubleshooting

| Symptom | Isolate it |
|---|---|
| Blank stage | Check WebGL 2, hardware acceleration, HTTP errors and asset paths. Check all four parts for the hosted version. |
| Permission denied | Use HTTPS or localhost. Check browser and OS permissions, camera selection and whether another app holds the device. |
| Tracker fails while the avatar is visible | Check worker and task requests separately from WebGL. Reload a stale tab. A worker request can fail even after the stage loads. |
| Slowness | Record the browser, processor, GPU, face fps and latency. Compare face only, then add body, hands and mic one at a time. More smoothing trades response time for stability. |
| Mouth held open | Release a selected speech shape, check mic state and recalibrate. Test height and width separately before changing expression sensitivity. |
| Arm jumps | Keep elbows visible and avoid crossing wrists for the baseline. Repeat the failure in profile and front. Check detector loss before altering joint limits. |

The camera and microphone are requested separately. Frames and audio are processed locally. The app uses same-origin model resources and a short in-memory tracking history. A screen recording is a separate user action. Keep performer files out of Git.

## Adapting a different character

Use `npm run avatar -- view NAME` for normal inspection. For a tracking candidate first export, run `npm run build`, then `npm run avatar -- studio NAME`. This overrides /Mimi.glb in memory for that session. Restart after exporting again. It is still the Mimi interface.

[The compatibility check](../tools/studio.mjs) strips periods from node names. It requires Head, Torso, PoseRig, LegRig, Chest, Pelvis and Dress. Both L and R need UpperArm, Forearm, Hand, Clavicle, Shin, Thigh and Boot, plus Thumb, Index, Middle, Ring and Pinky segments 1–3. Minimum morph names are jawOpen, mouthClose, eyeBlinkLeft and eyeBlinkRight.

Names alone do not establish compatibility. Compare both hierarchies, local axes, rest transforms, scale, origins, deformation weights, mouth contours, individual targets, attachment parents and material names against Mimi. Inspect src/avatar.ts for the shader and scene assumptions, src/arms.ts and src/legs.ts for joint assumptions and src/dynamics.ts for attachment selection. Adapt those mappings for a new rig. Adding dummy objects to bypass validation leaves the rig broken.

## Runtime map

| Question | Start with |
|---|---|
| How are frames scheduled and processed? | src/capture.ts, gpu.ts, landmarks.worker.ts, monitor.ts |
| Where are normalized controls and mirroring defined? | src/rig.ts, retarget.ts, filters.ts |
| Where do face, emotion and speech meet? | src/face-fit.ts, performance.ts, articulation.ts, voice.ts |
| How are joints and attachments positioned? | src/avatar.ts, arms.ts, neck.ts, legs.ts, dynamics.ts |
| What changes during capture? | src/live-detail.ts, stage.ts, main.ts |
| Where should a new UI label go? | index.html or its generating function, src/i18n.ts and tests/language.mjs |
