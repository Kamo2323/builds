"""The ring in the sky: body, garden deck with lake and forest, hanging towers and waterfalls."""
from core import *
import mats as M, arch as A, rimwalk, shore, beach, hull
s = fresh(); random.seed(5); rg = np.random.default_rng(5); PL = lib('plants'); k = A.mset(); k['plants'] = PL; C = coll('ring')
def place(sec, n=720, a0=0, a1=2 * pi):
    """Turn a cross-section of (outward offset, height) into a ring surface."""
    a = np.linspace(a0, a1, n, endpoint=abs(a1 - a0 - 2 * pi) > 1e-6); sec = np.asarray(sec, float); R = L.RING_R + sec[:, 0]
    return np.stack([L.RING_C[0] + np.outer(np.sin(a), R), L.RING_C[1] - np.outer(np.cos(a), R), np.broadcast_to(L.RING_Z + sec[:, 1], (n, len(sec)))], -1)
m = Mesh(); full = lambda sec, mat, sm=True, fl=False: m.grid(place(sec), mat, cu=True, smooth=sm, flip=fl)
W, ST, LT, GD = k['wh'], k['st'], k['lt'], k['gd']; H = L.RING_W / 2
under = M.facade('FacadeUnder', bay=5.2, fh=7.0, band=.8, mull=.25, lit=.40, power=1.0, refl=.12); side = M.facade('FacadeSide', bay=2.6, fh=4.6, band=.7, lit=.40, power=1.0)
HU = material('RingPlates', hull.platem)
# underside: smooth white keel with two glass bands, thin gold light lines, then side galleries
full([(H, 1.2), (H - 1.2, -2.6), (H - 4.5, -5.4), (19, -7.6)], HU); full([(19, -7.6), (18.7, -7.1), (8.3, -9.6), (8, -10.2)], under); full([(8, -10.2), (4, -11.6), (0, -12.0), (-4, -11.6), (-8, -10.2)], HU); full([(-8, -10.2), (-8.3, -9.6), (-18.7, -7.1), (-19, -7.6)], under); full([(-19, -7.6), (-H + 4.5, -5.4), (-H + 1.2, -2.6), (-H, 1.2)], HU)
for x, z in ((19.1, -7.75), (7.9, -10.35), (-7.9, -10.35), (-19.1, -7.75)): full([(x + .18, z), (x - .18, z)], LT, fl=False)
for sg in (1, -1):
    f = sg < 0; q = lambda P: P if sg > 0 else P[::-1]
    full(q([(sg * (H + .1), 6.9), (sg * (H + .35), 6.4), (sg * (H + .1), 5.8), (sg * (H - .5), 5.8)]), W); full(q([(sg * (H - 1.0), 6.9), (sg * (H + .1), 6.9)]), W); full(q([(sg * (H - 1.0), 5.0), (sg * (H - 1.0), 6.9)]), W); full(q([(sg * (H + .37), 6.45), (sg * (H + .37), 6.25)]), LT)
    full(q([(sg * (H - .5), 1.2), (sg * (H + .2), 1.0), (sg * H, .4), (sg * (H - .1), .1)]), W); r_ = np.array([(H - .4) * sg, 8.05]); P = place([r_, r_ + (.01, 0)])[:, 0]; m.tube(P, .05, GD, 5, closed=True); full([((H - .4) * sg, 6.9), ((H - .4) * sg, 8.05)], k['cg'])
# ribs across the underside
sec = np.array([(H + .3, 1.4), (H - 1.0, -2.9), (H - 4.4, -5.8), (19, -8.1), (8, -10.8), (0, -12.7), (-8, -10.8), (-19, -8.1), (-H + 4.4, -5.8), (-H + 1.0, -2.9), (-H - .3, 1.4)])
for a in np.arange(0, 360, 3.0):
    w = .55 if a % 9 else 1.1; q = np.concatenate([place(sec, 2, radians(a) - w / L.RING_R, radians(a) + w / L.RING_R)]); m.grid(q, W, smooth=False); up = q + (0, 0, .7); m.grid(np.stack([q[0], up[0]]), W, smooth=False, flip=True); m.grid(np.stack([q[1], up[1]]), W, smooth=False)
# finer things underneath: thin ribs, pipes, a walkway for maintenance, lamps and machine boxes
for a in np.arange(0, 360, .75):
    if abs(a % 3) < .1 or abs(a % 3 - 3) < .1: continue
    w = .13; q = place(sec * (1, 1) + (0, .28), 2, radians(a) - w / L.RING_R, radians(a) + w / L.RING_R); m.grid(q, W, smooth=False)
