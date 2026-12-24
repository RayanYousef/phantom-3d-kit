"""Side by side crops: look.py glb out view x,y,w,h [view x,y,w,h ...]. Reference left, model right."""
import json, subprocess, sys, pathlib
from PIL import Image, ImageEnhance
ROOT = pathlib.Path(__file__).resolve().parents[2]; W = ROOT / "work"
glb, out, *rest = sys.argv[1:]
jobs, rows = [], []
for i in range(0, len(rest), 2):
    f = str(W / f"look{i}.png"); c = [int(n) for n in rest[i + 1].split(",")]
    v = rest[i]; j = {"view": v, "out": f, "crop": c}
    if v.startswith("az"): j = {"view": "front", "azimuth": float(v[2:]), "out": f, "crop": c}
    jobs.append(j); rows.append((v, c, f))
subprocess.run(["node", str(ROOT / "source/tools/render.mjs"), "--glb", glb, "--jobs", json.dumps(jobs)], check=True)
ims = []
for v, c, f in rows:
    m = Image.open(f).convert("RGB")
    if v in ("front", "back"):
        r = Image.open(W / f"{v}.png").crop((c[0], c[1], c[0] + c[2], c[1] + c[3])).resize(m.size, Image.LANCZOS)
        p = Image.new("RGB", (m.width * 2 + 6, m.height)); p.paste(r, (0, 0)); p.paste(m, (m.width + 6, 0)); m = p
    ims.append(m)
s = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims) + 6 * len(ims)))
y = 0
for i in ims: s.paste(i, (0, y)); y += i.height + 6
s.thumbnail((2000, 2000)); s.save(out)
