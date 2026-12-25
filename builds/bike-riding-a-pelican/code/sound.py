"""Soundtrack for the-eye: 18 s seamless loop, fully synthesised (numpy + scipy).
Everything is written into a circular buffer, so tails wrap and the loop has no seam.
Run: python sound.py  ->  build/sound.wav"""
import os
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import lfilter, resample_poly

# ---------------------------------------------------------------- edit me
# Wing downstrokes: (time of strongest push in seconds, strength 0..1)
WINGBEATS = [(6.26, .75), (7.57, .80), (8.49, 1.0), (9.10, 1.0), (9.70, .60),
             (10.32, .90), (11.09, .80), (12.28, .60), (14.50, .30)]
TARGET_LUFS, PEAK_DB = -14.0, -1.3
# mirrors timeline.js
BLINK = (1.10, 1.26, 1.32, 1.62); SPIN = (1.6, 4.6); DILATE = (3.6, 4.8); PASS = 5.9
RIDE = 6.5; SNAP = 8.2; WHITE = (9.35, 9.9, 10.2); PUSH = (12.6, 16.3)
# ------------------------------------------------------------------------
SR, DUR = 48000, 18.0
N = int(SR * DUR); T = np.arange(N) / SR
rs = np.random.RandomState(2612)
A = {n: 440 * 2 ** (k / 12) for n, k in dict(D=-19, E=-17, Fs=-15, G=-14, A=-12, B=-10, Cs=-8).items()}  # octave 3 (C3..B3)
def note(s): return A[s[:-1]] * 2 ** (int(s[-1]) - 3)
db = lambda x: 10 ** (x / 20)
def ss(a, b, x): x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def curve(*pts):  # smooth keyframes over the loop
    t = np.array([p[0] for p in pts], float); v = np.array([p[1] for p in pts], float); out = np.full(N, v[0])
    for i in range(len(t) - 1):
        m = (T >= t[i]) & (T <= t[i + 1]); out[m] = v[i] + (v[i + 1] - v[i]) * ss(t[i], t[i + 1], T[m])
    out[T > t[-1]] = v[-1]; return out
def bus(): return np.zeros((2, N))
def add(b, x, t, g=1.0, pan=0.0):
    i = (int(round(t * SR)) + np.arange(x.shape[-1])) % N; th = (pan + 1) * np.pi / 4
    if x.ndim == 1: np.add.at(b[0], i, x * g * np.cos(th)); np.add.at(b[1], i, x * g * np.sin(th))
    else: np.add.at(b[0], i, x[0] * g); np.add.at(b[1], i, x[1] * g)
def band(x, lo, hi, soft=.35):  # circular zero-phase band filter, log-frequency skirts
    f = np.fft.rfftfreq(x.shape[-1], 1 / SR); lf = np.log2(np.maximum(f, 1e-3))
    g = 1 / (1 + np.exp(-(lf - np.log2(lo)) / (soft * .25))) / (1 + np.exp((lf - np.log2(hi)) / (soft * .25))); g[0] = 0
    return np.fft.irfft(np.fft.rfft(x) * g, x.shape[-1])
def loop_noise(lo, hi, tilt=0.0, soft=.6):  # periodic stereo noise, unit RMS
    f = np.fft.rfftfreq(N, 1 / SR); s = (rs.randn(2, f.size) + 1j * rs.randn(2, f.size)) * np.maximum(f, 20) ** tilt
    x = band(np.fft.irfft(s, N), lo, hi, soft); return x / x.std()
def sweep(dur, fc, bw, amp, seed):  # noise with a moving band (overlap-add)
    r = np.random.RandomState(seed); n = int(dur * SR); W = 2048; H = W // 4; pad = W
    x = r.randn(2, n + 2 * pad); y = np.zeros_like(x); w = np.hanning(W + 1)[:W]; f = np.fft.rfftfreq(W, 1 / SR); lf = np.log2(np.maximum(f, 10))
    for s in range(0, x.shape[1] - W, H):
        u = np.clip((s + W / 2 - pad) / n, 0, 1); g = np.exp(-.5 * ((lf - np.log2(fc(u))) / bw(u)) ** 2); g[0] = 0
        g /= np.sqrt((g ** 2).sum() / f.size) + 1e-9
        y[:, s:s + W] += np.fft.irfft(np.fft.rfft(x[:, s:s + W] * w) * g, W) * w
    y = y[:, pad:pad + n] / 1.5; u = np.arange(n) / n; return y * amp(u)
