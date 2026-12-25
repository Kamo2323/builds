"""The canal in front of the joint tower: stepped banks, gardens, lamps, water arches, the unfolding bridge, the island and its causeway."""
from core import *
import mats as M, arch as A, look, quay as Q
s = fresh(); random.seed(33); PL = lib('plants'); k = A.mset(True); C = coll('canal'); W, ST, LT, GD, CG, WD = k['wh'], k['st'], k['lt'], k['gd'], k['cg'], k['wd']; S1, S2 = A.Site(), A.Site(); K = {**k, **Q.kit()}; k = {**k, 'lt': K['GI'], 'gd': K['BZ']}
CAM = np.load(WORK / 'cam.npy'); RB, RI, BZ = 96.0, 57.0, L.BANK_Z; ye = lambda x: -sqrt(max(RB**2 - x**2, 0)); BUSH = ('bush', 'bush_magenta', 'bush_coral', 'bush_purple', 'bush_white', 'bush_gold')
m = Mesh(); m.raw([(-58, -760, 0), (58, -760, 0), (58, 60, 0), (-58, 60, 0)], [(0, 1, 2, 3)], M.open_water('CanalWater')); m.make('canal_water', C)
lamp = A.lamp(k); rail = lambda m, p, h=1.05, step=2.4: A.rail(m, k, p, h, step)
lamp = Q.lamp(K); rq = random.Random(41); yn = lambda x: -np.sqrt(np.maximum(RB**2 - np.asarray(x, float)**2, 0))
def planter(m, *a, site=S1, **q): Q.bed(m, K, site, *a, plain=True, **q)
# Stepped banks. They end on the round basin of the joint tower. From the water: wall and coping, a timber deck to walk on, a drain, five seat steps with planted pockets, timber seats and stairs, then the paved walk.
YF, FL = -432.0, {-1: [-95.7, -122.25, -148.25] + [-727.8 + 32 * i for i in range(17)], 1: [-727.8 + 32 * i for i in range(20)]}      # up to YF every block is modelled. FL: middle of each stair
COPE = [(28.085, .20), (28.0, .206), (28.0, .476), (28.007, .493), (28.024, .5), (28.62, .5), (28.63, .45)]; LI, PV = K['LI'], M.paving()
STEP = lambda j: Q.nose(Q.SX + .5 * j, .5 + .42 * j, .92 + .42 * j, Q.SX + .5 * j + (.5 if j < 4 else .56), lip=.028)
drift = lambda y, sg: np.sin(y * .33 + sg) + .7 * np.sin(y * .79 + 2) + .35 * np.sin(y * 2.1)
def bank(sg):
    m = Mesh(); fy = [y for y in FL[sg] if y < -96 or sg < 0]; free = lambda y, w: min(abs(y - v) for v in fy) > w and not abs(y - L.BRIDGE_Y) < 5.6 + w
    for n, sec in enumerate([[(28.085, -1.4), (28.085, .198)], COPE, [(31.43, .497), (31.60, .5)]] + [STEP(j) for j in range(5)], 1): lm = K['LS'] if n > 3 else LI; Q.row(m, sg, sec, YF, yn, n, lm); m.grid([[(sg * x, y, z) for x, z in sec] for y in (-760, YF)], lm, uv=[[(y, 10 * n + q) for q in np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(sec), axis=0), axis=1))]] for y in (-760, YF)], smooth=False, flip=sg < 0)
    strip = lambda x0, x1, z, mat, d=0.0, n=30: m.grid([[(sg * x, -760 + (yn(x) - d + 760) * v, z) for x in (x0, x1)] for v in np.linspace(0, 1, n)], mat, uv=[[(-760 + (yn(x) - d + 760) * v, x - (x0 if mat is K['GR'] else 0)) for x in (x0, x1)] for v in np.linspace(0, 1, n)], smooth=False, flip=sg < 0)
    strip(28.62, 31.31, .490, K['DK'], .55); strip(31.31, 31.43, .494, K['GR'], .55); strip(28.10, 31.70, .435, K['DS'], .06); m.grid([[(sg * 28.0 - sg * .004, y, z) for z in (.262, .312)] for y in (-760, yn(28.0))], K['GI'], smooth=False, flip=sg < 0); m.grid([[(sg * 33.597, y, z) for z in (2.42, 2.455)] for y in (-760, yn(33.6))], K['GI'], smooth=False, flip=sg < 0)
    for x0, x1 in ((34.14, 38), (38, 48), (48, 58)): strip(x0, x1, BZ, PV, .5, 40)
    m.grid([[(sg * x, y, z) for x, z in ((58, BZ), (58.05, BZ + .02), (58.4, BZ + .02), (58.6, 0))] for y in (-760, yn(58))], LI, smooth=False, flip=sg < 0)
    # the round end toward the basin
    pth = lambda x0, x1: np.array([(sg * x, yn(x), 0) for x in np.linspace(x0, x1, 40)]); o = -sg
    for n, (x0, sec) in enumerate([(28.085, [(.085, -1.4), (.085, .2)]), (28.0, [(.085, .2), (0, .206), (0, .476), (.007, .493), (.024, .5), (.56, .5)])] + [(31.6 + .5 * j, [(.02, .5 + .42 * j), (.02, .92 + .42 * j)]) for j in range(4)] + [(33.6, [(.02, 2.18), (.02, 2.31)]), (33.6, [(.02, 2.31), (-.03, 2.316), (-.03, 2.57), (-.022, 2.59), (-.005, BZ), (.52, BZ)])], 20): Q.arc(m, pth(x0, 31.6 if n < 22 and x0 < 28.05 else 58.4), sec, n, LI, out=o)
    Q.arc(m, pth(31.6, 58.4), [(.03, .2), (.03, .5)], 29, LI, out=o)
    for y in fy: Q.flight(m, sg, y, K)
    # rail along the edge, open at the stairs
    e = np.r_[-740.0, [v for y in sorted(fy) for v in (y - 1.2, y + 1.2)], yn(34.35) - .35]
    for y0, y1 in zip(e[::2], e[1::2]):
        for a_, b_ in ([(y0, y1)] if sg > 0 else [(max(y0, -161.0), y1), (y0, min(y1, -204.0))]):
            if b_ - a_ > .5: rail(m, [(sg * 34.35, v, BZ) for v in np.linspace(a_, b_, max(2, int((b_ - a_) / 5)))], step=3.0 if a_ > -330 else 6.0)
    # planted pockets on the steps, bare stretches between them with timber seats
    ys = np.arange(-520, -91, .4); sites = []
    for j in range(5):
        ok = np.array([free(y, 1.5) for y in ys]) & (drift(ys, sg) >= .28 - j * .17) & (ys < yn(31.6 + .5 * j) - 1.3)
        for y0, y1 in Q.runs(ok, ys):
            if y1 - y0 < 1.0: continue
            Q.pocket(m, sg, j, y0, y1, K); near = y0 > -330; x, z = 31.6 + .5 * j, .5 + .42 * (j + 1); site = S1 if y0 > -420 else S2
            for _ in range(int((y1 - y0) * (3.2 if near else 2.0))):
                y_ = rq.uniform(y0 + .12, y1 - .12); r_ = rq.random(); c_ = BUSH[1 + int((sin(y_ * .11 + sg) + 1) * 2.49)]; site.add('fern' if r_ < .15 else 'grass' if r_ < .30 else 'lavender' if r_ < .46 else c_ if r_ < .78 else 'bush', (sg * (x + rq.uniform(.14, .42)), y_, z + .09), rq.uniform(.7, 1.3) if .15 <= r_ < .30 else rq.uniform(.26, .56), rq.uniform(0, 6.28))
            for y_ in np.arange(y0 + .25, y1 - .2, .62 if near else 1.1):
                if rq.random() < .44: site.add('vine' if rq.random() < .60 else 'vine_flower', (sg * (x + .035), y_ + rq.uniform(-.25, .25), z + .13), rq.uniform(.12, .21), (0 if sg < 0 else pi) - pi / 2)
        if j < 4:
            y = -98.6 - 1.7 * j
            while y > (-380 if sg > 0 else -330):
                if free(y, 2.6) and (drift(np.linspace(y - 1.35, y + 1.35, 9), sg) < .24 - j * .17).all(): Q.seat(m, sg, j, y, K, rq, cushions=y > -300); SEATS.append((sg, j, y)); y -= 4.4
                y -= .8 + rq.random() * 1.6
    # boats tie up here
    for i, y in enumerate(np.arange(-420, -94, 12.0)): inst(BOL, (sg * 28.33, y, .5), i, 1, C)
    for y in np.arange(-420, -94, 6.0): m.tube(np.stack([0 * AA + sg * 27.965, y + np.cos(AA) * .085, .345 + np.sin(AA) * .085], 1), .013, K['GV'], 5, closed=True); m.box((sg * 27.985, y, .435), (.03, .07, .05), K['GV'])
    for y in np.arange(-409, -94, 32.0): inst(LAD, (sg * 28.0, y, .5), 0 if sg > 0 else pi, 1, C)
    for y in np.arange(-401, -94, 48.0): inst(BUO, (sg * 28.42, y + (6 if sg < 0 else 0), .5), 0, 1, C)
    for y in np.arange(-417, -94, 6.0): m.box((sg * 27.95, y, .17), (.10, .16, .86), K['DK'], bevel=.02)
    for i, y in enumerate((-300.5, -221, -180, -133) if sg > 0 else (-388, -330.5, -130)):
        for q in range(5): inst(POL[(i + q) % 3], (sg * (26.9 + .25 * (q % 2)), y + (q - 2) * 2.3, rq.uniform(-.35, .1)), rq.uniform(0, 6), 1, C).rotation_euler = (rq.uniform(-.03, .03), rq.uniform(-.03, .03), rq.uniform(0, 6))
    # the walk on top
    for y0 in np.arange(-740, -95, 16.0):
        if sg < 0 and y0 > -204: continue
        site = S1 if y0 > -420 else S2; planter(m, *((36, 38.4) if sg > 0 else (-38.4, -36)), y0, y0 + 11, BZ, site=site); planter(m, *((54, 57.6) if sg > 0 else (-57.6, -54)), y0 + 1, y0 + 14, BZ, dens=.5, sc=(1.0, 1.8), site=site); inst(lamp, (sg * 34.8, y0 + 14.6, BZ), 0 if sg < 0 else pi, 1, C)
        if y0 > -420: Q.basket(m, (sg * 34.8, y0 + 14.6, BZ + 2.62), (sg, 0), S1, K, rq)
        for q, x in ((3, 51.6 if sg > 0 else 46), (11, 51.6 if sg > 0 else 46)): site.add(('tree_jaca', 'tree_green', 'tree_green', 'cypress', 'tree_orange')[int(y0 / 8 + q) % 5], (sg * x, y0 + q, BZ), random.uniform(.8, 1.15))
        for q in (4, 12): inst(BEN, (sg * 41, y0 + q, BZ), pi if sg > 0 else 0, 1, C)
        inst(BIN, (sg * 41, y0 + 8.0, BZ), 0, 1, C)
    m.make('bank_right' if sg > 0 else 'bank_left', C)
