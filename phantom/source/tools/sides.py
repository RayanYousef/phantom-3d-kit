"""Video side frame beside the model from 90, 35 and 145 degrees -> work/m3.png"""
from PIL import Image
import refs
W = refs.WORK
r = Image.open(W / "side-104.png").convert("RGB"); k = (1.82 * 1070) / 997
r = r.resize((int(720 * k), int(1280 * k)))
s = Image.new("RGB", (1000 + 3 * 1100, 2304), (200, 200, 200)); s.paste(r, (int(500 - 370 * k), int(2151 - 1115 * k)))
s.paste(Image.new("RGB", (3300, 2304), (200, 200, 200)), (1000, 0)); x = 1000
for n in ("s90", "s35", "s145"):
    s.paste(Image.open(W / f"{n}.png").convert("RGB").crop((314, 0, 1414, 2304)), (x, 0)); x += 1100
s.resize((s.width // 2, s.height // 2), Image.LANCZOS).save(W / "m3.png")
