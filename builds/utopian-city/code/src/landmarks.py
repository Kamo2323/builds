"""Places that exist only once: the sky park, the stadium by the canal, and the seafront with its marina and concert hall. The sky park: a garden 172 m above the ground, 330 m long, on three pairs of leaning towers. It follows the curve of the streets round the ring."""
from core import *
import mats as M, arch as A, towers as W2
from streets import shore, sea
SKY_R, SKY_A = L.STREETS[1] + 5.5 * L.STREETS[0], -17.0      # radius of its curve round the ring's middle, and the wanted angle in degrees
def spots(R=SKY_R, want=SKY_A, kb=5):
    """The middles of three neighbouring blocks, so that the legs stand clear of the streets. Returns their angles."""
    n = int(max(4, floor(R * 2 * pi / L.STREETS[2] + .5))); th = [((j + .5) / n - (kb * .618) % 1 - 1) * 2 * pi for j in range(n)]; j = min(range(n), key=lambda i: abs((th[i] - radians(want) + pi) % (2 * pi) - pi)); return [th[j] + e * 2 * pi / n for e in (-1, 0, 1)]
def skypark(col, k, PL, near=False):
    """Builds it round its middle leg and sets it down in col. Returns (x, y, radius, height) of the legs for the street plan."""
    th = spots(); R = SKY_R; Zt = 172.0; c0 = np.array([R * cos(th[1]), L.RCANAL[1] + R * sin(th[1])]); C0 = np.array([0, L.RCANAL[1]]) - c0; r = random.Random(41); m = Mesh(); site = A.Site(); P = lambda s, v: C0 + np.stack([(R + v) * np.cos(th[1] + np.asarray(s, float) / R), (R + v) * np.sin(th[1] + np.asarray(s, float) / R)], -1)
    for i, a in enumerate(th):      # each leg: an upright slab outside, a leaning one inside, glass halls between them at the foot
        o = P((a - th[1]) * R, 0); put_ = lambda O, v: W2.turn(O, a + pi / 2) + o + np.array([cos(a), sin(a)]) * v; H_ = Zt - 8.2; nf = 44; lean = lambda z: -8.5 - 25 * max(0, 1 - z / 104) ** 1.9; wd = lambda z: 56 - 7 * z / H_
        for v, g, dp in ((lambda z: 5.4, 'blue', 13.5), (lean, 'clear', 12.0)):
            F = lambda z: put_(W2.rr(wd(z), dp, .5, 2), v(z)); zz, O = W2.body(m, k, F, 0, H_, g, H_ / nf, 1.5 if g == 'blue' else 3.0, (.75 if g == 'blue' else 1.35, .22, 'wh'), None, 1); W2.skin(m, np.array([O[-1], O[-1]]), [H_, Zt - 3.4], k['lou'], 1.5, 3.9)      # a dark joint up into the hull of the deck
            for j in range(2, nf, 1):
                if g == 'clear' and j % 2 == 0: W2.edge_green(site, W2.grow(O[j], 1.2), zz[j], r, 8.0, .16, .05, .5, .40, 1.0)
            for sg in (-1, 1): m.grid(np.array([[(*(put_(np.array([[sg * (wd(z) / 2 + .35), q * (dp / 2 + 1.5)]]), v(z))[0]), z) for q in (-1, 1)] for z in np.linspace(0, H_, 24)]), k['wh'], smooth=True, flip=sg < 0); m.grid(np.array([[(*(put_(np.array([[sg * (wd(z) / 2 + .05), q * (dp / 2 + 1.5)]]), v(z))[0]), z) for q in (-1, 1)] for z in np.linspace(0, H_, 24)]), k['wh'], smooth=True, flip=sg > 0)      # white end walls
        for z, w in ((15.0, 50.0),): O = put_(W2.rr(w, 24, .5, 2), -11); W2.skin(m, np.array([O, O]), [0, z], k['clear'], 3.0, 3.9); m.ngon(W2.at(O, z), k['cg'])
    s0, s1 = (th[0] - th[1]) * R - 50, (th[2] - th[1]) * R + 88; N = 90; s = np.linspace(s0, s1, N); u = np.linspace(-1, 1, N); hw = 20.5 * (1 - np.abs(u) ** 2.8) ** .66 + .2; dp_ = 1 - .62 * np.abs(u) ** 5; at_ = lambda q, z, ss=s: np.concatenate([P(ss, q), np.broadcast_to(np.asarray(z, float), (len(ss),))[:, None]], 1)
    m.grid(np.stack([at_(hw * e, Zt + dz * (dp_ if dz < -1.4 else 1)) for e, dz in ((1, .9), (1.02, .2), (1.0, -1.3), (.80, -4.6), (.45, -7.2), (0, -8.2), (-.45, -7.2), (-.80, -4.6), (-1.0, -1.3), (-1.02, .2), (-1, .9), (-.985, .9), (-.985, 0))], 1), k['wh'], smooth=True); m.grid(np.stack([at_(hw * .985, Zt), at_(hw * .985, Zt + .9), at_(hw, Zt + .9)], 1), k['wh'], smooth=False)
    [m.grid(np.stack([at_(hw * e * .99, Zt + .9), at_(hw * e * .99, Zt + 2.0)], 1), k['cg'], smooth=False) for e in (-1, 1)]; band = lambda a, b, z, mat, i0=1, i1=N - 1: m.grid(np.stack([at_(hw * a, z)[i0:i1], at_(hw * b, z)[i0:i1]], 1), mat, smooth=False)
    band(-.985, -.06, Zt + .05, k['lawn'], 0, N); band(-.06, .40, Zt + .12, k['tw'], 0, N); band(.40, .985, Zt + .04, k['st'], 0, N); p0, p1 = 16, 62; band(.50, .97, Zt + .42, k['pool'], p0, p1); [band(a, b, Zt + .50, k['wh'], p0, p1) for a, b in ((.47, .50),)]; [m.grid(np.stack([at_(hw * .47, Zt + .05)[p0:p1], at_(hw * .47, Zt + .5)[p0:p1]], 1), k['wh'], smooth=False)]      # lawn, wooden walk, and the long pool on the outer edge
    for i in range(p0, p1, 1):
        for q, w in ((.30, .60),):
            if r.random() < w: a_ = at_(hw * q, Zt)[i]; W2.life(m, k, r, a_[:2] + (r.uniform(-1, 1), r.uniform(-1, 1)), Zt + .15, .55, 1.5)
    for i in range(70): j = r.randrange(4, N - 4); q = r.uniform(-.9, .35); W2.life(m, k, r, at_(hw * q, Zt)[j][:2], Zt + .1, .28)
    for sc_, ln, v in ((-.62, 26, -.45), (.30, 20, -.5), (.74, 24, .1)):      # restaurants and a view point under white roofs
        j = int((sc_ + 1) / 2 * (N - 1)); q = at_(hw * v, Zt)[j]; a = atan2(*(at_(hw * v, Zt)[j + 1] - at_(hw * v, Zt)[j - 1])[1::-1]); O = W2.turn(W2.rr(ln, 9, 3.5, 5), a) + q[:2]; W2.skin(m, np.array([O, O]), [Zt, Zt + 4.2], k['clear'], 3.0, 3.9); m.slab(W2.grow(O, 1.9), Zt + 4.2, Zt + 4.7, k['wh'], k['lawn']); W2.edge_green(site, W2.grow(O, 1.2), Zt + 4.7, r, 1.6, .2, .08, .4, .2)
    for i in range(330):      # palms along the pool, trees and flowers on the lawn
        j = r.randrange(3, N - 3); q = r.choice((r.uniform(-.92, -.12), r.uniform(-.92, -.12), .44)); a_ = at_(hw * q, Zt)[j]; w = r.random(); kind, sc = ('palm', r.uniform(.8, 1.15)) if (q > 0 and w < .7) or w < .08 else (r.choice(('tree_green', 'tree_olive', 'tree_green', 'tree_jaca')), r.uniform(.55, .95)) if w < .42 else (r.choice(('bush', 'bush', 'bush_magenta', 'bush_white', 'bush_coral')), r.uniform(.8, 1.5))
        if q < 0 or i % 3 == 0: site.add(kind, (*a_[:2], Zt + .05), sc)
    W2.edge_green(site, np.concatenate([at_(hw, 0)[:, :2], at_(-hw, 0)[::-1, :2]]), Zt + .6, r, 3.2, .3, .0, .8, .8, 1.0); c = hidden('sky_park'); m.make('sky_park', c); site.flush(c, PL, 'sky_park', bake_='mid' if near else 'low'); inst(c, (*c0, 0), 0, 1.0, col); print('INFO sky park', sum(len(o.data.polygons) for o in c.objects if o.type == 'MESH'), 'at', c0.round())
    return [(*(np.array([0, L.RCANAL[1]]) + (R - 4) * np.array([cos(a), sin(a)])), 31.0, Zt - 8) for a in th]
