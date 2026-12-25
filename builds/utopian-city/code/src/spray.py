"""Thrown and falling water as calculated pictures: every drop is followed through the air, small ones slow down and hang behind, and the clumps tear apart on their way.
python src/spray.py jet|fall out_dir first last   writes single moments, then   python src/spray.py sheet jet|fall out_dir   -> assets/water_drops/{jet,fall}.png
The sheet loops. Three neighbouring moments share one cell in red, green and blue. Value = square root of the cover."""
import sys, numpy as np, cv2; from pathlib import Path; G = 9.81; f4 = np.float32; cv2.setNumThreads(2); R_ = Path(__file__).resolve().parent.parent; MAIN = Path((R_ / 'work/.main').read_text().strip()) if (R_ / 'work/.main').exists() else R_
JET = dict(w=1536, h=480, n=48, cols=2, x0=-1.0, z0=-.6, mx=56.0 / 1536, mz=56.0 / 1536)          # pixels, moments (30 a second), columns of cells, left and lower edge and size of a pixel in metres. Range 53 m, 15.5 m high
FALL = dict(w=320, h=1024, n=96, cols=8, x0=-24.0, z0=0.0, mx=.15, mz=.33)          # 48 m wide, 338 m down
def blobs(acc, x, y, w, W, H):
    """Collect soft dots, each shared by the four pixels round it."""
    k = (x > .5) & (x < W - 1.5) & (y > .5) & (y < H - 1.5); x, y, w = x[k] - .5, y[k] - .5, w[k]; i, j = x.astype(np.int32), y.astype(np.int32); fx, fy = x - i, y - j; q = j * W + i
    for d, c in ((0, (1 - fx) * (1 - fy)), (1, fx * (1 - fy)), (W, (1 - fx) * fy), (W + 1, fx * fy)): acc += np.bincount(q + d, w * c, minlength=W * H).astype(f4)
