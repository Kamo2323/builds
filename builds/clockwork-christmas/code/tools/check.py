"""Looks for black, frozen or jumping frames and checks the loop.  python tools/check.py DIR   (NNNN.jpg or NNNN.png)"""
import sys, cv2, numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
d = Path(sys.argv[1]); N = 1080
def g(f): p = next(q for q in (d / f'{f:04d}.jpg', d / f'{f:04d}.png') if q.exists()); return cv2.resize(cv2.imread(str(p), 0), (240, 135), interpolation=cv2.INTER_AREA).astype(np.float32)
with ThreadPoolExecutor(6) as e: F = np.stack(list(e.map(g, range(N))))
D = np.abs(np.diff(np.concatenate([F, F[:1]]), axis=0)).mean((1, 2)); m = F.mean((1, 2)); med = np.array([np.median(np.r_[D, D, D][N + i - 6:N + i + 7]) for i in range(N)])
print('darkest frame', int(m.argmin()), round(float(m.min()), 1), '| frames that do not move', np.where(D < .05)[0].tolist()[:20], '| smallest step', round(float(D.min()), 2), 'at', int(D.argmin()))
print('step from 1079 to 0:', round(float(D[-1]), 2), 'steps around it', D[-4:-1].round(2).tolist(), D[:3].round(2).tolist())
print('jumps (frame, step, usual step):', [(int(i), round(float(D[i]), 1), round(float(med[i]), 1)) for i in np.where(D > med * 2.2 + 1.5)[0]])
