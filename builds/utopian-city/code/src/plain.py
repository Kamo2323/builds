"""The land between the city and the mountains, east of the bay: suburbs that thin out, fields with hedges, woods, a river, villages and slow wind turbines on low hills.
It fills the gap that the flight over the city looks into. Far away and low, so it is made of simple shapes, placed many times."""
from core import *
import mats as M, arch as A
A0, A1, RIN, ROUT = radians(-102), radians(34), 2420.0, 12500.0      # the piece of land: angles round the lake and distances from it
RIVER = cat([(11000, -2300, 0), (9000, -700, 0), (7300, -1100, 0), (5900, -300, 0), (4900, -760, 0), (4000, -120, 0), (3380, 560, 0), (3520, 1200, 0), (3340, 2100, 0)], 170)[:, :2]
FC, FS, FU, FV = cos(radians(17)), sin(radians(17)), 310.0, 190.0      # the fields: turned by 17 degrees, 310 by 190 m
def lattice(x, y, seed):
    """Smooth random hills between 0 and 1, one per unit."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = smooth(x - i), smooth(y - j); h = lambda a, b: ((np.sin((a * 127.1 + b * 311.7 + seed * 74.7) % 6283.0) * 43758.5453) % 1); return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def fbm(x, y, s, n, seed): x, y = np.asarray(x, float) / s, np.asarray(y, float) / s; return sum(lattice(x * 2**i + i * 17.3, y * 2**i - i * 9.1, seed + i) * .5**(i + 1) for i in range(n)) / (1 - .5**n)
def river(x, y):
    """Metres to the middle of the river."""
    x, y = np.asarray(x, float), np.asarray(y, float); d = np.full(x.shape, 1e9)
    for a, b in RIVER: d = np.minimum(d, (x - a)**2 + (y - b)**2)
    return np.sqrt(d)
def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); R = np.hypot(x, y - 450); h = smooth((R - 2700) / 2400) * (6 + 78 * np.clip(fbm(x, y, 950, 4, 3) - .28, 0, 1)) + smooth((R - 5200) / 4200) * 210 * np.clip(fbm(x, y, 2300, 5, 8) - .30, 0, 1); return np.maximum(h * (smooth((river(x, y) - 70) / 520) * .985 + .015) * smooth((1500 - y) / 500), .7) - smooth((y - 1480) / 90) * 6
def wood(x, y): return smooth((fbm(x, y, 760, 4, 21) - .53) / .05) * (np.asarray(y) < 1430)
def town(x, y):
    """How built up the land is: the edge of the city, and villages."""
    x, y = np.asarray(x, float), np.asarray(y, float); R = np.hypot(x, y - 450); return np.maximum(smooth((3500 - R) / 1000) * (fbm(x, y, 420, 3, 5) * 1.3 - .1).clip(0, 1), sum(np.exp(-((x - a)**2 + (y - b)**2) / (2 * c * c)) for a, b, c in VILLAGES).clip(0, 1))
VILLAGES = ((4100, -620, 210), (4550, 420, 190), (5350, -900, 230), (3750, 980, 170), (6300, 260, 240), (3500, -1500, 220), (4300, -2500, 230), (3300, -3000, 200), (5600, -2000, 230), (2900, -2300, 210), (7600, -300, 260))
def skin():
    """Fields in their own colours, darker borders, gardens and roofs where people live. The mesh brings how much wood (u) and how built up (v) a place is."""
    def b(t):
        P = t.pos(); x, y, _ = P.xyz(); w, tw, _ = t.uv().xyz(); a, c = (x * FC + y * FS) / FU, (y * FC - x * FS) / FV; row = c.floor(); a = a + t.white(t.vec(row, 5, 2)) * .5; id_ = t.vec(a.floor(), row, 7); q = t.white(id_, 1).xyz(); n = t.noise(P, .004, 4, .6); f = t.noise(P, .03, 4, .7)
        e = (((a.frac() - .5).abs() * -1 + .5) * FU).min(((c.frac() - .5).abs() * -1 + .5) * FV); col = M.pick(t, q[0], ((.115, .190, .040), (.080, .150, .035), (.400, .310, .105), (.170, .230, .055), (.300, .270, .090), (.060, .120, .030), (.200, .150, .085), (.130, .210, .050), (.330, .330, .100))).scale((q[1] - .5) * .5 + 1).scale((n - .5) * .7 + 1).scale((f - .5) * .4 + 1)
        road_ = (((c.frac() - .5).abs() * -1 + .5) * FV < 4.5) * ((row / 4).frac() < .2); col = t.mix((e < 9) * .85, col, (.030, .062, .018)); col = t.mix(road_ * .8, col, (.40, .38, .34)); r = t.white(t.vec((x / 23).floor(), (y / 19).floor(), 3), 1).xyz(); lot = (r[0] < tw * .62); col = t.mix(tw * .8, col, t.vec(.055, .105, .030).scale(f * .8 + .6)); col = t.mix(lot * (tw > .10), col, M.pick(t, r[1], ((.60, .58, .54), (.46, .22, .13), (.66, .64, .60), (.36, .35, .33), (.52, .30, .19), (.60, .58, .54)))); return t.pbr(t.mix(w, col, (.022, .048, .014)), .95, spec=.15)
    return material('Farmland', b)
def build(C, k, LOW):
    r = np.random.default_rng(4); rn = random.Random(4); m = Mesh(); nr, na = 96, 170; R = RIN * (ROUT / RIN) ** np.linspace(0, 1, nr); a = np.linspace(A0, A1, na); X, Y = np.outer(R, np.cos(a)), 450 + np.outer(R, np.sin(a)); m.grid(np.stack([X, Y, height(X, Y)], -1), skin(), uv=np.stack([wood(X, Y), town(X, Y)], -1), flip=False); o = m.make('farmland', C)
    # the river
    t = np.gradient(RIVER, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; w = np.interp(np.arange(len(RIVER)), [0, 60, 130, 169], [30, 46, 70, 150])[:, None] * (1 + .18 * np.sin(np.arange(len(RIVER)) * .7))[:, None]; m = Mesh(); W_ = material('RiverFar', lambda t: t.mixs(.72, t.node('BsdfDiffuse', Color=(.030, .115, .125)), t.node('BsdfGlossy', Color=(.95, .98, 1), Roughness=.09, Normal=t.bump(t.noise(t.pos().vmul((1, 1, 0)), .05, 3), 1.2, .25)))); m.grid(np.stack([np.c_[RIVER + n * w, np.full(len(w), 1.9)], np.c_[RIVER - n * w, np.full(len(w), 1.9)]], 1), W_, flip=True, smooth=False); m.make('river', C)
    # woods, hedges and garden trees: lumps of crowns
    G_ = material('FarWood', lambda t: t.pbr(t.mix(t.noise(t.pos(), .030, 4, .7).step(.30, .72), (.014, .040, .010), (.105, .165, .034)).scale(t.rand() * .5 + .75), .9, normal=t.bump(t.noise(t.pos(), .17, 4, .7), 6, .9), spec=.15)); GR = D.collections.new('groves')
    for i in range(6):
        c = hidden(f'grove{i}'); m = Mesh(); hedge = i > 3
        for j in range(16 if hedge else 26): b = rn.uniform(3.6, 6.4) if hedge else rn.uniform(6.5, 11); x, y = (-60 + j * 8 + rn.uniform(-2, 2), rn.uniform(-2, 2)) if hedge else (rn.gauss(0, 24), rn.gauss(0, 15)); m.ball((x, y, b * .85), b, G_, 6 if hedge else 7, 1.05)
        m.make('grove', c); GR.children.link(c)
    p = []; N_ = 26000; th = r.uniform(A0, A1, N_); q = np.sqrt(r.uniform((RIN + 60)**2, 7600**2, N_)); x, y = q * np.cos(th), 450 + q * np.sin(th); wd, tn, rv = wood(x, y), town(x, y), river(x, y); ok = (rv > 130) & (y < 1440) & ((wd > .6) & (r.random(N_) < .30) | (tn > .15) & (r.random(N_) < .10) | (r.random(N_) < .012)); s = np.where(wd > .6, r.uniform(.9, 1.35, N_), r.uniform(.35, .75, N_)); p.append(np.c_[x, y, s, r.uniform(0, 2 * pi, N_), r.integers(0, 4, N_)][ok])
    bank = RIVER[::2]; p.append(np.concatenate([np.c_[bank + (n * (w + 34))[::2] * sg + r.normal(0, 12, (len(bank), 2)), r.uniform(.4, .8, len(bank)), np.arctan2(t[::2, 1], t[::2, 0]), r.integers(4, 6, len(bank))] for sg in (-1, 1)])); I, J = np.meshgrid(np.arange(-40, 60), np.arange(-60, 40), indexing='ij')
    for along in (0, 1):      # hedges on the borders of the fields
        for f in (.2, .6): u, v = (I + (f if not along else 0)).ravel() * FU, (J + (f if along else 0)).ravel() * FV; x, y = u * FC - v * FS, u * FS + v * FC; ro = np.hypot(x, y - 450); an = np.arctan2(y - 450, x); ok = (ro > RIN + 300) & (ro < 6800) & (an > A0) & (an < A1) & (y < 1400) & (river(x, y) > 150) & (wood(x, y) < .3) & (town(x, y) < .3) & (r.random(len(x)) < .34); p.append(np.c_[x, y, r.uniform(.8, 1.05, len(x)), np.full(len(x), radians(17) + along * pi / 2), r.integers(4, 6, len(x))][ok])
    p = np.concatenate(p); scatter('groves', np.c_[p[:, :2], height(p[:, 0], p[:, 1]) - .6], GR, p[:, 2], p[:, 3], p[:, 4].astype(int), C)
    # houses: rows that thin out behind the last blocks, and villages
    h = []; SW, S0, _ = L.STREETS
    for kb in range(28, 46):
        Rk = S0 + kb * SW
        for sg in (-1, 1): b = np.arange(A0, A1, 41 / Rk) + r.uniform(-.004, .004); x, y = (Rk + sg * 17) * np.cos(b), 450 + (Rk + sg * 17) * np.sin(b); ok = (r.random(len(b)) < town(x, y) * 1.15 - .12) & (y < 1400) & (river(x, y) > 140) & (np.hypot(x, y - 450) > 2300); h.append(np.c_[x, y, b + pi / 2 + (pi if sg > 0 else 0), r.uniform(.85, 1.1, len(b))][ok])
    for a_, b_, c_ in VILLAGES: z = r.normal(0, c_ * .55, (46, 2)); z = np.round(z / (44, 36)) * (44, 36) + r.normal(0, 3, z.shape); z = z[np.unique(np.round(z / 22), axis=0, return_index=True)[1]]; an = rn.random() * 3; h.append(np.c_[a_ + z[:, 0] * cos(an) - z[:, 1] * sin(an), b_ + z[:, 0] * sin(an) + z[:, 1] * cos(an), an + r.integers(0, 4, len(z)) * pi / 2, r.uniform(.55, .85, len(z))])
    h = np.concatenate(h); h = h[river(h[:, 0], h[:, 1]) > 130]; scatter('suburbs', np.c_[h[:, :2], height(h[:, 0], h[:, 1]) - .3], LOW, h[:, 3], h[:, 2], r.integers(0, len(LOW.children), len(h)), C)
    # wind turbines on the hills, 170 m to the tip, turning slowly
    wh = M.plain('TurbineWhite', 'f1f1ee', .4); TB = []
    for i in range(3):
        c = hidden(f'turbine{i}'); m = Mesh(); m.revolve([(3.3, -6), (3.0, 20), (1.9, 118)], wh, n=9); m.box((0, 2.5, 119.5), (4.6, 13, 4.8), wh, bevel=.8); m.make('mast', c); m = Mesh(); m.revolve([(.1, -4.2), (1.8, -3.0), (2.5, 0), (2.4, 2)], wh, n=9, rot=(-pi / 2, 0, 0))
        for j in range(3): q = j * 2 * pi / 3; d, e = np.array([cos(q), 0, sin(q)]), np.array([-sin(q), 0, cos(q)]); st = [(1.5, 2.2, 1.1), (9, 3.1, .9), (30, 2.1, .6), (56, .8, .25)]; m.grid(np.array([[d * s_ + e * w_ * .7 - (0, h_, 0), d * s_ - e * w_, d * s_ + e * w_ * .7 + (0, h_, 0)] for s_, w_, h_ in st]), wh, cv=True)
        o = m.make('rotor', c, (0, -5.6, 119.5)); TB.append(c)
        if hasattr(o, 'driver_add'): f = o.driver_add('rotation_euler', 1); f.driver.expression = f'frame*0.047+{i * .7:.2f}'
    T_ = []
    for i, (yw, d) in enumerate(((86.5, 5200), (88.6, 4700), (90.4, 5700), (92.2, 5000), (94.4, 5900), (96.0, 4600), (98.6, 5400), (100.4, 6300), (103.0, 5000), (105.6, 5700), (109.0, 5200), (112.4, 6200), (118.5, 5300), (124.0, 6000))): x, y = -200 + d * sin(radians(yw)), 250 + d * cos(radians(yw)); T_.append((x, y)); inst(TB[i % 3], (x, y, float(height(x, y))), radians(75 + (i * 37) % 25), 1.12, C)
    print('INFO farmland', len(p), 'groves', len(h), 'houses', len(T_), 'turbines', 'height', round(float(height(X, Y).max())))
