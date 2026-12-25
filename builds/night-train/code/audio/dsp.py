import numpy as np
from scipy import signal as sg
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from cues import SR, END
N = int(SR * (END + 4.5))          # tails are kept past the end, then trimmed
TAU = 2 * np.pi
NAMES = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def m(n):
    """'F#5' -> 78"""
    if not isinstance(n, str): return n
    p = NAMES[n[0]]; i = 1
    while n[i] in '#b': p += 1 if n[i] == '#' else -1; i += 1
    return p + 12 * (int(n[i:]) + 1)
def hz(n): return 440.0 * 2 ** ((m(n) - 69) / 12)
def db(x): return 10 ** (x / 20)
def T(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2): return sg.sosfilt(sg.butter(o, [lo, min(hi, SR * .49)], 'band', fs=SR, output='sos'), x, axis=0)
def lp(x, f, o=2): return sg.sosfilt(sg.butter(o, f, 'low', fs=SR, output='sos'), x, axis=0)
def hp(x, f, o=2): return sg.sosfilt(sg.butter(o, f, 'high', fs=SR, output='sos'), x, axis=0)
def smooth(x, ms): n = max(1, int(ms * SR / 1000)); return uniform_filter1d(uniform_filter1d(x, n, axis=0, mode='nearest'), n, axis=0, mode='nearest')
def env(t, keys): k = np.asarray(keys, float); return np.interp(t, k[:, 0], k[:, 1])
def fades(x, a=.003, b=.01):
    x = x.copy(); na, nb = min(len(x), int(a * SR)), min(len(x), int(b * SR))
    if na: x[:na] = (x[:na].T * np.sin(np.linspace(0, np.pi / 2, na)) ** 2).T
    if nb: x[-nb:] = (x[-nb:].T * np.cos(np.linspace(0, np.pi / 2, nb)) ** 2).T
    return x
def wander(n, rate, rng):
    """Smooth random curve, unit variance, moving about `rate` times a second."""
    k = max(4, int(n / SR * rate) + 5); p = rng.standard_normal(k + 3); x = np.arange(n) / SR * rate; i = np.minimum(x.astype(int), k - 1); f = x - i
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[np.minimum(i + 3, k + 2)]
    return .5 * ((2 * b) + (-a + c) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (-a + 3 * b - 3 * c + d) * f ** 3)
class Stem:
    def __init__(s): s.x = np.zeros((N, 2), np.float32)
    def add(s, y, t, pan=0., g=1.):
        """Adds mono (panned, equal power) or stereo audio at time t."""
        i = int(round(t * SR)); y = np.asarray(y)
        if i < 0: y = y[-i:]; i = 0
        n = min(len(y), N - i)
        if n <= 0: return
        if y.ndim == 1: a = (np.clip(pan, -1, 1) + 1) * np.pi / 4; s.x[i:i + n, 0] += (y[:n] * (np.cos(a) * g)).astype(np.float32); s.x[i:i + n, 1] += (y[:n] * (np.sin(a) * g)).astype(np.float32)
        else: s.x[i:i + n] += (y[:n] * g).astype(np.float32)
def modal(fr, am, t60, dur, rng=None, atk=0.0004):
    """Sum of ringing modes. Each partial is only computed while it is audible."""
    n = int(round(dur * SR)); y = np.zeros(n); ph = rng.uniform(0, TAU, len(fr)) if rng is not None else np.zeros(len(fr))
    for f, a, d, p in zip(fr, am, t60, ph):
        if f > SR * .45 or abs(a) < 1e-6: continue
        k = min(n, int(d * 1.35 * SR) + 64); t = np.arange(k) / SR; y[:k] += a * np.exp(-6.9078 * t / d) * np.sin(TAU * f * t + p) * np.minimum(1, (k - np.arange(k)) / 400)
    if atk: k = max(1, int(atk * SR)); y[:k] *= np.linspace(0, 1, k)
    return y
def noise_tv(dur, gain, rng, stereo=True, corr=.35, nper=1024):
    """Noise whose spectrum changes over time. gain(f, t) -> amplitude, broadcast over (F,1) and (1,T)."""
    n = int(dur * SR); hop = nper // 4; out = []; base = rng.standard_normal(n + nper)
    for c in range(2 if stereo else 1):
        x = base * np.sqrt(corr) + rng.standard_normal(n + nper) * np.sqrt(1 - corr) if stereo else base
        f, t, Z = sg.stft(x, SR, nperseg=nper, noverlap=nper - hop); Z *= gain(f[:, None], t[None, :]); _, y = sg.istft(Z, SR, nperseg=nper, noverlap=nper - hop); out.append(y[:n])
    return np.stack(out, 1) if stereo else out[0]
