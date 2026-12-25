"""City blocks, parks, waterways, coast, mountains and the five distant ring cities."""
from core import *
import core, mats as M, arch as A, look, towers as W2, streets as ST, plain as LAND, landmarks as LM, crowd as CR
s = fresh(); random.seed(21); rg = np.random.default_rng(21); PL = lib('plants'); PB = W2.lean(PL); k = A.mset(); k['plants'] = PB; C = coll('city')      # PB: light plants that are merged into the buildings
def sdf(x, y):
    """Metres to the nearest water. Negative inside water."""
    x, y = np.asarray(x, float), np.asarray(y, float); a = np.where(y > 60, np.abs(x) - 30, 1e4); b = np.abs(np.hypot(x - L.RCANAL[0], y - L.RCANAL[1]) - L.RCANAL[2]) - L.RCANAL[3]; c = np.hypot(x, y) - 96
    e = L.COAST + 170 * np.sin(x * .0021 + 1) + 90 * np.sin(x * .0057) - y; return np.minimum.reduce([a, b, c, e, np.where(y <= 60, np.abs(x) - 30, 1e4)])
G = M.ground(); m = Mesh(); B = 24000
for x0, x1, y0, y1 in ((-B, -58, -B, B), (58, B, -B, B), (-58, 58, 60, B), (-58, 58, -B, -760)): m.raw([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(0, 1, 2, 3)], G)
m.make('ground', C)
# the water lies on its own sheet just above the floor sheet: canal, round canal, the outer parts of the basin, and the sea
WS = M.open_water('CityWater', 1.4, True); m = Mesh(); a = np.linspace(0, 2 * pi, 241); m.grid(np.stack([np.stack([L.RCANAL[0] + np.cos(a) * r, L.RCANAL[1] + np.sin(a) * r, 0 * a + .020], 1) for r in (L.RCANAL[2] - L.RCANAL[3], L.RCANAL[2] + L.RCANAL[3])], 1), WS, smooth=False); m.raw([(-30, 60, .010), (30, 60, .010), (30, 1870, .010), (-30, 1870, .010)], [(0, 1, 2, 3)], WS)
for sg in (-1, 1): y = np.linspace(-76.4, 76.4, 40); m.grid(np.stack([np.stack([0 * y + sg * 57, y, 0 * y - .02], 1), np.stack([0 * y + sg * 58, y, 0 * y + .015], 1), np.stack([sg * np.sqrt(96.0**2 - y**2), y, 0 * y + .015], 1)], 1), WS, smooth=False, flip=sg < 0)      # the inner edge dips under the water of the canal, so no gap shows
x = np.linspace(-58, 58, 40); m.grid(np.stack([np.stack([x, 0 * x + 59, 0 * x - .02], 1), np.stack([x, 0 * x + 60, 0 * x + .015], 1), np.stack([x, np.sqrt(96.0**2 - x**2), 0 * x + .015], 1)], 1), WS, smooth=False)
x = np.r_[np.linspace(-B, -7000, 40)[:-1], np.linspace(-7000, 7000, 281), np.linspace(7000, B, 40)[1:]]; y = L.COAST + 170 * np.sin(x * .0021 + 1) + 90 * np.sin(x * .0057) - 34; m.grid(np.stack([np.stack([x, y, 0 * x + .015], 1), np.stack([x, y + 60, 0 * x + .015], 1), np.stack([x, 0 * x + 3200, 0 * x + .015], 1), np.stack([x, 0 * x + B, 0 * x + .015], 1)], 1), WS, smooth=False); m.make('waters', C)
KW = W2.kit(k); near, far = A.standing(k, 1) + W2.towers(KW, 1), A.standing(k, 0) + W2.towers(KW, 0); N_ = [c.name for c in near]; RAD = dict(g_leaf=24, g_blade=24, g_spiral=24, g_stack=34, g_slim=20, g_wave=30, g_sail=40, g_dune=46, **W2.R_); H_ = dict(g_leaf=150, g_blade=196, g_spiral=112, g_stack=76, g_slim=178, g_wave=44, g_sail=138, g_dune=71, **W2.H); BC = coll('blocks', C); placed = []
CAMP = np.load(WORK / 'cam.npy')[::8, :3]
def ok(x, y, r, gap=5): return all((x - a)**2 + (y - b)**2 > (r + c + gap)**2 for a, b, c in placed)
PLAN = []
def add(nm, x, y, rot, sc=1.0, hand=False): PLAN.append([nm, x, y, rot, sc, hand]); placed.append((x, y, RAD[nm] * sc))
# buildings placed by hand along the camera route
for a in (('m_step', 112, -330, 1.75, 1.0), ('m_forest', 128, -240, .5, 1.12), ('g_leaf', 186, -160, 1.9, .90), ('m_wave', 268, -196, 2.2, .92), ('g_spiral', 108, -412, 0, .9), ('m_shift', 212, -268, .4, .85), ('m_twist', 284, -92, .5, .92), ('m_step', 186, -72, 1.4, .72), ('m_forest', 196, 84, 1.1, 1.30), ('m_wave', 128, 142, 1, .84), ('g_slim', 96, 214, 0, 1.05),
          ('m_blockA', -136, -330, 1.55, .9), ('m_step', -150, -246, 1.6, .75), ('g_leaf', -206, -300, .4, .9), ('g_blade', -238, -214, 1.9, .85), ('m_forest', -186, -150, .6, 1.05), ('m_wave', -286, -120, 0, .95), ('m_twist', -330, -26, .8, .90), ('m_shift', -318, -330, .4, 1.0), ('m_glass', -262, 40, 1.2, .86)): add(*a, True)
random.seed(21); placed.append((-60, -440, 60)); placed += [(q, -20, 11) for q in range(157, 1500, 14)]
SA = (sin(radians(-22)), cos(radians(-22))); SW, SR0, SARC = L.STREETS; DOMES = ((-120, 190, 34), (-196, 420, 42), (170, 330, 30), (120, 660, 40), (-90, 620, 26), (-420, 160, 46), (330, 560, 38)); HP = np.load(WORK / 'hang.npy')
HUBS = ((0, 470, 230, .85), (-760, 860, 300, 1.0), (820, 980, 330, 1.05), (-330, 1290, 260, .8), (520, 60, 190, .55), (-620, 120, 200, .55), (1500, 500, 260, .7), (-1500, 520, 280, .75), (260, 1420, 200, .7), (430, -720, 240, .72), (-560, -900, 280, .85), (1150, -420, 260, .78), (170, -1500, 330, .80), (1500, -1350, 330, .75), (-1250, -300, 260, .65), (900, -2300, 380, .7), (-900, -2050, 340, .65))      # where the skyline rises
def tall(x, y): return max(w * exp(-((x - a)**2 + (y - b)**2) / r**2 / 2) for a, b, r, w in HUBS)
def free_(x, y, R, h):
    """Room for a building: clear of water, others, the camera, the ring's hanging towers and the path of the low sun to the canal."""
    if sdf(x, y) < R + 6 or (abs(x) < 130 and y < 60) or (y < 40 and abs(x) < 240 and y > -420) or hypot(x + 60, y + 440) < 120 + R or not ok(x, y, R, 2): return False
    if any(hypot(x - a, y - b) < c + R + 4 for a, b, c in DOMES): return False
    if h > 150 and ((HP[:, 0] - x)**2 + (HP[:, 1] - y)**2 < (R + 24)**2).any(): return False
    if h > 318 - 1 and abs(hypot(x, y - 450) - 450) < 40 + R: return False
    q = (CAMP[:, 0] - x)**2 + (CAMP[:, 1] - y)**2 < (R + 26)**2
    if (q & (CAMP[:, 2] < h + 14)).any(): return False
    for px, py in ((-42, -150), (-40, -100), (0, -300), (0, -200)):
        dx, dy = x - px, y - py; al = dx * SA[0] + dy * SA[1]; ac = abs(dx * SA[1] - dy * SA[0])
        if al > 0 and ac < R + 14 and h > al * tan(radians(15)) * .92: return False
    return True
