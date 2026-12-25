"""Vesper, 48 kHz stereo. All oscillators, impulse responses and effects originate here."""

import numpy as np
from scipy import signal
from scipy.io.wavfile import write
from numpy import exp, sin, cos, pi, sqrt

rng = np.random.default_rng(864)
rand = rng.uniform
sr = 48000
T = 57.5
N = int(sr * T)
music = np.zeros((N, 2))
effects = music.copy()
wet = music.copy()
tau = pi * 2


def clock(d):
    return np.arange(int(d * sr)) / sr


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def env(t, atk, rel):
    return smooth(t / atk) * smooth((t[-1] - t) / rel)


def filt(a, lo, hi, order=2):
    return signal.sosfilt(
        signal.butter(order, [lo, hi], btype="bandpass", fs=sr, output="sos"), a
    )


def air(t, lo, hi):
    a = filt(rng.standard_normal(len(t)), lo, hi)
    return a / np.std(a)


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def put(at, a, pan=0, send=0.25, track=music):
    begin = round(at * sr)
    lo = max(0, -begin)
    hi = min(len(a), N - begin)
    if hi <= lo:
        return
    v = slice(begin + lo, begin + hi)
    for j, g in enumerate([sqrt(0.5 - 0.48 * pan), sqrt(0.5 + 0.48 * pan)]):
        track[v, j] += (a * g)[lo:hi]
        wet[v, j] += (a * g * send)[lo:hi]


def mallet(at, n, level, pan, kind="felt", stretch=1):
    t = clock((2.3 if kind == "felt" else 3.18) * stretch)
    f = hz(n)
    if kind == "felt":
        ratios = [
            (1, 1, 1.8),
            (2.003, 0.39, 3.8),
            (3.012, 0.21, 5.3),
            (4.027, 0.1, 8.3),
            (5.09, 0.042, 11),
        ]
    else:
        ratios = [
            (1, 1, 1.44),
            (2.015, 0.19, 2),
            (3.97, 0.2, 3.8),
            (5.415, 0.14, 3.81),
            (6.78, 0.11, 6),
            (9.05, 0.052, 9),
        ]
    a = np.zeros_like(t)
    for k, l, dec in ratios:
        if k * f < 16300:
            a += (
                l * exp(-dec * t / stretch) * sin(tau * f * k * t + 0.018 * sin(19 * t))
            )
    a += 0.26 * exp(-1.78 * t / stretch) * sin(tau * (f * 1.0019) * t + 0.6)
    a += 0.102 * air(t, 500, 6800) * exp(-t * 91)
    put(at, level * a * env(t, 0.003, 0.24), pan, 0.55 if kind == "bell" else 0.34)


def bowed(at, n, d, level, pan, mode="silk", attack=0.34, release=0.38):
    f = hz(n)
    t = clock(d + release)
    e = env(t, attack, release)
    if mode == "silk":
        spectrum = [
            1,
            0.52,
            0.34,
            0.28,
            0.21,
            0.16,
            0.12,
            0.105,
            0.08,
            0.063,
            0.056,
            0.05,
            0.04,
            0.031,
            0.023,
            0.021,
            0.017,
        ]
        layers = 4
    elif mode == "horn":
        spectrum = [1, 0.87, 0.61, 0.41, 0.27, 0.15, 0.06, 0.035]
        layers = 3
    elif mode == "short":
        spectrum = [1, 0.65, 0.31, 0.25, 0.16, 0.12, 0.08, 0.065, 0.044, 0.024]
        layers = 2
        e *= exp(-t * 6.2)
    elif mode == "flute":
        spectrum = [1, 0.16, 0.11, 0.041, 0.018]
        layers = 2
    else:
        spectrum = [1, 0.19, 0.075, 0.015]
        layers = 3
    wave = np.zeros(4096)
    for j, a in enumerate(spectrum):
        if (j + 1) * f < 8700:
            wave += a * sin((j + 1) * tau * np.arange(4096) / 4096 + rand(-0.48, 0.48))
    for j in range(layers):
        rate = rand(4.41, 5.36)
        ph = rand(0, tau)
        vib = (
            (0.0028 if mode != "horn" else 0.0016)
            * smooth(t / 0.35)
            * sin(tau * rate * t + ph)
            / rate
        )
        cycles = (
            f
            * (
                t * (1 + 0.00289 * (j - (layers - 1) / 2) + rand(-0.00046, 0.00046))
                + vib
                + 0.00059 * sin(t * 4.8 + ph)
                - 0.00068 * (1 - exp(-t * 27))
            )
            + rand()
        )
        idx = cycles * 4096
        ii = idx.astype(int)
        frac = idx - ii
        x = wave[ii % 4096] * (1 - frac) + wave[(ii + 1) % 4096] * frac
        x *= 0.925 + 0.075 * sin(t * 6 + ph)
        if j == 0:
            x += air(t, 1200, 5800) * 0.023
        put(
            at + rand(-0.009, 0.013),
            level * e * x / sqrt(layers),
            np.clip(pan + (j / (layers - 1) - 0.5) * 0.62, -1, 1),
            0.43,
        )


