import os, sys, time, wave
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ.setdefault(k, '1')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from concurrent.futures import ProcessPoolExecutor
from dsp import *
from cues import *
# stem: (target LUFS, measured from, to, reverb send)
F = {'score.keys': (-17, 0, 4, .20), 'score.bells': (-21, 12, 16, .35), 'score.ostinato': (-20, 4, 12, .15), 'score.strings': (-16, 4, 12, .28), 'score.brass_choir': (-15.5, 16, 19.8, .32), 'score.drums': (-17, 16, 19.5, .22),
     'sfx.engine': (-24, 0, 7, .05), 'sfx.air': (-31, 4, 8, 0), 'sfx.birds': (-34, .3, 3.6, .4), 'sfx.water': (-15.5, 7.25, 7.75, .15), 'sfx.fireworks': (-19, 16.6, 19.9, .40)}
def render(k):
    t = time.time(); mod, fn = k.split('.'); x = getattr(__import__(mod), fn)(); np.save(f'{HERE}/stems/{k}.npy', x.astype(np.float32)); return k, time.time() - t, float(np.abs(x).max()), bool(np.isfinite(x).all())
def integrated(x):
    p = (kw(x) ** 2).sum(1); cs = np.concatenate([[0], np.cumsum(p)]); w, h = int(.4 * SR), int(.1 * SR); i = np.arange(0, len(x) - w, h); z = (cs[i + w] - cs[i]) / w; l = -0.691 + 10 * np.log10(z + 1e-12); z = z[l > -70]; l = l[l > -70]; q = -0.691 + 10 * np.log10(z.mean()) - 10; return -0.691 + 10 * np.log10(z[l > q].mean())
def master():
    n = N; t = np.arange(n) / SR; ir = room((2.6, 2.2, 1.2), .02, 24., 1., .3, 4); dry = np.zeros((n, 2)); wet = np.zeros((n, 2))
    for k, (lv, a, b, s) in F.items():
        x = np.load(f'{HERE}/stems/{k}.npy').astype(float); x *= db(lv - loud(x, a, b))
        if k.startswith('score'): x *= db(env(t, [(0, 0), (7.1, 0), (7.35, -5), (7.6, -4), (8, 0), (20, 0)]))[:, None]      # the water takes over for a moment
        if np.abs(x).max() > db(-3): x = limiter(x, -3)[0]
        dry += x; wet += x * s
        print('%-18s' % k, ' '.join('%6.1f' % loud(x, a, a + 2) for a in range(0, 20, 2)), flush=True)
    w = reverb(wet, ir); w *= db(loud(wet, 0, 20) - loud(w, 0, 20) + 1); y = hp(dry + w, 28, 2)[:int(END * SR)]; y += hp(y, 5000, 1) * .25; mid, side = y.mean(1), hp((y[:, 0] - y[:, 1]) / 2, 130, 2); y = np.stack([mid + side, mid - side], 1)
    u = np.arange(len(y)) / SR; y *= np.interp(u, [0, .02, 19.72, 19.995, 20], [0, 1, 1, 0, 0])[:, None]; g = 0.
    for _ in range(4): z, gr = limiter(y * db(g), -1.5); g += -14 - integrated(z)
    z, gr = limiter(y * db(g), -1.5); print('integrated %.2f LUFS, peak %.2f dB, most limiting %.1f dB, over 3 dB %.1f%%' % (integrated(z), 20 * np.log10(np.abs(z).max()), 20 * np.log10(gr.min()), np.mean(gr < db(-3)) * 100)); print('mix by 2 s         ', ' '.join('%6.1f' % loud(z, a, a + 2) for a in range(0, 20, 2)))
    i = np.clip(np.round(z * 8388607), -8388608, 8388607).astype('<i4'); raw = i.view(np.uint8).reshape(-1, 2, 4)[:, :, :3].tobytes()
    with wave.open(f'{HERE}/soundtrack.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(raw)
if __name__ == '__main__':
    t0 = time.time(); want = [k for k in F if not sys.argv[1:] or k in sys.argv[1:]]
    if sys.argv[1:] != ['mix']:
        with ProcessPoolExecutor(3) as ex:
            for r in ex.map(render, want): print('%-20s %5.1fs peak %.2f finite %s' % r, flush=True)
    master(); print('total %.0fs' % (time.time() - t0))
