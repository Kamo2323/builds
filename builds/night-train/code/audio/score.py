"""The waltz. One theme: a rising fifth, then a turn that curls back (D A, G F E F), repeated a step lower.
Harmony is one long chain: Dm in the dining car, falling fifths F Bb Eb Ab to Db for the sea, D7 into Gm for the library,
a deceptive slip to Eb for the observatory, the same chain down to A7, Dm for the valley, and D major when the aurora ignites."""
from functools import lru_cache
from instruments import *
from cues import *
H = CUE['engine_pass']; W = CUE['window']
@lru_cache(None)
def IR(k):
    return dict(hall=lambda: room((2.3, 2.0, 1.0), .020, 24, 1, .5, 3), small=lambda: room((.6, .5, .32), .003, 7, .95, .6, 4), glass=lambda: room((1.1, 1.5, 1.1), .009, 14, 1.15, .6, 5), deep=lambda: room((4.2, 3.2, .8), .03, 40, .6, .3, 6),
                nave=lambda: room((4.4, 4.0, 1.8), .032, 42, .95, .35, 7), dome=lambda: room((2.6, 3.3, 2.2), .026, 30, 1.1, .35, 8), valley=lambda: room((2.6, 2.4, 1.1), .03, 34, 1, .35, 9))[k]()
def line(s, bar0, v=.6, oct=0, art=1., seed=0, grid=None, hum=.006, dyn=None):
    """'D5:1 A5:2 -:1' -> notes from bar0 (lengths in beats). Downbeats lean, weak notes give a little."""
    r = np.random.default_rng(abs(seed + int(bar0 * 7))); b = bar0 * 3; out = []; G = grid or (lambda x: x * BEAT)
    for tok in s.replace('|', ' ').split():
        p, l = tok.split(':'); l = float(l)
        if p != '-': t = G(b); L = G(b + l) - t; a = v * (1.06 if abs(b % 3) < .01 else .96 if b % 1 < .01 else .88) * r.uniform(.94, 1.05) * (dyn(t) if dyn else 1); out.append((t + r.normal(0, hum), L * art, m(p) + 12 * oct, float(np.clip(a, .02, 1))))
        b += l
    return out
class Mix:
    """Layers with explicit loudness: each is measured where it plays and set to its target, so balance is never a guess."""
    def __init__(s): s.dry = np.zeros((N, 2), np.float32); s.wet = np.zeros((N, 2), np.float32)
    def lay(s, fn, target, a, b, send=-6., shape=None, eq=None):
        st = Stem(); fn(st); x = st.x if eq is None else eq(st.x).astype(np.float32)
        g = db(target - loud(x, a, b))
        if shape is not None: x = x * shape[:, None].astype(np.float32)
        s.dry += (x * g).astype(np.float32); s.wet += (x * g * db(send)).astype(np.float32); return s
    def out(s, ir, wet=0., hall=None):
        y = s.dry + reverb(s.wet, IR(ir)) * db(wet)
        if hall is not None: y = y + reverb(s.wet, IR('hall')) * db(hall)
        return y.astype(np.float32)
    def split(s, ir, wet, t, gate):
        """Like out(), but the room's tail from before time t follows `gate`, so a hush is really quiet."""
        k = (tN < t)[:, None]; return (s.dry + (reverb(s.wet * k, IR(ir)) * gate[:, None] + reverb(s.wet * ~k, IR(ir))) * db(wet)).astype(np.float32)
tN = np.arange(N) / SR
def ramp(*k): return env(tN, k)
def muffle_after(x, t, f=420, keep=.5, ms=.05):
    """From time t the sound is heard through a wall."""
    k = np.clip((tN - t + ms * .6) / ms, 0, 1)[:, None]; k = k * k * (3 - 2 * k); return (x * (1 - k) + lp(x, f, 2) * k * keep).astype(np.float32)
def roll(st, a, b, p='D2', v0=.08, v1=.8, rate=15, pan=.15, pw=1.6):
    r = np.random.default_rng(int(a * 100)); t = a
    while t < b: u = (t - a) / (b - a); timpani(st, t, p, (v0 + (v1 - v0) * u ** pw) * r.uniform(.85, 1.1), .5, pan); t += 1 / rate * r.uniform(.9, 1.1)
