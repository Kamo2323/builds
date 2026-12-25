"""A halftone tint that fades: same 45-degree screen as the bird, coverage ramps along y.
usage: field.py out.png W H pitch c_top c_bottom r,g,b [gamma]"""
import sys, numpy as np, cv2
out, W, H, pitch, c0, c1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
color = tuple(int(c) for c in sys.argv[7].split(',')); gamma = float(sys.argv[8]) if len(sys.argv) > 8 else 1.0
SS = 3
yy, xx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
th = np.deg2rad(45); pp = pitch * SS
u = (xx * np.cos(th) + yy * np.sin(th)) / pp; v = (-xx * np.sin(th) + yy * np.cos(th)) / pp
f = (2.0 - np.cos(2 * np.pi * u) - np.cos(2 * np.pi * v)) / 4.0
n = 512; gu, gv = np.meshgrid(np.linspace(0, 1, n, endpoint=False), np.linspace(0, 1, n, endpoint=False))
ref = np.sort(((2.0 - np.cos(2 * np.pi * gu) - np.cos(2 * np.pi * gv)) / 4.0).ravel())
thr = np.searchsorted(ref, f.ravel()).reshape(f.shape).astype(np.float32) / ref.size
t = (yy / (H * SS - 1)) ** gamma
cov = c0 + (c1 - c0) * t
ink = (cov > thr).astype(np.float32)
a = cv2.resize(ink, (W, H), interpolation=cv2.INTER_AREA)
o = np.zeros((H, W, 4), np.uint8); o[..., 0] = color[2]; o[..., 1] = color[1]; o[..., 2] = color[0]; o[..., 3] = (a * 255).astype(np.uint8)
cv2.imwrite(out, o); print(out, W, H)
