"""Make the models for the teardown page and film from phantom.blend.
Parts are joined into solid pieces, one per bone and direction (inner frame, front, back, outer, inner, top, bottom), so armor can lift off its frame.
Writes teardown/shared/phantom-film.glb (full textures), phantom-live.glb (lighter) and phantom.json (counts, limits and pivots, all read from the model)."""
import bpy, json, math, pathlib
import numpy as np
from mathutils import Vector
ROOT = pathlib.Path(__file__).resolve().parents[2]; T = ROOT / "teardown/shared"; W = ROOT / "work"
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "phantom.blend")); A = next(o for o in bpy.data.objects if o.type == "ARMATURE"); vl = bpy.context.view_layer
LIM = {c.name: [round(math.degrees(k.min_x)), round(math.degrees(k.max_x))] for c in A.pose.bones for k in c.constraints if k.type == "LIMIT_ROTATION"}
if A.animation_data: A.animation_data.action = None
for b in A.pose.bones:
    for c in list(b.constraints): b.constraints.remove(c)
    b.matrix_basis.identity()
for d in list(A.animation_data.drivers): A.animation_data.drivers.remove(d)
vl.objects.active = A; bpy.ops.object.mode_set(mode="EDIT")
for b in list(A.data.edit_bones):
    if b.name.startswith(("CTRL", "POLE", "MCH")): A.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode="OBJECT"); vl.update()
piece, counts, tris = {}, {}, 0
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    bn = o.vertex_groups[0].name; B = A.data.bones[bn]; v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); c = (v.min(0) + v.max(0)) / 2
    h, t = np.array(B.head_local), np.array(B.tail_local); u = np.clip(((c - h) @ (t - h)) / ((t - h) @ (t - h)), 0, 1); d = c - (h + u * (t - h)); s = -1 if bn.endswith("_R") else 1
    if o["part_material"] in ("frame", "frame_dark") and not bn.startswith(("Hand", "Thumb", "Index", "Middle", "Ring", "Little")): layer = "frame"
    elif bn.startswith("Wing") or bn[:5] in ("Thumb", "Index", "Middl", "Ring_", "Littl") or bn.startswith(("Skirt", "Toe", "Neck")): layer = "frame" if o["part_material"] in ("frame", "frame_dark") else "front" if d[1] < 0 else "back"
    else:
        size = np.ptp(v, axis=0); a = d / (size * 0.35 + 0.02); k = int(np.abs(a).argmax()); layer = ("in" if d[0] * s < 0 else "out") if k == 0 else ("front" if d[1] < 0 else "back") if k == 1 else ("top" if d[2] > 0 else "low")
        if abs(c[0]) < 0.02 and k == 0: layer = "front" if d[1] < 0 else "back"
    n = len(o.data.polygons); tris += n; g = o["group"]; counts.setdefault(g, [0, 0]); counts[g][0] += 1; counts[g][1] += n; piece.setdefault((bn, layer), []).append((o, n))
info = []
for (bn, layer), L in piece.items():
    n = len(L); t = sum(x[1] for x in L); L = [x[0] for x in L]
    for o in L: o.modifiers.clear(); o.vertex_groups.clear(); o.parent = None
    bpy.ops.object.select_all(action="DESELECT")
    for o in L: o.select_set(True)
    vl.objects.active = L[0]
    if len(L) > 1: bpy.ops.object.join()
    o = vl.objects.active
    for k in list(o.keys()): del o[k]
    o.name = o.data.name = f"{bn}__{layer}"; v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); c = (v.min(0) + v.max(0)) / 2; m = o.matrix_world.copy(); o.parent = A; o.parent_type = "BONE"; o.parent_bone = bn; vl.update(); o.matrix_world = m
    info.append(dict(name=o.name, bone=bn, layer=layer, parts=n, tris=t, c=[round(float(x), 4) for x in (c[0], c[2], -c[1])]))       # three.js axes: Y up, faces +Z
z = lambda p: [round(float(x), 4) for x in (p[0], p[2], -p[1])]
json.dump(dict(parts=sum(c[0] for c in counts.values()), tris=tris, bones=len(A.data.bones), height=1.82, groups={k: dict(parts=c[0], tris=c[1]) for k, c in sorted(counts.items())}, limits=LIM, joints={b.name: z(b.head_local) for b in A.data.bones}, pieces=info),
          open(T / "phantom.json", "w", newline="\n"), indent=0)
for t in A.animation_data.nla_tracks: t.mute = False
def export(name, fmt, q): bpy.ops.export_scene.gltf(filepath=str(T / name), export_format="GLB", export_image_format=fmt, export_jpeg_quality=q, export_image_quality=q, export_animations=True, export_animation_mode="NLA_TRACKS", export_skins=False, export_def_bones=False, export_optimize_animation_size=True, export_rest_position_armature=True)
export("phantom-film.glb", "JPEG", 94)
for im in bpy.data.images:
    if im.size[0] == 4096: im.scale(2048, 2048)
    elif im.size[0] == 2048: im.scale(1024, 1024)
export("phantom-live.glb", "WEBP", 86); print("TEARDOWN DONE", len(info), "pieces", tris)
