"""Compare brightness inside the body: reference against model."""
import numpy as np
from PIL import Image
import refs
for v in ("front", "back"):
    m = refs.load_mask(refs.WORK / f"{v}-mask.png") & refs.load_mask(refs.WORK / f"{v}-model-mask.png")
    for n in (f"{v}.png", f"{v}-model.png"):
        a = np.asarray(Image.open(refs.WORK / n).convert("RGB")).astype(float)[m]
        print(n, "mean", a.mean(0).round(), "pct", np.percentile(a.mean(1), [5, 25, 50, 75, 95, 99]).round())
