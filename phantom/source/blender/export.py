"""Write the three deliveries: .glb and .fbx with the deform skeleton only, .blend with the controls."""
import bpy, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; W = ROOT / "work"
bpy.ops.wm.open_mainfile(filepath=str(W / "animated.blend"))
bpy.context.preferences.filepaths.save_version = 0     # no .blend1 backup
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "phantom.blend"), compress=True)
# The exported skeleton has no controls: drop them from this copy only.
A = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for b in A.pose.bones:
    for c in list(b.constraints): b.constraints.remove(c)
for d in list(A.animation_data.drivers): A.animation_data.drivers.remove(d)
bpy.ops.object.select_all(action="DESELECT"); A.select_set(True); bpy.context.view_layer.objects.active = A
bpy.ops.object.mode_set(mode="EDIT")
for b in list(A.data.edit_bones):
    if b.name.startswith(("CTRL", "POLE", "MCH")): A.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode="OBJECT")
for t in A.animation_data.nla_tracks: t.mute = False
bpy.ops.export_scene.gltf(filepath=str(ROOT / "phantom.glb"), export_format="GLB", export_image_format="JPEG", export_jpeg_quality=92,
    export_animations=True, export_animation_mode="NLA_TRACKS", export_skins=True, export_def_bones=False, export_yup=True, export_optimize_animation_size=True, export_rest_position_armature=True)
# FBX cannot read packed maps, so roughness and metal get their own pictures. JPEG keeps the file small.
import numpy as np
def jpeg(im, name, data, pick=None):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    if pick is not None: a = a.reshape(-1, 4); a[:, :3] = a[:, pick:pick + 1]; a = a.ravel()
    n = bpy.data.images.new("tmp", *im.size, is_data=data); n.colorspace_settings.name = im.colorspace_settings.name; n.pixels.foreach_set(a)
    p = W / f"{name}.jpg"; n.filepath_raw = str(p); n.file_format = "JPEG"; n.save(quality=93); bpy.data.images.remove(n)
    r = bpy.data.images.load(str(p)); r.name = name; r.colorspace_settings.name = "Non-Color" if data else "sRGB"; return r
for m in {m for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials}:
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; T = {t.image.name.split("-")[1].split(".")[0]: t for t in nt.nodes if t.type == "TEX_IMAGE"}
    if m.name == "cyan_glow": T["color"].image = jpeg(T["color"].image, "glow_emission", False); continue
    s = m.name.split("_")[1]; orm = T["orm"].image; T["color"].image = jpeg(T["color"].image, f"{s}_color", False); T["normal"].image = jpeg(T["normal"].image, f"{s}_normal", True)
    for k, (n, sock) in enumerate((("roughness", "Roughness"), ("metallic", "Metallic")), 1):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = jpeg(orm, f"{s}_{n}", True, k); nt.links.new(t.outputs[0], b.inputs[sock])
bpy.context.scene.unit_settings.scale_length = 1.0
bpy.ops.export_scene.fbx(filepath=str(ROOT / "phantom.fbx"), object_types={"ARMATURE", "MESH"}, path_mode="COPY", embed_textures=True, add_leaf_bones=False,
    use_armature_deform_only=False, bake_anim=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False, bake_anim_simplify_factor=0.0, mesh_smooth_type="OFF", use_tspace=False,
    apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y")
print("EXPORT DONE")
