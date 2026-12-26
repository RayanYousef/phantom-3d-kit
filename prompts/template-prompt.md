# Template: build your own 3D model

Prepare your pictures, fill in three lines and send one message. Opus 5.6 shows you a plan. Reply "start", and it works end to end until the model is finished.

We wrote this template after Phantom was finished, based on the workflow that built it.

## What you need to provide

| Required | What to do | Where to get it |
|---|---|---|
| Tools | Let Opus install them once | [The setup message in the guide](https://rayanyousef.github.io/phantom-3d-kit/start-here.html#before) |
| Front picture | Save it as `front.jpeg` | [The picture messages in the guide](https://rayanyousef.github.io/phantom-3d-kit/start-here.html#s1), for the Gemini app |
| Back picture | Save it as `back.jpeg` | Same place. Attach your front picture |
| Side picture **or** turning video | Save it as `side.jpeg` or `turntable.mp4`. Both together are better | Same place |
| Three lines of text | What it is, its name and your project folder | You write them in the template |

| Optional | What to do | If you leave it out |
|---|---|---|
| Parts drawing | Save it as `blueprint.jpeg` | Opus decides how the parts separate |
| Height | Change the line in the template | Opus chooses it |
| Animations | Change the line in the template | Opus chooses them |
| Special wishes | Change the line in the template | Opus follows the pictures |

Pictures can also be `.png` or `.jpg`. Put them and the video in a folder named `references`, inside your project folder. Opus works out the proportions, colors, materials, parts and skeleton from them.

## What to do

1. Copy the template and replace the three `[ ]` at the top. The guide has [the same template with boxes to fill in](https://rayanyousef.github.io/phantom-3d-kit/start-here.html#s2).
2. Send it to Opus 5.6, in an app that can run commands and open files on your computer.
3. Read the plan. Answer any questions, then reply "start".

## The template

```text
Build a complete, textured and rigged 3D model of my design from my pictures.

MY DESIGN
What it is: [YOUR DESIGN, FOR EXAMPLE "a knight in silver armor"]
Name: [NAME]
Project folder: [YOUR PROJECT FOLDER]

OPTIONAL (change these lines only if you want to)
Height: you decide
Animations: you decide
Special wishes: none

The goal: at least a 95% match with the design. Section 5 says how to measure it. Do not invent a generic design. If a special wish differs from the steps below, follow the wish.

### 1. Read my files
Open every file in the "references" folder before you plan. These are the possible files and what each one decides. Pictures can also be .png or .jpg:
- front.jpeg: proportions, outline, front details and colors
- back.jpeg: all rear details
- side.jpeg: depth and side details
- turntable.mp4: the angles between the pictures, and the depth if there is no side picture. Extract the frames with ffmpeg.
- blueprint.jpeg: how the parts separate. Never take proportions from it.
If two files disagree, follow the one that is higher in this list.

### 2. Write the plan, then wait once
Work these out yourself from the files, and put them in the plan:
- where the files disagree, and which one you follow
- the height of each main body part, as a fraction of the total height
- the named parts, in groups
- the materials and their colors, sampled from the front picture
- what is different on the left and the right
- the skeleton, and the animations that fit the design
- every step, with a check for each one
Show me the plan. If you need anything from me, ask all your questions now. Do not build anything until I reply "start".

After I reply "start", execute the plan end to end. Do not stop until you reach the goal and everything in section 8 is ready. Make the decisions yourself, and write down every one with its reason, so I can read them when you finish.

### 3. Tools
- Sculta builds the hard shapes. Read its skill first and keep strict mode on.
- Blender makes soft shapes, UVs, textures, the skeleton and the exports. Find it on this computer and run it in the background with Python scripts. Never ask me to open it.
- three.js and Playwright, in teardown-kit/node_modules, render the model for comparison.
- Keep every script, so the whole model can be rebuilt from them.

### 4. Build in this order
1. Line up one camera with each picture. Trace the outline of each part as points on the front and back pictures, and place the points in 3D through those cameras.
2. Build a rough model from simple shapes. Check the front, back and side, and fix the proportions before you add detail.
3. Finish the head and chest, or the most important part if the design has no body. Compare close-ups with the front picture, on the left and the right side, and fix every difference before you go on.
4. Finish the rest, one group at a time, with the check after each group. Give every plate real thickness and a small bevel. Build large gaps and vents as real shapes. Connect every part to another part, so nothing floats.
5. Compare the full model with my files from the front, back, side and three-quarter view. Fix what differs before you start the textures.
6. Make the textures, skeleton, test poses, animations and exports.
7. Ask a new agent that did not build the model to review it, and fix what it finds.
8. Make the take-apart page and the video.

### 5. Check the match
- Render with a long lens, line the camera up with the picture and use the same image size.
- Lay the render over the picture and measure how much the outlines overlap (intersection divided by union). Reach at least 95% at the front. Reach at least 93% at the back, with the feet left out, because the camera perspective moves them.
- Compare the side by eye with the side picture or the video frames.
- A good score is not enough. Compare close-ups of every region, list the differences, fix them and render again.
- Look at every render yourself before you say something matches.

### 6. Textures
- They must look realistic when I zoom in.
- Do not paste my pictures onto the model. That looks blurry up close and keeps the light of the picture.
- Compute the textures from the 3D shape: sharp panel lines, grain, scratches, worn edges and dirt in the gaps. Use only what fits the material.
- Make UVs without overlaps, at about 0.4 mm per pixel for a model about 1.8 m tall. Scale this with the height.

### 7. Skeleton and animations
- Use a standard humanoid skeleton if the design has a human body, plus bones for every other moving part.
- Hard parts follow exactly one bone with weight 1.0, so they never bend. Skin and cloth get smooth weights.
- Add rotation limits to the joints, and hand and foot controls in the .blend file.
- Test it in several poses. Fix parts that cut into each other by changing the shape or the joint, never by hiding it.
- Check the animations for sudden jumps and for feet that go through the floor, on every frame.

### 8. What I want at the end
- The model as .glb, .fbx and .blend, with textures, skeleton and animations
- A page where people can take the model apart, made with the Teardown skill by elvarofficial and whaleyxbt (https://github.com/elvarofficial/teardown)
- A video that shows the model and its components
- All scripts and your list of decisions in a "source" folder, and the comparison pictures in a "renders" folder
Import the .glb and .fbx into an empty Blender scene and check the height, bones, materials, textures and animations. Then report the real scores and anything that is not perfect.
```

Credit: [Teardown](https://github.com/elvarofficial/teardown) by elvarofficial and whaleyxbt.
