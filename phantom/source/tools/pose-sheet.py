"""Quick look at the test poses: blender --background --factory-startup --python-exit-code 3 --python pose-sheet.py -- out.png [file.blend] [pose ...]
Each row is one pose from the front, a three-quarter view and the back."""
import bpy, sys, math, pathlib, numpy as np
from mathutils import Vector
ROOT = pathlib.Path(__file__).resolve().parents[2]; W = ROOT / "work"; sys.path.insert(0, str(ROOT / "source/blender")); import poses
out, *rest = sys.argv[sys.argv.index("--") + 1:]; f = rest.pop(0) if rest and rest[0].endswith(".blend") else str(W / "rigged.blend")
bpy.ops.wm.open_mainfile(filepath=f); A = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc = bpy.context.scene
if A.animation_data: A.animation_data.action = None
A.hide_render = True; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x, sc.render.resolution_y = 400, 460
s = sc.display.shading; sc.display.render_aa = 'FXAA'; s.light = "STUDIO"; s.show_cavity = True
s.color_type = "TEXTURE" if any(i.size[0] for i in bpy.data.images) else "OBJECT"
hue = {"Wing": (.35, .45, .75, 1), "Uppe": (.8, .45, .3, 1), "Fore": (.85, .7, .3, 1), "Skir": (.4, .7, .45, 1), "Paul": (.7, .4, .7, 1)}
for o in bpy.data.objects:
    if o.type == "MESH" and o.vertex_groups: o.color = hue.get(o.vertex_groups[0].name[:4], (.6, .6, .62, 1))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
rows = []
for n in rest or poses.POSES:
    if "@" in n:                                                                          # a frame of a clip, such as flight@150
        act = bpy.data.actions[n.split("@")[0]]; A.animation_data.action = act; A.animation_data.action_slot = act.slots[0]; sc.frame_set(int(n.split("@")[1]))
    else: poses.apply(A, poses.POSES[n])
    row = []
    for az in (0, 40, 180):
        a = math.radians(az); d = Vector((math.sin(a), -math.cos(a), 0.12)); c = Vector((0, 0, 1.2)); cam.location = c + d * 8.2
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = str(W / f"p-{pathlib.Path(out).stem}.png"); bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath, check_existing=False); row.append(np.array(im.pixels[:]).reshape(460, 400, 4)); bpy.data.images.remove(im)
    rows.append(np.concatenate(row, 1))
k = 2 if len(rows) > 3 else 1; rows += [np.ones_like(rows[0])] * (-len(rows) % k); n = len(rows) // k
a = np.concatenate([np.concatenate(rows[i * n:(i + 1) * n][::-1], 0) for i in range(k)], 1); im = bpy.data.images.new("s", a.shape[1], a.shape[0]); im.pixels.foreach_set(a.astype(np.float32).ravel()); im.filepath_raw = str(pathlib.Path(out).resolve()); im.file_format = "PNG"; im.save()
