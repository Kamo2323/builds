"""Things that people leave on the beach of the ring, small jetties, stone paths through the lawn, and the pavilions. Each thing is modelled once around its own middle and then set down on the ground."""
from core import *
from rimwalk import at, WALL, WALK
from shore import polar
RED, GOLD, SEA, WHITE, PINK, SKY = (.80, .125, .055), (.90, .47, .045), (.025, .43, .44), (.86, .81, .72), (.74, .07, .26), (.10, .33, .72); PLACED = []
def cloth(i):
    """Canvas. The sun shines through it."""
    c = (RED, GOLD, SEA, WHITE, PINK, SKY)[i]
    def b(t): P = t.pos(); n = t.noise(P, 3.2, 4, .6); w = t.noise(P, 60, 2, .5); q = t.mix(n * .35, c, tuple(v * .72 for v in c)).scale(w * .20 + .90); return t.mixs(.42, t.pbr(q, .85, spec=.2, normal=t.bump(n, .03, .5)), t.node('BsdfTranslucent', Color=q.vmul((1.1, 1.0, .85))))
    return material(f'Cloth{i}', b)
def towelm(name, a, b_, w=.17, check=False):
    def b(t):
        u, v, _ = t.uv().xyz(); s = ((u / w).frac() - .5).abs().step(.24, .26); s = ((s + ((v / w).frac() - .5).abs().step(.24, .26)) * .5) if check else s; f = t.noise(t.pos(), 90, 2, .6); c = t.mix(s, a, b_).scale(f * .5 + .75); return t.pbr(c, .95, normal=t.bump(f, .006, .7), spec=.1)
    return material(name, b)
def gloss(name, c, rough=.22): return material(name, lambda t: t.pbr(t.mix(t.noise(t.pos(), 2.0, 5, .7).step(.45, .8) * .18, c, (.45, .40, .32)), t.noise(t.pos(), 6, 4, .7) * .2 + rough, coat=.4, spec=.5))
def wicker(t): u, v, _ = t.uv().xyz(); s = ((u * 38).sin() * (v * 60).sin()); n = t.noise(t.pos(), 25, 3); return t.pbr(t.mix(s * .5 + .5, (.16, .085, .030), (.52, .33, .15)).scale(n * .5 + .75), .7, normal=t.bump(s, .006, .8))
def ropem(t): u, v, _ = t.uv().xyz(); s = ((u * 60 + v * 25).sin()); return t.pbr(t.mix(s * .5 + .5, (.36, .27, .16), (.72, .60, .42)), .9, normal=t.bump(s, .004, .8))
def postm(t):
    """Round timber that stands in the water: silver above, dark and green where the water works on it."""
    P = t.pos(); z = P.xyz()[2] - (L.RING_Z + 4.95); g = t.noise(P.vmul((9, 9, .9)), 1.6, 5, .7); n = t.noise(P, 2.2, 4); w = (z + (n - .5) * .18).step(.05, .34, 1, 0); c = t.mix(g, (.17, .115, .070), (.44, .35, .25)); c = t.mix(w * .82, c, (.030, .034, .016)); return t.pbr(c, t.fmix(w, .75, .25), normal=t.bump(g, .012, .7))
class Kit:
    """Materials of the beach things."""
    def __init__(s, k): s.k = k; s.cl = [cloth(i) for i in range(6)]; s.wd = material('BeachWood', lambda t: M_wood(t)); s.tw = [towelm('Towel0', RED, WHITE), towelm('Towel1', SEA, WHITE, .11), towelm('Towel2', GOLD, WHITE, .28), towelm('Towel3', PINK, GOLD, .22), towelm('Towel4', SKY, WHITE, .14)]; s.rug = towelm('Picnic', (.62, .06, .05), (.84, .79, .70), .24, True); s.gl = [gloss(f'Gloss{i}', c) for i, c in enumerate((RED, GOLD, SEA, (.82, .80, .75), PINK, SKY))]; s.wk = material('Wicker', wicker); s.rp = material('Rope', ropem); s.po = material('Mooring', postm); s.mt = k['mt']; s.lt = k['lt']; s.dk = material('Dark', lambda t: t.pbr((.02, .02, .022), .5))
def M_wood(t): u, v, _ = t.uv().xyz(); P = t.pos(); g = t.noise(t.vec(u * 1.2, v * 22, t.white(t.vec((u * .3).floor(), 1, 1)) * 9), 1.6, 5, .7); return t.pbr(t.mix(g, (.17, .090, .040), (.48, .30, .155)), .48 + g * .2, normal=t.bump(g, .006, .6), spec=.4)
def merge(m, q, f):
    """Add a finished small mesh to a big one, moved by f."""
    v = f(np.concatenate(q.v)); mi = np.array([m.mat(x) for x in q.mats]); m.loops.append(np.concatenate(q.loops) + m.nv); m.v.append(v); m.tot.append(np.concatenate(q.tot)); m.nv += len(v); m.uv.append(np.concatenate(q.uv)); m.mi.append(mi[np.concatenate(q.mi)]); m.sm.append(np.concatenate(q.sm))
