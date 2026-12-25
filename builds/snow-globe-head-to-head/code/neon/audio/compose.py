#!/usr/bin/env python3
"""
Procedural 48 kHz Stereo Film Score & Synchronized Foley/SFX Generator
for "Winterstadt" (30.000 s snow globe short film).
100% synthesized in code with NumPy — zero external audio samples.
"""
import math
import os
import wave
import numpy as np

SR = 48000
DURATION = 30.0
N = int(SR * DURATION)
T = np.arange(N, dtype=np.float64) / SR

rng = np.random.default_rng(20261218)


def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def smoothstep(e0, e1, x):
    u = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def add_stereo(bufL, bufR, start_s, sig, gain=1.0, pan=0.0):
    """Mix mono or (L, R) signal into stereo buffer at start_s with equal-power panning (-1..1)."""
    i0 = int(round(start_s * SR))
    if i0 >= N:
        return
    if isinstance(sig, tuple):
        sL, sR = sig
        m = min(len(sL), N - i0)
        if m <= 0:
            return
        if i0 < 0:
            sL = sL[-i0:]
            sR = sR[-i0:]
            m = min(len(sL), N)
            i0 = 0
        bufL[i0:i0 + m] += sL[:m] * gain
        bufR[i0:i0 + m] += sR[:m] * gain
    else:
        if i0 < 0:
            sig = sig[-i0:]
            i0 = 0
        m = min(len(sig), N - i0)
        if m <= 0:
            return
        ang = (pan * 0.5 + 0.5) * (math.pi * 0.5)
        gL = math.cos(ang) * gain
        gR = math.sin(ang) * gain
        bufL[i0:i0 + m] += sig[:m] * gL
        bufR[i0:i0 + m] += sig[:m] * gR


def one_pole_lp(x, cutoff_hz):
    """Fast vectorized leaky integrator approximation via FFT filter for zero-artifact smooth EQ."""
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    X = np.fft.rfft(x)
    H = 1.0 / np.sqrt(1.0 + (freqs / max(cutoff_hz, 1.0)) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def bandpass_fft(x, f_lo, f_hi):
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    X = np.fft.rfft(x)
    H_hp = 1.0 / np.sqrt(1.0 + (max(f_lo, 1.0) / np.maximum(freqs, 0.1)) ** 4)
    H_lp = 1.0 / np.sqrt(1.0 + (freqs / max(f_hi, 1.0)) ** 4)
    return np.fft.irfft(X * H_hp * H_lp, n=len(x))


# =========================================================================
# INSTRUMENT SYNTHESIZERS
# =========================================================================

def synth_musicbox_note(midi, dur=2.2, vel=1.0):
    """Crystalline celesta / antique brass music-box tine with bright bell attack."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi)

    # Crisp felt/tine pluck transient + crystalline overtones
    env_main = (1.0 - np.exp(-t * 320.0)) * np.exp(-t * (1.85 + (midi - 60) * 0.03))
    env_hi = (1.0 - np.exp(-t * 500.0)) * np.exp(-t * 8.5)
    env_click = np.exp(-t * 140.0)

    sig = (
        0.65 * np.sin(2 * np.pi * f * t) * env_main
        + 0.24 * np.sin(2 * np.pi * f * 2.0 * t + 0.3) * np.exp(-t * 3.8)
        + 0.14 * np.sin(2 * np.pi * f * 3.01 * t) * env_hi
        + 0.09 * np.sin(2 * np.pi * f * 5.42 * t) * np.exp(-t * 14.0)
        + 0.04 * np.sin(2 * np.pi * f * 6.85 * t) * env_click
    )
    # Soft micro-shimmer chorus
    sig += 0.16 * np.sin(2 * np.pi * (f * 1.0018) * t + 1.1) * env_main
    return sig * vel * 0.28


def synth_harp_note(midi, dur=2.4, vel=1.0):
    """Warm concert harp pluck with rich body warmth."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi)
    atk = 1.0 - np.exp(-t * 160.0)
    sig = (
        0.70 * np.sin(2 * np.pi * f * t) * np.exp(-t * 1.45)
        + 0.28 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 2.8)
        + 0.12 * np.sin(2 * np.pi * f * 3.0 * t) * np.exp(-t * 4.9)
        + 0.05 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t * 7.5)
    ) * atk
    return sig * vel * 0.24


