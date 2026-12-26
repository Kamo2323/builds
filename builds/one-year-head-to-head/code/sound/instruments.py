"""Instrument models. Bowed strings, voices and brass are source-and-body models; plucked and struck instruments are banks of ringing modes."""
import numpy as np
from scipy import signal as sg
from dsp import *
def saw(ph, f):
    """Band-limited sawtooth from a running phase (differentiated parabola)."""
    x = 2 * (ph % 1.0) - 1; y = x * x; d = np.empty_like(y); d[1:] = y[1:] - y[:-1]; d[0] = 0; return d * SR / (4 * np.maximum(f, 20))
def body(modes, hill, seed, dur=.09, k=1.):
    """Impulse response of an instrument body. The outline follows measured violin-family curves (air mode, wood modes, dip near 1.5 kHz, bridge hill, steep top);
    named low modes and a dense random set give each player's instrument its own peaks. Minimum phase, so attacks stay sharp."""
    r = np.random.default_rng(seed); n = 16384; fr = np.fft.rfftfreq(n, 1 / SR); kk = k ** np.interp(fr, [300 * k, 2200], [1., .5]); x = np.log2(np.maximum(fr, 20) / kk)
    lev = np.interp(x, np.log2([60, 130, 196, 280, 400, 540, 800, 1200, 1700, 2200, 2800, 3600, 5000, 8000, 14000]), [-42, -26, -13, -6, -7, -5, -4, -4, -5, -1, 0, -2, -9, -22, -42]); lev = lev + 5 * np.exp(-((fr - hill[0]) / hill[1]) ** 2)
    for f, Q, a in modes: f = f * r.uniform(.98, 1.02); lev += 3.6 * a / np.sqrt(1 + (2 * Q * (fr / f - 1)) ** 2)
    f = 600 * k
    while f < 7000: q = r.uniform(18, 40); lev += r.normal(0, 3.6) / (1 + (2 * q * (fr / f - 1)) ** 2); f *= r.uniform(1.03, 1.10)
    c = np.fft.irfft(lev * np.log(10) / 20); w = np.zeros(n); w[0] = 1; w[1:n // 2] = 2; w[n // 2] = 1; H = np.exp(np.fft.rfft(c * w)); y = np.fft.irfft(H)[:int(dur * SR)]; y *= np.cos(np.linspace(0, np.pi / 2, len(y))) ** .5
    H = np.abs(np.fft.rfft(y, n)); return y / np.sqrt((H[(fr > 150) & (fr < 4000)] ** 2).mean())
VN = [(278, 14, 1.0), (405, 20, .5), (462, 26, 1.1), (552, 26, 1.15)]
STR = {  # scale of the body, bridge hill, top end of the bowing noise, spread across the stage
    'vn1': dict(k=1.0, hill=(2700, 1100), cut=6200, pan=(-.75, -.25)), 'vn2': dict(k=1.0, hill=(2500, 1100), cut=5600, pan=(-.40, .10)),
    'va': dict(k=.80, hill=(2000, 900), cut=4600, pan=(.05, .45)), 'vc': dict(k=.37, hill=(1500, 800), cut=3600, pan=(.25, .70)), 'cb': dict(k=.23, hill=(900, 600), cut=2200, pan=(.45, .85)),
    'solo': dict(k=1.0, hill=(2650, 1000), cut=6000, pan=(-.28, -.28)), 'solovc': dict(k=.37, hill=(1500, 800), cut=3900, pan=(.34, .34)) }
_ir = {}
def _body(kind, i):
    if (kind, i) not in _ir: d = STR[kind]; _ir[kind, i] = body([(f * d['k'], q, a) for f, q, a in VN], d['hill'], 100 + i + sum(map(ord, kind)), k=d['k'])
    return _ir[kind, i]
def bowed(st, notes, kind='vn1', players=5, seed=0, legato=True, atk=.09, rel=.18, vib=1., bright=1., g=1., tremolo=0., mute=False, spread=1.):
    """One phrase, notes = [(time, length, pitch, loudness 0..1)]. A legato phrase is a single bow line whose pitch slides between notes."""
    d = STR[kind]; notes = sorted((t, l, float(m(p)), v) for t, l, p, v in notes); t0 = notes[0][0] - .12; t1 = max(t + l for t, l, _, _ in notes) + rel + .25; n = int((t1 - t0) * SR); t = np.arange(n) / SR + t0
    for p in range(players):
        r = np.random.default_rng(seed * 131 + p * 7 + sum(map(ord, kind))); sec = players > 1; late = r.normal(0, .011 if sec else .004); J = [late + r.normal(0, .010 if sec else .006) for _ in notes]
        kp, ka = [], []; vd = np.zeros(n)
        for i, (a, l, mi, v) in enumerate(notes):
            a += J[i] - min(atk, l * .4) * .55; b = a + l; nx = notes[i + 1] if i + 1 < len(notes) else None; tied = legato and nx and nx[0] - (a + l) < .06; slur_in = legato and i and a - (notes[i - 1][0] + notes[i - 1][1]) < .06 + abs(J[i])
            gl = min(.05, l * .22) if legato else .004; kp += [(a - (gl * .6 if slur_in else .02), notes[i - 1][2] if slur_in else mi - (.12 if legato else 0)), (a + gl * .7, mi), (b - .03, mi)]
            v2 = v * r.uniform(.94, 1.06); A = min(atk, l * .4)
            if slur_in: ka += [(a, v2 * .80), (a + min(.07, l * .3), v2 * .95)]
            else: ka += [(a - .01, 0), (a + A * .5, v2 * .62), (a + A, v2)]
            if l > .9: ka += [(a + l * .5, v2 * 1.07)]
            if tied: ka += [(b - .035, v2 * .86)]
            else: ka += [(max(a + A + .01, b - .05), v2 * .82), (b + rel * .45, v2 * .22), (b + rel, 0)]
            if l > .3: u = np.clip((t - a - min(.28, l * .3)) / .3, 0, 1) * (t < b + rel); vd = np.maximum(vd * (t < a), u) if not legato else np.where((t >= a), u, vd)
        kp.sort(); ka.sort(); mc = env(t, kp); am = smooth(env(t, ka), 7); mc = smooth(mc, 5); vr = r.uniform(5.1, 6.3)
        vibr = np.sin(TAU * np.cumsum(vr + .35 * wander(n, 1.2, r)) / SR + r.uniform(0, 6)) * vd * r.uniform(.13, .21) * vib * (1 + .25 * wander(n, .8, r))
        mc = mc + vibr + (r.normal(0, .045) if sec else 0) + .022 * wander(n, 2.2, r) + .010 * wander(n, 11, r); f = 440 * 2 ** ((mc - 69) / 12); ph = np.cumsum(f) / SR + r.random(); s = saw(ph, f)
        am = np.maximum(am * (1 + .05 * wander(n, 5, r)), 0)
        if tremolo: tr = 13.5 + r.uniform(-1.2, 1.2); am = am * (1 - tremolo * .5 + tremolo * .5 * np.abs(np.sin(np.pi * np.cumsum(tr + .8 * wander(n, 3, r)) / SR)) * 1.6)
        cut = d['cut'] * bright * (.45 if mute else 1); dark = lp(s, cut * .30, 1); full = lp(s, cut, 2); br = np.clip(am * 1.15, 0, 1); nz = r.standard_normal(n); slip = (ph % 1.0) ** 6
        scr = np.zeros(n)
        for i, (a, l, mi, v) in enumerate(notes): k = int((a + J[i] - t0) * SR); q = min(n - k, int(.07 * SR)); scr[k:k + q] += v * np.exp(-np.arange(q) / (.016 * SR)) * (1 if not legato or i == 0 else .25)
        bow = bp(nz, 900, min(9000, cut * 1.5), 1) * (am ** .8 * (.045 + .16 * slip) + scr * .14); y = (dark * (1 - br) + full * br) * am + bow
        y = sg.oaconvolve(y, _body(kind, p))[:n]; y = hp(y, 35 if kind == 'cb' else 70, 1); pa, pb = d['pan']; pan = pa + (pb - pa) * (p + .5) / players if sec else pa
        st.add(y, t0 + r.uniform(0, .004), pan * spread, g * .22 / np.sqrt(players))
def pizz(st, t, p, v=.6, kind='vc', g=1., seed=0):
    r = np.random.default_rng(seed + int(t * 1000)); f = hz(p); k = np.arange(1, 26); B = 2e-4; fr = f * k * np.sqrt(1 + B * k * k); am = np.sin(np.pi * k * .19) / k ** 1.25 * np.exp(-k * (1.1 - v) * .11); y = modal(fr, am, 1.3 * (150 / f) ** .4 / (1 + .16 * k), 1.6, r, .0015); y[:900] += r.standard_normal(900) * np.exp(-np.arange(900) / 130) * .06
    st.add(sg.oaconvolve(y, _body(kind, 0))[:len(y)], t, STR[kind]['pan'][0], g * v * .5)
def piano(st, t, l, p, v=.6, g=1., pan=None, seed=0, age=1.):
    """Struck strings: stiff partials, three slightly mistuned strings, two-stage decay, hammer and soundboard knock."""
    mi = m(p); r = np.random.default_rng(int(mi) * 17 + seed + int(t * 997)); f0 = hz(mi + r.normal(0, .015)); B = 1.1e-4 * 2 ** ((mi - 48) / 11); K = min(46, int(11000 / f0)); k = np.arange(1, K + 1); fr = f0 * k * np.sqrt(1 + B * k * k)
    ham = np.exp(-(fr / (900 + 3600 * v ** 1.3 + 9 * mi)) ** 1.1); am = np.abs(np.sin(np.pi * k * .122)) ** .8 / k ** .72 * ham; am[0] *= 1. if mi > 50 else .55; am *= np.exp(r.normal(0, .22, K)); t60 = 13 * 2 ** (-(mi - 40) / 17) / (1 + .055 * k ** 1.25) + .12; dur = min(l + .55, 7.); y = np.zeros(int(round(dur * SR)))
    for c, a in ((-.9, .5), (0, .55), (1.1, .42)): y += modal(fr * 2 ** (c * age * r.uniform(.6, 1.2) / 1200), am * a, t60 * .42, dur, r, .0012) + modal(fr * 2 ** (c * .4 * age / 1200), am * a * .24, t60 * 1.5, dur, r, .004)
    q = int(.10 * SR); kn = r.standard_normal(q) * np.exp(-np.arange(q) / (.011 * SR)); y[:q] += lp(kn, 700 + 1500 * v, 2) * (.10 + .22 * v) * .55 + bp(kn, 80, 200, 1) * .30 * v
    tt = np.arange(len(y)) / SR; y *= np.where(tt < l, 1, np.exp(-(tt - l) / .11)); y = fades(y, .0005, .05); s0 = (mi - 62) / 40 * .55 if pan is None else pan; D = int(.00035 * SR); st.add(np.stack([y * (1 - max(0, s0) * .7), np.concatenate([np.zeros(D), y[:-D]]) * (1 + min(0, s0) * .7)], 1), t, 0, g * v ** 1.25 * .40)
def bars(st, t, p, v, ratios, amps, t60, g, pan, click=.05, clickf=(2500, 7000), seed=0, body_f=None, trem=0):
    r = np.random.default_rng(seed + int(t * 3001) + int(m(p))); f = hz(p) * 2 ** (r.normal(0, 2.5) / 1200); fr = f * np.array(ratios) * np.exp(r.normal(0, .002, len(ratios))); am = np.array(amps) * np.array([1] + [v ** .6] * (len(amps) - 1)); y = modal(fr, am, np.array(t60) * (700 / f) ** .35, max(t60) * (700 / f) ** .35 * 1.1 + .05, r, .0006); q = min(len(y), 1400); y[:q] += bp(r.standard_normal(q) * np.exp(-np.arange(q) / 90), *clickf, 1) * click * v
    if body_f: y += modal([body_f, body_f * 1.63], [.10 * v, .05 * v], [.09, .06], len(y) / SR, r)
    st.add(fades(y, 0, .03), t, pan, g * v * .5)
def celesta(st, t, p, v=.5, g=1., pan=.2): bars(st, t, p, v, [1, 2.003, 4.02, 6.9], [1, .10, .20, .05], [1.5, .7, .32, .12], g, pan, .05, (1500, 5000), 5)
def musicbox(st, t, p, v=.5, g=1., pan=0.): bars(st, t, p, v, [1, 2.01, 5.93, 6.27, 16.9], [1, .10, .10, .22, .05], [3.2, 1.6, .7, .55, .16], g, pan, .16, (3500, 11000), 11, 640)
def kalimba(st, t, p, v=.5, g=1., pan=-.15): bars(st, t, p, v, [1, 2.0, 5.42, 9.1, 13.7], [1, .16, .24, .05, .04], [1.15, .5, .16, .08, .05], g, pan, .14, (700, 2600), 23, 185)
def glock(st, t, p, v=.5, g=1., pan=.3): bars(st, t, p, v, [1, 2.756, 5.404, 8.93], [1, .28, .14, .06], [2.6, 1.2, .5, .25], g, pan, .08, (4000, 12000), 31)
def tubular(st, t, p, v=.6, g=1., pan=.4): bars(st, t, p, v, [.5, 1, 1.5, 2.0, 2.98, 4.17, 5.43, 6.8], [.25, .7, .5, 1, .55, .5, .3, .2], [5, 6, 5, 5, 3.4, 2.6, 1.8, 1.2], g, pan, .06, (1200, 5000), 41)
def harp(st, t, p, v=.5, g=1., pan=None, seed=0, l=3.):
    mi = m(p); r = np.random.default_rng(int(mi) * 13 + seed + int(t * 1999)); f = hz(mi + r.normal(0, .02)); K = min(30, int(9500 / f)); k = np.arange(1, K + 1); fr = f * k * np.sqrt(1 + 5e-5 * k * k); am = np.sin(np.pi * k * .33) / k ** 1.3 * np.exp(-k * (1.05 - v) * .10) * np.exp(r.normal(0, .15, K)); t60 = 4.6 * 2 ** (-(mi - 50) / 21) / (1 + .13 * k); d = min(l, t60[0] * 1.2) + .05; y = modal(fr, am, t60, d, r, .0012) + modal(fr * 1.0006, am * .4, t60 * .8, d, r, .002)
    q = min(len(y), 1600); y[:q] += lp(r.standard_normal(q) * np.exp(-np.arange(q) / 180), 1800, 1) * .06 * v; y += modal([112, 205, 330], [.05 * v, .06 * v, .04 * v], [.16, .12, .09], d, r); st.add(fades(y, 0, .04), t, (mi - 64) / 45 if pan is None else pan, g * v * .55)
def glassharm(st, notes, g=1., seed=0, pan=0.):
    """Wet fingers on glass: nearly pure tone that blooms slowly, wavers with the rubbing and hisses at its own pitch."""
    for i, (t0, l, p, v) in enumerate(notes):
        r = np.random.default_rng(seed + i * 5 + int(m(p))); n = int((l + 1.7) * SR); t = np.arange(n) / SR; f = hz(p); a = np.clip(t / .32, 0, 1) ** 1.6 * np.where(t < l, 1, np.exp(-(t - l) / .42)); a *= 1 + .10 * np.sin(TAU * np.cumsum(4.1 + .5 * wander(n, 1, r)) / SR) + .05 * wander(n, 6, r)
        ph = TAU * np.cumsum(f * 2 ** ((.05 * np.exp(-t / .12) * -1 + .012 * wander(n, 1.5, r)) / 12 * 1.)) / SR; y = np.sin(ph) + .10 * np.sin(2.002 * ph) + .05 * np.sin(2.32 * ph) + .025 * np.sin(4.25 * ph) + .55 * np.sin(1.0011 * ph + 1); nz = sg.sosfilt(sg.butter(1, [f * .985, f * 1.015], 'band', fs=SR, output='sos'), r.standard_normal(n)); y = (y * .5 + nz * 1.6) * a * v; st.add(fades(y, .01, .1), t0, pan + r.uniform(-.25, .25), g * .5)
FORM = {'oo': [(340, 110, 1), (820, 130, .55), (2350, 180, .12), (3150, 220, .08)], 'ah': [(700, 90, 1), (1150, 100, .62), (2600, 150, .24), (3300, 180, .20), (4200, 250, .06)], 'mm': [(270, 90, 1), (1050, 170, .14), (2200, 220, .05)]}
def choir(st, notes, vowel='oo', voices=5, seed=0, g=1., breath=.05, atk=.5, rel=.7, female=None, width=.85):
    """notes = [(time, length, pitch, loudness)], each sung by several voices with their own vibrato, tuning and breath."""
    for i, (t0, l, p, v) in enumerate(notes):
        mi = m(p); fem = mi >= 57 if female is None else female
        for q in range(voices):
            r = np.random.default_rng(seed * 97 + i * 31 + q * 3); n = int((l + rel + .3) * SR); t = np.arange(n) / SR; at = atk * r.uniform(.8, 1.3); a = np.sin(np.clip(t / at, 0, 1) * np.pi / 2) ** 2 * np.where(t < l, 1, np.cos(np.clip((t - l) / rel, 0, 1) * np.pi / 2) ** 2) * v; a *= 1 + .06 * wander(n, 3, r)
            vb = np.sin(TAU * np.cumsum(r.uniform(4.9, 6.0) + .3 * wander(n, 1, r)) / SR) * np.clip((t - .35) / .6, 0, 1) * r.uniform(.10, .24); mc = mi + r.normal(0, .06) + vb + .03 * wander(n, 3, r) + .015 * wander(n, 15, r) - .3 * np.exp(-t / .06); f = 440 * 2 ** ((mc - 69) / 12); ph = np.cumsum(f) / SR + r.random(); s = lp(saw(ph, f), 700, 1) * 2.4 + bp(r.standard_normal(n), 800, 7000, 1) * breath * (.4 + .6 * (ph % 1))
            sc = (1.16 if fem else 1.0) * r.uniform(.95, 1.05); tt = T(.06); ir = sum((-1) ** j * A * b / 60 * np.exp(-np.pi * b * tt) * np.sin(TAU * F * sc * tt) for j, (F, b, A) in enumerate(FORM[vowel])); HH = np.abs(np.fft.rfft(ir, 8192)); q8 = np.fft.rfftfreq(8192, 1 / SR); k8 = (q8 > 150) & (q8 < 3500); ir = ir / np.sqrt((HH[k8] ** 2 / q8[k8] ** 1.4).sum() / (q8[k8] ** -1.4).sum()) * 1.6; y = sg.oaconvolve(s * a, ir)[:n]; st.add(fades(y, .01, .05), t0 + r.normal(0, .02), width * (2 * (q + .5) / voices - 1) * (1 if i % 2 else -1), g * .2 / np.sqrt(voices))
def brass(st, notes, kind='horn', players=2, seed=0, g=1., pan=-.35, atk=.07, rel=.16):
    """Brass brightens as it gets louder: the fall-off of the harmonics follows the breath."""
    H = dict(horn=(22, .62, 460, 2300), trombone=(28, .40, 520, 4200), trumpet=(20, .25, 1200, 7000), tuba=(18, .55, 230, 1200))[kind]
    for i, (t0, l, p, v) in enumerate(notes):
        for q in range(players):
            r = np.random.default_rng(seed * 53 + i * 11 + q); n = int((l + rel + .2) * SR); t = np.arange(n) / SR; at = atk * r.uniform(.8, 1.25); a = np.clip(t / at, 0, 1) ** 1.3 * (1 + .10 * np.exp(-((t - at) / .05) ** 2)) * np.where(t < l, 1, np.exp(-(t - l) / (rel * .32))) * v; a = smooth(a, 4) * (1 + .03 * wander(n, 4, r)); mi = m(p) + r.normal(0, .03) - .35 * np.exp(-t / .022) + .02 * wander(n, 4, r) + .05 * np.sin(TAU * 5.1 * t + q) * np.clip((t - .5) / .5, 0, 1); f = 440 * 2 ** ((mi - 69) / 12); ph = TAU * np.cumsum(f) / SR; y = np.zeros(n); al = H[1] * (1.75 - 1.35 * np.clip(a, 0, 1)); f0 = hz(p)
            for k in range(1, H[0] + 1):
                if f0 * k > 10000: break
                y += np.sin(k * ph + .3 * k * k * .1) * np.exp(-al * (k - 1)) * (.35 + np.exp(-(np.log2(f0 * k / H[2]) / 1.5) ** 2))
            y = lp(y * a + bp(r.standard_normal(n), 300, 3000, 1) * a * .012, H[3] * 1.6, 1); st.add(fades(y, .002, .03), t0 + r.normal(0, .007), pan + (q - (players - 1) / 2) * .13, g * .26 / np.sqrt(players))
RANK = {16: (.5, 9), 8: (1, 12), 4: (2, 8), 2.67: (3, 6), 2: (4, 5), 1.33: (6, 4), 1: (8, 3)}
def organ(st, notes, ranks=((8, 1), (4, .5)), seed=0, g=1., reed=0., chiff=1., rel=.16, width=.7):
    """Flue pipes with chiff and wind noise, plus an optional reed rank."""
    for i, (t0, l, p, v) in enumerate(notes):
        n = int((l + rel + .1) * SR); t = np.arange(n) / SR; f0 = hz(p); out = np.zeros((n, 2))
        for j, (ft, lev) in enumerate(ranks):
            mul, K = RANK[ft]; r = np.random.default_rng(seed + i * 19 + j * 7 + int(m(p))); f = f0 * mul * 2 ** (r.normal(0, 2.2) / 1200)
            if f > 7000: f /= 2
            sp = min(.09, 5.5 / f + .012); a = np.clip((t - r.uniform(0, .006)) / sp, 0, 1) ** 1.5 * np.where(t < l, 1, np.exp(-(t - l) / .035)); wob = 1 + .010 * wander(n, 5, r); ph = TAU * np.cumsum(f * (1 + .0004 * wander(n, 3, r)) * (1 - .02 * np.exp(-t / (sp * .5)))) / SR; y = np.zeros(n)
            for k in range(1, K + 1):
                if f * k < 14000: y += np.sin(k * ph + r.uniform(0, 6)) * (.62 if k % 2 else .36) ** (k - 1) / (1 + .1 * k) * np.clip(t / (sp * (.5 + .5 / k)), 0, 1)
            ch = bp(r.standard_normal(n), min(9000, f * 1.8), min(16000, f * 5), 1) * (np.exp(-((t - sp * .6) / (sp * .45)) ** 2) * .22 * chiff + .012); y = (y + ch) * a * wob * lev * (.9 if mul > 2 else 1); pan = width * np.sin(i * 2.4 + j * 1.7 + m(p)); q = (pan + 1) * np.pi / 4; out[:, 0] += y * np.cos(q); out[:, 1] += y * np.sin(q)
        if reed:
            r = np.random.default_rng(seed + i + 900); a = np.clip(t / .03, 0, 1) * np.where(t < l, 1, np.exp(-(t - l) / .03)); f = f0 * (1 + .0006 * wander(n, 4, r)); y = bp(saw(np.cumsum(f) / SR, f), 90, 3600, 1) * a * reed; out += y[:, None] * .6
        st.add(fades(out, .001, .03), t0 + np.random.default_rng(i + seed).normal(0, .005), 0, g * v * .22)
def timpani(st, t, p='D2', v=.7, g=1., pan=.15):
    r = np.random.default_rng(int(t * 1000)); f = hz(p); fr = f * np.array([1, 1.504, 1.742, 2.0, 2.245, 2.494, 2.8, 2.98, 3.46]); am = np.array([1, .72, .22, .42, .15, .25, .10, .12, .08]) * np.array([1] + [v ** .5] * 8); n = int(2.6 * SR); tt = np.arange(n) / SR; gl = 1 + .018 * v * np.exp(-tt / .05); y = np.zeros(n)
    for a, q, d in zip(am, fr, [1.9, 1.5, .5, 1.1, .4, .8, .3, .5, .3]): y += a * np.exp(-6.9 * tt / d) * np.sin(TAU * np.cumsum(q * gl) / SR + r.uniform(0, 6))
    k = int(.2 * SR); hit = r.standard_normal(k) * np.exp(-np.arange(k) / (.012 * SR)); y[:k] += lp(hit, 500 + 2200 * v, 2) * .7 * v + bp(hit, 60, 180, 1) * .9 * v; y[:60] *= np.linspace(0, 1, 60); st.add(fades(y, 0, .1), t, pan, g * v * .42)
def cymbal(st, t, l, v=.6, swell=0., g=1., seed=0, pan=.1):
    """Many crowded plate modes. swell > 0: a soft-mallet roll of that length that peaks at t."""
    r = np.random.default_rng(seed + 77); D = l + swell; n = int(D * SR); tt = np.arange(n) / SR
    def gain(f, tq): x = tq - swell; lo = np.where(x < 0, np.clip(1 + x / max(swell, .01), 0, 1) ** 2.6, np.exp(-np.maximum(x, 0) / (l * .30))); hi = np.where(x < 0, np.clip(1 + x / max(swell, .01), 0, 1) ** 4.5, np.exp(-np.maximum(x, 0) / (l * .13))); w = np.clip(np.log2(np.maximum(f, 50) / 700) / 3.6, 0, 1); return (lo * (1 - w) + hi * w) * np.clip(f / 420, 0, 1) ** 1.5 * np.exp(-(f / 15000) ** 4) * (.45 + .55 * np.exp(-(np.log2(np.maximum(f, 50) / 5200) / 1.5) ** 2))
    y = noise_tv(D, gain, r, True, .25, 512); mo = np.sort(np.exp(r.uniform(np.log(330), np.log(9500), 90))); ring = np.zeros(n); e = np.where(tt < swell, (tt / max(swell, .01)) ** 2.5 if swell else 0, np.exp(-np.maximum(tt - swell, 0) / (l * .28)))
    for f in mo: ring += np.sin(TAU * f * tt + r.uniform(0, 6)) * r.uniform(.3, 1) / 9 * (1 + .3 * np.sin(TAU * r.uniform(.5, 4) * tt + r.uniform(0, 6)))
    y = y * 1.0 + (ring * e * .10)[:, None]
    if not swell: k = 500; y[:k] += (r.standard_normal((k, 2)) * np.exp(-np.arange(k) / 80)[:, None]) * .25
    st.add(fades(y, .001 if not swell else .05, .2), t - swell, pan, g * v * .5)
def bassdrum(st, t, v=.7, g=1.):
    r = np.random.default_rng(int(t * 100)); y = modal([41, 63, 88, 121, 160], [1, .6, .35, .2, .1], [1.5, .9, .6, .4, .3], 1.8, r, .003); k = 6000; y[:k] += lp(r.standard_normal(k) * np.exp(-np.arange(k) / 900), 240, 2) * 1.2; st.add(fades(y, 0, .1), t, 0, g * v * .5)
def flute(st, notes, g=1., seed=0, pan=-.1):
    t0 = notes[0][0] - .1; t1 = max(a + b for a, b, _, _ in notes) + .4; n = int((t1 - t0) * SR); t = np.arange(n) / SR + t0; r = np.random.default_rng(seed + 5); kp, ka = [], []
    for i, (a, l, p, v) in enumerate(notes): a += r.normal(0, .008); kp += [(a - .012, m(notes[i - 1][2]) if i else m(p)), (a + .018, m(p)), (a + l - .02, m(p))]; ka += [(a, v * .45 if i else 0), (a + .07, v), (a + l * .6, v * 1.05), (a + l - .03, v * .7)]
    ka += [(t1 - .3, 0)]; mc = smooth(env(t, sorted(kp)), 5); a = smooth(env(t, sorted(ka)), 10); vb = np.sin(TAU * np.cumsum(5.0 + .4 * wander(n, 1, r)) / SR); a = a * (1 + .13 * vb); f = 440 * 2 ** ((mc + .07 * vb + .02 * wander(n, 3, r) - 69) / 12); ph = TAU * np.cumsum(f) / SR; y = np.sin(ph) + .30 * a * np.sin(2 * ph + .4) + .16 * a * np.sin(3 * ph) + .05 * a * np.sin(4 * ph); br = bp(r.standard_normal(n), 900, 6500, 1) * (.055 + .05 * (np.sin(ph) > 0)); st.add(fades((y * .6 + br) * a, .01, .05), t0, pan, g * .4)
