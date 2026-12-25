"""The Great Tree: bauble, poinsettia, jewelled medallion, fir that unfolds, garland rail, star."""
from core import *
import look, mats
from mats import pbr, new
C = V(L.TREE); lt = L.loop_t
Z = .92 + (4.80 - .92) * np.linspace(0, 1, L.TREE_TIERS) ** .90       # final height of each tier
RT = 2.10 * (1 - np.linspace(0, 1, L.TREE_TIERS)) ** .84 + .46       # reach of the boughs of each tier
NT = [14, 14, 13, 13, 12, 11, 11, 10, 9, 8, 7]
# ------------------------------------------------------------------ poinsettia
def petal_fn(Lg, W, curl=.18, fold=.30, wave=.03):
    """Leaf along +x with a pointed tip, folded along its middle, tip curling."""
    def f(u, v):
        s = 2 * u - 1; w = W * max(sin(pi * v ** .72), 0) ** .8 * (1 - .22 * v) * (1 + .10 * sin(v * 15 + 1) * (1 - v)) + 1e-4; x = Lg * v; z = Lg * (curl * v * v - curl * 1.45 * v ** 4) + abs(s) ** 1.25 * w * fold + wave * Lg * sin(v * 9 + s * 2) * abs(s); return (x, s * w, z)
    return f
def petal(Lg, W, skin, back='goldsatin', veins=6, curl=.18, fold=.30, gems=None):
    """Enamel petal with gold rim, middle rib and cloisonne veins on a gold back."""
    g = Geo(); f = petal_fn(Lg, W, curl, fold); up = lambda u, v, h: tuple(np.array(f(u, v)) + (0, 0, h)); g.add(sheet(f, 14, 34, .006), skin); g.add(move(sheet(lambda u, v: f(u, v), 10, 24, .008), loc(0, 0, -.0068)), back)
    rim = [f(0, j / 40) for j in range(1, 40)] + [f(1, 1 - j / 40) for j in range(0, 40)]; g.add(tube(rim, .0058 * (Lg / .7) ** .3, 6, True), 'gold'); g.add(tube([up(.5, j / 24, .002) for j in range(25)], [.011 * (1 - .8 * j / 24) * (Lg / .7) for j in range(25)], 6), 'gold')
    for s in (-1, 1):
        for i in range(veins):
            v0 = .10 + .66 * i / veins; g.add(tube([up(.5 + s * .44 * q, v0 + .20 * q ** 1.25, .0018) for q in np.linspace(0, 1, 9)], [.0040 * (1 - .65 * q) for q in np.linspace(0, 1, 9)], 5), 'gold')
            if gems and i % 2 == 0: p = up(.5 + s * .44, v0 + .20, .004); g.add(ball(.0095, 10, p), gems)
    return g.mesh('petal')
OPEN0, OPEN1 = -1.35, 2.7      # seconds in which the flower opens
def poinsettia(H):
    """Three rings of petals on hinges around the cup, attached to the empty H whose origin is the middle of the bauble."""
    rows = [(n, Lg * SF, W * SF, *q) for n, Lg, W, *q in [(6, 1.02, .235, 'emerald_v', -13, 52, .10, -.215, 'gold'), (8, .82, .20, 'ruby_v', -5, 60, .115, -.195, 'pearl'), (8, .60, .165, 'ruby_v', 5, 66, .125, -.175, 'gold')]]
    for k, (n, Lg, W, skin, lo, hi, r, z, gm) in enumerate(rows):
        me = [petal(Lg * q, W * p, skin, gems=gm, curl=c) for q, p, c in ((1, 1, .18), (.94, 1.08, .24), (1.05, .94, .13))]
        for i in range(n):
            a = TAU * (i + .5 * (k % 2)) / n + .13 * k + rad(-90); front = .5 + .5 * cos(a + rad(90)); o = put('petal', me[(i * 2 + k) % 3], None, H); tw = .10 * sin(i * 2.4 + k)
            def fn(f, a=a, front=front, lo=lo, hi=hi, r=r, z=z, k=k, tw=tw, i=i):
                t = lt(f); s = OPEN0 - .1 + (1 - front) * .12 + (2 - k) * .06; x = lin(t, s, s + 1.35 + 2.5 * (1 - front) + .2 * sin(i * 1.7)) if t < 7 else 1; q = 1 - (1 - x) ** 2.3; e = hi + 18 + (lo + 15 * (1 - front) - hi - 18) * q; t1 = .03 + .13 * (2 - k) + .10 * ((i * 3) % n) / n; b = lock(t, t1, t1 + 2.1, n=.10) if 0 < t < 7 else float(t >= 7); e += (lo - (4, 11, 4)[k] + (12, 20, 24)[k] * (1 - front) - e) * b; return rz(a) @ loc(r, 0, z) @ ry(-rad(e)) @ rx(tw)
            anim(o, fn, 0, 80, wrap='end')
            one(tube([(0, -.028, 0), (0, .028, 0)], .012, 10), 'brass', 'pin', rz(a) @ loc(r - .004, 0, z - .004), H)
    g = Geo(); g.add(lathe([(0, -.30), (.10, -.30), (.13, -.28), (.10, -.25), (.095, -.20), (.135, -.175), (.15, -.15), (.142, -.135), (.128, -.142), (.10, -.172), (0, -.178)], 48), 'gold')
    for i in range(8): a = TAU * i / 8 + .2; g.add(tube([(cos(a) * q, sin(a) * q, z) for q, z in ((.13, -.16), (.158, -.135), (.170, -.105), (.166, -.082))], [.011, .010, .008, .005], 8), 'gold'); g.add(ball(.010, 12, (cos(a) * .168, sin(a) * .168, -.080)), 'gold')
    for i in range(24): a = TAU * i / 24; g.add(ball(.0095, 10, (cos(a) * .148, sin(a) * .148, -.150)), 'pearl' if i % 2 else 'gemruby')
    g.make('cup', None, H); h = Geo()
    for i in range(16):      # tiny golden buds between the inner petals, as in the real flower
        a = TAU * i / 16 + .1; r = .185 + .018 * (i % 2); h.add(tube([(cos(a) * .12, sin(a) * .12, -.15), (cos(a) * r, sin(a) * r, -.09 + .02 * (i % 3))], .004, 6), 'gememerald'); h.add(ball(.015, 12, (cos(a) * r, sin(a) * r, -.082 + .02 * (i % 3))), 'gold'); h.add(ball(.008, 8, (cos(a) * r * 1.02, sin(a) * r * 1.02, -.068 + .02 * (i % 3))), 'gemruby')
    h.make('buds', None, H)
