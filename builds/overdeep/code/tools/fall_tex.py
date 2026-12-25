"""Tiling texture of torn falling water: comets of spray, dense head (v up) and a combed tail. R foam, G coverage, B sideways slope. -> world/fall.png"""
import numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter, map_coordinates
W, H = 1024, 2048; R = np.random.default_rng(4); cov = np.zeros((H, W), np.float32); foam = np.zeros((H, W), np.float32)
def fib(sx, sy, s): return (lambda a: (a-a.min())/(np.ptp(a)))(gaussian_filter(np.random.default_rng(s).standard_normal((H, W)).astype(np.float32), (sy, sx), mode='wrap'))
f1, f2, f3 = fib(1.1, 60, 1), fib(3, 120, 2), fib(9, 170, 3); fine = np.clip((f1*.5+f2*.35+f3*.35-.42)*2.6, 0, 1)
for w, h, n, a in [(74, 520, 34, .55), (38, 330, 120, .6), (17, 190, 520, .7), (8, 100, 2100, .8), (3.6, 46, 6500, .85)]:
    for _ in range(n):
        cx, cy = R.integers(W), R.integers(H); k = R.uniform(.6, 1.4); ww, hh = w*k, h*k; X = np.arange(-int(ww*1.3)-1, int(ww*1.3)+2); Y = np.arange(-int(hh*.12)-1, int(hh)+1) # image row grows downward = tail
        t = np.clip(Y/hh, 0, 1)[:, None]; head = np.clip((Y+hh*.10)/(hh*.12), 0, 1)[:, None]; wid = ww*(1-.72*t**.8); wob = np.sin(Y[:, None]/hh*5+R.uniform(0, 6))*ww*.16*t; p = np.exp(-((X[None]-wob)/wid)**2*2.2)*head**.7*(1-t)**1.15
        iy, ix = np.ix_((cy+Y) % H, (cx+X) % W); q = np.clip(p*1.25-(1-fine[iy, ix])*(.18+.75*t), 0, 1)*a; cov[iy, ix] = 1-(1-cov[iy, ix])*(1-q); foam[iy, ix] = np.maximum(foam[iy, ix]*(1-q*.55), q*R.uniform(.6, 1.05)+foam[iy, ix]*.35*q)
cov = np.clip(cov, 0, 1); foam = np.clip(foam/np.quantile(foam, .985), 0, 1); foam = foam*.8+gaussian_filter(foam, 9, mode='wrap')*.35; hgt = gaussian_filter(foam, (3, 1.3), mode='wrap')*.6+gaussian_filter(cov, (14, 7), mode='wrap')*1.6
dx = (np.roll(hgt, -1, 1)-np.roll(hgt, 1, 1)); dx = np.clip(.5+dx*3.6, 0, 1); Image.fromarray((np.stack([np.clip(foam, 0, 1), cov, dx], -1)*255).astype(np.uint8)).save('app/public/assets/world/fall.png'); print('cov', cov.mean(), 'foam', foam.mean())
Image.fromarray((np.hstack([foam.clip(0, 1), cov, dx])*255).astype(np.uint8)).resize((1200, 800)).save('temp/fall.jpg')