def reverb(b, t60lo, t60hi, pre, seed):  # circular convolution with a synthetic room
    r = np.random.RandomState(seed); L = min(N, int(SR * t60lo * 1.3)); t = np.arange(L) / SR; ir = np.zeros((2, N))
    for lo, hi, m in ((60, 400, 0.), (400, 1800, .35), (1800, 5000, .7), (5000, 14000, 1.)):
        e = np.exp(-6.91 * t / (t60lo + (t60hi - t60lo) * m)) * (1 - np.exp(-t / .006)); z = np.zeros((2, N)); z[:, :L] = r.randn(2, L) * e
        ir += band(z, lo, hi) * (.9 if lo < 400 else 1) * (1 - .45 * m)
    ir = np.roll(ir, int(pre * SR), 1); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    return np.fft.irfft(np.fft.rfft(b) * np.fft.rfft(ir), N)
def env(n, a, d): t = np.arange(n) / SR; return (1 - np.exp(-t / a)) * np.exp(-t / d)
def fade(x, ms=4): k = int(ms * SR / 1000); x = x.copy(); x[..., -k:] *= np.linspace(1, 0, k); return x

close, sky, music, dry = bus(), bus(), bus(), bus()   # small room / open air / harmony / no reverb

# ---- macro: room tone, drone
inner = curve((0, 1), (4.6, 1), (6.1, 0), (14.6, 0), (16.3, 1), (18, 1))
dry += loop_noise(90, 900, -.7) * inner * db(-43) + loop_noise(2500, 9000, -.4) * inner * db(-58)
def tone(fr, harm, wob=0.0, seed=0):  # periodic partials: frequencies snapped to the loop length
    r = np.random.RandomState(seed); out = np.zeros((2, N))
    for h, a in enumerate(harm, 1):
        for c in (0, 1):
            for dt in (-1, 1):
                f = round(fr * h * 2 ** (dt * wob / 1200) * DUR) / DUR
                if f < 15000: out[c] += .5 * a * np.sin(2 * np.pi * f * T + r.rand() * 6.283)
    return out
breath = 1 + .18 * np.sin(2 * np.pi * T * 3 / DUR)
drone = tone(note('D2'), [.8, .55, .22, .12, .07, .04], 4, 1) + tone(note('D1'), [.35, .3], 2, 2) + tone(note('A2'), [.28, .16, .08, .03], 5, 3)
music += drone * inner * breath * curve((0, 1), (3.4, 1), (4.8, 1.7), (6.2, 1.2), (14.6, .9), (16.3, 1), (18, 1)) * db(-25)

# ---- freehub ratchet: tick phase is an exact integer over the loop
def tick(r, bright=1.0, n=1500):
    t = np.arange(n) / SR; x = np.zeros(n)
    for f, a, d in ((2350, .55, .0035), (3720, .8, .0026), (5480, .5 * bright, .0018), (7900, .26 * bright, .0012), (820, .5, .005)):
        x += a * np.sin(2 * np.pi * f * (1 + r.randn() * .012) * t + r.rand() * .6) * np.exp(-t / d)
    return x + r.randn(n) * np.exp(-t / .0007) * .4 * bright
BASE = 5.0
rate = BASE + curve((0, 0), (SPIN[0], 0), (3.0, 11), (SPIN[1], 34), (6.4, 38), (6.8, 0), (18, 0))
ph = np.cumsum(rate) / SR; ph -= ph[0]; stop = int(6.75 * SR)
times = [(k + .5) / BASE for k in range(int(16.0 * BASE), int(18 * BASE))]   # half a tick off the loop point
times += list(np.interp(np.arange(0, int(ph[stop])) + .5, ph[:stop], T[:stop]))
lvl = lambda t: np.interp(t, [0, 1.6, 3, 4.6, 5.6, 6.7, 14.8, 16.2, 18], [1, 1, .80, .50, .42, 0, 0, 1, 1])
for t in times:
    if 6.7 < t < 14.9 or lvl(t) <= 0: continue
    g = lvl(t) * rs.uniform(.82, 1.0); p = rs.uniform(-.16, .16)
    add(close, tick(rs), t, g * db(-17), p); add(close, tick(rs, .5), t + .0085, g * db(-24), -p)   # second pawl