def drum(at, vol):
    t = clock(1.63)
    a = (
        sin(tau * (48 * t + 5.1 * (1 - exp(-t * 19))))
        + 0.49 * sin(tau * (72 * t + 2.6 * (1 - exp(-t * 23))))
    ) * exp(-4.4 * t)
    a += air(t, 41, 227) * exp(-t * 9) * 0.73 + air(t, 260, 3700) * exp(-48 * t) * 0.34
    put(at, a * env(t, 0.0018, 0.25) * vol, 0, 0.49)


# Each carriage lasts four bars of six quavers.
q = 0.3125
Dm = [38, 50, 57, 62, 65, 69]
Bb = [34, 50, 53, 58, 65, 69]
F = [41, 48, 57, 60, 65, 69]
C = [36, 48, 55, 60, 64, 67]
Gm = [31, 46, 53, 58, 62, 67]
A = [33, 45, 52, 61, 64, 69]
Cs = [36, 48, 55, 62, 65, 67]
D = [38, 50, 57, 62, 66, 69]
Eb = [39, 46, 55, 58, 63, 67]
harmony = [
    Dm,
    Bb,
    Gm,
    A,
    Dm,
    F,
    Bb,
    A,
    Bb,
    C,
    Dm,
    F,
    Gm,
    Eb,
    Dm,
    A,
    Dm,
    C,
    Bb,
    A,
    Bb,
    F,
    Gm,
    C,
    Dm,
    Bb,
    F,
    C,
    Bb,
    C,
    D,
]
for i, ch in enumerate(harmony):
    at = i * 6 * q
    section = i // 4
    amount = [0.8, 0.61, 0.57, 0.67, 0.91, 0.9, 1.17, 1.11][section]
    dur = 6 * q if i != 30 else 0.97
    for j, (n, level) in enumerate(zip(ch, [0.099, 0.054, 0.041, 0.042, 0.034, 0.027])):
        bowed(
            at - 0.18,
            n,
            dur + 0.12,
            level * amount,
            [-0.03, 0.22, -0.45, 0.36, -0.31, 0.53][j],
            "pad" if section in [2, 3] or j == 0 else "silk",
            0.49,
            0.64,
        )
    if section != 3 and i < 30:
        seq = [1, 3, 4, 2, 3, 5] if i % 2 == 0 else [1, 3, 5, 4, 2, 3]
        for k, o in enumerate(seq):
            n = ch[o] + (12 if section in [2, 5] else 0)
            if section in [0, 4, 6, 7]:
                bowed(
                    at + k * q,
                    n - 12,
                    0.176,
                    0.088 * amount * (1 if not k % 3 else 0.69),
                    -0.34,
                    "short",
                    0.018,
                    0.17,
                )
            mallet(
                at + k * q + rand(-0.01, 0.01),
                n,
                0.043 * amount * (1.25 if k % 3 == 0 else 0.79),
                0.39 * cos(i + k),
                "bell" if section == 2 else "felt",
                0.67,
            )
    if section in [0, 4, 6, 7]:
        drum(at, 0.18 if i % 4 == 0 else 0.102)
        if i % 4 == 3:
            drum(at + 4 * q, 0.071)
    if i in (0, 4, 8, 12, 16, 20, 24, 28, 30):
        mallet(at, ch[3] + 12, 0.087, -0.29, "bell", 1.14)
    if 24 <= i <= 30:
        bowed(at, ch[2], dur, 0.064, 0.04, "horn", 0.2, 0.46)
        bowed(at, ch[4] + 12, dur, 0.038, -0.32, "silk", 0.35, 0.49)
    if i in (16, 17, 18, 19, 21, 22, 23, 26, 27):
        for j, o in enumerate([2, 4, 5, 3, 4, 5, 2, 3, 5, 2, 4, 5]):
            mallet(
                at + j * q / 2,
                ch[o] + 12,
                0.021 * amount,
                0.61 * sin(j * 0.64),
                "felt",
                0.46,
            )
