"""Renders every stem in its own process, balances them, checks nothing clips, writes audio/soundtrack.wav (48 kHz, 24-bit stereo)."""
import os, sys, time, wave
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ.setdefault(k, '1')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from concurrent.futures import ProcessPoolExecutor
from dsp import *
from cues import *
c = CUE
# stem: (target loudness in LUFS, measured from, to). These are the faders of the whole film.
FADERS = {
    'score.opening': (-15.5, 3.0, 6.9), 'score.dining': (-16.5, 7.6, 14.8), 'score.greenhouse': (-16.8, 15.1, 22.3), 'score.sea': (-18.0, 22.7, 25.3), 'score.library': (-13.3, 30.2, 36.5),
    'score.observatory': (-18.3, 37.7, 44.8), 'score.finale_strings': (-12.6, c['aurora'], 55.6), 'score.finale_winds': (-14.0, c['aurora'], 55.6), 'score.finale_perc': (-16.5, c['aurora'], 55.9), 'score.ember': (-31, 14.1, 14.8),
    'sfx.engine': (-9.5, c['engine_pass'] - .1, c['engine_pass'] + .9), 'sfx.whistle': (-17.5, c['whistle1'], c['whistle1'] + 1.7), 'sfx.rails': (-23.5, .5, 4.4), 'sfx.air': (-12.0, c['engine_pass'] - .1, c['engine_pass'] + .8),
    'sfx.interior': (-28, 8, 14), 'sfx.doors': (-24, 14.75, 15.25), 'sfx.banquet': (-25.5, 9, 14.5), 'sfx.garden': (-26.5, 15.2, 21.5), 'sfx.ocean': (-23, 22.7, 25.2), 'sfx.pages': (-14.5, 35.4, 36.7),
    'sfx.clockwork': (-26, 39.6, 44.3), 'sfx.valley': (-24, 45.3, 49.8) }
CEIL = {'score.opening': 1, 'sfx.engine': 0, 'sfx.air': -1, 'score.finale_perc': -4, 'sfx.interior': -14, 'score.greenhouse': -5, 'score.observatory': -6}     # each stem's own peak ceiling, so the last limiter has little to do
def render(name):
    t = time.time(); mod, fn = name.split('.')
    try: x = getattr(__import__(mod), fn)()
    except Exception: import traceback; return name, time.time() - t, 0., traceback.format_exc()[-700:]
    np.save(f'{HERE}/stems/{name}.npy', x[:int((END + .5) * SR)].astype(np.float32)); return name, time.time() - t, float(np.abs(x).max()), bool(np.isfinite(x).all())
def master():
    n = int((END + .5) * SR); t = np.arange(n) / SR; bus = {'score': np.zeros((n, 2)), 'sfx': np.zeros((n, 2))}; H, S = c['engine_pass'], c['shark']
    for k, (target, a, b) in FADERS.items(): x = np.load(f'{HERE}/stems/{k}.npy'); x = x * db(target - loud(x, a, b)); pk = np.abs(x).max(); x = limiter(x, CEIL.get(k, -3))[0] if pk > db(CEIL.get(k, -3)) else x; bus[k.split('.')[0]] += x; del x
    # focus: the music steps back for the pass, the shark and the dive, and effects step back under the big statement
    dB = lambda *k: db(env(t, k))[:, None]; bus['score'] *= dB((0, 0), (H - .5, 0), (H - .05, -2.5), (H + .5, -2.5), (H + 1.2, 0), (c['dive'], 0), (c['dive'] + 1, -1.5), (c['dive_end'], 0)); bus['sfx'] *= dB((0, 0), (c['aurora'] - .4, 0), (c['aurora'], -2), (END, -2))
    mixb = bus['score'] + bus['sfx']; del bus; mixb = hp(mixb, 27, 3); mixb = mixb + hp(mixb, 5200, 1) * .36     # a little air on top
    mid, side = mixb.mean(1), (mixb[:, 0] - mixb[:, 1]) / 2; side = hp(side, 130, 2); mixb = np.stack([mid + side, mid - side], 1)          # low end stays in the middle, so mono loses nothing
    fade = np.interp(t, [0, .04, c['fade'], END - .05, END], [0, 1, 1, 0, 0]); fade = np.where(t > c['fade'], np.cos((1 - fade) * np.pi / 2) ** 1.1, fade); mixb = mixb[:int(END * SR)] * fade[:int(END * SR), None]
    goal, g = -14.0, 0.
    for _ in range(4): y, gr = limiter(mixb * db(g), -1.35); L = integrated(y); g += goal - L
    y, gr = limiter(mixb * db(g), -1.35); print(f'gain {g:+.2f} dB, integrated {integrated(y):.2f} LUFS, limiter max reduction {20 * np.log10(gr.min()):.1f} dB, time over 1 dB {np.mean(gr < db(-1)) * 100:.1f}%, over 3 dB {np.mean(gr < db(-3)) * 100:.1f}%')
    q = y + (np.random.default_rng(0).random(y.shape) - np.random.default_rng(1).random(y.shape)) / 2 ** 23; i = np.clip(np.round(q * (2 ** 23 - 1)), -2 ** 23, 2 ** 23 - 1).astype('<i4'); raw = i.view(np.uint8).reshape(-1, 2, 4)[:, :, :3].tobytes()
    with wave.open(f'{HERE}/soundtrack.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(raw)
def integrated(x):
    """Gated loudness, ITU-R BS.1770."""
    p = (kw(x) ** 2).sum(1); cs = np.concatenate([[0], np.cumsum(p)]); w, h = int(.4 * SR), int(.1 * SR); i = np.arange(0, len(x) - w, h); z = (cs[i + w] - cs[i]) / w; l = -0.691 + 10 * np.log10(z + 1e-12); z = z[l > -70]; l = l[l > -70]; q = -0.691 + 10 * np.log10(z.mean()) - 10; return -0.691 + 10 * np.log10(z[l > q].mean())
if __name__ == '__main__':
    os.makedirs(f'{HERE}/stems', exist_ok=True); t0 = time.time(); want = [k for k in FADERS if not sys.argv[1:] or k in sys.argv[1:]]
    if sys.argv[1:] != ['mix']:
        heavy = ['score.finale_winds', 'score.library', 'score.finale_strings', 'score.sea', 'score.opening']; want.sort(key=lambda k: heavy.index(k) if k in heavy else 9)
        with ProcessPoolExecutor(5) as ex:
            for r in ex.map(render, want): print('%-22s %5.1fs peak %.2f finite %s' % r, flush=True)
    master(); print(f'total {time.time() - t0:.1f}s')
