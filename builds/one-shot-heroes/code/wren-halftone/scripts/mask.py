"""Cut the subject (bird + plant) out of a scanned plate: paper estimate -> colour distance -> mask."""
import sys, numpy as np, cv2
src, out_prefix = sys.argv[1], sys.argv[2]
thr = float(sys.argv[3]) if len(sys.argv) > 3 else 14.0
img = cv2.imread(src)                      # BGR uint8
h, w = img.shape[:2]
lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
s = 8
small = cv2.resize(lab, (w // s, h // s), interpolation=cv2.INTER_AREA)
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (121, 121))
paperL = cv2.dilate(small[..., 0], k)
near = (paperL - small[..., 0]) < 6
a0 = np.nanmedian(np.where(near, small[..., 1], np.nan)); b0 = np.nanmedian(np.where(near, small[..., 2], np.nan))
paperL = cv2.GaussianBlur(paperL, (0, 0), 30)
paperL = cv2.resize(paperL, (w, h), interpolation=cv2.INTER_CUBIC)
dL = (paperL - lab[..., 0]); da = lab[..., 1] - a0; db = lab[..., 2] - b0
dist = np.sqrt(np.maximum(dL, 0) ** 2 + da ** 2 + db ** 2)
dist = cv2.GaussianBlur(dist, (0, 0), 2.0)
m = (dist > thr).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
# fill only small holes; big enclosed patches of paper (between the flowers) stay open
inv = (1 - m).astype(np.uint8)
n, lbl, stats, _ = cv2.connectedComponentsWithStats(inv, 4)
maxhole = float(sys.argv[4]) if len(sys.argv) > 4 else 6000
for i in range(1, n):
    x, y, ww, hh, area = stats[i]
    touches = x == 0 or y == 0 or x + ww == w or y + hh == h
    if not touches and area < maxhole: m[lbl == i] = 1
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
n, lbl, stats, _ = cv2.connectedComponentsWithStats(m, 8)
keep = np.zeros_like(m)
for i in range(1, n):
    if stats[i, cv2.CC_STAT_AREA] > 0.002 * h * w: keep[lbl == i] = 1
keep = cv2.erode(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
cv2.imwrite(out_prefix + '-mask.png', keep * 255)
prev = img.copy(); prev[keep == 0] = (255, 0, 255)
ph = 1500; cv2.imwrite(out_prefix + '-maskprev.jpg', cv2.resize(prev, (int(w * ph / h), ph), interpolation=cv2.INTER_AREA))
print('done', keep.mean())
