"""Body of the ring and its hanging towers: open galleries behind columns, hull plates with weather on them, trusses underneath, and towers with ribbons of windows in their white shells and gardens between them."""
from core import *
from arch import Body, skin, garden, rib, onring, done, Site
from rimwalk import at, band, bars
from shore import lat
H = L.RING_W / 2
def platem(t):
    """Hull plates of the ring: every plate and every length between two ribs has its own tone, soft dirt lies along the seams, water has drawn streaks across them."""
    u, v, _ = t.uv().xyz(); P = t.pos(); row = (v / 2.9).floor(); k = u / 5.9 + t.white(t.vec(row, 3, 1)) * .5; r = t.white(t.vec(k.floor(), row, 7)); n = t.noise(P, .16, 5, .65); f = t.noise(P, 1.3, 4, .7); seam = ((k.frac() - .5).abs() * -1 + .5) * 5.9; seam = seam.min(((v / 2.9).frac() - .5).abs() * -2.9 + 1.45); d = seam.step(.05, .55, 1, 0); st = t.noise(t.vec(u * .55, v * .05, 3), 1.0, 5, .65).step(.50, .80)
    x, y, _ = P.vsub((*L.RING_C, 0)).xyz(); bay = t.white(t.vec((x._m('ARCTAN2', y) * (60 / pi)).floor(), 0, 5))      # one length of hull between two ribs: each was built and cleaned at its own time
    c = t.mix(n.step(.3, .7), (.55, .515, .455), (.70, .67, .61)).scale((r - .5) * .17 + (bay - .5) * .17 + 1); c = t.mix(r.step(.93, .94) * .55, c, (.30, .30, .30)); c = t.mix(d * .32 + st * .20, c, (.26, .232, .195)); return t.pbr(c, .42 + f * .2, normal=t.bump(seam.step(0, .10) + f * .10, .03, .6), spec=.4)
def slots(few=.78, glow=1.0):
    """Bands of windows: dark panes that mirror the sky, thin bronze frames, a warm room here and there. u: metres along, v: floors. few: share of dark rooms."""
    def b(t):
        u, v, _ = t.uv().xyz(); i, j = (u / 1.9).floor(), v.floor(); r = t.white(t.vec(i, j, 5)); room = t.white(t.vec((i / 3).floor(), j, 9)); fr = ((u / 1.9).frac() - .5).abs().step(.462, .476).max((v.frac() - .5).abs().step(.462, .472))
        g = t.mixs(.45, t.pbr(t.mix(r, (.018, .030, .042), (.040, .060, .076)), .08), t.node('BsdfGlossy', Color=(.72, .85, .95), Roughness=.04)); g = t.add(g, t.emit((1, .72, .42), (room > few) * (r * .30 + .15) * (t.wave() - .35) * glow)); return t.mixs(fr, g, t.pbr((.23, .20, .165), .42))
    return b
def shellm(t):
    """White shell of a hanging tower: cast panels with fine seams at every floor, tone changes, streaks below the windows."""
    u, v, _ = t.uv().xyz(); P = t.pos(); n = t.noise(t.ob(), .10, 5, .65); row = (u / 3.9).floor(); col = (v / 3.2 + t.white(t.vec(row, 1, 2)) * .0).floor(); r = t.white(t.vec(row, col, 3)); s = (((u / 3.9).frac() - .5).abs() * -3.9 + 1.95).min(((v / 3.2).frac() - .5).abs() * -3.2 + 1.6); d = s.step(.03, .40, 1, 0); st = t.noise(t.vec(v * .8, u * .045, r * 0 + 1), 1.0, 5, .65).step(.48, .80); c = t.mix(n.step(.3, .7), (.66, .625, .56), (.78, .75, .69)).scale((r - .5) * .10 + 1); c = t.mix(d * .30 + st * .34, c, (.30, .265, .215)); return t.pbr(c, .40, normal=t.bump(s.step(0, .08), .03, .6), spec=.45)