SET = {n: (H_[n], RAD[n]) for n in ('g_leaf', 'g_blade', 'g_spiral', 'g_stack', 'g_slim', *W2.NAMES)}; WT = dict(g_leaf=.55, g_blade=.6, g_spiral=.35, g_stack=.25, g_slim=.8, m_forest=.7, m_wave=1.6, m_step=.55, m_bridge=.9, m_shift=.6, m_blockA=.9, m_blockB=.9, m_taper=1.0, m_glass=1.3, m_twist=1.3, m_lattice=1.3, m_tubes=1.2, m_fold=.7)
def choose(h):
    """A design whose height is close to the wanted one."""
    w = [WT.get(n, 1) * exp(-((log(q[0]) - log(h)) / .27)**2) + 1e-6 for n, q in SET.items()]; return random.choices(list(SET), w)[0]
from math import log
rb = random.Random(5); BLOCKS = []
for kb in range(-3, 42):
    R_ = SR0 + (kb + .5) * SW; n = int(max(4, floor(R_ * 2 * pi / SARC + .5)))
    for j in range(n): th = ((j + .5) / n - (kb * .618) % 1 - 1) * 2 * pi; BLOCKS.append((R_ * cos(th), 450 + R_ * sin(th), th, (kb * .7549 + j * .5698 + 40) % 1, R_ * 2 * pi / n))
FULL = set()
for bi, (x, y, th, tp, arc) in enumerate(BLOCKS):
    if y > 1760 or y < -2700 or abs(x) > (2700 if y > -520 else 2300): continue
    t_ = tall(x, y); park_ = tp <= .40
    if park_ and random.random() > .22 + t_ * .75: continue
    if not park_ and t_ < .30 and random.random() < .45: continue      # low houses go here
    hs = 46 + 290 * t_ ** 1.15 * random.uniform(.45, 1.12) if t_ > .12 else random.choice((44, 50, 58, 72, 72, 115)); er, et = np.array([cos(th), sin(th)]), np.array([-sin(th), cos(th)]); nm = choose(hs); sc = random.uniform(.92, 1.08) * min(1.15, max(.80, hs / H_[nm])); R = RAD[nm] * sc; done_ = False
    if t_ > .28 and R < 27 and random.random() < .72:      # two or three towers share one block
        spots = [(-21, -20), (21, 20), (-22, 21)] if random.random() < .6 else [(-21, 18), (21, -18)]
        for u, v in spots:
            h2 = max(46, hs * random.uniform(.55, 1.05)); n2 = choose(h2); s2 = random.uniform(.76, .90) * (1 if RAD[n2] < 27 else .62); R2 = RAD[n2] * s2; q = (x, y) + er * v + et * u; R2_ = R2 * .80
            if free_(*q, R2_, H_[n2] * s2): add(n2, *q, th + pi / 2 + random.choice((0, pi / 2, pi)), s2); placed[-1] = (*q, R2_); done_ = True
    elif free_(x, y, min(R, 40), H_[nm] * sc): add(nm, x, y, th + pi / 2 + random.choice((0, pi)), sc); done_ = True
    if done_: FULL.add(bi)
# the same places, but no design next to its twin, more difference in height, and room for the boulevard under the viaduct
rv = random.Random(77); calm = lambda x, y: float(smooth(np.clip((tall(x, y) - .24) / .42, 0, 1))); H2, R2 = dict(H_, **W2.H_NEW), dict(RAD, **W2.R_NEW); LIKE = dict({n: WT.get(n, 1) for n in SET}, **W2.LIKE); XY = np.array([q[1:3] for q in PLAN]); USED = {}; NEARBY = []; CLEAR = ('m_glass', 'm_twist', 'm_tubes', 'n_fin', 'm_wave', 'm_taper', 'm_fold'); GREEN = dict(m_forest=1.3, g_spiral=.9, m_step=.9, n_leaf=.6, m_shift=.5, m_blockB=.5, g_stack=.6); CAM_ = np.load(WORK / 'cam.npy')[88 * 4:204 * 4:8, :3]
def open_(x, y, R, h):
    """Is this height free of the ring, the towers that hang from it and the camera?"""
    return not ((h > 150 and ((HP[:, 0] - x)**2 + (HP[:, 1] - y)**2 < (R + 24)**2).any()) or (h > 317 and abs(hypot(x, y - 450) - 450) < 40 + R) or (((CAMP[:, 0] - x)**2 + (CAMP[:, 1] - y)**2 < (R + 26)**2) & (CAMP[:, 2] < h + 14)).any())
