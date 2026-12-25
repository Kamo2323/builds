"""Own instrumental arrangement of "Shchedryk" (Mykola Leontovych, 1916), G minor, 3/4. Notes come from the original choral score:
OST  the four-note figure, sopranos bar 1            OST2  the same a third higher
LINE the falling alto line G F Eb D                  HARM  Eb, Bb, C minor, G minor, the tenor line under the second phrase
MEL  the tune "G G G F Eb, D D D C Bb, C C C D C, G"  RUN   the rising run D E F# G A Bb, C D C Bb
The final D pedal in the bass and the figure in the bass voice are also his. Order, scoring and joins are mine. No lyrics, nothing from the 1936 English version."""
import os
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from events import *
from kit import *
OST = [(0, 1, 'Bb4'), (1, .5, 'A4'), (1.5, .5, 'Bb4'), (2, 1, 'G4')]; OST2 = [(0, 1, 'D5'), (1, .5, 'C5'), (1.5, .5, 'D5'), (2, 1, 'Bb4')]
MEL = [[(0, 1, 'G5'), (1, .5, 'G5'), (1.5, .5, 'G5'), (2, .5, 'F5'), (2.5, .5, 'Eb5')], [(0, 1, 'D5'), (1, .5, 'D5'), (1.5, .5, 'D5'), (2, .5, 'C5'), (2.5, .5, 'Bb4')], [(0, 1, 'C5'), (1, .5, 'C5'), (1.5, .5, 'C5'), (2, .5, 'D5'), (2.5, .5, 'C5')], [(0, 1, 'G4'), (1, .5, 'G4'), (1.5, .5, 'G4'), (2, 1, 'G4')]]
MELS = [[(0, 2, 'G5'), (2, .5, 'F5'), (2.5, .5, 'Eb5')], [(0, 2, 'D5'), (2, .5, 'C5'), (2.5, .5, 'Bb4')], [(0, 2, 'C5'), (2, .5, 'D5'), (2.5, .5, 'C5')], [(0, 3, 'G4')]]      # sung, without the repeated notes
RUN = [[(i / 2, .5, x) for i, x in enumerate(('D4', 'E4', 'F#4', 'G4', 'A4', 'Bb4'))], [(0, .5, 'C5'), (.5, .5, 'D5'), (1, 1, 'C5'), (2, 1, 'Bb4')]]
names = ('box', 'cel', 'harp', 'pizz', 'spic', 'str', 'low', 'choir', 'brass', 'bells', 'perc', 'jingle', 'air')
B = {k: bus() for k in names}; hum = np.random.default_rng(25)
j = lambda s=.006: float(np.clip(hum.normal(0, s), -.012, .012))      # small human error in time, never above 12 ms
acc = lambda beat: 0 if beat == 0 else -2.5 if beat in (1, 2) else -4.
def play(sec, bar, fig, fn, up=0):
    for i, (p, d, m) in enumerate(fig): fn(at(sec, bar, p), at(sec, bar, p + d) - at(sec, bar, p), n(m) + 12 * up, p, i)
def spic(ds, lv, lay=1, pan=0.):
    def f(t, d, m, p, i):
        for k_, (d_, o) in enumerate(ds): pluck(B['spic'], d_, m + 12 * o, t + j(.004), lv + acc(p) + hum.uniform(-.7, .7), lay, rr=i + k_, pan=pan, dur=.9, rel=.3)
    return f
def held(bk, d, lv, lay=1, pan=0., **k): return lambda t, l, m, p, i: sus(B[bk], d, m, t, t + l, lv, lay, pan=pan, rr=i, **k)
def cel(lv, pan=.15, soft=1.): return lambda t, d, m, p, i: celesta(B['cel'], m, t + j(.004), lv + acc(p) * .6 + hum.uniform(-.6, .6), pan, soft)
def box(lv, ring=1.): return lambda t, d, m, p, i: musicbox(B['box'], m, t, lv + acc(p) * .5 + hum.uniform(-.5, .5), -.12, ring)
def chord(bk, parts, t0, t1, lv, **k):
    for d, m, pan in parts: sus(B[bk], d, m, t0, t1, lv, pan=pan, **k)
def sing(notes, t0, t1, lv, vow='oo', voices=5, **k):
    for i, m in enumerate(notes): choir(B['choir'], m, t0, t1, lv, vow, voices, seed=i, **k)
HARM = [('Eb', 'Eb2', ('Eb3', 'Bb3', 'G4')), ('Bb', 'Bb1', ('D3', 'Bb3', 'F4')), ('Cm', 'C2', ('Eb3', 'C4', 'G4')), ('Gm', 'G1', ('D3', 'Bb3', 'G4'))]
KETTLE = {1: 89.7, 2: 122.1, 3: 142.5, 4: 168.9}      # measured pitch of the kettles in Hz
def timp(t, lv, m, lay=3):
    f = hz(n(m)); k = min(KETTLE, key=lambda k_: abs(np.log(KETTLE[k_] / f))); hit(B['perc'], 'timpani', f'Timpani{k}_Hit_v{3 if k == 1 and lay == 4 else lay}', t, lv, .15, f / KETTLE[k], 3., .8)
