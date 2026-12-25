"""Sound effects, all physical or filtered-noise models. The opening uses the real camera path for distance, side and Doppler."""
from instruments import *
from score import IR, Mix, ramp, tN, muffle_after
from cues import *
cam = np.array(PATH['cam']); V0 = PATH['speed']; H = CUE['engine_pass']; W = CUE['window']; NOSE = PATH['nose']; C = 343.
def geo(src, t):
    """Distance and stereo side of a point on the train (train coordinates x, y, z)."""
    c = [np.interp(t, cam[:, 0], cam[:, k]) for k in (1, 2, 3)]; d = [src[k] - c[k] for k in range(3)]; r = np.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2); return r, np.clip(d[0] / np.maximum(r, .5) * 1.0, -.85, .85)
def ride(s, src, ref=3.4, power=.85, air=True):
    """s: what the moving source emits, on film time. Returns what the lens hears: delay (hence Doppler), distance loss, dull air, side."""
    n = len(s); t = np.arange(n) / SR; r, pan = geo(src, t); y = np.interp(t - r / C, t, s, left=0) * (ref / np.maximum(r, 1.6)) ** power
    if air: w = np.clip((r - 6) / 90, 0, 1) ** .6; y = y * (1 - w) + lp(y, 650, 1) * w * 1.3
    a = (smooth(pan, 30) + 1) * np.pi / 4; return np.stack([y * np.cos(a), y * np.sin(a)], 1)
def put(st, y, t=0.): st.add(y, t)
def click(fr, t60, r, dur=.3, thump=0., tf=95, noise=.3, nb=(1500, 7000)):
    y = modal(np.array(fr) * np.exp(r.normal(0, .02, len(fr))), r.uniform(.4, 1, len(fr)), np.array(t60), dur, r, .0003); q = int(.02 * SR); y[:q] += bp(r.standard_normal(q) * np.exp(-np.arange(q) / 150), *nb, 1) * noise
    if thump: y += modal([tf, tf * 1.7], [thump, thump * .5], [.16, .1], dur, r, .002)
    return fades(y, 0, .02)
def bubble(f, r, v=1., rise=.25, tau=.02):
    n = int(tau * 9 * SR); t = np.arange(n) / SR; return fades(np.sin(TAU * np.cumsum(f * (1 + rise * t / (tau * 4))) / SR) * np.exp(-t / tau) * np.minimum(1, t / .0015) * v, 0, .005)
# ================================================================ opening
def db_(y): return float(20 * np.log10(np.abs(y[int((H - .2) * SR):int((H + .5) * SR)]).max()) - 3)     # a ceiling just under the plough's own peak
def engine():
    n = int(7.9 * SR); t = np.arange(n) / SR; r = np.random.default_rng(1); st = Stem(); turns = V0 / TAU; ph = turns * 4 * t; k = ph.astype(int); f = ph - k   # radius 1 m drivers, four exhaust beats a turn
    acc = np.array([1, .62, .80, .58])[k % 4] * r.uniform(.85, 1.1, k.max() + 1)[k]; e = np.minimum(1, f / .10) * np.exp(-f / .30) * acc; e = smooth(e, 1.2); w = r.standard_normal(n)
    blast = lp(bp(w, 90, 1900, 1), 2600, 1) * 1.0 + bp(w, 150, 260, 1) * 1.6 + bp(w, 380, 620, 1) * .9; chuff = blast * (e * 1.5 + .10); boom = np.sin(TAU * 52 * t + 2 * np.sin(TAU * turns * 4 * t)) * e * .9
    roar = bp(w, 28, 160, 1) * (1 + .5 * np.sin(TAU * turns * 2 * t)) * 1.3; put(st, ride(chuff + boom, (0, 4.3, NOSE - 2.75), power=.80)); put(st, ride(roar, (0, 1.2, 15), power=.9))
    clank = np.zeros(n)
    for j in range(int(7.6 * turns * 2)): i = max(0, int((j / (turns * 2) + r.normal(0, .002)) * SR)); y = click([285, 690, 1240, 2080, 3300, 4700], [.10, .13, .09, .07, .05, .03], r, .16, .6, 88, .35) * (1 if j % 2 else .7); clank[i:i + len(y)] += y[:max(0, n - i)]
    put(st, ride(clank * .55, (.9, 1.0, 16), power=1.0)); put(st, ride(bp(r.standard_normal(n), 2500, 9000, 1) * (.30 + .3 * e), (.8, .7, 21.5), power=1.1))
    # wheels on rail joints 18 m apart: every axle strikes every joint
    ax = [22, 20.5, 17, 15, 13, 9.5, 5, 3.2, 1.6] + [-z0 - d for z0 in (0, 23.3, 46.6) for d in (2.2, 4.7, 17.3, 19.8)]; hits = Stem()
    for z in ax:
        for j in range(int(7.6 * V0 / 18) + 2):
            te = (j * 18 + z * 1.0 % 18) / V0
            if te > 7.3: continue
            d, p = geo((.72, 0, z), te); y = click([176, 412, 905, 1720, 2900], [.09, .08, .06, .04, .03], r, .14, .55, 74, .5, (900, 5000)); hits.add(y, te + d / C, p, min(1.2, (3.4 / d) ** 1.15) * r.uniform(.7, 1.1))
    X = Mix(); X.dry += st.x * db(-20 - loud(st.x, H - .1, H + .9)); X.lay(lambda s: s.add(np.tanh(hits.x * 1.4), 0), -27, 5, 6.9, -8); X.wet += st.x * db(-34 - loud(st.x, H - .1, H + .9)); y = X.out('valley', 0); return muffle_after(limiter(y, db_(y))[0], W, 300, .22)
