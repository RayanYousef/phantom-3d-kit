# Template: build your own model

Copy the block below, fill in every <...>, delete what you don't need, and send it as the first message. Put your pictures in a `references` folder first. You can make them in the Gemini app with Nano Banana 3, as we did. The messages for that are in `start-here.html`, under "Making the pictures".

The parts that matter most are the reference order, the table of heights and the check in section 6. They stop the AI from building "something similar".

```text
You are a senior 3D artist and technical rigger. Build a complete, rigged 3D <ROBOT / CHARACTER / VEHICLE> called "<NAME>" that matches the reference files as closely as possible. Accuracy to the references matters more than speed. Do not invent a generic design.

Project folder: <YOUR FOLDER>

### 1. References and which one wins
Open and study every reference before you model anything.
- A. references/front.jpeg - front view. The main authority for proportions, outline, front details and colors.
- B. references/back.jpeg - back view. The authority for every rear detail.
- C. references/side.jpeg - side view. The authority for depth and profile.
- D. references/turntable.mp4 - turntable video. Use it for the angles between A, B and C. Extract frames with ffmpeg.
- E. references/blueprint.jpeg - exploded view. The authority for how the parts separate. Never take proportions from it.

Known problems in the references:
- <LIST EVERYTHING THAT DOES NOT MATCH BETWEEN THE PICTURES, AND WHICH ONE TO FOLLOW>
- Things that are different on the left and right: <LIST, OR "none, build one side and mirror it">

If references conflict in a way not covered here, use the order A, B, C, D, E, and note the decision.
Before you start, list any other conflicts you find.

### 2. Tools
- Sculta builds the hard-surface geometry. Read its skill first and keep strict mode on.
- Blender 5.0 at <PATH TO BLENDER>, always run with --background and a Python script. Use it for soft shapes, UVs, textures, the rig, and the .blend and .fbx exports. Never ask me to open it.
- three.js and Playwright, in teardown-kit/node_modules, render the model for comparison.
- Keep every script, so the whole model can be rebuilt from them.

### 3. Scale and proportions
- Work in metres. Total height <HEIGHT> m, from the soles to <THE HIGHEST POINT>.
- Z-up, facing -Y, origin on the ground between the feet.
- Heights measured on reference A, as a fraction of total height:
| Landmark | Fraction |
|---|---|
| <HIGHEST POINT> | 1.000 |
| Eyes | <0.00> |
| Chin | <0.00> |
| Shoulders | <0.00> |
| Waist | <0.00> |
| Wrist | <0.00> |
| Knee | <0.00> |
| Ankle | <0.00> |
| Soles | 0.000 |

### 4. Parts and materials
Build separate, named parts in these groups:
1. <GROUP: WHAT IS IN IT>
2. <GROUP: WHAT IS IN IT>
Give every plate real thickness and a small bevel. Model large gaps, vents and straps as real geometry. Put fine lines, grain and scratches in the textures.

| Material | Base color | Metallic | Roughness | Used for |
|---|---|---|---|---|
| <NAME> | <#RRGGBB> | <0-1> | <0-1> | <PARTS> |

### 5. Work order, with two approval stops
Before you build anything, write a plan with a check for every step, and show it to me.
1. Line up one camera with each picture. Trace the outline of each part as points on pictures A and B, and place the points in 3D through those cameras.
2. Blockout from simple shapes. Run the check for front, back and side, and fix the proportions before adding detail.
3. Finish the head and chest. Show them beside the same crops of A. STOP and wait for my approval.
4. Finish the rest, one group at a time, with the check after each group.
5. Show the full model from the front, back, side and three-quarter view beside the references. STOP and wait for my approval.
6. Textures, rig, test poses, animations and exports.
7. Ask a new agent that did not build the model to review it, and fix what it finds.

### 6. How to check the match
- Render with a long lens and line the camera up with the reference picture, at the same image size.
- Overlay the render on the reference and measure the outline overlap (intersection divided by union). Aim for 95% at the front, and 92% at the back and side.
- A good score is not enough. Compare close crops of every region too. List the differences, fix them and render again.
- Check that parts without a left or right side are symmetrical, unless the design says otherwise.
- Look at every render yourself before you say something matches. Report the real scores and what is still wrong.

### 7. Textures
- Do not paste the pictures onto the model. That looks blurry up close and bakes the lighting in.
- Compute the textures from the 3D shape instead: vector panel lines, grain, scratches, worn edges and dirt in the gaps.
- UVs without overlaps, at about 0.4 mm per pixel for a model this size.

### 8. Rig and animation
- A standard humanoid skeleton, plus bones for every moving part: <WINGS, SKIRT PLATES, POUCHES...>
- Hard parts follow exactly one bone with weight 1.0, so metal never bends. Skin and cloth get smooth weights.
- Rotation limits on the joints, and hand and foot controls in the .blend.
- Test poses: neutral, wave, fist, deep knee bend, walking step. Fix clipping by changing the shape or pivot, never by hiding it.
- Clips at 24 fps: <IDLE, WALK, FLY...>. Check the floor and sudden jumps on EVERY frame, not on samples.

### 9. Deliver
- <name>.glb, <name>.fbx and <name>.blend, textured and rigged
- All sources in a `source` folder, and comparison pictures in a `renders` folder
Import the .glb and .fbx into an empty Blender scene again and confirm the height, bones, materials, textures and animations. Report anything that is not perfect.
```
