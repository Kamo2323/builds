"""Sound design and score, built on the picture's own timeline and sand activity.

Layers: spoken lines, grains of sand (cut from a recording, fired when the simulation lands them),
air moved by flying sand, a tuned "singing plate", the two keys, left-to-right typing ticks as each
sentence lands, an original pad score, the wren's song, and a sign-off chirp.

usage: mix.py            writes work/mix.wav (48 kHz stereo) and work/stems/*.wav
"""
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, find_peaks, sosfilt, sosfiltfilt

import film as F

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "assets" / "audio"
SR = 48000
N = int(F.DURATION * SR)
rng = np.random.default_rng(5)
act = np.load(ROOT / "work" / "activity.npz")


# ------------------------------------------------------------------ helpers
def buf():
    return np.zeros((N, 2))


def db(x):
    return 10 ** (x / 20)


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=0)


def place(dst, sig, at, gain=1.0, pan=0.0):
    """Add mono or stereo sig at time `at`; pan -1..1 with constant power."""
    i = int(round(at * SR))
    if sig.ndim == 1:
        a = (pan + 1) * np.pi / 4
        sig = np.stack([sig * np.cos(a), sig * np.sin(a)], 1) * np.sqrt(2)
    if i < 0:
        sig, i = sig[-i:], 0
    n = min(len(sig), N - i)
    if n > 0:
        dst[i:i + n] += sig[:n] * gain


def env_adsr(n, a, r, curve=2.0):
    e = np.ones(n)
    na, nr = min(int(a * SR), n), min(int(r * SR), n)
    if na:
        e[:na] = np.linspace(0, 1, na) ** curve
    if nr:
        e[n - nr:] *= np.linspace(1, 0, nr) ** curve
    return e


def load(name):
    x, sr = sf.read(AUDIO / name)
    assert sr == SR, name
    return x if x.ndim == 1 else x.mean(1)


def reverb_ir(seconds, decay, lo, hi, predelay=0.012, seed=1):
    r = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = r.normal(size=(n, 2)) * np.exp(-t / decay)[:, None]
    ir = filt(ir, "bandpass", [lo, hi], 2)
    ir = np.concatenate([np.zeros((int(predelay * SR), 2)), ir])
    return ir / np.sqrt((ir ** 2).sum(0))


def reverb(x, ir):
    return np.stack([fftconvolve(x[:, c], ir[:, c])[:N] for c in range(2)], 1)


ROOM = reverb_ir(0.7, 0.16, 250, 9000, 0.008, 1)
HALL = reverb_ir(3.2, 0.85, 180, 7500, 0.028, 2)


def per_sample(curve):
    """A 60 fps curve stretched to audio rate."""
    return np.interp(np.arange(N) / SR, np.arange(len(curve)) / 60, curve)


def clean(curve):
    """Three-frame median: drop the one-frame spikes left by re-targeting the grains."""
    c = np.stack([np.roll(curve, 1), curve, np.roll(curve, -1)])
    return np.median(c, 0)


# ------------------------------------------------------------------ voice
def compress(x, thresh=-20.0, ratio=3.0, attack=0.004, release=0.09):
    env = np.abs(x)
    a, r = np.exp(-1 / (attack * SR)), np.exp(-1 / (release * SR))
    out = np.empty_like(env)
    level = 0.0
    for i, v in enumerate(env):
        level = a * level + (1 - a) * v if v > level else r * level + (1 - r) * v
        out[i] = level
    over = np.maximum(20 * np.log10(out + 1e-9) - thresh, 0)
    return x * db(-over * (1 - 1 / ratio))


def voice_stem():
    dry = buf()
    for i, at in F.VO.items():
        x = load(f"vo{i}.wav")
        x = filt(x, "highpass", 85, 3)
        x = x / np.abs(x).max()
        x = compress(x, -19, 2.8)
        x = x + 0.32 * filt(x, "highpass", 3800, 1) - 0.10 * filt(x, "bandpass", [220, 450], 1)
        x = x / np.abs(x).max()
        place(dry, x, at)
    return dry + reverb(dry, ROOM) * db(-17) + reverb(dry, HALL) * db(-24)