def set_down(m, q, sh, a, x, h=0, mode='stand', name=''):
    """mode: 'stand' = upright, 'lie' = leans with the slope, 'drape' = every point follows the ground."""
    p0 = at(a, x, 0)[:2]; c, s = cos(h + a), sin(h + a); PLACED.append((name, *p0, L.RING_Z + float(sh.z(a, x)), a, x, h + a)); e = .5; dr = float(sh.z(a, x + e) - sh.z(a, x - e)) / (2 * e); dt = float(sh.z(a + e / L.RING_R, x) - sh.z(a - e / L.RING_R, x)) / (2 * e); g = np.array([dr * sin(a) + dt * cos(a), -dr * cos(a) + dt * sin(a)]); z0 = float(sh.z(a, x))
    def f(v):
        w = np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c], 1); X = p0 + w
        if mode == 'drape': b = polar(X); z = sh.z(*b) + v[:, 2]
        else: z = z0 + v[:, 2] + (w @ g if mode == 'lie' else 0)
        return np.c_[X, z + L.RING_Z]
    merge(m, q, f)
def parasol(K, A, B, R=1.35, H=2.15, lean=(.10, .04)):
    q = Mesh(); n = 8; va = np.linspace(.03, 1, 8)
    for i in range(n):
        ph = np.linspace(-pi / n, pi / n, 7); u = ph + (i + .5) * 2 * pi / n; r = R * va[None] * (1 + (cos(pi / n) / np.cos(ph)[:, None] - 1) * va[None]); z = H + .46 * (1 - va[None]**1.3) - .055 * va[None] * (1 - (ph[:, None] / (pi / n))**2); P = np.stack([np.cos(u)[:, None] * r, np.sin(u)[:, None] * r, np.broadcast_to(z, r.shape)], -1); mt = K.cl[A if i % 2 else B]; q.grid(P, mt)
        w = P[:, -1]; low = w + np.stack([np.cos(u) * .02, np.sin(u) * .02, -.10 - .055 * np.abs(np.cos(ph / (pi / n) * pi * 1.5))], 1); q.grid(np.stack([w, low], 1), mt); e = (i + 1) * 2 * pi / n; tip = np.array([cos(e) * R, sin(e) * R, H - .012]); top = np.array([0, 0, H + .43]); q.tube([top, top * .45 + tip * .55 + (0, 0, .030), tip], .008, K.wd, 4); q.tube([(0, 0, H - .30), top * .5 + tip * .5 + (0, 0, .01)], .007, K.wd, 4)
    q.tube([(0, 0, -.4), (0, 0, H + .52)], .023, K.wd, 8); q.ball((0, 0, H + .56), .036, K.wd, 10); T_ = np.array(Matrix.Rotation(lean[0], 3, 'Y')) @ np.array(Matrix.Rotation(lean[1], 3, 'X')); q.v = [v @ T_.T for v in q.v]; return q
RR = lambda w, t, r=.03: np.array([(sx * (w - r) + r * cos(a), sy * (t - r) + r * sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 1.5 * pi)) for a in (a0, a0 + pi / 4, a0 + pi / 2)])
def lounger(K, cl, tw=None, up=.62):
    q = Mesh()
    for y in (-.30, .30):
        q.box((-.02, y, .27), (1.92, .045, .075), K.wd); [q.box((x_, y, .12), (.06, .045, .24), K.wd) for x_ in (-.80, .72)]
    for x_ in np.linspace(-.9, .25, 9): q.box((x_, 0, .315), (.085, .60, .022), K.wd)
    b = np.array([(-.94, 0, .365), (-.3, 0, .362), (.24, 0, .365), (.34, 0, .385), (.42, 0, .44), (.42 + .62 * cos(up), 0, .44 + .62 * sin(up))]); q.sweep(b, RR(.285, .036), K.cl[cl]); q.sweep(b[3:] + (.03, 0, -.05), RR(.29, .014, .012), K.wd); q.tube([(.70, -.27, .28), (.42 + .4 * cos(up), -.27, .42 + .4 * sin(up))], .014, K.wd, 5); q.tube([(.70, .27, .28), (.42 + .4 * cos(up), .27, .42 + .4 * sin(up))], .014, K.wd, 5)
    c = b[-1] - np.array([cos(up), 0, sin(up)]) * .13 + np.array([-sin(up), 0, cos(up)]) * .06; q.sweep([c + (0, -.19, 0), c, c + (0, .19, 0)], RR(.10, .038), K.cl[3 if cl != 3 else 0], scale=[(.8, .7), (1, 1), (.8, .7)])
    if tw is not None: s_ = np.linspace(-.40, .40, 15); z = np.where(np.abs(s_) < .29, .408, .408 - (np.abs(s_) - .29) * 2.2); xx = np.linspace(-.88, -.12, 6); q.grid(np.stack([np.broadcast_to(xx[:, None], (6, 15)), np.broadcast_to(np.clip(s_, -.305, .305), (6, 15)), np.broadcast_to(z, (6, 15))], -1), K.tw[tw])
    return q
def towel(K, i, rn, w=.88, l=1.75, mat=None):
    q = Mesh(); u, v = np.meshgrid(np.linspace(-l / 2, l / 2, 22), np.linspace(-w / 2, w / 2, 12), indexing='ij'); a = rn.uniform(0, 6); z = .022 + .012 * np.sin(u * 7 + v * 5 + a) * np.sin(v * 6 - u * 2 + a) + .02 * (np.abs(u) / (l / 2))**14 * np.sin(v * 9 + a); k = .05 * np.sin(v * 3 + a); q.grid(np.stack([u + k, v + .04 * np.sin(u * 2 + a), z], -1), mat or K.tw[i]); return q
def ballm(K, i, j, r=.19):
    q = Mesh()
    for n in range(6): a = np.linspace(n, n + 1, 5) * pi / 3; b = np.linspace(-pi / 2, pi / 2, 11); q.grid(np.stack([np.outer(np.cos(a), np.cos(b)), np.outer(np.sin(a), np.cos(b)), np.outer(np.ones(5), np.sin(b))], -1) * r + (0, 0, r * .92), K.gl[(i, 3, j)[n % 3]])
    return q