for i, q in enumerate(PLAN):
    nm, x, y, rot, sc, hand = q; h, R = H_[nm] * sc, RAD[nm] * sc; q += [sc, h, R]
    if hand and nm in ('g_leaf', 'g_blade'): q[0], q[6] = 'n_leaf', h / H2['n_leaf']      # ribbed petals instead of blank white shells, same place and height
    if not hand:
        cz = calm(x, y)
        if rv.random() > .34 + .66 * cz: q[2] = None; continue      # quiet quarters between the clusters: houses, gardens and only a few taller buildings
        d = np.hypot(XY[:, 0] - x, XY[:, 1] - y); twin = {}
        for j in np.flatnonzero((d < 520) & (np.arange(len(PLAN)) != i)): twin[PLAN[j][0]] = twin.get(PLAN[j][0], 0) + exp(-d[j] / 150)
        h2 = h * (.60 + .60 * cz + .10 * max(0, tall(x, y) - .7)) * rv.uniform(.88, 1.14); h2 = h2 if open_(x, y, R, h2) else min(h, h2); dc = np.hypot(CAM_[:, 0] - x, CAM_[:, 1] - y); h2 = min([h2, *(CAM_[:, 2] - 95 - .10 * dc)[dc < 330]])      # the film looks down on the roofs it passes
        gn_ = float(np.clip((620 - dc.min()) / 260, 0, 1)); cost = lambda n: -gn_ * GREEN.get(n, 0) + base(n)      # planted designs where the camera flies past
        def base(n): s2 = min(1.1, R / R2[n]); return abs(log(H2[n] * s2 / h2)) * 1.5 + max(0, .70 - s2) * 4 + twin.get(n, 0) * 1.5 - log(LIKE[n]) * .30 + USED.get(n, 0) * .0035 + rv.random() * .35
        cs = {n: cost(n) for n in LIKE}; nm = min(CLEAR if hypot(x + 118, y - 324) < 4 else LIKE, key=cs.get); NEARBY.append((round(x), round(y), nm)) if gn_ > 0 else None; sc = max(.55, min(1.1, R / R2[nm])); sz = min(sc * 1.32, max(sc * .74, h2 / H2[nm])); hz = H2[nm] * sz; sz *= 1 if hz < 240 else (300 - 60 * exp((240 - hz) / 60)) / hz; q[0], q[4], q[6], q[7] = nm, sc, sz, H2[nm] * sz
        if ST.BX0 - 30 < x < ST.BX1 and abs(y - ST.BY) < 23.5 + R * .82: y2 = ST.BY + (1 if y > ST.BY else -1) * (24 + R * .82); q[2] = y2 if all(hypot(x - a[1], y2 - a[2]) > (R + a[4] * R2[a[0]]) * .80 for j, a in enumerate(PLAN) if j != i and a[2] is not None) else None
    USED[nm] = USED.get(nm, 0) + 1
# no towers on the seafront, and only low houses behind the marina, so that the headland stays in view from the ring
SKY = LM.skypark(C, KW, PB); PLAN = [q for q in PLAN if q[2] is not None and (q[5] or all(hypot(q[1] - x, q[2] - y) > r + q[8] * .85 + 6 for x, y, r, _ in SKY) and not LM.arena_at(q[1], q[2], q[8] * .8) and LM.shore(q[1]) - q[2] > q[8] + 48 and not (0 < q[1] < 240 and q[2] > 1420))]; LM.stadium(C, KW, PB); LM.harbour(C, KW, PL); FB = [(q[1], q[2], q[8], q[7]) for q in PLAN] + SKY
for nm, x, y, rot, sc, hand, sz, h, R in PLAN: inst((near if np.sqrt(((CAMP - (x, y, 80)) ** 2).sum(1)).min() < 420 else far)[N_.index(nm)], (x, y, 0), rot, (sc, sc, sz), BC)
print('INFO nearby', len(NEARBY), NEARBY); print('INFO buildings', len(PLAN), sorted(USED.items(), key=lambda q: -q[1]))
# street plan, the same one the ground material draws
SW, SR0, SARC = L.STREETS
def plan(x, y):
    """Distances to the nearest ring road and radial street, block type 0..1, and the direction along the ring road."""
    x, y = np.asarray(x, float), np.asarray(y, float) - 450; R = np.hypot(x, y); k = (R - SR0) / SW; fk = k % 1; k = np.floor(k); n = np.maximum(4, np.floor(((k + .5) * SW + SR0) * 2 * pi / SARC + .5)); th = ((np.arctan2(y, x) / (2 * pi) + 1 + (k * .618) % 1) % 1) * n
    return np.minimum(fk, 1 - fk) * SW, np.minimum(th % 1, 1 - th % 1) / n * R * 2 * pi, (k * .7549 + np.floor(th) * .5698 + 40) % 1, np.arctan2(y, x) + pi / 2
def low_block(i):
    """A low house block of 3 to 7 floors with balconies, awnings, a roof garden, stair hut, tanks and solar panels."""
    r = random.Random(100 + i); m = Mesh(); W_, D_ = r.choice((22, 28, 34, 42)), r.choice((11, 12.5, 14)); n = r.choice((3, 4, 4, 5, 5, 6, 7)); fh = 3.6; site = A.Site(); g_ = ('p_white', 'p_clay', 'p_stone', 'p_wood', 'p_grey', 'p_white', 'p_stone')[i % 7]; fm = KW[g_]; bay_ = dict(p_white=3.2, p_clay=2.8, p_stone=3.0, p_wood=3.6, p_grey=2.6)[g_]
    parts = [(-W_ / 2, W_ / 2, -D_ / 2, D_ / 2, 0, n)]
    if i % 3 == 0: parts.append((-W_ / 2, -W_ / 2 + D_ * .9, D_ / 2, D_ / 2 + r.choice((9, 13)), 0, max(2, n - 1)))
    if i % 2 == 0: parts[0] = (*parts[0][:5], n - 1); parts.append((-W_ / 2 + r.choice((3, 6)), W_ / 2 - r.choice((3, 5)), -D_ / 2 + 2.2, D_ / 2 - .5, n - 1, n))
    for x0, x1, y0, y1, f0, f1 in parts:
        z0, z1 = f0 * fh, f1 * fh; P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; u = 0
        for a, b in zip(P, P[1:] + P[:1]): ln = hypot(b[0] - a[0], b[1] - a[1]); m.raw([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], fm, np.array([[(u, z0), (u + ln, z0), (u + ln, z1), (u, z1)]]), False); u += ceil(ln / bay_) * bay_ + bay_
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; w, d = x1 - x0, y1 - y0; m.raw([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(0, 1, 2, 3)], k['lawn'] if i % 4 else k['wd'], None, False)
        for sx_, sy_, lx, ly in ((0, -d / 2, w + .5, .28), (0, d / 2, w + .5, .28), (-w / 2, 0, .28, d + .5), (w / 2, 0, .28, d + .5)): m.box((cx + sx_, cy + sy_, z1 + .45), (lx, ly, 1.0), KW['al'] if i % 2 else k['wh'])
        for f in range(max(1, f0), f1):
            for sd in (-1, 1):
                if r.random() < .22: continue
                l0 = r.choice((0, 0, .15, .4)) * w; l1 = w - r.choice((0, 0, .2, .35)) * w * (l0 == 0); yb = cy + sd * (d / 2 + .75); xm = x0 + (l0 + l1) / 2; m.box((xm, yb, f * fh + .02), (l1 - l0, 1.5, .24), k['wh']); m.box((xm, yb + sd * .72, f * fh + .62), (l1 - l0, .06, .95), k['cg'] if f % 2 else k['wh'])
                for q in range(int((l1 - l0) / 4)):
                    if r.random() < .5: site.add(r.choice(('bush', 'bush', 'bush_white', 'bush_magenta')), (x0 + l0 + 2 + q * 4 + r.uniform(-1, 1), yb + sd * .3, f * fh + .1), r.uniform(.5, .9))
    x0, x1, y0, y1, _, f1 = parts[-1]; z = f1 * fh; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; w, d = x1 - x0, y1 - y0; m.box((x0 + w * .22, cy, z + 1.4), (3.4, 3.0, 2.8), k['wh']); GR = M.metal('RoofGrey', '8c8f92', .45); PV = M.plain('Solar', '141c2c', .25, .8)
    for q in range(r.randint(2, 5)): m.box((x0 + w * r.uniform(.35, .9), cy + d * r.uniform(-.3, .3), z + .6), (r.uniform(.9, 2.2), r.uniform(.8, 1.5), 1.1), GR)
    if i % 3:
        for q in range(int(w * .45 / 1.9)): m.box((x1 - 1.6 - q * 1.9, cy - d * .18, z + .75), (1.6, d * .42, .07), PV, (0, radians(18), 0))
    for q in range(12): site.add(r.choice(('tree_olive', 'bush', 'bush', 'bush_coral', 'bush')), (r.uniform(x0 + 1, x1 - 1), r.uniform(y0 + 1, y1 - 1), z), r.uniform(.5, .9))
    c = hidden(f'low{i}'); m.make('low', c); site.flush(c, PB, f'low{i}', bake_='low'); return c