for x_, z_, r_ in ((13.4, -9.45, .30), (12.3, -9.75, .20), (-13.4, -9.45, .30), (-14.6, -9.15, .16), (23.2, -7.15, .24), (-23.2, -7.15, .24), (4.4, -12.6, .16), (-4.4, -12.6, .16)): P_ = place([(x_, z_), (x_, z_ + .01)])[:, 0]; m.tube(P_, r_, k['mt'], 5, closed=True)
full([(1.1, -14.2), (-1.1, -14.2)], k['mt']); full([(1.1, -14.15), (1.1, -13.1)], k['cg']); full([(-1.1, -14.15), (-1.1, -13.1)], k['cg'])
r3 = random.Random(3)
for i in range(520):
    a = r3.uniform(0, 2 * pi); x_ = r3.choice((-24, -21.5, -16, -11, 11, 16, 21.5, 24)); z_ = float(np.interp(abs(x_), [0, 8, 19, 24.5, 28], [-12.7, -10.9, -8.2, -5.9, -2.9])) - .5; R_ = L.RING_R + x_; m.box((L.RING_C[0] + sin(a) * R_, L.RING_C[1] - cos(a) * R_, L.RING_Z + z_), (r3.uniform(1, 3.4), r3.uniform(1, 2.2), r3.uniform(.6, 1.6)), k['mt'] if r3.random() < .6 else W, (0, 0, a))
for a in np.arange(0, 2 * pi, 4.6 / L.RING_R):
    for x_, z_ in ((27.6, -3.9), (-27.6, -3.9)): R_ = L.RING_R + x_; m.box((L.RING_C[0] + sin(a) * R_, L.RING_C[1] - cos(a) * R_, L.RING_Z + z_), (.5, .16, .16), LT, (0, 0, a))
# deck: rolling lawn, sand and a long lake
na, nx = 1500, 44; th = np.linspace(0, 2 * pi, na, endpoint=False); x = np.linspace(-H + 1.0, H - 1.0, nx); TH, X = np.meshgrid(th, x, indexing='ij'); S_ = TH * L.RING_R
lc = 6.0 * np.sin(TH * 7 + .8) - 3 * np.exp(-((((np.degrees(TH) + 180) % 360 - 180) + 56) / 26)**2); lw = 9.5 + 5.5 * np.sin(TH * 11 + 2) + 4 * np.sin(TH * 5); near = np.exp(-((((np.degrees(TH) + 180) % 360 - 180) + 56) / 30)**4); lw = lw * (1 - near) + 13.5 * near
d = np.abs(X - lc) - lw + 1.2 * np.sin(S_ * .09) + .7 * np.sin(S_ * .23 + X * .3); hgt = 5.15 + 2.0 * smooth(d / 13) + .5 * np.sin(S_ * .05 + X * .2) * smooth(d / 5) - 3.6 * smooth(-d / 10.5) - .10 * np.sin(S_ * .9 + X * .5) * smooth(-d / 4); edge = smooth((H - 1.0 - np.abs(X)) / 2.5); hgt = np.where(d > 0, 5.0 + (hgt - 5.0) * edge, hgt)
R = L.RING_R + X; P = np.stack([L.RING_C[0] + np.sin(TH) * R, L.RING_C[1] - np.cos(TH) * R, L.RING_Z + hgt], -1); wz = L.RING_Z + 4.95
walk_, P[..., 2] = (lambda q: (q[0], q[1] + L.RING_Z))(rimwalk.ground(th, x, P[..., 2] - L.RING_Z))
SH = shore.Shore(th, x, P, d); P = SH.P
def deck(t):
    """Garden ground: meadow, gravel path, beach. Under water it is the river bed: rippled sand and stones with moving sunlight, and the water takes out the red with every metre."""
    P_ = t.pos(); px_, py_, pz_ = P_.xyz(); z = pz_ - wz; lp = t.n('LightPath'); n = t.noise(P_, .8, 4); wob = t.noise(P_, .55, 5, .65); sand = (z + (wob - .5) * .5).step(.22, .40, 1, 0); u, v, _ = t.uv().xyz(); path = (v + (u * .021).sin() * 4.5 - 36.5).abs().step(1.3, 1.6, 1, 0) * (z > .3); fi = t.noise(P_, 7, 4, .75); m_ = t.noise(P_, .30, 5, .65)
    gp = str(M.TEX / 'leafy_grass_4k'); sp = str(M.TEX / 'coast_sand_01_4k'); q1, q2 = P_.scale(1 / 2.6), P_.scale(1 / 2.2); gi = t.img(gp + '_diff.jpg', q1); g = t.mix(t.noise(P_, .07, 5).step(.3, .7), (.034, .062, .014), (.070, .098, .026)); g = t.mix(m_.step(.56, .80) * .4, g, (.13, .125, .045)); g = t.mix(m_.step(.45, .22) * .6, g, (.018, .036, .010)); g = t.mix(.40, g, gi.vmul((.62, .82, .42))).scale(fi * .42 + .58)
    si = t.img(sp + '_diff.jpg', q2); lum = si.dot((.3, .5, .2)); run, top_ = M.lap(t, P_); film = (run - z).step(0, .012) * (z > -.01); wet = (z - top_).step(0, .12, 1, 0); s_ = t.mix(.55, si.vmul((1.5, 1.5, 1.5)), t.vec(.56, .49, .38).scale(lum * 1.6 + .45)); s_ = s_.scale(1 - wet * .42)
    peb = t.voro(P_, 1.9); stone = (t.noise(P_, .35, 4, .6).step(.52, .62)) * peb.step(.16, .30, 1, 0) * z.step(-.25, -.9); s_ = t.mix(stone * .8, s_, t.mix(t.white(P_.scale(1.9).vadd((.5, .5, .5))), (.16, .15, .13), (.38, .35, .30)))
    s_, hs = shore.sand(t, P_, z, s_, lum, wet, wob); sand = (z + (wob - .5) * .5 + (t.noise(P_, 3.1, 4, .7) - .5) * .20).step(.26, .42, 1, 0); wet = wet * z.step(-.12, -.03); lum = t.fmix(path, (hs - fi * .12) * 2, lum)      # a finer border between grass and sand, no shine of wet sand below the water, and the height of the sand with its footprints for the bump
    c = t.mix(sand, g, s_); c = t.mix(path, c, t.vec(.50, .45, .37).scale(lum * 1.2 + .5)); dep = (z * -1).max(0)
    tr = S(t.t, lp.outputs['Is Transmission Ray']); way = S(t.t, lp.outputs['Ray Length']) * tr + dep * 1.35; k_ = lambda a: (way * -a).exp(); ab = t.vec(k_(.50), k_(.078), k_(.066)); c = M.pale(t, c.vmul(ab), dep.step(0, .5, 1, 1)); lit = dep.step(.02, .5) * (dep * -.22).exp() * .55
    ro = t.fmix(film, t.fmix(wet * sand, .85, .30), .05); body = t.pbr(c.scale(1 - lit), ro, normal=t.bump(t.fmix(sand, (fi + n * .6) * (1 - path * .7), (lum * .5 + fi * .12) * (1 - film * .8)), .08, .8), spec=.3)
    body = t.mixs(M.foam(t, P_, z - run, .020) * (z > .0), body, t.node('BsdfDiffuse', Color=(.84, .87, .86)))      # the last run of each small wave: a clear film with a lace of bubbles, and dark sand where it has been
    return t.add(body, t.add(t.node('BsdfDiffuse', Color=c.vmul(M.nets(t, P_, 7.4)).scale(lit * .41), Normal=t.vec(*L.KEY2)), t.emit((.003, .046, .066), (1 - k_(.16)) * tr * 1.35)))
