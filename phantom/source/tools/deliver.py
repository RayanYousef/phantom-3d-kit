"""Save the comparison pictures to renders/: python deliver.py. References left, the final model right."""
import json, pathlib, subprocess
from PIL import Image, ImageDraw
ROOT = pathlib.Path(__file__).resolve().parents[2]; W, R = ROOT / "work", ROOT / "renders"; R.mkdir(exist_ok=True)
H = [640, 240, 450, 340]
jobs = [{"view": v, "out": str(W / f"d-{v}.png")} for v in ("front", "back")] + [{"view": "front", "azimuth": a, "out": str(W / f"d-{a}.png")} for a in (90, 35, 145)] + [{"view": "front", "crop": H, "out": str(W / "d-head.png")}]
subprocess.run(["node", str(ROOT / "source/tools/render.mjs"), "--glb", str(ROOT / "phantom.glb"), "--jobs", json.dumps(jobs)], check=True)
o = lambda n: Image.open(W / n).convert("RGB")
def beside(name, a, b):
    b = b.convert("RGB"); a = a.resize((round(a.width * b.height / a.height), b.height), Image.LANCZOS)
    p = Image.new("RGB", (a.width + b.width + 8, b.height), "white"); p.paste(a, (0, 0)); p.paste(b, (a.width + 8, 0)); p.save(R / f"{name}.png", optimize=True)
beside("front", o("front.png"), o("d-front.png")); beside("back", o("back.png"), o("d-back.png")); beside("side", o("side-104.png"), o("d-90.png"))
beside("head-close-up", o("front.png").crop((H[0], H[1], H[0] + H[2], H[1] + H[3])), o("d-head.png")); beside("three-quarter", o("d-35.png"), o("d-145.png"))
print("RENDERS DONE", sorted(p.name for p in R.iterdir()))