LOW = D.collections.new('lowblocks'); [LOW.children.link(low_block(i)) for i in range(14)]; pl0 = np.array(placed); B_ = []
kk = np.arange(-3, 40)
for kb in kk:
    R_ = SR0 + (kb + .5) * SW; n = int(max(4, floor(R_ * 2 * pi / SARC + .5)))
    for j in range(n):
        if (kb * .7549 + j * .5698 + 40) % 1 <= .40 or (kb * .7549 + j * .5698 + 40) % 1 > .86: continue
        th = ((j + .5) / n - (kb * .618) % 1 - 1) * 2 * pi; arc = R_ * 2 * pi / n
        for sg, along in ((-1, random.uniform(-.24, -.14)), (-1, random.uniform(.14, .24)), (1, random.uniform(-.24, -.14)), (1, random.uniform(.14, .24)), (0, 0)):
            if random.random() < .16 or (sg == 0 and random.random() < .7): continue
            r = R_ + sg * (SW / 2 - 15.5); a = th + along * 2 * pi / n; x, y = r * cos(a), 450 + r * sin(a)
            if sdf(x, y) < 24 or LM.shore(x) - y < 62 or (abs(x) < 150 and y < 60) or hypot(x + 60, y + 440) < 120 or y < -2500 or (y < -430 and abs(x) > 2100) or ((pl0[:, 0] - x)**2 + (pl0[:, 1] - y)**2 < (pl0[:, 2] + 17)**2).any(): continue
            if any(hypot(x - a_, y - b_) < c_ + 24 for a_, b_, c_ in ((-120, 190, 34), (-196, 420, 42), (170, 330, 30), (120, 660, 40), (-90, 620, 26), (-420, 160, 46), (330, 560, 38))): continue
            B_.append((x, y, a + pi / 2 + (pi if sg > 0 else 0) + (pi / 2 if sg == 0 else 0), random.randrange(14)))
B_ = np.array(B_)
# streets, houses, squares and daily life in the blocks that the film shows. Everything else keeps the simple blocks from above
FR = [*range(88, 300, 7), 404, 420, *range(436, 640, 24), *range(652, 900, 16)]; LOWB = [(x, y, 13, 17) for x, y, *_ in B_]; T3 = [(x, y, r * .74, h) for x, y, r, h in FB]; near_, roofs_, trees_ = ST.seen(T3, [], FR, 2.0), ST.seen(T3, [], FR, 21.0), ST.seen(T3, LOWB, [*range(0, 88, 8), *FR], 9.0)
FULLB, S4, G4 = ST.build(C, KW, PL, FB, sdf, DOMES, tall, near_, roofs_, LM.arena_at); CR.plant(S4, PL, PB, C, 'street_green', G4); inb = lambda x, y, kinds=('houses', 'square', 'park'): np.array([FULLB.get((int(a), int(b))) in kinds for a, b in zip(*ST.block_of(x, y))])
LB = B_[~inb(B_[:, 0], B_[:, 1]) & ~((np.abs(B_[:, 1] - ST.BY) < 38) & (B_[:, 0] > ST.BX0 - 30) & (B_[:, 0] < ST.BX1)) & ~LM.arena_at(B_[:, 0], B_[:, 1], 16)]; LB = LB[CR.seen(LB[:, :2] @ np.eye(2, 3), 40) > 0]; scatter('low_town', np.c_[LB[:, :2], np.zeros(len(LB))], LOW, 1.0, LB[:, 2], LB[:, 3].astype(int), C); print('INFO low blocks', len(LB))
pm = Mesh()
for x, y, r, h in FB:
    if hypot(x, y) > 80 and sdf(x, y) > r + 5 and not inb([x], [y], ('houses', 'square'))[0]: O_ = A.ring_xy(r + 4, 20) + (x, y); pm.ngon(W2.at(O_, .14), k['st']); pm.grid(np.stack([W2.at(O_, 0), W2.at(O_, .14)], 1), k['st'], cu=True, smooth=False)
pm.make('plinths', C)
# small vehicles on the streets
VC = D.collections.new('pods')
for i, col_ in enumerate(('e9e6df', 'cfd3d6', '2c3036', 'b8bec2', '8a3a2a')):
    c = hidden(f'pod{i}'); m = Mesh(); body = M.plain(f'Pod{i}', col_, .25, .7); m.grid(np.stack([np.c_[np.array([-.9, -.95, -.8, .8, .95, .9]) * wq, np.full(6, yq), np.array([.25, .7, hq, hq, .7, .25])] for yq, wq, hq in ((-2.3, .8, .8), (-1.9, 1, 1.25), (-.9, 1, 1.62), (.6, 1, 1.6), (1.6, 1, 1.05), (2.3, .82, .75))]), body, smooth=True); m.box((0, -.15, 1.42), (1.5, 2.3, .34), M.plain('PodGlass', '10161c', .08, 1.0)); [m.box((qx, qy, .3), (.25, .66, .6), M.plain('Tyre', '101010', .8)) for qx in (-.85, .85) for qy in (-1.4, 1.4)]; m.make('pod', c); VC.children.link(c)
V_ = []
for i in range(12000):
    kb = random.randint(-2, 24); R_ = SR0 + kb * SW; a = random.uniform(0, 2 * pi); sd = random.choice((-1, 1)); r = R_ + sd * 1.8; x, y = r * cos(a), 450 + r * sin(a)
    if sdf(x, y) < 8 or (abs(x) < 130 and y < 60) or ((pl0[:, 0] - x)**2 + (pl0[:, 1] - y)**2 < (pl0[:, 2] + 6)**2).any(): continue
    V_.append((x, y, a + (0 if sd > 0 else pi)))
    if len(V_) == 3000: break
