"""The map becomes a medallion: a deep gold rim with gears, a plaque of eight leaves that closes over the map, raised letters, and a flower-shaped iris in the middle.
Everything is made twice from the same meshes: full size around the map (until L.SWAP) and at L.SMALL above the Great Tree, where the camera dives through the iris to the real flower."""
from core import *
import look, mats
from mats import pbr, new
ZP, RI, RL = 10., 7.5, 41.      # height of the plaque above the map, radius of the iris, radius of the leaves
OUT = 1064                      # the camera is below the plaque from here on
def K(t, d):
    """Depth of a relief. The small copy after L.SWAP needs it smaller too, otherwise its surface looks rougher."""
    v = t.n('Value'); v.name = 'Depth_'; v.outputs[0].default_value = 1.; return mats.S(t.nt, v.outputs[0]) * d
def scale_relief():
    for m in D.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.name.startswith('Depth_'): curves(m.node_tree, f'nodes["{n.name}"].outputs[0].default_value', [0, L.SWAP - 1, L.SWAP, NF], [1., 1., L.SMALL, L.SMALL])
def materials():
    def field(t):      # night-blue enamel with engraved snow stars and fine rays, seen from high above
        p = t.obj(); x, y, z = t.xyz(p); r = (x * x + y * y)._m('SQRT'); a = y._m('ARCTAN2', x); q = t.scale(p, .11); rr, h = mats.wear(t, q, .05, 1.); v = t.voro(t.scale(p, .22), 1.); star = (v * 44 + (a * 6).sin() * .4).sin() * .5 + .5; e = ((a * 160).sin() * .5 + .5) * .45 + ((r * 2.4).sin() * .5 + .5) * .35 + star * .3
        c = t.mix(e * .55 + t.noise(p, .10, 3) * .4, (.003, .012, .060), (.018, .085, .34)); return pbr(t, Base_Color=c, Metallic=.90, Roughness=.30, Normal=t.bump(e, K(t, .10), .8), Coat_Weight=1., Coat_IOR=1.55, Coat_Roughness=(rr * .9).clip(), Coat_Normal=t.bump(h, K(t, .012), .5))
    new('field', field, False)
    def big(name, col, col2, rough): new(name, lambda t: (lambda q, rh: pbr(t, Base_Color=t.mix(t.ao(1.2).step(.2, .95), tuple(v * .12 for v in col2), t.mix(t.noise(q, 2.3, 3).step(.3, .7), col, col2)), Metallic=1., Roughness=(rh[0]).clip(), Normal=t.bump(rh[1], K(t, .012), .7)))(t.scale(t.P(), .12), mats.wear(t, t.scale(t.P(), .12), rough)), False)
    big('bgold_', (1., .66, .26), (.93, .50, .15), .17); big('bbrass', (.80, .50, .17), (.60, .32, .09), .25); big('bcopper', (.93, .40, .20), (.70, .24, .10), .24); big('bsteel', (.60, .63, .67), (.42, .45, .5), .24); big('bblue', (.035, .10, .42), (.05, .05, .24), .2)
    def en(name, col, deep):
        def f(t):
            p = t.obj(); x, y, z = t.xyz(p); q = t.scale(p, .12); rr, h = mats.wear(t, q, .04); e = ((x * 5.2 - y.abs() * 6.).sin() * .5 + .5); return pbr(t, Base_Color=t.mix(e * .5 + t.noise(q, 3, 3) * .4, deep, col), Metallic=.9, Roughness=.27, Normal=t.bump(e, K(t, .05), .9), Coat_Weight=1., Coat_IOR=1.55, Coat_Roughness=(rr * .9).clip())
        new(name, f, False)
    en('bruby', (.80, .012, .020), (.26, .0, .010)); en('bemer', (.010, .42, .14), (.0, .10, .04)); en('bteal', (.01, .26, .32), (.0, .05, .09)); new('blamp', mats.light((1., .60, .25), 11.), False); new('letterlit', lambda t: t.put(t.n('Emission'), Color=(1., .74, .40), Strength=t.noise(t.scale(t.obj(), .35), 1., 3).step(.2, .8) * 1.1 + 1.7), False)
def sector(r0, r1, a, gap=.10):
    A = np.linspace(-a / 2 + gap / r1, a / 2 - gap / r1, 22); B = np.linspace(a / 2 - gap / r0, -a / 2 + gap / r0, 8); return [(r1 * cos(q), r1 * sin(q)) for q in A] + [(r0 * cos(q), r0 * sin(q)) for q in B]
