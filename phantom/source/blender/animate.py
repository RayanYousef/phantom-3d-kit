"""Add the idle (4 s loop) and wing_flare (2 s) actions, 24 frames per second. Saves work/animated.blend."""
import bpy, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import poses
ROOT = pathlib.Path(__file__).resolve().parents[2]; W = ROOT / "work"
bpy.ops.wm.open_mainfile(filepath=str(W / "rigged.blend")); A = next(o for o in bpy.data.objects if o.type == "ARMATURE")
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = 97
BONES = [b.name for b in A.pose.bones if b.bone.use_deform or b.name == "Root"]

def clip(name, keys, length):
    """keys: frame -> pose. Every bone is keyed on every key frame, so the clips never mix."""
    act = bpy.data.actions.new(name); act.use_fake_user = True; A.animation_data_create().action = act
    for f, p in keys.items():
        poses.apply(A, p)
        for n in BONES: A.pose.bones[n].keyframe_insert("rotation_euler", frame=f)
        A.pose.bones["Pelvis"].keyframe_insert("location", frame=f)
    act.use_frame_range = True; act.frame_start, act.frame_end = 1, length; return act

breathe = {"Chest": -1.2, "Spine_02": -0.6, "Head": 1.6, "Clavicle": 0.8, "UpperArm": (-1.5, 0, 0), "Forearm": 5, "Wing_Upper": 2.0, "Wing_Outer": -3.0, "Wing_Side": -3.5, "Wing_Inner": -1.5,
           "Index_1": 6, "Middle_1": 7, "Ring_1": 8, "Little_1": 9, "Thumb_2": 4}
part = lambda k: {n: (tuple(x * k for x in v) if isinstance(v, tuple) else v * k) for n, v in breathe.items()}
look = lambda k, y: {**part(k), "Head": (1.6 * k, y, 0)}
idle = clip("idle", {1: {}, 25: look(0.55, 3.0), 49: look(1.0, 0.0), 73: look(0.55, -3.0), 97: {}}, 97)
fold, flare = poses.POSES["wings_folded"], poses.POSES["wings_flared"]
soft = {k: v * 0.9 for k, v in flare.items()}
wing = clip("wing_flare", {1: {}, 11: {**{k: v * 0.55 for k, v in fold.items()}, "Chest": 2}, 21: {**flare, "Chest": -3, "Head": -3}, 25: {**soft, "Chest": -2.5, "Head": -2}, 35: {**flare, "Chest": -2.5, "Head": -2}, 49: {}}, 49)

# Showcase, 10 s: wake up, spread the wings, sink into a stance, clench a fist and raise the arm, then settle back. It loops.
from mathutils import Vector
def plant(p):
    """Move the pelvis so the feet stay where they stand. The last clip is detached first, or Blender would measure that clip's pose instead."""
    if A.animation_data: A.animation_data.action = None
    poses.apply(A, {k: v for k, v in p.items() if k != "Pelvis_loc"}); bpy.context.view_layer.update()
    d = sum(((A.pose.bones["Foot" + s].head - A.data.bones["Foot" + s].head_local) for s in ("_L", "_R")), Vector()) / 2; return {**p, "Pelvis_loc": (0, -d.y, -d.z)}
crouch = lambda k: {"Thigh": -27.5 * k, "Shin": 39 * k, "Foot": (-11.5 * k, 0, 0), "Skirt_Front": 22 * k, "Skirt_Side": 6 * k, "Skirt_Rear": 3 * k, "Spine_01": 5 * k}
scale = lambda p, k: {n: (tuple(x * k for x in v) if isinstance(v, tuple) else v * k) for n, v in p.items()}
grip = lambda s, k: scale(poses.fist(s), k)
raised = {n: v for n, v in poses.POSES["wave"].items() if n.startswith(("Upper", "Paul", "Wing_Mount", "Forearm"))}
sleep = {"Head": (1.5, 0, 0), "Chest": 1.5, "Forearm": 6, "Wing_Outer": 7, "Wing_Side": 14, "Wing_Upper": 3}
stance = {**crouch(1), "UpperArm": -8, "Pauldron_L": (0, -4, 0), "Pauldron_R": (0, 4, 0), "Forearm": 52, **grip("", 1)}
show = clip("showcase", {f: plant(p) for f, p in {
    1: sleep, 14: sleep, 30: {"Head": (-3, 0, 0), "Chest": -1.5, "Forearm": 8, "Wing_Outer": 4, "Wing_Side": 6, "Wing_Upper": 3},
    48: {**flare, "Head": (-2, 0, 0), "Chest": -2, "Forearm": 18, **grip("", 0.25)}, 62: {**scale(flare, 0.92), "Head": (0, 3, 0), "Forearm": 16, **grip("", 0.2)},
    86: {**stance, **scale(flare, 0.85), "Head": (2, 0, 0)}, 104: {**stance, **scale(flare, 0.88), "Head": (1, -3, 0)},
    130: {**crouch(0.35), **scale(flare, 0.95), **grip("_R", 0.9), "Forearm_R": 40, **raised, **grip("_L", 1), "Head": (-2, 3, 0)},
    168: {**crouch(0.30), **scale(flare, 1.0), **grip("_R", 0.9), "Forearm_R": 42, **raised, "Forearm_L": 86, **grip("_L", 1), "Head": (-3, 3, 0)},
    204: {"Head": (0, 0, 0), "Chest": -1, "Forearm": 14, **scale(flare, 0.35), **grip("", 0.2)}, 228: sleep, 241: sleep}.items()}, 241)

