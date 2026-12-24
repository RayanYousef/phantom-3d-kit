import sys, pathlib, json, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "source" / "tools"))
import glb
P = glb.load()
A = np.concatenate([p["tri"].reshape(-1, 3) for p in P.values()])
lo, hi = A.min(0), A.max(0)
GROUPS = {"01_Head_VFin", "02_Torso_CoreReactor", "03_Arms_Shoulders", "04_Thruster_Wing_Backpack",
          "05_Inner_Skeletal_Frame", "06_Waist_Skirt_Armor", "07_Thighs_Knee_Joints", "08_LowerLegs_Ankle_Feet"}

def test_height(): assert abs(hi[2] - lo[2] - 1.82) < 0.01 and abs(lo[2]) < 0.002, (lo, hi)
def test_width(): assert abs(hi[0] - lo[0] - 1.59) < 0.04, hi[0] - lo[0]
def test_groups(): assert {p["group"] for p in P.values()} == GROUPS
def test_pairs():
    for n, p in P.items():
        if n.endswith("_L"):
            q = P[n[:-2] + "_R"]
            assert abs(glb.volume(p["tri"]) - glb.volume(q["tri"])) < 1e-9 + 1e-3 * abs(glb.volume(p["tri"])), n
            a, b = p["tri"].reshape(-1, 3), q["tri"].reshape(-1, 3)
            assert np.allclose(a.min(0) * [1, 1, 1], [-b[:, 0].max(), *b.min(0)[1:]], atol=1e-5), n
        elif n.endswith("_R"): assert n[:-2] + "_L" in P
def test_not_inside_out():
    bad = [n for n, p in P.items() if glb.volume(p["tri"]) <= 0]
    assert not bad, bad
def test_materials():
    allowed = {"charcoal", "navy", "silver", "frame", "frame_dark", "carbon", "cyan_glow", "cyan_core"}
    assert {m for p in P.values() for m in p["mats"]} <= allowed
def to_surface(q, t):
    """Distance from each point to the nearest triangle."""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]; n = np.cross(b - a, c - a); L = np.linalg.norm(n, axis=1); k = L > 1e-12; a, b, c = a[k], b[k], c[k]; n = n[k] / L[k, None]
    q = q[:, None]; h = ((q - a) * n).sum(-1); f = q - h[..., None] * n; inside = np.ones(h.shape, bool); best = np.full(h.shape, 9.0)
    for u, v in ((a, b), (b, c), (c, a)):
        e = v - u; inside &= (np.cross(e, f - u) * n).sum(-1) >= 0
        s = np.clip(((q - u) * e).sum(-1) / np.maximum((e * e).sum(-1), 1e-18), 0, 1); best = np.minimum(best, np.linalg.norm(q - u - s[..., None] * e, axis=-1))
    return np.where(inside, np.abs(h), best).min(1)
def test_centre_parts_even():
    """Parts without a side must mirror onto themselves. spine_top has a small notch on one side by design."""
    far = {n: float(to_surface(np.unique(p["tri"].reshape(-1, 3), axis=0) * [-1, 1, 1], p["tri"]).max()) for n, p in P.items() if not n.endswith(("_L", "_R")) and n != "spine_top"}
    assert max(far.values()) < 0.001, {n: round(d, 4) for n, d in far.items() if d >= 0.001}
