"""Sound tools. Every bus is a circle of exactly 45 s: what rings past the end comes back at the start, so the loop has no seam.
Samples: CC0 only (see fetch.py). Music box, choir, big bell, glass, whooshes and reverb are synthesised here."""
import os, json, re, hashlib
import numpy as np, soundfile as sf, scipy.fft as sfft
from functools import lru_cache
from events import SR, N
from index import SMP, IDX, ROOT
CACHE = os.path.join(ROOT, 'work', 'audio', 'cache'); os.makedirs(CACHE, exist_ok=True)
rfft = lambda x: sfft.rfft(np.asarray(x, np.float32), axis=0, workers=3)
irfft = lambda X: sfft.irfft(X, N, axis=0, workers=3)
R = json.load(open(IDX)); BY = {}
for r in R:
    if r['dir'] == 'tub': r['midi'], r['cents'] = r['name'], 6      # chimes: the strike note is the name, the index found an upper partial
    if r['dir'] == 'tub_low': r['midi'], r['cents'] = r['name'] + 12, 3
    if abs(r.get('cents', 0)) > 36: r['cents'] = 0
    BY.setdefault(r['dir'], []).append(r)
rng = np.random.default_rng(1916)
def reseed(k):
    global rng; rng = np.random.default_rng(k)
db = lambda x: 10 ** (np.asarray(x, float) / 20)
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def n(s):      # 'Bb4' to midi number, C4 = 60
    m = re.match(r'([A-G])([#b]?)(-?\d)$', s); return PC[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]] + 12 * (int(m[3]) + 1)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def bus(): return np.zeros((N, 2), np.float32)
def put(b, x, t, g=1., pan=0.):
    """Add mono or stereo x at time t, round the circle. pan from -1 to 1 with constant power."""
    if x.ndim == 1: x = x[:, None]
    a = (pan + 1) * np.pi / 4; w = np.array([np.cos(a), np.sin(a)], np.float32) * (np.sqrt(2) if x.shape[1] == 2 else 1); x = (x * w * g).astype(np.float32); i = int(round(t * SR)) % N
    while len(x):
        k = min(len(x), N - i); b[i:i + k] += x[:k]; x = x[k:]; i = 0
def cubic(x, pos):
    i = np.clip(pos.astype(np.int64), 1, len(x) - 3); f = (pos - i).astype(np.float32)[:, None]; a, b, c, d = x[i - 1], x[i], x[i + 1], x[i + 2]
    return b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))
@lru_cache(maxsize=400)
def raw(d, f, a, dur, rate, width):
    """Part of a sample from second a, dur seconds long after the change of speed."""
    p = os.path.join(SMP, d, f); sr = sf.info(p).samplerate; k = int((dur * rate + .02) * sr) + 8; x = sf.read(p, start=max(int(a * sr) - 1, 0), frames=k, dtype='float32', always_2d=True)[0]
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    m = x.mean(1, keepdims=True); x = m + (x - m) * width; step = rate * sr / SR; pos = 1 + np.arange(min(int(dur * SR), int((len(x) - 4) / step))) * step; return cubic(x, pos)
def pick(d, m, lay, rr):
    L = BY[d]; best = min(abs(r['midi'] - m) for r in L); L = sorted([r for r in L if abs(r['midi'] - m) == best and r['midi'] == min((q['midi'] for q in L if abs(q['midi'] - m) == best))], key=lambda r: r['rms']); h = len(L) // 2 or 1
    L = L if len(L) == 1 else (L[:h] if lay == 0 else L[h:]); return L[rr % len(L)]
def sus(b, d, m, t0, t1, lv, lay=1, att=.08, rel=.25, skip=.14, pan=0., rr=0, width=.8):
    """Held note. lv is the level in dB or (start, end) or (start, middle, end)."""
    m = n(m) if isinstance(m, str) else m; r = pick(d, m, lay, rr); rate = 2 ** ((m - r['midi'] - r['cents'] / 100) / 12); t0 -= att * .45; dur = t1 - t0 + rel; x = raw(d, r['file'], r['on'] + skip, round(dur, 4), rate, width); k = len(x); t = np.arange(k) / SR
    e = np.clip(t / att, 0, 1); e = e * e * (3 - 2 * e); u = np.clip((k / SR - t) / rel, 0, 1); e *= u * u * (3 - 2 * u); lv = np.atleast_1d(np.asarray(lv, float)); g = db(np.interp(t / (t1 - t0), np.linspace(0, 1, len(lv)), lv))
    s = np.sqrt(np.mean(x[:int(.8 * k) + 1] ** 2)) + 1e-9; put(b, x * (e * g / s)[:, None], t0, 1, pan)
