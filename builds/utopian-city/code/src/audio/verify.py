"""Measure out/score_route2.wav and draw pictures of it. Run after score.py:  python -I src/audio/verify.py
Writes work/audio_check/*.png and prints loudness, peaks, cue timing, tone balance, stereo and click checks.
The three parts do not depend on each other and can run side by side:  verify.py timing | verify.py levels | verify.py pictures"""
import site, sys, json, re, subprocess; site.addsitedir(site.getusersitepackages()); sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from pathlib import Path
from scipy.signal import stft, find_peaks, resample_poly
from scipy import ndimage
from engine import SR, integrated, loudness, kweight, truepeak, hz, bp, hp, lp, sosfiltfilt, butter
PART = {a for a in sys.argv[1:] if a in ('timing', 'levels', 'pictures')} or {'timing', 'levels', 'pictures'}
ROOT = Path(__file__).resolve().parents[2]; O = ROOT / 'work' / 'audio_check'; O.mkdir(parents=True, exist_ok=True); ST = ROOT / 'work' / 'stems'
def rd(p): r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-f', 'f32le', '-'], capture_output=True).stdout; return np.frombuffer(r, np.float32).reshape(-1, 2)
rep = json.loads((ROOT / 'work' / 'audio_report.json').read_text()); C = rep['cues']; x = rd(ROOT / 'out' / 'score_route2.wav'); NEED = {'impact', 'perc', 'water', 'air', 'machine', 'keys', 'bells'} if PART == {'timing'} else None; stem = {p.stem: rd(p) for p in sorted(ST.glob('*.wav')) if not NEED or p.stem in NEED}
info = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=sample_rate,channels,bits_per_raw_sample,codec_name,duration_ts', '-of', 'csv=p=0', str(ROOT / 'out' / 'score_route2.wav')], capture_output=True, text=True).stdout.strip(); print('file:', info, '| frames', len(x), '=', len(x) / SR, 's')
e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(ROOT / 'out' / 'score_route2.wav'), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; e = e[e.rindex('Summary'):]; print('ffmpeg ebur128:', ' '.join(re.findall(r'(I:\s+\S+ LUFS|LRA:\s+\S+ LU|Peak:\s+\S+ dBFS)', e)))
s = sum(stem.values()) if not NEED else x; NEED or print('stems add up to the mix within', round(20 * np.log10(np.abs(s - x).max() + 1e-9), 1), 'dBFS (limiter smoothing and dither)')
# ---- timing: struck cues by the steepest rise of energy, passing cues by the loudest moment
def onset(y, t, win=.075, f=400, w=22):
    """Attack time near t: the 1 ms step where the average level just after beats the average level just before by the most."""
    o = max(0, int((t - win - 1) * SR)); y = np.asarray(y)[o:int((t + win + .3) * SR)]; t0, t = t, t - o / SR; m = hp(y, f) if f else y; h = 48; a = int((t - win - .05) * SR); pad = max(0, -a); q = np.concatenate([np.zeros(pad), (m[max(0, a):int((t + win + .05) * SR)] ** 2).mean(1)]); k = len(q) // h; l = 10 * np.log10(q[:k * h].reshape(k, h).mean(1) + 1e-8); c = np.concatenate([[0], np.cumsum(l)]); i = np.arange(w, k - w); d = (c[i + w] - c[i]) / w - (c[i] - c[i - w]) / w; tm = (a + i * h) / SR; ok = np.abs(tm - t) <= win; j = np.argmax(np.where(ok, d, -99)); return tm[j] - t, d[j]