SEATS = []; AA = np.linspace(0, 2 * pi, 13)[:-1]; BOL, LAD, BUO, BEN, BIN = Q.bollard(K), Q.ladder(K), Q.buoy(K), Q.bench(K), Q.bin_(K); POL = [Q.pole('PoleCoral', 'e2574a', K), Q.pole('PoleTeal', '1d8b88', K), Q.pole('PoleSaffron', 'e79a2b', K)]
bank(-1); bank(1)
m = Mesh(); t = np.linspace(34.5, 58, 14); rail(m, [(q, yn(q) - .35, BZ) for q in t]); rail(m, [(-q, yn(q) - .35, BZ) for q in (34.5, 35.5)]); rail(m, [(-q, yn(q) - .35, BZ) for q in np.linspace(51.0, 58, 8)]); m.make('end_rails', C)
# life on the left quay: people on the timber seats and on the deck, and boats tied to the poles
PE = lib('people'); VB = lib('vehicles', 'boat_open', 'boat_taxi'); sits = [n for n in sorted(PE) if n.startswith('sit_')]; walk = [n for n in sorted(PE) if n.startswith(('walk_', 'robe_'))]; still = [n for n in sorted(PE) if n.startswith(('idle_', 'talk_'))]; near_ = sorted([q for q in SEATS if q[0] < 0 and -178 < q[2] < -97], key=lambda q: -q[2])
for i, (sg, j, y) in enumerate(near_[::2]):
    for v in ((-.42, .40) if i % 3 == 0 else (rq.uniform(-.7, .7),)): n = sits[(i * 5 + int(v > 0) * 3) % len(sits)]; inst(PE[n], (sg * (31.6 + .5 * j + .26), y + v, .5 + .42 * (j + 1) + .063 - PE[n].get('seat', .44)), pi / 2 * sg + v * .3, 1, C)
