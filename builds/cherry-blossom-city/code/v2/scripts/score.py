"""The 30 s score for both v2 films: the same music and air, and in version B a drum hit on every landing.
All of it is synthesized here; no samples.

python scripts/score.py cache/score_a.wav          version A, loops
python scripts/score.py cache/score_b.wav --b      version B, with the landings from cache/b_events.json"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pyloudnorm
import soundfile as sf

import audio as A
import config as C

SR, N = A.SR, A.N
rng = np.random.default_rng(23)
TEA = (13.4, 16.8)


def wind(cam):
    """Rush that follows how fast we fly, almost silent inside the tea house."""
    tt = np.arange(N) / SR
    v = np.interp(tt, cam["times"], cam["speed"], period=C.DUR)
    k = int(0.3 * SR)
    ker = np.zeros(N)
    ker[:k] = 1.0 / k
    v = np.fft.irfft(np.fft.rfft(v) * np.fft.rfft(np.roll(ker, -k // 2)), N)
    s = np.clip(v / 90.0, 0, 1.3)
    coarse = tt[::480]
    inside = np.interp(tt, coarse, [C.smooth(TEA[0], TEA[0] + 0.5, x) * (1 - C.smooth(TEA[1] - 0.5, TEA[1], x)) for x in coarse])
    lows = A.band(rng.standard_normal((N, 2)), 40, 380)
    mids = A.band(rng.standard_normal((N, 2)), 500, 2400)
    highs = A.band(rng.standard_normal((N, 2)), 3000, 9000)
    y = lows * (0.08 + 0.45 * s)[:, None] + mids * (0.42 * s ** 1.6)[:, None] + highs * (0.26 * s ** 2.4)[:, None]
    return y * (1 - 0.92 * inside)[:, None]


def passes(cam, fx):
    """Every bridge and torii the lens goes under can be heard."""
    pos, times = cam["pos"], cam["times"]
    for y, gain, f1 in ([(y, 0.6, 2200) for y in C.BRIDGES_Y] + [(y, 0.45, 2600) for y in C.SMALL_TORII]
                        + [(y, 0.65, 1500) for y, _ in C.GIANT_TORII]):
        m = (times[:-1] < 13.5) & (pos[:-1, 1] < y) & (pos[1:, 1] >= y)
        if m.any():
            fx.add(A.whoosh(0.7, 220, f1), float(times[:-1][m][0]) - 0.38, gain, rng.uniform(-0.3, 0.3))


def splash(dur=0.7):
    t = A.t_(dur)
    return A.band(A.noise(dur), 700, 7500) * np.clip(t / 0.012, 0, 1) * np.exp(-t * 7.5)


def score(music, fx, air, tea, drums):
    """What both films share. `drums` turns the band's own drums down where the landings must be heard."""
    cam = dict(np.load(C.CACHE / "camera.npz"))
    air.add(wind(cam), 0.0, 0.28)
    passes(cam, fx)
    note, koto, taiko, bell, pad, flute = A.note, A.koto, A.taiko, A.bell, A.pad, A.shakuhachi

    # --- 0 to 3.5: through the cloud, the whole city opens
    fx.add(A.whoosh(1.1, 130, 2400, 0.5), 29.55, 0.85)                     # the cloud parts across the loop point
    fx.add(taiko(55, 2.0), 0.55, 0.75 * drums)
    music.add(pad([note(0, -1), note(3, -1), note(7, -1), note(10, -1)], 4.2, 0.5, 1.6), 0.3, 0.30)
    music.add(flute(note(5, 0), 1.6, -2.0), 0.55, 0.24, -0.1)
    music.add(flute(note(8, 0), 1.3, -1.0), 2.1, 0.20, 0.1)
    for i in range(15):
        music.add(koto(note(i, 0), 2.0, 1.0), 0.62 + i * 0.085, 0.07 + 0.004 * i, -0.6 + i * 0.085)

    # --- 3.5 to 7: the dive past the waterfall
    fx.add(A.whoosh(1.6, 150, 1800, 0.6), 3.35, 0.8, 0.3)
    d = 3.4
    rush = A.band(A.noise(d), 350, 8000) * np.exp(-((A.t_(d) - 1.7) / 0.75) ** 2)
    fx.add(rush, 3.3, 0.34, -0.45)
    for i in range(16):
        music.add(koto(note(14 - i, 0), 1.3, 1.1), 3.55 + i * 0.13, 0.13, 0.7 - i * 0.09)
    for i in range(18):                                                   # the rainbow glitters
        music.add(bell(note(7 + i % 9, 1), 1.0, 4.0), 4.5 + i * 0.07, 0.016, -0.8 + i * 0.09)
    music.add(flute(note(10, 0), 1.6, -1.5), 5.0, 0.18, 0.2)

    # --- 7 to 13.5: the canal, the koi, the train, the market
    for i in range(13):
        t = 7.0 + i * 0.5
        fx.add(taiko(60, 1.0), t, (0.42 if i % 2 == 0 else 0.22) * drums)
        fx.add(taiko(98, 0.4, 0.8), t + 0.25, 0.12 * drums)
        fx.add(taiko(98, 0.4, 0.8), t + 0.375, 0.09 * drums)
    figure = [5, 7, 8, 7, 10, 8, 7, 5, 3, 5, 7, 8, 10, 12, 10, 8, 7, 8, 10, 12, 13, 12, 10, 8, 10, 12]
    for i, s in enumerate(figure):
        music.add(koto(note(s, 0), 1.4, 0.9, 0.028 if i % 4 == 3 else 0), 7.0 + i * 0.25, 0.16, 0.35 * math.sin(i))
    for t, s, dd in ((7.5, 10, 1.3), (9.0, 12, 0.9), (10.0, 13, 1.4), (11.75, 10, 1.2)):
        music.add(flute(note(s, 0), dd), t, 0.15, -0.25)
    for t0, x, _, tx, _, peak, _ in C.KOI:
        air_time = 2 * math.sqrt(2 * peak / 13.0)
        fx.add(splash(), t0, 0.26, np.clip(x / 8, -0.8, 0.8))
        fx.add(A.drop(), t0 + 0.05, 0.16, np.clip(x / 8, -0.8, 0.8))
        fx.add(splash(0.9), t0 + air_time, 0.20, np.clip((x + tx) / 8, -0.8, 0.8))
    w = A.whoosh(3.6, 140, 950, 0.48)                                      # the train draws past on the right
    tt = A.t_(3.6)
    hum = np.sin(2 * np.pi * np.cumsum(np.interp(tt, [0, 1.6, 2.1, 3.6], [430, 415, 345, 325])) / SR)
    env = np.exp(-((tt - 1.75) / 0.85) ** 2)
    fx.add(w[:len(env)] * 0.8 + hum[:len(env)] * env * 0.11, 9.7, 0.62, 0.65)
    for i in range(14):
        fx.add(bell(2100 + 260 * (i % 5), 1.6, 3.0), 10.4 + i * 0.22 + rng.uniform(0, 0.08), 0.018, rng.uniform(-0.9, 0.9))

    # --- 13.5 to 17: the tea house goes quiet; one petal
    fx.add(A.slide_door(0.9), C.T_SCREENS[0], 0.32, -0.35)
    fx.add(A.slide_door(0.9), C.T_SCREENS[0] + 0.04, 0.32, 0.35)
    k = A.t_(3.4)
    tea.add(A.band(A.noise(3.4), 2500, 6500) * np.clip(k / 0.5, 0, 1) * np.clip((3.4 - k) / 0.6, 0, 1)
            * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 3.3 * k))), TEA[0], 0.010, 0.55)                     # the kettle
    for t, f, g in ((13.9, 2350, 0.10), (14.15, 2350, 0.05), (16.0, 3135, 0.035)):
        tea.add(bell(f, 2.6, 1.7), t, g, 0.45)
    tea.add(A.drop(), C.T_PETAL_TOUCH, 0.60, 0.0)
    tea.add(bell(note(10, 1), 2.4, 1.6), C.T_PETAL_TOUCH + 0.04, 0.05)
    for t, s, g in ((13.6, 3, 0.22), (14.35, 7, 0.16), (15.35, 5, 0.18), (15.9, 8, 0.13), (16.4, 10, 0.12)):
        tea.add(koto(note(s, -1), 2.8, 0.55, 0.035), t, g, -0.2)

    # --- 17 to 20.5: out and up the trunk, the koto spirals upward
    fx.add(A.whoosh(1.2, 200, 3000, 0.6), 16.5, 0.6)
    fx.add(taiko(52, 1.8), 17.0, 0.6 * drums)
    t, i = 17.0, 0
    while t < 20.6:
        s = [0, 2, 4, 5, 3, 5, 7, 9][i % 8] + (i // 8) * 2
        music.add(koto(note(s, 0), 1.3, 1.0), t, 0.12 + 0.0016 * i, 0.6 * math.sin(i * 0.55))
        t += 0.21 - 0.004 * min(i, 16)
        i += 1
    music.add(pad([note(0, -1), note(2, -1), note(5, 0)], 3.6, 1.2, 0.8), 17.0, 0.22)
    for n, t in enumerate(np.arange(18.0, 20.5, 0.5)):
        fx.add(taiko(64, 0.9), float(t), (0.18 + 0.04 * n) * drums)
    music.add(flute(note(8, 0), 1.6, -1.5), 18.2, 0.16, 0.2)

    # --- 20.5 to 24: inside the blossom
    music.add(pad([note(3, -1), note(5, 0), note(8, 0), note(12, 0)], 4.0, 1.2, 0.9), 20.3, 0.28)
    for i in range(110):
        t = 20.4 + 3.4 * rng.random() ** 0.8
        fx.add(bell(note(int(rng.integers(5, 15)), 1), 1.2, 4.0), t, 0.010 + 0.012 * (t - 20.4) / 3.4, rng.uniform(-0.9, 0.9))
    music.add(flute(note(10, 0), 2.0, -1.5), 20.9, 0.18, 0.15)
    music.add(flute(note(12, 0), 1.2, -1.0), 22.7, 0.17, -0.1)
    swell = A.band(A.noise(1.4), 700, 9000) * (A.t_(1.4) / 1.4) ** 2.5
    fx.add(swell, 22.65, 0.22)

    # --- 24 to 27: above the crown, the cranes
    fx.add(taiko(40, 3.0, 1.4), 24.05, 1.0 * drums)
    fx.add(A.whoosh(1.6, 180, 3200, 0.4), 23.6, 0.7)
    music.add(pad([note(0, -1), note(3, -1), note(5, 0), note(10, 0)], 3.4, 0.2, 1.2), 24.05, 0.34)
    for i in range(14):                                                    # wing beats crossing
        t = 24.2 + i * 0.27 + rng.uniform(-0.05, 0.05)
        flap = A.band(A.noise(0.35), 150, 1500) * np.sin(np.pi * np.clip(A.t_(0.35) / 0.35, 0, 1)) ** 2
        fx.add(flap, t, 0.16, -0.8 + 1.6 * i / 13)
    for t, s, dd in ((24.1, 10, 0.6), (24.75, 12, 0.6), (25.35, 13, 0.9), (26.3, 12, 0.35), (26.65, 10, 1.3)):
        music.add(flute(note(s, 0), dd + 0.15, -0.7), t, 0.22)
        music.add(koto(note(s - 5, 0), 1.4, 0.9), t, 0.15, 0.3)
    for i in range(6):
        fx.add(taiko(62, 1.0), 24.5 + i * 0.5, (0.34 if i % 2 == 0 else 0.18) * drums)

    # --- 27 to 30: rise back to where it began
    music.add(pad([note(0, -1), note(3, -1), note(7, -1), note(10, -1)], 3.4, 0.8, 1.0), 27.0, 0.30)
    for i, t in enumerate((27.4, 27.75, 28.05, 28.35, 28.6, 28.85)):
        music.add(koto(note(10 - i * 2, 0), 1.8, 1.0), t, 0.14, 0.5 - i * 0.2)
    music.add(flute(note(5, 0), 1.6, -2.0), 28.2, 0.18)


def landings(music, fx):
    """Version B: every impact in the list is heard. Small ones are thinned so they stay single hits."""
    note, koto, taiko, knock, bell = A.note, A.koto, A.taiko, A.knock, A.bell
    events = json.loads((C.CACHE / "b_events.json").read_text())
    last: dict = {}
    floors: dict = {}
    gap = dict(hit=0.11, wave=0.14, track=0.09, floor=0.065, roof=0.05, beam=0.05, bridge=0.05, garden=0.05)
    n_hits = 0
    for t, x, y, z, size, kind in events:
        if t < 0.0 or t - last.get(kind, -9.0) < gap[kind]:
            continue
        last[kind] = t
        n_hits += 1
        pan = float(np.clip(x / 90.0, -0.8, 0.8))
        if kind == "beam":
            fx.add(A.whoosh(0.7, 120, 1300, 0.9), t - 0.62, 0.55, pan)
            fx.add(taiko(38, 2.6, 1.5), t, 1.05)
            fx.add(knock(125, 0.6), t, 0.6, pan)
            music.add(bell(note(0, 0), 2.2, 1.8), t, 0.10, pan)
        elif kind == "bridge":
            fx.add(A.whoosh(0.55, 200, 1800, 0.92), t - 0.5, 0.45)
            fx.add(knock(168, 0.55), t, 0.85, -0.3)
            fx.add(knock(182, 0.55), t + 0.006, 0.85, 0.3)
            fx.add(taiko(46, 1.8, 1.3), t, 0.85)
            music.add(bell(note(5, 0), 1.8, 2.2), t, 0.09)
        elif kind == "garden":
            fx.add(A.whoosh(0.9, 80, 700, 0.9), t - 0.8, 0.5, pan)
            fx.add(taiko(32, 3.4, 1.2), t, 0.9, pan * 0.5)
            fx.add(A.band(A.noise(1.4), 60, 2200) * np.exp(-A.t_(1.4) * 3.6), t, 0.22, pan)
            music.add(bell(note(0, -1), 3.0, 1.2), t, 0.11, pan)
        elif kind == "floor":
            key = (round(x / 8), round(y / 8))
            k = floors.get(key, 0)
            floors[key] = k + 1
            fx.add(taiko(50 + 7 * (k % 7), 1.0, 1.1), t, 0.42, pan)
            fx.add(knock(230 + 38 * (k % 7), 0.35), t, 0.26, pan)
            music.add(koto(note(2 + (k % 7) * 2, 0), 1.2, 1.1), t, 0.12, pan)
        elif kind == "roof":
            for j in range(4):
                fx.add(knock(760 + 110 * j, 0.14), t + j * 0.045, 0.20, pan)
            fx.add(taiko(58, 1.2), t, 0.5)
        elif kind == "hit":
            fx.add(taiko(84, 0.45, 1.2), t, 0.26, pan)
            fx.add(knock(470 + 60 * (n_hits % 5), 0.18), t, 0.20, pan)
        elif kind == "wave":
            fx.add(taiko(70, 0.7, 1.0), t, 0.22, pan)
            fx.add(knock(320 + 45 * (n_hits % 4), 0.2), t, 0.10, pan)
        else:                                                               # track pieces clack into place
            fx.add(knock(980 + 90 * (n_hits % 4), 0.07), t, 0.15, pan)
    return n_hits


def build(b):
    music, fx, air, tea = A.Bus(), A.Bus(), A.Bus(), A.Bus()
    score(music, fx, air, tea, 0.55 if b else 1.0)
    if b:
        print(f"{landings(music, fx)} landings heard")
    mix = music.x + fx.x * 0.85 + air.x + tea.x
    mix += A.reverb(music.x, 2.4) * 0.34 + A.reverb(fx.x, 1.8, tone=4500) * 0.20 + A.reverb(tea.x, 0.9, tone=7000) * 0.30
    mix = A.band(mix, 28, 16500)
    if b:                                                                   # version B starts and ends; it does not loop
        t = np.arange(N) / SR
        mix *= (np.clip(t / 0.02, 0, 1) * np.clip((C.DUR - t) / 0.5, 0, 1))[:, None]
    meter = pyloudnorm.Meter(SR)
    mix *= 10 ** ((-14.0 - meter.integrated_loudness(mix)) / 20)
    peak = 0.89
    return np.where(np.abs(mix) > 0.7, np.sign(mix) * (0.7 + (peak - 0.7) * np.tanh((np.abs(mix) - 0.7) / (peak - 0.7))), mix)


def main():
    out, b = Path(sys.argv[1]), "--b" in sys.argv
    out.parent.mkdir(parents=True, exist_ok=True)
    mix = build(b)
    sf.write(str(out), mix.astype(np.float32), SR, subtype="PCM_24")
    meter = pyloudnorm.Meter(SR)
    print(f"wrote {out.name}: {len(mix) / SR:.3f} s, {meter.integrated_loudness(mix):.1f} LUFS, peak {np.abs(mix).max():.3f}")
    print(f"seam step {np.abs(mix[0] - mix[-1]).max():.4f} (typical sample step {np.abs(np.diff(mix, axis=0)).mean():.4f})")


if __name__ == "__main__":
    main()
