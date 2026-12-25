import wave
import math
import numpy as np

SR = 48000
DUR = 30.0
N = int(SR * DUR)

rng = np.random.default_rng(1926)
t_all = np.arange(N, dtype=np.float64) / SR

left = np.zeros(N, dtype=np.float64)
right = np.zeros(N, dtype=np.float64)
rev_send_l = np.zeros(N, dtype=np.float64)
rev_send_r = np.zeros(N, dtype=np.float64)


def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def add_stereo(buf_l, buf_r, start_s, sig, pan=0.0, gain=1.0):
    i0 = int(start_s * SR)
    if i0 >= N:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    length = min(len(sig), N - i0)
    if length <= 0:
        return
    p = np.clip(pan, -1.0, 1.0)
    gl = math.cos((p + 1.0) * math.pi * 0.25) * gain
    gr = math.sin((p + 1.0) * math.pi * 0.25) * gain
    buf_l[i0:i0 + length] += sig[:length] * gl
    buf_r[i0:i0 + length] += sig[:length] * gr


def synth_celesta(midi_note, dur=2.2, vel=0.5):
    f = midi_to_hz(midi_note)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Crystalline celesta: warm fundamental + gentle 2nd/3rd/4th bell overtones + soft mallet ping
    env_main = np.exp(-t * 2.2) * (1.0 - np.exp(-t * 260.0))
    env_h = np.exp(-t * 5.2) * (1.0 - np.exp(-t * 420.0))
    env_tick = np.exp(-t * 58.0)
    sig = (
        np.sin(2 * np.pi * f * t) * 0.72 * env_main
        + np.sin(2 * np.pi * f * 2.0 * t + 0.2) * 0.20 * env_h
        + np.sin(2 * np.pi * f * 3.0 * t + 0.5) * 0.09 * env_h
        + np.sin(2 * np.pi * f * 4.01 * t) * 0.045 * env_tick
        + np.sin(2 * np.pi * f * 5.42 * t) * 0.025 * env_tick
    )
    fade = np.minimum(1.0, (dur - t) / 0.08)
    return sig * np.clip(fade, 0.0, 1.0) * vel


def synth_felt_piano(midi_note, dur=2.6, vel=0.35):
    f = midi_to_hz(midi_note)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    env = np.exp(-t * 1.45) * (1.0 - np.exp(-t * 85.0))
    sig = (
        np.sin(2 * np.pi * f * t) * 0.78
        + np.sin(2 * np.pi * f * 2.0 * t) * 0.16 * np.exp(-t * 3.0)
        + np.sin(2 * np.pi * f * 3.0 * t) * 0.05 * np.exp(-t * 5.2)
    )
    fade = np.clip((dur - t) / 0.12, 0.0, 1.0)
    return sig * env * fade * vel


def synth_string_pad(midi_notes, start_s, dur, vel=0.14):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    sig_l = np.zeros(n, dtype=np.float64)
    sig_r = np.zeros(n, dtype=np.float64)
    att = np.clip(t / 1.15, 0.0, 1.0)
    rel = np.clip((dur - t) / 1.35, 0.0, 1.0)
    env = (att * att * (3 - 2 * att)) * (rel * rel * (3 - 2 * rel))
    for idx, m in enumerate(midi_notes):
        f = midi_to_hz(m)
        vib = 0.0022 * np.sin(2 * np.pi * (4.3 + idx * 0.27) * t + idx)
        phase_l = 2 * np.pi * (f * 0.997) * (t + vib * 0.02)
        phase_r = 2 * np.pi * (f * 1.003) * (t - vib * 0.02)
        # Warm soft-filtered harmonic series (no harsh aliasing!)
        wl = np.sin(phase_l) * 0.62 + np.sin(2 * phase_l) * 0.22 + np.sin(3 * phase_l) * 0.09 + np.sin(4 * phase_l) * 0.035
        wr = np.sin(phase_r) * 0.62 + np.sin(2 * phase_r) * 0.22 + np.sin(3 * phase_r) * 0.09 + np.sin(4 * phase_r) * 0.035
        weight = 1.0 / math.sqrt(len(midi_notes))
        sig_l += wl * weight
        sig_r += wr * weight
    i0 = int(start_s * SR)
    ln = min(n, N - i0)
    if ln > 0:
        left[i0:i0 + ln] += sig_l[:ln] * env[:ln] * vel
        right[i0:i0 + ln] += sig_r[:ln] * env[:ln] * vel
        rev_send_l[i0:i0 + ln] += sig_l[:ln] * env[:ln] * vel * 0.85
        rev_send_r[i0:i0 + ln] += sig_r[:ln] * env[:ln] * vel * 0.85