# ------------------------------------------------------------------ sand
def grain_bank(count=700):
    x = load("sand.wav")
    x = filt(x, "highpass", 900, 2)
    env = np.abs(x)
    env = np.convolve(env, np.ones(48) / 48, "same")
    peaks, props = find_peaks(env, distance=int(0.006 * SR), prominence=np.percentile(env, 70) * 0.6)
    order = np.argsort(props["prominences"])[::-1][:count]
    bank = []
    for p in peaks[order]:
        n = int(rng.uniform(0.006, 0.026) * SR)
        a = max(p - int(0.0015 * SR), 0)
        g = x[a:a + n].copy()
        if len(g) < n:
            continue
        g *= env_adsr(n, 0.0008, n / SR * 0.8)
        bank.append(g / (np.abs(g).max() + 1e-9))
    return bank


def sand_stem():
    out = buf()
    bank = grain_bank()
    land = np.stack([clean(act["land"][:, c]) for c in range(2)], 1)
    air = np.stack([clean(act["air"][:, c]) for c in range(2)], 1)
    top = np.percentile(land.sum(1), 99)
    atop = np.percentile(air.sum(1), 99)
    for frame in range(len(land)):
        for c, pan in ((0, -0.75), (1, 0.75)):
            l = min(land[frame, c] / top, 1.0)
            a = min(air[frame, c] / atop, 1.0)
            rate = 520 * l ** 0.65 + 90 * a
            for _ in range(rng.poisson(rate / 60)):
                g = bank[rng.integers(len(bank))]
                step = rng.uniform(0.72, 1.35)
                g = np.interp(np.arange(0, len(g) - 1, step), np.arange(len(g)), g)
                amp = (0.14 + 0.86 * rng.random() ** 2.5) * (0.35 + 0.65 * max(l, a * 0.5) ** 0.4)
                place(out, g, frame / 60 + rng.uniform(0, 1 / 60), amp * 0.20, np.clip(pan + rng.normal(0, 0.35), -1, 1))
    return out + reverb(out, ROOM) * db(-13)


# ------------------------------------------------------------------ air moved by flying sand
def air_stem():
    out = buf()
    speed = np.stack([clean(act["speed"][:, c]) for c in range(2)], 1)
    top = np.percentile(speed.sum(1), 99.5)
    k = np.ones(5) / 5
    for c in range(2):
        v = np.convolve(np.clip(speed[:, c] * 2 / top, 0, 1), k, "same")
        v = per_sample(v)
        noise = rng.normal(size=N)
        low = filt(noise, "bandpass", [180, 900], 2)
        mid = filt(noise, "bandpass", [900, 3500], 2)
        high = filt(noise, "highpass", 4500, 2)
        out[:, c] = low * v ** 1.6 * 0.55 + mid * v ** 2.0 * 0.30 + high * v ** 3.0 * 0.13
    return out * 0.20


# ------------------------------------------------------------------ singing plate
def plate_stem():
    out = buf()
    scale = [146.83, 174.61, 220.0, 261.63, 293.66, 349.23, 440.0]
    words = list(act["words"])
    loud = F.Audio().env
    env = per_sample(np.convolve(loud, np.ones(7) / 7, "same")[:int(F.DURATION * 60)])
    t = np.arange(N) / SR
    for k, at in enumerate(words):
        m, n, _ = F.MODES[(k + 1) % len(F.MODES)]
        f = scale[(m * m + n * n) % len(scale)] / 2
        end = min([w for w in words if w > at + 0.05] + [at + 0.7]) + 0.35
        i, j = int(at * SR), min(int(end * SR), N)
        tt = t[i:j]
        for c, detune in ((0, 0.9985), (1, 1.0015)):
            tone = sum(a * np.sin(2 * np.pi * f * detune * r * tt + p)
                       for r, a, p in ((1, 1.0, 0), (2.0, 0.35, 1.1), (2.76, 0.26, 2.2), (5.40, 0.09, 0.4)))
            out[i:j, c] += tone * env_adsr(j - i, 0.05, 0.3) * (0.25 + 0.75 * env[i:j])
    return out * 0.030 + reverb(out, HALL) * 0.018


