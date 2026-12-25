"""Tile frames into one image for review (run with Blender's python).

  sheet.py OUT.png COLS CELL_WIDTH file1 [file2 ...]     (globs allowed)
"""
import glob
import sys

import numpy as np
import OpenImageIO as oiio

out, cols, cw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = []
for pat in sys.argv[4:]:
    files.extend(sorted(glob.glob(pat)) or [pat])

cells = []
for path in files:
    buf = oiio.ImageBuf(path)
    spec = buf.spec()
    ch = int(round(cw * spec.height / spec.width))
    small = oiio.ImageBufAlgo.resize(buf, roi=oiio.ROI(0, cw, 0, ch, 0, 1, 0, spec.nchannels))
    px = small.get_pixels(oiio.FLOAT)[..., :3]
    cells.append(np.pad(px, ((3, 3), (3, 3), (0, 0))))
h, w, _ = cells[0].shape
rows = (len(cells) + cols - 1) // cols
canvas = np.zeros((rows * h, cols * w, 3), np.float32)
for i, c in enumerate(cells):
    r, k = divmod(i, cols)
    canvas[r * h:r * h + c.shape[0], k * w:k * w + c.shape[1]] = c[:h, :w]
o = oiio.ImageOutput.create(out)
o.open(out, oiio.ImageSpec(cols * w, rows * h, 3, oiio.UINT8))
o.write_image((np.clip(canvas, 0, 1) * 255).astype(np.uint8))
o.close()
print(out, len(cells), "frames")