# ------------------------------------------------------------------ bauble
def bauble():
    R = L.RB; me = Geo().add(ball(R, 96), 'bglass').add((lambda g: (g[0], [q[::-1] for q in g[1]]))(ball(R * .945, 96)), 'bglass').mesh('glass'); B = put('Bauble', None)
    P = np.array([L.bauble(f) for f in range(NF + 1)]); q = Quaternion(); Qs = [q.copy()]; roll = lambda t: T['drop'] < t < T['train0'] or T['train1'] < t < T['launch'] - .9
    for f in range(1, NF + 1):
        d = V(P[f] - P[f - 1]); t = f / FPS
        if f >= L.SWAP: q = Quaternion()
        elif roll(t) and d.length > 1e-4: ax = V((0, 0, 1)).cross(d); q = Quaternion(ax.normalized(), min(ax.length / R, 2.3)) @ q if ax.length > 1e-5 else q
        elif t >= T['train0']: q = q.slerp(Quaternion(), .12)      # comes to rest upright in the wagon and in the sleigh
        Qs.append(q.copy())
    B.rotation_mode = 'QUATERNION'; Q2 = []; last = None
    for x in Qs:
        x = x.copy()
        if last and last.dot(x) < 0: x.negate()
        last = x; Q2.append(tuple(x))
    fr = np.arange(NF + 1); curves(B, 'location', fr, P); curves(B, 'rotation_quaternion', fr, Q2)
    o = put('glass', me, None, B); o.visible_shadow = False; o = one((lambda g: g)(ball(R * .93, 64)), 'bback', 'back', None, B); o.visible_shadow = False
    g = Geo(); z0 = -.105; g.add(tube([(0, 0, z0), (0, 0, .095)], .006, 8), 'gold')
    for k in range(7):      # the tiny golden tree
        u = k / 6; z = z0 + .032 + .125 * u; r = .084 * (1 - u) ** .85 + .018; n = 10 - k // 2
        for i in range(n): a = TAU * i / n + k * .4; g.add(sheet(lambda p, v, r=r: (r * v, (p - .5) * r * .95 * (1 - v) ** .7 * (1 if v > 0 else .3) + 0, -.030 * v * v - abs(p - .5) * .012), 4, 5, .002), 'bgold', loc(0, 0, z) @ rz(a)); g.add(ball(.0044, 8, (r * cos(a), r * sin(a), z - .030)), ('bruby_', 'bspark', 'bspark')[(i + k) % 3])
    # the star: a small faceted gold star on a socket at the tip of the trunk
    g.add(lathe([(.0075, .088), (.0095, .092), (.0055, .098), (.0042, .114), (0, .115)], 14), 'bgold'); SV = [((.027 if i % 2 == 0 else .0112) * sin(TAU * i / 10), 0, .121 + (.027 if i % 2 == 0 else .0112) * cos(TAU * i / 10)) for i in range(10)]; g.add((np.array(SV + [(0, -.0092, .121), (0, .0092, .121)]), [[i, (i + 1) % 10, 10][::-1] for i in range(10)] + [[i, (i + 1) % 10, 11] for i in range(10)]), 'bstar', None, True)
    g.make('tinytree', sc(1.16) @ loc(0, 0, .010), B)
    s = Geo().add(grid(lambda u, v: ((.142 * v) * cos(TAU * u), (.142 * v) * sin(TAU * u), z0 + .016 - .026 * v * v + .006 * sin(u * 31) * v * (1 - v) * 4), 48, 10), 'snow').make('mound', None, B)
    rng = np.random.default_rng(3)
    for k in range(5):      # drifting snow in the ball, five loose clouds that turn at different speeds
        g = Geo(); n = 0
        while n < 38:
            p = rng.uniform(-1, 1, 3) * R * .84
            if np.linalg.norm(p) < R * .84 and p[2] > z0 + .03: g.add(ball(rng.uniform(.0014, .0032), 6, p), 'bflake'); n += 1
        e = g.make('drift', None, B); ax = V(rng.uniform(-.35, .35, 2).tolist() + [1]).normalized(); w = (1, -1, 1, 1, -1)[k] * (2 + k % 3) / 45 * 1.0; tn = (2, 3, 2, 1, 3)[k]; g_ = lambda t: 1 - (1 - lin(t, -.9, 3.9)) ** 2.6; anim(e, lambda f, ax=ax, w=w, tn=tn, k=k: loc(0, 0, .006 * sin(TAU * f / NF * (3 + k))) @ Matrix.Rotation(TAU * (w * f / FPS + tn * (g_(lt(f)) - g_(0))), 4, ax), 0, NF)      # the snow is stirred up at the start and settles
    for p, w, c, r in (((0, -.10, .10), .10, (1, .62, .28), .012), ((.06, .06, .05), .11, (1, .50, .18), .02), ((0, 0, -.06), .05, (.4, .6, 1.), .03)): o = bulb(p, w, c, r, 'inner', B); o.visible_glossy = o.visible_transmission = False
    b = bulb((0, 0, .02), .5, (1, .16, .08), .15, 'travel', B); curves(b.data, 'energy', [0, T['drop'] * 24, T['drop'] * 24 + 12, L.SWAP - 1, L.SWAP], [0, 0, 26, 26, 0]); return B