def fft_bandpass(noise, f_lo, f_hi):
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(len(noise), 1.0 / SR)
    lo = np.clip((freqs - f_lo * 0.5) / max(f_lo * 0.5, 1.0), 0.0, 1.0)
    hi = np.clip((f_hi * 1.5 - freqs) / max(f_hi * 0.5, 1.0), 0.0, 1.0)
    mask = (lo * hi) ** 1.5
    return np.fft.irfft(spec * mask, n=len(noise))


def fft_lowpass(sig, cutoff_hz):
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(len(sig), 1.0 / SR)
    mask = 1.0 / (1.0 + (freqs / cutoff_hz) ** 4)
    return np.fft.irfft(spec * mask, n=len(sig))


def synth_clock_tick(tock=False):
    dur = 0.075
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = 1120.0 if tock else 1480.0
    env = np.exp(-t * 95.0)
    click = fft_bandpass(rng.standard_normal(n), 900, 4200) * np.exp(-t * 140.0) * 0.45
    return (np.sin(2 * np.pi * f * t) * env * 0.55 + click)


def synth_tram_bell():
    dur = 1.4
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Authentic crisp brass tram bell partials
    partials = [(1040, 1.0, 4.2), (2088, 0.48, 6.2), (2840, 0.34, 8.5), (3920, 0.18, 12.0)]
    sig = np.zeros(n, dtype=np.float64)
    for f, a, d in partials:
        sig += np.sin(2 * np.pi * f * t) * a * np.exp(-t * d)
    strike = np.exp(-t * 90.0) * fft_bandpass(rng.standard_normal(n), 1800, 5000) * 0.3
    return (sig * 0.42 + strike * 0.25) * (1.0 - np.exp(-t * 400.0))


def synth_church_bell(base_hz=146.83, dur=5.6):
    # Realistic deep bronze clock-tower bell (D3!)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    partials = [
        (0.50, 0.65, 0.72),   # hum
        (1.00, 1.00, 0.92),   # prime
        (1.183, 0.72, 1.18),  # minor third tierce!
        (1.506, 0.42, 1.55),  # quint
        (2.00, 0.55, 1.95),   # nominal
        (2.514, 0.26, 2.8),
        (3.01, 0.20, 3.6),
    ]
    sig = np.zeros(n, dtype=np.float64)
    for ratio, amp, dec in partials:
        f = base_hz * ratio
        # Slight shimmer beating pair
        sig += (np.sin(2 * np.pi * f * t) * 0.65 + np.sin(2 * np.pi * (f * 1.002) * t) * 0.35) * amp * np.exp(-t * dec)
    clapper = fft_bandpass(rng.standard_normal(n), 120, 1600) * np.exp(-t * 28.0) * 0.45
    fade = np.clip((dur - t) / 0.35, 0.0, 1.0)
    return (sig * 0.42 + clapper * 0.2) * (1.0 - np.exp(-t * 140.0)) * fade


# ============================================================
# 1. MUSICAL SCORE: Dreamy Winter Waltz (15 bars @ 90 BPM = 30.0s)
# ============================================================
bar_dur = 2.0  # 3/4 time, 1 beat = 0.6667s
beat = bar_dur / 3.0

