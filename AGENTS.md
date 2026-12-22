# Agent instructions for Mimi Studio

## Your first response

For a new avatar, or when handed this repository with no other brief, start with **“Do you have a concept image for the VTuber you want to make?”** Wait for the answer. If an image came with the brief, inspect it and use it. For an existing project, first run `npm run avatar -- status NAME`, read its handoff and check which local servers and Blender processes are already running. For a Studio maintenance task, directly handle that task.

If no concept exists, help the user develop one from their description. Ask only for unresolved design choices. Generate a concept with your image tool, show it and get agreement before making the views. Do not silently choose Mimi as the new character.

## Workflow and approval

1. Read [the build guide](docs/build.md), [Mimi’s lessons](docs/lessons.md) and [checks](docs/checks.md). Check Node 24, Blender and the lockfile. Run `npm ci` once per fresh checkout. Choose a lowercase project name. Use `npm run avatar -- init NAME "/path/to/concept.png"`. This copies the concept into the ignored project.
2. Read the project’s PROMPTS.md. Use actual image generation with the supplied concept to produce front, back and two distinct profiles. Inspect all four yourself. Keep the same scale, A-pose and visible design. Use the supplied art for identity. Tell the user which hidden areas you inferred.
3. Run `npm run avatar -- board NAME`. Show the **four actual images** with their directions, plus the local board. Ask whether the user approves this set for modeling. **Stop here until the user explicitly approves.** Address requested corrections, regenerate the board and ask again. Never fabricate a reply or treat a timeout, silence, a test fixture or concept approval as approval of the views.
4. Only after approval, record the displayed board ID and the user’s actual reply with `npm run avatar -- approve NAME BOARD_ID "approval quote"`. Use an argument array for arbitrary text. The CLI records evidence. It cannot verify intent. Read GOAL.md and **set a persistent goal** with your agent’s goal tool if available. Otherwise use that file as the active goal and track it in HANDOFF.md. Start the build in the same turn. A plan, a starter or a script alone does not complete the goal.
5. Choose an empty scene or a rig starting point as described in the build guide. Work only inside `projects/NAME/` for character-specific edits. Write and execute the Blender modeling scripts, model and fit the character, rig it, inspect it, refine it, export it and test it. Never substitute a portrait card, a wrapped image, the untouched example, a recolor or screenshots for the requested 3D character.
6. After any approval input changes, return to review. Preserve the old scene in a dated revision folder and set up the updated plates before continuing. Keep experimental edits separate from the best reviewed copy. Never overwrite the checked-in Mimi model or publish a talent’s assets without authorization.

## How to decide if the work is ready

- Compare the whole figure and head-to-foot silhouette from all sides and the original concept camera before polishing features. Check volume in diagonal views. Look at the actual images. Numbers alone cannot approve a mesh.
- Check the shoulder through the elbow, both sides of the forearm, wrists, palms and every finger, including bends. Check hair volume, cloth seams, skin color, face, gaze and lip contacts in context. Use a blue technical view with occluders hidden when inspecting underlying anatomy. The viewer's blue material alone leaves garments in place.
- Check likeness, geometry, tracking, cloth contact and secondary motion independently. Follow [the checks](docs/checks.md). Mark untested features explicitly. Do not import other projects or private performer footage. Do not start gait work unless requested.
- Reproduce a defect with the same camera and pose. Reject a fix that damages another view. If two attempts repeat the defect, change the approach. Before a longer run record what visible improvement would justify the time.
- Log the current best files, failed views or frames, requested corrections, attempts to avoid, each step time, total elapsed time across sessions and the next unresolved issue. Reuse prior work. Claim speedups only against a comparable timed run.

## End the modeling turn with a working viewer

Export the **saved** scene with `npm run avatar -- export NAME`. Inspect the inventory. Run `npm run avatar -- view NAME` in a retained local terminal. Open its printed loopback URL in the user’s local browser. Check the actual model, rotate it, test 2× and reset. Leave the server running for the user. Share the live local link, Blender file, GLB, concise results and any known failures. Use `npm run avatar -- studio NAME` separately for compatible tracking rigs.

The approval turn ends with the images. Subsequent modeling turns should leave the latest inspectable candidate open, clearly marked if unfinished. If a genuine blocker prevents a model, state what is missing. In a remote container, use the host’s supported local port forwarding or provide the restart command on the user’s machine. Never claim a remote loopback URL opens on their computer.
