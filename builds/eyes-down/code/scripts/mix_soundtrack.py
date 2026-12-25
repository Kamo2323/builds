"""The soundtrack, built from the same numbers as the picture.

Footsteps come from walk.footfalls(), the gunship's Doppler and panning from its flight
path, drips from the rain sim's impact log, banner snaps from the cloth cache, and the
rain bed tape-stops on the same world clock that freezes the drops.

    <earshot venv python> scripts/mix_soundtrack.py [--take takes/take6_trailer_clip.mp3] [--offset 0.35]

Writes out/mix.wav (music + effects) and out/sfx.wav (effects only).
"""
import argparse
import ast
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import config as C
import pc2
import walk

SR = 48000
N = int(C.DURATION * SR)
T = np.arange(N) / SR
LIB = ROOT / "sfx" / "earshot"
rng = np.random.default_rng(1212)


# ---------------------------------------------------------------------------- helpers
def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


_CACHE = {}


def snd(name, loop=False):
    """A library sound, peak-normalised (one-shots) or RMS-normalised (beds)."""
    if (name, loop) not in _CACHE:
        x = decode(LIB / f"{name}.wav")
        if loop:
            x = x * (10 ** (-20 / 20) / (np.sqrt(np.mean(x ** 2)) + 1e-9))
        else:
            x = x * (0.9 / (np.max(np.abs(x)) + 1e-9))
            loud = np.nonzero(np.max(np.abs(x), axis=1) > 0.03)[0]
            if len(loud):
                x = x[max(0, loud[0] - 48):]              # trim lead-in so cues land on the frame
        _CACHE[(name, loop)] = x
    return _CACHE[(name, loop)]


def db(v):
    return 10.0 ** (np.asarray(v, float) / 20.0)


def filt(x, kind, f, order=2):
    sos = signal.butter(order, f, kind, fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def repitch(x, rate):
    n = int(len(x) / rate)
    pos = np.arange(n) * rate
    return np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in range(2)], axis=1)


def pan_gains(pan):
    a = (np.clip(pan, -1, 1) + 1) * math.pi / 4
    return np.cos(a) * math.sqrt(2), np.sin(a) * math.sqrt(2)


def place(bus, x, t, gain=0.0, pan=0.0, rate=1.0, fade_in=0.002, fade_out=0.01, dur=None):
    if rate != 1.0:
        x = repitch(x, rate)
    if dur:
        x = x[: int(dur * SR)]
    x = x.copy()
    ni, no = min(len(x), int(fade_in * SR)), min(len(x), int(fade_out * SR))
    if ni:
        x[:ni] *= np.linspace(0, 1, ni)[:, None]
    if no:
        x[-no:] *= np.linspace(1, 0, no)[:, None]
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), N - i)
    if n <= 0:
        return
    left, right = pan_gains(pan)
    bus[i:i + n, 0] += x[:n, 0] * db(gain) * left
    bus[i:i + n, 1] += x[:n, 1] * db(gain) * right


def curve(points):
    """Gain over the film from (seconds, dB) points."""
    ts, vs = zip(*points)
    return db(np.interp(T, ts, vs))[:, None]


def bed(name, seconds, start=0.0):
    x = snd(name, loop=True)
    fade = int(0.5 * SR)
    need = int(seconds * SR)
    out = x.copy()
    while len(out) < need + int(start * SR):
        ramp = np.linspace(0, 1, fade)[:, None]
        joined = out[-fade:] * np.cos(ramp * math.pi / 2) + x[:fade] * np.sin(ramp * math.pi / 2)
        out = np.concatenate([out[:-fade], joined, x[fade:]])
    return out[int(start * SR): int(start * SR) + need]


def noise(n, lo=None, hi=None):
    x = rng.standard_normal((n, 2))
    if lo and hi:
        x = filt(x, "bandpass", (lo, hi))
    elif lo:
        x = filt(x, "highpass", lo)
    elif hi:
        x = filt(x, "lowpass", hi)
    return x / (np.max(np.abs(x)) + 1e-9)


def tone(freqs, dur, decay, attack=0.004):
    t = np.arange(int(dur * SR)) / SR
    if np.isscalar(freqs):
        f = np.full_like(t, freqs)
    else:
        f = freqs[0] * (freqs[1] / freqs[0]) ** (t / dur)
    y = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t / decay) * np.clip(t / attack, 0, 1)
    return np.stack([y, y], axis=1)


def reverb(x, seconds=2.6, bright=3800.0, predelay=0.028):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-t * (6.9 / seconds))[:, None]
    ir = filt(filt(ir, "lowpass", bright), "highpass", 140)
    # a few hard slaps off the trench walls
    for delay, g in ((0.041, 0.6), (0.047, -0.5), (0.093, 0.4), (0.151, 0.28)):
        i = int(delay * SR)
        ir[i] += np.array([g, -g * 0.8]) * 9
    ir = np.concatenate([np.zeros((int(predelay * SR), 2)), ir])
    ir /= np.sqrt(np.sum(ir ** 2, axis=0)) + 1e-9
    return np.stack([signal.fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], axis=1)