SLOT = {'canopy leaf': (C['canopy_end'] - C['canopy_start']) / (rep['leaves'] - 1) * 1.9, 'water arch': .20}      # dense rows of events: look only inside each event's own slot
def loudest(y, t, win=.45, w=.06): o = max(0, int((t - win - 1) * SR)); y = np.asarray(y)[o:int((t + win + 1) * SR)]; t = t - o / SR; p = ndimage.gaussian_filter1d((np.asarray(y) ** 2).mean(1), w * SR / 2); a, b = max(0, int((t - win) * SR)), min(len(p), int((t + win) * SR)); return (a + p[a:b].argmax()) / SR - t
b0, b1 = C['bridge_start'], C['bridge_lock']; Lf = rep['leaves']; AR = C.pop('arches'); LT = rep['leaf_times']
rows = [('first frame', 0.0, 'mix', 'hit'), ('over the edge', C['drop'], 'impact', 'hit'), ('flower opens', C['bloom'], 'bells', 'hit'), ('under the petals', C['hall'], 'keys', 'hit'), ('fall begins', C['rise'], 'perc', 'hit'), ('lift passes', C['lift_pass'], 'air', 'pass'), ('gate', C['gate'], 'impact', 'hit'), ('canopy leaf 1', LT[0][1], 'machine', 'hit'), (f'canopy leaf {LT[-1][0]}', LT[-1][1], 'machine', 'hit'), ('bridge clack 1', b0, 'machine', 'hit'), ('bridge locks', b1, 'impact', 'hit'), ('under the bridge', C['bridge_under'], 'air', 'pass'), ('water arch 1', AR[0], 'water', 'hit'), ('water arch 10', AR[-1], 'water', 'hit'), ('flower ring', C['hoop'], 'perc', 'hit'), ('aircraft 3', C['air3'], 'air', 'pass'), ('terrace opens', C['reveal'], 'impact', 'hit'), ('towers lock', C['lock'], 'impact', 'hit')] + [(f'ring city {i}', C[f'ring{i}'], 'impact', 'hit') for i in range(1, 5)]; stem_ = dict(stem, mix=x)
if 'timing' in PART:
    worst = 0
    print(f'{"cue":18s} {"time":>7s} {"stem":>8s} {"stem ms":>8s} {"mix ms":>7s}')
    for name, t, k, kind in rows:
        if kind == 'hit':
            q = SLOT.get(name.rsplit(' ', 1)[0]); a, sr_ = onset(stem_[k], t, *((q / 2, 1500, 9) if q else ())); m, r = onset(x, t); worst = max(worst, abs(a)); print(f'{name:18s} {t:7.3f} {k:>8s} {a*1000:+8.1f} {m*1000:+7.1f}   rise {r:4.1f} dB in the mix')
        else: seg = np.zeros_like(x); i0, i1 = max(0, int((t - 2) * SR)), int((t + 2) * SR); q = stem_[k][i0:i1]; seg[i0:i1] = lp(q, 120) if kind == 'low' else hp(q, 3000) if kind == 'high' else q; a = loudest(seg, t, .22); print(f'{name:18s} {t:7.3f} {k:>8s} {a*1000:+8.0f}         loudest moment')
    print('worst struck cue error in its stem: %.1f ms' % (worst * 1000))
# ---- loudness, tone balance, stereo
K_ = ('start', 'drop', 'bloom', 'hall', 'gate', 'promenade', 'canal', 'build', 'reveal', 'lock', 'ring4', 'end'); sec = {n: (C[a], C[b]) for n, a, b in zip(('lake', 'dive', 'bloom', 'shaft', 'gate', 'canopy', 'canal', 'build', 'terrace', 'lock', 'last'), K_, K_[1:])}
def bands(y):
    f = np.array([31.5 * 2 ** (i / 3) for i in range(28)]); X = np.abs(np.fft.rfft(y * np.hanning(len(y))[:, None], axis=0)) ** 2; q = np.fft.rfftfreq(len(y), 1 / SR); return f, np.array([10 * np.log10(X[(q >= g * 2 ** (-1/6)) & (q < g * 2 ** (1/6))].sum() + 1e-12) for g in f])