ARENA = (-150.0, 1040.0, 122.0, 142.0)      # middle of the stadium by the canal, and half its square from west to east and from south to north
HALL = (*(float(q) for q in sea(266.0, -106.0)), 60.0)      # the concert hall on the headland beside the mouth of the canal, and the radius of its square
def arena_at(x, y, pad=0.0):
    """True on the square of the stadium and on that of the concert hall, pad metres wider if wanted."""
    x, y = np.asarray(x, float), np.asarray(y, float); return (((x - ARENA[0]) / (ARENA[2] + pad)) ** 2 + ((y - ARENA[1]) / (ARENA[3] + pad)) ** 2 < 1) | (np.hypot(x - HALL[0], y - HALL[1]) < HALL[2] + pad)
def seats(name='Seats'):
    """Stands: rows of seats with people in all colours, aisles, and some empty blocks in teal and white. u runs round the pitch, v up the rows. Far away the dots melt into one tone."""
    def b(t):
        u, v, _ = t.uv().xyz(); far = t.node('CameraData', out='View Distance').step(350, 1300, 1, .45); q = t.white(t.vec((u / .75).floor(), (v / .85).floor(), 2), 1).xyz(); s = t.white(t.vec((u / 15).floor(), (v / 9).floor(), 5)); c = M.pick(t, q[0], ((.62, .60, .56), (.10, .13, .20), (.46, .12, .09), (.55, .52, .48), (.09, .20, .26), (.50, .36, .12), (.20, .20, .21), (.60, .58, .54), (.16, .26, .16), (.34, .22, .17)))
        seat = t.mix(s > .5, (.035, .20, .22), (.52, .51, .48)); c = t.mix((q[1] < s * .30 + .68) * 1.0, seat, c); c = t.mix(far, (.27, .235, .205), c); aisle = ((u / 15).frac() < .075).max((v / 9).frac() < .10); return t.pbr(t.mix(aisle * .8, c, (.42, .41, .39)).scale((v / .85).frac() * .35 + .72), .8, spec=.2)
    return material(name, b)
