"""Life on the far ring cities: deep galleries with columns, woods and small houses on the deck, green that hangs over the edges, and waterfalls. They stand 3 to 8 km away, so everything smaller than about 5 m is left out. city.py uses it."""
from core import *
from shore import lat
def fallm(t):
    """Water that falls from a far ring: bright, torn into strands, gone in the haze at its lower end."""
    u, v, _ = t.uv().xyz(); s = t.time() * .55; n = t.noise(t.vec(u * 2.4, v * 3.2 - s, 1), 1.0, 4, .65); e = (u.abs()).step(.55, 1, 1, 0); al = (n.step(.22, .66) * .75 + .25) * e * v.step(.35, 1.0, 1, 0) * .85; return t.mixs(.5, t.node('BsdfTranslucent', Color=(.93, .96, 1)), t.node('BsdfDiffuse', Color=(.82, .87, .92))), al, None
def roomm(t):
    """Back wall of the galleries: glass with warm rooms behind it. They light up together with their ring."""
    u, v, _ = t.uv().xyz(); i = (u / 7).floor(); r = t.white(t.vec(i, 1, 3)); return t.add(t.mixs(.35, t.pbr((.035, .05, .065), .12), t.node('BsdfGlossy', Color=(.70, .84, .95), Roughness=.05)), t.emit(t.mix(r, (1, .60, .28), (1, .82, .55)), (r > .45) * (r * .9 + .3) * (t.wave() * .85 + .15)))
def crowns(mat):
    """Shapes for the green of the far rings: four round crowns, two cypresses, three clumps that hang."""
    if 'far_crowns' in D.collections: return D.collections['far_crowns']
    c = hidden('far_crowns'); r = np.random.default_rng(5); nu, nv = 9, 7; u = np.linspace(0, 2 * pi, nu, endpoint=False); v = np.linspace(-pi / 2, pi / 2, nv); B = np.stack([np.outer(np.cos(u), np.cos(v)), np.outer(np.sin(u), np.cos(v)), np.outer(np.ones(nu), np.sin(v))], -1)
    for i, sz in enumerate((.85, 1.0, 1.15, 1.35, 4.6, 6.0, 1.3, 1.7, 2.3)): w = 1 + .16 * np.sin(B @ r.normal(0, 2.6, 3) + r.uniform(0, 6)) + .10 * np.sin(B @ r.normal(0, 4.5, 3)); m = Mesh(); m.grid(B * w[..., None] * (1, 1, sz), mat, cu=True); h = hidden(f'far_crown{i}'); m.make(f'far_crown{i}', h); c.children.link(h)
    return c
def plant(col, i, o, green, mat):
    """Sets the green onto far ring o."""
    p, b, k = (np.concatenate(q) for q in zip(*green)); g = scatter(f'far_green{i}', p, crowns(mat), b, idx=k, col=col, seed=i); g.location, g.rotation_euler = o.location, o.rotation_euler; print('INFO far green', i, len(p), flush=True)