def whistle_tone(fs, dur, r, scoop=.06, breath=.10):
    n = int((dur + .5) * SR); t = np.arange(n) / SR; a = np.clip(t / .09, 0, 1) ** 1.4 * np.where(t < dur, 1 - .12 * np.exp(-t / .2), np.exp(-(t - dur) / .10)); y = np.zeros(n)
    for i, f0 in enumerate(fs):
        f = f0 * (1 - scoop * np.exp(-t / .055) - scoop * 1.3 * np.clip((t - dur) / .3, 0, 1)) * (1 + .0022 * wander(n, 7, r)); ph = TAU * np.cumsum(f) / SR; y += (np.sin(ph) + .42 * np.sin(2 * ph + .5) + .20 * np.sin(3 * ph) + .07 * np.sin(4 * ph)) * (.9, 1, .8, .55)[i % 4] * (1 + .07 * wander(n, 14, r)); y += bp(r.standard_normal(n), f0 * .93, f0 * 1.08, 1) * breath * 4
    return (y + bp(r.standard_normal(n), 1500, 7000, 1) * breath * 1.4) * a / len(fs)
def whistle():
    """Steam chime. The whistle is built flat by the Doppler ratio, so on arrival it is in tune with the orchestra."""
    n = int(7.9 * SR); r = np.random.default_rng(3); s = np.zeros(n); t0 = CUE['whistle1']; d0 = geo((0, 4, 19), np.array([t0]))[0][0]; q = 1 - V0 / C
    for dt, dur in ((0, .42), (.60, 1.05)): y = whistle_tone([hz(p) * q for p in ('A4', 'D5', 'F5', 'A5')], dur, r); i = int((t0 + dt - .075 - d0 / C) * SR); s[i:i + len(y)] += y
    X = Mix(); X.lay(lambda st: st.add(ride(s, (0, 4, 19), power=.55), 0), -17.5, t0, t0 + 1.7, -7); return muffle_after(X.out('valley', 0), W, 300, .3)
def rails():
    """The rail sings and trembles long before the engine is loud."""
    n = int(6.2 * SR); t = np.arange(n) / SR; r = np.random.default_rng(5); X = Mix(); u = np.clip(t / H, 0, 1); grow = (.10 + .9 * u ** 2.6) * np.where(t < H, 1, np.exp(-(t - H) / .25)); rate = 7 + 12 * u; tr = .62 + .38 * np.sin(TAU * np.cumsum(rate + 1.5 * wander(n, 3, r)) / SR)
    def sing(s):
        for c in range(2):
            y = np.zeros(n)
            for f, a in ((587.3, .5), (880, .9), (1174.7, .8), (1762, .7), (2349, .5), (2794, .35), (3520, .28), (4699, .15)):
                f *= np.exp(r.normal(0, .0012)); y += sg.sosfilt(sg.butter(1, [f * .9975, f * 1.0025], 'band', fs=SR, output='sos'), r.standard_normal(n)) * a * (.6 + .4 * np.clip(wander(n, 1.5, r), -1, 1)) * f ** -.35
            s.add(fades(y * grow ** .7 * tr, .35, .05), 0, -.6 + 1.2 * c)
    def tremble(s):
        for t0 in np.sort(r.uniform(.25, H + .1, 420)):
            p = (t0 / H) ** 3.0
            if r.random() < .06 + p: s.add(click([r.uniform(900, 4200), r.uniform(2500, 7500)], [.02, .012], r, .05, .35 * p, 120, .6, (1800, 9000)) * (.12 + p) * r.uniform(.3, 1), t0, r.uniform(-.8, .8))
    X.lay(sing, -27, .6, 4.4, -4); X.lay(tremble, -30, 1, 4.4, -8)
    X.lay(lambda s: s.add(fades(lp(r.standard_normal((n, 2)) * .6 + r.standard_normal((n, 1)), 62, 3) * (u ** 2.2 * np.where(t < H, 1, np.exp(-(t - H) / .2)) * (.7 + .3 * tr))[:, None], .1, .1), 0), -25, 2, 4.4, -30); return X.out('valley', -4)