def relative(t, pos):
    """(pan, distance) of a world position as heard by the walker at time t."""
    (cx, cy, cz), yaw, _, _ = walk.pose(t)
    dx, dy, dz = pos[0] - cx, pos[1] - cy, pos[2] - cz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    az = math.atan2(dx, dy) - math.radians(yaw)
    horiz = math.hypot(dx, dy) / (dist + 1e-6)
    return math.sin(az) * horiz, dist


RATE = np.array([C.time_rate(t) for t in T[::48]])
RATE = np.interp(T, T[::48], RATE)
WORLD = np.cumsum(RATE) / SR


def on_world_clock(x_long):
    """Play a bed on the world's clock: it slows, drops in pitch and stops when time does."""
    pos = WORLD * SR
    y = np.stack([np.interp(pos, np.arange(len(x_long)), x_long[:, c]) for c in range(2)], axis=1)
    amp = np.clip((RATE - 0.02) / 0.5, 0, 1) ** 0.7
    return y * amp[:, None]


# ---------------------------------------------------------------------------- layers
def rain_layer():
    out = np.zeros((N, 2))
    street = bed("rain_street", C.DURATION + 1, 1.0)
    water = bed("rain_water", C.DURATION + 1, 2.0)
    coats = filt(bed("rain_umbrella", C.DURATION + 1, 0.5), "highpass", 700)
    tin = filt(bed("rain_tin", C.DURATION + 1, 3.0), "bandpass", (350, 5200))
    out += on_world_clock(street) * db(-8)
    out += on_world_clock(water) * db(-12)
    out += on_world_clock(coats) * db(-17)
    # rain drumming on the canopy: louder and to the right as you reach it
    gain = np.zeros(N)
    pan = np.zeros(N)
    for i in range(0, N, 480):
        p, d = relative(T[i], (3.0, 12.2, 3.4))
        gain[i:i + 480] = min(1.0, (3.2 / max(d, 1.0)) ** 1.6)
        pan[i:i + 480] = p
    gain = signal.sosfiltfilt(signal.butter(1, 8, fs=SR, output="sos"), gain)
    c = on_world_clock(tin) * db(-9)
    out[:, 0] += c[:, 0] * gain * np.clip(1 - pan, 0, 1.6) * 0.8
    out[:, 1] += c[:, 1] * gain * np.clip(1 + pan, 0, 1.6) * 0.8
    # it eases after the blackout, then comes down all at once at the release
    out *= curve([(0, 0), (C.BLACKOUT, 0), (C.BLACKOUT + 0.5, -9), (C.FREEZE_START, -10), (C.RELEASE - 0.02, -10),
                  (C.RELEASE + 0.06, 6), (15, 5)])
    return out


def hum_layer():
    drone = filt(bed("drone_dark", C.DURATION, 0.0), "lowpass", 900)
    far = filt(bed("city_far", C.DURATION, 2.0), "lowpass", 650)
    engine = filt(bed("ship_engine", C.DURATION, 0.0), "lowpass", 240)
    t = T
    beat = 0.72 + 0.28 * np.sin(2 * math.pi * 0.9 * t - 1.2) ** 8
    throb = (np.sin(2 * math.pi * 41.2 * t) + 0.5 * np.sin(2 * math.pi * 61.9 * t + 1.0)) * beat
    out = drone * db(-9) + far * db(-13) + engine * db(-15) + np.stack([throb, throb], 1) * db(-24)
    # dies with the screens; a thinner dread comes back with the eye
    out *= curve([(0, 0), (C.BLACKOUT - 0.02, 0), (C.BLACKOUT + 0.07, -60), (C.LIDS_OPEN, -60), (C.LIDS_WIDE + 0.4, -22),
                  (C.SLAM, -12), (C.SLAM + 0.7, -7), (C.HEADS_TURN, -9), (14.4, -3), (15, -3)])
    return out


def wind_layer():
    gale = bed("wind_gale", C.DURATION + 1, 3.0)
    howl = filt(bed("wind_window", C.DURATION + 1, 1.0), "bandpass", (250, 2500))
    x = on_world_clock(gale) * db(-17) + on_world_clock(howl) * db(-23)
    swell = np.exp(-((T - (C.SHIP_OVERHEAD + 0.35)) / 0.65) ** 2)
    x *= (1.0 + 3.2 * swell)[:, None]
    return x * curve([(0, 0), (C.BLACKOUT, 0), (C.BLACKOUT + 0.4, -18), (C.RELEASE, -18), (C.RELEASE + 0.1, 3)])