def dress(m, i, r, sc, k, hull, glass, crown):
    """Adds everything to the mesh of far ring number i. Lengths are those of the great ring times s. Returns the green as (points, sizes, shapes)."""
    green = []; pick = lambda n, ks: rg.choice(ks, n)
    rg = np.random.default_rng(700 + i); s = sc * 1.25; W = k['wh']; n = 360; a = np.linspace(0, 2 * pi, n, endpoint=False); P = lambda q, o, z: np.stack(np.broadcast_arrays(np.cos(q) * (r + o * s), np.sin(q) * (r + o * s), np.asarray(z, float) * s), -1); room = material(f'FarRooms{i}', roomm); fm = material('FarFalls', fallm); ring = lambda sec, mat, sm=False: m.grid(np.stack([P(a, x, z) for x, z in sec], 1), mat, cu=True, smooth=sm)
    for g in (1, -1):       # one deep gallery on each side: floor, rooms, roof edge with a planted trough
        ring([(g * 29.6, .2), (g * 29.8, .9), (g * 29.6, 1.5), (g * 25.4, 1.5)], W); ring([(g * 25.4, 1.5), (g * 25.4, 5.2)], room); ring([(g * 25.4, 5.2), (g * 30.2, 5.0), (g * 30.6, 5.6), (g * 30.3, 7.6), (g * 28.0, 7.8)], hull)
        q = np.arange(0, 2 * pi, 8.2 / r); w = .72 * s / r; u = np.concatenate([P(q + e, g * o, z) for z in (1.5, 5.1) for e, o in ((-w, 29.3), (w, 29.3), (w, 28.2), (-w, 28.2))]).reshape(2, 4, -1, 3); N_ = len(q); v = u.transpose(2, 0, 1, 3).reshape(-1, 3); f = np.array([(c, (c + 1) % 4, 4 + (c + 1) % 4, 4 + c) for c in range(4)]); m.raw(v, (np.arange(N_)[:, None, None] * 8 + f).reshape(-1, 4), W, None, False)
        c = rg.uniform(0, 2 * pi, 2600); t_ = lat(c * r / (62 * s), g, 31 + i) + .6 * lat(c * r / (17 * s), g, 32 + i); c, t_ = c[t_ > -.12], t_[t_ > -.12]; h = rg.random(len(c)) ** 1.4 * (2.5 + 9.5 * np.clip(t_ + .2, 0, 1.2)); green.append((P(c, g * (30.6 - h * .02), 7.4 - h), rg.uniform(.9, 2.1, len(c)) * s, pick(len(c), (1, 6, 7, 8, 6))))      # green over the edge, long in some places
    c = rg.uniform(0, 2 * pi, 5200); o = rg.uniform(-25, 25, len(c)); t_ = lat(c * r / (48 * s), o / 30, 41 + i) + .5 * lat(c * r / (15 * s), o / 12, 42 + i); keep = (t_ > -.18) & (np.abs(o + 7 * np.sin(c * 9 + i)) > 3.6); c, o, t_ = c[keep], o[keep], t_[keep]; b = rg.uniform(1.5, 3.4, len(c)) * (1 + .75 * np.clip(t_, 0, 1)); green.append((P(c, o, 7.4 + b * .8), b * s, pick(len(c), (0, 1, 2, 3)))); c = rg.uniform(0, 2 * pi, 420); green.append((P(c, rg.uniform(-24, 24, len(c)), 13.0), rg.uniform(.9, 1.4, len(c)) * s, pick(len(c), (4, 5))))      # woods and cypresses
    for j in range(34):       # low houses and halls among the trees
        q = 2 * pi * (j + rg.uniform(-.3, .3)) / 34; o = rg.uniform(-14, 14); c = P(np.array(q), o, 7.6); kind = rg.integers(0, 4); R_ = rg.uniform(4, 8) * s
        if kind == 0: x = np.linspace(0, 1, 7); m.revolve(np.c_[R_ * np.cos(x * pi / 2), R_ * .62 * np.sin(x * pi / 2)], glass, tuple(c), 18); m.revolve([(R_ * 1.02, 0), (R_ * 1.06, .5 * s), (R_ * .98, .9 * s)], W, tuple(c), 18)
        elif kind == 1: h = rg.uniform(8, 20) * s; m.revolve([(R_ * .62, 0), (R_ * .62, h)], glass, tuple(c), 16); [m.revolve([(R_ * .60, z), (R_ * .78, z), (R_ * .78, z + .9 * s), (R_ * .60, z + .9 * s)], W, tuple(c), 16) for z in np.arange(3.6 * s, h + .1, 3.6 * s)]; green.append((c[None] + (0, 0, h + 1.4 * s), np.array([R_ * .5]), np.array([0])))
        elif kind == 2: h = rg.uniform(4, 9) * s; [m.box(tuple(c + (0, 0, h * (e + .5))), (R_ * (2.2 - .5 * e), R_ * (1.3 - .25 * e), h * .72), glass, (0, 0, q)) for e in range(2)]; [m.box(tuple(c + (0, 0, h * (e + .93))), (R_ * (2.4 - .5 * e), R_ * (1.5 - .25 * e), h * .16), W, (0, 0, q)) for e in range(2)]
        else: x = np.linspace(-1, 1, 9); [m.tube(np.array([cos(q + pi / 2), sin(q + pi / 2), 0]) * (x * R_ * 1.4)[:, None] + np.array([cos(q), sin(q), 0]) * e * s + np.array([0, 0, 1]) * ((1 - x**2) * R_ * .95)[:, None] + c, .55 * s, W, 5) for e in (-3, 0, 3)]
    tx, ty = (radians(q) for q in L.FAR_RINGS[i][4:6])
    for j in range(5):       # waterfalls, plumb in the world although the ring leans
        q = 2 * pi * (j + rg.uniform(.1, .9)) / 5; g = 1 if j % 3 else -1; h = rg.uniform(170, 330) * sc; v = np.linspace(0, 1, 20)[:, None]; x = np.linspace(-1, 1, 7)[None]; w = rg.uniform(4.5, 8) * sc * (1 + v * 2.2); d_ = np.array([cos(q), sin(q), 0]); e = np.array([-sin(q), cos(q), 0]); m.grid(d_ * (r + g * (31 * s + 16 * sc * np.sqrt(v)))[..., None] + e * (x * w)[..., None] + np.array([0, 0, 5.6 * s]) - np.array([-sin(ty), cos(ty) * sin(tx), cos(ty) * cos(tx)]) * (v * h)[..., None] * np.ones((1, 7, 1)), fm, uv=np.stack([np.broadcast_to(x, (20, 7)), np.broadcast_to(v, (20, 7))], -1))
    q_ = (.5, .5, .25, .25, .2)[i]; gg = np.random.default_rng(900 + i); on = [gg.random(len(p)) < (q_ if len(p) > 1000 else 2) for p, _, _ in green]
    return [(p[o], b[o] * (q_ ** -.5 if len(p) > 1000 else 1), v[o]) for (p, b, v), o in zip(green, on)]      # small far crowns: fewer and larger, the same area