dk = material('Deck', deck); m.grid(P, dk, cu=True, uv=None); q = (np.arange(na)[:, None] * nx + np.arange(nx - 1)).ravel(); q = np.stack([q, (q + nx) % (na * nx), (q + nx) % (na * nx) + 1, q + 1], 1); dep = wz - P[..., 2].ravel(); m.raw(np.c_[P[..., :2].reshape(-1, 2), np.full(na * nx, wz)], q[(dep[q] > -.4).any(1)], M.water('Lake', chop=.62, clear=True), uv=np.stack([dep - .035, 0 * dep], 1))      # the surface knows the depth below it
m.make('ring_body', C)
shore.settle(SH, D.objects['ring_body'])
np.savez(WORK / 'deck.npz', P=P, d=d, x=x, walk=walk_)
# plants on the deck
def deckpt(deg, xx): a = radians(deg) % (2 * pi); i = int(a / (2 * pi) * na) % na; j = int(np.clip((xx - x[0]) / (x[-1] - x[0]) * (nx - 1), 0, nx - 1)); return P[i, j], d[i, j]
S1, S2 = A.Site(), A.Site(); CAM = np.load(WORK / 'cam.npy')[:int(5 * 120), :3]
def in_way(p, r=7.5): return bool(((np.hypot(CAM[:, 0] - p[0], CAM[:, 1] - p[1]) < r) & (CAM[:, 2] - p[2] < 19)).any())       # no trees where the camera flies
for i in range(6800):
    g = random.uniform(-180, 180); xx = random.uniform(-H + 2.5, H - 2.5); p, dd = deckpt(g, xx); near_ = L.DECK[0] < g < L.DECK[1]; path = abs((xx + H - 1.0) + 4.5 * sin((g % 360) * pi / 180 * L.RING_R * .021) - 36.5) < 2.4
    if dd < 1.4 or path: continue
    r = random.random(); q = S1 if near_ else S2
    if near_ and xx < -6 and dd < 9 and g < -34 and r < .45: continue         # keep the view over the lake open
    if r < .52 and near_ and in_way(p): continue
    if r < .44: q.add(random.choice(('tree_green', 'tree_green', 'tree_jaca', 'tree_olive', 'palm')), p, random.uniform(.9, 1.5) if near_ else random.uniform(.55, 1.25))
    elif r < .52: q.add('cypress', p, random.uniform(.6, 1.1))
    elif r < .92: q.add(random.choice(('bush', 'bush', 'bush_magenta', 'bush_coral', 'bush_white', 'bush_purple')), p, random.uniform(1.4, 2.8))
