# Maintainer handoff

**Current baseline.** The browser uses public/Mimi.glb. The complete editable companion is blender/Mimi.blend. The site keeps the prior model bytes and adds English and Japanese text. The upper-left switch changes language without a page reload and remembers the selection. A Japanese browser starts in Japanese unless a preference has been saved.

**Recovery.** Read [source](source.md) before rebuilding. The shipped asset can be reproduced from the pinned bind mesh. The older workshop builder is useful for studying construction. Start a new character with [AGENTS.md](../AGENTS.md) and keep its approval, goal, scripts, results and revisions in its project. A clone alone cannot generate artwork or launch Blender without a capable agent.

## Last verified on Linux

- The isolated GitHub checkout completed npm ci, the byte-identical model rebuild and the full npm run verify sequence. The bilingual run took 143.5 seconds. Earlier cached dependency installation took about 2.1 seconds and the mesh rebuild took about 1.7 seconds. These are tool timings only. No comparable end-to-end avatar build was timed.
- The editable model passed 129 driver checks. Geometry checks covered 2,728 mouth samples. Both project starters exported and the local viewer passed four views, drag, guides, blue clay, zoom and reset.
- The browser tests used synthetic sources, including a language change during capture. At 1280 × 720, one production run reported 12.7 draws/s, face 12.7 Hz, body 7 Hz and hands 1 Hz. This machine used CPU inference. These numbers vary with load and do not qualify a talent’s laptop.
- The packaged website passed the bilingual interface test. The normal build uses a direct GLB and the hosted build reassembles the same bytes. Check both routes when modifying the loader.

## Outstanding work

1. [Four strict costume tests fail](checks.md). Keep the sampled skirt drift, chain gap, skirt overlap and cuff swing cases in the next review. Start from the listed frames and recheck neighboring views.
2. Validate real-device latency, rapid finger movement, hand crossing, side-on thumbs, subtle blinks and Japanese lip closure. Keep the setup and repeatable inputs separate from subjective visual approval.
3. Before an SDK change, run the worker retry and camera-release tests. A stale Vite dependency once caused a worker request to fail while the stage remained visible. Keep startup failure messages distinct from renderer errors.
4. The browser model, tracking and workflow are prototypes. There is no production sign-off. Keep local character projects and performer data out of both the public repository and the static site.

## Handoff for each new revision

Record these in the project's HANDOFF.md before leaving the workspace.

| Item | What the next agent needs |
|---|---|
| Brief | Actual concept, approved board ID, exact user correction and goal |
| Best candidate | Saved scene, exported GLB, hashes, viewer link and restart command |
| Experiment | Changed files, baseline, tested pose, camera, scale and light |
| Evidence | Matched renders, overlays, 2× crops, failing timestamps and test paths |
| Decision | What improved, what regressed, unresolved issue and approach to avoid |
| Timing | Step durations, running total across sessions and comparable baseline if available |
| Resume | Running processes, next smallest useful test and expected visible change |
