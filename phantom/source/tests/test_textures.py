"""Blender check of work/textured.blend: run with blender --background --factory-startup --python-exit-code 3 --python this."""
import bpy, pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "work" / "textured.blend"))
M = [o for o in bpy.data.objects if o.type == "MESH"]
assert len(M) > 600, len(M)

def uv(o):
    a = np.empty(len(o.data.loops) * 2); o.data.uv_layers.active.data.foreach_get("uv", a); return a.reshape(-1, 3, 2)
N = 2048
cover = {}
for o in M:
    assert o.data.uv_layers.active, o.name
    t = uv(o); assert t.min() >= 0 and t.max() <= 1, (o.name, t.min(), t.max())
    mat = o.data.materials[0].name
    if o.name.endswith("_R"):
        l = uv(bpy.data.objects[o.name[:-2] + "_L"])
        assert np.allclose(np.sort(t.reshape(-1, 2), 0), np.sort(l.reshape(-1, 2), 0), atol=1e-6), o.name
        continue
    c = cover.setdefault(mat, np.zeros((N, N), np.int16))
    for a, b, d in t * N - 0.5:                       # texel centres well inside each triangle
        x0, y0 = np.ceil(np.minimum(np.minimum(a, b), d)).astype(int); x1, y1 = np.floor(np.maximum(np.maximum(a, b), d)).astype(int)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        D = (b[0]-a[0])*(d[1]-a[1]) - (d[0]-a[0])*(b[1]-a[1])
        if abs(D) < 1e-9: continue
        w1 = ((X-a[0])*(d[1]-a[1]) - (d[0]-a[0])*(Y-a[1])) / D; w2 = ((b[0]-a[0])*(Y-a[1]) - (X-a[0])*(b[1]-a[1])) / D
        m = (w1 > 1e-3) & (w2 > 1e-3) & (w1 + w2 < 1 - 1e-3)
        c[Y[m], X[m]] += 1
for k, c in cover.items():
    assert (c > 1).sum() <= 4, ("overlap", k, int((c > 1).sum())); print("cover", k, round(float((c > 0).mean()), 3))
size = {i.name: tuple(i.size) for i in bpy.data.images if i.users and i.size[0]}
for s in ("torso", "arms", "legs", "wings"):
    for m, n in (("color", 4096), ("normal", 4096), ("orm", 2048)):
        assert size.get(f"{s}-{m}") == (n, n), (s, m, size)
print("TEXTURES PASS")