def synth_warm_string_note(midi, dur, vel=1.0, attack=0.35, release=0.55):
    """Lush detuned stereo orchestral string ensemble voice with organic vibrato."""
    n = int((dur + release) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi)

    # Smooth bow envelope
    env = np.ones(n, dtype=np.float64)
    a_n = max(1, int(attack * SR))
    r_n = max(1, int(release * SR))
    if a_n < n:
        env[:a_n] = 0.5 * (1.0 - np.cos(np.linspace(0, np.pi, a_n)))
    if r_n < n:
        env[-r_n:] *= 0.5 * (1.0 + np.cos(np.linspace(0, np.pi, r_n)))

    # Subtle delayed expressive vibrato
    vib_depth = 0.0038 * smoothstep(0.2, 0.8, t)
    vib_phase = 2 * np.pi * 5.2 * t

    sL = np.zeros(n, dtype=np.float64)
    sR = np.zeros(n, dtype=np.float64)
    detunes = [-0.0042, -0.0017, 0.0002, 0.0019, 0.0045]
    pans = [-0.65, -0.25, 0.0, 0.25, 0.65]

    for dt_c, pn in zip(detunes, pans):
        fi = f * (1.0 + dt_c)
        ph = 2 * np.pi * fi * t + vib_depth * (fi / 5.2) * np.sin(vib_phase + pn * 3.0)
        # Warm bowed saw-like harmonic rolloff (rich lows/mids, silky non-harsh highs)
        voice = (
            1.00 * np.sin(ph)
            + 0.46 * np.sin(2 * ph + 0.2)
            + 0.24 * np.sin(3 * ph + 0.5)
            + 0.12 * np.sin(4 * ph + 0.8)
            + 0.055 * np.sin(5 * ph + 1.1)
            + 0.025 * np.sin(6 * ph)
        ) * 0.22
        ang = (pn * 0.5 + 0.5) * (math.pi * 0.5)
        sL += voice * math.cos(ang)
        sR += voice * math.sin(ang)

    sL = one_pole_lp(sL, 3400.0) * env * vel * 0.24
    sR = one_pole_lp(sR, 3400.0) * env * vel * 0.24
    return (sL, sR)


def synth_pizzicato_bass(midi, dur=0.8, vel=1.0):
    """Warm orchestral cello/bass pizzicato for 3/4 waltz pulse."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi)
    atk = 1.0 - np.exp(-t * 140.0)
    sig = (
        0.78 * np.sin(2 * np.pi * f * t) * np.exp(-t * 4.5)
        + 0.34 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 7.5)
        + 0.12 * np.sin(2 * np.pi * f * 3.0 * t) * np.exp(-t * 12.0)
    ) * atk
    return sig * vel * 0.30


# =========================================================================
# PROCEDURAL FOLEY & SOUND EFFECTS
# =========================================================================

def synth_pocket_watch_tick(is_tock=False):
    """Crisp, delicate antique brass pocket-watch escapement tick/tock."""
    n = int(0.055 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f1 = 3650.0 if not is_tock else 3180.0
    f2 = 6400.0 if not is_tock else 5750.0
    burst = rng.normal(0, 1, n) * np.exp(-t * 280.0)
    sig = (
        0.55 * np.sin(2 * np.pi * f1 * t) * np.exp(-t * 165.0)
        + 0.35 * np.sin(2 * np.pi * f2 * t) * np.exp(-t * 240.0)
        + 0.25 * bandpass_fft(burst, 2500.0, 8000.0)
    )
    return sig * 0.085


def synth_tram_bell():
    """Authentic European streetcar brass foot-bell ("ding-ding!") with rich metallic partials."""
    n = int(1.65 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f0 = 1380.0
    partials = [
        (1.00, 1.00, 2.6),
        (1.52, 0.45, 3.8),
        (2.04, 0.52, 4.4),
        (2.76, 0.34, 6.2),
        (3.85, 0.20, 8.8),
        (5.12, 0.11, 13.0),
    ]
    sig = np.zeros(n, dtype=np.float64)
    for ratio, amp, dec in partials:
        sig += amp * np.sin(2 * np.pi * f0 * ratio * t) * np.exp(-t * dec)
    # Crisp striker click
    sig += rng.normal(0, 0.18, n) * np.exp(-t * 320.0)
    sig *= (1.0 - np.exp(-t * 500.0))
    return sig * 0.18


def synth_clock_tower_bell(midi=50, dur=3.8):
    """Deep European Gothic bronze clock-tower chime (minor-third hum & strike partials)."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f0 = midi_to_hz(midi)
    # Real European church bell partial ratios: hum(0.5), prime(1.0), tierce(1.189), quint(1.5), nominal(2.0), superquint(3.0)
    partials = [
        (0.50, 0.55, 0.55),
        (1.00, 0.90, 0.85),
        (1.189, 0.48, 1.20),
        (1.498, 0.30, 1.65),
        (2.00, 0.62, 1.90),
        (2.51, 0.24, 2.80),
        (3.01, 0.18, 3.60),
    ]
    sig = np.zeros(n, dtype=np.float64)
    for ratio, amp, dec in partials:
        # Subtle warm acoustic beating between orthogonal bell modes
        sig += amp * (
            0.55 * np.sin(2 * np.pi * f0 * ratio * t)
            + 0.45 * np.sin(2 * np.pi * (f0 * ratio * 1.0022) * t + 0.4)
        ) * np.exp(-t * dec)
    sig *= (1.0 - np.exp(-t * 180.0))
    return sig * 0.19


