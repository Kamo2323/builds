"""Checks the harmony of the finished music: which pitch classes sound in each bar, and how much energy lies outside the notes the score uses (G minor with E and F sharp)."""
import os, sys
import numpy as np, soundfile as sf
from events import *
from kit import ROOT
N_ = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']; x = sf.read(os.path.join(ROOT, 'out', 'music.wav'))[0].mean(1)
for sec, a, b, k in SECT:
    for i in range(k):
        t0, t1 = at(sec, i), at(sec, i + 1); s = x[int(t0 * SR):int(t1 * SR)]; X = np.abs(np.fft.rfft(s * np.hanning(len(s)), 2 ** 17)) ** 2; f = np.fft.rfftfreq(2 ** 17, 1 / SR); j = (f > 95) & (f < 2100); m = 69 + 12 * np.log2(f[j] / 440); w = X[j] / f[j]; near = np.abs(m - np.round(m)) < .3; c = np.bincount(np.round(m[near]).astype(int) % 12, w[near], 12); c /= c.sum(); o = np.argsort(-c)
        out = c[1] + c[8] + c[11]; print(f'{sec:7s}{i + 1} {t0:6.2f}', ' '.join(f'{N_[q_]}{100 * c[q_]:.0f}' for q_ in o[:6]), f'| foreign {100 * out:.1f}%', '<<<' if out > .05 else '')
