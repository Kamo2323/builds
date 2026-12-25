"""Clockwork effects, all in time with the picture. Small sounds are damped modes with a very short tick, large ones get a low weight under them.
Position in the stereo picture comes from the film camera in layout.py. CC0 samples: anvil, wood click, mark tree, sleigh bells (see fetch.py)."""
import os, json
import numpy as np
from events import *
from kit import *
import kit
r_ = np.random.default_rng(45); C = bus(); H = bus()      # close (small room), far (with hall)
CUES = []      # (seconds, name) for the timing check
CAM = L.camera(); UP = np.array([0, 0, 1.])
def pan_of(p, t, w=.75):
    f = min(int(t * L.FPS), L.NF - 1); e, g, lens = CAM[f, :3], CAM[f, 3:6], CAM[f, 6]; d = g - e; d /= np.linalg.norm(d); s = np.cross(d, UP); s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-3 else np.array([1., 0, 0]); v = np.asarray(p, float) - e; z = max(v @ d, .2); return float(np.clip(w * (v @ s) / z * lens / 18, -w, w))
def env(k, a, d): t = np.arange(k) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def tick(t, lv, pan=0., f=5600, body=900, b=C, d=.0035, bd=.007):
    """Watch tick: hard tiny tap, a short body."""
    k = int(.07 * SR); t_ = np.arange(k) / SR; f *= r_.uniform(.94, 1.06); body *= r_.uniform(.95, 1.05); y = .5 * np.sin(2 * np.pi * f * t_) * env(k, .0002, d) + .3 * np.sin(2 * np.pi * f * 1.47 * t_ + 1) * env(k, .0002, d * .7) + .9 * np.sin(2 * np.pi * body * t_) * env(k, .0004, bd) + .25 * r_.normal(0, 1, k) * env(k, .0001, .0009); put(b, y, t, db(lv), pan)
def snap(t, lv, pan=0., weight=0., b=C, body=420, ring=None):
    """A part locks: tick, wooden or metal knock, and low weight in dB relative to the knock when weight is not 0."""
    tick(t, lv - 5, pan, 4800, 1300, b); k = int(.35 * SR); t_ = np.arange(k) / SR; g = body * r_.uniform(.96, 1.04); y = np.sin(2 * np.pi * g * t_) * env(k, .0006, .022) + .5 * np.sin(2 * np.pi * g * 2.31 * t_) * env(k, .0004, .012) + .25 * np.sin(2 * np.pi * g * 4.2 * t_) * env(k, .0003, .007); put(b, y, t, db(lv), pan)
    if weight: f = 88 * np.exp(-t_ / .05) + 58; put(b, np.sin(2 * np.pi * np.cumsum(f) / SR) * env(k, .002, .075), t, db(lv + weight - 3), pan * .4)
    if ring: ping(t, lv - 12, ring, pan, .35, b)
def ping(t, lv, m, pan=0., T60=.8, b=H, hard=.3):
    """Small tuned glass or metal bar."""
    f = hz(n(m) if isinstance(m, str) else m); k = int(T60 * 1.1 * SR); t_ = np.arange(k) / SR; y = sum(a * np.exp(-6.9 * t_ / (T60 * q_)) * np.sin(2 * np.pi * f * r * t_ + r) for r, a, q_ in ((1, 1, 1), (2.76, hard, .35), (5.4, hard * .5, .15)) if f * r < 15000); put(b, y * np.minimum(1, t_ / .0008) * np.clip((k - np.arange(k)) / (.05 * SR), 0, 1), t, db(lv), pan)
