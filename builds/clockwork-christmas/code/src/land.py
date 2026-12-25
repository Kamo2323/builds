"""The snowy map: terrain with gold contour lines, houses, forest, gold road, lamps, falling snow, fairy lights."""
from core import *
import mats
from mats import pbr, new, Tree, S
rng = np.random.default_rng(11)
def materials():
    def ground(t):
        sn = mats.snow(t, True); p = t.pos(); x, y, z = t.xyz(p); r = (x * x + y * y)._m('SQRT')
        bare = (t.noise(p, .55, 4, .62) + t.noise(p, 3.2, 3) * .16).step(.60, .68); q = t.P(); rr, h = mats.wear(t, p, .05); e = (((x * 26 + (y * 9).sin() * 1.4).sin() * .5 + .5) * .5 + ((y * 26 + (x * 9).sin() * 1.4).sin() * .5 + .5) * .5)
        col = t.mix(t.noise(p, .16, 2).step(.40, .60), (.006, .045, .10), (.010, .13, .13)); en = pbr(t, Base_Color=t.mix(e * .7, tuple([.002, .010, .035]), col), Metallic=.9, Roughness=.30, Normal=t.bump(e, .006, .8), Coat_Weight=.6, Coat_Roughness=rr + .22, Coat_Normal=t.bump(h, .001, .4))
        k = z * 3.2 + t.noise(p, .4, 2) * .5; f = ((k.frac() - .5).abs() < .055) * (z > .10); gd = pbr(t, Base_Color=(1., .62, .24), Metallic=1., Roughness=.28); m1 = t.n('MixShader'); t.links.new(f.k, m1.inputs[0]); t.links.new(en.outputs[0], m1.inputs[1]); t.links.new(gd.outputs[0], m1.inputs[2])
        m = t.n('MixShader'); t.links.new(bare.k, m.inputs[0]); t.links.new(sn.outputs[0], m.inputs[1]); t.links.new(m1.outputs[0], m.inputs[2])
        at = t.n('Attribute'); at.attribute_name = 'warm'; w = S(t.nt, at.outputs['Fac']); em = t.n('Emission'); bo = t.n('Value'); bo.name = 'Streets'; bo.outputs[0].default_value = 1.; t.put(em, Color=t.mix(w.step(.1, 1.1), (1., .20, .03), (1., .46, .13)), Strength=w._m('POWER', 1.5) * 1.1 * S(t.nt, bo.outputs[0]) * (t.noise(p, 38, 4, .7) * .9 + .55)); ad = t.n('AddShader'); t.links.new(m.outputs[0], ad.inputs[0]); t.links.new(em.outputs[0], ad.inputs[1]); return ad
    new('ground', ground)
    new('roadcore', lambda t: (lambda n, v: t.put(n, Color=(1., .50, .13), Strength=v))(t.n('Emission'), t.noise(t.scale(t.pos(), 1.), 5., 2).step(.2, .8) * 1.6 + 1.5))
    def flake(t): a = t.n('BsdfTranslucent'); b = t.n('Emission'); t.put(a, Color=(.95, .97, 1.)); t.put(b, Color=(.62, .76, 1.), Strength=.35); m = t.n('AddShader'); t.links.new(a.outputs[0], m.inputs[0]); t.links.new(b.outputs[0], m.inputs[1]); return m
    new('flake', flake, False); new('roofsnow', lambda t: mats.snow(t))