ref_f = [31.5, 50, 80, 125, 250, 500, 1000, 2000, 4000, 8000, 12500, 16000]; ref_v = [-6, 1, 4, 5, 5, 3.5, 0, -4, -8.5, -14, -19, -25]      # typical recorded film orchestra, third-octave level against 1 kHz
if 'levels' in PART:
    f, L = bands(x); L0 = L - np.mean(L[(f > 400) & (f < 1600)]); R_ = np.interp(np.log(f), np.log(ref_f), ref_v); R_ = R_ - np.mean(R_[(f > 400) & (f < 1600)]); reg = lambda a, b: (L0 - R_)[(f >= a) & (f < b)].mean(); mus = sum(stem[k] for k in ('strings', 'brass', 'winds', 'keys', 'choir', 'pads', 'perc', 'cymbals', 'bells')); fx = x - mus
    print('tone against typical film music: ' + ', '.join(f'{n} {reg(a, b):+.1f} dB' for n, a, b in (('sub 30-60', 30, 60), ('bass 60-200', 60, 200), ('mud 200-400', 199, 420), ('mid 400-2k', 420, 2000), ('harsh 2-5k', 2000, 5100), ('air 5-14k', 5100, 14000))))
    print(f'{"section":10s} {"LUFS":>6s} {"peak":>6s} {"corr":>5s} {"mono loss":>9s} {"music-fx":>8s}')
    for k, (a, b) in sec.items():
        q = x[int(a * SR):int(b * SR)]; m = np.repeat(q.mean(1)[:, None], 2, 1); lu = lambda z: 10 * np.log10((kweight(z) ** 2).sum(1).mean() + 1e-12) - .691; print(f'{k:10s} {lu(q):6.1f} {truepeak(q):6.1f} {np.corrcoef(q.T)[0, 1]:5.2f} {lu(m) - lu(q):+9.1f} {lu(mus[int(a*SR):int(b*SR)]) - lu(fx[int(a*SR):int(b*SR)]):+8.1f}')
    print('LUFS per stem and scene'); print(' ' * 10 + ''.join(f'{k[:7]:>8s}' for k in sec))
    for n_, y in stem.items(): print(f'{n_:10s}' + ''.join(f'{max(-70, 10 * np.log10((kweight(y[int(a*SR):int(b*SR)]) ** 2).sum(1).mean() + 1e-12) - .691):8.1f}' for a, b in sec.values()))
    low = bp(x, 25, 110); print('low end below 110 Hz: correlation %.3f' % np.corrcoef(low.T)[0, 1], '| first frame level', round(20 * np.log10(np.abs(x[:480]).max()), 1), 'dBFS in the first 10 ms | first and last sample', x[0].tolist(), x[-1].tolist())
    # ---- clicks: a sample step far above what its neighbourhood does
    d2 = np.abs(np.diff(x, 3, axis=0)).max(1); loc = ndimage.uniform_filter1d(d2, 2400) + 1e-5; r = d2 / loc; pk, _ = find_peaks(r, height=22, distance=2400); print('possible clicks:', [(round(p / SR, 3), round(float(r[p]), 1)) for p in pk] or 'none')
    clipn = int((np.abs(x) >= .9999).sum()); print('clipped samples:', clipn, '| DC', x.mean(0).round(6).tolist())
    # ---- tuning of the finished mix: deviation of the strong tonal peaks from equal temperament
    dev = []
    for a, b in [(C[k] + .08, C[k] + w) for k, w in (('start', 1.0), ('drop', 1.2), ('bloom', .6), ('hall', .8), ('gate', .9), ('canal', .9), ('build', .9), ('reveal', .62), ('lock', .4), ('ring4', .9))]:
        q = mus[int(a * SR):int(b * SR)].mean(1); X = np.abs(np.fft.rfft(q * np.hanning(len(q)), 1 << 19)); fr = np.fft.rfftfreq(1 << 19, 1 / SR); ok = (fr > 120) & (fr < 1200); p, _ = find_peaks(X * ok, height=X[ok].max() * .12, distance=60); c = 69 + 12 * np.log2(fr[p] / 440); dev += list(zip((c - np.round(c)) * 100, X[p]))
    dev = np.array(dev); print('tuning of the music: mean %+.1f cents, spread %.1f cents over %d strong partials' % (np.average(dev[:, 0], weights=dev[:, 1]), np.sqrt(np.average(dev[:, 0] ** 2, weights=dev[:, 1])), len(dev)))
