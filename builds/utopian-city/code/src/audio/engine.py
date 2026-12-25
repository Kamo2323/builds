"""Sampler, rooms and mix tools. Everything works on float32 stereo buffers that start PRE seconds before the picture, so held notes and reverb are already sounding at frame 0."""
import json, zlib
import numpy as np
from pathlib import Path
from scipy import ndimage
from scipy.signal import butter, sosfilt, sosfiltfilt, oaconvolve, resample_poly
SR = 48000; PRE = 1.5; DUR = 30.0; N = int(round((PRE + DUR) * SR))
CACHE = Path(__file__).resolve().parents[2] / 'assets' / 'audio' / 'cache'
db = lambda d: 10.0 ** (np.asarray(d, float) / 20)
hz = lambda m: 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)
buf = lambda: np.zeros((N, 2), np.float32)
tt = np.arange(N) / SR - PRE                       # picture time of every frame
def rng(seed): return np.random.Generator(np.random.PCG64(seed))
# ------------------------------------------------------------------ filters
def sos(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=0).astype(np.float32)
def lp(x, f, o=2): return sos(x, 'lp', f, o)
def hp(x, f, o=2): return sos(x, 'hp', f, o)
def bp(x, a, b, o=2): return sos(x, 'bp', [a, b], o)
def biquad(x, kind, f, gain, q=.8):
    A = 10 ** (gain / 40); w = 2 * np.pi * f / SR; c, s = np.cos(w), np.sin(w); al = s / (2 * q)
    if kind == 'peak': b, a = [1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A]
    else:
        g = 1 if kind == 'low' else -1; r = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - g * (A - 1) * c + r), g * 2 * A * ((A - 1) - g * (A + 1) * c), A * ((A + 1) - g * (A - 1) * c - r)]
        a = [(A + 1) + g * (A - 1) * c + r, g * -2 * ((A - 1) + g * (A + 1) * c), (A + 1) + g * (A - 1) * c - r]
    return sosfilt(np.r_[b, a][None] / a[0], x, axis=0).astype(np.float32)
