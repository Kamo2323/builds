"""Finds frames that flash, pop or flicker: a frame that differs from both neighbours more than the neighbours differ from each other.  python tools/flash.py DIR   (works with missing frames)"""
import sys, cv2, numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
d = Path(sys.argv[1]); F = sorted(int(p.stem) for p in d.glob('*.png') if p.stem.isdigit())
def g(f): return cv2.GaussianBlur(cv2.resize(cv2.imread(str(d / f'{f:04d}.png')), (480, 270), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 1.5)
with ThreadPoolExecutor(6) as e: I = dict(zip(F, e.map(g, F)))
S = lambda f: f % 1080
def bl(x): return cv2.resize(x, (32, 18), interpolation=cv2.INTER_AREA)
P = []; J = []; m = {f: float(I[f].mean()) for f in F}
for f in F:
    a, b = I.get(S(f - 1)), I.get(S(f + 1))
    if a is None or b is None: continue
    c = I[f]; q = bl(np.abs(c - (a + b) / 2).mean(2)); r = bl(np.abs(a - b).mean(2)); s = q - r * .75; k = np.unravel_index(s.argmax(), s.shape); P.append((float(s.max()), f, k[1] * 60 + 30, k[0] * 60 + 30))      # position in 1920x1080
    J.append((abs(m[f] - (m[S(f - 1)] + m[S(f + 1)]) / 2), f))
print('checked', len(P), 'frames with both neighbours'); print('strongest local flashes (strength, frame, x, y):', [(round(a, 1), f, x, y) for a, f, x, y in sorted(P, reverse=True)[:int(sys.argv[2]) if len(sys.argv) > 2 else 16]]); print('brightness steps (levels, frame):', [(round(a, 2), f) for a, f in sorted(J, reverse=True)[:8]])