def terrain(hs, lamps):
    n = 460; a = np.linspace(-40, 40, n); X, Y = np.meshgrid(a, a); H = L.height(X, Y); R = np.hypot(X, Y)
    for k, (fx, amp) in enumerate(((1.1, .06), (2.7, .035), (6.1, .016))): H = H + amp * (np.sin(X * fx + 1.7 * np.sin(Y * fx * .7 + k)) * np.cos(Y * fx * 1.1 + 1.3 * np.sin(X * fx * .6))) * np.clip((L.road_dist(X, Y) - .55) / 1.2, 0, 1)
    dist = lambda c: np.hypot(X - c[0], Y - c[1]); H = np.where(dist(L.TREE) < 3.75, -.45, H); H = np.where(dist(L.LAKE) < 8.9, -.9, H); H = np.where(dist(L.CLOCK) < 4.9, -.45, H); H = H + (rng.random(H.shape) - .5) * .012; keep = R < 39.9; idx = np.full(R.shape, -1); idx[keep] = np.arange(keep.sum()); v = np.stack([X[keep], Y[keep], H[keep]], 1); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); q = q[(q >= 0).all(1)]
    me = D.meshes.new('terrain'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(len(q) * 4); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, len(q) * 4, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); me.materials.append(mats.mat('ground')); me.update(); me.validate()
    G = np.zeros((n, n)); ij = lambda x: np.clip(np.round((np.asarray(x) + 40) / 80 * (n - 1)).astype(int), 0, n - 1)      # light of windows and lamps on the snow, baked once: no lamps to sample, no noise
    def pool(q, r, k):
        g = np.zeros((n, n)); np.add.at(g, (ij([a[1] for a in q]), ij([a[0] for a in q])), 1.); sg = r / 80 * (n - 1); x = np.arange(-int(sg * 4) - 1, int(sg * 4) + 2); w = np.exp(-np.abs(x) / sg * 1.6); g = np.apply_along_axis(lambda m: np.convolve(m, w, 'same'), 0, g); return k * np.apply_along_axis(lambda m: np.convolve(m, w, 'same'), 1, g)
    G = pool(hs, .26, .55) + pool(lamps, .36, 1.5) + .75 * np.exp(-np.maximum(L.road_dist(X, Y) - .33, 0) / .34); G = G / (1 + .45 * G); at = me.attributes.new('warm', 'FLOAT', 'POINT'); at.data.foreach_set('value', G[keep].astype(np.float32)); put('terrain', me)
# ------------------------------------------------------------------ houses
def snowcap(w, d, h, th, over=.05):
    """Snow on a gable roof: thick, rounded at the eaves, uneven. w across the ridge, d along it, h ridge height above the eaves."""
    def f(u, v):
        s = 2 * u - 1; q = 2 * v - 1; A, B = abs(s), abs(q); x = s * (w / 2 + over); y = q * (d / 2 + over); lump = sin(x * 8 + y * 5 + th * 90) * cos(y * 9 - x * 4 + th * 40); e = max((1 - A ** 7) * (1 - B ** 9), 0); roll = max(A - .80, 0) / .20
        return (x * (1 + .020 * sin(pi * min(roll, 1))), y, h * (1 - A ** 1.06) - .030 * roll ** 2 + .010 * (1 - A) + th * (.95 + .26 * lump + .20 * A) * e ** .36 + .004)
    return join(grid(f, 26, 20))