melodies = [
    [(0, 62, 5), (5, 69, 1), (6, 70, 6), (12, 67, 4), (16, 65, 2), (18, 64, 5)],
    [
        (0, 74, 3),
        (3, 77, 2),
        (5, 76, 1),
        (6, 72, 5),
        (11, 69, 1),
        (12, 70, 3),
        (15, 74, 2),
        (17, 77, 1),
        (18, 76, 4),
        (22, 73, 2),
    ],
    [
        (0, 77, 4),
        (4, 81, 2),
        (6, 79, 3),
        (9, 76, 2),
        (11, 72, 1),
        (12, 74, 4),
        (16, 69, 2),
        (18, 72, 5),
    ],
    [(0, 58, 8), (9, 55, 3), (12, 53, 5), (18, 52, 5)],
    [
        (0, 62, 3),
        (3, 65, 2),
        (5, 69, 1),
        (6, 72, 3),
        (9, 76, 3),
        (12, 77, 4),
        (16, 74, 2),
        (18, 73, 5),
    ],
    [
        (0, 74, 5),
        (5, 77, 1),
        (6, 81, 5),
        (11, 79, 1),
        (12, 77, 3),
        (15, 74, 3),
        (18, 76, 4),
        (22, 79, 2),
    ],
    [
        (0, 81, 3),
        (3, 77, 2),
        (5, 76, 1),
        (6, 74, 3),
        (9, 70, 3),
        (12, 72, 4),
        (16, 77, 2),
        (18, 79, 5),
        (23, 76, 1),
        (24, 77, 4),
        (28, 74, 2),
        (30, 72, 3),
        (33, 76, 3),
        (36, 74, 4),
    ],
]
for part, notes in enumerate(melodies):
    for k, n, b in notes:
        at = part * 7.5 + k * q
        if part in [1, 2, 5, 6]:
            mallet(at, n, 0.093, 0.09, "bell" if part in [2, 5] else "felt")
        if part == 2:
            mallet(at + 0.016, n + 12, 0.032, -0.55, "bell")
        mode = ["horn", "flute", "flute", "pad", "silk", "silk", "horn"][part]
        bowed(
            at - 0.058,
            n - (12 if part == 6 else 0),
            q * b * 0.9,
            [0.053, 0.052, 0.045, 0.089, 0.073, 0.064, 0.091][part],
            -0.11,
            mode,
            min(0.21, b * 0.071),
            0.29,
        )
        if part == 6:
            bowed(at - 0.06, n, q * b * 0.92, 0.05, 0.17, "silk", 0.135, 0.24)
print("Score complete", flush=True)


def fx(at, a, pan=0, send=0.24):
    put(at, a, pan, send, effects)


def rush(at, d, l, lo, hi, p=0, atk=0.46):
    t = clock(d)
    fx(at, l * air(t, lo, hi) * env(t, d * atk, d * (1 - atk)), p, 0.23)


# Rail joints and valve gear
t = clock(T)
levels = np.interp(
    t,
    [
        0,
        3.8,
        4.52,
        5.29,
        7.37,
        7.9,
        14.9,
        16,
        22,
        22.64,
        29.88,
        30.52,
        37,
        44.9,
        45.72,
        47.26,
        52,
        56,
        57.5,
    ],
    [
        0.13,
        0.53,
        1.19,
        0.88,
        0.58,
        0.14,
        0.123,
        0.064,
        0.043,
        0.018,
        0.028,
        0.09,
        0.078,
        0.07,
        0.87,
        0.61,
        0.22,
        0.11,
        0,
    ],
)
fx(
    0,
    (air(t, 32, 115) * 0.127 + air(t, 133, 493) * 0.038 + 0.043 * sin(tau * 72.4 * t))
    * levels,
    0,
    0.056,
)
for j in range(98):
    at = j * 0.606
    if at > T:
        break
    lev = levels[min(N - 1, int(sr * at))]
    for k, off in enumerate([0, 0.101, 0.318, 0.402]):
        u = clock(0.214)
        x = (
            air(u, 440, 2800) * exp(-64 * u) * 0.43
            + air(u, 80, 254) * exp(-19 * u) * 0.87
        )
        x += sin(tau * 107 * u) * exp(-37 * u) + 0.29 * sin(2 * pi * 689 * u) * exp(
            -27 * u
        )
        fx(
            at + off,
            x * env(u, 0.001, 0.061) * lev * rand(0.115, 0.17) * (1 if k < 2 else 0.48),
            -0.36 + 0.61 * (k % 2),
            0.093,
        )
