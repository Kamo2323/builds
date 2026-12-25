"""Balance and master. Reads work/audio/music.npy and sfx.npy, writes out/score.wav, out/music.wav, out/sfx.wav (48 kHz, 24 bit, 45.000 s).
The stems carry the same master gain, so music + sfx = score. All gain curves are smoothed round the circle, so the loop keeps its level."""
import os, sys
import numpy as np, soundfile as sf, scipy.signal as sg, scipy.ndimage as nd
from events import *
from kit import ROOT, db, smooth, curve
from meter import integrated, kweight
TARGET, CEIL, SFX = -14.0, -1.6, 0.0      # LUFS, limiter ceiling in dBTP, level of the effects against the music in dB
def peak4(x):      # largest value between the samples too, by four times oversampling round the circle
    p = 64; y = np.vstack([x[-p:], x, x[:p]]); m = np.zeros(len(x), np.float32)
    for c in (0, 1): u = np.abs(sg.resample_poly(y[:, c], 4, 1))[4 * p:4 * p + 4 * len(x)].reshape(-1, 4).max(1); m = np.maximum(m, u)
    return m
def main():
    m, s = (np.load(os.path.join(ROOT, 'work', 'audio', f)) for f in ('music.npy', 'sfx.npy')); s = s * float(db(SFX)); x = m + s
    lev = 10 * np.log10(np.maximum(smooth((kweight(x) ** 2).sum(1), .12), 1e-9)); over = np.maximum(lev - (integrated(x) + 3.5), 0); glue = db(-over * (1 - 1 / 1.6)); glue = smooth(glue, .06)      # soft 1.6 : 1 above the average level
    g = glue.astype(np.float32); G = 1.
    for _ in range(4):
        y = x * (g * G)[:, None]; pk = np.maximum(peak4(y), np.maximum(abs(m).max(1), abs(s).max(1)) * g * G * .86); need = np.minimum(1, float(db(CEIL)) / np.maximum(pk, 1e-6)); hold = nd.minimum_filter1d(need, 2 * 240 + 1, mode='wrap'); lim = nd.uniform_filter1d(nd.uniform_filter1d(hold, 241, mode='wrap'), 241, mode='wrap'); l = integrated(y * lim[:, None]); G *= float(db(TARGET - l))
    y = x * (g * G)[:, None]; pk = np.maximum(peak4(y), np.maximum(abs(m).max(1), abs(s).max(1)) * g * G * .86); need = np.minimum(1, float(db(CEIL)) / np.maximum(pk, 1e-6)); lim = nd.uniform_filter1d(nd.uniform_filter1d(nd.minimum_filter1d(need, 481, mode='wrap'), 241, mode='wrap'), 241, mode='wrap'); tot = (g * G * lim)[:, None]
    for name, z in (('music', m), ('sfx', s), ('score', x)): sf.write(os.path.join(ROOT, 'out', name + '.wav'), z * tot, SR, subtype='PCM_24')
    print('gain %.1f dB, glue up to %.1f dB, limiter up to %.1f dB, working %.1f %% of the time' % (20 * np.log10(G), -20 * np.log10(g.min()), -20 * np.log10(lim.min()), 100 * np.mean(lim < .97)))
if __name__ == '__main__': main()
