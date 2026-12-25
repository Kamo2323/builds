"""python tools/pop.py DIR [N]: finds things that appear or vanish between two frames and stay so. The change from f to f+1 is compared with the change just before and just after it, in 40 x 40 pixel blocks. Also lists lasting steps of brightness, the loop included."""
import sys, cv2, numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
d = Path(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 25; F = sorted(int(p.stem) for p in d.glob('*.png') if p.stem.isdigit())
def g(f): return cv2.GaussianBlur(cv2.resize(cv2.imread(str(d / f'{f:04d}.png')), (480, 270), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 2)
with ThreadPoolExecutor(6) as e: I = dict(zip(F, e.map(g, F)))
G = lambda f: I.get(f % 1080); bl = lambda x: cv2.resize(np.abs(x).mean(2), (48, 27), interpolation=cv2.INTER_AREA); D = {f: bl(G(f + 1) - G(f)) for f in F if G(f + 1) is not None}; wide = lambda x: cv2.dilate(x, np.ones((5, 5)))
R = []; M = {f: float(I[f].mean()) for f in F}; B = []
for f in D:
    a, b = D.get((f - 1) % 1080), D.get((f + 1) % 1080)
    if a is None or b is None: continue
    s = D[f] - 1.6 * np.maximum(wide(a), wide(b)); k = np.unravel_index(s.argmax(), s.shape); R.append((round(float(s.max()), 1), f, int((s > 4).sum()), (int(k[1] * 40 + 20), int(k[0] * 40 + 20))))
    j = [M[(f + i + 1) % 1080] - M[(f + i) % 1080] for i in (-1, 0, 1)]; B.append((round(abs(j[1]) - 1.3 * max(abs(j[0]), abs(j[2])), 2), f))
print(len(R), 'steps checked, strength, frame before the step, blocks, place'); print(sorted(R, reverse=True)[:N]); print('brightness', sorted(B, reverse=True)[:12])
