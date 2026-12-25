"""Soundtrack for the 30 s shot. One command rebuilds everything:
    python -I src/audio/score.py            -> out/score_route2.wav, work/stems/*.wav, work/audio_report.json
While working on it, name what changed (strings, orchestra, colour, effects) to render only that, or mix to render nothing and only mix again.
The rest comes from the last run, so do this only with unchanged CUES; the last run before delivery is always the plain command.
Move the picture? Change CUES below and run it again. The music stretches to stay on the cues and every effect follows."""
import site, sys, time; site.addsitedir(site.getusersitepackages()); sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
CUES = dict(
    start=0.0, lake_end=2.95,      # the garden on the ring: fast and low over its lake between trees and small boats
    fall_pass=.78,        # a waterfall leaves the rim behind us on the left
    drop=3.25,            # over the inner edge: the city lies 350 m below
    birds2=3.6, birds2_end=5.4,                                # a flock flies ahead of us
    air1=4.7, air2=6.3,   # two aircraft cross
    bloom=6.5,            # the lower flower of the tower opens its petals
    hall=9.7,             # in under the petals, the garden shaft
    lift_start=8.5, lift_pass=11.65, lift_end=13.0,            # the glass lift rises past us
    rise=10.6,            # the long fall through the hanging gardens, music climbs
    gate=13.45,           # out through the gate, the quick main tune begins
    canopy_start=13.9, canopy_end=15.8,                        # first and last of the canopy leaves
    promenade=14.3, promenade_end=17.3,                        # through a canopy and past people
    bridge_start=15.1, bridge_lock=16.5, bridge_under=19.5,    # first clack, last thunk, we go under it
    birds1=15.8, birds1_end=17.2,
    train_in=16.9, train_peak=18.3, train_out=19.9,            # glass train on the far bank
    canal=17.5,           # low over the water
    hoop=21.5, build=21.5,                                     # backwards through the flower ring, the long build begins
    birds3=22.8, birds3_end=24.2,
    air3=23.6,
    stem=24.4,            # the stem of the terrace slides across the city and covers the sun
    reveal=25.6,          # over the rim of the terrace
    lock=27.3,            # the two towers lock
    ring1=27.78, ring2=28.2, ring3=28.55, ring4=28.85,         # far ring cities light up: right, centre, far right, then the two on the left together
    wave_pass=29.6,       # the light wave reaches the terrace
    end=30.0)
def _arches():
    """Each water arch leaps up .12 s after the camera has crossed it. The same rule is in canal.py."""
    y = np.load(Path(__file__).resolve().parents[2] / 'work' / 'cam.npy')[int(18 * 120):int(25 * 120), 1]; return [round(18 + float(np.argmin(np.abs(y - q))) / 120 + .12, 3) for q in (-278, -288, -298, -308, -320, -334, -348, -390, -404, -418)]
LEAVES = 50
LUFS, PEAK = -14.0, -1.3          # loudness target and limiter ceiling (dBTP)
#          level dB  stage  hall   (reverb sends as a share of the dry level)
MIX = dict(strings=(1.0, .42, .30), brass=(0.0, .50, .34), winds=(5.0, .50, .36), keys=(5.0, .34, .34), choir=(-7.0, .55, .30), pads=(-6.5, .20, .20), perc=(9.0, .36, .26), cymbals=(1.0, .35, .25), bells=(0.0, .50, .70),
           impact=(5.0, .26, .22), light=(2.0, .45, .40), machine=(4.0, .22, .60), water=(2.0, .05, .30), air=(1.0, .10, .30), people=(6.0, .12, .55))