def house(kind, seed):
    """A small market-town house, about 0.55 wide: timber frame, shutters, warm rooms, chimney, icicles, thick snow."""
    r = random.Random(seed); PANES = []; g = Geo(); w, d, h = r.uniform(.40, .56), r.uniform(.42, .66), r.uniform(.34, .72); rh = w * r.uniform(.55, .95); wall = f'house{kind}'; tw = .022
    g.add(box(w + .05, d + .05, .06, .012, (0, 0, .02)), 'steel'); prof = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + rh), (-w / 2, h)]; P = np.array(prof)
    v = np.array([(x, s * d / 2, z) for s in (-1, 1) for x, z in prof]); g.add((v, [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5]] + [[i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5] for i in range(5)]), wall)
    beam = 'walnut' if kind % 3 else 'brassdark'
    for s in (-1, 1):
        y = s * (d / 2 + .006)
        for x in (-w / 2 + tw / 2, w / 2 - tw / 2): g.add(box(tw, tw, h, .004, (x, y, h / 2)), beam)
        for z in (h * .5, h): g.add(box(w, tw, tw, .004, (0, y, z)), beam)
        g.add(tube([(0, y, h), (0, y, h + rh * .92)], tw * .5, 4), beam); g.add(tube([(-w * .27, y, h), (0, y, h + rh * .55), (w * .27, y, h)], tw * .45, 4), beam)
        for q in (-1, 1): g.add(tube([(q * w / 2, y, h - .01), (0, y, h + rh + .0)], tw * .7, 5), 'gold' if kind in (2, 6, 4) else beam); 
    def win(x, y, z, a, ww, hh, sh=True):
        M = loc(x, y, z) @ rz(a); PANES.append((a, ww, hh, r.random())); g.add((np.array([(-ww / 2, -.004, -hh / 2), (ww / 2, -.004, -hh / 2), (ww / 2, -.004, hh / 2), (-ww / 2, -.004, hh / 2)]), [[0, 1, 2, 3]]), 'room', M)
        for q in (-1, 1): g.add(box(.010, .014, hh + .02, .002, (q * ww / 2, -.010, 0)), 'ivory', M); g.add(box(ww + .02, .014, .010, .002, (0, -.010, q * hh / 2)), 'ivory', M)
        g.add(box(.006, .010, hh, .001, (0, -.009, 0)), 'ivory', M); g.add(box(ww, .010, .006, .001, (0, -.009, hh * .1)), 'ivory', M); g.add(box(ww + .05, .035, .016, .005, (0, -.018, -hh / 2 - .012)), 'roofsnow', M)
        if sh:
            for q in (-1, 1): g.add(box(ww * .42, .010, hh, .002, (q * ww * .74, -.012, 0)), ('emerald', 'ruby', 'navy', 'teal')[(kind + seed) % 4], M)
    fl = 2 if h > .48 else 1
    for s, a in ((-1, 0), (1, pi)):
        for k in range(fl):
            z = h * (k + .52) / fl
            if k == 0 and s == -1:
                g.add(box(.10, .02, .17, .004, (0, -d / 2 - .008, .10)), ('ruby', 'emerald', 'navy')[seed % 3]); g.add(ball(.006, 6, (.03, -d / 2 - .022, .10)), 'gold'); g.add(tube(ring_pts(.028, 10), .008, 5, True), 'emerald', loc(0, -d / 2 - .024, .145) @ rx(pi / 2)); xs = (-w * .31, w * .31)
                g.add(box(.17, .09, .014, .004, (0, -d / 2 - .045, .205)), 'roofsnow'); g.add(ball(.014, 8, (.075, -d / 2 - .035, .165)), 'warm2')
            else: xs = (-w * .24, w * .24)
            for x in xs: win(x, s * (d / 2 + .002), z, a, .072, .10, len(xs) == 2 and w > .46)
        win(0, s * (d / 2 + .002), h + rh * .30, a, .06, .075, False)
    for s, a in ((-1, -pi / 2), (1, pi / 2)):
        for k in range(fl):
            for y in ((-d * .26, d * .26) if d > .5 else (0,)): win(s * (w / 2 + .002), y, h * (k + .52) / fl, a, .075, .10)
        for y in (-d / 2 + .02, 0, d / 2 - .02): g.add(box(tw, tw, h, .004, (s * (w / 2 + .004), y, h / 2)), beam)
    sl = atan2(rh, w / 2); ln = hypot(rh, w / 2) + .07
    for s in (-1, 1): g.add(box(ln, d + .12, .022, .005), ('navy_s', 'ruby_s', 'emerald_s', 'brassdark')[seed % 4], loc(s * (w / 4 + .02 * cos(sl)), 0, h + rh / 2 + .006) @ ry(s * sl))
    g.add(move(snowcap(w + .06, d + .06, rh + .03, r.uniform(.05, .085)), loc(0, 0, h - .0)), 'roofsnow')
    cx, cy = r.choice((-1, 1)) * w * .22, r.uniform(-.25, .25) * d; g.add(box(.075, .075, rh * .7 + .16, .006, (cx, cy, h + rh * .55)), 'house7'); g.add(box(.095, .095, .02, .004, (cx, cy, h + rh * .9 + .08)), 'steel'); g.add(ball(.055, 10, (cx, cy, h + rh * .9 + .092), .6), 'roofsnow')
    for i in range(16): y = (i / 15 - .5) * (d + .08); q = (-1) ** i; g.add(lathe([(0, -r.uniform(.03, .085)), (.0065, 0)], 5), 'gemice', loc(q * (w / 2 + .062), y, h - .052))
    for i in range(12): a = TAU * i / 12; g.add(ball(r.uniform(.05, .10), 8, (cos(a) * (w / 2 + .03), sin(a) * (d / 2 + .03), .0), .45), 'roofsnow') if abs(sin(a) + 1) > .15 else None
    # strings of tiny lights along gables and eaves
    hue = ('eave0', 'eave0', 'eave0', 'mix')[seed % 4]; bulbs = [(q * u_ * (w / 2 + .055), s * (d / 2 + .085), h + rh * (1 - u_) - .005) for s in (-1, 1) for q in (-1, 1) for u_ in np.linspace(.06, 1, 7)] + [(q * (w / 2 + .085), y, h - .055) for q in (-1, 1) for y in np.linspace(-d / 2, d / 2, 8)]
    for i, c in enumerate(bulbs): g.add(ball(.0095, 6, c, 1.25), hue if hue != 'mix' else f'eave{i % 4}')
    me = g.mesh('house'); n = len(me.vertices); wu, wt, ws = np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.ones((n, 3), np.float32); k = [m.name for m in me.materials].index('room'); ps = [p for p in me.polygons if p.material_index == k]
    for p, (a, ww, hh, rid) in zip(ps, PANES):
        for vi, (sx, sz) in zip(sorted(p.vertices), ((-1, -1), (1, -1), (1, 1), (-1, 1))): wu[vi] = (sx * ww / 2, sz * hh / 2, rid); wt[vi] = (cos(a), sin(a), 0); ws[vi] = (ww / 2, hh / 2, 0)
    for nm, A in (('wu', wu), ('wt', wt), ('ws', ws)): me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', A.ravel())
    return me