def air():
    """Outside wind and snow, the gust that follows the engine, steam, and the rush along the coaches to the window."""
    r = np.random.default_rng(7); X = Mix(); D = 7.6; g1 = lambda t: .55 + .45 * np.sin(1.7 * t + .4) * np.sin(.9 * t + 1.1)
    X.lay(lambda s: s.add(noise_tv(D, lambda f, t: (bump(f, 260 + 140 * g1(t), 1.1) + .30 * bump(f, 950 + 500 * g1(t), .35) * g1(t) ** 2) * (.5 + .7 * g1(t)), r), 0), -27, 0, 4, -12)
    def snow(s):
        for t0 in r.uniform(0, 7, 260): k = int(r.uniform(60, 260)); s.add(hp(r.standard_normal(k) * np.hanning(k), 4000, 1) * r.uniform(.1, 1) ** 2, t0, r.uniform(-1, 1))
    X.lay(snow, -40, 0, 4, -30)
    X.lay(lambda s: s.add(noise_tv(D, lambda f, t: np.exp(-np.maximum(t - H, 0) / .30) * np.clip((t - H + .16) / .18, 0, 1) ** 2 * bump(f, 1500 * np.exp(-np.maximum(t - H, 0) * 2.2) + 160, 1.7), r), 0) or s.add(fades(modal([34, 47, 61], [1, .8, .5], [.8, .6, .4], 1.2, r, .012) * 5, 0, .1), H - .01), -13.5, H - .1, H + .6, -10)
    S = CUE['steam']; X.lay(lambda s: s.add(noise_tv(D, lambda f, t: np.clip((t - S + .03) / .06, 0, 1) * (np.exp(-np.maximum(t - S, 0) / .42) + .10 * np.exp(-np.maximum(t - S, 0) / 1.2)) * (bump(f, 4200 - 1400 * np.clip(t - S, 0, 1.2), 1.15) + .3 * bump(f, 700, .8)), r, corr=.1), 0), -17, S, S + .8, -12)
    X.lay(lambda s: s.add(noise_tv(D, lambda f, t: np.clip((t - 4.9) / (W - 4.9), 0, 1) ** 1.5 * (bump(f, 380 + 900 * np.clip((t - 5) / 2, 0, 1), 1.0) + .35 * bump(f, 2600, .9)) * (1 + .35 * np.sin(TAU * 5.3 * t) * np.sin(TAU * 1.9 * t)), r), 0), -16.5, 6.2, W - .02, -14); return muffle_after(X.out('valley', -4), W + .012, 260, .16, .045)
# ================================================================ inside the train
def interior():
    r = np.random.default_rng(11); X = Mix(); D = 46.; lev = ramp((0, 0), (W - .02, 0), (W + .06, 1), (14.8, 1), (15.6, .62), (22.2, .62), (22.7, .12), (29.6, .12), (30.3, .55), (37.2, .55), (38, .42), (44.8, .42), (45.15, 0), (N / SR, 0)); bumpy = sum(np.exp(-((tN - CUE[d]) / .26) ** 2) for d in DOORS)
    n = N; w = r.standard_normal((n, 1)) * .75 + r.standard_normal((n, 2)) * .65; rum = hp(lp(w, 95, 2), 38, 2) * 5 + bp(w, 90, 260, 1) * .9 * (1 + .3 * wander(n, 3, r))[:, None] + bp(w, 300, 900, 1) * .12
    X.lay(lambda s: s.add(rum * (1 + .15 * np.sin(TAU * 1.6 * tN))[:, None], 0), -27, 8, 14, -30, lev * (1 + 1.1 * bumpy))
    def joints(s):
        for j in range(4, 37):     # rail joints fall every two beats, like a slow drum under the waltz
            t0 = j * 1.25 + 1.25 * 0 + 2.5
            for dt, a in ((0, 1), (.105, .8), (.33, .55), (.435, .45)): s.add(lp(click([148, 330, 720, 1500], [.10, .08, .05, .03], r, .2, .7, 72, .5, (600, 2600)), 1500, 1) * a * r.uniform(.8, 1.1), t0 + dt, -.25 + .5 * (dt > .2))
    X.lay(joints, -30, 8, 14, -10, lev * (1 + .7 * bumpy))
    def creak(s):
        for t0 in (7.9, 10.6, 13.1, 16.8, 31.2, 40.3): n0 = int(.5 * SR); t = np.arange(n0) / SR; f = r.uniform(240, 420) * (1 + .12 * np.sin(TAU * 1.4 * t)); s.add(bp(saw(np.cumsum(f * .22) / SR, f * .22), 350, 1500, 2) * np.hanning(n0), t0, r.uniform(-.7, .7))
    X.lay(creak, -42, 7.6, 14, -8); return X.out('small', -6)
