# The prompt that built Phantom

This is a tidied copy of the prompt we wrote for Phantom. We changed the robot's name, took out our folder names, and removed a part about making extra side pictures, which did not work out. The agent first turned the prompt into a written plan, and then we told it to carry out the plan. Fill in the two <...> places. The heights and colors are for Phantom only, so use `template-prompt.md` for your own design.

```text
You are a senior hard-surface 3D artist and technical rigger. Build a complete, rigged 3D humanoid Gundam mecha ("Phantom") that matches the reference files as closely as possible. Accuracy to the references matters more than speed. Do not invent a generic mecha.

Project folder: <PUT YOUR FOLDER HERE>

### 1. References and which one wins
Open and study every reference before you model anything.

- A. references/front.jpeg - front view. The main authority for proportions, outline, front details, and colors.
- B. references/back.jpeg - back view. The authority for every rear detail. Its outline matches A, so the two can share one scale.
- C. references/turntable.mp4 - turntable, 720x1280, 24 fps, 240 frames. The authority for side profile and depth. Extract the frames with ffmpeg.
- D. references/blueprint.jpeg - exploded view and small elevations. The authority for how parts separate, for the inner frame, and for joint types.

Known problems in the references:
- The video is not a full 360. It goes from the front, past the mecha's left side, to the back and a little beyond, then jumps to the front at the end. The side view is around frames 100-112. Mirror the left side to make the right side.
- D draws the legs too short, and its 22.4 m wingspan label does not match its own drawing. Never take proportions from D. Use A.
- The video and B disagree about the backpack. Follow B: two large round thruster bells with cyan inside, two smaller round ports with pipes above them, and a central vented spine.
- B was drawn over the front outline, so its hands look like front-view hands. Model anatomically correct hands with the thumbs facing forward and inward.
- A and B have slight camera perspective, so the toes sit lower in the picture than the heels. All soles must be flat on the ground.

If references conflict in a way not covered here, use the order A, B, C, D, and note the decision.

### 2. Tools
- Sculta (tools: eval, inspect, tx, export) builds all geometry. Read the `sculta` skill first. Keep strict mode on. Save everything in the project folder with plain file names.
- three.js renders the model for comparison. It comes with the Teardown kit in teardown-kit/node_modules, together with Playwright for screenshots.
- Blender 5.0 is installed at <PUT THE PATH TO BLENDER HERE>. Always run it with --background and a Python script. Use it for UVs, texture baking, the rig, and the .blend and .fbx exports. Never ask the user to open it.
- Keep the scripts, so the whole model can be rebuilt from them.

### 3. Scale and proportions
- Work in metres at 1:10 scale. Total height is 1.82 m, measured from the soles to the TOP OF THE UPPER WING TIPS, not to the head.
- Total width across the lower wing tips is about 1.52 m (0.84 x the total height).
- Sculta and Blender are Z-up. In Blender the mecha faces -Y, which becomes +Z forward in glTF. The origin is on the ground between the feet.
- The design is symmetrical left to right. Build one side and mirror it.

Heights measured from reference A, as a fraction of total height (multiply by 1.82 for metres):

| Landmark | Fraction |
|---|---|
| Upper wing tips | 1.000 |
| Tips of the tall inner V-fin prongs | 0.98 |
| Top of the head crest | 0.95 |
| Eyes | 0.87 |
| Chin | 0.83 |
| Center of the chest core | 0.73 |
| Waist | 0.65 |
| Bottom of the center skirt block | 0.49 |
| Lowest point of the front skirt plates | 0.465 |
| Tips of the long outer wing blades | 0.435 |
| Knee joint center | 0.38 |
| Tips of the inner wing blades | 0.37 |
| Top of the ankle cuff | 0.15 |
| Soles | 0.000 |

Half-widths from the center line, as a fraction of total height:
- Long outer wing blade tips 0.42
- Upper wing tips 0.30
- Outer edge of the toes 0.225
- Outer edge of the shoulder armor 0.185

These are read from a picture with slight perspective. Use them for the first blockout, then correct them with the overlay check in section 7.

### 4. Parts
Build separate, named parts over a dark mechanical inner frame. Never merge armor plates into one mesh. Group them as:

1. 01_Head_VFin - helmet, face mask with two chevron vents, chin block, cheek guards, angry narrow eyes, and a crest with a front sensor and a rear sensor. The V-fin has four silver prongs: two long and low, two tall and steep. Two dark blade antennas rise from the sides of the helmet.
2. 02_Torso_CoreReactor - layered chest, silver collar plates, two framed chest vents with angled slats, a tall hexagonal glowing core, tapered abdomen, and side waist plates.
3. 03_Arms_Shoulders - angular shoulder armor with a carbon panel and a stepped cyan line, upper arm, exposed double-hinge elbow, forearm with a side blade shield, silver wrist cuff, and a mechanical hand with four fingers and a thumb.
4. 04_Thruster_Wing_Backpack - the backpack as shown in B, plus two mirrored wings. Each wing has stacked upper blades, a shoulder-side wing panel, a round hinge, a silver side blade, a long outer blade with a cyan strip, and a shorter inner blade.
5. 05_Inner_Skeletal_Frame - spine, neck, shoulder and hip ball joints, and elbow, knee and ankle mechanisms. It must be visible in the gaps between the armor.
6. 06_Waist_Skirt_Armor - center block, plus separate front, side and rear plates.
7. 07_Thighs_Knee_Joints - thigh armor with two thin cyan strips, round knee discs, knee guard, and the rear knee piston visible in B.
8. 08_LowerLegs_Ankle_Feet - shin plate with a vertical slot vent, rounded calf armor with side vents, the rear calf thruster visible in B, a wide ankle cuff, and an angular foot with a separate toe and heel.

Surface detail:
- Give every armor plate a small bevel so its edges catch the light.
- Model the large panel gaps, vents, slots and recessed cyan channels as real geometry.
- Put fine panel lines, tiny markings and scratches in the textures.
- Give plates real thickness. Nothing may look like a flat card from the side.
- Shade flat faces flat and the curved calves and thighs smooth, with no shading errors.

### 5. Materials
The color values are starting points sampled from reference A, which includes its lighting. Adjust them until the render matches A under similar light. The silver is WARM, never blue.

| Material | Base color | Metallic | Roughness | Used for |
|---|---|---|---|---|
| Matte charcoal armor | #404141 | 0.3 | 0.55 | Most armor |
| Deep navy-black armor | #232428 | 0.3 | 0.45 | Secondary panels: outer wing blades, calves, toes, abdomen |
| Warm brushed silver | #8F8A84 | 0.9 | 0.38 | V-fin, collar, chest band, vent frames, wing trim, cuffs |
| Dark gunmetal frame | #54524F | 0.85 | 0.42 | Joints, hands, inner frame |
| Carbon fiber | #292A2B with a fine diagonal weave | 0.2 | 0.45 | Shoulder panels only |
| Cyan glow | #4AC8F0, near-white in the core center | 0 | 0.3 | Eyes, crest sensors, core, all strips, thruster interiors |

- Keep the glow controlled. The shape of the eyes and the core must stay readable.
- In the Blender step, make UVs without overlaps, except where mirrored parts share a texture on purpose. Bake base color, metallic/roughness, normal and emissive maps, including fine metal grain and light edge wear.

### 6. Work order, with two approval stops
1. Blockout: build the whole body from simple shapes, wings included. Run the overlay check for front, back and side. Fix the proportions before adding any detail.
2. Head and chest: finish both to final quality, materials included. Show them beside the matching crops of A.
   STOP and wait for the user's approval.
3. Finish the rest in this order: shoulders and arms, waist and skirts, legs and feet, backpack, wings. Run the overlay check after each group.
4. Show the full model from the front, back, side and three-quarter view beside the references.
   STOP and wait for the user's approval.
5. Textures and rig in Blender, then the pose tests and the exports.

### 7. How to check the match
- Render in three.js with a long lens, and adjust the camera until it lines up with the reference picture. Use the same image size as the reference.
- Overlay the render on the reference and compare the outlines. Aim for at least 95% overlap (intersection divided by union) for the front, and at least 93% for the back. Leave the feet out of the back score, because of the perspective.
- Compare the side view by eye with video frames 100-112. The video is too small for a strict score.
- A good outline score is not enough. Also compare close crops of the head, chest, shoulder, hand, skirt, knee, foot, backpack and wing. List the differences you see, fix them, and render again.
- Look at every render yourself before you say something matches. Report the real scores and any remaining differences.

### 8. Rig (Blender)
- Main bones: Root > Pelvis > Spine_01 > Spine_02 > Chest > Neck > Head. Clavicle > UpperArm > Forearm > Hand > three bones per finger and thumb, left and right. Thigh > Shin > Foot > Toe, left and right.
- Mechanical bones: Backpack_Root > Wing_Mount > Wing_Upper, Wing_Side, Wing_Outer and Wing_Inner, left and right. Pauldron left and right. Skirt_Front, Skirt_Side and Skirt_Rear, left and right.
- Place each joint exactly at the center of its modeled hinge or ball.
- Every rigid part follows exactly one bone with weight 1.0. Metal must never bend.
- Add rotation limits to the elbows, knees, ankles, skirts and wing hinges.
- Add IK controls for the hands and feet, with pole targets, in the .blend file. glTF and FBX cannot store these controls, so export only the deform bones and bake the test animations.
- Test poses: neutral, one hand raised in a wave, a fist, a deep knee bend, a walking step, wings folded, and wings flared. Render each one. Fix any visible clipping by adjusting the shape, pivot or limit, never by hiding it with the camera.

### 9. Deliver
- phantom.glb - rigged and textured, with an idle and a wing-flare animation
- phantom.fbx - rigged, with embedded textures
- phantom.blend - with the IK controls
- The Sculta source and the Blender scripts, in a `source` subfolder
- Comparison pictures: front, back, side and head close-up beside the references, in a `renders` subfolder

Before you finish, import the .glb and .fbx again into an empty Blender scene. Confirm the height is 1.82 m, all bones and materials are present, the textures load, and the animations play. Report what you checked and anything that is not perfect.
```
