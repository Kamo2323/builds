"""Game audio from the film's recordings plus synthesis. Run with Blender's Python (numpy):

    blender -b --factory-startup --python tools/make_audio.py

Outputs 48 kHz 16-bit WAV into source_assets/audio. A_ = stereo beds, S_ = mono loops, F_ = mono one-shots.
"""
import os
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FILM = Path(os.environ.get("EYESDOWN_FILM", ROOT / "film")) / "sfx"
RAW = FILM / "earshot"
OUT = ROOT / "source_assets" / "audio"
OUT.mkdir(parents=True, exist_ok=True)
SR = 48000
RNG = np.random.default_rng(20261212)


def read(path):
    with wave.open(str(path), "rb") as w:
        ch, width, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if width == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        v = np.where(v & 0x800000, v - 0x1000000, v)
        a = v.astype(np.float32) / 8388608.0
    elif width == 2:
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    else:
        raise ValueError(f"unsupported width {width} in {path}")
    a = a.reshape(-1, ch)
    if ch == 1:
        a = np.repeat(a, 2, 1)
    if sr != SR:
        t = np.arange(int(len(a) * SR / sr)) * sr / SR
        a = np.stack([np.interp(t, np.arange(len(a)), a[:, c]) for c in range(2)], 1)
    return a.astype(np.float32)


def raw(name):
    return read(RAW / f"{name}.wav")


def write(name, a, peak=0.89, mono=None):
    a = np.asarray(a, np.float32)
    if mono is None:
        mono = not name.startswith("A_")
    if a.ndim == 2 and mono:
        a = a.mean(1)
    if a.ndim == 1 and not mono:
        a = np.stack([a, a], 1)
    m = float(np.abs(a).max()) or 1.0
    a = a * (peak / m)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1 if a.ndim == 1 else 2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())
    print(f"wrote {name:24s} {len(a) / SR:6.2f}s")


# ---------------------------------------------------------------- dsp
def secs(t):
    return int(t * SR)


def silence(t, ch=2):
    return np.zeros((secs(t), ch), np.float32)


def resample(a, rate):
    """rate > 1 plays faster and higher."""
    n = int(len(a) / rate)
    t = np.arange(n) * rate
    return np.stack([np.interp(t, np.arange(len(a)), a[:, c]) for c in range(a.shape[1])], 1).astype(np.float32)