for i, (x, y, r) in enumerate(((-29.25, -112.2, -1.9), (-29.7, -112.9, .9), (-29.0, -141.5, -1.6), (-29.2, -163.0, -1.3), (-29.9, -163.5, 1.7))): inst(PE[still[(i * 4 + 2) % len(still)]], (x, y, .49), r, 1, C)
for i, (x, y, up) in enumerate(((-30.35, -119.9, 0), (-30.55, -119, 0), (-29.75, -134, 1), (-30.4, -152, 1), (-30.0, -171, 0), (-30.5, -186, 1))): n = walk[(i * 7 + 3) % len(walk)]; v = PE[n].get('speed', 1.1) * (1 if up else -1); o = inst(PE[n], (x, y, .49), 0 if up else pi, 1, C); look.curves(o, 'location', np.array([0., 899.]), np.array([(x, y + v * (f - 444) / 30, .49) for f in (0, 899)]))
for i, (n, x, y, r) in enumerate((('boat_open', -25.75, -130.0, 0), ('boat_open', 25.75, -221.2, pi), ('boat_open', 25.7, -180.4, 0), ('boat_open', 25.7, -133.2, pi))): f = np.arange(0, 900, 6.); o = inst(VB[n], (x, y, 0), r, 1, C); look.curves(o, 'location', f, np.stack([x + .03 * np.sin(f / 30 * .7 + i), y + .05 * np.sin(f / 30 * .45 + i), .035 * np.sin(f / 30 * 1.6 + i * 2)], 1))
# island with rings of stone steps, planted beds between the ribs, and the garden floor inside the tower
m = Mesh(); ringp = lambda r, n=160: np.c_[A.ring_xy(r, n), np.zeros(n)]; PVU = material('PavingRows', M.slabs(True))
for n, (r, sec) in enumerate(((RI + 3, [(.085, -1.4), (.085, .2)]), (RI + 3, [(.085, .2), (0, .206), (0, .476), (.007, .493), (.024, .5), (1.83, .5)]), (RI + 1.2, Q.nose(0, .5, 1.2, .62, lip=.028)), (RI + .6, Q.nose(0, 1.2, 1.9, .62, lip=.028)), (RI, Q.nose(0, 1.9, BZ, .55, lip=.028))), 1): Q.arc(m, ringp(r), sec, n, LI, closed=True)
m.grid(np.stack([ringp(RI + 3.004) + (0, 0, z) for z in (.262, .312)], 1), K['GI'], cu=True, smooth=False)
aa = np.linspace(-radians(119.5), radians(240.5), 145)
for r0, r1 in ((RI - .5, 52.0), (52.0, 44.0), (44.0, 33.0), (33.0, 21.4), (21.4, 6.0)): m.grid(np.stack([np.c_[np.cos(aa) * r, np.sin(aa) * r, 0 * aa + BZ] for r in np.linspace(r0, r1, 3)], 1), PVU, uv=np.stack([np.stack([0 * aa + 57.6 - r, aa * (r0 + r1) / 2], 1) for r in np.linspace(r0, r1, 3)], 1), smooth=False)
band = lambda P0, P1, n_=40: m.grid(np.stack([P0, P1], 1), PVU, uv=np.stack([np.stack([0 * q_ + e_, q_], 1) for e_ in (100.8, 101.2) for q_ in (np.r_[0, np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))],)], 1), smooth=False)
for r in (52.6, 43.6, 33.0): band(np.c_[np.cos(aa) * (r + .2), np.sin(aa) * (r + .2), 0 * aa + BZ + .003], np.c_[np.cos(aa) * (r - .2), np.sin(aa) * (r - .2), 0 * aa + BZ + .003])      # dark rings, and two dark bands that lead from the causeway to the tower
PORT = radians(240.5); pd = np.array([cos(PORT), sin(PORT)]); sp_ = np.array([-pd[1], pd[0]])
for g in (-1, 1): q_ = np.linspace(22, 54.9, 12)[:, None]; band(*[np.c_[pd * q_ + sp_ * g * w_, 0 * q_ + BZ + .005] for w_ in ((6.75, 6.35) if g > 0 else (6.35, 6.75))])
Q.rose(m, pd * 43.0, BZ + .006, PORT, K)      # a rose of coloured stone on the square, where the camera leaves the tower
rp = np.random.default_rng(4); pa, pr_ = PORT + rp.choice((-1, 1), 900) * (.19 + np.abs(rp.normal(0, .07, 900))), rp.uniform(43, 53, 900); Q.drops('island_petals', C, np.c_[np.cos(pa) * pr_, np.sin(pa) * pr_, 0 * pa + BZ + .004], rp)
a = np.linspace(PORT + radians(21), PORT + radians(339), 100); rail(m, np.stack([np.cos(a) * (RI - .4), np.sin(a) * (RI - .4), 0 * a + BZ], 1))
G2 = k['lawn']; aa = np.linspace(PORT + .30, PORT + 2 * pi - .30, 90); m.grid(np.stack([np.stack([np.cos(aa) * r, np.sin(aa) * r, 0 * aa + z], 1) for r, z in ((6.6, BZ), (6.6, BZ + .5), (21.5, BZ + .5), (21.5, BZ))], 1), G2, smooth=False, flip=True)
for j in range(8):
    b0 = PORT + radians(22.5 + 45 * j); aa = np.linspace(b0 - .20, b0 + .20, 12) + (0.10 if j == 0 else -.10 if j == 7 else 0); pol = lambda r, w, z: np.stack([np.cos(w) * r, np.sin(w) * r, 0 * w + z], 1)
    Q.arc(m, pol(52.0, aa, 0), [(.01, BZ), (0, BZ + .02), (0, BZ + .50), (-.03, BZ + .505), (-.03, BZ + .585), (-.02, BZ + .60), (.30, BZ + .60), (.30, BZ + .45)], 60, LI); Q.arc(m, pol(44.0, aa, 0), [(.01, BZ), (0, BZ + .02), (0, BZ + .50), (-.03, BZ + .505), (-.03, BZ + .585), (-.02, BZ + .60), (.30, BZ + .60), (.30, BZ + .45)], 61, LI, out=-1)
    for w, o_ in ((aa[0], -1), (aa[-1], 1)): Q.arc(m, np.array([(cos(w) * r, sin(w) * r, 0) for r in (43.97, 52.03)]), [(0, BZ), (0, BZ + .50), (-.03, BZ + .505), (-.03, BZ + .585), (-.02, BZ + .60), (.30, BZ + .60), (.30, BZ + .45)], 62, LI, out=-o_)
    m.grid(np.stack([pol(r, np.linspace(aa[0] + .003, aa[-1] - .003, 12), BZ + .50) for r in (44.2, 48, 51.8)], 1), K['SO'], flip=True)
    for i in range(104): v, r = random.uniform(aa[0] + .02, aa[-1] - .02), random.uniform(44.5, 51.5); S1.add(random.choice(BUSH + ('lavender', 'lavender', 'grass')), (r * cos(v), r * sin(v), BZ + .47), random.uniform(.8, 1.5))
    for i in range(3): v, r = random.uniform(aa[0] + .05, aa[-1] - .05), random.uniform(46, 50); S1.add(random.choice(('tree_orange', 'tree_olive', 'tree_jaca')), (r * cos(v), r * sin(v), BZ + .47), random.uniform(.5, .75))
