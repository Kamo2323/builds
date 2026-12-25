"""Turn the downloaded samples into a tuned, trimmed, memory-mapped bank. Runs once (score.py calls it when the bank is missing).
Bank: assets/audio/cache/<instrument>.i16 (stereo 48 kHz int16) and <instrument>.json with one record per sample:
  midi  measured pitch as a fractional MIDI number   layer 0..n soft to loud   lead seconds from sample start to the felt attack   gain level match   n length in frames"""
import json, re, sys, subprocess, site; site.addsitedir(site.getusersitepackages())
import numpy as np
from pathlib import Path
from scipy.signal import resample_poly, butter, sosfilt
ROOT = Path(__file__).resolve().parents[2]; A = ROOT / 'assets' / 'audio'; C = A / 'cache'; SR = 48000
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
V, L = 'vsco/', 'vcsl/'
S = lambda f, rx, order, **k: dict(dir=f, rx=rx, order=order, **k)
# rx groups: note, layer, take. order: layer names soft to loud. kind: sus (held notes), hit (plucked or struck), raw (unpitched)
INST = dict(
 vln=S(V+'Strings/Violin Section/susVib', r'VlnEns_susVib_(?P<n>.+)_(?P<l>v\d)', ['v1', 'v2'], kind='sus'),
 vln_trem=S(V+'Strings/Violin Section/Trem', r'VlnEns_Trem_(?P<n>.+)_(?P<l>v\d)', ['v1', 'v2'], kind='sus'),
 vln_spic=S(V+'Strings/Violin Section/Spic', r'VlnEns_Spic_(?P<n>.+)_(?P<l>v\d)_(?P<r>rr\d)', ['v1', 'v2'], kind='hit'),
 vla=S(V+'Strings/Viola Section/susvib', r'ViolaEns_susvib_(?P<n>.+)_(?P<l>v\d)_1', ['v1', 'v2'], kind='sus'),
 vla_trem=S(V+'Strings/Viola Section/trem', r'Violas_trem_(?P<n>.+)_(?P<l>v\d)_rr1', ['v2'], kind='sus'),
 vla_spic=S(V+'Strings/Viola Section/spic', r'Violas_spic_(?P<n>.+)_(?P<l>v\d)_(?P<r>rr\d)', ['v1', 'v2'], kind='hit'),
 vc=S(V+'Strings/Cello Section/susvib', r'susvib_(?P<n>.+)_(?P<l>v\d)_(?P<r>\d)', ['v1', 'v3'], kind='sus'),
 vc_trem=S(V+'Strings/Cello Section/trem', r'trem_(?P<n>.+)_(?P<l>v\d)_1', ['v2'], kind='sus'),
 vc_spic=S(V+'Strings/Cello Section/spic', r'spic_(?P<n>.+)_(?P<l>v\d)_(?P<r>RR\d)', ['v1', 'v2'], kind='hit'),
 cb=S(V+'Strings/Solo Contrabass/SusVib', r'BKCtbss_SusVib_(?P<n>.+)_(?P<l>v\d)_rr1', ['v1', 'v3'], kind='sus'),
 svln=S(V+'Strings/Solo Violin/Arco Vib', r'LLVln_ArcoVib_(?P<n>.+)_(?P<l>[pf])', ['p', 'f'], kind='sus'),
 harp=S(V+'Strings/Harp', r'KSHarp_(?P<n>.+)_(?P<l>m?[pf])', ['mf'], kind='hit', same=1),
 horn=S(V+'Brass/F Horn/sus', r'MOHorn_sus_(?P<n>.+)_(?P<l>v\d)_1', ['v1', 'v2', 'v3', 'v4'], kind='sus'),
 tpt=S(V+'Brass/Trumpet/susvib', r'Sum_SHTrumpet_susvib_(?P<n>.+)_(?P<l>v\d)_rr1', ['v1', 'v2'], kind='sus'),
 tbn=S(V+'Brass/Tenor Trombone/sus', r'tenortbn_sus_(?P<n>.+)_(?P<l>v\d)_1', ['v1', 'v2', 'v3'], kind='sus'),
 tuba=S(V+'Brass/Tuba/sus', r'Tuba3_sus_(?P<n>.+)_(?P<l>v\d)_rr1_Mid', ['v1', 'v2', 'v3'], kind='sus'),
 flute=S(V+'Woodwinds/Flute/susvib', r'LDFlute_susvib_(?P<n>.+)_(?P<l>v\d)_(?P<r>\d)', ['v1'], kind='sus'),
 oboe=S(V+'Woodwinds/Oboe/Vib', r'Oboe_Vib_(?P<n>.+)_(?P<l>v\d)_Main', ['v1', 'v3'], kind='sus'),
 clar=S(V+'Woodwinds/Clarinet/susLong', r'DCClar_susLong_(?P<n>.+)_(?P<l>v\d)_rr1_sum', ['v2'], kind='sus'),
 timp=S(V+'Percussion/Timpani', r'Timpani(?P<t>\d)_Hit_(?P<l>v\d)_(?P<r>rr\d)_Sum', ['v1', 'v3', 'v4'], kind='hit', fixed={'1': 41.47, '2': 46.80, '3': 49.48, '4': 52.42, '5': 54.50}),   # main (1,1) mode read off the spectrum by hand
 glock=S(V+'Percussion/Glock', r'glock_medium_(?P<n>.+)', [''], kind='hit', oct=(0, 1, 2, 3), bell=2),
 tbell=S(L+'Idiophones/Struck Idiophones/Tubular Bells 1', r'chimes_(?P<n>.+?)_(?P<l>[pf]+)_(?P<r>rr\d)', ['pp', 'p', 'f', 'ff', 'fff'], kind='hit', bell=1),
 tbell2=S(L+'Idiophones/Struck Idiophones/Tubular Bells 2', r'TB_hit_(?P<n>.+?)_(?P<l>v\d)_\d', ['v4'], kind='hit', bell=1),
 chime=S(L+'Idiophones/Struck Idiophones/Hand Chimes', r'sus_(?P<n>.+)_r01_main', [''], kind='hit', oct=(0, 1), bell=2),
 bowed=S(L+'Idiophones/Struck Idiophones/Vibraphone/Bowed', r'Vibes_bowed_(?P<n>.+)_rr1_Main', [''], kind='sus', oct=(0, 1), bell=2),
 organ=S(L+'Aerophones/Edge-blown Aerophones/Pipe Organ/Loud', r'Rode_Man3Open_(?P<n>.+)', [''], kind='sus', oct=(-1, 0, 1, 2)),
 organ_q=S(L+'Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet', r'NT5_Man3Quiet_(?P<n>.+)_rr1', [''], kind='sus', oct=(-1, 0, 1, 2)),
 organ_ped=S(L+'Aerophones/Edge-blown Aerophones/Pipe Organ/Loud Pedal', r'Rode_Pedal_(?P<n>.+)', [''], kind='sus', oct=(-1, 0, 1)),
 piano=S(L+'Chordophones/Zithers/Grand Piano, Steinway B/Sus', r'JHPiano_Sus_Close_(?P<n>.+)_vl(?P<l>\d)_rr1', ['2', '3'], kind='hit', oct=(0, 1)),
 choir=S('vocalset/', '', [], kind='sung'),
)
MAXLEN = dict(sus=6.0, hit=5.5)
def read(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-af', 'aresample=resampler=swr:filter_size=64', '-'], capture_output=True)
    if r.returncode: raise RuntimeError(r.stderr.decode()[:300])
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2)
def midi_of(n): m = re.fullmatch(r'([A-G])(#?)(-?\d)', n); return NOTE[m[1]] + (m[2] == '#') + 12 * (int(m[3]) + 1)
hz = lambda m: 440 * 2 ** ((np.asarray(m, float) - 69) / 12)
def spec(x):
    n = min(len(x), SR * 2); w = np.hanning(n); X = np.abs(np.fft.rfft(x[:n] * w, 1 << 18)); return X, SR / (1 << 18)