def doors():
    """Latch, sliding leaves, a breath of snow wind and louder wheels in the gangway, then the far door settles."""
    r = np.random.default_rng(13); X = Mix(); T0 = [CUE[k] for k in DOORS]
    def lat(s):
        for t in T0: a = t - DOOR_OPEN; s.add(click([810, 1370, 2230, 3480, 5200], [.10, .16, .12, .08, .05], r, .3, .8, 120, .5), a, .15); s.add(click([640, 1130, 1900, 4100], [.07, .10, .07, .04], r, .25, 1.0, 98, .4), a + .11, .2); s.add(click([420, 980, 1760, 2900], [.06, .08, .05, .03], r, .25, 1.3, 84, .3), t - .62, -.3)
    def slide(s):
        for t in T0:
            d = .85; y = noise_tv(d, lambda f, q: np.sin(np.pi * np.clip(q / d, 0, 1)) ** .7 * (bump(f, 520, .8) + .3 * bump(f, 1900, .7)), r)
            for i in range(9): k = click([330, 760], [.03, .02], r, .06, .3, 140, .2); j = int((.05 + i * .088) * SR); y[j:j + len(k)] += k[:len(y) - j, None] * .25
            s.add(fades(y, .02, .05), t - DOOR_OPEN + .1)
    X.lay(lat, -30, T0[0] - 1.6, T0[0] - 1.2, -8); X.lay(slide, -35, T0[0] - 1.4, T0[0] - .7, -10)
    def cold(s):
        for i, t in enumerate(T0):
            d = 1.5; y = noise_tv(d, lambda f, q: np.exp(-((q - .75) / .27) ** 2) * (bump(f, 520 + 420 * np.exp(-((q - .75) / .3) ** 2), .8) + .5 * bump(f, 1500, .18) + .22 * bump(f, 5200, .7)), r, corr=.2); s.add(fades(y, .02, .02), t - .75, 0, (1, .9, .9, .9, 1.1)[i])
    X.lay(cold, -23.5, T0[0] - .25, T0[0] + .25, -12); return X.out('small', -5)
def banquet():
    r = np.random.default_rng(17); X = Mix(); B = CUE['banquet']; end = CUE['greenhouse'] - .1; dens = lambda t: np.interp(t, [B - .4, B, B + .6, 11, 14, 15], [0, .6, 1, .75, .7, .2])
    pick = lambda n, a, b: [t for t in np.sort(r.uniform(a, b, n)) if r.random() < dens(t)]
    def rattle(s):
        for t in np.arange(B - .45, B + .1, .037): s.add(click([r.uniform(2100, 2600), r.uniform(4200, 6900)], [.05, .03], r, .08, 0, 90, .4) * np.interp(t, [B - .45, B], [.2, 1]) * r.uniform(.4, 1), t + r.normal(0, .006), r.uniform(-.6, .6))
    def glass(s):
        for t in pick(34, B, end): f = hz(r.choice(['D6', 'F6', 'A6', 'C7', 'D7', 'E7'])) * np.exp(r.normal(0, .002)); y = modal([f, f * 2.32, f * 4.25, f * 6.63], [1, .5, .22, .08], [2.0, 1.1, .5, .2], 2.4, r, .0006); s.add(fades(y, 0, .1), t, r.uniform(-.85, .85), r.uniform(.2, .8))
    def cutlery(s):
        for t in pick(46, B, end): f = r.uniform(1900, 3400); y = click([f, f * 2.76, f * 1.51, f * 5.2], [.7, .35, .25, .12], r, .8, 0, 90, .5, (4000, 12000)); s.add(y, t, r.uniform(-.8, .8), r.uniform(.15, .7))
    def liquid(s):
        for t in pick(120, B + .3, end): s.add(bubble(r.uniform(420, 1700), r, r.uniform(.2, 1), r.uniform(.2, .8), r.uniform(.010, .035)), t, r.uniform(-.5, .5))
    X.lay(rattle, -33, B - .4, B, -8); X.lay(glass, -31, 9, 14.5, -2); X.lay(cutlery, -34, 9, 14.5, -4); X.lay(liquid, -35, 9, 14.5, -5)
    X.lay(lambda s: s.add(noise_tv(2.2, lambda f, q: np.interp(q, [0, .5, .9, 2.2], [0, 1, .6, 0]) * bump(f, 500 * 2 ** (np.clip(q, 0, 1.4) * 2.2), .55), r), B - .45), -31, B - .2, B + .8, -4); return X.out('small', -4, -14)