# Chords per bar (D minor -> warm luminous Dmaj9 finale!)
chords = [
    (50, [62, 65, 69]),        # 0: Dm (0-2s) desk wide
    (46, [58, 62, 65]),        # 1: Bb (2-4s)
    (45, [57, 61, 64, 67]),    # 2: A7 (4-6s) approaching globe
    (50, [62, 65, 69, 72]),    # 3: Dm7 (6-8s) hand force + snow shake!
    (48, [60, 64, 67, 70]),    # 4: C7/E -> portal dive (8-10s)
    (53, [65, 69, 72, 76]),    # 5: Fmaj7 (10-12s) city reveal + tram!
    (48, [60, 64, 67, 72]),    # 6: C (12-14s) riding beside tram
    (50, [62, 65, 69, 74]),    # 7: Dm9 (14-16s) town square!
    (46, [58, 62, 65, 69]),    # 8: Bbmaj7 (16-18s) clock tower midnight!
    (43, [55, 58, 62, 65]),    # 9: Gm7 (18-20s) over bridge
    (45, [57, 60, 64, 69]),    # 10: Am7 (20-22s) frozen canal skaters
    (46, [58, 62, 65, 72]),    # 11: Bbmaj9 (22-24s) gliding toward east bridge
    (48, [60, 64, 67, 72]),    # 12: C (24-26s) rising above rooftops!
    (50, [62, 66, 69, 73, 76]),# 13: Dmaj9 warm glow exiting glass (26-28s)
    (50, [62, 66, 69, 74]),    # 14: Dmaj9 fading to black (28-30s)
]

# Dynamic arc: intimate on desk (0-2s) -> shake burst (2-3.5s) -> soaring winter city (3.5-24s) -> glowing outro (24-30s)
for b_idx, (bass, upper) in enumerate(chords):
    bt = b_idx * bar_dur
    if b_idx < 1:
        p_vel, pad_vel = 0.22, 0.065
    elif b_idx < 2:
        p_vel, pad_vel = 0.28, 0.11
    elif b_idx < 12:
        p_vel, pad_vel = 0.30, 0.138
    elif b_idx == 12:
        p_vel, pad_vel = 0.34, 0.158
    else:
        p_vel, pad_vel = 0.22, 0.115

    # Warm felt-piano waltz bass + gentle beats 2 & 3
    if b_idx < 14:
        add_stereo(left, right, bt, synth_felt_piano(bass, 2.3, p_vel), -0.18, 0.72)
        add_stereo(rev_send_l, rev_send_r, bt, synth_felt_piano(bass, 2.3, p_vel), -0.18, 0.28)
        for bi in (1, 2):
            for note in upper[:3]:
                n_s = synth_felt_piano(note, 1.4, p_vel * 0.42)
                add_stereo(left, right, bt + bi * beat, n_s, 0.12 if bi == 1 else -0.08, 0.6)
                add_stereo(rev_send_l, rev_send_r, bt + bi * beat, n_s, 0.1, 0.35)
    else:
        add_stereo(left, right, bt, synth_felt_piano(bass, 2.0, 0.18), 0.0, 0.7)

    synth_string_pad([bass + 12] + upper[:3], bt, 2.35 if b_idx < 14 else 1.98, pad_vel)

# Expressive Celesta / Music-Box Melody re-synced to 3.5 s glass entry!
melody = [
    # Fast desk intro (0-2s)
    (0.00, 74, 0.38, 0.15), (0.67, 77, 0.34, -0.18), (1.33, 81, 0.38, 0.12),
    # Hand arrival & explosive shake sparkle (2.0-3.5s)
    (2.00, 84, 0.42, 0.25), (2.45, 86, 0.38, -0.2), (2.90, 89, 0.40, 0.2),
    # Swooping into the snowy city (3.5-6.2s)
    (4.00, 81, 0.42, 0.1), (4.67, 79, 0.34, -0.15), (5.33, 77, 0.38, 0.12),
    # Vintage Tram avenue run (6.2-10.8s)
    (6.00, 79, 0.44, 0.2), (6.67, 81, 0.36, -0.2), (7.33, 84, 0.44, 0.1),
    (8.00, 86, 0.46, -0.12), (8.67, 84, 0.38, 0.16), (9.33, 81, 0.40, -0.14),
    # Square & Carved Gothic Clock Tower (10.8-16.5s)
    (10.00, 82, 0.44, 0.1), (11.33, 81, 0.40, -0.15),
    (12.00, 86, 0.46, 0.0), (12.67, 84, 0.38, -0.18), (13.33, 81, 0.44, 0.15),
    (14.00, 82, 0.44, -0.1), (15.33, 81, 0.40, 0.2),
    # Frozen sapphire canal & skaters waltz (16.5-24.0s)
    (16.67, 79, 0.38, -0.25), (17.33, 77, 0.34, 0.2), (18.00, 74, 0.38, -0.15),
    (18.67, 76, 0.40, 0.22), (19.33, 79, 0.36, -0.2), (20.00, 81, 0.40, 0.18),
    (20.67, 82, 0.44, -0.15), (21.33, 84, 0.40, 0.2), (22.00, 86, 0.44, -0.1),
    (22.67, 84, 0.40, 0.15), (23.33, 82, 0.42, -0.15),
    # Rising above rooftops climax (24-28s)
    (24.00, 88, 0.48, 0.0), (24.67, 86, 0.40, 0.2), (25.33, 84, 0.40, -0.2),
    (26.00, 81, 0.46, 0.15), (26.67, 78, 0.40, -0.18), (27.33, 76, 0.38, 0.12),
    # Final glowing Dmaj9 lullaby chime!
    (28.00, 74, 0.42, 0.0), (28.18, 78, 0.32, 0.2), (28.36, 81, 0.30, -0.2), (28.54, 85, 0.26, 0.1),
]
for st, note, vel, pan in melody:
    s = synth_celesta(note, 2.5 if st < 28 else 1.8, vel)
    add_stereo(left, right, st, s, pan, 0.56)
    add_stereo(rev_send_l, rev_send_r, st, s, pan * -0.5, 0.62)