# ================================================================ opening
def opening():
    G = lambda k: H + (k * BEAT if k < 0 else k * (7.5 - H) / 5); X = Mix(); cr = ramp((0, .5), (2.0, .62), (3.6, .85), (H, 1.35), (H + .1, 1.0), (7, 1.1)); L = lambda s, k, v=.6, **q: line(s, k / 3, v, grid=G, **q)
    grow = lambda t: np.interp(t, [0, 2, H], [.35, .55, 1.15])
    X.lay(lambda s: (bowed(s, [(.05, H - .1, 'D1', .55)], 'cb', 4, 1, atk=.9), bowed(s, [(.05, H - .1, 'D2', .5)], 'vc', 4, 2, atk=1.1), bowed(s, L('A2:3 Bb2:1.5 A2:2.3', -7, .5, dyn=grow), 'vc', 3, 3, atk=.4)), -19, 2, 4.4, -6, cr)
    X.lay(lambda s: (bowed(s, L('D4:1 D4:1 E4:1 E4:1', -4, .5, dyn=grow), 'va', 4, 4, tremolo=.8, atk=.3), bowed(s, L('F4:1 G4:1 G4:1 A4:1', -4, .5, dyn=grow), 'vn2', 5, 5, tremolo=.8, atk=.3), bowed(s, L('A4:1 Bb4:1 B4:1 C#5:1', -4, .5, dyn=grow), 'vn1', 6, 6, tremolo=.8, atk=.3)), -20, 3, 4.4, -5, cr)
    X.lay(lambda s: (brass(s, L('D3:1 A3:2', -6, .42), 'horn', 3, 1, atk=.10), brass(s, L('D4:1 A4:1.9', -3, .72), 'horn', 4, 2, atk=.08), brass(s, L('D3:1 A3:1.9', -3, .70), 'trombone', 3, 3, pan=.3), brass(s, L('F3:1 G3:1.9', -3, .6), 'trombone', 1, 4, pan=.4)), -17, 2.7, 4.4, -5)
    X.lay(lambda s: ([timpani(s, G(k), 'D2', v) for k, v in ((-7, .28), (-5, .18), (-4, .36), (-3, .45), (-3 + 2 / 3, .3))], roll(s, G(-2), H - .17, 'D2', .15, .9)), -19, 2, 4.45, -7)
    # the pass: everything lands on the plough
    X.lay(lambda s: (timpani(s, H, 'D2', 1, 1.3), bassdrum(s, H, 1, 1.3), cymbal(s, H, 1.8, .6)), -10.5, H, H + .6, -6)
    X.lay(lambda s: ([brass(s, [(H - .015, .95, p, .95)], k, n, i + 20, pan=q, atk=.03) for i, (p, k, n, q) in enumerate([('D2', 'tuba', 1, .2), ('A2', 'trombone', 2, .4), ('D3', 'trombone', 2, .3), ('F3', 'horn', 3, -.4), ('A3', 'horn', 3, -.3)])], bowed(s, [(H, .9, 'D5', .95)], 'vn1', 6, 7, atk=.03), bowed(s, [(H, .9, 'F4', .95)], 'vn2', 5, 8, atk=.03)), -12.5, H, H + 1, -5)
    # the run back along the coaches
    ost = 'D3:.25 A3:.25 D4:.25 A3:.25 D3:.25 A3:.25 F4:.25 A3:.25 D3:.25 Bb3:.25 F4:.25 Bb3:.25 G3:.25 Bb3:.25 D4:.25 Bb3:.25 A3:.125 C#4:.125 E4:.125 G4:.125'
    X.lay(lambda s: (bowed(s, L(ost, 0, .62, art=.62), 'va', 5, 9, legato=False, atk=.02, rel=.06), bowed(s, L(ost, 0, .62, art=.62, oct=-1), 'vc', 5, 10, legato=False, atk=.02, rel=.06), bowed(s, L('D2:.9 -:.1 D2:.9 -:.1 Bb1:.9 -:.1 G1:.9 -:.1 A1:.5', 0, .7), 'cb', 4, 11, legato=False, atk=.04)), -15.5, 5, 6.9, -7)
    X.lay(lambda s: (bowed(s, L('-:.5 G5:.25 F5:.25 E5:.5 F5:.5 F5:.25 E5:.25 D5:.5 E5:.25 C#5:.25 D5:.125 E5:.125 F5:.125 G5:.125 A5:.125 B5:.125 C#6:.125', 0, .8, art=.95), 'vn1', 8, 12, atk=.03, rel=.08), bowed(s, L('-:.5 G4:.25 F4:.25 E4:.5 F4:.5 F4:.25 E4:.25 D4:.5 E4:.25 C#4:.25 D4:.125 E4:.125 F4:.125 G4:.125 A4:.125 B4:.125 C#5:.125', 0, .8, art=.95), 'vn2', 6, 13, atk=.03, rel=.08)), -15.5, 5, 6.9, -6)
    return muffle_after(X.out('hall', -2), W, 380, .2)