def turf(name='Turf'):
    """The pitch: mown stripes and white lines, in metres from the centre spot."""
    def b(t):
        x, y, _ = t.uv().xyz(); ax, ay = x.abs(), y.abs(); n = t.noise(t.pos(), .12, 4, .6); st = ((y / 11.0).frac() < .5); c = t.mix(st, (.070, .170, .030), (.105, .225, .042)).scale((n - .5) * .4 + 1); w = .22; r = t.vec(x, y, 0).length(); on = (ax < 34 + w) * (ay < 52.5 + w); ln = ((ax - 34).abs() < w).max((ay - 52.5).abs() < w).max(ay < w).max((r - 9.15).abs() < w).max(r < .5); box = lambda a, d: (((ax - a).abs() < w) * (ay > 52.5 - d)).max(((ay - 52.5 + d).abs() < w) * (ax < a)); ln = ln.max(box(20.15, 16.5)).max(box(9.16, 5.5))
        return t.pbr(t.mix(on * ln * .85, t.mix(on, (.050, .125, .026), c), (.80, .80, .77)), .9, spec=.2)
    return material(name, b)
def stadium(col, k, PL):
    """An oval stadium by the canal for 46,000 people: white blades round a glass hall, two rings of seats, a light roof with a clear inner edge and solar panels on the sunny side."""
    from streets import square_
    r = random.Random(52); m = Mesh(); site = A.Site(); n = 120; E = lambda a, b, q=n: A.ring_xy(a, q, e=b / a, sq=2.25); an = lambda O: np.arctan2(O[:, 1] / 1.22, O[:, 0]); top = lambda O: 36 + 5.0 * np.cos(2 * an(O)); z3 = lambda O, z: np.c_[O, np.broadcast_to(np.asarray(z, float), (len(O),))]
    m.ngon(W2.at(E(ARENA[2], ARENA[3]), .21), square_('ArenaSquare')); m.grid(np.stack([W2.at(E(ARENA[2], ARENA[3]), -.05), W2.at(E(ARENA[2], ARENA[3]), .21)], 1), k['st'], cu=True, smooth=False); m.ngon(W2.at(E(43, 61), .32), turf())
    O0, O1, O2, O3 = E(80, 100), E(83, 103), E(90, 110), E(88.5, 108.5); W2.skin(m, np.array([O0, O0]), [0, 10.5], k['clear'], 3.0, 5.2); W2.ledge(m, O0, 11.2, 5.0, .7, k['wh'], 3.0); W2.skin(m, np.array([O1, O1]), [11, 29], k['dark'], 1.5, 4.5)      # glass hall, a wide walk above it
    K = 60; B0, B1, B2, B3 = E(85, 105, K), E(90.5, 110.5, K), E(92.5, 112.5, K), E(87, 107, K)      # the blades
    for i in range(K):
        d = B1[i] / hypot(*B1[i]); s_ = np.array([-d[1], d[0]]); T_ = float(top(B1[i:i + 1])[0]); pr = [(B0[i], .3), (B1[i], 13), (B2[i], 24), (B3[i], T_ + .8)]
        for a, b in ((-1, 1),): m.grid(np.array([[(*(p + d * e + s_ * w), z) for e, w in ((-1.3, -.28), (.7, -.28), (.7, .28), (-1.3, .28))] for p, z in pr]), k['wh'], cv=True, smooth=False)
    I1, I2 = E(66, 85), E(57, 76); t1, t2, t3 = top(O2), top(O2) + 1.6, top(O2) - 1.2      # the roof: white, a clear band inside, a round edge beam
    m.grid(np.stack([z3(O2, t1), z3(E(80, 100), t2), z3(I1, t2 - .6)], 1), k['wh'], cu=True); m.grid(np.stack([z3(I1, t2 - .6), z3(I2, t3)], 1), k['cg'], cu=True, smooth=False); m.grid(np.stack([z3(I1, t2 - 1.5), z3(O2, t1 - 1.1), z3(O2, t1)], 1), k['wh'], cu=True, smooth=False); m.tube(z3(I2, t3), .75, k['al'], 6, closed=True); m.tube(z3(O2, t1 - .3), .8, k['wh'], 6, closed=True)
    R0, R1, R2_, tt = E(90, 110, 40), E(80, 100, 40), E(57, 76, 40), top(E(90, 110, 40)); [m.tube([(*R0[i], tt[i] + .3), (*R1[i], tt[i] + 2.1), (*R2_[i], tt[i] - .7)], (.55, .55, .30), k['al'], 4) for i in range(40)]
    a4 = np.arctan2(O1[:, 1], O1[:, 0]); q0, q1 = E(84, 104), E(71, 90); w = [i for i in range(n) if i % 3 and abs((a4[i] - pi + pi) % (2 * pi) - pi) < 1.25]; f = np.linspace(.25, .85, 2); m.raw(np.concatenate([[(*q0[i], (t1 * .6 + t2 * .4)[i] + .55), (*q0[(i + 1) % n], (t1 * .6 + t2 * .4)[(i + 1) % n] + .55), (*q1[(i + 1) % n], t2[(i + 1) % n] - .05), (*q1[i], t2[i] - .05)] for i in w]), np.arange(len(w) * 4).reshape(-1, 4), k['pv'], None, False)      # solar panels
    S_ = seats(); per = np.r_[0, np.cumsum(np.linalg.norm(np.roll(E(60, 80), -1, 0) - E(60, 80), axis=1))]
    for (a0, b0, z0), (a1, b1, z1) in (((44, 62, 1.6), (61, 80, 12.5)), ((62, 81, 15.5), (81, 101, 32))):
        o0, o1 = E(a0, b0), E(a1, b1); q = np.stack([z3(np.r_[o0, o0[:1]], z0), z3(np.r_[o1, o1[:1]], z1)], 1); ln = hypot(a1 - a0, z1 - z0); m.grid(q, S_, uv=np.stack([np.stack([per, 0 * per], -1), np.stack([per, 0 * per + ln], -1)], 1), smooth=False); m.grid(np.stack([z3(o0, z0 - 1.6), z3(o0, z0)], 1), k['wh'], cu=True, smooth=False, flip=True)
    W2.skin(m, np.array([E(61.9, 80.9)[::-1]] * 2), [12.4, 14.4], k['clear'], 3.0, 3.9)      # a ring of lounges between the two stands, looking inwards
    for sg in (-1, 1): m.box((0, sg * 74, 27), (24, 1.2, 9), M.plain('BigScreen', '9fd4e8', .3)); m.box((0, sg * 74.8, 27), (25, 1.0, 10), k['dk'])
    for i in range(190): a = r.uniform(0, 2 * pi); q = A.ring_xy(1, 1, rot=0)[0]; f = r.uniform(.83, .97); W2.life(m, k, r, (cos(a) * ARENA[2] * f, sin(a) * ARENA[3] * f), .22, .16)
    for f, N_ in ((.955, 74), (.875, 66)):
        for i in range(N_):
            a = (i + .5) * 2 * pi / N_
            if i % 9 < 2: continue
            site.add('tree_green' if i % 5 else 'tree_jaca', (cos(a) * ARENA[2] * f, sin(a) * ARENA[3] * f, .2), r.uniform(.72, 1.0))
    c = hidden('stadium'); m.make('stadium', c); site.flush(c, PL, 'stadium', bake_='low'); inst(c, (*ARENA[:2], 0), 0, 1.0, col); print('INFO stadium', sum(len(o.data.polygons) for o in c.objects if o.type == 'MESH'))