# Delicate sparkling harp-like glissando during snow burst (2.15..3.35s)
gliss_notes = [74, 77, 81, 84, 86, 89, 93, 96, 98, 101]
for i, m in enumerate(gliss_notes):
    st = 2.15 + i * 0.105
    s = synth_celesta(m, 1.4, 0.24)
    add_stereo(left, right, st, s, (i / len(gliss_notes)) * 1.4 - 0.7, 0.42)
    add_stereo(rev_send_l, rev_send_r, st, s, 0.0, 0.75)

# ============================================================
# 2. SYNCED SOUND EFFECTS (FOLEY — NEW 3.5 s ENTRY TIMELINE!)
# ============================================================

# A. Study clock ticks on the desk (0..2s and softly 27..29s)
for sec in [0.35, 1.35]:
    tk = synth_clock_tick(tock=(sec > 1.0))
    add_stereo(left, right, sec, tk, 0.48, 0.13)
for sec in [27.15, 28.15]:
    tk = synth_clock_tick(tock=(sec > 27.5))
    add_stereo(left, right, sec, tk, 0.45, 0.09)

# B. Hand-shaped ethereal force arrival & glass grip ring (1.98..2.30s)
w_len = int(1.1 * SR)
wt = np.arange(w_len, dtype=np.float64) / SR
whoosh_n = fft_bandpass(rng.standard_normal(w_len), 340, 2800)
whoosh_env = np.sin(np.pi * wt / 1.1) ** 1.5
whoosh_pan = np.linspace(0.85, 0.15, w_len)
w_sig = whoosh_n * whoosh_env * 0.18
add_stereo(left, right, 1.92, w_sig * np.cos((whoosh_pan + 1) * np.pi * 0.25), -0.5, 0.9)
add_stereo(rev_send_l, rev_send_r, 1.92, w_sig, 0.4, 0.65)

# Pure glass harmonic rim ring on touch at 2.12s
gr_len = int(1.8 * SR)
grt = np.arange(gr_len, dtype=np.float64) / SR
glass_ring = (
    np.sin(2 * np.pi * 1760 * grt) * 0.45
    + np.sin(2 * np.pi * 2642 * grt) * 0.25
    + np.sin(2 * np.pi * 3528 * grt) * 0.12
) * np.exp(-grt * 2.1) * (1.0 - np.exp(-grt * 45.0))
add_stereo(left, right, 2.12, glass_ring * 0.13, 0.25, 0.7)
add_stereo(rev_send_l, rev_send_r, 2.12, glass_ring * 0.13, -0.25, 0.9)