# chain texture and hub whirr follow the wheel speed
sp = np.clip((rate - BASE) / 34, 0, 1.2) * curve((0, 0), (1.7, 0), (4.6, 1), (5.6, 1), (6.5, 0), (18, 0))
link = .55 + .45 * np.sin(2 * np.pi * np.cumsum(rate * .5) / SR)
close += loop_noise(2600, 7000, -.5) * sp * link * db(-28) + loop_noise(300, 1100, -.3) * sp * (1.3 - link * .5) * db(-28.5)
hum = np.cumsum(60 + 1.0 * 88 * np.clip((rate - BASE) / 33, 0, 1)) / SR
close += np.stack([np.sin(2 * np.pi * hum), np.sin(2 * np.pi * hum + .5)]) * sp * db(-26) + np.stack([np.sin(4 * np.pi * hum + .3)] * 2) * sp * db(-36)

# ---- blink: soft, wet
def wet(r, f0, f1, d):
    n = int(d * 5 * SR); t = np.arange(n) / SR; f = f0 + (f1 - f0) * (1 - np.exp(-t / (d * .9)))
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .0012, d))
add(close, sweep(.24, lambda u: 320 + 480 * u, lambda u: .75, lambda u: np.sin(np.pi * u) ** 1.5, 11), BLINK[0] - .02, db(-25))
add(close, sweep(.34, lambda u: 900 - 350 * u, lambda u: .8, lambda u: np.sin(np.pi * u ** .6) ** 1.6, 12), BLINK[2] - .02, db(-26))
add(close, wet(rs, 150, 78, .045), BLINK[1] - .01, db(-15))
for t, f in ((1.205, 520), (1.245, 760), (1.345, 640), (1.372, 980), (1.405, 820), (1.47, 1180), (1.55, 900)):
    add(close, wet(rs, f, f * 1.7, .007), t, db(-24) * rs.uniform(.6, 1), rs.uniform(-.3, .3))

# ---- saccade: tiny servo-like flick
add(close, sweep(.12, lambda u: 1400 + 900 * u, lambda u: .4, lambda u: np.sin(np.pi * u) ** 2, 13), 2.68, db(-34))

# ---- pupil dilates: riser + heartbeat
def rise(t0, t1, names, g, oct_=0.0, seed=5):
    n = int((t1 - t0 + .5) * SR); t = np.arange(n) / SR; u = np.clip(t / (t1 - t0), 0, 1); r = np.random.RandomState(seed); y = np.zeros((2, n))
    for i, nm in enumerate(names):
        f = note(nm) * 2 ** (oct_ * (u - 1)); p = 2 * np.pi * np.cumsum(f) / SR; a = np.clip(u * 1.5 - .4 * i / len(names), 0, 1) ** 2
        for c in (0, 1): y[c] += a * (np.sin(p + r.rand() * 6) + .3 * np.sin(2 * p * (1 + .0015 * (c * 2 - 1)) + r.rand() * 6)) / len(names)
    y *= np.where(t < t1 - t0, 1, np.exp(-(t - (t1 - t0)) / .13)); return fade(y, 20)
add(music, rise(3.45, 5.75, ['D4', 'A4', 'E5', 'A5'], 1, .16), 3.45, db(-21))
def thump(f0, f1, d, n=None):
    n = n or int(d * 6 * SR); t = np.arange(n) / SR; f = f1 + (f0 - f1) * np.exp(-t / .03)
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .004, d), 10)
for t, g in ((3.62, -9), (3.86, -12.5), (4.46, -7.5), (4.70, -11)):
    add(dry, thump(105, 47, .10), t, db(g)); add(close, thump(190, 92, .04), t, db(g - 9))

# ---- through the pupil: whoosh, chain ring passes the lens
pk = (PASS - 4.6) / 2.3
hump = lambda c, a, b: (lambda u: np.where(u < c, np.clip(u / c, 0, 1) ** a, np.clip((1 - u) / (1 - c), 0, 1) ** b))
add(sky, sweep(2.3, lambda u: 170 * 2 ** (3.9 * np.exp(-((u - pk) / .2) ** 2)), lambda u: 1.0, hump(pk, 3, 2.2), 21), 4.6, db(-10.5))
add(dry, sweep(1.5, lambda u: 95, lambda u: .6, hump(.6, 2.5, 2), 22), 5.0, db(-12))
add(dry, thump(88, 34, .34), PASS - .02, db(-6.5))
for k in range(46):  # links flash past left to right, pitch drops as they pass
    u = k / 45; t = PASS - .30 + .60 * u; x = (u - .5) * 2; dop = 1 - .16 * np.tanh(x * 3); r = np.random.RandomState(300 + k); n = 2600; tt = np.arange(n) / SR
    y = sum(a * np.sin(2 * np.pi * f * dop * tt + r.rand() * 6) * np.exp(-tt / d) for f, a, d in ((1870, .5, .011), (2960, .6, .009), (4410, .4, .006), (6350, .2, .004)))
    add(sky, fade(y), t, db(-20) * np.exp(-(x / .55) ** 2), np.clip(x * .95, -1, 1))

