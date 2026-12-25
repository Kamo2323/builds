# Turn an opaque app screenshot into a "frosted glass" one: the window background and gutters become
# see-through, panels become milky, ink (text, charts, accents) stays solid. The alpha comes from the image itself.
import sys
import numpy as np
from PIL import Image, ImageFilter
src, out, theme, width, a_bg, a_panel = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
crop_h = int(sys.argv[7]) if len(sys.argv) > 7 else None   # css px of the 1200x800 window to keep (from the top)
im = Image.open(src).convert("RGB")
if crop_h: im = im.crop((0, 0, im.width, crop_h * 3))
a = np.asarray(im).astype(np.float32)
if theme == "light":
    bg = np.array([237, 236, 241], np.float32); panel = np.array([252, 251, 253], np.float32)
else:
    bg = np.array([8, 7, 10], np.float32); panel = np.array([14, 13, 17], np.float32)
d_bg = np.sqrt(((a - bg) ** 2).sum(2)); d_pn = np.sqrt(((a - panel) ** 2).sum(2))
# large background areas only: opening removes chart dots and hairlines that happen to share the colour
near = Image.fromarray(((d_bg < (5 if theme == "light" else 3.2)) * 255).astype(np.uint8))
k = 21
region = near.filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(1.2))
r = np.asarray(region).astype(np.float32) / 255
base = a_panel * (1 - r) + a_bg * r
d2 = np.minimum(d_bg, d_pn)
if theme == "light":
    d2 = np.minimum(d2, np.sqrt(((a - 255) ** 2).sum(2)))
lo, hi = (14, 90) if theme == "light" else (10, 70)
t = np.clip((d2 - lo) / (hi - lo), 0, 1); t = t * t * (3 - 2 * t)
alpha = base + (1 - base) * t
rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
res = Image.fromarray(rgba, "RGBA")
h = round(res.height * width / res.width)
res = res.resize((width, h), Image.LANCZOS)
res.save(out)
print(out, res.size)