# C. Three rhythmic punchy globe-shake water-slosh + ice-crystal shimmer bursts (2.28, 2.60, 2.92)
for idx, st in enumerate([2.28, 2.60, 2.92]):
    sl_n = int(0.42 * SR)
    slt = np.arange(sl_n, dtype=np.float64) / SR
    slosh = fft_bandpass(rng.standard_normal(sl_n), 280 + idx * 70, 1650 + idx * 250)
    sl_env = np.sin(np.pi * slt / 0.42) ** 1.35
    th = np.sin(2 * np.pi * (95 + idx * 8) * slt) * np.exp(-slt * 16.0) * 0.30
    pan = -0.35 if idx % 2 == 0 else 0.35
    add_stereo(left, right, st, (slosh * sl_env * 0.38 + th * 0.34), pan, 0.85)
    shimmer = fft_bandpass(rng.standard_normal(sl_n), 4200, 9500) * sl_env * 0.09
    add_stereo(left, right, st, shimmer, -pan, 0.85)

# Soft wooden desk settle thud at t = 3.22s!
td_n = int(0.24 * SR)
tdt = np.arange(td_n, dtype=np.float64) / SR
thud = (np.sin(2 * np.pi * (78 * np.exp(-tdt * 14.0) + 46) * tdt) * np.exp(-tdt * 22.0) * 0.65
        + fft_lowpass(rng.standard_normal(td_n), 420) * np.exp(-tdt * 36.0) * 0.45)
add_stereo(left, right, 3.22, thud * 0.42, 0.0, 0.9)

# D. Glass Portal Crossing Shimmer (entering at 3.22–4.07s, exiting at 24.85–25.70s centered on 25.27s!)
for st, up in [(3.22, True), (24.85, False)]:
    p_len = int(0.85 * SR)
    pt = np.arange(p_len, dtype=np.float64) / SR
    f0, f1 = (280.0, 2200.0) if up else (2100.0, 320.0)
    freq_sweep = f0 * ((f1 / f0) ** (pt / 0.85))
    phase = 2 * np.pi * np.cumsum(freq_sweep) / SR
    env = np.sin(np.pi * pt / 0.85) ** 1.3
    portal = (
        np.sin(phase) * 0.34
        + np.sin(phase * 1.5) * 0.16
        + fft_bandpass(rng.standard_normal(p_len), 900, 5200) * 0.25
    ) * env * 0.21
    add_stereo(left, right, st, portal, 0.0, 0.8)
    add_stereo(rev_send_l, rev_send_r, st, portal, 0.0, 0.95)

# E. Winter city night breeze & falling snow hush (3.4..26.6s)
b_env = np.clip((t_all - 3.3) / 0.9, 0.0, 1.0) * np.clip((26.8 - t_all) / 1.1, 0.0, 1.0)
b_mod = 0.65 + 0.35 * np.sin(2 * np.pi * 0.19 * t_all) * np.cos(2 * np.pi * 0.11 * t_all)
wind_l = fft_bandpass(rng.standard_normal(N), 240, 1450) * b_env * b_mod * 0.062
wind_r = fft_bandpass(rng.standard_normal(N), 260, 1520) * b_env * b_mod * 0.062
left += wind_l
right += wind_r

# F. Subtle cozy study air tone outside globe
room_env = 1.0 - b_env * 0.75
room = fft_lowpass(rng.standard_normal(N), 260) * room_env * 0.025
left += room
right += room

# G. Vintage Tram Foley (5.8..10.6s): electric hum + rhythmic rail clacks + iconic double brass bell at 8.0s!
for cl_t in np.arange(5.85, 10.4, 0.48):
    cl_n = int(0.08 * SR)
    clt = np.arange(cl_n, dtype=np.float64) / SR
    cl = fft_bandpass(rng.standard_normal(cl_n), 420, 2600) * np.exp(-clt * 58.0)
    pan = np.interp(cl_t, [5.8, 10.4], [-0.55, 0.45])
    add_stereo(left, right, cl_t, cl * 0.22, pan, 0.8)
    add_stereo(left, right, cl_t + 0.12, cl * 0.16, pan, 0.8)

tm_n = int(4.8 * SR)
tmt = np.arange(tm_n, dtype=np.float64) / SR
tm_env = np.sin(np.pi * tmt / 4.8) ** 1.4
tm_f = np.linspace(112, 128, tm_n)
tm_phase = 2 * np.pi * np.cumsum(tm_f) / SR
tm_sig = (np.sin(tm_phase) * 0.65 + np.sin(tm_phase * 2.0) * 0.25) * tm_env * 0.048
add_stereo(left, right, 5.8, tm_sig, -0.1, 0.9)