# ================================================================ dining car: piano trio and celesta
def dining():
    X = Mix(); P = [(4, ('D2', 'D3'), ('A3', 'D4', 'F4')), (5, ('Bb1', 'Bb2'), ('F3', 'A3', 'D4')), (6, ('A1', 'A2'), ('G3', 'C4', 'E4')), (7, ('G1', 'G2'), ('F3', 'Bb3', 'D4'))]
    def pno(s):
        r = np.random.default_rng(4); h = lambda q: r.normal(0, q); piano(s, bar(3, 2.52), .3, 'A3', .34); piano(s, bar(3, 2.76), .3, 'C#4', .38)
        for b, lo, ch in P:
            for p in lo: piano(s, bar(b) + h(.005), BEAT * .95, p, .56 + h(.03))
            for q in (1, 2):
                if b == 7 and q == 2: ch = ('E3', 'Bb3', 'D4'); [piano(s, bar(7, 2) + h(.005), BEAT, p, .5) for p in ('C2', 'C3')]
                for i, p in enumerate(ch): piano(s, bar(b, q) + .009 * i + .012 * (q == 1) + h(.004), BEAT * .55, p, (.40 if q == 1 else .36) + h(.03))
    def rh(s):
        r = np.random.default_rng(8)
        for b, ns in ((5, 'D5 F5 A5 C6 F5 A5'), (6, 'E5 G5 C6 E6 G5 C6'), (7, 'D5 F5 Bb5 D6 E5 Bb5')):
            for i, p in enumerate(ns.split()): piano(s, bar(b, i / 2) + r.normal(0, .007), .5, p, .26 + .03 * (i == 0) + r.normal(0, .025))
    mel = 'D5:1 A5:2 | G5:.5 F5:.5 E5:1 F5:1 | C5:1 G5:2 | F5:.5 E5:.5 D5:1 E5:1'
    X.lay(pno, -23, 7.6, 14.8, -7); X.lay(rh, -29, 9.4, 14.8, -5)
    X.lay(lambda s: bowed(s, [(bar(3, 2.45), .33, 69, .42)] + line(mel, 4, .66, dyn=lambda t: np.interp(t, [7.5, 11.5, 15], [1.08, 1.12, 1.0])), 'solo', 1, 21, vib=1.25, atk=.08), -18.2, 7.6, 14.8, -6)
    X.lay(lambda s: bowed(s, line('A2:1 F3:2 | D3:2 F3:1 | E3:1.5 D3:.5 C3:1 | Bb2:1 D3:1 C3:1', 4, .5), 'solovc', 1, 22, vib=1.1, atk=.1), -24.5, 7.6, 14.8, -6)
    def cel(s):
        r = np.random.default_rng(12); t0 = CUE['banquet']; run = 'A5 D6 F6 A6 D7 F7'.split()
        for i, p in enumerate(run): celesta(s, t0 + i * .052, p, .30 + .05 * i, pan=-.4 + .16 * i)
        pat = {4: 'A7 F7 D7', 5: 'F6 A6 D7 F7 A6 D7 F6 A6 C7 F7 D7 A6', 6: 'G6 C7 E7 G7 C7 E7 G6 C7 E7 C7 G7 E7', 7: 'F6 Bb6 D7 F7 Bb6 D7 F6 Bb6 E7 C7 G7 Bb7'}
        for b, q in pat.items():
            q = q.split(); st = 2.25 if b == 4 else 0
            for i, p in enumerate(q): celesta(s, bar(b, st + i * .25) + r.normal(0, .006), p, r.uniform(.22, .42) * (1.25 if i % 4 == 0 else 1), pan=.55 * np.sin(i * 1.9 + b))
        for t, l, p, v in line('G6:.5 F6:.5 E6:1 F6:1 | C6:1 G6:2 | F6:.5 E6:.5 D6:1 E6:1', 5, .55): celesta(s, t, p, v, 1.2, .05)
    X.lay(cel, -24, 9.4, 14.8, -3); g = lambda t: np.interp(t, [8.5, 11, 15], [.15, .7, 1])
    X.lay(lambda s: (bowed(s, line('D4:3 | D4:3 | E4:3 | D4:2 E4:1', 4, .4, dyn=g), 'va', 4, 23, mute=True, atk=.4), bowed(s, line('F4:3 | A4:3 | G4:3 | F4:2 G4:1', 4, .4, dyn=g), 'vn2', 5, 24, mute=True, atk=.4), bowed(s, line('A4:3 | D5:3 | C5:3 | Bb4:2 Bb4:1', 4, .4, dyn=g), 'vn1', 6, 25, mute=True, atk=.4)), -28, 11, 14.8, -2)
    return X.out('small', -4, -9)
# ================================================================ greenhouse: harp, kalimba, flute
def greenhouse():
    X = Mix(); CH = {8: ('F2', 'C3 F3 A3 C4 G4'), 9: ('Bb1', 'F3 Bb3 D4 F4 A4'), 10: ('Eb2', 'Bb2 G3 Bb3 C4 F4'), 11: ('Ab1', 'Eb3 Ab3 C4 Eb4 G4')}
    def hp1(s):
        r = np.random.default_rng(3)
        for b, (lo, up) in CH.items():
            up = up.split(); harp(s, bar(b) + r.normal(0, .004), lo, .62); seq = [0, 1, 2, 3, 4, 3, 2, 1] if b % 2 else [0, 1, 2, 3, 4, 2, 3, 1]
            for i, k in enumerate(seq): harp(s, bar(b, (i + 1) / 3) + r.normal(0, .007), up[k], .34 + .06 * (k == 4) + r.normal(0, .03))
        for t, p0 in zip(CUE['flowers'], ((65, 'F G A C D'), (70, 'Bb C D F G'), (63, 'Eb F G Bb C'))):   # a glissando opens each flower
            sc = sorted(x for o in range(4, 8) for x in (m(q + str(o)) for q in p0[1].split()) if p0[0] <= x <= p0[0] + 26)
            for i, x in enumerate(sc): harp(s, t - .30 + .032 * i, x, .20 + .012 * i, pan=-.5 + i / len(sc))
    mel = 'F5:1 C6:2 | Bb5:.5 A5:.5 G5:1 A5:1 | Eb5:1 Bb5:2 | Ab5:.5 G5:.5 F5:1 G5:1'
    def kal(s):
        r = np.random.default_rng(5); P = {8: 'C5 F5 A4 C5 G5 C5', 9: 'D5 F5 A4 D5 F5 A4', 10: 'Bb4 F5 G4 Bb4 F5 C5', 11: 'C5 Eb5 G4 C5 Eb5 G4'}
        for b, q in P.items():
            for i, p in enumerate(q.split()): kalimba(s, bar(b, i / 2 + (.02 if i % 2 else 0)) + r.normal(0, .006), p, (.6 if i in (0, 3) else .4) * r.uniform(.85, 1.1), pan=-.35 + .12 * (i % 3))
            kalimba(s, bar(b, 1.75), q.split()[2], .3, pan=.2); kalimba(s, bar(b), CH[b][1].split()[1], .55, pan=-.2)
    X.lay(hp1, -20.5, 15.1, 22.3, -5); X.lay(kal, -22.5, 15.1, 22.3, -4)
    X.lay(lambda s: [harp(s, t, p, v, 1, -.05) for t, l, p, v in line(mel, 8, .62)], -22.5, 15.1, 22.3, -4)
    X.lay(lambda s: flute(s, [(bar(7, 2.5), .3, 'E5', .3)] + line(mel, 8, .6), seed=2), -21.5, 15.1, 22.3, -2.5)
    X.lay(lambda s: (bowed(s, line('C4:3 | D4:3 | D4:3 | C4:3', 8, .4), 'va', 4, 31, mute=True, atk=.35), bowed(s, line('A4:3 | F4:3 | G4:3 | Eb4:3', 8, .4), 'vn2', 5, 32, mute=True, atk=.35), bowed(s, line('G5:3 | F5:3 | F5:3 | C5:3', 8, .32), 'vn1', 6, 33, mute=True, atk=.35)), -27.5, 15.3, 22.3, -1)
    X.lay(lambda s: [pizz(s, bar(b), p, .6, 'cb') or pizz(s, bar(b, 2), q, .35, 'vc') for b, p, q in ((8, 'F2', 'C3'), (9, 'Bb1', 'F2'), (10, 'Eb2', 'Bb2'), (11, 'Ab1', 'Eb3'))], -26, 15, 22.3, -7)
    return X.out('glass', -3, -9)