def board(K, i, j, l=3.15, w=.39, t=.055):
    """Paddle board: thin lens with a soft pad and a stripe."""
    q = Mesh(); s = np.linspace(-1, 1, 29); b = w * np.maximum(1 - np.abs(s)**2.8, 0)**.60 * (1 - .10 * s) + .004; a = np.linspace(0, 2 * pi, 17)[:-1]; roc = .16 * np.abs(s)**3.2; P = np.stack([np.broadcast_to((s * l / 2)[:, None], (29, 16)), b[:, None] * np.cos(a), roc[:, None] + t + t * np.minimum(b / w * 1.6, 1)[:, None] * np.sign(np.sin(a)) * np.abs(np.sin(a))**.7], -1); q.grid(P, K.gl[3], cv=True, flip=True)
    for lo, hi, m_, f in ((4, 15, i, .84), (17, 19, j, .96), (20, 21, i, .96)): k = slice(lo, hi + 1); y = np.linspace(-1, 1, 7); q.grid(np.stack([np.broadcast_to((s[k] * l / 2)[:, None], (hi - lo + 1, 7)), b[k][:, None] * y * f, roc[k][:, None] + 2 * t - .012 * y**2 * 2 + .006], -1), K.gl[m_] if m_ != i or lo > 15 else K.cl[i])
    q.tube([(-1.5, .62, .03), (.25, .55, .03)], .014, K.dk, 5); q.sweep([(.25, .55, .03), (.42, .54, .035), (.62, .53, .04)], RR(.09, .008, .006), K.gl[i], scale=[(.25, 1), (1, 1), (.8, 1)]); return q
def kayak(K, i, l=4.3):
    q = Mesh(); s = np.linspace(-1, 1, 33); b = .37 * np.maximum(1 - np.abs(s)**2.3, 0)**.8 + .003; top = .27 + .13 * np.abs(s)**2.4; bot = .015 + .24 * np.abs(s)**4.5; a = np.linspace(0, 2 * pi, 19)[:-1]; zc = (top * .62 + bot * .38); up = np.sin(a) > 0; P = np.stack([np.broadcast_to((s * l / 2)[:, None], (33, 18)), b[:, None] * np.sign(np.cos(a)) * np.abs(np.cos(a))**.8, zc[:, None] + np.where(up, (top - zc)[:, None] * np.sin(a), (zc - bot)[:, None] * np.sign(np.sin(a)) * np.abs(np.sin(a))**.75)], -1); q.grid(P, K.gl[i], cv=True, flip=True)
    e = np.linspace(0, 2 * pi, 25)[:-1]; ring = np.stack([-.10 + .46 * np.cos(e), .235 * np.sin(e), .285 + .02 * np.cos(2 * e)], 1); q.tube(ring, .018, K.dk, 6, closed=True); q.grid(np.stack([ring * (1, 1, 1) + (0, 0, .006), ring * (.93, .93, 1) + (0, 0, -.10), np.broadcast_to((-.1, 0, .18), ring.shape)], 1), K.dk, cu=True); q.box((-.38, 0, .33), (.05, .30, .20), K.dk, (0, -.25, 0), .02); st = np.linspace(-.8, .9, 9); q.tube(np.c_[st * 2 - .1, st * .28, .37 + 0 * st], .014, K.dk, 6)
    for x_ in (-1.8, 1.6): c = np.array([x_, x_ * .28 / 1.7 * .9, .37]); q.sweep([c + (-.2, -.03, 0), c, c + (.2, .03, 0)], RR(.085, .008, .006), K.gl[1 if i != 1 else 0], scale=[(.4, 1), (1, 1), (.4, 1)])
    return q
def picnic(K, rn):
    q = towel(K, 0, rn, 1.9, 2.2, K.rug); w = K.wk; q.revolve([(.0, .03), (.20, .03), (.235, .12), (.25, .25), (.24, .26), (.225, .25), (.21, .13), (0, .13)], w, (.35, .30, 0), 20, sx=1.25); a = np.linspace(0, pi, 13); q.tube(np.c_[.35 + 0 * a, .30 + .24 * np.cos(a), .25 + .22 * np.sin(a)], .013, w, 6); q.revolve([(0, .035), (.10, .035), (.17, .10), (.175, .105), (.165, .105), (.095, .05), (0, .05)], K.gl[3], (-.30, .20, 0), 20)
    for i in range(9): e = rn.uniform(0, 6.28); d = rn.uniform(0, .10); q.ball((-.30 + d * cos(e), .20 + d * sin(e), .10 + rn.uniform(0, .05)), .037, K.gl[rn.choice((1, 1, 0, 1))], 10)
    for x_, y_, c, r in ((-.55, -.50, 0, .3), (.25, -.55, 2, 1.1)): h = np.linspace(-1, 1, 9); u, v = np.meshgrid(h, h, indexing='ij'); z = np.maximum((1 - u**4) * (1 - v**4), 0)**.5 * .075; cs, sn = cos(r), sin(r); X, Y = u * .22 * (1 - .06 * v * v), v * .22 * (1 - .06 * u * u); [q.grid(np.stack([x_ + X * cs - Y * sn, y_ + X * sn + Y * cs, .105 + sg * z], -1), K.cl[c], flip=sg < 0) for sg in (1, -1)]
    q.revolve([(0, .03), (.038, .03), (.038, .19), (.014, .25), (.014, .31), (0, .31)], K.gl[2], (-.02, .42, 0), 12); [q.revolve([(.030, .03), (.034, .13), (.031, .13), (.027, .035)], K.gl[3], (x_, y_, 0), 10) for x_, y_ in ((.05, .15), (-.62, .45))]; return q