def shell(m, b, ac, hw, z0, z1, k, thick, flare, bulge, n, mt):
    """Curved white shell that stands off the glass body, with one ribbon of windows in it. Heights grow upward, u runs from z0 to z1."""
    u = np.linspace(0, 1, n[0]); v = np.linspace(-1, 1, n[1]); z = z0 + (z1 - z0) * u; out, inn = [], []
    for q, zz in zip(u, z):
        zc = min(max(zz, b.z0), b.z1); a = ac(q) + hw(q) * v; r = b.r0(zc) + .7 + flare(q) + bulge * (1 - v**2) * min(1, hw(q) * 2.2)
        for lst, dr in ((out, thick * (.25 + .75 * (1 - v**4))), (inn, 0 * v)): x, y = onring(a, r + dr, b.e, b.tw(zc), 0, 0, b.sq); lst.append(np.stack([x, y, np.full(len(v), zz)], 1))
    P, Q = np.array(out), np.array(inn); w = np.linalg.norm(np.diff(P, axis=1), axis=2); s = np.concatenate([np.zeros((n[0], 1)), np.cumsum(w, 1)], 1); s = s - s[:, -1:] / 2; m.grid(P, mt[0], uv=np.stack([np.broadcast_to(-z[:, None], s.shape), s], -1), flip=True); m.grid(Q, k['wh'])
    for e in (0, -1): m.grid(np.stack([P[:, e], Q[:, e]], 1), mt[0], smooth=False, flip=e == 0); m.tube((P[:, e] + Q[:, e]) / 2, .055 + thick * .20, mt[0], 6)
    if b.det: [m.tube(Q[2:-2, e] * 1.0, .06, k['lt'], 4) for e in (1, -2)]
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; N *= np.sign((N[..., :2] * P[..., :2]).sum(-1))[..., None]; half = s[:, -1]
    def on(zz, ss, off):      # points on the shell at one height, ss metres from its middle line, off metres in front of it
        i = float(np.clip((zz - z0) / (z1 - z0) * (n[0] - 1), 0, n[0] - 1.001)); i0 = int(i); f = i - i0; o = []
        for K_ in (P, N): row = [np.stack([np.interp(ss, s[j], K_[j, :, c]) for c in range(3)], 1) for j in (i0, i0 + 1)]; o.append(row[0] * (1 - f) + row[1] * f)
        return o[0] + o[1] * off
    zz = np.arange(max(z0, z1) - 11, max(min(z0, z1) + 14, b.z0 + 7), -1.95); w = np.interp(np.clip((zz - z0) / (z1 - z0) * (n[0] - 1), 0, n[0] - 1), np.arange(n[0]), half); w = np.minimum(w * .42, 3.4) * np.sin(np.linspace(0, pi, len(zz)))**.5 + .02      # one slim ribbon of windows down the middle, pointed at both ends. The rest of the shell stays calm.
    ss = np.linspace(-1, 1, 5) * w[:, None]; m.grid(np.array([on(z, q, .20 if b.det else .26) for z, q in zip(zz, ss)]), mt[1], uv=np.stack([ss + .95, np.broadcast_to(((zz[0] - zz) / 3.9)[:, None], ss.shape)], -1), flip=True)
    for e in (0, -1): m.tube(np.array([on(z, q[[e]], .10)[0] for z, q in zip(zz, ss)]), .15, mt[0], 6 if b.det else 4)
def collar(m, b, k, site, rn, mt):
    """Where a tower meets the ring: a broad garden terrace on brackets, and struts up into the hull."""
    r = b.r0(-4); a = np.linspace(0, 2 * pi, 49)[:-1]; f = lambda o, z: np.c_[b.out(-4, 1, o)[:, 0], b.out(-4, 1, o)[:, 1], np.full(b.n, z)]; m.grid(np.stack([f(.2, -7.4), f(2.2, -6.6), f(4.2, -5.6), f(4.5, -5.0), f(4.45, -4.2), f(4.1, -4.2), f(4.0, -4.7), f(-.3, -4.7)], 1), mt[0], cu=True); m.grid(np.stack([f(1.3, -7.02), f(1.7, -6.86)], 1), k['lt'], cu=True); per = int(2 * pi * r / (1.6 if b.det else 5))
    for i in range(per):
        q = 2 * pi * i / per; x, y = onring(q, r + rn.uniform(2.6, 3.9), b.e, b.tw(-4), b.lobes, b.amp, b.sq); t = rn.random(); site.add(rn.choice(('tree_olive', 'tree_green')) if t < .10 else rn.choice(('bush', 'bush', 'bush_magenta', 'bush_white', 'bush_coral')), (x, y, -4.7), rn.uniform(.45, .7) if t < .10 else rn.uniform(.8, 1.5))
        if t > .76: x, y = onring(q, r + 4.6, b.e, b.tw(-4), b.lobes, b.amp, b.sq); site.add('vine' if t < .92 else 'vine_flower', (x, y, -4.3), rn.uniform(.6, 1.5), q + b.tw(-4) - pi / 2)
    for i in range(8):
        q = 2 * pi * (i + .5) / 8; g = lambda o, z: np.array([*onring(q, r + o, b.e, b.tw(-4), b.lobes, b.amp, b.sq), z]); m.tube([g(4.0, -4.9), g(9.5, -.2)], .24, k['wh'], 8 if b.det else 5)