def holly(s): return [(x * s, y * s) for x, y in ((-.95, 0), (-.62, .20), (-.55, .44), (-.28, .27), (-.08, .52), (.14, .27), (.38, .42), (.50, .16), (1., 0), (.50, -.16), (.38, -.42), (.14, -.27), (-.08, -.52), (-.28, -.27), (-.55, -.44), (-.62, -.20))]
def flake(R, w=.10, n=6):
    """Filigree snow star as one outline list for plate()."""
    g = []
    for k in range(n):
        a = TAU * k / n; arm = lambda r0, r1, off, ang, ww: [tuple(V((r0 * cos(a) , r0 * sin(a))) + V((cos(a + ang) * q - sin(a + ang) * s, sin(a + ang) * q + cos(a + ang) * s))) for q, s in ((0, -ww), (r1, -ww * .5), (r1, ww * .5), (0, ww))]
        g.append(arm(0, R, 0, 0, w * R)); g += [arm(R * q, R * l, 0, s * rad(60), w * R * .7) for q, l in ((.42, .30), (.66, .22)) for s in (-1, 1)]
    return g
def parts():
    """Meshes with a function that gives their matrix at frame f in map units."""
    out = []; still = lambda M: (lambda f: M); P = lambda g, name, fn, f0=0, f1=0: out.append((g.mesh(name), name, fn, f0, f1)); F = FPS
    rim = Geo(); rim.add(lathe([(39.7, ZP - 10.6), (39.7, .9), (39.9, 1.2), (40.35, 1.2), (40.4, 3.4), (40.5, 3.6), (40.8, 3.6), (40.85, 6.2), (40.95, 6.4), (41.25, 6.4), (41.3, 9.0), (41.4, 9.2), (41.6, 9.2), (41.6, ZP + 1.2), (42.0, ZP + 1.6), (42.6, ZP + 1.6), (43.0, ZP + 1.1), (43.0, ZP + .7), (47.4, ZP + .7), (47.4, ZP + 1.2), (47.9, ZP + 1.7), (48.8, ZP + 1.7), (49.3, ZP + 1.1), (49.3, ZP - .4)], 200), 'bgold_'); rim.add(disc(47.3, .25, .06, 200, 43.1), 'bteal', loc(0, 0, ZP + .6))
    for i in range(40):
        a = TAU * i / 40; M = rz(a) @ loc(45.2, 0, ZP + .82); rim.add(plate([holly(1.75)], .35, .10, 2), 'bemer' if i % 2 else 'bgold_', M @ rz(pi / 2)); b = a + TAU / 80; rim.add(ball(.42, 18, (45.2 * cos(b), 45.2 * sin(b), ZP + 1.0)), 'gemruby'); rim.add(tube(ring_pts(.50, 18, ZP + .85), .10, 6, True), 'bgold_', loc(45.2 * cos(b), 45.2 * sin(b), 0))
    for z0, r, m in ((2.3, 40.36, 'bruby'), (4.9, 40.80, 'bteal'), (7.7, 41.26, 'bruby')): rim.add(lathe([(r, z0 + .85), (r - .12, z0 + .7), (r - .12, z0 - .7), (r, z0 - .85)], 200), m); [rim.add(ball(.20, 10, ((r - .14) * cos(TAU * i / 96), (r - .14) * sin(TAU * i / 96), z0)), 'bgold_' if i % 4 else 'blamp') for i in range(96)]
    for i in range(120): a = TAU * i / 120; rim.add(ball(.30, 12, (42.3 * cos(a), 42.3 * sin(a), ZP + 1.75)), 'blamp' if i % 5 == 0 else 'pearl')
    for i in range(90): a = TAU * i / 90; rim.add(ball(.26, 10, (48.35 * cos(a), 48.35 * sin(a), ZP + 1.75)), 'bgold_')
    P(rim, 'rim', still(Matrix())); back = Geo(); back.add(disc(120, .5, .1, 96, 49.0), 'field', loc(0, 0, ZP - .9))
    for i in range(72): a = TAU * i / 72; back.add(box(60, .16, .16, .04, (80, 0, ZP - .35)), 'bbrass', rz(a))
    for r in (51.5, 71, 73): back.add(tube(ring_pts(r, 160, ZP - .3), .28, 8, True), 'bgold_')
    P(back, 'back', still(Matrix())); rng = random.Random(4); a = 0; k = 0
    kinds = ['bgold_', 'bcopper', 'bsteel', 'bbrass', 'bblue']; pos = []
    for a, r, R in ((0, 9.5, 60.5), (24, 6.0, 57.), (47, 8.2, 60.), (70, 5.2, 56.), (90, 7.0, 58.5), (113, 6.2, 57.5), (136, 8.6, 60.), (158, 5.6, 56.6), (180, 9.8, 60.8), (203, 6.2, 57.), (226, 8.0, 59.5), (248, 5.4, 56.4), (270, 7.4, 58.8), (293, 6.0, 57.), (315, 8.8, 60.2), (337, 5.8, 56.8), (12, 6.4, 74.5), (168, 6.4, 74.5), (192, 7., 75), (348, 7., 75)): pos.append((a, r, R))
    for k, (a, r, R) in enumerate(pos):
        teeth = int(r * 4.4); m = kinds[k % 5]; g = Geo().add(gear(r, teeth, .8, 5 + k % 3, .24, .80, None, .10), m).add(disc(r * .17, .7, .15, 32), 'bgold_', loc(0, 0, .5)).add(ball(r * .085, 18, (0, 0, 1.35)), 'gemruby' if k % 2 else 'gememerald'); w = (1 if k % 2 else -1) * 1.1 / r; M = rz(rad(a)) @ loc(R, 0, ZP - .2 + (k % 2) * .35); P(g, 'gearF', lambda f, M=M, w=w: M @ rz(TAU * w * tick(f / F, .25, .7)), 870, NF)
    lf = Geo(); s = sector(RI + .05, RL, TAU / 8); lf.add(plate([s], .7, .14, 2), 'field'); 
    for r0, r1, w in ((RI + .7, RL - .8, .20), (RI + 1.6, RL - 1.9, .09)): q = sector(r0, r1, TAU / 8, .9 if w > .1 else 1.8); lf.add(tube([(x, y, .72) for x, y in q], w, 8, True), 'bgold_')
    lf.add(plate([holly(1.6)], .3, .08, 2), 'bemer', loc(10.6, 0, .66)); lf.add(ball(.36, 16, (12.7, 0, .95)), 'gemruby')
    for r, a in ((RI + 1.1, .27), (RI + 1.1, -.27), (39.6, .36), (39.6, -.36), (39.6, .12), (39.6, -.12)): lf.add(screw(.42, .22), 'bblue', loc(r * cos(a), r * sin(a), .70) @ rz(a * 9))
    def leaf(r, a, s):      # the snow stars keep clear of the letters
        h = Geo(); h.v, h.f, h.m, h.n, h.names, h.flat = list(lf.v), list(lf.f), list(lf.m), lf.n, list(lf.names), list(lf.flat); p = (r * cos(a), r * sin(a)); h.add(plate(flake(s), .3, .07), 'bgold_', loc(*p, .62)); h.add(ball(.17 * s, 20, (*p, 1.0)), 'gemruby'); return h.mesh('leaf')
    LM_ = [leaf(29.5, -.21, 2.7), leaf(33.4, 0, 3.0), leaf(29.5, .21, 2.7)]; t0, t1 = T['plaque0'], T['plaque1']
    for i in range(8): a = TAU * (i + .5) / 8; fn = lambda f, a=a, i=i: (lambda q: rz(a - .5 * (1 - q)) @ loc(37.5 * (1 - q), 0, ZP - .75 - .9 * (1 - ease(q, .97, 1.0)) * (1 if q < 1 else 0)))(lock(f / F, t0 + .018 * i, t1 + .018 * i - .1, n=.012)); out.append((LM_[{0: 0, 3: 2, 4: 0, 7: 2}.get(i, 1)], 'leaf', fn, int(t0 * F) - 1, int(t1 * F) + 6))
    ir = Geo(); s = sector(.02, RI, TAU / 8, .02); s = [q for q in s if hypot(*q) > .3] + [(.02, 0)]; ir.add(plate([s], .5, .08, 2), 'bgold_'); pet = [(6.9 * v, sg * 1.75 * sin(pi * v ** .8) ** .9) for sg, vs in ((1, np.linspace(.06, 1, 14)), (-1, np.linspace(1, .06, 14))) for v in vs]; ir.add(plate([pet], .42, .12, 3), 'bruby', loc(.2, 0, .45)); ir.add(tube([(x + .2, y, .82) for x, y in pet], .10, 6, True), 'bgold_'); ir.add(tube([(x, 0, .92) for x in np.linspace(.8, 6.6, 8)], [.13 - .015 * i for i in range(8)], 6), 'bgold_')
    for sg in (-1, 1):
        for q in range(4): ir.add(tube([(1.8 + q * 1.1 + u * 1.0, sg * u * (1.25 - q * .1), .90) for u in np.linspace(0, 1, 5)], [.07, .06, .05, .04, .02], 5), 'bgold_')
        ir.add(ball(.24, 14, (6.4, sg * 1.75, .62)), 'pearl')
    im = ir.mesh('iris'); u0, u1 = T['iris0'], T['iris1']
    for i in range(8): a = TAU * i / 8; fn = lambda f, a=a: (lambda q, p: rz(a + .7 * p) @ loc((RI + 1.6) * p + 37 * (1 - q), 0, ZP - .60 - 1.5 * ease(p, 0, .18) - 1.2 * (1 - ease(q, .95, 1.))))(lock(f / F, t0 + .1, t1 + .1, n=.0), ease(f / F, u0, u1)); out.append((im, 'iris', fn, int(t0 * F) - 1, NF))
    hub = Geo().add(lathe([(1.35, 0), (1.35, .5), (1.1, .8), (0, 1.0)], 40), 'bgold_').add(ball(.95, 32, (0, 0, .9)), 'gemruby'); out.append((hub.mesh('hub'), 'hub', lambda f: loc(0, 0, ZP - .15 - 14 * ease(f / F, u0 - .15, u0 + .55)) @ sc(max(1e-3, lock(f / F, t1 - .05, t1 + .25, n=.3) * (1 - ease(f / F, u0 + .1, u0 + .5)))), int(t1 * F) - 3, int(u0 * F) + 16))
    rg = Geo().add(lathe([(RI - .1, 0), (RI - .1, .5), (RI + .15, .8), (RI + .55, .8), (RI + .8, .5), (RI + .8, 0)], 96), 'bgold_')
    for i in range(48): a = TAU * i / 48; rg.add(ball(.19, 10, ((RI + .35) * cos(a), (RI + .35) * sin(a), .85)), 'pearl')
    P(rg, 'collar', lambda f: loc(0, 0, ZP - .2 - 6 * (1 - ease(f / F, t1 - .25, t1 + .08))) @ sc(max(1e-3, ease(f / F, t1 - .3, t1 + .05))), int(t1 * F) - 9, int(t1 * F) + 4); l0, l1 = T['letters0'], T['letters1']
    for word, size, y in (('MERRY', 14.8, 17.6), ('CHRISTMAS', 11.5, -16.9)):
        W = [text(c, size, 1.7, .22) for c in word]; wd = [np.ptp(v[:, 0]) for v, f in W]; gap = size * .135; tot = sum(wd) + gap * (len(word) - 1); x = -tot / 2
        for c, (v, fc), w in zip(word, W, wd):
            v = v.copy(); v[:, 0] -= v[:, 0].min() + w / 2; cx = x + w / 2; x += w + gap; g = Geo().add((v, fc), 'bgold_'); iv, if_ = inlay(c, size); iv = iv.copy(); iv[:, 0] -= (iv[:, 0].min() + iv[:, 0].max()) / 2; g.add((iv, if_), 'letterlit', loc(0, 0, 1.66)); q0 = l0 + (l1 - l0 - .35) * (cx + 36) / 72; P(g, 'letter', lambda f, cx=cx, y=y, q0=q0: (lambda q: loc(cx, y - size * 0, ZP + .02 - 2.4 * (1 - min(q, 1.05))) @ sc(1, 1, max(q, 1e-3)))(lock(f / F, q0, q0 + .35, n=.25)), int(q0 * F) - 1, int((q0 + .35) * F) + 2)
    for sg, y in ((1, 28.2), (-1, -28.4)):
        o = Geo()
        for s in (-1, 1):
            o.add(tube([(s * (2.2 + 15.5 * u), y + sg * (-1.6 * u * u + .5 * sin(u * 9)), 0) for u in np.linspace(0, 1, 26)], [.20 * (1 - .7 * u) for u in np.linspace(0, 1, 26)], 6), 'bgold_')
            for u in (.22, .45, .68, .9): o.add(plate([holly(1.15 - .3 * u)], .3, .07, 2), 'bemer', loc(s * (2.2 + 15.5 * u), y + sg * (-1.6 * u * u + .9), -.1) @ rz(s * .5 + (pi if s < 0 else 0))); o.add(ball(.26, 12, (s * (3.4 + 15.5 * u), y + sg * (-1.6 * u * u - .1), .1)), 'gemruby')
        o.add(plate(flake(1.7), .35, .08), 'bgold_', loc(0, y, -.1)); q0 = l1 - .3; P(o, 'scroll', lambda f, q0=q0: loc(0, 0, ZP + .05 - 1.5 * (1 - ease(f / F, q0, q0 + .4))), int(q0 * F) - 1, int((q0 + .4) * F) + 2)
    return out
