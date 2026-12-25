#!/usr/bin/env python3
"""
Cinematic 3D spatial audio mixer & mastering engine for 'World in a Bottle' (v2).
All audio sources come from earshot (bottle/audio/assets/*.wav).
Drives physical glass-bottle occlusion, 3D stereo panning, dynamic clarity pockets,
and exact frame sync directly from bottle/frames/bottle_cam.json and main.js.
"""
import json
import math
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import maximum_filter1d

SR = 48000
LOOP_SEC = 12.0
N = int(round(SR * LOOP_SEC))  # 576,000 samples exact

ASSET_DIR = Path("bottle/audio/assets")
OUT_DIR = Path("bottle/audio/mix")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_wav(name: str) -> np.ndarray:
    data, sr = sf.read(ASSET_DIR / f"{name}.wav", dtype="float64", always_2d=True)
    if sr != SR:
        g = math.gcd(SR, sr)
        data = signal.resample_poly(data, SR // g, sr // g, axis=0)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    elif data.shape[1] > 2:
        data = data[:, :2]
    return data


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x * x) + 1e-18))


def norm_rms(x: np.ndarray, target_dbfs: float = -20.0) -> np.ndarray:
    r = rms(x)
    if r < 1e-9:
        return x
    return x * (db_to_lin(target_dbfs) / r)


def norm_peak(x: np.ndarray, target_dbfs: float = -3.0) -> np.ndarray:
    p = float(np.max(np.abs(x)) + 1e-12)
    return x * (db_to_lin(target_dbfs) / p)


def loop_bed(x: np.ndarray, target_n: int = N, xfade_s: float = 2.8) -> np.ndarray:
    """Turn a longer ambient bed into a 100% seamless equal-power circular loop."""
    xf = min(int(xfade_s * SR), max(1, len(x) - target_n))
    if len(x) < target_n + 1000:
        reps = int(math.ceil((target_n + int(xfade_s * SR)) / len(x))) + 1
        x = np.tile(x, (reps, 1))
        xf = int(xfade_s * SR)
    out = x[:target_n].copy()
    tail = x[target_n:target_n + xf]
    t = np.linspace(0.0, 1.0, xf, endpoint=False)[:, None]
    out[:xf] = out[:xf] * np.sin(0.5 * math.pi * t) + tail * np.cos(0.5 * math.pi * t)
    return out


def pan_stereo(x: np.ndarray, pan: float = 0.0, width: float = 1.0) -> np.ndarray:
    pan = max(-1.0, min(1.0, float(pan)))
    mid = 0.5 * (x[:, 0] + x[:, 1])
    side = 0.5 * (x[:, 0] - x[:, 1]) * width
    l = mid + side
    r = mid - side
    angle = (pan + 1.0) * 0.25 * math.pi
    gl = math.cos(angle) * math.sqrt(2.0)
    gr = math.sin(angle) * math.sqrt(2.0)
    return np.stack([l * gl, r * gr], axis=1)


def pitch_shift_simple(x: np.ndarray, semitones: float) -> np.ndarray:
    ratio = 2.0 ** (semitones / 12.0)
    new_len = max(16, int(round(len(x) / ratio)))
    idx = np.linspace(0, len(x) - 1, new_len)
    out = np.empty((new_len, 2), dtype="float64")
    src_idx = np.arange(len(x))
    out[:, 0] = np.interp(idx, src_idx, x[:, 0])
    out[:, 1] = np.interp(idx, src_idx, x[:, 1])
    return out


def fade_clip(x: np.ndarray, fade_in_s: float = 0.005, fade_out_s: float = 0.05) -> np.ndarray:
    y = x.copy()
    fi = min(int(fade_in_s * SR), len(y) // 2)
    fo = min(int(fade_out_s * SR), len(y) // 2)
    if fi > 1:
        # Cosine-shaped fade for zero slope discontinuity
        y[:fi] *= (0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, fi))))[:, None]
    if fo > 1:
        y[-fo:] *= (0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, fo))))[:, None]
    return y


def trim_clip(x: np.ndarray, start_s: float = 0.0, dur_s: float | None = None) -> np.ndarray:
    i0 = max(0, int(round(start_s * SR)))
    if dur_s is None:
        return x[i0:]
    i1 = min(len(x), i0 + int(round(dur_s * SR)))
    return x[i0:i1]


def add_circular(buf: np.ndarray, clip: np.ndarray, start_s: float, gain_db: float = 0.0,
                 pan: float = 0.0, width: float = 1.0) -> None:
    g = db_to_lin(gain_db)
    c = pan_stereo(clip * g, pan=pan, width=width)
    start = int(round(start_s * SR)) % N
    m = len(c)
    if m >= N:
        for offset in range(0, m, N):
            seg = c[offset:min(m, offset + N)]
            add_circular(buf, seg, start_s, gain_db=0.0, pan=0.0, width=1.0)
        return
    end = start + m
    if end <= N:
        buf[start:end] += c
    else:
        k = N - start
        buf[start:N] += c[:k]
        buf[0:m - k] += c[k:]