def pitch(x, cands, bell=False, span=1.3):
    """Best pitch near any candidate MIDI note: sum of harmonic peaks, then refined on the strongest harmonics. Returns midi, score, spread in cents."""
    X, df = spec(x); lx = np.log(X / X.max() + 1e-5) - np.log(1e-5); best = None
    H = {0: np.arange(1, 13), 1: np.array([2.0]), 2: np.array([1.0])}[int(bell or 0)]   # 1 = tubular bell, whose heard pitch sits an octave under its first strong partial, 2 = bars and chimes, where only the fundamental is in tune
    W = np.ones(len(H)) if bell else 1 / np.sqrt(H)
    for c in cands:
        g = np.arange(c - span, c + span, .02); f = hz(g)[:, None] * H; ok = f < 9000; v = lx[np.minimum((f / df).astype(int), len(lx) - 1)] * ok
        s = (v * W).sum(1) / (W * ok).sum(1); f2 = hz(g)[:, None] * (H[:-1] + H[1:]) / 2; s = s if bell else s - .7 * lx[np.minimum((f2 / df).astype(int), len(lx) - 1)].mean(1)
        k = s.argmax()
        if best is None or s[k] > best[1]: best = (g[k], s[k])
    m = best[0]; est, wt = [], []
    for h in (H[:4] if bell else H[:8]):
        f = hz(m) * h
        if est and f > 6000: break
        lo, hi = int(f * 2 ** (-.45 / 12) / df), int(f * 2 ** (.45 / 12) / df) + 2; b = X[lo:hi]; k = b.argmax()
        if 0 < k < len(b) - 1:
            a_, b_, c_ = np.log(b[k-1] + 1e-12), np.log(b[k] + 1e-12), np.log(b[k+1] + 1e-12); k = k + .5 * (a_ - c_) / (a_ - 2 * b_ + c_ - 1e-12)
        est.append(69 + 12 * np.log2(((lo + k) * df) / h / 440)); wt.append(b.max())
    est, wt = np.array(est), np.array(wt) ** .5; o = np.argsort(est); cw = np.cumsum(wt[o]); med = est[o][np.searchsorted(cw, cw[-1] / 2)]
    return float(med), float(best[1]), float(np.sqrt((wt * (est - med) ** 2).sum() / wt.sum()) * 100)
