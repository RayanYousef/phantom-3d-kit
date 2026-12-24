"""Blender check: in every test pose, no part may cut into a part of another bone, unless source/allowed-contacts.json explains it.
All poses by default; name some after -- to check only those; clips-air checks the flying animations, clips-ground the others.
Contacts are checked twice a second. The floor and sudden jumps are checked on every single frame."""
import bpy, json, pathlib, sys, re, numpy as np
from mathutils.bvhtree import BVHTree
ROOT = pathlib.Path(__file__).resolve().parents[2]; S = ROOT / "source"; sys.path.insert(0, str(S / "blender"))
import poses
F = ROOT / "work" / ("animated.blend" if (ROOT / "work" / "animated.blend").exists() else "rigged.blend")
bpy.ops.wm.open_mainfile(filepath=str(F)); A = next(o for o in bpy.data.objects if o.type == "ARMATURE"); PB = json.loads((S / "part-bones.json").read_text())
if A.animation_data: A.animation_data.action = None
ALLOWED = json.loads((S / "allowed-contacts.json").read_text()) if (S / "allowed-contacts.json").exists() else []
rules = [(re.compile(r["a"]), re.compile(r["b"])) for r in ALLOWED]; assert all(r.get("reason") for r in ALLOWED)
ok = lambda a, b: any((x.search(a) and y.search(b)) or (x.search(b) and y.search(a)) for x, y in rules)
M = [o for o in bpy.data.objects if o.type == "MESH"]
data = {o.name: (np.array([v.co[:] for v in o.data.vertices]), [p.vertices[:] for p in o.data.polygons]) for o in M}
fails = 0; seen = {}; only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(poses.POSES)
FRAMES = {f"{a.name}@{f}": (a, f) for a in bpy.data.actions for f in range(1, int(a.frame_range[1]) + 1, 12)}     # moving clips, twice a second
if "--" not in sys.argv: only += list(FRAMES)
k = [n for n in only if n.startswith("clips")]
if k: only = [n for n in FRAMES if n.startswith("fl")] if k[0] == "clips-air" else [n for n in FRAMES if not n.startswith("fl")]; k = None
if k is None: assert only, "no animations yet"
def pose_all(act, f):
    A.animation_data.action = act
    if A.animation_data.action_slot is None: A.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(f)
by_bone = {}
for n, (v, _) in data.items(): by_bone.setdefault(PB[n], []).append(v)
by_bone = {b: np.concatenate(v) for b, v in by_bone.items()}; wrong = []
for act in {FRAMES[n][0].name: FRAMES[n][0] for n in only if n in FRAMES}.values():
    last, step, lows = None, 0, []
    for f in range(1, int(act.frame_range[1]) + 1):
        pose_all(act, f); low = 9
        for b, v in by_bone.items():
            m = np.array(A.pose.bones[b].matrix @ A.data.bones[b].matrix_local.inverted()); low = min(low, float((v @ m[2, :3]).min() + m[2, 3]))
        at = np.array(A.pose.bones["Pelvis"].head); move = 0 if last is None else float(np.linalg.norm(at - last)); last = at; step = max(step, move); lows.append(low)
        if low < -0.003 or (low > 0.003 and not act.name.startswith("fl")): wrong.append((act.name, f, "floor", round(low, 4)))
        if move > 0.08: wrong.append((act.name, f, "jump", round(move, 4)))
    print(act.name, "every frame: lowest", round(min(lows) * 1000, 1), "mm, largest step", round(step * 1000, 1), "mm")
assert not wrong, ("floor or jump", len(wrong), wrong[:12])
for name in only:
    if name in FRAMES:
        pose_all(*FRAMES[name])
    else:
        if A.animation_data: A.animation_data.action = None
        poses.apply(A, poses.POSES[name])
    bpy.context.view_layer.update()
    T, box = {}, {}
    for n, (v, f) in data.items():
        m = np.array(A.pose.bones[PB[n]].matrix @ A.data.bones[PB[n]].matrix_local.inverted()); w = v @ m[:3, :3].T + m[:3, 3]
        c = w.mean(0); w = c + (w - c) * (1 - 0.0012 / max(0.004, np.abs(w - c).max()))     # ignore touching surfaces
        T[n] = BVHTree.FromPolygons(w.tolist(), f); box[n] = (w.min(0), w.max(0))
    low = min(box[n][0][2] for n in box)
    air = name in ("hover", "boost") or name.startswith("fl")      # flying poses and clips may leave the floor, never sink into it
    assert low > -0.003 and (air or low < 0.003), (name, "lowest point is off the floor by", round(float(low), 4))
    names = list(T); lo = np.array([box[n][0] for n in names]); hi = np.array([box[n][1] for n in names]); bad = []
    for i, a in enumerate(names):
        for k in np.nonzero(((lo[i] <= hi) & (hi[i] >= lo)).all(1))[0]:
            b = names[k]
            if k <= i or PB[a] == PB[b] or ok(a, b): continue
            if T[a].overlap(T[b]): bad.append((a, b))
    print(name, "unexplained contacts:", len(bad));
    by = {}
    for a, b in bad: by.setdefault(tuple(sorted((PB[a], PB[b]))), []).append(f"{a}~{b}")
    for k, v in sorted(by.items(), key=lambda t: -len(t[1])): print("   ", *k, len(v), " ".join(v[:5]))
    fails += len(bad); seen[name] = bad
(ROOT / "work" / ("contacts-" + only[0].split("@")[0] + ".json")).write_text(json.dumps(seen, indent=0))
assert fails == 0, fails
print("POSES PASS")
