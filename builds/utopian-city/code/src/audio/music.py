"""The cue itself: tempo map, harmony, theme and orchestration. All times come from the CUES dict in score.py through T(beat)."""
import numpy as np
from types import SimpleNamespace
from engine import *
P = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def m(s):                                            # 'F#4' -> 66
    k = P[s[0]] + ('#' in s) - ('b' in s[1:]); return k + 12 * (int(s[-1]) + 1)
def ms(s): return [m(q) for q in s.split()]
RING_PAN = (0, .30, -.20, .60, -.80)      # where the five last notes stand in the picture: the towers that lock, then the far cities right, centre, far right, and the two on the left
STEMS = ['strings', 'brass', 'winds', 'keys', 'choir', 'pads', 'perc', 'bells']
def form(C):
    """Where each section starts, counted in beats, and the tempo map T(beat) -> seconds.
    The sections in the order of the film: the garden on the ring (0), its last two bars (GA), over the edge and the flight down (BU), under the petals (HA), the fall inside the tower (RI),
    the gate and the quick main tune (S), the long build round the terrace (B2), the garden terrace opens (DR), the towers lock and the far cities answer (R).
    Hits on picture are fixed points. The opening flower and the canal are soft points: they pull the beat towards them, but never so far that the tempo stumbles."""
    n = lambda a, b, unit, lo, hi: int(np.clip(round((C[b] - C[a]) / unit), lo, hi))
    GA, BU = 1.5, 4.5; HA = BU + 10; RI = HA + n('hall', 'rise', .18, 3, 9) / 4; S = RI + n('rise', 'gate', .356, 8, 10) / 2; B2 = S + 12; DR = B2 + 6; R = DR + n('reveal', 'lock', .32, 5, 8) / 2
    pin = {0: C['start'], BU: C['drop'], HA: C['hall'], RI: C['rise'], S: C['gate'], B2: C['build'], DR: C['reveal'], R: C['lock'], R + 1: C['ring1'], R + 2: C['ring2'], R + 3: C['ring3'], R + 4: C['ring4'], R + 5: C['end']}
    for b, k, a, z in ((BU + 5, 'bloom', BU, HA), (S + 6, 'canal', S, B2)):
        beat = (pin[z] - pin[a]) / (z - a); t = pin[a] + (b - a) * beat; slack = .05 * beat * min(b - a, z - b); pin[b] = t + float(np.clip(C[k] - t, -slack, slack))
    BE = sorted(pin); TI = [pin[b] for b in BE]; T = lambda b: float(np.interp(b, BE, TI)) if b >= 0 else TI[0] + b * (TI[1] - TI[0]) / BE[1]
    T.f = SimpleNamespace(GA=GA, BU=BU, HA=HA, RI=RI, S=S, B2=B2, DR=DR, R=R, END=R + 5, BE=BE, TI=TI); return T
