"""The promenade: a canopy of leaves that opens overhead, cafe tables, stands, planters and people on wet stone."""
from core import *
import mats as M, arch as A, look, quay as Q
s = fresh(); random.seed(12); PL = lib('plants'); PE = lib('people'); VE = lib('vehicles', 'robot'); k = A.mset(True); C = coll('prom'); W, ST, LT, GD, WD, CG = k['wh'], k['st'], k['lt'], k['gd'], k['wd'], k['cg']; S = A.Site(); Z = L.BANK_Z; K = {**k, **Q.kit()}; GL = Q.glulam(); rq = random.Random(5); BZ_, WP = K['BZ'], K['WP']      # rq: own dice, so the people below stay where they are
Y0, Y1, BAY = -177.0, -97.0, 8.0; NB = int((Y1 - Y0) / BAY); CTRL = [(-57.4, Z - .7), (-61.5, 9.0), (-52, 16.6), (-39, 14.6), (-29.6, 8.6)]; u = np.linspace(0, 1, 46); XZ = bez(*[(x, 0, z) for x, z in CTRL], n=46)
m = Mesh(); uf = np.linspace(0, 1, 84); XF = bez(*[(x, 0, z) for x, z in CTRL], n=84); at = lambda q, y: np.array([np.interp(q, uf, XF[:, 0]), y + 2.4 * q**1.6, np.interp(q, uf, XF[:, 2])]); LQ = (.27, .41, .55, .69, .83); _, TF, NF_ = Q.frame(XF); LO = K['LI']
for i in range(NB + 1):      # arches: two glued members each, on a stone foot with a steel shoe
    y = Y0 + i * BAY; p = XF + np.stack([0 * uf, y + 2.4 * uf**1.6, 0 * uf], 1); dp, th, gp = Q.twin(m, p, K, GL, uf, i); hw = lambda q: np.interp(q, uf, gp / 2 + th)
    m.revolve([(1.5, 0), (1.5, .30), (1.485, .335), (1.45, .35), (1.24, .35), (1.24, .47), (1.225, .50), (1.19, .515), (0, .53)], LO, (-57.5, y, Z), 40, smooth=False); m.revolve([(1.515, .05), (1.515, .085)], K['GI'], (-57.5, y, Z), 40)
    for q in (.18, .40, .62, .84): [Q.disc(m, at(q, y + g * hw(q)), g, BZ_, .13, .035) for g in (-1, 1)]
    for q in LQ: [Q.disc(m, at(q, y + g * hw(q)) + (0, 0, .12), g, BZ_, .085, .06, 12) for g in (-1, 1) if 0 <= i + (g - 1) // 2 < NB]
for q in (.18, .40, .62, .84): a_, b_ = at(q, Y0 - .62), at(q, Y1 + .62); m.tube([a_, b_], .062, BZ_, 10); [m.revolve([(.062, 0), (.075, .01), (.075, .06), (.05, .09), (0, .10)], BZ_, e, 12, (-g * pi / 2, 0, 0)) for e, g in ((a_, -1), (b_, 1))]
for i in (0, NB // 2, NB - 1):      # wind bracing in three bays
    for q0, q1 in ((.18, .40), (.40, .62), (.62, .84)):
        for g in (0, 1): m.tube([at(q0, Y0 + (i + g) * BAY), at(q1, Y0 + (i + 1 - g) * BAY)], .013, K['DS'], 5)
for x in (-47.2, -38.2): yy = (Y0 - 4, Y1 + 4); m.grid([[(x - .06, y, Z + .004), (x + .06, y, Z + .004)] for y in yy], K['GR'], uv=[[(y, 0), (y, .12)] for y in yy], flip=True); m.grid([[(x + .085, y, Z + .005), (x + .115, y, Z + .005)] for y in yy], K['GI'], flip=True)      # drain and light line in the floor
m.make('canopy', C)
# leaves: cloth over curved ribs. Each one turns on a spine that is held between two arches
SAIL = Q.sail(); LP = [Q.leaf('leaf_a', 1.75, 3.62, SAIL, K), Q.leaf('leaf_b', 1.55, 3.55, SAIL, K)]; F = np.arange(int((L.T_CANOPY - .3) * 30), int((L.T_CANOPY + 5) * 30), 1.0); T_ = F / L.FPS
for i in range(NB):
    for j, q in enumerate(LQ):
        x, z = np.interp(q, u, XZ[:, 0]), np.interp(q, u, XZ[:, 2]); tx, tz = np.interp(q, u, np.gradient(XZ[:, 0])), np.interp(q, u, np.gradient(XZ[:, 2])); b = -atan2(tz, tx); t0 = L.T_CANOPY + (NB - 1 - i) * .18 + j * .07; e = np.clip((T_ - t0) / 1.0, 0, 1); e = 1 - (1 - e)**2.6 * np.cos(e * 3.4); a = b + radians(6) + radians(66) * e
        o = inst(LP[(i + j) % 2], (x, Y0 + (i + .5) * BAY + 2.4 * q**1.6, z + .12), 0, 1, C); look.curves(o, 'rotation_euler', F, np.stack([0 * a, a, 0 * a], 1))
# climbers on the feet of the arches and along the lowest beam
for i in range(NB + 1):
    for q in np.linspace(.10, .40, 9):
        if rq.random() < .80: p = at(q, Y0 + i * BAY); S.add('vine_flower' if rq.random() < .62 else 'vine', (p[0] + .10, p[1] + rq.uniform(-.35, .35), p[2] + .1), rq.uniform(.42, .80), rq.uniform(0, 6.28))
for y in np.arange(Y0 + 1, Y1 - .5, 1.15):
    if rq.random() < .72 + .28 * sin(y * .5): p = at(.18, y - 2.4 * .18**1.6); a_ = ('vine_flower' if rq.random() < .70 else 'vine', (p[0], y, p[2] + .05), rq.uniform(.45, .95), rq.uniform(0, 6.28)); S.add(*a_) if int(y * 97) % 3 else None      # a third less than drawn, so the stalls behind stay readable
# planters and small trees along both edges
m = Mesh()
for y in np.arange(Y0 + 18, Y1 - 5, 13.0): Q.bed(m, K, S, -37.4, -35.9, y, y + 8.5, Z, .5, ('bush_magenta', 'bush_coral', 'bush_white', 'bush'), 2.6, (.5, .8), .55, seat=-1, rn=rq)
for y in np.arange(Y0 + 6, Y1 - 3, 16.0):
    Q.tub(m, (-48.6, y, Z), K); S.add('tree_orange', (-48.6, y, Z + .4), random.uniform(.85, 1.05))
    for i in range(16): a, r = random.uniform(0, 6.28), random.uniform(.3, .95); S.add(random.choice(('lavender', 'bush_white', 'bush_magenta', 'grass')), (-48.6 + r * cos(a), y + r * sin(a), Z + .42), random.uniform(.45, .7))
    Q.bed(m, K, S, -57.0, -55.4, y + 5, y + 12, Z, .6, dens=1.6, sc=(.8, 1.3))
LM = Q.lamp(K)
for y in np.arange(Y0 + 14, Y1 - 2, 13.0) + 9: inst(LM, (-35.2, y + 1.5, Z), pi, .92, C); Q.basket(m, (-35.2, y + 1.5, Z + 2.55), (1, 0), S, K, rq)
m.make('prom_beds', C)
# cafe
OB = {o.name: o for o in scan('outdoor_table_chair_set_01', leafy=False)}; FR = {n: scan(n, leafy=False) for n in ('food_lime_01', 'food_pears_asian_01', 'food_pomegranate_01')}
def grp(name, obs):
    c = hidden(name)
    for o in obs: c.objects.link(o)
    return c
tb, ch = grp('cafe_table', [OB['outdoor_table_chair_set_01_table']]), [grp('cafe_chair1', [OB['outdoor_table_chair_set_01_chair_01']]), grp('cafe_chair2', [OB['outdoor_table_chair_set_01_chair_02']])]; fc = {n: grp(n, o) for n, o in FR.items()}
sits = [PE[n] for n in sorted(PE) if n.startswith('sit_')]; ns = 0; TBL = []
for y in list(np.arange(-160, -139, 3.6)) + list(np.arange(-121, -101, 3.6)):
    for x in (-51.4, -53.9):
        xx, yy = x + random.uniform(-.25, .25), y + random.uniform(-.4, .4) + (1.7 if x < -53 else 0); a0 = random.uniform(-.5, .5); TBL.append((xx, yy)); inst(tb, (xx, yy, Z), a0, 1.05, C); scatter(f'fr{ns}_{int(y)}', [(xx + random.uniform(-.15, .15), yy + random.uniform(-.15, .15), Z + .775) for _ in range(3)], random.choice(list(fc.values())), 1.0, col=C)
        for j in range(2 + (random.random() < .45)):
            a = a0 + j * 2 * pi / (2 + 0) if j < 2 else a0 + pi / 2; d = .72; px, py = xx + d * sin(a), yy - d * cos(a); inst(ch[(ns + j) % 2], (px, py, Z), a, 1, C)
            if random.random() < .72: p = sits[(ns := ns + 1) % len(sits)]; inst(p, (px, py, Z + .46 - p.get('seat', .45)), a, 1, C)
# two round stands: flowers and fruit
COL = (('Coral', 'e2574a'), ('Saffron', 'eda12c'), ('Teal', '1e8f8c'), ('Rose', 'dc5f86')); ST = [Q.stripes('Awning' + a, h_, 'f7f0e2') for a, h_ in COL]; CR = Q.paint('Terracotta', 'b8653f', .75)
def stand(x, y, kind, rot):
    m = Mesh(); Q.kiosk(m, (x, y, Z), rot, ST[0 if kind == 'fruit' else 3], K)
    for i, q in enumerate(np.linspace(rot - 1.75, rot + 1.75, 9)):
        d = np.array([cos(q), sin(q)]); tr = lambda r, z: (x + d[0] * r, y + d[1] * r, Z + z)
        if kind == 'fruit':
            m.box(tr(1.58, 1.12), (.62, .54, .05), WD, (0, .30, q)); nm = list(fc)[i % 3]; pts = []; e = np.array([-d[1], d[0]])
            for lay in range(3):
                for u_ in np.arange(-.22 + lay * .04, .23 - lay * .04, .092 if nm != 'food_pomegranate_01' else .115):
                    for v in np.arange(-.24 + lay * .04, .25 - lay * .04, .092 if nm != 'food_pomegranate_01' else .115): pts.append((x + d[0] * (1.58 + v) + e[0] * u_, y + d[1] * (1.58 + v) + e[1] * u_, Z + 1.15 - v * .30 + lay * .065))
            scatter(f'fruit{x}{i}', pts, fc[nm], (1.35 if nm == 'food_lime_01' else 1.1) if nm != 'food_pears_asian_01' else .9, col=C)
        else:
            for r, z in ((1.55, 1.05), (2.2, 0.0), (2.55, 0.0)):
                if r > 2 and i % 2 == (r > 2.4): continue
                m.revolve([(.13, 0), (.17, .34), (.15, .34), (.12, .05)], (K['BZ'], CR, K['WP'])[i % 3], tr(r, z), 16); [S.add(random.choice(('bloom', 'bloom', 'lavender')) if i % 3 else 'lavender', tuple(np.array(tr(r, z + .16)) + (random.uniform(-.05, .05), random.uniform(-.05, .05), 0)), random.uniform(.75, 1.0)) for _ in range(3)]
    m.make('stand_' + kind, C); inst(PE['idle_01' if kind == 'fruit' else 'idle_03'], (x + .2 * cos(rot), y + .2 * sin(rot), Z), rot - pi / 2, 1, C)
stand(-50.0, -132.0, 'fruit', -.55); stand(-50.4, -166.5, 'flowers', -.6)
for (x, y, r, n) in ((-46.9, -133.6, 1.3, 'talk_00'), (-47.2, -130.6, 1.75, 'idle_00'), (-47.4, -168.4, 1.2, 'talk_03'), (-35.6, -151.5, -pi / 2 - .2, 'idle_00'), (-35.5, -150.2, -pi / 2 + .5, 'talk_02'), (-36.0, -137.4, 2.6, 'talk_01'), (-36.3, -136.0, .4, 'talk_00'), (-35.5, -124.6, -pi / 2, 'idle_02'), (-35.6, -110.5, -1.2, 'talk_03'), (-36.4, -109.6, 2.2, 'talk_02')): inst(PE[n], (x, y, Z), r, 1, C)
# people walking, kept clear of the camera
CAM = np.load(WORK / 'cam.npy'); ft = np.arange(410, 550, 2); RF = int(L.T_PROM * 30); cp = CAM[ft * 4, :2]; walk = [n for n in sorted(PE) if n.startswith(('walk_', 'robe_'))]; done = []; tries = 0; kk = 0
while len(done) < 34 and tries < 4000:
    tries += 1; up = random.random() < .5; x = random.choice((random.uniform(-47.0, -43.6), random.uniform(-46.8, -44.0), random.uniform(-39.8, -38.2))); y = random.uniform(Y0 - 6, Y1 + 6); n = walk[kk % len(walk)]; v = PE[n].get('speed', 1.1) * (1 if up else -1); tr = np.stack([np.full(len(ft), x), y + v * (ft - RF) / 30], 1)
    if np.linalg.norm(tr - cp, axis=1).min() < 1.45 or any(np.linalg.norm(tr - q, axis=1).min() < .95 for q in done): continue
    if any(abs(x + 48.6) < 1.9 and np.abs(tr[:, 1] - yy).min() < 1.9 for yy in np.arange(Y0 + 6, Y1 - 3, 16.0)): continue
    kk += 1; done.append(tr); o = inst(PE[n], (x, y, Z), 0 if up else pi, random.uniform(.96, 1.03), C); look.curves(o, 'location', np.array([0., 899.]), np.array([(x, y + v * (q - RF) / 30, Z) for q in (0, 899)]))
print('INFO walkers', len(done), 'seated', ns)
for n, x0, y0, x1, y1, t0 in (('kid_run_00', -44.6, -146, -39.6, -119.5, 14.9), ('kid_walk_00', -45.4, -124, -45.6, -110, 15.0)):
    v = PE[n].get('speed', 1.5); d = np.array([x1 - x0, y1 - y0]); ln = np.linalg.norm(d); d /= ln; o = inst(PE[n], (x0, y0, Z), -atan2(d[0], d[1]), 1, C); look.curves(o, 'location', np.array([0., 899.]), np.array([(x0 + d[0] * v * (q / 30 - t0), y0 + d[1] * v * (q / 30 - t0), Z) for q in (0, 899)]))
rb = lambda x_: np.stack([0 * ft + x_, -140 + .9 * (ft / 30 - 15.6)], 1); rx = max(np.arange(-46.7, -43.4, .1), key=lambda x_: min(np.linalg.norm(q - rb(x_), axis=1).min() for q in done))      # the lane that keeps the robot out of the tree bed and away from people
o = inst(VE['robot'], (rx, -140, Z), 0, 1, C); look.curves(o, 'location', np.array([0., 899.]), np.array([(rx, -140 + .9 * (q / 30 - 15.6), Z) for q in (0, 899)])); print('INFO robot lane', round(rx, 2), 'nearest person', round(min(np.linalg.norm(q - rb(rx), axis=1).min() for q in done), 2))
# parasols over the cafe tables, and a small market along the back with striped awnings
PAR = [Q.parasol('parasol_' + a.lower(), Q.stripes('Parasol' + a, h_, 'f7f0e2' if i % 2 else h_), K) for i, (a, h_) in enumerate(COL)]
for i, (x, y) in enumerate(TBL):
    if i % 4 in (0, 3) and Y1 - 6 > y: inst(PAR[(i // 2 + i // 5) % 4], (max(x, -53.5), y, Z), rq.uniform(0, .7), rq.uniform(.95, 1.03), C)
AWN = [Q.stall('stall_' + a.lower(), st, K) for (a, _), st in zip(COL, ST)]; still = [n for n in sorted(PE) if n.startswith(('idle_', 'talk_'))]
for i, y in enumerate((-157.0, -141.0, -125.0, -109.0)):
    x = -56.35; inst(AWN[i], (x, y, Z), 0, 1, C); inst(PE[still[(i * 3 + 1) % len(still)]], (x - .85, y + (.5, -.4, .3, -.6)[i], Z), -pi / 2 + .2, 1, C); inst(PE[still[(i * 5 + 2) % len(still)]], (x + 1.18, y + (-.6, .5, -.3, .7)[i], Z), pi / 2 + (.3, -.4, .2, -.2)[i], 1, C)
    for j, at_ in enumerate(Q.goods(x, y, Z, 0)):
        if (i + j) % 4 == 3 or i == 1: [S.add(('bloom', 'bush_coral', 'bloom', 'bush_gold')[(i + j) % 4], at_(a_, b_, -.03), rq.uniform(.42, .60), rq.uniform(0, 6.28)) for a_ in (-.18, .02, .20) for b_ in (-.17, .0, .17)]
        else: nm = list(fc)[(i + j) % 3]; g_ = .094 if nm != 'food_pomegranate_01' else .118; scatter(f'market{i}_{j}', [at_(a_ + rq.uniform(-.01, .01), b_ + rq.uniform(-.01, .01), .0 + .055 * l_) for l_ in range(2) for a_ in np.arange(-.25 + l_ * .05, .27, g_) for b_ in np.arange(-.22 + l_ * .05, .24, g_)], fc[nm], 1.35 if nm == 'food_lime_01' else 1.0, [rq.uniform(0, 6.28)] * len([0 for l_ in range(2) for a_ in np.arange(-.25 + l_ * .05, .27, g_) for b_ in np.arange(-.22 + l_ * .05, .24, g_)]), col=C)
# bicycles in a rack, bins, menu boards
BK = [Q.bike('bike_' + a.lower(), Q.paint('Bike' + a, h_, .28), K) for a, h_ in (('Coral', 'd9503f'), ('Teal', '23807f'), ('Cream', 'e9dcc0'))]; m = Mesh()
for i in range(6): y = -128.9 + i * .56; inst(BK[(0, 2, 1, 0, 1, 2)[i]], (-50.0 + rq.uniform(-.06, .06), y, Z), pi / 2 + rq.uniform(-.05, .05), 1, C).rotation_euler = (0, rq.uniform(-.09, -.04), -pi / 2 + rq.uniform(-.06, .06)); m.tube([(-49.75, y + .13, Z), (-49.75, y + .13, Z + .62), (-49.35, y + .13, Z + .62), (-49.35, y + .13, Z)], .017, K['GV'], 8)
m.make('bike_rack', C); BN, MB = Q.bin_(K), Q.sign(K)
for y in (-153.6, -127.6): inst(BN, (-35.25, y, Z), rq.uniform(0, 6), 1, C)
for x, y, r in ((-49.9, -146.6, .25), (-49.8, -113.4, -.2), (-54.7, -127.4, .1)): inst(MB, (x, y, Z), r, 1, C)
# petals that fell from the climbers, the beds and the trees
rp = np.random.default_rng(8); q = [np.stack([rp.normal(-37.9, .55, 700), rp.uniform(Y0 + 16, Y1 - 1, 700)], 1), np.stack([rp.normal(-54.6, 1.6, 900), rp.uniform(Y0, Y1, 900)], 1)] + [np.stack([-48.6 + np.cos(a_) * r_, y + np.sin(a_) * r_], 1) for y in np.arange(Y0 + 6, Y1 - 3, 16.0) for a_, r_ in ((rp.uniform(0, 6.28, 150), 1.5 + np.abs(rp.normal(0, .8, 150))),)]; q = np.concatenate(q); Q.drops('fallen_petals', C, np.c_[q, np.full(len(q), Z)], rp)
A.petals('prompetal', C, (np.array([-58, -182, Z + .3]), np.array([-28, -92, 12.])), 420, M.fabric('PetalPink', 'f06aa8'), (.35, -.45, -.10), 4, .03, L.T_PROM)
S.flush(C, PL, 'prom'); save('prom')