def damp(t):
    """Damp sand, darker than the beach, with grains and finger marks."""
    P = t.pos(); g, n = t.noise(P, 40, 3, .7), t.noise(P, 6, 4, .65); return t.pbr(t.mix(n, (.27, .185, .105), (.40, .285, .170)).scale((g - .5) * .5 + 1), .9, normal=t.bump(n * .6 + g * .4, .02, .7), spec=.2)
def castle(K):
    """Sand castle with a bucket and a flag."""
    mat = material('DampSand', damp)
    q = Mesh(); q.revolve([(.62, -.06), (.50, .05), (.38, .11), (0, .13)], mat, n=20)
    for i, (x_, y_, r, h) in enumerate(((0, 0, .13, .42), (.26, .10, .085, .28), (-.22, .16, .085, .26), (.02, -.28, .085, .27), (-.20, -.14, .07, .22))):
        q.revolve([(r * 1.12, .05), (r, h), (r * .82, h + .005), (0, h + .01)], mat, (x_, y_, 0), 14)
        for k in range(6): e = k * pi / 3; q.box((x_ + cos(e) * r * .86, y_ + sin(e) * r * .86, h + .02), (r * .34, r * .34, .05), mat, (0, 0, e))
    q.tube([(0, 0, .4), (0, 0, .74)], .005, K.wd, 4); q.grid([[(0, 0, .74), (0, 0, .62)], [(.08, .015, .72), (.08, .015, .635)], [(.17, 0, .685), (.17, 0, .675)]], K.cl[0]); q.revolve([(.0, .02), (.075, .02), (.10, .19), (.108, .195), (.095, .19), (.07, .04), (0, .04)], K.gl[1], (.74, .22, 0), 16); return q
def bag(K, i):
    q = Mesh(); q.revolve([(.0, .01), (.17, .01), (.20, .10), (.215, .30), (.205, .30), (.19, .10), (0, .05)], K.cl[i], n=18, sy=.55); a = np.linspace(0, pi, 11); [q.tube(np.c_[.10 * np.cos(a), y_ + 0 * a, .29 + .16 * np.sin(a)], .009, K.rp, 5) for y_ in (-.10, .10)]; return q
def jetty(K, sh, a, sg, l=6.0, w=1.7, d0=1.6, land=2.6):
    """Timber landing stage from the sand into the lake. Local x points into the water."""
    q = Mesh(); zw = float(sh.z(a, sh.spots(np.array([a]), np.array([d0]), sg)[0])); z = 4.95 + .50 - zw; n = int((l + land) / .135)
    for i in range(n): x_ = -land + (i + .5) * .135; u = i * 3.1; e = w / 2 + .03 * sin(i * 7.7); lo = max(0, (-x_ - land * .35)) * .16; q.box((x_, 0, z - lo), (.122, 2 * e, .04), K.wd, (0, 0, .012 * sin(i * 5.1))); q.uv[-1][:] = np.array([(p[1] + u, p[0] + u * .37) for p in q.uv[-1]])
    for y_ in (-w / 2 + .16, w / 2 - .16): q.box((l / 2 - .2, y_, z - .10), (l, .10, .15), K.wd)
    ps = np.arange(.35, l + .01, (l - .5) / 3)
    for i, x_ in enumerate(ps):
        for s in (-1, 1): top = z + (1.02 if i in (0, 3) else .62); q.tube([(x_, s * (w / 2 + .05), -3.2), (x_, s * (w / 2 + .05), top)], .078, K.po, 10); q.revolve([(.085, top - .02), (.085, top + .025), (0, top + .05)], K.po, (x_, s * (w / 2 + .05), 0), 10)
    for s in (-1, 1):
        for i in range(3): t = np.linspace(0, 1, 9); h0, h1 = (1.02 if i == 0 else .62) - .10, (1.02 if i == 2 else .62) - .10; q.tube(np.c_[ps[i] + (ps[i + 1] - ps[i]) * t, 0 * t + s * (w / 2 + .05), z + h0 + (h1 - h0) * t - .20 * 4 * t * (1 - t)], .016, K.rp, 5)
    for y_ in (-.20, .20): q.tube([(l + .10, y_, -1.6 + z), (l + .10, y_, z + .55), (l - .18, y_, z + .62)], .018, K.mt, 6)
    [q.tube([(l + .10, -.20, z - .22 - i * .28), (l + .10, .20, z - .22 - i * .28)], .016, K.mt, 5) for i in range(4)]
    e = np.linspace(0, 2 * pi, 29)[:-1]; c = np.array([ps[1], w / 2 + .15, z + .32]); [q.tube(np.stack([c[0] + .27 * np.cos(e[k]), c[1] + 0 * e[k], c[2] + .27 * np.sin(e[k])], 1), .058, K.gl[0 if j % 2 else 3], 9) for j in range(8) for k in [np.clip(np.arange(j * 3.5, j * 3.5 + 4.6, 1), 0, 28).astype(int) % 28]]
    for i, s in ((0, 1), (0, -1), (3, 1), (3, -1)): c = (ps[i], s * (w / 2 + .05), z + 1.07); q.revolve([(.07, 0), (.07, .02), (.055, .03)], K.mt, c, 8); q.revolve([(.052, .03), (.052, .20)], K.lt, c, 8); q.revolve([(.085, .20), (.05, .26), (0, .28)], K.mt, c, 8)
    return q