def synth_glass_crossing_whoosh(dur=1.45, entering=True):
    """Magical crystalline shimmer + smooth filtered air sweep right as camera crosses the glass!"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur
    env = np.sin(u * np.pi) ** 1.6

    # Sweeping stereo airy noise
    noiseL = bandpass_fft(rng.normal(0, 1, n), 240.0, 2600.0) * env
    noiseR = bandpass_fft(rng.normal(0, 1, n), 280.0, 2900.0) * env

    # Shimmering crystalline glass-harp resonance tones!
    freqs = [1174.66, 1760.0, 2349.32, 2793.83, 3520.0] if entering else [2349.32, 1760.0, 1479.98, 1174.66]
    shim = np.zeros(n, dtype=np.float64)
    for k, fq in enumerate(freqs):
        glide = fq * (0.94 + 0.12 * u) if entering else fq * (1.06 - 0.10 * u)
        phase = 2 * np.pi * np.cumsum(glide) / SR
        w = np.exp(-((u - (0.35 + k * 0.08)) / 0.28) ** 2)
        shim += np.sin(phase) * w * (0.16 / (k * 0.45 + 1.0))

    sL = (noiseL * 0.16 + shim * 0.85)
    sR = (noiseR * 0.16 + shim * 0.92)
    return (sL, sR)


def synth_globe_shake_sfx(dur=1.75):
    """
    Updated 0:02.0 -> 0:03.5:
    - Magical ethereal hand force hum/shimmer
    - Hydrodynamic fluid snow-globe slosh synced to the 2.45 Hz shake cycles
    - Sparkling crystalline snow-burst rush
    - Warm wooden desk landing thud right at t_local = 1.34 s (t = 3.30 s)!
    """
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR

    shake_in = smoothstep(0.02, 0.24, t)
    shake_out = 1.0 - smoothstep(1.02, 1.34, t)
    shake_env = shake_in * shake_out

    # Periodic hydrodynamic water-glass slosh matching getGlobeMotion phase (2.45 Hz)
    slosh_mod = (0.35 + 0.65 * np.abs(np.cos(t * 2 * np.pi * 2.45))) * shake_env
    rawL = rng.normal(0, 1, n)
    rawR = rng.normal(0, 1, n)
    waterL = bandpass_fft(rawL, 260.0, 1450.0) * slosh_mod * 0.42
    waterR = bandpass_fft(rawR, 280.0, 1550.0) * slosh_mod * 0.42

    # High sparkly snow explosion rushing upward through water inside glass
    snow_rush_env = smoothstep(0.08, 0.35, t) * (1.0 - smoothstep(1.15, 1.65, t))
    sparkleL = bandpass_fft(rng.normal(0, 1, n), 2400.0, 9200.0) * snow_rush_env * 0.16
    sparkleR = bandpass_fft(rng.normal(0, 1, n), 2600.0, 9600.0) * snow_rush_env * 0.16

    # Ethereal glass-harmonica harmonic glow for the luminous hand-shaped force!
    aura_env = smoothstep(0.0, 0.25, t) * (1.0 - smoothstep(1.22, 1.65, t))
    aura = (
        0.10 * np.sin(2 * np.pi * 587.33 * t + 0.8 * np.sin(2 * np.pi * 2.45 * t))
        + 0.08 * np.sin(2 * np.pi * 880.00 * t + 0.5 * np.cos(2 * np.pi * 2.45 * t))
        + 0.06 * np.sin(2 * np.pi * 1318.5 * t)
    ) * aura_env

    # Warm solid mahogany-on-walnut landing thud right at t_local = 1.34 s (t = 3.30 s!)
    thud = np.zeros(n, dtype=np.float64)
    ti = int(1.34 * SR)
    tn = min(int(0.24 * SR), n - ti)
    if tn > 0:
        tt = np.arange(tn, dtype=np.float64) / SR
        pitch = 135.0 * np.exp(-tt * 14.0) + 58.0
        thud[ti:ti + tn] = (
            0.44 * np.sin(2 * np.pi * np.cumsum(pitch) / SR) * np.exp(-tt * 18.0)
            + 0.18 * bandpass_fft(rng.normal(0, 1, tn), 120.0, 650.0) * np.exp(-tt * 38.0)
        )

    sL = waterL + sparkleL + aura + thud
    sR = waterR + sparkleR + aura * 0.94 + thud
    return (sL, sR)


def synth_tram_passby(dur=4.4):
    """Authentic miniature streetcar iron-wheel rail rumble + soft electric traction hum panning R->L."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur
    # Peak right around u = 0.55 (t ≈ 12.1 s!)
    prox = np.exp(-((u - 0.52) / 0.27) ** 2)

    # Low iron wheel rumble + rhythmic rail-joint clack ("clack-clack")
    rumble = bandpass_fft(rng.normal(0, 1, n), 75.0, 420.0) * 0.24
    # Subtle vintage electric motor whine with gentle Doppler shift
    motor_f = 225.0 * (1.03 - 0.07 * u)
    motor = np.sin(2 * np.pi * np.cumsum(motor_f) / SR) * 0.032

    clack = np.zeros(n, dtype=np.float64)
    for ct in [0.95, 1.18, 2.05, 2.28, 3.10, 3.32]:
        ci = int(ct * SR)
        cn = min(int(0.06 * SR), n - ci)
        if cn > 0:
            tt = np.arange(cn, dtype=np.float64) / SR
            clack[ci:ci + cn] += bandpass_fft(rng.normal(0, 1, cn), 350.0, 1900.0) * np.exp(-tt * 55.0) * 0.28

    mono = (rumble + motor + clack) * prox
    # Pan smoothly from slightly center-left to left as the tram passes our left flank!
    pan = -0.15 - 0.55 * u
    ang = (pan * 0.5 + 0.5) * (math.pi * 0.5)
    return (mono * np.cos(ang), mono * np.sin(ang))


