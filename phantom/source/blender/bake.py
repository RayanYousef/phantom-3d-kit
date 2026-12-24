"""Step 2 of the textures: bake occlusion for one texture set of work/unwrapped.blend. The two sets can run at the same time.
blender --background --factory-startup --python-exit-code 3 --python bake.py -- torso|arms|legs|wings [samples] [cpu]"""
import bpy, sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[2]; W = ROOT / "work"; t0 = time.time()
a = sys.argv[sys.argv.index("--") + 1:]; s = a[0]; SAMPLES = int(a[1]) if len(a) > 1 else 48
assert s in ("torso", "arms", "legs", "wings"), s
bpy.ops.wm.open_mainfile(filepath=str(W / "unwrapped.blend"))
unique = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.endswith("_R")]

# Occlusion, baked once per texture set from a joined copy.
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = False
pr = bpy.context.preferences.addons["cycles"].preferences
for kind in () if "cpu" in a else ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = kind; pr.get_devices()
        for d in pr.devices: d.use = d.type == kind
        if any(d.use for d in pr.devices): sc.cycles.device = "GPU"; break
    except Exception as e: print(e)
if "cpu" in a: sc.render.threads_mode = "FIXED"; sc.render.threads = 8
print("device", sc.cycles.device, flush=True)
sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = 0.06
fl = bpy.data.meshes.new("floor"); fl.from_pydata([(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)], [], [(0,1,2,3)]); floor = bpy.data.objects.new("floor", fl)
dup = []
for o in unique:
    if o["set"] == s: c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); dup.append(c)
bpy.ops.object.select_all(action="DESELECT")
for c in dup: c.select_set(True)
bpy.context.view_layer.objects.active = dup[0]; bpy.ops.object.join(); J = bpy.context.view_layer.objects.active
for o in unique: o.hide_render = o["set"] == s
m = bpy.data.materials.new("bake"); m.use_nodes = True; nt = m.node_tree; J.data.materials.clear(); J.data.materials.append(m)
J.data.polygons.foreach_set("material_index", [0] * len(J.data.polygons))
img = bpy.data.images.new(f"{s}-ao", 2048, 2048, float_buffer=False, is_data=True); tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
nt.nodes.active = tex
sc.render.bake.margin = 0; sc.render.bake.use_selected_to_active = False
bpy.ops.object.bake(type="AO"); img.filepath_raw = str(W / f"{s}-ao.png"); img.file_format = "PNG"; img.save(); print("ao", s, round(time.time() - t0, 1), flush=True)
print("BAKE DONE", s)