def garden():
    r = np.random.default_rng(19); X = Mix(); a, b = CUE['greenhouse'], CUE['sea']; sh = ramp((0, 0), (a - .8, 0), (a + .4, 1), (b - .7, 1), (b - .05, 0), (N / SR, 0))
    def cr(s):
        for q, (f, p, per, g) in enumerate(((4350, -.75, .72, 1), (4720, .8, .81, .8), (4080, .35, 1.13, .6), (4980, -.3, .97, .35))):
            t = a - .6 + q * .17
            while t < b:
                for k in range(3 + q % 2): n = int(.021 * SR); tt = np.arange(n) / SR; s.add(np.sin(TAU * f * tt + 1.5 * np.sin(TAU * 60 * tt)) * np.hanning(n) * (.6 + .2 * k), t + k * .036, p, g * r.uniform(.8, 1))
                t += per * r.uniform(.94, 1.08)
    def dr(s):
        for t in np.sort(r.uniform(a + .1, b - .5, 17)): f = r.uniform(700, 2100); s.add(bubble(f, r, 1, .5, r.uniform(.014, .03)), t, r.uniform(-.8, .8), r.uniform(.3, 1)); s.add(bubble(f * 1.7, r, .4, .2, .008), t - .012, 0, .5)
    def lv(s): s.add(noise_tv(b - a + 1, lambda f, q: (bump(f, 3800, .9) + .3 * bump(f, 1300, .8)) * (.35 + .65 * np.sin(1.3 * q + .5) ** 2 * np.sin(2.9 * q) ** 2), r, corr=.05), a - .6)
    def fl(s):
        for t, ch in zip(CUE['flowers'], ('F5 C6 G6 A6', 'Bb5 F6 A6 D7', 'Eb5 Bb5 F6 G6')):
            n = int(1.5 * SR); q = np.arange(n) / SR; e = np.clip(q / .32, 0, 1) ** 2 * np.exp(-np.maximum(q - .32, 0) / .38); s.add(noise_tv(1.5, lambda f, z: np.interp(z, [0, .30, .55, 1.4], [0, 1, .5, 0]) * bump(f, 700 * 2 ** (np.clip(z, 0, .6) * 4), .6), r) * .9, t - .32)
            for i, p in enumerate(ch.split()): s.add(np.sin(TAU * hz(p) * q + 1.2 * np.sin(TAU * 5.5 * q)) * np.roll(e, int(i * .03 * SR)) * .22, t - .32, -.6 + .4 * i)
            for i in range(9): s.add(click([r.uniform(1200, 3000)], [.015], r, .03, 0, 90, 1, (1500, 6000)) * .35, t - .25 + r.uniform(0, .5), r.uniform(-.5, .5))
    X.lay(cr, -34, a, b - 1, -10, sh); X.lay(dr, -33, a, b - 1, -1, sh); X.lay(lv, -39, a, b - 1, -8, sh); X.lay(fl, -29, CUE['flowers'][0] - .3, CUE['flowers'][0] + .7, -4); return X.out('glass', -2)