def troll(t0, t1, lv, m, att): hit(B['perc'], 'timp_roll', r'Timpani1', t0, lv, a=.2, dur=t1 - t0, rel=.08, att=att, rate=hz(n(m)) / 92.4)
# sleigh bells: beats and the eighth after two and three
def sleigh(sec, b0, b1, lv0, lv1, pat=(0, 1, 2, 2.5)):
    T_ = [(b, p) for b in range(int(b0), int(np.ceil(b1))) for p in pat if b0 <= b + p / 3 < b1]
    for i, (b, p) in enumerate(T_): v = lv0 + (lv1 - lv0) * i / max(len(T_) - 1, 1); hit(B['jingle'], 'sleigh', r'Hit_rr', at(sec, b, p) + j(.003), v + acc(p) * .8 + hum.uniform(-1, 1), .3 * (-1) ** i, .98 + .04 * hum.uniform(), 1.2, .5, rr=i)
# ---- 1. the box alone, then celesta, plucked strings and the falling line in the low strings, up to the star
def part1():
    for b in range(8): play('box', b, OST, box((-15, -15, -14.5, -15, -16, -17, -18, -19)[b]), 1)
    for b in range(3, 8): play('box', b, OST2, cel((-22, -20, -18.5, -17, -15.5)[b - 3]), 1)
    for b, (lo, a, c) in zip(range(3, 8), (('G2', 'G3', 'D4'), ('G2', 'Bb3', 'D4'), ('F2', 'A3', 'C4'), ('Eb2', 'G3', 'Bb3'), ('D2', 'A3', 'D4'))):
        v = -24 + 1.8 * (b - 3); pluck(B['pizz'], 'cello_pz', lo, at('box', b), v + 1, 1, b, .25); pluck(B['pizz'], 'bass_pz', n(lo) - (0 if n(lo) < 41 else 12), at('box', b), v - 2, 1, b, .1)
        for p in (1, 2): pluck(B['pizz'], 'viola_pz', a, at('box', b, p) + j(), v - 3, 0, b + p, .1); pluck(B['pizz'], 'violin_pz', c, at('box', b, p) + j(), v - 4, 0, b + p, -.3)
    for b, (x, y, v) in zip(range(4, 8), (('G2', 'Bb3', -31), ('F2', 'A3', -28.5), ('Eb2', 'G3', -26), ('D2', 'A3', -23.5))):
        t0, t1 = at('box', b), at('box', b + 1); s = (v, v + 2.5); sus(B['low'], 'cello', n(x) + 12, t0, t1, s, 0, .14, .3, pan=.25); sus(B['low'], 'bass', x, t0, t1, (v - 3, v - .5), 0, .14, .3, pan=.1); sus(B['str'], 'viola', y, t0, t1, (v - 2, v + .5), 0, .14, .3, pan=.12)
    sus(B['str'], 'violin_tr', 'D5', at('box', 6), at('star', 0), (-44, -36, -25), 0, .5, .12, pan=-.3); sus(B['str'], 'violin_tr', 'G5', at('box', 7), at('star', 0), (-42, -26), 0, .4, .12, pan=-.35)
    hit(B['perc'], 'suscym', r'cresc_2s', at('star', 0), -25, .2, dur=.5, rel=.45, peak_at=True)
    for i, m in enumerate(('G3', 'Bb3', 'D4', 'G4', 'Bb4', 'D5', 'G5', 'Bb5', 'D6', 'G6')): pluck(B['harp'], 'harp', m, at('star', 0) - (10 - i) * .042, -27 + i * .9, 1, pan=-.4 + i * .06)