def compose(C, clip, only=None):
    """only: names of the stems to render (the others are skipped, so the work can be shared between processes)."""
    bus = {k: buf() if only is None or k in only else None for k in STEMS}; st, br, wi, ke, ch, pa, pe, be = (bus[k] for k in STEMS); R_ = rng(11)
    T = form(C); f = T.f; GA, BU, HA, RI, S, B2, DR, R, END = f.GA, f.BU, f.HA, f.RI, f.S, f.B2, f.DR, f.R, f.END; ED = 0
    # ---- loudness plan of the orchestra, 0..1
    c = C; D_ = [(-2, .92), (c['start'], 1.), (T(1.1), .93), (T(GA), .86), (T(3), .90), (c['drop'] - .16, .96), (c['drop'], 1.), (T(BU + 3), .91), (T(BU + 6), .89), (c['hall'] - .2, .97), (c['hall'], .88), (c['hall'] + .45, .70), (c['rise'], .68), (T(RI + 2), .83), (c['gate'] - .1, .98), (c['gate'], .97), (T(S + 1.5), .86), (T(S + 4.5), .89), (T(S + 6), .90), (T(S + 9), .90),
          (c['build'] - .04, .94), (c['build'], .84), (T(B2 + 3), .85), (T(B2 + 4.5), .87), (c['reveal'] - .16, .95), (c['reveal'], 1.), (c['lock'] - .05, .97), (c['lock'], .96), (c['ring2'], .95), (c['ring4'] - .02, .97), (c['ring4'], 1.), (c['end'], .98)]
    dt, dv = map(np.array, zip(*D_)); dt = np.maximum.accumulate(dt); dyn = lambda o=0., k=1.: (lambda t: np.clip(np.interp(t, dt, dv) * k + o, 0, 1))
    def line(fn, notes, legato=.10, **k):            # notes: (beat, length in beats, midi)
        for b, l, n in notes: fn(n, T(b), T(b + l) - T(b) + legato, **k)
    # ==== theme =======================================================================================
    D5, A5, Gs5, E5, Fs5, B5, Cs6, D6 = ms('D5 A5 G#5 E5 F#5 B5 C#6 D6')
    ask = lambda b, s=1.0: [(b, 2 * s, D5), (b + 2 * s, 1 * s, A5), (b + 3 * s, 2 * s, Gs5), (b + 5 * s, 1 * s, E5), (b + 6 * s, 3 * s, Fs5)]       # do sol fi re mi
    ans = lambda b, s=1.0, end=3: [(b, 2 * s, D5), (b + 2 * s, 1 * s, A5), (b + 3 * s, 2 * s, B5), (b + 5 * s, 1 * s, Cs6), (b + 6 * s, end * s, D6)]
    at0 = lambda b0, ns: [(b0 + b, l, m(n)) for b, l, n in ns]
    # ==== harmony: (from beat, to beat, bass, inner voices) ==============================================
    off = T(END) - .26; OFF = R + 4 + (off - T(R + 4)) / (T(END) - T(R + 4))      # the last chord lets go just before the end, so the hall is heard
    H = [(0, GA, 'D2', 'A3 D4 F#4'), (GA, 3, 'G1', 'B3 D4 F#4'), (3, BU, 'C2', 'G3 C4 E4')]
    H += [(S + a, S + b, x, v) for a, b, x, v in [(0, 1.5, 'D2', 'A3 D4 F#4'), (1.5, 3, 'D2', 'G#3 B3 E4'), (3, 4.5, 'B1', 'F#3 B3 D4'), (4.5, 6, 'G1', 'G3 B3 D4'), (6, 7, 'E1', 'G3 B3 D4'), (7, 7.5, 'A1', 'A3 C#4 E4'), (7.5, 9, 'B1', 'F#3 A3 D4'), (9, 10, 'G1', 'G3 B3 D4'), (10, 10.5, 'A1', 'A3 C#4 E4'), (10.5, 12, 'A1', 'A3 D4 E4')]]
    H += [(HA, RI, 'F#1', 'A3 D4 F#4'), (RI, RI + 1, 'G1', 'B3 D4 G4'), (RI + 1, RI + 2, 'A1', 'C#4 E4 A4'), (RI + 2, RI + 3, 'Bb1', 'D4 F4 Bb4'), (RI + 3, S, 'C2', 'E4 G4 C5')]
    H += [(BU + a, BU + b, x, v) for a, b, x, v in [(0, 2, 'D2', 'A3 D4 F#4'), (2, 3, 'F#2', 'A3 D4 F#4'), (3, 5, 'G#1', 'B3 E4 G#4'), (5, 6, 'A1', 'A3 C#4 E4'), (6, 7, 'F#1', 'A3 D4 F#4'), (7, 8, 'G1', 'B3 D4 G4'), (8, 9, 'G#1', 'B3 E4 G#4'), (9, 10, 'A1', 'A3 C#4 E4')]]
    H += [(B2, B2 + 1.5, 'B1', 'A3 D4 F#4'), (B2 + 1.5, B2 + 3, 'B1', 'G#3 B3 E4'), (B2 + 3, B2 + 4.5, 'G1', 'B3 D4 F#4'), (B2 + 4.5, DR, 'C2', 'G3 C4 E4')]
    H += [(DR, R - 1, 'D2', 'A3 D4 F#4'), (R - 1, R - .5, 'G#1', 'B3 E4 G#4'), (R - .5, R, 'A1', 'A3 C#4 E4')]      # from here the bass climbs without a break: G# A Bb C D E, then lands on D
    H += [(R, R + 1, 'Bb1', 'F3 Bb3 F4'), (R + 1, R + 2, 'C2', 'F3 C4 F4'), (R + 2, R + 3, 'D2', 'G3 D4 G4'), (R + 3, R + 4, 'E2', 'A3 E4 A4'), (R + 4, OFF, 'D2', 'A3 D4 F#4')]
    H = [(a, b, m(x), ms(v)) for a, b, x, v in H]; at = lambda b: next(h for h in H if h[0] <= b < h[1])
    hall = lambda b: HA <= b < RI; lake = lambda b: B2 <= b < DR; LA = B2; BIG = (0, BU, S, DR, R + 4)
    # ---- basses and cellos hold the bass line in octaves
    for a, b, x, v in H:
        t, d = T(a), T(b) - T(a) + .12; k = .8 if hall(a) else .75 + .05 * (a - LA) if lake(a) else 1; o = -.03 if hall(a) else 0
        sus(st, 'cb', x if x >= 28 else x + 12, t, d, dyn(o), 1.5 * k, att=.05, rel=.25, p=.35, width=.5); section(st, 'vc', x + 12, t, d, dyn(o), 1.25 * k, n=2, p=.38, spread=.15, att=.06, rel=.25)
        if a in BIG: sus(st, 'cb', x - 12 if x >= 42 else x, t, d, dyn(), .6, att=.03, rel=.3, p=.4, seed=7)
    # ---- inner strings
    for a, b, x, v in H:
        t, d = T(a), T(b) - T(a) + .10; g = .80 if hall(a) else .50 + .035 * (a - LA) if lake(a) else .62
        for i, n in enumerate(v): section(st, ('vc', 'vla', 'vla', 'vln', 'vln', 'vln')[i] if n < 67 else 'vln', n, t, d, dyn(.02 if hall(a) else -.04), g * (.9 if i else .75), n=2, p=(.25, .12, -.1, -.3, -.4, -.4)[i], spread=.15, att=.09 if b - a > .6 else .05, rel=.22)
    # ---- tools: struck patterns, runs, rolls
    def osti(b0, b1, step, idx, lo, inst_lo, inst_hi, d0, d1, g, acc=(1, .6, .72, .6), split=62, pn=.05):
        """Short bowed notes on a grid; idx picks tones of the chord that sounds at that moment, acc is the accent of each place in the pattern."""
        k = 0; b = b0
        while b < b1 - 1e-6:
            x, v = at(b)[2:]; q = sorted({(n - lo) % 12 + lo for n in v}); q = q + [n + 12 for n in q]; n = q[idx[k % len(idx)] % len(q)]; u = (b - b0) / (b1 - b0); ac = acc[k % len(acc)]; d = d0 + (d1 - d0) * u
            i = inst_lo if n < split else inst_hi; hit(st, i, n, T(b), min(.98, d * (.75 + .25 * ac)), g * ac, p=pn if i == inst_lo else -pn - .3, seed=k); k += 1; b += step
    fifth = lambda b: (lambda x, v: x + 19 if (x + 19) % 12 in {n % 12 for n in v} else x + 24)(*at(b)[2:])      # the fifth above the bass, or the octave when the chord has no fifth there
    def cell(b0, b1, bar, offs, d0, d1, g, pn=.35):  # low strings: root on the bar, then two pushes (3 + 2 + 1 sixteenths)
        k = 0; b = b0
        while b < b1 - 1e-6:
            for j, o in enumerate(offs):
                if b + o < b1 - 1e-6: x, v = at(b + o)[2:]; n = x + 12 if j < 2 else fifth(b + o); ac = (1, .8, .7)[j]; d = d0 + (d1 - d0) * (b - b0) / (b1 - b0); hit(st, 'vc_spic', n, T(b + o), min(.98, d * (.75 + .25 * ac)), g * ac, p=pn, seed=k); hit(st, 'vc_spic', x + 24, T(b + o), d * .8, g * .45 * ac, p=pn - .2, seed=k + 9); k += 1
            b += bar
    def gliss(b0, b1, lo, hi, scale, g=.5, d=.9):
        ns = [n for n in range(lo, hi + 1) if n % 12 in scale]; t0, t1 = T(b0), T(b1)
        for i, n in enumerate(ns): u = i / len(ns); hit(ke, 'harp', n, t0 + (t1 - t0) * u ** .85, d, g * (.45 + .55 * u), p=-.35 + .6 * u, maxlen=2.0, hum=.002)
    DL = {2, 4, 6, 8, 9, 11, 1}; DM = {2, 4, 6, 7, 9, 11, 1}; CL = {0, 2, 4, 6, 7, 9, 11}; BL = {10, 0, 2, 4, 5, 7, 9}
    def arp(b0, b1, step, shape, lo, inst, g, d, pn=.2, maxl=2.2):
        k = 0; b = b0
        while b < b1 - 1e-6:
            x, v = at(b)[2:]; q = sorted({(n - lo) % 12 + lo for n in v}); q = q + [n + 12 for n in q] + [n + 24 for n in q]; hit(ke, inst, q[shape[k % len(shape)] % len(q)], T(b), d, g * (.85 + .25 * ((k * 7) % 5) / 4), p=pn, maxlen=maxl, seed=k); k += 1; b += step
    def run(b1, notes, g0, g1, d0=.6, d1=.95, w=.28, step=.125):    # fast scale that arrives on beat b1
        N_ = len(notes)
        for i, n in enumerate(notes): u = i / max(1, N_ - 1); b = b1 - step * (N_ - i); g = g0 + (g1 - g0) * u; hit(st, 'vla_spic' if n < 66 else 'vln_spic', n, T(b), d0 + (d1 - d0) * u, g * .9, p=-.25, seed=i); section(st, 'vla' if n < 66 else 'vln', n, T(b), .11, dyn(.02), .55 * g + .2 * min(1, g1), n=2, att=.02, rel=.09, p=-.25, hum=.003); n >= 60 and sus(wi, 'flute', n, T(b), .09, dyn(), w, att=.012, rel=.08, p=.15, hum=.003)
    def down(top, k, scale): ns = [n for n in range(40, top + 1) if n % 12 in scale]; return ns[-k:]
    def roll(n, b0, b1, g0, g1, rate=13.5, gg=1.0):  # timpani roll from alternating single strokes
        t = T(b0); k = 0
        while t < T(b1) - .03: u = (t - T(b0)) / (T(b1) - T(b0)); v = g0 + (g1 - g0) * u ** 1.4; hit(pe, 'timp', n, t, min(.62, v), gg * v * 1.1, p=.12 + .06 * (k % 2), seed=k, hum=.005, maxlen=1.2); t += (1 / rate) * R_.uniform(.92, 1.08); k += 1
    bd = [clip('vcsl/Membranophones/Struck Membranophones/Bass Drum 2/' + q, 0, 3.0) for q in ('bassdrum_hit_mf1.wav', 'bassdrum_hit_f.wav', 'bassdrum_hit_ff.wav', 'bassdrum_hit_mp1.wav')] if pe is not None else []
    boom = lambda b, k, g, t=None: pe is not None and add(pe, pan(bd[k][0], 0, .6), (T(b) if t is None else t) - bd[k][1], g)
    def tom(b, g, r=1.7, p=.2):                       # a smaller drum: the same bass drum played faster and cut short
        if pe is not None: x, on = bd[1]; y = B.shift(x, r, int(.55 * SR)); add(pe, pan(fade(y, .001, .3), p, .5), T(b) - on / r, g)
    grain = [fade(lp(hp(rng(40 + i).normal(size=(int(.085 * SR), 2)).astype(np.float32), 4600), 11500) * np.interp(np.arange(int(.085 * SR)) / SR, [0, .010, .030, .085], [0, 1, .35, 0])[:, None].astype(np.float32), .001, .01) for i in range(5)]
    def shaker(b0, b1, g, acc=(1, .45, .6, .85, .45, .65)):
        k = 0; b = b0
        while b < b1 - 1e-6: add(pe, pan(grain[k % 5], -.3, .5), T(b) - .008, g * acc[k % len(acc)] * .045); k += 1; b += .25
    tri = [clip(f'vsco/Percussion/Triangle3-Hit_v1_rr{i}_Sum.wav', 0, 1.6) for i in (1, 2)] if pe is not None else []
    ting = lambda b, g, i=0: pe is not None and add(pe, pan(fade(tri[i][0], .001, .4), .4, .5), T(b) - tri[i][1], g)
    # ==== out of the gate: the whole tune at once, question and answer, in seven quick bars of three. Canopy, people, canal, bridge =====================
    Q1 = ask(S, .5); A1 = ans(S + 4.5, .5, 2) + at0(S, [(8.5, .5, 'A5'), (9, .5, 'B5'), (9.5, .5, 'C#6'), (10, .5, 'E6'), (10.5, 1, 'D6'), (11.5, .5, 'E6')]); M1 = Q1 + A1; M1h = [(b, l, n + 12) for b, l, n in Q1] + A1      # the high doubling comes down to the tune's own octave for the answer, which climbs by itself
    line(lambda n, t, d: section(st, 'vln', n, t, d, dyn(.06), 1.30, n=3, p=-.32, spread=.2, att=.05, rel=.16), M1, .08); line(lambda n, t, d: section(st, 'vln' if n > 66 else 'vla', n - 12, t, d, dyn(.02), .78, n=2, p=.05, spread=.2, att=.05, rel=.16), M1, .08)
    line(lambda n, t, d: section(st, 'svln', n, t, d, dyn(-.10), .30, n=2, att=.05, rel=.16, p=-.2), M1h, .08); line(lambda n, t, d: sus(wi, 'flute', n, t, d, dyn(-.03), .28, att=.04, rel=.16, p=.12), M1h, .08)
    line(lambda n, t, d: sus(br, 'horn', n - 12, t, d, dyn(-.12), 1.10, att=.03, rel=.16, p=-.22), Q1 + A1[:5], .06); line(lambda n, t, d: sus(br, 'horn', n - 12, t + .012, d, dyn(-.14), .65, att=.035, rel=.16, p=-.05, near=1, seed=3, cents=5), Q1 + A1[:5], .06)
    line(lambda n, t, d: sus(br, 'tpt', n - 12, t, d, dyn(-.14), .34, att=.025, rel=.14, p=.14), A1[:5], .05)
    low = at0(S, [(0, 1, 'A3'), (1, .5, 'D4'), (1.5, 1, 'E4'), (2.5, .5, 'B3'), (3, .5, 'D4'), (3.5, .5, 'F#4'), (4, .5, 'A4'), (4.5, 1, 'G4'), (5.5, .5, 'D4'), (6, .5, 'G4'), (6.5, .5, 'B4'), (7, .5, 'A4'), (7.5, .5, 'F#4'), (8, .5, 'D4'), (8.5, .5, 'F#4'), (9, 1, 'G4'), (10, .5, 'A4'), (10.5, .5, 'E4'), (11, .5, 'A4'), (11.5, .5, 'C#5')])
    line(lambda n, t, d: section(st, 'vc', n, t, d, dyn(.02), .72, n=2, p=.3, att=.05, rel=.18), low); line(lambda n, t, d: sus(br, 'horn', n, t, d, dyn(-.12), .62, att=.04, rel=.18, p=-.38, seed=5), [q for q in low if q[0] >= S + 3])
    line(lambda n, t, d: sus(br, 'horn', n, t, d, dyn(-.08), .9, att=.03, rel=.16, p=-.2), at0(S, [(9, 1, 'B4'), (10, .5, 'C#5'), (10.5, 1, 'D5'), (11.5, .5, 'C#5')]))
    six = (1, .58, .70, .92, .58, .74)
    osti(S, B2, .25, [0, 2, 1, 3, 2, 1], 57, 'vla_spic', 'vln_spic', .74, .90, 1.20, acc=six); cell(S, B2, 1.5, (0, .75, 1.25), .74, .90, 1.05)
    arp(S, B2, .25, [0, 2, 4, 5, 3, 1], 57, 'harp', .30, .9); run(S + 4.5, down(Cs6 - 12, 4, DM), .35, .60); run(B2, down(E5, 6, DM), .35, .75); run(S + 6, down(A5, 4, DM), .40, .70); gliss(S + 5.2, S + 6, 55, 93, DM, .38)
    for a, b, x, v in H:                             # low brass breathes with the bars and grows into the hall
        if S + 4.5 <= a < B2:
            for q in (x + 12, v[0], v[1]): sus(br, 'tbn', q, T(a), T(b) - T(a) + .04, dyn(-.16), .30, att=.04, rel=.16, p=.3)
    for i in range(8):
        b = S + 1.5 * i; x = at(b)[2]; big = i in (0, 2, 4, 6); [hit(ke, 'piano', n, T(b), .6, .8 if big else .6, dur=T(b + 1.4) - T(b), rel=.3, hum=0) for n in (x, x + 12)]; boom(b, 1 if big else 0, .55 if big else .36); tom(b + .75, .17); tom(b + 1.25, .13, 1.9); y = x if x >= 38 else x + 12; hit(pe, 'timp', y, T(b), .80 if big else .65, 1.0 if big else .65, p=.15, hum=0); hit(pe, 'timp', y, T(b + 1.25), .5, .32, p=.15, hum=0)
        if i >= 3: ting(b, .10, i % 2)
    shaker(S, B2, 1.0); hit(pe, 'timp', m('A2'), T(B2 - .5), .7, .7, hum=0, p=.15); hit(pe, 'timp', m('A2'), T(B2 - .25), .75, .8, hum=0, p=.15)
    for b, l, n in M1:                               # piano octaves brighten the tune once we are under the canopy
        if b >= S + 6: hit(ke, 'piano', n, T(b), .55, .95, dur=T(b + l) - T(b) + .15, rel=.25, p=.08, hum=0); hit(ke, 'piano', n - 12, T(b), .5, .5, dur=T(b + l) - T(b) + .15, rel=.25, hum=0); hit(ke, 'harp', n, T(b), .9, .30, hum=0, p=.3)
    # ==== under the petals and down inside the tower: the theme's first leap climbs by step G A Bb C while we fall, and bursts open at the gate =====================
    th = T(HA); dh = T(RI) - th
    for i, n in enumerate(ms('D3 A3 D4 F#4 A4 D5 F#5 A5')): hit(ke, 'harp', n, th + .035 * i, .9, .40, p=-.3 + .09 * i, hum=0)
    hit(ke, 'piano', D6, th, .5, 1.2, dur=dh + .3, rel=.5, p=.08, hum=0); hit(ke, 'piano', D5, th, .5, .6, dur=dh + .3, rel=.5, hum=0); [hit(ke, 'piano', n, th, .45, .6, dur=dh, rel=.35, hum=0) for n in ms('F#2 F#3')]
    hit(be, 'chime', m('D5'), th, .8, .22, hum=0); hit(be, 'chime', m('A5'), th + .25, .8, .13, p=.4); hit(be, 'chime', m('F#5'), th + .55, .8, .12, p=-.4); boom(HA, 1, .35); hit(pe, 'timp', m('D2'), th, .6, .5, hum=0, p=.15)
    for n, g in ((Fs5 + 12, .55), (D6, .50), (Fs5, .45)): section(st, 'vln', n, th, dh + .10, dyn(.0), g, n=2, p=-.3, att=.05, rel=.3)
    section(st, 'vc', m('D4'), th, dh + .10, dyn(.10), .62, n=2, p=.3, att=.08, rel=.25); sus(wi, 'clar', m('F#4'), th, dh + .1, dyn(-.02), .30, att=.08, rel=.25, p=-.1); [sus(br, 'horn', n, th, dh, dyn(-.14), .55, att=.03, rel=.25, p=-.25) for n in ms('D4 F#4')]
    tail = [m('C4'), m('G4'), m('C5'), m('E5')][:int(round((S - RI - 3) * 2))]      # two to four quavers on the last step, so the climb always arrives on the beat
    for i, s in enumerate(('G3 D4', 'A3 E4', 'Bb3 F4', None)):
        b = RI + i; e = b + 1 if i < 3 else S; q = [(b + .5 * j, .5, n) for j, n in enumerate(ms(s) if s else tail)]
        line(lambda n, t, d: sus(br, 'horn', n, t, d, dyn(-.05), .95 + .1 * i, att=.03, rel=.12, p=-.2), q, .05); line(lambda n, t, d: section(st, 'vln' if n + 12 > 66 else 'vla', n + 12, t, d, dyn(.02), .7, n=2, att=.06, rel=.15, p=-.2), q, .05)
        if i >= 1: line(lambda n, t, d: sus(br, 'horn', n, t, d, dyn(-.08), .6, att=.03, rel=.12, p=.02, near=1, cents=6), q, .05)
        if i >= 2: line(lambda n, t, d: sus(br, 'tpt', n + 12, t, d, dyn(-.18), .34, att=.03, rel=.12, p=.15), [q[0], (b + .5, e - b - .5, q[1][2])], .05)
        x, v = at(b)[2:]
        for n in (x + 12, v[0] - 12 if v[0] > 58 else v[0]): sus(br, 'tbn', n, T(b), T(e) - T(b) + .05, dyn(-.12), .32 + .1 * i, att=.05, rel=.15, p=.3)
        [hit(ke, 'piano', q_, T(b), .45 if i < 2 else .7, .55 + .1 * i, dur=T(e) - T(b), rel=.2, hum=0) for q_ in (x, x + 12)]; hit(pe, 'timp', x + 12, T(b), .5 + .1 * i, .45 + .12 * i, hum=0, p=.15); boom(b, 0, .25 + .08 * i)
    osti(RI, RI + 2, .25, [0, 2, 1, 3, 2, 4, 3, 5], 62, 'vla_spic', 'vln_spic', .6, .78, 1.05); osti(RI, S, .5, [0, 1, 2, 3], 50, 'vc_spic', 'vc_spic', .62, .88, 1.05, acc=(1, .72), pn=.35)
    hi = down(m('E6'), int(round((S - RI - 3) * 8)), CL); run(S, down(hi[0] - 1, 8, BL) + hi, .45, .95)      # one unbroken scale through the last two steps
    gliss(S - .8, S, 57, 98, CL, .55); roll(m('C3'), RI + 2, S - .05, .18, .62, gg=.95); arp(RI, S, .25, [0, 2, 4, 6, 5, 7, 6, 8], 57, 'harp', .30, .9)
    # ==== over the edge and down across the city: the question at twice the length in brass and strings, then the answer's rise A B C# that lands on the edge ====
    M2 = ask(BU)[:4] + [(BU + 6, 1, Fs5), (BU + 7, 1, A5), (BU + 8, 1, B5), (BU + 9, 1, Cs6)]
    line(lambda n, t, d: sus(br, 'horn', n - 12, t, d, dyn(-.02), 1.35, att=.03, rel=.16, p=-.28), M2); line(lambda n, t, d: sus(br, 'horn', n - 12, t + .01, d, dyn(-.04), 1.0, att=.035, rel=.16, p=-.1, near=1, cents=6, seed=2), M2)
    line(lambda n, t, d: sus(br, 'tpt', n, t, d, dyn(-.10), .52, att=.02, rel=.14, p=.12), M2); line(lambda n, t, d: sus(br, 'tpt', n, t + .014, d, dyn(-.2), .30, att=.03, rel=.14, p=.24, near=1, cents=-7, seed=2), M2)
    line(lambda n, t, d: section(st, 'vln', n, t, d, dyn(.02), .95, n=3, p=-.3, spread=.2, att=.06, rel=.18), M2); line(lambda n, t, d: section(st, 'svln', n + 12, t, d, dyn(-.04), .42, n=2, p=-.35, spread=.2, att=.06, rel=.18), M2)
    song = at0(BU, [(0, 1, 'F#4'), (1, .5, 'A4'), (1.5, .5, 'B4'), (2, 1, 'D5'), (3, 1, 'B4'), (4, .5, 'C#5'), (4.5, .5, 'E5'), (5, .5, 'C#5'), (5.5, .5, 'A4'), (6, .5, 'A4'), (6.5, .5, 'D5'), (7, .5, 'D5'), (7.5, .5, 'B4'), (8, .5, 'B4'), (8.5, .5, 'E5'), (9, .5, 'C#5'), (9.5, .5, 'E5')])      # tenor song in the cellos that moves while the tune holds
    line(lambda n, t, d: section(st, 'vc', n, t, d, dyn(.02), .85, n=2, p=.28, att=.05, rel=.18), song); line(lambda n, t, d: sus(wi, 'clar', n, t, d, dyn(), .30, att=.04, rel=.18, p=-.1), song)
    for a, b, x, v in H:
        if BU <= a < HA:
            for n in {2: (50, 57, 62), 6: (54, 57, 62), 7: (55, 59, 62), 8: (56, 59, 64), 9: (57, 52, 61)}[x % 12]: sus(br, 'tbn', n, T(a), T(b) - T(a) + .05, dyn(-.10), .42, att=.03, rel=.16, p=.3)
            sus(br, 'tuba', x if x >= 29 else x + 12, T(a), T(b) - T(a) + .05, dyn(-.08), .62, att=.03, rel=.16, p=.2)
    osti(BU, HA, .25, [0, 2, 1, 2, 3, 2, 4, 2], 62, 'vla_spic', 'vln_spic', .85, .95, 1.05); osti(BU, HA, .25, [0, 0, 2, 0, 1, 0, 2, 0], 50, 'vc_spic', 'vc_spic', .8, .92, .9, pn=.35); arp(BU, HA, .25, [0, 2, 4, 6, 8, 6, 4, 2], 62, 'harp', .26, .9)
    for b1, top, k in ((BU + 2, m('G#6'), 6), (BU + 5, m('D6'), 6)):               # woodwind flourishes in the long notes
        for i, n in enumerate(down(top, k, DL)): sus(wi, 'flute', n, T(b1 - .125 * (k - i)), .09, dyn(), .22 + .03 * i, att=.012, rel=.08, p=.2, hum=.003); hit(ke, 'harp', n, T(b1 - .125 * (k - i)), .9, .20, p=.25)
    tc = c['bloom']; bc = float(np.interp(tc, f.TI, f.BE)); on = at(bc)[3]; gliss(bc - .75, bc, 52, 95, DL, .42); hit(be, 'chime', on[1] + 24, tc, .9, .16, hum=0, p=.3); hit(be, 'glock', on[0] + 36, tc, .9, .08, hum=0, p=-.3); ting(bc, .12)      # the lower flower opens: two bells from the chord of that moment
    shaker(BU, HA, .8, (1, .45, .7, .45)); [ting(b, .10, i % 2) for i, b in enumerate((BU + 5, BU + 7, BU + 8))]
    for b, n, g in [(0, 'D2', 1.6), (1.5, 'D2', .5), (2, 'F#2', .85), (3, 'G#2', 1.05), (4.5, 'G#2', .5), (5, 'A2', .85), (5.5, 'A2', .55), (5.75, 'A2', .55), (6, 'F#2', .9), (6.5, 'F#2', .5), (7, 'G2', .95), (7.5, 'G2', .55), (8, 'G#2', 1.0), (8.5, 'G#2', .6)]: hit(pe, 'timp', m(n), T(BU + b), min(.95, .5 + .4 * g), g, p=.15, hum=0)
    for b, k, g in [(0, 2, 1.2), (1.5, 0, .4), (2, 1, .55), (3, 2, .65), (4.5, 0, .4), (5, 1, .5), (6, 1, .55), (7, 1, .6), (7.5, 0, .35), (8, 2, .65), (8.5, 0, .4), (9, 1, .6), (9.5, 0, .5)]: boom(BU + b, k, g)
    [tom(BU + 6 + .5 * i + .25, .10 + .02 * i, 1.6 + .2 * (i % 2)) for i in range(8)]; roll(m('A2'), BU + 9, HA - .06, .30, .62, gg=.95); run(HA, down(m('E6'), 8, DL), .5, 1.0); gliss(HA - .7, HA, 50, 98, DL, .5)
    # ==== first frame, the garden on the ring: everything is open at once ======================================================
    top = at0(ED, [(0, .75, 'F#6'), (.75, .25, 'G6'), (1, .25, 'F#6'), (1.25, .25, 'E6')])
    line(lambda n, t, d: section(st, 'vln', n, t, d, dyn(), 1.0, n=3, p=-.32, spread=.2, att=.04, rel=.18), top, .06); line(lambda n, t, d: sus(st, 'svln', n, t, d, dyn(-.08), .34, att=.04, rel=.18, p=-.15), top, .06); line(lambda n, t, d: section(st, 'vln', n - 12, t, d, dyn(), .8, n=2, p=-.1, att=.04, rel=.18), top, .06)
    te = T(ED); de = T(GA) - te
    for n, g, i in ((D6 - 12, 1.25, 0), (A5 - 12, .9, 1), (Fs5 - 12, .9, 2)): sus(br, 'horn', n, te, de + .05, dyn(-.02), g, att=.02, rel=.3, p=-.3 + .12 * i, near=i % 2, hum=0)
    for n, g in ((D6, .34), (A5, .30), (D5, .30)): sus(br, 'tpt', n, te, de - .1, dyn(-.12), g, att=.015, rel=.3, p=.15, hum=0)
    section(st, 'svln', D6 + 12, te, de * .7, dyn(-.06), .20, n=2, p=-.3, att=.03, rel=.3); section(st, 'vln', D6, te, de + .05, dyn(), .7, n=2, p=-.2, att=.03, rel=.2); [sus(br, 'tbn' if n > 40 else 'tuba', n, te, de + .05, dyn(-.06), .46, att=.02, rel=.3, p=.3, hum=0) for n in ms('D2 A2 D3 F#3 A3')]
    [hit(ke, 'piano', n, te, .95, .8, dur=1.6, rel=.6, hum=0) for n in ms('D1 D2 A2 D3')]; hit(pe, 'timp', m('D2'), te, .95, 1.4, hum=0, p=.15); boom(ED, 2, 1.0); arp(ED, GA, .25, [0, 2, 4, 6, 8, 7, 5, 3], 62, 'harp', .40, .9); osti(ED + .5, GA, .25, [0, 2, 1, 2, 3, 2, 4, 2], 62, 'vla_spic', 'vln_spic', .85, .7, .85)
    # ==== low and fast: the question once more. Every bar adds players, the last one climbs in C and stops just short of the next hit.
    # The end of it is heard over the lake on the ring, all of it in the long build round the terrace ====
    for LA, DR_, LO in ((BU - 6, BU, GA), (B2, DR, B2)):
        keep = lambda ns: [q_ for q_ in ns if q_[0] >= LO - 1e-6]
        ST = DR_ - .25; stop = T(ST) + .02; upto = lambda fn: (lambda n, t, d: fn(n, t, min(d, stop - t)))      # everybody lets go here: a short gap before the fall
        M3 = keep(ask(LA, .5)[:4] + at0(LA, [(3, 1, 'F#5'), (4, .5, 'B5'), (4.5, .5, 'C6'), (5, .75, 'E6')])); late = [q for q in M3 if q[0] >= LA + 3]
        line(upto(lambda n, t, d: sus(wi, 'flute', n + 12 if n < 84 else n, t, d, dyn(.08), .52, att=.04, rel=.14, p=.15)), M3, .06); line(upto(lambda n, t, d: sus(wi, 'clar', n, t, d, dyn(.02), .42, att=.05, rel=.14, p=-.1)), M3, .06)
        line(upto(lambda n, t, d: section(st, 'vln', n, t, d, dyn(.04), 1.0, n=3, p=-.3, spread=.2, att=.05, rel=.14)), M3, .08); line(upto(lambda n, t, d: section(st, 'svln', n + 12 if n < 84 else n, t, d, dyn(-.02), .36, n=2, p=-.35, att=.05, rel=.14)), M3, .08)
        line(upto(lambda n, t, d: section(st, 'vln' if n - 12 > 66 else 'vla', n - 12, t, d, dyn(), .75, n=2, p=.0, att=.05, rel=.14)), late, .08); line(upto(lambda n, t, d: sus(br, 'horn', n - 12, t, d, dyn(-.05), 1.1, att=.04, rel=.12, p=-.28)), late, .06); line(upto(lambda n, t, d: sus(br, 'tpt', n - 12, t, d, dyn(-.14), .42, att=.04, rel=.12, p=.15)), late[1:], .06)
        line(upto(lambda n, t, d: section(st, 'vc', n, t, d, dyn(.06), .70, n=2, p=.3, att=.05, rel=.16)), keep(at0(LA, [(0, .5, 'F#4'), (.5, .5, 'A4'), (1, .5, 'D5'), (1.5, .5, 'B4'), (2, .5, 'G#4'), (2.5, .5, 'B4'), (3, .5, 'D5'), (3.5, .5, 'B4'), (4, .5, 'F#4'), (4.5, .5, 'G4'), (5, .75, 'C5')])))
        line(lambda n, t, d: sus(br, 'horn', n, t, d, dyn(-.08), .80, att=.07, rel=.2, p=-.1, near=1, cents=6), keep(at0(LA, [(0, 1, 'F#4'), (1, .5, 'A4'), (1.5, 1, 'E4'), (2.5, .5, 'B4'), (3, 1.5, 'D4')])))
        for b, e, ns, g in ((LA, LA + 1.5, 'B2 F#3 D4', .26), (LA + 1.5, LA + 3, 'B2 G#3 E4', .30), (LA + 3, LA + 4.5, 'G3 B3 D4', .34), (LA + 4.5, ST, 'C3 G3 C4 E4', .46)):
            if b < LO: continue
            [sus(br, 'tbn', n, T(b), T(e) - T(b) + .02, dyn(-.10), g, att=.08, rel=.12, p=.3) for n in ms(ns)]; x = at(b)[2]; sus(br, 'tuba', x, T(b), T(e) - T(b) + .02, dyn(-.08), .62, att=.06, rel=.12, p=.2)
        osti(LO, ST, .25, [0, 2, 4, 3, 1, 2], 62, 'vla_spic', 'vln_spic', .66, .96, .95, acc=six); cell(LO, ST, 1.5, (0, .75, 1.25), .74, .95, .95); arp(LO, ST, .25, [0, 2, 4, 6, 5, 3], 62, 'harp', .42, .9); arp(LO, LA + 4.5, .5, [5, 7, 6], 62, 'piano', .26, .45, pn=-.1, maxl=1.2); shaker(LO, ST, .8)
        for i in range(4):
            b = LA + 1.5 * i
            if b < LO: continue
            x = at(b)[2]; boom(b, (3, 0, 0, 1)[i], (.36, .34, .42, .52)[i]); hit(pe, 'timp', x + 12, T(b), .5 + .1 * i, .42 + .14 * i, hum=0, p=.15); ting(b, .13, i % 2); n = (D5, B5, Fs5, E5)[i] + 12; hit(be, 'chime', n, T(b), .9, .17, hum=0, p=(-.3, .3)[i % 2]); hit(be, 'glock', n + 12 if n < 90 else n, T(b), .9, .05, hum=0)
            [tom(b + o, (.07 + .035 * i) * a, 1.6 + .2 * (j % 2)) for j, (o, a) in enumerate(((.5, .7), (.75, 1), (1.25, .8)))]      # small drums, stronger in every bar
        [hit(ke, 'piano', n, T(LA + b), .6 + .06 * b, .5 + .05 * b, dur=.8, rel=.2, hum=0) for b, q in ((3, 'G1 G2'), (4.5, 'C2 C3')) for n in ms(q)]
        roll(m('C3'), LA + 4.5, ST, .20, .62, gg=.95); run(ST, down(m('E6'), 8, CL), .4, .95); gliss(LA + 4.5, ST, 52, 95, CL, .5)
    # ==== the terrace opens: the head of the theme at full strength, D A G# E, over a bass that starts to climb ====
    kd = R - DR - 1.5; MD = [(DR, kd, D5), (DR + kd, .5, A5), (DR + kd + .5, .5, Gs5), (DR + kd + 1, .5, E5)]
    line(lambda n, t, d: sus(br, 'horn', n - 12, t, d, dyn(), 1.55, att=.02, rel=.14, p=-.28, hum=0), MD, .05); line(lambda n, t, d: sus(br, 'horn', n - 12, t, d, dyn(-.02), 1.15, att=.025, rel=.14, p=-.08, near=1, cents=6, seed=2, hum=.003), MD, .05)
    line(lambda n, t, d: sus(br, 'tpt', n, t, d, dyn(-.06), .66, att=.015, rel=.12, p=.12, hum=0), MD, .05); line(lambda n, t, d: sus(br, 'tpt', n - 12, t, d, dyn(-.10), .50, att=.02, rel=.12, p=.24, near=1, cents=-7, seed=2, hum=.003), MD, .05)
    line(lambda n, t, d: section(st, 'vln', n, t, d, dyn(.02), 1.05, n=3, p=-.3, spread=.2, att=.03, rel=.16, hum=0), MD, .06); line(lambda n, t, d: section(st, 'svln', n + 12, t, d, dyn(), .72, n=3, p=-.3, spread=.25, att=.03, rel=.16, hum=0), MD, .06); line(lambda n, t, d: section(st, 'vla', n - 12, t, d, dyn(.02), .85, n=2, p=.05, att=.03, rel=.16, hum=0), MD, .06)
    for a, b, x, v in H:
        if DR <= a < R:
            for n in (x + 12, *v): sus(br, 'tbn' if n < 66 else 'horn', n, T(a), T(b) - T(a) + .03, dyn(-.05), .50, att=.015, rel=.14, p=.3, hum=0)
            sus(br, 'tuba', x, T(a), T(b) - T(a) + .03, dyn(-.03), .85, att=.015, rel=.14, p=.2, hum=0); [hit(ke, 'piano', n, T(a), .97, .8, dur=T(b) - T(a) + .15, rel=.3, hum=0) for n in (x - 12 if a == DR else x, x, x + 12, v[0])]
    osti(DR, R, .25, [0, 2, 1, 2, 3, 2, 4, 2], 62, 'vla_spic', 'vln_spic', .95, .98, 1.1); osti(DR, R, .25, [0, 0, 1, 0, 2, 0], 50, 'vc_spic', 'vc_spic', .92, .97, 1.05, pn=.35); arp(DR, R, .25, [0, 2, 4, 6, 8, 6, 4, 2], 62, 'harp', .30, .9)
    boom(DR, 2, 1.25); [boom(DR + kd + o, k, g) for o, k, g in ((0, 0, .5), (.5, 2, .62), (1, 1, .62), (1.25, 0, .5))]; [hit(pe, 'timp', m(n), T(DR + o), .97 if o == 0 else .85, g, p=.15, hum=0) for o, n, g in ((0, 'D2', 1.6), (kd, 'D2', .7), (kd + .5, 'G#2', 1.0), (kd + 1, 'A2', 1.0), (kd + 1.25, 'A2', .7))]
    [tom(DR + .25 * i, .15 + .012 * i, 1.6 + .2 * (i % 2)) for i in range(2, int(round((R - DR) * 4)))]
    # ==== the towers lock, then the far ring cities answer: the answer phrase D A B C# D, one note per city, closer and closer together, over Bb  F/C  G/D  A/E  D ====
    Q = [(R + i, n) for i, n in enumerate((D5, A5, B5, Cs6, D6))]
    for i, (b, n) in enumerate(Q):
        t = T(b); last = i == 4; d = T(b + 1) - t + .05 if not last else off - t; g = (.80, 1.00, 1.03, 1.10, 1.28)[i]; rl = .13 if not last else .30; pan_ = RING_PAN[i] * .7
        section(st, 'vln', n, t, d, dyn(.06 if i < 2 else .02), .95 * g, n=3, p=-.32, att=.04, rel=rl, hum=0); section(st, 'vln' if n - 12 > 66 else 'vla', n - 12, t, d, dyn(), .75 * g, n=2, p=0, att=.04, rel=rl, hum=0); section(st, 'svln', n + 12, t, d, dyn(-.04), .34 * g, n=2, p=-.35, att=.04, rel=rl, hum=0)
        sus(br, 'horn', n - 12, t, d, dyn(-.02), 1.35 * g, att=.02, rel=rl, p=-.28, hum=0); sus(br, 'horn', n - 12, t, d, dyn(-.05), .9 * g, att=.025, rel=rl, p=-.05, near=1, cents=6, hum=.004)
        sus(br, 'tpt', n, t, d, dyn(-.12), .30 + .07 * i, att=.02, rel=rl, p=.15, hum=0)
        x, v = at(b)[2:]
        for q in (x + 12, v[0], v[1]): sus(br, 'tbn', q, t, d, dyn(-.08), .42 * g, att=.02, rel=rl, p=.3, hum=0)
        sus(br, 'tuba', x, t, d, dyn(-.05), .7 * g, att=.02, rel=rl, p=.2, hum=0)
        for q, a, pp in ((n - 24, .85, 0), (n - 12, .62, 0), (n - 12, .30, .3)): hit(be, 'tbell' if pp == 0 else 'tbell2', q, t, .95, a * g * (1.7 if last else 1), hum=0, p=pan_ + pp * (-.3 if pan_ > 0 else .3), maxlen=4.0)
        hit(be, 'chime', n, t, .9, .20 * g, hum=0, p=-pan_); hit(be, 'glock', n + 12, t, .9, .07 * g, hum=0); hit(pe, 'timp', x if last else x + 12, t, .74 + .06 * i, (.8 if not last else .82) * g, p=.15, hum=0); boom(b, 2 if last else 1, (.46, .46, .48, .50, .50)[i])
        [hit(ke, 'piano', q, t, .7 + .07 * i, .66 * g, dur=d + .1, rel=.25, hum=0) for q in (*((x - 12,) if last else ()), x, x + 12, n - 12, n)]
    arp(R, R + 4, .25, [0, 2, 4, 6], 62, 'harp', .32, .9); osti(R, R + 3, .25, [0, 2, 1, 3], 62, 'vla_spic', 'vln_spic', .85, .95, .85); gliss(R + 1.5, R + 4, 50, 96, DM, .55); [tom(R + o, .12 + .03 * o, 1.7) for o in (.5, .75, 1.5, 1.75, 2.5, 2.75)]
    for n in ms('D6 A5 F#5 A4'): section(st, 'vln', n, T(R + 4), off - T(R + 4), dyn(), .6, n=2, att=.03, rel=.30, p=-.25)
    for n in ms('D3 A3 D4 F#4 A4'): sus(br, 'tbn' if n < 58 else 'horn', n, T(R + 4), off - T(R + 4), dyn(-.02), .6, att=.015, rel=.30, p=.2, hum=0)
    for n, g in ((A5, .36), (Fs5, .30)): sus(br, 'tpt', n, T(R + 4), off - T(R + 4), dyn(-.10), g, att=.015, rel=.30, p=.2, hum=0)
    roll(m('E3'), R + 2.5, R + 3.93, .25, .6, gg=.95); roll(m('D2'), R + 4.12, OFF, .46, .38, gg=.8)
    return bus, T, H, at, dyn