def stones(K, mat, rn):
    """One stepping stone, a flat slab with an uneven outline."""
    q = Mesh(); a = np.linspace(0, 2 * pi, 15)[:-1]; r = 1 + .10 * np.sin(a * 2 + rn.uniform(0, 6)) + .08 * np.sin(a * 3 + rn.uniform(0, 6)) + .04 * np.sin(a * 5 + rn.uniform(0, 6)); sx, sy = rn.uniform(.25, .50), rn.uniform(.19, .36); o = lambda f, z: np.stack([np.cos(a) * r * sx * f, np.sin(a) * r * sy * f, 0 * a + z], 1); P = np.stack([o(1.0, -.14), o(1.01, .022), o(.985, .042), o(.95, .049), o(.5, .051), o(.02, .050)], 1); q.grid(P, mat, cu=True, uv=np.concatenate([P, P[:1]])[..., :2] + (rn.uniform(0, 90), .7)); return q

def blocked():
    """Ground that the beach things cover: rows of (x, y, radius). Stones, gravel, tufts and shrubs stay out of it."""
    o = []
    for n, x, y, z, a, off, h in PLACED:
        r, l = dict(parasol=(1.0, 0), lounger=(.62, .72), towel=(.62, .55), board=(.55, 1.15), kayak=(.55, 1.6), picnic=(1.25, .4), ball=(.35, 0), castle=(.75, 0), bag=(.35, 0), jetty=(1.0, 1.4)).get(n, (0, 0))
        if r: o += [(x + cos(h) * v, y + sin(h) * v, r) for v in ((-l, 0, l) if l else (0,))]
    return np.array(o)
PATHS = ((-49.25, -49.80), (-53.95, -53.45), (-57.85, -58.45), (-61.15, -61.55), (-66.2, -65.85), (-73.8, -74.02)); RUG = ((-50.55, 5.1), (-66.9, 2.0))      # stone paths from the walk to the sand (angle at the walk, angle at the beach), and picnic places
def walkways(sh):
    """Points of the stone paths, one step apart: list of (angles, offsets)."""
    o = []
    for i, (g0, g1) in enumerate(PATHS): x1 = float(sh.spots(np.array([radians(g1)]), np.array([1.9]), -1)[0]); x0 = WALL + WALK + .75; n = max(3, int(round(hypot(x1 - x0, radians(g1 - g0) * L.RING_R) / .74))); t = np.linspace(0, 1, n); o.append((radians(g0) + radians(g1 - g0) * smooth(t) + .55 / L.RING_R * np.sin(t * 5.2 + i), x0 + (x1 - x0) * t))
    return o
def clearings(sh):
    """Where grass and shrubs must stay away: rows of (x, y, radius)."""
    o = [np.c_[at(a, x, 0)[:, :2], np.full(len(a), .95)] for a, x in walkways(sh)]
    for g, d in RUG: a = radians(g); o.append([(*at(a, sh.spots(np.array([a]), np.array([d]), -1)[0], 0)[:2], 1.7)])
    return np.concatenate(o)
def flagm(t):
    """Split stone: grey and ochre, rough, worn paler in the middle."""
    P = t.pos(); u, v, _ = t.uv().xyz(); r = t.white(t.vec((u / 3).floor(), 1, 1)); n = t.noise(P, 1.6, 5, .7); f = t.noise(P, 11, 5, .75); c = t.mix(n.step(.3, .7), (.205, .180, .145), (.360, .310, .235)).scale(r * .4 + .8).scale(f * .5 + .75); return t.pbr(c, .8, normal=t.bump(f + n * .5, .02, .8), spec=.3)
def membrane(t):
    """White roof fabric. The sun shines through it, and the seams are double and darker."""
    u, v, _ = t.uv().xyz(); P = t.pos(); n = t.noise(P, .9, 5, .65); s = (u.frac() - .5).abs().step(.468, .490).max((v.frac() - .5).abs().step(.470, .488) * .55); c = t.mix(n.step(.35, .75) * .2, (.92, .89, .82), (.86, .81, .72)).scale(1 - s * .30); c = t.mix(v.step(.93, .97, 1, 0), c, (.86, .30, .085)); c = t.mix((v - 1.18).abs().step(.05, .08, 1, 0) * .85, c, (.90, .50, .10)); return t.mixs(.30, t.pbr(c, .55, spec=.35, normal=t.bump(s + n * .15, .02, .5)), t.node('BsdfTranslucent', Color=c.vmul((1.08, 1.0, .86))))