V_ = np.array(V_); V_ = V_[~inb(V_[:, 0], V_[:, 1]) & near_(V_[:, 0], V_[:, 1]) & ~LM.arena_at(V_[:, 0], V_[:, 1], 3)]; scatter('pods', np.c_[V_[:, :2], np.full(len(V_), .02)], VC, 1.0, V_[:, 2], rg.integers(0, 5, len(V_)), C); print('INFO pods', len(V_))
# trees: street trees in rows, woods and single trees in the parks and courtyards
S1, S2 = A.Site(), A.Site(); X = np.concatenate([rg.normal(0, 520, 52000), rg.uniform(-2400, 2400, 48000), rg.uniform(-2100, 2100, 60000)]); Y = np.concatenate([rg.uniform(-560, 1500, 52000), rg.uniform(-700, 1750, 48000), rg.uniform(-2500, -500, 60000)]); rows = []
for kb in range(-3, 30):
    R_ = SR0 + kb * SW
    for sd in (-1, 1): r = R_ + sd * 5.4; a = np.arange(0, 2 * pi, 10.5 / r); a = a[(rg.random(len(a)) > .22) & ((kb < 17) | (450 + r * np.sin(a) < -400))]; rows.append(np.c_[r * np.cos(a), 450 + r * np.sin(a)] + rg.normal(0, .5, (len(a), 2)))
rows = np.concatenate(rows); nr = len(rows); X, Y = np.r_[rows[:, 0], X], np.r_[rows[:, 1], Y]; dd = sdf(X, Y); pl = np.concatenate([np.array(placed), np.c_[B_[:, 0], B_[:, 1], np.full(len(B_), 12.0)]]); clump = np.sin(X * .021 + 2) * np.sin(Y * .019) + .6 * np.sin(X * .05) * np.sin(Y * .043 + 1); pr, ps, tp, _ = plan(X, Y); row = np.arange(len(X)) < nr
free = (dd > 8) & (row | (((clump > -.2) | (tp > .4)) & (np.minimum(pr, ps) > 7.5) & (tp < .86))) & (np.where(row, ps, 99) > 6) & ~((np.abs(X) < 60) & (Y < 60)) & ~((X < -120) & (X > -260) & (Y < -380)) & ~((np.abs(Y + 20) < 7) & (X > 150)) & (Y > -2600)
for i in range(0, len(X), 2000): free[i:i+2000] &= (((X[i:i+2000, None] - pl[None, :, 0])**2 + (Y[i:i+2000, None] - pl[None, :, 1])**2) > (pl[None, :, 2] + np.where(row[i:i+2000, None], .5, 3))**2).all(1)
idx = np.flatnonzero(free); idx = np.r_[idx[idx < nr], rg.permutation(idx[idx >= nr])[:40000]]
hide = (~trees_(X, Y) & (np.hypot(X, Y + 200) > 330)) | inb(X, Y, ('houses', 'square')) | (row & inb(X, Y)) | ((np.abs(Y - ST.BY) < 24) & (X > ST.BX0 - 30) & (X < ST.BX1)) | LM.arena_at(X, Y, 3) | (LM.shore(X) - Y < 48); nt = 0      # trees that no picture shows only cost time
for i in idx:
    x, y = X[i], Y[i]; r = random.random(); q = S1 if hypot(x + 20, y + 230) < 190 else S2
    if row[i]:
        sc = random.uniform(.62, .95)
        if not hide[i]: nt += 1; q.add('tree_green' if int(pr[i] * 0 + hypot(x, y - 450) / SW) % 4 else 'tree_jaca', (x, y, 0), sc)
        continue
    sc = random.choice((random.uniform(.45, .85), random.uniform(.8, 1.25))) * (1 if r < .955 else 2.0)
    if hide[i]: continue
    nt += 1; q.add('tree_green' if r < .56 else 'tree_jaca' if r < .70 else 'tree_olive' if r < .82 else 'cypress' if r < .90 else 'palm' if r < .955 else 'bush_magenta', (x, y, 0), sc)
for sx in (-1, 1):      # avenues along the waterways
    for y in np.arange(70, 1500, 11.0):
        if abs(hypot(0 - sx * 38, y - 450) - L.RCANAL[2]) > 30 and hypot(40, y) > 100: S2.add('tree_jaca' if int(y / 11) % 3 else 'cypress', (sx * 40, y, 0), random.uniform(1.0, 1.35))
for j in (-1, 1):
    for a in np.arange(0, 6.28, .038):
        r = L.RCANAL[2] + j * 27; x, y = r * cos(a), 450 + r * sin(a)
        if abs(x) > 44: S2.add('palm' if j > 0 else 'tree_green', (x, y, 0), random.uniform(1.0, 1.3))
S1.flush(C, PL, 'park_near'); CR.plant(S2, PL, PB, C, 'park'); print('INFO trees', nt)
# white arch bridges over the canals
bm = Mesh()
def arch(p0, p1, h, w, mat=k['wh'], high=True):
    p0, p1 = np.array(p0, float), np.array(p1, float); mid = (p0 + p1) / 2; d = p1 - p0; ln = np.linalg.norm(d); sd = np.array([-d[1], d[0], 0]) / ln; dk = bez(p0, mid + (0, 0, h), p1, n=28); bm.sweep(dk, [(-w, -.7), (w, -.7), (w + .3, .3), (w, .9), (w - .3, .9), (w - .3, 0), (-w + .3, 0), (-w + .3, .9), (-w, .9), (-w - .3, .3)], mat, smooth=False)
    for q in (-1, 1): bm.tube(dk + sd * q * (w + .34) + (0, 0, .2), .09, k['lt'], 4)
    if high:
        for q in (-1, 1): a = bez(p0 + sd * q * w, mid + sd * q * w * 1.6 + (0, 0, ln * .62), p1 + sd * q * w, n=30); bm.tube(a, np.interp(np.linspace(0, 1, 30), [0, .5, 1], [1.1, .6, 1.1]), mat, 10); [bm.tube([a[i], dk[i] + sd * q * w], .05, k['gd'], 3) for i in range(5, 26, 2)]
