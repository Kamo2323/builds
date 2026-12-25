"""Read the music as notes, without rendering any sound (a few seconds):  python -I src/audio/check_notes.py
Prints beat lengths, instrument ranges, notes that do not belong to the chord, clashes between held notes, joins between sections, and how the tempo reacts when a cue moves."""
import site, sys; site.addsitedir(site.getusersitepackages()); sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import numpy as np, music
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from score import CUES, clip
from engine import B
NAME = 'C C# D Eb E F F# G G# A Bb B'.split(); nm = lambda n: f'{NAME[n % 12]}{n // 12 - 1}'
RANGE = dict(vln=(55, 103), vln_spic=(55, 100), vln_trem=(55, 100), svln=(55, 103), vla=(48, 88), vla_spic=(48, 88), vla_trem=(48, 88), vc=(36, 81), vc_spic=(36, 81), vc_trem=(36, 81), cb=(24, 60), horn=(34, 77), tpt=(52, 86), tbn=(34, 72), tuba=(26, 60),
             flute=(60, 98), clar=(50, 94), harp=(24, 103), piano=(21, 108), glock=(79, 108), chime=(60, 103), tbell=(60, 77), tbell2=(60, 77), timp=(38, 57))
HELD = ('vln', 'svln', 'vla', 'vc', 'cb', 'horn', 'tpt', 'tbn', 'tuba', 'flute', 'clar')
def record(C):
    """Run the composition with the instruments replaced by a notebook."""
    log = []; keep = music.sus, music.hit, music.section, music.add
    music.sus = lambda bus, inst, midi, t, dur, dyn=.6, g=1.0, *a, **k: log.append((inst, midi, t, dur, g))
    music.section = lambda bus, inst, midi, t, dur, dyn=.6, g=1.0, *a, **k: log.append((inst, midi, t, dur, g))
    music.hit = lambda bus, inst, midi, t, dyn=.7, g=1.0, dur=None, *a, **k: log.append((inst + '*', midi, t, dur or .1, g))
    music.add = lambda *a, **k: None
    try: _, T, H, _, _ = music.compose(C, clip)
    finally: music.sus, music.hit, music.section, music.add = keep
    return log, T, H
def tempo(C):
    f = music.form(C).f; b, t = np.array(f.BE), np.array(f.TI); return b, t, np.diff(t) / np.diff(b)