# ---------- flying: a looping hover, a looping boost, and one flight that goes from the ground through both and back
hover, boost = poses.POSES["hover"], poses.POSES["boost"]
def vary(p, z=0.0, **add):
    """A pose with a height offset and small additions on top."""
    q = {k: v for k, v in p.items()}; x, y, h = q.get("Pelvis_loc", (0, 0, 0)); q["Pelvis_loc"] = (x, y, h + z)
    for k, v in add.items():
        o = q.get(k, q.get(k[:-2], 0)); o = o if isinstance(o, tuple) else (o, 0, 0); v = v if isinstance(v, tuple) else (v, 0, 0); q[k] = tuple(a + b for a, b in zip(o, v))
    return q
drift = lambda k, z, y: vary(hover, z, Pelvis=(2 * k, 0, 1.5 * y), Head=(0, 2.5 * y, 0), Thigh_L=3 * k, Shin_L=4 * k, Thigh_R=-3 * k, Shin_R=3 * k, Forearm_L=5 * k, Forearm_R=-4 * k, Wing_Upper_L=2 * k, Wing_Upper_R=2 * k, Wing_Outer_L=-5 * k, Wing_Outer_R=-5 * k, Wing_Side_L=-5 * k, Wing_Side_R=-5 * k)
fly_idle = clip("fly_idle", {1: hover, 25: drift(0.5, 0.022, 1), 49: drift(1, 0.0, 0), 73: drift(0.5, -0.022, -1), 97: hover}, 97)
rush = lambda k, y: vary(boost, 0.012 * k, Pelvis=(1.5 * k, 3 * y, 0), Shin_L=3 * k, Shin_R=-4 * k, Wing_Outer_L=-1.5 * abs(k), Wing_Outer_R=-1.5 * abs(k), Wing_Upper_L=1.5 * k, Wing_Upper_R=1.5 * k)
fly_boost = clip("fly_boost", {1: boost, 13: rush(0.8, 1), 25: rush(0, 0), 37: rush(-0.8, -1), 49: boost}, 49)
ready = plant({**crouch(1), "UpperArm": -8, "Forearm": 30, "Head": (1, 0, 0), "Chest": 3, **scale(fold, 0.4)})
def spin(p, roll, **add): x = p["Pelvis"]; return vary({**p, "Pelvis": (x, 0, 0)}, 0, Pelvis=(0, roll, 0), **add)
flight = clip("flight", {1: {}, 14: plant(scale(ready, 0.55)), 28: ready, 38: {**vary(hover, -0.20), "Pelvis": 2, "Thigh_L": -8, "Thigh_R": 0, "Shin_L": 14, "Shin_R": 8, "Foot_L": 12, "Foot_R": 12, "Skirt_Front_L": 9, "Forearm": 16},
    60: hover, 84: drift(0.7, 0.02, 1), 108: drift(0.9, 0.0, -1), 126: vary(hover, -0.02, Pelvis=-10, Chest=-1), 150: boost, 172: spin(boost, -30), 194: spin(boost, 0), 206: spin(boost, 90), 217: spin(boost, 180), 228: spin(boost, 270), 240: spin(boost, 360), 258: spin(boost, 390), 278: spin(boost, 360),
    300: {**vary(hover, 0.02), "Pelvis": (-12, 360, 0), "Wing_Upper": 12, "Wing_Side": -33, "Wing_Outer": -32}, 322: spin(hover, 360), 344: spin(drift(0.7, -0.03, 0) | {"Pelvis": 10}, 360),
    364: {**vary(hover, -0.24), "Pelvis": (3, 360, 0), "Thigh_L": -14, "Thigh_R": -8, "Shin_L": 24, "Shin_R": 20, "Foot_L": 6, "Foot_R": 6, "Skirt_Front_L": 13}, 374: {**ready, "Pelvis": (0, 360, 0)}, 397: {"Pelvis": (0, 360, 0)}}, 397)

# Between key poses the legs move on curves, so the pelvis is corrected on every second frame while the feet are down.
def hold(act, spans):
    A.animation_data.action = act; A.animation_data.action_slot = act.slots[0]; B = A.pose.bones["Pelvis"]; M = B.bone.matrix_local.to_3x3(); fix = {}
    for f in sorted({f for lo, hi in spans for f in (*range(lo, hi + 1, 2), hi)}):
        sc.frame_set(f); d = sum(((A.pose.bones["Foot" + s].head - A.data.bones["Foot" + s].head_local) for s in ("_L", "_R")), Vector()) / 2; fix[f] = M.inverted() @ (M @ B.location - Vector((0, d.y, d.z)))
    for f, v in fix.items(): B.location = v; B.keyframe_insert("location", frame=f)
hold(show, [(1, 241)]); hold(flight, [(1, 28), (374, 397)])
A.animation_data.action = None; poses.apply(A, {})
for act in (idle, wing, show, fly_idle, fly_boost, flight):
    t = A.animation_data.nla_tracks.new(); t.name = act.name; s = t.strips.new(act.name, 1, act); s.name = act.name; t.mute = True
bpy.ops.wm.save_as_mainfile(filepath=str(W / "animated.blend")); print("ANIMATE DONE")