def env(x, w): p = np.concatenate([[0], np.cumsum((x ** 2).mean(1))]); n = max(1, int(w * SR)); return np.sqrt(np.maximum(0, (p[n:] - p[:-n]) / n))
def track(x):
    """Pitch of a single voice every 10 ms as MIDI numbers (nan where there is none), from the autocorrelation."""
    W, h = 2400, 480; F = np.lib.stride_tricks.sliding_window_view(x, W)[::h]; w = np.hanning(W); X = np.fft.rfft((F - F.mean(1, keepdims=True)) * w, 8192, axis=1); ac = np.fft.irfft(np.abs(X) ** 2, axis=1)[:, :1200]; wa = np.fft.irfft(np.abs(np.fft.rfft(w, 8192)) ** 2)[:1200]; ac = ac / (ac[:, :1] + 1e-12) / (wa / wa[0]); lo, hi = SR // 1150, SR // 85; out = np.full(len(ac), np.nan); rms = np.sqrt((F ** 2).mean(1))
    for i, r in enumerate(ac):
        q = r[lo:hi]; m = q.max()
        if m < .55 or rms[i] < .08 * rms.max(): continue
        k = int(np.argmax((q > .88 * m) & (q >= np.roll(q, 1)) & (q >= np.roll(q, -1)))) + lo; a, b, c = r[k-1:k+2]; k = k + .5 * (a - c) / (a - 2 * b + c - 1e-12); out[i] = 69 + 12 * np.log2(SR / k / 440)
    return out
def build_choir(name, d):
    """Cut single notes out of slow sung scales and long tones: stretches where the averaged pitch stands still."""
    from scipy.ndimage import median_filter
    out = open(C / f'{name}.i16', 'wb'); recs, pos = [], 0
    for p in sorted((A / d['dir']).glob('*.wav')):
        if not re.search(r'_(straight|forte)_a$', p.stem): continue
        x = read(p); mono = x.mean(1); t = track(mono); g = np.where(np.isnan(t), -99, t); sm = median_filter(g, 31); i = 0; who = p.stem.split('_')[0]
        while i < len(sm):
            j = i + 1
            while j < len(sm) and abs(sm[j] - np.median(sm[i:j])) < .55: j += 1
            if sm[i] > 0 and j - i >= 38:
                a, b = i + 7, j - 6; b = min(b, a + 450); good = g[a:b][g[a:b] > 0]; mid = float(np.mean(good[np.abs(good - np.median(good)) < 1.6])); y = x[a * 480 + 1200:b * 480 + 1200]
                if len(good) > .9 * (b - a) and len(y) > .4 * SR and np.std(good) < 1.1:
                    v_ = y.mean(1); mid -= 12 * (pitch(v_, [mid - 12], False, .6)[1] > pitch(v_, [mid], False, .6)[1] + .6)      # autocorrelation sometimes lands an octave high on low male notes
                    r = np.sqrt((y ** 2).mean()); pk = np.abs(y).max(); (y / pk * 32000).round().astype(np.int16).tofile(out); recs.append(dict(file=str(p.relative_to(A)).replace('\\', '/'), midi=round(mid, 3), named=round(mid), layer=0, who=who, at=pos, n=len(y), hold=len(y), lead=.01, scale=float(pk / 32000), gain=round(float(.1 / r), 5), spread=round(float(np.std(good) * 100), 1))); pos += len(y)
            i = j
    out.close(); (C / f'{name}.json').write_text(json.dumps(recs)); return recs