def air(t0, t1, fc, wid, lv, pan=0., b=C, seed=0, tilt=0.):
    """Moving band of noise. fc in Hz, wid in octaves, lv in dB and pan are lists spread over the time."""
    q_ = np.random.default_rng(seed + int(t0 * 100)); W, Hp = 1024, 256; k = int((t1 - t0) * SR) + W; m = k // Hp + 5; x = q_.normal(0, 1, (m + 4) * Hp + W); idx = np.arange(W)[None] + Hp * np.arange(m)[:, None]; X = np.fft.rfft(x[idx] * np.hanning(W), axis=1); f = np.fft.rfftfreq(W, 1 / SR); u = np.linspace(0, 1, m); cur = lambda v: np.interp(u, np.linspace(0, 1, len(np.atleast_1d(v))), np.atleast_1d(np.asarray(v, float)))
    c = np.exp(cur(np.log(np.atleast_1d(np.asarray(fc, float))))); G = np.exp(-.5 * (np.log2(np.maximum(f, 20)[None] / c[:, None]) / (cur(wid)[:, None] / 2)) ** 2); G /= np.sqrt((G ** 2).sum(1, keepdims=True) / len(f)) ; Y = np.fft.irfft(X * G, W, axis=1) * np.hanning(W); y = np.zeros(m * Hp + W); np.add.at(y, idx, Y); y = y[W // 2:W // 2 + m * Hp] / 1.5; g = db(np.interp(np.arange(len(y)) / Hp, np.arange(m), cur(lv))); e = np.minimum(1, np.minimum(np.arange(len(y)), len(y) - np.arange(len(y))) / (.004 * SR)); y = y * g * e
    p = np.interp(np.arange(len(y)) / Hp, np.arange(m), cur(pan)); a = (np.clip(p, -1, 1) + 1) * np.pi / 4; put(b, np.stack([y * np.cos(a), y * np.sin(a)], 1) * 1. , t0, 1 / np.sqrt(2) * 1.4, 0)
def cue(t, name): CUES.append((round(float(t), 4), name)); return t
Q = lambda s: at(*s)
tree = lambda z=2.5: L.TREE + np.array([0, 0, z])
# ---- 0. the movement runs all the time: 8 small steps a second, as the gears in the picture. 360 ticks fit the film, so the loop holds
lev = lambda t: float(np.interp(t, [0, T['pull'], T['trunk1'], 8, 9.5, 11.3, 12.5, 18.5, 19.5, 24, 25, 31, 32, 33, 34.6, 34.7, T['high'] - .3, T['plaque0'] + .2, T['plaque1'] + .35, 43, 45], [-35, -33, -36, -40, -54, -54, -46, -52, -40, -40, -54, -54, -36, -36, -46, -60, -56, -37, -35, -36, -35]))
for k in range(360): t = k / 8; tick(t, lev(t) + (0 if k % 2 == 0 else -3.5) + r_.uniform(-.8, .8), .12 * (-1) ** k, 6300 if k % 2 == 0 else 5500, 1150 if k % 2 == 0 else 980)
# ---- 1. winding key, petals, glass
for t0, k_, v in ((.20, 7, -27), (.90, 8, -26), (2.20, 6, -30)):
    for i in range(k_): u = i / k_; tick(cue(t0 + .068 * i + .012 * u, 'key') if i == 0 else t0 + .068 * i + .012 * u, v + 2.5 * np.sin(np.pi * (u + .1)), -.35, 3900, 620 + 25 * i, bd=.010)
    air(t0, t0 + .068 * k_ + .05, (900, 1300), 1.2, (-58, -46, -58), -.35)
qr = np.random.default_rng(9)
for i, t in enumerate((.10, .42, .80, 1.16)): ping(t, -38 - (i % 3), ('G6', 'D7', 'Bb6', 'G7')[i], .5 * (-1) ** i, .9, H, .15); air(t - .05, t + .30, (2300, 3600), .9, (-66, -52, -66), .4 * (-1) ** i, H)
for k, ring_ in enumerate(PETALS):      # the petals reach their place ring by ring, the inner ring first
    for i, t in enumerate(ring_): tick(t, -37 - (i % 3), .6 * np.cos(2 * np.pi * (i + .5 * (k % 2)) / len(ring_)), 5600 - 500 * k, 1250 + 160 * k)
    ping(cue(float(np.mean(ring_)), f'petal ring {3 - k}'), -36, ('Bb6', 'F6', 'D7')[k], (.4, -.4, .1)[k], .9, H, .15)
air(.0, T['pull'], (1700, 2900, 2300), .9, (-66, -53, -54, -68), (-.3, .3, 0), H, 3)
air(0., 3.9, (5200, 7000, 5600, 4200), 1.0, (-70, -53, -54, -58, -72), (-.4, .4, -.4, .3, 0), H, 4)      # snow swirls in the bauble until 3.9 s
for i in range(30): u = qr.uniform() ** 1.5; ping(.08 + 3.7 * u, -42 - 6 * u + qr.uniform(-2, 2), n(('D7', 'G7', 'Bb7', 'F7', 'D7', 'G7')[i % 6]), qr.uniform(-.6, .6), .35, H, .1)
for t0, m, v in ((.02, 'D6', -43), (1.2, 'G6', -45), (43.4, 'G6', -44), (44.1, 'D6', -43)): glass(H, m, t0, t0 + 1.2, v, .3, .4, .9)
# ---- 2. the tree: pull back, trunk, tiers, candles, rail, star
air(T['pull'] - .1, T['pull'] + 1.4, (260, 620, 300), 1.6, (-60, -33, -36, -60), (-.2, .3), H)
for i, t in enumerate(trunk_stages()): snap(cue(t, 'trunk stage'), -21, .05, 3, C, 330 + 30 * i)
for i in range(26): t = T['trunk0'] + .35 + (T['trunk1'] - T['trunk0'] - .4) * i / 26; tick(t, -36 + 3 * np.sin(np.pi * i / 26), .1, 4300, 760 + 14 * i)
TN = ('G4', 'Bb4', 'D5', 'F5', 'G5', 'Bb5', 'D6', 'F6', 'G6', 'Bb6', 'D7'); ARR = tier_arrivals()
for i_, t in enumerate(ARR):
    i = i_ * 8 / max(len(ARR) - 1, 1); sd = (-1) ** i_
    nt = int(14 - .8 * i); snap(cue(t, f'tier {i_ + 1}'), -17.5 - .35 * i, .18 * sd, 2 if i_ == 0 else -6 if i_ % 4 == 0 else 0, C, 300 + 40 * i, None); ping(t + .003, -29, TN[int(round(i_ * (len(TN) - 1) / max(len(ARR) - 1, 1)))], .3 * sd, .7)
    for j_ in range(0, nt, 2): tick(t + .02 + .10 * j_ / nt, -31 - .4 * i, .6 * np.sin(j_ * 2.4), 5200 + 120 * i, 900 + 90 * i)      # ribs of the umbrella
    for j_ in range(0, nt, 3): tick(t - .10 + home(0, .62) + .035 * j_ / nt, -33 - .4 * i, .6 * np.sin(j_ * 1.7), 6100, 1300 + 80 * i)
    air(t - .08, t + .32, (700 + 120 * i, 1700 + 200 * i), 1.3, (-60, -40, -62), .2 * sd)
for i in range(18):
    t = T['candles0'] + (T['candles1'] - T['candles0']) * (i + .5) / 18; p = .55 * np.sin(i * 2.1); air(t, t + .16, (1500, 520), 1.3, (-29, -36, -56), p); ping(t + .004, -28, n(('G5', 'D6', 'Bb5', 'G6', 'D6', 'Bb6')[i % 6]) + (12 if i > 11 else 0), p, .6)
    if i % 6 == 0: cue(t, 'candle')
for i in range(26): t = 6.75 + (8.0 - 6.75) * i / 26 + .24; tick(t, -37, .5 * np.sin(i * .8), 5800, 1100 + 20 * i)
cue(T['star'], 'star'); hit(H, 'marktree', r'fastAsc1', T['star'] - .02, -22, .1, 1.0, 2.6, 1.6); snap(T['star'], -16, 0, 4, C, 520)
for i, (m, v) in enumerate((('G6', -25), ('Bb6', -26), ('D7', -28), ('G7', -31), ('Eb7', -30))): ping(T['star'] + .004 + .031 * i, v + 5, m, .5 * (-1) ** i, 1.9, H, .2)
air(T['star'] - .5, T['star'] + .9, (500, 2600, 1300, 700), 1.8, (-64, -33, -40, -64), 0, H)
for i in range(9): t = T['star'] + .25 + .13 * i; ping(t, -36 - i * .6, ('D7', 'G7', 'Bb7', 'F7', 'D7', 'G7', 'Bb6', 'D7', 'G7')[i], r_.uniform(-.7, .7), .7, H, .1)
# ---- 3. the bauble rolls. Loudness, pitch and place follow its speed and position in layout.py
def ball_path():
    f = np.arange(int(T['drop'] * 24), int(35 * 24)); P = np.array([L.bauble(k) for k in f]); v = np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1)] * 24; return f / 24, P, v