# ================================================================ sea
def ocean():
    r = np.random.default_rng(23); X = Mix(); a, b = CUE['sea'], CUE['library']; q0, S = CUE['shark_hush'], CUE['shark']; sh = ramp((0, 0), (a - .35, 0), (a + .15, 1), (q0 - .2, 1), (q0 + .3, .22), (S - .25, .10), (S, 1), (b - .8, 1), (b - .02, 0), (N / SR, 0))
    w = lp(r.standard_normal((int(9 * SR), 1)) * .8 + r.standard_normal((int(9 * SR), 2)) * .5, 120, 2) * (1 + .4 * wander(int(9 * SR), .7, r))[:, None]
    X.lay(lambda s: s.add(w + bp(r.standard_normal((len(w), 2)), 150, 520, 1) * .035, a - .4), -26, a + .3, q0 - .3, -20, sh)
    def bb(s):
        for t in np.concatenate([a - .1 + r.exponential(.45, 90), r.uniform(a, q0, 60), S + .15 + r.exponential(.6, 80), r.uniform(S + 1, b - .3, 45)]):
            if t < b: s.add(bubble(r.uniform(180, 900), r, r.uniform(.2, 1), r.uniform(.1, .5), r.uniform(.015, .05)), t, r.uniform(-.9, .9))
    X.lay(bb, -28, a, a + 2, -4, sh, lambda x: lp(x, 1600, 1)); X.lay(lambda s: s.add(noise_tv(1.6, lambda f, z: np.interp(z, [0, .35, .5, 1.6], [0, 1, .8, 0]) * bump(f, 1100 * 2 ** (-np.clip(z - .3, 0, 1) * 3), .9), r), a - .38), -22, a - .2, a + .5, -8)
    def whale(s):
        for t0, d, g, k in ((23.55, 1.75, 1, ((0, 'Ab2'), (.35, 'Db3'), (.8, 'F3'), (1, 'Eb3'))), (28.0, 1.7, .7, ((0, 'Bb2'), (.4, 'Eb3'), (1, 'D3')))):
            n = int(d * SR); u = np.arange(n) / n; mi = np.interp(u, [z[0] for z in k], [m(z[1]) for z in k]); mi = smooth(mi, 120) + .18 * np.sin(TAU * 5.2 * u * d) * u; ph = TAU * np.cumsum(440 * 2 ** ((mi - 69) / 12)) / SR; y = np.sin(ph) + .5 * np.sin(2 * ph) + .28 * np.sin(3 * ph) + .13 * np.sin(4 * ph) + .06 * np.sin(5 * ph); y *= np.sin(np.pi * u) ** .8 * (1 + .25 * np.sin(TAU * 17 * u * d) * (u < .3)); s.add(y * g, t0, -.45)
    X.lay(whale, -26, 23.6, 25.2, 3, ramp((0, 1), (q0 - .15, 1), (q0 + .2, 0), (S, 0), (S + .1, 1), (N / SR, 1)))
    def shark(s):
        n = int(3 * SR); t = np.arange(n) / SR; f = 31 + 42 * np.exp(-t / .09); s.add(fades(np.tanh(1.6 * np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / .62)) * np.minimum(1, t / .004), 0, .2), S); s.add(noise_tv(2.4, lambda f, z: np.clip((z + .01) / .02, 0, 1) * np.exp(-z / .35) * bump(f, 130 + 500 * np.exp(-z / .12), 1.3), r, corr=.7) * .9, S); s.add(noise_tv(1.6, lambda f, z: np.sin(np.pi * np.clip(z / 1.6, 0, 1)) ** 2 * bump(f, 260 + 240 * np.sin(np.pi * z / 1.6), .8), r) * .5, S + .1)
    X.lay(shark, -14, S, S + .9, -12); return X.split('deep', -3, S - .01, ramp((0, 1), (q0, 1), (q0 + .3, .25), (S - .3, .06), (S, .04), (S + .5, 0), (N / SR, 0)))
# ================================================================ library
def pages():
    r = np.random.default_rng(29); X = Mix(); a, b = CUE['library'], CUE['observatory']; pk, dv, de = CUE['peak'], CUE['dive'], CUE['dive_end']; sh = ramp((0, 0), (a - .5, 0), (a + .2, 1), (b - .5, 1), (b, 0), (N / SR, 0)); n = int(8.2 * SR); fl = np.clip(np.abs(wander(n, 9, r)) * .7 + .2 * wander(n, 23, r), 0, 2)
    X.lay(lambda s: s.add((lp(bp(r.standard_normal(n), 60, 900, 1), 700, 1) * fl)[:, None] * np.array([[.9, .7]]) + (bp(r.standard_normal(n), 100, 700, 1) * np.roll(fl, 9000))[:, None] * np.array([[.3, .7]]), a - .5), -34, a + .2, a + 3, -8, sh)
    def wing(s, t0, p0, p1, g, beats, rate):
        t = t0
        for i in range(beats): k = int(r.uniform(.035, .06) * SR); y = bp(r.standard_normal(k), r.uniform(500, 900), r.uniform(3500, 6500), 1) * np.hanning(k) ** .6 * (1 if i % 2 else .6); u = i / beats; s.add(y, t, p0 + (p1 - p0) * u, g * np.sin(np.pi * (u + .08)) ** .7); t += rate * r.uniform(.9, 1.1)
    def flock(s):
        for t0 in np.concatenate([a + .5 + 4.0 * r.beta(2.2, 1.2, 44), r.uniform(dv, de, 14)]): p = r.uniform(-.9, .9); wing(s, t0, p, np.clip(p + r.uniform(-1, 1), -1, 1), r.uniform(.2, 1), r.integers(5, 13), r.uniform(.055, .085))
        for t0 in r.uniform(a + .3, de, 16): k = int(.22 * SR); s.add(bp(r.standard_normal(k), 1200, 7000, 1) * np.linspace(0, 1, k) ** 2 * np.linspace(1, 0, k) ** .4 * 1.5, t0, r.uniform(-.8, .8), r.uniform(.3, .8))
    X.lay(flock, -27.5, a + 1.5, pk, -5, sh)
    def dive(s):
        D = de - dv + .7; k = lambda q: np.clip((q) / (de - dv - .25), 0, 1); g = lambda f, q: (k(q) ** 1.4 + .12) * np.where(q < de - dv - .25, 1, np.exp(-(q - (de - dv - .25)) / .13)) * (bump(f, 260 * 2 ** (k(q) * 2.7), .85) + .35 * bump(f, 620 * 2 ** (k(q) * 1.6), .13)); s.add(fades(noise_tv(D, g, r, corr=.25) * (1 + .3 * np.sin(TAU * 6.5 * np.arange(int(D * SR)) / SR))[:, None], .1, .05), dv)
    X.lay(dive, -15.5, dv + 1, de - .25, -10); X.lay(lambda s: s.add(noise_tv(1.6, lambda f, q: np.interp(q, [0, 1.05, 1.25, 1.6], [0, 1, .4, 0]) * bump(f, 300 * 2 ** (q * 2.2), .7), r), pk - 1.1), -25, pk - .5, pk + .2, -8); return X.out('nave', -5)