def pluck(b, d, m, t, lv, lay=1, rr=0, pan=0., dur=2.5, rel=.4, width=.7, rate=1.):
    m = n(m) if isinstance(m, str) else m; r = pick(d, m, lay, rr); sp = 2 ** ((m - r['midi'] - r['cents'] / 100) / 12) * rate; x = raw(d, r['file'], r['on'], dur, sp, width); k = len(x); e = np.clip((k - np.arange(k)) / (rel * SR), 0, 1) ** 2 * np.clip(np.arange(k) / (SR * (.012 if r['a50'] > .02 else .0005)), 0, 1); put(b, x * e[:, None], t - max(min(r['a50'] / sp, .09) - .004, 0), db(lv) / r['rms'], pan)
def hit(b, d, pat, t, lv, pan=0., rate=1., dur=4., rel=.5, a=None, width=.8, att=0., rr=0, peak_at=False):
    """Unpitched sample by file name. peak_at puts the loudest moment on t (for swells)."""
    L = [r for r in BY[d] if re.search(pat, r['file'])]; r = L[rr % len(L)]; st = r['on'] if a is None else a
    if peak_at: dur0 = (r['t_peak'] - st) / rate; dur = dur0 + dur; t = t - dur0
    elif a is None: t = t - max(min(r['a50'] / rate, .05) - .004, 0)
    x = raw(d, r['file'], st, dur, rate, width); k = len(x); e = np.clip((k - np.arange(k)) / (rel * SR), 0, 1) ** 2 * np.clip(np.arange(k) / (SR * (.008 if r['a50'] > .02 or a is not None else .0005)), 0, 1)
    if att: e = e * np.clip(np.arange(k) / (att * SR), 0, 1) ** 2
    put(b, x * e[:, None], t, db(lv) / r['rms'], pan)
# ---- synthesised instruments
def musicbox(b, m, t, lv, pan=0., ring=1.):
    """Steel comb tooth: a clamped bar has partials at 1, 6.27 and 17.5 times the pitch. Two close modes beat slowly."""
    m = n(m) if isinstance(m, str) else m; f = hz(m); T60 = 1.75 * ring * (hz(79) / f) ** .6; k = int(min(T60 * 1.1, 4.5) * SR); t_ = np.arange(k) / SR; y = np.zeros((k, 2)); s = rng.uniform(-1, 1, 6)
    for r, a, T, det in ((1, 1., 1., .22), (1.0004, .42, .8, -.3), (2.003, .16, .45, .2), (3.01, .05, .3, 0), (6.27, .11, .10, 0), (17.55, .03, .03, 0)):
        fr = f * r + det
        if fr > 17000: continue
        w = a * np.exp(-6.9 * t_ / (T60 * T)); ph = 2 * np.pi * fr * t_; y[:, 0] += w * np.sin(ph + s[0]); y[:, 1] += w * np.sin(ph + s[0] + .5 * s[1])
    p = np.exp(-t_ * 900) * rng.normal(0, 1, k); p = np.convolve(p, [.25, .5, .25], 'same') * .10; y += p[:, None]; a = np.minimum(1, t_ / .0012); e = np.clip((k - np.arange(k)) / (.3 * SR), 0, 1); put(b, y * (a * e)[:, None], t, db(lv), pan)
def celesta(b, m, t, lv, pan=0., soft=1.):
    """Felt hammer on a steel plate above a wooden box: round fundamental, a little of the 2nd and 4th partial. A soft CC0 glockenspiel sample gives the real attack."""
    m = n(m) if isinstance(m, str) else m; f = hz(m); T60 = 1.15 * (hz(79) / f) ** .5; k = int(min(1.1 * T60, 4) * SR); t_ = np.arange(k) / SR; y = np.zeros(k)
    for r, a, T in ((1, 1., 1.), (2.0, .10, .6), (3.98, .10, .22), (6.7, .03, .08)):
        if f * r < 16000: y += a * np.exp(-6.9 * t_ / (T60 * T)) * np.sin(2 * np.pi * f * r * t_ + rng.uniform(0, 6))
    y *= np.minimum(1, t_ / .003) * np.clip((k - np.arange(k)) / (.3 * SR), 0, 1); put(b, y, t, db(lv), pan)
    if m >= 77: pluck(b, 'glock', m, t, lv - 9 * soft, 0, pan=pan, dur=.9, rel=.6)