# ------------------------------------------------------------------ medallion
def medallion():
    R0 = put('Medallion', None, loc(*C)); g = Geo()
    g.add(lathe([(0, -.35), (2.92, -.35), (2.98, -.30), (2.98, .00), (2.93, .05), (2.86, .06), (2.84, .045), (2.80, .045), (2.78, .07), (2.70, .07), (2.68, .05), (2.02, .05), (2.0, .02), (1.98, -.16), (1.12, -.16), (1.10, .02), (1.08, .05), (0, .05)], 160), 'brassdark'); g.add(disc(2.66, .045, .008, 160, 2.06), 'navy_m', loc(0, 0, .045)); g.add(disc(1.06, .03, .006, 128), 'ruby', loc(0, 0, .045))
    for r, w in ((2.945, .022), (2.74, .016), (2.62, .012), (2.09, .014), (1.99, .022), (1.11, .024), (.98, .012)): g.add(tube(ring_pts(r, 160, .072 if r < 2.95 else .055), w, 8, True), 'gold')
    for i in range(120): a = TAU * i / 120; g.add(box(.10 if i % 5 else .17, .010, .010, .002), 'silver', rz(a) @ loc(2.53 if i % 5 else 2.50, 0, .092))
    for i in range(24):      # holly leaves with ruby berries around the enamel ring
        a = TAU * i / 24; o = [(x * .20, y * .20) for x, y in ((-.85, 0), (-.62, .20), (-.55, .42), (-.28, .27), (-.08, .50), (.14, .27), (.38, .40), (.50, .16), (.95, 0), (.50, -.16), (.38, -.40), (.14, -.27), (-.08, -.50), (-.28, -.27), (-.55, -.42), (-.62, -.20))]
        g.add(plate([o], .035, .010, 2), 'emerald' if i % 2 else 'gold', rz(a) @ loc(2.29, 0, .085)); g.add(ball(.026, 14, (2.135 * cos(a), 2.135 * sin(a), .115)), 'gemruby'); g.add(tube(ring_pts(.028, 14, .10), .006, 6, True), 'gold', loc(2.135 * cos(a), 2.135 * sin(a), 0)); b = a + TAU / 48; g.add(ball(.020, 12, (2.42 * cos(b), 2.42 * sin(b), .10)), 'pearl')
    for i in range(72): a = TAU * i / 72; g.add(ball(.027, 12, (2.74 * cos(a), 2.74 * sin(a), .088)), ('pearl', 'gemruby', 'pearl', 'gememerald')[i % 4])
    for i in range(36): a = TAU * i / 36; g.add(screw(.030, .018), 'bluesteel', loc(2.895 * cos(a), 2.895 * sin(a), .058) @ rz(a * 3))
    for i in range(8): a = TAU * (i + .5) / 8; g.add(plate([[(1.10, -.05), (1.99, -.085), (1.99, .085), (1.10, .05)]], .05, .012), 'goldsatin', rz(a) @ loc(0, 0, .01)); g.add(screw(.034, .02), 'bluesteel', loc(1.88 * cos(a), 1.88 * sin(a), .06)); g.add(ball(.03, 14, (1.24 * cos(a), 1.24 * sin(a), .07)), 'gemruby')
    g.make('medallion', None, R0); K = NF / FPS
    def turn(o, M, teeth, d, z=0): w = d * 42. / teeth / 3.75; w = round(w * K) / K; anim(o, lambda f: M @ rz(TAU * w * tick(f / FPS, .125, .6)), 0, NF, 1)
    o = one(gear(1.27, 72, .05, 0, .5, .80, None, .006, .84), 'gold', 'sun', None, R0); turn(o, loc(0, 0, -.10), 72, 1)
    kinds = ['copper', 'brass', 'bluesteel', 'steel', 'copper', 'goldsatin', 'brass', 'bluesteel']; G = [Geo().add(gear(.31, 18, .045, 5, .25), k).add(disc(.055, .05, .01, 24), 'gold', loc(0, 0, .02)).add(ball(.026, 14, (0, 0, .075)), 'gemruby').mesh('planet') for k in kinds]
    for i in range(8): a = TAU * i / 8; o = put('planet', G[i], None, R0); turn(o, loc(1.59 * cos(a), 1.59 * sin(a), -.10) @ rz(a + pi / 18), 18, -1)
    G2 = [Geo().add(gear(.20, 14, .03, 4, .3), k).add(screw(.05, .02), 'bluesteel', loc(0, 0, .03)).mesh('small') for k in ('gold', 'steel')]
    for i in range(8): a = TAU * (i + .27) / 8; o = put('small', G2[i % 2], None, R0); turn(o, loc(1.70 * cos(a), 1.70 * sin(a), -.155), 14, 1)
    one(gear(3.16, 150, .09, 0, .5, .93, .055, .010, .935), 'gold', 'rim', None, R0); o = D.objects['rim']; turn(o, loc(0, 0, -.06), 300, 1); g = Geo()
    for i in range(12): a = TAU * i / 12; g.add(plate([[(3.32, -.10), (3.62, -.16), (3.74, 0), (3.62, .16), (3.32, .10)]], .05, .012), 'goldsatin', rz(a) @ loc(0, 0, .0)); g.add(ball(.04, 16, (3.55 * cos(a), 3.55 * sin(a), .055)), 'gememerald' if i % 2 else 'gemruby')
    g.add(disc(3.78, .05, .015, 160, 3.24), 'walnut', loc(0, 0, -.045)); g.add(tube(ring_pts(3.78, 160, .0), .028, 8, True), 'gold'); g.add(tube(ring_pts(3.26, 160, .005), .016, 8, True), 'gold'); g.make('frame', None, R0); return R0
