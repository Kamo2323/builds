"""Find frames that differ from BOTH neighbours: python tools/pops.py graded_dir [a b]   That is flicker. Things that move or appear and stay do not count.
Writes work/up/pops_NAME.npy (one row per frame) and prints the worst frames and the worst places."""
import sys, cv2, numpy as np, concurrent.futures as cf; from pathlib import Path
d = Path(sys.argv[1]); a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 899); W, H = 640, 360; cv2.setNumThreads(1)
F = {int(p.stem[1:]): p for p in d.glob('f*.*')}
def get(f): x = cv2.imread(str(F[f])); return cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA) if x.shape[1] != W else x
X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
def one(f):
    c = get(f); g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY); cb = cv2.GaussianBlur(c, (0, 0), 1.2).astype(np.float32); E = []
    for n in (f - 1, f + 1):
        q = get(n); fl = cv2.DISOpticalFlow_create(1).calc(g, cv2.cvtColor(q, cv2.COLOR_BGR2GRAY), None); m = cv2.remap(cv2.GaussianBlur(q, (0, 0), 1.2), X + fl[..., 0], Y + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); E.append(cb - m)
    same = (np.sign(E[0]) == np.sign(E[1])); e = (np.minimum(np.abs(E[0]), np.abs(E[1])) * same).max(2)[8:-8, 8:-8]
    t = cv2.resize(e, (16, 9), interpolation=cv2.INTER_AREA); y, x = np.unravel_index(t.argmax(), t.shape); return f, e.mean(), np.percentile(e, 99), t.max(), int((x + .5) * W / 16), int((y + .5) * H / 9)
fs = [f for f in range(a + 1, b) if f in F and f - 1 in F and f + 1 in F]
with cf.ThreadPoolExecutor(5) as ex: R = np.array(list(ex.map(one, fs)))
np.save(f'work/up/pops_{d.name}.npy', R); print(d.name, len(R), 'mean %.2f p99 %.1f worst block %.1f' % tuple(R[:, 1:4].mean(0)))
print('by second', [round(float(R[(R[:, 0] >= s * 30) & (R[:, 0] < s * 30 + 30), 1].mean()), 2) for s in range(30) if ((R[:, 0] >= s * 30) & (R[:, 0] < s * 30 + 30)).any()])
med = np.array([np.median(R[max(0, i - 7):i + 8, 1]) for i in range(len(R))]); k = np.argsort(R[:, 1] / med)[::-1][:8]; print('frames that stand out', [(int(R[i, 0]), round(float(R[i, 1] / med[i]), 2)) for i in k])
k = np.argsort(R[:, 3])[::-1][:12]; print('worst blocks (frame, strength, x, y)', [(int(R[i, 0]), round(float(R[i, 3]), 1), int(R[i, 4]), int(R[i, 5])) for i in k])