for y in (150, 330, 560, 760, 1000, 1300): arch((-34, y, 1), (34, y, 1), 11, 4.5, high=y in (330, 760, 1300))
for a in (20, 65, 115, 160, 205, 250, 290, 335): t_ = radians(a); arch((cos(t_) * 240, 450 + sin(t_) * 240, 1), (cos(t_) * 284, 450 + sin(t_) * 284, 1), 9, 4, high=a % 2 == 1)
bm.make('bridges', C)
# glass garden domes and round lakeside pavilions
dm = Mesh(); SD = A.Site()
for x, y, r in ((-128, 173, 18), (-196, 420, 42), (170, 330, 30), (108, 639, 18), (-90, 620, 26), (-420, 160, 46), (330, 560, 38)):      # the first and the fourth stand beside the round canal, inside the free circles of DOMES
    a = np.linspace(0, pi / 2, 12); dm.revolve(np.c_[np.cos(a) * r, np.sin(a) * r * .72], k['cg'], (x, y, 0), 48); [dm.tube(np.c_[x + np.cos(a) * r * cos(j), y + np.cos(a) * r * sin(j), np.sin(a) * r * .72], .28, k['wh'], 5) for j in np.arange(0, 6.28, pi / 9)]; [dm.tube(np.c_[A.ring_xy(r * cos(q) * 1.002, 48) + (x, y), np.full(48, r * .72 * sin(q))], .16, k['wh'], 4, closed=True) for q in (.02, .35, .7, 1.05)]; dm.revolve([(r + .4, 0), (r + .4, 1.4), (r - .4, 1.4)], k['lt'], (x, y, 0), 48)
    [(random.uniform(0, 6.28), random.random(), (random.choice((0, 1, 2)), random.uniform(.9, 1.5)) if i < 8 else 0) for i in range(26)]; rd = random.Random(int(x)); dm.ngon(W2.at(A.ring_xy(r - .5, 40) + (x, y), .16), k['lawn']); dm.revolve([(r * .42, .19), (r * .52, .19)], k['wd'], (x, y, 0), 40); [dm.box((x + cos(q) * r * .72, y + sin(q) * r * .72, .19), (r * .52, 2.0, .06), k['wd'], (0, 0, q)) for q in np.arange(4) * pi / 2 + .4]; dm.ngon(W2.at(A.ring_xy(r * .20, 24) + (x, y), .22), KW['pool'])      # a round walk, paths and a pond under the glass
    for i in range(int(r * 1.5)): q, w = rd.uniform(0, 6.28), rd.choice((rd.uniform(.26, .40), rd.uniform(.55, .86), rd.uniform(.55, .86))) * r; SD.add(rd.choice(('palm', 'palm', 'tree_green', 'tree_orange', 'tree_jaca')) if i % 3 == 0 else rd.choice(('bush', 'bush', 'bush_coral', 'bush_magenta', 'bush_white')), (x + w * cos(q), y + w * sin(q), .15), rd.uniform(.6, 1.05) * (1 if w < r * .75 else .7) if i % 3 == 0 else rd.uniform(.9, 1.8))
dm.make('domes', C); SD.flush(C, PL, 'dome_garden', far=True)
# mountains: measured terrain of Kauai and West Maui (USGS, public domain), turned, scaled and set down round the bay
DEM = {k: np.load(ASSETS / 'dem' / f'{k}.npy').clip(0) for k in ('maui', 'kauai')}
def mountain(cx, cy, w, d, h, src, turn):
    """One massif. The outer edge sinks below the sea, so no straight cut shows. Near ones have finer faces. What lies under the ground is left out, and slopes that no film frame can see are coarse."""
    n = int(np.clip(2 * max(w, d) / ((hypot(cx, cy) - min(w, d)) / 260), 200, 460)) // 4 * 4 + 1
    H = DEM[src]; r0, c0, half = dict(maui=(512, 576, 430), kauai=(640, 900, 600))[src]; u = np.linspace(-1, 1, n); U, W_ = np.meshgrid(u, u, indexing='ij'); a = radians(turn); r = r0 + (U * sin(a) + W_ * cos(a)) * half; c = c0 + (U * cos(a) - W_ * sin(a)) * half
    r = r.clip(0, H.shape[0] - 2); c = c.clip(0, H.shape[1] - 2); i, j = r.astype(int), c.astype(int); fr, fc = r - i, c - j; Z = (H[i, j] * (1 - fr) + H[i + 1, j] * fr) * (1 - fc) + (H[i, j + 1] * (1 - fr) + H[i + 1, j + 1] * fr) * fc
    q = np.sqrt(U**2 + W_**2).clip(0, 1); env = np.cos(q * pi / 2) ** .55; Z = Z * env; Z = Z / Z.max() * (h + 60) - 45
    def blur(A_, k):
        for _ in range(k): A_ = (A_ + np.roll(A_, 1, 0) + np.roll(A_, -1, 0) + np.roll(A_, 1, 1) + np.roll(A_, -1, 1)) / 5
        return A_
    cav = np.clip((blur(Z, 5) - Z) / 9 * .6 + (blur(Z, 40) - Z) / 34 * .6, -1.5, 1.5) * .3333 + .5; P = np.stack([cx + U * w, cy + W_ * d, Z], -1); a, b, c, e = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]; N = np.cross(c - a, e - b); N /= np.linalg.norm(N, axis=-1, keepdims=True); m_ = (a + c) / 2; see = np.zeros(m_.shape[:2], bool)      # cav: 0 on a ridge, 1 in a gully
    for q in CAMP[::40]: v = q - m_; see |= (N * v).sum(-1) > np.linalg.norm(v, axis=-1) * -.08
    K_ = (n - 1) // 4; tile = lambda A_, f: f(A_.reshape(K_, 4, K_, 4), axis=(1, 3)); hi = np.maximum.reduce([a, b, c, e])[..., 2]; wet = tile(hi, np.max) < -3; fine = np.repeat(np.repeat(tile(see & (hi > -3), np.any) & ~wet, 4, 0), 4, 1); I_ = np.arange(n * n).reshape(n, n); q4 = lambda J: np.stack([J[:-1, :-1], J[1:, :-1], J[1:, 1:], J[:-1, 1:]], -1); fc_ = np.concatenate([q4(I_)[fine], q4(I_[::4, ::4])[~fine[::4, ::4] & ~wet]]); use, inv = np.unique(fc_, return_inverse=True); mm.raw(P.reshape(-1, 3)[use], inv.reshape(-1, 4), RK, None, True); CAV.append(cav.ravel()[use])
def rock(t):
    """Grey cliffs with ledges and rain channels, woods in the gullies and up the gentler slopes, grass on the ridges, scree below the walls, a little snow on the highest peaks."""
    P = t.pos(); z = P.xyz()[2]; cav = (t.node('Attribute', out='Fac', props=dict(attribute_name='cav')) - .5) * 3; n = t.noise(P, .004, 5, .66); f = t.noise(P, .028, 5, .7); g = t.noise(P.vmul((1, 1, 3.2)), .011, 5, .72); ch = t.noise(P.vmul((1, 1, .16)), .021, 4, .7); w = t.noise(P, .085, 3, .62); up = t.nor().xyz()[2]
    stone_ = t.mix(g.step(.34, .64), (.070, .064, .060), (.255, .228, .190)); stone_ = stone_.scale(((ch - .5) * 1.7 + 1) * (f.step(.30, .52) * .45 + .55)); stone_ = t.mix(cav.step(.1, 1.0) * .6, stone_, (.045, .045, .042)); wood_ = t.mix(w.step(.34, .68), (.008, .022, .008), (.048, .095, .024)); grass_ = t.mix(n, (.072, .118, .032), (.160, .180, .062)).scale(f * .5 + .75)
    green = t.mix((n + (f - .5) * .50 - cav * .22).step(.47, .58), wood_, grass_); k = (up + (n - .5) * .35 + (f - .5) * .25 + cav * .10).step(.44, .60) * (z + (n - .5) * 900).step(1750, 1200); scree = (up - .74).abs().step(.0, .10, 1, 0) * (f > .52) * .35; c = t.mix(k, stone_, green); c = t.mix(scree * (1 - k * .6), c, (.25, .228, .195)); c = t.mix((z + (n - .5) * 700 + cav * 120).step(1700, 1980) * up.step(.42, .62), c, (.76, .80, .86))
    return t.pbr(c.scale(cav.max(0) * -.30 + 1), .92, normal=t.bump(f * .5 + g * .7 + n * .4 + w * .12, 46, .8), spec=.2)