# ================================================================ under the sea: choir and glass, heard through water
def sea():
    X = Mix(); q = CUE['shark_hush']; S = CUE['shark']; hush = ramp((0, 1), (q - .25, 1), (q + .15, .10), (S - .3, .015), (S - .02, .015), (S, 1), (N / SR, 1)); low = lambda f: (lambda x: lp(x, f, 2))
    n = lambda t0, t1, ps, v: [(t0, t1 - t0, p, v * k) for p, k in ps]
    def ch(s):
        choir(s, n(bar(12) - .15, bar(13), (('Db3', 1), ('Ab3', .8), ('F4', .75), ('Ab4', .55)), .6), 'oo', 5, 1); choir(s, n(bar(13) - .1, q + .1, (('Gb3', 1), ('Db4', .8), ('F4', .7), ('Bb4', .6)), .62), 'oo', 5, 2)
        choir(s, n(S + .55, bar(15), (('Eb3', 1), ('Gb3', .8), ('Bb3', .75)), .45), 'mm', 5, 3, atk=.7); choir(s, n(bar(15) - .05, bar(15, 1.6), (('Eb3', 1), ('G3', .8), ('C4', .8), ('A4', .6)), .6), 'oo', 5, 4); choir(s, n(bar(15, 1.5), bar(16) + .05, (('D3', 1), ('F#3', .8), ('C4', .8), ('A4', .8), ('D5', .55)), .85), 'ah', 5, 5, atk=.5, rel=.4)
    wat = ramp((0, 1), (N / SR, 1))
    X.lay(ch, -20, 22.7, 25.3, -2, hush, low(1500))
    X.lay(lambda s: glassharm(s, line('Db5:1 Ab5:2.1 | Gb5:.5 F5:.5 Eb5:.6', 12, .6) + [(bar(15), .6, 'Eb5', .4), (bar(15, 1), .6, 'C5', .45), (bar(15, 2), .6, 'D5', .55), (bar(15, 2.02), .6, 'A5', .35)], seed=1), -18.3, 22.7, 25.3, 0, hush, low(3200))
    X.lay(lambda s: [harp(s, bar(12, i / 3) + .01 * np.sin(i), p, .28) for i, p in enumerate('Db3 Ab3 Db4 F4 Ab4 Db5 F5 Db5 Ab4 Gb3 Db4 F4 Bb4 Db5 F5'.split())], -26, 22.6, 25.3, 0, hush, low(900))
    X.lay(lambda s: (bowed(s, [(bar(12), 1.9, 'Db2', .5), (bar(13), 1.4, 'Gb1', .5)], 'cb', 4, 41, atk=.4), bowed(s, [(S + .3, bar(15) - S - .3, 'Eb1', .5), (bar(15), .95, 'A1', .5), (bar(15, 1.5), .95, 'D2', .7)], 'cb', 4, 42, atk=.3), bowed(s, [(S + .5, bar(15) - S - .5, 'Bb2', .4), (bar(15), .95, 'A2', .5), (bar(15, 1.5), .95, 'A2', .7)], 'vc', 4, 43, atk=.4, tremolo=.5)), -25, 22.7, 25.3, -4, hush, low(800))
    # the shark: low brass, basses, drum
    X.lay(lambda s: ([brass(s, [(S, 1.0, p, .95)], k, c, 50 + i, pan=a, atk=.03, rel=.5) for i, (p, k, c, a) in enumerate((('Eb1', 'tuba', 2, .1), ('Eb2', 'trombone', 3, .3), ('A2', 'trombone', 2, .4), ('Bb2', 'horn', 3, -.4)))], bassdrum(s, S, 1, 1.6), timpani(s, S, 'Eb2', 1, 1.2), bowed(s, [(S, 1.2, 'Eb1', 1)], 'cb', 5, 44, atk=.02, rel=.6)), -13.5, S, S + 1, -4, None, low(1300))
    y = X.split('deep', -1, S - .01, ramp((0, 1), (q, 1), (q + .3, .22), (S - .3, .05), (S, .03), (S + .5, 0), (N / SR, 0))); k = ramp((0, 1), (bar(15, 1), 1), (bar(16) - .1, 0), (N / SR, 0))[:, None]; return (lp(y, 1900, 1) * k + y * (1 - k)).astype(np.float32)   # the water clears as the library door nears