bt, bp, bv = ball_path()
def roll(t0, t1, base, lv, glassy, name):
    i = (bt >= t0) & (bt <= t1); v = np.convolve(np.pad(bv[i], 2, 'edge'), np.ones(5) / 5, 'valid'); d = np.array([np.linalg.norm(p - CAM[min(int(t * 24), 1079), :3]) for t, p in zip(bt[i], bp[i])]); near = np.clip(20 * np.log10(9 / np.maximum(d, 3)), -14, 6); g = lv + 9 * np.log2(np.clip(v, .3, 14) / 7) + near; pn = [pan_of(p, t) for t, p in zip(bt[i], bp[i])]
    air(t0, t1, base * (np.clip(v, 1, 16) / 7) ** .45, .9, g, pn, C, 1); air(t0, t1, glassy * (np.clip(v, 1, 16) / 7) ** .25, .5, g - 10, pn, C, 2); air(t0, t1, 150, 1.0, g - 3, pn, C, 3)
    q_ = np.interp(np.arange(t0, t1, .001), bt[i], np.cumsum(v) / 24); turn = np.floor(q_ / (2 * np.pi * L.RB) * 2); w = np.nonzero(np.diff(turn))[0] * .001 + t0      # the cap of the bauble touches twice a turn
    for k, t in enumerate(w): tick(t, float(np.interp(t, bt[i], g)) + 3 - 2.5 * (k % 2), float(np.interp(t, bt[i], pn)), 3600, 1450, d=.002)
