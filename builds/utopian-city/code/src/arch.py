"""Architecture kit: floors, glass, white shells, garden terraces and complete towers, for both standing and hanging buildings."""
from core import *
import mats as M
class Site:
    """Collects plant positions while buildings are made, then scatters each kind in one go."""
    def __init__(s): s.p = {}
    def add(s, kind, pos, scale=1.0, rot=None): s.p.setdefault(kind, []).append((*pos, scale, random.uniform(0, 6.28) if rot is None else rot))
    def flush(s, col, lib_, name, far=False, bake_=None):
        if bake_:       # 'far' or 'low': merge everything into one mesh
            g = []
            for k, a in s.p.items(): a = np.array(a); g.append((lib_[k + '_' + bake_ if k + '_' + bake_ in lib_ else k + '_far' if k + '_far' in lib_ else k], a[:, :3], a[:, 3], a[:, 4]))
            bake(name + '_plants', g, col, len(g)); return
        for k, a in s.p.items():
            a = np.array(a); n = k + '_far' if far and k + '_far' in lib_ else k; scatter(f'{name}_{k}', a[:, :3], lib_[n], a[:, 3], a[:, 4], col=col, seed=len(a))
def mset(near=False):
    if near: return dict(mset(), wh=M.near_white(), st=M.near_stone())        # for the promenade, the canal and the terrace
    return dict(st=M.stone(), wh=M.plaster(), gl=M.curtain('SkinClear', bay=1.5, fh=4.0, span=.62, rooms=4, refl=.36, tint=(.76, .90, .98), frame=(.50, .49, .47), fmet=.35, lit=.50, power=2.3), gl2=M.curtain('SkinBlue', bay=1.5, fh=4.0, span=.85, rooms=4, refl=.48, tint=(.56, .77, .94), lit=.40), gd=M.gold(), lt=M.glow(), cg=M.glass(), mt=M.metal('Mullion', '6f7377', .38), rp=M.metal('RailPost', 'b8bbbc', .36), lawn=M.lawn(), wd=M.wood())
def ring_xy(r, n, e=1.0, rot=0.0, lobes=0, amp=0.0, ph=0.0, sq=2.0):
    """Closed outline: ellipse e, optional lobes, sq>2 gives rounded boxes."""
    a = np.linspace(0, 2 * pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); k = (np.abs(c)**sq + np.abs(s)**sq)**(-1 / sq); k = k * (1 + amp * np.cos(lobes * a + ph)); x, y = r * k * c, r * k * s * e
    return np.stack([x * cos(rot) - y * sin(rot), x * sin(rot) + y * cos(rot)], 1)
