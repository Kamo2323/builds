"""Do two machines give the same picture? python tools/same.py dir_a dir_b out.jpg   Compares every frame both have, after grading."""
import sys, cv2, numpy as np; from pathlib import Path; sys.path.insert(0, 'src'); import post
a, b = Path(sys.argv[1]), Path(sys.argv[2]); R = []
for p in sorted(a.glob('f*.exr')):
    q = b / p.name
    if not q.exists(): continue
    f = int(p.stem[1:]); x, y = (post.grade(post.load(z), f, post.EV).astype(np.float32) for z in (p, q)); d = np.abs(cv2.GaussianBlur(x, (0, 0), 1.5) - cv2.GaussianBlur(y, (0, 0), 1.5)).max(2)
    t = cv2.resize(d, (32, 18), interpolation=cv2.INTER_AREA); j, i = np.unravel_index(t.argmax(), t.shape); print(f, 'mean', d.mean().round(3), 'p99', np.percentile(d, 99).round(1), 'worst block', t.max().round(1), 'at', (i * 60, j * 60), 'brightness', x.mean().round(2), y.mean().round(2))
    c = lambda z: cv2.resize(z[max(0, j * 60 - 90):j * 60 + 150, max(0, i * 60 - 130):i * 60 + 190], (480, 360)); R.append(np.hstack([c(x), c(y), cv2.resize(np.clip(d * 6, 0, 255), (640, 360), interpolation=cv2.INTER_AREA)[..., None].repeat(3, 2)]))
cv2.imwrite(sys.argv[3], np.vstack(R)[..., ::-1].astype(np.uint8), [1, 90])