snap(cue(T['drop'], 'drop'), -17, 0, 0, C, 1150); land = T['drop'] + .12 * (T['spiral1'] - T['drop']); ping(land, -20, 'D7', 0, .35, C, .5); snap(land, -25, 0, 2, C, 700)
roll(land, T['spiral1'], 900, -27, 2150, 'garland'); roll(T['spiral1'], T['road1_end'], 620, -28, 1900, 'road'); snap(cue(T['spiral1'], 'off the garland'), -23, 0, 3, C, 520)
roll(T['road1_end'], T['lake_leave'], 480, -34, 2350, 'ice'); roll(T['lake_leave'], T['train0'], 620, -31, 1900, 'road'); roll(T['train1'], 32.5, 520, -35, 1500, 'road')
# ---- 4. whips: air follows the speed of the camera
cv = np.linalg.norm(np.diff(CAM[:, :3], axis=0), axis=1) * 24; cv = np.convolve(np.pad(np.minimum(cv, 60), 6, 'edge'), np.hanning(13) / 6, 'valid')
def whip(t0, t1, lv, k=6, hi=1.):
    i = np.arange(int(t0 * 24), int(t1 * 24)); v = cv[np.minimum(i, len(cv) - 1)] / cv[np.minimum(i, len(cv) - 1)].max(); w = np.sin(np.pi * np.linspace(0, 1, len(i))) ** .7; g = lv + 20 * np.log10(np.maximum(v * w, 1e-3)); air(t0, t1, 260 + 900 * hi * v, 1.7, g, np.linspace(-.6, .6, 5), H, 4); air(t0, t1, 1200 + 2200 * hi * v, 1.2, g - 11, np.linspace(-.8, .8, 5), H, 5)
whip(9.3, 11.35, -20); whip(16.9, 19.3, -22, hi=.8); whip(24.3, 25.6, -28); whip(30.6, 31.9, -28)
# ---- 5. the lake: cracks in the ice, glass, iris, palace, skates
def crack(t, lv, pan, deep=1.):
    k = int(.5 * SR); t_ = np.arange(k) / SR; f = 130 * deep + 1500 * np.exp(-t_ / .014); put(H, np.sin(2 * np.pi * np.cumsum(f) / SR) * env(k, .001, .07) * .55, t, db(lv), pan); tt = 0.
    for i in range(9): tick(t + tt, lv - 6 - i * 1.6, pan + .06 * i * (1 if pan < 0 else -1), 3300 + 260 * i, 1500 + 130 * i, H, .0022, .004); tt += r_.exponential(.013) + .003
for t, v, p in ((11.28, -11, -.3), (11.62, -18, .5), (12.35, -26, -.6), (T['palace0'] - .1, -20, .15)): crack(cue(t, 'ice crack') if v > -17 or v == -20 else t, v, p, r_.uniform(.8, 1.2))
GL = ('D6', 'G5', 'Bb6', 'D6', 'Eb6', 'G6')
for k in range(6):
    ts = T['flake0'] + .085 * k; t = home(ts, ts + 1.0); a = np.radians(-90 + 60 * k); p = pan_of(L.LAKE + 2 * np.array([np.cos(a), np.sin(a), .1]), t); snap(cue(t, f'flake arm {k + 1}'), -24, p, 0, C, 900); ping(t, -24, GL[k], p, 1.3, H, .25)
    for b_ in range(3): u = ts + .52 + .13 * b_; ping(home(u, u + .55), -36, n(GL[(k + b_) % 6]) + 12 * (b_ == 2) - 0, p * 1.2, .6, H, .2); tick(home(u + .26, u + .66), -33, p, 6000, 1900)
    u = T['flake0'] + .5 + .07 * k; ping(home(u, u + .85) + .01, -34, n(GL[5 - k]), -p, .8, H, .15)
