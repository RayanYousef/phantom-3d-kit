# Phantom 3D kit

Turn a few AI pictures and a short video into a 3D robot you can pose, fly and take apart. This is everything we used to build Phantom, with a guide so you can do it with your own design.

![Phantom, the finished 3D model, seen from the front and back](phantom/renders/three-quarter.png)

- **[Read the guide](https://rayanyousef.github.io/phantom-3d-kit/start-here.html)**: what to prepare, what to type and what to check
- **[Take the robot apart](https://rayanyousef.github.io/phantom-3d-kit/phantom/teardown/phantom-teardown.html)** in your browser (about 10 MB; best on a computer)
- **[Download the .fbx and .blend](https://github.com/RayanYousef/phantom-3d-kit/releases/latest)**

## How it works
1. **Make the pictures** in the Gemini app with Nano Banana 3: front, back, side and a blueprint, plus a turntable video.
2. **Fill in the [template](prompts/template-prompt.md)**: what you are making, its name and your project folder.
3. **Send it to an AI coding agent.** It shows you a written plan first. Reply "start", and it works straight through. We used Claude Code with Claude Opus 5.6.
4. **The agent measures and traces your pictures** and builds the shapes as code with Sculta. Then it lays renders over the pictures and fixes the differences.
5. **Blender adds textures, a skeleton and animations.** The agent runs it, you never open it.
6. **Teardown makes the take-apart page** and the video.

Phantom has 726 parts and six animations. Its outline overlaps the front picture by 96.7% and the back by 93.4%. The side matches less well, because we had no side picture.

## What is here
| Folder | What it is |
|---|---|
| `start-here.html` | The guide |
| `prompts/` | The [template](prompts/template-prompt.md) for your own design, and the prompt we wrote for Phantom |
| `references/` | The pictures and clip we started from |
| `phantom/phantom.glb` | The finished model |
| `phantom/renders/` | Pictures of the finished model |
| `phantom/source/` | Every script, with a [readme](phantom/source/readme.md) for rebuilding |
| `phantom/teardown/` | The take-apart page and its code |

## Credits
- [Teardown](https://github.com/elvarofficial/teardown) by elvarofficial and whaleyxbt: the take-apart page and the videos
- [Sculta](https://github.com/wrong-nebula/sculta) by wrong-nebula: the 3D shapes
- [Blender](https://www.blender.org): textures, skeleton and animations
- [three.js](https://threejs.org): showing the model in the browser

The pictures and the turning video were made in the [Gemini app](https://gemini.google.com), the pictures with Nano Banana 3. The model was built by Claude Opus 5.6.

## Rights
The scripts and text are MIT licensed. Phantom is a fan design in the style of Gundam and is not connected to Gundam's owners, so the model and pictures are for non-commercial fan use only. Details are in [RIGHTS.md](RIGHTS.md), and the license texts are in [licenses](licenses).
