# Phantom: source

## Rebuild
Run these from the model folder, in this order. `work/` is created again and can be deleted at any time.

You need Blender 5.0, Node.js, Python with numpy, scipy, Pillow, numba and pytest, ffmpeg, and the Teardown kit (https://github.com/elvarofficial/teardown, with `npm install` done) in `../teardown-kit`. Set `BLENDER`, `TEARDOWN_KIT`, `REFERENCES` or `CHROMIUM` to use other places. Tested on Windows with Git Bash.

1. `python source/tools/refs.py` reads the reference pictures and the video from `../references` or the project folder.
2. `node source/tools/build.mjs` builds the geometry to `work/model.glb`.
3. `bash source/tools/texture.sh` makes the UVs, occlusion, paint and materials (about 4 minutes). `texture.sh 48 paint` only repaints; `quick.sh torso` repaints one set for a look.
4. `bash source/tools/finish.sh` rigs, animates, exports and runs the remaining checks (about 1 minute).
5. `python source/tools/check.py phantom.glb` scores the outline. `python source/tools/deliver.py` saves `renders/`.

Geometry tests: `python -m pytest source/tests/test_compare.py source/tests/test_build.py source/tests/test_solid.py`. Run them after step 2, with `work/model.glb` copied over `phantom.glb`.

## Where things are
- `sculta/`: one file per body region. Only the left side is written; `build.mjs` mirrors it.
- `joints.json`: every pivot. `part-bones.json`: which bone moves each part. `allowed-contacts.json`: parts that may touch when posed, and why.
- `blender/`: UVs, bake, paint, materials, rig, poses, animation, export and verify.

## Decisions
- **There was no side picture,** so depth comes from the video.
- **Outline mask:** threshold 22 with a 5 px closing, not 38. The stricter value lost silver blade edges. Gaps under 10 px count as body.
- **Width:** 1.57 m, not 1.52 m. The 1.52 figure ignored perspective, because the wings are farther from the camera than the toes. The test allows 1.59 m plus or minus 0.04.
- **Cameras:** front 8 m away at 0.934 m height; back 25 m away at 0.937 m. The back picture repeats the front outline exactly, which no single real camera can do.
- **Traced shapes** replaced the simple box blockout. The targets were the same.
- **Tracing helpers** are expanded by `tools/expand.mjs` before Sculta runs, so a region file cannot be pasted straight into Sculta.
- **Upper wing:** an outer pair of blades around one inner blade. Only this order fits both pictures and the video.
- **Seen from behind, the inner blades cover the arms,** as in the video. Picture B shows the arms in front, which contradicts picture A.
- **Textures are computed, not copied from the pictures.** The first version pasted picture detail onto the model, which looked blurry up close. Now panel lines, slots, bolts and markings are vector shapes read off pictures A and B by eye (`blender/details.py`), and grain, brushed metal, carbon weave, scratches and worn edges are computed in 3D (`blender/paint.py`).
- **Faces that no picture shows** have simple panel lines of their own.
- **Texture sets:** torso, arms, legs and wings, each with 4096 px color and normal maps and a 2048 px occlusion, roughness and metal map. Glowing parts use a 2048 px color map and the `cyan_glow` material. One texel is about 0.4 mm.
- **Leg IK** runs on a hidden helper leg (`MCH_` bones) that starts with the knee bent forward. The visible leg copies it while the control's `ik` value is 1. Switching it on bends the knee slightly, because the standing pose is locked almost straight.
- **Waving:** the wing on that side swings back 20 degrees to make room for the arm.

## Animations
All at 24 frames per second, in the `.glb`, `.fbx` and `.blend`: `idle` (4 s loop), `wing_flare` (2 s), `showcase` (10 s), `fly_idle` (hover, 4 s loop), `fly_boost` (2 s loop) and `flight` (16.5 s: take-off, hover, boost, bank, barrel roll, brake, hover, landing). Thruster flames are drawn by the page and the film; they are not part of the model files.

## Teardown page and film
1. `blender/teardown.py` (run in Blender after step 4) splits the final model into 147 solid pieces and writes them, with all counts and limits, to `teardown/shared/`.
2. `bash source/tools/teardown.sh build phantom-live` builds the page. Copy `teardown/out/dist/phantom-live.html` to `teardown/phantom-teardown.html`, the file to open and share, then run `python phantom/source/tools/credits.py` from the project folder to add the credits. `node source/tools/live-check.mjs work/live` presses its buttons and checks for errors.
3. `bash source/tools/teardown.sh build phantom-film`, `teardown.sh score teardown/shared/score.py`, then `film.sh` renders the film (45 s, 1080 x 1350, 60 frames per second) to `videos/`.

The kit is the Teardown skill. Text and timing of the film are in `teardown/shared/film.js` and `teardown/phantom-film/timeline.json`.