def saw(f, n, phase=0.0, top=9000):
    """Band-limited saw read from a table; f is a number or one frequency per frame."""
    fm = float(np.max(f)); K = max(1, int(top / fm)); x = np.arange(4097) / 4096 * 2 * np.pi; tab = sum(np.sin(k * x) / k * np.cos(np.pi * k / (2 * K + 2)) ** 2 for k in range(1, K + 1)) * .6; ph = (phase + (np.arange(n) * f / SR if np.isscalar(f) else np.cumsum(f) / SR)) % 1 * 4096; i = ph.astype(int); u = ph - i; return (tab[i] * (1 - u) + tab[i + 1] * u).astype(np.float32)
def colour(bus, T, H, at, dyn, C):
    """Synth pad, sub bass and riser, then the choir built from recorded single singers."""
    f_ = T.f; GA, BU, HA, RI, S, B2, DR, R1, OFF = f_.GA, f_.BU, f_.HA, f_.RI, f_.S, f_.B2, f_.DR, f_.R, H[-1][1]; R = rng(23); R_e = rng(24); pa, ch = bus['pads'], bus['choir']; raw = buf(); hum = np.zeros(N, np.float32)
    for a, b, x, v in H:
        t0, t1 = T(a), T(b); n = int((t1 - t0 + .5) * SR); e = np.minimum(1, np.minimum(np.arange(n) / (.10 * SR), (n - np.arange(n)) / (.45 * SR))) ** 1.3; lev = .72 + .05 * (a - B2) if B2 <= a < DR else 1.0; rr = R
        for q in [x + 12] + v:
            for d, p in ((-.09, -.8), (.08, .8), (0.0, 0)): add(raw, pan(saw(hz(q + d), n, rr.random()) * e, p), t0, .05 * lev)
        f = hz(x); f = f * 2 if f < 34 else f / 2 if f > 66 else f; w = np.sin(2 * np.pi * f * np.arange(n) / SR + .0); add2 = (w + .16 * np.sin(4 * np.pi * f * np.arange(n) / SR)) * e; i = int((t0 + PRE) * SR); i0 = max(0, i); j = min(N, i + n)
        if j > i0: hum[i0:j] += add2[i0 - i:j - i]
    d = dyn()(tt); fc = 220 * 2 ** (4.2 * d ** 1.5); y = sweep_filter(raw, fc, 'lp', slope=2.5); y = hp(y, 140); lfo = 1 + .08 * np.sin(2 * np.pi * .7 * tt); pa += y * (db(-15 + 9 * d) * 3.2 * lfo)[:, None]
    g = curve([(-2, .9), (C['start'], 1.15), (T(GA), .8), (C['drop'] - .16, .8), (C['drop'], 1.35), (T(BU + 3), 1.0), (C['hall'] - .05, 1.0), (C['hall'] + .35, .3), (C['rise'], .35), (C['gate'] - .15, .8), (C['gate'], 1.05), (T(S + 3), .9), (C['build'] - .05, .9), (C['build'] + .2, .65), (T(B2 + 4.5), .75), (C['reveal'] - .15, .75), (C['reveal'], 1.35), (C['lock'], 1.05), (C['ring3'], .95), (C['ring4'], 1.35), (C['end'], 1.2)]); pa += pan(hum * g * .11, 0)
    # riser into the gate: noise and a rising tone that arrives on the tonic
    t0, t1 = C['rise'] + .5, C['gate']; n = int((t1 - t0) * SR); u = np.linspace(0, 1, n); z = R.normal(size=(n, 2)).astype(np.float32); r = sweep_filter(z, 500 * 2 ** (3.6 * u ** 1.4), 'bp') * (u ** 2.6 * .16)[:, None]
    tone = saw(hz(62 + 12 * u ** 1.6), n) + saw(hz(62.12 + 12 * u ** 1.6), n) + .7 * saw(hz(69 + 12 * u ** 1.6), n); r += pan(sweep_filter(tone, 300 * 2 ** (3.2 * u), 'lp') * (u ** 2.2) * .045, 0); add(pa, fade(r, .05, .035), t0)
    # risers over the end of the lake and of the long build: each breaks off in the gap before the hit
    for t0, t1 in ((T(GA) + .1, C['drop'] - .14), (T(B2 + 2.5), C['reveal'] - .14)):
      n = int((t1 - t0) * SR); u = np.linspace(0, 1, n); r = sweep_filter(R_e.normal(size=(n, 2)).astype(np.float32), 420 * 2 ** (3.7 * u ** 1.3), 'bp') * (u ** 2.4 * .17)[:, None]
      tone = saw(hz(60 + 12 * u ** 1.6), n) + saw(hz(60.12 + 12 * u ** 1.6), n) + .7 * saw(hz(67 + 12 * u ** 1.6), n); r += pan(sweep_filter(tone, 300 * 2 ** (3.2 * u), 'lp') * (u ** 2.2) * .045, 0); add(pa, fade(r, .05, .03), t0)
    # ---- choir
    B.load('choir'); F = [a for a in B.r['choir'] if a['who'][0] == 'f']; M = [a for a in B.r['choir'] if a['who'][0] == 'm']
    def sing(q, t, dur, dy, g, voices=5, att=.16, rel=.3, spread=.6):
        pool = sorted(F if q >= 58 else M, key=lambda a: abs(a['midi'] - q) + R.uniform(0, 1.2) + max(0, .9 - a['n'] / SR) * 2); used = []
        for a in pool:
            if a['who'] in used: continue
            i = len(used); used.append(a['who']); voice(ch, a, q, t + R.uniform(0, .035), dur, dy, g / voices ** .5, att, rel, spread * (2 * i / (voices - 1) - 1) if voices > 1 else 0, R)
            if len(used) == voices: break
    def words(b0, b1, notes, dy, g, **k):
        for q in notes: sing(q, T(b0), T(b1) - T(b0) + .12, dy, g, **k)
    dy = dyn(-.05)
    V = [(0, GA, 'D3 A3 F#4 A4 D5 F#5', 1.1), (GA, 3, 'G2 B3 D4 F#4 B4', .95), (3, BU - .25, 'C3 G3 E4 G4 C5 E5', 1.1)]
    V += [(S + a, S + b, n, g) for a, b, n, g in [(0, 1.5, 'D3 A3 F#4 A4', .6), (1.5, 3, 'D3 B3 E4 G#4', .6), (3, 4.5, 'B2 B3 D4 F#4', .6), (4.5, 6, 'G2 G3 D4 B4', .65), (6, 7, 'E3 B3 G4 B4', .65), (7, 7.5, 'A2 A3 E4 C#5', .7), (7.5, 9, 'B2 B3 F#4 D5', .75), (9, 10, 'G2 B3 G4 D5', .8), (10, 10.5, 'A2 C#4 E4 A4', .85), (10.5, 12, 'A2 D4 E4 A4 D5', .9)]]
    V += [(HA, RI, 'F#2 A3 D4 F#4 A4', .85), (RI, RI + 1, 'G2 B3 D4 G4 B4', .85), (RI + 1, RI + 2, 'A2 C#4 E4 A4', .9), (RI + 2, RI + 3, 'Bb2 D4 F4 Bb4 D5', .95), (RI + 3, S, 'C3 E4 G4 C5 E5', 1.0)]
    V += [(BU + a, BU + b, n, g) for a, b, n, g in [(0, 2, 'D3 A3 F#4 A4 D5', .95), (2, 3, 'F#2 A3 F#4 A4 D5', .95), (3, 5, 'G#2 B3 E4 G#4 E5', .95), (5, 6, 'A2 A3 C#4 E4 A4', .95), (6, 7, 'F#2 A3 F#4 A4 D5', .95), (7, 8, 'G2 B3 G4 B4 D5', 1.0), (8, 9, 'G#2 B3 G#4 B4 E5', 1.0), (9, 10, 'A2 C#4 A4 C#5 E5', 1.05)]]
    V += [(B2, B2 + 1.5, 'B2 F#4 A4 D5', .75), (B2 + 1.5, B2 + 3, 'B2 E4 G#4 B4', .8), (B2 + 3, B2 + 4.5, 'G2 B3 D4 F#4 B4', .9), (B2 + 4.5, DR - .25, 'C3 G3 E4 G4 C5 E5', 1.05)]
    V += [(DR, R1 - 1, 'D3 A3 D4 F#4 A4 D5', 1.2), (R1 - 1, R1 - .5, 'G#2 B3 E4 G#4 B4 E5', 1.1), (R1 - .5, R1, 'A2 A3 E4 A4 C#5 E5', 1.1)]
    V += [(R1, R1 + 1, 'Bb2 F3 D4 F4 D5', .85), (R1 + 1, R1 + 2, 'C3 F3 C4 A4 C5', .95), (R1 + 2, R1 + 3, 'D3 G3 D4 B4 D5', 1.05), (R1 + 3, R1 + 4, 'E3 A3 C#4 A4 C#5 E5', 1.1), (R1 + 4, OFF, 'D3 A3 D4 F#4 A4 D5 F#5', 1.25)]
    for a, b, notes, g in V: words(a, b, ms(notes), dy, g, att=.05 if a in (0, BU, S, DR, R1 + 4) else .14 if b - a > .6 else .08)