m.make('island', C)
# causeway: the camera follows it into the tower. Stone parapets on a cast girder, a pier with a bowl of flowers at each corner
m = Mesh(); p0, p1 = np.array([-43.4, -88.6, 0]), np.array([-25.0, -48.5, 0]); u = np.linspace(0, 1, 24); cp = p0 + (p1 - p0) * u[:, None]; cp[:, 2] = BZ + .02 + .5 * np.sin(u * pi); cl_ = np.linalg.norm(p1 - p0); d = (p1 - p0) / cl_; sd = np.array([d[1], -d[0], 0]); rot_ = atan2(d[1], d[0])
TR_ = ('bush_magenta', 'bush_coral', 'bush_white', 'bush_purple', 'bush_gold'); xs = np.linspace(-7, 7, 8); m.grid(np.stack([cp + sd * v for v in xs], 1), PVU, uv=np.stack(np.broadcast_arrays(xs[None] + 7.2, u[:, None] * cl_), -1), smooth=True)
for g in (-1, 1): q_ = cp[1:-1] + (0, 0, .004); band(*[q_ + sd * g * w_ for w_ in ((3.75, 3.35) if g > 0 else (3.35, 3.75))])      # dark bands that run on from the island
for v, w in ((0.0, -1), (1.0, 1)):      # joint plate and a warning field for the feet at both ends
    q_ = p0 + (p1 - p0) * v + (0, 0, BZ + .02); m.grid([[q_ + d * w * a_ + sd * b_ for b_ in (-6.95, 6.95)] for a_ in (-.16, .10)], K['BZ'], flip=w > 0); m.grid([[q_ - d * w * a_ + sd * b_ + (0, 0, .032 * a_ + .008) for b_ in (-6.6, 6.6)] for a_ in (.45, 1.05)], K['TC'], uv=[[(b_, a_) for b_ in (-6.6, 6.6)] for a_ in (.45, 1.05)], flip=w < 0)
