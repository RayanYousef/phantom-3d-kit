"""Score the model outline against the reference pictures and write overlay pictures."""
import argparse, json, pathlib, subprocess, sys
import numpy as np
from PIL import Image
import refs

ROOT = refs.ROOT
WORK = refs.WORK
TOOLS = pathlib.Path(__file__).resolve().parent


def iou(a, b):
    return float((a & b).sum() / max(1, (a | b).sum()))


def render(glb, view, out, mask=False, extra=()):
    cmd = ["node", str(TOOLS / "render.mjs"), "--glb", str(glb), "--view", view, "--out", str(out)]
    subprocess.run(cmd + (["--mask"] if mask else []) + list(extra), check=True)


def score(glb, view, crop=None, no_feet=False):
    jobs = [{"view": view, "out": str(WORK / f"{view}-model.png")},
            {"view": view, "out": str(WORK / f"{view}-model-mask.png"), "mask": True}]
    subprocess.run(["node", str(TOOLS / "render.mjs"), "--glb", str(glb), "--jobs", json.dumps(jobs)], check=True)
    R = refs.load_mask(WORK / f"{view}-mask.png")
    M = refs.load_mask(WORK / f"{view}-model-mask.png")
    over = np.zeros(R.shape + (3,), np.uint8)
    over[R & M] = (255, 255, 255)
    over[R & ~M] = (255, 0, 0)
    over[~R & M] = (0, 255, 255)
    ref, mod = Image.open(WORK / f"{view}.png"), Image.open(WORK / f"{view}-model.png").convert("RGB")
    over = Image.fromarray(over)
    if no_feet:
        R, M = R[:1880], M[:1880]
    if crop:
        x, y, w, h = crop
        R, M = R[y:y + h, x:x + w], M[y:y + h, x:x + w]
        ref, mod, over = (i.crop((x, y, x + w, y + h)) for i in (ref, mod, over))
    over.save(WORK / f"{view}-overlay.png")
    both = Image.new("RGB", (ref.width * 2, ref.height))
    both.paste(ref, (0, 0)); both.paste(mod, (ref.width, 0))
    both.save(WORK / f"{view}-beside.png")
    return iou(R, M)


def fit(glb, view="front"):
    """Search the camera (picture scale, distance, height) with the best outline score, coarse to fine."""
    cams = json.loads((TOOLS / "cameras.json").read_text())
    c = cams[view]
    ref = refs.load_mask(WORK / f"{view}-mask.png")[:1880]      # feet left out, see spec section 1
    scale = lambda fov, d: 1152 / np.tan(np.radians(fov / 2)) / d
    best = [0, scale(c["fov"], c["distance"]), c["distance"], c["height"]]
    step = [12.0, 0.25, 0.012]                                  # px per metre, share of distance, metres
    while step[0] > 1:
        cand = []
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for e in (-1, 0, 1):
                    d = min(25, max(3, best[2] * (1 + b * step[1])))
                    s = best[1] + a * step[0]
                    cand.append((s, d, best[3] + e * step[2]))
        jobs = [{"view": view, "mask": True, "out": str(WORK / f"fit{i}.png"), "distance": d, "height": h,
                 "fov": float(2 * np.degrees(np.arctan(1152 / (s * d))))} for i, (s, d, h) in enumerate(cand)]
        subprocess.run(["node", str(TOOLS / "render.mjs"), "--glb", str(glb), "--jobs", json.dumps(jobs)], check=True)
        got = [(iou(ref, refs.load_mask(j["out"])[:1880]), *k) for j, k in zip(jobs, cand)]
        top = max(got)
        if top[0] > best[0] + 1e-4: best = list(top)
        else: step = [x / 2 for x in step]
        print("fit", [round(float(x), 4) for x in best], flush=True)
    for i in range(27): (WORK / f"fit{i}.png").unlink(missing_ok=True)
    cams[view] = dict(fov=round(float(2 * np.degrees(np.arctan(1152 / (best[1] * best[2])))), 4), distance=round(best[2], 3), height=round(best[3], 4))
    (TOOLS / "cameras.json").write_text(json.dumps(cams, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--glb", required=True)
    p.add_argument("--view", choices=["front", "back"], default="front")
    p.add_argument("--crop")
    p.add_argument("--no-feet", action="store_true")
    p.add_argument("--fit", action="store_true")
    a = p.parse_args()
    if a.fit:
        fit(a.glb, a.view)
    else:
        crop = tuple(map(int, a.crop.split(","))) if a.crop else None
        print(f"IoU={score(a.glb, a.view, crop, a.no_feet):.4f}")
