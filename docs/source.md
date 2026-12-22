# Find the right source before editing

Use the directory containing package.json. The project contains three ways to work on Mimi. Each has a different purpose.

| Goal | Read | Write |
|---|---|---|
| Pose or edit the full character | blender/Mimi.blend | A new revision in your project |
| Reproduce the browser mesh | workshop/finish/bind.glb and the three finishing scripts | review/rebuild/Mimi.glb |
| Learn how the parts were constructed | workshop/blender/build.py and its inputs | workshop/public/Mimi.glb and workshop/blender/Mimi.blend |

## Inspect the current character

Open [Mimi.blend](../blender/Mimi.blend) in Blender 5.1.2. Select **Expressions → Object Properties → Custom Properties**. Move a single slider from zero to one, then reset. All zero is neutral. There are 11 emotions and 14 speech poses. **Head** carries the finer controls. PoseRig controls the upper body and LegRig the lower body. Inspect the arm helpers and finger chains in Pose Mode. Keep a copy of the rest file.

The studio adds its own lights, shading, animated blush, tears, lip tremble, secondary motion and tracking. The Blender view, a general GLB viewer and Studio can look different. Preserve vertex colors, custom attributes, skin weights, morph targets, names and parent transforms. Compare a round trip before trusting it.

## Reproduce the shipped asset

Use the [test environment](checks.md). In a clean checkout run the following.

```sh
npm run mimi:rebuild
npm run test:mouth
npm run mimi:blend
node tools/blender.mjs check review/Mimi.blend
```

1. [rebuild.py](../workshop/rebuild.py) pins the input hash and runs sculpt.py, morph.py and lips.py in order. They use the topology of the saved bind mesh. Intermediate body and expression exports stay in review/rebuild.
2. Compare the final file with [public/Mimi.glb](../public/Mimi.glb). The tool fails on any byte difference. Check versions and the geometry before changing a hash. The expected SHA-256 is in tests/mimi.sha256.
3. The mouth test uses the checked-in public model. [edit.py](../blender/edit.py) imports that same model, checks both arm chains, restores helper constraints and rebuilds the controls and references. The result goes to review/Mimi.blend. The editable file is a companion to the GLB. The standard Blender exporter does not reproduce the shipped binary.
4. Inspect the regenerated copy before any promotion. Never update the reference model merely to make a regression test pass.

## Study construction

Run `npm run workshop` with Blender on PATH. This reconstructs an **earlier** procedural model. Follow the imports from [build.py](../workshop/blender/build.py) in order. Use atelier, figure, body and legs for volumes, armhole and couture for fit, hair, locks, plait and ringlets for hair, and face, expression and controls for the face. The local NPZ and JSON files contain fitted data specific to Mimi. Some functions assume exact vertex indices. Keep the working mesh when adapting dimensions and rebuild those mappings when topology changes.

The procedural study and saved finishing input are separate checkpoints. Feeding the study straight into the final scripts is unsupported. For a different design build the new surfaces in the approved scene, borrowing techniques as appropriate. See [build](build.md).

## Package the website

`npm run build` produces dist with a single GLB. `npm run build:site` instead writes review/site for a host with a per-file limit. The latter compresses the same GLB, splits it into four pieces and verifies the round trip. [model.ts](../src/model.ts) reassembles it at load time. Use a root-level HTTPS origin with gzip DecompressionStream support. Never deploy the whole repository. Test the complete package with `node tests/language.mjs review/site`. A partial upload can leave HTML pointing at missing hashed scripts or mismatched model pieces. Keep the last successful release for rollback.