# ------------------------------------------------------------------ fir
def bough(Lg, W, side=False):
    """A fir bough: emerald enamel with needle edges on a slightly larger gold blade, golden spine, tip down a little."""
    n = 11
    def f(u, v, k=1.):
        s = 2 * u - 1; saw = (v * n) % 1.; w = W * k * ((1 - v ** 1.6) ** .75 * min(1, .25 + v * 4)) * (.68 + .44 * (1 - saw)) + .002; x = Lg * v * (1 if k == 1 else 1.02) - abs(s) * w * -.35; return (x, s * w, -.10 * Lg * v * v - abs(s) ** 1.4 * w * .42)
    g = Geo(); vs = np.sort(np.r_[np.arange(n + 1) / n, np.arange(n) / n + .92 / n]); vv = lambda j: vs[int(round(j * (len(vs) - 1)))]; m = len(vs) - 1
    g.add(sheet(lambda u, v: f(u, vv(v)), 6, m, .008), 'emerald_v'); g.add(move(sheet(lambda u, v: f(u, vv(v), 1.13), 4, m, .007), loc(-.01, 0, -.010)), 'gold'); g.add(tube([tuple(np.array(f(.5, v)) + (0, 0, .004)) for v in np.linspace(0, .98, 12)], [.016 * (1 - .75 * v) for v in np.linspace(0, 1, 12)], 6), 'gold')
    for sg in (-1, 1):      # gold needles inlaid in the enamel
        for q in range(9): v0 = .06 + .092 * q; g.add(tube([tuple(np.array(f(.5 + sg * .43 * u, min(v0 + .13 * u, 1))) + (0, 0, .003)) for u in np.linspace(0, 1, 4)], [.0052, .0044, .0034, .0018], 4), 'gold')
        for q in range(4): p = f(.5 + sg * .30, .22 + .19 * q); g.add(ball(.011, 6, (p[0], p[1], p[2] + .008)), 'pearl' if q % 2 else 'gemruby')
    for q in range(3): p = f(.5 + (.16, -.18, .10)[q], (.34, .60, .84)[q]); g.add(ball(.0125, 8, (p[0], p[1], p[2] + .016)), 'fairylight')
    return g, f
