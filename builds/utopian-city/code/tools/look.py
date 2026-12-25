"""Graded sheet of part of the film: python tools/look.py DIR OUT.jpg COLS WIDTH FROM TO [STEP]   Shows the frames that exist."""
import sys; sys.path.insert(0, 'src'); import post, cv2, numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
d, o, c, w, a, b = Path(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:7]); s = int(sys.argv[7]) if len(sys.argv) > 7 else 1
F = [f for f in range(a, b + 1, s) if (d / f'f{f:04d}.exr').exists()]; assert F, 'no frames there yet'
def one(f):
    y = post.grade(post.load(d / f'f{f:04d}.exr'), f, post.EV)[:, :, ::-1]; y = cv2.resize(y, (w, w * 9 // 16), interpolation=cv2.INTER_AREA).copy(); cv2.putText(y, f'{f}  {f/30:.1f}s', (8, 22), 0, .55, (40, 40, 255), 2); return y
with ThreadPoolExecutor(5) as ex: Y = list(ex.map(one, F))
while len(Y) % c: Y.append(np.zeros_like(Y[0]))
cv2.imwrite(o, np.vstack([np.hstack(Y[i:i + c]) for i in range(0, len(Y), c)]), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(len(F), 'frames')