def main():
    C = CUES; log, T, H = record(C); f = T.f; label = {0: 'start', f.BU: 'drop', f.BU + 5: 'bloom', f.HA: 'hall', f.RI: 'rise', f.S: 'gate', f.S + 6: 'canal', f.B2: 'build', f.DR: 'reveal', f.R: 'lock', **{f.R + i: f'ring{i}' for i in range(1, 5)}, f.END: 'end'}
    print('beat length per section'); b, t, q = tempo(C)
    for i in range(len(q)): print(f'   {label[b[i]]:10s} to {label[b[i+1]]:10s} {b[i+1] - b[i]:5.2f} beats in {t[i+1] - t[i]:5.2f} s = {q[i]:.3f} s per beat' + (f'   {100 * (q[i] / q[i-1] - 1):+.0f}%' if i else ''))
    for k, bb in (('canal', f.S + 6), ('bloom', f.BU + 5)): print(f'   {k}: beat falls {1000 * (T(bb) - C[k]):+.0f} ms from the cue')
    print(f'{len(log)} notes'); bad = Counter(); far = Counter()
    for inst, n, *_ in log:
        i = inst.rstrip('*'); lo, hi = RANGE[i]; d = min(abs(a['midi'] - n) for a in B.load(i))
        if not lo <= n <= hi: bad[(i, nm(n))] += 1
        if d > 4.6: far[(i, nm(n), round(d, 1))] += 1
    print('outside the real range of the instrument:', dict(bad) or 'none'); print('more than 4.6 semitones from the nearest recording:', dict(far) or 'none')
    pcs = lambda h: {h[2] % 12} | {x % 12 for x in h[3]}; tb = [(T(h[0]), T(h[1]), h) for h in H]; out = Counter()
    for inst, n, s, d, g in log:
        if inst.endswith('*') or d < .20: continue
        mid = [h for a, e, h in tb if a - .02 <= s + min(d, .3) * .5 < e]
        if mid and n % 12 not in pcs(mid[0]): out[(round(s, 2), nm(n), nm(mid[0][2]) + ' ' + ' '.join(nm(x) for x in mid[0][3]))] += 1
        for a, e, h in tb:                            # a note held into the next chord
            if a - .02 <= s < e and s + d > e + .16 and e < 29.9:
                nx = [h2 for a2, e2, h2 in tb if abs(a2 - e) < .01]
                if nx and n % 12 not in pcs(nx[0]): out[(round(s, 2), nm(n) + ' held', 'into ' + nm(nx[0][2]) + ' ' + ' '.join(nm(x) for x in nx[0][3]))] += 1
    print('held notes that are not in the chord (time, note, chord):'); [print('  ', *k, f'x{v}') for k, v in sorted(out.items())]
    ho = [(i, n, s, d) for i, n, s, d, g in log if i in HELD and d >= .2 and s > -.1]; cl = {}
    for x in range(len(ho)):
        for y in range(x):
            a, b_ = ho[x], ho[y]; ov = min(a[2] + a[3], b_[2] + b_[3]) - max(a[2], b_[2]); iv = abs(a[1] - b_[1])
            if ov > .15 and iv in (1, 13): lo, hi = sorted((a, b_), key=lambda q: q[1]); cl.setdefault((round(max(a[2], b_[2]), 2), nm(lo[1]), nm(hi[1])), set()).add(f'{lo[0]}/{hi[0]} {ov:.2f}s')
    print('semitone clashes between held notes (a semitone or an octave plus a semitone, longer than 0.15 s):'); [print('  ', *k, ', '.join(sorted(v)[:4])) for k, v in sorted(cl.items())] or print('   none')
    g = np.arange(0, 29.7, .01); cover = np.zeros(len(g), int)
    for i, n, s, d in ho + [(i, n, s, d) for i, n, s, d, _ in log if i in HELD and s <= -.1]: cover += (g >= s) & (g < s + d)
    print('fewest held notes sounding at any moment:', cover.min(), 'at', round(g[cover.argmin()], 2), '| at the joins:', {label[x]: int(cover[(np.abs(g - T(x)) < .03)].min()) for x in label if 0 < T(x) < 29.6})
    tune = [(s, d, n) for i, n, s, d, _ in log if i == 'vln' and s >= -.01]; tune = sorted({(round(s, 3), max(d2 for s2, d2, n2 in tune if abs(s2 - s) < .004 and n2 == max(n3 for s3, _, n3 in tune if abs(s3 - s) < .004)), max(n3 for s3, _, n3 in tune if abs(s3 - s) < .004)) for s, d, n in tune if d > .15}); print('top violin line:', ' '.join(f'{nm(n)}@{s:.2f}' for s, d, n in tune))
    print('one cue moved, everything after it kept: shortest and longest beat, largest step between neighbours ')
    names = [k for k in ('drop', 'bloom', 'hall', 'rise', 'gate', 'canal', 'build', 'reveal', 'lock')]
    with ProcessPoolExecutor(4) as ex: [print(q) for q in ex.map(moved, [(k, dt) for dt in (.25, .5) for k in names])]
def moved(job):
    """Move one cue and compose again: the tempo must stay smooth and nothing may break."""
    k, dt = job; C = CUES; D = dict(C, **{k: C[k] + dt}); order = [D[x] for x in ('start', 'drop', 'hall', 'rise', 'gate', 'build', 'reveal', 'lock', 'ring1', 'ring2')]
    if min(np.diff(order)) < .15: return f'   {k} +{dt}: cues would cross'
    b, t, q = tempo(D); q = q[2:-5]; r = max(max(x / y, y / x) for x, y in zip(q[1:], q)); record(D); return f'   {k:10s} +{dt:.2f}  {q.min():.3f} to {q.max():.3f} s, step {100 * (r - 1):.0f}%'
if __name__ == '__main__': main()