def fir(R0):
    head = lambda t: L.trunk(t); N = L.TREE_TIERS; g = Geo()
    for k in range(5):      # telescoping trunk
        r = .125 - .015 * k; h = 1.02; o = one(join(lathe([(r - .02, 0), (r, .01), (r, h - .03), (r + .010, h - .025), (r + .010, h - .005), (r - .02, h)], 32), tube(ring_pts(r + .003, 32, h * .5), .005, 6, True)), 'goldsatin' if k % 2 else 'brass', 'trunk', None, R0)
        anim(o, lambda f, k=k, h=h: loc(0, 0, max(-.95 + .01 * k, min(.02 + k * .98, head(lt(f)) - .27 - h))), 68, 165, wrap='fold')
    bases = []
    for i in range(N):
        hub = put('hub', None, None, R0); zf = Z[i]; z0 = .105 + .034 * i; hz = lambda f, i=i, zf=zf, z0=z0: min(zf, max(z0, head(lt(f)) - .33 - .036 * (N - 1 - i))); fr = np.arange(68, 170); arrive = next((f for f in fr if hz(f) >= zf - 1e-4), 165) / FPS; anim(hub, lambda f, hz=hz: loc(0, 0, hz(f)), 68, 172, wrap='fold')
        n = NT[i]; Lg = RT[i] - .16; W = pi * RT[i] / n * .62; g, bf = bough(Lg, W); me = g.mesh('bough'); sm = bough(Lg * .90, W * .90)[0].mesh('side'); droop = 27 - 5 * i / N; one(join(lathe([(.135, -.012), (.175, -.008), (.18, .012), (.15, .02), (.135, .012)], 32), *[ball(.016, 10, (.17 * cos(TAU * j / n), .17 * sin(TAU * j / n), .014)) for j in range(n)]), 'gold', 'collar', None, hub)
        for j in range(n):
            a = TAU * j / n + (i % 2) * pi / n + .2; dl = .035 * ((j * 5) % n) / n * 2; b = put('rib', None, None, hub); t0 = arrive - .10 + dl; b['f0'] = t0 * FPS; an = lambda f, a=a, t0=t0, droop=droop: rz(a) @ loc(.155, 0, 0) @ ry(rad(1.5 + (droop - 1.5) * lock(lt(f) if f < 760 else 0 if f >= L.SWAP else 20, t0, t0 + .62, n=.22))); fa, fb = int(t0 * FPS) - 1, int((t0 + .62) * FPS) + 2; anim(b, an, fa, fb, wrap='fold')
            put('bough', me, None, b)
            for s in (-1, 1):
                q = put('side', sm, None, b); sa = pi / n * 1.0; sn = lambda f, s=s, sa=sa, t0=t0: loc(.02, 0, -.013) @ rz(s * sa * lock(lt(f) if f < 760 else 0 if f >= L.SWAP else 20, t0 + .1, t0 + .7, n=.2)) @ rx(s * .10); anim(q, sn, int((t0 + .1) * FPS) - 1, int((t0 + .7) * FPS) + 2, wrap='fold')
            bases.append((i, j, n, a, b, Lg, bf(.5, .97), droop))
    return bases
def dress(R0, bases):
    """Candles, baubles and pearls on the tips. Candles light from the bottom up."""
    cup = Geo().add(lathe([(0, -.02), (.018, -.015), (.034, .01), (.040, .02), (.034, .02), (.012, .008), (0, .008)], 16), 'gold').add(tube([(0, 0, .0), (0, 0, .11)], .0125, 10), 'wax').add(tube([(0, 0, .11), (0, 0, .125)], .002, 5), 'black').mesh('candle'); fl = Geo().add(lathe([(0, 0), (.008, .008), (.020, .026), (.015, .055), (.005, .088), (0, .102)], 12), 'candle').mesh('flame')
    orn = [Geo().add(ball(.068, 24, (0, 0, -.090)), m).add(lathe([(.014, -.026), (.016, -.012), (0, -.010)], 12), 'gold').add(tube([(0, 0, -.012), (0, 0, .01)], .003, 5), 'gold').mesh('orn') for m in ('gemruby', 'gold', 'pearl', 'ruby', 'navy')]; h0, h1 = Z[0], Z[-1]
    for i, j, n, a, b, Lg, tip, droop in bases:
        if (j + i) % 2 == 0:
            z = Z[i]; MM = loc(tip[0] - .02, 0, tip[2] + .012) @ ry(-rad(droop)); o = put('candle', cup, MM, b); q = put('flame', fl, None, o); t0 = T['candles0'] + (T['candles1'] - T['candles0']) * (z - h0) / (h1 - h0) + .10 * ((j * 7) % n) / n; off = random.random() * 9; fn = lambda f, t0=t0, off=off: loc(0, 0, .118) @ rz(off) @ sc(max(1e-3, (lock(lt(f) if f < 760 else 0 if f >= L.SWAP else 20, t0, t0 + .22, n=.5)) * (1 + .06 * sin(f * 1.3 + off)))) @ sc(1, 1, 1 + .12 * sin(f * 1.9 + off * 3)); anim(q, fn, int(t0 * FPS) - 1, 330, wrap='fold')
            show_folded(o, MM)
        else: o = put('orn', orn[(i * 3 + j) % 5], loc(tip[0] - .03, 0, tip[2] - .005) @ ry(-rad(droop)), b); show_folded(o, MM)
