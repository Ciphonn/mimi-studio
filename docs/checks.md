# Verification and remaining failures

Use Node 24.13.0, Python 3.12, Blender 5.1.2, Chrome or Playwright Chromium, and FFmpeg with the flite filter. Run the following from the repository root in a POSIX shell. Windows users can activate the virtual environment using its Scripts directory and make python3, blender and ffmpeg available on PATH. The tested environment was Linux.

```sh
npm ci
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
blender --version
ffmpeg -filters 2>&1 | grep flite
# Only if Chrome is absent
npx playwright install chromium
npm run verify
npm run mimi:rebuild
```

The first browser run uses [two fixtures](../tests/fixtures.mjs) downloaded from Google and checked by SHA-256. For an offline run set CAPTURE_FIXTURES to a directory containing the exact portrait.jpg and woman_hands.jpg. The normal cache is vtuber-tracking-fixtures under the OS temporary directory. The speech test generates audio locally. Use a supported GPU where possible. Software rendering may be slow. Vite may warn that the SDK source map is missing. A missing runtime JS, WASM or task file is a different failure and must be fixed.

## Read the result by layer

| Command | Evidence |
|---|---|
| npm test | TypeScript, production build, pinned files, approval and stale reference rejection, arm and finger poses, target loss, settling, timing, face and speech controls |
| npm run test:blender | Packed guides, rig objects, 25 expressions and speech controls, 129 driven keys on the checked-in scene |
| npm run test:mouth | Mouth geometry across 2,728 samples, band order, folds, seam and closed-lip constraints |
| npm run test:workflow | Both empty and rig-based starters, saved-scene export, model integrity and approval changes using temporary projects |
| npm run test:browser | Orbit, zoom, guides, language, worker retry, short expressions, synthetic camera, production controls, PNG and synthetic speech. Build first. |
| npm run verify | All five steps above, stopping on the first failure |
| npm run mimi:rebuild | Compare the final mesh passes byte for byte with the browser model |
| npm run diagnose:costume | Four additional strict diagnostics. Runs all four and returns nonzero if any fail. |

These tests exercise Mimi and the project infrastructure. They cannot certify a new character. Look at the actual candidate. The workflow tests use fixtures to exercise the approval mechanism. A real character requires a real approval and authored geometry.

## Open costume issues on the distributed Mimi

Run `npm run diagnose:costume` separately. Keep each log in review. These diagnostics currently **fail**. Preserve the tolerances. The measurements flag risks, and rendered inspection is still necessary.

| Log | Reproduction | Inspect next |
|---|---|---|
| rates.log | 24 Hz against 240 Hz. Overall RMS 0.075° exceeds 0.025°. Skirt1 peaks at 0.365° against 0.1°. | Compare identical timestamps, attachment pivots and time integration before adjusting damping. |
| links.log | GemFrontInnerR maximum sampled gap 0.722 cm against a 0.44 cm limit. | Inspect both ends of the chain at maximum separation. Check parent motion and local anchors together. |
| jewelry.log | BackTieR at frame 126 is about 0.80 cm inside the skirt proxy. | Inspect the back and profile at 125–127. Also check HipFrontR 74, HipBackR 22, HipBackL 188 and GemBackInnerL 12. |
| ribbons.log | CuffInnerR wave 60.83° and reach 91.28° exceed 48° and 65°. | Compare gravity direction and elbow clearance through the same wave, reach and recovery. |

## Visual acceptance for each new character

- **Identity** — Compare the original illustration at its perspective and the four approved guides at matching scale. Save full frames, overlays, 2× crops and the camera transforms. Record guide conflicts and hidden details.
- **Volume** — Inspect neutral front, rear, both profiles and obliques with the same lights. Use a plain blue body view with occluders hidden in Blender. Check soles, knees, hips, torso, neck, both shoulders, elbows, wrists, hands and head. Check skin color with normal materials separately.
- **Deformation** — Check the same cameras through head turn, tilt, shrug, reach, elbow flexion, wave, individual digits and fists. Look for hollows, collapsing volume, slipping attachments, gaps, stretching and penetration.
- **Expression** — Check neutral, asymmetric blinks, gaze, smile, tears, held vowels, rapid M closures and mic transitions. Inspect profile and frontal lip contact and the return to rest.
- **Motion** — Separate detection from retargeting. Compare visible timing, direction, overshoot and settling under loss and recovery. Test on the intended laptop with consent. A synthetic source only tests the runtime path.
- **Delivery** — Reopen the saved blend, check for missing dependencies, re-export, launch the loopback viewer and rotate the exported model. Verify the active review link and label anything still untested.