# fader moves in dB per scene, on top of MIX
SCENES = ('lake', 'dive', 'bloom', 'shaft', 'gate', 'canopy', 'canal', 'build', 'terrace', 'rings'); SCENE_CUES = ('start', 'drop', 'bloom', 'hall', 'gate', 'promenade', 'canal', 'build', 'reveal', 'lock')
LEVEL = (3.4, 2.6, 2.0, 2.8, 3.0, 2.6, 3.2, 3.2, 4.1, 4.8)       # the same move for every stem: the shape of the whole piece
RIDE = dict(strings=(1, 0, 0, 0, .5, .5, .5, 1, 0, 0), brass=(2, 2.5, 2.5, 3, 4, 4, 4, 2, 2, 2), winds=(2, 2, 2, 3, 3, 3, 3, 2, 0, 0), keys=(2, 0, 0, 0, 0, 3, 1, 3, 0, 0), choir=(2, 1.5, 2, 1, 2, 2, 2, 1.5, 2, 2), perc=(1, 0, 0, 2, 2, 2, 2, 1, 1, .5),
            bells=(2, 0, 2, 3, 0, 0, 0, 2, 0, 4), light=(0, 0, 3, 0, 0, 0, 0, 0, 0, 0), machine=(0, 0, 2, 2, 5, 7, 4, 0, 0, 0), water=(3, 1, 1, -3, -3, -3, 0, 0, 0, 1), air=(2, 4, 3, 1, 1, 1, 1, 3, 4, 2), people=(4, 0, 0, 1, 5, 6, 2, 2, 2, 3))
import json, os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'      # one maths thread per process: each extra one reserves tens of MB
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from functools import lru_cache
from pathlib import Path
import prep
from engine import *
from music import compose, colour
from effects import effects, leaf_times
CUES['arches'] = _arches()
ROOT = Path(__file__).resolve().parents[2]
@lru_cache(None)
def _read(name):
    c = CACHE / 'rec' / (name.replace('/', '__') + '.npy')
    if not c.exists():
        c.parent.mkdir(parents=True, exist_ok=True); x = prep.read(ROOT / 'assets' / 'audio' / name); q = c.with_suffix(f'.{os.getpid()}.tmp.npy'); np.save(q, x)
        try: os.replace(q, c)
        except PermissionError: q.unlink(missing_ok=True)       # another process was faster
        return x
    return np.load(c, mmap_mode='r')
def clip(name, a=0.0, d=None):
    """A piece of a recording and the time of its attack inside that piece."""
    x = _read(name); x = np.array(x[int((a or 0) * SR):][:None if d is None else int(d * SR)]); e = np.abs(x).max(1); return x, float(np.argmax(e > .35 * e.max())) / SR
def eq(k, x):
    """Corrective tone per stem."""
    if k in ('strings',): x = biquad(hp(x, 38), 'peak', 300, -1.5, .7); x = biquad(x, 'peak', 3200, -2.0, .8); x = biquad(x, 'high', 9000, 1.5)
    if k == 'brass': x = biquad(hp(x, 45), 'peak', 350, -2.0, .8); x = biquad(x, 'peak', 2800, -1.5, .8)
    if k == 'choir': x = biquad(hp(x, 110), 'peak', 2900, -3.0, .9); x = biquad(x, 'high', 8000, -2.0)
    if k == 'keys': x = biquad(hp(x, 45), 'peak', 280, -1.5, .8)
    if k == 'winds': x = hp(x, 180)
    if k == 'perc': x = biquad(hp(x, 28), 'peak', 240, -2.0, .9)
    if k == 'cymbals': x = biquad(hp(x, 250), 'peak', 3500, -3.0, .7)
    if k == 'bells': x = hp(x, 90)
    if k == 'impact': x = biquad(hp(x, 26), 'peak', 300, -2.0, .8)
    if k == 'machine': x = hp(x, 45)
    if k in ('water', 'air'): x = biquad(hp(x, 60), 'peak', 3200, -2.0, .7)
    return x
TMP = ROOT / 'work' / 'audio_tmp'
def part(job):
    """One share of the rendering, in its own process. Buffers travel through files."""
    kind, C = job
    if kind == 'effects': _, T, *_ = compose(C, clip, only=('none',)); bus = effects(C, clip, T, LEAVES)
    elif kind == 'colour': bus, T, H, at, dyn = compose(C, clip, only=('none',)); bus.update(pads=buf(), choir=buf()); colour(bus, T, H, at, dyn, C); bus = {k: bus[k] for k in ('pads', 'choir')}
    else: only = ('strings',) if kind == 'strings' else ('brass', 'winds', 'keys', 'perc', 'bells'); bus = {k: v for k, v in compose(C, clip, only=only)[0].items() if k in only}
    for k, v in bus.items(): np.save(TMP / f'{k}.npy', v)
    return list(bus)
