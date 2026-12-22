# Make an original avatar

## Set up one isolated project

Work from the repository root. Run commands in a terminal on the computer that will display the model. Node 24.13.0 and Blender 5.1.2 were used here. Put Blender on PATH or set the BLENDER environment variable to its executable. Open Blender once to confirm it runs.

```sh
npm ci
npm run avatar -- init nova "/path/to/nova.png"
npm run avatar -- status nova
```

Use a unique lowercase name. The concept may be PNG, JPEG or WebP. The agent should now use [these prompts](turnarounds.md) and place four equal-size portrait PNGs under projects/nova/art. Name them front.png, back.png, left.png and right.png. Keep revised variants elsewhere.

```sh
npm run avatar -- board nova
```

Open projects/nova/board.html locally. Show all four images to the user. The checker validates PNG decoding, dimensions and distinct pixels. Only visual review can establish identity, orientation and scale. The board ID covers the concept and all four files.

**Wait for approval before the next commands.** Substitute the exact ID and real reply. Never run the approval step from an unattended model build.

```sh
npm run avatar -- approve nova BOARD_ID "actual user reply"
npm run avatar -- scene nova
```

The approval step creates GOAL.md and starts HANDOFF.md. Activate that goal in your agent. Use either the empty scene above **or** `npm run avatar -- scene nova --rig` to start a separate copy of Mimi’s rig with the new guides. The rig option retains Mimi’s geometry until you replace it. Choose it only if the proportions and performance controls are a good fit.

## Work in real 3D

**Register.** Open projects/nova/avatar.blend. Find Approved references and Review cameras. The concept sits beside the front plate. Images are packed. Camera backgrounds carry a 40% guide overlay. Hide the duplicate image empties for camera comparisons. The starter uses centimeters, Z up and a face toward negative Y. The guide frame is 180 units high, centered at Z = −68. Left means the nose points left. Change offsets and scale to match the actual soles, eye line and center before sculpting. Record the transform per view. A separate concept camera must match the original perspective and pose.

**Build.** Save the unedited starter in a revision folder. Author a repeatable script such as projects/nova/model.py. Load the last known good scene, select objects by name and write a new revision. Use Blender Python or Blender’s editing tools for actual mesh construction. Never run a script that clears the scene in the user’s open editing session. A typical background invocation is below.

```sh
blender -b --disable-autoexec projects/nova/avatar.blend --python-exit-code 1 -P projects/nova/model.py
```

1. Block pelvis, rib cage, spine, neck and head. Shape sections at landmarks, including side depth. Make the same surface coherent from both profiles and behind.
2. Connect shoulder, arm, elbow, wrist and palm volumes. Maintain joint loops and room for bends. Build each digit and thumb base. Fit the legs and feet to one floor.
3. Compare in plain blue with hair and clothing hidden, then in costume. Report unresolved large forms before fine facial work. Use the original image for identity and the views for volume.
4. Fit the skull and facial planes. Build lids around eyes, layered lashes and brows, a mouth opening with interior, teeth and tongue. Test closed lips and full winks before adding expressive detail.
5. Construct hair from roots through variable cross sections, with separate fringe, returns and ornaments. Fit garments to the body. Maintain sleeve overlap, continuous hems, leg clearance and anchored hardware.
6. Set pivots inside the intended joints. Normalize skin weights. Test isolated and combined motion. Preserve rest transforms and correctives. For live Studio use the [specific rig contract](studio.md).
7. Compare neutral and affected poses using identical cameras and lights. Keep full-size images and 2× crops, plus notes and timings. Save the reviewed neutral version as avatar.blend. Pack resources and exclude helpers from the render.

## Export and inspect

```sh
npm run avatar -- export nova
npm run avatar -- view nova
```

The export checks the saved project ID, packed resources, mesh validity, finite coordinates and embedded GLB data. It writes inventory.json, avatar.glb and a record of the source and output hashes. It rejects the unedited file. A changed byte cannot prove a new design. Check skin counts, bones, morphs and actual appearance before accepting the result.

Open the printed link. Inspect front, both profiles, back, diagonals and high and low views. The guide slider uses the starter registration. Manually recalibrate when your framing changes. The standalone viewer uses generic materials for custom exports. Compare final lighting in the intended runtime too.

If the project uses a compatible rig, run `npm run build` then `npm run avatar -- studio nova` in another terminal. Use the URL it prints. Re-export and restart after changing the scene. The preview process keeps the candidate in memory. A generic avatar can be reviewed without passing Mimi’s tracking checks.

## Recovery

Run `npm run avatar -- status nova` if uncertain. Keep earlier approved scenes and reports in projects/nova/revisions. If a guide changes, rebuild and review the board. Archive the old avatar.blend before creating the refreshed scene. Transfer the authored mesh into it, confirm registration, then re-export. Never edit the hashes to silence a stale file warning.

For each revision record the active goal, approval ID, best scene, experiment, evidence paths, failed views or timestamps, cause, next test, step times and cumulative elapsed time. Leave the viewer running and link the local files in the handoff.
