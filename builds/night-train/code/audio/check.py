"""Measures the finished track: loudness, peak, balance per section, clicks, mono safety, cue timing and instrument tuning."""
import os, subprocess, sys, wave; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dsp import *
from cues import *
from mix import FADERS
def read(p):
    with wave.open(p) as w: b = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, 3); print('wav', w.getframerate(), 'Hz', w.getsampwidth() * 8, 'bit', w.getnchannels(), 'ch', w.getnframes() / w.getframerate(), 's')
    i = (b[:, 0].astype(np.int32) | b[:, 1].astype(np.int32) << 8 | b[:, 2].astype(np.int32) << 16); i = np.where(i >= 1 << 23, i - (1 << 24), i); return (i / 2 ** 23).reshape(-1, 2)
x = read(f'{HERE}/soundtrack.wav'); c = CUE
o = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f'{HERE}/soundtrack.wav', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; s = o[o.rfind('Summary'):]; print(' '.join(s.split()))
stems = {k: np.load(f'{HERE}/stems/{k}.npy') for k in FADERS}
for k, (T0, a, b) in FADERS.items(): stems[k] = stems[k] * np.float32(db(T0 - loud(stems[k], a, b)))
sc = sum(v for k, v in stems.items() if k[1] == 'c'); fx = sum(v for k, v in stems.items() if k[1] == 'f')
print('\nsection            total  score    sfx  peak   corr  mono-loss | share of energy by band, dB: 20-60 60-120 120-250 250-500 500-1k 1-2k 2-4k 4-8k 8-16k')
secs = [('distant train', 0, 2.5), ('approach', 2.5, 4.4), ('pass', 4.4, 5.2), ('coaches', 5.2, 6.9), ('window in', 7.05, 7.5), ('dining', 7.5, 11.25), ('banquet', 11.25, 15), ('greenhouse', 15, 22.5), ('sea', 22.5, 25.4), ('hush', 25.8, 26.45), ('shark', 26.5, 27.5), ('sea end', 27.5, 30), ('library', 30, 33), ('peak', 33.5, 34.45), ('dive', 34.45, 37), ('landing', 37.05, 37.5), ('observatory', 37.5, 45), ('valley', 45, 50.6), ('build', 50.6, 52.5), ('aurora', 52.5, 55.6), ('last chord', 55.6, 57)]
for n, a, b in secs:
    y = x[int(a * SR):int(b * SR)]; f, p = sg.welch(y.mean(1), SR, nperseg=8192); e = [10 * np.log10(p[(f >= lo) & (f < 2 * lo if lo != 20 else f < 60)].sum() / p.sum() + 1e-9) for lo in (20, 60, 120, 250, 500, 1000, 2000, 4000, 8000)]
    print(f'{n:16s} {loud(x, a, b):7.1f}{loud(sc, a, b):7.1f}{loud(fx, a, b):7.1f}{20 * np.log10(np.abs(y).max()):6.1f}{np.corrcoef(y.T)[0, 1]:7.2f}{loud(np.repeat(y.mean(1)[:, None], 2, 1)) - loud(y):8.1f}  |', ' '.join(f'{v:5.0f}' for v in e))
# clicks: a sample step far outside what its neighbourhood does
d = np.abs(np.diff(x, 2, axis=0)).max(1); loc = np.sqrt(uniform_filter1d(d ** 2, 480)) + 1e-5; w = np.where(d / loc > 14)[0]; g = np.split(w, np.where(np.diff(w) > 200)[0] + 1) if len(w) else []; print('\nclick suspects:', [(round(q[0] / SR, 3), round(float((d / loc)[q].max()), 1)) for q in g][:30], '| start/end sample', x[0], x[-1], '| longest flat top', max((np.abs(x) > .855).sum(0)))
def onset(y, t, span=.12, band=None):
    y = bp(y.mean(1), *band) if band else y.mean(1); e = smooth(np.abs(y[int((t - .3) * SR):int((t + .3) * SR)]), 4); q = np.diff(np.sqrt(e[::48])); i = np.arange(len(q)) * .001 - .3; k = np.abs(i) < span; r = np.convolve(q, np.ones(12), 'same'); return i[k][np.argmax(r[k])] * 1000