# ---- 2. the star lights (E flat major, not the G minor the ear expects), then the whip with sleigh bells
def part2():
    for b, (_, ba, (x, y, z)) in enumerate(HARM):
        t0, t1 = at('star', b), at('star', b + 1); v = (-19, -21, -19.5, -18)[b]; e = -1.5 if b == 0 else 1.5; s = (v, v + e)
        sus(B['low'], 'bass', n(ba) + (12 if n(ba) < 30 else 0), t0, t1, (v - 2, v - 2 + e), 1, .1, .25, pan=.1); sus(B['low'], 'cello', x, t0, t1, s, 1, .1, .25, pan=.25); sus(B['str'], 'viola', y, t0, t1, s, 1, .1, .25, pan=.12); sus(B['str'], 'violin', z, t0, t1, (v - 1, v - 1 + e), 0, .1, .25, pan=-.3)
        play('star', b, OST, cel(-15.5), 2 if b == 0 else 1); play('star', b, OST2, cel(-18, -.1), 1)
        if b: play('star', b, OST, spic([('violin_sp', 0), ('viola_sp', 0)], -24 + 1.5 * b, 0, -.15), 0)
        if b:
            for p in np.arange(0, 3, .5): pluck(B['spic'], 'cello_sp', x, at('star', b, p) + j(.004), -27 + 1.7 * b + acc(p), 0, int(2 * p), .25, .8)
    sus(B['str'], 'violin', 'D6', at('star', 0), at('star', 2), (-22, -27), 0, .12, .7, pan=-.35); sing(('G4', 'Bb4', 'Eb4'), at('star', 0), at('star', 1, 2), (-25, -29), 'oo', 5, att=.12, rel=.9)
    for m, v in (('Bb6', -17), ('G6', -20), ('Eb6', -22)): pluck(B['bells'], 'glock', m, at('star', 0), v, 1, pan=.1, dur=4, rel=1.5)
    hit(B['perc'], 'bassdrum2', r'hit_mp1', at('star', 0), -23, rate=.965); hit(B['perc'], 'bassdrum2', r'cresc_short', at('lake', 0) - .02, -28, dur=.12, rel=.1, a=5.2, att=1.2, peak_at=True)
    sleigh('star', 1.34, 4, -30, -19, (0, .5, 1, 1.5, 2, 2.5))
# ---- 3. the lake: glass, high celesta, voices on "oo"
def part3():
    for t0, t1, m, v, p in ((0, 2.1, 'D6', -31, -.4), (0, 2.1, 'G5', -29, .4), (2, 4.1, 'Eb6', -33, .3), (2, 4.1, 'G5', -30, -.4), (4, 6.1, 'D6', -32, -.3), (4, 6.6, 'G5', -31, .4)): glass(B['air'], m, at('lake', t0), at('lake', t1), v, p, .35, 1.)
    for t0, m, v, p in ((0, 'G5', -29, .5), (2, 'Eb5', -30, -.5), (4, 'D5', -30, .4)): sus(B['air'], 'vibes_bow', m, at('lake', t0), at('lake', t0 + 2), v, 0, .25, .9, .35, p)
    for b in range(6): play('lake', b, OST2, cel((-17, -18, -18, -18.5, -19.5, -20)[b], .2), 1 if b % 2 == 0 else 2)
    for b in (2, 3, 4, 5): play('lake', b, [(0, 1, 'Bb4'), (2, 1, 'G4')], cel(-23, -.3), 1)
    for b in (1, 3): pluck(B['harp'], 'harp', 'G6', at('lake', b, 1.5), -28, pan=-.4); pluck(B['harp'], 'harp', 'D6', at('lake', b, 2), -29, pan=-.3)
    for b, ch, v in ((2, ('C4', 'Eb4', 'G4'), (-26, -22)), (3, ('D4', 'G4', 'Bb4'), (-22, -23))): sing(ch, at('lake', b), at('lake', b + 1), v, 'oo', 6, att=.35 if b == 2 else .14, rel=.5)
    for b in range(4): play('lake', 4 + b, MELS[b], lambda t, d, m, p, i: choir(B['choir'], m, t, t + d, -20.5, 'oo', 7, att=.1, rel=.28, seed=i))
    for b, ch in enumerate((('G3', 'D4'), ('G3', 'E4'), ('G3', 'F4'), ('G3', 'D4'))): sing(ch, at('lake', 4 + b), at('lake', 5 + b), -24.5, 'oo', 5, att=.14, rel=.35)
    for b, ch, v in ((2, ('Eb3', 'C4', 'G4'), -33), (3, ('D3', 'Bb3', 'G4'), -31), (4, ('G3', 'D4', 'G4'), -31), (5, ('G3', 'E4', 'G4'), -31), (6, ('G3', 'F4', 'G4'), -29), (7, ('G3', 'D4', 'G4'), -27)):      # soft strings under the voices
        for m, d_ in zip(ch, ('cello', 'viola', 'violin')): sus(B['str'], d_, m, at('lake', b), at('lake', b + 1), (v, v + 1), 0, .3 if b == 2 else .13, .35, pan={'cello': .3, 'viola': .1, 'violin': -.3}[d_])
    for b0, b1, m, v in ((2, 4, 'G5', (-40, -33)), (4, 6, 'D5', (-34, -33)), (4, 8, 'G5', (-34, -33, -23)), (6, 8, 'D6', (-40, -25))): sus(B['str'], 'violin_tr', m, at('lake', b0), at('lake', b1), v, 0, .4, .2, pan=-.3)
    sus(B['low'], 'bass', 'G2', at('lake', 4), at('lake', 6), (-36, -29), 0, .5, .3); sus(B['low'], 'bass', 'G2', at('lake', 6), at('lake', 8), (-29, -20), 1, .12, .15); sus(B['low'], 'cello', 'G2', at('lake', 6), at('lake', 8), (-31, -20), 1, .4, .15, pan=.25)
    sleigh('lake', 5.45, 8, -33, -20, (0, .5, 1, 1.5, 2, 2.5))
    for b in (6, 7): play('lake', b, OST, spic([('viola_sp', 0), ('violin_sp', 0)], -26 + 4 * (b - 6), 0, .1), 0); play('lake', b, OST, cel(-19), 1)
    for i, m in enumerate(('D4', 'E4', 'F#4', 'G4', 'A4', 'Bb4')):
        for d_, o, v in (('violin_sp', 12, -22), ('viola_sp', 0, -22), ('cello_sp', -12, -23)): pluck(B['spic'], d_, n(m) + o, at('lake', 7, i / 2) + j(.004), v + i, 1, i, 0, .8)
    hit(B['perc'], 'suscym', r'cresc_1\.5s', at('shop', 0), -27, -.2, dur=.4, rel=.35, peak_at=True); troll(at('lake', 6.6), at('shop', 0) + .05, -27, 'G2', 1.3)