def fir_mesh(seed, snow=.6):
    """Little fir: bent blades in tiers, enamel and brass, snow on the boughs."""
    r = random.Random(seed); g = Geo(); H = r.uniform(.75, 1.15); g.add(tube([(0, 0, 0), (0, 0, H)], [.03, .006], 6), 'walnut'); n = 8
    for k in range(n):
        u = k / (n - 1); z = H * (.16 + .80 * u); R = H * (.34 * (1 - u) ** .85 + .035); m = 11 - k // 2; a0 = r.random() * 6
        for i in range(m):
            a = a0 + TAU * i / m + r.uniform(-.1, .1); q = R * r.uniform(.86, 1.1); f = lambda p, v, q=q: (q * v, (p - .5) * q * .62 * (1 - v) ** .6 * (.4 + min(v * 4, .6)), -.42 * q * v * v - abs(p - .5) * q * .16); g.add(grid(f, 2, 4), 'firgreen' if seed % 4 else 'emerald', loc(0, 0, z) @ rz(a))
            if r.random() < snow: g.add(grid(lambda p, v, q=q: (q * (.12 + .74 * v), (p - .5) * q * .36 * (1 - v * .55), -.42 * q * (.12 + .74 * v) ** 2 + .020 * (1 - (2 * p - 1) ** 2) * (1 - (2 * v - 1) ** 4) + .003), 2, 3), 'roofsnow', loc(0, 0, z) @ rz(a))
    g.add(ball(.02, 8, (0, 0, H + .01)), 'gold'); return g.mesh('fir')