print('cue error in ms (fastest rise near the cue):'); 
for n, st, t, bd in (('engine pass drum', 'score.opening', c['engine_pass'], (40, 160)), ('steam', 'sfx.air', c['steam'], (3000, 9000)), ('whistle', 'sfx.whistle', c['whistle1'], None), ('shark brass', 'score.sea', c['shark'], (30, 900)), ('shark sub', 'sfx.ocean', c['shark'], (30, 200)), ('sun', 'sfx.clockwork', c['sun'], (40, 900)), ('valley whistle', 'sfx.valley', c['whistle2'], (400, 2500)), ('aurora drum', 'score.finale_perc', c['aurora'], (40, 160)), ('last chord drum', 'score.finale_perc', bar(29, 2), (40, 160)), ('library bar', 'score.library', c['library'], (300, 3000)), ('observatory bar', 'score.observatory', c['observatory'], (900, 5000)), ('dining bass', 'score.dining', c['dining'], (60, 300)), ('greenhouse bass', 'score.greenhouse', c['greenhouse'], (60, 300))): print(f'  {n:18s}{t:7.2f}s {onset(stems[st], t, .09, bd):+5.0f}')
e = smooth(np.abs(bp(stems['sfx.engine'].mean(1), 500, 5000)) , 30); print('  engine loudest at', round(e[:int(6 * SR)].argmax() / SR, 3)); w = 20 * np.log10(np.sqrt(uniform_filter1d((x ** 2).mean(1), 960)) + 1e-9); print('  window: level 100 ms before', round(w[int((c['window'] - .1) * SR)], 1), 'and 100 ms after', round(w[int((c['window'] + .1) * SR)], 1), 'dB; hush floor', round(w[int(25.9 * SR):int(26.45 * SR)].max(), 1), 'dB')
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', f'{HERE}/soundtrack.wav', '-lavfi', 'aformat=channel_layouts=mono,showspectrumpic=s=1800x700:legend=1:scale=log:fscale=log:drange=90', f'{HERE}/spectrogram.png'])
# is the tune on top? for every theme note, its strongest partial against the strongest other peak between 250 Hz and 4 kHz
def theme(s, b0, name, a=0., b=1.):
    o = []; b = b0 * 3
    for tok in s.replace('|', ' ').split():
        p, l = tok.split(':'); l = float(l); i = int((b + l * .25) * BEAT * SR); y = mono[i:i + int(max(.16, l * BEAT * .7) * SR)]; F = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 17)); f = np.fft.rfftfreq(1 << 17, 1 / SR); mask = np.zeros(len(f), bool)
        for h in (1, 2, 3): mask |= np.abs(f / (hz(p) * h) - 1) < .028
        k = (f > 250) & (f < 4000); o.append(20 * np.log10(F[k & mask].max() / F[k & ~mask].max())); b += l
    print(f'  {name:12s}', ' '.join(f'{v:+.0f}' for v in o))
mono = x.mean(1); print('theme above everything else, dB per note:')
for a in (('D5:1 A5:2 | G5:.5 F5:.5 E5:1 F5:1 | C5:1 G5:2 | F5:.5 E5:.5 D5:1 E5:1', 4, 'dining'), ('F5:1 C6:2 | Bb5:.5 A5:.5 G5:1 A5:1 | Eb5:1 Bb5:2 | Ab5:.5 G5:.5 F5:1 G5:1', 8, 'greenhouse'), ('Db5:1 Ab5:2 | Gb5:.5 F5:.5', 12, 'sea'), ('G4:1 D5:2 | C5:.5 Bb4:.5 A4:1', 16, 'library'), ('Eb6:1 Bb6:2 | Ab6:.5 G6:.5 F6:1 G6:1 | Db6:1 Ab6:2 | Gb6:.5 F6:.5 Eb6:1 E6:1', 20, 'observatory'), ('D4:1 A4:2 | G4:.5 F4:.5 E4:1 F4:1 | C4:1 G4:2 | F4:.5 E4:.5 D4:1 E4:1', 24, 'valley'), ('D5:1 A5:2 | G5:.5 F#5:.5 E5:1 F#5:2', 28, 'aurora')): theme(*a)
if 'tune' in sys.argv:
    from instruments import *
    print('\ntuning, cents from equal temperament:'); T = dict(violins=(lambda s, p: bowed(s, [(.2, 1.5, p, .7)], 'vn1', 8), 'A4 D5 A5 D6'), cellos=(lambda s, p: bowed(s, [(.2, 1.5, p, .7)], 'vc', 5), 'D2 A2 D3 G3'), solo=(lambda s, p: bowed(s, [(.2, 1.5, p, .7)], 'solo', 1), 'D5 A5'), horn=(lambda s, p: brass(s, [(.2, 1.5, p, .7)], 'horn', 4), 'D4 A4'), trumpet=(lambda s, p: brass(s, [(.2, 1.5, p, .7)], 'trumpet', 2), 'D5 A5'), choir=(lambda s, p: choir(s, [(.2, 1.8, p, .7)], 'ah', 6), 'D3 A4'), organ=(lambda s, p: organ(s, [(.2, 1.5, p, .7)], ((8, 1), (4, .7), (2, .4))), 'G3 D5'), piano=(lambda s, p: piano(s, .2, 1.5, p, .6), 'D2 A3 D5'), celesta=(lambda s, p: celesta(s, .2, p), 'D6 A6'), musicbox=(lambda s, p: musicbox(s, .2, p), 'Eb6 Bb6'), harp=(lambda s, p: harp(s, .2, p), 'F2 F4 C6'), kalimba=(lambda s, p: kalimba(s, .2, p), 'C5'), flute=(lambda s, p: flute(s, [(.2, 1.5, p, .7)]), 'F5 C6'), glass=(lambda s, p: glassharm(s, [(.2, 1.6, p, .6)]), 'Db5 Ab5'), timpani=(lambda s, p: timpani(s, .2, p), 'D2 A2'))
    for n, (fn, ps) in T.items():
        r = []
        for p in ps.split(): s = Stem(); fn(s, p); y = s.x[int(.55 * SR):int(1.65 * SR)].sum(1); F = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 20)); f = np.fft.rfftfreq(1 << 20, 1 / SR); k = (f > hz(p) * .95) & (f < hz(p) * 1.05); r.append(f'{p} {1200 * np.log2((f[k] * F[k] ** 2).sum() / (F[k] ** 2).sum() / hz(p)):+.0f}')
        print(f'  {n:10s}', ', '.join(r))