# ---- 4. the workshop: the tune in short violins, a machine of plucked and short strings, hammers on the beat (their metal is in sfx.py)
def part4():
    for b in range(6):
        if b < 4:
            play('shop', b, MEL[b], spic([('violin_sp', 0), ('violin_sp', 0 if b == 3 else -1)], -18.5, 1, -.3)); play('shop', b, MEL[b], cel(-18.5, .2), 1); play('shop', b, OST, spic([('viola_sp', 0)], -22.5, 1, .15)); inner = (('G3', 'D4'), ('G3', 'E4'), ('A3', 'F4'), ('G3', 'D4'))[b]; lo = 'G2'
        else:
            play('shop', b, RUN[b - 4], spic([('violin_sp', 1), ('violin_sp', 0)], -17 + (b - 4) * 1.5, 1, -.3)); play('shop', b, RUN[b - 4], cel(-18, .2), 1); play('shop', b, OST, spic([('cello_sp', -1), ('viola_sp', -1)], -18.5, 1, .2)); inner = (('G3', 'D4'), ('A3', 'D4'))[b - 4]; lo = ('G2', 'D2')[b - 4]
        pluck(B['pizz'], 'bass_pz', lo, at('shop', b), -17.5, 1, b, .1); pluck(B['pizz'], 'cello_pz', lo, at('shop', b), -17, 1, b, .25); pluck(B['pizz'], 'cello_pz', 'D3', at('shop', b, 2), -21, 1, b + 1, .25)
        for p in (1, 2, 2.5):
            for m in inner: pluck(B['pizz'], 'viola_pz', m, at('shop', b, p) + j(.004), -22.5 + acc(p) * .4, 1, int(2 * p) + b, .1)
        t0, t1 = at('shop', b), at('shop', b + 1); v = -27 + b * .9; sus(B['low'], 'cello', inner[0], t0, t1, (v, v + .8), 1, .1, .2, pan=.25); sus(B['str'], 'viola', inner[1], t0, t1, (v - 1, v), 1, .1, .2, pan=.15)
        timp(at('shop', b), -21 if b else -17, 'G2' if b < 5 else 'D2'); hit(B['perc'], 'bassdrum', r'v2', at('shop', b), -24, rr=b)
    sleigh('shop', 0, 6, -27, -23, (0, 1, 2))
    for m, v in (('G5', -21), ('D6', -23)): pluck(B['bells'], 'glock', m, at('shop', 0), v, 1, dur=3)
    sing(('D4', 'G4', 'Bb4'), at('shop', 4), at('shop', 5), (-31, -27), 'oh', 5); sing(('D4', 'G4', 'A4'), at('shop', 5), at('train', 0), (-27, -23), 'oh', 5)