RK = material('Rock', rock); mm = Mesh(); CAV = []
for a in ((-7600, 6200, 4300, 3200, 1500, 'maui', 20), (-10500, 9800, 5200, 4200, 2300, 'kauai', 100), (7800, 7600, 4600, 3300, 1700, 'maui', 150), (11500, 11800, 6000, 5000, 2600, 'kauai', 0), (2600, 15500, 6200, 3000, 1900, 'maui', 265), (-3600, 16500, 6000, 3000, 2100, 'kauai', 200), (-5200, 1500, 2300, 2300, 620, 'kauai', 300), (5400, 1800, 2400, 2500, 700, 'maui', 80), (-5200, -5600, 3900, 3000, 1350, 'maui', 60), (4300, -6900, 4300, 3100, 1500, 'kauai', 140), (-300, -10500, 6200, 3000, 1900, 'maui', 200), (9500, -3500, 4300, 3600, 1500, 'kauai', 30)): mountain(*a)
o = mm.make('mountains', C); LAND.build(C, k, LOW)
if hasattr(o.data, 'attributes'): o.data.attributes.new('cav', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(CAV).astype(np.float32))
# far ring cities. Each has its own light-up time.
random.seed(5)      # their details do not depend on the plan of the city any more
CROWN = material('FarCrown', lambda t: t.pbr(t.mix(t.noise(t.pos(), .05, 5, .7), (.012, .035, .008), (.110, .175, .035)), .9, normal=t.bump(t.noise(t.pos(), .16, 5, .7), 8, 1.0), spec=.2))
import farring
def fardeck(R, sc):
    """Hull of a far ring: bays between ribs, a band of windows along the side, service strips underneath and weather streaks."""
    def b(t):
        x, y, z = t.ob().xyz(); s_ = x._m('ARCTAN2', y) * R; rad = t.vec(x, y, 0).length() - R; zz = z / (sc * 1.25); bay = (s_ / 16).floor(); fx = (s_ / 16).frac(); r1 = t.white(t.vec(bay, 1, 2)); rib = (fx < .10); side = (zz > -4.4) * (zz < -.6); win = side * ((s_ / 4).frac() > .14) * (((zz + 4.4) / 1.27).frac() > .22)
        n = t.noise(t.vec(s_ * .05, rad * .05, z * .02), 1.0, 5, .65); pan = t.white(t.vec((s_ / 5.33).floor(), (rad / 7).floor(), 4)); under = (zz < -5); strip = under * (((rad / (sc * 1.25)).abs() - 9).abs() < 1.6); base = t.mix(pan * .6 + n * .4, (.70, .665, .60), (.44, .425, .40)); base = t.mix(under * .50, base, (.25, .25, .255)); base = t.mix(rib * .65, base, (.20, .20, .205)); base = t.mix(strip * .75, base, (.10, .11, .12))
        hull = t.pbr(base, .55, normal=t.bump(rib * 1.0 + pan * .2, 1.2, .8)); glass = t.mixs(.45, t.pbr((.035, .05, .065), .1), t.node('BsdfGlossy', Color=(.72, .86, .96), Roughness=.03)); lamp = t.emit((1, .74, .42), (r1 > .45) * t.wave() * .9 + .02)
        return t.mixs(win, hull, t.add(glass, lamp))
    return b
