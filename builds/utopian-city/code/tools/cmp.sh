#!/bin/bash
# Contact sheet of a still set: tools/cmp.sh name [width] -> work/u/name.jpg
python - "$1" "${2:-960}" <<'P'
import sys, glob; from PIL import Image
n, W = sys.argv[1], int(sys.argv[2]); F = sorted(glob.glob(f'work/u/{n}/f*.jpg')); H = W * 9 // 16; im = Image.new('RGB', (W * 2, H * ((len(F) + 1) // 2)))
for i, p in enumerate(F): im.paste(Image.open(p).resize((W, H), Image.LANCZOS), ((i % 2) * W, (i // 2) * H))
im.save(f'work/u/{n}.jpg', quality=90)
P