def show_folded(o, M):
    """Ornaments pop out of the tips when their tier opens, so the folded stars can lie flat."""
    z = o.parent; f0 = z['f0'] + 7; anim(o, lambda f: M @ sc(max(1e-3, lock(f, f0, f0 + 9, n=.3) if f < L.SWAP else 0)), f0 - 1, f0 + 10, wrap='fold')
def garland(R0):
    n = 104; P = [np.array(L.garland(i / n)) - np.array(L.TREE) for i in range(n + 1)]; W = .105
    for i in range(n):
        a, b = P[i], P[i + 1]; c = (a + b) / 2; d = V(b - a); M = loc(*c) @ aim(d); ln = d.length * 1.03; g = Geo(); xs = lambda y: 0; r = hypot(c[0], c[1]); bend = lambda y: -(r - sqrt(max(r * r - y * y, 0)))      # segments follow the curve
        for s in (-1, 1): g.add(tube([(s * W + bend(y), y, .0) for y in np.linspace(-ln / 2, ln / 2, 5)], .017, 6), 'gold')
        g.add(tube([(-W, 0, -.012), (W, 0, -.012)], .009, 6), 'brass'); g.add(tube([(bend(y), y, -.045 - .02 * cos(pi * y / ln)) for y in np.linspace(-ln / 2, ln / 2, 5)], .020, 6), 'emerald'); g.add(ball(.024, 10, (0, 0, -.078)), 'warm2' if i % 2 else 'gemruby')
        for y in (-ln * .3, ln * .3): g.add(ball(.011, 8, (W + .012, y, .01)), 'pearl')
        o = g.make('rail', None, R0); t0 = 6.75 + 1.25 * i / n; dirc = V((c[0], c[1], 0)).normalized(); fn = lambda f, M=M, t0=t0, dirc=dirc: (lambda q: loc(*(-dirc * (1 - q) * .55)) @ M @ sc(max(1e-3, min(q * 1.4, 1))))(lock(f / FPS if f < L.SWAP else 0, t0, t0 + .34, n=.2)); anim(o, fn, int(t0 * FPS) - 1, int((t0 + .34) * FPS) + 2, wrap='fold')
def star(R0, H):
    """Eight long rays that slide out behind the flower when it turns to face us."""
    g = Geo(); core = one(ball(.13, 32), 'starcore', 'core', loc(0, 0, -.12), H); anim(core, lambda f: loc(0, 0, -.12) @ sc(max(1e-3, lock(f / FPS if f < L.SWAP else 0, 7.5, 7.9, n=.2))), 176, 194, wrap='fold')
    for i in range(16):
        a = TAU * i / 16; Lg = (1.18 if i % 4 == 0 else .86 if i % 2 == 0 else .55); w = .085 if i % 2 == 0 else .05; v = np.array([(0, -w, 0), (0, w, 0), (Lg, 0, 0), (.12, 0, .05), (.12, 0, -.05)]); me = Geo().add((v, [[1, 0, 3], [0, 2, 3], [2, 1, 3], [0, 1, 4], [2, 0, 4], [1, 2, 4]]), 'starray', None, True).mesh('ray'); o = put('ray', me, None, H); t0 = 7.35 + .02 * (i * 5 % 16); fn = lambda f, a=a, Lg=Lg, t0=t0: (lambda q: rz(a) @ loc(.10 - .1 * (1 - q), 0, -.20) @ sc(max(1e-3, q)))(lock(f / FPS if f < L.SWAP else 0, t0, t0 + .4, n=.3)); anim(o, fn, int(t0 * FPS) - 1, int((t0 + .4) * FPS) + 2, wrap='fold')
    on = lambda f: 0 if f < T['star'] * 24 or f >= L.SWAP else (1 + 2.0 * exp(-(f - T['star'] * 24) / 6)); b = bulb((0, 0, 5.75), 0, (1, .74, .42), .10, 'starlight', R0); fr = list(range(int(T['star'] * 24) - 1, 331)) + list(range(1050, 1076)); curves(b.data, 'energy', fr, [620 * (on(f) if f < L.SWAP else 1 - ease(f, 1050, 1074)) for f in fr])      # out again before the loop closes, frame 0 has no star yet
    for n, k in (('starray', 1.1), ('starcore', 8.)): e = mats.mat(n).node_tree.nodes['Glow'].outputs[0]; nt = mats.mat(n).node_tree; fr = list(range(int(T['star'] * 24) - 1, 300)) + [L.SWAP - 1, L.SWAP]; curves(nt, 'nodes["Glow"].outputs[0].default_value', fr, [k * on(f) for f in fr])
    fr = list(range(int(T['star'] * 24) - 1, 230)) + [L.SWAP - 1, L.SWAP]; curves(mats.mat('fairylight').node_tree, 'nodes["Glow"].outputs[0].default_value', fr, [(6.4 - 7.4 * ease(f / FPS, T['star'] - .02, T['star'] + .38)) if f < L.SWAP else 9. for f in fr])