def towers(k, det=1):
    """Six designs of hanging tower. The top is at z=0. Glass bodies that taper into long white shells with rooms behind them."""
    I = np.interp; out = []; s = '' if det else '_far'; n = 56 if det else 28; sh = (40, 13) if det else (20, 7); mt = (material('HangShell', shellm), material('HangSlots', slots()))
    def make(nm, H_, prof, seed, e=1.0, sq=2.0, tw=lambda z: 0.0, notch=(), shells=(), ribs=(), gl='gl', tip=3.0):
        m, site, rn = Mesh(), Site(), random.Random(seed); b = Body(lambda z: float(I(-z, *prof)), -H_, 0, e, sq, 0, 0.0, tw, notch if det else notch[:1], n, 4.0, det)
        for a, c, q in skin(m, k, b, gl): garden(m, k, b, site, a, c - a, q, rn, 1.0 if det else .4)
        for ac, hw, z0, z1, th, fl, bu in shells: shell(m, b, ac, hw, z0, z1, k, th, fl, bu, sh, mt)
        for a, z0, z1, w, d in ribs: rib(m, b, a, z0, z1, w, d, k['wh'], 44 if det else 16, light=k['lt'] if det else None, sides=12 if det else 6)
        if not shells:       # terraces that stand out from the glass at every sixth storey, with a rail of green
            for z in np.arange(-14, -H_ * .84, -24.0):
                if any(abs(z - q[0]) < q[1] * .5 + 1.5 for q in b.notch): continue
                f = lambda o, h: np.c_[b.out(z, 1, o), np.full(n, z + h)]; m.grid(np.stack([f(-.1, 0), f(1.25, .12), f(1.35, .30), f(1.35, .95), f(1.15, .95), f(1.15, .45), f(-.1, .45)], 1), k['wh'], cu=True, smooth=False)
                for i in range(int(b.r0(z) * (3.0 if det else 1.4))): q = rn.uniform(0, 2 * pi); x, y = onring(q, b.r0(z) + 1.0, b.e, b.tw(z), 0, 0, b.sq); site.add(rn.choice(('bush', 'bush', 'bush_white', 'vine', 'vine', 'vine_flower', 'bush_magenta')), (x, y, z + .7), rn.uniform(.7, 1.6), q + b.tw(z) - pi / 2)
        collar(m, b, k, site, rn, mt); r = b.r0(-H_); m.ngon(np.c_[b.out(-H_), np.full(n, -H_ - .3)], k['wh'], up=False); m.revolve([(r * .5, -H_ - r * 1.5 * tip), (r * .62, -H_ - r * .7 * tip), (r * .9, -H_)], k['wh'], n=20); m.revolve([(.05, -H_ - r * 2.3 * tip), (r * .30, -H_ - r * 1.7 * tip), (r * .5, -H_ - r * 1.5 * tip)], k['gd'], n=16); m.ball((0, 0, -H_ - r * 2.3 * tip), .5, k['lt'], 10); out.append(done(m, nm + s, k, site, 1, det))
    make('hang_lantern', 116, ([0, 14, 40, 88, 116], [8.5, 11.2, 11.6, 6.4, 2.0]), 1, notch=((-30, 9, .62), (-66, 8, .6)), shells=[(lambda u, c=c: c + .5 * u, lambda u: .40 * sin(pi * min(1, .10 + .90 * u))**.7 + .02, -128, 5, .9, lambda u: .5 + 2.2 * u**4, 1.2) for c in (0, 2.094, 4.189)], tip=1.1)
    make('hang_blade', 150, ([0, 12, 60, 122, 150], [9, 11.5, 11.8, 6.6, 1.6]), 2, e=.56, gl='gl2', notch=((-52, 9, .60),), shells=[(lambda u, c=c: c, lambda u: .52 * sin(pi * min(1, .06 + .90 * u))**.8 + .02, -166, 7, 1.2, lambda u: .4 + 2.4 * u**4, .8) for c in (0, pi)], tip=1.0)
    make('hang_stack', 84, ([0, 24, 25, 48, 49, 68, 69, 84], [13.5, 13.0, 10.8, 10.2, 8.2, 7.6, 5.4, 2.6]), 3, sq=2.6, notch=((-28, 7, .66), (-52, 7, .64)), ribs=[(lambda u, c=c: c + .9 * u, -90, 4, lambda u: .35 + .75 * u, lambda u: .5 + .5 * u) for c in np.arange(4) * pi / 2], tip=.9)
    make('hang_spiral', 130, ([0, 10, 96, 130], [8.5, 10.2, 7.4, 1.8]), 4, sq=3.0, tw=lambda z: z * .0135, ribs=[(lambda u, c=c: c, -138, 4, lambda u: .30 + .75 * u, lambda u: .45 + .45 * u) for c in np.arange(4) * pi / 2 + pi / 4], notch=((-44, 8, .62),), tip=1.0)
    make('hang_drop', 62, ([0, 8, 24, 46, 62], [5.5, 7.6, 9.6, 5.8, 1.5]), 5, gl='gl2', shells=[(lambda u, c=c: c - .7 * u, lambda u: .62 * sin(pi * min(1, .10 + .88 * u))**.8 + .02, -70, 4, .7, lambda u: .4 + 1.6 * u**4, 1.0) for c in (0, pi)], tip=1.2)
    make('hang_petal', 98, ([0, 12, 70, 98], [9.5, 13.0, 8.4, 2.4]), 6, e=.82, notch=((-36, 9, .64), (-62, 7, .62)), shells=[(lambda u, c=c: c + .8 * u, lambda u: .78 * sin(pi * min(1, .08 + .86 * u))**.9 + .02, -108, 6, 1.0, lambda u: .5 + 2.6 * u**4, 1.4) for c in (.4, 3.54)], tip=1.0)
    return out