# ================================================================ observatory
def clockwork():
    r = np.random.default_rng(31); X = Mix(); a, b, S = CUE['observatory'], CUE['outside'], CUE['sun']; sh = ramp((0, 0), (a - .5, 0), (a + .1, 1), (b - .6, 1), (b, 0), (N / SR, 0))
    def tick(s):
        for i in range(int((b - a) / (BEAT / 2)) + 1): t = a + i * BEAT / 2; o = i % 2; s.add(click([(2350, 1880)[o], (4100, 3350)[o], (6900, 5600)[o]], [.03, .025, .015], r, .06, .35, (310, 250)[o], .7, (3000, 11000)), t, -.3 + .6 * o)
    def gears(s):
        for t in np.arange(a - .2, b, BEAT / 8): s.add(click([r.uniform(700, 850), r.uniform(1700, 1900)], [.02, .02], r, .04, .3, 190, .3, (1200, 5000)), t + r.normal(0, .003), .5 * np.sin(t * 1.3), .35 + .3 * np.sin(t * 5.03) ** 2)
        for t in (a + 1.875 * k + 1.5625 for k in range(4)): [s.add(click([460, 1090, 1730, 2600], [.18, .2, .12, .08], r, .35, .9, 104, .3) * .9, t + j * .055, .4 - .1 * j) for j in range(3)]
    def sun(s):
        n = int(3.4 * SR); t = np.arange(n) / SR; e = np.clip((t - .362) / .036, 0, 1) * np.exp(-np.maximum(t - .40, 0) / .8); s.add(noise_tv(3.4, lambda f, q: (.30 * np.clip(q / .38, 0, 1) ** 4 * (q < .38) + np.exp(-np.maximum(q - .38, 0) / .45) * (q >= .38)) * bump(f, 180 + 900 * np.exp(-np.abs(q - .38) / .18), 1.4) + .10 * np.clip((q - .3) / .3, 0, 1) * np.exp(-np.maximum(q - .6, 0) / 1.1) * bump(f, 2600, 1.2) * (1 + np.sin(TAU * 9 * q)), r), S - .38)
        s.add(np.sin(TAU * (38.9 * t + .9 * np.exp(-t / .1))) * e * .85, S - .38)
        for f, p in ((311.1, -.3), (466.2, .3), (622.3, -.6), (932.3, .6), (1396.9, 0), (1864.7, .4)): s.add(np.sin(TAU * f * t * (1 + .0006 * p)) * np.clip((t - .30) / .3, 0, 1) * np.exp(-np.maximum(t - .6, 0) / .75) * .13 * (311 / f) ** .3 * (1 + .4 * np.sin(TAU * (3 + p * 2) * t)), S - .38, p)
        for z in r.exponential(.5, 60): s.add(click([r.uniform(900, 5200)], [.01], r, .03, 0, 90, .8, (900, 8000)) * r.uniform(.05, .5), S + z, r.uniform(-.7, .7))
    def orbit(s):
        for t0, p in ((39.9, 1), (41.2, -1), (42.8, 1), (43.9, -1)): D = 1.8; y = noise_tv(D, lambda f, q: np.exp(-((q - .9) / .36) ** 2) * bump(f, 420 - 160 * np.tanh((q - .9) * 4), .6), r, stereo=False); pn = p * np.tanh((np.arange(len(y)) / SR - .9) * 2.5) * .85; s.add(np.stack([y * np.cos((pn + 1) * np.pi / 4), y * np.sin((pn + 1) * np.pi / 4)], 1), t0 - .9)
    X.lay(tick, -29, a + .1, b - .7, -7, sh); X.lay(gears, -34, a + .1, b - .7, -8, sh); X.lay(sun, -20.5, S - .1, S + .8, -8); X.lay(orbit, -31, 39.5, 44.5, -8); return X.out('dome', -4)