if 'pictures' in PART:
    f, L = bands(x); L0 = L - np.mean(L[(f > 400) & (f < 1600)]); R_ = np.interp(np.log(f), np.log(ref_f), ref_v); R_ = R_ - np.mean(R_[(f > 400) & (f < 1600)]); mus = sum(stem[k] for k in ('strings', 'brass', 'winds', 'keys', 'choir', 'pads', 'perc', 'cymbals', 'bells'))
    # ---- pictures
    def cues(ax, y=None):
        lo, hi = ax.get_xlim() if y else (0, 30)
        for k, v in C.items():
            if k in ('start', 'end') or not lo <= v <= hi: continue
            ax.axvline(v, color='w' if y else '.6', lw=.5, alpha=.7)
            if y: ax.text(v, y, k, rotation=90, fontsize=6, color='w', va='top', ha='right')
    def spec(ax, y, a=0, b=30, n=4096, top=20000, W=1100, H=300):
        """Small log-frequency spectrogram: W columns by H rows, computed column by column so it needs little memory."""
        q = np.pad(y[int(a * SR):int(b * SR)].mean(1), (n // 2, n // 2)); g = np.geomspace(28, top, H + 1); k = np.clip(np.round(g * n / SR).astype(int), 1, n // 2); w = np.hanning(n); im = np.empty((H, W), np.float32)
        for i in range(W):
            o = int(i * (len(q) - n) / W); p = np.concatenate([[0], np.cumsum(np.abs(np.fft.rfft(q[o:o + n] * w)) ** 2)]) / (n / 4) ** 2; im[:, i] = (p[np.maximum(k[1:], k[:-1] + 1)] - p[k[:-1]]) / np.maximum(1, k[1:] - k[:-1])
        ax.pcolormesh(np.linspace(a, b, W + 1), g, 10 * np.log10(im + 1e-12), vmin=-100, vmax=-22, cmap='magma', rasterized=True); ax.set_yscale('log'); ax.set_ylim(28, top); ax.set_xlim(a, b)
    fig, ax = plt.subplots(3, 1, figsize=(20, 14), gridspec_kw=dict(height_ratios=[3, 1.3, 1.3])); spec(ax[0], x); cues(ax[0], 19000); l, t = loudness(x, .4, .05); ls, ts = loudness(np.concatenate([np.zeros((SR * 3 // 2, 2)), x, np.zeros((SR * 3 // 2, 2))]), 3, .1); ax[1].plot(t, l, label='momentary'); ax[1].plot(ts - 1.5, ls, label='short term'); ax[1].set_ylim(-35, -5); ax[1].grid(alpha=.4); ax[1].legend(loc='lower right'); cues(ax[1]); ax[1].set_xlim(0, 30)
    for k, y in stem.items(): l, t = loudness(y, .4, .1); ax[2].plot(t, l, label=k, lw=1.2, ls='--' if k in ('cymbals', 'impact', 'light', 'machine', 'water', 'air', 'people') else '-')
    ax[2].set_ylim(-50, -8); ax[2].set_xlim(0, 30); ax[2].legend(ncol=14, fontsize=7, loc='lower center'); ax[2].grid(alpha=.4); cues(ax[2]); plt.tight_layout(); plt.savefig(O / 'overview.png', dpi=80); plt.close()
    fig, ax = plt.subplots(4, 2, figsize=(20, 20)); [(spec(a_, x, *w, n=2048), cues(a_, 19000), a_.set_xlim(*w)) for a_, w in zip(ax.flat[:4], ((0, 4.5), (4, 9), (8.5, 13.5), (13, 17.5)))]; [(spec(a_, x, *w, n=2048), cues(a_, 19000), a_.set_xlim(*w)) for a_, w in zip(ax.flat[4:6], ((17, 22), (21, 30)))]
    a_ = ax[3, 0]; a_.semilogx(f, L0, 'b', label='mix'); a_.semilogx(f, R_, 'k--', label='typical film orchestra'); a_.semilogx(f, bands(mus)[1] - np.mean(bands(mus)[1][(f > 400) & (f < 1600)]), 'g', lw=.8, label='music only'); a_.grid(which='both', alpha=.3); a_.legend(); a_.set_ylim(-35, 15)
    a_ = ax[3, 1]; w = SR // 5; cr = [np.corrcoef(x[i:i + w].T)[0, 1] for i in range(0, len(x) - w, w // 2)]; a_.plot(np.arange(len(cr)) * .1 + .1, cr); a_.set_ylim(-1, 1); a_.axhline(0, color='k', lw=.5); a_.set_title('stereo correlation'); a_.grid(alpha=.4); plt.tight_layout(); plt.savefig(O / 'detail.png', dpi=72); plt.close()
    fig, ax = plt.subplots(8, 2, figsize=(22, 27)); [(spec(a_, stem[k] * 3), a_.set_title(k, fontsize=9, pad=2), cues(a_)) for a_, k in zip(ax.flat, stem)]; plt.tight_layout(); plt.savefig(O / 'stems.png', dpi=62); plt.close()
