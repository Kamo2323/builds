"""Grow tree and shrub skeletons the way real ones fill space: buds grow toward free light, twigs join into thicker branches.
Run with system Python (needs scipy). Writes work/skeletons.npz, which plants.py turns into bark, leaves and flowers."""
import numpy as np, sys, time
from scipy.spatial import cKDTree
from concurrent.futures import ProcessPoolExecutor
PROF = dict(      # outline of the crown: share of its height, share of its radius
 oak=((0, .30), (.10, .74), (.30, 1.0), (.55, .95), (.76, .70), (.91, .38), (1, .06)), tall=((0, .34), (.14, .80), (.34, 1.0), (.54, .86), (.74, .60), (.90, .32), (1, .05)),
 airy=((0, .10), (.18, .52), (.42, .86), (.66, 1.0), (.84, .78), (.95, .42), (1, .08)), wide=((0, .06), (.22, .46), (.46, .86), (.68, 1.0), (.84, .84), (.95, .48), (1, .10)))
def crown(r, n, H, trunk, rx, lobes, kind, hollow):
    """Points of free light. A crown is built from many soft clumps of very different sizes that hang on an uneven outline, with real gaps between them and shoots that reach past them."""
    ch = H - trunk; tp, rp = np.array(PROF[kind]).T; ph = r.uniform(0, 6.28, (6, 2)); am = r.uniform(.4, 1, 6) * np.array([.16, .13, .11, .08, .06, .05])
    def outline(a, t): return rx * np.interp(t, tp, rp) * (1 + sum(m * np.sin((j + 1) * a + p0 + t * 5 * np.sin(p1)) for j, (m, (p0, p1)) in enumerate(zip(am, ph))))
    flat = dict(oak=.66, tall=.74, airy=.42, wide=.40)[kind]; C, R = [], []
    for i in range(lobes * 90):      # clumps: the large ones first, small ones where there is still room
        big = i < lobes * 14; k = rx * (r.uniform(.24, .36) if big else r.uniform(.10, .23)); t = r.beta(1.5, 1.25); a = r.uniform(0, 6.28); q = outline(a, t) * (r.uniform(.30, .86) if big else r.uniform(.62, 1.04)); c = np.array([np.cos(a) * q, np.sin(a) * q, trunk + ch * t])
        if c[2] - k * flat < trunk * .86 + .10 * q: continue
        if C and (np.linalg.norm((np.array(C) - c) * (1, 1, 1 / flat), axis=1) < (np.array(R) + k) * (.80 if big else .72)).any(): continue
        C.append(c); R.append(k)
        if len(C) >= lobes * 5: break
    C, R = np.array(C), np.array(R); m = n * 2; w = R ** 2.25; j = r.choice(len(C), m, p=w / w.sum()); d = r.normal(0, 1, (m, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; d[:, 2] *= np.where(d[:, 2] < 0, .55, 1)       # a clump is round on top and flat below
    e = r.uniform(hollow, 1, m) ** (1 / 3) * (1 + r.exponential(.11, m)); P = C[j] + d * (e * R[j])[:, None] * (1, 1, flat); f = 2 * np.pi / rx * 1.5; hole = sum(np.sin(P @ (r.normal(0, 1, 3) * f * g) + r.uniform(0, 6.28)) for g in (.7, 1.0, 1.4, 2.0, 2.7)); P = P[hole > np.quantile(hole, .30)]
    s = r.integers(0, len(C), lobes * 5); g = d[:len(s)] * (1, 1, .5) + (0, 0, .55); g /= np.linalg.norm(g, axis=1)[:, None]; sh = np.concatenate([C[s] + g * (R[s] * (1.0 + v))[:, None] for v in ((.10, .22, .36, .50) if kind != 'wide' else (.08, .16, .26))])      # single shoots above and beside the clumps
    P = P[P[:, 2] > trunk * .88 + .10 * np.hypot(P[:, 0], P[:, 1])]; return np.concatenate([P[r.permutation(len(P))[:n]], sh])
def grow(a):
    name, seed, H, trunk, rx, lobes, kind, n, step, lean, hollow, stems = a; r = np.random.default_rng(seed); N, par = [], []
    if name == 'limb':      # one branch that reaches along +X, for the top corner of the first frame
        t = r.beta(1.5, 1.15, n) * H; A = np.stack([t, r.normal(0, .30, n) * np.clip(t, .2, 1.5), r.normal(0, .17, n) * np.clip(t, .2, 1.2) - .05 * t], 1); A = A[np.sin(A[:, 0] * 5 + seed) + np.sin(A[:, 1] * 6 + seed * 2) > -1.0]; N = [np.array([-.6, 0, .02]), np.array([-.4, 0, .01]), np.array([-.2, 0, 0]), np.array([0, 0, 0.])]; par = [-1, 0, 1, 2]; stems = 0
    else: A = crown(r, n, H, trunk, rx, lobes, kind, hollow)
    for k in range(stems):
        b = np.array([0, 0, -.05]) if stems == 1 else np.array([*r.normal(0, rx * .10, 2), -.03]); d = np.array([*r.normal(0, lean, 2), 1.0]); prev = -1; p = b; m = max(2, int(trunk / step))
        for i in range(m + 1): N.append(p); par.append(prev); prev = len(N) - 1; d = d + np.array([*r.normal(0, .10, 2), .1]); d /= np.linalg.norm(d); p = p + d * step
    N = np.array(N); par = list(par); di, dk = max(rx * .9, step * 7), step * 1.75
    for it in range(420):
        if len(A) == 0: break
        T = cKDTree(N); q, i = T.query(A); near = q < di
        if not near.any(): di *= 1.4; continue
        V = A[near] - N[i[near]]; V /= np.linalg.norm(V, axis=1)[:, None]; S = np.zeros_like(N); np.add.at(S, i[near], V); act = np.flatnonzero(np.linalg.norm(S, axis=1) > 1e-6); D = S[act]; D /= np.linalg.norm(D, axis=1)[:, None]; pa = np.array(par)[act]; pd = np.where(pa[:, None] >= 0, N[act] - N[np.maximum(pa, 0)], 0); D = D + pd / step * .55 + r.normal(0, .16, D.shape) + (0, 0, .06); D /= np.linalg.norm(D, axis=1)[:, None]
        new = N[act] + D * step; ok = T.query(new)[0] > step * .45; new, act = new[ok], act[ok]
        if len(new) == 0: A = A[r.random(len(A)) > .3]; continue
        par += list(act); N = np.concatenate([N, new]); A = A[cKDTree(N).query(A)[0] > dk]; di = max(rx * .35, step * 6)
    par = np.array(par); m = len(N); rad = np.zeros(m); tip = np.full(m, .0035); e = 2.35; acc = np.zeros(m); kids = np.zeros(m, int)
    for j in range(m - 1, -1, -1):
        rad[j] = max(tip[j], acc[j]**(1 / e))
        if par[j] >= 0: acc[par[j]] += rad[j]**e; kids[par[j]] += 1
    for _ in range(3):      # smooth the kinks, keep the foot in place
        c = np.zeros_like(N); k = np.zeros(m); w = par >= 0; np.add.at(c, par[w], N[w] * rad[w, None]); np.add.at(k, par[w], rad[w]); f = (k > 0) & w; N[f] = N[f] * .5 + (N[par[f]] + c[f] / k[f, None]) * .25
    return name, seed, N.astype(np.float32), par.astype(np.int32), rad.astype(np.float32), kids.astype(np.int32)
#      name    seeds  H    trunk rx  lobes kind points step lean hollow stems
JOBS = [('green', k, H, tr, rx, lb, kd, 15000, .135, .05, .30, 1) for k, (H, tr, rx, lb, kd) in enumerate(((9.8, 1.9, 4.2, 11, 'oak'), (8.6, 1.8, 4.0, 9, 'airy'), (11.4, 2.3, 4.0, 13, 'tall'), (8.6, 1.9, 4.9, 11, 'wide')))]
JOBS += [('jaca', k, H, tr, rx, lb, 'wide', 13000, .135, .10, .35, 1) for k, (H, tr, rx, lb) in enumerate(((7.8, 1.7, 4.6, 10), (8.8, 2.0, 5.1, 11), (7.0, 1.5, 4.4, 9)))]
JOBS += [('olive', k, H, tr, rx, lb, 'airy', 9000, .105, .22, .25, 1) for k, (H, tr, rx, lb) in enumerate(((5.4, 1.4, 2.5, 8), (6.1, 1.6, 2.6, 8), (4.9, 1.2, 2.5, 7)))]
JOBS += [('orange', k, H, tr, rx, lb, 'oak', 7000, .085, .05, .2, 1) for k, (H, tr, rx, lb) in enumerate(((4.1, 1.35, 1.6, 7), (3.8, 1.2, 1.5, 7), (4.4, 1.5, 1.7, 8)))]
JOBS += [('bush', k, H, tr, rx, lb, 'oak', 3200, .040, .35, .0, 7) for k, (H, tr, rx, lb) in enumerate(((.95, .10, .72, 6), (.82, .08, .80, 7), (1.10, .12, .68, 6)))]
JOBS += [('limb', k, 3.6, 0, 1.0, 0, 0, 2600, .055, 0, 0, 0) for k in range(3)]
if __name__ == '__main__':
    t = time.time(); out = {}; want = sys.argv[1:]; JOBS = [j for j in JOBS if not want or j[0] in want]
    if want: out = dict(np.load('work/skeletons.npz'))      # grow only some kinds again: python src/grow.py green jaca
    with ProcessPoolExecutor(5) as ex:
        for nm, sd, N, p, r, k in ex.map(grow, JOBS): out.update({f'{nm}{sd}_{q}': v for q, v in zip(('n', 'p', 'r', 'k'), (N, p, r, k))}); print(nm, sd, len(N), 'nodes, trunk', round(float(r[1]), 3), 'size', (N.max(0) - N.min(0)).round(1))
    np.savez_compressed('work/skeletons.npz', **out); print(round(time.time() - t, 1), 's')