FORM = dict(oo=((330, 0, 70), (720, -11, 90), (2500, -34, 170), (3400, -38, 200)), ah=((760, 0, 95), (1180, -5, 110), (2750, -19, 170), (3450, -23, 200), (4600, -33, 300)), oh=((450, 0, 80), (820, -7, 95), (2600, -28, 170), (3400, -31, 200)))
def choir(b, m, t0, t1, lv, vow='oo', voices=6, att=.16, rel=.45, spread=.7, pan=0., seed=0):
    """Singers one by one: harmonics of a soft voice source under vowel formants, each singer with an own pitch error, vibrato, onset and place."""
    m = n(m) if isinstance(m, str) else m; lv = np.atleast_1d(np.asarray(lv, float)); d = round(t1 - t0, 4); T_ = d + rel + .1; key = os.path.join(CACHE, hashlib.md5(repr(('v1', int(m), d, vow, voices, att, rel, spread, pan, seed, int(t0 * 10), FORM[vow])).encode()).hexdigest() + '.npy')
    if not os.path.exists(key): np.save(key, _sing(m, d, T_, vow, voices, att, rel, spread, pan, int(m * 1000 + int(t0 * 10) * 97 + seed)))
    out = np.load(key); g = db(np.interp(np.arange(len(out)) / SR / d, np.linspace(0, 1, len(lv)), lv)); put(b, out * (g / np.sqrt(voices))[:, None], t0 - att * .35)
def _sing(m, d, T_, vow, voices, att, rel, spread, pan, seed):
    r_ = np.random.default_rng(seed); k = int(T_ * SR); out = np.zeros((k, 2)); tt = np.arange(k) / SR; ctl = np.linspace(0, T_, max(int(T_ * 40), 4))
    for v in range(voices):
        on = r_.uniform(0, .045); f0 = hz(m); noise = np.interp(tt, ctl, np.convolve(r_.normal(0, 1, len(ctl) + 8), np.ones(9) / 3, 'valid')); vib = np.clip((tt - on - .15) / .5, 0, 1) * np.sin(2 * np.pi * (r_.uniform(4.7, 5.9) * tt + r_.uniform()) + .5 * noise); cents = r_.normal(0, 7) + r_.uniform(9, 19) * vib + 5 * noise - 35 * np.exp(-(tt - on).clip(0) / .05) * r_.uniform(0, 1)
        z = np.exp(1j * (2 * np.pi * np.cumsum(f0 * 2 ** (cents / 1200)) / SR + r_.uniform(0, 6))).astype(np.complex64); sc = r_.uniform(.95, 1.06) * (1.08 if m > 65 else .93); K = int(min(7500 / f0, 40)); y = np.zeros(k, np.float32); zk = np.ones(k, np.complex64); tilt = 1.25 if vow == 'oo' else 1.0; fl = np.clip(.9 + .10 * noise, .5, 1.3)
        for h in range(1, K + 1):
            zk = zk * z; fr = h * f0; g = sum(db(a) / np.sqrt(1 + ((fr - F * sc) / (B * 1.3)) ** 2) for F, a, B in FORM[vow]) + (.30 if h == 1 else .0); y += (g / h ** tilt) * (zk * np.exp(1j * r_.uniform(0, 6)).astype(np.complex64)).imag * (fl if h > 3 else 1)
        br = r_.normal(0, 1, k); br = np.convolve(br, np.hanning(14) / 7, 'same') * .012; y = y / (np.sqrt(np.mean(y ** 2)) + 1e-9) + br
        e = np.clip((tt - on) / (att * r_.uniform(.8, 1.3)), 0, 1); e = e * e * (3 - 2 * e); u = np.clip((T_ - .05 - r_.uniform(0, .05) - tt) / rel, 0, 1); y = y * e * u * u; p = np.clip(pan + spread * (2 * (v + .5) / voices - 1), -1, 1); a = (p + 1) * np.pi / 4; out[:, 0] += y * np.cos(a); out[:, 1] += y * np.sin(a)
    return out.astype(np.float32)