for i in range(38):
    at = 0.163 * i
    u = clock(0.288)
    v = np.interp(at, [0, 2.4, 4.33, 4.79, 6], [0.012, 0.055, 0.134, 0.078, 0.009])
    x = (
        (air(u, 357, 2540) * 0.62 + air(u, 53, 317))
        * exp(-17 * u)
        * env(u, 0.018, 0.13)
    )
    fx(at, x * v * (1 if i % 2 == 0 else 0.7), -0.36, 0.19)
for at, d, l, p in [
    (-0.72, 8.52, 0.04, -0.6),
    (0.33, 7.27, 0.042, 0.65),
    (44.79, 13, 0.048, 0.41),
    (44.6, 10.8, 0.044, -0.52),
]:
    rush(at, d, l, 124, 1704, p, 0.36)
rush(3.23, 1.99, 0.148, 35, 304, -0.4, 0.61)
rush(4.02, 2.18, 0.086, 470, 5100, -0.6, 0.24)
rush(5.41, 2.56, 0.087, 82, 719, 0.61, 0.71)


# A chord whistle with a short, breathy attack and a drop in pitch on the pass
def whistle(at, d, l, far=False):
    t = clock(d)
    bend = (
        0.975
        + 0.025 * smooth(t / 0.11)
        - 0.045 * smooth((t - d + 0.23) / 0.25)
        + 0.0023 * sin(28 * t)
    )
    if not far:
        bend *= 1.025 - 0.067 * smooth((t + at - 4.1) / 0.52)
    wave = np.cumsum(bend) * tau / sr
    for i, f in enumerate([293.66, 350.1, 440.36, 583.5]):
        amp = env(t, 0.115 + 0.043 * i, 0.28 + 0.013 * i) * l * [1, 0.58, 0.73, 0.32][i]
        p = f * wave + rand(0, tau) + 0.073 * air(t, 6, 24)
        fx(
            at,
            amp
            * (
                sin(p)
                + 0.275 * sin(2 * p)
                + 0.12 * sin(3 * p)
                + 0.045 * air(t, 790, 4900)
            ),
            0.28 - i * 0.17,
            0.97,
        )
    fx(at - 0.14, env(t, 0.13, 0.32) * l * air(t, 750, 3900) * 0.32, -0.31, 0.54)


whistle(0.64, 1.82, 0.061)
whistle(2.94, 1.94, 0.092)
whistle(49.27, 2.39, 0.039, True)
whistle(52.12, 1.4, 0.021, True)
for at in [7.46, 15, 22.5, 30, 37.5, 45]:
    rush(at - 0.62, 1.06, 0.078, 62, 365, 0, 0.58)
    rush(at - 0.42, 0.84, 0.026, 914, 6800, -0.25)
    for delay, p in [(-0.082, -0.68), (0.019, 0.63)]:
        u = clock(0.29)
        fx(
            at + delay,
            (0.7 * air(u, 110, 560) + sin(tau * 142 * u))
            * env(u, 0.005, 0.14)
            * exp(-u * 21)
            * 0.087,
            p,
        )
# China, insects and water drops
for at in [8.78, 10.31, 10.42, 12.81, 13.43]:
    u = clock(0.75)
    f = rand(1100, 1730)
    fx(
        at,
        (
            sin(tau * f * u)
            + 0.42 * sin(tau * 2.35 * f * u)
            + 0.42 * air(u, 1700, 8000) * exp(-130 * u)
        )
        * env(u, 0.0008, 0.36)
        * exp(-8 * u)
        * 0.034,
        rand(-0.86, 0.86),
        0.47,
    )