# ================================================================ library: pipe organ, strings climb and fall
def library():
    X = Mix(); pk = CUE['peak']; dv, de = CUE['dive'], CUE['dive_end']; full = ((8, 1), (4, .75), (2, .5), (1.33, .22)); r = np.random.default_rng(2)
    def org(s):
        n = lambda t0, t1, ps, v=.6: [(t0, t1 - t0, p, v) for p in ps.split()]
        organ(s, n(bar(16) - .02, bar(17), 'G3 Bb3 D4', .55), ((8, 1), (4, .5)), 1); organ(s, line('G4:1 D5:2 | C5:.5 Bb4:.5 A4:1 C5:.97', 16, .8), ((8, 1), (4, .7), (2, .35)), 2, reed=.35)
        organ(s, n(bar(17), bar(17, 1), 'G3 Bb3 Eb4', .6) + n(bar(17, 1), bar(17, 2), 'A3 C4 F4', .66) + n(bar(17, 2), bar(18), 'A3 C4 D4 F#4', .74), full, 3); organ(s, n(bar(18), dv + .05, 'G3 B3 D4 G4 B4 D5 G5', .80), full + ((1, .16),), 4, reed=.30)
        for i, ps in enumerate(('E4 G4 Bb4 C#5', 'Eb4 G4 A4 C5', 'C4 Eb4 F#4 A4', 'Bb3 C#4 E4 G4', 'A3 C4 Eb4 F#4')): t = dv + i * .51; organ(s, n(t, t + .50, ps, .62 - .085 * i), full[:4 - min(2, i // 2)], 5 + i, reed=.15 if i < 2 else 0)
        organ(s, n(de - .02, bar(20) + .1, 'F#3 C4 D4', .30), ((8, 1),), 12)
    def ped(s):
        for a, b, p, v in ((bar(16), bar(17), 'G1', .8), (bar(17), bar(17, 1), 'Eb2', .8), (bar(17, 1), bar(17, 2), 'F2', .85), (bar(17, 2), bar(18), 'F#2', .9), (bar(18), dv, 'G1', 1), (dv, de, 'D2', .7), (de, bar(20) + .05, 'D1', .5)): organ(s, [(a, b - a, p, v), (a, b - a, m(p) + 12, v * .6)], ((8, 1), (4, .35)), 30, reed=.12)
    up = [bar(16, i / 2) for i in range(6)] + [bar(17, i / 4) for i in range(12)]; pit = 'G3 A3 Bb3 C4 D4 Eb4 G4 A4 Bb4 C5 C5 D5 Eb5 F5 F#5 G5 A5 C6'.split(); dn = 'D6 C6 Bb5 A5 G5 F#5 Eb5 D5 C5 Bb4 A4 G4 F#4 Eb4 D4 C4 Bb3 A3 G3 F#3 Eb3 D3'.split()
    tup = [(t, (up + [bar(18)])[i + 1] - t, p, .45 + .45 * i / 17) for i, (t, p) in enumerate(zip(up, pit))]; u = np.linspace(0, 1, len(dn) + 1); td = dv + (de - dv) * (u * .75 + .25 * u ** 1.8)
    down = lambda sh, k=0: [(td[i], td[i + 1] - td[i], m(p) + sh, .92 - .62 * (i / len(dn)) ** 1.3) for i, p in enumerate(dn) if i >= k]
    X.lay(org, -17.5, 30.2, 36.5, -3); X.lay(ped, -21, 30.2, 36.5, -4)
    X.lay(lambda s: (bowed(s, tup + [(bar(18), pk - bar(18), 'D6', .9), (pk, dv - pk, 'D6', 1)], 'vn1', 8, 51, atk=.035, rel=.12), bowed(s, [(t, l, m(p) - (12 if i > 5 else 0), v) for i, (t, l, p, v) in enumerate(tup)] + [(bar(18), dv - bar(18), 'B5', .95)], 'vn2', 7, 52, atk=.035, rel=.12)), -17.5, 31.5, 34.4, -4)
    X.lay(lambda s: (bowed(s, [(t, l, m(p) - 12, v) for t, l, p, v in tup[4:]] + [(bar(18), dv - bar(18), 'G4', .95)], 'va', 5, 53, atk=.035), bowed(s, line('G2:3 | Eb3:1 F3:1 F#3:1', 16, .6) + [(bar(18), dv - bar(18), 'D3', .95)], 'vc', 5, 54, atk=.1), bowed(s, line('G1:3 | Eb2:1 F2:1 F#1:1', 16, .6) + [(bar(18), dv - bar(18), 'G1', .95)], 'cb', 4, 55, atk=.1)), -21, 30.2, 34.4, -5)
    X.lay(lambda s: (bowed(s, down(0), 'vn1', 8, 56, atk=.02, rel=.08), bowed(s, down(-3), 'vn2', 7, 57, atk=.02, rel=.08), bowed(s, down(-12, 5), 'va', 5, 58, atk=.02, rel=.08), bowed(s, down(-12, 11), 'vc', 5, 59, atk=.02, rel=.08)), -18, dv, de, -4)
    X.lay(lambda s: (brass(s, line('Bb3:1 A3:1 D4:1', 17, .7), 'horn', 4, 9), brass(s, [(bar(18), dv - bar(18), 'D4', .9), (bar(18), dv - bar(18), 'G4', .9)], 'horn', 3, 10), brass(s, [(bar(18), dv - bar(18), 'B3', .8), (bar(18), dv - bar(18), 'G3', .8)], 'trombone', 2, 11, pan=.35)), -20, 32, 34.4, -4)
    X.lay(lambda s: (roll(s, bar(17), bar(18) - .03, 'D2', .12, .8), timpani(s, bar(18), 'G2', .95, 1.2), bassdrum(s, bar(18), .8), cymbal(s, bar(18), 1.6, .75, 1.6), timpani(s, dv, 'D2', .8), timpani(s, de, 'D2', .35)), -21, 32, 35, -4)
    return X.out('nave', -3.5)
# ================================================================ observatory: music box among the stars
def observatory():
    X = Mix(); sun = CUE['sun']; mel = 'Eb6:1 Bb6:2 | Ab6:.5 G6:.5 F6:1 G6:1 | Db6:1 Ab6:2 | Gb6:.5 F6:.5 Eb6:1 E6:1'; r = np.random.default_rng(6)
    A = {20: 'Eb5 G5 Bb5 F6 Bb5 G5', 21: 'C5 Eb5 G5 C6 G5 Eb5', 22: 'Db5 F5 Ab5 Eb6 Ab5 F5', 23: 'Bb4 Db5 F5 Bb5 A4 G5'}
    def mb(s):
        for t, l, p, v in line(mel, 20, .68, hum=.004): musicbox(s, t, p, v, 1, .05)
    def arp(s):
        for b, q in A.items():
            for i, p in enumerate(q.split()): musicbox(s, bar(b, i / 2) + r.normal(0, .005) + .008 * (i % 2), p, .33 * r.uniform(.85, 1.12), 1, -.35 + .14 * i)
        for b, p in ((20, 'Eb4'), (21, 'Ab4'), (22, 'Db4'), (23, 'Gb4')): musicbox(s, bar(b), p, .45, 1, -.2)
    bl = ramp((0, 0), (37.3, .35), (sun - .35, .4), (sun + .05, 1.15), (sun + 1.2, .85), (42, 1.0), (45, 1.15), (46.5, 1), (N / SR, 1))
    X.lay(mb, -18.5, 37.6, 44.8, -3); X.lay(arp, -25.5, 37.6, 44.8, -2.5)
    X.lay(lambda s: (bowed(s, line('Bb5:3 | C6:3 | Ab5:3 | Bb5:2 C#6:1', 20, .42), 'vn1', 8, 61, atk=.5, rel=.4, vib=.8), bowed(s, line('G5:3 | G5:3 | F5:3 | F5:2 G5:1', 20, .42), 'vn2', 7, 62, atk=.5, rel=.4, vib=.8), bowed(s, line('Eb5:3 | Eb5:3 | Ab4:3 | Db5:2 E5:1', 20, .4), 'va', 5, 63, atk=.5, rel=.4)), -24.5, 39, 44.8, -1.5, bl)
    X.lay(lambda s: (bowed(s, [(sun - .05, bar(21) - sun, 'Eb2', .6)] + line('Ab2:3 | Db2:3 | Gb2:2 A2:1', 21, .55), 'vc', 5, 64, atk=.25, rel=.3), bowed(s, [(sun - .05, bar(21) - sun, 'Eb1', .6)] + line('Ab1:3 | Db2:3 | Gb1:2 A1:1', 21, .55), 'cb', 4, 65, atk=.25, rel=.3), brass(s, [(sun, bar(21) - sun, 'G3', .45), (sun, bar(21) - sun, 'Bb3', .45)] + line('C4:3 | Ab3:3 | Bb3:2 A3:1', 21, .42), 'horn', 2, 66, atk=.3)), -25.5, 39, 44.8, -3)
    X.lay(lambda s: choir(s, [(sun - .2, 1.2, 'G4', .5), (sun - .2, 1.2, 'Bb4', .5)] + line('Eb4:3 | F4:3 | F4:2 E4:1', 21, .5) + line('C5:3 | Ab4:3 | Bb4:2 A4:1', 21, .5), 'oo', 4, 67, atk=.4), -27.5, 39, 44.8, 0)
    X.lay(lambda s: [glock(s, t, p, v, 1, a) for t, p, v, a in ((sun, 'Eb7', .5, 0), (sun + .16, 'Bb7', .4, .5), (sun + .31, 'G7', .35, -.5), (bar(21, 2), 'C7', .3, .6), (CUE['galaxy'], 'Ab7', .4, -.4), (bar(22, 1.5), 'F7', .3, .4), (bar(23, .5), 'Bb7', .3, -.6), (bar(23, 2), 'E7', .4, .3))], -28, 38.6, 44.8, 1)
    return X.out('dome', -2)
# ================================================================ valley and aurora: full orchestra
def _crescendo(t): return np.interp(t, [45, 48.5, 51, 52.4, 52.5, 55.6, 57.5], [.46, .56, .70, .92, 1.0, 1.05, .9])
A0 = CUE['aurora']; END0 = bar(29, 2)
def sustain(ps, v=.8, l=None): return [(END0, l or (END - END0 + .3), p, v) for p in ps.split()]
TAIL = ramp((0, 1), (END0 + .25, 1), (END0 + .9, .78), (END, .42), (N / SR, .4))[:, None]
def finale_strings():
    X = Mix(); Y = lambda s, b, v=.8, **q: line(s, b, v, dyn=_crescendo, **q)
    X.lay(lambda s: (bowed(s, Y('A5:3 | A5:3 | C6:1 G6:2 | F6:.5 E6:.5 D6:1', 24, .62), 'vn1', 8, 71, atk=.25, tremolo=.35), bowed(s, Y('F4:3 | F4:3 | C4:1 G4:2 | F4:.5 E4:.5 D4:1', 24, .7), 'vn2', 7, 72, atk=.25), bowed(s, Y('D4:3 | D4:3 | A3:3 | Bb3:2 ', 24, .6), 'va', 5, 73, atk=.25)), -19.5, 45.3, 51.8, -4)
    X.lay(lambda s: (bowed(s, Y(' '.join(f'{a}:.5 {b}:.5 {a}:.5 {b}:.5 {a}:.5 {b}:.5' for a, b in (('D2', 'A2'), ('Bb1', 'F2'), ('A1', 'F2'), ('G1', 'D2')))[:-0 or None], 24, .55, art=.7), 'vc', 5, 74, legato=False, atk=.03, rel=.1), bowed(s, Y('D1:3 | Bb1:3 | A1:3 | G1:2 A1:1', 24, .6), 'cb', 4, 75, atk=.15)), -23, 45.1, 52.4, -5)
    run = 'A4 B4 C#5 D5 E5 F#5 G5 A5 B5 C#6'.split(); t0 = bar(27, 2); w = (A0 - t0) / len(run)
    X.lay(lambda s: [bowed(s, [(t0 + i * w, w, m(p) + o, .6 + .04 * i) for i, p in enumerate(run)], k, 7, 76 + o, atk=.02, rel=.05) for k, o in (('vn1', 0), ('vn2', -12))], -17, t0, A0, -5)
    X.lay(lambda s: (bowed(s, line('D6:1 A6:2 | G6:.5 F#6:.5 E6:1', 28, .95) + sustain('F#6', .9), 'vn1', 8, 81, atk=.05, vib=1.2), bowed(s, line('D5:1 A5:2 | G5:.5 F#5:.5 E5:1', 28, 1) + sustain('F#5', .95), 'vn1', 8, 82, atk=.05, vib=1.2), bowed(s, line('D5:1 A5:2 | G5:.5 F#5:.5 E5:1', 28, 1) + sustain('D5', .9), 'vn2', 8, 83, atk=.05, vib=1.2)), -12.2, A0, 55.6, -4)
    X.lay(lambda s: (bowed(s, line('F#4:1 F#4:.5 A4:.5 D5:1 | D5:1 C#5:1', 28, .9) + sustain('A4', .9), 'va', 6, 84, atk=.05), bowed(s, line('A3:1 D4:2 | B3:1 G3:1', 28, .9) + sustain('D3', .9), 'vc', 6, 85, atk=.05), bowed(s, line('D2:3 | B1:1 A1:1', 28, .95) + sustain('D1', .95), 'cb', 5, 86, atk=.05), bowed(s, line('D2:3 | G2:1 A2:1', 28, .9) + sustain('D2', .9), 'vc', 4, 87, atk=.05)), -17, A0, 55.6, -5)
    return X.out('valley', -2.5) * TAIL.astype(np.float32)
def finale_winds():
    X = Mix(); Y = lambda s, b, v=.8, **q: line(s, b, v, dyn=_crescendo, **q)
    X.lay(lambda s: (brass(s, Y('D4:1 A4:2 | G4:.5 F4:.5 E4:1 F4:1 | C4:1 G4:2 | F4:.5 E4:.5 D4:1 E4:.96', 24, .80), 'horn', 4, 91, atk=.08), bowed(s, Y('D3:1 A3:2 | G3:.5 F3:.5 E3:1 F3:1 | C3:1 G3:2 | F3:.5 E3:.5 D3:1 E3:.96', 24, .7), 'vc', 5, 92)), -20.5, 45.2, 52.3, -3.5)
    X.lay(lambda s: (brass(s, Y('A2:3 | G2:2 C#3:.96', 26, .75), 'trombone', 2, 93, pan=.35, atk=.2), brass(s, Y('C3:3 | Bb2:2 G3:.96', 26, .7), 'trombone', 2, 94, pan=.45, atk=.2)), -23, 49, 52.3, -4)
    X.lay(lambda s: (brass(s, line('D5:1 A5:2 | G5:.5 F#5:.5 E5:1', 28, .74) + sustain('F#5', .66), 'trumpet', 2, 95, pan=.12, atk=.04), brass(s, line('F#4:1 F#4:.5 A4:.5 D5:1 | B4:1 A4:.5 G4:.5', 28, .85) + sustain('A4 D4', .75), 'horn', 4, 96, atk=.05)), -15.5, A0, 55.6, -4)
    X.lay(lambda s: (brass(s, line('D3:3 | D3:1 C#3:1', 28, .8) + sustain('D3', .75), 'trombone', 2, 97, pan=.3), brass(s, line('A3:3 | G3:1 G3:1', 28, .75) + sustain('A3', .7), 'trombone', 2, 98, pan=.4), brass(s, line('D2:3 | B1:1 A1:1', 28, .85) + sustain('D2', .8), 'tuba', 1, 99, pan=.2)), -17, A0, 55.6, -5)
    X.lay(lambda s: (choir(s, line('A4:3 | B4:1 A4:1', 28, .9) + line('F#4:3 | G4:1 G4:1', 28, .8) + line('D5:3 | D5:1 C#5:1', 28, .8) + sustain('F#4 A4 D5', .85), 'ah', 6, 101, atk=.12), choir(s, line('D3:3 | G3:1 E3:1', 28, .9) + line('A3:3 | B3:1 C#4:1', 28, .9) + sustain('D3 A3', .85), 'ah', 6, 102, atk=.12)), -18, A0, 55.6, -1.5)
    X.lay(lambda s: (choir(s, line('D4:2 F4:1 | D4:3 | F4:3 | D4:2 E4:1', 24, .5) + line('A4:3 | A4:3 | A4:3 | Bb4:2 C#5:1', 24, .5), 'oo', 4, 103, atk=.5)), -26, 45.5, 52, 0)
    return X.out('valley', -2.5) * TAIL.astype(np.float32)
def finale_perc():
    X = Mix(); F = END0
    X.lay(lambda s: ([timpani(s, bar(b), p, v) for b, p, v in ((24, 'D2', .3), (25, 'Bb2', .25), (26, 'A2', .35), (27, 'G2', .4))], roll(s, bar(27), A0 - .08, 'A2', .12, .75), timpani(s, A0, 'D2', 1, 1.2), timpani(s, bar(28, 2), 'A2', .6), timpani(s, bar(29), 'G2', .7), timpani(s, bar(29, 1), 'A2', .8), timpani(s, F, 'D2', 1, 1.2), roll(s, F + .1, F + 1.3, 'D2', .55, .12, pw=.7)), -17, 51, 56, -5)
    X.lay(lambda s: (bassdrum(s, A0, .8), bassdrum(s, F, .7), cymbal(s, A0, 2.6, .9, 1.3, seed=1), cymbal(s, F, 2.6, .75, .5, seed=2)), -17.5, A0, 56, -5)
    X.lay(lambda s: (tubular(s, A0, 'D5', .7), tubular(s, F, 'D5', .6), [glock(s, t, p, v, 1, .3) for t, l, p, v in line('D7:1 A7:2 | G7:.5 F#7:.5 E7:1 F#7:1', 28, .5)]), -20.5, A0, 56, -3)
    def hp2(s):
        sc = [x for x in range(m('D3'), m('F#7')) if (x - 2) % 12 in (0, 2, 4, 5, 7, 9, 11)]
        for i, x in enumerate(sc): harp(s, A0 - .62 + .62 * i / len(sc), x, .35 + .3 * i / len(sc), pan=-.6 + 1.2 * i / len(sc))
        for b, ch in ((28, 'D3 A3 D4 F#4 A4 D5 F#5 A5 D6 A5 F#5 D5'), (29, 'G3 B3 D4 G4 A3 C#4 E4 A4')):
            for i, p in enumerate(ch.split()): harp(s, bar(b, i / 4), p, .5)
        for i, p in enumerate('D2 A2 D3 F#3 A3 D4 F#4 A4 D5 F#5 A5 D6 F#6 A6 D7'.split()): harp(s, F + .07 * i, p, .6 - .015 * i, l=4)
    X.lay(hp2, -20, 52, 56.5, -4)
    def spark(s):
        r = np.random.default_rng(9); ps = 'D6 F#6 A6 D7 F#7 A7 E7 B6'.split()
        for i in range(24): celesta(s, A0 + i * BEAT / 4 * 1.0 + r.normal(0, .006), ps[r.integers(8)] if i < 12 else ('G6 B6 D7 G7' if i < 16 else 'A6 C#7 E7 G7' if i < 20 else 'D7 F#7 A7 D6').split()[i % 4], r.uniform(.25, .5), pan=r.uniform(-.8, .8))
    X.lay(spark, -23, A0, 56, -1)
    X.lay(lambda s: [musicbox(s, t, p, v, 1, .1) for t, p, v in ((bar(30), 'D6', .5), (bar(30, .55), 'A6', .55), (bar(30, .57), 'D7', .25))], -21, bar(30), 57.4, 0)   # the theme's first two notes, alone, in the fade
    return X.out('valley', -2.5)
def ember():
    """A tiny pair of notes as the ember darts through each door ahead of the lens."""
    X = Mix(); D = [CUE[k] - .87 for k in DOORS]
    X.lay(lambda s: [bars(s, t + dt, p, v, [1, 2.76, 5.4], [1, .12, .05], [1.6, .5, .2], 1, a, .02, (5000, 12000), 61) for t, (p, q) in zip(D, (('G6', 'C7'), ('Ab6', 'C7'), ('A6', 'D7'), ('F#6', 'D7'), ('Bb6', 'Db7'))) for dt, p, v, a in ((0, p, .45, -.3), (.11, q, .5, .25))], -24, D[0], D[0] + .6, 1)
    return X.out('dome', 0)