# ------------------------------------------------------------------ own materials
def materials():
    M = mats
    def bglass(t): p = t.obj(); return pbr(t, Base_Color=(1., .93, .925), Transmission_Weight=1., Roughness=(t.tex('fingerprints.jpg', p, 1.6) * .012 + t.tex('scratches.jpg', p, 2.2) * .03).clip(), IOR=1.46, Coat_Weight=1., Coat_Roughness=(t.tex('fingerprints.jpg', p, 1.6) * .16 + .01).clip())
    new('bglass', bglass, False)
    def bback(t):      # the far half of the ball is dark, the near half cannot be seen
        p = t.obj(); x, y, z = t.xyz(p); a = pbr(t, Base_Color=t.mix(z.step(-.16, .10), (.045, .003, .010), (.004, .008, .035)), Metallic=.7, Roughness=.35, Coat_Weight=.6, Emission_Color=t.mix(z.step(-.18, .10), (.055, .006, .010), (.004, .010, .045)), Emission_Strength=.5); b = t.n('BsdfTransparent'); m = t.n('MixShader'); t.links.new(t.n('NewGeometry').outputs['Backfacing'], m.inputs[0]); t.links.new(b.outputs[0], m.inputs[1]); t.links.new(a.outputs[0], m.inputs[2]); return m
    new('bback', bback, False); new('bgold', lambda t: pbr(t, Base_Color=(1., .68, .28), Metallic=1., Roughness=.24, Emission_Color=(1., .40, .06), Emission_Strength=.34), False); new('bstar', lambda t: pbr(t, Base_Color=(1., .72, .30), Metallic=1., Roughness=.13, Emission_Color=(1., .46, .10), Emission_Strength=.75), False); new('bspark', M.light((1., .72, .36), 9.), False); new('bruby_', M.light((1., .05, .03), 5.), False); new('bflake', M.light((.95, .97, 1.), 1.5), False)
    def leaf(col, deep):
        def f(t):      # enamel over an engraved leaf: fine lines run from the middle rib to the rim
            p = t.obj(); x, y, z = t.xyz(p); q = t.P(); r, h = M.wear(t, q, .02, 1.); e = ((x * 560 - y.abs() * 470 + (t.noise(q, 6, 2) - .5) * 7).sin() * .5 + .5); e2 = t.noise(t.scale(p, (4, 26, 4)), 1.4, 3); d = (y.abs() * 5.5).step(0., 1.); c = t.mix((e * .38 + e2 * .5).clip(), deep, col); c = t.mix(d * .45, c, tuple(min(1., v * 1.25) for v in col))
            if M.AO: c = t.mix(t.ao(.05).step(.1, .8), tuple(v * .2 for v in deep), c)
            return pbr(t, Base_Color=c, Metallic=.86, Roughness=.30, Normal=t.bump(e * .55 + e2 * .45, .0016, .8), Coat_Weight=1., Coat_IOR=1.62, Coat_Roughness=(r * .9).clip(), Coat_Normal=t.bump(h, .001, .5))
        return f
    new('ruby_v', leaf((.80, .012, .020), (.26, .0, .010))); new('emerald_v', leaf((.010, .44, .15), (.0, .11, .045)))
    def navy_m(t):      # enamel ring with engraved rings and small stars
        p = t.obj(); x, y, z = t.xyz(p); r = (x * x + y * y)._m('SQRT'); a = y._m('ARCTAN2', x); q = t.P(); rr, h = M.wear(t, q, .03); e = ((a * 180).sin() * .5 + .5) * .6 + ((r * 90 + (a * 24).sin() * 1.6).sin() * .5 + .5) * .5; c = t.mix(e * .6 + t.noise(q, 3, 3) * .3, (.004, .016, .09), (.022, .10, .40)); return pbr(t, Base_Color=c, Metallic=.92, Roughness=.27, Normal=t.bump(e, .005, .9), Coat_Weight=1., Coat_IOR=1.55, Coat_Roughness=(rr * .9).clip(), Coat_Normal=t.bump(h, .001, .5))
    new('navy_m', navy_m)
    def starry(base, k):
        def f(t): v = t.n('Value'); v.name = 'Glow'; v.outputs[0].default_value = 0; return pbr(t, Base_Color=base, Metallic=1., Roughness=.20, Emission_Color=(1., .55, .18), Emission_Strength=S_(t, v))
        return f
    S_ = lambda t, n: M.S(t.nt, n.outputs[0])
    def fairy(t):      # small lights on the boughs. The star lights them: the wave runs from the top to the foot
        v = t.n('Value'); v.name = 'Glow'; v.outputs[0].default_value = 9; x, y, z = t.xyz(t.pos()); r = t.noise(t.pos(), 9., 1); e = t.n('Emission'); t.put(e, Color=t.mix(r.step(.40, .60), (1., .42, .12), (1., .66, .32)), Strength=(z - S_(t, v)).step(-.25, .25) * 17. + .12); return e
    new('fairylight', fairy); new('starray', starry((1., .70, .30), 1)); new('starcore', starry((1., .75, .40), 1))
