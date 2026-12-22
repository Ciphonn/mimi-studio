# Mimi Studio

Build a 3D VTuber with a coding agent, inspect it in Blender and rehearse in a browser.

[Try Mimi online](https://mimi-studio-celeste-7n3k.ciphonn.chatgpt.site) · [日本語ガイド](docs/Mimi-Studio-Team-Guide-JA.pdf) · [English guide](docs/Mimi-Studio-Team-Guide.pdf) · [Download model ZIP](https://github.com/Ciphonn/mimi-studio/releases/download/mimi-model-v1/Mimi-Studio-Model.zip) · [Editable Mimi](blender/Mimi.blend) · [Studio model](public/Mimi.glb)

![Mimi's original concept alongside a Blender portrait study](docs/comparison.png)

## Give this to your agent

Open this checkout as the agent’s workspace and send the following message.

> Read AGENTS.md and follow it to create my VTuber. Start with the concept question. Show me the four views before modeling. After I approve, set the goal, build and check the Blender character, and open the local 360° viewer.

An agent that reads AGENTS.md automatically can start from the repository alone. A Git clone by itself never starts a conversation. Use a tool-capable agent with image generation, image inspection, file access, a terminal and browser access. The agent does the design and Blender work. The project tools organize references, enforce the review sequence, set up Blender scenes and validate exports.

## Run Mimi locally

Install Node 24 with npm. The editable model opens in Blender 5.1.2. The browser demo needs neither Blender nor Python.

```sh
git clone --depth 1 https://github.com/Ciphonn/mimi-studio.git
cd mimi-studio
npm ci
npm run dev
```

Open the printed local URL. Use a current WebGL 2 browser with hardware acceleration. In **Expressions** select **Natural**, start the camera, then open **Tracking** and choose **Calibrate neutral pose**. Microphone lip sync is optional. [Rehearsal and troubleshooting](docs/studio.md)

For the rotatable inspection view, run `npm run view`. Drag to orbit, right-drag to pan and scroll to zoom. Use the four camera buttons, guide opacity, blue clay and 2×. Stop the server with Ctrl+C. Use `npm run view -- "/path/to/model.glb"` to inspect another self-contained GLB without camera access.

## What to open

| Need | Start here |
|---|---|
| New character | [Agent instructions](AGENTS.md), [image prompts](docs/turnarounds.md), [modeling and export](docs/build.md) |
| How Mimi was made | [Decisions and failed approaches](docs/lessons.md), [source and rebuild map](docs/source.md) |
| Test the app | `npm test` for build and core checks, [full checks and four open costume diagnostics](docs/checks.md) |
| Try a different tracking rig | [Studio compatibility](docs/studio.md) |
| Review Mimi’s face | [Expression angles](docs/Angles.jpg), [reference art](art/Mimi-concept-01.md), [four views](art/turnaround.md) |
| Resume work | [Maintainer handoff](docs/handoff.md) and the specific project’s HANDOFF.md |

This repository is public. Anyone can view or download it without signing in. Use a shallow clone to get the large model files. No Git LFS setup or separate model download is needed. Projects, recordings and test outputs stay local by default. See [third-party components](docs/components.md).
