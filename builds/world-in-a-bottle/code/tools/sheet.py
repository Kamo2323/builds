"""Contact sheet of frames/shot_<t>.jpg for the given times: python3 tools/sheet.py out.jpg cols t1 t2 ..."""
import sys
from PIL import Image, ImageDraw
out, cols, times = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
W, H = 640, 360
rows = (len(times) + cols - 1) // cols
sheet = Image.new("RGB", (W * cols, H * rows))
for i, t in enumerate(times):
    im = Image.open(f"frames/shot_{float(t):.2f}.jpg").resize((W, H))
    ImageDraw.Draw(im).text((8, 6), f"t={t}", fill=(255, 255, 0))
    sheet.paste(im, ((i % cols) * W, (i // cols) * H))
sheet.save(out, quality=86)
