"""Score front and back and write one sheet: reference | model | overlay for each view."""
import json, subprocess, sys
import numpy as np
from PIL import Image
import refs, compare
W = refs.WORK
glb = sys.argv[1] if len(sys.argv) > 1 else str(refs.ROOT / "phantom.glb")
jobs = [{"view": v, "out": str(W / f"{v}-model{m}.png"), "mask": bool(m)} for v in ("front", "back") for m in ("", "-mask")]
subprocess.run(["node", str(compare.TOOLS / "render.mjs"), "--glb", glb, "--jobs", json.dumps(jobs)], check=True)
s = Image.new("RGB", (576 * 3, 768 * 2))
for i, v in enumerate(("front", "back")):
    R, M = refs.load_mask(W / f"{v}-mask.png"), refs.load_mask(W / f"{v}-model-mask.png")
    o = np.zeros(R.shape + (3,), np.uint8); o[R & M] = 255; o[R & ~M] = (255, 0, 0); o[~R & M] = (0, 255, 255)
    o = Image.fromarray(o); o.save(W / f"{v}-overlay.png")
    for k, im in enumerate((Image.open(W / f"{v}.png"), Image.open(W / f"{v}-model.png").convert("RGB"), o)):
        s.paste(im.resize((576, 768), Image.LANCZOS), (576 * k, 768 * i))
    print(v, f"IoU={compare.iou(R, M):.4f}", f"no-feet={compare.iou(R[:1880], M[:1880]):.4f}")
s.save(W / "sheet.png")