# ---- 5. the train: wheels in the low strings, run in the violins, horns and trombones swell
def part5():
    CH = [('G2', 'D3', ('G3', 'D4', 'Bb4')), ('G2', 'D3', ('G3', 'E4', 'Bb4')), ('Bb1', 'D3', ('G3', 'D4', 'Bb4')), ('F2', 'C3', ('A3', 'F4', 'C5')), ('Eb2', 'Bb2', ('Bb3', 'Eb4', 'G4')), ('C2', 'G2', ('G3', 'Eb4', 'C5')), ('D2', 'A2', ('A3', 'D4', 'F#4'))]
    for b, (lo, fi, up) in enumerate(CH):
        v = -18.5 + .45 * b
        for i, p in enumerate(np.arange(0, 3, .5)):      # wheels: low, fifth, octave
            m = (lo, fi, n(lo) + 12, fi, n(lo) + 12, fi)[i]; pluck(B['spic'], 'cello_sp', m, at('train', b, p) + j(.003), v + acc(p) * .7, 1, i + b, .25, .7); pluck(B['spic'], 'viola_sp', n(up[0]) if i % 2 == 0 else n(up[1]), at('train', b, p) + j(.003), v - 4 + acc(p) * .7, 1, i + b, .1, .7)
        for p in (0, 1, 2): pluck(B['spic'], 'bass_pz', lo, at('train', b, p), v - 1 + acc(p), 1, b + int(p), .1, 1.)
        if b < 4: play('train', b, RUN[b % 2], spic([('violin_sp', 1), ('violin_sp', 0)], -18 + .5 * b, 1, -.3)); play('train', b, RUN[b % 2], cel(-20, .2), 1)
        else: play('train', b, OST if b < 6 else [(0, 1, 'A4'), (1, .5, 'G4'), (1.5, .5, 'A4'), (2, 1, 'F#4')], spic([('violin_sp', 1), ('violin_sp', 0)], -16.5 + .5 * (b - 4), 1, -.3)); play('train', b, OST if b < 6 else [(0, 1, 'A4'), (1, 1, 'D5'), (2, 1, 'F#4')], cel(-19, .2), 2)
        t0, t1 = at('train', b), at('train', b + 1); w = (-29, -28, -26.5, -25.5, -23, -21.5, -20)[b]; s = (w, w + 1.4)
        for m, d_, p in zip(up, ('trombone', 'horn', 'horn'), (.35, -.15, -.25)): sus(B['brass'], d_, n(m) - (0 if d_ == 'horn' and n(m) < 72 else 12 if d_ == 'horn' else 0), t0, t1, s, 1, .09, .16, .06, p)
        if b >= 3: sus(B['brass'], 'tuba', lo, t0, t1, (w - 1, w + 1), 1, .1, .18, .06, .2)
        sus(B['low'], 'bass', lo, t0, t1, (w + 2, w + 3), 1, .1, .2, pan=.1)
        if b >= 4:
            for m, d_, p in zip(up, ('viola', 'violin', 'violin'), (.15, -.2, -.35)): sus(B['str'], d_, n(m) + (0 if d_ == 'viola' else 12), t0, t1, (w - 1, w + 1), 1, .1, .2, pan=p)
            sing([n(m) for m in up], t0, t1, (w - 1.5, w + .5), 'ah', 5, att=.12, rel=.25)
        timp(t0, -19 + .5 * b, lo if b != 2 else 'Bb2'); hit(B['perc'], 'bassdrum', r'v3', t0, -22 + .5 * b, rr=b); hit(B['perc'], 'bassdrum', r'v2', at('train', b, 1.5), -28 + .5 * b, rr=b)
    sleigh('train', 0, 7, -24, -19, (0, .5, 1, 1.5, 2, 2.5)); troll(at('train', 5.7), at('tower', 0) + .03, -27, 'D2', 1.1); hit(B['perc'], 'suscym', r'cresc_1\.5s', at('tower', 0), -26, .2, dur=.6, rel=.55, peak_at=True)
# ---- 6. the tower: D in the bass, the run in long steps climbs with the stages, then the figure at double speed under twelve strokes
def part6():
    hit(B['perc'], 'bassdrum2', r'hit_f\.', at('tower', 0), -13, dur=2.4, rel=1.2, rate=.905); timp(at('tower', 0), -13, 'D2'); hit(B['perc'], 'bassdrum2', r'hit_mf1', at('tower', 1), -15.5, dur=2., rel=1., rate=.905); timp(at('tower', 1), -15, 'D2')
    for b in (0, 1):
        for i, p in enumerate((0, 1, 2)):
            m = n(('D4', 'E4', 'F#4', 'G4', 'A4', 'Bb4')[3 * b + i]); t0, t1 = at('tower', b, p), at('tower', b, p + 1); v = -22 + 1.1 * (3 * b + i)
            for d_, o, pn in (('violin_tr', 24, -.35), ('violin', 12, -.3), ('viola', 0, .15)): sus(B['str'], d_, m + o if m + o < 90 else m + o - 12, t0, t1, (v - (5 if o == 24 else 1.5), v), 1, .06, .18, pan=pn)
            sus(B['brass'], 'horn', m, t0, t1, (v - 3, v - 2), 1, .07, .15, .06, -.2); choir(B['choir'], m, t0, t1, v - 3, 'oh', 6, att=.1, rel=.2); celesta(B['cel'], m + 24, t0, -20, .2)
        play('tower', b, [(p / 2, .5, 'D4') for p in range(6)], spic([('cello_sp', -1), ('viola_sp', 0)], -21 + b, 1, .2))
    for d_, m, v in (('bass', 'D2', -17), ('cello', 'D2', -17), ('cello', 'A2', -21)): sus(B['low'], d_, m, at('tower', 0), S['strike'][1], (v - 2, v - 1, v + 2.5), 1, .1, .07, pan=.2)
    troll(at('tower', 1), S['strike'][1] + .03, -25, 'D2', 2.2)
    for i, t in enumerate(STRIKES):
        m = n(('Bb4', 'Bb4', 'A4', 'Bb4', 'G4', 'G4')[i % 6]); v = -15 + .35 * i
        pluck(B['bells'], 'handchime', m + 12, t, v + 1, 1, dur=.9, rel=.7, pan=.35 * (-1) ** i); pluck(B['bells'], 'glock', m + 24, t, v + .5, 1, dur=.7, rel=.6, pan=-.3 * (-1) ** i)
        if i % 3 == 0: bell(B['bells'], 'G2', t, -11 + i * .15, .0, 5.); pluck(B['bells'], 'tub', 'G4', t, -14.5 + i * .2, 1, rate=.5, dur=3.5, rel=1.5)
        for d_, x, w in (('viola_sp', m, -24), ('cello_sp', m - 12, -23)): pluck(B['spic'], d_, x, t + j(.002), w + .45 * i, 1, i, {'viola_sp': .1, 'cello_sp': .3}[d_], .6)
    for m, d_ in (('D5', 'violin_tr'), ('D6', 'violin_tr'), ('D4', 'violin'), ('D3', 'viola')): sus(B['str'], d_, m, S['strike'][0], S['strike'][1], (-28, -20), 1, .1, .06, pan=-.1)