def marinas(m, shore, i, k):
    """Small harbours on the shore of a far island: a curved breakwater of stone, piers with white boats, a low hall. shore(q) is the radius of the island at angle q."""
    r = np.random.default_rng(800 + i); hullm = material('FarBoat', lambda t: t.pbr(t.mix(t.uv().xyz()[0], (.86, .85, .82), (.70, .74, .78)), .35)); stone = material('FarStone', lambda t: t.pbr(t.mix(t.noise(t.pos(), .35, 3, .7), (.16, .145, .125), (.44, .41, .36)), .85)); n_ = 8
    B = np.array([(.5, .08), (.20, .5), (-.5, .44), (-.5, -.44), (.20, -.5), (.5, -.08)]); V0 = np.concatenate([np.c_[B * (.92, .8), np.zeros(6)], np.c_[B, np.ones(6)]]); F0 = np.array([(a, (a + 1) % 6, 6 + (a + 1) % 6, 6 + a) for a in range(6)] + [(6, 7, 10, 11), (7, 8, 9, 10)]); C0 = np.array([(x, y, z) for z in (0, 1) for x, y in ((.14, .30), (-.34, .34), (-.34, -.34), (.14, -.30))], float); G0 = np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])
    for j in range(n_):
        q = 2 * pi * (j + r.uniform(-.28, .28)) / n_; e = 1e-3; f = lambda a: np.array([cos(a), sin(a)]) * float(shore(np.array(a))); O = f(q); T_ = f(q + e) - f(q - e); T_ /= np.linalg.norm(T_); N = np.array([T_[1], -T_[0]]); h = atan2(T_[1], T_[0]); at_ = lambda u, v: O + np.multiply.outer(np.asarray(u, float), T_) + np.multiply.outer(np.asarray(v, float), N); np_ = int(r.integers(2, 5)); L_ = r.uniform(80, 125); X, H_, S_ = [], [], []
        for p in range(np_):
            u0 = (p - (np_ - 1) / 2) * 44; c = at_(u0, L_ / 2 - 8); m.box((c[0], c[1], 1.6), (4.6, L_ + 16, 1.0), k['st'], (0, 0, h))
            for sg in (-1, 1): v = np.arange(12, L_ - 3, 7.6); v = v[r.random(len(v)) < .80]; l = r.uniform(9, 17, len(v)); X.append(at_(u0 + sg * (3.6 + l / 2), v)); H_.append(np.full(len(v), h + (pi if sg < 0 else 0))); S_.append(np.c_[l, l * .30, l * .12 + .4])
        X, H_, S_ = np.concatenate(X), np.concatenate(H_), np.concatenate(S_); t_ = r.uniform(0, 1, len(X))
        for V, F, sc_, dz in ((V0, F0, (1, 1, 1), 0), (C0, G0, (1, 1, .85), 1)): w = V[None] * S_[:, None] * sc_ + np.array([0, 0, .1]) + dz * np.stack([0 * S_[:, 0], 0 * S_[:, 0], S_[:, 2]], 1)[:, None]; c, s = np.cos(H_)[:, None], np.sin(H_)[:, None]; w = np.stack([w[..., 0] * c - w[..., 1] * s + X[:, None, 0], w[..., 0] * s + w[..., 1] * c + X[:, None, 1], w[..., 2]], -1); m.raw(w.reshape(-1, 3), (np.arange(len(X))[:, None, None] * len(V) + F).reshape(-1, 4), hullm, np.repeat(np.c_[t_, t_], len(V), 0), False)
        g = np_ * 24 + 26; u = np.linspace(0, 1, 15); a = pi * (1 - u * .80); c = at_(np.cos(a) * g, np.sin(a) ** .8 * (L_ + 34) - 12 * (u < .02)); m.tube(np.c_[c, np.full(15, .6)], 4.2, stone, 6); c = c[-1]; m.revolve([(2.2, 3), (1.5, 15), (2.3, 15.4), (2.3, 16.4), (.1, 19)], k['wh'], (c[0], c[1], 0), 10)
        for u0 in (-34, 4, 40): c = at_(u0 + r.uniform(-5, 5), -30); m.box((c[0], c[1], 6.2), (r.uniform(18, 30), 13, 7.4), k['wh'], (0, 0, h)); m.box((c[0], c[1], 5.4), (31, 13.4, 3.2), material(f'FarRooms{i}', roomm), (0, 0, h)) if u0 == 4 else None