def main():
    clock = time.time(); step = lambda s: print(f'{time.time() - clock:6.1f}s  {s}', flush=True); C = CUES; order = [C[k] for k in ('start', 'drop', 'bloom', 'hall', 'rise', 'gate', 'canal', 'build', 'reveal', 'lock', 'ring1', 'ring2', 'ring3', 'ring4', 'end')]
    assert all(b - a > .15 for a, b in zip(order, order[1:])) and abs(C['end'] - DUR) < 1e-6, 'cues that carry the beat must stay in order'
    prep.main(); TMP.mkdir(parents=True, exist_ok=True); bus = {}; groups = ('strings', 'orchestra', 'colour', 'effects'); named = [a for a in sys.argv[1:] if a in groups + ('mix',)]; todo = [g for g in groups if not named or g in named]; seen = TMP / 'cues.json'
    assert not named or seen.exists() and json.loads(seen.read_text()) == C, 'the cues changed since the last full run: run without arguments'
    with ProcessPoolExecutor(4) as ex:
        for names in ex.map(part, [(k, C) for k in todo]): step('rendered ' + ', '.join(names))
    seen.write_text(json.dumps(C)); bus = {k: np.load(TMP / f'{k}.npy') for k in MIX}
    T = compose(C, clip, only=('none',))[1]
    stage = room((2.5, 2.1, 1.15), (34, 27, 15), .020, .55, 1.0, .9, seed=4, length=2.6); hall = room((4.4, 3.7, 1.7), (52, 44, 60), .038, .45, 1.0, .8, seed=9, length=4.2); hall = hp(hall, 160, 1); stage = hp(stage, 90, 1)
    inside = curve([(-PRE, 0), (C['hall'] - .15, 0), (C['hall'] + .3, .8), (C['hall'] + .6, 1), (C['gate'] - .03, 1), (C['gate'] + .02, 0), (DUR, 0)]); far = curve([(-PRE, .30), (2, .28), (C['drop'], .30), (C['hall'], .10), (C['gate'] + .3, .16), (C['canal'], .22), (C['build'], .26), (C['reveal'], .34), (C['lock'], .42), (C['ring3'], .42), (C['ring4'], .50), (DUR, .50)])
    out_cut = curve([(-PRE, 1), (C['gate'] - .02, 1), (C['gate'] + .30, .22), (C['gate'] + 3, .5), (C['gate'] + 4, 1), (DUR, 1)]); music = ('strings', 'brass', 'winds', 'keys', 'choir', 'pads', 'perc', 'cymbals', 'bells')
    edges = [C[k] for k in SCENE_CUES]; RIDE[''] = LEVEL; ride = lambda k: curve([(-PRE, RIDE[k][0])] + [q for i in range(1, len(edges)) for q in ((edges[i] - .16, RIDE[k][i - 1]), (edges[i] - .02, RIDE[k][i]))] + [(DUR, RIDE[k][-1])]) if k in RIDE else np.zeros(N)
    breath = curve([(-PRE, 0)] + [q for c, d, w in ((C['drop'], -17, .13), (C['hall'], -4, .05), (C['rise'], -5, .06), (C['gate'], -8, .09), (C['build'], -5, .06), (C['reveal'], -14, .12), (C['lock'], -6, .07), (C['ring1'], -2, .04), (C['ring2'], -2, .04), (C['ring3'], -2, .04), (C['ring4'], -9, .06)) for q in ((c - w - .05, 0), (c - w, d), (c - .004, d), (c - .001, 0))] + [(DUR, 0)]) + curve([(-PRE, 0), (C['build'] - .1, 0), (C['build'] + .4, 1.0), (C['reveal'] - 1.8, .5), (C['reveal'] - .3, 0), (C['lock'] - .06, 0), (C['lock'] - .01, -.8), (C['ring3'], -.6), (C['ring4'] - .02, -.4), (C['ring4'] - .005, 2.2), (DUR, 2.2)])      # a short held breath makes the next hit feel bigger
    for k in list(bus):
        bus[k] *= db(ride('') + ride(k) + (breath if k != 'impact' else 0))[:, None].astype(np.float32)
        lev, s, h = MIX[k]; x = eq(k, bus[k]) * db(lev).astype(np.float32); ws = verb(x * (1 - .55 * inside)[:, None].astype(np.float32), stage) * (s * 1.0); wh = verb(x * ((inside * 1.5 + far * (1 if k in music or k in ('light', 'impact') else .4)))[:, None].astype(np.float32), hall) * (h * out_cut)[:, None].astype(np.float32)
        if k == 'bells': x = x * .75
        bus[k] = x + ws + wh
    step('rooms')
    duck = curve([(-PRE, 0), (C['lock'] - .01, 0), (C['lock'] + .01, 1), (C['lock'] + .20, .6), (C['lock'] + .5, 0), (DUR, 0)])
    for k in ('pads', 'choir', 'air', 'water'): bus[k] *= db(-3 * duck)[:, None].astype(np.float32)
    gap = curve([(-PRE, 0)] + [q for c in (C['drop'], C['reveal']) for q in ((c - .17, 0), (c - .12, -10), (c - .010, -10), (c - .004, 0))] + [(DUR, 0)])      # on the tip even the echo of the room is held back
    for k in bus: bus[k] *= db(gap)[:, None].astype(np.float32)
    # ---- master: the same linear tone and the same gain curve go on every stem, so the stems add up to the finished mix
    def tone(x):
        x = biquad(hp(x, 27), 'low', 120, 2.9); x = biquad(x, 'peak', 260, -.8, .8); x = biquad(x, 'peak', 3000, -1.0, .7); x = biquad(x, 'high', 8000, 2.6); m = x.mean(1); s = hp((x[:, 0] - x[:, 1]) / 2, 110, 2); return np.stack([m + s, m - s], 1).astype(np.float32)
    for k in bus: bus[k] = tone(bus[k])
    mix = sum(bus.values()); i0 = int(PRE * SR); n = int(DUR * SR); G = db(LUFS - integrated(mix[i0:i0 + n])); y, gr = compress(mix * G, -15, 1.7, .025, .30); gain = (y.mean(1) + 1e-12) / ((mix * G).mean(1) + 1e-12)
    gain = db(-np.interp(np.arange(N), np.arange(len(gr)) * 48 + 24, gr)) * G; y = mix * gain[:, None]; t = np.arange(n) / SR; ends = np.minimum(np.clip(t / .0015, 0, 1), np.clip((DUR - t) / .180, 0, 1)); ends = (.5 - .5 * np.cos(np.pi * ends)); y = y[i0:i0 + n] * ends[:, None]; trim = 1.0
    for _ in range(4): z, lg = limiter(y * trim, PEAK); trim *= db(LUFS - integrated(z))
    z, lg = limiter(y * trim, PEAK); total = gain[i0:i0 + n] * ends * trim * db(-lg); z = z.astype(np.float32); step('master')
    (ROOT / 'work' / 'stems').mkdir(parents=True, exist_ok=True); (ROOT / 'out').mkdir(exist_ok=True); save(ROOT / 'out' / 'score_route2.wav', z)
    peaks = {}
    for k in bus: q = bus[k][i0:i0 + n] * total[:, None]; save(ROOT / 'work' / 'stems' / f'{k}.wav', q); peaks[k] = [round(float(truepeak(q)), 1), round(float(integrated(q)), 1)]
    rep = dict(cues=C, leaves=LEAVES, lufs=round(float(integrated(z)), 2), true_peak=round(float(truepeak(z)), 2), limiter_max_db=round(float(lg.max()), 1), limiter_at_cues={k: round(float(lg[int(C[k] * SR):][:int(.3 * SR)].max()), 1) for k in ('start', 'drop', 'bloom', 'hall', 'gate', 'build', 'reveal', 'lock', 'ring1', 'ring2', 'ring3', 'ring4')}, compressor_max_db=round(float(gr.max()), 1), stems_peak_lufs=peaks, leaf_times=[[i, round(t, 4)] for i, t, _ in leaf_times(C, LEAVES, T)], form={k: getattr(T.f, k) for k in ('GA', 'BU', 'HA', 'RI', 'S', 'B2', 'DR', 'R', 'END')}, beats={f'{b:g}': round(t, 3) for b, t in zip(T.f.BE, T.f.TI)}); (ROOT / 'work' / 'audio_report.json').write_text(json.dumps(rep, indent=1)); step(f"done: {rep['lufs']} LUFS, {rep['true_peak']} dBTP, limiter up to {rep['limiter_max_db']} dB, compressor up to {rep['compressor_max_db']} dB")
    for k, v in peaks.items(): print(f'   {k:9s} peak {v[0]:6.1f} dBTP   {v[1]:6.1f} LUFS')
if __name__ == '__main__': main()
