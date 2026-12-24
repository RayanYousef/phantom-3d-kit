"""Step 1 of the textures: import the Sculta model, make UVs, share them between left and right.
blender --background --factory-startup --python-exit-code 3 --python unwrap.py"""
import bpy, sys, pathlib, time
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]; W = ROOT / "work"
WING = ("upper_", "wing_", "side_blade", "outer_", "inner_", "rib", "hinge_")
GLOW = ("cyan_glow", "cyan_core")
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(W / "model.glb"))
objs = {o.name: o for o in bpy.data.objects if o.type == "MESH"}

def arrays(me):
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v)
    l = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", l)
    n = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get("vector", n)
    return v.reshape(-1, 3), l, n.reshape(-1, 3)

# Bake every transform into the mesh, so each part is in world space.
for o in objs.values():
    if o.data.users > 1: o.data = o.data.copy()
    M = o.matrix_world.copy(); me = o.data; v, l, n = arrays(me)
    A = np.array(M); v = v @ A[:3, :3].T + A[:3, 3]; n = n @ np.linalg.inv(A[:3, :3]); n /= np.linalg.norm(n, axis=1)[:, None]
    mat = me.materials[0]; assert len(me.polygons) * 3 == len(l), o.name
    t = l.reshape(-1, 3); nn = n.reshape(-1, 3, 3)
    if np.linalg.det(A[:3, :3]) < 0: t = t[:, ::-1]; nn = nn[:, ::-1]
    new = bpy.data.meshes.new(o.name); new.from_pydata(v.tolist(), [], t.tolist()); new.materials.append(mat)
    new.polygons.foreach_set("use_smooth", [True] * len(t)); new.normals_split_custom_set(nn.reshape(-1, 3).tolist())
    g = o.parent.name if o.parent else ""
    o.data = new; o["group"] = g; o["part_material"] = mat.name
for o in objs.values():
    o.parent = None; o.matrix_world.identity()
for e in [e for e in bpy.data.objects if e.type == "EMPTY"]: bpy.data.objects.remove(e)

def setname(o):
    g = o["group"]
    if o["part_material"] in GLOW: return "glow"
    if o.name.startswith(WING): return "wings"
    return "legs" if g[:2] in ("07", "08") else "arms" if g[:2] in ("03", "04", "06") else "torso"
unique = [o for o in objs.values() if not o.name.endswith("_R")]

# How open each triangle is: faces buried in other parts get very little texture, so the visible ones get more.
from mathutils import Vector
from mathutils.bvhtree import BVHTree
V, F = [], []; k = 0
for o in objs.values():
    v, l, n = arrays(o.data); V.append(v); F.append(l.reshape(-1, 3) + k); k += len(v)
tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
rng = np.random.default_rng(1); D = rng.standard_normal((400, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
def openness(o):
    v, l, _ = arrays(o.data); t = v[l].reshape(-1, 3, 3); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; out = np.zeros(len(t), bool)
    for a in range(len(t)):
        h = D[D @ n[a] > 0.12]
        for w in ((1/3, 1/3, 1/3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8)):
            p = Vector(w @ t[a] + n[a] * 0.0004)
            if any(tree.ray_cast(p, Vector(d), 0.03)[0] is None for d in h[(a * 7) % 20::9][:14]): out[a] = True; break
    return out
def islands(l, u):
    """Island number of every triangle: triangles are joined where they share an edge in the UV map."""
    c = np.round(u * 1e5).astype(np.int64); key = {}; par = list(range(len(l) // 3))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for t in range(len(par)):
        for i in range(3):
            a, b = 3 * t + i, 3 * t + (i + 1) % 3; e = tuple(sorted(((l[a], c[a, 0], c[a, 1]), (l[b], c[b, 0], c[b, 1]))))
            if e in key: par[find(t)] = find(key[e])
            else: key[e] = t
    return np.array([find(t) for t in range(len(par))])
DETAIL = {"01": 1.55, "02": 1.3, "05": 0.8, "03": 1.1}
hidden = total = 0
for s, margin in (("torso", 0.0011), ("arms", 0.0011), ("legs", 0.0011), ("wings", 0.0013), ("glow", 0.006)):
    bpy.ops.object.select_all(action="DESELECT"); sel = [o for o in unique if setname(o) == s]
    for o in sel: o.data.uv_layers.new(name="UVMap"); o.select_set(True); o["set"] = s
    bpy.context.view_layer.objects.active = sel[0]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.05, island_margin=0, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    for o in sel:
        v, l, _ = arrays(o.data); uv = o.data.uv_layers.active.data; u = np.empty(len(l) * 2); uv.foreach_get("uv", u); u = u.reshape(-1, 2); op = openness(o); isl = islands(l, u); t = v[l].reshape(-1, 3, 3)
        ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        for k in np.unique(isl):
            m = isl == k; q = np.repeat(m, 3); total += ar[m].sum()
            f = DETAIL.get(o["group"][:2], 1.0) if op[m].any() else 0.12; hidden += 0 if op[m].any() else ar[m].sum()
            u[q] = (u[q] - u[q].mean(0)) * f + u[q].mean(0)
        uv.foreach_set("uv", u.ravel())
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=margin, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT"); print("uv", s, len(sel), round(time.time() - t0, 1), flush=True)
print("hidden share", round(hidden / total, 3))

# The right side is a true mirror of the left, with the same UVs.
for o in unique:
    if not o.name.endswith("_L"): continue
    r = objs[o.name[:-2] + "_R"]; v, l, n = arrays(o.data); v = v * [-1, 1, 1]; n = n * [-1, 1, 1]
    u = np.empty(len(l) * 2); o.data.uv_layers.active.data.foreach_get("uv", u); u = u.reshape(-1, 3, 2)[:, ::-1]
    new = bpy.data.meshes.new(r.name); new.from_pydata(v.tolist(), [], l.reshape(-1, 3)[:, ::-1].tolist())
    new.materials.append(o.data.materials[0]); new.uv_layers.new(name="UVMap").data.foreach_set("uv", u.ravel())
    new.polygons.foreach_set("use_smooth", [True] * (len(l) // 3)); new.normals_split_custom_set(n.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3).tolist())
    r.data = new; r["set"] = o["set"]
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=str(W / "unwrapped.blend"))

# Triangles for the painter.
out = {}; names = []
P, N, U, I = [], [], [], []
for i, o in enumerate(objs.values()):
    v, l, n = arrays(o.data); u = np.empty(len(l) * 2); o.data.uv_layers.active.data.foreach_get("uv", u)
    P.append(v[l].reshape(-1, 3, 3)); N.append(n.reshape(-1, 3, 3)); U.append(u.reshape(-1, 3, 2)); I.append(np.full(len(l) // 3, i)); names.append((o.name, o["set"], o["part_material"]))
np.savez(W / "tris.npz", P=np.concatenate(P).astype(np.float32), N=np.concatenate(N).astype(np.float32), U=np.concatenate(U).astype(np.float32), I=np.concatenate(I), names=np.array(names))

print("UNWRAP DONE", round(time.time() - t0, 1))