def filt_circular(x: np.ndarray, sos: np.ndarray) -> np.ndarray:
    pad = min(SR * 2, N // 2)
    ext = np.concatenate([x[-pad:], x, x[:pad]], axis=0)
    y = signal.sosfilt(sos, ext, axis=0)
    return y[pad:pad + N]


def lowpass_circ(x: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    sos = signal.butter(order, cutoff_hz, btype="low", fs=SR, output="sos")
    return filt_circular(x, sos)


def highpass_circ(x: np.ndarray, cutoff_hz: float, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, cutoff_hz, btype="high", fs=SR, output="sos")
    return filt_circular(x, sos)


def peaking_eq_circ(x: np.ndarray, freq_hz: float, q: float, gain_db: float) -> np.ndarray:
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq_hz / SR
    alpha = math.sin(w0) / (2.0 * q)
    b0 = 1.0 + alpha * A
    b1 = -2.0 * math.cos(w0)
    b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A
    a1 = -2.0 * math.cos(w0)
    a2 = 1.0 - alpha / A
    sos = np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]])
    return filt_circular(x, sos)


def highshelf_circ(x: np.ndarray, freq_hz: float, gain_db: float, s: float = 0.7) -> np.ndarray:
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq_hz / SR
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / 2.0 * math.sqrt((A + 1.0 / A) * (1.0 / s - 1.0) + 2.0)
    sqA = 2.0 * math.sqrt(A) * alpha
    b0 = A * ((A + 1) + (A - 1) * cw + sqA)
    b1 = -2 * A * ((A - 1) + (A + 1) * cw)
    b2 = A * ((A + 1) + (A - 1) * cw - sqA)
    a0 = (A + 1) - (A - 1) * cw + sqA
    a1 = 2 * ((A - 1) - (A + 1) * cw)
    a2 = (A + 1) - (A - 1) * cw - sqA
    sos = np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]])
    return filt_circular(x, sos)


def lowshelf_circ(x: np.ndarray, freq_hz: float, gain_db: float, s: float = 0.7) -> np.ndarray:
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq_hz / SR
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / 2.0 * math.sqrt((A + 1.0 / A) * (1.0 / s - 1.0) + 2.0)
    sqA = 2.0 * math.sqrt(A) * alpha
    b0 = A * ((A + 1) - (A - 1) * cw + sqA)
    b1 = 2 * A * ((A - 1) - (A + 1) * cw)
    b2 = A * ((A + 1) - (A - 1) * cw - sqA)
    a0 = (A + 1) + (A - 1) * cw + sqA
    a1 = -2 * ((A - 1) + (A + 1) * cw)
    a2 = (A + 1) + (A - 1) * cw - sqA
    sos = np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]])
    return filt_circular(x, sos)


def circular_reverb(x: np.ndarray, rt60_s: float = 2.8, predelay_s: float = 0.030,
                    damp_hz: float = 3600.0, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    ir_len = min(N, int((rt60_s * 1.4 + predelay_s) * SR))
    t = np.arange(ir_len) / SR
    tau = rt60_s / math.log(1000.0)
    env = np.exp(-np.maximum(0.0, t - predelay_s) / tau)
    env[t < predelay_s] = 0.0
    env *= np.clip((t - predelay_s) / 0.035, 0.0, 1.0)

    ir = np.zeros((ir_len, 2), dtype="float64")
    for ch in range(2):
        noise = rng.standard_normal(ir_len) * env
        sos_lp = signal.butter(2, damp_hz, btype="low", fs=SR, output="sos")
        sos_hp = signal.butter(2, 120.0, btype="high", fs=SR, output="sos")
        ir[:, ch] = signal.sosfilt(sos_hp, signal.sosfilt(sos_lp, noise))
    ir /= np.sqrt(np.mean(np.sum(ir ** 2, axis=0)) + 1e-12) * 1.35

    ir_pad = np.zeros((N, 2), dtype="float64")
    ir_pad[:ir_len] = ir
    out = np.zeros((N, 2), dtype="float64")
    for ch in range(2):
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch]) * np.fft.rfft(ir_pad[:, ch]), n=N)
    return out


def smooth_curve(arr: np.ndarray, win_s: float = 0.12) -> np.ndarray:
    w = max(3, int(round(win_s * SR)))
    if w % 2 == 0:
        w += 1
    ker = np.hanning(w)
    ker /= ker.sum()
    pad = w // 2
    ext = np.concatenate([arr[-pad:], arr, arr[:pad]])
    return np.convolve(ext, ker, mode="valid")[:len(arr)]


def env_bell(t_arr: np.ndarray, t0: float, t1: float, rise_s: float = 0.3, fall_s: float = 0.3) -> np.ndarray:
    e = np.zeros_like(t_arr)
    for k in (-1, 0, 1):
        tt = t_arr + k * LOOP_SEC
        up = np.clip((tt - t0) / max(rise_s, 1e-4), 0.0, 1.0)
        dn = np.clip((t1 - tt) / max(fall_s, 1e-4), 0.0, 1.0)
        w = 0.5 * (1.0 - np.cos(math.pi * up)) * 0.5 * (1.0 - np.cos(math.pi * dn))
        e = np.maximum(e, w)
    return e