def bump(f, fc, w): return np.exp(-(np.log2(np.maximum(f, 1.) / fc) / w) ** 2)
def moving(s, dist, t0=0.0, ref=3.0, c=343.0):
    """Doppler and distance loss: s is what the source emits from film time t0, dist(t) metres."""
    t = np.arange(len(s)) / SR + t0; r = dist(t); return np.interp(t - r / c, t, s, left=0) * ref / np.maximum(r, ref * .6)
def far(x, r_db): return x * db(r_db)
# ---------------------------------------------------------------- rooms
def room(rt, pre=.012, size=12., bright=1., er=.5, seed=1, width=1.0):
    """Impulse response of a room. rt: seconds at (low, mid, high). Early echoes come from an image-source box, the tail is dense noise that decays per band."""
    rng = np.random.default_rng(seed); L = max(rt) * 1.05 + pre; n = int(L * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); bands = [(20, 160, rt[0]), (160, 500, (rt[0] + rt[1]) / 2), (500, 1600, rt[1]), (1600, 4500, (rt[1] * .55 + rt[2] * .45)), (4500, 16000, rt[2])]
    for c in range(2):
        w = rng.standard_normal(n); y = np.zeros(n)
        for k, (a, b, d) in enumerate(bands): y += bp(w, a, b, 2) * np.exp(-6.9078 * t / d) * (bright ** (k - 2))
        onset = np.clip((t - pre) / (.018 + size * .0022), 0, 1) ** 1.5; out[:, c] = y * onset
    out /= np.sqrt((out ** 2).sum(0).mean())
    dims = np.array([size, size * .62, size * .41]); src = dims * [.31, .42, .37]
    for c in range(2):
        mic = dims * [.68, .5, .44] + np.array([0, (c - .5) * .9 * width, 0])
        for i in np.ndindex(5, 5, 5):
            k = np.array(i) - 2; im = 2 * np.ceil(k / 2) * dims + np.where(k % 2, -1, 1) * src; r = np.linalg.norm(im - mic); o = np.abs(k).sum()
            if o == 0: continue
            j = int((r - np.linalg.norm(src - mic)) / 343 * SR); g = .82 ** o * size / (r * 3) * er * (1 if rng.random() < .5 else -1)
            if j < n - 40: h = np.hanning(7 + 4 * o); out[j:j + len(h), c] += g * h / h.sum() * 1.6
    return out.astype(np.float32)
def reverb(x, ir): return np.stack([sg.oaconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)
# ---------------------------------------------------------------- measuring
_K1 = sg.tf2sos([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]); _K2 = sg.tf2sos([1, -2, 1], [1, -1.99004745483398, .99007225036621])
def kw(x): return sg.sosfilt(_K2, sg.sosfilt(_K1, x, axis=0), axis=0)
def loud(x, a=0, b=None):
    """Ungated K-weighted loudness of a time span, in LUFS."""
    y = kw(x[int(a * SR):int(b * SR) if b else None]); return -0.691 + 10 * np.log10(max(1e-12, (y ** 2).mean(0).sum()))
def limiter(x, ceil=-1.2, look=.004, rel=.12):
    """Look-ahead limiter working on 4x oversampled peaks."""
    up = np.abs(sg.resample_poly(x, 4, 1, axis=0)).max(1); pk = up[:len(x) * 4].reshape(-1, 4).max(1); g = np.minimum(1, db(ceil) / np.maximum(pk, 1e-9)); w = int(look * SR); g = -maximum_filter1d(-g, 2 * w + 1)
    # slow recovery: running minimum with exponential release, done on a decimated control signal
    k = 24; q = g[:len(g) // k * k].reshape(-1, k).min(1); a = np.exp(-k / (rel * SR)); y = np.empty_like(q); v = 1.
    for i, z in enumerate(q): v = z if z < v else 1 - (1 - v) * a if 1 - (1 - v) * a < z else z; y[i] = v
    gg = np.interp(np.arange(len(x)), np.arange(len(y)) * k + k / 2, y); gg = np.minimum(uniform_filter1d(np.minimum(gg, g), w, mode='nearest'), 1); return x * gg[:, None], gg
