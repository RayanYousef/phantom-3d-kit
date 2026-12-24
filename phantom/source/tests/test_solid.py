"""Every part has real thickness and touches the rest of the body, so nothing is a flat card or floats."""
import sys, pathlib, numpy as np
from scipy.spatial import cKDTree
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "source" / "tools"))
import glb
P = glb.load()
# Parts that are thin on purpose: inlays that sit in or on a thick plate.
INLAY = ("line", "glow", "sensor", "eye", "slot", "bar", "dark", "louver", "vent", "tab", "rib", "slat", "edge", "strip",
         "inset", "bit", "pin", "seam", "glass", "step", "pocket", "tip", "silver", "visor", "carbon", "upper_L", "upper_R", "plate", "panel", "ring", "cap")
NAMES = sorted(n for n in P if not n.endswith("_R"))

def samples(t, step=0.004):
    """Points spread over the surface, dense enough for a 1-2 mm contact check."""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    L = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)))
    out = [t.reshape(-1, 3)]
    for k in range(1, 41):
        m = np.ceil(L / step).clip(1, 40) == k
        if not m.any() or k == 1: continue
        i, j = np.meshgrid(range(k + 1), range(k + 1)); q = i + j <= k
        u, v = (i[q] / k)[None, :, None], (j[q] / k)[None, :, None]
        out.append((a[m][:, None] * (1 - u - v) + b[m][:, None] * u + c[m][:, None] * v).reshape(-1, 3))
    return np.concatenate(out)

def inside(p, t):
    """Point in closed mesh by winding number."""
    a, b, c = (t[:, i][None] - p[:, None] for i in range(3))
    la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
    n = np.einsum("ijk,ijk->ij", a, np.cross(b, c))
    d = la * lb * lc + (a * b).sum(2) * lc + (b * c).sum(2) * la + (c * a).sum(2) * lb
    return np.abs(np.arctan2(n, d).sum(1) * 2) > 2 * np.pi

def test_thickness():
    bad = []
    for n in NAMES:
        p = P[n]["tri"].reshape(-1, 3); q = p - p.mean(0)
        ax = np.linalg.svd(q, full_matrices=False)[2]; ext = np.ptp(q @ ax.T, axis=0).min()
        if ext < 0.003 and not any(k in n for k in INLAY): bad.append((n, round(float(ext) * 1000, 2)))
        assert ext > 0.0007, (n, ext)
    assert not bad, bad

def test_nothing_floats():
    S = {n: samples(p["tri"]) for n, p in P.items()}
    box = {n: (s.min(0) - 0.002, s.max(0) + 0.002) for n, s in S.items()}
    bad = []
    for n in NAMES:
        lo, hi = box[n]; ok = False
        near = [m for m in P if m != n and (box[m][0] <= hi).all() and (box[m][1] >= lo).all()]
        near.sort(key=lambda m: -np.prod(np.minimum(hi, box[m][1]) - np.maximum(lo, box[m][0])))
        for m in near:
            if cKDTree(S[m]).query(S[n][::3], distance_upper_bound=0.0022)[0].min() < 0.0022: ok = True; break
            if inside(S[n][:: max(1, len(S[n]) // 60)], P[m]["tri"]).any() or inside(S[m][:: max(1, len(S[m]) // 60)], P[n]["tri"]).any(): ok = True; break
        if not ok: bad.append(n)
    assert not bad, bad
