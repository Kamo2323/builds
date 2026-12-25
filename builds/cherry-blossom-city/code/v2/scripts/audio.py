"""The soundtrack, synthesised from nothing: koto, taiko, shakuhachi, bells, wind that follows the flight speed,
pass-bys taken from the camera path, the drums taken from the landings, and a tea-house hush.
Everything is written into a circular 24 s buffer, so the loop point is silent to the ear.

python scripts/audio.py out/fall-audio.wav
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pyloudnorm
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C

SR = 48000
N = int(C.DUR * SR)
rng = np.random.default_rng(7)

# Yo scale on D: bright, open, unmistakably Japanese
YO = [0, 2, 5, 7, 9]


def note(step, octave=0):
    """step counts along the scale, D4 is step 0 of octave 0."""
    o, i = divmod(step, len(YO))
    return 293.66 * 2 ** ((YO[i] + 12 * (o + octave)) / 12)


class Bus:
    def __init__(self):
        self.x = np.zeros((N, 2))

    def add(self, sig, t, gain=1.0, pan=0.0):
        """Mix a mono or stereo signal at time t, wrapping around the loop."""
        i = int(round(t * SR)) % N
        if sig.ndim == 1:
            th = (np.clip(pan, -1, 1) + 1) * np.pi / 4
            sig = np.stack([sig * np.cos(th), sig * np.sin(th)], axis=1) * np.sqrt(2)
        idx = (i + np.arange(len(sig))) % N
        np.add.at(self.x, idx, sig * gain)


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def band(x, lo=None, hi=None, order=2):
    """Zero-phase-ish soft band limit in the frequency domain."""
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = np.ones_like(f)
    if lo:
        H *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    if hi:
        H *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * (H if x.ndim == 1 else H[:, None]), len(x), axis=0)


def noise(dur):
    return rng.standard_normal(int(dur * SR))


# ---------------------------------------------------------------- instruments
def koto(f, dur=2.4, bright=1.0, bend=0.0):
    t = t_(dur)
    # oshide: the player presses behind the bridge and the pitch leans up
    fm = 1 + bend * np.clip((t - 0.09) / 0.2, 0, 1) * np.exp(-np.maximum(t - 0.45, 0) * 2.0)
    ph = 2 * np.pi * np.cumsum(f * fm) / SR
    y = np.zeros_like(t)
    for k in range(1, 15):
        if f * k > 11000:
            break
        amp = abs(np.sin(np.pi * k * 0.13)) / k ** (1.25 - 0.25 * bright)
        y += amp * np.sin(ph * k * np.sqrt(1 + 0.00022 * k * k)) * np.exp(-t * (1.3 + 0.55 * k) * (0.7 + f / 900))
    click = band(noise(0.018), 1800, 7000) * np.exp(-t_(0.018) * 260)
    y[:len(click)] += click * 0.5 * bright
    return y * np.clip(t / 0.002, 0, 1)


def shakuhachi(f, dur, slide=-1.0):
    t = t_(dur)
    fm = 2 ** ((slide * np.exp(-t * 14)) / 12) * (1 + 0.012 * np.sin(2 * np.pi * 5.1 * t) * np.clip(t * 1.6, 0, 1))
    ph = 2 * np.pi * np.cumsum(f * fm) / SR
    y = np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.14 * np.sin(3 * ph) + 0.05 * np.sin(4 * ph)
    breath = band(noise(dur), f * 1.6, f * 5.5) * (0.35 + 0.9 * np.exp(-t * 9))
    env = np.clip(t / 0.09, 0, 1) * np.clip((dur - t) / 0.35, 0, 1) * (1 + 0.12 * np.sin(2 * np.pi * 5.1 * t + 1.2))
    return (y * 0.8 + breath * 0.55) * env


def taiko(f=62.0, dur=1.4, hard=1.0):
    t = t_(dur)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.9 * np.exp(-t * 28))) / SR
    body = np.sin(ph) * np.exp(-t * 4.2) + 0.45 * np.sin(1.59 * ph) * np.exp(-t * 7.5) + 0.2 * np.sin(2.3 * ph) * np.exp(-t * 12)
    skin = band(noise(dur), 60, 1400) * np.exp(-t * 38)
    return np.tanh((body + skin * 0.7 * hard) * 1.5)


def knock(f=420.0, dur=0.35):
    t = t_(dur)
    y = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * d) for m, a, d in ((1, 1.0, 24), (2.31, 0.55, 38), (3.9, 0.25, 60)))
    y += band(noise(dur), 900, 5000) * np.exp(-t * 180) * 0.6
    return y


def bell(f, dur=3.0, decay=1.4):
    t = t_(dur)
    y = 0
    for m, a, d in ((1.0, 1.0, 1.0), (1.006, 0.6, 1.0), (2.76, 0.35, 1.7), (5.4, 0.18, 2.8), (8.9, 0.07, 4.0)):
        if f * m < 18000:
            y = y + a * np.sin(2 * np.pi * f * m * t + rng.uniform(0, 6)) * np.exp(-t * decay * d)
    return y * np.clip(t / 0.001, 0, 1)


def whoosh(dur, f0=300.0, f1=2600.0, peak=0.55):
    """A pass-by: noise whose band sweeps up and back."""
    n = int(dur * SR)
    out = np.zeros(n)
    x = noise(dur)
    hop, size = 512, 2048
    win = np.hanning(size)
    for i in range(0, n - size, hop):
        u = (i + size / 2) / n
        k = np.exp(-((u - peak) / 0.2) ** 2)
        fc = f0 + (f1 - f0) * k
        seg = np.fft.rfft(x[i:i + size] * win)
        f = np.fft.rfftfreq(size, 1 / SR)
        seg *= np.exp(-(np.log2(np.maximum(f, 20) / fc) / 0.9) ** 2)
        out[i:i + size] += np.fft.irfft(seg, size) * win * k
    return out / (np.abs(out).max() + 1e-9)


def slide_door(dur=0.8):
    t = t_(dur)
    u = t / dur
    rumble = band(noise(dur), 250, 1900) * (0.55 + 0.45 * np.sin(2 * np.pi * 31 * t)) * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.6
    return rumble


def drop():
    """One petal meets the tea."""
    t = t_(0.5)
    f = 780 + 1500 * np.clip(t / 0.05, 0, 1) ** 0.8
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 34) * np.clip(t / 0.002, 0, 1)
    y2 = np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * np.exp(-t * 55) * 0.3
    return y + y2


def firework(size):
    dur = 2.6
    t = t_(dur)
    boom = band(noise(dur), 30, 260) * np.exp(-t * 2.6) * 2.2 + np.sin(2 * np.pi * np.cumsum(48 + 40 * np.exp(-t * 20)) / SR) * np.exp(-t * 3.2)
    crack = np.zeros_like(t)
    for _ in range(int(230 * size)):
        at = 0.12 + rng.gamma(2.0, 0.22)
        i = int(at * SR)
        if i < len(t) - 200:
            crack[i:i + 120] += rng.standard_normal(120) * np.exp(-np.arange(120) / 22) * rng.uniform(0.2, 1.0) * np.exp(-at * 1.1)
    return boom + band(crack, 1500, 9000) * 0.55


def pad(freqs, dur, attack=0.8, release=1.0):
    t = t_(dur)
    out = np.zeros((len(t), 2))
    for f in freqs:
        for ch in range(2):
            for det in (-0.004, 0.0, 0.0045):
                ph = 2 * np.pi * f * (1 + det + 0.0006 * ch) * t + rng.uniform(0, 6)
                out[:, ch] += sum(np.sin(k * ph) / k ** 1.8 for k in range(1, 7))
    env = np.clip(t / attack, 0, 1) * np.clip((dur - t) / release, 0, 1)
    return band(out, 80, 2600) * env[:, None] / (len(freqs) * 3)


def reverb(x, rt, pre=0.012, tone=6000.0):
    """Circular convolution, so tails run over the loop point."""
    n = int(rt * 1.4 * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-6.9 * t / rt)[:, None]
    ir = band(ir, 180, tone)
    ir[:int(pre * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(0))[None, :]
    pad_ = np.zeros((N, 2))
    pad_[:n] = ir[:N]
    return np.fft.irfft(np.fft.rfft(x, axis=0) * np.fft.rfft(pad_, axis=0), N, axis=0)


# ---------------------------------------------------------------- the score
def wind(cam):
    """Rush that follows how fast we fly, dull and soft inside the tea house."""
    speed = cam["speed"]
    times = cam["times"]
    tt = np.arange(N) / SR
    v = np.interp(tt, times, speed, period=C.DUR)
    k = int(0.25 * SR)
    ker = np.zeros(N)
    ker[:k] = 1.0 / k
    v = np.fft.irfft(np.fft.rfft(v) * np.fft.rfft(np.roll(ker, -k // 2)), N)
    s = np.clip(v / 160.0, 0, 1.3)
    inside = np.array([C.smooth(9.1, 9.6, x) * (1 - C.smooth(11.7, 12.2, x)) for x in tt[::480]])
    inside = np.interp(tt, tt[::480], inside)
    lows = band(rng.standard_normal((N, 2)), 40, 420)
    mids = band(rng.standard_normal((N, 2)), 500, 2600)
    highs = band(rng.standard_normal((N, 2)), 3000, 9000)
    y = lows * (0.10 + 0.55 * s)[:, None] + mids * (0.55 * s ** 1.6)[:, None] + highs * (0.35 * s ** 2.4)[:, None]
    return y * (1 - 0.93 * inside)[:, None]


def passes(cam, bus):
    """Every time the lens goes under a bridge, through a torii or past the trunk, it can be heard."""
    pos, times = cam["pos"], cam["times"]
    day = times < 12.0
    for y_obj, gain, f1 in [(y, 0.55, 2200) for y in C.BRIDGES_Y] + [(y, 0.75, 1500) for y, _ in C.GIANT_TORII]:
        m = day[:-1] & (pos[:-1, 1] < y_obj) & (pos[1:, 1] >= y_obj)
        if m.any():
            t = float(times[:-1][m][0])
            bus.add(whoosh(0.8, 220, f1), t - 0.42, gain, 0.0)
    for t in (13.25, 14.0, 14.75, 15.5):
        bus.add(whoosh(0.9, 180, 1300), t - 0.45, 0.45, (-1) ** int(t * 4) * 0.55)


def build():
    cam = dict(np.load(C.CACHE / "camera.npz"))
    music, fx, air, tea = Bus(), Bus(), Bus(), Bus()

    air.add(wind(cam), 0.0, 0.30)
    passes(cam, fx)

    # --- the dive: a flute calling over it, the city rushing up, the giants tearing past
    fx.add(taiko(58, 1.6), 0.0, 0.5)
    fx.add(whoosh(1.15, 120, 1500, 0.62), 0.0, 0.85, -0.25)
    fx.add(whoosh(1.3, 90, 900, 0.7), 0.1, 0.7, 0.45)
    music.add(shakuhachi(note(5, 0), 1.5, -2.0), 0.02, 0.22, -0.1)
    music.add(shakuhachi(note(8, 0), 0.9, -1.0), 1.45, 0.18, 0.1)
    for i in range(14):
        music.add(koto(note(i, 0), 2.0, 1.0), 0.04 + i * 0.105, 0.08 + 0.003 * i, -0.6 + i * 0.09)

    # --- everything that falls into place: the drums are the landings themselves
    events = json.loads((C.CACHE / "events.json").read_text())
    floor_n, roof_n, step, last = {}, 0, 0, {}
    for e in events:
        t, k, pan = e["t"], e["k"], float(np.clip(e["p"][0] / 70.0, -0.8, 0.8))
        if not k or t - last.get(k, -9.0) < 0.05:
            continue
        last[k] = t
        if k == "huge":
            fx.add(whoosh(0.85, 110, 1300, 0.9), t - 0.76, 0.6, pan)        # it is heard coming
            fx.add(taiko(36, 3.0, 1.6), t, 1.25, pan * 0.5)
            fx.add(taiko(52, 1.8, 1.2), t + 0.012, 0.6, pan)
            fx.add(knock(110, 0.6), t, 0.6, pan)
            fx.add(band(noise(1.6), 60, 2400) * np.exp(-t_(1.6) * 3.4), t, 0.30, pan)      # dust and grit
            music.add(bell(note(0, -1), 3.0, 1.2), t, 0.12, pan)
            music.add(koto(note(0, -1), 2.4, 1.2), t, 0.30, pan)
        elif k == "floor":
            key = round(e["p"][0] / 10)
            n = floor_n.get(key, 0)
            floor_n[key] = n + 1
            fx.add(taiko(50 + 7 * n, 1.2, 1.1), t, 0.55, pan)
            fx.add(knock(230 + 40 * n, 0.4), t, 0.36, pan)
            music.add(koto(note(2 + 2 * n, 0), 1.5, 1.1), t, 0.22, pan)
            music.add(bell(note(7 + 2 * n, 1), 1.4, 3.0), t + 0.02, 0.05, pan)
        elif k == "bridge":
            fx.add(whoosh(0.5, 200, 1800, 0.92), t - 0.45, 0.4, 0.0)
            fx.add(knock(168, 0.55), t, 0.8, -0.3)
            fx.add(knock(182, 0.55), t + 0.006, 0.8, 0.3)
            fx.add(taiko(46, 1.8, 1.3), t, 0.75)
            music.add(bell(note(5, 0), 1.8, 2.2), t, 0.09)
        elif k == "beam":
            fx.add(whoosh(0.6, 130, 1100, 0.9), t - 0.54, 0.45, 0.0)
            fx.add(taiko(42, 2.2, 1.4), t, 0.9)
            fx.add(knock(130, 0.6), t, 0.55)
            music.add(bell(note(0, 0), 2.2, 1.8), t, 0.10)
        elif k == "seg":
            fx.add(knock(200 + 45 * (step % 5), 0.3), t, 0.24, pan)
            step += 1
        elif k == "roof":
            fx.add(knock(820 + 90 * (roof_n % 6), 0.16), t, 0.16, pan)
            fx.add(knock(1300 + 70 * (roof_n % 5), 0.12), t + 0.045, 0.10, pan)
            music.add(koto(note(5 + roof_n % 8, 0), 0.9, 1.2), t, 0.09, pan)
            roof_n += 1
        elif k == "garden":
            fx.add(taiko(32, 3.4, 1.2), t, 0.8)
            music.add(pad([note(0, -1), note(3, -1), note(7, -1)], 2.4, 0.1, 1.4), t, 0.24)
        elif k == "water":
            d_ = 2.0
            rush = band(noise(d_), 500, 7500) * np.clip(t_(d_) / 0.25, 0, 1) * np.exp(-((t_(d_) - 1.1) / 0.55) ** 2)
            fx.add(rush, t, 0.30, 0.0)
    music.add(pad([note(0, -1), note(3, -1), note(7, -1)], 2.2, 0.15, 1.2), 3.85, 0.20)

    # --- the jets leap the canal one after another; the curtain of water is punched through
    for i in range(3):
        at = 5.85 + 0.27 * i
        fx.add(band(noise(0.9), 900, 8000) * np.clip(t_(0.9) / 0.05, 0, 1) * np.exp(-t_(0.9) * 4.5), at, 0.20, (-1) ** i * 0.6)
        fx.add(drop(), at + 0.04, 0.2, (-1) ** i * 0.6)
    fx.add(whoosh(1.0, 700, 7000, 0.55), 5.7, 0.55)

    # --- the canal: driving taiko, koto figure, flute
    beat = 0.5
    for i in range(10):
        t = 4.0 + i * beat
        fx.add(taiko(60, 1.0), t, 0.40 if i % 2 == 0 else 0.22)
        fx.add(taiko(96, 0.4, 0.8), t + 0.25, 0.12)
        fx.add(taiko(96, 0.4, 0.8), t + 0.375, 0.09)
    figure = [5, 7, 8, 7, 10, 8, 7, 5, 3, 5, 7, 8, 10, 12, 10, 8, 7, 8, 10, 12]
    for i, s in enumerate(figure):
        music.add(koto(note(s, 0), 1.4, 0.9, 0.028 if i % 4 == 3 else 0), 4.0 + i * 0.25, 0.17, 0.35 * np.sin(i))
    for t, s, d in ((4.5, 10, 1.3), (6.0, 12, 0.9), (7.0, 13, 1.4)):
        music.add(shakuhachi(note(s, 0), d), t, 0.16, -0.25)
    # --- the maglev draws past on the right
    w = whoosh(3.0, 140, 900, 0.45)
    hum = np.sin(2 * np.pi * np.cumsum(np.interp(t_(3.0), [0, 1.3, 1.7, 3.0], [430, 415, 340, 325])) / SR)
    env = np.exp(-((t_(3.0) - 1.35) / 0.7) ** 2)
    fx.add(w[:len(env)] * 0.8 + hum[:len(env)] * env * 0.12, 5.0, 0.62, 0.7)

    # --- screens open, then the world goes quiet
    fx.add(slide_door(0.85), C.T_SCREENS[0], 0.35, -0.35)
    fx.add(slide_door(0.85), C.T_SCREENS[0] + 0.03, 0.35, 0.35)
    fx.add(knock(240, 0.4), C.T_SCREENS[1], 0.45)
    tea.add(band(noise(3.0), 2500, 6500) * np.clip(t_(3.0) / 0.4, 0, 1) * np.clip((3.0 - t_(3.0)) / 0.5, 0, 1)
            * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 3.3 * t_(3.0)))), 9.3, 0.010, 0.55)      # kettle
    for t, f, g in ((9.85, 2350, 0.11), (10.07, 2350, 0.05), (10.3, 3135, 0.035), (11.35, 2350, 0.045)):
        tea.add(bell(f, 2.6, 1.7), t, g, 0.45)
    tea.add(drop(), C.T_PETAL_TOUCH, 0.55, 0.0)
    for t, s, g in ((9.55, 3, 0.22), (10.25, 7, 0.16), (11.15, 5, 0.18), (11.55, 8, 0.10)):
        tea.add(koto(note(s, -1), 2.8, 0.55, 0.035), t, g, -0.2)

    # --- out again and up the tree: the koto spirals upward
    fx.add(whoosh(1.1, 200, 3200, 0.6), 11.55, 0.8)
    fx.add(taiko(52, 1.8), 12.0, 0.75)
    t, i = 12.0, 0
    while t < 16.7:
        s = [0, 2, 4, 5, 3, 5, 7, 9][i % 8] + (i // 8) * 2
        music.add(koto(note(s, 0), 1.3, 1.0), t, 0.13 + 0.0016 * i, 0.6 * np.sin(i * 0.55))
        t += 0.19 - 0.0045 * min(i, 16)
        i += 1
    music.add(pad([note(0, -1), note(2, -1), note(5, 0)], 3.0, 1.2, 0.8), 12.3, 0.20)
    music.add(pad([note(3, -1), note(5, 0), note(8, 0)], 2.4, 0.8, 0.6), 14.9, 0.26)
    for t in np.arange(12.5, 16.6, 0.5):
        fx.add(taiko(64, 0.9), t, 0.20 + 0.04 * (t - 12.5))
    for i in range(90):
        t = 12.4 + 4.0 * rng.random() ** 0.8
        fx.add(bell(note(int(rng.integers(5, 15)), 1), 1.2, 4.0), t, 0.012 + 0.012 * (t - 12.4) / 4, rng.uniform(-0.9, 0.9))
    for t, s, d in ((13.0, 8, 1.6), (14.7, 10, 1.3), (16.0, 12, 1.0)):
        music.add(shakuhachi(note(s, 0), d, -1.5), t, 0.17, 0.2)
    # petals close over the lens
    swell = band(noise(1.5), 500, 9000) * (t_(1.5) / 1.5) ** 2.5
    fx.add(swell, 15.55, 0.20)
    for i in range(16):
        music.add(koto(note(6 + i, 0), 0.8, 1.2), 16.2 + i * 0.05, 0.07 + 0.005 * i, -0.8 + i * 0.1)

    # the gap opens on the night, a breath, then through it; the wave of light runs out from the tree
    fx.add(band(noise(0.55), 1200, 9000) * (t_(0.55) / 0.55) ** 3, 16.62, 0.16)
    fx.add(whoosh(1.0, 250, 3600, 0.45), 17.05, 0.6)
    for i in range(22):
        music.add(bell(note(4 + i % 11, 1), 1.4, 3.2), C.NIGHT_WAVE[2] + i * 0.055, 0.035, -0.8 + i * 0.075)
    fx.add(taiko(44, 2.4, 1.2), C.NIGHT_WAVE[2], 0.7)

    # --- night: one great drum, then the festival
    fx.add(taiko(40, 2.8, 1.4), C.T_CUT_NIGHT, 1.1)
    fx.add(bell(146.8, 4.0, 0.9), C.T_CUT_NIGHT, 0.20)
    for k, chord in enumerate(([0, 3, 7], [2, 5, 9], [3, 7, 10], [5, 8, 12])):
        music.add(pad([note(s, -1) for s in chord], 1.5, 0.25, 0.5), 17.1 + k * 1.0, 0.30)
    for i in range(8):
        t = 17.5 + i * 0.5
        fx.add(taiko(62, 1.0), t, 0.34 if i % 2 == 0 else 0.18)
        fx.add(taiko(105, 0.3, 0.8), t + 0.25, 0.10)
        fx.add(knock(1100, 0.08), t + 0.375, 0.07, 0.4)
    melody = [(17.5, 10, 0.5), (18.0, 12, 0.5), (18.5, 13, 0.75), (19.25, 12, 0.25), (19.5, 10, 0.5), (20.0, 8, 0.5),
              (20.5, 10, 1.2)]
    for t, s, d in melody:
        music.add(shakuhachi(note(s, 0), d + 0.15, -0.6), t, 0.18, 0.0)
        music.add(koto(note(s - 5, 0), 1.2, 0.9), t, 0.14, 0.3)
    for tb, x, y, z, c1, c2, size in C.FIREWORKS:
        fx.add(firework(size), tb + 0.06, 0.30 * size, np.clip(x / 350, -0.85, 0.85))
        rise = np.sin(2 * np.pi * np.cumsum(np.linspace(700, 1500, int(0.6 * SR))) / SR) * np.linspace(0, 1, int(0.6 * SR)) ** 2
        fx.add(rise, tb - 0.62, 0.012, np.clip(x / 350, -0.85, 0.85))

    # --- the towers lift off; climb back into the morning, ready to begin again
    for i in range(26):
        t = 20.75 + i * 0.075
        fx.add(knock(500 + 25 * i, 0.2), t, 0.07, rng.uniform(-0.8, 0.8))
        music.add(koto(note(i % 15, 0), 1.2, 1.0), t + 0.02, 0.07, rng.uniform(-0.7, 0.7))
    fx.add(whoosh(2.2, 200, 3000, 0.55), 20.9, 0.55)
    fx.add(whoosh(1.8, 250, 2200, 0.5), 22.1, 0.45)
    music.add(pad([note(0, -1), note(3, -1), note(5, 0), note(8, 0)], 3.6, 1.2, 1.2), 21.2, 0.30)
    music.add(shakuhachi(note(10, 0), 2.0, -2.0), 21.6, 0.20)
    for i, t in enumerate((23.0, 23.2, 23.4, 23.55, 23.7, 23.82, 23.92)):
        music.add(koto(note(i * 2, 0), 1.8, 1.0), t, 0.11 + 0.012 * i, -0.5 + i * 0.17)
    fx.add(taiko(70, 0.5, 0.8), 23.5, 0.25)
    fx.add(taiko(70, 0.5, 0.8), 23.75, 0.35)

    mix = music.x + fx.x * 0.85 + air.x + tea.x
    mix += reverb(music.x, 2.4) * 0.34 + reverb(fx.x, 1.8, tone=4500) * 0.20 + reverb(tea.x, 0.9, tone=7000) * 0.30
    mix = band(mix, 28, 16500)
    meter = pyloudnorm.Meter(SR)
    mix *= 10 ** ((-14.0 - meter.integrated_loudness(mix)) / 20)
    # soft knee limiter
    peak = 0.89
    mix = np.where(np.abs(mix) > 0.7, np.sign(mix) * (0.7 + (peak - 0.7) * np.tanh((np.abs(mix) - 0.7) / (peak - 0.7))), mix)
    return mix


def main():
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    mix = build()
    sf.write(str(out), mix.astype(np.float32), SR, subtype="PCM_24")
    meter = pyloudnorm.Meter(SR)
    print(f"wrote {out.name}: {len(mix) / SR:.3f} s, {meter.integrated_loudness(mix):.1f} LUFS, peak {np.abs(mix).max():.3f}")
    print(f"loop seam step {np.abs(mix[0] - mix[-1]).max():.4f} (typical sample step {np.abs(np.diff(mix, axis=0)).mean():.4f})")


if __name__ == "__main__":
    main()
