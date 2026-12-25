"""Contact sheet of preview frames, for checking shots at a glance."""
import sys, glob, os
from PIL import Image, ImageDraw

files = sorted(sys.argv[2:])
cols = min(len(files), 4)
w, h = 480, 540
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w, rows * h), "black")
d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    im = Image.open(f).resize((w, h), Image.LANCZOS)
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im, (x, y))
    d.text((x + 6, y + 6), os.path.basename(f), fill=(255, 255, 255))
sheet.save(sys.argv[1], quality=93)