def load_camera_curves():
    with open("bottle/frames/bottle_cam.json") as f:
        cam = json.load(f)
    n_f = len(cam)
    t_f = np.arange(n_f + 1) / 60.0
    t_a = np.arange(N) / SR

    def interp_scalar(vals):
        v = np.array(vals + [vals[0]], dtype="float64")
        return np.interp(t_a, t_f, v)

    inside_raw = interp_scalar([c["inside"] for c in cam])
    flare = interp_scalar([c["flare"] for c in cam])
    px = interp_scalar([c["pos"][0] for c in cam])
    py = interp_scalar([c["pos"][1] for c in cam])
    pz = interp_scalar([c["pos"][2] for c in cam])
    d_bottle = np.sqrt(px ** 2 + (py + 0.1) ** 2 + pz ** 2)

    return {
        "t": t_a,
        "inside_raw": inside_raw,
        "inside_smooth": smooth_curve(inside_raw, win_s=0.22),
        "inside_fast": smooth_curve(inside_raw, win_s=0.10),
        "flare": flare,
        "d_bottle": d_bottle,
    }


def soft_bus_compressor(x: np.ndarray, thresh_db: float = -10.5, ratio: float = 2.0,
                        attack_s: float = 0.015, release_s: float = 0.18) -> np.ndarray:
    env = np.max(np.abs(x), axis=1)
    pad = SR
    ext = np.concatenate([env[-pad:], env, env[:pad]])
    alpha_r = math.exp(-1.0 / (release_s * SR))
    sm = signal.lfilter([1.0 - alpha_r], [1.0, -alpha_r], ext)[pad:pad + N]
    alpha_a = math.exp(-1.0 / (attack_s * SR))
    sm2 = signal.lfilter([1.0 - alpha_a], [1.0, -alpha_a], ext)[pad:pad + N]
    det = np.maximum(sm, sm2 * 0.85) + 1e-9
    det_db = 20.0 * np.log10(det)
    over = np.maximum(0.0, det_db - thresh_db)
    knee = 4.0
    in_knee = (det_db > thresh_db - knee / 2.0) & (det_db < thresh_db + knee / 2.0)
    gr_db = np.where(
        in_knee,
        ((det_db - thresh_db + knee / 2.0) ** 2) / (2.0 * knee) * (1.0 - 1.0 / ratio),
        over * (1.0 - 1.0 / ratio),
    )
    return x * (10.0 ** (-gr_db / 20.0))[:, None]


def true_peak_limiter(x: np.ndarray, ceiling_db: float = -1.2) -> np.ndarray:
    ceil = db_to_lin(ceiling_db)
    peak = np.max(np.abs(x), axis=1)
    la = int(0.005 * SR)
    pad = SR // 2
    p_ext = np.concatenate([peak[-pad:], peak, peak[:pad]])
    p_max = maximum_filter1d(p_ext, size=la * 2 + 1)
    req_gain = np.minimum(1.0, ceil / (p_max + 1e-12))
    w = int(0.030 * SR)
    ker = np.hanning(w)
    ker /= ker.sum()
    g_smooth = np.convolve(req_gain, ker, mode="same")[pad:pad + N]
    y = x * np.minimum(g_smooth, req_gain[pad:pad + N])[:, None]
    os4 = signal.resample_poly(y, 4, 1, axis=0)
    tp = float(np.max(np.abs(os4)))
    if tp > ceil:
        y *= (ceil / tp) * 0.995
    return y


def measure_lufs_approx(x: np.ndarray) -> float:
    y = highshelf_circ(x, 1681.0, 4.0, s=0.71)
    y = highpass_circ(y, 38.0, order=2)
    blk = int(0.4 * SR)
    hop = int(0.1 * SR)
    powers = []
    for i in range(0, N - blk + 1, hop):
        seg = y[i:i + blk]
        p = float(np.mean(seg[:, 0] ** 2) + np.mean(seg[:, 1] ** 2))
        if p > 10.0 ** ((-70.0 + 0.691) / 10.0):
            powers.append(p)
    if not powers:
        return -70.0
    p_arr = np.array(powers)
    avg = np.mean(p_arr)
    gated = p_arr[p_arr >= avg * 10.0 ** (-10.0 / 10.0)]
    if len(gated) == 0:
        gated = p_arr
    return float(-0.691 + 10.0 * math.log10(float(np.mean(gated)) + 1e-18))