def sweep_filter(x, fc, kind='lp', hop=256, slope=2.0):
    """Lowpass, highpass or bandpass whose frequency follows fc (one value per frame of x), done in the short-time spectrum."""
    W = 2048; x = np.asarray(x, np.float32); mono = x.ndim == 1; x = x[:, None] if mono else x; n = len(x); hop = W // 4; w = np.hanning(W + 1)[:W]; y = np.zeros((n + 2 * W, x.shape[1]), np.float32); xp = np.pad(x, ((W, W), (0, 0))); f = np.fft.rfftfreq(W, 1 / SR)[:, None]; f[0] = 1
    for i in range(0, n + W, hop):
        c = fc[min(max(i - W // 2, 0), n - 1)]; r = (f / c) ** 2
        H = 1 / np.sqrt(1 + r ** slope) if kind == 'lp' else 1 / np.sqrt(1 + r ** -slope) if kind == 'hp' else 1 / np.sqrt(1 + (3.0 * (np.sqrt(r) - 1 / np.sqrt(r))) ** 2)
        y[i:i+W] += np.fft.irfft(np.fft.rfft(xp[i:i+W] * w[:, None], axis=0) * H, W, axis=0) * w[:, None] / 1.5
    y = y[W:W+n]; return y[:, 0] if mono else y
# ------------------------------------------------------------------ placing sound
def pan(x, p, width=1.0):
    """Constant-power placement. p is -1 left to 1 right, a number or one value per frame. width narrows a stereo source."""
    if x.ndim == 1: x = np.stack([x, x], 1)
    m = x.mean(1, keepdims=True); x = m + (x - m) * width; a = (np.asarray(p, float) + 1) * np.pi / 4; return (x * np.stack([np.cos(a), np.sin(a)], -1).reshape(-1, 2) * np.sqrt(2)).astype(np.float32)
def add(bus, x, t, g=1.0):
    if bus is None: return
    i = int(round((t + PRE) * SR)); a, b = max(0, i), min(N, i + len(x))
    if b > a: bus[a:b] += x[a-i:b-i] * g
def fade(x, a=.005, b=.02):
    x = x.copy(); n, m = min(len(x), int(a * SR)), min(len(x), int(b * SR)); sh = (lambda v: v[:, None]) if x.ndim == 2 else (lambda v: v)
    if n: x[:n] *= sh(.5 - .5 * np.cos(np.pi * np.arange(n) / n))
    if m: x[-m:] *= sh(.5 + .5 * np.cos(np.pi * (np.arange(m) + 1) / m))
    return x
def curve(pts, t=None):
    """Smooth automation through (time, value) points."""
    t = tt if t is None else t; T, V = zip(*pts); return np.interp(t, np.maximum.accumulate(T), V)      # a moved cue may bring two points out of order: the later one waits
# ------------------------------------------------------------------ sampler
class Bank:
    def __init__(s): s.r = {}; s.m = {}; s.last = {}
    def load(s, n):
        if n not in s.r: s.r[n] = json.loads((CACHE / f'{n}.json').read_text()); s.m[n] = np.memmap(CACHE / f'{n}.i16', np.int16, 'r').reshape(-1, 2)
        return s.r[n]
    def pick(s, n, midi, layer, g, near=0, who=None, spread=1.6):
        r = [a for a in s.load(n) if a['layer'] == layer and (who is None or a['who'] == who)] or [a for a in s.load(n) if who is None or a['who'] == who]
        d = np.array([abs(a['midi'] - midi) for a in r]); c = np.nonzero(d <= d.min() + spread)[0]        # near ties take turns, so repeats never use the same take twice in a row
        c = c[np.argsort(d[c] + g.uniform(0, .4, len(c)))]; key = (n, round(midi)); k = c[near % len(c)]
        if near == 0 and len(c) > 1 and s.last.get(key) == k: k = c[1]
        s.last[key] = k; return r[k]
    def raw(s, n, a, start, length):
        """Source frames start..start+length, extended with a crossfaded loop when the player stopped earlier."""
        m = s.m[n]; hold = max(a['hold'] - 2400, 4800); x = m[a['at'] + start:a['at'] + min(a['n'], start + length)].astype(np.float32) * a['scale']
        if start + length <= hold or a['hold'] >= a['n'] and start + length <= a['n']: return x
        x = x[:max(1, hold - start)]; L0 = min(int((a['lead'] + .35) * SR), hold // 3); xf = min(12000, (hold - L0) // 3); f = np.sqrt(np.linspace(0, 1, xf, dtype=np.float32))[:, None]
        seg = m[a['at'] + L0:a['at'] + hold].astype(np.float32) * a['scale']
        while len(x) < length:
            if len(x) < xf: x = np.concatenate([x, seg]); continue
            x[-xf:] = x[-xf:] * f[::-1] + seg[:xf] * f; x = np.concatenate([x, seg[xf:]])
        return x[:length]
    def shift(s, x, ratio, n):
        """Play x at a pitch ratio with cubic spline interpolation."""
        p = np.arange(n) * ratio if np.isscalar(ratio) else np.concatenate([[0], np.cumsum(ratio[:n-1])]); k = min(len(x), int(p[-1]) + 8); y = np.empty((n, 2), np.float32)
        for c in (0, 1): y[:, c] = ndimage.map_coordinates(x[:k, c], p[None], order=3, mode='constant')
        return y
B = Bank()
def sus(bus, inst, midi, t, dur, dyn=.6, g=1.0, att=.05, rel=.18, p=0.0, width=.8, seed=0, near=0, who=None, cents=0.0, bend=None, floor=-26.0, hum=.006, swell=.07):
    """Held note. dyn: loudness 0..1, a number or a function of picture time; it moves both the level and the soft/loud recordings. att: how long the attack may take. swell: each note breathes a little by itself."""
    if bus is None: return
    R = rng(zlib.crc32(repr((inst, round(midi * 10), round(t * 1000), seed, near)).encode())); t = t + R.normal(0, hum) if hum else t; L = 1 + max(a['layer'] for a in B.load(inst)); n = int((att + dur + rel) * SR); tm = np.arange(n) / SR + t - att
    d = dyn(tm) if callable(dyn) else np.full(n, float(dyn))
    if dur > .45 and swell: u = np.clip((tm - t) / dur, 0, 1); d = d + swell * (np.sin(np.pi * u ** .8) - .45) * min(1, dur) + .02 * np.sin(2 * np.pi * (tm * R.uniform(.7, 1.3) + R.random()))
    d = np.clip(d, 0, 1).astype(np.float32); lay = d * (L - 1); out = np.zeros((n, 2), np.float32); cents = cents + R.normal(0, 2.5)
    for l in range(L):
        w = np.clip(1 - np.abs(lay - l), 0, 1)
        if w.max() < .02: continue
        a = B.pick(inst, midi, l, R, near, who); lead = a['lead']; skip = max(0., lead - att); late = max(0., att - lead); r = 2 ** ((midi - a['midi'] + cents / 100) / 12)
        ratio = r if bend is None else r * 2 ** (bend(tm) / 12); need = int(np.max(ratio) * n) + 16; k = int(late * SR); x = B.raw(inst, a, int(skip * SR), need); y = B.shift(x, ratio, n - k) if np.isscalar(ratio) else B.shift(x, ratio[k:], n - k)
        q = min(len(y), int(max(.012, min(att, .30) * .8) * SR)); y[:q] *= (.5 - .5 * np.cos(np.pi * np.arange(q) / q))[:, None] ** (1.0 if skip > .02 else .5); out[k:] += y * (a['gain'] * np.sqrt(w[k:]))[:, None]
    m = int(rel * SR); out[-m:] *= (np.linspace(1, 0, m) ** 1.6)[:, None]; out *= (db(floor * (1 - d)) * g)[:, None].astype(np.float32); add(bus, pan(out, p, width), t - att)
def hit(bus, inst, midi, t, dyn=.7, g=1.0, dur=None, rel=.12, p=0.0, width=.9, seed=0, cents=0.0, hum=.004, floor=-24.0, who=None, near=0, maxlen=5.0, soft=0.0):
    """Struck, plucked or very short note, lined up on its attack."""
    if bus is None: return
    R = rng(zlib.crc32(repr((inst, round(midi * 10), round(t * 1000), seed, near)).encode())); t = t + R.normal(0, hum) if hum else t; L = 1 + max(a['layer'] for a in B.load(inst)); l = int(np.clip(np.floor(dyn * L), 0, L - 1)); a = B.pick(inst, midi, l, R, near, who, 2.1); r = 2 ** ((midi - a['midi'] + (cents + R.normal(0, 1.5)) / 100) / 12)
    n = min(int(a['n'] / r) - 8, int(maxlen * SR)); n = n if dur is None else min(n, int((dur + rel) * SR)); x = B.raw(inst, dict(a, hold=a['n']), 0, int(n * r) + 16); y = B.shift(x, r, n)
    if soft: q = int(soft * SR); y[:q] *= np.linspace(0, 1, q)[:, None]
    m = min(n, int((rel if dur is not None else .05) * SR)); y[-m:] *= (np.linspace(1, 0, m) ** 1.5)[:, None]; add(bus, pan(y * a['gain'] * db(floor * (1 - dyn)).astype(np.float32) * g, p, width), t - a['lead'] / r)
def section(bus, inst, midi, t, dur, dyn=.6, g=1.0, n=2, spread=.25, p=0.0, **k):
    """Several desks of the same instrument: different takes, slightly apart in time, pitch and place."""
    for i in range(n): o = 0 if n == 1 else 2 * i / (n - 1) - 1; sus(bus, inst, midi, t + (.008 * i), dur, dyn, g / n ** .6, p=p + spread * o, near=i, seed=i, cents=(0, 6, -6, 9, -8)[i % 5], **k)
# ------------------------------------------------------------------ rooms
def room(rt, size, predelay=.018, early=.5, late=1.0, bright=1.0, seed=1, length=None):
    """Impulse response: geometric early reflections of a box-shaped hall plus a dense tail that decays faster at high frequencies. rt = seconds at (low, mid, high)."""
    R = rng(seed); L = np.array(size, float); n = int((length or rt[0] * 1.15 + .1) * SR); h = np.zeros((n, 2)); src = L * [.5, .30, .22] + [.7, 0, 0]; mic = L * [.5, .68, .25]; c = 343.0; lev = {}
    for i in np.ndindex(9, 9, 5):
        o = np.array(i) - [4, 4, 2]
        im = np.where(o % 2 == 0, o * L + src, (o + 1) * L - src); v = im - mic; d = np.linalg.norm(v); k = int(np.abs(o).sum())
        if k == 0 or d / c > .16: continue
        for ch, sx in ((0, -.6), (1, .6)):
            e = np.linalg.norm(im - (mic + [sx, 0, 0])); a = .84 ** k / e * L[1] * .4 * (1 + .6 * sx * v[0] / d); j = (e - np.linalg.norm(src - mic)) / c * SR; q = lev.setdefault(min(k, 5), np.zeros((n, 2))); q[int(j) % n, ch] += a * (1 - j % 1); q[(int(j) + 1) % n, ch] += a * (j % 1)
    for k, q in lev.items(): h += lp(q, 14000 * bright / (1 + .5 * k), 1)
    t = np.arange(n) / SR; z = R.normal(size=(n, 2)); tail = np.zeros((n, 2)); ed = [45, 125, 250, 500, 1000, 2000, 4000, 8000, 15000]
    for a, b in zip(ed[:-1], ed[1:]):
        f = np.sqrt(a * b); T = np.interp(np.log2(f), np.log2([100, 900, 7000]), rt); tail += sosfiltfilt(butter(2, [a, b], 'bp', fs=SR, output='sos'), z, axis=0) * (10 ** (-3 * t / T))[:, None] * (1.0 if f < 4000 else bright * .8)
    tail *= np.clip((t - .012) / .07, 0, 1)[:, None] ** 1.5; h = h / np.sqrt((h ** 2).sum() + 1e-9) * early + tail / np.sqrt((tail ** 2).sum()) * late
    k = int(predelay * SR); return np.concatenate([np.zeros((k, 2)), h])[:n].astype(np.float32) / np.sqrt(2)
def verb(x, ir): return oaconvolve(x, ir, axes=0)[:len(x)].astype(np.float32)
# ------------------------------------------------------------------ loudness, dynamics, limiter
def kweight(x):
    y = sosfilt(np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585], [1, -2, 1, 1, -1.99004745483398, .99007225036621]]), x, axis=0); return y
def loudness(x, win=.4, hop=.1):
    y = kweight(x); p = np.concatenate([[0], np.cumsum((y ** 2).sum(1))]); w, h = int(win * SR), int(hop * SR); i = np.arange(0, len(x) - w + 1, h); return -0.691 + 10 * np.log10((p[i + w] - p[i]) / w + 1e-12), i / SR + win / 2
def integrated(x):
    l, _ = loudness(x); l = l[l > -70]; g = 10 * np.log10(np.mean(10 ** (l / 10))) - 10; return 10 * np.log10(np.mean(10 ** (l[l > g] / 10)))
def truepeak(x): return 20 * np.log10(max(np.abs(resample_poly(x[:, c], 4, 1)).max() for c in (0, 1)) + 1e-12)
def follow(e, att, rel):
    """Attack/release smoothing of a gain-reduction signal in dB, on a 1 ms grid."""
    y = np.empty_like(e); s = 0.0; a, r = np.exp(-1 / (att * 1000)), np.exp(-1 / (rel * 1000))
    for i, v in enumerate(e): c = a if v > s else r; s = c * s + (1 - c) * v; y[i] = s
    return y
def compress(x, thr, ratio, att=.02, rel=.25, knee=8.0, key=None):
    k = SR // 1000; n = len(x) // k; e = 10 * np.log10((kweight(x if key is None else key)[:n * k] ** 2).sum(1).reshape(n, k).mean(1) + 1e-10); e = 10 * np.log10(ndimage.uniform_filter1d(10 ** (e / 10), 15)); o = e - thr
    gr = np.where(o < -knee / 2, 0, np.where(o > knee / 2, o, (o + knee / 2) ** 2 / (2 * knee))) * (1 - 1 / ratio); g = follow(gr, att, rel); return x * db(-np.interp(np.arange(len(x)), np.arange(n) * k + k / 2, g))[:, None].astype(np.float32), g
def limiter(x, ceil=-1.2, look=.004, rel=.08):
    """Look-ahead limiter that works on the 4x oversampled peak."""
    pk = np.max([np.abs(resample_poly(x[:, c], 4, 1)).reshape(-1, 4).max(1) for c in (0, 1)], 0)[:len(x)]; w = int(look * SR); need = np.maximum(1.0, pk / db(ceil)); need = ndimage.maximum_filter1d(need, 2 * w + 1); d = 20 * np.log10(need)
    k = 48; m = len(d) // k; dm = d[:m * k].reshape(m, k).max(1); y = np.empty(m); s = 0.0; r = np.exp(-k / (rel * SR))
    for i, v in enumerate(dm): s = max(v, s * r); y[i] = s
    g = np.interp(np.arange(len(x)), np.arange(m) * k + k / 2, y); g = np.maximum(g, d); g = ndimage.uniform_filter1d(g, w); return x * db(-g)[:, None].astype(np.float32), g
def save(path, x, bits=24):
    import wave
    x = np.clip(x, -1, 1 - 2 ** -23); d = rng(5).uniform(-1, 1, x.shape) * 2 ** -24 if bits == 24 else 0; q = np.round((x + d) * (2 ** 23 - 1)).astype('<i4'); q = np.clip(q, -2 ** 23, 2 ** 23 - 1)
    with wave.open(str(path), 'wb') as w: w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(q.astype('<i4').view(np.uint8).reshape(-1, 4)[:, :3].tobytes())