# ---- open air
out = curve((0, 0), (5.4, 0), (6.4, 1), (8.1, .85), (8.7, 1.25), (9.4, 1.6), (9.85, 1.3), (10.3, .55), (12.6, .5), (15.2, .35), (16.1, 0), (18, 0))
g1 = 1 + .35 * np.sin(2 * np.pi * T * 7 / DUR + 1) + .2 * np.sin(2 * np.pi * T * 13 / DUR)
g2 = 1 + .4 * np.sin(2 * np.pi * T * 5 / DUR + 3) + .22 * np.sin(2 * np.pi * T * 17 / DUR + 2)
dry += loop_noise(140, 700, -.6) * out * g1 * db(-29.5) + loop_noise(700, 3200, -.8) * out ** 1.4 * g2 * db(-34) + loop_noise(4000, 11000, -.6) * out ** 2 * db(-46)
dry += loop_noise(5000, 14000, -.3) * curve((0, 0), (10.1, 0), (10.5, 1), (13, .8), (15.5, 0), (18, 0)) * g2 * db(-42)   # cold night air
for k, (t, s) in enumerate(WINGBEATS):
    d = .62; r = 400 + k; p = -.12 if k % 2 else .12
    add(sky, sweep(d, lambda u: 130 + 330 * np.sin(np.pi * np.clip(u, 0, 1)), lambda u: .85, hump(.45, 1.8, 1.7), r), t - d * .45, s * db(-10.5))
    fl = sweep(d * .8, lambda u: 2400 - 900 * u, lambda u: .7, hump(.5, 2, 2), r + 50); fl *= .6 + .4 * np.sin(2 * np.pi * 27 * np.arange(fl.shape[1]) / SR)
    add(sky, fl, t - d * .3, s * db(-27)); add(dry, thump(82, 46, .11), t - .03, s * db(-13), p)
    add(sky, sweep(.5, lambda u: 260 + 240 * u, lambda u: .7, hump(.6, 2, 2), r + 90), t + .38, s * db(-22))   # upstroke

# ---- harmony: D major throughout
def pad(names, a, b, rel, g, bright=1.5, att=1.2, seed=0):
    n = int((b - a + rel) * SR); t = np.arange(n) / SR; r = np.random.RandomState(seed); y = np.zeros((2, n))
    e = ss(0, att, t) * np.where(t < b - a, 1, 1 - ss(0, rel, t - (b - a)))
    op = .35 + .65 * ss(0, att * 1.6, t)
    for nm in names:
        f0 = note(nm)
        for det, pn in ((-5, -.8), (-1.5, .35), (2, -.35), (5.5, .8)):
            f = f0 * 2 ** (det / 1200); w = 1 + .0011 * np.sin(2 * np.pi * (.17 + .1 * r.rand()) * t + r.rand() * 6); p0 = 2 * np.pi * np.cumsum(f * w) / SR; v = np.zeros(n)
            for h in range(1, 15):
                if f * h > 9000: break
                v += np.sin(h * p0 + r.rand() * 6) * h ** (-bright) * op ** (h * .55) * (1 / (1 + (f * h / 2600) ** 2))
            th = (pn + 1) * np.pi / 4; am = (330 / max(f0, 110)) ** .35 / len(names)
            y[0] += v * np.cos(th) * am; y[1] += v * np.sin(th) * am
    add(music, y * e, a, db(g))
