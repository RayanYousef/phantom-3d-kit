"""Prepare the reference pictures: scaled copies, clean body masks and side frames."""
import os, pathlib, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK = ROOT / "work"
SRC = pathlib.Path(os.environ.get("REFERENCES") or next((d for d in (ROOT.parent / "references", ROOT.parent) if d.exists())))
def find(*names):
    """The first of these pictures or videos that exists, so both the original and the simple file names work."""
    return next(f for n in names for f in (SRC / n, SRC / "Concept" / n, SRC / "Video" / n) if f.exists())
SIZE = (1728, 2304)
# Points that are real gaps between body parts, so their holes stay open.
GAPS = [(486, 750), (1240, 750), (432, 1210), (1296, 1210)]
# Bright silver panels on the back that have exactly the background's color.
SOLID = [(768, 612), (960, 612)]


def load_mask(path):
    return np.asarray(Image.open(path).convert("L")) > 127


def body_mask(img):
    a = np.asarray(img.convert("RGB")).astype(float)
    # The background is a smooth vertical ramp: estimate it per row from the picture edges.
    edge = np.concatenate([a[:, :24], a[:, -24:]], axis=1)
    bg = np.median(edge, axis=1)[:, None, :]
    diff = np.abs(a - bg).max(axis=2)
    m = diff > 22
    lum = a.mean(axis=2)
    m[1900:] &= lum[1900:] < 110          # floor shadow is brighter than the feet
    disk = np.hypot(*np.mgrid[-5:6, -5:6]) <= 5
    m = nd.binary_closing(m, disk)         # bright bevels are thinner than real gaps
    m = nd.binary_opening(m, np.ones((3, 3)))
    lab, n = nd.label(m)
    sizes = nd.sum(m, lab, range(1, n + 1))
    m = lab == (1 + int(np.argmax(sizes)))
    holes, n = nd.label(~m)
    keep = {holes[y, x] for x, y in GAPS} | {holes[0, 0]}
    # Enclosed bright areas are silver armor, unless they really show the background.
    ids = np.arange(n + 1)
    count = nd.sum(np.ones_like(lum), holes, ids)
    level = nd.mean(diff, holes, ids)
    open_ = (count > 250) & (level < 7)
    open_[[holes[y, x] for x, y in SOLID]] = False
    open_[list(keep)] = True
    m |= ~open_[holes]
    return m


def main():
    WORK.mkdir(exist_ok=True)
    for name, f in [("front", find("front.jpeg", "Gundam-Design-Phantom.jpeg")),
                    ("back", find("back.jpeg", "Gemini_Generated_Image_32394d0bd1e1a371.jpeg"))]:
        im = Image.open(f).convert("RGB").resize(SIZE, Image.LANCZOS)
        im.save(WORK / f"{name}.png")
        Image.fromarray((body_mask(im) * 255).astype(np.uint8)).save(WORK / f"{name}-mask.png")
    video = find("turntable.mp4", "gemini_generated_video_79de03d2.mp4")
    for n in (100, 104, 108, 112):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"select='eq(n,{n})'",
                        "-frames:v", "1", str(WORK / f"side-{n}.png")], check=True)


if __name__ == "__main__":
    main()