for i in range(20):
    at = rand(15, 21.9)
    f = rand(1650, 3530)
    p = rand(-0.83, 0.83)
    for j in range(rng.integers(1, 4)):
        u = clock(0.126)
        fx(
            at + j * 0.139,
            sin(tau * f * (u + 0.0017 * sin(33 * u))) * env(u, 0.039, 0.087) * 0.012,
            p,
            0.43,
        )
for p in [-1, 1]:
    rush(14.86, 7.69, 0.01, 1300, 7300, p)
    rush(21.86, 8.82, 0.056, 53, 295, p)
for i in range(135):
    at = rand(22.21, 29.83)
    u = clock(rand(0.046, 0.21))
    f = rand(190, 1170)
    fx(
        at,
        sin(tau * f * (u + 1.93 * u * u))
        * env(u, 0.008, u[-1] * 0.83)
        * exp(-17 * u)
        * rand(0.012, 0.061),
        rand(-1, 1),
        0.38,
    )
rush(24.86, 2.71, 0.133, 31, 118, 0.73, 0.526)
rush(25.71, 2.61, 0.14, 29, 245, -0.71, 0.447)
u = clock(3.8)
fx(
    24.74,
    sin(tau * (88 * u - 7.5 * u * u) + 0.24 * sin(19 * u)) * env(u, 1.49, 2.1) * 0.116,
    0,
    0.58,
)
# Clock, fluttering leaves of paper, escapement
for i in range(15):
    u = clock(0.132)
    fx(
        30.034 + i * 0.5,
        env(u, 0.001, 0.059)
        * (air(u, 1353, 3700) + sin(tau * (915 + 171 * (i % 2)) * u))
        * exp(-u * 48)
        * 0.054,
        0.54 * (-1) ** i,
    )
for at, p in [
    (30.96, -0.7),
    (31.89, 0.59),
    (32.73, 0.8),
    (33.75, -0.53),
    (34.11, 0.63),
    (35.28, -0.45),
    (36.55, 0.89),
]:
    rush(at - 0.44, 1, 0.05, 114, 781, p)
    for j in range(4):
        u = clock(0.164)
        fx(
            at + j * 0.097,
            air(u, 1147, 9314) * env(u, 0.056, 0.104) * rand(0.009, 0.031),
            p,
            0.39,
        )
for i in range(26):
    at = 37.42 + i * q
    u = clock(0.132)
    fx(
        at,
        env(u, 0.001, 0.064)
        * (air(u, 2700, 6670) + 0.72 * sin(tau * 2217 * u))
        * exp(-u * 37)
        * 0.029,
        cos(i * 0.54) * 0.6,
    )
for at in [14.93, 29.99, 37.47, 44.88, 48.74, 52.46]:
    rush(at - 1.42, 1.85, 0.022, 2700, 12100, -0.5, 0.74)
    rush(at - 1.08, 1.75, 0.026, 1630, 10400, 0.6, 0.65)


# The hero clock has a struck bronze bell and a softer sympathetic resonance.
def bronze(at, n, gain, pan):
    u = clock(4.5)
    wave = np.zeros_like(u)
    for ratio, level, decay in [
        (0.502, 0.59, 0.79),
        (1, 0.95, 0.81),
        (1.191, 0.32, 1.31),
        (1.503, 0.17, 1.24),
        (2.003, 0.39, 1.78),
        (2.613, 0.12, 2.1),
        (3.001, 0.18, 2.24),
        (4.13, 0.082, 3.8),
        (5.4, 0.046, 4.7),
    ]:
        f = hz(n) * ratio
        p = rand(0, tau)
        wave += (
            level
            * exp(-decay * u)
            * (sin(tau * f * u + p) + 0.61 * sin(tau * (f * 1.00146) * u + p))
        )
    wave += 0.16 * air(u, 1881, 7500) * exp(-45 * u)
    fx(at, wave * env(u, 0.0019, 0.74) * gain, pan, 0.83)