def step_layer():
    dry, send = np.zeros((N, 2)), np.zeros((N, 2))
    for k, (t, x, y, strength, side) in enumerate(walk.footfalls()):
        if t < 0:
            continue
        g = 20 * math.log10(strength)
        pan = side * 0.16
        quiet = 1.0 if C.BLACKOUT < t < C.RELEASE else 0.0          # nothing else to hear: they get huge
        hit = np.zeros((int(0.9 * SR), 2))

        def add(s, gain, rate=1.0, delay=0.0):
            s = repitch(s, rate) if rate != 1.0 else s
            i = int(delay * SR)
            n = min(len(s), len(hit) - i)
            hit[i:i + n] += s[:n] * db(gain)

        add(snd(f"step{1 + k % 6}"), -7, float(rng.uniform(0.80, 0.90)))
        add(filt(snd(f"splash_s{1 + (k * 5) % 6}"), "bandpass", (260, 7500)), -13, float(rng.uniform(1.05, 1.35)), 0.008)
        add(tone((105, 48), 0.16, 0.045), -13)
        slosh = noise(int(0.16 * SR), 1400, 8000)
        slosh *= (np.exp(-np.arange(len(slosh)) / SR / 0.038) * np.clip(np.arange(len(slosh)) / SR / 0.006, 0, 1))[:, None]
        add(slosh, -17, delay=0.022)
        place(dry, hit, t, gain=g - 1.0 + 3.0 * quiet, pan=pan)
        place(send, hit, t, gain=g - 11.0 + 6.0 * quiet, pan=pan)
    return dry, send


def drip_layer():
    out = np.zeros((N, 2))
    hits = np.load(C.CACHE / "rain_hits.npz")["hits"]
    names = ["drip_plink1", "drip_plink2", "drip_plink3", "drip_drop1", "drip_drop2", "water_drop1", "water_drop2", "water_drop3"]
    # canopy drips: every one that lands near you is heard where it lands
    drips = hits[(hits[:, 4] == 4) & (hits[:, 0] > 0) & (hits[:, 0] < 14.9)]
    last = -1.0
    for t, x, y, z, kind, size in drips[np.argsort(drips[:, 0])]:
        pan, dist = relative(float(t), (float(x), float(y), float(z)))
        if dist > 14 or t - last < 0.055:
            continue
        last = t
        place(out, snd(names[int(rng.integers(len(names)))]), float(t), gain=-17 - 20 * math.log10(max(1.0, dist / 3.0)),
              pan=pan, rate=float(rng.uniform(0.85, 1.25)))
    # a sample of single drops close by, on water and on plastic raincoats
    close = hits[np.isin(hits[:, 4], (0, 1)) & (hits[:, 0] > 0) & (hits[:, 0] < C.FREEZE_START)]
    near = []
    for h in close[::9]:
        pan, dist = relative(float(h[0]), (float(h[1]), float(h[2]), float(h[3])))
        if dist < 4.2:
            near.append((float(h[0]), pan, dist, int(h[4])))
    for t, pan, dist, kind in near[::3]:
        click = noise(int(0.022 * SR), 1800 if kind == 1 else 2600, 9000)
        click *= np.exp(-np.arange(len(click)) / SR / 0.004)[:, None]
        place(out, click, t, gain=-23 - 4 * dist / 2 + float(rng.uniform(-4, 3)), pan=pan)
    return out