air(T['palace0'] - .12, T['palace0'] + .3, (900, 2400), 1.1, (-52, -31, -50), (-.2, .2), H); snap(cue(T['palace0'] + .22, 'iris open'), -23, 0, 4, C, 380)
for i, t in enumerate(PALACE): snap(cue(t, f'palace {i + 1}') if i in (0, 2, 4, 7) else t, -20.5 - .3 * i, .12 * (-1) ** i, 3 if i in (0, 2, 4) else 0, C, 420 + 45 * i); ping(t, -26 - .4 * i, ('G5', 'Bb5', 'D6', 'G6', 'Bb6', 'D7', 'F7', 'G7')[i], .25 * (-1) ** i, 1.3, H, .25)
air(T['palace0'] + .1, T['palace1'], (240, 420, 760), 1.0, (-54, -36, -38, -58), 0, H); hit(H, 'marktree', r'slowAsc1', T['palace1'] - .15, -36, .2, 1.05, 2.2, 1.4, a=2.6)
for i in range(6):
    R_, d, ph = ((4.1, 1, -61), (4.1, 1, 40), (4.1, 1, 150), (5.2, -1, 108), (5.2, -1, -172), (5.2, -1, -75))[i]; w = .50 if R_ < 4.5 else .30; a0 = -74 + ph - d * np.degrees(w * (340 / 24 - 13.))
    for t0 in SKATE[i]:
        pp = []
        for t in np.linspace(t0, t0 + .85, 5): a = np.radians(a0) + d * w * (t - 13.); pp.append(pan_of(L.LAKE + np.array([R_ * np.cos(a), R_ * np.sin(a), 0]), t))
        air(t0, t0 + .85, (1500, 2300, 1800, 1200), .9, (-64, -39 - (i % 3), -44, -66), pp, C, 6 + i); tick(t0 + .02, -37, pp[0], 5200, 1700)
