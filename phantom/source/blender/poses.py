"""Test poses, in degrees about each bone's local axes. Names without a side apply to both sides."""
def fist(s=""):
    p = {}
    for d in ("Index", "Middle", "Ring", "Little"): p.update({f"{d}_1{s}": 62, f"{d}_2{s}": 70, f"{d}_3{s}": 42})
    p.update({f"Thumb_1{s}": (0, 0, 18), f"Thumb_2{s}": 25, f"Thumb_3{s}": 35}); return p
POSES = {
    "neutral": {},
    "wave": {"UpperArm_L": (-61.4, -66.7, 7.7), "Pauldron_L": -14, "Wing_Mount_L": (0, 0, -20), "Forearm_L": 82, "Hand_L": (-12, 0, 0), "Head": (0, 3, 0), "Index_1_L": -22, "Middle_1_L": -20, "Ring_1_L": -20, "Little_1_L": -20,
             "Index_2_L": -10, "Middle_2_L": -14, "Ring_2_L": -18, "Little_2_L": -22},
    "fist": {**fist(), "Forearm": 55},
    "knee_bend": {"Pelvis_loc": (0, 0.2309, -0.2122), "Thigh": -78, "Shin": 90, "Foot": (-12, 0, 0), "Skirt_Front": 60, "Skirt_Side": 12, "Skirt_Rear": 6, "Spine_01": 8, "Chest": 5, "Forearm": 45,
                  "UpperArm": -10, "Pauldron_L": (0, -5, 0), "Pauldron_R": (0, 5, 0)},
    "walk": {"Thigh_L": -28, "Shin_L": 18, "Foot_L": 8, "Thigh_R": 18, "Shin_R": 24, "Foot_R": -12, "Toe_R": 0, "Skirt_Front_L": 26, "Skirt_Rear_R": 16, "Skirt_Front_R": 4, "Skirt_Side": 8,
             "UpperArm_L": 3, "UpperArm_R": -16, "Forearm_L": 20, "Forearm_R": 36, "Pelvis_loc": (0, 0, -0.0146), "Wing_Mount_L": (0, 3, 0), "Wing_Mount_R": (0, -3, 0)},
    "wings_folded": {"Wing_Upper": 4, "Wing_Side": 24, "Wing_Outer": 9, "Wing_Inner": 0},
    "wings_flared": {"Wing_Upper": 12, "Wing_Side": -34, "Wing_Outer": -32, "Wing_Inner": -4},
    "hover": {"Pelvis_loc": (0, 0, 0.42), "Pelvis": 9, "Chest": -3, "Head": (-1.5, 0, 0), "Thigh_L": -30, "Shin_L": 48, "Foot_L": (24, 0, 0), "Thigh_R": -6, "Shin_R": 26, "Foot_R": (28, 0, 0), "Skirt_Front_L": 27, "Skirt_Front_R": 9, "Skirt_Side": 12, "Skirt_Rear": 8,
              "UpperArm_L": (-7, 0, -13), "UpperArm_R": (-7, 0, 13), "Forearm": 34, "Wing_Upper": 9, "Wing_Side": -24, "Wing_Outer": -24, "Wing_Inner": -12},
    "boost": {"Pelvis_loc": (0, 0, 0.55), "Pelvis": 60, "Chest": -8, "Spine_01": -6, "Head": (-3, 0, 0), "Thigh_L": 4, "Shin_L": 12, "Foot_L": (30, 0, 0), "Thigh_R": -4, "Shin_R": 20, "Foot_R": (30, 0, 0), "Skirt_Front": 6, "Skirt_Side": 6, "Skirt_Rear": 8,
              "UpperArm_L": (3, 0, -17), "UpperArm_R": (3, 0, 17), "Forearm": 12, **fist(), "Wing_Mount_L": (0, 0, -16), "Wing_Mount_R": (0, 0, 16), "Wing_Upper": 14, "Wing_Side": -31, "Wing_Outer": -30, "Wing_Inner": -26},
}
def apply(A, pose):
    import math
    from mathutils import Vector
    for b in A.pose.bones:
        if not b.name.startswith("MCH"): b.rotation_euler = (0, 0, 0); b.location = (0, 0, 0)
    for k, v in pose.items():
        if k == "Pelvis_loc":
            b = A.pose.bones["Pelvis"]; b.location = b.bone.matrix_local.to_3x3().inverted() @ Vector(v); continue
        for n in ((k,) if k in A.pose.bones else (k + "_L", k + "_R")):
            A.pose.bones[n].rotation_euler = [math.radians(x) for x in (v if isinstance(v, tuple) else (v, 0, 0))]