def bell(b, m, t, lv, pan=0., T60=7., bright=1., third=1.19):
    """Big bronze bell with the partials of a tuned church bell: hum, prime, minor third, fifth, octave."""
    m = n(m) if isinstance(m, str) else m; f = hz(m); k = int(T60 * SR); t_ = np.arange(k) / SR; y = np.zeros((k, 2))
    for r, a, T in ((.5, .55, 1.), (1, .8, .75), (third, .55, .6), (1.5, .25, .45), (2, 1., .5), (2.51, .35, .28), (3.01, .38, .24), (4.17, .30 * bright, .16), (5.43, .2 * bright, .1), (6.8, .13 * bright, .07), (8.2, .08 * bright, .05)):
        w = a * np.exp(-6.9 * t_ / (T60 * T)); ph = rng.uniform(0, 6); d = .25 * r; y[:, 0] += w * (np.sin(2 * np.pi * (f * r - d) * t_ + ph) + .5 * np.sin(2 * np.pi * (f * r + d) * t_)); y[:, 1] += w * (np.sin(2 * np.pi * (f * r - d) * t_ + ph + .6) + .5 * np.sin(2 * np.pi * (f * r + d) * t_ + 1))
    s = np.exp(-t_ * 220) * rng.normal(0, 1, k) * .5; y += np.convolve(s, np.ones(6) / 6, 'same')[:, None]; put(b, y * (np.minimum(1, t_ / .002) * np.clip((k - np.arange(k)) / (.5 * SR), 0, 1))[:, None] * .4, t, db(lv), pan)
def glass(b, m, t0, t1, lv, pan=0., att=.5, rel=.9):
    """Rubbed wine glass: almost a pure tone, with slow uneven friction."""
    m = n(m) if isinstance(m, str) else m; f = hz(m); T_ = t1 - t0 + rel; k = int(T_ * SR); t_ = np.arange(k) / SR; y = np.zeros((k, 2))
    for c in (0, 1):
        am = 1 + .22 * np.sin(2 * np.pi * rng.uniform(3.2, 4.6) * t_ + rng.uniform(0, 6)) + .15 * np.sin(2 * np.pi * rng.uniform(.6, 1.2) * t_ + rng.uniform(0, 6)); ph = 2 * np.pi * (f + (-.35, .35)[c]) * t_ + rng.uniform(0, 6); y[:, c] = am * (np.sin(ph) + .06 * np.sin(2 * ph + 1) + .025 * np.sin(3 * ph)) 
    e = np.clip(t_ / att, 0, 1); u = np.clip((T_ - t_) / rel, 0, 1); put(b, y * (e * e * (3 - 2 * e) * u * u)[:, None], t0, db(lv), pan)
# ---- filters on the circle. All in the frequency domain, so they have no start and no end.
FR = np.fft.rfftfreq(N, 1 / SR)
def shape(x, G): return irfft(rfft(x) * (G[:, None] if G.ndim == 1 else G)).astype(np.float32)
def hp(f, o=2): return 1 / np.sqrt(1 + (f / np.maximum(FR, 1e-3)) ** (2 * o))
def lp(f, o=2): return 1 / np.sqrt(1 + (FR / f) ** (2 * o))
def bell_eq(f, g, q): return db(g / (1 + ((np.maximum(FR, 1) / f - f / np.maximum(FR, 1)) * q) ** 2))
def shelf(f, g): return db(g / (1 + (f / np.maximum(FR, 1)) ** 2))
def room(rt=2.6, pre=.022, size=1., dark=5200., seed=5, early=.6):
    """Impulse response spectrum of a hall: scattered first reflections, then noise that dies faster in the treble."""
    r_ = np.random.default_rng(seed); k = int(min(rt * 1.25, 6) * SR); h = np.zeros((N, 2)); t = np.arange(k) / SR
    for c in (0, 1):
        X = np.fft.rfft(r_.normal(0, 1, k)); fr = np.fft.rfftfreq(k, 1 / SR); y = np.zeros(k); ed = [0, 180, 500, 1400, 3500, 8000, 24000]
        for a, b_, m in zip(ed[:-1], ed[1:], (1.12, 1.08, 1., .82, .55, .32)): w = ((fr >= a) & (fr < b_)).astype(float); y += np.fft.irfft(X * w, k) * np.exp(-6.9 * t / (rt * m))
        y *= np.clip(t / (.03 * size), 0, 1) ** .5; y /= np.sqrt(np.sum(y ** 2)); p = int(pre * SR); h[p:p + k, c] += y
        for j in range(10): d = pre * .5 + size * r_.uniform(.004, .075); h[int(d * SR), c] += early * r_.choice((-1, 1)) * np.exp(-d * 22) / 3.2
    return rfft(h) * (lp(dark, 1) * hp(120, 1))[:, None]
def smooth(x, sec):
    """Gaussian smoothing round the circle."""
    G = np.exp(-.5 * (2 * np.pi * FR * sec) ** 2); return irfft(rfft(x) * G)
def curve(pts):
    """Level curve in dB through (second, dB) points, round the circle."""
    p = sorted(pts); return db(np.interp(np.arange(N) / SR, [a for a, _ in p], [b for _, b in p], period=N / SR)).astype(np.float32)