def main():
    print("=== Mixing World in a Bottle v2 ===")
    cam = load_camera_curves()
    t = cam["t"]
    inside_s = cam["inside_smooth"]
    inside_f = cam["inside_fast"]
    outside_s = 1.0 - inside_s
    d_bottle = cam["d_bottle"]

    glass_approach = np.clip((5.5 - d_bottle) / 4.2, 0.0, 1.0) * (1.0 - inside_f)
    glass_approach = smooth_curve(glass_approach, win_s=0.18)

    # =========================================================================
    # BUS 1: EXTERIOR DESK & ROOM (whisper-quiet dark study, crisp tactile cursor!)
    # =========================================================================
    bus_desk = np.zeros((N, 2), dtype="float64")
    room_bed = norm_rms(loop_bed(load_wav("room_tone")), -37.0)
    clock_bed = norm_rms(loop_bed(load_wav("clock_tick")), -40.0)
    clock_bed = lowpass_circ(highpass_circ(clock_bed, 300.0), 3200.0)

    desk_env = (outside_s ** 1.4)[:, None]
    bus_desk += room_bed * desk_env
    # Antique study clock is now a delicate cozy whisper in the far background!
    bus_desk += pan_stereo(clock_bed, pan=0.40, width=0.4) * desk_env * db_to_lin(-5.5)

    # Crisp tactile mouse click when cursor grabs bottle (0.48s) and releases (2.65s)
    c_press = norm_peak(load_wav("cursor_press"), -3.0)
    c_rel = norm_peak(load_wav("cursor_release"), -6.0)
    add_circular(bus_desk, fade_clip(c_press, 0.002, 0.02), start_s=0.48, gain_db=-7.5, pan=0.05, width=0.25)
    add_circular(bus_desk, fade_clip(c_rel, 0.002, 0.02),   start_s=2.65, gain_db=-10.5, pan=0.18, width=0.25)

    # Subtle velvet orbit drag + gentle glass resonance when grabbing bottle
    drag1 = lowpass_circ(norm_peak(load_wav("orbit_drag_1"), -8.0) if len(load_wav("orbit_drag_1")) == N else np.zeros((N, 2)), 2500.0)
    d1 = norm_peak(load_wav("orbit_drag_1"), -7.0)
    d2 = norm_peak(load_wav("orbit_drag_2"), -7.0)
    glass_set = norm_peak(load_wav("glass_set"), -7.0)
    add_circular(bus_desk, fade_clip(d1, 0.03, 0.08), start_s=0.72, gain_db=-19.0, pan=-0.25, width=0.4)
    add_circular(bus_desk, fade_clip(d2, 0.03, 0.08), start_s=1.78, gain_db=-18.0, pan=0.20, width=0.4)
    add_circular(bus_desk, fade_clip(glass_set, 0.004, 0.06), start_s=0.485, gain_db=-18.5, pan=0.0, width=0.35)

    # =========================================================================
    # BUS 2: INSIDE-THE-BOTTLE STORM WORLD (sculpted for clarity & huge contrast!)
    # =========================================================================
    bus_storm_amb = np.zeros((N, 2), dtype="float64")
    bus_storm_sfx = np.zeros((N, 2), dtype="float64")
    bus_town_warm = np.zeros((N, 2), dtype="float64")
    bus_thunder = np.zeros((N, 2), dtype="float64")
    bus_reverb_send = np.zeros((N, 2), dtype="float64")

    # Sculpted core storm ambience (leaner, cleaner, NEVER a flat wall of noise!)
    waves_rocks = norm_rms(loop_bed(load_wav("waves_rocks")), -21.0)
    wind_gale = norm_rms(loop_bed(load_wav("wind_gale")), -23.0)
    wind_win = norm_rms(loop_bed(load_wav("wind_window")), -28.0)
    rain_wood = norm_rms(loop_bed(load_wav("rain_wood")), -24.0)
    rain_water = norm_rms(loop_bed(load_wav("rain_water")), -26.5)
    rain_glass = norm_rms(loop_bed(load_wav("rain_glass")), -23.0)

    # Dynamic breathing:
    # - Open water & ship (3.95-6.4s): bold roaring ocean swells + gale wind!
    # - Sheltered glowing harbour town (6.4-9.4s): storm sea backs down ~4 dB so warm town,
    #   chapel bell, and heart-stirring piano/harp melody shine with gorgeous clarity!
    e_sea = 1.0 - 0.38 * env_bell(t, 6.4, 9.45, 0.75, 0.5)
    e_wind = 1.0 - 0.30 * env_bell(t, 6.6, 9.3, 0.7, 0.5)
    e_rain_roof = 0.45 + 0.55 * env_bell(t, 6.2, 9.6, 0.6, 0.4)
    e_near_glass = env_bell(t, 3.0, 4.30, 0.5, 0.35) + env_bell(t, 9.35, 10.7, 0.35, 0.5)

    bus_storm_amb += waves_rocks * e_sea[:, None]
    bus_storm_amb += wind_gale * e_wind[:, None]
    bus_storm_amb += wind_win * e_wind[:, None]
    bus_storm_amb += rain_water * e_sea[:, None] * db_to_lin(-2.0)
    bus_storm_amb += rain_wood * e_rain_roof[:, None]
    # Carve a wide subtle pocket (650 Hz - 2800 Hz) so ship creaks, bell, piano & harp sing cleanly!
    bus_storm_amb = peaking_eq_circ(bus_storm_amb, freq_hz=1350.0, q=0.75, gain_db=-4.0)
    bus_storm_amb = lowshelf_circ(bus_storm_amb, 115.0, 1.8)

    # Rain streaking on curved glass wall as camera approaches/exits the bottle!
    bus_desk += rain_glass * (e_near_glass * (0.7 * outside_s + 0.3 * inside_s))[:, None] * db_to_lin(-5.5)

    # --- SAILING SHIP FOLEY (3.95s - 5.95s, crisp & tactile in 3D stereo!) ---
    creak1 = pitch_shift_simple(norm_peak(load_wav("ship_creak_1"), -2.5), -3.5)
    creak2 = pitch_shift_simple(norm_peak(load_wav("ship_creak_2"), -2.5), -4.5)
    sail1 = norm_peak(load_wav("sail_flap_1"), -2.5)
    sail2 = norm_peak(load_wav("sail_flap_2"), -2.5)
    rope1 = norm_peak(load_wav("rigging_whip"), -3.5)
    splash1 = norm_peak(load_wav("bow_splash_1"), -2.0)
    splash2 = norm_peak(load_wav("bow_splash_2"), -2.0)
    cliff1 = norm_peak(load_wav("cliff_splash_1"), -2.0)
    cliff2 = norm_peak(load_wav("cliff_splash_2"), -3.0)

    # Passing right along the galleon's port side!
    add_circular(bus_storm_sfx, fade_clip(splash1, 0.015, 0.25), start_s=4.06, gain_db=-1.0, pan=-0.22, width=0.85)
    add_circular(bus_storm_sfx, fade_clip(creak1, 0.03, 0.18),   start_s=4.18, gain_db=-0.5, pan=-0.35, width=0.65)
    add_circular(bus_storm_sfx, fade_clip(sail1, 0.02, 0.14),    start_s=4.42, gain_db=-1.0, pan=-0.18, width=0.75)
    add_circular(bus_storm_sfx, fade_clip(rope1, 0.02, 0.10),    start_s=4.82, gain_db=-5.5, pan=-0.10, width=0.65)
    add_circular(bus_storm_sfx, fade_clip(creak2, 0.04, 0.22),   start_s=4.98, gain_db=-1.0, pan=-0.45, width=0.65)
    add_circular(bus_storm_sfx, fade_clip(splash2, 0.015, 0.25), start_s=5.14, gain_db=-1.5, pan=-0.05, width=0.85)
    add_circular(bus_storm_sfx, fade_clip(sail2, 0.02, 0.14),    start_s=5.36, gain_db=-1.8, pan=-0.52, width=0.75)
    # Waves breaking on rocky lighthouse cliffs
    add_circular(bus_storm_sfx, fade_clip(cliff1, 0.02, 0.28),   start_s=5.92, gain_db=-2.5, pan=0.25, width=0.85)
    add_circular(bus_storm_sfx, fade_clip(cliff2, 0.02, 0.20),   start_s=7.12, gain_db=-5.5, pan=0.35, width=0.80)

    # --- TERRACED HARBOUR TOWN & CHAPEL (6.3s - 9.4s) ---
    hearth_bed = lowpass_circ(norm_rms(loop_bed(load_wav("town_hearth")), -23.5), 2600.0)
    tavern_bed = lowpass_circ(highpass_circ(norm_rms(loop_bed(load_wav("town_tavern")), -28.0), 250.0), 1500.0)
    e_town_close = env_bell(t, 6.45, 9.25, 0.75, 0.55)
    bus_town_warm += pan_stereo(hearth_bed, pan=0.14, width=0.75) * e_town_close[:, None] * db_to_lin(-1.5)
    bus_town_warm += pan_stereo(tavern_bed, pan=0.20, width=0.60) * e_town_close[:, None] * db_to_lin(-5.5)

    # Haunting resonant chapel/harbour bell tolling over the glowing hillside town!
    bell_d3 = fade_clip(norm_peak(load_wav("chapel_bell_d3"), -2.0), 0.012, 0.55)
    bell_a3 = fade_clip(norm_peak(load_wav("chapel_bell_a3"), -3.0), 0.012, 0.55)
    add_circular(bus_town_warm,   bell_d3, start_s=6.80, gain_db=-4.5, pan=0.32, width=0.55)
    add_circular(bus_reverb_send, bell_d3, start_s=6.80, gain_db=-2.5, pan=0.32, width=0.90)
    add_circular(bus_town_warm,   bell_a3, start_s=8.50, gain_db=-8.5, pan=0.24, width=0.55)
    add_circular(bus_reverb_send, bell_a3, start_s=8.50, gain_db=-5.5, pan=0.24, width=0.90)

    # --- EXACT-SYNC LIGHTNING & THUNDER (6 bolts, theatrical & unmistakable!) ---
    th_crack1 = norm_peak(trim_clip(load_wav("thunder_crack_1"), 0.42, 3.6), -1.0)
    th_crack2 = norm_peak(trim_clip(load_wav("thunder_crack_2"), 0.49, 3.6), -1.0)
    th_clap1  = norm_peak(trim_clip(load_wav("thunder_clap_1"),  2.15, 3.4), -1.5)
    th_dist1  = norm_peak(trim_clip(load_wav("thunder_dist_1"),  2.90, 3.4), -1.5)
    th_dist2  = norm_peak(trim_clip(load_wav("thunder_dist_2"),  0.55, 3.2), -2.0)
    th_dist3  = norm_peak(trim_clip(load_wav("thunder_dist_3"),  1.65, 3.0), -2.0)

    # Exterior strikes (muffled through glass): crisp miniature snap right at 0.00s hooks scroll-stoppers!
    add_circular(bus_thunder, fade_clip(th_dist1,  0.02, 0.7), start_s=11.86, gain_db=+4.5, pan=-0.10, width=0.7)
    add_circular(bus_thunder, fade_clip(th_dist2,  0.03, 0.7), start_s=2.02,  gain_db=+2.5, pan=-0.30, width=0.7)
    add_circular(bus_thunder, fade_clip(th_dist3,  0.03, 0.7), start_s=10.35, gain_db=+2.0, pan=-0.20, width=0.7)
    # Interior strikes (huge, crisp, chest-shaking!):
    add_circular(bus_thunder, fade_clip(th_crack1, 0.008, 0.7), start_s=4.41, gain_db=+3.2, pan=-0.15, width=0.95)
    add_circular(bus_thunder, fade_clip(th_clap1,  0.015, 0.7), start_s=6.21, gain_db=-0.5, pan=0.15,  width=0.85)
    add_circular(bus_thunder, fade_clip(th_crack2, 0.008, 0.7), start_s=7.78, gain_db=+2.8, pan=0.22,  width=0.95)

    # Brief micro-duck on storm ambience right at the two huge inside thunder cracks so they SNAP!
    thunder_duck = (
        1.0
        - 0.25 * env_bell(t, 4.46, 4.95, 0.03, 0.35)
        - 0.25 * env_bell(t, 7.83, 8.32, 0.03, 0.35)
    )
    inside_world = bus_storm_amb * thunder_duck[:, None] + bus_storm_sfx + bus_town_warm + bus_thunder

    # =========================================================================
    # PHYSICAL GLASS BOTTLE OCCLUSION ENGINE
    # =========================================================================
    world_open = highpass_circ(inside_world, 28.0, order=2)
    world_open = lowshelf_circ(world_open, 105.0, 1.8)

    world_mid = lowpass_circ(highpass_circ(inside_world, 85.0, order=2), 2100.0, order=2)
    world_mid = pan_stereo(world_mid, pan=0.0, width=0.58) * db_to_lin(-4.5)

    # Outside the bottle: clearly audible, unmistakable miniature storm trapped inside curved glass!
    world_glass = lowpass_circ(highpass_circ(inside_world, 170.0, order=2), 780.0, order=3)
    world_glass = peaking_eq_circ(world_glass, freq_hz=450.0, q=2.6, gain_db=4.0)
    world_glass = peaking_eq_circ(world_glass, freq_hz=880.0, q=3.2, gain_db=2.5)
    world_glass = pan_stereo(world_glass, pan=-0.04, width=0.26) * db_to_lin(-8.5)

    w_open = inside_s
    w_mid = (1.0 - w_open) * (glass_approach ** 1.25) * 0.85
    w_glass = np.clip(1.0 - w_open - w_mid, 0.0, 1.0)
    w_sum = w_open + w_mid + w_glass + 1e-12
    w_open /= w_sum
    w_mid /= w_sum
    w_glass /= w_sum

    bus_world_final = (
        world_open * w_open[:, None]
        + world_mid * w_mid[:, None]
        + world_glass * w_glass[:, None]
    )

    # =========================================================================
    # BUS 3: GLASS PORTAL TRANSITIONS & RADIANT LIGHTHOUSE BEAM SWEEP
    # =========================================================================
    bus_fx = np.zeros((N, 2), dtype="float64")

    dive_riser = norm_peak(load_wav("dive_riser"), -3.5)
    dive_whoosh = norm_peak(load_wav("dive_whoosh"), -2.5)
    dive_sub = norm_peak(load_wav("dive_sub"), -2.5)
    wine_a4 = norm_peak(load_wav("wine_glass_a4"), -3.5)
    wine_d5 = norm_peak(load_wav("wine_glass_d5"), -3.5)
    exit_swoosh = norm_peak(load_wav("exit_swoosh"), -3.5)
    exit_whoosh = norm_peak(load_wav("exit_whoosh"), -3.5)
    glass_tap = norm_peak(load_wav("glass_tap"), -5.0)
    underwater_bed = norm_rms(loop_bed(load_wav("underwater")), -18.5)

    # DIVE IN through glass wall (EXACT t = 3.95s)
    add_circular(bus_fx, fade_clip(dive_riser, 0.18, 0.08), start_s=2.78, gain_db=-8.5, pan=0.0, width=0.85)
    add_circular(bus_fx, fade_clip(dive_whoosh, 0.08, 0.25), start_s=3.61, gain_db=-4.0, pan=0.0, width=1.0)
    add_circular(bus_fx, fade_clip(dive_sub, 0.04, 0.35),    start_s=3.55, gain_db=-6.0, pan=0.0, width=0.35)
    # Magical singing curved-glass chord right as lens pierces the bottle wall!
    add_circular(bus_fx, fade_clip(wine_a4, 0.06, 0.65), start_s=3.84, gain_db=-9.0,  pan=-0.28, width=0.75)
    add_circular(bus_fx, fade_clip(wine_d5, 0.08, 0.65), start_s=3.92, gain_db=-10.0, pan=0.28,  width=0.75)
    add_circular(bus_reverb_send, fade_clip(wine_d5, 0.08, 0.55), start_s=3.92, gain_db=-6.0, pan=0.0, width=1.0)

    # Split-second liquid-glass underwater wash across the boundary
    e_portal_liq = env_bell(t, 3.74, 4.16, 0.16, 0.18) + 0.75 * env_bell(t, 9.64, 10.00, 0.15, 0.18)
    bus_fx += lowpass_circ(underwater_bed, 1500.0) * e_portal_liq[:, None] * db_to_lin(-6.0)

    # RADIANT LIGHTHOUSE BEAM SWEEP across camera lens (exact peak t = 9.37s!)
    beam_cym = norm_peak(trim_clip(load_wav("beam_cymbal"), 1.25, 2.3), -4.0)
    beam_bowl = norm_peak(load_wav("beam_bowl"), -3.5)
    beam_gpad = norm_peak(trim_clip(load_wav("beam_glass_pad_f4"), 0.0, 2.4), -3.5)
    add_circular(bus_fx, fade_clip(beam_cym,  0.45, 0.55), start_s=7.80, gain_db=-10.0, pan=0.0,  width=1.0)
    add_circular(bus_fx, fade_clip(beam_bowl, 0.25, 0.70), start_s=8.92, gain_db=-9.5,  pan=0.12, width=0.9)
    add_circular(bus_fx, fade_clip(beam_gpad, 0.35, 0.70), start_s=8.62, gain_db=-8.5,  pan=0.0,  width=1.0)
    add_circular(bus_reverb_send, fade_clip(beam_bowl, 0.25, 0.60), start_s=8.92, gain_db=-6.5, pan=0.0, width=1.0)

    # PULL OUT through glass wall (EXACT t = 9.80s)
    add_circular(bus_fx, fade_clip(exit_swoosh, 0.04, 0.25), start_s=9.68, gain_db=-5.5, pan=0.0, width=0.9)
    add_circular(bus_fx, fade_clip(exit_whoosh, 0.15, 0.45), start_s=9.95, gain_db=-9.5, pan=0.0, width=0.8)
    add_circular(bus_fx, fade_clip(wine_d5, 0.04, 0.65),     start_s=9.76, gain_db=-10.5, pan=0.18, width=0.65)
    add_circular(bus_fx, fade_clip(glass_tap, 0.005, 0.08),  start_s=9.82, gain_db=-18.5, pan=-0.10, width=0.4)

    # =========================================================================
    # BUS 4: EMOTIONAL CINEMATIC SCORE (100% pure diatonic Dm7 -> Bbmaj9 -> F -> C -> Dm!)
    # =========================================================================
    bus_music = np.zeros((N, 2), dtype="float64")

    drone_d2 = norm_rms(trim_clip(load_wav("drone_d2"), 0.0, 6.4), -19.5)
    pad_f    = norm_rms(trim_clip(load_wav("pad_strings_f3"), 0.0, 3.0), -19.0)   # F-A-C (over D2 = Dm7!)
    pad_bb   = norm_rms(trim_clip(load_wav("pad_warm_bb2"), 0.0, 2.8), -19.0)     # Bb-D-F (Bbmaj!)
    pad_c    = norm_rms(trim_clip(load_wav("pad_warm_c3"), 0.0, 2.2), -20.0)      # C-E-G (C!)
    pad_air  = norm_rms(trim_clip(load_wav("pad_air_f3"), 0.0, 2.6), -20.0)       # F-A-C airy tail!

    # Lush warm harmonic bed: Dm7 (3.92s) -> Bbmaj9 (5.95s) -> F (7.35s) -> C (8.55s) -> airy Dm7 resolve!
    add_circular(bus_music, fade_clip(drone_d2, 0.70, 1.40), start_s=3.65, gain_db=-7.5, pan=0.0,   width=0.45)
    add_circular(bus_music, fade_clip(pad_f,    0.60, 1.25), start_s=3.92, gain_db=-5.2, pan=-0.10, width=0.95)
    add_circular(bus_music, fade_clip(pad_bb,   0.75, 1.25), start_s=5.95, gain_db=-4.2, pan=-0.12, width=1.00)
    add_circular(bus_music, fade_clip(pad_f,    0.75, 1.25), start_s=7.35, gain_db=-3.8, pan=0.12,  width=1.00)
    add_circular(bus_music, fade_clip(pad_c,    0.55, 1.15), start_s=8.55, gain_db=-8.0, pan=-0.15, width=0.95)
    add_circular(bus_music, fade_clip(pad_air,  0.55, 1.50), start_s=9.40, gain_db=-9.5, pan=0.0,   width=0.85)

    # Delicate Felt Piano, Harp & Celesta Motif (heart-stirring warmth!)
    p_d3 = norm_peak(load_wav("piano_d3"), -3.5)
    p_a3 = norm_peak(load_wav("piano_a3"), -3.5)
    p_d4 = norm_peak(load_wav("piano_d4"), -3.5)
    p_f4 = norm_peak(load_wav("piano_f4"), -3.5)
    p_a4 = norm_peak(load_wav("piano_a4"), -3.5)
    p_c5 = norm_peak(load_wav("piano_c5"), -3.5)
    p_d5 = norm_peak(load_wav("piano_d5"), -3.5)

    h_d4 = norm_peak(load_wav("harp_d4"), -3.5)
    h_f4 = norm_peak(load_wav("harp_f4"), -3.5)
    h_a4 = norm_peak(load_wav("harp_a4"), -3.5)
    h_c5 = norm_peak(load_wav("harp_c5"), -3.5)
    h_d5 = norm_peak(load_wav("harp_d5"), -3.5)
    h_f5 = norm_peak(load_wav("harp_f5"), -3.5)

    cel_a5 = norm_peak(load_wav("celesta_a5"), -4.5)
    cel_d5 = norm_peak(load_wav("celesta_d5"), -4.5)

    def place_note(clip, t_s, gain_db, pan=0.0, rev_db=-4.5):
        c = fade_clip(clip, 0.004, 0.45)
        add_circular(bus_music, c, start_s=t_s, gain_db=gain_db, pan=pan, width=0.70)
        add_circular(bus_reverb_send, c, start_s=t_s, gain_db=gain_db + rev_db, pan=pan * 0.8, width=0.95)

    # Whispered magical desk motif as cursor orbits the glowing bottle (1.3s - 2.7s)
    place_note(p_d4, 1.30, -17.5, pan=-0.12, rev_db=-3.5)
    place_note(h_a4, 2.48, -18.5, pan=0.18,  rev_db=-3.0)

    # Grand entry chord bloom right as we pierce the glass wall (3.95s)
    place_note(p_d3, 3.96, -7.5,  pan=-0.08, rev_db=-3.5)
    place_note(p_a3, 4.02, -10.0, pan=0.12,  rev_db=-3.5)
    place_note(p_d4, 4.08, -11.0, pan=0.0,   rev_db=-3.5)
    place_note(h_d4, 4.95, -11.5, pan=-0.22, rev_db=-3.5)
    place_note(h_f4, 5.52, -11.0, pan=0.18,  rev_db=-3.5)

    # SOARING GOLDEN LANTERN TOWN MOTIF (6.30s -> 9.45s):
    # Expressive, clear, deeply emotional
    place_note(p_d4,   6.32, -6.5,  pan=-0.18, rev_db=-3.0)
    place_note(h_d4,   6.36, -9.5,  pan=0.22,  rev_db=-3.0)
    place_note(p_f4,   6.86, -6.0,  pan=-0.10, rev_db=-3.0)
    place_note(h_a4,   7.15, -9.0,  pan=0.25,  rev_db=-3.0)
    place_note(p_a4,   7.42, -5.2,  pan=0.05,  rev_db=-2.5)
    place_note(p_c5,   7.96, -5.5,  pan=-0.12, rev_db=-2.5)
    place_note(h_f5,   8.02, -9.5,  pan=0.28,  rev_db=-2.5)
    place_note(p_d5,   8.45, -4.8,  pan=0.10,  rev_db=-2.5)
    place_note(cel_a5, 8.50, -11.5, pan=-0.26, rev_db=-1.5)
    place_note(h_d5,   8.92, -8.5,  pan=-0.18, rev_db=-2.5)
    place_note(p_a4,   9.05, -7.2,  pan=0.12,  rev_db=-2.5)
    # Radiant golden lighthouse beam peak shimmer (9.37s)
    place_note(cel_d5, 9.35, -9.5,  pan=0.0,   rev_db=-1.5)
    place_note(h_a4,   9.40, -10.0, pan=-0.22, rev_db=-2.0)
    # Soft warm resolution settling back onto the quiet dark wooden study desk
    place_note(p_d4,  10.35, -13.0, pan=-0.05, rev_db=-3.0)
    place_note(p_d3,  10.38, -14.5, pan=0.05,  rev_db=-3.5)

    bus_music = highpass_circ(bus_music, 55.0, order=2)
    bus_music = lowpass_circ(bus_music, 12500.0, order=2)

    # =========================================================================
    # SHARED CINEMATIC REVERB BUS (circular!)
    # =========================================================================
    bus_reverb_send += bus_music * db_to_lin(-8.0)
    bus_reverb_send += bus_thunder * (inside_s[:, None] * db_to_lin(-11.0))
    bus_reverb = circular_reverb(bus_reverb_send, rt60_s=2.8, predelay_s=0.030, damp_hz=3500.0)

    # =========================================================================
    # MASTER SUM, GLUE & BROADCAST MASTERING
    # =========================================================================
    master = (
        bus_desk * db_to_lin(0.0)
        + bus_world_final * db_to_lin(0.5)
        + bus_fx * db_to_lin(0.8)
        + bus_music * db_to_lin(1.5)
        + bus_reverb * db_to_lin(-3.5)
    )

    master = highpass_circ(master, 26.0, order=2)
    master = lowshelf_circ(master, 95.0, 1.2)
    master = highshelf_circ(master, 8500.0, 1.0)
    master = soft_bus_compressor(master, thresh_db=-10.5, ratio=2.0, attack_s=0.014, release_s=0.18)

    cur_lufs = measure_lufs_approx(master)
    target_lufs = -14.5
    makeup_db = max(-6.0, min(10.0, target_lufs - cur_lufs))
    master *= db_to_lin(makeup_db)
    master = true_peak_limiter(master, ceiling_db=-1.2)

    final_lufs = measure_lufs_approx(master)
    peak_dbfs = 20.0 * math.log10(float(np.max(np.abs(master))) + 1e-12)
    seam_diff = float(np.max(np.abs(master[-1] - master[0])))

    out_wav = OUT_DIR / "soundtrack_final.wav"
    sf.write(out_wav, master, SR, subtype="PCM_24")
    sf.write(OUT_DIR / "soundtrack_final_loop2x.wav", np.concatenate([master, master], axis=0), SR, subtype="PCM_16")

    print(f"DONE: {out_wav}")
    print(f"  Integrated LUFS (approx): {final_lufs:.2f} LUFS (makeup {makeup_db:+.2f} dB)")
    print(f"  Peak: {peak_dbfs:.2f} dBFS | Seam delta: {seam_diff:.6f}\n")
    for s in range(12):
        seg = master[s * SR:(s + 1) * SR]
        r_db = 20.0 * math.log10(rms(seg) + 1e-12)
        p_db = 20.0 * math.log10(float(np.max(np.abs(seg))) + 1e-12)
        bar = "#" * max(1, int((r_db + 40) * 1.2))
        print(f"  {s:2d}-{s+1:2d}s | RMS {r_db:6.1f} dB | peak {p_db:6.1f} dB | {bar}")


if __name__ == "__main__":
    main()