# ------------------------------------------------------------------ keys
def thock(press=True):
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (96 if press else 150) * t * (1 - 0.6 * t)) * np.exp(-t / (0.040 if press else 0.022))
    top = filt(rng.normal(size=n), "bandpass", [1600, 5200], 2) * np.exp(-t / (0.006 if press else 0.004))
    wood = np.sin(2 * np.pi * (410 if press else 620) * t) * np.exp(-t / 0.014)
    return body * (0.9 if press else 0.35) + top * (0.55 if press else 0.40) + wood * 0.28


def keys_stem():
    out = buf()
    place(out, thock(True), 0.0, 0.55)
    for a, b in F.KEYS_DOWN:
        if a > 0:
            place(out, thock(True), a, 0.55, -0.05)
            place(out, thock(True), a + 0.013, 0.30, 0.12)
        place(out, thock(False), b, 0.42, 0.0)
    return out + reverb(out, ROOM) * db(-14)


# ------------------------------------------------------------------ the typing sweep and the landing
def bell(freq, seconds, bright=1.0):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    mod = np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t / (0.12 * seconds)) * 1.6 * bright
    s = np.sin(2 * np.pi * freq * t + mod) + 0.3 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.25)
    return s * np.exp(-t / (seconds * 0.33)) * env_adsr(n, 0.002, 0.05)


def sub(freq=55.0, seconds=0.9):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    sweep = freq * (1 + 0.9 * np.exp(-t / 0.035))
    return np.sin(2 * np.pi * np.cumsum(sweep) / SR) * np.exp(-t / 0.26) * env_adsr(n, 0.003, 0.2)


def type_stem():
    out = buf()
    ticks = {1: 22, 2: 20, 3: 12, 4: 14, 5: 16}
    motif = {1: 587.33, 2: 698.46, 3: 880.0, 4: 1046.5, 5: 698.46}
    pent = [587.33, 698.46, 783.99, 880.0, 1046.5, 1174.7, 1396.9]
    for i, at in F.RELEASE.items():
        n = ticks[i]
        for k in range(n):
            u = k / (n - 1)
            when = at + 0.15 + 0.46 * u + rng.uniform(-0.006, 0.006)
            tick = bell(pent[min(int(u * len(pent)), len(pent) - 1)] * 2, 0.07, 0.5)
            click = filt(rng.normal(size=int(0.008 * SR)), "highpass", 3500) * np.exp(-np.arange(int(0.008 * SR)) / (0.0016 * SR))
            place(out, tick, when, 0.055, -0.8 + 1.6 * u)
            place(out, click, when, 0.13, -0.8 + 1.6 * u)
        place(out, sub(58 if i != 4 else 65), at + 0.56, 0.42)
        place(out, bell(motif[i], 1.7), at + 0.56, 0.10, 0.15)
        place(out, bell(motif[i] * 1.5, 1.3, 0.6), at + 0.66, 0.045, -0.3)
    return out + reverb(out, HALL) * db(-9)


# ------------------------------------------------------------------ score
def pad(freqs, seconds, attack=0.6, release=0.8, cut=1800, seed=0):
    r = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for f in freqs:
        for c in range(2):
            for det in (-0.0042, 0.0, 0.0047):
                ph = r.random() * 6.28
                fr = f * (1 + det + (c - 0.5) * 0.0022) * (1 + 0.0016 * np.sin(2 * np.pi * r.uniform(0.15, 0.4) * t + ph))
                phase = 2 * np.pi * np.cumsum(fr) / SR + ph
                wave = sum(np.sin(k * phase) / k ** 1.7 for k in range(1, 7))
                out[:, c] += wave
    out = filt(out, "lowpass", cut, 2)
    return out / (len(freqs) * 3) * env_adsr(n, attack, release, 1.6)[:, None]


