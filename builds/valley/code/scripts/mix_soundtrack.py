"""
Cinema soundtrack mix & master for the 28.000s Exoplanet Valley V4 video.

Combines:
- Original StarEngine-inspired Lyria 3.5 orchestral score
  (take10_starengine_lyria35.mp3, slice 32.02s..60.02s = exact 28.000s)
- Curated, sparse earshot nature ambience & foley bus (sfx_v4_nature)
- Sparse, tasteful StarEngine sci-fi & transition precision SFX bus (sfx_v4_scifi)
- Studio mastering chain: 48 kHz 24-bit stereo, music-driven gentle dynamic ducking on
  nature bus, clean subsonic HPF, gentle air sheen, 4x-oversampled soft-knee true-peak
  limiter, -13.5 LUFS target, <= -1.25 dBTP, 0 clipped samples.
"""

import argparse
import os
import subprocess
import tempfile

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal
from scipy.ndimage import maximum_filter1d

SR = 48000
DURATION_S = 28.0
N_SAMPLES = int(round(SR * DURATION_S))  # 1,344,000 samples exact (1680 frames @ 60 fps)

WORLD_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Generated music and SFX takes (output of generate_score.py); override with AUDIO_GEN_DIR.
AUDIO_GEN_DIR = os.environ.get("AUDIO_GEN_DIR") or os.path.join(WORLD_DIR, "build-log", "audio-gen")
NATURE_DIR = os.path.join(AUDIO_GEN_DIR, "sfx_v4_nature")
SCIFI_DIR = os.path.join(AUDIO_GEN_DIR, "sfx_v4_scifi")
MUSIC_DEFAULT = os.path.join(AUDIO_GEN_DIR, "take10_starengine_lyria35.mp3")
OUT_WAV_DEFAULT = os.path.join(WORLD_DIR, "build-log", "exoplanet-valley-soundtrack-v4.wav")
OUT_MP3_DEFAULT = os.path.join(WORLD_DIR, "build-log", "exoplanet-valley-soundtrack-v4.mp3")


