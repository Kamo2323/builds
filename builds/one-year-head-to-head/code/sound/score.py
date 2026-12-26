"""One tune through five places. D major, 2 bars a place."""
from instruments import *
from cues import *
def S(): return Stem()
def ln(st, start, seq, v=.7):
    """seq = [(pitch, beats)] -> [(t, length, pitch, loudness)]"""
    out, t = [], start
    for p, b in seq:
        if p: out.append((t, b * BEAT, p, v))
        t += b * BEAT
    return out
SPRING = [('F#5', 1), ('E5', .5), ('D5', .5), ('A5', 2), ('E5', 1), ('F#5', .5), ('E5', .5), ('C#5', 2)]
SUMMER = [('B4', 1), ('D5', 1), ('G5', 1.5), ('F#5', .5), ('E5', 1), ('A5', 1), ('C#6', 1), ('A5', 1)]
AUTUMN = [('F#5', 1.5), ('E5', .5), ('D5', 1), ('B4', 1), ('D5', 1.5), ('E5', .5), ('D5', 1), ('G5', 1)]
WINTER = [('G5', 1), ('F#5', 1), ('E5', 2), ('D5', 2), ('C#5', 1), ('E5', 1)]
NIGHT = [('A5', 1), ('F#5', 1), ('B5', 1.5), ('A5', .5), ('A5', 1), ('C#6', 1), ('D6', 2)]
def dn(seq, k): return [(m(p) - k if p else p, b) for p, b in seq]
# (start, seconds, bass, chord)
CH = [(0, 2, 'D2', 'D3 A3 D4 F#4'), (2, 2, 'C#2', 'E3 A3 C#4 E4'), (4, 2, 'G2', 'D3 G3 B3 D4'), (6, 2, 'A2', 'E3 A3 C#4 E4'), (8, 2, 'B2', 'F#3 B3 D4 F#4'), (10, 2, 'G2', 'D3 G3 B3 D4'),
      (12, 2, 'E2', 'E3 B3 D4 G4'), (14, 1, 'A2', 'E3 A3 D4 E4'), (15, 1, 'A2', 'E3 A3 C#4 E4'), (16, 1, 'D2', 'D3 A3 D4 F#4'), (17, 1, 'G2', 'D3 G3 B3 D4'), (18, 1, 'A2', 'E3 A3 C#4 E4'), (19, 1.3, 'D2', 'D3 A3 D4 F#4')]
def chord(t):
    for a, l, b, c in CH:
        if a <= t < a + l: return b, c.split()
def keys():
    st = S()
    for i in range(16 * 2):                       # spring: rolling sixteenths
        t = i * .125; b, c = chord(t); c = [m(x) for x in c]; pat = [c[0], c[2], c[3], c[2] + 12, c[3], c[1] + 12, c[2] + 12, c[3]]
        piano(st, t, .5, pat[i % 8], .42 + .14 * (i % 4 == 0) + .004 * i, g=.8)
    for t, l, p, v in ln(st, 0, SPRING, .72): piano(st, t, l + .4, p, v, g=1.1); piano(st, t, l + .4, m(p) - 12, v * .7, g=.8)
    for a in (0, 2): piano(st, a, 2.2, chord(a)[0], .6, g=1.)
    return st.x
def bells():
    st = S()
    for i in range(32):                           # winter: small ice notes
        t = 12 + i * .125; b, c = chord(t); c = [m(x) + 24 for x in c]; p = [c[0], c[2], c[1], c[3]][i % 4]; celesta(st, t, p, .34 + .10 * (i % 4 == 0), g=.8, pan=.5 * np.sin(i * .9))
    for t, l, p, v in ln(st, 12, WINTER, .6): musicbox(st, t, m(p) + 12, v, g=.8); harp(st, t, p, .5, g=.7)
    for t in (16, 17, 18, 19): tubular(st, t, 'D4' if t != 18 else 'E4', .62, g=.55)
    for t, l, p, v in ln(st, 16, NIGHT, .6): glock(st, t, m(p), v, g=.5)
    return st.x
def ostinato():
    st = S(); lo, hi = [], []
    for i in range(int(16 / .25) - 0):            # eighths, 4 s to 20 s
        t = 4 + i * .25
        if t >= 19: break
        b, c = chord(t); c = [m(x) for x in c]; acc = i % 4 == 0; quiet = 12 <= t < 15
        lo.append((t, .17, [m(b), m(b) + 12, c[0] if c[0] > m(b) + 6 else c[1], m(b) + 12][i % 4], (.42 if quiet else .74) + .16 * acc))
    for i in range(200):                          # sixteenths above
        t = 4 + i * .125
        if t >= 19: break
        if 12 <= t < 14: continue
        b, c = chord(t); c = [m(x) for x in c]; v = .5 + .14 * (i % 4 == 0); v *= (.35 + .5 * (t - 14)) if 14 <= t < 16 else 1
        hi.append((t, .09, [c[1], c[3], c[2], c[3]][i % 4], v))
    bowed(st, lo, 'vc', 5, 1, legato=False, atk=.015, rel=.07, vib=.2, g=1.1); bowed(st, hi, 'va', 4, 2, legato=False, atk=.01, rel=.05, vib=0, g=.75)
    return st.x