pad(['D2', 'A2', 'D3', 'Fs3', 'A3', 'E4'], 5.55, 8.25, 1.0, -8.5, 1.45, 1.3, 1)
pad(['A4', 'D5', 'Fs5'], 6.3, 8.4, 1.0, -21, 1.9, 1.5, 2)
pad(['G1', 'G2', 'D3', 'G3', 'B3', 'D4', 'A4'], 8.15, 9.55, .75, -9, 1.35, .45, 3)
pad(['B1', 'B2', 'Fs3', 'A3', 'D4', 'E4'], 10.1, 13.3, 1.8, -15, 1.75, .9, 4)
pad(['Fs4', 'A4', 'E5'], 10.4, 13.4, 1.6, -19, 2.1, 1.2, 5)
pad(['A1', 'E3', 'A3', 'D4', 'E4'], 13.1, 15.95, .55, -12.5, 1.5, 2.4, 6)
def chime(f, d, n=None):
    n = int(d * 5 * SR); t = np.arange(n) / SR
    return fade(sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (d / q)) for k, a, q in ((1, 1, 1), (2.0, .22, 1.6), (3.01, .12, 2.6), (5.4, .05, 5))) * (1 - np.exp(-t / .002)), 20)
gl = ['D6', 'E6', 'Fs6', 'A6', 'B6', 'D7', 'E7', 'A5', 'Fs5']; rg = np.random.RandomState(77); t = 10.2
while t < 14.0:  # night glitter: sparse, quiet, wide
    add(sky, chime(note(gl[rg.randint(len(gl))]), rg.uniform(.35, .8)), t, db(-21) * rg.uniform(.35, 1) * (1 if t < 11.4 else .7 if t < 12.8 else .4), rg.uniform(-.95, .95)); t += rg.exponential(.11) + .05 + (t - 10.2) * .035
for i, nm in enumerate(['B4', 'Fs5', 'A5', 'D6', 'E6']): add(sky, chime(note(nm), 1.3), 10.19 + i * .045, db(-15.5 - i), (-.6, .5, -.3, .7, 0)[i])

# ---- the snap, the bell, the surge
n = int(.05 * SR); tt = np.arange(n) / SR; r = np.random.RandomState(8)
crack = band(r.randn(n + 4000) * np.r_[np.exp(-tt / .0045) * (1 - np.exp(-tt / .0002)), np.zeros(4000)], 900, 6500); crack /= np.abs(crack).max()
add(sky, crack, SNAP, db(-7), -.1); add(dry, crack, SNAP, db(-10), -.1); add(sky, crack, SNAP + .021, db(-15), .15); add(dry, thump(240, 95, .035), SNAP, db(-9))
add(close, sweep(.16, lambda u: 700 + 500 * u, lambda u: .5, lambda u: u ** 2 * (1 - u) ** .5 * 2, 31), SNAP - .16, db(-27))   # leather taking the strain
def bell(seed, g2):  # steel dome: split modes give the shimmer
    r = np.random.RandomState(seed); n = int(3.2 * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for ratio, a, d in ((1, 1, .95), (1.004, .55, .9), (1.53, .16, .5), (2.14, .50, .55), (2.149, .28, .5), (2.92, .20, .3), (3.64, .24, .24), (3.655, .12, .22), (5.1, .10, .11), (6.4, .06, .06)):
        y += a * np.sin(2 * np.pi * note('A6') * ratio * t + r.rand() * 6) * np.exp(-t / d)
    y += np.sin(2 * np.pi * 980 * t) * np.exp(-t / .004) * .5 + r.randn(n) * np.exp(-t / .0012) * .5
    return fade(y * (1 - np.exp(-t / .00025)), 60) * g2
for t, g in ((SNAP + .10, .85), (SNAP + .29, 1.0)):
    b = bell(int(t * 100), g); add(sky, b, t, db(-13.5), .22); add(dry, b, t, db(-15), .22)
add(sky, sweep(1.15, lambda u: 220 + 1500 * u ** 1.5, lambda u: .95, hump(.45, 1.6, 1.8), 33), SNAP + .03, db(-16))
add(dry, thump(74, 38, .28), SNAP + .06, db(-9))

# ---- into the cloud, out into the night
add(sky, sweep(.95, lambda u: 300 + 2600 * u ** 2, lambda u: 1.0, hump(.72, 2.4, 1.2), 34), 9.05, db(-12))
puff = sweep(.85, lambda u: 210, lambda u: .9, hump(.45, 1.3, 1.5), 35)
add(sky, sweep(1.6, lambda u: 5200 * 2 ** (-1.6 * u), lambda u: .9, hump(.06, 1, 3), 36), 10.14, db(-23))
add(dry, thump(62, 36.7, .42), 10.2, db(-10.5))

# ---- push into the eye
w = PUSH[1] - 12.9
add(music, rise(12.9, PUSH[1], ['A3', 'E4', 'A4', 'D5', 'E5'], 1, .5, 9), 12.9, db(-14.5))
add(sky, sweep(w + .25, lambda u: 220 * 2 ** (3.0 * u ** 1.4), lambda u: .75, hump(w / (w + .25), 2.6, 1), 37), 12.9, db(-14))
add(dry, thump(92, 36.7, .22), PUSH[1], db(-9)); add(close, chime(note('D4'), .7), PUSH[1], db(-21)); add(close, chime(note('A4'), .5), PUSH[1] + .01, db(-26))

# ---------------------------------------------------------------- mix
wet_close = reverb(close, .38, .2, .004, 51); wet_sky = reverb(sky, 2.6, 1.1, .018, 52); wet_mus = reverb(music, 3.4, 1.3, .025, 53)
mix = close + .40 * wet_close + sky + .34 * wet_sky + music + .42 * wet_mus + dry
muf = curve((0, 0), (9.35, 0), (9.78, 1), (10.10, 1), (10.22, 0), (18, 0))
mix = mix * (1 - muf) + np.stack([band(c, 25, 420, .8) for c in mix]) * 1.1 * muf
add(mix, puff, 9.55, db(-12))
calm = curve((0, 0), (15.7, 0), (16.35, 1), (18, 1))     # the big tails must be gone by the time the eye is back
wash = .34 * wet_sky + sky; mix -= wash * calm * curve((0, 1), (18, 1)) * .85
wid = curve((0, .7), (4.6, .8), (6.3, 1.2), (9.4, 1.2), (9.9, .5), (10.25, 1.4), (12.6, 1.35), (16.1, .18), (16.6, .5), (18, .7))
m, s = (mix[0] + mix[1]) / 2, (mix[0] - mix[1]) / 2; s = band(s, 130, 20000); mix = np.stack([m + s * wid, m - s * wid])
mix = np.stack([band(c, 26, 16500, .5) for c in mix])
level = curve((0, db(9)), (1.6, db(8)), (3.4, db(5)), (4.6, db(2)), (5.6, 1), (5.9, db(-2)), (6.4, 1), (8.1, 1), (8.5, db(-3)), (9.4, db(-2.5)), (10.05, db(1)), (10.6, db(-1.5)), (12.8, db(-2.5)), (14.6, db(0)), (15.8, db(1)), (16.4, db(7)), (18, db(9)))
mix *= level

def lufs(x):  # BS.1770 integrated, measured on two passes of the loop
    y = np.concatenate([x, x], 1)
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y); y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y)
    h, q = int(.1 * SR), int(.4 * SR); p = np.array([(y[:, i:i + q] ** 2).mean(1).sum() for i in range(0, y.shape[1] - q, h)]); L = -.691 + 10 * np.log10(p + 1e-12)
    p = p[L > -70]; L = L[L > -70]; rel = -.691 + 10 * np.log10(p.mean()) - 10; return -.691 + 10 * np.log10(p[L > rel].mean())
