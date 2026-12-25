"""For every cue: in which band does the effect stand out most from the music, and by how many dB, in the 30 ms after the attack. Below 0 dB it is masked."""
import os, json
import numpy as np, soundfile as sf, scipy.signal as sg
from events import *
from kit import ROOT
m, s = (sf.read(os.path.join(ROOT, 'out', f))[0].mean(1) for f in ('music.wav', 'sfx.wav')); BD = ((50, 130), (130, 350), (350, 900), (900, 2200), (2200, 4500), (4500, 9000)); E = {}
def en(x): return [np.convolve(sg.sosfiltfilt(sg.butter(2, b, 'band', fs=SR, output='sos'), x) ** 2, np.ones(1440) / 1440, 'full')[1439:] for b in BD]
M, F = en(m), en(s); G = {}
for t, n_ in json.load(open(os.path.join(ROOT, 'work', 'audio', 'cues.json'))):
    i = int(t * SR) - 48; d = [10 * np.log10((F[k][i] + 1e-12) / (M[k][i] + 1e-9)) for k in range(6)]; k = int(np.argmax(d)); G.setdefault(n_.rstrip('0123456789. '), []).append((round(d[k]), BD[k][0], round(10 * np.log10(max(F[q_][i] for q_ in range(6)) + 1e-12))))
for n_, v in G.items(): print(f'{n_:22s}', ' '.join(f'{a:+d}@{b}({c})' for a, b, c in v[:24]))