def riprap(name='Riprap'):
    """Boulders of a breakwater, dark and wet near the water."""
    def b(t): P = t.pos(); n = t.noise(P, .45, 3, .7); return t.pbr(t.mix(P.xyz()[2].step(.1, 2.2), (.10, .095, .085), (.46, .43, .38)).scale(n * .9 + .5), .85, spec=.25)
    return material(name, b)
def yachts(k):
    """Seven boats, bow towards +x, waterline at z=0: two sailing yachts, a motor yacht, a catamaran, a day boat, a yacht of 54 m, and a yacht under sail."""
    wy, nv, sl, tw, dk, al, cl = M.plain('YachtWhite', 'f1f2f0', .2), M.plain('YachtNavy', '18263c', .15), M.plain('SailWhite', 'f4efe4', .7), k['tw'], k['dk'], k['al'], k['cloth']; VC = D.collections.new('yachts')
    def hull(m, ln, B, f0, f1, side, deck, y=0.0):
        t = np.linspace(0, 1, 9); x = (t - .5) * ln; b = B / 2 * (1 - t ** 2.7) ** .75 * (.86 + .14 * np.sin(np.minimum(t * 1.5, 1) * pi / 2)); z = f0 + (f1 - f0) * t ** 1.5; q = x + .05 * ln * t ** 3; o = 0 * t; P = np.stack([np.c_[q, y + b, z], np.c_[x, y + b * .84, o - .3], np.c_[x, y - b * .84, o - .3], np.c_[q, y - b, z]], 1)
        m.grid(P, side, smooth=False); m.grid(np.stack([np.c_[q, y - b, z - .02], np.c_[q, y + b, z - .02]], 1), deck, smooth=False); m.raw(P[0], [(0, 1, 2, 3)], side, None, False)
    def house(m, w, d, c, z0, z1, x=0.0, roof=None): O = W2.rr(w, d, c, 3) + (x, 0); h = z1 - z0; m.slab(O, z0, z1, wy, roof or wy, smooth=False); m.grid(np.stack([W2.at(W2.grow(O, .06), z0 + h * .38), W2.at(W2.grow(O, .06), z0 + h * .80)], 1), dk, cu=True, smooth=False)
    def rig(m, x, h, ln, cover): m.tube([(x, 0, 1.2), (x, 0, h)], .15, al, 5); m.tube([(x, 0, 2.7), (x - ln, 0, 2.7)], .09, al, 4); m.tube([(x - .4, 0, 3.0), (x - ln + .3, 0, 2.95)], .26, cover, 5); m.tube([(x + ln * 1.05, 0, 1.6), (x, 0, h * .95)], .10, sl, 4); m.box((x, 0, h * .55), (.12, 2.2, .1), al)
    def b0(m): hull(m, 13.5, 4.1, 1.1, 1.5, wy, tw); house(m, 4.2, 2.3, .7, 1.2, 1.85, .2); rig(m, 1.0, 18.5, 5.4, nv)
    def b1(m): hull(m, 11.5, 3.7, 1.0, 1.35, nv, tw); house(m, 3.5, 2.0, .6, 1.1, 1.65, .2); rig(m, .9, 16.0, 4.6, sl)
    def b2(m): hull(m, 16, 4.8, 1.6, 2.5, wy, tw); house(m, 8.2, 3.9, .9, 1.9, 3.6, -.9); house(m, 4.6, 3.3, .8, 3.6, 4.5, -1.6); m.box((-3.2, 0, 5.1), (.5, 3.2, .2), wy); [m.box((-3.2, s * 1.5, 4.8), (.4, .15, .7), wy) for s in (-1, 1)]
    def b3(m): [hull(m, 13, 1.9, 1.2, 1.7, wy, wy, s * 2.6) for s in (-1, 1)]; m.box((-1.0, 0, 1.35), (8.4, 5.6, .4), wy); house(m, 5.4, 4.6, 1.3, 1.5, 2.9, -.8); rig(m, 1.2, 19.5, 5.8, wy)
    def b4(m): hull(m, 7.5, 2.6, .7, 1.15, wy, cl); O = W2.rr(4.4, 1.9, .5, 2) + (-.4, 0); m.slab(O, .8, 1.45, cl, cl, smooth=False)
    def b5(m): hull(m, 54, 9.6, 3.2, 5.8, wy, tw); house(m, 34, 8.6, 2.6, 3.9, 6.6, -4, tw); house(m, 24, 7.6, 2.4, 6.6, 9.0, -3.5, tw); house(m, 12, 6.0, 2.0, 9.0, 11.2, -2.0); m.tube([(-3, -2.4, 11.2), (-4.4, -1.9, 14), (-4.4, 1.9, 14), (-3, 2.4, 11.2)], .35, wy, 5); [m.slab(W2.rr(w, d, 2.4, 3) + (x, 0), z, z + .22, wy, tw, smooth=False) for w, d, x, z in ((37, 9.4, -4.5, 6.5), (26, 8.4, -4.0, 8.9))]
    def b6(m):
        hull(m, 13.5, 4.1, 1.1, 1.5, wy, tw); house(m, 4.2, 2.3, .7, 1.2, 1.85, .2); m.tube([(1, 0, 1.2), (1, 0, 18.5)], .13, al, 5); u = np.linspace(0, 1, 6)
        for a, b, c in (((.9, 0, 3.0), (-4.8, .9, 3.1), (.9, 0, 18.2)), ((7.0, 0, 1.7), (.4, 1.3, 2.4), (1.2, .1, 16.5))): a, b, c = map(np.array, (a, b, c)); m.grid(np.array([[(a + (c - a) * i) * (1 - j) + (b + (c - b) * i) * j + np.array([0, .9 * (1 - i) * sin(j * pi), 0]) for j in u] for i in u]), sl)
    for i, f in enumerate((b0, b1, b2, b3, b4, b5, b6)): m = Mesh(); f(m); c = hidden(f'yacht{i}'); m.make(f'yacht{i}', c); VC.children.link(c)
    return VC