for i, (x, y, z, r, tx, ty, t1) in enumerate(L.FAR_RINGS):
    core.WAVE_AT = t1; W = k['wh']; g1 = M.curtain(f'FarFac{i}', bay=4.5, fh=7.6, span=1.7, rooms=2, mull=.30, refl=.42, tint=(.62, .80, .94), frame=(.62, .61, .58), fmet=.2, lit=.30, vary=0); gl = M.glow(f'FarGlow{i}', (1, .70, .34), 17, .02); fl = material(f'FarBeam{i}', lambda t: (t.emit((1, .74, .38), (lambda q: (q > 0) * ((q * -1.7).exp() * 4 + 1.1))(t.time() - t1)), (1 - t.ob().xyz()[2] / 2600).max(0) * (t.nor().dot(t.inc()).abs() ** 2.6) * .46 * (t.time() > t1), None), fog=False)
    m = Mesh(); sc = r / 450; FD = material(f'FarDeck{i}', fardeck(r, sc)); sec = np.array([(29, 1), (27.5, -4.5), (14, -9), (0, -12), (-14, -9), (-27.5, -4.5), (-29, 1), (-28, 7), (28, 7)]) * sc * 1.25; ns = 360; a = np.linspace(0, 2 * pi, ns, endpoint=False); ca, sa = np.cos(a), np.sin(a); p = np.stack([ca * r, sa * r, 0 * a], 1); rd = np.stack([ca, sa, 0 * a], 1); P = np.stack([np.outer(ca, r + sec[:, 0]), np.outer(sa, r + sec[:, 0]), np.tile(sec[:, 1], (ns, 1))], -1)
    m.grid(P[:, :7], FD, cu=True, flip=True, smooth=False); m.grid(P[:, [8, 7]], k['lawn'], cu=True); m.tube(p + (0, 0, 1 * sc) + rd * 37 * sc, 1.5 * sc, gl, 5, closed=True); m.tube(p + rd * -37 * sc, 1.5 * sc, gl, 5, closed=True)
    # a slim promenade inside the ring, held by struts, and masts with cables above the deck
    ri = r - 78 * sc; m.sweep(np.stack([ca * ri, sa * ri, 0 * a - 2 * sc], 1), np.array([(-7, 0), (7, 0), (5, -3), (-5, -3)]) * sc, FD, closed=True, smooth=False)
    for j in range(36):
        q = j * 2 * pi / 36 + .04; d_ = np.array([cos(q), sin(q), 0]); m.tube([d_ * (r - 34 * sc) - (0, 0, 5 * sc), d_ * (ri + 6 * sc) - (0, 0, 3 * sc)], 1.1 * sc, W, 6)
        if j % 3 == 0: top = d_ * (r + 4 * sc) + (0, 0, 46 * sc); m.tube([d_ * (r + 20 * sc) + (0, 0, 8 * sc), top], [1.5 * sc, .5 * sc], W, 6); [m.tube([top, np.array([cos(q + e) * (r - 24 * sc), sin(q + e) * (r - 24 * sc), 9 * sc])], .28 * sc, W, 3) for e in (-.16, -.08, 0, .08, .16)]
    def spindle(prof, c, n, nf, rf):      # a glass body with white blades that run along it
        pr = np.asarray(prof, float); m.revolve(pr, g1, c, n)
        for e in range(nf): h_ = e * 2 * pi / nf + c[0]; tw = np.linspace(0, .5, len(pr)); m.tube(np.stack([c[0] + np.cos(h_ + tw) * pr[:, 0] * 1.04, c[1] + np.sin(h_ + tw) * pr[:, 0] * 1.04, c[2] + pr[:, 1]], 1), rf, W, 5)
    for j in range(23):
        q = j * 2 * pi / 23 + random.uniform(-.10, .10); h = random.choice((40, 60, 90, 130, 170)) * sc; w = random.uniform(8, 13) * sc; u_ = np.linspace(0, 1, 9); spindle(np.c_[w * (np.sin((u_ * .72 + .10) * pi) ** .9), -h * (1 - u_) - 5 * sc], (cos(q) * r, sin(q) * r, 0), 14, 4, w * .075); m.ball((cos(q) * r, sin(q) * r, -h - 5 * sc), w * .22, gl, 8)
        for f in (.30, .62): e = float(np.sin(((1 - f) * .72 + .10) * pi) ** .9); m.revolve([(w * .8 * e, -h * f - 6 * sc), (w * e * 1.12, -h * f - 4.5 * sc), (w * e * 1.14, -h * f - 1 * sc), (w * e * .8, -h * f)], CROWN, (cos(q) * r, sin(q) * r, 0), 12)
    for j in range(1100): q, e = random.uniform(0, 6.28), random.uniform(-26, 26) * sc * 1.25; b_ = random.uniform(2.4, 6.2) * sc * (1.3 if j % 9 == 0 else 1); m.ball((cos(q) * (r + e), sin(q) * (r + e), 7 * sc * 1.25 + b_ * .55), b_, CROWN, 6)
    green = farring.dress(m, i, r, sc, k, FD, g1, CROWN)
    o = m.make(f'far_ring{i}', C, (x, y, z)); o.rotation_euler = (radians(tx), radians(ty), i); farring.plant(C, i, o, green, CROWN); m = Mesh(); hh = z - 12
    u_ = np.linspace(0, 1, 12); spindle(np.c_[60 * sc * (1 - u_) ** 1.35 + 3, z * .8 * u_], (0, 0, 0), 28, 8, 1.6 * sc); u_ = np.linspace(0, 1, 14); spindle(np.c_[30 * sc * np.sin((u_ * .86 + .05) * pi) ** 1.2, z * (.8 + .7 * u_)], (0, 0, 0), 28, 8, 1.3 * sc); m.make(f'far_joint{i}', C, (x, y, 0)); b = Mesh(); b.revolve([(30 * sc, 0), (16 * sc, 2600)], fl, n=28); b.make(f'beam{i}', C, (x, y, z * .8))
    IR = 980 * sc; shore = lambda q: IR * (1 + .12 * np.sin(q * 3 + i) + .06 * np.sin(q * 7))
    for j in range(120):
        q, w = random.uniform(0, 6.28), sqrt(random.random()) * 860 * sc + 40 * sc; u, v = x + w * cos(q), y + w * sin(q); inst(far[random.choice((0, 1, 2, 4, 8, 9, 10, 11, 12, 13, 14, 16, 17, 20, 21))], (u, v, 0), random.uniform(0, 6), random.uniform(.8, 1.7) * (1.15 - .45 * w / IR), BC)
    def park_(t):
        """Island ground: beaches of changing width with a wet edge, woods, meadows with flowers, paths and squares."""
        P = t.ob(); u, v, _ = P.xyz(); q = v._m('ARCTAN2', u); bd = ((q * 3 + i).sin() * .12 + (q * 7).sin() * .06 + 1) * IR - t.vec(u, v, 0).length(); n = t.noise(P, .006, 6, .65); f = t.noise(P, .06, 5, .7); sq = t.noise(P, .011, 2).step(.60, .64)
        w = P.vadd(t.noise(P, .0055, 3, out=1).scale(120)); g = t.voro(w, .0052, 'DISTANCE_TO_EDGE'); h = t.voro(w, .017, 'DISTANCE_TO_EDGE'); fl = t.noise(P, .021, 3, .6).step(.60, .68) * n.step(.5, .56); b_ = bd + (n - .5) * 90 + (f - .5) * 26
        c = t.mix(n.step(.42, .54), (.018, .046, .011), (.105, .165, .040)).scale(f * .9 + .5); c = t.mix(fl * .50, c, t.mix(t.noise(P, .009, 2).step(.45, .55), (.34, .13, .30), (.55, .28, .08))); c = t.mix(sq * .8, c, t.vec(.46, .43, .38).scale(f * .4 + .75)); c = t.mix((h < .030) * n.step(.50, .56) * .8, c, (.44, .40, .33)); c = t.mix((g < .026).max(((bd - 47).abs() < 4.5) * 1.0), c, (.50, .46, .39))
        c = t.mix(b_.step(16, 30, 1, 0), c, t.mix(f.step(.35, .65), (.52, .42, .28), (.70, .60, .44))); c = t.mix(bd.step(3, 9, 1, 0) * .6, c, (.27, .22, .15)); return t.pbr(c, .9, normal=t.bump(f + n, 4, .8), spec=.2)
    isl = Mesh(); q = np.linspace(0, 2 * pi, 180, endpoint=False); rr = shore(q); isl.slab(np.stack([np.cos(q) * rr, np.sin(q) * rr], 1), -4, 2.5, k['st'], material(f'Island{i}', park_)); farring.marinas(isl, shore, i, k) if i < 3 else None
    for j in range(2600):      # woods along the shore and between the towers
        q = random.uniform(0, 6.28); w = shore(q) * sqrt(random.random()) - 45; u, v = w * cos(q), w * sin(q)
        if sin(u * .012 + i) * sin(v * .014) + .7 * sin(u * .027 + v * .021) < (-.35 if w > IR * .72 else .15): continue
        b_ = random.uniform(5, 12); isl.ball((u, v, 2.5 + b_ * .45), b_, CROWN, 6, .85)
    isl.make(f'isle{i}', C, (x, y, 0))
core.WAVE_AT = None
[setattr(o.cycles, 'use_motion_blur', False) for o in D.objects if hasattr(o, 'cycles') and not o.library]      # nothing here moves a whole pixel while the shutter is open. The renderer would follow the movement of every copy otherwise. The blur of the moving camera stays
save('city')
