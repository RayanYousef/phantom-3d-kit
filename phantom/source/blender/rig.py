"""Build the armature on the textured model: one bone per rigid part, limits, and IK controls. Saves work/rigged.blend.
rig.py -- unwrapped rigs the model before it is painted, to check poses early."""
import bpy, json, math, pathlib, sys
from mathutils import Vector
ROOT = pathlib.Path(__file__).resolve().parents[2]; S = ROOT / "source"; W = ROOT / "work"
bpy.ops.wm.open_mainfile(filepath=str(W / f"{sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'textured'}.blend"))
J = {k: Vector(v) for k, v in json.loads((S / "joints.json").read_text()).items()}; PB = json.loads((S / "part-bones.json").read_text())
arm = bpy.data.armatures.new("phantom_rig"); A = bpy.data.objects.new("Phantom", arm); bpy.context.collection.objects.link(A)
bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode="EDIT"); E = arm.edit_bones
X, Y, Zv = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

def bone(name, head, tail, parent=None, hinge=X, deform=True):
    """hinge: the axis the bone turns about; it becomes the local X axis."""
    b = E.new(name); b.head = head; b.tail = tail; b.parent = E[parent] if parent else None; b.use_deform = deform
    y = (b.tail - b.head).normalized(); h = (hinge - y * hinge.dot(y)).normalized(); b.align_roll(h.cross(y)); return b
up = lambda p, d: p + Zv * d
bone("Root", Vector((0, 0, 0)), Vector((0, 0.25, 0)), deform=False)
for n, k, nxt, par in (("Pelvis", "pelvis", "spine_01", "Root"), ("Spine_01", "spine_01", "spine_02", "Pelvis"), ("Spine_02", "spine_02", "chest", "Spine_01"),
                       ("Chest", "chest", "neck", "Spine_02"), ("Neck", "neck", "head", "Chest")):
    bone(n, J[k], J[nxt], par)
bone("Head", J["head"], up(J["head"], 0.12), "Neck"); bone("Backpack_Root", J["backpack_root"], up(J["backpack_root"], 0.08), "Chest")
elbow_axis, knee_axis = Vector((0.93, 0, 0.364)), Vector((0.989, 0, 0.147)); fwd = Vector((0.342, -0.94, 0)); side = Vector((0.94, 0.342, 0))
for s, m in (("_L", 1), ("_R", -1)):
    f = lambda v: Vector((v.x * m, v.y, v.z))
    # A mirrored hinge keeps the same bending sign when its axis is mirrored and reversed.
    h = lambda v: Vector((v.x, -v.y * 1, -v.z)) if m < 0 else v
    j = {k: f(v) for k, v in J.items()}
    bone("Clavicle" + s, j["clavicle"], j["shoulder"], "Chest", hinge=Y); bone("Pauldron" + s, j["pauldron"], j["pauldron"] + f(Vector((0.08, 0, 0.0))), "Clavicle" + s, hinge=Y)
    bone("UpperArm" + s, j["shoulder"], j["elbow"], "Clavicle" + s); bone("Forearm" + s, j["elbow"], j["wrist"], "UpperArm" + s, hinge=h(-elbow_axis))
    bone("Hand" + s, j["wrist"], j["wrist"] + f(Vector((0.02, 0, -0.08))), "Forearm" + s, hinge=Y * m)
    for d in ("thumb", "index", "middle", "ring", "little"):
        for i in (1, 2, 3):
            a = j[f"{d}_{i}"]; b = j[f"{d}_{i+1}"] if i < 3 else a + (a - j[f"{d}_2"]) * 0.9
            # Fingers curl towards the palm, which faces the thigh.
            bone(f"{d.title()}_{i}{s}", a, b, f"{d.title()}_{i-1}{s}" if i > 1 else "Hand" + s, hinge=Y * m)
    bone("Thigh" + s, j["hip"], j["knee"], "Pelvis"); bone("Shin" + s, j["knee"], j["ankle"], "Thigh" + s, hinge=h(knee_axis))
    # Hidden helper leg for the foot control. It starts with the knee bent forward, so the solver never folds it backwards.
    bone("MCH_Thigh" + s, j["hip"], j["knee"], "Pelvis", deform=False); bone("MCH_Shin" + s, j["knee"], j["ankle"], "MCH_Thigh" + s, hinge=h(knee_axis), deform=False)
    bone("Foot" + s, j["ankle"], j["toe"], "Shin" + s, hinge=h(side)); bone("Toe" + s, j["toe"], j["toe"] + f(fwd) * 0.2, "Foot" + s, hinge=h(side))
    bone("Wing_Mount" + s, j["wing_mount"], j["wing_hinge"], "Backpack_Root", hinge=Y * m)
    for n, d in (("Upper", (0.25, 0, 0.30)), ("Side", (0.25, 0.03, -0.19)), ("Outer", (0.33, 0.05, -0.60)), ("Inner", (0.08, 0.02, -0.45))):
        bone(f"Wing_{n}{s}", j[f"wing_{n.lower()}"], j[f"wing_{n.lower()}"] + f(Vector(d)) * 0.5, "Wing_Mount" + s, hinge=Y * m)
    # Skirts open outwards for positive angles.
    bone("Skirt_Front" + s, j["skirt_front"], j["skirt_front"] + Vector((0, -0.03, -0.2)), "Pelvis", hinge=-X)
    bone("Skirt_Side" + s, j["skirt_side"], j["skirt_side"] + f(Vector((0.08, 0, -0.25))), "Pelvis", hinge=-Y * m)
    bone("Skirt_Rear" + s, j["skirt_rear"], j["skirt_rear"] + Vector((0, 0.03, -0.2)), "Pelvis", hinge=X)
    # Controls, not part of the exported skeleton.
    bone("CTRL_Hand" + s, j["wrist"], j["wrist"] + Vector((0, -0.12, 0)), "Root", deform=False); bone("CTRL_Foot" + s, j["ankle"], j["ankle"] + Vector((0, -0.15, 0)), "Root", deform=False)
    bone("POLE_Elbow" + s, j["elbow"] + Vector((0, 0.45, 0)), j["elbow"] + Vector((0, 0.52, 0)), "Root", deform=False)
    bone("POLE_Knee" + s, j["knee"] + Vector((0, -0.55, 0)), j["knee"] + Vector((0, -0.62, 0)), "Root", deform=False)
