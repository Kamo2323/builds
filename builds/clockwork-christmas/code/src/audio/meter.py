"""Numbers and pictures for a mix that nobody has heard yet. python src/audio/meter.py work/audio/music.npy [name]"""
import sys, os
import numpy as np, scipy.signal as sg, scipy.fft as sfft
from events import *
def kweight(x):
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1., -1.69065929318241, .73248077421585]; b2, a2 = [1., -2., 1.], [1., -1.99004745483398, .99007225036621]
    y = np.vstack([x[-SR:], x]); return sg.lfilter(b2, a2, sg.lfilter(b1, a1, y, axis=0), axis=0)[SR:]
def loud(x, win=.4, hop=.1):
    """Loudness curve in LUFS, round the circle, window centred on the time."""
    p = (kweight(x) ** 2).sum(1); k = int(win * SR); h = int(hop * SR); c = np.cumsum(np.r_[p[-k // 2:], p, p[:k]]); i = np.arange(0, len(p), h); return i / SR, -.691 + 10 * np.log10((c[i + k] - c[i]) / k + 1e-12)
def integrated(x):
    p = (kweight(x) ** 2).sum(1); k = int(.4 * SR); h = k // 4; c = np.cumsum(np.r_[0, p]); i = np.arange(0, len(p) - k + 1, h); z = (c[i + k] - c[i]) / k; l = -.691 + 10 * np.log10(z + 1e-12); z = z[l > -70]; g = -.691 + 10 * np.log10(z.mean()) - 10; l = -.691 + 10 * np.log10(z); return -.691 + 10 * np.log10(z[l > g].mean())
def bands(x, a, b, ed=(30, 120, 300, 1000, 2000, 5000, 9000, 18000)):
    m = x[int(a * SR):int(b * SR)]; X = np.abs(sfft.rfft(m, axis=0)) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR); t = X[(f > 30)].sum(); return [round(10 * np.log10(X[(f >= p) & (f < q)].sum() / t + 1e-12)) for p, q in zip(ed[:-1], ed[1:])]
SPANS = [('0-3', 0, 3), ('3-7.9', 3, 7.9), ('star', 7.9, 9.4), ('whip', 9.4, 11.4), ('lake a', 11.4, 13.3), ('lake b', 13.3, 16.7), ('whip2', 16.7, 19.2), ('shop', 19.2, 24.7), ('train a', 24.7, 26), ('wheels', 26, 27.6), ('arches', 27.8, 30), ('train b', 30, 31.1), ('tower', 31.1, 33.15), ('strike', 33.15, 34.65), ('breath', 34.75, 34.97), ('ramp', T['launch'], T['takeoff']), ('flight', T['takeoff'], 38.2), ('climb', 38.2, T['high']), ('plaque', T['high'], T['plaque1']), ('map', T['plaque1'], T['iris0']), ('home', T['iris0'], 45)]
def table(x):
    t, l = loud(x, .4); print('integrated %.1f LUFS, sample peak %.2f' % (integrated(x), abs(x).max())); print('span       LUFS mean  max | 30-120 -300 -1k -2k -5k -9k -18k (dB of total) | correlation')
    for n_, a, b in SPANS:
        i = (t >= a) & (t < b); s = x[int(a * SR):int(b * SR)]; print(f'{n_:9s} {10 * np.log10(np.mean(10 ** (l[i] / 10))):7.1f} {l[i].max():7.1f} |', *('%4d' % v for v in bands(x, a, b)), '| %.2f' % np.corrcoef(s.T)[0, 1])
def picture(x, out, marks=None):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    m = x.mean(1); f, t, Z = sg.stft(m, SR, nperseg=4096, noverlap=4096 - 1536); D = 20 * np.log10(abs(Z) + 1e-9); fig, ax = plt.subplots(2, 1, figsize=(20, 11), sharex=True, gridspec_kw=dict(height_ratios=[3, 1])); ax[0].pcolormesh(t, f[1:], D[1:], vmin=-95, vmax=-22, cmap='magma', shading='auto'); ax[0].set_yscale('log'); ax[0].set_ylim(30, 20000); tt, l = loud(x, .4, .05); t3, l3 = loud(x, 3., .1); ax[1].plot(tt, l, lw=1); ax[1].plot(t3, l3, lw=2); ax[1].set_ylim(-45, -4); ax[1].grid(alpha=.3); ax[1].set_xlim(0, 45); ax[1].set_xticks(range(0, 46))
    for n_, a, b, k in SECT: [q_.axvline(a, color='c', lw=.6) for q_ in ax]; ax[0].text(a + .05, 15500, n_, color='w', fontsize=9)
    plt.tight_layout(); plt.savefig(out, dpi=70); plt.close()
if __name__ == '__main__':
    x = np.load(sys.argv[1]) if sys.argv[1].endswith('.npy') else __import__('soundfile').read(sys.argv[1])[0]; table(x); picture(x, sys.argv[1].rsplit('.', 1)[0] + '.png')