def voice(bus, a, q, t, dur, dy, g, att, rel, p, R):
    """One singer on one note. Larger pitch moves get a fixed filter that puts the vowel's formants back where the singer had them."""
    d = q - a['midi'] + R.normal(0, .06); r = 2 ** (d / 12); n = int((att + dur + rel) * SR); tm = np.arange(n) / SR + t - att; s0 = int(R.uniform(0, min(.3 * a['hold'], .35 * SR))); B.load('choir'); x = B.raw('choir', a, s0, int(n * r) + 16); y = B.shift(x, r, n)
    if abs(d) > .8:
        W = 2048; seg = y[:, 0]; k = max(1, len(seg) // W); S = np.mean([np.abs(np.fft.rfft(seg[i * W:i * W + W] * np.hanning(W), W)) if len(seg) >= i * W + W else 0 for i in range(k)], 0) + 1e-7; c = np.fft.irfft(np.log(S)); w = 60; c[w:-w] = 0; env_ = np.fft.rfft(c).real; f = np.arange(W // 2 + 1); want = np.interp(f * r, f, env_); H_ = np.exp(np.clip(want - env_, -1.6, 1.6)); h = np.fft.fftshift(np.fft.irfft(H_)) * np.hanning(W); y = oaconvolve(y, h[:, None].astype(np.float32), axes=0)[W // 2:W // 2 + n]
    e = np.minimum(1, np.arange(n) / (att * SR)); e = (.5 - .5 * np.cos(np.pi * e)); m_ = int(rel * SR); e[-m_:] *= np.linspace(1, 0, m_) ** 1.5; dv_ = np.clip(dy(tm), 0, 1); add(bus, pan((y * a['gain'] * (e * db(-24 * (1 - dv_)) * g)[:, None]).astype(np.float32), p, .4), t - att)