def synth_ice_skate_carve(dur=0.72):
    """Crisp crystalline steel-blade carve across frozen canal ice."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur
    env = np.sin(u * np.pi) ** 1.3 * (0.6 + 0.4 * np.sin(u * np.pi * 2.5))
    scrape = bandpass_fft(rng.normal(0, 1, n), 1800.0, 6800.0) * env
    bite = bandpass_fft(rng.normal(0, 1, n), 4200.0, 9500.0) * (u ** 1.5) * (1 - u) * 2.2
    return (scrape * 0.085 + bite * 0.06)


def apply_cinema_reverb(dryL, dryR, wet=0.32):
    """Lush stereo algorithmic hall reverb (8 parallel prime-length damped feedback comb/delay taps + crossfeed)."""
    outL = np.zeros_like(dryL)
    outR = np.zeros_like(dryR)

    # Multi-tap early reflections + lush diffused late hall impulse via FFT convolution!
    ir_len = int(2.6 * SR)
    it = np.arange(ir_len, dtype=np.float64) / SR

    # Exponentially decaying diffused stereo noise IR with dark warm high-frequency absorption
    decay = np.exp(-it * 2.35) * (1.0 - np.exp(-it * 95.0))
    irL = rng.normal(0, 1, ir_len) * decay
    irR = rng.normal(0, 1, ir_len) * decay

    # Early reflections (cozy wooden study / snowy town hall warmth)
    for dt_ms, gL, gR in [(18, 0.55, 0.35), (31, 0.35, 0.58), (47, 0.45, 0.28), (68, 0.25, 0.46), (95, 0.30, 0.32)]:
        idx = int(dt_ms * 0.001 * SR)
        irL[idx] += gL
        irR[idx] += gR

    irL = one_pole_lp(irL, 3800.0)
    irR = one_pole_lp(irR, 3600.0)
    # Normalize IR energy
    norm = math.sqrt(np.sum(irL ** 2) + 1e-12)
    irL /= norm
    irR /= norm

    # Fast exact FFT convolution
    fft_n = 1 << (N + ir_len - 1).bit_length()
    wetL = np.fft.irfft(np.fft.rfft(dryL, fft_n) * np.fft.rfft(irL, fft_n), fft_n)[:N]
    wetR = np.fft.irfft(np.fft.rfft(dryR, fft_n) * np.fft.rfft(irR, fft_n), fft_n)[:N]

    outL = dryL + wetL * wet
    outR = dryR + wetR * wet
    return outL, outR


# =========================================================================
# COMPOSE THE 30-SECOND ENCHANTED WINTER WALTZ SCORE + SYNCED SFX
# =========================================================================
def main():
    musicL = np.zeros(N, dtype=np.float64)
    musicR = np.zeros(N, dtype=np.float64)
    sfxL = np.zeros(N, dtype=np.float64)
    sfxR = np.zeros(N, dtype=np.float64)

    # Waltz tempo: 108 BPM -> 1 beat = 0.5556 s, 1 bar (3 beats) = 1.6667 s
    # Wait: let's lock musical bar boundaries directly onto our key film hits (0s, 6s, 9s, 15s, 24s, 28s, 30s)!
    # At 120 BPM (1 beat = 0.500 s, 1 bar of 3/4 = 1.500 s!!):
    # - Bar 0  = 0.00 s (Opening wide desk!)
    # - Bar 4  = 6.00 s (EXACT SHAKE START!!)
    # - Bar 6  = 9.00 s (EXACT GLASS ENTRY!!)
    # - Bar 10 = 15.00 s (EXACT CLOCK TOWER SQUARE HERO!!)
    # - Bar 12 = 18.00 s (FROZEN CANAL ENTRY!!)
    # - Bar 16 = 24.00 s (EXACT RISE ABOVE ROOFTOPS!!)
    # - Bar 18.67 = 28.00 s (FADE START!!)
    # 120 BPM 3/4 WALTZ (1.500 s/bar) aligns MATHEMATICALLY PERFECTLY with EVERY SINGLE FILM BEAT!!
    BEAT = 0.500
    BAR = 1.500

    # --- A. INTIMATE MUSIC BOX & CELESTA MELODY (Synced to updated 2.0s shake & 3.5s glass entry!) ---
    melody = [
        # 0.0 - 2.0 s: Fast mysterious desk push-in — crisp music box motif!
        (0.00, 74, 1.4, 0.78, -0.15), (0.50, 77, 1.4, 0.72,  0.12), (1.00, 81, 1.5, 0.82,  0.22),
        (1.50, 82, 1.4, 0.85, -0.10),

        # 2.0 - 3.5 s: THE SHAKE! Sparkling rising celesta snow-explosion cascade!
        (2.00, 74, 1.2, 0.90, -0.35), (2.25, 77, 1.2, 0.88, -0.15), (2.50, 81, 1.3, 0.94,  0.15),
        (2.75, 86, 1.5, 0.98,  0.35), (3.00, 88, 1.3, 0.96, -0.20), (3.25, 89, 1.4, 1.00,  0.15),

        # 3.5 - 9.0 s: THROUGH THE GLASS! Joyful sweeping Boulevard & Vintage Tram waltz!
        (3.50, 86, 1.8, 1.02,  0.00), (4.00, 81, 1.5, 0.86,  0.25), (4.50, 84, 1.6, 0.92, -0.25),
        (5.00, 81, 1.5, 0.84,  0.18), (5.50, 79, 1.5, 0.86, -0.18), (6.00, 82, 1.9, 0.96,  0.22),
        (6.50, 81, 1.4, 0.86, -0.22), (7.00, 77, 1.5, 0.88,  0.15), (7.50, 79, 1.8, 0.92, -0.15),
        (8.00, 81, 1.5, 0.90,  0.20), (8.50, 84, 1.6, 0.94, -0.10),

        # 9.0 - 15.0 s: Extended city tour around Tram Avenue & Market Alley leading to Square!
        (9.00, 89, 2.0, 1.00,  0.00), (9.50, 86, 1.5, 0.84,  0.25), (10.00, 81, 1.6, 0.86, -0.25),
        (10.50, 84, 1.8, 0.94,  0.18), (11.00, 81, 1.4, 0.80, -0.18), (11.50, 79, 1.5, 0.82,  0.22),
        (12.00, 82, 1.9, 0.95, -0.22), (12.50, 81, 1.4, 0.84,  0.15), (13.00, 77, 1.5, 0.85, -0.15),
        (13.50, 79, 1.8, 0.90,  0.20), (14.00, 81, 1.5, 0.92, -0.10), (14.50, 84, 1.6, 0.96,  0.10),

        # 15.0 - 18.0 s: Hero Lit Square & Clock Tower radiant F-major bloom!
        (15.00, 86, 2.2, 1.05,  0.00), (15.50, 84, 1.5, 0.88, -0.25), (16.00, 81, 1.6, 0.90,  0.25),
        (16.50, 89, 2.2, 1.05,  0.15), (17.00, 88, 1.5, 0.92, -0.20), (17.50, 84, 1.6, 0.90,  0.20),

        # 18.0 - 24.0 s: Frozen Canal Ice Skaters — graceful gliding waltz filigree!
        (18.00, 86, 1.8, 0.94, -0.30), (18.50, 82, 1.5, 0.84,  0.30), (19.00, 79, 1.5, 0.84, -0.15),
        (19.50, 81, 1.8, 0.92,  0.25), (20.00, 84, 1.5, 0.88, -0.25), (20.50, 86, 1.7, 0.94,  0.15),
        (21.00, 89, 2.0, 0.98, -0.20), (21.50, 86, 1.5, 0.86,  0.22), (22.00, 82, 1.5, 0.88, -0.22),
        (22.50, 84, 1.8, 0.92,  0.18), (23.00, 81, 1.5, 0.88, -0.18), (23.50, 88, 1.6, 0.95,  0.10),

        # 24.0 - 28.5 s: Soaring Above Rooftops -> Pull Out -> Radiant D Major Resolution!
        (24.00, 89, 2.2, 1.05,  0.00), (24.50, 88, 1.5, 0.92,  0.25), (25.00, 86, 1.8, 0.96, -0.25),
        (25.50, 81, 2.0, 0.90,  0.15), (26.00, 78, 2.4, 0.86, -0.15),
        (26.50, 81, 2.2, 0.82,  0.20), (27.00, 86, 2.8, 0.85,  0.00),
        (27.75, 90, 2.2, 0.65, -0.15), (28.25, 86, 2.4, 0.52,  0.10),
    ]
    for st, midi, dur, vel, pan in melody:
        add_stereo(musicL, musicR, st, synth_musicbox_note(midi, dur, vel), gain=0.92, pan=pan)

    # --- B. SPARKLING CONCERT HARP ARPEGGIOS ---
    def add_harp_gliss(start_s, notes, step_s=0.075, vel=0.85, pan_start=-0.5, pan_end=0.5):
        for k, m in enumerate(notes):
            u = k / max(1, len(notes) - 1)
            add_stereo(musicL, musicR, start_s + k * step_s, synth_harp_note(m, 2.2, vel), gain=0.75, pan=pan_start + (pan_end - pan_start) * u)

    # Rising harp glissando during the shake -> EXACT 3.5 s glass entry!
    add_harp_gliss(2.75, [62, 65, 69, 72, 74, 77, 81, 84, 86, 89], step_s=0.075, vel=0.95, pan_start=-0.6, pan_end=0.6)
    # Festive extended city alley harp shimmer at 9.0 s!
    add_harp_gliss(8.90, [62, 65, 69, 74, 77, 81, 86], step_s=0.08, vel=0.82, pan_start=-0.5, pan_end=0.5)
    # Radiant clock-tower square bloom harp sweep at 14.7 s!
    add_harp_gliss(14.70, [65, 69, 72, 74, 77, 81, 84, 86], step_s=0.07, vel=0.88, pan_start=0.55, pan_end=-0.55)
    # Graceful frozen canal harp shimmer at 18.0 s & 21.0 s!
    add_harp_gliss(18.00, [58, 62, 65, 70, 74, 77, 82], step_s=0.085, vel=0.78, pan_start=-0.5, pan_end=0.5)
    add_harp_gliss(21.00, [60, 64, 67, 72, 76, 79, 84], step_s=0.085, vel=0.80, pan_start=0.5, pan_end=-0.5)
    # Soaring rooftops & glass exit D-major resolution harp cascade!
    add_harp_gliss(24.00, [62, 65, 69, 74, 77, 81, 86, 89], step_s=0.08, vel=0.92, pan_start=-0.6, pan_end=0.6)
    add_harp_gliss(25.60, [62, 66, 69, 74, 78, 81, 86], step_s=0.10, vel=0.82, pan_start=0.45, pan_end=-0.45)

    # --- C. LUSH ORCHESTRAL WALTZ STRINGS (Blooming at 3.5 s glass entry!) ---
    string_chords = [
        (0.0,  2.0, [50, 57, 65], 0.44),            # Dm intimate desk opening
        (2.0,  1.5, [45, 52, 61, 69], 0.80),        # A7 shake lift suspension!
        (3.5,  2.5, [50, 57, 62, 65, 74], 0.96),    # Dm full cinema bloom on glass entry!
        (6.0,  1.5, [46, 53, 58, 62, 70], 0.95),    # Bb Hero Vintage Tram pass!
        (7.5,  1.5, [48, 55, 60, 67, 72], 0.92),    # C
        (9.0,  1.5, [50, 57, 62, 65, 74], 0.95),    # Dm extended city avenue
        (10.5, 1.5, [48, 55, 60, 64, 72], 0.90),    # C
        (12.0, 1.5, [46, 53, 58, 62, 70], 0.94),    # Bb
        (13.5, 1.5, [48, 55, 60, 67, 72], 0.96),    # C7 -> F major square bloom!
        (15.0, 1.5, [53, 60, 65, 69, 77], 1.08),    # F major Clock Tower Hero!
        (16.5, 1.5, [48, 55, 60, 64, 76], 1.02),    # C/E
        (18.0, 1.5, [46, 53, 58, 62, 74], 0.92),    # Bbmaj7 Frozen Canal!
        (19.5, 1.5, [50, 57, 62, 65, 72], 0.92),    # Dm7
        (21.0, 1.5, [43, 50, 55, 58, 70], 0.94),    # Gm7
        (22.5, 1.5, [45, 52, 57, 64, 73], 0.98),    # A7 swell!
        (24.0, 1.6, [46, 53, 58, 65, 74], 1.06),    # Bbmaj7 soaring rooftops!
        (25.5, 3.3, [50, 57, 62, 66, 74], 0.88),    # D MAJOR Picardy finale glow!
    ]
    for st, dur, notes, vel in string_chords:
        for m in notes:
            sL, sR = synth_warm_string_note(m, dur, vel=vel / math.sqrt(len(notes)), attack=0.32, release=0.72)
            add_stereo(musicL, musicR, st, (sL, sR), gain=0.92)

    # --- D. 3/4 ORCHESTRAL WALTZ PIZZICATO BASS & CELLO PULSE (4.5 s -> 25.5 s!) ---
    waltz_bars = [
        (4.5,  38, 50, 57),  # Dm
        (6.0,  34, 46, 53),  # Bb
        (7.5,  36, 48, 55),  # C
        (9.0,  38, 50, 57),  # Dm
        (10.5, 36, 48, 55),  # C
        (12.0, 34, 46, 53),  # Bb
        (13.5, 36, 48, 55),  # C
        (15.0, 41, 53, 60),  # F
        (16.5, 40, 48, 55),  # C/E
        (18.0, 34, 46, 53),  # Bb
        (19.5, 38, 50, 57),  # Dm
        (21.0, 43, 50, 55),  # Gm
        (22.5, 45, 52, 57),  # A
        (24.0, 34, 46, 53),  # Bb
    ]
    for bar_t, bass_m, mid1, mid2 in waltz_bars:
        add_stereo(musicL, musicR, bar_t, synth_pizzicato_bass(bass_m, 0.75, 0.95), gain=0.78, pan=-0.12)
        add_stereo(musicL, musicR, bar_t + BEAT, synth_pizzicato_bass(mid1, 0.55, 0.62), gain=0.65, pan=0.18)
        add_stereo(musicL, musicR, bar_t + 2 * BEAT, synth_pizzicato_bass(mid2, 0.55, 0.58), gain=0.65, pan=-0.18)

    # =========================================================================
    # SYNCHRONIZED PROCEDURAL SOUND EFFECTS (FOLEY — LOCKED TO NEW BEATS!)
    # =========================================================================

    # 1. Night Study Ambient Bed (0:00 - 3.6 s & 25.2 - 30.0 s) + Winter Snow Air Inside (3.4 - 25.5 s)
    room_env = (1.0 - smoothstep(3.2, 3.8, T)) + smoothstep(25.0, 26.0, T)
    room_noise = bandpass_fft(rng.normal(0, 1, N), 55.0, 320.0) * room_env * 0.022
    sfxL += room_noise
    sfxR += bandpass_fft(rng.normal(0, 1, N), 55.0, 320.0) * room_env * 0.022

    # Crisp gentle winter snowfall breeze inside the glass city (3.4 - 25.5 s)
    snow_air_env = smoothstep(3.3, 4.0, T) * (1.0 - smoothstep(24.8, 25.8, T))
    breeze_mod = 0.72 + 0.28 * np.sin(T * 0.65)
    sfxL += bandpass_fft(rng.normal(0, 1, N), 420.0, 2400.0) * snow_air_env * breeze_mod * 0.032
    sfxR += bandpass_fft(rng.normal(0, 1, N), 440.0, 2550.0) * snow_air_env * breeze_mod * 0.032

    # 2. Antique Brass Pocket Watch Soft Ticking on the Desk (0:00 - 2.0 s & 26.0 - 29.0 s)
    for sec in [0, 1]:
        add_stereo(sfxL, sfxR, sec + 0.12, synth_pocket_watch_tick(sec % 2 == 1), gain=0.90, pan=0.45)
    for sec in [26, 27, 28]:
        add_stereo(sfxL, sfxR, sec + 0.12, synth_pocket_watch_tick(sec % 2 == 1), gain=0.68, pan=0.40)

    # 3. 0:02.00 -> 0:03.50: Hand-Shaped Force Globe Shake, Swirling Water Slosh, Snow Explosion & Desk Thud!
    add_stereo(sfxL, sfxR, 1.96, synth_globe_shake_sfx(1.75), gain=0.96)

    # 4. 0:03.50: Magical Glass-Membrane Entry Whoosh & Crystal Chime!
    add_stereo(sfxL, sfxR, 2.95, synth_glass_crossing_whoosh(1.35, entering=True), gain=0.94)

    # 5. 0:05.0 -> 0:09.2: Vintage Streetcar Tram Rail Pass-By + Classic Double Brass Bell ("Ding-Ding!")
    add_stereo(sfxL, sfxR, 4.75, synth_tram_passby(4.5), gain=0.88)
    add_stereo(sfxL, sfxR, 6.45, synth_tram_bell(), gain=0.74, pan=-0.28)
    add_stereo(sfxL, sfxR, 6.92, synth_tram_bell(), gain=0.64, pan=-0.36)
    # Second distant streetcar bell chime as Tram #2 enters the square at 11.6 s!
    add_stereo(sfxL, sfxR, 11.65, synth_tram_bell(), gain=0.45, pan=-0.18)

    # 6. 0:14.8 -> 0:17.5: Gothic Clock Tower Resonant Midnight Chimes (synced to swinging belfry bell!)
    add_stereo(sfxL, sfxR, 14.85, synth_clock_tower_bell(50, 3.8), gain=0.86, pan=-0.22)  # Deep D3 chime
    add_stereo(sfxL, sfxR, 16.15, synth_clock_tower_bell(57, 3.6), gain=0.64, pan=-0.25)  # Resonant A3 chime

    # 7. 0:18.2 -> 0:23.5: Crisp Crystalline Ice-Skate Blade Carves on the Frozen Canal!
    for sk_t, sk_pan, sk_g in [(18.35, 0.35, 0.78), (19.65, -0.25, 0.92), (20.95, 0.28, 0.88), (22.15, -0.35, 0.80), (23.10, 0.20, 0.70)]:
        add_stereo(sfxL, sfxR, sk_t, synth_ice_skate_carve(0.75), gain=sk_g, pan=sk_pan)

    # 7b. Delicate Winter Sleigh-Bell Sparkle softly shimmering in the Festive Square (14.5 -> 18.0 s)
    for sb_t in [15.0, 15.5, 16.0, 16.5, 17.0, 17.5]:
        bn = int(0.32 * SR)
        bt = np.arange(bn, dtype=np.float64) / SR
        sbell = (
            bandpass_fft(rng.normal(0, 1, bn), 5800.0, 11500.0) * np.exp(-bt * 16.0) * 0.042
            + np.sin(2 * np.pi * 6420.0 * bt) * np.exp(-bt * 19.0) * 0.015
            + np.sin(2 * np.pi * 7850.0 * bt) * np.exp(-bt * 22.0) * 0.012
        )
        add_stereo(sfxL, sfxR, sb_t, sbell, gain=0.65, pan=0.25 if int(sb_t * 2) % 2 == 0 else -0.25)

    # 8. 0:25.28: Magical Glass-Exit Whoosh as camera pulls cleanly back out onto the desk!
    add_stereo(sfxL, sfxR, 24.65, synth_glass_crossing_whoosh(1.45, entering=False), gain=0.85)

    # =========================================================================
    # MASTERING: STEREO CINEMA REVERB + WARM BUS GLUE + EXACT 28->30s COSINE FADE
    # =========================================================================
    # Apply lush hall reverb to music, slightly subtler room/space reverb to SFX
    mWetL, mWetR = apply_cinema_reverb(musicL, musicR, wet=0.38)
    sWetL, sWetR = apply_cinema_reverb(sfxL, sfxR, wet=0.22)

    mixL = mWetL * 0.88 + sWetL * 0.82
    mixR = mWetR * 0.88 + sWetR * 0.82

    # Gentle 0.15s fade-in at very start (prevents click) & smooth cosine fade-out strictly 28.0 -> 29.95 s!
    fade_in = smoothstep(0.0, 0.18, T)
    fu = np.clip((T - 28.0) / 1.95, 0.0, 1.0)
    fade_out = 0.5 * (1.0 + np.cos(fu * np.pi))
    env_master = fade_in * fade_out

    mixL *= env_master
    mixR *= env_master

    # Warm analog-style soft limiter / peak normalization to -1.2 dBFS (0.87)
    peak = max(np.max(np.abs(mixL)), np.max(np.abs(mixR)), 1e-6)
    target_drive = 1.15 / peak
    mixL = np.tanh(mixL * target_drive) * 0.87
    mixR = np.tanh(mixR * target_drive) * 0.87

    # Interleave 16-bit PCM Stereo WAV (48 kHz)
    interleaved = np.empty(N * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(np.round(mixL * 32767.0), -32768, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(np.round(mixR * 32767.0), -32768, 32767).astype(np.int16)

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'soundtrack.wav')
    with wave.open(out_path, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())

    rms_db = 20.0 * math.log10(math.sqrt(float(np.mean(mixL ** 2 + mixR ** 2) * 0.5)) + 1e-12)
    peak_db = 20.0 * math.log10(max(float(np.max(np.abs(mixL))), float(np.max(np.abs(mixR)))) + 1e-12)
    print(f"Generated {out_path}: {DURATION:.3f}s, {SR}Hz stereo | RMS: {rms_db:.1f} dBFS | Peak: {peak_db:.1f} dBFS")


if __name__ == '__main__':
    main()