# ---- 7. the launch: everybody, the tune over E flat, B flat, C minor, G minor and F
CLIMB = [(i / 2, .5, x) for i, x in enumerate(('F4', 'G4', 'A4', 'Bb4', 'C5', 'D5'))]; OSTF = [(0, 1, 'A4'), (1, .5, 'G4'), (1.5, .5, 'A4'), (2, 1, 'F4')]      # bar 5: the run of the tune climbs over F into the E flat of the plaque
def part7():
    for b, (_, ba, (x, y, z)) in enumerate(HARM + [('F', 'F2', ('F3', 'C4', 'A4'))]):
        t0, t1 = at('launch', b), at('launch', b + 1); s = {0: (-14.5, -14.5), 1: (-14.5, -14), 2: (-14, -14.5), 3: (-15.5, -17.5), 4: (-18, -16.5)}[b]; o = lambda d_: tuple(v + d_ for v in s); a_ = .035 if b == 0 else .08
        sus(B['low'], 'bass', n(ba) + (12 if n(ba) < 30 else 0), t0, t1, o(-1), 1, a_, .3, pan=.1); sus(B['low'], 'cello', n(ba) + 12, t0, t1, o(-1), 1, a_, .3, pan=.3); sus(B['brass'], 'tuba', n(ba) + (12 if n(ba) < 34 else 0), t0, t1, o(-4), 1, a_, .3, .06, .2)
        for m, d_, p in ((x, 'trombone', .35), (y, 'trombone', .2), (z, 'horn', -.2)): sus(B['brass'], d_, m, t0, t1, o(-4.5), 1, a_ + .01, .3, .06, p)
        for m, d_, p in ((y, 'viola', .2), (z, 'viola', .05), (n(z) + 12 if n(z) < 68 else z, 'violin', -.2)): sus(B['str'], d_, m, t0, t1, o(-4), 1, a_, .3, pan=p)
        if b < 3:
            play('launch', b, MEL[b], held('str', 'violin', s[0] - .5, 1, -.35, att=.045, rel=.14, skip=.18)); play('launch', b, MEL[b], held('str', 'violin', s[0] - 5, 1, -.25, att=.045, rel=.14, skip=.18), 1 if b else 0); play('launch', b, MEL[b], held('brass', 'horn', s[0] - 3.5, 1, -.2, att=.04, rel=.12, skip=.06), -1)
            play('launch', b, MELS[b], lambda t, d, m, p, i: choir(B['choir'], m, t, t + d, s[0] - 1.5, 'ah', 9, att=.05 if b == 0 and p == 0 else .07, rel=.25, seed=i))
        elif b == 4:
            for up, v in ((0, 0), (1, -3)): play('launch', 4, CLIMB, lambda t, d, m, p, i: sus(B['str'], 'violin', m, t, t + d, s[0] - 1 + v + .35 * i, 1, .04, .12, .18, -.3), up)
            play('launch', 4, CLIMB, spic([('violin_sp', 0), ('violin_sp', 1)], -20, 1, -.3)); play('launch', 4, CLIMB, cel(-18), 1); play('launch', 4, CLIMB, lambda t, d, m, p, i: sus(B['brass'], 'horn', m, t, t + d, s[0] - 6 + .35 * i, 1, .04, .1, .06, -.2)); choir(B['choir'], 'A4', t0, t1, o(-1.5), 'ah', 9, att=.08, rel=.3)
        else:
            for d_, bk, v in (('violin', 'str', -1), ('horn', 'brass', -4)): sus(B[bk], d_, 'G4', t0, t1, o(v), 1, .07, .35, pan=-.3)
            sus(B['str'], 'violin', 'G5', t0, t1, o(-4), 1, .08, .4, pan=-.35); choir(B['choir'], 'G4', t0, t1, o(-1), 'ah', 9, att=.08, rel=.4)
        sing((x, y, z) if b != 3 else (x, y, 'D4'), t0, t1, o(-3), 'ah', 6, att=.05 if b == 0 else .08, rel=.35)
        play('launch', b, OST if b < 4 else OSTF, lambda t, d, m, p, i: (pluck(B['bells'], 'tub', m, t, -15.5 - (b >= 3) * 3 + acc(p), 1, dur=d + .35, rel=.4, pan=.25), pluck(B['bells'], 'glock', m + 24, t, -19 + acc(p), 1, dur=.8, rel=.5, pan=-.2), celesta(B['cel'], m + 12, t, -16, .2)))
        for i, p in enumerate(np.arange(0, 3, .5)): pluck(B['spic'], 'cello_sp', n(ba) + (12, 19, 24, 19, 24, 19)[i], at('launch', b, p) + j(.003), s[0] - 3 + acc(p), 1, i, .3, .8); pluck(B['spic'], 'viola_sp', (n(y), n(z))[i % 2], at('launch', b, p) + j(.003), s[0] - 5 + acc(p), 1, i, .1, .8)
        timp(t0, (-9, -12, -12, -14, -15)[b], ('Eb2', 'Bb2', 'C3', 'G2', 'F2')[b], 4 if b == 0 else 3); hit(B['perc'], 'bassdrum2', ('hit_ff', 'hit_mf1', 'hit_f\\.', 'hit_mf2', 'hit_mf1')[b], t0, (-7.5, -13, -12, -15, -16)[b], dur=2.5, rel=1.5, rate=.965)
        if b < 3: timp(at('launch', b, 2.5), -17, ('Bb2', 'C3', 'G2')[b])
    bell(B['bells'], 'Eb3', T['launch'], -13, 0, 6., third=1.25); hit(B['perc'], 'suscym', r'hit_f1', T['launch'], -14, -.25, dur=5, rel=3.); hit(B['perc'], 'suscym', r'cresc_2s', at('launch', 2), -25, .3, dur=1.5, rel=1.4, peak_at=True)
    sleigh('launch', 0, 4.6, -18, -26, (0, .5, 1, 1.5, 2, 2.5))
    for i in range(14): pluck(B['harp'], 'harp', (39, 43, 46, 51, 55, 58, 63, 67, 70, 75, 79, 82, 87, 91)[i], T['launch'] + .02 + i * .036, -19, pan=-.5 + i * .05)