def walls(m, O, z, mat, bay=3.0, skip=None):
    """Glass skin through outlines O[k] at heights z[k]. u is in metres along a constant grid so windows line up vertically."""
    O = np.asarray(O); n = O.shape[1]; mid = O[len(O) // 2]; per = np.linalg.norm(np.roll(mid, -1, 0) - mid, axis=1); per = max(1, round(per.sum() / bay)) * bay * np.r_[0, np.cumsum(per)] / per.sum()
    P = np.concatenate([O, O[:, :1]], 1); P = np.stack([P[..., 0], P[..., 1], np.broadcast_to(np.asarray(z)[:, None], P.shape[:2])], -1); uv = np.stack([np.broadcast_to(per, P.shape[:2]), np.broadcast_to(np.asarray(z)[:, None], P.shape[:2])], -1)
    if skip is None: m.grid(P.transpose(1, 0, 2), mat, uv=uv.transpose(1, 0, 2))
    else:
        i, j = np.meshgrid(np.arange(len(z) - 1), np.arange(n), indexing='ij'); keep = ~skip(P[:-1, :-1] + 0, i, j); q = (i * (n + 1) + j)[keep]; m.raw(P.reshape(-1, 3), np.stack([q, q + 1, q + n + 2, q + n + 1], 1), mat, uv.reshape(-1, 2))
def fins(m, O, z, mat, bay=3.0, out=.30, wd=.09, skip=None, every=1):
    """Slim metal fins between the windows. They follow the outline, so they give every facade real depth and fine shadow lines."""
    O = np.asarray(O, float); Z, n = O.shape[:2]; mid = O[Z // 2]; per = np.linalg.norm(np.roll(mid, -1, 0) - mid, axis=1); s = np.r_[0, np.cumsum(per)] / per.sum(); K = max(3, round(per.sum() / bay)); f = np.interp(np.arange(0, K, every) / K, s, np.arange(n + 1)); i = np.floor(f).astype(int) % n; q = (f - np.floor(f))[None, :, None]
    P = O[:, i] * (1 - q) + O[:, (i + 1) % n] * q; t = O[:, (i + 1) % n] - O[:, i]; t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-9; d = np.stack([t[..., 1], -t[..., 0]], -1); zz = np.broadcast_to(np.asarray(z, float)[:, None], P.shape[:2]); pr = ((-wd / 2, -.02), (-wd / 2, out), (wd / 2, out), (wd / 2, -.02))
    V_ = np.stack([np.concatenate([P + t * a + d * b, zz[..., None]], -1) for a, b in pr], 2); k = len(f); a, b, c = np.meshgrid(np.arange(Z - 1), np.arange(k), np.arange(3), indexing='ij'); a, b, c = a.ravel(), b.ravel(), c.ravel()
    if skip is not None: keep = ~skip(V_[:-1, :, 0].copy(), *np.meshgrid(np.arange(Z - 1), np.arange(k), indexing='ij'))[a, b]; a, b, c = a[keep], b[keep], c[keep]
    e = (a * k + b) * 4 + c; g = e + 4 * k; m.raw(V_.reshape(-1, 3), np.stack([e, g, g + 1, e + 1], 1), mat, None, False)
def balustrade(m, O, z, out, k, h=1.05):
    """Glass rail with a thin metal handrail along a projecting floor."""
    c = O.mean(0); d = O - c; d /= np.linalg.norm(d, axis=1)[:, None]; E = O + d * (out - .10); a = lambda o, zz: np.c_[E + d * o, np.full(len(E), zz)]
    m.grid(np.stack([a(0, z + .04), a(0, z + h - .04)], 1), k['cg'], cu=True, smooth=False); m.grid(np.stack([a(-.03, z + h - .04), a(.03, z + h - .04), a(.03, z + h + .02), a(-.03, z + h + .02)], 1), k['mt'], cu=True, cv=True, smooth=False)
def roof_plant(m, k, r, z, rn, e=1.0, cx=0.0):
    """What real roofs carry: a parapet, lift housing, cooling units, pipes, a cleaning crane and a mast."""
    m.revolve([(r * .97, z), (r * .97, z + 1.1), (r * .92, z + 1.1), (r * .92, z + .1)], k['wh'], (cx, 0, 0), 48, sy=e, smooth=False); s = min(r, 16); m.box((cx + s * .12, 0, z + 1.9), (s * .55, s * .38 * e, 3.6), k['wh']); m.box((cx + s * .12, 0, z + 3.8), (s * .62, s * .44 * e, .22), k['mt'])
    for i in range(int(s * .7)): a, q = rn.uniform(0, 6.28), rn.uniform(.45, .78) * s; m.box((cx + q * cos(a), q * sin(a) * e, z + .75), (rn.uniform(1.0, 2.4), rn.uniform(.9, 1.6), rn.uniform(.8, 1.5)), k['mt'], (0, 0, round(a * 2) * .785))
    m.tube([(cx - s * .5, 0, z + 1.0), (cx - s * .5, 0, z + 3.4), (cx - s * 1.15, 0, z + 4.1)], .16, k['mt'], 6); m.tube([(cx + s * .12, 0, z + 3.8), (cx + s * .12, 0, z + 3.8 + s * .55)], (.12, .04), k['mt'], 6)
def lip(m, O, z, out, th, mat, inn=.6, glow=None):
    """Projecting floor edge around an outline."""
    c = O.mean(0); d = O - c; d /= np.linalg.norm(d, axis=1)[:, None]; pr = [(-inn, 0), (out - .12, 0), (out, .10), (out, th - .06), (out - .10, th), (-inn, th)]
    P = np.stack([np.c_[O + d * o, np.full(len(O), z + h)] for o, h in pr], 1); m.grid(P, mat, cu=True, smooth=False)
    if glow: P = np.stack([np.c_[O + d * o, np.full(len(O), z + h)] for o, h in ((out - .5, -.02), (out - .32, -.02))], 1); m.grid(P, glow, cu=True, flip=True)
def shell(m, r, zz, ac, ah, off, th, mat, gd=None, n=14, e=1.0, rot=0.0, cx=0, cy=0):
    """Swooping white leaf wrapped round a building. ac and ah give its centre angle and half width along the height."""
    P = []
    for z in zz:
        c, h = ac(z), max(ah(z), .004); a = np.linspace(c - h, c + h, n); R = r(z) + off; q = [((R + th) * np.cos(a), (R + th) * np.sin(a)), (R * np.cos(a[::-1]), R * np.sin(a[::-1]))]; x = np.r_[q[0][0], q[1][0]]; y = np.r_[q[0][1], q[1][1]] * e
        P.append(np.stack([x * cos(rot) - y * sin(rot) + cx, x * sin(rot) + y * cos(rot) + cy, np.full(2 * n, z)], 1))
    P = np.array(P); m.grid(P, mat, cv=True, smooth=True, flip=True); m.ngon(P[0], mat, up=False); m.ngon(P[-1], mat)
    if gd: m.tube(P[:, 0], .10, gd, 5); m.tube(P[:, n - 1], .10, gd, 5)
def terrace(m, site, O, z, w, k, seed=0, planter=1.1, trees=None, flow=.42, dens=1.0):
    """Garden balcony: slab, planter wall, glass rail, plants and hanging vines."""
    rn = random.Random(seed); c = O.mean(0); d = O - c; d /= np.linalg.norm(d, axis=1)[:, None]; lip(m, O, z - .5, w, .55, k['wh'], glow=k['lt'])
    for a, h0, h1, mt in ((w - .16, .05, .75, 'st'), (w - planter, .05, .7, 'st')): m.grid(np.stack([np.c_[O + d * a, np.full(len(O), z + h)] for h in (h0, h1)] + [np.c_[O + d * (a + .14), np.full(len(O), z + h)] for h in (h1, h0)], 1), k[mt], cu=True, smooth=False)
    m.grid(np.stack([np.c_[O + d * a, np.full(len(O), z + .62)] for a in (w - planter, w - .1)], 1), k['lawn'], cu=True)
    E = O + d * (w - planter * .5); L_ = np.linalg.norm(np.roll(E, -1, 0) - E, axis=1); per = L_.sum(); nn = int(per / 1.25 * dens); s = np.r_[0, np.cumsum(L_)]; E2 = np.concatenate([E, E[:1]]); d2 = np.concatenate([d, d[:1]])
    for i in range(nn):
        q = (i + rn.random() * .7) * per / nn; x, y = np.interp(q, s, E2[:, 0]), np.interp(q, s, E2[:, 1]); dx, dy = np.interp(q, s, d2[:, 0]), np.interp(q, s, d2[:, 1]); r = rn.random()
        site.add(rn.choice(('bush_magenta', 'bush_coral', 'bush_purple', 'bush_white', 'bush_gold')) if r < flow else 'bush', (x, y, z + .55), rn.uniform(1.0, 1.9))
        if rn.random() < .80: site.add('vine_flower' if rn.random() < .34 else 'vine', (x + dx * planter * .52, y + dy * planter * .52, z + .7), rn.uniform(1.1, 2.3), atan2(dy, dx) - pi / 2)
    if trees:
        for i in range(max(1, int(per / trees[1]))):
            q = (i + rn.random() * .5) * per / max(1, int(per / trees[1])); x, y = np.interp(q, s, E2[:, 0]), np.interp(q, s, E2[:, 1]); site.add(rn.choice(trees[0]), (x, y, z + .5), rn.uniform(.62, .98) * trees[2])
def lamp(k):
    """Slim tapered mast on a bolted foot, with a service door, a bronze collar and a ring head: a white shell with the light inside it, on two fine arms."""
    c = hidden('lamp'); m = Mesh(); p = bez((0, 0, .1), (0, 0, 3.4), (.0, .0, 4.4), (.55, 0, 5.0), n=22); m.tube(p, np.linspace(.082, .034, 22), k['wh'], 12)
    m.revolve([(0, .03), (.21, .03), (.225, .018), (.225, 0)], k['mt'], n=20); m.revolve([(.16, .03), (.16, .05), (.115, .10), (.092, .24), (.086, .26)], k['wh'], n=20); [m.revolve([(0, .062), (.017, .058), (.017, .03)], k['mt'], (.186 * cos(q), .186 * sin(q), 0), 6) for q in np.arange(4) * pi / 2 + pi / 4]
    m.box((-.079, 0, .78), (.012, .078, .40), k['wh']); m.box((-.0805, 0, .78), (.006, .092, .414), k['mt']); m.revolve([(.0785, 2.30), (.085, 2.31), (.085, 2.39), (.0775, 2.40)], k['gd'], n=16)
    a = np.linspace(0, 2 * pi, 40, endpoint=False); ring = lambda r, z: np.stack([.55 + np.cos(a) * r, np.sin(a) * r, 0 * a + z], 1); m.grid(np.stack([ring(r, z) for r, z in ((.385, 4.965), (.395, 5.045), (.42, 5.062), (.445, 5.045), (.455, 4.965))], 1), k['wh'], cu=True, flip=True); m.grid(np.stack([ring(.385, 4.968), ring(.42, 4.952), ring(.455, 4.968)], 1), k['lt'], cu=True)
    m.revolve([(0, 5.075), (.045, 5.06), (.05, 4.99), (.035, 4.955), (0, 4.95)], k['gd'], (.55, 0, 0), 14); [m.tube([(.55 - .39 * x_, -.39 * y_, 5.0), (.55 + .39 * x_, .39 * y_, 5.0)], .009, k['gd'], 5) for x_, y_ in ((1, 0), (0, 1))]; m.make('lamp', c); return c
def rail(m, k, p, h=1.05, step=2.4, top=.038):
    """Balustrade as it is built: flat panes of glass that stop short of the posts and hang in small clamps, posts of two flat bars on a foot plate,
    a round bronze handrail on pins with a sleeve at every post, a light line at the foot."""
    p = np.asarray(p, float); m.tube(p + (0, 0, h), top, k['gd'], 12 if top > .05 else 10); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; T_ = np.gradient(p, axis=0)
    Q = np.linspace(0, L_[-1], max(1, round(L_[-1] / step)) + 1); ring_ = np.linalg.norm(p[0] - p[-1]) < .01      # equal bays, one post at each end
    C_ = np.stack([np.interp(Q, L_, p[:, i]) for i in range(3)], 1); n_ = max(1, round(step / 2.4)); z0, z1 = np.array([0, 0, .10]), np.array([0, 0, h - .09])
    for a, b in zip(C_[:-1], C_[1:]):
        t = (b - a) / np.linalg.norm(b - a); a, b = a + t * .045, b - t * .045; u0, u1 = .0085, 2.4 * n_ - .0085; m.raw([a + z0, b + z0, b + z1, a + z1], [(0, 1, 2, 3)], k['cg'], [(u0, 0), (u1, 0), (u1, h - .19), (u0, h - .19)], False)
        w = np.array([-t[1], t[0], 0]) * .006; m.raw([a + z1 - w, b + z1 - w, b + z1 + w, a + z1 + w], [(0, 1, 2, 3)], k['cg'], [(.0105, 0)] * 4, False)
    for q, c in list(zip(Q, C_))[:-1 if ring_ else None]:
        t = np.array([np.interp(q, L_, T_[:, i]) for i in range(2)]); an = atan2(t[1], t[0]); f = np.array([cos(an), sin(an), 0]); bar = lambda z, size, d=0.0: m.box(tuple(c + f * d + (0, 0, z)), size, k.get('rp', k['mt']), (0, 0, an))
        for sg in (-1, 1): bar((h - .07) / 2, (.012, .062, h - .07), sg * .017)
        bar(.006, (.13, .13, .012)); [bar(zz, (.125, .030, .045)) for zz in (.21, h - .22)]; m.tube([tuple(c + (0, 0, h - .10)), tuple(c + (0, 0, h - top * .6))], .011, k['mt'], 6); m.tube([tuple(c - f * .035 + (0, 0, h)), tuple(c + f * .035 + (0, 0, h))], top * 1.07, k['gd'], 12 if top > .05 else 10)
    m.tube(p + (0, 0, .05), .02 if top > .05 else .03, k['lt'], 6 if top > .05 else 4)
FLOWERS = ('bush', 'bush_magenta', 'bush_coral', 'bush_purple', 'bush_white', 'bush_gold')
def planter(m, k, site, x0, x1, y0, y1, z, h=.55, kinds=FLOWERS, dens=.9, sc=(.7, 1.15), lav=.35):
    """Planted bed of cast stone: round corners, a rounded coping, a recessed foot with a light line in the shadow gap."""
    r = min(.22, (x1 - x0) * .2, (y1 - y0) * .2); P = np.concatenate([np.c_[cx + r * np.cos(a), cy + r * np.sin(a)] for cx, cy, a in ((x1 - r, y1 - r, np.linspace(0, pi / 2, 5)), (x0 + r, y1 - r, np.linspace(pi / 2, pi, 5)), (x0 + r, y0 + r, np.linspace(pi, 1.5 * pi, 5)), (x1 - r, y0 + r, np.linspace(1.5 * pi, 2 * pi, 5)))]); N = np.concatenate([np.c_[np.cos(a), np.sin(a)] for a in (np.linspace(0, pi / 2, 5), np.linspace(pi / 2, pi, 5), np.linspace(pi, 1.5 * pi, 5), np.linspace(1.5 * pi, 2 * pi, 5))])
    q = lambda e, zz: np.c_[P + N * e, np.full(20, zz)]; H_ = z + h; m.grid(np.stack([q(-.07, z), q(-.07, z + .075)], 1), k['wh'], cu=True, smooth=False); m.grid(np.stack([q(-.07, z + .075), q(0, z + .075)], 1), k['wh'], cu=True, smooth=False); m.grid(np.stack([q(0, z + .075), q(0, H_ - .085)], 1), k['wh'], cu=True, smooth=False)
    m.grid(np.stack([q(0, H_ - .085), q(.022, H_ - .080)], 1), k['wh'], cu=True, smooth=False); m.grid(np.stack([q(.022, H_ - .080), q(.026, H_ - .055), q(.026, H_ - .024), q(.017, H_ - .007), q(0, H_), q(-.14, H_), q(-.158, H_ - .006), q(-.166, H_ - .022), q(-.166, H_ - .12)], 1), k['wh'], cu=True); m.ngon(q(-.16, H_ - .12), k['lawn']); m.tube(q(-.045, z + .045), .016, k['lt'], 4, closed=True)
    for i in range(int((x1 - x0) * (y1 - y0) * dens)): r = random.random(); site.add('lavender' if r < lav else 'grass' if r < lav + .12 else random.choice(kinds), (random.uniform(x0 + .3, x1 - .3), random.uniform(y0 + .3, y1 - .3), z + h - .1), random.uniform(*sc))
def petals(name, col, box, n, mat, drift, seed=0, size=.035, t0=0):
    """Loose petals carried by the wind. Three groups drift and turn at their own pace."""
    import look; U_, V_ = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(0, 1, 6), indexing='ij'); W_ = np.interp(V_, [0, .2, .5, .72, .9, 1], [.14, .52, .92, 1, .86, .60]); mat = D.materials.get('PetalM', mat) if mat.name == 'Magenta' else mat      # every petal is a small cupped blade with a notch at the tip
    r = np.random.default_rng(seed); f = np.arange(0, L.NF, 6)
    cam = np.load(WORK / 'cam.npy')[f * 4, :3]; t = f / L.FPS
    for g in range(3):
        m = Mesh(); P = r.uniform(box[0], box[1], (n // 3, 3)) - np.mean(box, 0); w = np.stack([np.sin(t * (.9 + .2 * g) + g), np.cos(t * .7 + g * 2), np.sin(t * 1.3 + g)], 1) * .35; at = np.mean(box, 0) + np.array(drift) * (1 + .25 * g) * (t - t0)[:, None] + w - cam; P = P[np.linalg.norm(P[:, None] + at[None], axis=2).min(1) > 2.6]; a = r.normal(0, 1, (len(P), 3)); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, r.normal(0, 1, (len(P), 3))); b /= np.linalg.norm(b, axis=1)[:, None]; s = size * r.uniform(.6, 1.3, len(P))[:, None]; c = np.cross(a, b) * s * .35
        r2 = np.random.default_rng(seed * 7 + g); cu_, cw_ = r2.uniform(.10, .55, (len(P), 1, 1)), r2.uniform(-.5, .5, (len(P), 1, 1)); rw = (np.arange(5)[:, None] * 6 + np.arange(5)).ravel()[:20]
        across, along = W_ * U_ * .62 + .05 * np.sin(U_ * 4 + V_ * 5), V_ * 2 - 1 - .26 * U_**2 * V_**2 - .11 * (1 - np.abs(U_))**2 * (V_ > .99); up_ = cu_ * U_**2 * W_ + .35 * (V_ - .45)**2 + cw_ * U_ * (V_ - .4) * .6; e3 = lambda q_: q_[:, None, None]
        m.raw((e3(P) + e3(a) * (e3(s) * along[None, ..., None]) + e3(b) * (e3(s) * across[None, ..., None]) + e3(np.cross(a, b)) * (e3(s) * up_[..., None])).reshape(-1, 3), (np.arange(len(P))[:, None, None] * 30 + np.stack([rw, rw + 6, rw + 7, rw + 1], 1)[None]).reshape(-1, 4), mat, np.stack([r2.integers(0, 900, len(P))[:, None, None] + U_ * .49 + .5, np.broadcast_to(V_, (len(P), 5, 6))], -1).reshape(-1, 2))
        o = m.make(f'{name}{g}', col); t = f / L.FPS; k = np.array(drift) * (1 + .25 * g); w = np.stack([np.sin(t * (.9 + .2 * g) + g), np.cos(t * .7 + g * 2), np.sin(t * 1.3 + g)], 1) * .35; look.curves(o, 'location', f, np.mean(box, 0) + k * (t - t0)[:, None] + w); look.curves(o, 'rotation_euler', f, np.stack([.05 * np.sin(t * .8 + g), .05 * np.cos(t * .6), .02 * t], 1))
def pick(z, zs): return min(range(len(zs)), key=lambda i: abs(zs[i] - z))
def tower(name, k, prof, z0, z1, fh=4.0, n=48, e=1.0, rot=0, lobes=0, amp=0, shells=(), terr=(), gl='gl', slab=.45, cap=True, seed=0, site=None, detail=1, spiral=None, tip=None, sq=2.0, roof_garden=False, skip=None, m=None, tree=('tree_olive', 'tree_orange')):
    """One complete tower. z0 is always the lower end, so hanging towers use negative heights."""
    m = m or Mesh(); own = site is None; site = site or Site(); nf = max(2, round((z1 - z0) / fh)); z = np.linspace(z0, z1, nf + 1); r = np.array([prof(q) for q in z]); O = np.array([ring_xy(q, n, e, rot, lobes, amp, sq=sq) for q in r])
    walls(m, O, z, k[gl], skip=skip)
    if detail: fins(m, O, z, k['mt'], bay=3.0 if gl == 'gl' else 2.4, out=min(.32, slab * .7), skip=skip)
    if detail:
        for i in range(0, nf + 1): 
            if skip is None: lip(m, O[i], z[i] - .25, slab, .5, k['wh'], glow=k['lt'] if i % 6 == 3 else None)
    else:
        for i in range(0, nf + 1, 3): lip(m, O[i], z[i] - .5, slab * 1.6, 1.0, k['wh'])
    if detail and slab > 1.2: [balustrade(m, O[i], z[i] + .25, slab, k) for i in range(1, nf + 1)]
    for ac, ah, off, th in shells: shell(m, prof, np.linspace(z0, z1, 40 if detail else 18), ac, ah, off, th, k['wh'], k['lt'] if detail else None, 14 if detail else 8, e, rot)
    for zt, w, tr in terr: i = pick(zt, z); terrace(m, site, O[i], z[i], w, k, seed + i, planter=min(1.6, w * .55), trees=(tree, 9 if detail else 13, 1.0) if tr else None, dens=1 if detail else .45)
    if spiral:      # garden ramp that winds round the building
        turns, w, a0 = spiral; t = np.linspace(0, 1, int(turns * 40)); zz = z0 + (z1 - z0) * (t * .94 + .03); a = a0 + t * turns * 2 * pi; R = np.array([prof(q) for q in zz]); P = []
        for o, h in ((.1, -.4), (w, -.4), (w + .15, .75), (w - .1, .75), (w - .1, .1), (.1, .1)): P.append(np.stack([(R + o) * np.cos(a), (R + o) * np.sin(a) * e, zz + h], 1))
        P = np.stack(P, 1); m.grid(P, k['wh'], cv=True, smooth=False, flip=True); m.tube(P[:, 2] + (0, 0, .03), .07, k['lt'], 5)
        for i in range(2, len(t) - 2):
            q = R[i] + w * .72; pt = (q * cos(a[i]), q * sin(a[i]) * e, zz[i] + .1); rn = random.Random(seed + i); site.add(rn.choice(('bush', 'bush', 'bush_magenta', 'bush_purple', 'bush_coral')), pt, rn.uniform(1.1, 2.0))
            if i % 2: site.add('vine', ((R[i] + w + .1) * cos(a[i]), (R[i] + w + .1) * sin(a[i]) * e, zz[i] + .6), rn.uniform(1.2, 2.4), a[i] - pi / 2)
            if i % 4 == 0: site.add(rn.choice(tree), pt, rn.uniform(.6, .95))
    if cap:
        m.ngon(np.c_[O[-1], np.full(n, z[-1] + .25)], k['lawn'] if roof_garden else k['st']); m.ngon(np.c_[O[0], np.full(n, z[0] - .25)], k['st'], up=False)
        if not roof_garden and z0 >= 0: roof_plant(m, k, r[-1], z[-1] + .25, random.Random(seed), e)
        if roof_garden:
            for i in range(int(r[-1]**2 / 9)):
                q, a = sqrt(random.random()) * r[-1] * .86, random.uniform(0, 6.28); site.add(random.choice(tree + ('bush', 'bush_magenta')), (q * cos(a), q * sin(a) * e, z[-1] + .2), random.uniform(.6, 1.0))
    if tip: tip(m)
    c = hidden(name); m.make(name, c)
    if own: site.flush(c, k['plants'], name, bake_=('far' if z0 < 0 and z1 <= 0 else 'mid') if detail else 'low')
    return c
def leaf(c, sway, wid, z0, z1, p=1.0):
    """Centre angle and half width for a leaf-shaped shell."""
    t = lambda z: (z - z0) / (z1 - z0); return (lambda z: c + sway * (t(z) - .5) + .12 * sin(t(z) * 5)), (lambda z: wid * max(0, sin(pi * min(1, max(0, t(z)))**p))**.7)
def orb(z, r, k):    # rounded glass room at the lower end of a hanging tower
    def f(m): a = np.linspace(-pi / 2, .2, 10); m.revolve(np.c_[np.cos(a) * r, z + np.sin(a) * r * 1.15], k['cg'], n=24); m.revolve([(r * .98, z + r * .1), (r * 1.05, z + r * .1), (r * 1.05, z + r * .32), (r * .98, z + r * .32)], k['gd'], n=24); m.revolve([(0, z - r * .35), (r * .7, z - r * .35), (r * .7, z - r * .25), (0, z - r * .25)], k['wd'], n=20); m.ball((0, 0, z + r * .1), r * .22, k['lt'], 12)
    return f
# ---------------------------------------------------------------- second generation: glass bodies, sculpted shells, recessed sky gardens
def onring(a, r, e=1.0, rot=0.0, lobes=0, amp=0.0, sq=2.0):
    """One point of ring_xy, for any angle. All arguments may be arrays."""
    c, s = np.cos(a), np.sin(a); q = (np.abs(c)**sq + np.abs(s)**sq)**(-1 / sq) * (1 + amp * np.cos(lobes * a)); x, y = r * q * c, r * q * s * e; return x * np.cos(rot) - y * np.sin(rot), x * np.sin(rot) + y * np.cos(rot)
class Body:
    """A tower body: radius r(z), twist tw(z), an outline, and recessed gardens given as (height of the middle, height, share of the radius)."""
    def __init__(s, r, z0, z1, e=1.0, sq=2.0, lobes=0, amp=0.0, tw=lambda z: 0.0, notch=(), n=64, fh=4.0, det=1, lean=lambda z: (0, 0)):
        s.r0, s.z0, s.z1, s.e, s.sq, s.lobes, s.amp, s.tw, s.notch, s.n, s.fh, s.det, s.lean = r, z0, z1, e, sq, lobes, amp, tw, notch, n, fh, det, lean
    def out(s, z, k=1.0, add=0.0):
        a = np.linspace(0, 2 * pi, s.n, endpoint=False); x, y = onring(a, s.r0(z) * k + add, s.e, s.tw(z), s.lobes, s.amp, s.sq); l = s.lean(z); return np.stack([x + l[0], y + l[1]], 1)
    def at(s, a, z, off=0.0): x, y = onring(a, s.r0(z) + off, s.e, s.tw(z), s.lobes, s.amp, s.sq); l = s.lean(z); return np.array([x + l[0], y + l[1], z])
def skin(m, k, b, gl, every=1, lip_=.16, th=.20, big=8):
    """Glass from floor to floor with thin metal floor lines, opened by the sky gardens."""
    cuts = sorted([(zc - h / 2, zc + h / 2, q) for zc, h, q in b.notch]); segs = []; z = b.z0
    for a, c, q in cuts: segs += [(z, a, 1.0), (a, c, q)]; z = c
    segs.append((z, b.z1, 1.0))
    for a, c, q in segs:
        nf = max(1, round((c - a) / b.fh)); zz = np.linspace(a, c, nf + 1); O = np.array([b.out(v, q) for v in zz]); walls(m, O, zz, k[gl])
        if q == 1:
            for i in range(0, nf + 1, every if b.det else every * 3):
                edge = i in (0, nf); lip(m, O[i], zz[i] - (.5 if edge else .1), .5 if edge else lip_, .9 if edge else th * (1 if b.det else 2.2), k['wh'] if edge else k['mt'], glow=k['lt'] if edge and b.det else None)
    return cuts
def garden(m, k, b, site, z, h, q, rn, dense=1.0, trees=('tree_green', 'tree_olive', 'tree_green'), flow=.16):
    """The recessed garden: soffit with a light line, floor, planter, trees and some hanging green."""
    O0, O1, I0 = b.out(z), b.out(z + h), b.out(z, q); f = lambda o, v: np.c_[o, np.full(len(o), v)]; I1 = b.out(z + h, q)
    m.grid(np.stack([f(O0, z + .02), f(I0, z + .02)], 1), k['lawn'], cu=True, smooth=False); m.grid(np.stack([f(I1, z + h - .02), f(O1, z + h - .02)], 1), k['wh'], cu=True, smooth=False); c = O0.mean(0)
    if b.det: g0, g1 = c + (O0 - c) * .97, c + (O0 - c) * .93; m.grid(np.stack([f(g0, z + 1.1), f(g0, z)], 1), k['cg'], cu=True, smooth=False); s0, s1 = b.out(z + h, q + (1 - q) * .55), b.out(z + h, q + (1 - q) * .62); m.grid(np.stack([f(s0, z + h - .05), f(s1, z + h - .05)], 1), k['lt'], cu=True)
    per = np.linalg.norm(np.roll(O0, -1, 0) - O0, axis=1).sum(); n = int(per / 1.5 * dense)
    for i in range(n):
        a = rn.uniform(0, 2 * pi); u = rn.uniform(q + (1 - q) * .35, .97); x, y = onring(a, b.r0(z) * u, b.e, b.tw(z), b.lobes, b.amp, b.sq); l = b.lean(z); x += l[0]; y += l[1]; t = rn.random()
        if t < .20: site.add(rn.choice(trees), (x, y, z), rn.uniform(.55, .95) * min(1.15, h / 8))
        elif t < .72: site.add(rn.choice(('bush_magenta', 'bush_white', 'bush_coral', 'bush_purple')) if rn.random() < flow else 'bush', (x, y, z), rn.uniform(.9, 1.7))
        elif t < .90: p = b.at(a, z, .15); d = b.at(a, z, 1.0) - p; site.add('vine', tuple(p + (0, 0, .3)), rn.uniform(.9, 2.2), atan2(d[1], d[0]) - pi / 2)
def rib(m, b, a, z0, z1, w, d, mat, n=48, off=.1, light=None, ext=0.0, sides=12):
    """A white band that climbs the body. a(u) is its angle, w(u) its half width, d(u) its depth, u runs from 0 to 1. ext lets it stand free above the roof."""
    u = np.linspace(0, 1, n); z = z0 + (z1 - z0) * u; A_ = np.array([a(v) for v in u]); W_, D_ = np.array([w(v) for v in u]), np.array([d(v) for v in u]); P = np.array([b.at(q, min(max(v, b.z0), b.z1), off + e * .45) * (1, 1, 0) + (0, 0, v) for q, v, e in zip(A_, z, D_)]); C_ = np.array([np.r_[b.lean(min(max(v, b.z0), b.z1)), v] for v in z])
    up = P - C_; up[:, 2] = 0; up /= np.linalg.norm(up, axis=1)[:, None] + 1e-9; m.sweep(P, ring_xy(1, sides, 1, 0, sq=2.6), mat, scale=np.stack([W_, D_], 1), up=up)
    if light: t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; s = np.cross(t, up); m.tube(P + s * (W_ * 1.0)[:, None], .07, light, 4)
def sailshell(m, b, ac, hw, z0, z1, k, thick=.7, flare=lambda u: 0.0, bulge=1.2, n=(44, 13), light=True):
    """A large curved white shell, like a petal round the glass. It stands off the body, swells in the middle and thins to an edge."""
    u = np.linspace(0, 1, n[0]); v = np.linspace(-1, 1, n[1]); z = z0 + (z1 - z0) * u; out = []; inn = []
    for q, zz in zip(u, z):
        zc = min(max(zz, b.z0), b.z1); a = ac(q) + hw(q) * v; r = b.r0(zc) + .7 + flare(q) + bulge * (1 - v**2) * min(1, hw(q) * 2.2); l = b.lean(zc)
        for lst, dr in ((out, thick * (.25 + .75 * (1 - v**4))), (inn, 0 * v)): x, y = onring(a, r + dr, b.e, b.tw(zc), 0, 0, b.sq); lst.append(np.stack([x + l[0], y + l[1], np.full(len(v), zz)], 1))
    P, Q = np.array(out), np.array(inn); m.grid(P, k['wh'], smooth=True, flip=True); m.grid(Q, k['wh'], smooth=True)
    for e in (0, -1): m.grid(np.stack([P[:, e], Q[:, e]], 1), k['wh'], smooth=False, flip=e == 0); [m.tube((P[:, e] + Q[:, e]) / 2, .055 + thick * .20, k['wh'], 6)]
    if light and b.det: [m.tube(Q[2:-2, e] * 1.0, .06, k['lt'], 4) for e in (1, -2)]
def roof(m, k, b, site, rn, green=True):
    O = b.out(b.z1); m.ngon(np.c_[O, np.full(len(O), b.z1 + .3)], k['lawn'] if green else k['st']); c = O.mean(0)
    if green and b.det is not None:
        for i in range(int(b.r0(b.z1)**2 * b.e / (6 if b.det else 12)) + 2): q, a = sqrt(rn.random()) * .86, rn.uniform(0, 6.28); x, y = onring(a, b.r0(b.z1) * q, b.e, b.tw(b.z1), b.lobes, b.amp, b.sq); l = b.lean(b.z1); site.add(rn.choice(('tree_green', 'tree_olive', 'bush', 'bush', 'bush_white')), (x + l[0], y + l[1], b.z1 + .3), rn.uniform(.6, 1.0))
def done(m, name, k, site, z0, det): c = hidden(name); m.make(name, c); site.flush(c, k['plants'], name, bake_=('far' if z0 < 0 else 'mid') if det else 'low'); return c
def hanging(k, det=1):
    """Six designs of hanging tower. The top is at z=0. Glass bodies that taper into long white shells."""
    I = np.interp; out = []; s = '' if det else '_far'; n = 56 if det else 28; sh = (40, 11) if det else (16, 5)
    def make(nm, H, prof, seed, e=1.0, sq=2.0, tw=lambda z: 0.0, notch=(), shells=(), ribs=(), gl='gl', lobes=0, amp=0.0, tip=3.0, big=.9):
        m, site, rn = Mesh(), Site(), random.Random(seed); b = Body(lambda z: float(I(-z, *prof)), -H, 0, e, sq, lobes, amp, tw, notch if det else notch[:1], n, 4.0, det)
        for a, c, q in skin(m, k, b, gl): garden(m, k, b, site, a, c - a, q, rn, 1.0 if det else .4)
        for ac, hw, z0, z1, th, fl, bu in shells: sailshell(m, b, ac, hw, z0, z1, k, th, fl, bu, sh)
        for a, z0, z1, w, d in ribs: rib(m, b, a, z0, z1, w, d, k['wh'], 44 if det else 16, light=k['lt'] if det else None, sides=12 if det else 6)
        r = b.r0(-H); m.ngon(np.c_[b.out(-H), np.full(n, -H - .3)], k['wh'], up=False); m.revolve([(r * .5, -H - r * 1.5 * tip), (r * .62, -H - r * .7 * tip), (r * .9, -H)], k['wh'], n=20); m.revolve([(.05, -H - r * 2.3 * tip), (r * .30, -H - r * 1.7 * tip), (r * .5, -H - r * 1.5 * tip)], k['gd'], n=16); m.ball((0, 0, -H - r * 2.3 * tip), .5, k['lt'], 10); out.append(done(m, nm + s, k, site, -1, det))
    petal_ = lambda c, w, z0, z1, H, sway=0.0: (lambda u: c + sway * u, lambda u: w * (sin(pi * (.16 + .80 * (1 - u)))**.8), z1, z0, .9, lambda u: 1.6 * u**3, 1.3)     # u runs downward from the ring
    make('hang_lantern', 116, ([0, 14, 40, 88, 116], [8.5, 11.2, 11.6, 6.4, 2.0]), 1, notch=((-30, 9, .62), (-66, 8, .6)), shells=[(lambda u, c=c: c + .5 * u, lambda u: .40 * sin(pi * min(1, .10 + .90 * u))**.7 + .02, -128, 5, .9, lambda u: .5 + 2.2 * u**4, 1.2) for c in (0, 2.094, 4.189)], tip=1.1)
    make('hang_blade', 150, ([0, 12, 60, 122, 150], [9, 11.5, 11.8, 6.6, 1.6]), 2, e=.56, gl='gl2', notch=((-52, 9, .60),), shells=[(lambda u, c=c: c, lambda u: .52 * sin(pi * min(1, .06 + .90 * u))**.8 + .02, -166, 7, 1.2, lambda u: .4 + 2.4 * u**4, .8) for c in (0, pi)], tip=1.0)
    make('hang_stack', 84, ([0, 24, 25, 48, 49, 68, 69, 84], [13.5, 13.0, 10.8, 10.2, 8.2, 7.6, 5.4, 2.6]), 3, sq=2.6, notch=((-28, 7, .66), (-52, 7, .64)), ribs=[(lambda u, c=c: c + .9 * u, -90, 4, lambda u: .35 + .75 * u, lambda u: .5 + .5 * u) for c in np.arange(4) * pi / 2], tip=.9)
    make('hang_spiral', 130, ([0, 10, 96, 130], [8.5, 10.2, 7.4, 1.8]), 4, sq=3.0, tw=lambda z: z * .0135, ribs=[(lambda u, c=c: c, -138, 4, lambda u: .30 + .75 * u, lambda u: .45 + .45 * u) for c in np.arange(4) * pi / 2 + pi / 4], notch=((-44, 8, .62),), tip=1.0)
    make('hang_drop', 62, ([0, 8, 24, 46, 62], [5.5, 7.6, 9.6, 5.8, 1.5]), 5, gl='gl2', shells=[(lambda u, c=c: c - .7 * u, lambda u: .62 * sin(pi * min(1, .10 + .88 * u))**.8 + .02, -70, 4, .7, lambda u: .4 + 1.6 * u**4, 1.0) for c in (0, pi)], tip=1.2)
    make('hang_petal', 98, ([0, 12, 70, 98], [9.5, 13.0, 8.4, 2.4]), 6, e=.82, notch=((-36, 9, .64), (-62, 7, .62)), shells=[(lambda u, c=c: c + .8 * u, lambda u: .78 * sin(pi * min(1, .08 + .86 * u))**.9 + .02, -108, 6, 1.0, lambda u: .5 + 2.6 * u**4, 1.4) for c in (.4, 3.54)], tip=1.0)
    return out
def ribbon(name, k, H, R, det=1, seed=0, e=.72, lean=.32, fh=5.6, steps=(4, 8, 12, 16, 20), arcs=((-1.9, 1.5, 1.0), (-.5, 1.25, .8), (1.2, -1.2, .8), (2.5, -1.5, 1.0)), n=88, w=2.0):
    """Large terraced building: tall glass floors between broad white floor bands, stepping back, with wide white arches that sweep from the ground over the roof."""
    m, site, rn = Mesh(), Site(), random.Random(seed); nf = round(H / fh); n = n if det else 40; z = np.arange(nf + 1) * fh; t = z / H; st = np.array([sum(i > q for q in steps) for i in range(nf + 1)]); r = R * (np.sqrt(np.clip(1 - (t * .97)**2.6, 0, 1)) * .55 + .45 * (1 - t * .75)) - st * R * .045; off = lean * R * t**1.5
    O = np.array([ring_xy(a, n, e, 0, 3, .06, .6 + b * .8) + (c, 0) for a, b, c in zip(r, t, off)])
    for i in range(nf): walls(m, np.array([O[i], O[i]]), [z[i] + .5, z[i + 1] - .5], k['gl'])
    for i in range(nf + 1):
        q = O[i]; c = q.mean(0); d = q - c; d /= np.linalg.norm(d, axis=1)[:, None]; pr = [(-.8, -.62), (w * .55, -.62), (w * .92, -.40), (w, .0), (w * .97, .42), (w * .86, .56), (w * .74, .5), (-.8, .42)]; m.grid(np.stack([np.c_[q + d * o, np.full(n, z[i] + h)] for o, h in pr], 1), k['wh'], cu=True, smooth=True)
        if det: m.grid(np.stack([np.c_[q + d * o, np.full(n, z[i] - .64)] for o in (w * .30, w * .38)], 1), k['lt'], cu=True, flip=True); balustrade(m, q, z[i] + .45, w * .96, k)
    for i in steps:
        if i >= nf: continue
        gw = R * .15 + 1.5; q = O[i]; c = q.mean(0); d = q - c; d /= np.linalg.norm(d, axis=1)[:, None]; f = lambda o, h: np.c_[q + d * o, np.full(n, z[i] + h)]
        m.grid(np.stack([f(o, h) for o, h in ((-.5, -.9), (gw * .7, -.8), (gw, -.25), (gw + .12, .5), (gw - .1, .9), (gw - .35, .8), (gw - .4, .5), (-.5, .5))], 1), k['wh'], cu=True); m.grid(np.stack([f(gw * .45, .62), f(gw - .4, .62)], 1), k['lawn'], cu=True, flip=True); L_ = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1).sum() * (1 + gw / R); N_ = int(L_ / 1.5 * (1 if det else .45))
        for j in range(N_):
            a = rn.randrange(n); v = rn.uniform(gw * .5, gw - .5); p = q[a] + d[a] * v + np.array([rn.uniform(-.6, .6), rn.uniform(-.6, .6)]); y = rn.random()
            if y < .17: site.add(rn.choice(('tree_green', 'tree_green', 'tree_olive', 'tree_jaca')), (*p, z[i] + .6), rn.uniform(.6, 1.05))
            elif y < .72: site.add('bush' if rn.random() < .80 else rn.choice(('bush_magenta', 'bush_white', 'bush_coral', 'bush_purple')), (*p, z[i] + .6), rn.uniform(1.0, 1.9))
            elif y < .92: e_ = q[a] + d[a] * (gw + .05); site.add('vine', (*e_, z[i] + .8), rn.uniform(1.0, 2.6), atan2(d[a][1], d[a][0]) - pi / 2)
    rf = lambda q: float(np.interp(q, z, r)); of = lambda q: float(np.interp(q, z, off))
    for a0, da, sz in arcs:
        u = np.linspace(0, 1, 60 if det else 22); q = u**.80 * H * 1.01; a = a0 + da * u**1.2; k_ = 1 + .06 * np.cos(3 * a + .6 + q / H * .8); rr = (np.array([rf(v) for v in q]) + w + 1.0 + 9 * (1 - u)**4) * k_; ox = np.array([of(v) for v in q]); p = np.stack([np.cos(a) * rr + ox, np.sin(a) * rr * e, q - 1], 1); nr = np.stack([np.cos(a) * e, np.sin(a), 0 * a], 1); nr /= np.linalg.norm(nr, axis=1)[:, None]
        ww = R * .13 * sz * (np.sin(np.clip(u, 0, 1) * pi * .80 + .42)**.7) + .3; b_ = np.linspace(0, 2 * pi, 18, endpoint=False); pr = np.c_[np.sign(np.cos(b_)) * np.abs(np.cos(b_))**.8, np.sin(b_)]; m.sweep(p, pr, k['wh'], scale=np.stack([ww, ww * .20 + .55], 1), up=nr)
        if det: ed = np.cross(np.gradient(p, axis=0), nr); ed /= np.linalg.norm(ed, axis=1)[:, None]; [m.tube(p + ed * sg * (ww * 1.0)[:, None] - nr * .25, .09, k['lt'], 4) for sg in (-1, 1)]
    top = O[-1]; m.ngon(np.c_[top, np.full(n, z[-1] + .55)], k['lawn'])
    for i in range(int(r[-1]**2 * e / 7) + 2): q, a = sqrt(rn.random()) * r[-1] * .85, rn.uniform(0, 6.28); site.add(rn.choice(('tree_olive', 'tree_green', 'bush', 'bush')), (q * cos(a) + off[-1], q * sin(a) * e, z[-1] + .5), rn.uniform(.6, 1.0))
    return done(m, name, k, site, 0, det)
def standing(k, det=1):
    """Eight designs for towers on the ground. Base at z=0."""
    I = np.interp; o = []; s = '' if det else '_far'; n = 64 if det else 30; sh = (48, 13) if det else (18, 5)
    def make(nm, H, prof, seed, e=1.0, sq=2.0, tw=lambda z: 0.0, notch=(), shells=(), ribs=(), gl='gl', lobes=0, amp=0.0, green=True, lean=lambda z: (0, 0), extra=None):
        m, site, rn = Mesh(), Site(), random.Random(seed); b = Body(lambda z: float(I(z, *prof)), 0, H, e, sq, lobes, amp, tw, notch, n, 4.0, det, lean)
        for a, c, q in skin(m, k, b, gl): garden(m, k, b, site, a, c - a, q, rn, 1.1 if det else .45)
        for ac, hw, z0, z1, th, fl, bu in shells: sailshell(m, b, ac, hw, z0, z1, k, th, fl, bu, sh)
        for a, z0, z1, w, d in ribs: rib(m, b, a, z0, z1, w, d, k['wh'], 56 if det else 18, light=k['lt'] if det else None, sides=12 if det else 6)
        roof(m, k, b, site, rn, green)
        if extra: extra(m, b)
        o.append(done(m, nm + s, k, site, 0, det))
    hw = lambda w, a=.10, b=.86, p=.8: (lambda u: w * sin(pi * min(1, a + b * u))**p + .02)
    make('g_leaf', 142, ([0, 24, 84, 128, 142], [16.5, 18, 15.5, 10.5, 7.5]), 11, e=.80, notch=((44, 10, .66), (92, 9, .64)), shells=[(lambda u, c=c: c + .85 * u, hw(.92, .20, .78), -2, 151, 1.3, lambda u: 5.5 * (1 - u)**4 + .8, 1.8) for c in (.3, .3 + pi)])
    make('g_blade', 186, ([0, 60, 140, 186], [18.5, 18.5, 13.5, 4.0]), 12, e=.50, gl='gl2', notch=((60, 10, .64), (124, 9, .62)), shells=[(lambda u, c=c: c, hw(.50, .34, .64, .7), -2, 193, 1.7, lambda u: 6 * (1 - u)**4 + .6, 1.0) for c in (0, pi)])
    make('g_spiral', 112, ([0, 90, 112], [16.0, 13.4, 11.5]), 13, ribs=[(lambda u, c=c: c + 4.4 * u, -2, 118, lambda u: 1.5 - .7 * u, lambda u: 1.0 - .3 * u) for c in np.arange(5) * 2 * pi / 5] + [(lambda u, c=c: c - 4.4 * u, -2, 118, lambda u: .42, lambda u: .42) for c in np.arange(5) * 2 * pi / 5], notch=((56, 9, .66),))
    make('g_stack', 80, ([0, 17, 17.1, 37, 37.1, 57, 57.1, 80], [25, 25, 24, 23, 20, 19, 15.5, 14]), 14, lobes=3, amp=.10, tw=lambda z: .55 * floor(z / 20.0 + .15), notch=((19.5, 5.5, .66), (39.5, 5.5, .66), (59.5, 5.5, .66)))
    make('g_slim', 174, ([0, 80, 160, 174], [13.5, 11.8, 9.2, 8.2]), 15, sq=4.0, tw=lambda z: z * .0095, ribs=[(lambda u, c=c: c, -2, 180, lambda u: 1.35 - .8 * u, lambda u: 1.0 - .5 * u) for c in np.arange(4) * pi / 2 + pi / 4], notch=((70, 10, .64), (126, 9, .62)))
    make('g_wave', 46, ([0, 14, 14.1, 30, 30.1, 46], [25, 25.5, 23, 22.5, 18, 17]), 16, e=.72, lobes=4, amp=.05, tw=lambda z: .30 * floor(z / 15.5), notch=((16.4, 4.6, .70), (32.4, 4.6, .70)))
    o.append(ribbon('g_sail' + s, k, 134.4, 36, det, 17)); o.append(ribbon('g_dune' + s, k, 67.2, 42, det, 18, e=.64, lean=.42, steps=(3, 6, 9), arcs=((-2.4, 1.7, 1.0), (-.2, 1.3, .8), (2.0, -1.3, .9)))); return o