bronze(29.997, 62, 0.036, -0.1)
bronze(33.746, 58, 0.039, 0.12)
bronze(37.492, 65, 0.026, 0.29)
# Slightly different tooth and pawl sounds on alternate strokes.
for j in range(32):
    at = 37.91 + j * 0.193
    if at > 44.8:
        break
    u = clock(0.096)
    pan = 0.6 * cos((at - 39.14) * 1.047)
    level = exp(-(((at - 41.023) / 2.39) ** 2)) * 0.021
    x = air(u, 660, 4570) * exp(-64 * u)
    for f in (680, 1095, 1964):
        x += sin(tau * f * u * (1 - 0.016 * (j % 2))) * exp(-u * 75) * 0.59
    fx(at, x * env(u, 0.0005, 0.041) * level, pan, 0.17)
    fx(at + 0.039, x * env(u, 0.0005, 0.041) * level * 0.38, pan, 0.18)
# Short stereo pitch trails follow the butterflies and the spiral arms.
for at, n, pan in [
    (15.61, 81, -0.6),
    (16.64, 89, 0.54),
    (18.25, 86, -0.51),
    (19.82, 84, 0.56),
    (38.15, 81, 0.5),
    (39.69, 84, -0.35),
    (42.16, 82, 0.48),
    (43.58, 79, -0.56),
]:
    for j, k in enumerate([0, 7, 12]):
        u = clock(1.34)
        tone = sin(tau * hz(n + k) * (u + 0.000041 * sin(32 * u))) + 0.23 * sin(
            tau * hz(n + k) * 2.0002 * u
        )
        fx(
            at + j * 0.091,
            tone * env(u, 0.031, 1.07) * exp(-u * 2.7) * 0.016,
            pan,
            0.68,
        )
# The viaduct returns the whistle over the valley.
for at, d in [(1.076, 0.97), (3.13, 1.62), (49.87, 2.4)]:
    u = clock(d + 0.86)
    end = d + 0.86
    x = sin(tau * (292.13 * u + 0.14 * sin(26 * u))) + 0.42 * sin(tau * 438.3 * u)
    fx(at + 0.38, x * env(u, 0.51, 0.89) * 0.014, -0.68, 0.7)
    fx(at + 0.57, x * env(u, 0.48, 0.86) * 0.012, 0.72, 0.7)
# Let a soft upper octave answer the phrase just before black.
for n, at in [(69, 55.94), (74, 56.24), (81, 56.557)]:
    mallet(at, n, 0.058, -0.12, "felt", 1.09)

for j in range(2):
    u = clock(3.9)
    impulse = (
        air(u, 110, 8120) * exp(-u * 2.2) + air(u, 143, 1285) * exp(-u * 1.72)
    ) * smooth((u - 0.021) / 0.053)
    impulse /= sqrt(np.sum(impulse**2))
    for k in range(6):
        impulse[int(rand(0.026, 0.13) * sr)] += 0.12 * (-1) ** k
    music[:, j] += (
        signal.oaconvolve(0.74 * wet[:, j] + 0.26 * wet[:, 1 - j], impulse)[:N] * 0.88
    )
bed = np.interp(
    t,
    [
        0,
        3.2,
        4.4,
        6.69,
        8.16,
        14.4,
        16.3,
        20,
        22.42,
        25.9,
        27.44,
        30,
        31.7,
        33.75,
        35.9,
        37.4,
        39.7,
        41.19,
        42.96,
        45,
        46.6,
        49.12,
        53.01,
        55.6,
        57.5,
    ],
    [
        0.86,
        0.89,
        0.73,
        0.85,
        1.08,
        1.05,
        1.05,
        0.94,
        0.91,
        0.72,
        0.84,
        1.05,
        1.02,
        0.92,
        1.04,
        0.94,
        0.99,
        0.94,
        0.97,
        0.89,
        0.93,
        0.91,
        0.96,
        0.96,
        1.01,
    ],
)
mix = music * bed[:, None] + effects * 0.95
mix *= env(t, 0.28, 1.82)[:, None]
mix = signal.sosfilt(signal.butter(2, 27, "highpass", fs=sr, output="sos"), mix, axis=0)
mix = 0.933 * np.tanh(1.38 * mix)
write("score.wav", sr, (mix * 32767).astype(np.int16))
print(
    "peak",
    abs(mix).max(),
    "half-second rms",
    np.round(np.std(mix.reshape(-1, sr // 2, 2), axis=(1, 2)), 3),
)