def harbour(col, k, PL):
    """The seafront: a promenade with palms behind the beach, rows of parasols on the sand, a marina between two breakwaters beside the mouth of the canal, yachts out at sea, and on the headland a concert hall like an open lotus."""
    r = random.Random(77); m = Mesh(); site = A.Site(); at = W2.at; RR, lot, wt = riprap(), M.plain('LotusWhite', 'f3f1ea', .35), k['wh']; box_ = lambda p, z, s, mat, a=0.0: m.box((*p, z), s, mat, (0, 0, a)); Y_ = []
    def strip(X, v0, v1, z, mat, wall=True):
        a, b = sea(X, v0), sea(X, v1); m.grid(np.stack([at(a, z), at(b, z)], 1), mat, smooth=False)
        if wall: m.grid(np.stack([at(b, z), at(b, -.5)], 1), k['st'], smooth=False); m.grid(np.stack([at(a, -.1), at(a, z)], 1), k['st'], smooth=False)
    for X in (np.arange(-900, -39, 10.0), np.arange(40, 1151, 10.0)):
        strip(X, -46.0, -37.5, .45, k['st']); strip(X, -37.5, -33.5, .50, k['tw'])
        for x in np.arange(X[0] + 4, X[-1], 11.5): site.add('palm', (*sea(x + r.uniform(-1, 1), -42.5), .45), r.uniform(.78, 1.15), r.random() * 6.28)
        n = 0
        while n < (X[-1] - X[0]) / 4.6 - 16:      # beach clubs: each has parasols of one colour, with open sand between them
            w = r.randrange(7, 15); u = 64 * r.randrange(60) + .2; empty = r.random() < .22
            for i in range(w * 4):
                x = X[0] + 6 + (n + i // 4) * 4.6; v = -15.5 - (i % 4) * 4.7
                if 60 < x < 476 or r.random() < (.93 if empty else .10): continue
                p = sea(x + r.uniform(-.3, .3), v + r.uniform(-.3, .3)); q = A.ring_xy(1.75, 6, rot=.3) + p; u_ = 64 * r.randrange(60) + .2 if empty else u; m.raw(np.r_[at(q, 2.1), [(*p, 2.75)]], [(j, (j + 1) % 6, 6) for j in range(6)], k['cloth'], np.full((6, 3, 2), u_), False); s = sea(x, v - 1) - sea(x, v); t_ = np.array([-s[1], s[0]])
                for e in (-.9, .9): c = p + t_ * e - s * .6; m.raw(at(np.array([c - t_ * .33 - s, c + t_ * .33 - s, c + t_ * .33 + s, c - t_ * .33 + s]), .4), [(0, 1, 2, 3)], wt, None, False)
            n += w + r.choice((1, 2, 2, 5, 9))
    # the marina: a wide quay, four piers with boats on both sides, a club on a platform, two arms of boulders with a light at each end
    X = np.arange(62, 475, 8.0); strip(X, -34.0, 14.0, .52, k['st']); strip(X, 12.6, 14.2, .60, wt)
    for x in np.arange(68, 470, 10.5): [site.add('palm' if v > 0 else 'tree_olive', (*sea(x, v), .5), r.uniform(.8, 1.05) if v > 0 else r.uniform(.6, .85), r.random() * 6.28) for v in (6.0, -24.0)]
    for i in range(150): W2.life(m, k, r, sea(r.uniform(66, 470), r.uniform(-20, 2)), .55, .5, 1.5)
    for x in (92, 150, 212, 322, 384, 442):      # cafes under white roofs
        p = sea(x, -12.0); s = sea(x + 1, 0.0) - sea(x, 0.0); a = atan2(s[1], s[0]); O = W2.turn(W2.rr(17, 7.5, 2.5, 4), a, p); W2.skin(m, np.array([O, O]), [.5, 4.3], k['clear'], 3.0, 3.9); m.slab(W2.grow(O, 1.6), 4.3, 4.8, lot, k['lawn'])
    for x, ln in ((120, 116), (186, 132), (352, 126), (418, 106)):
        y0 = float(sea(x, 13.0)[1]) - 2; m.box((x, y0 + ln / 2, .45), (3.4, ln, .4), k['tw'])
        for i in range(int((ln - 8) / 9.4)):
            y = y0 + 9 + i * 9.4
            for s in (-1, 1):
                m.box((x + s * 8.0, y, .42), (12.6, 1.1, .3), k['tw'])
                for e in (-2.75, 2.75):
                    if r.random() < .88: j = r.choice((0, 0, 0, 1, 1, 2, 2, 3, 4)); q = (1.0, 1.05, .9, .72, 1.0)[j] * r.uniform(.86, 1.1); Y_.append((x + s * (2.4 + (13.5, 11.5, 16, 13, 7.5)[j] * q / 2), y + e, 0, q, (0 if s > 0 else pi) + (pi if r.random() < .35 else 0) + r.uniform(-.03, .03), j))
    p = np.array([269.0, float(sea(269, 14.0)[1])]); m.slab(W2.rr(72, 40, 9, 5) + p + (0, 14), -.5, .62, k['st'], k['tw']); O = W2.rr(40, 17, 8, 6) + p + (0, 12); W2.skin(m, np.array([O, O]), [.6, 6.2], k['clear'], 3.0, 5.0); m.slab(W2.grow(O, 3.2), 6.2, 6.9, lot, k['lawn']); W2.edge_green(site, W2.grow(O, 2.6), 6.9, r, 2.0, .3, .10, .4, 0)
    [W2.life(m, k, r, p + (r.uniform(-32, 32), r.choice((r.uniform(24, 31), r.uniform(-4, 1)))), .64, .75, 1.6) for i in range(40)]; m.box((p[0], p[1] + 74, .5), (4.2, 84, .5), k['tw']); Y_ += [(p[0] + s * 8.2, p[1] + 74 + e, 0, q, pi / 2, 5) for s, e, q in ((-1, 6, 1.0), (1, 2, 1.12))]
    for arm, light in ((((74, 1902), (64, 1960), (70, 2030), (98, 2095), (150, 2135)), 'dk'), (((468, 1908), (500, 1965), (505, 2035), (480, 2100), (425, 2145), (345, 2170), (255, 2172)), 'cl')):
        q = np.array(arm, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; g = np.linspace(0, s[-1], int(s[-1] / 5)); c = np.stack([np.interp(g, s, q[:, i]) for i in (0, 1)], 1); c = np.stack([np.convolve(np.pad(c[:, i], 6, 'edge'), np.ones(13) / 13, 'valid') for i in (0, 1)], 1); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[t[:, 1], -t[:, 0]]
        rows_ = [np.c_[c + n * (w + np.array([r.uniform(-j, j) for _ in g]))[:, None], z + np.array([r.uniform(-j, j) for _ in g]) * .7] for w, z, j in ((-13, -1.2, 1), (-10, .9, .9), (-7.4, 2.5, .8), (-4.2, 4.2, .3), (4.2, 4.2, .3), (7.4, 2.6, .8), (10, 1.0, .9), (13, -1.2, 1))]; m.grid(np.stack(rows_, 1), RR, smooth=False)
        m.grid(np.stack([at(c - n * 3.0, 4.75), at(c + n * 3.0, 4.75)], 1), k['st'], smooth=False); [m.grid(np.stack([at(c + n * 3.0 * e, 4.75), at(c + n * 3.0 * e, 3.6)][::e], 1), k['st'], smooth=False) for e in (1, -1)]; e = c[-1]; H_ = 27 if light == 'cl' else 11
        m.slab(A.ring_xy(9, 20) + e, -1, 4.9, RR, k['st']); m.revolve([(3.2, 4.8), (2.0, 4.8 + H_ * .8), (3.0, 4.9 + H_ * .8), (3.0, 5.2 + H_ * .8), (1.7, 5.2 + H_ * .8)], lot, (*e, 0), 14); m.revolve([(1.7, 5.2 + H_ * .8), (1.7, 7.6 + H_ * .8)], k['cg'], (*e, 0), 12); m.revolve([(2.3, 7.6 + H_ * .8), (0, 9.4 + H_ * .8)], M.plain('BeaconRed', 'c4452e', .4) if light == 'cl' else M.plain('BeaconGreen', '2c7d5a', .4), (*e, 0), 12)
        if light == 'cl': Y_ += [(*(c[i] - n[i] * 20), 0, r.uniform(.72, 1.05), atan2(t[i][1], t[i][0]), 5) for i in range(12, len(c) - 14, 14)]
    for i in range(400):      # yachts under sail in the bay
        x = r.uniform(-900, 1150); y = float(shore(x)) + r.uniform(110, 900) ** 1.0
        if (30 < x < 540 and y < 2260) or abs(x) < 45 or hypot(x + 1150, y - 3300) < 1240 or hypot(x - 1250, y - 3900) < 1480 or any(hypot(x - q[0], y - q[1]) < 60 for q in Y_[-40:] if q[5] == 6): continue
        Y_.append((x, y, 0, r.uniform(.8, 1.5), .5 + r.gauss(0, .35), 6))
        if sum(q[5] == 6 for q in Y_) == 26: break
    # the concert hall: glass round the foyer, eleven outer and seven inner petals, a pond with lotus leaves of light
    hx, hy, _ = HALL; h0 = np.array([hx, hy]); m.slab(A.ring_xy(58, 64) + h0, -.05, .34, k['st']); m.revolve([(52, .42), (37, .42)], k['pool'], (hx, hy, 0), 64, smooth=False); [m.revolve([(w + .5, .34), (w + .5, .62), (w - .5, .62), (w - .5, .34)], lot, (hx, hy, 0), 64, smooth=False) for w in (52, 37)]
    for a in np.arange(5) * 2 * pi / 5 + .4: box_(h0 + np.array([cos(a), sin(a)]) * 44.5, .62, (16, 6, .3), k['st'], a)
    O = A.ring_xy(25, 48) + h0; W2.skin(m, np.array([O, O]), [.3, 13], k['clear'], 3.0, 4.3); W2.ledge(m, O, 13.6, 1.6, .7, lot, 2.0); m.revolve([(24, 13.4), (18, 16.6), (9.5, 18.8), (0, 19.6)], k['cg'], (hx, hy, 0), 32); u = np.linspace(0, 1, 11); s = np.linspace(-1, 1, 7)
    for N_, ph, r0, out_, H0, H1, W_ in ((11, 0, 24, 24, 27, 15, 17.5), (7, .3, 17, 9, 38, 8, 13.5)):
        for i in range(N_):
            a = i * 2 * pi / N_ + ph; h = H0 + H1 * cos(a - 1.9); er, et = np.array([cos(a), sin(a), 0]), np.array([-sin(a), cos(a), 0]); rho = r0 + out_ * u ** 1.25 + 5.5 * np.sin(u * pi); z = 1.5 + h * u ** 1.08; w = W_ * np.minimum((u + .10) / .5, 1) ** .6 * np.maximum(1 - u ** 2.4, 0) ** .62
            P = np.array([h0[0], h0[1], 0]) + (rho[:, None] - s[None] ** 2 * w[:, None] * .24)[..., None] * er + (s[None] * w[:, None] / 2)[..., None] * et + z[:, None, None] * np.array([0, 0, 1]); m.grid(P, lot, smooth=True); m.grid(P[:, ::-1] - er * .7 * np.clip(1 - u, .12, 1)[:, None, None], lot, smooth=True); m.tube(P[:, 3] + er * .25, np.linspace(.42, .12, 11), k['gd'], 5)
    [W2.life(m, k, r, h0 + np.array([cos(a), sin(a)]) * r.uniform(53.5, 57), .36, .25) for a in np.linspace(0, 6.28, 60)]
    m.make('seafront', col); site.flush(col, PL, 'seafront', far=True); Y_ = np.array(Y_); scatter('marina', Y_[:, :3], yachts(k), Y_[:, 3], Y_[:, 4], Y_[:, 5].astype(int), col); print('INFO seafront', sum(len(q) for q in m.tot), 'boats', len(Y_), 'hall at', [round(q) for q in HALL])