def inlay(s, size):
    """Letter a little thinner than the gold one: glowing enamel set into its face."""
    import core
    def make():
        c = D.curves.new('text', 'FONT'); c.body = s; c.font = D.fonts.load('C:/Windows/Fonts/constanb.ttf', check_existing=True); c.size = size; c.extrude = .07; c.offset = -size * .021; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = 1.1; c.resolution_u = 6; v, f = core._curve(c); v[:, 2] += .07; return v, f
    return core.glyphs(('inlay', s, size), make)
def hide_town():
    """While the small plaque lies above the Great Tree the hill houses would stick out over its edge. They come back when the camera is inside the iris."""
    c = D.collections.get('land')
    for o in (c.objects if c else ()):
        if o.name.startswith(('houses', 'firs', 'lamps', 'fairy')):
            for f, h in ((0, False), (L.SWAP, True), (1046, False)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f); o.hide_viewport = h; o.keyframe_insert('hide_viewport', frame=f)
def build():
    hide_town()
    materials(); scale_relief(); PS = parts(); big = put('Big', None, Matrix()); anim(big, lambda f: loc(0, 0, -36 * (1 - ease(f, 908, 940))), 906, 942); c = V(L.TREE) + V((0, 0, L.Z_PLAQUE)); small = put('Small', None, loc(*c) @ sc(L.SMALL)); D0 = T['plaque0'] * FPS
    for me, name, fn, f0, f1 in PS:
        for par, a, b in ((big, 908, L.SWAP), (small, L.SWAP, OUT)):
            o = put(name, me, fn(float(a)), par)
            if f1 > f0: anim(o, fn, max(f0, a - 1), min(f1, b + 1)) if min(f1, b + 1) > max(f0, a - 1) else setattr(o, 'matrix_local', fn(float(b)))
            show(o, a if name not in ('leaf', 'iris', 'letter', 'collar', 'hub', 'scroll') or a > D0 else int((T['letters0'] if name in ('letter', 'scroll') else T['plaque1'] - .3 if name in ('collar', 'hub') else T['plaque0']) * FPS) - 1, b)
    for ctr, R, a, b in ((V((0, 0, ZP)), 44., 906, L.SWAP), (c + V((0, 0, ZP * L.SMALL)), 44. * L.SMALL, L.SWAP, OUT)):
        E = R * R; fr = np.arange(a - 2, b + 3); up = (lambda f: ease(f / FPS, 38.4, 40.0)) if a < L.SWAP else (lambda f: 1 - ease(f, 1046, 1063)); Q = lambda x, y, z: ctr + V((x * R, y * R, z * R)); O = list(look.rig(ctr, R, -90, .85, .85, .45, R * .95))
        # lights of the plaque only: a cool sheen that wanders over the enamel, a warm one from the other side and a warm lamp for the flower in the middle
        O += only([area(Q(-1.0, .8, 1.5), ctr, R * .95, R * .75, 34 * E, (.30, .52, 1.), 'Sheen'), area(Q(1.0, -.75, 1.4), ctr, R * .55, R * .55, 15 * E, (1., .62, .30), 'SheenW'), bulb(Q(-.12, -.42, .55), 2.6 * E, (1., .66, .36), R * .07, 'Heart')], 'land', 'tree', block=True)
        for o in O:
            e = o.data.energy; curves(o.data, 'energy', fr, [e * up(f) if a <= f < b else 0 for f in fr])
            if o.name.startswith('Sheen'): w = 1 if 'W' not in o.name else -1; P0 = o.location.copy() if o.location.length else o.matrix_world.translation.copy(); curves(o, 'location', fr, [tuple(P0 + V((w * R * .62 * (lin(f, 965, 1064) * 2 - .55), 0, 0))) for f in fr])
