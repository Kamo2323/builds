"""Measures out/score.wav and the stems. Exit code 1 when a hard limit fails."""
import json, os, subprocess, sys
import numpy as np, soundfile as sf, scipy.signal as sg
from events import *
from meter import *
from kit import ROOT
bad = []
def need(ok, txt): print(('ok    ' if ok else 'FAIL  ') + txt); bad.append(txt) if not ok else 0
def onset(m, t, w=.05):
    """Seconds between the cue and the strongest rise of level near it. Uses the best of several bands."""
    best = None
    for lo, hi in ((60, 300), (300, 1200), (1200, 5000), (5000, 14000)):
        i0 = int((t - .15) * SR); seg = np.take(m, np.arange(i0, i0 + int(.3 * SR)), mode='wrap'); y = sg.sosfiltfilt(sg.butter(2, (lo, hi), 'band', fs=SR, output='sos'), seg); k = 96; e = np.log(np.sqrt(np.convolve(y ** 2, np.ones(k) / k, 'same')) + 1e-5); d = e[k * 2:] - e[:-k * 2]; c = np.arange(len(d)) / SR + k / SR - .15; j = np.abs(c) <= w; u = d[j]; q_ = np.argmax(u)
        if best is None or u[q_] > best[0]: best = (float(u[q_]), float(c[j][q_]))
    return best
if __name__ == '__main__':
    x, sr = sf.read(os.path.join(ROOT, 'out', 'score.wav')); inf = sf.info(os.path.join(ROOT, 'out', 'score.wav')); mu = sf.read(os.path.join(ROOT, 'out', 'music.wav'))[0]; fx = sf.read(os.path.join(ROOT, 'out', 'sfx.wav'))[0]
    need(sr == 48000 and inf.subtype == 'PCM_24' and x.shape == (2160000, 2), f'format {sr} Hz {inf.subtype} {x.shape[1]} channels {len(x) / sr:.6f} s'); l = integrated(x); need(abs(l + 14) < .5, f'integrated {l:.2f} LUFS (own meter)')
    import pyloudnorm; print('      pyloudnorm says %.2f LUFS' % pyloudnorm.Meter(sr).integrated_loudness(x)); r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', os.path.join(ROOT, 'out', 'score.wav'), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[-1]; g = lambda k: float(r.split(k)[1].split()[0]); print('      ffmpeg says I %.1f LUFS, LRA %.1f LU, true peak %.2f dBFS' % (g('I:'), g('LRA:'), g('Peak:'))); need(g('Peak:') < -1.5, 'true peak below -1.5 dBTP'); need(abs(x).max() < 1, f'no clipping, sample peak {20 * np.log10(abs(x).max()):.2f} dBFS'); need(np.abs(mu + fx - x).max() < 1e-5, 'music + sfx = score'); need(abs(x.mean(0)).max() < 1e-3, f'DC offset {abs(x.mean(0)).max():.1e}')
    d = np.abs(np.diff(np.vstack([x[-2400:], x[:2400]]), axis=0)).max(1); need(d[2399] <= np.percentile(d, 99), f'loop point: step {d[2399]:.5f}, 99th percentile around it {np.percentile(d, 99):.5f}'); y2 = np.vstack([x[-SR:], x[:SR]]); s2 = np.diff(y2, 2, axis=0); need(np.abs(s2[SR - 3:SR + 2]).max() <= np.percentile(np.abs(s2[SR - 4800:SR + 4800]), 99.5), 'loop point: no kink in the waveform'); t, c = loud(x, .4, .1); need(abs(c[0] - c[-1]) < 1.5, f'loudness at the loop {c[-2]:.1f} {c[-1]:.1f} | {c[0]:.1f} {c[1]:.1f} LUFS')
    a = np.array([10 * np.log10(np.mean(x[int(p * SR):int(q * SR)] ** 2) + 1e-12) for p, q in ((T['launch'] - .12, T['launch'] - .01), (S['strike'][1] - .3, S['strike'][1]), (T['launch'], T['launch'] + .3))]); need(a[0] < a[1] - 14 and a[0] < a[2] - 14, 'breath before the launch: strikes %.0f, breath %.0f, launch %.0f dB' % (a[1], a[0], a[2]))
    f, tt, Z = sg.stft(x.mean(1), SR, nperseg=4800, noverlap=2400); P = abs(Z) ** 2; k = lambda p, q: P[(f >= p) & (f < q)].sum(0); r_ = 10 * np.log10((k(2000, 5000) + 1e-12) / (k(80, 2000) + 1e-12)); lv = 10 * np.log10(P.sum(0) + 1e-12); i = lv > lv.max() - 30; print('      2 to 5 kHz against 80 to 2000 Hz: median %.1f dB, 95th percentile %.1f dB, worst %.1f dB at %.2f s' % (np.median(r_[i]), np.percentile(r_[i], 95), r_[i].max(), tt[i][r_[i].argmax()])); need(np.percentile(r_[i], 95) < -4, 'no harsh build-up between 2 and 5 kHz')
    C_ = json.load(open(os.path.join(ROOT, 'work', 'audio', 'cues.json'))); m = fx.mean(1); off = [(n_, tc, *onset(m, tc)) for tc, n_ in C_]; near = [(n_, tc, *onset(m, tc, .020)) for tc, n_ in C_]; w = [(n_, tc, round(s, 1)) for (n_, tc, s, o), q_ in zip(near, off) if s < max(.7, .4 * q_[2])]; print(f'      effects: {len(near)} cues, median distance to the attack {1000 * np.median([abs(o[3]) for o in near]):.1f} ms, no clear attack within 20 ms:', w)
    m = mu.mean(1); dn = [(f'{n_} bar {b + 1}', at(n_, b)) for n_, _, _, k_ in SECT for b in range(k_) if b == 0]; off = [(n_, tc, *onset(m, tc)) for n_, tc in dn]; print('      music downbeats (ms):', {n_: round(1000 * o) for n_, tc, s, o in off}); n2 = [(n_, tc, *onset(m, tc, .020)) for n_, tc in dn]; w2 = [(n_, round(s, 1)) for (n_, tc, s, o), q_ in zip(n2, off) if s < max(.7, .4 * q_[2])]; need(len(w) <= len(C_) * .05 and not w2, f'cues and downbeats within 20 ms {w2}')
    table(x); print('sfx minus music, LUFS per span:', end=' '); t, a_ = loud(mu); t, b_ = loud(fx); print({n_: round(float(b_[(t >= p) & (t < q)].mean() - a_[(t >= p) & (t < q)].mean()), 1) for n_, p, q in SPANS})
    sys.exit(1 if bad else 0)