SF = .86      # size of the flower against the bauble
def build():
    materials(); R0 = medallion(); H = put('Head', None, None, R0)
    face = rz(rad(-42 + 90)) @ rx(rad(80)) @ rz(rad(-(-42 + 90)))      # the flower turns up to face the camera and becomes the heart of the star
    def hm(f):
        t = lt(f); q = lock(t, 6.75, 7.55, n=.06) if f < L.SWAP else 0; return loc(0, 0, L.trunk(t)) @ Matrix.Rotation(face.to_quaternion().angle * q, 4, face.to_quaternion().axis)
    anim(H, hm, 68, 185, wrap='fold'); poinsettia(H); bauble(); bases = fir(R0); dress(R0, bases); garland(R0); star(R0, H)
    lights(R0)
def lights(R0):
    c = np.array(L.TREE); K = lambda e0, e1: (lambda f: e0 + (e1 - e0) * ease(f / FPS if f < L.SWAP else 0, 3.0, 4.6))
    k = V((.232, -.899, .371)).normalized(); o = one(disc(1.2, .02, .004, 48), 'card', 'blackcard', Matrix.Translation(V(L.bauble(0)) + k * 4.) @ k.to_track_quat('Z', 'Y').to_matrix().to_4x4()); o.visible_camera = o.visible_diffuse = o.visible_shadow = False      # stands behind the camera in the opening and the last second
    for f, h in ((0, False), (64, True), (1060, False)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
    # macro lights for the flower: a long warm strip on the left, an ice-blue strip behind right, a small soft box above
    for p, sx, sy, e, col in (((-1.9, -.6, 1.9), .35, 2.0, 36, (1., .70, .40)), ((1.7, 1.5, 1.4), .25, 2.2, 32, (.42, .64, 1.)), ((.3, -.2, 3.0), 1.1, 1.1, 24, (1., .92, .84)), ((1.9, -1.4, .75), .2, 1.2, 11, (1., .45, .20))):
        o = area(c + np.array(p) + (0, 0, .3), c + (0, 0, .55), sx, sy, e, col, 'macro'); o.visible_glossy = o.visible_transmission = sx < 1; fr = list(range(60, 125)) + [L.SWAP - 1, L.SWAP]; curves(o.data, 'energy', fr, [(e * (1 - ease(f / FPS, 2.9, 4.6)) if f < L.SWAP - 1 else 0 if f < L.SWAP else e) for f in fr])
    for o in look.rig(c, 7.5, -55, 1.0, 1.15, .55, 6.): e = o.data.energy; fr = list(range(60, 125)) + [L.SWAP - 1, L.SWAP]; curves(o.data, 'energy', fr, [e * (.10 + .90 * ease(f / FPS, 2.9, 4.6)) if f < L.SWAP else e * .10 for f in fr])
    o = area(c + np.array((8.5, -11., 9.5)), c + (0, 0, 2.6), 7., 3.2, 1150, (1., .90, .78), 'front'); only([o, area(c + np.array((-3.2, 4.4, 12.5)), c + (0, 0, 2.4), 9., 7., 0, (1., .84, .62), 'sheen')], 'land', block=True); fr = list(range(60, 125)) + [L.SWAP - 1, L.SWAP]; curves(o.data, 'energy', fr, [1150 * ease(f / FPS, 2.9, 4.6) if f < L.SWAP else 0 for f in fr])
    q = D.objects['sheen']; curves(q.data, 'energy', fr, [1300 * ease(f / FPS, 2.9, 4.6) if f < L.SWAP else 0 for f in fr])
    can = lambda f: ease(f / FPS, T['candles0'], T['candles1']) if f < L.SWAP else 0
    for i, (z, r, e) in enumerate(((1.0, 1.75, 62), (1.9, 1.35, 54), (2.9, 1.0, 44), (3.9, .7, 32))):      # candle light on the boughs
        for s in (0, 1): a = rad(-52 + 75 * (s * 2 - 1) * .55 + i * 20); b = bulb((r * 1.15 * cos(a), r * 1.15 * sin(a), z), 0, (1., .56, .22), .12, 'candles', R0); fr = list(range(150, 190)) + [L.SWAP - 1, L.SWAP]; curves(b.data, 'energy', fr, [e * can(f) for f in fr[:-1]] + [0])
