"""Sound design. Real recordings placed on the cues, plus synthesised machines, light and air. Same CUES dict as the music."""
import numpy as np
from engine import *
from scipy import ndimage
from pathlib import Path
FX = ['cymbals', 'impact', 'light', 'machine', 'water', 'air', 'people']
def nz(R, n, ch=2): return R.normal(size=(n, ch)).astype(np.float32)
def bell_env(n, up, shape_in=2.2, shape_out=1.6):
    """Rises to 1 at fraction `up`, then falls to 0."""
    u = np.linspace(0, 1, n); return np.where(u < up, (u / up) ** shape_in, ((1 - u) / (1 - up)) ** shape_out)
def whoosh(R, t, t_in, t_out, f, p, g, low=.6, slope=2.2):
    """Air moving past: band of noise whose centre follows f = (start, peak, end) and whose place follows p. Loudest exactly at t."""
    n = int((t_in + t_out) * SR); up = t_in / (t_in + t_out); u = np.linspace(0, 1, n); fc = np.exp(np.interp(u, [0, up, 1], np.log(f))); e = bell_env(n, up, slope); x = sweep_filter(nz(R, n), fc, 'bp') * 1.6 + sweep_filter(nz(R, n), fc * .35, 'lp') * low
    return pan(fade(x * (e * g * .30)[:, None], .01, .02), np.interp(u, [0, up, 1], p), .8), t - t_in