def place():
    """Kept in work/place.npz until layout.py or this file changes."""
    import hashlib; key = hashlib.md5((ROOT / 'src/layout.py').read_bytes() + (ROOT / 'src/land.py').read_bytes()[:200000].split(b'def place_()')[1].split(b'def road()')[0]).hexdigest(); c = WORK / 'place.npz'
    if c.exists():
        z = np.load(c)
        if str(z['key']) == key: return z['h'], z['f']
    h, f = place_(); np.savez(c, key=key, h=np.array(h), f=np.array(f)); return h, f
def place_():
    """Positions for houses and firs. Houses stand in rings and streets around the places and in small villages, firs fill the hills."""
    HS = []; used = {}; cell = .42
    def free(x, y, r):
        i, j = int(x // cell), int(y // cell); n = int(r // cell) + 2
        for a in range(i - n, i + n + 1):
            for b in range(j - n, j + n + 1):
                for q in used.get((a, b), ()):
                    if hypot(q[0] - x, q[1] - y) < r + q[2]: return False
        return True
    def add(x, y, a, k, s, r):
        used.setdefault((int(x // cell), int(y // cell)), []).append((x, y, r)); HS.append((x, y, a, k, s))
    gg = np.linspace(-40, 40, 801); RD = L.road_dist(*np.meshgrid(gg, gg)); rd = lambda x, y: RD[int(round((y + 40) * 10)), int(round((x + 40) * 10))]
    ok = lambda x, y, m=.95: hypot(x, y) < 37.5 and rd(x, y) > m and hypot(x - L.LAKE[0], y - L.LAKE[1]) > 10.6 and not (abs(x - L.SHOP[0]) < 9.9 and -5.2 < y - L.SHOP[1] < 3.4) and hypot(x, y) > 5.9 and hypot(x - L.TREE[0], y - L.TREE[1]) > 4.5
    CA = L.camera()[::4]; CA = CA[CA[:, 2] < 6.5]; cams = CA[:, :3]; sight = [(c + (g - c) * q, 1.45 + 1.0 * (1 - q)) for c, g in zip(CA[:, :3], CA[:, 3:6]) for q in (0, .12, .25, .4, .55)]; SP = np.array([p for p, _ in sight]); SR = np.array([r for _, r in sight])
    def front(x, y): a = degrees(atan2(y - L.TREE[1], x - L.TREE[0])); return -84 < a < -22 and hypot(x - L.TREE[0], y - L.TREE[1]) < 10.8
    def clear(x, y, r):      # nothing tall may stand near the lens or between the lens and what it looks at
        g = float(L.height(x, y)); d = np.hypot(SP[:, 0] - x, SP[:, 1] - y); return not np.any((d < SR * r / .9) & (SP[:, 2] < g + 1.75))
    for c, r0, r1, gap in ((L.TREE, 4.75, 12.5, .80), (L.CLOCK, 6.2, 11.5, .82)):
        r = r0
        while r < r1:
            n = int(TAU * r / .78); st = rng.random()
            for i in range(n):
                a = TAU * (i + st) / n
                if (a * 180 / pi) % 45 < 100 / r and r > r0 + .1: continue
                x, y = c[0] + (r + rng.normal(0, .06)) * cos(a), c[1] + (r + rng.normal(0, .06)) * sin(a)
                if ok(x, y) and not front(x, y) and free(x, y, .30) and clear(x, y, .9) and rng.random() < (1.0 if r < r0 + 3 else .72): add(x, y, a - pi / 2 + rng.normal(0, .07), 0, rng.uniform(.88, 1.15) * (1 if r < r0 + 1 else 1.12), .33)
            r += gap * rng.uniform(.95, 1.2)
    for k in range(26000):
        x, y = rng.uniform(-38, 38, 2); d = sin(x * .23 + 2) * cos(y * .27 - 1) + .5 * sin(x * .5 - y * .3); 
        if len(HS) > 1500: break
        if d > .28 and ok(x, y) and not front(x, y) and free(x, y, .42) and clear(x, y, 1.0): add(x, y, round((atan2(y, x)) / .5) * .5 + rng.normal(0, .1), 0, rng.uniform(.85, 1.15), .36)
    houses = list(HS); HS.clear(); n = 0
    for k in range(60000):
        x, y = rng.uniform(-39, 39, 2)
        if len(HS) > 5200: break
        d = sin(x * .23 + 2) * cos(y * .27 - 1) + .5 * sin(x * .5 - y * .3)
        if (d < .45 or rng.random() < .12) and ok(x, y, .62) and hypot(x, y) < 38.6 and free(x, y, .20) and clear(x, y, .55): add(x, y, rng.random() * 6, 1, rng.uniform(.55, 1.25), .17)
    return houses, list(HS)
def road():
    g = Geo()
    for P in (L.ROAD1, L.ROAD2, L.ROAD3):
        q = np.arange(0, P.len, .09); C = np.array([P.at(x) for x in q]); N = np.array([P.dir(x) for x in q]); N = np.stack([-N[:, 1], N[:, 0]], 1); z = .055
        strip = lambda a, b, za, zb: (np.array([(*(c + n * s), zz) for c, n in zip(C, N) for s, zz in ((a, za), (b, zb))]), [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2][::-1] for i in range(len(q) - 1)])
        prof = [(-.33, -.03), (-.33, .05), (-.30, .075), (-.235, .075), (-.215, .05), (-.215, .035)]
        for s in (1, -1):
            for (a, za), (b, zb) in zip(prof, prof[1:]): f = strip(a, b, za, zb) if s == 1 else strip(-b, -a, zb, za); g.add(f, 'gold')
        g.add(strip(-.215, .215, .035, .035), 'roadcore')
        for i in range(0, len(q), 5): c, n = C[i], N[i]; a = atan2(n[1], n[0]); g.add(box(.46, .035, .022, .005), 'goldsatin', loc(c[0], c[1], .045) @ rz(a))
        for i in range(2, len(q), 7):
            for s in (-1, 1): c = C[i] + N[i] * s * .268; g.add(ball(.022, 8, (c[0], c[1], .078)), 'pearl' if (i // 7) % 2 else 'gemruby')
    g.make('road')
def lamp_mesh():
    g = Geo().add(lathe([(0, 0), (.05, 0), (.05, .02), (.022, .05), (.012, .10), (.010, .50), (.022, .52), (.028, .53), (0, .53)], 12), 'brassdark'); g.add(ball(.032, 12, (0, 0, .575)), 'warm2'); g.add(lathe([(.045, .61), (.03, .635), (0, .66)], 8), 'gold'); g.add(ball(.045, 10, (0, 0, .635), .55), 'roofsnow')
    for i in range(4): a = TAU * i / 4 + .4; g.add(tube([(.026 * cos(a), .026 * sin(a), .53), (.043 * cos(a), .043 * sin(a), .615)], .004, 4), 'brassdark')
    return g.mesh('lamp')
def flakes():
    """Falling snow around each low camera stretch, one cloud for each stretch. The one at the tree is timed by loop_t so the film loops."""
    def cloud(name, c, size, n, seed):
        r = np.random.default_rng(seed); o3 = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, .5), (0, 0, -.5)]); fs = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]; p = r.uniform(-.5, .5, (n, 3)) * size; s = r.uniform(.006, .016, n) * r.choice([1, 1, 1.6], n); v = (p[:, None] + o3[None] * s[:, None, None]).reshape(-1, 3); me = D.meshes.new(name); me.from_pydata(v.tolist(), [], [[i * 6 + q for q in f] for i in range(n) for f in fs]); me.materials.append(mats.mat('flake')); return put(name, me, loc(*c))
    for name, c, size, n, tc, f0, f1 in (('snow_tree', L.TREE, (24, 24, 20), 5200, 0, 0, 262), ('snow_lake', L.LAKE, (26, 26, 24), 4200, 14, 240, 440), ('snow_shop', L.SHOP + [0, -6, 0], (26, 22, 16), 4200, 22, 400, 625), ('snow_mid', L.CLOCK, (30, 30, 60), 9000, 35, 738, 930)):
        o = cloud(name, c, size, n, len(name)); fn = lambda f, c=c, size=size, tc=tc, name=name: (lambda t: loc(c[0] + .5 * sin(t * .5), c[1] + .4 * cos(t * .41), size[2] * .42 - .62 * (t - tc)))(L.loop_t(f) if name == 'snow_tree' else f / FPS); anim(o, fn, f0, f1, 2, wrap='end' if name == 'snow_tree' else None); show(o, f0, f1) if f0 else None
        if name == 'snow_tree':
            for f, h in ((0, False), (f1, True), (1042, False)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f); o.hide_viewport = h; o.keyframe_insert('hide_viewport', frame=f)
def build():
    materials(); new('firgreen', lambda t: pbr(t, Base_Color=t.mix(t.rnd(), (.006, .055, .035), (.015, .11, .05)), Metallic=.35, Roughness=.42, Coat_Weight=.3)); hs, fs = place(); HM = [house(i % 8, i * 7 + 1) for i in range(14)]; z = lambda x, y: float(L.height(x, y)); Z = L.height(np.array([h[0] for h in hs]), np.array([h[1] for h in hs])); r = random.Random(5)
    scatter('houses', HM, [loc(x, y, zz - .02) @ rz(a) @ sc(s) for (x, y, a, k, s), zz in zip(hs, Z)], [r.randrange(14) for _ in range(len(hs))]); FM = [fir_mesh(i, .35 + .12 * i) for i in range(5)]; Z = L.height(np.array([h[0] for h in fs]), np.array([h[1] for h in fs])); scatter('firs', FM, [loc(x, y, zz - .03) @ rz(a) @ sc(s) for (x, y, a, k, s), zz in zip(fs, Z)], [r.randrange(5) for _ in range(len(fs))]); road(); LM = []
    for P in (L.ROAD1, L.ROAD2, L.ROAD3):
        for i, q in enumerate(np.arange(.6, P.len, 1.25)): c = P.at(q); d = P.dir(q); s = 1 if i % 2 else -1; LM.append(loc(c[0] - d[1] * s * .62, c[1] + d[0] * s * .62, 0) @ sc(1.15))
    CA = L.camera()[::4]; far = lambda M: np.min(np.linalg.norm(CA[:, :3] - np.array(M.translation) - (0, 0, .5), axis=1)) > 3.2
    for c, R, n in ((L.TREE, 4.25, 22), (L.CLOCK, 5.5, 20)):
        for i in range(n): a = TAU * (i + .5) / n; p = (c[0] + R * cos(a), c[1] + R * sin(a)); LM.append(loc(*p, 0)) if float(L.road_dist(np.array([p[0]]), np.array([p[1]]))[0]) > .5 else None
    LM = [M for M in LM if far(M)]; scatter('lamps', [lamp_mesh()], LM); terrain(hs, [M.translation for M in LM]); g = Geo(); pts = []
    for h in hs[::2]: pts.append((h[0] + r.uniform(-.5, .5), h[1] + r.uniform(-.5, .5)))      # small lights on strings and sledges between the houses
    B = [Geo().add(ball(.020, 8), m).mesh('fairy') for m in ('eave0', 'eave0', 'eave1', 'eave3')]; ZZ = L.height(np.array([p[0] for p in pts]), np.array([p[1] for p in pts])); scatter('fairy', B, [loc(p[0], p[1], zz + r.uniform(.12, .5)) for p, zz in zip(pts, ZZ)], [r.choice((0, 0, 0, 1, 1, 2, 3)) for _ in pts]); flakes(); print('INFO houses', len(hs), 'firs', len(fs))