for i in range(3900):
    g = random.uniform(L.DECK[0], L.DECK[1]); xx = random.uniform(-H + 2, H - 2); p, dd = deckpt(g, xx)
    if .5 < dd < 4: S1.add(random.choice(('lavender', 'grass', 'grass', 'bush_magenta', 'bush_white')), p, random.uniform(.8, 1.5))
for i in range(720):       # vines over both rims
    g = i * .5 + random.uniform(-.2, .2)
    if random.random() < .74:
        for sg in (1, -1): a = radians(g); R_ = L.RING_R + sg * (H + .1); q = (L.RING_C[0] + sin(a) * R_, L.RING_C[1] - cos(a) * R_, L.RING_Z + 6.9); (S1 if L.DECK[0] < g - 360 * (g > 180) < 20 else S2).add('vine' if random.random() < .8 else 'vine_flower', q, random.uniform(1.6, 3.6), atan2(-cos(a) * sg, sin(a) * sg) - pi / 2)
def meadow(name, blades, h, seed, flowers=0, fm=None, heads=0, tufts=46, pull=.45, wide=1.55):
    """One round patch of grass. It thins out and gets lower toward its edge, so neighbours melt together and the last patch frays into the sand. Blades lean in tufts. Seed heads stand above them, flowers have petals."""
    r = np.random.default_rng(seed); c = hidden(name); m = Mesh(); disc = lambda n, w=1.0: (lambda q, a: np.stack([np.cos(a) * q, np.sin(a) * q], 1))(wide * w * r.beta(2.0, 2.0, n) ** .92, r.uniform(0, 6.283, n)); n = blades
    p = disc(n); k = disc(tufts); near = ((p[:, None] - k[None]) ** 2).sum(-1).argmin(1); p += (k[near] - p) * (r.uniform(0, 1, n) ** (.5 if pull > .5 else 1) * pull)[:, None]; rho = np.linalg.norm(p, axis=1) / wide; tuft_h = r.uniform(.70, 1.25, tufts)[near]; a = r.uniform(0, 6.283, tufts)[near] + r.normal(0, 1.1, n); d = np.stack([np.cos(a), np.sin(a), 0 * a], 1); sd = np.stack([-d[:, 1], d[:, 0], 0 * a], 1); H_ = (h * r.uniform(.42, 1.12, n) * tuft_h * (1.08 - .62 * np.clip(rho, 0, 1) ** 2))[:, None]; w = r.uniform(.0050, .0115, n)[:, None] * (h / .16) ** .6; ln = r.uniform(.15, .80, n)[:, None] * H_; p = np.c_[p, np.zeros(n)]
    q0, q1, q2 = p - (0, 0, .02), p + d * ln * .30 + H_ * .62 * np.array([0, 0, 1]), p + d * ln + H_ * np.array([0, 0, 1]); v = np.stack([q0 - sd * w, q0 + sd * w, q1 - sd * w * .8, q1 + sd * w * .8, q2], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 5; u = np.clip(r.uniform(0, .93, tufts)[near] * .55 + r.uniform(0, .44, n) + .06 * (rho > .8), 0, .97); uv = np.stack([np.repeat(u, 5), np.tile([.1, .1, .6, .6, 1], n)], 1)
    m.raw(v, i + [0, 1, 3, 2], GRASSM, uv, True); m.raw(v, i + [2, 3, 4], GRASSM, uv, True)
    def stalks(n, lo, hi):      # thin stems, returns their tips and directions
        f = np.c_[disc(n, .92), np.zeros(n)]; a = r.uniform(0, 6.283, n); d = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * r.uniform(.05, .32, n)[:, None] + (0, 0, 1); tp = f + d * (h * r.uniform(lo, hi, n))[:, None]; s = np.stack([-np.sin(a), np.cos(a), 0 * a], 1) * .0017; m.raw(np.stack([f - s, f + s, tp + s, tp - s], 1).reshape(-1, 3), np.arange(n * 4).reshape(-1, 4), GRASSM, np.tile([[.30, .3], [.30, .3], [.80, .9], [.80, .9]], (n, 1)), True); return tp, d / np.linalg.norm(d, axis=1)[:, None]
    if heads:      # ripe ears that glow when the sun stands behind them
        tp, d = stalks(heads, 1.15, 1.75); L_ = r.uniform(.045, .095, heads)[:, None]
        for q in (0, 1.57): s = np.stack([np.cos(tp[:, 0] * 40 + q), np.sin(tp[:, 0] * 40 + q), 0 * tp[:, 0]], 1) * .0062; m.raw(np.stack([tp - d * L_ * .3, tp + d * L_ * .22 - s, tp + d * L_, tp + d * L_ * .22 + s], 1).reshape(-1, 3), np.arange(heads * 4).reshape(-1, 4), GRASSM, np.tile([[.99, .8], [.99, .9], [.99, 1], [.99, .9]], (heads, 1)), True)
    if flowers:      # five petals and a heart, turned up to the light
        tp, d = stalks(flowers, .80, 1.35); d = d + r.normal(0, .28, d.shape); d /= np.linalg.norm(d, axis=1)[:, None]; a1 = np.cross(d, (1, .2, 0)); a1 /= np.linalg.norm(a1, axis=1)[:, None]; a2 = np.cross(d, a1); e = (r.uniform(.015, .029, flowers) * (1.5 if fm is FC[1] else 1))[:, None]; dirn = lambda g: a1 * np.cos(g) + a2 * np.sin(g)
        for q in range(5): g = q * 1.2566; m.raw(np.stack([tp, tp + dirn(g - .55) * e * .72 + d * e * .22, tp + dirn(g) * e + d * e * .16, tp + dirn(g + .55) * e * .72 + d * e * .22], 1).reshape(-1, 3), np.arange(flowers * 4).reshape(-1, 4), fm or WFL, None, False)
        m.raw(np.stack([tp + dirn(g) * e * .26 + d * e * .20 for g in (0, 1.57, 3.14, 4.71)], 1).reshape(-1, 3), np.arange(flowers * 4).reshape(-1, 4), FC[0] if fm is not FC[0] else FC[1], None, False)
    m.make(name, c); return c
def grassm(t):
    """Blades: deep green at the foot, lighter at the tip, straw among them. Whole parts of the meadow are drier, others lush. The sun shines through."""
    r, k_, _ = t.uv().xyz(); P_ = t.pos(); a = t.noise(P_, .07, 5).step(.3, .7); b_ = t.noise(P_, .30, 5, .65); c = t.mix(a, (.038, .098, .016), (.112, .184, .034)); c = t.mix((r * .70 + .1).clamp(), c, (.158, .212, .046)); c = t.mix((r > .84) * .7, c, (.30, .255, .115)); c = t.mix(b_.step(.54, .80) * .45, c, (.205, .195, .078)); c = c.scale((k_ * .95 + .22) * (r * .3 + .85)); c = t.mix((r > .98) * .95, c, (.47, .39, .235))
    m_ = t.vec(.132, .168, .042).scale(k_ * .95 + .22); return t.mixs(S(t.t, t.n('LightPath').outputs['Is Diffuse Ray']), t.mixs(.45, t.pbr(c, .48, spec=.35), t.node('BsdfTranslucent', Color=c.vmul((1.55, 1.50, .62)))), t.mixs(.45, t.node('BsdfDiffuse', Color=m_), t.node('BsdfTranslucent', Color=m_.vmul((1.55, 1.50, .62)))))      # bounced light needs only the mean colour
GRASSM = material('MeadowBlade', grassm); WFL = material('MeadowFlower', lambda t: t.mixs(.4, t.node('BsdfDiffuse', Color=(.80, .78, .72)), t.node('BsdfTranslucent', Color=(.85, .80, .70)))); MD = hidden('meadow'); FC = [material(f'Wild{i}', lambda t, c=c: t.mixs(.4, t.node('BsdfDiffuse', Color=c), t.node('BsdfTranslucent', Color=c))) for i, c in enumerate(((.80, .54, .05), (.72, .085, .030), (.20, .20, .66), (.74, .30, .52)))]
[MD.children.link(meadow(f'md{i}', nb, h_, 40 + i, fl, fm_, hd, *((9, .97) if i > 9 else ()))) for i, (h_, fl, nb, fm_, hd) in enumerate(((.12, 0, 1500, None, 0), (.17, 10, 1500, None, 0), (.22, 130, 1500, WFL, 10), (.15, 12, 1500, FC[0], 0), (.36, 14, 1300, FC[3], 60), (.40, 110, 1200, FC[1], 40), (.30, 170, 1300, FC[0], 24), (.34, 150, 1300, FC[2], 30), (.30, 150, 1300, FC[3], 24), (.44, 40, 1100, WFL, 90), (.17, 0, 420, None, 8), (.26, 3, 340, WFL, 22)))]
def drift(x_, y_): return sin(x_ * .11 + 1.3) * sin(y_ * .13) + .7 * sin(x_ * .27 + y_ * .19) + .4 * sin(y_ * .41 - x_ * .33 + 2)
def deckz(deg, xx):      # exact height of the lawn, so that no grass patch sinks into it
    a = (radians(deg) % (2 * pi)) / (2 * pi) * na; i = int(a) % na; fa = a - int(a); b = float(np.clip(np.interp(xx, x, np.arange(nx)), 0, nx - 1.001)); j = int(b); fb = b - j; q = P[..., 2]; i1 = (i + 1) % na; return (q[i, j] * (1 - fb) + q[i, j + 1] * fb) * (1 - fa) + (q[i1, j] * (1 - fb) + q[i1, j + 1] * fb) * fa
gp_, gs_, gi_, gr_, gt_ = [], [], [], [], []; rg2 = np.random.default_rng(77)
for g in np.arange(L.DECK[0] + 4, L.DECK[1] + 6, 1.72 / L.RING_R * 180 / pi):
    for xx in np.arange(-H + 2.2, H - 2.2, 1.72):
        g_, x_ = g + rg2.uniform(-.05, .05), xx + rg2.uniform(-.4, .4); p, dd = deckpt(g_, x_); path = abs((x_ + H - 1.0) + 4.5 * sin((g_ % 360) * pi / 180 * L.RING_R * .021) - 36.5) < 2.5
        rim = dd < 3.1
        if dd < 1.7 or path or (rim and rg2.random() < (.40 if dd > 2.4 else .70)): continue
        a_ = radians(g_); j = np.array([L.RING_C[0] + sin(a_) * (L.RING_R + x_), L.RING_C[1] - cos(a_) * (L.RING_R + x_), 0]); gp_.append((j[0], j[1], deckz(g_, x_) - .015)); e_ = .9 / L.RING_R * 180 / pi
        dr, dt_ = (deckz(g_, x_ + .9) - deckz(g_, x_ - .9)) / 1.8, (deckz(g_ + e_, x_) - deckz(g_ - e_, x_)) / 1.8; nw = np.array([-(dr * sin(a_) + dt_ * cos(a_)), -(-dr * cos(a_) + dt_ * sin(a_)), 1.0]); nw /= np.linalg.norm(nw); h_ = rg2.uniform(0, 6.28); nl_ = (nw[0] * cos(h_) + nw[1] * sin(h_), -nw[0] * sin(h_) + nw[1] * cos(h_)); gr_.append(h_); gt_.append((-asin(nl_[1]), atan2(nl_[0], nw[2])))      # each patch leans with the slope
        gs_.append(rg2.uniform(.8, 1.25)); dv = drift(j[0], j[1]) + rg2.normal(0, .25); gi_.append(rg2.integers(0, 4) if dv < .15 else rg2.choice((4, 4, 9, 2)) if dv < .55 else (5, 6, 7, 8)[int((sin(j[0] * .031) + sin(j[1] * .037 + 1) + 2) * 1.0) % 4] if dv < 1.05 else rg2.choice((4, 9)))
        if rim: gi_[-1] = 10 + int(rg2.random() < .4); gs_[-1] *= .72
scatter('meadow', gp_, MD, gs_, rot=gr_, tilt=gt_, idx=gi_, col=C, seed=5); print('INFO meadow', len(gp_))
# boulders on the shore and in the grass, reeds, undergrowth, and a boardwalk
def rockm(t):
    P_ = t.pos(); n = t.noise(P_, .9, 6, .68); f = t.noise(P_, 7, 5, .7); up = t.nor().xyz()[2]; z = P_.xyz()[2] - wz; c = t.mix(n.step(.32, .68), (.200, .185, .165), (.440, .410, .360)); c = t.mix((f > .60) * .4, c, (.46, .44, .40)); moss = (up + (n - .5) * 1.1).step(.62, .92) * z.step(.25, .8); c = t.mix(moss * .75, c, t.mix(f, (.030, .055, .014), (.085, .120, .032))); wet = z.step(.05, .32, 1, 0)
    return t.pbr(c.scale(1 - wet * .40), t.fmix(wet, .82, .22), normal=t.bump(f * .5 + n, .10, .8), spec=.4)
ROCK = material('Boulder', rockm); RK_ = hidden('boulders')
for i in range(7):
    r_ = np.random.default_rng(60 + i); nu, nv = 40, 22; a_ = np.linspace(0, 2 * pi, nu, endpoint=False)[:, None]; b_ = np.linspace(-pi / 2, pi / 2, nv)[None]; D_ = np.stack([np.cos(a_) * np.cos(b_), np.sin(a_) * np.cos(b_), np.sin(b_) * np.ones_like(a_)], -1); pn = r_.normal(0, 1, (11, 3)); pn /= np.linalg.norm(pn, axis=1)[:, None]; pd_ = r_.uniform(.55, .95, 11); q = np.maximum(D_ @ pn.T, .02) / pd_; rad = np.minimum((q ** 9).sum(-1) ** (-1 / 9), 1.15)
    nz = sum(np.sin(D_ @ r_.normal(0, 1, 3) * fq + r_.uniform(0, 6)) * am for fq, am in ((3, .05), (5, .035), (9, .02), (14, .012))); V_ = D_ * (rad * (1 + nz))[..., None] * (1.15, .9, .62); c_ = hidden(f'boulder{i}'); m = Mesh(); m.grid(V_, ROCK, cu=True, smooth=True); m.make('boulder', c_); RK_.children.link(c_)
r4 = random.Random(9); BP, BS = [], []
for i in range(150):
    g, sd = r4.uniform(L.DECK[0] + 2, L.DECK[1] - 2), r4.choice((-1, 1)); big = r4.random() < .3
    for j in range(r4.randint(3, 10)):
        g2 = g + r4.gauss(0, .16); i0 = int((radians(g2) % (2 * pi)) / (2 * pi) * na) % na; col_ = [q for q in range(nx) if (x[q] - lc[i0, 0]) * sd > 0]; tgt = r4.uniform(-1.6, .35) if i % 4 else r4.uniform(6, 14); jj = min(col_, key=lambda q: abs(d[i0, q] - tgt)); p = P[i0, jj]
        if abs(d[i0, jj] - tgt) > 1.5: continue
        s_ = r4.uniform(.7, 1.5) if big and j < 2 else r4.uniform(.16, .60); BP.append((p[0] + r4.uniform(-.4, .4), p[1] + r4.uniform(-.4, .4), p[2] + s_ * .12)); BS.append(s_)
        if r4.random() < .30 and tgt < 1: S1.add('grass', (p[0] + r4.uniform(-.8, .8), p[1] + r4.uniform(-.8, .8), max(p[2], wz - .15)), r4.uniform(1.1, 2.0))
for i in range(70000):    # pebbles and small stones in bands along the water line, only where the camera comes near
    g = r4.uniform(L.DECK[0], L.DECK[1]); i0 = int((radians(g) % (2 * pi)) / (2 * pi) * na) % na; sd = r4.choice((-1, 1)); tgt = r4.gauss(.1, .75) + .5 * sin(g * 7.7); jj = min((q for q in range(nx) if (x[q] - lc[i0, 0]) * sd > 0), key=lambda q: abs(d[i0, q] - tgt)); p = P[i0, jj]
    if sin(g * 5.1 + sd) + .8 * sin(g * 13.7 + 2 * sd) < -.35 or sin(p[0] * 1.9 + g) * sin(p[1] * 1.6) + .6 * sin(p[0] * .7 - p[1] * .9) < .22 or np.hypot(CAM[::8, 0] - p[0], CAM[::8, 1] - p[1]).min() > 34: continue
    s_ = r4.uniform(.035, .11) * (2.0 if r4.random() < .08 else 1); q_ = (p[0] + r4.gauss(0, .55), p[1] + r4.gauss(0, .55)); rr = np.hypot(q_[0] - L.RING_C[0], q_[1] - L.RING_C[1]) - L.RING_R; BP.append((*q_, deckz(g, rr) + s_ * .1)); BS.append(s_)
rimwalk.mow('meadow', MD, [gp_, gs_, gi_, gr_, gt_], C, deckz, beach.clearings(SH), beach.things(SH, C, k, random.Random(8), None, None, deckpt, True))
rimwalk.decking(); KB = beach.things(SH, C, k, random.Random(8), material('RimStone', rimwalk.limestone), S1, deckpt); shore.finish(SH, C, dk, GRASSM, BP, BS, beach.blocked()); print('INFO boulders', len(BP))
for i in range(5200):
    g = r4.uniform(L.DECK[0], L.DECK[1]); xx = r4.uniform(-H + 1.5, H - 1.5); p, dd = deckpt(g, xx); w_ = sin(g * 1.9 + 1) + .8 * sin(g * 5.3 + xx * .2)
    if -.5 < dd < .5 and sin(g * 3.1 + 2) > .1: S1.add('grass', (p[0], p[1], max(p[2], wz - .2)), r4.uniform(1.0, 2.1))
    elif dd > 6.5 and w_ > .15 and (xx < 0 or abs(dd - 7.6) > 2.6) and not in_way(p, 4): S1.add(r4.choice(('bush', 'bush', 'fern', 'bush', 'bush_white', 'bush_purple', 'lavender')), p, r4.uniform(.45, 1.15))
gg = np.radians(np.arange(L.DECK[0], L.DECK[1], .22)); lcg = np.interp(gg % (2 * pi), th, lc[:, 0]); lwg = np.interp(gg % (2 * pi), th, lw[:, 0]); xc = np.minimum(lcg + lwg + 7.4 + 1.1 * np.sin(gg * 31), H - 3.6)
uf = lambda v, n_, mode=None: np.convolve(np.pad(v, n_ // 2, mode='edge'), np.ones(n_) / n_, 'valid')
xc = uf(xc, 9, mode='nearest'); zc = np.array([max(deckz(degrees(q), v + o) for o in (-1.3, 0, 1.3)) for q, v in zip(gg, xc)]); zc = uf(zc, 15, mode='nearest') + .34
hull.vary(S1, True); hull.vary(S2, False); gm = Mesh(); hull.gallery(gm, k, S2, random.Random(14), side); hull.under(gm, k); gm.make('ring_gallery', C)
rimwalk.clear(S1, deckz, np.concatenate([beach.clearings(SH), beach.blocked()])); em = Mesh(); rimwalk.edge(em, S1, k, th, walk_, random.Random(21)); em.make('rim', C); beach.boardwalk(C, KB, S1, gg, xc, zc, SH, random.Random(4))
np.save(WORK / 'shrubs.npy', np.array([(p[0], p[1], p[3]) for n in S1.p if n.startswith(('bush', 'lavender', 'fern', 'bougain', 'tree', 'palm')) for p in S1.p[n]], float)); S1.flush(C, PL, 'deck_near'); S2.flush(C, PL, 'deck_far', far=True)
# hanging towers
near_, far_ = hull.towers(k, 1), hull.towers(k, 0); order = [0, 3, 1, 5, 2, 4, 0, 1, 3, 5, 4, 2]; hw = coll('hang', C); g = 0; i = 0; rn = random.Random(11); POS = []
for g in list(np.arange(10.5, 180, 10.2)) + list(-np.arange(10.5, 180, 10.2)):
    g = g + rn.uniform(-1.6, 1.6); xx = rn.uniform(-9, 9); j = order[i % len(order)]; i += 1; sc = rn.choice((.52, .66, .84, 1.0, 1.12)) * rn.uniform(.95, 1.05) * (.92 if j == 1 else 1)
    if rn.random() < .20: continue
    x_, y_, _ = L.ring_pt(g, L.RING_R + xx); near = L.DECK[0] - 32 < g < 62; inst((near_ if near else far_)[j], (x_, y_, L.RING_Z - 8.6), rn.uniform(0, 6.28), sc, hw); POS.append((x_, y_, 13 * sc, j))
np.save(WORK / 'hang.npy', np.array(POS))
# waterfalls from the inner and outer rims
FM = M.fall_spray(); fc = coll('falls', C); LK = M.water('Lake', chop=.62, clear=True); sp = Mesh(); LIP = 1.95, 4.92      # falls: calculated drop by drop in src/spray.py. LIP: how far the spouts stick out of the ring, and their height
for n_, (g, sg, w) in enumerate(((-6.5, 1, 6), (15.5, 1, 6), (-15.8, 1, 5), (27, 1, 6), (-33, -1, 6), (40, -1, 6), (-52, 1, 6), (58, 1, 6), (-88, -1, 9), (84, -1, 9), (128, -1, 11), (-122, -1, 11), (165, -1, 12), (-160, -1, 12))):
    a = radians(g); R_ = L.RING_R + sg * (H + LIP[0]); f = Mesh(); v = np.linspace(0, .94, 25)[:, None]; y_ = v * 338; out_ = np.array([sin(a), -cos(a), 0]) * sg; along = np.array([cos(a), sin(a), 0]); mid = out_ * 1.6 * np.sqrt(y_ / 9) + np.array([16., -5., 0]) * v ** 1.7 - np.array([0, 0, 1.]) * y_      # thrown over the rim, then bent by one wind
    hw_ = np.interp(v, [0, .1, .3, 1], [.115, .135, .185, .18])      # only as wide as the water spreads
    for sd in (along, out_): f.grid(np.stack([mid + sd * q * hw_ * 8 * w for q in (-1, 1)], 1), FM, uv=np.stack([np.stack([.5 + q * hw_ for q in (-1, 1)], 1)[..., 0], np.stack([1 - v, 1 - v], 1)[..., 0]], -1), smooth=False)
    o = f.make('fall', fc, (L.RING_C[0] + sin(a) * R_, L.RING_C[1] - cos(a) * R_, L.RING_Z + LIP[1] + .06)); o.color = (n_ * 17 % 96, 0, 0, 1); o.visible_shadow = o.visible_diffuse = o.visible_transmission = o.visible_raycast = False
    # the spout: a white trough that grows out of the wall and gets thin toward its lip
    q = np.linspace(0, 1, 9); w2 = w * .6 + .1; org = np.array([L.RING_C[0] + sin(a) * R_, L.RING_C[1] - cos(a) * R_, L.RING_Z + LIP[1]]); ed = .62 * (1 - .75 * q ** 3); bt = -.14 - .85 * (1 - q) ** 1.6; o_ = np.zeros(9)
    pr = np.stack([np.stack(c, 1) for c in ((o_ - w2 - .5, ed), (o_ - w2 - .1, ed), (o_ - w2, o_), (o_ + w2, o_), (o_ + w2 + .1, ed), (o_ + w2 + .5, ed), (o_ + w2 + .25, bt), (o_ - w2 - .25, bt))], 1); G = org + along * pr[..., :1] + out_ * ((q - 1) * 2.55)[:, None, None] + np.array([0, 0, 1.]) * (pr[..., 1:] + ((1 - q) * .10)[:, None, None])
    sp.grid(G, W, cv=True, smooth=False, flip=sg < 0); sp.raw(G[-1], [c[::-sg] for c in ((0, 1, 2, 7), (2, 3, 6, 7), (4, 5, 6, 3))], W, smooth=False); sp.tube(G[-1][[0, 1, 2, 3, 4, 5]] + out_ * .01, .045, GD, 5)
    Rb = L.RING_R + sg * 27.0; sp.box((L.RING_C[0] + sin(a) * Rb, L.RING_C[1] - cos(a) * Rb, L.RING_Z + 4.33), (2 * w2 + .5, 2.9, .78), W, (0, 0, a))      # the beam that carries it, seen only where the wall is an open gallery
    sp.grid(np.stack([G[[0, -1], 2] + (0, 0, .07), G[[0, -1], 3] + (0, 0, .07)], 1), LK, uv=np.full((2, 2, 2), .22), smooth=False)
sp.make('spout', C)
save('ring')
