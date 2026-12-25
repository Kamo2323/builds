"""Measures every sample once: true pitch (the octave in the file names differs between folders), onset and level. Writes work/audio/index.json."""
import os, re, json, sys
import numpy as np, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); SMP = os.path.join(ROOT, 'work', 'audio', 'samples'); IDX = os.path.join(ROOT, 'work', 'audio', 'index.json')
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
PITCHED = dict(cello=1, viola=1, violin=1, bass=1, cello_sp=1, viola_sp=1, violin_sp=1, violin_tr=1, cello_pz=1, viola_pz=1, violin_pz=1, bass_pz=1, horn=1, trombone=1, tuba=1, harp=0, glock=0, tub=0, tub_low=0, handchime=0, wineglass=0, vibes_bow=0, belltree=0)
def note(fn):
    m = re.search(r'(?:^|_)([A-G])(#?)(-?\d)(?:_|\.|$)', fn); return None if not m else PC[m[1]] + (1 if m[2] else 0) + 12 * (int(m[3]) + 1)
def one(a):
    d, f = a; x, sr = sf.read(os.path.join(SMP, d, f), dtype='float32', always_2d=True); m = x.mean(1); e = np.sqrt(np.convolve(m ** 2, np.ones(96) / 96, 'same')); pk = e.max(); on = int(np.argmax(e > pk * .06)); on = max(on - 60, 0); r = dict(dir=d, file=f, sr=sr, len=len(m) / sr, on=on / sr, peak=float(np.abs(x).max()), rms=float(pk), t_peak=float(e.argmax() / sr))
    q = e[on:on + int(.25 * sr)]; r['a50'] = float(np.argmax(q > .5 * q[:int(.2 * sr)].max()) / sr)      # time from onset to half level, where the ear places the note
    n = note(f)
    if n is not None and d in PITCHED:
        s = m[on + int(.12 * sr):on + int(.12 * sr) + 2 ** 16 if d.endswith(('_sp', '_pz')) is False else on + int(.12 * sr) + 2 ** 14]; s = s - s.mean(); w = np.hanning(len(s)); X = np.abs(np.fft.rfft(s * w, 2 ** 19)); X /= X.max() + 1e-12; fr = sr / 2 ** 19; best = None
        bar = d in ('glock', 'tub', 'tub_low', 'handchime', 'belltree', 'vibes_bow', 'wineglass')
        def pk_at(h0, c=30):
            lo, hi = int(h0 * 2 ** (-c / 1200) / fr), int(h0 * 2 ** (c / 1200) / fr) + 1; return X[lo:hi].max() if hi < len(X) else 0
        sc = []
        for o in (-1, 0, 1, 2):
            f0 = 440 * 2 ** ((n + 12 * o - 69) / 12)
            v = sum(pk_at(f0 * h) ** .5 / h ** .5 for h in range(1, 7)) - .8 * sum(pk_at(f0 * (h + .5)) ** .5 for h in range(0, 3)) if not bar else pk_at(f0, 60); sc.append(round(float(v), 2))
        r['oct'] = sc; r['name'] = n
        o = PITCHED[d] if not bar else [-1, 0, 1, 2][int(np.argmax(sc))]
        f0 = 440 * 2 ** ((n + 12 * o - 69) / 12); num = den = 0      # fine tuning from the first partials
        for h in ((1, 2, 3, 4) if not bar else (1,)):
            lo, hi = int(f0 * h * 2 ** (-70 / 1200) / fr), int(f0 * h * 2 ** (70 / 1200) / fr) + 1
            if hi < len(X): k = lo + X[lo:hi].argmax(); num += X[k] * 1200 * np.log2(k * fr / (f0 * h)); den += X[k]
        r['midi'] = n + 12 * o; r['cents'] = round(num / max(den, 1e-9), 1)
    return r
def main():
    J = [(d, f) for d in sorted(os.listdir(SMP)) if os.path.isdir(os.path.join(SMP, d)) for f in sorted(os.listdir(os.path.join(SMP, d))) if f.endswith('.wav')]
    with ProcessPoolExecutor(3) as ex: R = list(ex.map(one, J, chunksize=16))
    json.dump(R, open(IDX, 'w')); return R
if __name__ == '__main__':
    R = main(); D = {}
    for r in R: D.setdefault(r['dir'], []).append(r)
    for d, L in D.items():
        P = [r for r in L if 'midi' in r]; print(f"{d:10s} n={len(L):3d} sr={ {r['sr'] for r in L} } len {min(r['len'] for r in L):.1f}-{max(r['len'] for r in L):.1f} on {max(r['on'] for r in L):.2f} rms {min(r['rms'] for r in L):.3f}-{max(r['rms'] for r in L):.3f}", (f"oct {np.round(np.mean([r['oct'] for r in P], 0), 2)} midi {min(r['midi'] for r in P)}-{max(r['midi'] for r in P)} cents {min(r['cents'] for r in P)}..{max(r['cents'] for r in P)}" if P else ''))