# ---- 8. the plaque: E flat, F, and B flat major when it locks
def part8():
    for t0, t1, notes, v in ((at('plaque', 0), at('plaque', 0, 2), ('Eb2', 'Eb3', 'Bb3', 'G4', 'Eb5', 'G5'), (-19, -18)), (at('plaque', 0, 2), at('map', 0), ('F2', 'F3', 'C4', 'A4', 'Eb5', 'F5'), (-18.5, -17)), (at('map', 0), at('map', 1, 1.2), ('Bb1', 'Bb2', 'F3', 'D4', 'Bb4', 'D5'), (-15.5, -17, -24))):
        end = t0 == at('map', 0); rl = 1.6 if end else .28
        for m, d_, bk, p in zip(notes, ('bass', 'cello', 'cello', 'viola', 'violin', 'violin'), ('low', 'low', 'low', 'str', 'str', 'str'), (.1, .3, .25, .1, -.25, -.35)): sus(B[bk], d_, max(n(m), 34) if d_ == 'bass' else m, t0, t1, v, 0 if end else 1, .09, rl, pan=p)
        sing(notes[2:], t0, t1, tuple(x - 2.5 for x in v), 'ah' if not end else 'oh', 6, att=.09, rel=rl)
        for m, d_ in zip(notes[1:4], ('trombone', 'horn', 'horn')): sus(B['brass'], d_, m, t0, t1, tuple(x - 6 for x in v), 0, .1, rl * .8, .06, -.1)
    hit(B['perc'], 'bassdrum2', r'hit_f\.', at('map', 0), -13, dur=3, rel=2., rate=.965); timp(at('map', 0), -16, 'Bb2'); bell(B['bells'], 'Bb2', at('map', 0), -17, 0, 6., .6, 1.25); hit(B['perc'], 'suscym', r'cresc_1\.5s', at('map', 0), -29, -.2, dur=1.6, rel=1.5, peak_at=True)
    play('plaque', 0, OST, cel(-17), 1); play('map', 0, OST2, cel(-16.5), 1); play('map', 0, OST, cel(-19, -.2), 1); play('map', 1, OST2, cel(-19.5), 1); play('map', 1, [(0, 1, 'Bb4'), (2, 1, 'G4')], cel(-22, -.2), 1)
    for i, m in enumerate(('Bb2', 'F3', 'Bb3', 'D4', 'F4', 'Bb4', 'D5', 'F5', 'Bb5', 'D6', 'F6', 'Bb6')): pluck(B['harp'], 'harp', m, at('map', 0) + i * .055, -20 - .2 * i, pan=-.45 + i * .07, dur=4)
    sleigh('plaque', 0, 1, -27, -26, (0, 1, 2)); hit(B['jingle'], 'sleigh', r'Hit_rr', at('map', 0), -24, .2)
