"""Contact sheet from a captured frame folder: python3 tools/strip.py name fps out.jpg cols tileW t0 t1 step"""
import sys, os
from PIL import Image, ImageDraw
name, fps, out, cols, tw, t0, t1, step = sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]), float(sys.argv[7]), float(sys.argv[8])
d = f"frames/{name}"; ext = "png" if os.path.exists(f"{d}/f_0000.png") else "jpg"
ts = []; t = t0
while t < t1 - 1e-6: ts.append(t); t += step
th = tw * 9 // 16; rows = (len(ts) + cols - 1) // cols
sheet = Image.new("RGB", (tw * cols, th * rows))
for i, t in enumerate(ts):
    im = Image.open(f"{d}/f_{int(round(t * fps)):04d}.{ext}").convert("RGB").resize((tw, th))
    ImageDraw.Draw(im).text((6, 4), f"{t:.2f}", fill=(255, 255, 0))
    sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
sheet.save(out, quality=85)