def constant(script, name):
    """A literal from a Blender script, read without importing bpy."""
    tree = ast.parse((ROOT / "scripts" / script).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise RuntimeError(f"{name} not found in {script}")


def cloth_layer():
    out = np.zeros((N, 2))
    for b, (side, y) in enumerate(constant("sim_cloth.py", "BANNERS")):
        data, start = pc2.read(C.CACHE / f"cloth_banner_{b}.pc2")
        bottom = data[:, 9]
        speed = np.linalg.norm(np.diff(bottom, axis=0), axis=1) * C.FPS
        speed = np.convolve(speed, np.ones(3) / 3, mode="same")
        last = -1.0
        for i in range(2, len(speed) - 2):
            t = C.time_of(start + i)
            if not (0 <= t < C.FREEZE_START) or speed[i] < 0.9 or speed[i] != speed[i - 2:i + 3].max() or t - last < 0.32:
                continue
            pan, dist = relative(t, (side * 5.3, y, 6.5))
            if dist > 24:
                continue
            last = t
            place(out, snd(f"flag{1 + int(rng.integers(3))}"), t - 0.04,
                  gain=-20 + min(9.0, 5 * math.log2(speed[i])) - 20 * math.log10(max(1.0, dist / 7.0)), pan=pan,
                  rate=float(rng.uniform(0.62, 0.9)), dur=0.55, fade_out=0.12)
    return out



def gunship_layer():
    pts = constant("build_ship.py", "PATH")
    times = np.array([p[0] for p in pts])
    coords = np.array([p[1] for p in pts])
    from scipy.interpolate import CubicHermiteSpline
    tang = np.array([(coords[min(len(pts) - 1, k + 1)] - coords[max(0, k - 1)])
                     / (times[min(len(pts) - 1, k + 1)] - times[max(0, k - 1)]) for k in range(len(pts))])
    spline = CubicHermiteSpline(times, coords, tang, axis=0)
    ts = np.linspace(0, C.DURATION, 1501)
    dist, pan = np.zeros_like(ts), np.zeros_like(ts)
    for i, t in enumerate(ts):
        p = spline(np.clip(t, times[0], times[-1]))
        pan[i], dist[i] = relative(float(t), tuple(p))
    vel = np.gradient(dist, ts)
    doppler = np.clip(343.0 / (343.0 + vel * 3.6), 0.72, 1.4)
    d = np.interp(T, ts, dist)
    dop = np.interp(T, ts, doppler)
    pn = np.interp(T, ts, pan)

    length = C.DURATION * 1.6
    rotor = bed("heli", length)
    roar = noise(int(length * SR), 55, 900)
    roar *= 0.35 / (np.sqrt(np.mean(roar ** 2)) + 1e-9) * 0.28
    t_src = np.arange(int(length * SR)) / SR
    whine = (np.sin(2 * math.pi * 612 * t_src + 3.0 * np.sin(2 * math.pi * 7.1 * t_src))
             + 0.6 * np.sin(2 * math.pi * 913 * t_src) + 0.35 * np.sin(2 * math.pi * 1840 * t_src))
    chop = 0.55 + 0.45 * np.maximum(0, np.sin(2 * math.pi * 15.5 * t_src)) ** 2
    thump = filt(noise(len(t_src), 28, 130), "lowpass", 130) * chop[:, None]
    source = rotor * db(-2) + roar * db(0) + np.stack([whine, whine], 1) * db(-33) + thump * db(-6)

    pos = np.cumsum(dop)
    x = np.stack([np.interp(pos, np.arange(len(source)), source[:, c]) for c in range(2)], axis=1)
    near = np.clip(13.0 / np.maximum(d, 6.0), 0, 1.7) ** 1.7
    muffled = filt(x, "lowpass", 700)
    openness = np.clip((34.0 - d) / 26.0, 0, 1)[:, None]
    x = muffled * (1 - openness) + x * openness
    x *= near[:, None]
    left = np.clip(np.cos((pn + 1) * math.pi / 4) * math.sqrt(2), 0, 1.5)
    right = np.clip(np.sin((pn + 1) * math.pi / 4) * math.sqrt(2), 0, 1.5)
    x[:, 0] *= left
    x[:, 1] *= right
    return x * curve([(0, -70), (3.1, -38), (3.9, -12), (4.8, -5), (C.SHIP_OVERHEAD, 1), (6.6, -2), (7.8, -9),
                      (C.BLACKOUT, -17), (C.BLACKOUT + 0.1, -70), (15, -70)])


def drone_layer():
    """The three sentry drones: electric rotor buzz with Doppler, a rush of air as each passes
    overhead, and the chirp of something taking your picture."""
    from scipy.interpolate import CubicHermiteSpline
    out, send = np.zeros((N, 2)), np.zeros((N, 2))
    length = C.DURATION * 1.5
    t_src = np.arange(int(length * SR)) / SR
    for i, pts in enumerate(constant("build_drones.py", "DRONES")):
        times = np.array([p[0] for p in pts])
        coords = np.array([p[1] for p in pts])
        tang = np.array([(coords[min(len(pts) - 1, k + 1)] - coords[max(0, k - 1)])
                         / (times[min(len(pts) - 1, k + 1)] - times[max(0, k - 1)]) for k in range(len(pts))])
        spline = CubicHermiteSpline(times, coords, tang, axis=0)
        ts = np.linspace(0, C.DURATION, 1501)
        dist, pan = np.zeros_like(ts), np.zeros_like(ts)
        for k, t in enumerate(ts):
            pan[k], dist[k] = relative(float(t), tuple(spline(np.clip(t, times[0], times[-1]))))
        doppler = np.clip(343.0 / (343.0 + np.gradient(dist, ts) * 5.0), 0.75, 1.35)

        base = (131.0, 149.0, 117.0)[i]
        phase = 2 * math.pi * base * t_src + 1.8 * np.sin(2 * math.pi * (5.3 + i) * t_src)
        buzz = sum(np.sin(h * phase + h * i) / h ** 0.8 for h in range(1, 11))
        buzz *= 0.75 + 0.25 * np.sin(2 * math.pi * (23.0 + 3 * i) * t_src)
        air = noise(len(t_src), 900, 6500)
        air *= 0.16 / (np.sqrt(np.mean(air ** 2)) + 1e-9)
        src = np.stack([buzz, buzz], 1) * 0.085 + air * 0.55
        pos = np.cumsum(np.interp(T, ts, doppler))
        x = np.stack([np.interp(pos, np.arange(len(src)), src[:, c]) for c in range(2)], axis=1)
        d = np.interp(T, ts, dist)
        x *= (np.clip(4.0 / np.maximum(d, 2.6), 0, 1.6) ** 1.5)[:, None]
        pn = np.interp(T, ts, pan)
        x[:, 0] *= np.clip(np.cos((pn + 1) * math.pi / 4) * math.sqrt(2), 0, 1.5)
        x[:, 1] *= np.clip(np.sin((pn + 1) * math.pi / 4) * math.sqrt(2), 0, 1.5)
        x *= curve([(0, 0), (3.2, 0), (4.6, -50), (15, -80)])
        out += x * db(-9)
        send += x * db(-17)

        near = int(np.argmin(dist[ts < 3.0]))
        t_near, side = float(ts[near]), float(np.clip(pan[near], -0.9, 0.9))
        rush = filt(noise(int(0.7 * SR), 200, 2600), "lowpass", 2600)
        n = len(rush)
        env = np.exp(-((np.arange(n) / SR - 0.30) / 0.13) ** 2)
        rush *= (env * 0.22 / (np.sqrt(np.mean(rush ** 2)) + 1e-9))[:, None]
        place(out, rush, t_near - 0.30, gain=-8, pan=side)
        for k, (freq, dt) in enumerate(((2093, 0.34), (2794, 0.41))):
            place(out, tone(freq, 0.07, 0.04), t_near + dt, gain=-27 - 2 * i, pan=side)
            place(send, tone(freq, 0.07, 0.04), t_near + dt, gain=-25 - 2 * i, pan=side)
    return out, send


def cascade_layer():
    out = np.zeros((N, 2))
    send = np.zeros((N, 2))
    # the canopy: groan, snap, metal
    place(out, snd("creak"), 5.72, gain=-12, pan=0.5, rate=0.62, dur=0.6, fade_out=0.15)
    place(out, snd("metal_drop"), C.DUMP_START - 0.01, gain=-5, pan=0.45, rate=0.78)
    place(send, snd("metal_drop"), C.DUMP_START - 0.01, gain=-14, pan=0.45, rate=0.78)
    snap = noise(int(0.06 * SR), 900, 7000)
    snap *= np.exp(-np.arange(len(snap)) / SR / 0.009)[:, None]
    place(out, snap, C.DUMP_START, gain=-4, pan=0.5)
    # the water, following the same flow rate as the particle sim
    def flow(t):
        s = t - C.DUMP_START
        if s < 0.18:
            return 0.0
        if s < 0.5:
            return (s - 0.18) / 0.32
        if s < 1.05:
            return 1.0
        return math.exp(-(s - 1.05) / 0.55)
    env = np.interp(T, T[::480], [flow(t + 0.0) for t in T[::480]])
    env *= np.clip((C.BLACKOUT + 0.35 - T) / 0.35, 0, 1)
    water = bed("shower", C.DURATION) * db(-3) + bed("hose", C.DURATION) * db(-8)
    roar = filt(noise(N, 90, 1100), "lowpass", 1100) * db(-9)
    w = (water + roar) * env[:, None]
    out[:, 0] += w[:, 0] * 0.62
    out[:, 1] += w[:, 1] * 1.22
    place(out, snd("splash_big1"), C.DUMP_START + 0.62, gain=-3, pan=0.35)
    place(out, snd("splash_big2"), C.DUMP_START + 0.78, gain=-6, pan=0.45, rate=1.12)
    for _ in range(46):
        t = C.DUMP_START + 0.55 + rng.random() ** 1.5 * 1.6
        place(out, snd(f"splash_s{1 + int(rng.integers(6))}"), float(t), gain=float(rng.uniform(-17, -9)),
              pan=float(rng.uniform(0.15, 0.75)), rate=float(rng.uniform(0.8, 1.4)))
    # leaflets fluttering down
    for _ in range(26):
        t = float(rng.uniform(5.9, 9.2))
        place(out, snd(f"paper{1 + int(rng.integers(3))}"), t, gain=float(rng.uniform(-27, -19)),
              pan=float(rng.uniform(-0.8, 0.8)), rate=float(rng.uniform(1.0, 1.5)), dur=0.25, fade_out=0.08)
    return out, send


def story_layer():
    """Blackout, eyelids, heartbeat, the freeze, the searchlight, the heads, the release."""
    dry, send = np.zeros((N, 2)), np.zeros((N, 2))

    def both(x, t, gain, wet=-8.0, **kw):
        place(dry, x, t, gain=gain, **kw)
        place(send, x, t, gain=gain + wet, **kw)

    # ---- the first frame lands like a blow
    both(snd("boom_wide"), 0.0, -9, wet=-8, rate=0.9, dur=2.2, fade_out=1.0)
    both(tone((66, 34), 1.3, 0.45), 0.0, -9, wet=-18)
    # ---- the eye flicks away from you: wet gristle, high up
    both(filt(snd("creak2"), "bandpass", [180, 1500]), 0.90, -17, wet=-2, rate=0.62, dur=0.34, fade_out=0.12)
    both(tone((95, 48), 0.22, 0.06), 0.93, -16, wet=-6)
    # ---- every screen dies
    both(tone((520, 31), 0.75, 0.24), C.BLACKOUT - 0.03, -13, wet=-12)
    both(snd("metal_drop"), C.BLACKOUT, -15, rate=0.45)
    both(snd("boom_wide"), C.BLACKOUT + 0.01, -17, wet=-6, rate=0.8, dur=1.0, fade_out=0.5)
    for k, dt in enumerate((-0.12, -0.07, -0.035)):
        buzz = noise(int(0.03 * SR), 1500, 6000)
        place(dry, buzz, C.BLACKOUT + dt, gain=-17 + k, pan=float(rng.uniform(-0.6, 0.6)))
    # ---- the lids come down: wet, enormous, far away
    both(filt(snd("creak2"), "lowpass", 1400), C.LIDS_SHUT - 0.34, -13, wet=0, rate=0.40, dur=0.5, fade_out=0.15)
    both(tone((78, 36), 0.6, 0.18), C.LIDS_SHUT, -9, wet=-3)
    squelch = filt(snd("splash_big2"), "lowpass", 900)
    both(squelch, C.LIDS_SHUT - 0.02, -15, wet=-4, rate=0.55, dur=0.7, fade_out=0.3)
    # ---- heartbeat, quickening
    for t, g in ((9.20, -10), (9.94, -8), (10.62, -7), (11.12, -6)):
        both(tone((72, 44), 0.20, 0.055), t, g, wet=-18)
        both(tone((64, 40), 0.22, 0.060), t + 0.19, g - 4, wet=-18)
    # ---- the eye opens
    both(filt(snd("creak"), "lowpass", 2200), C.LIDS_OPEN - 0.05, -9, wet=-1, rate=0.33, dur=1.1, fade_out=0.3)
    both(snd("sub_swell"), C.LIDS_OPEN - 0.05, -9, rate=0.9, dur=1.0, fade_out=0.2)
    inhale = noise(int(0.42 * SR), 700, 3600)
    ni = len(inhale)
    inhale *= (np.linspace(0, 1, ni) ** 1.6 * np.clip((ni - np.arange(ni)) / (0.03 * SR), 0, 1))[:, None]
    place(dry, inhale, 9.92, gain=-19)
    # ---- time stops: a sucked-in hit, then a thin ringing in the ears
    rev = snd("reverse_dark")
    place(dry, rev, C.FREEZE_START - len(rev) / SR + 0.05, gain=-7)
    both(snd("glass_ping"), C.FREEZE_START + 0.02, -14, wet=2, rate=0.72)
    both(tone((190, 28), 1.0, 0.34), C.FREEZE_START, -17, wet=-14)
    ring_env = np.interp(T, [0, 10.5, 11.0, 11.38, 11.5, 12.3, 13.2, 14.38, 14.45, 15], [0, 0, 1, 1, 0.15, 0.55, 0.9, 1.0, 0, 0])
    ring = (np.sin(2 * math.pi * 5230 * T) + 0.55 * np.sin(2 * math.pi * 5244 * T) + 0.2 * np.sin(2 * math.pi * 7850 * T))
    dry += (np.stack([ring, np.roll(ring, 37)], 1) * ring_env[:, None]) * db(-41)
    # ---- the swell into the searchlight, and the blow
    riser = snd("riser_snatch") if (LIB / "riser_snatch.wav").exists() else snd("reverse_dark")
    place(dry, riser, C.SLAM - len(riser) / SR + 0.02, gain=-9)
    both(snd("pro_impact"), C.SLAM, 0.0, wet=-6)
    both(snd("impact_deep"), C.SLAM, -2.0, wet=-9, dur=2.4, fade_out=0.9)
    both(snd("impact_metal"), C.SLAM + 0.005, -6.0, wet=-5, rate=0.82, dur=2.2, fade_out=0.8)
    blast = noise(int(1.3 * SR), 1800, 11000)
    blast *= np.exp(-np.arange(len(blast)) / SR / 0.22)[:, None]
    both(blast, C.SLAM, -9, wet=-4)
    both(tone((58, 31), 2.0, 0.75), C.SLAM, -3, wet=-20)
    # ---- every pair of eyes in the street switches on at once
    both(snd("glass_ping"), C.RELEASE, -9, wet=1, rate=1.65, dur=0.5, fade_out=0.2)
    both(snd("impact_metal"), C.RELEASE + 0.004, -9, wet=-4, rate=1.35, dur=0.5, fade_out=0.25)
    both(tone((880, 622), 0.55, 0.3), C.RELEASE, -21, wet=-6)
    both(tone((932, 659), 0.55, 0.3), C.RELEASE, -22, wet=-6)
    # the beam keeps burning
    burn_env = np.interp(T, [0, C.SLAM, C.SLAM + 0.05, 12.3, 12.9, 14.4, 14.46, 15], [0, 0, 1, 0.55, 0.3, 0.25, 0, 0])
    saw = sum(np.sin(2 * math.pi * f * T + p) / h for h, (f, p) in enumerate(((97.9, 0), (195.9, 1), (294.2, 2), (391.5, 0.4), (490.1, 2.2)), 1))
    burn = filt(np.stack([saw, saw], 1), "lowpass", 1800) + noise(N, 2500, 9000) * 0.35
    dry += burn * burn_env[:, None] * db(-24)
    # ---- every head turns at once
    for _ in range(34):
        s = snd(f"rustle{1 + int(rng.integers(3))}")
        place(dry, s, C.HEADS_TURN - 0.02 + float(rng.uniform(0, 0.09)), gain=float(rng.uniform(-19, -11)),
              pan=float(rng.uniform(-0.95, 0.95)), rate=float(rng.uniform(0.85, 1.7)), dur=0.28, fade_out=0.08)
    for k in range(18):
        crack = noise(int(0.012 * SR), 1200, 5200)
        crack *= np.exp(-np.arange(len(crack)) / SR / 0.0022)[:, None]
        both(crack, C.HEADS_TURN + 0.05 + float(rng.uniform(0, 0.11)), float(rng.uniform(-13, -6)), wet=-3, pan=float(rng.uniform(-0.9, 0.9)))
    both(tone((92, 37), 0.7, 0.16), C.HEADS_TURN + 0.17, -4, wet=-9)
    both(snd("impact_metal"), C.HEADS_TURN + 0.17, -13, wet=-3, rate=1.5, dur=1.0, fade_out=0.4)
    # ---- walking through the hanging drops
    for _ in range(30):
        t = float(rng.uniform(13.0, 14.35))
        tick = tone((float(rng.uniform(2600, 5200)), float(rng.uniform(5400, 8200))), 0.06, 0.012)
        both(tick, t, float(rng.uniform(-31, -22)), wet=0, pan=float(rng.uniform(-0.9, 0.9)))
    breath = noise(int(0.30 * SR), 500, 2600)
    nb = len(breath)
    breath *= (np.sin(np.linspace(0, math.pi, nb)) ** 2)[:, None]
    for t, g in ((13.18, -19), (13.62, -17), (14.05, -15)):
        place(dry, breath, t, gain=g)
    # ---- the whole sky comes down
    place(dry, snd("reverse_dark"), C.RELEASE - len(snd("reverse_dark")) / SR + 0.02, gain=-6)
    both(snd("pro_impact"), C.RELEASE + 0.01, -1.0, wet=-10)
    both(snd("splash_big1"), C.RELEASE + 0.05, -1.0, rate=0.7)
    both(snd("splash_big2"), C.RELEASE + 0.09, -3.0, rate=0.9, pan=-0.5)
    both(snd("splash_big1"), C.RELEASE + 0.13, -5.0, rate=1.15, pan=0.6)
    both(filt(snd("thunder_crack"), "highpass", 60), C.RELEASE, -3.0, dur=0.7)
    crash = noise(int(0.6 * SR), 400, 9000)
    nc = len(crash)
    crash *= (np.clip(np.arange(nc) / (0.05 * SR), 0, 1) * np.exp(-np.arange(nc) / SR / 0.3))[:, None]
    both(crash, C.RELEASE + 0.03, -6)
    return dry, send


def voice_layer():
    """The public address. Words synthesised by the Windows voice, then broken up for a trench."""
    out, send = np.zeros((N, 2)), np.zeros((N, 2))
    for name, t, gain in (("pa_curfew", 0.55, -12.0), ("pa_looked", 12.02, -9.0)):
        path = ROOT / "sfx" / f"{name}.wav"
        if not path.exists():
            print(f"note: {path.name} missing, public address line skipped")
            continue
        x = decode(path)
        x = x / (np.max(np.abs(x)) + 1e-9)
        loud = np.nonzero(np.abs(x[:, 0]) > 0.02)[0]
        x = x[max(0, loud[0] - 200): loud[-1] + 2000]
        x = repitch(x, 0.90)
        x = filt(x, "bandpass", (420, 3100), 3)
        x = np.tanh(x * 5.0) * 0.55
        echo = np.zeros((len(x) + int(0.8 * SR), 2))
        echo[: len(x)] += x
        for delay, g, side in ((0.17, 0.42, 0), (0.31, 0.27, 1), (0.52, 0.14, 0)):
            i = int(delay * SR)
            echo[i:i + len(x), side] += x[:, side] * g
        place(out, echo, t, gain=gain)
        place(send, echo, t, gain=gain - 3)
    return out, send


def music_layer(take, offset):
    x = decode(take)
    x = x[int(offset * SR):]
    x = np.concatenate([x, np.zeros((max(0, N - len(x)), 2))])[:N]
    meter = pyln.Meter(SR)
    x = x * db(-16.0 - meter.integrated_loudness(x))
    return x * curve([(0, -3.5), (3.5, -4), (5.0, -6), (6.6, -5), (8.45, -4), (8.66, -36), (10.15, -30), (10.75, -13),
                      (C.SLAM - 0.04, -9), (C.SLAM, 0.5), (12.6, -1.0), (13.0, -3), (14.40, -1), (14.47, -7), (15, -7)])


def limiter(x, ceiling_db=-1.4):
    ceiling = db(ceiling_db)
    up = signal.resample_poly(x, 4, 1, axis=0)
    peak = np.max(np.abs(up), axis=1)
    peak = peak[: len(x) * 4].reshape(len(x), 4).max(axis=1)
    need = np.minimum(1.0, ceiling / (peak + 1e-12))
    look = int(0.004 * SR)
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g = minimum_filter1d(need, look * 2 + 1)
    # slow release
    rel = math.exp(-1.0 / (0.07 * SR))
    out = np.empty_like(g)
    cur = 1.0
    for i, v in enumerate(g):
        cur = v if v < cur else 1 - (1 - cur) * rel
        cur = min(cur, v) if v < cur else cur
        out[i] = cur
    out = uniform_filter1d(out, look)
    return x * np.minimum(out, need)[:, None]


def master(x, target=-14.0):
    x = filt(x, "highpass", 24)
    meter = pyln.Meter(SR)
    for _ in range(3):
        x = limiter(x * db(target - meter.integrated_loudness(x)))
    n = int(0.004 * SR)
    x[:n] *= np.linspace(0, 1, n)[:, None]
    n = int(0.012 * SR)
    x[-n:] *= np.linspace(1, 0, n)[:, None]       # a hard cut, not a fade
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--take", default="takes/take6_trailer_clip.mp3")
    ap.add_argument("--offset", type=float, default=0.35)
    args = ap.parse_args()
    out_dir = ROOT / "out"
    out_dir.mkdir(exist_ok=True)

    stems = {}
    stems["rain"] = rain_layer() * db(-6.0)
    stems["hum"] = hum_layer() * db(-5.0)
    stems["wind"] = wind_layer() * db(-5.0)
    steps, steps_send = step_layer()
    stems["steps"] = steps
    stems["drips"] = drip_layer()
    stems["cloth"] = cloth_layer()
    stems["gunship"] = gunship_layer() * db(0.5)
    cascade, cascade_send = cascade_layer()
    stems["cascade"] = cascade * db(-2.0)
    story, story_send = story_layer()
    stems["story"] = story
    voice, voice_send = voice_layer()
    stems["voice"] = voice
    drones, drones_send = drone_layer()
    stems["drones"] = drones * db(-2.5)
    send = steps_send + cascade_send + story_send + voice_send * 1.0 + drones_send + stems["drips"] * db(-9)
    stems["space"] = reverb(send, 2.8) * db(-1.0)

    stem_dir = ROOT / "sfx" / "stems"
    stem_dir.mkdir(parents=True, exist_ok=True)
    meter = pyln.Meter(SR)
    for name, x in stems.items():
        assert np.isfinite(x).all(), f"{name} has bad samples"
        sf.write(stem_dir / f"{name}.wav", x.astype(np.float32), SR, subtype="FLOAT")
        print(f"stem {name:8s} peak {20 * math.log10(np.abs(x).max() + 1e-12):6.1f} dBFS  "
              f"loudness {meter.integrated_loudness(x):6.1f} LUFS")
    sfx = sum(stems.values())
    music = music_layer(ROOT / args.take, args.offset)
    sf.write(stem_dir / "music.wav", music.astype(np.float32), SR, subtype="FLOAT")
    print(f"stem music    peak {20 * math.log10(np.abs(music).max() + 1e-12):6.1f} dBFS  "
          f"loudness {meter.integrated_loudness(music):6.1f} LUFS")

    # the shape of the film: loud, louder, nothing, and then everything
    shape = curve([(0, -1.5), (4.2, -3.0), (C.SHIP_OVERHEAD, 0.0), (7.0, -1.5), (C.BLACKOUT - 0.05, -2.5),
                   (C.BLACKOUT + 0.35, -9.0), (C.LIDS_OPEN, -11.0), (C.FREEZE_START + 0.1, -9.0), (10.95, -14.0),
                   (C.SLAM - 0.06, -10.0), (C.SLAM, 2.0), (12.3, 0.0), (C.HEADS_TURN - 0.05, -4.5),
                   (C.HEADS_TURN + 0.05, 0.0), (13.4, -4.0), (C.RELEASE - 0.08, -6.0), (C.RELEASE, 1.5), (15, 1.0)])
    for name, x in (("mix", (sfx * db(-1.5) + music) * shape), ("sfx", sfx * shape)):
        y = master(x.copy())
        sf.write(out_dir / f"{name}.wav", y.astype(np.float32), SR, subtype="PCM_24")
        print(f"out/{name}.wav  {len(y) / SR:.3f} s  {meter.integrated_loudness(y):.2f} LUFS  "
              f"sample peak {20 * math.log10(np.abs(y).max()):.2f} dBFS")


if __name__ == "__main__":
    main()
