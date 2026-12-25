"""One-ink halftone of a masked plate. Writes an RGBA PNG: ink colour with alpha = ink coverage.
usage: halftone.py src.png mask.png out.png --scale .76 --pitch 14 --angle 45 --mode white|ink [--crop x0,y0,x1,y1]
"""
import argparse, numpy as np, cv2
p = argparse.ArgumentParser()
p.add_argument('src'); p.add_argument('mask'); p.add_argument('out')
p.add_argument('--scale', type=float, default=0.76)      # source px -> device px
p.add_argument('--pitch', type=float, default=14)        # device px between dot centres
p.add_argument('--angle', type=float, default=45)
p.add_argument('--mode', default='white')                # white: light = ink. ink: dark = ink.
p.add_argument('--shape', default='dot')                 # dot | line
p.add_argument('--gamma', type=float, default=1.0)
p.add_argument('--floor', type=float, default=0.10)
p.add_argument('--ceil', type=float, default=1.0)
p.add_argument('--lo', type=float, default=0.12); p.add_argument('--hi', type=float, default=0.86)
p.add_argument('--detail', type=float, default=0.9)      # local contrast boost
p.add_argument('--crop', default='')
p.add_argument('--color', default='255,255,255')
p.add_argument('--keyline', type=float, default=0)       # solid contour width in device px
p.add_argument('--ss', type=int, default=3)
p.add_argument('--eye', default='')                    # x,y,r in source px (before --crop): burn the iris, dodge the ring
p.add_argument('--smooth', type=float, default=1.6)     # mask edge smoothing, device px
a = p.parse_args()
img = cv2.imread(a.src); mask = cv2.imread(a.mask, 0)
gray_full = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32) / 255.0
if a.eye:
    ex, ey, er = map(float, a.eye.split(','))
    Y, X = np.ogrid[0:img.shape[0], 0:img.shape[1]]
    d = np.sqrt((X - ex) ** 2 + (Y - ey) ** 2)
    ring = (d > er) & (d < er * 1.55)
    gray_full[ring] = np.maximum(gray_full[ring], 0.95)
    gray_full[d <= er] = 0.0
    hl = np.sqrt((X - (ex - er * 0.35)) ** 2 + (Y - (ey - er * 0.3)) ** 2) < er * 0.3
    gray_full[hl] = 0.95
if a.crop:
    x0, y0, x1, y1 = map(int, a.crop.split(',')); img = img[y0:y1, x0:x1]; mask = mask[y0:y1, x0:x1]; gray_full = gray_full[y0:y1, x0:x1]
H, W = img.shape[:2]
oh, ow = int(round(H * a.scale)), int(round(W * a.scale))
SS = a.ss
gray = gray_full
# tone at working resolution (device px), slightly smoothed below the screen pitch
g = cv2.resize(gray, (ow, oh), interpolation=cv2.INTER_AREA)
m = cv2.resize(mask, (ow * SS, oh * SS), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
if a.smooth > 0: m = cv2.GaussianBlur(m, (0, 0), a.smooth * SS)
g = np.clip((g - a.lo) / (a.hi - a.lo), 0, 1)
if a.detail > 0:                                           # unsharp at feather scale + at form scale
    b1 = cv2.GaussianBlur(g, (0, 0), a.pitch * 0.9); b2 = cv2.GaussianBlur(g, (0, 0), a.pitch * 5)
    g = np.clip(g + a.detail * (g - b1) * 0.9 + a.detail * 0.5 * (b1 - b2), 0, 1)
g = cv2.GaussianBlur(g, (0, 0), a.pitch * 0.22)
t = g if a.mode == 'white' else 1.0 - g
t = np.clip(t, 0, 1) ** a.gamma
cov = a.floor + (a.ceil - a.floor) * t
cov = cv2.resize(cov, (ow * SS, oh * SS), interpolation=cv2.INTER_LINEAR)
# screen
yy, xx = np.mgrid[0:oh * SS, 0:ow * SS].astype(np.float32)
th = np.deg2rad(a.angle); pp = a.pitch * SS
u = (xx * np.cos(th) + yy * np.sin(th)) / pp; v = (-xx * np.sin(th) + yy * np.cos(th)) / pp
if a.shape == 'line':
    thr = np.abs((u % 1.0) - 0.5) * 2.0                    # uniform in [0,1] -> linear coverage
else:
    f = (2.0 - np.cos(2 * np.pi * u) - np.cos(2 * np.pi * v)) / 4.0   # 0 at cell centre .. 1 at corners
    # equalise so coverage is linear in tone
    n = 512; gu, gv = np.meshgrid(np.linspace(0, 1, n, endpoint=False), np.linspace(0, 1, n, endpoint=False))
    ref = np.sort(((2.0 - np.cos(2 * np.pi * gu) - np.cos(2 * np.pi * gv)) / 4.0).ravel())
    thr = np.searchsorted(ref, f.ravel()).reshape(f.shape).astype(np.float32) / ref.size
ink = (cov > thr).astype(np.float32)
ink[cov >= 0.985] = 1.0
if a.keyline > 0:
    mb = (m > 0.5).astype(np.uint8); kw = max(1, int(round(a.keyline * SS)))
    er = cv2.erode(mb, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * kw + 1, 2 * kw + 1)))
    ink = np.maximum(ink, (mb - er).astype(np.float32))
ink *= (m > 0.5)
alpha = cv2.resize(ink, (ow, oh), interpolation=cv2.INTER_AREA)
r, gg, b = map(int, a.color.split(','))
out = np.zeros((oh, ow, 4), np.uint8); out[..., 0] = b; out[..., 1] = gg; out[..., 2] = r
out[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
cv2.imwrite(a.out, out); print(a.out, ow, oh)
