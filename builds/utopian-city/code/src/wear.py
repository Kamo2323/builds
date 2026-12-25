"""Signs of weather for the building materials, calculated once with normal Python: python src/wear.py   writes assets/tex/surfaces_wear.png
One tile is 8 by 8 metres and repeats without a seam. Red: rain streaks that fade as they run down. Green: cloudy differences in tone.
Blue: fine grain with small pores. One look into this picture replaces four or five noise functions per surface."""
import numpy as np, cv2, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; W = R / 'work'; MAIN = Path((W / '.main').read_text().strip()) if (W / '.main').exists() else R
N, TILE = 2048, 8.0; PX = N / TILE; r = np.random.default_rng(21); cv2.setNumThreads(2)
def field(beta, lo, hi, ax=1.0, ay=1.0, seed=0):
    """Random clouds with a power spectrum f^-beta between two sizes in metres. ax, ay stretch them. Mean 0, deviation 1."""
    g = np.random.default_rng(seed); f = np.fft.fftfreq(N) * PX; fx, fy = np.meshgrid(f * ax, f * ay); k = np.hypot(fx, fy); a = np.where(k > 0, np.maximum(k, 1e-6)**-beta, 0) * np.exp(-(k * lo)**4) * (1 - np.exp(-(k * hi)**4)); q = np.fft.ifft2(np.fft.fft2(g.normal(size=(N, N))) * a).real; return (q - q.mean()) / q.std()
def runs(n, wid, length, amp, rise, seed):
    """Single streaks: a source on an edge, a thin wandering line, wider and weaker further down."""
    g = np.random.default_rng(seed); S = np.zeros((N, N), np.float32); dens = field(1.2, .25, 6, 1, 40, seed + 1)[0]; p = np.exp(dens * 1.1); p /= p.sum()
    for _ in range(n):
        x0 = g.choice(N, p=p) + g.random(); y0 = g.integers(0, N); L = min(N * .8, length * PX * np.exp(g.normal(0, .55))); w = wid * PX * np.exp(g.normal(0, .5)); a = amp * g.beta(1.6, 3.2) * 2; h = int(L * 1.35); t = np.arange(h) / L
        mid = x0 + w * 1.4 * (np.sin(t * g.uniform(2, 7) + g.uniform(0, 6)) + .5 * np.sin(t * g.uniform(9, 20) + g.uniform(0, 6))) * np.minimum(t * 3, 1); s = w * (1 + .7 * t); v = a * (1 - np.exp(-(np.arange(h) / (rise * PX))**2)) * np.exp(-(t**1.4) * 2.2) * (1 + .35 * np.interp(np.arange(h), np.arange(0, h + 40, 40), g.normal(0, 1, len(np.arange(0, h + 40, 40))))).clip(.2, 2)
        b = int(np.ceil(s.max() * 3)) + 1; xx = np.arange(-b, b + 1)[None] + np.floor(mid)[:, None]; e = np.exp(-.5 * ((xx - mid[:, None]) / s[:, None])**2) * v[:, None]; iy = ((y0 + np.arange(h)) % N)[:, None].repeat(e.shape[1], 1); ix = (xx % N).astype(int); S[iy, ix] = 1 - (1 - S[iy, ix]) * (1 - np.clip(e, 0, .95))
    return S
thin = runs(420, .008, .75, .62, .05, 3); mid = runs(120, .026, 1.4, .40, .16, 7); wide = runs(40, .17, 2.4, .26, .70, 11)
rain = np.clip(field(.7, .006, 1.0, 1, 26, 5) * .5 + .1, 0, 1.6) * .10      # the finest lines that rain leaves everywhere
streak = 1 - (1 - thin) * (1 - mid) * (1 - wide) * (1 - rain); breakup = np.clip(1 + .22 * field(1.1, .012, .6, 1, 3, 17), .4, 1.5); streak = np.clip(streak * breakup, 0, 1)
cloud = field(1.45, .02, 7.0, 1, .75, 23) * .72 + field(1.35, .012, .6, 1, 1, 29) * .36; cloud = np.clip(.5 + cloud * .155, 0, 1)
fine = field(.35, .0035, .06, 1, 1, 31) * .8; pores = np.zeros((N, N), np.float32)
for _ in range(5200): x, y, q = r.integers(0, N), r.integers(0, N), r.choice([1, 1, 1, 1, 2, 2, 3]); a = r.uniform(.3, 1); yy, xx = np.ogrid[-q:q + 1, -q:q + 1]; k = np.exp(-(xx**2 + yy**2) / (q * .8)**2) * a; iy, ix = (y + np.arange(-q, q + 1)) % N, (x + np.arange(-q, q + 1)) % N; pores[np.ix_(iy, ix)] = np.maximum(pores[np.ix_(iy, ix)], k)
fine = np.clip(.55 + fine * .13 - pores * .50, 0, 1)
im = np.stack([fine, cloud, streak], -1); print('mean and deviation, blue green red:', im.reshape(-1, 3).mean(0).round(3), im.reshape(-1, 3).std(0).round(3))
o = MAIN / 'assets' / 'tex' / 'surfaces_wear.png'; cv2.imwrite(str(o), (im * 255 + r.random((N, N, 3)) - .5).round().clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(o.name, o.stat().st_size)