def decode_to_stereo_48k(path: str, start_s: float = 0.0, duration_s: float | None = None) -> np.ndarray:
    """Decode any audio file via ffmpeg into float64 stereo [N, 2] at 48 kHz."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        cmd = ["ffmpeg", "-y", "-v", "error"]
        if start_s > 0.0:
            cmd += ["-ss", f"{start_s:.6f}"]
        cmd += ["-i", path]
        if duration_s is not None:
            cmd += ["-t", f"{duration_s:.6f}"]
        cmd += ["-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", tmp_path]
        subprocess.run(cmd, check=True)
        audio, sr = sf.read(tmp_path, dtype="float64", always_2d=True)
        assert sr == SR
        return audio
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def butter_filter(x: np.ndarray, btype: str, cutoff_hz, order: int = 2) -> np.ndarray:
    """Zero-phase Butterworth filter applied cleanly across channels."""
    nyq = 0.5 * SR
    if isinstance(cutoff_hz, (tuple, list)):
        wn = [c / nyq for c in cutoff_hz]
    else:
        wn = cutoff_hz / nyq
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfiltfilt(sos, x, axis=0)


def low_shelf_biquad(x: np.ndarray, freq_hz: float, gain_db: float, q: float = 0.707) -> np.ndarray:
    """Audio EQ Cookbook low-shelf filter (zero-phase via filtfilt at half gain)."""
    if abs(gain_db) < 1e-4:
        return x
    A = 10.0 ** (gain_db / 80.0)
    w0 = 2.0 * np.pi * freq_hz / SR
    alpha = np.sin(w0) / (2.0 * q)
    cos_w0 = np.cos(w0)
    sqrt_A = np.sqrt(A)

    b0 = A * ((A + 1) - (A - 1) * cos_w0 + 2 * sqrt_A * alpha)
    b1 = 2 * A * ((A - 1) - (A + 1) * cos_w0)
    b2 = A * ((A + 1) - (A - 1) * cos_w0 - 2 * sqrt_A * alpha)
    a0 = (A + 1) + (A - 1) * cos_w0 + 2 * sqrt_A * alpha
    a1 = -2 * ((A - 1) + (A + 1) * cos_w0)
    a2 = (A + 1) + (A - 1) * cos_w0 - 2 * sqrt_A * alpha

    b = np.array([b0, b1, b2]) / a0
    a = np.array([1.0, a1 / a0, a2 / a0])
    return signal.filtfilt(b, a, x, axis=0)


def high_shelf_biquad(x: np.ndarray, freq_hz: float, gain_db: float, q: float = 0.707) -> np.ndarray:
    """Audio EQ Cookbook high-shelf filter (zero-phase via filtfilt at half gain)."""
    if abs(gain_db) < 1e-4:
        return x
    A = 10.0 ** (gain_db / 80.0)
    w0 = 2.0 * np.pi * freq_hz / SR
    alpha = np.sin(w0) / (2.0 * q)
    cos_w0 = np.cos(w0)
    sqrt_A = np.sqrt(A)

    b0 = A * ((A + 1) + (A - 1) * cos_w0 + 2 * sqrt_A * alpha)
    b1 = -2 * A * ((A - 1) + (A + 1) * cos_w0)
    b2 = A * ((A + 1) + (A - 1) * cos_w0 - 2 * sqrt_A * alpha)
    a0 = (A + 1) - (A - 1) * cos_w0 + 2 * sqrt_A * alpha
    a1 = 2 * ((A - 1) - (A + 1) * cos_w0)
    a2 = (A + 1) - (A - 1) * cos_w0 - 2 * sqrt_A * alpha

    b = np.array([b0, b1, b2]) / a0
    a = np.array([1.0, a1 / a0, a2 / a0])
    return signal.filtfilt(b, a, x, axis=0)


def make_envelope(points: list[tuple[float, float]], n_samples: int = N_SAMPLES) -> np.ndarray:
    """Smooth cosine-interpolated gain envelope from (time_s, linear_gain) control points."""
    t = np.arange(n_samples, dtype=np.float64) / SR
    env = np.zeros(n_samples, dtype=np.float64)
    pts = sorted(points, key=lambda p: p[0])
    if pts[0][0] > 0.0:
        pts = [(0.0, pts[0][1])] + pts
    if pts[-1][0] < DURATION_S:
        pts = pts + [(DURATION_S, pts[-1][1])]

    for i in range(len(pts) - 1):
        t0, g0 = pts[i]
        t1, g1 = pts[i + 1]
        if t1 <= t0:
            continue
        mask = (t >= t0) & (t <= t1) if i == len(pts) - 2 else (t >= t0) & (t < t1)
        u = (t[mask] - t0) / (t1 - t0)
        smooth_u = 0.5 - 0.5 * np.cos(np.pi * u)
        env[mask] = g0 + (g1 - g0) * smooth_u
    return env


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def tile_stereo_seamless(x: np.ndarray, n_samples: int) -> np.ndarray:
    """Tile a seamless stereo loop to n_samples BEFORE filtering (zero wrap transients)."""
    idx = np.arange(n_samples) % len(x)
    return x[idx].copy()


def tape_resample(x: np.ndarray, speed_ratio: float) -> np.ndarray:
    """Resample audio like tape speed change (speed_ratio < 1 lowers pitch & lengthens)."""
    new_len = int(round(len(x) / speed_ratio))
    out = np.zeros((new_len, x.shape[1]), dtype=np.float64)
    for ch in range(x.shape[1]):
        out[:, ch] = signal.resample(x[:, ch], new_len)
    return out


def place_stereo_exact(
    canvas: np.ndarray,
    clip: np.ndarray,
    start_s: float,
    gain_db: float,
    edge_fade_s: float = 0.008,
) -> None:
    """Add a stereo clip into canvas preserving its exact native stereo image/pan."""
    c = clip.copy()
    fade = min(int(round(edge_fade_s * SR)), len(c) // 6)
    if fade > 1:
        ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / fade)
        c[:fade] *= ramp[:, None]
        c[-fade:] *= ramp[::-1, None]

    gain = db_to_lin(gain_db)
    i0 = int(round(start_s * SR))
    i1 = i0 + len(c)
    c0 = max(0, i0)
    c1 = min(len(canvas), i1)
    if c1 <= c0:
        return
    s0 = c0 - i0
    s1 = s0 + (c1 - c0)
    canvas[c0:c1] += c[s0:s1] * gain


def place_panned_oneshot(
    canvas: np.ndarray,
    clip: np.ndarray,
    start_s: float,
    gain_db: float,
    pan: float = 0.0,
    edge_fade_s: float = 0.004,
) -> None:
    """Add a centered/narrow one-shot with constant-power stereo pan (-1..+1)."""
    c = clip.copy()
    fade = min(int(round(edge_fade_s * SR)), len(c) // 6)
    if fade > 1:
        ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / fade)
        c[:fade] *= ramp[:, None]
        c[-fade:] *= ramp[::-1, None]

    angle = (pan + 1.0) * 0.25 * np.pi
    l_gain = np.cos(angle) * np.sqrt(2.0) * db_to_lin(gain_db)
    r_gain = np.sin(angle) * np.sqrt(2.0) * db_to_lin(gain_db)

    i0 = int(round(start_s * SR))
    i1 = i0 + len(c)
    c0 = max(0, i0)
    c1 = min(len(canvas), i1)
    if c1 <= c0:
        return
    s0 = c0 - i0
    s1 = s0 + (c1 - c0)
    canvas[c0:c1, 0] += c[s0:s1, 0] * l_gain
    canvas[c0:c1, 1] += c[s0:s1, 1] * r_gain


def normalize_stem_lufs(x: np.ndarray, target_lufs: float) -> np.ndarray:
    meter = pyln.Meter(SR)
    cur = meter.integrated_loudness(x)
    if np.isfinite(cur) and cur > -70.0:
        return x * db_to_lin(target_lufs - cur)
    return x


def compute_music_duck_gain(
    music: np.ndarray,
    thresh_dbfs: float = -15.5,
    max_duck_db: float = -2.2,
    range_db: float = 6.5,
    win_s: float = 0.20,
    release_s: float = 0.22,
) -> np.ndarray:
    """
    Gentle score-driven dynamic ducking envelope for NATURE_BUS so wind and water stay
    tactile in intimate shots while staying completely clean under loud brass/choir peaks.
    """
    mono_sq = np.mean(music ** 2, axis=1)
    win = max(1, int(round(win_s * SR)))
    kernel = np.ones(win, dtype=np.float64) / win
    rms = np.sqrt(np.convolve(mono_sq, kernel, mode="same") + 1e-12)
    rms_db = 20.0 * np.log10(rms + 1e-12)

    over = np.clip((rms_db - thresh_dbfs) / range_db, 0.0, 1.0)
    # Smooth half-cosine curve
    target_db = max_duck_db * (0.5 - 0.5 * np.cos(np.pi * over))
    target_lin = 10.0 ** (target_db / 20.0)

    # Slow smooth attack/release (decimate 16x for speed, then upsample smoothly)
    step = 16
    sub = target_lin[::step]
    att = np.exp(-step / (0.045 * SR))
    rel = np.exp(-step / (release_s * SR))
    sm = np.empty_like(sub)
    g = 1.0
    for i in range(len(sub)):
        t = sub[i]
        if t < g:
            g = att * g + (1.0 - att) * t
        else:
            g = rel * g + (1.0 - rel) * t
        sm[i] = g
    x_sub = np.arange(len(sub)) * step
    return np.interp(np.arange(len(music)), x_sub, sm)


def true_peak_soft_limiter(x: np.ndarray, ceiling_dbtp: float = -1.30) -> np.ndarray:
    """
    Transparent 4x-oversampled lookahead gain-reduction limiter targeting ceiling_dbtp.
    Preserves full orchestral warmth and dynamics while guaranteeing zero clipping
    and clean inter-sample headroom for AAC encoding.
    """
    ceiling = db_to_lin(ceiling_dbtp)
    os_factor = 4
    os_sig = signal.resample_poly(x, os_factor, 1, axis=0)
    os_abs = np.max(np.abs(os_sig), axis=1)
    n_blocks = len(x)
    os_abs = os_abs[: n_blocks * os_factor].reshape(n_blocks, os_factor)
    peak_env = np.max(os_abs, axis=1)

    lookahead_samp = int(0.005 * SR)
    peak_la = maximum_filter1d(peak_env, size=2 * lookahead_samp + 1, mode="nearest")

    knee_start = ceiling * db_to_lin(-1.6)
    req_gain = np.ones_like(peak_la)
    over = peak_la > knee_start
    if np.any(over):
        p = peak_la[over]
        excess = p - knee_start
        headroom = ceiling - knee_start
        limited_p = knee_start + headroom * np.tanh(excess / headroom)
        limited_p = np.minimum(limited_p, ceiling * 0.994)
        req_gain[over] = limited_p / p

    att_coeff = np.exp(-1.0 / (0.0015 * SR))
    rel_coeff = np.exp(-1.0 / (0.095 * SR))
    smooth_gain = np.ones_like(req_gain)
    g = 1.0
    for i in range(len(req_gain)):
        rg = req_gain[i]
        if rg < g:
            g = att_coeff * g + (1.0 - att_coeff) * rg
        else:
            g = rel_coeff * g + (1.0 - rel_coeff) * rg
        if g > rg:
            g = rg
        smooth_gain[i] = g

    out = x * smooth_gain[:, None]
    os_check = signal.resample_poly(out, os_factor, 1, axis=0)
    tp = np.max(np.abs(os_check))
    if tp > ceiling:
        out *= (ceiling / tp) * 0.998
    return out


def apply_hall_tail_fade(x: np.ndarray, fade_start_s: float = 25.5, fade_end_s: float = 27.94) -> np.ndarray:
    """Optional concert-hall tail decay for tracks that do not decay naturally by 28.0s."""
    warm = butter_filter(x, "lowpass", 1800.0, order=2)
    t = np.arange(len(x), dtype=np.float64) / SR
    out = x.copy()
    m = t >= fade_start_s
    u = np.clip((t[m] - fade_start_s) / (fade_end_s - fade_start_s), 0.0, 1.0)
    amp = np.cos(0.5 * np.pi * u) ** 1.65
    warm_mix = u ** 1.2
    blended = (1.0 - warm_mix[:, None]) * out[m] + warm_mix[:, None] * warm[m]
    out[m] = blended * amp[:, None]
    out[t >= fade_end_s] = 0.0
    return out


def build_nature_bus(music_for_duck: np.ndarray) -> np.ndarray:
    """
    Build the physical, organic NATURE_BUS from Subagent 1's curated earshot stems.
    Every seamless loop is tiled BEFORE zero-phase filtering (zero wrap transients).
    """
    nature = np.zeros((N_SAMPLES, 2), dtype=np.float64)

    # 1. Open valley wind (28.000s native stereo seamless loop)
    vw = decode_to_stereo_48k(os.path.join(NATURE_DIR, "valley_wind_wide.wav"))
    vw = tile_stereo_seamless(vw, N_SAMPLES)
    vw = butter_filter(vw, "bandpass", (60.0, 3800.0), order=2)
    vw = normalize_stem_lufs(vw, -26.0)
    vw_env = make_envelope([
        (0.00, 0.0),
        (0.28, db_to_lin(-6.5)),   # ~-32.5 LUFS silky golden valley breeze
        (3.85, db_to_lin(-6.5)),
        (4.30, db_to_lin(-4.2)),   # ~-30.2 LUFS gentle wildflower breeze around astronaut
        (7.55, db_to_lin(-4.5)),
        (8.25, db_to_lin(-9.0)),   # tucked cleanly under basalt waterfall roar
        (11.60, db_to_lin(-9.5)),
        (12.60, db_to_lin(-12.0)), # recessed during 3D pipeline layers
        (15.60, db_to_lin(-10.5)),
        (16.25, db_to_lin(-6.5)),  # open river-edge air
        (19.00, db_to_lin(-7.0)),
        (21.00, db_to_lin(-7.5)),
        (25.80, db_to_lin(-9.5)),
        (27.92, 0.0),
    ])
    nature += vw * vw_env[:, None]

    # 2. High-altitude ridge wind (28.701s 3-layer recipe: Window A 0..4.3s, Window B 19..28s from 10.0s offset)
    rw_raw = decode_to_stereo_48k(os.path.join(NATURE_DIR, "ridge_wind_high.wav"))
    rw_filt = butter_filter(rw_raw, "bandpass", (45.0, 2100.0), order=2)
    rw_filt = normalize_stem_lufs(rw_filt, -28.0)

    rw_canvas = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    win_a_len = int(round(4.40 * SR))
    rw_canvas[:win_a_len] += rw_filt[:win_a_len]
    win_b_start = int(round(18.90 * SR))
    win_b_len = N_SAMPLES - win_b_start
    src_b_off = int(round(10.00 * SR))
    rw_canvas[win_b_start : win_b_start + win_b_len] += rw_filt[src_b_off : src_b_off + win_b_len]

    rw_env = make_envelope([
        (0.00, 0.0),
        (0.35, db_to_lin(-3.0)),   # ~-31.0 LUFS lofty canyon altitude air
        (3.40, db_to_lin(-3.5)),
        (4.25, 0.0),
        (18.95, 0.0),
        (20.90, db_to_lin(-2.5)),  # ~-30.5 LUFS soaring sunset altitude air
        (25.80, db_to_lin(-4.5)),
        (27.92, 0.0),
    ])
    nature += rw_canvas * rw_env[:, None]

    # 3. Colossal 108m basalt waterfall (steady body from 0.35s offset, dual-filter acoustic distance sweep!)
    wf_raw = decode_to_stereo_48k(os.path.join(NATURE_DIR, "waterfall_108m_roar.wav"))
    wf_body = wf_raw[int(round(0.35 * SR)) : int(round(12.00 * SR))]  # 11.65s pure steady torrent
    wf_near = butter_filter(wf_body, "bandpass", (42.0, 4400.0), order=2)
    wf_far = butter_filter(wf_body, "bandpass", (45.0, 1300.0), order=2)
    # Normalize near to -22.0 LUFS and apply exact same scalar to far for seamless crossfade
    meter = pyln.Meter(SR)
    wf_scale = db_to_lin(-22.0 - meter.integrated_loudness(wf_near))
    wf_near *= wf_scale
    wf_far *= wf_scale

    # Primary basalt cliffside pass (7.20s -> 13.45s, zero looping needed)
    pass_start = int(round(7.20 * SR))
    pass_len = int(round(6.30 * SR))
    wf_pass_canvas = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    t_pass = np.arange(pass_len, dtype=np.float64) / SR + 7.20
    # Proximity blend: 0.0 far -> 1.0 closest cliff face (9.2..11.15s) -> 0.0 receding over river
    near_blend = np.zeros(pass_len, dtype=np.float64)
    for idx_t, (a, b, v0, v1) in enumerate([
        (7.20, 7.65, 0.0, 0.15),
        (7.65, 9.20, 0.15, 1.0),
        (9.20, 11.15, 1.0, 1.0),
        (11.15, 12.60, 1.0, 0.0),
        (12.60, 13.50, 0.0, 0.0),
    ]):
        m = (t_pass >= a) & (t_pass <= b) if idx_t == 4 else (t_pass >= a) & (t_pass < b)
        u = (t_pass[m] - a) / max(b - a, 1e-6)
        near_blend[m] = v0 + (v1 - v0) * (0.5 - 0.5 * np.cos(np.pi * u))

    wf_blended = (1.0 - near_blend[:, None]) * wf_far[:pass_len] + near_blend[:, None] * wf_near[:pass_len]
    wf_pass_canvas[pass_start : pass_start + pass_len] = wf_blended

    # Distant valley waterfalls whisper (opening 0..4.1s + sunset return 21.5..27.8s)
    wf_dist_canvas = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    open_len = int(round(4.20 * SR))
    wf_dist_canvas[:open_len] = wf_far[:open_len]
    end_start = int(round(21.40 * SR))
    end_len = N_SAMPLES - end_start
    wf_dist_canvas[end_start : end_start + end_len] = wf_far[int(round(3.0 * SR)) : int(round(3.0 * SR)) + end_len]

    wf_pass_env = make_envelope([
        (7.20, 0.0),
        (7.85, db_to_lin(-2.0)),   # arrives smoothly on the 7.80s basalt cut
        (9.35, db_to_lin(+2.2)),   # ~-19.8 LUFS tactile 108m cascade + spray beside StarEngine brass
        (11.10, db_to_lin(+1.8)),  # closest plunge pool glide
        (12.05, db_to_lin(-6.5)),  # receding cleanly as camera banks out over wide river
        (13.35, 0.0),
    ])
    wf_dist_env = make_envelope([
        (0.00, 0.0),
        (0.45, db_to_lin(-14.5)),  # ~-36.5 LUFS ultra-distant twin cascades in opening vista
        (3.65, db_to_lin(-14.5)),
        (4.10, 0.0),
        (21.45, 0.0),
        (22.90, db_to_lin(-14.5)), # ~-36.5 LUFS distant cascades returning at golden sunset
        (26.00, db_to_lin(-15.5)),
        (27.85, 0.0),
    ])
    # Separate primary close waterfall & climb air-rush from heavy ducking so physical close-ups breathe
    wf_close_layer = wf_pass_canvas * wf_pass_env[:, None]
    nature += wf_dist_canvas * wf_dist_env[:, None]

    # 4. Glacial river stones close-up (12.000s seamless stereo loop -> tile BEFORE filtering!)
    riv = decode_to_stereo_48k(os.path.join(NATURE_DIR, "river_stones_close.wav"))
    riv = tile_stereo_seamless(riv, N_SAMPLES)
    riv = butter_filter(riv, "bandpass", (200.0, 6400.0), order=2)
    riv = normalize_stem_lufs(riv, -25.0)
    riv_env = make_envelope([
        (0.00, 0.0),
        (15.48, 0.0),
        (16.12, db_to_lin(+0.8)),  # ~-24.2 LUFS sparkling glacial stream over wet volcanic stones
        (18.75, db_to_lin(+0.4)),
        (19.65, 0.0),
        (28.00, 0.0),
    ])
    riv_close_layer = riv * riv_env[:, None]

    # 5. Aerodynamic camera climb air-rush (peak at 1.65s -> onset 19.05s -> peak 20.70s)
    climb = decode_to_stereo_48k(os.path.join(NATURE_DIR, "climb_air_rush.wav"))
    climb = butter_filter(climb, "bandpass", (35.0, 2400.0), order=2)
    climb = normalize_stem_lufs(climb, -24.5)
    climb_layer = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    place_stereo_exact(climb_layer, climb, start_s=19.05, gain_db=+1.0, edge_fade_s=0.025)

    # 6. Distant pale sky-gliders thermal wing-glide (Pass A ONLY in opening vista 0.50s..3.59s)
    glider = decode_to_stereo_48k(os.path.join(NATURE_DIR, "sky_glider_distant.wav"))
    glider = butter_filter(glider, "bandpass", (160.0, 2400.0), order=2)
    glider = normalize_stem_lufs(glider, -26.0)
    place_stereo_exact(nature, glider, start_s=0.50, gain_db=-6.0, edge_fade_s=0.020)

    # Gentle score-driven dynamic ducking on ambient wind beds; lighter ducking on foreground physical water/air
    duck_bed = compute_music_duck_gain(music_for_duck, thresh_dbfs=-15.5, max_duck_db=-2.2, range_db=6.5)
    duck_fg = compute_music_duck_gain(music_for_duck, thresh_dbfs=-14.0, max_duck_db=-0.9, range_db=6.0)
    return nature * duck_bed[:, None] + (wf_close_layer + riv_close_layer + climb_layer) * duck_fg[:, None]


def build_scifi_bus(pitch_ping_semitones: float = -1.0) -> np.ndarray:
    """
    Build the sparse, sleek StarEngine SCIFI_BUS from Subagent 2's earshot recipes.
    Restrained by design: zero clutter, exact visual lock, music leads.
    """
    scifi = np.zeros((N_SAMPLES, 2), dtype=np.float64)

    # 1. Amber survey tripod telemetry beacon ping (2 delicate pulses during 4.0-7.8s orbit)
    #    Tape-pitched -1 semitone from A6 -> Ab6 so it harmonizes in-key with take10 (Ab minor)!
    ping = decode_to_stereo_48k(os.path.join(SCIFI_DIR, "01_tripod_beacon_ping.wav"))
    if abs(pitch_ping_semitones) > 1e-4:
        ping = tape_resample(ping, speed_ratio=2.0 ** (pitch_ping_semitones / 12.0))
    ping = butter_filter(ping, "highpass", 480.0, order=2)
    # Raw peak ~-6.57 dBFS -> -13.0/-15.0 dB puts peaks at ~-19.6/-21.6 dBFS, delicate & clear even on phones
    place_panned_oneshot(scifi, ping, start_s=4.88, gain_db=-13.0, pan=+0.18, edge_fade_s=0.002)
    place_panned_oneshot(scifi, ping, start_s=6.58, gain_db=-15.0, pan=-0.14, edge_fade_s=0.002)

    # 2. Golden radial shader wave bloom (peak at 1.55s -> exact onset 10.45s -> hits 12.00s)
    bloom = decode_to_stereo_48k(os.path.join(SCIFI_DIR, "02_radial_wave_bloom.wav"))
    bloom = butter_filter(bloom, "highpass", 28.0, order=2)
    # Raw LUFS -19.44 -> -3.5 dB (~-23 LUFS peak) unmistakable StarEngine chest-felt gravitas on 12.00s bloom
    place_stereo_exact(scifi, bloom, start_s=12.00 - 1.55, gain_db=-3.5, edge_fade_s=0.015)

    # 3 & 4. Delicate optical layer lock ticks (5 passes: 12.64, 13.24, 13.62, 14.00, 14.56)
    #        HPF @ 650 Hz carves a clean glassy upper-mid pocket above orchestral low brass (still whisper-clean)
    tick_a = decode_to_stereo_48k(os.path.join(SCIFI_DIR, "03_layer_tick_primary.wav"))
    tick_a = butter_filter(tick_a, "highpass", 650.0, order=2)
    tick_b = decode_to_stereo_48k(os.path.join(SCIFI_DIR, "04_layer_tick_harmonic.wav"))
    tick_b = butter_filter(tick_b, "highpass", 650.0, order=2)

    place_panned_oneshot(scifi, tick_a, start_s=12.64, gain_db=-18.0, pan=-0.14, edge_fade_s=0.001)
    place_panned_oneshot(scifi, tick_b, start_s=13.24, gain_db=-17.5, pan=+0.12, edge_fade_s=0.001)
    place_panned_oneshot(scifi, tick_a, start_s=13.62, gain_db=-18.5, pan=-0.10, edge_fade_s=0.001)
    place_panned_oneshot(scifi, tick_b, start_s=14.00, gain_db=-18.0, pan=+0.14, edge_fade_s=0.001)
    place_panned_oneshot(scifi, tick_a, start_s=14.56, gain_db=-17.0, pan=0.00, edge_fade_s=0.001)

    # 5. Clay-to-Live vertical sunlight wipe (baked L->R stereo sweep! peak 0.35s -> hit 15.56s -> onset 15.21s)
    wipe = decode_to_stereo_48k(os.path.join(SCIFI_DIR, "05_split_wipe_sunlight.wav"))
    wipe = butter_filter(wipe, "highpass", 32.0, order=2)
    # Raw peak -1.01 dBFS, LUFS -18.0 -> -7.5 dB (~-25.5 LUFS) silky wide L->R sunlight glide
    place_stereo_exact(scifi, wipe, start_s=15.56 - 0.35, gain_db=-7.5, edge_fade_s=0.010)

    # 6. Speed-ramped sunset pullback launch surge (peak 1.01s -> hit 19.20s -> onset 18.19s)
    boost = decode_to_stereo_48k(os.path.join(SCIFI_DIR, "06_camera_boost_launch.wav"))
    boost = butter_filter(boost, "highpass", 28.0, order=2)
    # Raw LUFS -16.15 -> -6.8 dB (~-23.0 LUFS) deep sub-orbital surge into climb_air_rush
    place_stereo_exact(scifi, boost, start_s=19.20 - 1.01, gain_db=-6.8, edge_fade_s=0.015)

    # Smooth 15.5 kHz LPF aligns SCIFI_BUS air ceiling seamlessly with the orchestra
    scifi = butter_filter(scifi, "lowpass", 15500.0, order=2)
    return scifi


def build_mix(
    music_path: str,
    music_start_s: float,
    out_wav: str,
    out_mp3: str,
    target_lufs: float = -13.5,
    low_shelf_db: float = 0.0,
    high_shelf_db: float = 0.9,
    natural_ending: bool = True,
    ping_pitch_st: float = -1.0,
):
    print(f"Loading music: {os.path.basename(music_path)} (start={music_start_s:.2f}s)", flush=True)
    music_raw = decode_to_stereo_48k(music_path, start_s=music_start_s, duration_s=DURATION_S + 0.25)

    if len(music_raw) >= N_SAMPLES:
        music = music_raw[:N_SAMPLES].copy()
    else:
        music = np.zeros((N_SAMPLES, 2), dtype=np.float64)
        music[: len(music_raw)] = music_raw

    # Clean subsonic rumble (<26 Hz) while preserving chest-felt StarEngine 35-65 Hz sub-bass
    music = butter_filter(music, "highpass", 26.0, order=2)
    music = low_shelf_biquad(music, freq_hz=62.0, gain_db=low_shelf_db, q=0.707)
    music = high_shelf_biquad(music, freq_hz=6500.0, gain_db=high_shelf_db, q=0.707)

    # Normalize music stem base to -13.7 LUFS before subtle picture-aligned dynamic contour
    music = normalize_stem_lufs(music, -13.7)

    # Picture-aligned cinema contour (preserves take10's natural IMAX dynamic range):
    # - 0.00-3.85s: +0.4 dB majestic golden opening (40ms smooth breath-in -> 0.08s brass hit)
    # - 4.00-7.70s: -0.6 dB intimate space for astronaut spiccato strings + 2 delicate tripod pings
    # - 7.80-11.8s: +0.3 dB thunderous 108m basalt waterfall impact
    # - 12.0-15.6s: +0.1 dB golden pipeline wave & Clay-to-Live vertical sunlight lift
    # - 16.0-18.8s: -1.0 dB open crystal river breath so wet glacial stones sparkle underneath
    # - 19.1-28.0s: +0.5 dB full IMAX sunset pullback climax + natural hall decay to silence
    music_env = make_envelope([
        (0.00, 0.0),
        (0.04, db_to_lin(0.4)),
        (3.85, db_to_lin(0.3)),
        (4.18, db_to_lin(-0.6)),
        (7.60, db_to_lin(-0.5)),
        (8.02, db_to_lin(0.3)),
        (11.80, db_to_lin(0.3)),
        (12.15, db_to_lin(0.1)),
        (15.75, db_to_lin(0.1)),
        (16.25, db_to_lin(-1.0)),
        (18.65, db_to_lin(-1.0)),
        (19.25, db_to_lin(0.5)),
        (27.94, db_to_lin(0.5)),
        (28.00, 0.0),
    ])
    music *= music_env[:, None]

    if not natural_ending:
        music = apply_hall_tail_fade(music, fade_start_s=25.50, fade_end_s=27.94)

    print("Building NATURE_BUS (earshot field recordings + acoustic distance sweep)...", flush=True)
    nature = build_nature_bus(music)

    print("Building SCIFI_BUS (sparse StarEngine precision transitions & telemetry)...", flush=True)
    scifi = build_scifi_bus(pitch_ping_semitones=ping_pitch_st)

    # Diagnostic bus levels before master sum
    meter = pyln.Meter(SR)
    print(
        f"BUS LEVELS (pre-master): "
        f"MUSIC={meter.integrated_loudness(music):.2f} LUFS | "
        f"NATURE={meter.integrated_loudness(nature):.2f} LUFS | "
        f"SCIFI={meter.integrated_loudness(scifi):.2f} LUFS",
        flush=True,
    )

    mix = music + nature + scifi

    # --- MASTERING CHAIN ---
    pre_lufs = meter.integrated_loudness(mix)
    mix *= db_to_lin(target_lufs - pre_lufs)

    master = true_peak_soft_limiter(mix, ceiling_dbtp=-1.30)

    post_lufs = meter.integrated_loudness(master)
    if abs(post_lufs - target_lufs) > 0.12:
        master *= db_to_lin(target_lufs - post_lufs)
        master = true_peak_soft_limiter(master, ceiling_dbtp=-1.30)

    # Guarantee absolute digital zero on final 2ms so container end never ticks
    tail_n = int(round(0.004 * SR))
    tail_ramp = 0.5 + 0.5 * np.cos(np.pi * np.arange(tail_n) / tail_n)
    master[-tail_n:] *= tail_ramp[:, None]

    final_lufs = meter.integrated_loudness(master)
    peak_dbfs = 20.0 * np.log10(np.max(np.abs(master)) + 1e-12)
    os_peak = np.max(np.abs(signal.resample_poly(master, 4, 1, axis=0)))
    tp_dbtp = 20.0 * np.log10(os_peak + 1e-12)
    clipped = int(np.sum(np.abs(master) >= 1.0))

    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    sf.write(out_wav, master, SR, subtype="PCM_24")
    print(
        f"MASTERED WAV: {out_wav}\n"
        f"  duration={len(master)/SR:.3f}s | LUFS={final_lufs:.2f} | "
        f"peak={peak_dbfs:.2f} dBFS | true_peak={tp_dbtp:.2f} dBTP | clipped={clipped}",
        flush=True,
    )

    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", out_wav, "-c:a", "libmp3lame", "-b:a", "320k", out_mp3],
        check=True,
    )
    print(f"PREVIEW MP3:  {out_mp3} ({os.path.getsize(out_mp3)} bytes)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--music", default=MUSIC_DEFAULT)
    ap.add_argument("--music-start", type=float, default=32.02)
    ap.add_argument("--out-wav", default=OUT_WAV_DEFAULT)
    ap.add_argument("--out-mp3", default=OUT_MP3_DEFAULT)
    ap.add_argument("--lufs", type=float, default=-13.5)
    ap.add_argument("--low-shelf-db", type=float, default=0.0)
    ap.add_argument("--high-shelf-db", type=float, default=0.9)
    ap.add_argument("--force-hall-fade", action="store_true")
    ap.add_argument("--ping-pitch-st", type=float, default=-1.0)
    args = ap.parse_args()
    build_mix(
        music_path=args.music,
        music_start_s=args.music_start,
        out_wav=args.out_wav,
        out_mp3=args.out_mp3,
        target_lufs=args.lufs,
        low_shelf_db=args.low_shelf_db,
        high_shelf_db=args.high_shelf_db,
        natural_ending=not args.force_hall_fade,
        ping_pitch_st=args.ping_pitch_st,
    )


if __name__ == "__main__":
    main()