def loop(x, n):
    """Repeat a steady recording with crossfades."""
    if len(x) >= n: return x[:n]
    xf = min(SR // 2, len(x) // 4); f = np.sqrt(np.linspace(0, 1, xf, dtype=np.float32))[:, None]; y = x.copy()
    while len(y) < n: y[-xf:] = y[-xf:] * f[::-1] + x[:xf] * f; y = np.concatenate([y, x[xf:]])
    return y[:n]
def wide(x, R, ms=11):
    """Turn a mono recording into a mono-safe stereo bed: the side signal is a delayed, filtered copy."""
    m = x.mean(1); k = int(ms * SR / 1000); s = np.concatenate([np.zeros(k, np.float32), m[:-k]]); s = hp(s, 250) * .55; return np.stack([m + s, m - s], 1).astype(np.float32)
def pas(x, r):                                         # change speed and pitch together
    return B.shift(x, r, int((len(x) - 4) / r))
def norm(x, lev=.1): return x * (lev / (np.sqrt((x ** 2).mean()) + 1e-9))
def effects(C, clip, T, LEAVES):
    bus = {k: buf() for k in FX}; im, li, ma, wa, ai, pe = (bus[k] for k in FX[1:]); R = rng(77); W = 'vsco/'; S = 'sfx/'
    def put(b, name, t, g, r=1.0, p=0., w=.8, a=0., d=None, lo=None, hi=None, f=(.002, .05), align=True):
        """Place a recording so that its attack falls on t."""
        x, on = clip(name, a, d); cut = max(0, int((on - .008) * SR)) if align else 0; x = x[cut:]; on -= cut / SR; y = pas(x, r) if r != 1 else x
        if hi: y = hp(y, hi)
        if lo: y = lp(y, lo)
        add(b, pan(fade(y, *f), p, w), t - (on / r if align else 0), g)
    L = C['lock']; s0 = L - 2.0; LK, LE, DP, HA, GT, PR, PE_, HO, RV, END = (C[k] for k in ('start', 'lake_end', 'drop', 'hall', 'gate', 'promenade', 'promenade_end', 'hoop', 'reveal', 'end')); CAM = np.load(Path(__file__).resolve().parents[2] / 'work' / 'cam.npy')
    v_ = np.linalg.norm(np.gradient(CAM[:, :3], axis=0), axis=1) * 120; speed = np.interp(tt, np.arange(len(v_)) / 120, v_)      # the camera's own speed in metres per second drives the wind
    # ==== the hanging tower comes down in the two seconds before the lock ====================================
    n = int((L - s0 + .9) * SR); tm = np.arange(n) / SR + s0 - .85; u = np.clip((tm - s0) / (L - s0), -.6, 1); f = 118 * 2 ** (-1.0 * np.clip(u, 0, 1) ** 1.3 - .0 * u); ph = np.cumsum(f) / SR * 2 * np.pi
    motor = sum(np.sin(k * ph + R.uniform(0, 6)) * a for k, a in ((1, 1), (2, .8), (3, .55), (4, .6), (5, .3), (6, .35), (8, .25), (11, .16), (12, .14))); motor *= 1 + .35 * np.sin(np.cumsum(f / 6) / SR * 2 * np.pi)
    e = np.interp(tm, [s0 - .85, s0, s0 + .9, L - .06, L], [0, .25, .60, 1.0, 0]); add(ma, pan(np.tanh(motor * .5) * e * .12, 0), s0 - .85)
    whine = np.sin(2 * np.pi * np.cumsum(940 * 2 ** (-.9 * np.clip(u, 0, 1)) * (1 + .004 * np.sin(2 * np.pi * 27 * tm))) / SR) * e * .010; add(ma, pan(whine, -.2), s0 - .85); add(ma, pan(np.roll(whine, 400) * .7, .3), s0 - .85)
    x, _ = clip('vcsl/Idiophones/Struck Idiophones/Brake Drum/BrakeDrum1_Bowed_rr2_Mid.wav', 0, 3.5); add(ma, pan(fade(pas(x, .32) [:int((L - s0 + .6) * SR)], .2, .25), .1), s0 - .55, .6)       # bowed steel, an octave and a half down: a hull under load
    t = s0 + .06; k = 0
    while t < L - .10: u = (t - s0) / (L - s0); put(ma, S + f'wood_{(406270, 406272, 406275, 406276)[k % 4]}.wav', t, .10 + .06 * u, r=.62, p=(-.35, .35)[k % 2], d=.25, hi=150); t += .080 + .060 * u; k += 1
    x = nz(R, int(.34 * SR)); add(ma, pan(fade(hp(x, 2500) * (np.linspace(0, 1, len(x)) ** 2)[:, None] * .035, .01, .015), 0), L - .34)
    # ==== LOCK =========================================================================================
    put(im, S + 'metal_406197.wav', L, .55, r=.80, d=2.4); put(im, S + 'metal_400866.wav', L, .42, r=.72, d=.65); put(im, S + 'metal_339369.wav', L, .28, r=.70, a=.30, d=2.4, f=(.002, .9))
    put(im, S + 'metal_434339.wav', L, .22, r=.42, d=1.6, p=.1); put(im, S + 'metal_430977.wav', L, .42, r=1.0, d=3.5, lo=2500)
    put(im, W + 'VSCO 1 Percussion/varMetal/Gong/gong_hit_fff.wav', L, .40, d=2.6, r=.94, w=1, f=(.002, 1.2)); put(im, W + 'Percussion/BrakeDrum1_Hammer_v3_Sum.wav', L, .30, r=.5, p=-.1); put(im, W + 'Percussion/Anvil_Hit1_v3_Sum.wav', L, .20, r=.60, p=.15)
    put(bus['cymbals'], W + 'VSCO 1 Percussion/varMetal/Cymbals/clash/crash_hit_fff_loose.wav', L, .30, d=3.5, w=1); put(im, W + 'VSCO 1 Percussion/drums/bass/bdrum_fff_1.wav', L, .85, d=2.5, w=.5)
    n = int(3.2 * SR); tm = np.arange(n) / SR; ring = np.zeros((n, 2)); D1 = 36.708       # struck steel tuned around D, each mode split in two so it beats
    for k, (q, a, dk) in enumerate([(2, 1, 2.6), (3, .55, 2.4), (4, .75, 2.2), (5.04, .3, 1.9), (6.02, .5, 1.7), (8.03, .5, 1.5), (10.1, .32, 1.2), (12.07, .36, 1.1), (16.1, .30, .9), (20.3, .2, .7), (24.2, .22, .6), (32.4, .16, .5), (43.1, .10, .35), (57.7, .07, .25)]):
        for c in (0, 1): ring[:, c] += a * np.sin(2 * np.pi * D1 * q * (1 + (.0022 if c else -.0022)) * tm + R.uniform(0, 6)) * np.exp(-tm / dk * 3.0)
    add(im, fade(np.tanh(ring * .5).astype(np.float32), .0015, .3) * .30, L)
    n = int(1.6 * SR); tm = np.arange(n) / SR; sub = np.sin(2 * np.pi * np.cumsum(36.7 + 46 * np.exp(-tm / .09)) / SR) * np.exp(-tm / .55); add(im, pan(fade(sub, .002, .1) * .42, 0), L)
    for dt, p, g, r in ((.17, -.5, .15, 1.0), (.33, .5, .11, 1.1)): put(im, S + 'metal_400866.wav', L + dt, g, r=r, p=p, d=.5, hi=90); put(im, S + 'metal_434339.wav', L + dt, g * .25, r=.7, p=p, a=2.2, d=.5)
    # ---- the light wave: a shimmer that spreads from the centre and passes at wave_pass
    WP = C['wave_pass']; q = {2, 4, 6, 8, 9, 11, 1}; notes = [m for m in range(74, 103) if m % 12 in q]; t = L + .10; k = 0
    while t < WP + 1.0:
        u = (t - L) / (WP - L); v = u ** 1.2 if u < 1 else max(0, 1 - (u - 1) * 2.0) ** 1.5; i = int(np.clip(len(notes) * (.15 + .7 * min(u, 1)) + R.normal(0, 4), 0, len(notes) - 1)); hit(li, 'glock' if R.random() < .45 else 'chime', notes[i], t, .9, .06 + .13 * v, p=float(np.clip(R.normal(0, .25 + .55 * min(u, 1)), -.95, .95)), maxlen=1.6, seed=k); t += .085 - .045 * min(u, 1) + R.uniform(0, .02); k += 1
    put(li, W + 'Percussion/BellTree_Stroke3_v1_Sum.wav', L + .06, .30, d=3.0, w=1, align=False); put(li, 'vcsl/Idiophones/Struck Idiophones/Mark Trees/Legacy/windchimes_fastAsc1.wav', L + .25, .34, d=4.0, w=1, align=False, f=(.2, .8))
    x, t = whoosh(R, WP, WP - L - .15, 1.1, (700, 5200, 420), (0, 0, 0), .50, low=.5, slope=3.0); e = np.clip((np.arange(len(x)) / SR + t - WP) / .25, 0, 1)[:, None]; m = x.mean(1, keepdims=True); x = m + (x - m) * (1 + .9 * e); add(ai, x.astype(np.float32), t)     # it widens and darkens once it is behind us
    n = int(1.3 * SR); u = np.linspace(0, 1, n); add(ai, pan(np.sin(2 * np.pi * np.cumsum(np.interp(u, [0, .55, 1], [46, 74, 38])) / SR) * bell_env(n, .55) * .10, 0), WP - .55 * 1.3)
    # ==== wind that follows the speed of the camera ==========================================================
    x, _ = clip(S + 'leaves_386667.wav', .1, 6.2); gust = nz(R, N); q = np.clip(speed / 85, .05, 1.35); indoor = curve([(-2, 1), (HA - .2, 1), (HA + .3, .45), (GT - .1, .5), (GT + .1, 1), (END, 1)]); hold = curve([(-2, 1), (DP - .18, 1), (DP - .12, .12), (DP - .02, .12), (DP + .08, 1.5), (DP + 1.2, 1.1), (RV - .18, 1), (RV - .12, .2), (RV - .02, .2), (RV + .08, 1.3), (RV + 1.0, 1), (END, 1)])
    wind = hp(sweep_filter(gust, 420 * 2 ** (1.3 * q * indoor), 'lp', slope=2.6), 130); slow = 1 + .35 * np.interp(np.arange(N), np.arange(0, N + 9600, 9600), rng(3).normal(size=len(np.arange(0, N + 9600, 9600)))); add(ai, wind * (np.clip(slow, .3, 2) * (.22 + .95 * q ** 1.2) * indoor * hold * .12)[:, None].astype(np.float32), -PRE)
    for t, d, f1, g in ((4.4, 1, 2300, .42), (5.6, 1, 2000, .36), (8.8, -1, 2100, .40), (17.0, -1, 1900, .34), (18.7, -1, 2100, .34), (24.0, 1, 1700, .36)): x, t = whoosh(R, t, .45, .60, (380, f1, 320), (.75 * d, 0, -.75 * d), g, low=.9); add(ai, x, t)      # when the view turns, the air slides the other way across the picture
    # ---- water everywhere it is seen
    def calm(x):
        """Hold back single sharp droplets: above 4 kHz nothing may stand more than 8 dB over its surroundings."""
        h_ = hp(x, 4000); q = (h_ ** 2).mean(1); fast = np.sqrt(ndimage.maximum_filter1d(ndimage.uniform_filter1d(q, 48), 240)) + 1e-7; slow = np.sqrt(ndimage.uniform_filter1d(q, SR // 4)) + 1e-7; g_ = ndimage.uniform_filter1d(np.minimum(1, 2.5 * slow / fast), 96); return (x - h_ * (1 - g_)[:, None]).astype(np.float32)
    def bed(name, env, g, lo=None, hi=None, r=1.0, a=.3, ms=11, p=None):
        x, _ = clip(S + name, a, None); x = calm(x); x = pas(x, r) if r != 1 else x; x = wide(loop(norm(x), N), R, ms); x = lp(x, lo) if lo else x; x = hp(x, hi) if hi else x; x = x * (curve(env) * g)[:, None].astype(np.float32); add(wa, x if p is None else pan(x, p, .9), -PRE)
    CA = C['canal']
    bed('waterfall_406065.wav', [(-1, .30), (DP - .1, .28), (DP + .3, .50), (HA - .4, .28), (HA + .3, .55), (GT - .1, .50), (GT + .2, .32), (15.0, .14), (17.0, .28), (21.0, .40), (23.0, .30), (RV, .20), (END, .16)], .34, lo=3800, hi=150, ms=17)
    bed('canal_411843.wav', [(CA - .8, 0), (CA, .75), (19.0, 1.0), (21.0, .75), (22.4, .15), (23.0, 0)], .50, hi=170, a=5.0, lo=8000)
    bed('waterfall_335992.wav', [(C['bridge_under'] - .1, 0), (C['bridge_under'] + .4, .9), (21.2, 1.0), (22.2, .5), (22.9, 0)], .27, hi=500, lo=9000, r=1.15)
    bed('canal_156969.wav', [(GT, 0), (PR, 1.0), (PE_ - .3, .9), (PE_ + .8, 0)], .20, hi=250, lo=7000, a=1.0, p=-.55)
    bed('trickle_53459.wav', [(HA - .1, 0), (HA + .5, 1.0), (GT - .5, .9), (GT + .1, 0)], .30, hi=300)
    bed('canal_215709.wav', [(-1, .85), (LE - .1, .8), (DP, .15), (DP + .1, 0), (11.6, 0), (12.8, .55), (GT + .3, .30), (15.0, 0)], .22, lo=7000, hi=250)
    x, _ = clip(S + 'waterfall_335992.wav', .3, 5.0); FP = C['fall_pass']; n = int(3.0 * SR); u = np.arange(n) / SR - 1.5; near = 1 / (1 + (u / .42) ** 2); x = norm(x[:n]); y = sweep_filter(x, 1200 + 9000 * near, 'lp') * (near * .42)[:, None]; add(wa, pan(y.astype(np.float32), np.interp(u, [-1.5, 0, 1.5], [-.35, -.85, -.95]), .5), FP - 1.5)
    # ==== the bridge folds together ahead of us, a hundred metres away ========================================================
    b0, b1 = C['bridge_start'], C['bridge_lock']; K = 9
    for i in range(K - 1):
        t = b0 + (b1 - b0) * i / (K - 1); u = i / (K - 1); p = -.25 + (-.35, .35)[i % 2] * (1 - u); g = .19 + .12 * u; put(ma, S + f'wood_{(406270, 406276, 406272, 406275)[i % 4]}.wav', t, g, r=.62 + .16 * u, p=p, d=.4); put(ma, S + 'metal_400866.wav', t, g * .30, r=1.25 + .2 * u, p=p, d=.4, hi=140); put(ma, W + f'Percussion/LogDrumLo_MedM_v3_rr{1 + i % 2}_Sum.wav', t, g * .55, r=.7 + .12 * u, p=p, d=.5)
        put(ma, S + 'servo_18726.wav', t + .02, .055, r=1.0 + .25 * u, p=p, a=.05, d=.13, hi=500, align=False)
    put(im, S + 'metal_406197.wav', b1, .30, r=.95, d=1.3); put(im, S + 'metal_400866.wav', b1, .30, r=.85, d=.6); put(im, S + 'wood_406271.wav', b1, .30, r=.4, d=.6); put(im, W + 'VSCO 1 Percussion/drums/bass/bdrum_f_1.wav', b1, .40, d=1.6, w=.5); put(im, S + 'metal_434339.wav', b1, .05, r=.6, a=2.2, d=.8)
    x, t = whoosh(R, C['bridge_under'], .30, .38, (420, 1700, 300), (0, 0, 0), .85, low=1.2); add(ai, x, t)
    # ==== the glass train crosses the picture on the far bank ========================================================
    t0, tp, t1 = C['train_in'], C['train_peak'], C['train_out']; n = int((t1 - t0 + 2.0) * SR); tm = np.arange(n) / SR + t0 - .9; g = np.interp(tm, [t0 - .9, t0, t0 + 1.0, tp - .55, tp, tp + .45, t1 - .7, t1, t1 + 1.0], [0, .12, .28, .52, .80, .50, .26, .10, 0]); g = ndimage.gaussian_filter1d(g, .07 * SR); pp = np.interp(tm, [t0, tp - .5, tp + .4, t1], [.90, .50, -.20, -.85])
    dop = np.interp(tm, [t0 - .9, tp - .8, tp + .4, t1], [1.035, 1.02, .975, .95]); hum = sum(saw_(h, dop, n, R) * a_ for h, a_ in ((110, .7), (164.8, .5), (220.6, .6), (330, .42), (440.9, .34), (660, .2), (882, .16), (1323, .08))); add(ai, pan((sweep_filter(hum, 500 + 3800 * g, 'lp') * g * .075).astype(np.float32), pp, .4), t0 - .9)
    x, _ = clip(S + 'train_417660.wav', 3.6, 5.2); x = norm(x); air = hp(B.shift(loop(x, int(n * 1.2)), dop * 1.1, n), 200); add(ai, pan((sweep_filter(air, 900 + 6500 * g, 'lp') * (g * .36)[:, None]).astype(np.float32), pp, .6), t0 - .9)
    # ==== water arches: each jet leaps from bank to bank right after we have passed =================================
    for i, t in enumerate(C['arches']):
        u = i / (len(C['arches']) - 1); d = (-1, 1)[i % 2]; near = 1 - .45 * u; x, tt_ = whoosh(R, t + .10, .10, .34, (500, 2100 + 1500 * u, 900), (.75 * d, .2 * d, -.6 * d), .30 * near, low=.25, slope=1.2); add(wa, x, tt_)
        n = int(.16 * SR); v = np.arange(n) / SR; add(wa, pan(sweep_filter(nz(R, n), 2600 * np.exp(-v / .07) + 900, 'bp') * (np.minimum(1, v / .003) * np.exp(-v / .030) * .34 * near)[:, None], .7 * d, .6), t)       # the jet breaks out of the water
        put(wa, S + 'swim_398708.wav', t, .26 * near, r=1.15 + .3 * u, a=.18, d=.4, p=.7 * d, hi=500, f=(.004, .2), align=False); put(wa, S + 'swim_391969.wav', t + .55, .06 * near, r=1.4, a=2.15, d=.30, p=-.5 * d, hi=900, lo=7500, f=(.01, .18), align=False)
    # ==== white birds: a few soft wing beats, twice =============================================================
    for t0, t1, a, b, g in ((C['birds1'], C['birds1_end'], -.7, .6, 1.5), (C['birds2'], C['birds2_end'], .7, -.6, 1.2), (C['birds3'], C['birds3_end'], .5, -.7, 1.3)):
        t = t0 + .04; k = 0
        while t < t1 - .1:
            u = (t - t0) / (t1 - t0); put(pe, S + ('cloth_164475.wav', 'cloth_164476.wav')[k % 2], t, g * (.55 + .45 * np.sin(np.pi * min(1, u + .15))) * (1 if k % 5 < 3 else .5), r=1.25 + .1 * (k % 3), p=a + (b - a) * u, a=((.93, 1.12, 1.40)[k % 3] if k % 2 == 0 else (.78, 1.02, 1.25)[k % 3]), d=.12, hi=350, lo=7000, align=False, f=(.008, .06)); t += .118 + .012 * (k % 3) + (.16 if k % 7 == 6 else 0); k += 1
    # ==== the promenade at speed: people, cups and leaves swing past on both sides ===================================
    HP = PE_ - PR; env_ = curve([(-1, .32), (LE - .2, .30), (DP, 0), (GT - .4, 0), (GT + .1, .8), (PR + .5 * HP, 1), (PE_ - .3, .8), (PE_ + 1.0, .12), (20, 0), (RV + 1.2, 0), (END, .10)]); x, _ = clip(S + 'crowd_338964.wav', .5, 12); add(pe, hp(wide(loop(norm(x), N), R, 13), 220) * (env_ * .085)[:, None].astype(np.float32), -PRE); x, _ = clip(S + 'crowd_424866.wav', .3, 11); add(pe, hp(wide(loop(norm(x), N), R, 19), 250) * (env_ * .05)[:, None].astype(np.float32), -PRE)
    def swing(b, name, t, g, side, a, d, near=.16, r=1.0, hi=250, lo=8000):
        """A sound we fly past: it swells, is nearest exactly at t, and falls away to its side a shade lower in pitch."""
        x, _ = clip(name, a, d); x = norm(x); n = int(d * SR / r) - 8; u = np.arange(n) / SR - d / r * .5; dop = r * (1 - .035 * np.tanh(u / near)); y = lp(hp(B.shift(loop(x, int(n * r * 1.06) + 64), dop, n), hi), lo); w = 1 / (1 + (u / near) ** 2); add(b, pan((fade(y, .03, .08) * w[:, None]).astype(np.float32), side * np.interp(u, [-.5, 0, .4], [.25, .65, .95]), .5), t - d / r * .5, g)
    for i, (u, side) in enumerate(((.10, 1), (.24, -1), (.40, 1), (.55, -1), (.72, 1), (.88, -1))):
        t = PR + HP * u; swing(pe, S + ('crowd_338964.wav', 'crowd_424866.wav')[i % 2], t, (.20, .17, .22)[i % 3], side, 2.0 + 1.1 * i, .9, near=.13); x, tt_ = whoosh(R, t, .14, .22, (500, 1700, 420), (.2 * side, .7 * side, .95 * side), .15, low=.7); add(ai, x, tt_)      # groups of people and planters brush by
    for u, p, g in ((.17, -.6, .16), (.30, -.55, .10), (.63, .55, .12)): put(pe, S + 'cups_406716.wav', PR + HP * u, g * 5, a=.62, d=.45, p=p, hi=500)
    put(pe, S + 'cups_406717.wav', PR + HP * .48, .30, a=1.25, d=.4, p=-.7, hi=400); put(pe, S + 'cups_316643.wav', PR + HP * .80, .09, a=9.6, d=.6, p=-.65, hi=400)
    put(pe, S + 'laugh_434108.wav', PR + HP * .33, .17, a=4.15, d=1.10, p=.6, hi=250, align=False, f=(.03, .3), r=1.06)
    x, _ = clip(S + 'birds_404453.wav', 0, 17); x = hp(x, 2300); e = curve([(-1, 1), (LE - .1, .9), (DP - .05, .7), (DP + .05, 0), (HA, 0), (HA + .5, .8), (GT, .5), (PR, .8), (PE_, .6), (19.0, .15), (21.0, 0), (RV + .4, 0), (28.0, .35), (END, .75)]); add(pe, pan(loop(x, N) * (e * .42)[:, None].astype(np.float32), .55, .5), -PRE)
    x, _ = clip(S + 'birds_391338.wav', 2, 15); x = hp(x, 2500); add(pe, pan(loop(x, N) * (e * .10)[:, None].astype(np.float32), -.6, .5), -PRE); x, _ = clip(S + 'birds_427085.wav', 1, 20); add(pe, wide(loop(hp(x, 1500), N), R, 21) * (e * .10)[:, None].astype(np.float32), -PRE)
    a, b = C['canopy_start'], C['canopy_end']                      # the leaves of the canopy open one after another overhead: a ripple of small wooden catches and flaps of cloth, coming towards us and over
    for i, t, b in leaf_times(C, LEAVES, T):
        u = i / (LEAVES - 1); acc = 1.0 if (b - T.f.S) % .75 == 0 else .50 + .12 * (i % 3); g = acc * (.65 + .35 * np.sin(np.pi * u)); p = float(np.clip(.55 * np.sin(i * 2.4), -.7, .7)); put(ma, S + f'wood_{(406277, 406273, 406271, 406275)[i % 4]}.wav', t, .19 * g, r=.85 + .06 * (i * 3 % 5), p=p, d=.22, hi=140)
        put(ma, S + ('cloth_164475.wav', 'cloth_164476.wav')[i % 2], t + .012, .20 * g, r=.80 + .05 * (i % 4), p=p, a=((.93, 1.12, 1.40)[i % 3] if i % 2 == 0 else (.78, 1.02, 1.25)[i % 3]), d=.16, hi=130, lo=6000, align=False, f=(.008, .08))
        if acc == 1.0: put(ma, S + 'servo_268848.wav', t - .10, .03, r=1.2, p=p, a=.1, d=.40, hi=500, lo=5000, align=False, f=(.04, .1)); x, tt_ = whoosh(R, t + .10, .12, .34, (300, 850, 260), (p * .5, p, p), .13, low=.8); add(ma, x, tt_)
    # ==== under the petals, then down through the garden shaft. The glass lift comes up past us ================
    x, t = whoosh(R, HA - .1, .55, 1.0, (300, 1100, 240), (0, 0, 0), .34, low=1.4); add(ai, x, t)
    r0 = C['rise']; BU = GT; l0, l1 = C['lift_start'], C['lift_end']; n = int((BU - r0 + 1.0) * SR); tm = np.arange(n) / SR + r0 - .9; u = np.clip((tm - r0) / (BU - r0), 0, 1); f = 98 * 2 ** (1.0 * u ** 1.2); ph = 2 * np.pi * np.cumsum(f) / SR; h = sum(np.sin(k * ph) * a for k, a in ((1, .7), (2, 1), (3, .45), (4, .5), (6, .25), (8, .16))) * np.interp(tm, [l0 - .4, l0 + .1, l1 - .1, l1 + .3], [0, .7, 1, 0]); add(ma, pan(np.tanh(h * .6) * .040, -.35), r0 - .9)
    x, _ = clip(S + 'lift_433665.wav', 1.1, 1.4); x = loop(norm(x), n); add(ma, pan(bp(x, 150, 3000) * (np.interp(tm, [l0 - .4, l0 + .1, l1 - .1, l1 + .3], [0, .7, 1, 0]) * .10)[:, None].astype(np.float32), -.4, .5), r0 - .9)
    t = HA + .15; k = 0
    while t < BU - .15: u = (t - HA) / (BU - HA); x, tt_ = whoosh(R, t, .07, .13, (500, 1500 + 700 * u, 400), ((-.7, .7)[k % 2],) * 3, .12 + .12 * u, low=.5); add(ai, x, tt_); t += .30 - .13 * u; k += 1           # floors full of leaves going by
    x, t = whoosh(R, C['lift_pass'], .25, .35, (300, 1500, 260), (-.3, -.6, -.3), .5, low=1.1); add(ai, x, t)
    x, _ = clip(S + 'leaves_386667.wav', .1, 6.2); x = norm(hp(x, 700)); add(ai, wide(loop(x, N), R, 15) * (curve([(-1, .9), (LE, .8), (DP - .1, .5), (DP + .05, 0), (HA, .1), (HA + .4, 1.0), (BU - .3, .9), (BU, .15), (PR + 1, .15), (HO - .35, .1), (HO, 1.6), (HO + .45, .1), (RV, 0), (RV + 1.5, .35), (END, .55)]) * .050)[:, None].astype(np.float32), -PRE)
    # ==== out through the gate ============================================================================
    put(im, S + 'metal_430977.wav', BU, .22, r=1.1, d=2.5, lo=1200); put(bus['cymbals'], W + 'VSCO 1 Percussion/varMetal/Cymbals/clash/crash_hit_ff_loose.wav', BU, .26, d=3.0, w=1); put(im, W + 'VSCO 1 Percussion/drums/bass/bdrum_ff_1.wav', BU, .45, d=2, w=.5); x, t = whoosh(R, BU + .04, .45, 1.2, (500, 3000, 380), (0, 0, 0), .60, low=1.0); add(ai, x, t)
    def cymbal(t, g, name='susCymb1-cresc-Median_v1'):        # a cymbal roll whose loudest moment lands on t
        x, _ = clip(W + f'Percussion/{name}.wav', 0, None); e = ndimage.uniform_filter1d((x ** 2).mean(1), 4800); k = int(e.argmax()); add(bus['cymbals'], pan(fade(x[max(0, k - 4 * SR):k + int(1.5 * SR)], .02, .6), .1, 1), t - min(k, 4 * SR) / SR, g / np.sqrt(e.max()) * .1)
    CS = 'susCymb1-cresc-Short_v1'; cymbal(L - .02, .45, CS); cymbal(HA - .03, .26, CS); cymbal(C['bloom'], .30, CS); cymbal(C['ring1'] - .03, .20, CS); cymbal(DP - .15, .62, CS); cymbal(GT - .03, .75); cymbal(HO - .03, .45, CS); cymbal(RV - .15, .66, CS); cymbal(C['ring4'] - .02, .75, CS)
    for t, a, b, g, f, far, low in ((C['air1'], -.95, .9, .75, 1.0, 20, 1.0), (C['air2'], .95, -.9, .85, .82, 17, .7), (C['air3'], .8, -.7, .42, .92, 34, .6)):       # three aircraft: 40 m, 34 m just below us, 80 m
        n = int(2.4 * SR); tm = np.arange(n) / SR - 1.2; car = 95 * tm; d = np.hypot(car, far); dop = 1 / (1 + 95 * car / d / 343); gg = (far / d) ** 1.4; x, _ = clip(S + 'jet_431473.wav', 4.2, 3.2); x = norm(x); y = hp(B.shift(loop(x, int(n * 1.8)), dop * f, n), 160); y = sweep_filter(y, 700 + 6000 * gg * low, 'lp') * (gg * .26 * g)[:, None]; w = saw_(294 * f, dop, n, R) * .6 + saw_(441 * f, dop, n, R) * .4
        add(ai, pan((y + (sweep_filter(w, 600 + 3500 * gg, 'lp') * gg * .035 * g)[:, None]).astype(np.float32), np.interp(tm, [-.5, 0, .5], [a, 0, b]), .5), t - 1.2); x, tt_ = whoosh(R, t, .30, .55, (900, 3600 * low, 500), (a, 0, b), .34 * g); add(ai, x, tt_)
    # ==== big soft shapes that pass close: the petals, the bridge, the flower ring, the stem of the terrace =================
    D2 = 73.42
    for t_, g, p0, p, p2, f1 in ((9.5, .80, 0, 0, 0, 620), (C['bridge_under'], .55, 0, 0, 0, 560), (HO, .90, 0, 0, 0, 700), (C['stem'], .95, -.75, 0, .75, 480), (3.45, .85, -.25, -.75, -.95, 700)):
        x, t = whoosh(R, t_, .48, .75, (110, f1, 95), (p0, p, p2), 1.2 * g, low=1.9, slope=1.7); add(ai, x, t); n = int(1.3 * SR); u = np.linspace(0, 1, n); add(ai, pan(np.sin(2 * np.pi * np.cumsum(np.interp(u, [0, .45, 1], [52, 66, 44])) / SR) * bell_env(n, .45, 1.8) * .11 * g, 0), t_ - .45 * 1.3)
        n = int(1.5 * SR); u = np.arange(n) / SR - .65; w = np.exp(-(u / .30) ** 2); h = sum(np.sin(2 * np.pi * np.cumsum(D2 * k * (1 - .018 * np.tanh(u / .25))) / SR + R.uniform(0, 6)) * a for k, a in ((1, 1), (2.003, .7), (3, .5), (4.01, .3), (6, .16))); add(ma, pan(fade((h * w * .034 * g).astype(np.float32), .05, .05), p), t_ - .65)      # they hum on D
    # ==== the lower flower opens: eighteen petals on soft motors, and a shimmer ==========================================
    B0 = C['bloom']; x, t = whoosh(R, B0 + .5, .6, 1.5, (300, 1500, 420), (-.3, 0, .4), .50, low=1.0, slope=1.8); add(ai, x, t)
    for j in range(9): t = B0 + .12 + .07 * j; p = -.4 + .1 * ((j * 4) % 9); put(ma, S + ('servo_268848.wav', 'servo_18726.wav', 'servo_18725.wav')[j % 3], t, .10, r=.72 + .04 * j, p=p, a=.05, d=.55, hi=200, lo=5000); put(ma, S + f'wood_{(406271, 406273, 406277)[j % 3]}.wav', t, .09, r=.55, p=p, d=.4); put(ma, S + ('cloth_164475.wav', 'cloth_164476.wav')[j % 2], t + .25, .22, r=.6, p=p, a=(.93, .78)[j % 2], d=.2, hi=130, lo=6000, align=False, f=(.01, .1))
    put(li, 'vcsl/Idiophones/Struck Idiophones/Mark Trees/Legacy/windchimes_fastAsc1.wav', B0 + .1, .20, d=3.0, w=1, align=False, f=(.2, .8))
    # ==== the climb round the terrace ===================================================================================
    n = int((RV - .14 - 22.4) * SR); u = np.linspace(0, 1, n); add(ai, fade(sweep_filter(nz(R, n), 380 * 2 ** (2.9 * u ** 1.3), 'bp') * (u ** 2.2 * .15)[:, None], .05, .04).astype(np.float32), 22.4)
    # ==== the first frame ===============================================================================================
    put(im, S + 'metal_430977.wav', 0, .24, r=.95, d=3.0, lo=1500); put(bus['cymbals'], W + 'VSCO 1 Percussion/varMetal/Cymbals/clash/crash_hit_fff_loose_2.wav', 0, .32, d=3.0, w=1); put(im, W + 'VSCO 1 Percussion/varMetal/Gong/gong_hit_f.wav', 0, .20, d=3, w=1); put(im, W + 'VSCO 1 Percussion/drums/bass/bdrum_fff_2.wav', 0, .55, d=2.2, w=.5); x, t = whoosh(R, .05, .6, 1.2, (420, 2200, 300), (0, 0, 0), .5, low=1.0); add(ai, x, t)
    # ==== the lake: fast and low, water under us, trees on both sides, small boats, birds and happy voices ==================
    LL = LE - LK
    flick = 1 + .30 * np.interp(np.arange(N), np.arange(0, N + 4320, 4320), np.clip(rng(8).normal(size=len(np.arange(0, N + 4320, 4320))), -1.6, 1.6)); skim = curve([(-1, 1.0), (LE - .3, .9), (LE, .35), (DP - .1, .15), (DP + .05, 0), (END, 0)]) * flick
    x, _ = clip(S + 'waterfall_335992.wav', .3, None); add(wa, hp(lp(wide(loop(calm(norm(x)), N), R, 14), 8500), 600) * (skim * .24)[:, None].astype(np.float32), -PRE); x, _ = clip(S + 'canal_411843.wav', 2, None); add(wa, hp(wide(loop(calm(norm(x)), N), R, 9), 200) * (skim * .40)[:, None].astype(np.float32), -PRE)
    for i in range(6):                              # trees and reeds
        t = LK + .22 + (LL - .35) * i / 5; side = (-1, 1)[i % 2]; swing(ai, S + 'leaves_386667.wav', t, .24 * (1, .8, .9)[i % 3], side, .3 + .5 * i, .95, near=.15, hi=500, lo=11000); x, tt_ = whoosh(R, t, .16, .24, (420, 1500, 380), (.2 * side, .75 * side, .95 * side), .20, low=.8); add(ai, x, tt_)
    for u, a, d, p, g in ((.20, .30, .7, -.6, .15), (.52, 2.15, .7, .55, .13), (.82, 4.6, .6, -.4, .11)): put(wa, S + 'swim_391969.wav', LK + LL * u, g, a=a, d=d, p=p, lo=6500, hi=250, f=(.01, .25)); put(ma, S + 'wood_406273.wav', LK + LL * u + .06, .07, r=.6, p=p, d=.35, hi=120)      # small boats: a slap of water and a wooden knock
    put(pe, S + 'laugh_416703.wav', LK + .55, .060, a=2.0, d=2.0, p=.45, hi=350, lo=4500, align=False, f=(.3, .7)); put(pe, S + 'laugh_434108.wav', LK + LL * .62, .070, a=4.15, d=1.3, p=-.5, hi=350, lo=4200, align=False, f=(.1, .4))
    for k in range(6): put(pe, S + ('cloth_164475.wav', 'cloth_164476.wav')[k % 2], LK + LL * .40 + .125 * k, .75 * (1 - .1 * k), r=1.3 + .1 * (k % 3), p=-.5 + .2 * k, a=((.93, 1.12, 1.40)[k % 3] if k % 2 == 0 else (.78, 1.02, 1.25)[k % 3]), d=.12, hi=350, lo=7000, align=False, f=(.008, .06))      # a bird leaves the water
    # ==== over the edge, and the moment the terrace opens: everything holds its breath, then a deep strike and a wind that falls away ====
    x, t = whoosh(R, LE - .05, .45, .26, (420, 1900, 900), (-.6, .1, .8), .42, low=.8); add(ai, x, t)
    for DP_, G_ in ((DP, 1.0), (RV, .85)):
        put(im, W + 'VSCO 1 Percussion/drums/bass/bdrum_fff_1.wav', DP_, 1.10 * G_, d=2.5, w=.5); put(im, W + 'VSCO 1 Percussion/varMetal/Gong/gong_hit_fff.wav', DP_, .40, d=3.0, r=.94, w=1, f=(.002, 1.4)); put(im, S + 'metal_406197.wav', DP_, .30, r=.70, d=2.2); put(im, S + 'metal_430977.wav', DP_, .26, r=.95, d=3.0, lo=2500)
        put(bus['cymbals'], W + 'VSCO 1 Percussion/varMetal/Cymbals/clash/crash_hit_fff_loose_2.wav', DP_, .40, d=3.0, w=1)
        n = int(2.0 * SR); tm = np.arange(n) / SR; sub = np.sin(2 * np.pi * np.cumsum(36.7 + 58 * np.exp(-tm / .16)) / SR) * np.exp(-tm / .62); add(im, pan(fade(sub, .002, .3) * .60 * G_, 0), DP_)       # the floor drops away: a deep tone that slides down to D
        x, t = whoosh(R, DP_ + .12, .14, 1.55, (2600, 3000, 260), (0, 0, 0), .85, low=1.3, slope=1.4); add(ai, x, t)
        n = int(1.5 * SR); u = np.linspace(0, 1, n); add(ai, pan(sweep_filter(nz(R, n), 2100 * 2 ** (-2.6 * u ** .8), 'bp', slope=3.0) * (bell_env(n, .12, 1.2, 1.4) * .22)[:, None], np.interp(u, [0, 1], [.25, -.25]), .6), DP_)      # the falling wind itself
    # ==== the ring cities light up, each with a beam of light shooting up: a far, deep strike and a streak that climbs ======
    for i in range(4):      # the fourth moment lights the two cities on the left together
        t = C[f'ring{i + 1}']; p = (.30, -.20, .60, -.70)[i]; big = i == 3; q = (69, 71, 73, 74)[i]; n = int((.50 if not big else 1.1) * SR); u = np.linspace(0, 1, n); e = np.minimum(1, u * n / (.004 * SR)) * (1 - u) ** 1.6
        f = hz(q) * 2 ** (2.0 * u ** .55); z = sum(np.sin(2 * np.pi * np.cumsum(f * k) / SR) * w for k, w in ((1, 1), (1.004, .8), (2, .35), (3, .12))) * e * (.045 if not big else .070); add(li, pan(z, p), t)       # the beam: starts on the bell's note and climbs two octaves
        n = int((.5 if not big else .8) * SR); u = np.linspace(0, 1, n); add(li, pan(sweep_filter(nz(R, n), 500 * 2 ** (4.0 * u ** .6), 'bp') * (np.minimum(1, u * n / (.003 * SR)) * (1 - u) ** 2.2 * (.15 if not big else .26))[:, None], p, .7), t)
        put(im, S + 'metal_430977.wav', t, .13 if not big else .34, r=1.15 if not big else .95, d=1.2, lo=1600, p=p * (1 if not big else .3)); put(im, W + 'VSCO 1 Percussion/drums/bass/' + ('bdrum_f_1.wav' if not big else 'bdrum_fff_1.wav'), t, .30 + .03 * i if not big else .42, d=1.2, w=.5, p=p * .4 if not big else 0); put(im, S + 'metal_339369.wav', t, .035 if not big else .07, r=.8, a=.30, d=1.3, p=p * (1 if not big else .4))
        for k, q in enumerate(((84, 89, 93, 96, 101), (86, 91, 95, 98, 103), (85, 88, 93, 97, 100), (86, 90, 93, 98, 102))[i]): hit(li, 'chime', q, t + .032 * k, .9, .05 if not big else .07, p=float(np.clip(p + R.uniform(-.2, .2), -.95, .95)), maxlen=.7 if not big else 1.3, seed=k, hum=0)
    R5 = C['ring4']; put(bus['cymbals'], W + 'VSCO 1 Percussion/varMetal/Cymbals/clash/crash_hit_fff_loose.wav', R5, .40, d=2.0, w=1); put(im, W + 'VSCO 1 Percussion/varMetal/Gong/gong_hit_fff.wav', R5, .30, d=2, w=1); put(im, W + 'VSCO 1 Percussion/drums/bass/bdrum_ff_1.wav', R5, .22, d=1.5, w=.5)
    n = int(1.4 * SR); tm = np.arange(n) / SR; sub = np.sin(2 * np.pi * np.cumsum(36.7 + 40 * np.exp(-tm / .08)) / SR) * np.exp(-tm / .70); add(im, pan(fade(sub, .002, .3) * .34, 0), R5)
    return bus
def leaf_times(C, LEAVES, T):
    """The canopy leaves come about 45 ms apart, which would rattle. So one leaf is heard on each of the music's thirty-second notes: the nearest one, never more than half a leaf away.
    Gives (leaf number, time of its sound, beat)."""
    a, gap = C['canopy_start'], (C['canopy_end'] - C['canopy_start']) / (LEAVES - 1); b = np.arange(0, T.f.END, .125); q = [(round((T(x) - a) / gap), T(x), float(x)) for x in b]; return [(i, t, x) for i, t, x in q if 0 <= i < LEAVES]
def saw_(f, dop, n, R):
    """Steady engine tone bent by a doppler curve."""
    ph = 2 * np.pi * np.cumsum(f * dop) / SR + R.uniform(0, 6); return (np.sin(ph) + .4 * np.sin(2 * ph) + .2 * np.sin(3 * ph)) * (1 + .12 * np.sin(ph * .071))
