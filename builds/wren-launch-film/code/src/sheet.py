"""contact sheet of stills: python sheet.py out.png t1,t2,... [cols]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
times = [float(x) for x in sys.argv[2].split(",")]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 3
W, H = 640, 360
rows = (len(times) + cols - 1) // cols
sheet = Image.new("RGB", (W * cols, (H + 22) * rows), (30, 30, 30))
d = ImageDraw.Draw(sheet)
for i, t in enumerate(times):
    im = Image.open(root / "work" / "stills" / f"t{t:05.2f}.png").resize((W, H), Image.LANCZOS)
    x, y = (i % cols) * W, (i // cols) * (H + 22)
    sheet.paste(im, (x, y + 22))
    d.text((x + 6, y + 6), f"t={t:.2f}", fill=(255, 255, 0))
sheet.save(root / "work" / sys.argv[1])
