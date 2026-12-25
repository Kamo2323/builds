"""How fast the picture moves through the film: python tools/pace.py frames_dir ext [step]. Prints, for each half second, the median and the strong (90 %) picture movement in % of the frame width per second, and how much of that is turning left or right."""
import sys, cv2, numpy as np, concurrent.futures as cf
from pathlib import Path
d, ext = Path(sys.argv[1]), sys.argv[2]; st = int(sys.argv[3]) if len(sys.argv) > 3 else 3; gap = int(sys.argv[4]) if len(sys.argv) > 4 else 1; cv2.setNumThreads(1); pre = 'b' if (d / f'b0000.{ext}').exists() else 'f'
def rd(i): p = d / f'{pre}{i:04d}.{ext}'; return cv2.resize(cv2.imread(str(p), 0), (320, 180), interpolation=cv2.INTER_AREA) if p.exists() else None
def one(i):
    a, b = rd(i), rd(i + gap)
    if a is None or b is None: return None
    F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(a, b, None); m = np.hypot(F[..., 0], F[..., 1]) / 320 * 3000 / gap; return i, np.median(m), np.percentile(m, 90), np.median(F[..., 0]) / 320 * 3000 / gap
with cf.ThreadPoolExecutor(5) as ex: R = np.array([r for r in ex.map(one, range(0, 899, st)) if r])
np.save('work/pace_' + d.name + '.npy', R)
for s in np.arange(0, 30, .5):
    q = R[(R[:, 0] >= s * 30) & (R[:, 0] < s * 30 + 15)]
    if len(q): a, b, c = q[:, 1:].mean(0); print(f'{s:5.1f}s middle {a:5.1f}  strong {b:6.1f}  sideways {c:6.1f}  ' + '#' * int(min(b, 200) / 4))