def loopnoise(r, t, T, n, amp): return sum(r.normal() * amp / np.sqrt(k + 1) * np.sin(2 * np.pi * (k + 1) * t / T + r.uniform(0, 6.28)) for k in range(n))      # smooth noise over the launch time that repeats after T
class Jet:
    """A stream from a nozzle, thrown 53 m far and 15.5 m high."""
    def __init__(s, seed=4, N=230000, clumps=90, knots=3200):
        P = s.P = JET; T = s.T = P['n'] / 30; r = np.random.default_rng(seed); Lx, H0 = 53.0, 15.5; TF = 2 * np.sqrt(2 * H0 / G); vx, vz = Lx / TF, G * TF / 2; s.land = -.45
        # the stream: clumps leave the nozzle one after the other, each a little faster or slower. A clump is made of strands, a strand of drops. A strand is thin and long, because its drops leave the nozzle one behind the other on nearly the same path
        kc = r.choice(clumps, knots, p=(lambda q: q / q.sum())(r.lognormal(0, 1.1, clumps))); ct = r.uniform(0, T, clumps); cv = r.normal(0, 1, (clumps, 2)) * (.0062, .0044); kt = ct[kc] + r.normal(0, .030, knots); kv = cv[kc] + r.normal(0, 1, (knots, 2)) * (.0036, .0024); kw = r.lognormal(0, .9, knots); kl = r.lognormal(np.log(.034), .55, knots).clip(.008, .11); kg = r.normal(0, 1, (knots, 2)) * (.0019, .0012)
        c = r.choice(knots, N, p=kw / kw.sum()); lone = r.random(N) < .10; e = r.triangular(-1, 0, 1, N); t0 = np.where(lone, r.uniform(0, T, N), kt[c] + e * kl[c]) % T; dv = np.where(lone[:, None], r.normal(0, .0065, (N, 2)), kv[c] + e[:, None] * kg[c] + r.normal(0, 1, (N, 2)) * (.0005, .00038)); dv += np.stack([loopnoise(r, t0, T, 4, .0022), loopnoise(r, t0, T, 4, .0022)], 1)
        # some knots fall out of the stream on their way, slow down and sink. A little becomes mist
        out = r.random(knots) < .30; burst = r.uniform(.9, 3.6, knots); bv = np.exp(r.normal(np.log(6.2), .28, knots)); ts = np.where(out[c] & ~lone, burst[c] + r.normal(0, .035, N), 99.).clip(.3); vt = (bv[c] * r.uniform(.90, 1.10, N)).clip(1.5, 12)
        mist = r.random(N) < .05; ts = np.where(mist, r.uniform(.6, 3.6, N), ts); vt = np.where(mist, r.uniform(.4, 1.5, N), vt)
        big = r.random(N) < .012; D = dict(t0=t0, wt=np.where(big & ~mist & ~out[c], 7.0, 1.0), ux=vx * (1 + dv[:, 0]) - vz * dv[:, 1] * .6, uz=vz * (1 + dv[:, 0]) + vx * dv[:, 1] * .6, off=r.normal(0, .030, N), ts=ts, vt=vt, mist=mist, p0=r.uniform(0, 6.28, N), p1=r.uniform(0, 6.28, N), p2=r.uniform(0, 6.28, N))
        s.D = {k: v.astype(bool if v.dtype == bool else f4) for k, v in D.items()}; s.die = np.zeros(N, f4)
        for q in np.arange(0, 9, .15): z = s.at(s.D, np.full(N, q, f4))[1]; s.die = np.where((z > s.land) & (s.die >= q - .16), q + .15, s.die).astype(f4)
        tl = (s.D['uz'] + np.sqrt(s.D['uz']**2 - 2 * G * s.land)) / G; k = (r.random(N) < .30) & (s.D['ts'] > tl); s.S = [q.astype(f4) for q in (t0[k], tl[k], s.D['ux'][k] * tl[k], s.D['wt'][k] * .8, r.normal(.8, 1.9, k.sum()), r.gamma(2.0, 1.25, k.sum()))]      # drops that hit the water throw up new ones
    def at(s, D, a):
        g = np.minimum(a, D['ts']); X, Z = D['ux'] * g, D['off'] + D['uz'] * g - .5 * G * g * g; Vz = D['uz'] - G * g; q = np.maximum(a - D['ts'], 0); td = D['vt'] / G; d = 1 - np.exp(-q / td); wind = 1.1; dr = np.where(D['mist'], .42, .10).astype(f4) * np.sqrt(q)
        return X + wind * q + td * (D['ux'] - wind) * d + dr * (np.sin(q * 1.9 + D['p0']) + .6 * np.sin(q * 4.3 + D['p1'])), Z - D['vt'] * q + td * (Vz + D['vt']) * d + dr * .7 * np.sin(q * 2.3 + D['p2']), q
    def frame(s, f):
        P, W, H = s.P, s.P['w'], s.P['h']; acc = np.zeros(W * H, f4); px = lambda x, z: ((x - P['x0']) / P['mx'], H - (z - P['z0']) / P['mz']); base = (f4(f / 30) - s.D['t0']) % s.T; k = 0
        while (on := base + k * s.T < s.die).any():
            D = {n: v[on] for n, v in s.D.items()}; b = base[on] + k * s.T; k += 1
            for e in (-.0072, -.0036, 0, .0036, .0072):       # exposure, a hundredth of a second
                x, z, q = s.at(D, np.maximum(b + e, 0)); w = D['wt'] * np.where(D['mist'], .55 * np.exp(-q / 2.4), np.where(q > 0, .72, 1.0) * np.exp(-q / 6)) * (z > s.land) / 5; blobs(acc, *px(x, z), w.astype(f4), W, H)
        t0, tl, xl, w, sx, sz = s.S; b = (f4(f / 30) - t0 - tl) % s.T
        for e in (-.004, .004): q = np.maximum(b + e, 0); z = s.land + sz * q - .4 * G * q * q; blobs(acc, *px(xl + sx * q, z), (w * np.exp(-q * 1.4) * (z > s.land - .05) / 2).astype(f4), W, H)
        return acc.reshape(H, W)