bell1 = synth_tram_bell()
add_stereo(left, right, 7.98, bell1, -0.2, 0.35)
add_stereo(rev_send_l, rev_send_r, 7.98, bell1, -0.2, 0.55)
add_stereo(left, right, 8.30, bell1, -0.15, 0.33)
add_stereo(rev_send_l, rev_send_r, 8.30, bell1, -0.15, 0.55)

# H. Deep Bronze Clock Tower Midnight Bell Toll at 13.50s!
tower_bell = synth_church_bell(146.83, 5.6)
add_stereo(left, right, 13.50, tower_bell, 0.12, 0.35)
add_stereo(rev_send_l, rev_send_r, 13.50, tower_bell, 0.0, 0.80)

# I. Frozen Canal Ice-Skate Blade Carvings (17.2..23.5s, panned smoothly left<->right!)
for idx, st in enumerate([17.3, 18.15, 19.0, 19.85, 20.65, 21.5, 22.3, 23.05]):
    sk_n = int(0.46 * SR)
    skt = np.arange(sk_n, dtype=np.float64) / SR
    scrape = fft_bandpass(rng.standard_normal(sk_n), 2100, 6800)
    sk_env = (np.sin(np.pi * skt / 0.46) ** 2.0) * (0.7 + 0.3 * np.sin(skt * 28.0))
    pan = math.sin(idx * 1.45) * 0.65
    add_stereo(left, right, st, scrape * sk_env * 0.17, pan, 0.72)

# ============================================================
# 3. LUSH STEREO CONCERT-HALL CONVOLUTION REVERB
# ============================================================
ir_dur = 2.6
ir_n = int(ir_dur * SR)
ir_t = np.arange(ir_n, dtype=np.float64) / SR
ir_env = np.exp(-ir_t * 2.15) * (1.0 - np.exp(-ir_t * 60.0))
ir_l = fft_lowpass(rng.standard_normal(ir_n), 4600) * ir_env
ir_r = fft_lowpass(rng.standard_normal(ir_n), 4400) * ir_env
# Normalize IR energy gently
ir_norm = math.sqrt(np.mean(ir_l ** 2 + ir_r ** 2)) * 220.0
ir_l /= max(ir_norm, 1e-6)
ir_r /= max(ir_norm, 1e-6)

fft_len = 1 << int(math.ceil(math.log2(N + ir_n)))
wet_l = np.fft.irfft(np.fft.rfft(rev_send_l, fft_len) * np.fft.rfft(ir_l, fft_len), fft_len)[:N]
wet_r = np.fft.irfft(np.fft.rfft(rev_send_r, fft_len) * np.fft.rfft(ir_r, fft_len), fft_len)[:N]

out_l = left + wet_l * 0.56
out_r = right + wet_r * 0.56

# Smooth master fade-in (0.0 -> 0.5s) and fade-out (28.0 -> 30.0s!)
fade_in = np.clip(t_all / 0.55, 0.0, 1.0)
fade_out = np.clip((30.0 - t_all) / 1.9, 0.0, 1.0)
fade_out = fade_out * fade_out * (3.0 - 2.0 * fade_out)
out_l *= fade_in * fade_out
out_r *= fade_in * fade_out

# Soft transparent limiter + normalize to -1.2 dBFS peak
out_l = np.tanh(out_l * 1.15) / 1.15
out_r = np.tanh(out_r * 1.15) / 1.15
peak = max(np.max(np.abs(out_l)), np.max(np.abs(out_r)), 1e-6)
target_peak = 0.87
gain = target_peak / peak
out_l *= gain
out_r *= gain

interleaved = np.empty(N * 2, dtype=np.int16)
interleaved[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
interleaved[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)

with wave.open("audio.wav", "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(interleaved.tobytes())

print(f"Wrote audio.wav: {N} samples ({N / SR:.3f}s), peak={target_peak:.2f}, rms_dB={20*math.log10(math.sqrt(np.mean(0.5*(out_l**2+out_r**2)))+1e-9):.1f}")
