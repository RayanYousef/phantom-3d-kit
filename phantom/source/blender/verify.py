"""Open the .glb and the .fbx alone in an empty scene, from a folder with nothing else in it, and check them. Name one after -- to check only that one."""
import bpy, pathlib, re, shutil, sys, tempfile, json
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]; PB = json.loads((ROOT / "source" / "part-bones.json").read_text()); J = ROOT
for ext in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ("glb", "fbx"):
    bpy.ops.wm.read_factory_settings(use_empty=True); T = pathlib.Path(tempfile.mkdtemp()); f = T / f"phantom.{ext}"; shutil.copy(ROOT / f.name, f)
    (bpy.ops.import_scene.gltf if ext == "glb" else bpy.ops.import_scene.fbx)(filepath=str(f))
    A = next(o for o in bpy.data.objects if o.type == "ARMATURE"); M = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
    if A.animation_data:
        acts = {a.name for a in bpy.data.actions}; A.animation_data.action = None
        for t in A.animation_data.nla_tracks: t.mute = True
    for b in A.pose.bones: b.matrix_basis.identity()
    bpy.context.view_layer.update()
    def co(o):
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", a)
        X = np.array(e.matrix_world); return a.reshape(-1, 3) @ X[:3, :3].T + X[:3, 3]
    Z = np.concatenate([co(o) for o in M]); lo, hi = Z.min(0), Z.max(0); print(ext, "size", (hi - lo).round(4), "low", lo.round(4))
    assert abs(hi[2] - lo[2] - 1.82) < 0.01 and abs(lo[2]) < 0.003, (lo, hi)
    assert Z[:, 1].min() < -0.2, "faces -Y"
    assert len(M) == len(PB), len(M); have = {b.name for b in A.data.bones}; assert set(PB.values()) | {"Root"} <= have, set(PB.values()) - have
    assert not [b for b in have if b.startswith(("CTRL", "POLE", "MCH"))]
    mats = {m.name.split(".")[0] for o in M for m in o.data.materials}; assert mats == {"phantom_torso", "phantom_arms", "phantom_legs", "phantom_wings", "cyan_glow"}, mats
    im = [i for i in bpy.data.images if i.size[0] > 0 and i.name != "Render Result"]; big = [i for i in im if tuple(i.size) == (4096, 4096)]
    print(ext, "images", [(i.name, tuple(i.size)) for i in im]); assert len(big) == 8 and all(i.has_data or len(i.pixels) for i in im)
    for want in ("idle", "wing_flare", "showcase", "fly_idle", "fly_boost", "flight"):
        act = next((a for a in bpy.data.actions if re.search(rf"(^|[|_ ]){want}(_Phantom)?(\.\d+)?$", a.name)), None); assert act, (want, acts)
        for t in A.animation_data.nla_tracks: t.mute = True
        A.animation_data.action = act
        if hasattr(A.animation_data, "action_slot") and A.animation_data.action_slot is None and act.slots: A.animation_data.action_slot = act.slots[0]
        s, e = act.frame_range; P = []
        for k in (s, s + (e - s) * 0.42, e):
            bpy.context.scene.frame_set(int(round(k))); P.append(np.array([list(b.matrix.translation) for b in A.pose.bones]) * A.matrix_world.to_scale()[0])
        move = np.abs(P[1] - P[0]).max(); loop = np.abs(P[2] - P[0]).max(); print(ext, want, "frames", s, e, "moves", round(float(move), 4), "loop gap", round(float(loop), 6))
        assert move > 0.004 and loop < 1e-3
    shutil.rmtree(T)
print("VERIFY PASS")
