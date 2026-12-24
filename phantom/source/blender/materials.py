"""Step 4 of the textures: put the painted maps on the model and save work/textured.blend."""
import bpy, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; W = ROOT / "work"
bpy.ops.wm.open_mainfile(filepath=str(W / "unwrapped.blend"))
def image(name, data):
    im = bpy.data.images.load(str(W / f"{name}.png")); im.name = name; im.colorspace_settings.name = "Non-Color" if data else "sRGB"; return im
def material(name, prefix):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    def tex(n, data): t = nt.nodes.new("ShaderNodeTexImage"); t.image = image(n, data); return t
    if name == "cyan_glow":
        t = tex("glow-color", False); b.inputs["Base Color"].default_value = (0.004, 0.008, 0.012, 1); b.inputs["Roughness"].default_value = 0.3
        nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0; return m
    c, o, n = tex(f"{prefix}-color", False), tex(f"{prefix}-orm", True), tex(f"{prefix}-normal", True)
    nt.links.new(c.outputs[0], b.inputs["Base Color"]); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(o.outputs[0], s.inputs[0])
    nt.links.new(s.outputs["Green"], b.inputs["Roughness"]); nt.links.new(s.outputs["Blue"], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    # The glTF exporter reads occlusion from this group.
    g = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    if not g.interface.items_tree: g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    k = nt.nodes.new("ShaderNodeGroup"); k.node_tree = g; nt.links.new(s.outputs["Red"], k.inputs["Occlusion"]); return m
MATS = {**{s: material(f"phantom_{s}", s) for s in ("torso", "arms", "legs", "wings")}, "glow": material("cyan_glow", "glow")}
for o in bpy.data.objects:
    if o.type != "MESH" or "set" not in o: continue
    o.data.materials.clear(); o.data.materials.append(MATS[o["set"]])
    o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
for m in list(bpy.data.materials):
    if m.users == 0: bpy.data.materials.remove(m)
MATS["glow"].name = "cyan_glow"
bpy.ops.wm.save_as_mainfile(filepath=str(W / "textured.blend"))
# A plain export for the picture comparison.
bpy.ops.export_scene.gltf(filepath=str(W / "textured.glb"), export_format="GLB", export_image_format="JPEG", export_jpeg_quality=94, export_animations=False)
print("MATERIALS DONE")