class Fall:
    """Water that leaves the edge of the ring 6 m wide and falls 338 m. Heavy clumps race down like darts, lose drops all the way and trail them as a tail. Far down only mist is left."""
    def __init__(s, seed=7, N=230000, clumps=64, knots=2600):
        P = s.P = FALL; T = s.T = P['n'] / 30; r = np.random.default_rng(seed); tc = r.uniform(0, T, clumps); xc = r.uniform(-2.5, 2.5, clumps); vc = r.normal(36, 4.0, clumps); uc = r.normal(0, .20, clumps); cw = r.lognormal(0, .9, clumps)
        # a clump is a dense head with many strands behind it, a strand is a thin line of drops 1 to 12 m long
        kc = r.choice(clumps, knots, p=cw / cw.sum()); kt = tc[kc] + r.exponential(.17, knots); kx = xc[kc] + r.normal(0, .34, knots); kv = vc[kc] * r.normal(1, .020, knots); ku = uc[kc] + r.normal(0, .085, knots); kw = r.lognormal(0, .9, knots); kl = r.lognormal(np.log(.085), .60, knots).clip(.02, .35); c = r.choice(knots, N, p=kw / kw.sum()); fine = r.random(N) < .14; e = r.triangular(-1, -.5, 1, N)
        ts = np.where(r.random(N) < .30, 99, 11.5 * r.random(N) ** .8 + .4)
        D = dict(t0=np.where(fine, r.uniform(0, T, N), kt[c] + e * kl[c]) % T, x0=np.where(fine, r.uniform(-3, 3, N), kx[c] + r.normal(0, .045, N)), vt=np.where(fine, r.normal(33, 4, N), kv[c] * r.normal(1, .003, N)).clip(20, 50), u=np.where(fine, r.normal(0, .30, N), ku[c] + e * .02 + r.normal(0, .009, N)), ts=ts, vd=r.uniform(11, 21, N), lat=r.normal(0, 1, N), p0=r.uniform(0, 6.28, N), life=r.uniform(.5, 1.6, N) * np.where(r.random(N) < .15, 3, 1))
        s.D = {k: v.astype(f4) for k, v in D.items()}
    def at(s, D, a):
        g = np.minimum(a, D['ts']); v = D['vt']**2 / G * np.log(np.cosh(np.minimum(G * g / D['vt'], 30))); Vs = D['vt'] * np.tanh(G * g / D['vt']); q = np.maximum(a - D['ts'], 0); td = .8; y = v + D['vd'] * q + td * (Vs - D['vd']) * (1 - np.exp(-q / td))
        x = D['x0'] + D['u'] * a + D['lat'] * (.012 * a + .80 * q ** .8) + .30 * np.sqrt(q) * np.sin(q * 1.7 + D['p0'] + y * .03); return x, y, q
    def frame(s, f):
        P, W, H = s.P, s.P['w'], s.P['h']; acc = np.zeros(W * H, f4); base = (f4(f / 30) - s.D['t0']) % s.T
        for k in range(6):
            b = base + k * s.T
            for e in (-.004, .004):
                x, y, q = s.at(s.D, np.maximum(b + e, 0)); w = np.where(q > 0, np.exp(-q / s.D['life']) * .9, 1.0) * np.exp(-np.maximum(y - 110, 0) / 95) / 2; blobs(acc, (x - P['x0']) / P['mx'], y / P['mz'], w.astype(f4), W, H)
        return acc.reshape(H, W)
def cover(i, dens, blur):
    """From the number of drops along the line of sight to how much they hide. The finest drops are a soft veil, the rest stays sharp."""
    a, b = (cv2.GaussianBlur(i, (0, 0), q) for q in blur); return np.sqrt(np.maximum(1 - np.exp(-(a * .86 + b * .14) * dens) - .018, 0) / .982)
def veil(i, dens, blur):
    """The same for the falls. Below 90 m the drops get finer with every metre: the strands widen into soft mist that thins out."""
    y = (np.arange(i.shape[0], dtype=f4) + .5)[:, None] * FALL['mz']; k = lambda a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((y - a) / (b - a), 0, 1)).astype(f4)
    a, b, c, d = (cv2.GaussianBlur(i, (0, 0), sigmaX=q, sigmaY=q * w) for q, w in ((blur[0], 1), (blur[1], 1.6), (6.0, 3.0), (20.0, 2.2))); m, n = k(80, 220), k(160, 330); s = a * .86 + b * .14; v = s * (1 - m) + (s * .46 + c * .34 + d * .22) * m * (1 - n) + (s * .22 + c * .36 + d * .40) * n
    top = cv2.GaussianBlur(i, (0, 0), sigmaX=.55, sigmaY=11.0); v = top * (1 - k(3, 42)) + v * k(3, 42); v = v * np.clip(.04 + .96 * (y / 80) ** .8, 0, 1)      # over the lip the water is a clear sheet with long streaks, and it turns white on its way down. It is slow there, so without this it would be far too dense
    return np.sqrt(np.maximum(1 - np.exp(-v * dens * (1 - .72 * k(150, 338))) - .012, 0) / .988)
