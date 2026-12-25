"""Printer's step wedge in the same screen as the bird: N patches from 10% to 100% ink."""
import sys, numpy as np, cv2
out = sys.argv[1]; pitch = float(sys.argv[2]); patch = int(sys.argv[3]); steps = [float(x) for x in sys.argv[4].split(',')]
color = tuple(int(c) for c in (sys.argv[5] if len(sys.argv) > 5 else '255,255,255').split(','))
SS = 4; gap = 0
W = patch * len(steps); H = patch
yy, xx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
th = np.deg2rad(45); pp = pitch * SS
u = (xx * np.cos(th) + yy * np.sin(th)) / pp; v = (-xx * np.sin(th) + yy * np.cos(th)) / pp
f = (2.0 - np.cos(2 * np.pi * u) - np.cos(2 * np.pi * v)) / 4.0
n = 512; gu, gv = np.meshgrid(np.linspace(0, 1, n, endpoint=False), np.linspace(0, 1, n, endpoint=False))
ref = np.sort(((2.0 - np.cos(2 * np.pi * gu) - np.cos(2 * np.pi * gv)) / 4.0).ravel())
thr = np.searchsorted(ref, f.ravel()).reshape(f.shape).astype(np.float32) / ref.size
cov = np.zeros_like(thr)
for i, s in enumerate(steps): cov[:, i * patch * SS:(i + 1) * patch * SS] = s
ink = (cov > thr).astype(np.float32); ink[cov >= 0.99] = 1
a = cv2.resize(ink, (W, H), interpolation=cv2.INTER_AREA)
o = np.zeros((H, W, 4), np.uint8); o[..., 0] = color[2]; o[..., 1] = color[1]; o[..., 2] = color[0]; o[..., 3] = (a * 255).astype(np.uint8)
cv2.imwrite(out, o); print(out, W, H)
