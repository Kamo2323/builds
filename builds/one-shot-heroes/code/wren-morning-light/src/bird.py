# Cut the singing male out of Audubon's "Great Carolina Wren" (plate 78).
import sys
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from collections import deque
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGB").crop((1900, 1400, 2600, 2400))   # 700 x 1000
a = np.asarray(im).astype(np.float32)
H, W, _ = a.shape
# local paper colour: heavy blur of the image with the bird masked out is overkill; the paper is even here
paper = np.median(a[:120, :200].reshape(-1, 3), axis=0)
d = np.sqrt(((a - paper) ** 2).sum(axis=2))
# also use chroma/luma separately so the buff belly (close to paper) still counts where it is a bit darker/yellower
ink = d > 17
# flood fill the paper from the border through non-ink pixels: what is left is the bird and the flowers
bg = np.zeros((H, W), bool)
q = deque()
for x in range(W):
    for y in (0, H - 1):
        if not ink[y, x]: bg[y, x] = True; q.append((y, x))
for y in range(H):
    for x in (0, W - 1):
        if not ink[y, x] and not bg[y, x]: bg[y, x] = True; q.append((y, x))
while q:
    y, x = q.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        yy, xx = y + dy, x + dx
        if 0 <= yy < H and 0 <= xx < W and not bg[yy, xx] and not ink[yy, xx]:
            bg[yy, xx] = True; q.append((yy, xx))
fg = ~bg
# remove the flowers: below the feet line keep only the tail
cut_y = int(sys.argv[3]) if len(sys.argv) > 3 else 712
yy, xx = np.mgrid[0:H, 0:W]
fg &= ~((yy > cut_y) & (xx < 410))
# the bit of paper caught between the legs
fg &= ~((d < 17) & (yy > 690) & (xx > 140) & (xx < 400))
# keep the largest connected blob (drops the plate numeral and specks)
lab = np.zeros((H, W), np.int32); best = (0, 0); n = 0
for sy in range(H):
    for sx in range(W):
        if fg[sy, sx] and lab[sy, sx] == 0:
            n += 1; cnt = 0; q = deque([(sy, sx)]); lab[sy, sx] = n
            while q:
                y, x = q.popleft(); cnt += 1
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    y2, x2 = y + dy, x + dx
                    if 0 <= y2 < H and 0 <= x2 < W and fg[y2, x2] and lab[y2, x2] == 0:
                        lab[y2, x2] = n; q.append((y2, x2))
            if cnt > best[0]: best = (cnt, n)
fg = lab == best[1]
m = Image.fromarray((fg * 255).astype(np.uint8))
# pull the edge in by a pixel so no paper fringe survives, then feather
m = m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.9))
rgba = np.dstack([a.astype(np.uint8), np.asarray(m)])
res = Image.fromarray(rgba, "RGBA")
bbox = res.getbbox()
res = res.crop((bbox[0] - 6, bbox[1] - 6, bbox[2] + 6, bbox[3] + 6))
res.save(out)
print("bird", res.size, "paper", paper, "cut_y", cut_y, "feet y in crop", cut_y - (bbox[1] - 6))
# preview on blue
bgp = Image.new("RGBA", res.size, (120, 150, 215, 255)); bgp.alpha_composite(res)
bgp.convert("RGB").resize((res.width * 2, res.height * 2), Image.LANCZOS).save("work/v-bird-cut.jpg", quality=92)