# ---- 9. the box alone again, it runs on into bar 1
def part9():
    for b in (0, 1): play('home', b, OST, box((-16.5, -15.3)[b]), 1)
    sus(B['low'], 'cello', 'G3', at('home', 0), at('home', 1), (-36, -42), 0, .5, 1.2, pan=.2)
PARTS = [part1, part2, part3, part4, part5, part6, part7, part8, part9]; JOBS = ((7, 1, 9), (3, 5, 6), (2, 4, 8))      # three processes with about the same work
def work(job):
    import time; t_ = time.time(); global hum
    for k in B: B[k][:] = 0      # a worker may get a second job
    for i in job: hum = np.random.default_rng(100 + i); reseed(200 + i); PARTS[i - 1]()
    d = {k: v for k, v in B.items() if v.any()}; f = os.path.join(CACHE, f'part{job[0]}.npz'); np.savez(f, **d); print('  job', job, '%.1f s' % (time.time() - t_), flush=True); return f
def play_all():
    with ProcessPoolExecutor(int(os.environ.get('PROCS', 3))) as ex:
        for f in ex.map(work, JOBS):
            with np.load(f) as z:
                for k in z.files: B[k] += z[k]
# ---- balance, tone and hall. (gain in dB, share of the hall in dB, tone)
MIX = dict(box=(0, -13, hp(180)), cel=(0, -12, hp(180) * lp(9500, 1)), harp=(0, -9, hp(70)), pizz=(0, -10, hp(45)), spic=(-1, -10, hp(55) * bell_eq(3000, -2.5, .8)), str=(0, -8, hp(110) * bell_eq(2900, -3, .7) * shelf(9000, -2)), low=(0, -11, hp(38, 3) * bell_eq(240, -2, .8)),
           choir=(1.8, -5, hp(130) * bell_eq(2800, -2, .7)), brass=(-1, -8, hp(45) * bell_eq(2500, -2.5, .7)), bells=(0, -8, hp(70)), perc=(0, -11, hp(30, 3)), jingle=(-3, -10, hp(900, 1) * bell_eq(4200, -4, .8) * lp(8500, 2)), air=(0, -5, hp(250)))
def render():
    play_all();     hall = room(2.7); wet = np.zeros((N, 2), np.float32); dry = np.zeros((N, 2), np.float32); parts = {}
    for k in names: g, w, G = MIX[k]; x = shape(B[k], G) * float(db(g)); dry += x; wet += x * float(db(w)); parts[k] = float(np.sqrt(np.mean(x ** 2)))
    wet = irfft(rfft(wet) * hall).astype(np.float32); L_, s1 = T['launch'], S['strike'][1]
    breath = curve([(s1 + .02, 0), (s1 + .13, -16), (L_ - .05, -30), (L_ - .004, -30), (L_, 0)])      # the hall holds its breath before the launch
    ride = curve([(0, 0), (at('star', 0), 0), (at('star', 3), -1), (at('lake', 0), -1), (at('lake', 1), .5), (at('shop', 0) - .3, 0), (at('shop', 0), -.5), (at('train', 0), .5), (at('train', 4), 1), (at('train', 6.9), 0), (at('tower', 0), -1.5), (S['strike'][0], -3), (s1, -3), (L_, 1), (at('launch', 4), .8), (at('plaque', 0), 0), (at('map', 0), 0), (at('home', 0), 0)])      # slow fader moves
    tone = bell_eq(560, -1.8, .55) * shelf(7500, 2.) * db(1.5 / (1 + (FR / 110) ** 2))      # a little less middle, more floor and air
    return shape(dry + wet, tone) * (breath * ride)[:, None], parts
if __name__ == '__main__':
    x, parts = render(); print('render done'); np.save(os.path.join(ROOT, 'work', 'audio', 'music.npy'), x); print('music peak', abs(x).max(), {k: round(20 * np.log10(v + 1e-9), 1) for k, v in parts.items()})
