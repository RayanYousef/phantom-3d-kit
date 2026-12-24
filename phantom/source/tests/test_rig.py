"""Blender check of work/rigged.blend."""
import bpy, json, math, pathlib, numpy as np
from mathutils import Vector
ROOT = pathlib.Path(__file__).resolve().parents[2]; S = ROOT / "source"
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "work" / "rigged.blend"))
PB = json.loads((S / "part-bones.json").read_text()); J = json.loads((S / "joints.json").read_text())
A = next(o for o in bpy.data.objects if o.type == "ARMATURE"); B = A.data.bones
M = [o for o in bpy.data.objects if o.type == "MESH"]

def test_every_part_has_one_bone():
    assert {o.name for o in M} == set(PB), ({o.name for o in M} ^ set(PB))
    for o in M:
        assert [g.name for g in o.vertex_groups] == [PB[o.name]], o.name
        assert all(len(v.groups) == 1 and abs(v.groups[0].weight - 1) < 1e-6 for v in o.data.vertices), o.name
        assert any(m.type == "ARMATURE" and m.object == A for m in o.modifiers), o.name

SPEC = {"Pelvis": "Root", "Spine_01": "Pelvis", "Spine_02": "Spine_01", "Chest": "Spine_02", "Neck": "Chest", "Head": "Neck", "Backpack_Root": "Chest"}
SIDE = {"Clavicle": "Chest", "UpperArm": "Clavicle*", "Forearm": "UpperArm*", "Hand": "Forearm*", "Thigh": "Pelvis", "Shin": "Thigh*", "Foot": "Shin*", "Toe": "Foot*",
        "Wing_Mount": "Backpack_Root", "Wing_Upper": "Wing_Mount*", "Wing_Side": "Wing_Mount*", "Wing_Outer": "Wing_Mount*", "Wing_Inner": "Wing_Mount*", "Pauldron": "Clavicle*",
        "Skirt_Front": "Pelvis", "Skirt_Side": "Pelvis", "Skirt_Rear": "Pelvis"}
for d in ("Thumb", "Index", "Middle", "Ring", "Little"): SIDE.update({f"{d}_1": "Hand*", f"{d}_2": f"{d}_1*", f"{d}_3": f"{d}_2*"})
def test_bones_match_spec():
    want = {"Root": None, **SPEC}
    for k, p in SIDE.items():
        for s in ("_L", "_R"): want[k + s] = p.replace("*", s)
    have = {b.name: (b.parent.name if b.parent else None) for b in B if b.use_deform or b.name == "Root"}
    assert have == want, {k: (have.get(k), want.get(k)) for k in have.keys() | want.keys() if have.get(k) != want.get(k)}

KEY = {"UpperArm": "shoulder", "Forearm": "elbow", "Hand": "wrist", "Thigh": "hip", "Shin": "knee", "Foot": "ankle"}
def test_pivots():
    n = 0
    for b in B:
        if not b.use_deform: continue
        base, s = (b.name[:-2], b.name[-1]) if b.name[-2:] in ("_L", "_R") else (b.name, "")
        j = J.get(KEY.get(base, base.lower())); assert j, b.name
        assert (Vector((-j[0] if s == "R" else j[0], j[1], j[2])) - b.head_local).length < 0.001, b.name; n += 1
    assert n >= 60, n

def points(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); a = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def test_parts_stay_rigid():
    rest = {o.name: points(o) for o in M}; edges = {o.name: np.array([e.vertices[:] for e in o.data.edges]) for o in M}
    for n in ("Forearm_L", "Shin_L", "Wing_Outer_L", "UpperArm_L"):
        A.pose.bones[n].rotation_mode = "XYZ"; A.pose.bones[n].rotation_euler = (math.radians(90 if n == "Forearm_L" else 35), 0, 0)
    bpy.context.view_layer.update(); moved = 0
    for o in M:
        p, q, e = points(o), rest[o.name], edges[o.name]; moved += np.abs(p - q).max() > 0.01
        assert np.abs(np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1) - np.linalg.norm(q[e[:, 0]] - q[e[:, 1]], axis=1)).max() < 1e-5, o.name
    assert moved > 60, moved
    for b in A.pose.bones:
        if not b.name.startswith("MCH"): b.rotation_euler = (0, 0, 0)

LIM = {"Forearm": (0, 120), "Shin": (0, 110), "Foot": (-30, 30), "Skirt_Front": (0, 60), "Skirt_Side": (0, 45), "Skirt_Rear": (0, 40),
       "Wing_Upper": (-45, 45), "Wing_Side": (-45, 45), "Wing_Outer": (-45, 45), "Wing_Inner": (-45, 45)}
def test_limits():
    for k, (lo, hi) in LIM.items():
        for s in ("_L", "_R"):
            c = [c for c in A.pose.bones[k + s].constraints if c.type == "LIMIT_ROTATION"]; assert c and c[0].use_limit_x, k
            assert abs(math.degrees(c[0].min_x) - lo) < 0.01 and abs(math.degrees(c[0].max_x) - hi) < 0.01, k

def solve(ctrl, move):
    """Switch a control on, move it by a world offset, and return how far the limb ends from it."""
    c = A.pose.bones[ctrl]; assert not c.bone.use_deform; c["ik"] = 1.0
    c.location = c.bone.matrix_local.to_3x3().inverted() @ Vector(move); A.update_tag(); bpy.context.view_layer.update(); bpy.context.view_layer.update()
    return (A.pose.bones[("Hand" if "Hand" in ctrl else "Foot") + ctrl[-2:]].head - c.head).length
def release(ctrl): c = A.pose.bones[ctrl]; c.location = (0, 0, 0); c["ik"] = 0.0; A.update_tag(); bpy.context.view_layer.update()

def test_ik_reaches_the_control():
    for s in ("_L", "_R"):
        for m in ((0, 0, 0.03), (0, -0.1, 0.1), (0, -0.15, 0.25), (0, 0.12, 0.12)):
            e = solve("CTRL_Foot" + s, m); hip, knee, ankle = (A.pose.bones[n + s].head for n in ("Thigh", "Shin", "Foot"))
            t = (knee - hip).dot(ankle - hip) / (ankle - hip).length_squared
            assert e < 0.003, (s, m, e); assert (hip.lerp(ankle, t) - knee).y > 0.02, ("knee bends the wrong way", s, m)
        release("CTRL_Foot" + s)
        for m in ((0, -0.12, 0.12), (0, -0.2, 0.2), (0, -0.1, 0.05)): e = solve("CTRL_Hand" + s, m); assert e < 0.003, ("hand", s, m, e)
        release("CTRL_Hand" + s)
    for b in A.pose.bones:
        if b.name in ("Thigh_L", "Shin_L", "Foot_R"): assert (b.head - b.bone.head_local).length < 1e-5, "controls off must leave the rest pose alone"

for k, f in list(globals().items()):
    if k.startswith("test_"): f(); print("ok", k)
print("RIG PASS")