# ================================================================ the valley
def valley():
    r = np.random.default_rng(37); X = Mix(); a = CUE['outside']; A = CUE['aurora']; F = CUE['fade']; D = END - a + 1.2
    X.lay(lambda s: s.add(noise_tv(D, lambda f, t: np.clip(t / .45, 0, 1) * (.55 + .45 * np.sin(1.1 * t) * np.sin(.63 * t + 1)) * (bump(f, 300 + 110 * np.sin(.9 * t), 1.0) + .35 * bump(f, 820 + 260 * np.sin(1.3 * t + 1), .28) + .05 * bump(f, 4200, .8)), r), a - .35), -27, a + .2, 52, -12)
    def far_train(s):
        n = int((D) * SR); t = np.arange(n) / SR; rate = 11 / TAU * 4; ph = rate * t; k = ph.astype(int); f = ph - k; acc = np.array([1, .6, .8, .55])[k % 4]; e = np.minimum(1, f / .12) * np.exp(-f / .26) * acc; w = r.standard_normal(n); y = lp(bp(w, 80, 1100, 1), 900, 1) * (e + .06) + bp(w, 40, 110, 1) * .6; r_m = np.interp(t, [0, 4, 7.5, 12.5], [28, 70, 130, 170]); y = y * 28 / r_m; pn = np.interp(t, [0, 5, 12], [-.1, .25, .45]); st2 = np.stack([y * np.cos((pn + 1) * np.pi / 4), y * np.sin((pn + 1) * np.pi / 4)], 1); s.add(fades(st2, .4, .5), a - .3)
        for j in range(26): s.add(lp(click([150, 340, 800], [.09, .07, .04], r, .16, 1.0, 72, .3, (600, 2500)), 1300, 1) * .5 * 28 / np.interp(j * .47, [0, 4, 7.5, 12], [28, 70, 130, 170]), a + .1 + j * .47 + .08 * (j % 2), .15)
    X.lay(far_train, -25, a + .1, a + 3, -4)
    def wh(s):
        y = whistle_tone([hz(p) for p in ('A4', 'C5', 'F5', 'A5')], .95, r, .05, .06); y = lp(y, 2600, 1); t0 = CUE['whistle2'] - .045; s.add(y, t0, .30)
        for dt, g, p, f in ((.62, .50, -.75, 1500), (1.13, .34, .85, 1150), (1.72, .20, -.4, 850), (2.45, .12, .5, 650)): s.add(lp(y, f, 1), t0 + dt, p, g)
    X.lay(wh, -21.5, CUE['whistle2'], CUE['whistle2'] + 1, 1)
    def shimmer(s):
        n = int((END - A + 1.5) * SR); t = np.arange(n) / SR; e = np.clip((t + .02) / .5, 0, 1) ** 1.2
        for i, p in enumerate('D6 A6 D7 E7 F#7 A7 B7 D8'.split()):
            for c in (-1, 1): f = hz(p) * np.exp(r.normal(0, .0015)); y = sg.sosfilt(sg.butter(1, [f * .9965, f * 1.0035], 'band', fs=SR, output='sos'), r.standard_normal(n)); s.add(fades(y * e * np.clip(.4 + .7 * np.sin(TAU * (.35 + .09 * i) * t + i * 1.7 + c), 0, 1.2) * .5 ** (i * .16), .05, .3), A - .02, c * (.35 + .08 * i))
        s.add(noise_tv(3.2, lambda f, q: np.interp(q, [0, .55, .8, 3.2], [0, 1, .5, 0]) * bump(f, 500 * 2 ** (np.clip(q, 0, 1.6) * 2.3), .7), r, corr=.05) * .10, A - .55)
    X.lay(shimmer, -23, A + .2, 56, -3); X.lay(lambda s: s.add(fades(modal([36.7, 55, 73.4], [1, .5, .4], [2.2, 1.6, 1.2], 2.6, r, .02), 0, .2), A), -24, A, A + 1, -20); return X.out('valley', -3)