KIND = dict(jet=(Jet, JET, .058, (.42, 2.6), cover), fall=(Fall, FALL, .115, (.45, 2.6), veil))
def sheet(kind, d):
    P = KIND[kind][1]; w, h, n, c = P['w'], P['h'], P['n'], P['cols']; S = np.zeros((n // 3 // c * h, c * w, 3), np.uint8)
    for f in range(n): k = f // 3; S[k // c * h:(k // c + 1) * h, k % c * w:(k % c + 1) * w, 2 - f % 3] = cv2.imread(str(Path(d) / f'{kind}_{f:03d}.png'), 0)
    o = Path(sys.argv[4]) if len(sys.argv) > 4 else MAIN / 'assets/water_drops'; o.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(o / f'{kind}.png'), S); print(kind, S.shape, 'mean cover', (S.astype(f4) / 255 ** 1).mean())
def wake(out, U=4.3, N=1024, D=84.0, size=.62):
    """The waves a boat drags behind it: the steady answer of deep water to a push that moves at U metres a second. Red: foam, green and blue: slope across and along (.5 is level, .1 is a slope of .1)."""
    k = np.fft.fftfreq(N, D / N) * 2 * np.pi; kx, ky = np.meshgrid(k, k); K = np.hypot(kx, ky); K[0, 0] = 1; w = ky * U; push = np.exp(-(K * size)**2 / 2) * (np.exp(-1j * ky * 3.6) - .75 * np.exp(1j * ky * 3.4)); h = K * push / (G * K - w * w + 1j * w * .34); h[0, 0] = 0; g = np.fft.ifft2(np.stack([1j * kx * h, 1j * ky * h])).real; g = np.roll(g, (N // 2, int(N * .16)), (2, 1))[:, ::1]
    x = (np.arange(N) + .5) * D / N - D / 2; y = (np.arange(N) + .5) * D / N - D * .16; X, Y = np.meshgrid(x, y); m = lambda a, b, q: (lambda t: t * t * (3 - 2 * t))(np.clip((q - a) / (b - a), 0, 1)); keep = m(18, 14.5, np.abs(X)) * m(52, 30, Y) * m(-6, -3, Y); g = g * keep; g *= .125 / g[:, (np.abs(X) < 10) & (Y > 6) & (Y < 20)].std(); g = np.tanh(g / .42) * .42
    back = np.maximum(Y - 3, 0); churn = np.exp(-(X / (1.05 + .055 * back))**2) * m(1.5, 4, Y) * np.exp(-back / 17); arm = np.exp(-((np.abs(X) - .95 - .30 * np.maximum(Y + 3.5, 0)) / (.35 + .035 * np.maximum(Y, 0)))**2) * m(-4.5, -2.5, Y) * np.exp(-np.maximum(Y + 3, 0) / 7.5); foam = np.clip(churn * .95 + arm * .9, 0, 1) * keep
    i0, i1 = int((-7 + D * .16) / D * N), int((49 + D * .16) / D * N); j0 = int((D / 2 - 18) / D * N); a = np.stack([foam, .5 + g[0], .5 + g[1]], -1)[i0:i1, j0:N - j0]; o = Path(out); o.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(o / 'wake.png'), (np.clip(a[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8)); print('wake', a.shape, 'metres', (N - 2 * j0) * D / N, (i1 - i0) * D / N)
if __name__ == '__main__':
    if sys.argv[1] == 'wake': wake(sys.argv[2] if len(sys.argv) > 2 else MAIN / 'assets/water_drops'); raise SystemExit
    if sys.argv[1] == 'sheet': sheet(sys.argv[2], sys.argv[3]); raise SystemExit
    C_, P, dens, bl, cv = KIND[sys.argv[1]]; o = Path(sys.argv[2]); o.mkdir(parents=True, exist_ok=True); M = C_()
    for f in range(int(sys.argv[3]), int(sys.argv[4]) + 1): cv2.imwrite(str(o / f'{sys.argv[1]}_{f:03d}.png'), (cv(M.frame(f), dens, bl) * 255 + .5).astype(np.uint8))
