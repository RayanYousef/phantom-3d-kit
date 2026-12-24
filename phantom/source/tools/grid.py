"""Enlarged crop with a labelled pixel grid, for tracing. grid.py img x,y,w,h out [step]"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
img, crop, out = sys.argv[1:4]
step = int(sys.argv[4]) if len(sys.argv) > 4 else 20
x, y, w, h = map(int, crop.split(","))
s = 1560 / max(w, h)
im = Image.open(img).convert("RGB").crop((x, y, x + w, y + h)).resize((int(w * s), int(h * s)), Image.LANCZOS)
im = ImageEnhance.Brightness(im).enhance(1.5)
d = ImageDraw.Draw(im, "RGBA"); f = ImageFont.truetype("arial.ttf", 15)
for i in range((x // step) * step, x + w + 1, step):
    p = (i - x) * s; big = i % (step * 5) == 0
    d.line([(p, 0), (p, im.height)], fill=(255, 60, 60, 130 if big else 60))
    d.text((p + 2, 0), str(i), fill=(255, 255, 0), font=f); d.text((p + 2, im.height // 2), str(i), fill=(255, 255, 0), font=f)
for i in range((y // step) * step, y + h + 1, step):
    p = (i - y) * s; big = i % (step * 5) == 0
    d.line([(0, p), (im.width, p)], fill=(60, 255, 60, 130 if big else 60))
    d.text((0, p + 1), str(i), fill=(0, 255, 255), font=f); d.text((im.width // 2, p + 1), str(i), fill=(0, 255, 255), font=f)
im.save(out)
