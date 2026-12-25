"""Look for faults in finished frames: python tools/check.py frames_dir [ext]. Reports missing frames, wrong sizes, and patches that jump for one frame only."""
import sys, glob, cv2, numpy as np, concurrent.futures as cf
from pathlib import Path
d = Path(sys.argv[1]); ext = sys.argv[2] if len(sys.argv) > 2 else 'png'; F = [d / f'f{i:04d}.{ext}' for i in range(900)]; miss = [p.stem for p in F if not p.exists()]; print('missing', len(miss), miss[:20]); F = [p for p in F if p.exists()]
def rd(p): a = cv2.imread(str(p)); return a.shape[:2], cv2.resize(a, (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32)
with cf.ThreadPoolExecutor(4) as ex: R = list(ex.map(rd, F))
print('sizes', {r[0] for r in R}); A = np.stack([r[1] for r in R]); m = A.mean((1, 2, 3)); print('brightness lowest', round(float(m.min()), 1), F[int(m.argmin())].stem, 'highest', round(float(m.max()), 1), F[int(m.argmax())].stem)
same = [F[i + 1].stem for i in range(len(A) - 1) if np.abs(A[i + 1] - A[i]).mean() < .05]; print('repeated frames', same[:10])
# a fault that lasts one frame differs from both neighbours while the neighbours agree with each other
out = []
for i in range(1, len(A) - 1):
    a = np.abs(A[i] - A[i - 1]).mean(2); b = np.abs(A[i] - A[i + 1]).mean(2); c = np.abs(A[i + 1] - A[i - 1]).mean(2); s = np.clip(np.minimum(a, b) - 1.6 * c - 4, 0, 255); s = cv2.blur(s, (9, 9)); y, x = np.unravel_index(s.argmax(), s.shape); out.append((float(s.max()), F[i].stem, int(x * 6), int(y * 6)))
print('strongest one-frame jumps (score, frame, x, y):'); [print('  ', round(o[0], 1), *o[1:]) for o in sorted(out, reverse=True)[:12]]