D2, A2, Bb1, F2, C2, G2 = 73.42, 110.0, 58.27, 87.31, 65.41, 98.0


def score_stem():
    out = buf()
    notes = lambda *s: [440 * 2 ** ((m - 69) / 12) for m in s]
    # (start, end, chord as midi notes, level, filter)
    plan = [
        (0.00, 4.70, (38, 45, 53, 57, 64), 0.55, 1300),       # D minor 9
        (4.55, 8.85, (34, 41, 53, 57, 62), 0.75, 1900),       # B flat major 7
        (8.70, 12.20, (31, 38, 53, 58, 62), 0.75, 2100),      # G minor 7
        (12.05, 15.80, (36, 43, 52, 59, 64), 0.85, 2600),     # C major 7, birthday lift
        (15.55, 18.10, (33, 45, 52, 57, 61), 0.80, 3000),     # A, held breath as the bird gathers
        (17.90, 22.40, (29, 41, 53, 57, 60, 67), 0.62, 1800), # F add 9 under the song
        (22.20, 25.60, (34, 46, 53, 57, 65), 0.70, 2000),     # B flat, waiting for the last line
        (25.80, 29.00, (29, 41, 53, 57, 60, 67, 72), 0.95, 2600),  # home
    ]
    for k, (a, b, ch, level, cut) in enumerate(plan):
        place(out, pad(notes(*ch), b - a + 0.5, 0.45 if k else 0.9, 0.9, cut, seed=k), a, level * 0.34)
    # a slow glass arpeggio that starts with the first released sentence and climbs through the film
    for k, (a, b, ch, level, cut) in enumerate(plan[:4] + plan[6:7]):
        step = 0.25
        upper = [m + 24 for m in ch[2:]]
        i = 0
        x = a + 0.5
        while x < b - 0.3:
            place(out, bell(notes(upper[[0, 2, 1, 2][i % 4] % len(upper)])[0], 0.5, 0.35), x, 0.020 * level, 0.55 * np.sin(i * 1.9))
            x += step
            i += 1
    return out + reverb(out, HALL) * db(-8)


def risers():
    out = buf()

    def riser(seconds, lo, hi, seed):
        r = np.random.default_rng(seed)
        n = int(seconds * SR)
        noise = r.normal(size=(n, 2))
        bands = np.geomspace(lo, hi, 9)
        u = np.linspace(0, 1, n)
        y = np.zeros((n, 2))
        for k, fc in enumerate(bands):
            w = np.exp(-((u * (len(bands) - 1) - k) ** 2) / 0.9)
            y += filt(noise, "bandpass", [fc * 0.8, fc * 1.25], 2) * w[:, None]
        return y * (u ** 1.8 * env_adsr(n, 0.02, 0.18))[:, None]

    for k, at in enumerate(F.PRESS.values()):
        place(out, riser(0.95, 260, 5200, k), at + 0.02, 0.17)
        place(out, sub(48, 0.8), at + 0.02, 0.26)
    place(out, riser(1.75, 150, 7000, 9), F.T_BIRD, 0.30)
    place(out, riser(0.9, 200, 6000, 11), F.T_LOGO - 0.02, 0.20)
    # the generated swirl carries the vortex; its thump marks the bird standing up
    swirl = load("swirl.wav")
    peak = np.argmax(np.convolve(np.abs(swirl), np.ones(2400) / 2400, "same")) / SR
    place(out, swirl, F.T_BIRD + 1.55 - peak, 0.34)
    place(out, sub(44, 1.4), F.T_BIRD + 1.6, 0.60)
    place(out, sub(52, 1.0), F.T_LOGO + 0.72, 0.45)
    return (out + reverb(out, HALL) * db(-13)) * db(-2.5)


