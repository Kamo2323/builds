"""Height picture of a beach where people walk: 8 by 8 metres, seamless, 16 bit. Value = (height + .055) / .09, height in metres.
Everything is calculated, no photograph is used. python src/sand.py [out.png]   writes assets/ring_sand_height.png"""
import numpy as np, cv2, sys; from pathlib import Path
N, SZ = 2048, 8.0; PX = SZ / N; r = np.random.default_rng(4); h = np.zeros((N, N), np.float32)
def noise(lam, seed):
    q = np.random.default_rng(seed); n = max(2, int(round(SZ / lam))); g = q.normal(0, 1, (n, n)).astype(np.float32); g = np.pad(g, 2, mode='wrap'); k = N / n; m = np.float32([[k, 0, k * -1.5 - .5], [0, k, k * -1.5 - .5]]); return cv2.warpAffine(g, m, (N, N), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
h += .010 * noise(1.3, 1) + .006 * noise(.5, 2) + .0035 * noise(.2, 3)
def stamp(x, y, a, shape, depth, soft, rim, erase=.75):
    """Press one foot into the sand: a hollow, a pushed up rim, and what was there before is mostly gone."""
    w = 96; yy, xx = np.mgrid[-w:w + 1, -w:w + 1] * PX; c, s = np.cos(a), np.sin(a); u, v = xx * c + yy * s, -xx * s + yy * c; f = np.full(u.shape, 9.0)
    f = -np.log(sum(np.exp(-np.minimum((np.hypot((u - cu) / ru, (v - cv_) / rv) - 1) * min(ru, rv), .4) / .012) for (cu, cv_, ru, rv) in shape)) * .012        # distance to the soft outline
    m = 1 / (1 + np.exp(np.clip(f / soft, -30, 30))); e = np.exp(-(np.maximum(f, 0) / (.012 + soft))**2) * (1 - m); push = .6 + .4 * np.clip(-u / .1, -1, 1); i, j = int(round(y / PX)), int(round(x / PX)); I, J = np.ix_((np.arange(-w, w + 1) + i) % N, (np.arange(-w, w + 1) + j) % N); old = h[I, J]; h[I, J] = old * (1 - erase * m) - depth * m * (1 + .25 * np.clip(u / .1, -1, 1)) + rim * e * push * 2
FOOT = lambda sd: [(-.075, 0, .044, .038), (-.01, .006 * sd, .075, .030), (.060, .004 * sd, .062, .050)]
SHOE = lambda sd: [(-.08, 0, .050, .042), (-.01, 0, .085, .036), (.065, .004 * sd, .070, .050)]
def heap(n, lo, hi, dp, rm):
    for i in range(n): stamp(r.uniform(0, SZ), r.uniform(0, SZ), r.uniform(0, 6.28), FOOT(r.choice((-1, 1))) if r.random() < .7 else [(0, 0, r.uniform(.05, .11), r.uniform(.045, .08))], r.uniform(*dp), r.uniform(lo, hi), r.uniform(*rm), .55)
heap(3600, .016, .034, (.010, .024), (.002, .006)); heap(700, .010, .018, (.010, .022), (.003, .007))      # old steps, slumped and overlapping
for k in range(17):       # people who passed today
    x, y, a = r.uniform(0, SZ), r.uniform(0, SZ), r.uniform(0, 6.28); F = FOOT if r.random() < .7 else SHOE; n = int(r.uniform(9, 26)); st = r.uniform(.58, .74); dp = r.uniform(.014, .026); sf = r.uniform(.006, .012)
    for i in range(n): sd = 1 if i % 2 else -1; a += r.normal(0, .07); x += np.cos(a) * st; y += np.sin(a) * st; stamp(x - np.sin(a) * .085 * sd, y + np.cos(a) * .085 * sd, a + .12 * sd + r.normal(0, .05), F(sd), dp * r.uniform(.8, 1.2), sf, dp * .32, .9)
h += .0011 * noise(.045, 5) + .0006 * noise(.018, 6); rip = np.sin((np.arange(N)[None] * 1.0 + 9 * noise(1.1, 7)) * 2 * np.pi * 86 / N); h += .0022 * rip * np.clip(noise(1.6, 8) - .35, 0, 1)
print('height', h.min(), h.max(), h.std(), 'clipped', ((h < -.055) | (h > .035)).mean()); v = np.clip((h + .055) / .09, 0, 1); cv2.imwrite(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent / 'assets/ring_sand_height.png'), (v * 65535).astype(np.uint16))