def strings():
    st = S()
    bowed(st, [(a, l + .02, c.split()[2], .45) for a, l, b, c in CH if a < 4], 'va', 4, 3, atk=.35, rel=.4, g=.5)
    bowed(st, ln(st, 4, SUMMER, .8), 'vn1', 8, 4, g=1.1); bowed(st, ln(st, 4, dn(SUMMER, 12), .72), 'vn2', 6, 5, g=.8)
    bowed(st, ln(st, 8, dn(AUTUMN, 12), .82), 'vc', 6, 6, vib=1.2, g=1.25); bowed(st, ln(st, 8, AUTUMN, .5), 'vn1', 6, 7, g=.6)
    bowed(st, [(12, 2, 'B5', .26), (14, 1, 'A5', .32), (15, 1, 'A5', .5)], 'vn1', 6, 8, atk=.5, rel=.3, mute=True, tremolo=.5, g=.6)
    n = ln(st, 16, NIGHT, .92); n[-1] = (19, 1.3, 'D6', .95)
    bowed(st, n, 'vn1', 9, 9, vib=1.2, g=1.2); n2 = [(a, l, m(p) - 12, v) for a, l, p, v in n]; bowed(st, n2, 'vn2', 7, 10, g=1.0); bowed(st, n2, 'va', 5, 11, g=.7)
    for a, b in ((4, 12), (16, 21)):
        for k in (0, 1): bowed(st, [(t, l + .02, c.split()[1 + k], .55) for t, l, _, c in CH if a <= t < b], 'va', 3, 20 + k, atk=.12, g=.5)
        bowed(st, [(t, l + .02, bb, .7) for t, l, bb, c in CH if a <= t < b], 'cb', 3, 30, atk=.08, g=.9)
    return st.x
def brass_choir():
    st = S()
    brass(st, ln(st, 4, dn(SUMMER, 12), .62), 'horn', 4, 1, g=.9)
    for k in (0, 1, 2): choir(st, [(t, l + .05, c.split()[1 + k], .5) for t, l, _, c in CH if 12 <= t < 16], 'oo', 4, 40 + k, g=.7, atk=.4)
    for k in (0, 1, 2, 3): choir(st, [(t, l + .05, m(c.split()[k]) + (12 if k == 0 else 0), .85) for t, l, _, c in CH if t >= 16], 'ah', 4, 50 + k, g=.8, atk=.08)
    n = ln(st, 16, dn(NIGHT, 12), .85); n[-1] = (19, 1.2, 'D5', .95); brass(st, n, 'horn', 4, 3, g=1.0)
    for k in (0, 2, 3): brass(st, [(t, l * .96, c.split()[k], .75) for t, l, _, c in CH if t >= 16], 'horn', 2, 5 + k, g=.55, pan=.3)
    return st.x
def drums():
    st = S()
    for i in range(16): t = 4 + i * .5; bassdrum(st, t, .55 + .2 * (i % 4 == 0), g=.8)
    for i in range(32): t = 4 + i * .25; (timpani(st, t, 'D2' if t >= 8 else 'A1', .28 + .22 * (i % 4 == 3), g=.5) if i % 4 in (1, 3) else None)
    for t in (12, 13, 14): bassdrum(st, t, .5, g=.8); bassdrum(st, t + .25, .3, g=.7)
    for i in range(16): timpani(st, 15 + i / 16, 'A1', .15 + .045 * i, g=.7)
    for i in range(6): t = 16 + i * .5; bassdrum(st, t, .95 if i % 2 == 0 else .6); timpani(st, t, ['D2', 'D2', 'G2', 'G2', 'A2', 'A2'][i], .8 if i % 2 == 0 else .5)
    bassdrum(st, 19, 1.); timpani(st, 19, 'D2', 1.)
    cymbal(st, 4, 2.6, .55, 1.4, g=.8, seed=1); cymbal(st, 8, 2.2, .5, .6, g=.7, seed=2); cymbal(st, 16, 2.8, .85, 1.6, g=1., seed=3); cymbal(st, 19, 2., .9, .7, g=1., seed=4)
    return st.x