def gallery(m, k, site, rn, side):
    """Open walk under the garden, all round on both sides: columns, lit rooms behind them, glazed bays and flower boxes."""
    n = 544; s = 2 * pi / n; a = np.arange(n) * s; e = np.linspace(0, 2 * pi, 721); HU, SG, GG = material('RingPlates', platem), material('HangSlots', slots()), material('GalleryGlass', slots(.50, 3.0)); lt = k['lt']; ring = lambda sec, mat: m.grid(np.stack([at(e, x, z) for x, z in sec], 1), mat, smooth=False)
    for sg in (1, -1):
        F, B_ = sg * (H - .5), sg * (H - 3.3); m.grid(np.stack([at(e, B_, z) for z in (1.2, 4.8)], 1), GG, uv=np.stack(np.broadcast_arrays((e * L.RING_R)[:, None], np.array([.02, .98])[None]), -1), smooth=False); ring([(F, 1.2), (B_, 1.2)], k['st']); ring([(B_, 4.8), (sg * (H - .35), 4.8)], k['wd']); ring([(sg * (H - .35), 4.8), (sg * (H - .35), 5.8), (F, 5.8)], HU); ring([(sg * (H - 1.7), 4.77), (sg * (H - 1.35), 4.77)], lt); w = .30 / L.RING_R; bars(m, np.stack([a - w, a + w], 1), sg * (H - 1.05), sg * (H - .42), 1.2, 4.8, k['wh'], ends=True)
        f = lat(a * L.RING_R / 38, sg, 11) + .5 * lat(a * L.RING_R / 11, sg, 12); gz = f > .16; q = a[gz]; bars(m, np.stack([q + w, q + s - w], 1), F - sg * .12, F - sg * .06, 1.55, 4.55, side, ends=False, v0=0); [bars(m, np.stack([q + w, q + s - w], 1), F - sg * .3, F + sg * .05, lo, hi, k['wh'], ends=False) for lo, hi in ((1.2, 1.6), (4.5, 4.8))]; mid = q + s / 2; bars(m, np.stack([mid - w * .4, mid + w * .4], 1), F - sg * .2, F + sg * .04, 1.5, 4.6, k['wh'], ends=False)
        q = a[~gz]; bars(m, np.stack([q + w, q + s - w], 1), sg * (H - .95), sg * (H - .15), 1.0, 1.95, HU, ends=True)
        r2 = random.Random(40 + sg); u = 0.0; X = lambda z, o=0.0: sg * (H - 1.2 * (1.2 - z) / 3.8 + o)       # long bands of windows in the hull below the walk, broken by solid plates
        while u < 2 * pi - 30 / L.RING_R:
            v = min(u + r2.uniform(26, 84) / L.RING_R, 2 * pi - 8 / L.RING_R); q = np.linspace(u, v, 3 + int((v - u) * L.RING_R / 9)); m.grid(np.stack([at(q, X(-.18, .12), -.18), at(q, X(-1.72, .12), -1.72)], 1), SG, uv=np.stack(np.broadcast_arrays((q * L.RING_R)[:, None], np.array([.02, .98])[None]), -1), smooth=False)
            band(m, q, [(X(-.05, .02), -.05), (X(-.05, .30), -.09), (X(-.05, .30), -.20), (X(-.20, .10), -.20)], k['wh']); band(m, q, [(X(-1.72, .10), -1.72), (X(-1.72, .22), -1.74), (X(-1.72, .22), -1.84), (X(-1.90, .0), -1.90)], k['wh']); u = v + r2.choice((5.9, 5.9, 11.8, 17.7)) / L.RING_R
        for b in q:
            for j in range(3):
                t = rn.random(); p = at(b + s * (.2 + .3 * j) + rn.uniform(-.06, .06) * s, sg * (H - .45), 1.85)
                if t < .62: site.add(rn.choice(('bush', 'bush', 'bush_white', 'bush_magenta', 'bush_coral', 'bush_purple')), p, rn.uniform(.75, 1.35))
                elif t < .80: p = at(b + s * (.2 + .3 * j), sg * (H - .10), 1.9); site.add('vine' if t < .74 else 'vine_flower', p, rn.uniform(.6, 1.5), atan2(-cos(b) * sg, sin(b) * sg) - pi / 2)