bpy.ops.object.mode_set(mode="POSE")

LIM = {"Forearm": (0, 120), "Shin": (0, 110), "Foot": (-30, 30), "Skirt_Front": (0, 60), "Skirt_Side": (0, 45), "Skirt_Rear": (0, 40),
       "Wing_Upper": (-45, 45), "Wing_Side": (-45, 45), "Wing_Outer": (-45, 45), "Wing_Inner": (-45, 45)}
P = A.pose.bones
for b in P: b.rotation_mode = "XYZ"
P["Pelvis"].rotation_mode = "YXZ"      # roll about the body, then pitch: what a flying machine needs
for k, (lo, hi) in LIM.items():
    for s in ("_L", "_R"):
        c = P[k + s].constraints.new("LIMIT_ROTATION"); c.owner_space = "LOCAL"; c.use_limit_x = c.use_limit_y = c.use_limit_z = True
        c.min_x, c.max_x = math.radians(lo), math.radians(hi); c.min_y = c.max_y = c.min_z = c.max_z = 0
        if k in ("Foot",): c.min_z, c.max_z = math.radians(-20), math.radians(20)

def pole_angle(base, tip, pole):
    """Angle that keeps the rest pose unchanged when the IK switches on."""
    b, t, p = arm.bones[base], arm.bones[tip], arm.bones[pole]; ik = t.tail_local - b.head_local; n = ik.cross(p.head_local - b.head_local)
    proj = n.cross(b.tail_local - b.head_local); x = b.matrix_local.to_3x3().col[0]; a = x.angle(proj)
    return -a if x.cross(proj).angle(b.tail_local - b.head_local) < 1 else a
for s in ("_L", "_R"):
    for ctrl, pole, base, tip, lim in (("CTRL_Hand", "POLE_Elbow", "UpperArm", "Forearm", (0, 120)), ("CTRL_Foot", "POLE_Knee", "MCH_Thigh", "MCH_Shin", (0, 110))):
        c = P[ctrl + s]; c["ik"] = 0.0; c.id_properties_ui("ik").update(min=0.0, max=1.0, description="0 = joint rotation, 1 = follow this control")
        k = P[tip + s].constraints.new("IK"); k.name = "IK"; k.target = A; k.subtarget = ctrl + s; k.pole_target = A; k.pole_subtarget = pole + s; k.chain_count = 2
        k.pole_angle = pole_angle(base + s, tip + s, pole + s); drive = [k]
        if tip == "MCH_Shin":
            P[base + s].rotation_euler.x, P[tip + s].rotation_euler.x = math.radians(-20), math.radians(40); drive = []
            for n in ("Thigh", "Shin"):
                q = P[n + s].constraints.new("COPY_TRANSFORMS"); q.name = "IK"; q.target = A; q.subtarget = "MCH_" + n + s; drive.append(q)
        for q in drive: d = q.driver_add("influence").driver; d.type = "AVERAGE"; v = d.variables.new(); v.targets[0].id = A; v.targets[0].data_path = f'pose.bones["{ctrl + s}"]["ik"]'
        t = P[tip + s]; t.use_ik_limit_x = True; t.ik_min_x, t.ik_max_x = map(math.radians, lim); t.lock_ik_y = t.lock_ik_z = True
bpy.ops.object.mode_set(mode="OBJECT")
for name, sel in (("deform", lambda b: b.use_deform or b.name == "Root"), ("controls", lambda b: b.name.startswith(("CTRL", "POLE"))), ("helpers", lambda b: b.name.startswith("MCH"))):
    g = arm.collections.new(name)
    for b in arm.bones:
        if sel(b): g.assign(b)
for n, bn in PB.items():
    o = bpy.data.objects[n]; o.vertex_groups.clear(); o.vertex_groups.new(name=bn).add(range(len(o.data.vertices)), 1.0, "REPLACE")
    o.parent = A; m = o.modifiers.new("rig", "ARMATURE"); m.object = A
arm.collections["helpers"].is_visible = False; A.show_in_front = True; bpy.ops.wm.save_as_mainfile(filepath=str(W / "rigged.blend")); print("RIG DONE", len(arm.bones))
