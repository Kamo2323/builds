"""Air-cooled flat six, wind, the waterfall both cars cross at about 7.4 s, snow, and fireworks from 16.6 s."""
from instruments import *
from cues import *
def engine():
    n = N; t = np.arange(n) / SR; r = np.random.default_rng(5)
    rpm = env(t, [(0, 3900), (1.9, 5300), (2.05, 4100), (4.6, 5500), (4.75, 4300), (7.2, 5300), (8.2, 4700), (10.6, 5700), (10.75, 4400), (13, 4700), (16, 4900), (20, 5200), (25, 5200)]); rpm = smooth(rpm, 60) * (1 + .006 * wander(n, 7, r))
    f = rpm / 120; ph = np.cumsum(f) / SR; cyl = r.uniform(.78, 1.15, 6); y = np.zeros(n)                 # half-order fundamental, six pulses each with its own strength
    for c in range(6): x = ((ph * 1.0 + c / 6 + r.normal(0, .004)) % 1.0); y += cyl[c] * np.exp(-x * 26) * np.sin(TAU * x * 9)
    y = y - y.mean(); ex = bp(y, 90, 900, 2) + .55 * bp(y, 900, 3200, 2); fan = sum(np.sin(TAU * np.cumsum(rpm / 60 * k) / SR) / j for j, k in enumerate((11 * 1.3, 22 * 1.3), 1)) * .03
    hiss = bp(r.standard_normal(n), 700, 4200, 1) * (.10 + .3 * np.clip(y, 0, 1)); e = np.tanh(1.6 * ex) + fan + hiss
    shift = env(t, [(0, .85), (.2, 1), (1.88, 1), (1.95, .35), (2.12, 1), (4.58, 1), (4.65, .35), (4.84, 1), (7.3, 1), (7.6, .5), (8.3, .9), (10.58, .9), (10.65, .3), (10.84, .9), (12, .7), (16, .6), (17, .4), (20, .12), (25, 0)]); e *= smooth(shift, 15)
    st = Stem(); st.add(e, 0, 0, 1.); st.add(np.roll(e, int(.011 * SR)) * .3, 0, .7); st.add(np.roll(e, int(.017 * SR)) * .3, 0, -.7); return st.x
def air():
    r = np.random.default_rng(9)
    def g(f, t): return bump(f, 500, 1.6) * (.6 + .4 * np.sin(t * 2.1) ** 2) * np.interp(t[0], [0, 4, 7, 12, 16, 20], [.6, .9, .9, .6, .5, .15])[None, :]
    st = Stem(); st.add(noise_tv(END + 1, g, r), 0)
    def sea(f, t): return bump(f, 700, 1.4) * np.interp(t[0], [0, .5, 1.5, 2.6, 3.4], [0, .8, .4, .9, 0])[None, :]
    st.add(noise_tv(3.5, sea, r), 4., 0, .6)
    return st.x
def birds():
    st = Stem(); r = np.random.default_rng(3)
    for t0 in (.35, .9, 1.75, 2.5, 3.1):
        p = r.uniform(-.8, .8); f0 = r.uniform(3200, 4600)
        for k in range(r.integers(3, 6)):
            d = r.uniform(.05, .09); q = T(d); f = f0 * (1 + r.uniform(-.12, .12)) * (1 + r.uniform(-.25, .25) * q / d); st.add(np.sin(TAU * np.cumsum(f) / SR) * np.sin(np.pi * q / d) ** 2 * r.uniform(.5, 1), t0 + k * .11, p)
    return st.x
def water():
    r = np.random.default_rng(11); st = Stem()
    def fall(f, t): lev = np.interp(t[0], [0, 1.2, 1.95, 2.1, 2.35, 2.6, 3.4], [0, .18, .8, 1.15, .9, .25, 0])[None, :]; br = np.interp(t[0], [0, 1.9, 2.1, 2.5, 3.4], [1500, 2600, 4200, 1200, 700])[None, :]; return lev * np.exp(-(np.log2(np.maximum(f, 30) / br) / 2.0) ** 2)
    st.add(noise_tv(3.5, fall, r), 5.3); n = int(.5 * SR); th = lp(r.standard_normal(n), 160, 2) * np.exp(-np.arange(n) / (.12 * SR)); st.add(th * 5, 7.38)
    for k in range(60): d = r.uniform(.01, .035); q = T(d); st.add(np.sin(TAU * r.uniform(1200, 4200) * q * (1 + 6 * q)) * np.exp(-q / (d * .3)), 7.55 + r.exponential(.35), r.uniform(-.9, .9), r.uniform(.05, .22))
    return st.x
def fireworks():
    r = np.random.default_rng(21); st = Stem(); B = [(16.62, -.4, 1.), (17.08, .5, .85), (17.5, .1, .8), (17.88, -.6, .8), (18.12, .7, .75), (18.38, -.1, .85), (18.62, .4, .8), (19.0, 0, 1.2), (19.28, -.6, .8), (19.5, .6, .9), (19.72, .1, .9)]
    for t, p, v in B:
        n = int(1.6 * SR); k = np.arange(n) / SR; b = lp(r.standard_normal(n), 130, 2) * np.exp(-k / .22) * 7 + bp(r.standard_normal(n), 150, 1400, 1) * np.exp(-k / .05) * 1.6; st.add(b * v, t, p * .5, .7)
        if t < 19.4:
            for _ in range(70): a = t + .28 + abs(r.normal(0, .35)); q = r.integers(60, 240); st.add(bp(r.standard_normal(q + 400), 1800, 9000, 1)[:q] * np.exp(-np.arange(q) / 45), a, np.clip(p + r.normal(0, .3), -1, 1), r.uniform(.1, .4) * v)
        w = T(.55); st.add(np.sin(TAU * np.cumsum(np.interp(w, [0, .55], [900, 2300])) / SR) * np.sin(np.pi * w / .55) ** 2 * .05, t - .6, p) if t in (16.62, 17.5, 18.38) else None
    return st.x
