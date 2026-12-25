# sheet.py <out.jpg> <pictures...> : four in a row
import sys
from PIL import Image
f = sys.argv[2:]; w, h = 480, 270; s = Image.new('RGB', (w * 4, h * (-(-len(f) // 4))))
for i, p in enumerate(f): s.paste(Image.open(p).resize((w, h), Image.LANCZOS), ((i % 4) * w, (i // 4) * h))
s.save(sys.argv[1], quality=90)