def build(name, d):
    if d['kind'] == 'sung': return build_choir(name, d)
    files = sorted((A / d['dir']).glob('*.wav')); recs = []; pos = 0; C.mkdir(exist_ok=True); out = open(C / f'{name}.i16', 'wb'); hp = butter(2, 25, 'hp', fs=SR, output='sos'); octv = {}
    rows = []
    for p in files:
        m = re.fullmatch(d['rx'], p.stem)
        if not m: continue
        g = m.groupdict(); l = g.get('l') or ''
        if l not in d['order']:
            if d.get('same'): l = d['order'][0]
            else: continue
        rows.append((p, g, d['order'].index(l)))
    # which octave the file names mean: vote with a few samples
    if any(g.get('n') for _, g, _ in rows):
        vote = {}
        for p, g, _ in rows[::max(1, len(rows) // 7)]:
            x = read(p).mean(1); e = np.abs(x); s = int(np.argmax(e > e.max() * .3)) + int(.15 * SR); o = d.get('oct', (0, 1))
            for k in o: vote[k] = vote.get(k, 0) + pitch(x[s:], [midi_of(g['n']) + 12 * k], d.get('bell'), .8)[1]
        shift = max(vote, key=vote.get)
    for p, g, lay in rows:
        x = sosfilt(hp, read(p), axis=0).astype(np.float32); e = env(x, .01); pk = e.max(); k = int(np.argmax(e > pk * (.02 if d['kind'] == 'hit' else .03))); x = x[max(0, k - int(.004 * SR)):]
        x = x[:int(MAXLEN[d['kind']] * SR)].copy(); mono = x.mean(1); s = int(.25 * SR) if d['kind'] == 'sus' else int(.06 * SR)
        if len(mono) < s + 4000: s = 0
        if d.get('fixed'): mid = d['fixed'][g['t']]; m0 = round(mid); spread = 0.0
        elif g.get('n'): m0 = midi_of(g['n']) + 12 * shift; mid, sc, spread = pitch(mono[s:], [m0], d.get('bell'))
        else: lo, hi = d['free']; mid, sc, spread = pitch(mono[s:], np.arange(lo, hi, 2.0)); m0 = round(mid)
        e = env(x, .02)
        if d['kind'] == 'sus':
            body = np.median(e[int(.25 * SR):int(2.0 * SR)]) if len(e) > .5 * SR else e.max(); lead = float(np.argmax(e > .55 * body)) / SR + .010; gain = .1 / max(body, 1e-5)
            tail = np.nonzero(e > .30 * body)[0]; n = int(tail[-1]) if len(tail) else len(x)     # usable held part, before the player stops
        else: lead = float(np.argmax(env(x, .003) > .5 * env(x, .003)[:int(.15 * SR)].max())) / SR + .0015; body = e[:int(.4 * SR)].max(); gain = .1 / max(body, 1e-5); n = len(x)
        f = min(len(x), int(.03 * SR)); x[-f:] *= np.linspace(1, 0, f)[:, None]; pk = np.abs(x).max(); q = (x / pk * 32000).round().astype(np.int16); q.tofile(out)
        recs.append(dict(file=str(p.relative_to(A)).replace('\\', '/'), midi=round(mid, 4), named=int(m0), layer=lay, who=g.get('s') or g.get('t') or '', at=pos, n=len(q), hold=min(n, len(q)), lead=round(lead, 4), scale=float(pk / 32000), gain=round(gain, 5), spread=round(spread, 1))); pos += len(q)
    out.close(); (C / f'{name}.json').write_text(json.dumps(recs)); return recs
def main(names=None, force=False):
    from concurrent.futures import ProcessPoolExecutor
    todo = [n for n in (names or INST) if force or not (C / f'{n}.json').exists()]
    if not todo: return
    print('building sample bank:', ', '.join(todo))
    with ProcessPoolExecutor(4) as ex:
        for n, r in zip(todo, ex.map(build, todo, [INST[t] for t in todo])):
            c = np.array([(a['midi'] - a['named']) * 100 for a in r]) if r else np.zeros(1)
            print(f'{n:10s} {len(r):3d} samples  {min((a["midi"] for a in r), default=0):5.1f}..{max((a["midi"] for a in r), default=0):5.1f}  tuning error found: mean {c.mean():+6.1f} worst {c[np.abs(c).argmax()]:+6.1f} cents  lead {np.mean([a["lead"] for a in r] or [0])*1000:4.0f} ms')
if __name__ == '__main__': main(sys.argv[1:] or None, True)