def filt(a, lo=None, hi=None, order=2):
    """Zero-phase FFT band limiting with soft Butterworth-like edges."""
    one = a.ndim == 1
    if one:
        a = a[:, None]
    n = len(a)
    f = np.fft.rfftfreq(n * 2, 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= (f / lo) ** order / np.sqrt(1 + (f / lo) ** (2 * order))
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    out = np.stack([np.fft.irfft(np.fft.rfft(a[:, c], n * 2) * g)[:n] for c in range(a.shape[1])], 1).astype(np.float32)
    return out[:, 0] if one else out


def reverb(a, t60=0.9, wet=0.25, hi=4500, pre=0.012, tail=True):
    ir_n = secs(t60)
    t = np.arange(ir_n) / SR
    ir = RNG.standard_normal((ir_n, 2)).astype(np.float32) * np.exp(-6.9 * t / t60)[:, None]
    ir = filt(ir, lo=120, hi=hi)
    ir[: secs(pre)] = 0
    ir /= np.sqrt((ir ** 2).sum(0))
    n = len(a) + (ir_n if tail else 0)
    size = 1 << int(np.ceil(np.log2(len(a) + ir_n)))
    w = np.stack([np.fft.irfft(np.fft.rfft(a[:, c], size) * np.fft.rfft(ir[:, c], size), size)[:n] for c in range(2)], 1)
    dry = np.zeros((n, 2), np.float32)
    dry[: len(a)] = a
    return (dry * (1 - wet * 0.4) + w.astype(np.float32) * wet).astype(np.float32)


def fade(a, inn=0.003, out=0.02):
    a = a.copy()
    i, o = min(secs(inn), len(a)), min(secs(out), len(a))
    if i:
        a[:i] *= np.linspace(0, 1, i)[:, None]
    if o:
        a[-o:] *= np.linspace(1, 0, o)[:, None]
    return a


def loop(a, length, cross=2.0):
    """Seamless loop of `length` seconds: equal-power fold of the tail into the head."""
    n, c = secs(length), secs(cross)
    if len(a) < n + c:
        reps = int(np.ceil((n + c) / len(a)))
        a = np.concatenate([np.roll(a, k * 37117, 0) for k in range(reps)])
    out = a[:n].copy()
    t = np.linspace(0, np.pi / 2, c)[:, None]
    out[:c] = a[:c] * np.sin(t) + a[n:n + c] * np.cos(t)
    return out.astype(np.float32)


def mix(*parts, length=None):
    """parts: (signal, gain, offset_seconds)."""
    n = length and secs(length) or max(secs(o) + len(s) for s, g, o in parts)
    out = np.zeros((n, 2), np.float32)
    for s, g, o in parts:
        i = secs(o)
        k = min(len(s), n - i)
        if k > 0:
            out[i:i + k] += s[:k] * g
    return out


def norm(a):
    return a / (float(np.abs(a).max()) or 1.0)


def tone(freq, t, phase=0.0):
    n = secs(t)
    f = np.full(n, freq, np.float32) if np.isscalar(freq) else freq
    ph = 2 * np.pi * np.cumsum(f) / SR + phase
    return np.sin(ph).astype(np.float32)


def stereo(x):
    return np.stack([x, x], 1).astype(np.float32)


def noise(t):
    return RNG.standard_normal((secs(t), 2)).astype(np.float32)


def decay(t, tau):
    return np.exp(-np.arange(secs(t)) / SR / tau).astype(np.float32)


# ---------------------------------------------------------------- beds
def beds():
    street = norm(raw("rain_street"))
    water = norm(raw("rain_water"))
    roof = norm(raw("rain_roof"))
    tin = norm(raw("rain_tin"))
    umbrella = norm(raw("rain_umbrella"))
    write("A_rain_open_loop", loop(mix((filt(street, lo=180), 0.85, 0), (filt(water, lo=900), 0.6, 0)), 16.0))
    write("A_rain_shelter_loop", loop(mix((filt(street, hi=1400), 0.8, 0), (filt(roof, hi=2600), 0.55, 0)), 15.0))
    write("A_rain_canopy_loop", loop(mix((tin, 0.8, 0), (umbrella, 0.7, 0), (filt(street, hi=900), 0.35, 0)), 15.0))
    city = norm(raw("city_far"))
    drone = norm(raw("drone_dark"))
    write("A_city_bed_loop", loop(mix((city, 0.7, 0), (filt(drone, hi=600), 0.8, 0)), 16.0))
    write("A_wind_high_loop", loop(filt(norm(raw("wind_gale")), lo=80, hi=5000), 15.0))
    hum = stereo(tone(50.0, 16) * 0.5 + tone(100.0, 16) * 0.3 + tone(150.3, 16) * 0.12)
    write("A_interior_loop", loop(mix((filt(norm(raw("wind_window")), hi=900), 0.5, 0), (hum, 0.12, 0),
                                      (filt(roof, hi=700), 0.35, 0)), 14.0))
    drips = silence(17.0)
    names = ["drip_drop1", "drip_drop2", "drip_drop3", "water_drop1", "water_drop2", "drip_plink2"]
    for _ in range(38):
        s = resample(norm(raw(names[RNG.integers(len(names))])), float(RNG.uniform(0.6, 1.25)))
        i = int(RNG.integers(0, len(drips) - len(s)))
        pan = float(RNG.uniform(0.15, 0.85))
        drips[i:i + len(s)] += s * np.array([1 - pan, pan], np.float32) * float(RNG.uniform(0.15, 0.6))
    drips = reverb(drips, t60=2.6, wet=0.7, tail=False)
    low = stereo(tone(41.0, 17) * 0.6 + tone(61.5, 17) * 0.25)
    write("A_metro_loop", loop(mix((drips, 0.9, 0), (low, 0.10, 0), (filt(drone, hi=240), 0.35, 0)), 15.0), peak=0.6)


# ---------------------------------------------------------------- positional loops
def sources():
    write("S_runoff_loop", loop(mix((filt(norm(raw("hose")), lo=200), 0.8, 0), (norm(raw("shower")), 0.4, 0)), 5.0, 0.8))
    heart = filt(norm(raw("heart")), hi=300)
    creak = resample(norm(raw("creak2")), 0.42)
    eye = mix((heart, 0.9, 0.0), (heart, 0.7, 3.6), (filt(creak, hi=900), 0.25, 1.9), (stereo(tone(31.0, 8.0)), 0.18, 0),
              length=8.0)
    write("S_eye_loop", loop(reverb(eye, 2.2, 0.35, tail=False), 7.2, 0.7))
    heli = resample(norm(raw("heli")), 2.3)
    buzz = stereo(np.tanh(2.5 * tone(188.0, 4.0)) * 0.4 + tone(376.7, 4.0) * 0.25)
    write("S_drone_loop", loop(mix((filt(heli, lo=250), 0.8, 0), (buzz, 0.22, 0), length=3.4), 2.6, 0.5))
    ship = norm(raw("ship_engine"))
    write("S_aircraft_loop", loop(mix((ship, 0.9, 0), (stereo(tone(73.0, 12)), 0.15, 0)), 10.0))
    t = 4.0
    neon = stereo(np.sign(tone(100.0, t)) * 0.3 + tone(2000.0, t) * 0.02 + tone(400.0, t) * 0.12)
    crack = noise(t) * (RNG.random((secs(t), 1)) > 0.9996)
    write("S_neon_loop", loop(filt(mix((neon, 0.5, 0), (crack.astype(np.float32), 0.8, 0)), lo=70, hi=6000), 3.0, 0.5),
          peak=0.5)
    steam = filt(noise(6.0), lo=1800, hi=9000)
    lfo = (0.75 + 0.25 * np.sin(np.arange(secs(6.0)) / SR * 2 * np.pi * 0.5))[:, None]
    write("S_steam_loop", loop((steam * lfo).astype(np.float32), 4.0, 0.8), peak=0.5)


# ---------------------------------------------------------------- one-shots
def footsteps():
    splashes = [norm(raw(f"splash_s{i}")) for i in range(1, 7)]
    for i in range(1, 7):
        s = norm(raw(f"step{i}"))
        sp = splashes[i - 1]
        wet = mix((s, 0.55, 0.0), (filt(sp, lo=350), 0.75, 0.006), (filt(s, hi=260), 0.5, 0.0))
        write(f"F_step_open_{i}", fade(wet[: secs(0.62)], 0.001, 0.18))
        dry = mix((filt(s, lo=70, hi=7000), 0.9, 0.0), (filt(sp, lo=2500), 0.12, 0.012), (filt(s, hi=200), 0.7, 0.0))
        dry = reverb(dry[: secs(0.4)], t60=0.55, wet=0.22, hi=3500)
        write(f"F_step_dry_{i}", fade(dry[: secs(0.6)], 0.001, 0.2))
    big1, big2 = norm(raw("splash_big1")), norm(raw("splash_big2"))
    write("F_land_wet", fade(mix((big2, 0.8, 0), (norm(raw("step2")), 0.8, 0), (stereo(tone(np.linspace(90, 40, secs(0.25)), 0.25) * decay(0.25, 0.07)), 0.7, 0))[: secs(1.0)], 0.001, 0.3))
    write("F_land_dry", fade(reverb(mix((norm(raw("step4")), 0.9, 0), (norm(raw("step1")), 0.6, 0.03),
                                        (stereo(tone(np.linspace(80, 45, secs(0.2)), 0.2) * decay(0.2, 0.05)), 0.8, 0)), 0.5, 0.2), 0.001, 0.2))
    for i in (1, 2, 3):
        write(f"F_cloth_{i}", fade(norm(raw(f"rustle{i}")), 0.01, 0.1), peak=0.6)
    write("F_mantle", fade(mix((norm(raw("rustle3")), 0.8, 0), (norm(raw("step3")), 0.6, 0.18), (norm(raw("rustle1")), 0.7, 0.3)), 0.005, 0.15))
    for i, name in enumerate(["drip_drop1", "drip_drop2", "drip_drop3", "drip_plink1", "water_drop1", "water_drop3"], 1):
        write(f"F_drip_{i}", fade(norm(raw(name)), 0.001, 0.05), peak=0.7)
    for i, s in enumerate(splashes[:3], 1):
        write(f"F_splash_{i}", fade(s, 0.001, 0.15))
    write("F_splash_big", fade(big1, 0.001, 0.3))


def gun():
    for v, (f0, f1) in enumerate(((1750, 120), (1900, 135), (1600, 105)), 1):
        t = 0.55
        sweep = f1 + (f0 - f1) * np.exp(-np.arange(secs(t)) / SR / 0.045)
        body = np.tanh(3.0 * tone(sweep.astype(np.float32), t)) * decay(t, 0.11)
        fm = np.sin(2 * np.pi * np.cumsum(sweep * 2.01) / SR + 4.0 * tone(sweep * 0.5, t)).astype(np.float32) * decay(t, 0.07)
        click = filt(noise(0.02), lo=2500) * decay(0.02, 0.004)[:, None]
        sub = tone(np.linspace(110, 38, secs(t)).astype(np.float32), t) * decay(t, 0.13)
        a = mix((stereo(body), 0.55, 0), (stereo(fm), 0.35, 0), (click, 0.9, 0), (stereo(sub), 0.8, 0),
                (filt(norm(raw("impact_metal"))[: secs(0.3)], lo=900) * decay(0.3, 0.07)[:, None], 0.25, 0))
        write(f"F_pulse_fire_{v}", fade(reverb(a, 0.7, 0.18), 0.001, 0.2))
    for v in (1, 2, 3):
        t = 0.6
        crackle = noise(t) * (RNG.random((secs(t), 1)) > 0.985)
        crackle = filt(crackle.astype(np.float32), lo=900) * decay(t, 0.12)[:, None]
        zap = stereo(tone((220 + 900 * np.exp(-np.arange(secs(t)) / SR / 0.03)).astype(np.float32), t) * decay(t, 0.08))
        hit = resample(norm(raw("pro_impact")), 1.3 + 0.2 * v)[: secs(t)]
        write(f"F_pulse_hit_{v}", fade(reverb(mix((crackle, 0.8, 0), (zap, 0.5, 0), (hit, 0.5, 0)), 0.8, 0.2), 0.001, 0.25))
    write("F_pulse_water", fade(mix((norm(raw("sizzle")), 0.7, 0), (norm(raw("splash_s2")), 0.8, 0),
                                    (stereo(tone(np.linspace(300, 60, secs(0.3)).astype(np.float32), 0.3) * decay(0.3, 0.08)), 0.6, 0)), 0.001, 0.3))
    for v in (1, 2):
        ping = norm(raw("glass_ping"))
        parts = [(filt(noise(0.35), lo=1500) * decay(0.35, 0.05)[:, None], 0.8, 0.0)]
        for k in range(46):
            off = float(RNG.exponential(0.16))
            parts.append((resample(ping, float(RNG.uniform(0.7, 2.4))), float(RNG.uniform(0.08, 0.45)) * np.exp(-off * 2.2), off))
        write(f"F_glass_break_{v}", fade(reverb(mix(*parts, length=1.6), 0.8, 0.2), 0.001, 0.4))
    write("F_shard", fade(resample(norm(raw("glass_ping")), 1.7), 0.001, 0.08), peak=0.5)
    write("F_prop_metal", fade(norm(raw("metal_drop")), 0.001, 0.2))
    write("F_prop_can", fade(resample(norm(raw("metal_drop")), 2.1), 0.001, 0.1), peak=0.6)
    write("F_prop_wood", fade(filt(resample(norm(raw("step5")), 1.4), lo=150, hi=3000), 0.001, 0.1))
    blip = tone(np.where(np.arange(secs(0.16)) < secs(0.07), 880.0, 1320.0).astype(np.float32), 0.16) * decay(0.16, 0.08)
    write("F_screen_blip", fade(stereo(blip), 0.002, 0.03), peak=0.4)


def time_sounds():
    rev = norm(raw("reverse_dark"))
    suck = norm(raw("suck"))
    drop = norm(raw("sub_drop"))
    freeze = mix((suck, 0.9, 0.0), (rev, 0.7, 0.0), (drop, 0.9, 0.55),
                 (stereo(tone(np.linspace(3200, 2800, secs(2.4)).astype(np.float32), 2.4) * decay(2.4, 0.9)), 0.045, 0.7),
                 length=2.8)
    write("F_freeze", fade(reverb(freeze, 2.4, 0.3, tail=False), 0.001, 0.5), mono=False)

    # the held world: one instant of rain smeared forever, plus a low glass tone
    src = norm(raw("rain_water"))[secs(3.0):secs(3.4)].mean(1)
    win = 1 << 14
    grain = src[:win] * np.hanning(win)
    mag = np.abs(np.fft.rfft(grain))
    total = secs(12.0)
    out = np.zeros((total + win, 2), np.float32)
    hop = win // 4
    for c in range(2):
        for i in range(0, total, hop):
            ph = RNG.uniform(0, 2 * np.pi, len(mag))
            out[i:i + win, c] += (np.fft.irfft(mag * np.exp(1j * ph), win) * np.hanning(win)).astype(np.float32)
    out = filt(norm(out[win:total]), lo=250, hi=5000)
    pad_t = len(out) / SR
    hum = stereo(tone(55.0, pad_t) * 0.5 + tone(82.6, pad_t) * 0.3 + tone(2637.0, pad_t) * 0.012)[: len(out)]
    write("A_frozen_loop", loop(mix((out, 0.30, 0), (hum, 0.22, 0)), 8.0, 1.5), peak=0.55)

    big = norm(raw("splash_big1"))
    surge = filt(norm(raw("shower")), lo=150)[: secs(2.2)] * decay(2.2, 0.7)[:, None]
    release = mix((resample(rev, 1.8), 0.6, 0.0), (big, 1.0, 0.18), (norm(raw("splash_big2")), 0.8, 0.26),
                  (surge, 0.75, 0.2), (norm(raw("pro_impact")), 0.7, 0.2), (drop, 0.8, 0.2),
                  (filt(norm(raw("rain_street"))[: secs(2.0)], lo=300) * np.linspace(1, 0, secs(2.0))[:, None], 0.7, 0.2),
                  length=2.9)
    write("F_release", fade(release, 0.001, 0.7), mono=False)
    dry = mix((resample(rev, 1.8), 0.6, 0.0), (norm(raw("pro_impact")), 0.7, 0.2), (drop, 0.8, 0.2), length=2.9)
    write("F_release_dry", fade(dry, 0.001, 0.7), mono=False)
    write("F_headsnap", fade(mix((norm(raw("rustle2")), 0.8, 0), (norm(raw("creak")), 0.5, 0.02),
                                 (norm(raw("rustle1")), 0.5, 0.07)), 0.002, 0.15))
    write("F_thunder_far", fade(norm(raw("thunder_far")), 0.01, 1.0), mono=False)
    write("F_thunder_crack", fade(norm(raw("thunder_crack")), 0.001, 1.0), mono=False)
    write("F_horn", fade(reverb(norm(raw("horn")), 3.0, 0.4), 0.05, 1.0), peak=0.6)
    write("F_siren", fade(reverb(norm(raw("siren")), 3.0, 0.4), 0.05, 1.0), peak=0.6)
    for name in ("curfew", "looked"):
        a = norm(read(FILM / f"pa_{name}.wav"))
        write(f"F_pa_{name}", fade(reverb(filt(a, lo=420, hi=3200), 1.8, 0.35), 0.01, 0.3))


if __name__ == "__main__":
    beds()
    sources()
    footsteps()
    gun()
    time_sounds()
    print("AUDIO DONE")
