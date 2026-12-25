"""Contact sheet: python tools/sheet.py out.jpg cols width file1 file2 ..."""
import sys, glob, os
from PIL import Image, ImageDraw
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); f = [x for a in sys.argv[4:] for x in sorted(glob.glob(a))]
h = w * 9 // 16; s = Image.new('RGB', (c * w, -(-len(f) // c) * h)); d = ImageDraw.Draw(s)
for i, x in enumerate(f):
    n = os.path.basename(x); k = ''.join(ch for ch in n if ch.isdigit()); s.paste(Image.open(x).convert('RGB').resize((w, h), Image.LANCZOS), (i % c * w, i // c * h)); d.text((i % c * w + 4, i // c * h + 3), f'{int(k[-4:] or 0)/30:.1f}s', fill=(255, 40, 40))
s.save(o, quality=90)