# ------------------------------------------------------------------ the wren
def song_stem():
    out = buf()
    x = load("wren_a.wav")
    x = filt(x, "highpass", 1200, 3)
    x = x / np.abs(x).max()
    x *= env_adsr(len(x), 0.05, 0.25, 1.0)
    place(out, x, F.SONG_AT, 0.60, 0.15)
    b = load("wren_b.wav")
    b = filt(b, "highpass", 1400, 3)
    b = b / np.abs(b).max()
    e = np.convolve(np.abs(b), np.ones(480) / 480, "same")
    first = np.argmax(e > 0.12)
    chirp = b[max(first - 480, 0):first + int(0.24 * SR)].copy()
    chirp *= env_adsr(len(chirp), 0.006, 0.05, 1.0)
    for k, at in enumerate(F.CHIRPS):
        place(out, chirp, at, 0.38 - 0.06 * k, -0.35)
    return out + reverb(out, HALL) * db(-10) + reverb(out, ROOM) * db(-14)


# ------------------------------------------------------------------ master
def limiter(x, ceiling=db(-2.1), look=0.003, release=0.08):
    n = int(look * SR)
    peak = np.abs(x).max(1)
    # loudest sample coming up within the look-ahead window
    from scipy.ndimage import maximum_filter1d
    peak = maximum_filter1d(peak, size=2 * n + 1)
    gain = np.minimum(1.0, ceiling / (peak + 1e-9))
    r = np.exp(-1 / (release * SR))
    g = np.empty_like(gain)
    cur = 1.0
    for i, v in enumerate(gain):
        cur = v if v < cur else r * cur + (1 - r) * v
        g[i] = cur
    g = np.convolve(g, np.ones(n) / n, "same")
    return x * np.minimum(g, gain)[:, None]


def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    tail = r.stderr[r.stderr.rindex("Summary:"):]
    val = lambda key: float(tail.split(key)[1].split()[0])
    return val("I:"), val("LRA:"), val("Peak:")


def main():
    voice = voice_stem()
    stems = {"voice": voice * db(-4.5), "sand": sand_stem(), "air": air_stem(), "plate": plate_stem(),
             "keys": keys_stem(), "type": type_stem(), "score": score_stem(), "risers": risers(), "song": song_stem()}
    # the bed steps back while someone is speaking
    talk = np.convolve(np.abs(voice).max(1), np.ones(4800) / 4800, "same")
    talk = np.clip(talk / (np.percentile(talk[talk > 1e-3], 60) + 1e-9), 0, 1)
    talk = np.convolve(talk, np.ones(7200) / 7200, "same")
    for name, cut in (("sand", -5.5), ("air", -6.0), ("score", -4.0), ("plate", -2.0), ("risers", -4.0)):
        stems[name] *= (1 - talk * (1 - db(cut)))[:, None]
    (ROOT / "work" / "stems").mkdir(parents=True, exist_ok=True)
    for name, s in stems.items():
        sf.write(ROOT / "work" / "stems" / f"{name}.wav", s.astype("f4"), SR, subtype="FLOAT")
    mix = sum(stems.values())
    mix = filt(mix, "highpass", 28, 2)
    mix[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))[:, None]
    tail = int(0.9 * SR)
    mix[-tail:] *= (np.linspace(1, 0, tail) ** 1.4)[:, None]
    out = ROOT / "work" / "mix.wav"
    gain = 1.0
    for attempt in range(4):
        y = limiter(mix * gain)
        sf.write(out, y.astype("f4"), SR, subtype="PCM_24")
        i, lra, tp = lufs(out)
        print(f"pass {attempt}: integrated {i} LUFS, range {lra} LU, true peak {tp} dBFS")
        if abs(i + 14.0) < 0.35:
            break
        gain *= db(-14.0 - i)
    for name, s in stems.items():
        print(f"  {name:7s} rms {20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9):6.1f} dB  peak {20 * np.log10(np.abs(s).max() + 1e-9):6.1f} dB")


if __name__ == "__main__":
    main()