# ---- 6. the workshop: panels, windows, hammers, belt
for i, (t0, d) in enumerate(PANELS): k = i % 3; t = t0 + d; x = (-5.3, -2.9, 0, 2.9, 5.3)[i // 3]; snap(cue(t, f'panel {i // 3 + 1}.{k + 1}') if k == 1 else t, (-17, -16.5, -19)[k], pan_of(L.SHOP + np.array([x, 0, 1.5]), t), (2, 4, 0)[k], C, (250, 210, 330)[k])
for i, t in enumerate(MIDDLE): snap(cue(t, 'workshop floor') if i == 0 else t, (-17, -20, -23, -21, -21)[min(i, 4)], (0, 0, 0, -.2, .2)[min(i, 4)], (6, 3, 0, 1, 1)[min(i, 4)], C, (190, 260, 420, 330, 350)[min(i, 4)])
for i, t in enumerate(WINDOWS): p = .7 * np.sin(i * 2.3); tick(cue(t, 'window') if i % 4 == 0 else t, -18, p, 4700, 1050); tick(t + .12, -27, p, 5400, 1500); ping(t + .002, -26, ('D5', 'G5', 'A5', 'Bb5', 'D6', 'F6', 'G6')[i % 7], p, .5)
for t in ROOMS: snap(t, -25, 0, 2, C, 480)
hb = [(b, p) for b in range(2, 6) for p in ((0, 1, 2, 2.5) if b % 2 else (0, 1, 1.5, 2))]
for i, (b, p) in enumerate(hb):      # hammers on the beat of the music
    t = at('shop', b, p); q_ = .45 * (-1) ** i; a = -20 if p == 0 else -23 if p in (1, 2) else -27; hit(C, 'anvil', r'Hit3_v1', t - .002, a - 1, q_, .92 if p == 0 else 1.12, .5, .3, rr=0); hit(C, 'woodblock', r'pp', t - .002, a - 4, q_, .6 if p == 0 else .72, .25, .1, rr=i); tick(cue(t, 'hammer') if p == 0 else t, a - 6, q_, 5000, 700)
air(21.2, T['train0'], (320, 380), .8, (-60, -42, -42, -56), .2)
for k in range(int((T['train0'] - 21.3) / .25)): tick(21.25 + k * .25, -34, .25, 4200, 640)
# ---- 7. the mail train: whistle, chuffs in eighths, arches just ahead of the engine, rails
def whistle(t0, d, lv, pan):
    k = int((d + .25) * SR); t_ = np.arange(k) / SR; sl = 2 ** ((-110 * np.exp(-t_ / .05) - 90 * np.clip((t_ - d) / .2, 0, 1)) / 1200); e = np.clip(t_ / .045, 0, 1) * np.clip((d + .2 - t_) / .2, 0, 1) ** 1.5 * (1 + .07 * np.sin(2 * np.pi * 6.1 * t_)); y = 0
    for m, a in (('D5', .8), ('G5', 1.), ('Bb5', .75)): ph = 2 * np.pi * np.cumsum(hz(n(m)) * sl) / SR; y = y + a * (np.sin(ph) + .22 * np.sin(2 * ph + .4) + .07 * np.sin(3 * ph))
    put(H, y * e, t0, db(lv), pan); air(t0, t0 + d + .1, (1500, 1900), 1.2, (lv - 20, lv - 14, lv - 26), pan, H)
whistle(cue(at('train', 0, 1), 'whistle'), at('train', 1, .5) - at('train', 0, 1), -25, .2); whistle(at('train', 6, 0), .20, -28, -.2); whistle(at('train', 6, 1), .42, -27, -.2)
trainp = lambda t: pan_of(L.train_at(t * 24), t)
def near(P, t, ref, lo, hi): e = CAM[min(int(t * 24), L.NF - 1), :3]; return float(np.clip(20 * np.log10(ref / np.linalg.norm(np.asarray(P, float) - e)), lo, hi))      # louder when the lens is close
wheels = lambda t: near(L.train_at(t * 24, 1.3), t, 4.6, -3, 5)
close = lambda t: float(np.interp(t, [25.7, 26.1, 27.5, 27.85], [0, 1, 1, 0])); beside = lambda t: float(np.interp(t, [27.7, 27.9, 30., 30.3], [0, 1, 1, 0]))      # the lens is at the driving wheels, then beside the arches
for b in range(7):
    for i, p in enumerate(np.arange(0, 3, .5)):
        t = at('train', b, p); a = (-16 if i == 0 else -18.5 if i % 2 == 0 else -22.5) + (0 if b else -3 + i * .5) + (1.2 * wheels(t) if close(t) else 0) - 2.5 * beside(t); pn = trainp(t) * .6; cue(t, 'chuff') if i == 0 else 0; air(t - .004, t + (.15 if i % 2 == 0 else .10), (1150 if i % 2 == 0 else 900, 420), 1.6, (a, a - 5, a - 14, a - 32), pn, C, i); k = int(.12 * SR); put(C, np.sin(2 * np.pi * 74 * np.arange(k) / SR) * env(k, .004, .03), t, db(a - 1), 0)
        tick(t + .02, -33, pn, 4300, 820)
        c_ = close(t + .08)
        if c_ > .1:      # beside the driving wheels: hiss of the cylinder, and the rods knock between the chuffs
            air(t, t + .13, (4200, 2600), 1.1, (a - 7, a - 12, a - 30), pn, C, 40 + i); u = at('train', b, p + .25); g = -14.5 + wheels(u) + 14 * np.log10(c_) - (2 if i % 2 else 0); tick(cue(u, 'rod') if i % 2 == 0 else u, g, pn - .15, 2700, 690, bd=.017); tick(u + .038, g - 7, pn + .15, 3400, 930, bd=.010); ping(u, g - 13, 'D6' if i % 2 else 'G5', pn, .16, C, .8); air(u - .06, u + .05, (1500, 2300), .8, (g - 24, g - 9, g - 24), pn, C, 60 + i)
for i, (tb, t) in enumerate(ARCH):      # the pier stands, then the roadway falls into place
    q_ = L.RAIL.at(4.6 + (L.RAIL.len - 4.6) * (i + .3) / len(ARCH)); p = pan_of(np.append(q_, 1.), t); u = beside(t); w_ = u * (4.5 + 1.8 * max(t - 28.4, 0)); snap(tb, -25 + 2 * u, p, 7, C, 150 + 8 * (i % 3)); snap(cue(t, f'arch {i + 1}'), -14.5 + w_, p, 5 - .6 * w_, C, 235 + 12 * (i % 4)); tick(t, -19 + 3 * u + w_, p, 4600, 1500 + 70 * (i % 4), d=.0045); tick(t + .075, -27, p, 4300, 900); tick(t + .11, -31, p, 6000, 1500); air(t - .26, t, (300, 900), 1.2, (-60, -38), p)
for k in range(12): t = T['train0'] + .35 + k * .52; tick(t, -26, trainp(t), 3000, 480, bd=.012); tick(t + .075, -28, trainp(t), 3000, 430, bd=.012)
ping(cue(T['train0'] + .66, 'bauble in the cup'), -24, 'E7', trainp(25.4), .4, C, .5); snap(T['train0'] + .66, -24, 0, 0, C, 800)
# ---- 8. the tower, the hammers of the bell, the ramp, the launch
air(T['tower0'], S['strike'][0] - .1, (110, 160, 240), 1.2, (-50, -27, -30, -52), 0, C)
for i in range(30): t = T['tower0'] + .15 + 1.75 * i / 30; tick(t, -29, .2, 3700, 560 + 17 * i, bd=.010)
for i, t in enumerate(STAGES): snap(cue(t, f'tower stage {i + 1}'), (-11, -11, -11.5, -12, -12, -12)[i], .1 * (-1) ** i, (7, 7, 6, 5, 2, 0)[i], C, (170, 195, 220, 260, 340, 420)[i]); ping(t, -30, ('D5', 'E5', 'F#5', 'G5', 'A5', 'Bb5')[i], .2 * (-1) ** i, .6)
for i, t in enumerate(STRIKES): cue(t, f'strike {i + 1}'); tick(t, -14, .15 * (-1) ** i, 4200, 640, bd=.012); tick(t - .055, -34, .15, 5200, 900)
for i in range(7): t0 = T['ramp0'] + .09 * i; snap(t0 + .60, -23, .35, 3, C, 260 + 25 * i)
snap(T['ramp1'] - .1, -19, .3, 6, C, 180); L_ = T['launch']
snap(cue(L_, 'launch'), -11, 0, 5, C, 150); 
k = int(.9 * SR); t_ = np.arange(k) / SR; put(C, np.sin(2 * np.pi * np.cumsum(46 + 60 * np.exp(-t_ / .06)) / SR) * env(k, .003, .20), L_, db(-14), 0)
air(L_ - .02, T['takeoff'] + .05, (260, 700, 2400), 1.5, (-34, -23, -14), (.2, -.1), H); air(T['takeoff'], T['takeoff'] + 1.3, (2400, 1100, 500), 1.7, (-14, -20, -30, -52), (-.1, -.5), H); snap(cue(T['takeoff'], 'takeoff'), -15, -.1, 6, C, 230)
# the sleigh flies close beside the lens: loudness and place follow its distance and direction
ts = np.arange(L_, 39.3, 1 / 24); SP = [L.sleigh(t * 24)[0] + np.array([0, 0, .5]) for t in ts]; sv = np.array([np.linalg.norm(L.sleigh(t * 24 + .5)[0] - L.sleigh(t * 24 - .5)[0]) * 24 for t in ts]); sn = np.array([near(P, t, 4.3, -20, 1.5) for P, t in zip(SP, ts)]); sp_ = np.array([pan_of(P, t) for P, t in zip(SP, ts)]); sn = np.convolve(np.pad(sn, 2, 'edge'), np.ones(5) / 5, 'valid'); sp_ = np.convolve(np.pad(sp_, 2, 'edge'), np.ones(5) / 5, 'valid')
G_ = lambda t: float(np.interp(t, ts, sn)); P_ = lambda t: float(np.interp(t, ts, sp_)); up_ = lambda a, b: (ts >= a) & (ts <= b); TO, CL = T['takeoff'], 38.2      # takeoff, start of the climb
for b in range(5):
    for i, p in enumerate(np.arange(0, 3, .25)):      # harness bells in sixteenths
        t = at('launch', b, p); g = G_(t)
        if t < 39.1 and g > -17: hit(C, 'sleigh', r'Hit_rr', t, -15.5 + g - (0 if i % 4 == 0 else 2.5 if i % 2 == 0 else 6), P_(t) + .12 * (-1) ** i, (1.06, 1.14, 1.10)[i % 3], .55, .35, rr=i); cue(t, 'bells') if i == 0 and 0 < b < 4 else 0
for k in range(9):      # a light gallop, one stride on two beats: hind hooves, then front hooves
    for i, o in enumerate((0, .25, 1, 1.25)):
        t = at('launch', 0, 2 * k + o); g = G_(t); land = t < TO
        if t < 38.6: snap(t, (-17 if land else -18.5) + .8 * g - (3 if i % 2 else 0), P_(t) + (-.08, .08, -.12, .12)[i], 3 if land else -2, C, (330, 370, 440, 480)[i] * (1 if land else 1.12)); tick(t, -22 + .8 * g - (3 if i % 2 else 0), P_(t), 3300, 1500 + 90 * i, d=.005); cue(t, 'hoof') if i == 2 and 0 < k < 5 else 0
j_ = up_(L_, TO); air(L_, TO, (2600, 4300), .8, (-44, -30, -25, -24, -40), P_(L_ + .5), C, 21); air(L_, TO + .05, (90, 150), 1.1, (-32, -22, -18, -40), 0, C, 22)      # runners on the ramp
j_ = up_(TO - .1, 38.75); f_ = sv[j_] / 11; w_ = 1.6 * np.sin(2 * np.pi * 1.3 * ts[j_]) + 1.2 * np.sin(2 * np.pi * 2.1 * ts[j_] + 1); fade = np.interp(ts[j_], [TO - .1, TO + .15, 38.3, 38.75], [-14, 0, 0, -10])
air(TO - .1, 38.75, 480 * f_ ** .7, 1.5, -21.5 + 1.2 * sn[j_] + 7 * np.log2(np.maximum(f_, .3)) + w_ + fade, sp_[j_] * .8, C, 23); air(TO - .1, 38.75, 2700 * f_ ** .4, .9, -31 + 1.2 * sn[j_] + 7 * np.log2(np.maximum(f_, .3)) - w_ + fade, sp_[j_], C, 24); air(TO - .1, 38.75, 1750 * f_ ** .3, .25, -35 + 1.4 * sn[j_] + w_ + fade, sp_[j_], C, 25)      # wind, hiss, and the thin song of the runners
e_ = T['high']; air(CL - .1, e_ + .12, (230, 350, 580, 1000, 1750, 1500), 1.6, (-48, -34, -24.5, -16.5, -10, -38), (-.2, .2, 0), H, 26); air(CL, e_ + .05, (520, 900, 1800, 4200, 7000), .9, (-54, -41, -31, -26, -46), (.3, -.3, 0), H, 27); air(CL, e_, (90, 130, 210), 1.1, (-44, -30, -24, -44), 0, C, 28)      # the steep climb
# ---- 9. the map closes: rim gears, eight heavy leaves, letters, and the flower opens in the middle
air(RIM0, RIM1 + .05, (70, 105, 150), 1.1, (-48, -30, -26, -46), 0, C, 31)      # the gold rim rises round the map
for i, t in enumerate(np.arange(RIM0 + .12, RIM1 - .1, .125)): tick(t, -31, .7 * (-1) ** i, 2900, 420 + 14 * i, bd=.016)
snap(cue(RIM1 - .06, 'rim locks'), -15, 0, 7, C, 155)
for i, t in enumerate(np.arange(RIM1 + .19, T['plaque1'], .25)): tick(t, -30, .7 * (-1) ** i, 2900, 420, bd=.016)
air(T['plaque0'], T['plaque1'] - .2, (190, 330, 520), 1.3, (-50, -25, -24, -46), 0, C); air(T['plaque0'] + .1, T['plaque1'] - .15, (1300, 2100), .9, (-58, -40, -38, -58), (-.5, .5), H)
snap(T['plaque0'], -21, 0, 5, C, 240)
for i, t in enumerate(LEAVES): snap(cue(t, f'plaque leaf {i + 1}') if i in (0, 7) else t, -17, .7 * np.cos(np.pi * (i + .5) / 4), 6, C, 200 + 14 * i)
snap(cue(T['plaque1'], 'plaque locks'), -9.5, 0, 5, C, 135); hit(C, 'anvil', r'Hit3_v3', T['plaque1'] - .002, -27, 0, .42, .8, .5)
k_ = 0
for t, x, line in LETTERS:      # each letter clicks at its own time, the long word also rings
    p = .7 * x
    if line: snap(cue(t, f'letter {k_ + 1}'), -17 + .3 * k_, p, 0, C, 520 + 20 * k_); ping(t, -26, ('F5', 'Bb5', 'D6', 'F6', 'Bb5', 'D6', 'F6', 'Bb6', 'D7')[k_], p, .8); k_ += 1
    else: snap(t, -22, p, 0, C, 400)
air(T['iris0'], T['iris1'], (420, 900, 1500), 1.2, (-54, -34, -37, -58), (-.2, .2), C); snap(cue(T['iris0'], 'flower iris'), -23, 0, 3, C, 310); snap(T['iris0'] + .5, -27, .1, 0, C, 520); air(43.0, 44.4, (420, 260), 1.6, (-58, -37, -58), 0, H)
def render():
    small = room(.38, .004, .35, 7500, 9, .9); hall = room(2.3, .02, 1., 6000, 11); tone = hp(32, 3) * bell_eq(3300, -3.5, .7) * lp(13500, 2); c = shape(C, tone); h = shape(H, hp(90) * bell_eq(3300, -3, .7) * lp(12500, 2)); s1 = S['strike'][1]
    wet = irfft(rfft(c) * small * float(db(-11)) + rfft(c) * hall * float(db(-22)) + rfft(h) * hall * float(db(-7))).astype(np.float32); ride = curve([(0, 13), (T['pull'] - .1, 12), (T['trunk0'] - .4, 9.5), (7.6, 8.5), (T['star'], 1), (9.2, 0), (9.6, -1), (11.1, 0), (11.5, 8), (16.6, 8), (17.2, 2), (19.1, 2), (19.3, 3.5), (24.6, 4), (30.9, 4), (31.2, 1.5), (33., 1.5), (33.3, 5), (34.6, 5), (L_ - .01, 5), (L_, 6.5), (T['takeoff'], 7), (T['takeoff'] + .3, 8), (38., 8), (T['high'], 7), (T['high'] + .3, 5), (T['plaque1'] - .2, 5), (T['plaque1'] + .3, 9), (41.9, 9), (T['iris0'] - .1, 8), (43.6, 12), (45, 13)])
    return (c + h * .8 + wet) * ride[:, None] * curve([(s1 + .03, 0), (s1 + .12, -14), (L_ - .05, -26), (L_ - .004, -26), (L_, 0)])[:, None]
if __name__ == '__main__':
    x = render(); np.save(os.path.join(kit.ROOT, 'work', 'audio', 'sfx.npy'), x); json.dump(CUES, open(os.path.join(kit.ROOT, 'work', 'audio', 'cues.json'), 'w')); print('sfx peak', abs(x).max(), len(CUES), 'cues')