for sg in (-1, 1):
    e = cp + sd * sg * 7.0; o = 1 if sg < 0 else -1; Q.arc(m, e, [(0, 0), (0, .425)], 64, LI, out=o); Q.arc(m, e, [(.02, .425), (-.035, .43), (-.035, .515), (-.027, .53), (-.012, .54), (.752, .54), (.767, .53), (.775, .515), (.775, .43), (.72, .425)], 65, LI, ln=2.1, out=o)
    f = [e + sd * sg * a_ + (0, 0, h) for a_, h in ((.70, .43), (.74, .40), (.74, .02), (.90, -.02), (.90, -.16), (.80, -.20), (.62, -.92), (0, -1.1))]; m.grid(np.stack(f, 1), W, smooth=False, flip=sg < 0); m.tube(e + sd * sg * .905 + (0, 0, -.09), .022, K['BZ'], 6); m.grid(np.stack([e + sd * sg * .745 + (0, 0, h) for h in (.10, .14)], 1), K['GI'], smooth=False); rail(m, e[1:-1] + sd * sg * .35 + (0, 0, .54), .72, 2.0)
    for i in range(int(40 * 1.3)): v = random.uniform(.05, .95); q_ = np.array([np.interp(v, u, e[:, j]) for j in range(3)]); S1.add(random.choice(('vine', 'vine', 'vine_flower')), tuple(q_ + sd * sg * .85 + (0, 0, .2)), random.uniform(.5, .8), atan2(sd[1] * sg, sd[0] * sg) - pi / 2)
    for i in range(11):      # bronze troughs with flowers on the parapet, in front of the rail
        v0 = 2.3 + i * 3.62; s_ = np.linspace(v0, v0 + 3.0, 4); E_ = np.stack([np.interp(s_ / cl_, u, e[:, j]) for j in range(3)], 1); T_ = lambda a_, h: E_ + sd * sg * a_ + (0, 0, h); m.grid(np.stack([T_(a_, h) for a_, h in ((.03, .54), (.02, .74), (.032, .74), (.032, .69))], 1), K['BZ'], smooth=False, flip=sg > 0); m.grid(np.stack([T_(a_, h) for a_, h in ((.258, .69), (.258, .74), (.27, .74), (.26, .54))], 1), K['BZ'], smooth=False, flip=sg > 0); m.grid(np.stack([T_(.03, .70), T_(.26, .70)], 1), K['SO'], flip=sg > 0)
        for k_ in (0, -1): m.box(tuple(T_(.145, .64)[k_]), (.014, .24, .20), K['BZ'], (0, 0, rot_))
        for a_ in np.arange(.18, 2.9, .34): q_ = np.array([np.interp((v0 + a_) / cl_, u, e[:, j]) for j in range(3)]); r_ = rq.random(); S1.add(TR_[(i + 2 * (sg > 0)) % 5] if r_ < .66 else 'lavender' if r_ < .84 else 'bush', tuple(q_ + sd * sg * (.14 + rq.uniform(-.04, .04)) + (0, 0, .68)), rq.uniform(.30, .44), rq.uniform(0, 6.28))
    for v in (.12, .37, .62, .87):
        q_ = np.array([np.interp(v, u, e[:, j]) for j in range(3)]) - sd * sg * .55
        if np.hypot(*(CAM[:, :2] - q_[:2]).T).min() > 3.2: inst(lamp, tuple(q_), atan2(-sd[1] * sg, -sd[0] * sg), .9, C)      # keep lamps out of the lens
    for v, w in ((-.004, 0), (1.004, 1)):
        q_ = p0 + (p1 - p0) * v + sd * sg * 7.36; Q.pillar(m, tuple(q_[:2]), .96, .2, BZ + 1.04, K, rot_); m.revolve([(.0, 1.04), (.17, 1.04), (.15, 1.08), (.16, 1.12), (.30, 1.20), (.40, 1.32), (.42, 1.40), (.395, 1.40), (.37, 1.33), (0, 1.33)], K['BZ'], (q_[0], q_[1], BZ), 28)
        for i in range(9): a_, r_ = i * 2.4, .11 * sqrt(i); S1.add(('bush_magenta', 'bush_coral', 'bush_white', 'bush_gold')[(i // 2 + w) % 4], (q_[0] + r_ * cos(a_), q_[1] + r_ * sin(a_), BZ + 1.33), .50, a_)
m.grid(np.stack([cp + sd * v + (0, 0, h) for v, h in ((-7, -1.1), (7, -1.1))], 1), W, flip=True)
for v in (.25, .5, .75): q_ = p0 + (p1 - p0) * v; m.box((q_[0], q_[1], .2), (13, 1.4, 5), W, (0, 0, atan2(sd[1], sd[0])))
m.make('causeway', C)
# thrown water. The pictures are calculated in src/spray.py
def PASS(y):
    """Second at which the camera flies over line y of the canal. Each arch leaps up right behind it."""
    i = np.arange(int(18 * 120), int(25 * 120)); return float(i[np.argmin(np.abs(CAM[i, 1] - y))] / 120)
JS, JF = M.jet_spray(), M.jet_foam()
CUT = ((0, 0, .10), (.02, 0, .18), (.10, .21, .43), (.18, .42, .64), (.26, .60, .80), (.32, .68, .89), (.40, .70, .965), (.48, .62, .995), (.56, .57, .995), (.64, .48, .96), (.72, .42, .89), (.80, .25, .77), (.88, .05, .58), (.94, 0, .43), (1, 0, .29))      # along the picture: where the water begins and ends. Empty cards cost time and see-through layers
def arch_(name, p0, p1, h, t0, moment, band=False):
    """One jet from p0 to p1, h metres high, as a picture that stands in the plane of its arc. band: a second picture that lies along the arc, for jets one also sees end on."""
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; ln = np.linalg.norm(d); d /= ln; k_, z_ = ln / 53, h / 15.5; sd = np.array([d[1], -d[0], 0]); m = Mesh(); U, lo, hi = np.array(CUT).T; V_ = lo[:, None] + (hi - lo)[:, None] * np.linspace(0, 1, 4); x = (U * 56 - 1) * k_; z = (V_ * 17.5 - .6) * z_
    m.grid(np.stack([p0 + d * a + np.c_[0 * q, 0 * q, q] for a, q in zip(x, z)]), JS, uv=np.stack([np.broadcast_to(U[:, None], V_.shape), V_], -1), smooth=False)
    if band:
        u = np.linspace(.03, .985, 40); arc_ = np.stack([p0 + d * ln * q + (0, 0, h * 4 * q * (1 - q)) for q in u]); w = np.linspace(-1, 1, 5) * (.5 + 1.5 * u[:, None]); m.grid(arc_[:, None] + sd * w[..., None], JS, uv=np.stack([np.broadcast_to(((53 * u + 1) / 56)[:, None], w.shape), (62 * u * (1 - u) + .6)[:, None] / 17.5 + w * .9 / 17.5], -1), smooth=False)
    o = m.make(name, C); o.color = (t0, moment, k_, 1); o.visible_shadow = o.visible_diffuse = o.visible_transmission = o.visible_raycast = False; look.curves(o, 'hide_render', np.array([0, int(t0 * 30), int(t0 * 30) + 1]), np.array([[1.], [1.], [0.]])); return o
def landing(p, t0, moment, r=5.2):
    a = A.ring_xy(r, 32); m = Mesh(); m.raw(np.r_[[[0, 0, 0]], np.c_[a, np.zeros(32)]], [(0, i + 1, (i + 1) % 32 + 1) for i in range(32)], JF); o = m.make('splash', C, tuple(p)); o.color = (t0, moment, 1, 1); o.visible_shadow = o.visible_diffuse = o.visible_raycast = False
for i, y in enumerate((-348, -334, -320, -308, -298, -288, -278)):      # water arches from bank to bank
    x0 = 26.5 if i % 2 else -26.5; t0 = PASS(y) + .12
    arch_(f'jet{-y}', (x0, y, .5), (-x0, y, .5), 15.5, t0, i * 7); landing((-x0 * .985, y, .05), t0 + 1.45, i * 1.7); n = Mesh()
    for x_ in (x0, -x0): n.revolve([(.0, .62), (.5, .62), (.62, .5), (.62, .0)], GD, (x_, y, .0), 20); n.revolve([(.55, .5), (1.1, .5), (1.1, .56), (.55, .56)], LT, (x_, y, .0), 24)
    n.make('nozzle', C)
[random.gauss(0, .14) for _ in range(270)]      # the older jets drew this many random numbers. Without them every plant further down would move
for i in range(18):       # ring of jets that arch from the basin toward the island
    a = radians(240.5 + 28 + i * (360 - 56) / 17); t0 = 5.4 + (i % 6) * .10; e_ = np.array([cos(a), sin(a), 0]); arch_(f'rjet{i}', e_ * 88 + (0, 0, .3), e_ * 66 + (0, 0, .3), 13, t0, i * 11 % 48, band=True); landing(e_ * 66.5 + (0, 0, .05), t0 + .6, i * 1.3, 2.6)
# the flower ring: a white hoop on curved legs over the canal. The camera backs out through it and it frames the tower.
GY, GZ, GR = L.HOOP; m = Mesh(); a = np.linspace(0, 2 * pi, 181); hoop = lambda r, y: np.stack([np.sin(a) * r, 0 * a + GY + y, GZ + np.cos(a) * r], 1)
sec = np.array([(GR + .10, 0), (GR + .21, 1.12), (GR + .63, 1.86), (GR + 1.34, 2.25), (GR + 1.5, 2.2), (GR + 1.5, 1.7), (GR + 1.1, 1.6)]); core_ = np.concatenate([sec, sec[-1:0:-1] * (1, -1)]); m.grid(np.stack([hoop(r, y) for r, y in core_], 1), K['DS'], cv=True, smooth=False)      # dark steel core
front = np.array([(GR + 1.36, -2.36), (GR + .55, -1.94), (GR + .12, -1.13), (GR, 0), (GR + .12, 1.13), (GR + .55, 1.94), (GR + 1.36, 2.36)]); fs = np.r_[0, np.cumsum(np.linalg.norm(np.diff(front, axis=0), axis=1))]; fa = lambda v: np.stack([np.interp(v, fs, front[:, i]) for i in (0, 1)], -1); nb = 30; wb = fs[-1] / nb; RT = Q.slats('RingSlats', tint=(1.45, 1.36, 1.22), gain=1.0, water=False); al = a * (GR + .6)
for i in range(nb):      # the lining: bent ash battens that run round the ring, with open gaps, like a woven basket
    if i in (8, 21): continue
    (r0, y0), (r1, y1) = fa((i + .10) * wb), fa((i + .90) * wb); nx_, ny_ = (y1 - y0), -(r1 - r0); nl = np.hypot(nx_, ny_); nx_, ny_ = nx_ / nl * .045, ny_ / nl * .045; m.grid(np.stack([hoop(r, y) for r, y in ((r0 + nx_, y0 + ny_), (r0, y0), (r1, y1), (r1 + nx_, y1 + ny_))], 1), RT, uv=np.stack([np.stack([al, 0 * al + i + v], 1) for v in (.02, .10, .90, .98)], 1), smooth=False)
for i in (8, 21): (r0, y0), (r1, y1) = fa((i + .12) * wb), fa((i + .88) * wb); m.grid(np.stack([hoop(r + .05, y) for r, y in ((r0, y0), (r1, y1))], 1), K['GI'], smooth=False)      # light line between the battens
rb = fa(np.linspace(0, fs[-1], 15)); nrm = np.gradient(rb, axis=0); nrm = np.stack([nrm[:, 1], -nrm[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
for b in np.radians(np.arange(0, 360, 4.0)):      # bronze ribs across the battens
    ct, sn = cos(b), sin(b); f_ = lambda q, w: np.stack([sn * q[:, 0] + ct * w, GY + q[:, 1], GZ + ct * q[:, 0] - sn * w], 1); m.grid(np.stack([f_(rb + nrm * .02, -.045), f_(rb - nrm * .055, -.045), f_(rb - nrm * .055, .045), f_(rb + nrm * .02, .045)], 1), K['BZ'], smooth=False)
for y in (-2.40, 2.40): m.tube(hoop(GR + 1.40, y), .085, K['BZ'], 8)
for sg in (-1, 1):
    for dy, a0 in ((1.6, 128), (-1.6, 128), (1.2, 158), (-1.2, 158)):
        b = radians(a0); p0 = np.array([sg * sin(b) * (GR + .9), GY + dy, GZ + cos(b) * (GR + .9)]); p3 = np.array([sg * (30.5 if a0 == 128 else 27.0), GY + np.sign(dy) * (11 if a0 == 128 else 6), -1.5]); d0 = np.array([sg * sin(b), dy * .25, cos(b)]) * 9; q = np.linspace(0, 1, 30)[:, None]; P_ = (1 - q)**3 * p0 + 3 * q * (1 - q)**2 * (p0 + d0) + 3 * q * q * (1 - q) * (p3 + (0, 0, 9)) + q**3 * p3
        lr = np.interp(np.linspace(0, 1, 30), [0, .5, 1], [.42, .62, .95]); m.tube(P_, lr, W, 20); [m.tube([P_[i], P_[i] + (P_[i + 1] - P_[i]) * .06], lr[i] * 1.012, K['DS'], 20, cap=False) for i in (5, 11, 17, 23)]
m.make('flower_ring', C); rf = random.Random(77); COL = ('bush_white', 'bush_coral', 'bush_magenta', 'bush_white', 'bush_magenta', 'bush_coral', 'bush_white')
for i in range(1500):      # planting all round, thick at the top, in drifts of one colour
    b = rf.uniform(-165, 165); 
    if rf.random() > np.interp(abs(b), [0, 90, 165], [1, .75, .35]): continue
    q = radians(b); y = rf.uniform(-1.9, 1.9); col = COL[int((b + 165) / 330 * 6.99)]; r_ = rf.random(); S1.add('fern' if r_ < .10 else 'bush' if r_ < .28 else col, (sin(q) * (GR + 1.25), GY + y, GZ + cos(q) * (GR + 1.25) - .15), rf.uniform(.7, 1.6))
for i in range(620):       # and hanging from both rims
    b = rf.uniform(-128, 128); q = radians(b); sd_ = rf.choice((-1, 1)); r_ = rf.random(); S1.add('vine_flower' if r_ < .22 else 'vine', (sin(q) * (GR + 1.0), GY + sd_ * 2.35, GZ + cos(q) * (GR + 1.0)), rf.uniform(.7, 1.5) * np.interp(abs(b), [0, 100, 128], [1.25, .9, .6]), sd_ * pi / 2 - pi / 2)
for i in range(520):       # big blossoms on both faces, pink at the top, coral and white further down
    b = rf.uniform(-150, 150); q = radians(b); sd_ = rf.choice((-1, 1)); r = GR + rf.uniform(.5, 1.9); S1.add('bougain_coral' if abs(b) > rf.uniform(35, 120) else 'bougain' if rf.random() < .6 else 'bush_white', (sin(q) * r, GY + sd_ * rf.uniform(1.9, 2.6), GZ + cos(q) * r), rf.uniform(1.0, 1.9))
for i in range(900):      # ferns and creepers that grow out between the battens in drifts, so the wood shows in between
    b = rf.uniform(-172, 172); dr_ = sin(b * .13 + 1) + .8 * sin(b * .31) + .5 * sin(b * .77 + 2)
    if dr_ < rf.uniform(-.5, .9): continue
    q = radians(b); sd_ = rf.choice((-1, -1, 1)); v = rf.uniform(.0, .62) ** 1.3 * 1.95; (r, y) = fa(v if sd_ < 0 else fs[-1] - v); r_ = rf.random(); S1.add('fern' if r_ < .34 else 'bush' if r_ < .62 else 'vine' if r_ < .80 else COL[int((b + 172) / 344 * 6.99)], (sin(q) * (r + .02), GY + y, GZ + cos(q) * (r + .02)), rf.uniform(.35, .85) if not .62 <= r_ < .80 else rf.uniform(.22, .45), rf.uniform(0, 6.28) if not .62 <= r_ < .80 else sd_ * pi / 2 - pi / 2)
# the bridge. Two halves slide out of the banks along one arch, their petals turn open, and a light runs through when they meet.
BY, N_, HL = L.BRIDGE_Y, 13, 33.0; arc = lambda q: (HL * (1 - q), BZ + 9.6 * (1 - ((1 - q))**2.0)); t_a, t_b = L.T_BRIDGE, L.T_BRIDGE + 1.4     # q=0 at the bank, 1 in the middle
SAIL_B = Q.sail('PetalCloth', lines=2.8, base=(.95, .87, .72), thru=(1.0, .40, .24), tip=(1.0, .85, .56), glow=.13); SLT, SG_, HEM = Q.slats(), Q.paint('SpineGold', 'd8a858', .34), Q.inlay('PetalHem', day=.95, night=2.6, color=(1, .84, .60))      # the sun glows through the petals: coral at the hinge, ivory at the tip
seg = hidden('bridge_seg'); m = Mesh(); ln = 3.02; hx = ln / 2 - .012; under = np.array([(3.50, -.16), (3.20, -.50), (1.25, -1.02), (-1.25, -1.02), (-3.20, -.50), (-3.50, -.16)]); us = np.r_[0, np.cumsum(np.linalg.norm(np.diff(under, axis=0), axis=1))]; ua = lambda v: np.stack([np.interp(v, us, under[:, i]) for i in (0, 1)], -1)      # underside of the deck: y across, z up
for sg in (-1, 1):      # edge girder in cast white with a shadow gap, a bronze line, and light under its lip
    pr = [(3.30, .28), (3.56, .28), (3.63, .22), (3.63, .0), (3.60, -.03), (3.52, -.05), (3.52, -.16)]; m.grid([[(x, sg * y, z) for y, z in pr] for x in (-hx, hx)], W, smooth=False, flip=sg < 0); m.box((0, sg * 3.632, .165), (2 * hx, .012, .03), K['BZ']); m.grid([[(x, sg * 3.57, -.052), (x, sg * 3.525, -.062)] for x in (-ln / 2, ln / 2)], K['GI'], flip=sg > 0)
    m.tube([(-ln / 2, sg * 3.3, 1.25), (ln / 2, sg * 3.3, 1.25)], .034, K['BZ'], 8); m.grid(np.array([[(x, sg * 3.3, z) for z in (.36, 1.19)] for x in (-ln / 2 + .05, ln / 2 - .05)]), CG); [m.box((x, sg * 3.3, .76), (.05, .016, .96), K['BZ']) for x in (-ln / 2 + .02, 0)]
    m.tube([(-.34, sg * 3.76, .10), (.34, sg * 3.76, .10)], .085, K['BZ'], 14); [m.box((x, sg * 3.67, .10), (.03, .20, .20), K['DS']) for x in (-.26, .26)]      # hinge of the petal
n_ = 56; w_ = us[-1] / n_; c0 = ua((np.arange(n_) + .12) * w_); c1 = ua((np.arange(n_) + .88) * w_); nr = np.stack([-(c1 - c0)[:, 1], (c1 - c0)[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1)[:, None]      # battens along the bridge with open gaps
for i in range(n_):
    o_ = np.array([c0[i] + nr[i] * .0, c0[i] - nr[i] * .035, c1[i] - nr[i] * .035, c1[i]]) if nr[i][1] > 0 else np.array([c0[i], c0[i] + nr[i] * .035, c1[i] + nr[i] * .035, c1[i]]); m.grid([[(x, *q) for q in o_] for x in (-hx, hx)], SLT, uv=[[(x + ln / 2, i + v) for v in (.02, .10, .90, .98)] for x in (-hx, hx)], smooth=False)
m.grid([[(x, y * .985, z + .05) for y, z in under] for x in (-ln / 2, ln / 2)], K['DS'], smooth=False)
for x in (-hx + .035, hx - .035): m.grid(np.array([[(x + a_, y * k_[0], z + k_[1]) for a_, k_ in ((-.035, (1.0, .03)), (-.035, (1.022, -.12)), (.035, (1.022, -.12)), (.035, (1.0, .03)))] for y, z in np.concatenate([[(3.54, -.05)], under, [(-3.54, -.05)]])]), W, smooth=False)      # steel rib at each joint
m.grid([[(x, y, -1.075) for y in (-.05, .05)] for x in (-hx, hx)], K['GI'], smooth=False); m.box((0, 0, -1.05), (2 * hx, .17, .035), K['DS'])
m.grid([[(x, y, .335) for y in (-3.28, 3.28)] for x in (-ln / 2 + .008, ln / 2 - .008)], K['DK'], uv=[[(y, x + 1.6) for y in (-3.28, 3.28)] for x in (-ln / 2, ln / 2)], smooth=False, flip=True)
m.make('seg', seg); pet = hidden('bridge_petal'); m = Mesh(); t = np.linspace(0, 1, 46)[:, None]; q = np.linspace(-1, 1, 29)[None]; wd = .15 * (1 - t) + 1.46 * np.sin(pi * t**.76)**.86 + .012; cup = lambda q, t: .35 * np.sin(t * 2.4) + .28 * q**2 * np.sin(pi * np.clip(t, 0, 1))**.5 + .22 * t**3; hgt = lambda q, t: .10 + t * 6.35 * (1 - .05 * q**2); fr_ = (q * 2.8) % 1; P = np.stack([q * wd, (cup(q, t) + .055 * np.sin(pi * fr_)**2 * np.sin(pi * t)**.7) * np.ones_like(q), hgt(q, t)], -1); m.grid(P, SAIL_B, uv=np.stack([np.broadcast_to(q, P.shape[:2]), np.broadcast_to(t, P.shape[:2])], -1))
for e in (0, -1): m.tube(P[:, e], .040, HEM, 6)
for r_ in range(-2, 3): q0 = np.full((46, 1), r_ / 2.8); i_ = slice(0, 45 if r_ == 0 else 43); m.tube(np.concatenate([q0 * wd, cup(q0, t) - .012, hgt(q0, t)], 1)[i_], np.interp(t[i_, 0], (0, 1), (.062, .018) if r_ == 0 else (.030, .009)), SG_, 6)
m.revolve([(.0, -.02), (.17, -.02), (.15, .10), (.10, .30), (0, .34)], K['BZ'], (0, .02, 0), 14, sy=.55); m.make('petal', pet); fr = np.arange(int((t_a - .2) * L.FPS) * 2, int((t_a + 4.2) * L.FPS) * 2) / 2; tt = fr / L.FPS
for sg in (-1, 1):
    for i in range(N_):
        qf = (i + .5) / N_; delay = (N_ - 1 - i) * .012; x = np.clip((tt - t_a - delay) / (t_b - t_a - .15), 0, 1); e = x * x * (3 - 2 * x); q_ = -.10 + (qf + .10) * e; pv = put('bseg', None, C); X = np.array([arc(max(v, 0))[0] - min(v, 0) * HL for v in q_]); Z = np.array([arc(max(v, 0))[1] + min(v, 0) * 12 for v in q_]); sl = np.arctan2(2 * 9.6 * (1 - np.clip(q_, 0, 1)), HL)
        look.curves(pv, 'location', fr, np.stack([sg * X, np.full(len(fr), BY), Z], 1)); look.curves(pv, 'rotation_euler', fr, np.stack([0 * fr, sg * sl, 0 * fr], 1)); o = inst(seg, (0, 0, 0), 0, 1, C); o.parent = pv
        for sy in (-1, 1):
            t0 = t_a + .35 + i * .075; x = np.clip((tt - t0) / .75, 0, 1); op = 1 - (1 - x)**3 * np.cos(x * 4.2); ang = np.radians(-88 + (88 + 24 + 10 * sin(qf * pi)) * op); h = put('bp', None, C, (0, sy * 3.75, .1)); h.parent = pv; h.rotation_mode = 'XYZ'; g = inst(pet, (0, 0, 0), 0, .62 + .55 * qf, C); g.parent = h; x = np.clip((tt - t0 - .3) / 1.2, 0, 1); look.curves(g, 'rotation_euler', fr, np.stack([0 * fr, 0 * fr, (0 if sy < 0 else pi) + radians(18) * x * x * (3 - 2 * x)], 1))      # each petal opens and then turns to the sun
            look.curves(h, 'rotation_euler', fr, np.stack([(sy * -1) * ang, 0 * fr, 0 * fr], 1))
l = D.lights.new('Join', 'POINT'); l.color = (1, .72, .40); l.shadow_soft_size = 1.2; o = put('Join', l, C, (0, BY, BZ + 7.6)); x = tt - t_b; look.curves(l, 'energy', fr, np.where(x < 0, 0, 3200 * np.exp(-np.maximum(x, 0) * 2.2) + 260)[:, None])
m = Mesh(); BT = BZ + .75
for sg in (-1, 1):      # stone abutments, and a pair of cast ribs that lean out of the park to carry the ends of the arch
    cr = [(sg * 29.0, BY - 5.5), (sg * 45.4, BY - 5.5), (sg * 45.4, BY + 5.5), (sg * 29.0, BY + 5.5)]
    for i in range(4): p_, q_ = (cr[i], cr[(i + 1) % 4]) if sg > 0 else (cr[(i + 1) % 4], cr[i]); Q.wall(m, p_, q_, -.8, BT, LI, n=80 + i * 8, h=.46, cap=.24, seed=i)
    m.grid([[(sg * x, y, BT - .004) for y in (BY - 5.05, BY + 5.05)] for x in (29.4, 45.0)], PV, smooth=False, flip=sg < 0)
    for i in range(4): Q.arc(m, np.array([(sg * (45.4 + .38 * (3 - i)), BY - 3.2 * sg, 0), (sg * (45.4 + .38 * (3 - i)), BY + 3.2 * sg, 0)]), Q.nose(0, BZ + .1875 * i, BZ + .1875 * (i + 1), .40, lip=.015, th=.05), 120 + i, LI)
    [rail(m, [(sg * x, BY + v * 5.2, BT) for x in np.linspace(29.3, 45.2, 8)]) for v in (-1, 1)]
    for v in (-1, 1):
        pth = bez((sg * 45, BY + v * 6.6, BZ - .3), (sg * 34.5, BY + v * 6.5, BZ + 7.2), (sg * 27, BY + v * 6.1, BZ + 6.1), (sg * 22, BY + v * 5.0, BZ + 3.5), n=44); rs = np.linspace(.92, .17, 44); a_ = np.linspace(0, 2 * pi, 25)[:-1]; ov = np.stack([np.sign(np.cos(a_)) * np.abs(np.cos(a_))**.72 * .50, np.sign(np.sin(a_)) * np.abs(np.sin(a_))**.92], 1); m.sweep(pth, ov, W, scale=rs)
        for i in (7, 15, 23, 31): m.sweep([pth[i], pth[i] + (pth[i + 1] - pth[i]) * .07], ov * 1.014, K['DS'], scale=[rs[i]] * 2, cap=False)      # joints between the cast pieces
        m.sweep(pth + np.stack([0 * rs, v * rs * .502, 0 * rs], 1), [(-.008, -.022), (.008, -.022), (.008, .022), (-.008, .022)], K['GI']); m.revolve([(1.25, 0), (1.25, .16), (1.22, .20), (.70, .26)], LI, (sg * 44.75, BY + v * 6.6, BZ), 28, smooth=False)
        [S1.add(random.choice(BUSH), (sg * random.uniform(37, 43.4), BY + v * random.uniform(7.2, 8.4), BZ), random.uniform(.9, 1.5)) for _ in range(16)]
    for i in range(16):      # creepers over the edge
        v = (i + .5) / 16; x_ = 29.0 + 15.5 * v; i % 3 == 1 or S1.add('vine' if rq.random() < .5 else 'vine_flower', (sg * x_, BY - 5.56, BT - .02), rq.uniform(.30, .62) * (1.15 if v < .5 else .8), -pi)
        if i < 9: S1.add('vine' if rq.random() < .7 else 'vine_flower', (sg * 28.94, BY - 5.2 + i * 1.28, BT - .02), rq.uniform(.30, .60), (0 if sg < 0 else pi) - pi / 2)
m.make('abutments', C)
# Towers shade the far bank before the bridge, and its trees under the railway were nearly black. A soft lamp low over the water shines in below the beam and lights only the plants, as strong as FillRing in start.py
GC = coll('canal_gardens', C); gl_, gt_ = V((-10, -180, 14)), V((48, -198, 7)); ld_ = D.lights.new('FillBank', 'AREA'); ld_.shape = 'DISK'; ld_.size = 20; ld_.color = (1, .92, .82); ld_.energy = 2.0 * pi * (gt_ - gl_).length_squared; lo_ = put('FillBank', ld_, C, tuple(gl_)); lo_.rotation_euler = (gt_ - gl_).to_track_quat('-Z', 'Y').to_euler(); lo_.visible_camera = lo_.visible_glossy = lo_.visible_transmission = False; lo_.light_linking.receiver_collection = GC
S1.flush(GC, PL, 'canal_near'); S2.flush(C, PL, 'canal_far', far=True); np.save(WORK / 'seats.npy', np.array(SEATS, float)); save('canal')