def limit(x, ceil):  # circular look-ahead limiter on 4x oversampled peaks
    up = np.abs(resample_poly(np.concatenate([x[:, -256:], x, x[:, :256]], 1), 4, 1, axis=1)).max(0)[1024:1024 + 4 * N].reshape(N, 4).max(1)
    g = np.minimum(1, ceil / np.maximum(up, 1e-9)); k = int(.006 * SR) | 1
    g = minimum_filter1d(g, k, mode='wrap'); g = uniform_filter1d(g, k, mode='wrap'); f = np.fft.rfftfreq(N, 1 / SR)
    return x * np.minimum(g, 1)
gain = db(TARGET_LUFS - lufs(mix))
for _ in range(6): y = limit(mix * gain, db(PEAK_DB)); gain *= db(TARGET_LUFS - lufs(y))
y = limit(mix * gain, db(PEAK_DB)); y -= y.mean(1, keepdims=True)
os.makedirs('build', exist_ok=True)
pcm = np.round(y.T * 32767 + (rs.rand(N, 2) - rs.rand(N, 2)) * .5).astype(np.int16)
wavfile.write('build/sound.wav', SR, pcm); gr = 20 * np.log10(np.maximum(np.abs(y).max(0), 1e-6) / np.maximum(np.abs(mix * gain).max(0), 1e-6))[np.abs(y).max(0) > .05]
print('limiter: max %.1f dB, active on %.1f%% of samples' % (gr.min(), 100 * (gr < -.5).sum() / N)); print('build/sound.wav', pcm.shape, 'lufs %.2f' % lufs(y), 'gain dB %.1f' % (20 * np.log10(gain)))