def pavilion(m, K, c, r, site, rn, N=12):
    """Open round pavilion: timber ribs that rise from a stone base and carry a roof of light fabric."""
    c = np.asarray(c, float); st, dk = material('RimStone', None), material('RimDeck', None); mb = material('Membrane', membrane); f = lambda a, q, z: np.stack([c[0] + np.cos(a) * q, c[1] + np.sin(a) * q, c[2] + np.broadcast_to(z, np.broadcast(np.asarray(a), np.asarray(q)).shape)], -1); pr = cat([(1.12, .515), (1.045, .64), (.86, .775), (.56, .885), (.26, .945), (.115, .965)], 15)
    m.revolve([(r * 1.10, -.6), (r * 1.10, .17), (r * 1.03, .175), (r * 1.03, .335), (r * .965, .34), (r * .965, .50), (r * .90, .505)], st, tuple(c), 64, smooth=False); e = np.linspace(0, 2 * pi, 65); q = np.linspace(0, r * .90, 9); m.grid(f(e[:, None], q[None], .507), dk, uv=np.stack(np.broadcast_arrays(e[:, None] * 0 + np.cos(e)[:, None] * q[None], np.sin(e)[:, None] * q[None]), -1), smooth=False)
    k = 8; a = np.linspace(0, 2 * pi, N * k + 1); w = np.abs(np.sin(a * N / 2)); s = np.linspace(0, 1, 15); q = pr[:, 0][None] * r * (1 - .055 * w[:, None] * (1 - s[None])**3); z = pr[:, 1][None] * r + w[:, None]**1.5 * (.030 * r * (1 - s[None])**4 - .020 * r * np.sin(pi * np.minimum(s * 1.15, 1))[None]); m.grid(f(a[:, None], q, z), mb, uv=np.stack(np.broadcast_arrays((a * N / (2 * pi) + .5)[:, None], (s * 5)[None]), -1)); m.tube(f(a[:-1], q[:-1, 0], z[:-1, 0]), .035, K.k['gd'], 6, closed=True)
    for i in range(N):      # ribs: up from the base, outward, then under the roof to the ring at the top
        b = 2 * pi * i / N; h = np.concatenate([cat([(.93, .055), (1.005, .22), (1.055, .40), (1.075, .505)], 9)[:-1], pr[1:] + (-.022, -.020)]); P = f(np.full(len(h), b), h[:, 0] * r, h[:, 1] * r); rad = np.array([cos(b), sin(b), 0]); sc = np.interp(np.linspace(0, 1, len(h)), [0, .3, 1], [1.25, 1.0, .45]); m.sweep(P, RR(.055 + .006 * r, .10 + .012 * r, .02), K.wd, scale=np.stack([sc, sc], 1), up=np.cross([-sin(b), cos(b), 0], np.gradient(P, axis=0)) * -1); m.box(tuple(f(np.array(b), np.array(r * .93), .60)), (.40, .40, .26), K.mt, (0, 0, b), .03)
    m.revolve([(r * .125, r * .945), (r * .135, r * .97), (r * .115, r * .985), (r * .10, r * .965)], K.wd, tuple(c), 32); m.revolve([(r * .112, r * .975), (r * .06, r * .998), (0, r * 1.006)], K.k['gl'], tuple(c), 24); m.revolve([(r * .72, r * .80), (r * .715, r * .797)], K.lt, tuple(c), 48)
    b = np.linspace(.6, .6 + 3.5, 40); P = f(b, r * .74, .93); m.sweep(P, RR(.24, .045, .015), K.wd); m.sweep(f(b, r * .74 + .30, 1.27), RR(.035, .22, .015), K.wd); [m.box(tuple(f(np.array(v), np.array(r * .74), .70)), (.34, .06, .42), K.mt, (0, 0, v)) for v in b[1::5]]
    for v in np.linspace(.75, 3.95, 11): i = rn.choice((0, 1, 2, 3, 4, 5)); h = np.linspace(-1, 1, 7); U, V_ = np.meshgrid(h, h, indexing='ij'); t_ = np.maximum((1 - U**4) * (1 - V_**4), 0)**.5 * .07; o = np.stack([U * .20, V_ * .18, 0 * U], -1); cs, sn = cos(v + pi / 2), sin(v + pi / 2); g0 = f(np.array(v), np.array(r * .74 + .17), 1.18); [m.grid(np.stack([g0[0] + o[..., 0] * cs + (sg * t_ + o[..., 1] * .35) * cos(v), g0[1] + o[..., 0] * sn + (sg * t_ + o[..., 1] * .35) * sin(v), g0[2] + o[..., 1]], -1), K.cl[i], flip=sg > 0) for sg in (1, -1)]
    for v, q in ((4.6, .45), (5.4, .5), (.2, .42), (2.4, .28)):
        g0 = f(np.array(v), np.array(r * q), .507); m.revolve([(.24, 0), (.24, .03), (.035, .05), (.035, .70), (.42, .72), (.42, .755), (0, .757)], K.wd, tuple(g0), 24)
        for j in range(3): u = j * 2.09 + v; h = g0 + np.array([cos(u), sin(u), 0]) * .72; m.revolve([(.17, 0), (.13, .22), (.17, .43), (.18, .46), (0, .47)], K.wk if j % 2 else K.cl[rn.choice((0, 1, 2, 4))], tuple(h), 16)
    for i in range(N // 2): v = 2 * pi * (i + .25) / (N // 2); g0 = f(np.array(v), np.array(r * .58), r * (.60 + .05 * (i % 3))); m.tube([g0 + (0, 0, .2), (g0[0], g0[1], c[2] + r * .845)], .010, K.mt, 4); m.revolve([(.02, -.24), (.17, -.16), (.23, 0), (.17, .16), (.02, .24)], K.lt, tuple(g0), 14)
    if site:
        for i in range(5): v = 4.25 + i * .5 + rn.uniform(-.1, .1); g0 = f(np.array(v), np.array(r * .83), .507); m.revolve([(.20, 0), (.27, .42), (.30, .46), (.25, .46), (.23, .38), (0, .38)], st, tuple(g0), 18); site.add(rn.choice(('bush_coral', 'bush_magenta', 'bush_white', 'lavender', 'fern')), g0 + (0, 0, .38), rn.uniform(.55, .8))
def pavilion_far(m, K, c, r, N=12):
    """The same pavilion with few faces, for those that stay more than 150 m away."""
    c = np.asarray(c, float); st, dk = material('RimStone', None), material('RimDeck', None); mb = material('Membrane', membrane); f = lambda a, q, z: np.stack([c[0] + np.cos(a) * q, c[1] + np.sin(a) * q, c[2] + np.broadcast_to(z, np.broadcast(np.asarray(a), np.asarray(q)).shape)], -1); pr = np.array([(1.12, .515), (1.045, .64), (.86, .775), (.56, .885), (.26, .945), (0, .975)])
    m.revolve([(r * 1.10, -.6), (r * 1.10, .17), (r * 1.0, .335), (r * .965, .50), (0, .505)], st, tuple(c), 24, smooth=False); a = np.linspace(0, 2 * pi, N * 2 + 1); w = np.abs(np.sin(a * N / 2)); s = np.linspace(0, 1, 6); m.grid(f(a[:, None], pr[:, 0][None] * r * (1 - .05 * w[:, None] * (1 - s[None])**3), pr[:, 1][None] * r + w[:, None] * .03 * r * (1 - s[None])**4), mb, uv=np.stack(np.broadcast_arrays((a * N / (2 * pi) + .5)[:, None], (s * 5)[None]), -1)); m.revolve([(r * .72, r * .80), (r * .70, r * .79)], K.lt, tuple(c), 24)
    for i in range(N): b = 2 * pi * i / N; m.tube(f(np.full(4, b), np.array([.93, 1.03, 1.075, 1.02]) * r, np.array([.055, .25, .505, .655]) * r), .05 * r, K.wd, 4)
def plankm(t):
    """Boards across the walk, each with its own tone, worn silver in the middle."""
    u, v, _ = t.uv().xyz(); q = u / .145; i = q.floor(); r = t.white(t.vec(i, 1, 2)); e = ((q.frac() - .5).abs() * -1 + .5).step(.02, .08); g = t.noise(t.vec(i * 7, v * 1.4, u * 20), 2.2, 5, .7); wn = t.noise(t.pos(), .5, 5, .65).step(.40, .75); c = t.mix(g, (.115, .062, .030), (.335, .205, .110)).scale((r - .5) * .75 + 1); c = t.mix(wn * .30, c, t.vec(.34, .30, .25).scale(g * .6 + .7)); return t.pbr(c.scale(e * .88 + .12), .55 + g * .2, normal=t.bump(e + g * .25, .010, .8), spec=.4)
def boardwalk(C, K, site, gg, xc, zc, sh, rn):
    """Raised timber walk on the far bank with kerbs, posts, a handrail, low lamps, benches and flower boxes."""
    m = Mesh(); mt = material('Boardwalk', plankm); P = lambda o, h, s=slice(None): at(gg[s], xc[s] + o, zc[s] - L.RING_Z + h); m.grid(np.stack([P(o, 0) for o in (-1.25, 1.25)], 1), mt, smooth=False)
    for sg in (-1, 1): m.grid(np.stack([P(sg * o, h) for o, h in ((1.13, 0), (1.13, .06), (1.26, .06), (1.26, -.26), (1.20, -.26), (1.20, -.45))], 1), K.wd, smooth=False, flip=sg > 0)
    m.tube(P(1.18, 1.02), .036, K.wd, 8); m.tube(P(1.18, .66), .013, K.mt, 4); m.tube(P(1.18, .34), .013, K.mt, 4); m.grid(np.stack([P(-1.265, -.03), P(-1.265, -.055)], 1), K.lt, smooth=False)
    for i in range(len(gg)):
        q = P(1.18, 0, i); m.box(tuple(q + (0, 0, .48)), (.075, .05, 1.0), K.wd, (0, 0, gg[i]))
        if i % 3 == 0: [m.tube([at(gg[i], xc[i] + o, float(sh.z(gg[i], xc[i] + o)) - .3), P(o, -.2, i)], .085, K.po, 8) for o in (-1.02, 1.02)]
        if i % 4 == 1: q = P(-1.02, 0, i); m.tube([q, q + (0, 0, .62)], .042, K.mt, 8); m.revolve([(.044, .48), (.044, .58)], K.lt, tuple(q), 8)
        if i % 14 == 5 and i + 1 < len(gg):       # bench
            for j in range(4): m.box(tuple(P(.62 + .10 * j, .44, i)), (.085, 1.7, .035), K.wd, (0, 0, gg[i]))
            [m.box(tuple(P(1.06, .60 + .13 * j, i)), (.03, 1.7, .09), K.wd, (0, 0, gg[i])) for j in range(2)]; [m.box(tuple(at(gg[i] + v / L.RING_R, xc[i] + .80, zc[i] - L.RING_Z + .21)), (.42, .05, .42), K.mt, (0, 0, gg[i])) for v in (-.65, .65)]
        if i % 14 == 12: q = P(.86, .0, i); m.box(tuple(q + (0, 0, .24)), (.46, 1.6, .48), material('RimStone', None), (0, 0, gg[i]), .02); [site.add(rn.choice(('bush_coral', 'bush_magenta', 'lavender', 'bush_white')), at(gg[i] + v / L.RING_R, xc[i] + .86, zc[i] - L.RING_Z + .42), rn.uniform(.5, .75)) for v in np.linspace(-.6, .6, 5)] if site else None
    m.make('boardwalk', C)
def hedge(site, sh, rn):
    """Shrubs in front of the outer wall."""
    for a in np.arange(radians(-80), radians(-41), 1.25 / L.RING_R): x = 26.7 + rn.uniform(-.35, .2); site.add(rn.choice(('bush', 'bush', 'bush', 'bush_white', 'bush_magenta', 'bush_coral')), at(a, x, float(sh.z(a, x)) - .05), rn.uniform(1.0, 1.7))
def things(sh, C, k, rn, stone, site, deckpt, plan=False):
    """Set everything down. Angles in degrees, distance from the water line in metres. The people of the garden stand between these places. With plan=True only the places are found, for the grass."""
    PLACED.clear(); K = Kit(k); m = Mesh(); X = lambda g, d, sg=-1: float(sh.spots(np.array([radians(g)]), np.array([d]), sg)[0]); put_ = lambda q, g, d, h=0, mode='stand', name='', sg=-1: set_down(m, q, sh, radians(g), X(g, d, sg), h, mode, name)
    def camp(g, d, A, B, h, sg=-1, beds=2, tw=1):       # a parasol with loungers
        x = X(g, d, sg); a = radians(g); set_down(m, parasol(K, A, B, rn.uniform(1.25, 1.5), rn.uniform(2.05, 2.3), (rn.uniform(-.12, .12), rn.uniform(-.1, .1))), sh, a, x, rn.uniform(0, 6), 'stand', 'parasol')
        for i in range(beds): o = (i * 2 - 1) * .78 if beds > 1 else .78; u, v = o * -sin(h) + .25 * cos(h), o * cos(h) + .25 * sin(h); set_down(m, lounger(K, 3 if A != 3 else 2, tw + i if rn.random() < .75 else None, rn.uniform(.45, .85)), sh, a + u / (L.RING_R + x), x - v, h + rn.uniform(-.08, .08), 'lie', 'lounger')
    camp(-50.65, 2.5, 0, 3, 1.2); camp(-56.05, 2.6, 1, 3, 1.0, tw=0); camp(-59.6, 2.1, 2, 3, 1.25, beds=1); camp(-63.6, 1.7, 0, 3, 1.1); camp(-64.22, 2.4, 1, 1, 1.0, beds=1, tw=2); camp(-73.0, 1.6, 4, 3, 1.1); camp(-75.6, 2.2, 2, 3, 1.0); camp(-54.6, 1.9, 2, 3, -1.2, 1, 2, 2); camp(-61.7, 1.8, 0, 3, -1.1, 1, 1)
    for g, d, h, i, sg in ((-49.35, 1.9, .5, 1, -1), (-51.40, 1.2, 1.4, 2, -1), (-53.35, 1.9, .9, 0, -1), (-57.1, 1.8, 1.3, 3, -1), (-60.95, 1.6, .7, 4, -1), (-61.95, 1.4, 1.5, 1, -1), (-65.6, 1.3, .3, 0, -1), (-73.4, 1.5, 1.2, 2, -1), (-52.5, 1.7, -1, 4, 1), (-58.9, 1.5, -.8, 0, 1)): put_(towel(K, i, rn), g, d, h, 'drape', 'towel', sg); put_(bag(K, rn.choice((0, 1, 2, 4))), g + .13, d + .5, rn.uniform(0, 6), 'stand', 'bag', sg) if i % 2 else None
    [put_(picnic(K, rn), g, d, h, 'drape', 'picnic') for (g, d), h in zip(RUG, (.4, 1.0))]; put_(ballm(K, 0, 5), -49.75, .9, 0, 'stand', 'ball'); put_(ballm(K, 1, 2), -63.0, .3, 0, 'stand', 'ball'); put_(castle(K), -49.95, .35, 1, 'lie', 'castle'); put_(castle(K), -65.1, .2, 2, 'lie', 'castle')
    for g, d, h, i, j, sg in ((-52.95, .3, 1.15, 2, 1, -1), (-53.13, .4, 1.22, 0, 5, -1), (-61.35, .4, 1.3, 1, 2, -1), (-71.6, .3, 1.2, 0, 1, -1), (-57.1, .3, -1.2, 5, 0, 1)): put_(board(K, i, j), g, d, h, 'lie', 'board', sg)
    for g, d, h, i, sg in ((-62.25, .1, 1.05, 1, -1), (-57.65, .1, 1.3, 0, -1), (-58.95, .1, 1.36, 2, -1), (-54.0, .1, -1.1, 0, 1)): put_(kayak(K, i), g, d, h, 'lie', 'kayak', sg)
    for g, sg in ((-58.45, -1), (-53.25, 1), (-65.5, 1), (-74.02, -1)): a = radians(g); set_down(m, jetty(K, sh, a, sg), sh, a, X(g, 1.6, sg), -pi / 2 if sg > 0 else pi / 2, 'stand', 'jetty')
    for a_, x_ in walkways(sh):
        for a, x in zip(a_, x_): set_down(m, stones(K, material('Flagstone', flagm), rn), sh, a + rn.uniform(-.17, .17) / L.RING_R, x + rn.uniform(-.17, .17), rn.uniform(0, 6.28), 'lie', 'step')
    if plan: return blocked()
    m.make('beach_things', C); pm = Mesh()
    for g, xx, r_ in ((-31, 17, 6), (-47, 19, 7), (-22, 15, 5), (-68, 12, 8), (-96, 0, 9), (30, 10, 7), (62, -8, 8), (120, 5, 9), (170, 4, 9), (-140, 3, 9)): p, _ = deckpt(g, xx); c = (p[0], p[1], p[2] - .3); pavilion(pm, K, c, r_, site, rn) if g == -68 else pavilion_far(pm, K, c, r_)      # only one of them comes near the camera
    pm.make('pavilions', C); hedge(site, sh, rn); print('INFO beach things', len(PLACED), 'faces', sum(len(q) for q in m.tot), flush=True); return K