def under(m, k):
    """Lattice girders between the big ribs of the underside, with nodes, and cross pieces."""
    n = 240; a = np.arange(n) * 2 * pi / n; W, mt = k['wh'], k['mt']; e = np.linspace(0, 2 * pi, 361)[:-1]
    for x0, z0, x1, z1 in ((19.6, -9.1, 8.4, -12.0), (-19.6, -9.1, -8.4, -12.0)):
        for x, z in ((x0, z0), (x1, z1)): m.tube(at(e, x, z), .30, W, 6, closed=True)
        for i in range(n): b = a[(i + 1) % n] if i < n - 1 else 2 * pi; m.tube([at(a[i], x0 if i % 2 else x1, z0 if i % 2 else z1), at(b, x1 if i % 2 else x0, z1 if i % 2 else z0)], .20, W, 5, cap=False)
    for i in range(0, n, 2): m.tube([at(a[i], 8.4, -12.0), at(a[i], 0, -13.6), at(a[i], -8.4, -12.0)], .22, W, 5)
def vary(site, near):
    """Hanging green of both rims: long and thick in some places, bare in others, not one even row."""
    fl_ = []
    for n in ('vine', 'vine_flower'):
        out = [] if n == 'vine' else fl_
        for p in site.p.get(n, []):
            r = hypot(p[0] - L.RING_C[0], p[1] - L.RING_C[1]) - L.RING_R
            if abs(r) < H - .4 or p[2] < L.RING_Z + 6.7: out.append(p); continue
            a = atan2(p[0] - L.RING_C[0], L.RING_C[1] - p[1]) * L.RING_R; f = float(lat(a / 34, np.sign(r), 21) + .6 * lat(a / 9, np.sign(r), 22))
            if near and f < -.60: continue
            top = 3.4 if r > 0 else 1.25 if near and -1.45 < a / L.RING_R < -.75 else 3.0 if abs(a) < radians(62) * L.RING_R else 9      # natural size where the camera crosses the rim, and none so long that its end shows below the hull from the other side
            q = p[3] * float(np.clip(.95 + f * .9, .45, 1.9 if near else 1.3)); (fl_ if not near and int(p[0] * 7) % 5 < 2 else out).append((*p[:3], min(q, top), *p[4:]))      # on the far rim, which stands in the shade, two of five flower. All green and nearly twice as long they were black curtains under the horizon
            if not near and f > .45: b = (a + 1.1 * (1 if int(a) % 2 else -1)) / L.RING_R; w = at(b, r, p[2] - L.RING_Z); out.append((float(w[0]), float(w[1]), p[2], min(q * .72, top), *p[4:]))       # a second one beside it where the green is thick
        if n in site.p: site.p[n] = out
