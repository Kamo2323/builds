"""Everything that moves through the city: train and viaduct, boats with wakes, aircraft, birds, the glass lift, swimmers and crowds."""
from core import *
import mats as M, arch as A, look
s = fresh(); random.seed(77); PE = lib('people'); VE = lib('vehicles'); k = A.mset(); C = coll('traffic'); W, ST, LT, GD = k['wh'], k['st'], k['lt'], k['gd']; Z = L.BANK_Z; CAM = np.load(WORK / 'cam.npy'); cam = lambda t: CAM[int(np.clip(t * 120, 0, len(CAM) - 1))]
rot_of = lambda d: -atan2(d[0], d[1]); VR = random.Random(2077)
PAINT = dict(coral=(.80, .19, .11), teal=(.03, .33, .36), gold=(.90, .50, .06), blue=(.05, .17, .52), plum=(.36, .07, .28), leaf=(.15, .37, .10), navy=(.035, .065, .16), sand=(.80, .66, .42), red=(.62, .035, .03), sky=(.22, .52, .72)); HULLS = ('coral', 'teal', 'gold', 'blue', 'red', 'navy', 'leaf', 'sky')
def tint(o, c=None, of=('coral', 'teal', 'gold', 'blue', 'plum')): o['tone'] = [float(x) for x in PAINT[c or VR.choice(of)]]; return o
DYE = []      # colours for the next boats. When it is empty a colour is drawn
def mover(col, t, P, scale=1.0, bank=0.0, extra=None):
    """Move a model along positions P at times t, nose first, leaning into turns."""
    t, P = np.asarray(t, float), np.asarray(P, float); v = np.gradient(P, t, axis=0); yaw = np.unwrap(-np.arctan2(v[:, 0], v[:, 1])); pit = np.arctan2(v[:, 2], np.hypot(v[:, 0], v[:, 1])); rl = np.clip(-np.gradient(yaw, t) * bank, -.7, .7)
    ship = col.name[:4] in ('boat', 'ferr')
    if ship: rl = rl + radians(1.7 if 'open' in col.name else .5 if col.name[0] == 'f' else 1.1) * (.7 * np.sin(t * 1.9 + P[0, 1]) + .3 * np.sin(t * 3.1 + 2 * P[0, 0]))      # a hull on water never lies quite still
    o = inst(col, tuple(P[0]), 0, scale, C); ship and tint(o, DYE.pop() if DYE else None, HULLS); o.rotation_mode = 'YXZ' if False else 'XYZ'; e = []
    for a, b, c in zip(pit, rl, yaw): e.append((Matrix.Rotation(c, 3, 'Z') @ Matrix.Rotation(a, 3, 'X') @ Matrix.Rotation(b, 3, 'Y')).to_euler('XYZ', Euler(e[-1]) if e else Euler((0, 0, c))))
    look.curves(o, 'location', t * L.FPS, P); look.curves(o, 'rotation_euler', t * L.FPS, np.array([tuple(q) for q in e]))
    for fc in o.animation_data.action.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves: fc.extrapolation = 'LINEAR' if fc.data_path == 'location' else 'CONSTANT'      # before its first and after its last point it keeps flying straight on, so nothing hangs in the air
    return o
# viaduct: along the east bank, then a wide curve round the basin and out to the east
RA, TZ = 110.0, 13.6; l1, l2 = 630.0, RA * pi / 2
def track(q):
    if q < l1: return np.array([47.0, -760 + q, TZ]), 0.0
    if q < l1 + l2: a = (q - l1) / RA; return np.array([47 + RA - RA * cos(a), -130 + RA * sin(a), TZ]), a
    return np.array([47 + RA + q - l1 - l2, -130 + RA, TZ]), pi / 2
qq = np.r_[np.arange(0, l1, 15), np.arange(l1, l1 + l2, 4), np.arange(l1 + l2, 2300, 25)]; tp = np.array([track(q)[0] for q in qq]); m = Mesh(); sec = [(-2.3, 0), (-2.3, .45), (-2.05, .45), (-2.05, .02), (2.05, .02), (2.05, .45), (2.3, .45), (2.3, 0), (2.0, -.55), (.9, -1.5), (-.9, -1.5), (-2.0, -.55)]
m.sweep(tp - (0, 0, .25), sec[::-1], W, smooth=False)
nr = np.array([(cos(track(q)[1]), -sin(track(q)[1]), 0) for q in qq]); DK, SL, GR = M.plain('RailDark', '1d2023', .55), M.plain('RailSteel', 'aeb2b4', .32), M.plain('RailGrey', '7f8385', .6); BD = M.plain('RailBed', 'bbae99', .85)
for sg in (-1, 1): m.tube(tp + nr * sg * 2.33 + (0, 0, -.08), .05, LT, 5); m.tube(tp + nr * sg * .75 + (0, 0, -.17), .07, k['gd'], 5)
def along(q0, q1, st): return np.arange(q0, q1, st)
for sg in (-1, 1):       # under the wings of the beam: cable tray and pipes. On top: hand rails of the service path
    for off, z_, r_, mt in ((1.62, -1.12, .11, GR), (1.40, -1.33, .065, SL), (2.38, 1.02, .024, SL), (2.38, .62, .013, SL)): m.tube(tp + nr * sg * off + (0, 0, z_ - .25), r_, mt, 5)
    for q in along(1, 1500, 2.4): p, a = track(q); n = np.array([cos(a), -sin(a), 0]); m.box(p + n * sg * 2.38 + (0, 0, .42), (.035, .035, .74), SL, (0, 0, -a))
for x0, x1, mt in ((-1.98, -1.0, k['lawn']), (-.98, .98, BD), (1.0, 1.98, k['lawn'])): m.grid(np.stack([tp + nr * x0 + (0, 0, -.205), tp + nr * x1 + (0, 0, -.205)], 1), mt, flip=True)      # green track, as on tram lines
jo = np.array(sec)
for i, q in enumerate(along(8, 2200, 34.0)):
    p, a = track(q); n = np.array([cos(a), -sin(a), 0]); f_ = np.array([sin(a), cos(a), 0]); base = p * (1, 1, 0) + (0, 0, -.5); m.tube(np.array([base + (0, 0, z) for z in (0, 3, 6, 8.2)]), [1.15, .85, .72, .78], W, 16)
    for sg in (-1, 1): m.tube(bez(base + (0, 0, 7.6), base + (0, 0, 10.4) + n * sg * .3, p + n * sg * 1.9 + (0, 0, -.98), n=12), np.linspace(.62, .30, 12), W, 12); m.box(p + n * sg * 1.62 + (0, 0, -.98), (.62, .80, .20), DK, (0, 0, -a)); m.box(p + n * sg * 1.62 + (0, 0, -1.12), (.80, 1.0, .08), SL, (0, 0, -a))
    ring_ = lambda o, e: p + n[None] * (jo[:, :1] * (1 + o)) + np.array([0, 0, 1.0])[None] * (jo[:, 1:] * (1 + o) - .25) + f_ * e; m.grid(np.stack([ring_(.006, -.045), ring_(.006, .045)], 1), DK, cu=True, smooth=False)      # expansion joint over every pier
    m.tube([p - n * .95 + (0, 0, -1.75), base - n * .80 + (0, 0, 8.3), base - n * .92 + (0, 0, 6.0), base - n * 1.05 + (0, 0, 3.0), base - n * 1.32 + (0, 0, .5)], .075, SL, 6)       # rain pipe
    m.tube([base + (0, 0, 7.55), base + (0, 0, 7.75)], .80, GR, 16); m.box(base + n * 1.02 + (0, 0, 2.0), (.10, .62, .95), GR, (0, 0, -a)); m.tube([p + n * 2.36 + (0, 0, -.2), p + n * 2.36 + (0, 0, 3.4)], .06, SL, 6); m.box(p + n * 2.18 + (0, 0, 3.38), (.55, .16, .07), DK, (0, 0, -a))
m.make('viaduct', C); PL = lib('plants'); GS = A.Site()
for _ in range(1144): VR.random() < .84 and (VR.random(), VR.uniform(0, 1), VR.uniform(0, 1)); VR.random() < .50 and (VR.choice('abcd'), VR.uniform(0, 1), VR.uniform(0, 1))      # these draws keep the colours and places of everything below
gr = random.Random(31)
for q in along(8, 1500, 34.0):       # hanging gardens at the heads of the piers: a closed green base, flowers in groups on top of it, bushes along the edge
    fa = '' if np.linalg.norm(CAM[:, :3] - track(q)[0], axis=1).min() < 150 else '_far'
    for sg in (-1, 1):
        fl = gr.random() < .46
        for dq in np.arange(-5.6, 5.7, .70):
            p, a = track(max(q + dq + gr.uniform(-.15, .15), 0)); n = np.array([cos(a), -sin(a), 0]); r_ = atan2(n[1] * sg, n[0] * sg) - pi / 2; w = 1.24 - .105 * abs(dq); fl = fl if gr.random() < .66 else not fl
            if gr.random() < .90: GS.add('vine' + fa, tuple(p + n * sg * 2.50 + (0, 0, gr.uniform(-.05, .10))), gr.uniform(.48, .92) * w, r_)
            if fl: GS.add('vine_flower' + fa, tuple(p + n * sg * 2.58 + (0, 0, gr.uniform(-.05, .12))), gr.uniform(.34, .84) * w, r_)
            if gr.random() < .66: GS.add(gr.choice(('bush', 'bush_coral', 'bush_magenta', 'bush_purple') if fl else ('bush', 'bush', 'bush_white', 'bush_gold')) + fa, tuple(p + n * sg * 2.54 + (0, 0, -.05)), gr.uniform(.34, .58) * w**.5, gr.uniform(0, 6.28))
GS.flush(C, PL, 'viaduct')
def train(s0, v, t0, t1, cars=5, c='coral'):
    t = np.arange(t0, t1, 1 / 30)
    for i in range(cars):
        off = i * 17.0; pts = [track(s0 + v * q - off) for q in t]; P = np.array([p for p, _ in pts]); a = np.array([-b for _, b in pts])
        if i == cars - 1: a = a + pi
        o = tint(inst(VE['train_head' if i in (0, cars - 1) else 'train_car'], tuple(P[0]), 0, 1, C), c); look.curves(o, 'location', t * 30, P); look.curves(o, 'rotation_euler', t * 30, np.stack([0 * a, 0 * a, a], 1))
train(780 - 70 * 7.4, 70.0, 0, 31.2, 5, 'teal'); train(560 - 66 * 17.7, 66.0, 0, 31.2, 5, 'coral'); train(470 - 60 * 24.4, 60.0, 0, 31.2, 4, 'gold')      # round the basin during the dive, across the canal, and in the last view. They never stand on the open line
CC = np.array([0, 450.0, 0])      # middle of the round canal and of all ring roads
def wheel(name, v, R, items, z=0):
    """Everything that follows a circle round the city centre hangs on one turning point: only that point is animated. items: (model, angle in degrees, radius, height, size, colour, lean)."""
    e = put(name, None, C, tuple(CC + (0, 0, z))); e.empty_display_size = .1; f = np.array([0., 936.]); look.curves(e, 'rotation_euler', f, np.stack([0 * f, 0 * f, v / R * f / 30], 1)); r = []
    for m_, a, R_, h, sc, c, lean in items:
        a = radians(a); w = a + (0 if v > 0 else pi); o = inst(m_, (R_ * cos(a), R_ * sin(a), h), tuple((Matrix.Rotation(w, 3, 'Z') @ Matrix.Rotation(-lean if v > 0 else lean, 3, 'Y')).to_euler()), sc, C); o.parent = e; c and tint(o, c); r.append(o)
    return r
# a second line on its own viaduct in the north, exactly over a ring road, from one station hall to the other. No tower stands in the way on this stretch
R2, H2, E0, E1 = L.STREETS[1] + 6 * L.STREETS[0] - 1, 13.2, 47.3, 133.9; ag = np.radians(np.linspace(E0, E1, 180)); q2 = np.stack([R2 * np.cos(ag), R2 * np.sin(ag), 0 * ag + H2], 1) + CC; m = Mesh(); m.sweep(q2, [(-4.6, 0), (-4.6, .5), (-4.35, .5), (-4.35, .05), (4.35, .05), (4.35, .5), (4.6, .5), (4.6, 0), (3.6, -.6), (1.1, -1.5), (-1.1, -1.5), (-3.6, -.6)][::-1], W, smooth=False)
for a in np.radians(np.arange(E0 + 2.33, E1, 38 / R2 * 57.3)):       # frames that stand over the street, so cars and trees pass under them
    b = np.array([R2 * cos(a), R2 * sin(a), 0]) + CC; u = np.array([cos(a), sin(a), 0]); m.box(b + (0, 0, H2 - 1.93), (11.4, 1.05, .86), W, (0, 0, a))
    for sg in (-1, 1): m.tube([b + u * sg * 5.85, b + u * sg * 5.85 + (0, 0, 9.0), b + u * sg * 5.35 + (0, 0, H2 - 2.0)], [.52, .44, .46], W, 10)
rd = np.stack([np.cos(ag), np.sin(ag), 0 * ag], 1)
for x0, x1, mt in ((-4.3, -3.25, k['lawn']), (-3.2, -1.2, BD), (-1.15, 1.15, k['lawn']), (1.2, 3.2, BD), (3.25, 4.3, k['lawn'])): m.grid(np.stack([q2 + rd * x0 + (0, 0, .075), q2 + rd * x1 + (0, 0, .075)], 1), mt)
for x0 in (-2.92, -1.48, 1.48, 2.92): m.tube(q2 + rd * x0 + (0, 0, .14), .07, k['gd'], 4)
for a0, a1 in ((E0, E0 + 5.9), (E1 - 5.9, E1)):       # station halls: white vault on slim ribs, a glass strip along the top and glass sides
    v = np.radians(np.linspace(a0, a1, 25)); w = np.linspace(0, pi, 15); hall = lambda i, r=0.0, V=v: np.stack([np.stack([(R2 + (6.3 + r) * cos(w[j])) * np.cos(V), (R2 + (6.3 + r) * cos(w[j])) * np.sin(V), 0 * V + H2 + .3 + (7.4 + r) * sin(w[j]) ** .75], 1) + CC for j in i], 1)
    for i, mt in ((range(0, 4), k['cg']), (range(3, 7), W), (range(6, 9), k['cg']), (range(8, 12), W), (range(11, 15), k['cg'])): m.grid(hall(i), mt)
    for b in v[::2]: m.tube(hall(range(15), .12, np.array([b]))[0], .16, W, 5)
m.make('viaduct_north', C)
def shuttle(name, side, a0, a1, t0, c, v=38.0, soft=4.0):
    """A train of four cars from angle a0 to a1 (its head, in degrees). It leaves at t0 seconds, a number below zero means it is already on its way, and it stops gently at a1."""
    sg = np.sign(a1 - a0); R_ = R2 + side; D = abs(a1 - a0) / 57.2958 * R_; t = np.arange(0, 31.21, .1); up = lambda q: np.where(q < soft, np.maximum(q, 0) ** 2 / (2 * soft), q - soft / 2) * v; x = up(t - t0) if t0 >= 0 else v * t; te = (D - x[0]) / v + soft / 2 + (t0 + soft / 2 if t0 >= 0 else 0); x = np.where(t > te, D, np.where(t > te - soft, D - v * np.maximum(te - t, 0) ** 2 / (2 * soft), x))
    e = put(name, None, C, tuple(CC)); e.empty_display_size = .1; look.curves(e, 'rotation_euler', t * 30, np.stack([0 * t, 0 * t, sg * x / R_], 1))
    for i in range(4): q = radians(a0) - sg * i * 17.0 / R_; o = inst(VE['train_head' if i in (0, 3) else 'train_car'], (R_ * cos(q), R_ * sin(q), H2 + .27), q + (0 if sg > 0 else pi) + (pi if i == 3 else 0), 1, C); o.parent = e; tint(o, c)
shuttle('loop_a0', 2.2, 73, E1 - .3, -1, 'coral'); shuttle('loop_a1', 2.2, E0 + 5.6, E1 - 6.6, 4.5, 'gold'); shuttle('loop_b0', -2.2, 108, E0 + .3, -1, 'teal'); shuttle('loop_b1', -2.2, E1 - 5.6, E0 + 6.6, 3.5, 'plum')
# wakes
WK = M.wake_water(); wake = hidden('wake'); m = Mesh(); m.raw([(-18.05, -49, .035), (18.05, -49, .035), (18.05, 7, .035), (-18.05, 7, .035)], [(0, 1, 2, 3)], WK, uv=np.array([(0., 0.), (1, 0), (1, 1), (0, 1)])); m.make('wake', wake)
def boat(n, x, y, vy, t0=0, wks=1.0, sway=.6, scale=1.0, vx=0, t1=30.0, z=0):
    t = np.arange(0, t1 + .01, .25); P = np.stack([x + vx * (t - t0) + sway * np.sin(t * .23 + x), y + vy * (t - t0), z + .05 * np.sin(t * 1.7 + y)], 1); mover(VE[n], t, P, scale)
    if wks: P2 = P.copy(); P2[:, 2] = z; mover(wake, t, P2, wks)
# the canal: placed for the moment the camera flies over them
for q in (('boat_taxi', 19.5, -240, -7.0, 18.6), ('boat_taxi', 18.5, -160, 6.5, 16.5, .9), ('boat_open', 13.5, -204, 1.6, 18.2, .45), ('boat_taxi', -17, -318, 8.5, 21.0, .9), ('boat_open', 22, -352, 2.0, 22, .45), ('boat_open', -15, -281, 1.2, 20.2, .35), ('boat_taxi', 4, -345, 7.0, 24.5, .9), ('boat_open', -19, -374, 1.5, 24, .45), ('boat_sail', 55, -57, 1.0, 15, .3), ('boat_open', -62, -52, .8, 14, .3)): boat(*q, **(dict(vx=-1.2) if q[0] == 'boat_sail' else dict(vx=1.0) if q[1] == -62 else {}))
for i in range(26): boat(random.choice(('boat_taxi', 'boat_taxi', 'boat_open')), random.uniform(-17, 17), random.uniform(150, 1500), random.choice((-7, 7)), 10, 1.0, scale=1.25)
for i in range(16): boat('boat_sail', random.uniform(-900, 900), random.uniform(1950, 2700), random.uniform(-2, 2), 20, 1.0, scale=1.8, vx=random.choice((-4, 4)))
# boats on the round canal: two lanes, taxis, market boats and their wakes
RC = 262.0; IT = [[], []]; a = 0.0
while a < 350: j = VR.random() < .5; n = VR.choice(('boat_taxi', 'boat_taxi', 'boat_open')); IT[j].append((VE[n], a, RC + (7 if j else -7) + VR.uniform(-2, 2), 0, 1.2, VR.choice(HULLS), 0)); a += VR.uniform(9, 21)
wheel('round_out', 6.5, RC, IT[1] + [(wake, *q[1:3], .0, 1.0, None, 0) for q in IT[1]]); wheel('round_in', -5.5, RC, IT[0] + [(wake, *q[1:3], .0, .9, None, 0) for q in IT[0]])
# ferries and a loose field of sails off the coast
for x, y, vx, vy, c in ((-520, 1995, 13, -1.0, 'teal'), (420, 2160, -12, 2.0, 'coral'), (-1150, 2330, 11, 3.0, 'blue'), (1100, 1960, -11, 3, 'red')): DYE.append(c); boat('ferry', x, y, vy, 5, 3.2, .6, 1.0, vx)
for i in range(26): q = VR.uniform(0, 1); boat('boat_sail', -1500 + 3000 * q + VR.uniform(-60, 60), 1990 + 260 * sin(q * 9) + VR.uniform(0, 420), VR.uniform(.5, 2.6), 10, .8, .6, VR.uniform(1.1, 1.7), -4.2 + VR.uniform(-.8, .8))
# aircraft
def fly(n, t, P, sc=1.0, bank=.5, c=None): return tint(mover(VE[n], t, P, sc, bank), c)
def come_in(P, t, V, T=7.0):
    """Puts a wide turn in front of a path: before its first point the aircraft arrives with speed V (metres a second) and turns into the path within T seconds."""
    dt = t[1] - t[0]; v1 = (P[1] - P[0]) / dt; b = np.arange(0, t[0], dt); w = np.clip((b - (t[0] - T)) / T, 0, 1); w = (w * w * (3 - 2 * w))[:, None]; v = np.asarray(V, float) * (1 - w) + v1 * w; Q = P[0] - np.cumsum(v[::-1] * dt, 0)[::-1]; return np.r_[b, t], np.r_[Q, P]
t = np.arange(20, 31.1, .1); q = t - 27.0; fly('flyer_a', *come_in(np.stack([67.5 - 27 * q, -324.5 + 9 * q + 1.2 * np.maximum(q, 0)**2, 154 + 2.6 * q + .5 * np.maximum(q, 0)**2], 1), t, (-18.4, -15.4, -4.5)), 1.5, 2.0, c='teal'); fly('flyer_b', t, np.stack([-190 + 31 * q, -150 - 4 * q, 214 - 5 * q], 1), 1.6, c='coral'); fly('flyer_a', t, np.stack([150 - 22 * q, -90 + 18 * q, 236 + 0 * q], 1), 1.6, c='gold')
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def near_pass(n, tc, ahead, side, up, speed, span, cross, sc, pre, post, t1=31.0, tone=None):
    """An aircraft that crosses the view at time tc, placed from the camera so the timing always fits. It arrives with speed pre and leaves with speed post (metres a second), so it never hangs in the air."""
    c, c2 = cam(tc), cam(tc + .1); cv = (c2[:3] - c[:3]) / .1; y, p = radians(c[3]), radians(c[4]); f = np.array([sin(y) * cos(p), cos(y) * cos(p), sin(p)]); r = np.array([cos(y), -sin(y), 0]); h = np.cross(r, f); dt = .05; t = np.arange(0, t1 + .001, dt)
    v = cv * .92 + r * cross * speed + f * speed * .35; w0, w1 = ease((tc - span / 2 - t) / 1.5)[:, None], ease((t - tc - span / 2) / 1.5)[:, None]; W = v + (np.array(pre) - v) * w0 + (np.array(post) - v) * w1
    P = np.cumsum((W + np.roll(W, 1, 0)) / 2 * dt, 0); fly(n, t, P - P[int(round(tc / dt))] + c[:3] + f * ahead + r * side + h * up, sc, .9, tone)
near_pass('flyer_b', 4.7, 62, 10, -7, 18, 3.2, 1.0, 1.0, (0, -60, -6), (80, 15, 6), tone='coral'); near_pass('flyer_a', 6.3, 75, -12, 2, 15, 3.4, -1.0, 1.1, (60, -60, -12), (75, -10, 14), tone='teal')
def spline(x, y, q):
    """Natural cubic curve through the points."""
    n = len(x); h = np.diff(x); A = np.eye(n); b = np.zeros(n)
    for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; b[i] = 3 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    c = np.linalg.solve(A, b); i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, n - 2); u = q - x[i]; return y[i] + ((y[i + 1] - y[i]) / h[i] - h[i] * (2 * c[i] + c[i + 1]) / 3) * u + c[i] * u**2 + (c[i + 1] - c[i]) / (3 * h[i]) * u**3
K = np.array([(20.5, 55, -345, 8), (21.7, 44, -350, 38), (22.7, 26, -356, 66), (23.6, 2, -366, 97), (24.6, -20, -345, 128), (25.6, -18, -287, 148), (26.6, 5, -215, 162), (28, 45, -125, 172), (29.5, 85, -30, 182), (31, 125, 60, 190)], float)      # rises beside the camera above the canal, then flies off toward the tower
t = np.arange(20.5, 31.01, .05); fly('flyer_a', t, np.stack([spline(K[:, 0], K[:, j], t) for j in (1, 2, 3)], 1), 1.2, .9, 'gold')
for i in range(22): [random.random() for _ in range(6)]; random.choice('ab'); random.choice('ab')      # these draws keep every person of the crowd where they were
# traffic in the distance keeps to air lanes: circles over the ring roads, each with its own height and direction
def near_end(R, z, v, a):      # would this one be large in the last view, where the picture has to stay clear
    for q in (27.6, 28.6, 29.9):
        c = cam(q); w = radians(a) + v / R * q; d = CC + (R * cos(w), R * sin(w), z) - c[:3]
        if np.linalg.norm(d) < 600 and abs((degrees(atan2(d[0], d[1])) - c[3] + 180) % 360 - 180) < 42: return True
def lane(name, R, z, v, gap, sc, share=.6):
    a, it = VR.uniform(0, 20), []
    while a < 356: n = 'flyer_a' if VR.random() < share else 'flyer_b'; it.append((VE[n], a, R + VR.uniform(-7, 7), VR.uniform(-7, 7), sc, VR.choice(('coral', 'teal', 'gold', 'blue', 'plum', 'gold')), .30)); a += VR.uniform(*gap)
    wheel(name, v, R, [q for q in it if not near_end(R, z, v, q[1])], z)
lane('air_low', L.STREETS[1] + 1 * 72, 158, 34, (22, 60), 1.15, .75); lane('air_mid', L.STREETS[1] + 4 * 72 - 15, 261, -42, (17, 46), 1.25); lane('air_high', L.STREETS[1] + 8 * 72 - 9, 338, 50, (13, 36), 1.4, .5)      # heights and radii at which no tower stands in the way
# two aircraft follow the railway, the open lane between the towers: one comes in over the promenade, one flies out
for n, q0, v, z0, sc, c in (('flyer_b', 430, 36, 62, 1.0, 'gold'), ('flyer_a', 340, -40, 88, 1.15, 'teal')): t = np.arange(0, 31.1, .1); P = np.mean([[track(q0 + v * (x + u - 14.8))[0] for x in t] for u in np.linspace(-.9, .9, 19)], 0); P[:, 2] = z0 + 1.1 * np.sin(t * .55); fly(n, t, P, sc, 2.1, c)
# parcel drones: over the round canal, and above the trees on both sides of the straight canal
wheel('parcels', 13, RC, [(VE['drone'], q + VR.uniform(-6, 6), RC + VR.choice((22, 28)) + VR.uniform(-2, 2), VR.uniform(34, 62), 1.25, VR.choice(('coral', 'gold', 'teal', 'sand')), 0) for q in range(0, 360, 18)])
for i in range(12): sg = 1 if i % 3 else -1; y0 = (-430 + i * 34 if sg > 0 else -190 + i * 14) + VR.uniform(-8, 8); vy = (11 + VR.uniform(-1, 2)) * (1 if i % 2 or sg < 0 else -1) * (1 if sg > 0 else .85); x0 = sg * (61 + VR.uniform(-3, 4)); z0 = VR.uniform(33, 56); t = np.arange(0, 31.1, .5); fly('drone', t, np.stack([x0 + 2.0 * np.sin(t * .4 + i), y0 + vy * (t - 20), z0 + 1.2 * np.sin(t * .7 + i * 2)], 1), 1.25, .3, VR.choice(('coral', 'gold', 'teal', 'sand')))
# far away and slow: balloons that drift with the morning wind, and one airship. (seconds, azimuth, elevation, distance) from the camera at that moment
def far(n, tc, az, el, dist, v, sc, c, bob=0): q = cam(tc); a, e = radians(az), radians(el); p = q[:3] + dist * np.array([sin(a) * cos(e), cos(a) * cos(e), sin(e)]); t = np.arange(0, 31.1, .5); P = p + np.array(v) * (t - tc)[:, None] + np.stack([0 * t, 0 * t, bob * np.sin(t * .21 + az)], 1); o = tint(mover(VE[n], t, P, sc), c); return o
for q in (('balloon_a', 1, -52, 8.5, 760, 'coral'), ('balloon_b', 1, -45.5, 5.2, 1120, 'gold'), ('balloon_a', 1, -36, 9.5, 1350, 'teal'), ('balloon_b', 1, -14, 8.0, 980, 'red'), ('balloon_a', 1, 1, 5.5, 1500, 'gold'), ('balloon_b', 1, 6.5, 9.0, 1250, 'blue'), ('balloon_a', 28.5, 33, 13.0, 1300, 'coral'), ('balloon_b', 28.5, 27, 10.5, 1750, 'gold'), ('balloon_a', 14.8, 176, 14.5, 850, 'coral'), ('balloon_b', 16.4, 152, 15.5, 1150, 'blue')): far(q[0], *q[1:5], (5.2, -2.8, .5), 1.35, q[5], 1.5)
far('airship', 28.5, 40, 9.0, 1500, (-24, 13, 0), 1.0, 'teal'); far('airship', 2, 14, 6.5, 2300, (-8, -4, 0), 1.0, 'coral')
t = np.arange(0, 9.1, .2); q = t - 3; fly('flyer_b', t, np.stack([-60 - 30 * q, 430 + 16 * q, 402 + 1.0 * q], 1), 1.5, c='gold'); fly('flyer_a', t, np.stack([-520 + 26 * q, 520 + 22 * q, 420 - 1.5 * q + 8 * np.clip(q - 3.3, 0, .6)**1.5], 1), 1.5, c='coral')
# birds: gulls, four of them with beating wings and two that glide (src/gull.py)
import gull; bird = gull.gulls(6)
def flock(n, t0, t1, p0, v, spread, seed):
    r = np.random.default_rng(seed); t = np.arange(t0, t1, .1)
    for i in range(n):
        o = r.normal(0, 1, 3) * spread; w = r.uniform(.6, 1.4, 3); mover(bird[i % 6], t, np.array(p0) + o + np.array(v) * (t - t0)[:, None] + np.stack([np.sin(t * w[0] + i), np.cos(t * w[1] + i * 2), .7 * np.sin(t * w[2] + i * 3)], 1) * .8, r.uniform(1.05, 1.35), 2.8)
flock(13, 26.6, 31.2, (-30, -400, 139.0), (-7.0, 6.5, 2.6), (5.5, 4, 1.7), 1); flock(16, 22.5, 31.2, (-34, -352, 182), (6, 7, 0), (9, 9, 4), 2); flock(14, 15.6, 21.5, (14, -168, 15), (-5, -4, 1.2), (6, 5, 2.4), 5)
c = cam(4.4); flock(16, 3.0, 8.0, (c[0] + 34, c[1] + 26, c[2] - 6), (22, 6, -4), (10, 10, 5), 3); c = cam(1.6); flock(20, 0, 6, (c[0] - 7, c[1] + 6, c[2] + 5), (2, 13, 3.0), (10, 9, 3), 4)
# white doves circling slowly up through the tower. The camera falls past them
import dove; DV = dove.doves()
r = np.random.default_rng(9); t = np.arange(8.6, 15.1, .05)
for i in range(34):
    u, sp, h0 = r.uniform(0, 6.28), r.uniform(.8, 1.4), 16 + 112 * (i + r.uniform(0, 1)) / 34; a = u + sp * t; zz = h0 + 3.4 * (t - 11.5) + 1.2 * np.sin(t * 1.3 + i); rr = np.maximum(np.interp(zz, [0, 30, 80, 118, 150], [14, 13.5, 10, 8.4, 7.4]) * r.uniform(.72, 1), 6.2)
    o = inst(DV[i % 4], (0, 0, 0), 0, r.uniform(1.25, 1.6), C); look.curves(o, 'location', t * 30, np.stack([rr * np.cos(a), rr * np.sin(a), zz], 1)); look.curves(o, 'rotation_euler', t * 30, np.stack([0 * a + .55, 0 * a - .35, a], 1))
# the glass lift rises while the camera falls. They meet half way
t = np.arange(7.0, 17.0, .05); z = np.clip(66 + 13 * (t - 11.65), 4, 158); f = 1 - .45 * (z / 168); o = inst(VE['lift_pod_empty'], (0, 0, 0), 0, .92, C)
for n, x, y, r in (('talk_01', -.75, .55, 2.6), ('idle_03', .55, .85, .2), ('talk_02', -.2, -.55, -.9), ('idle_00', .95, -.35, 1.9)): q = inst(PE[n], (x, y, .02), r, 1.05, C); q.parent = o
look.curves(o, 'location', t * 30, np.stack([6.4 * f, 5.2 * f, z], 1))
# crowds
walk = [n for n in sorted(PE) if n.startswith(('walk_', 'robe_'))]; still = [n for n in sorted(PE) if n.startswith(('idle_', 'talk_'))]; sits = [n for n in sorted(PE) if n.startswith('sit_')]; ft = np.arange(0, 900, 6); cp = CAM[ft * 4, :3]; cnt = 0
def walker(x, y, d, tc, z=Z, clear=1.6):
    global cnt; n = walk[cnt % len(walk)]; d = np.array(d, float); d /= np.linalg.norm(d); v = PE[n].get('speed', 1.1); tr = np.array([x, y]) + d * v * (ft / 30 - tc)[:, None]
    if (np.hypot(np.linalg.norm(tr - cp[:, :2], axis=1), (cp[:, 2] - z - 1) * .8)).min() < clear: return
    cnt += 1; o = inst(PE[n], (x, y, z), rot_of(d), random.uniform(.95, 1.04), C); e = np.array([0., 899.]); look.curves(o, 'location', e, np.array([(x + d[0] * v * (q / 30 - tc), y + d[1] * v * (q / 30 - tc), z) for q in e]))
def stand(x, y, r, z=Z): inst(PE[random.choice(still)], (x, y, z), r, random.uniform(.95, 1.04), C)
for i in range(70): walker(random.choice((random.uniform(38.9, 40.2), random.uniform(42.4, 44.6), random.uniform(48.6, 50.4))), random.uniform(-430, -98), (0, random.choice((-1, 1))), L.T_CANAL)
for i in range(42): walker(-random.choice((random.uniform(38.9, 40.2), random.uniform(42.4, 44.6), random.uniform(48.6, 52))), random.uniform(-430, -206), (0, random.choice((-1, 1))), L.T_CANAL + 1)
SLOT = [(s, j, y + e) for s, j, y in np.load(WORK / 'seats.npy') if not (s < 0 and y > -178) for e in (-.42, .42)]      # the timber seats of the quay steps (canal.py), two people on each
for i in range(46):
    sg = random.choice((-1, 1, 1)); y = random.uniform(-380, -110); st = random.randint(1, 4)
    if sg < 0 and y > -196: y -= 90
    n = random.choice(sits); g = min((q for q in SLOT if q[0] == sg), key=lambda q: abs(q[2] - y) + abs(q[1] - st) * .8); SLOT.remove(g); inst(PE[n], (sg * (31.6 + .5 * g[1] + .26), g[2], .5 + .42 * (g[1] + 1) + .063 - PE[n].get('seat', .44)), pi / 2 * sg, 1, C)
for i in range(24): x = random.choice((-1, 1)) * random.uniform(28.6, 31); y = random.uniform(-400, -100); stand(x, y, random.uniform(0, 6.28), .5) if not (x < 0 and y > -215) else None
p0, p1 = np.array([-43.4, -88.6]), np.array([-25.0, -48.5]); dc = (p1 - p0) / np.linalg.norm(p1 - p0); sc = np.array([dc[1], -dc[0]])
for i in range(26): q = p0 + (p1 - p0) * random.random() + sc * random.choice((-1, 1)) * random.uniform(2.6, 6.2); walker(q[0], q[1], dc * random.choice((-1, 1)), L.T_GATE + 1, Z + .3, 2.0)
for i in range(34):
    a = random.uniform(0, 2 * pi); r = random.uniform(53.2, 56) if i % 2 else random.uniform(41, 43.5)
    if r < 50 and any(abs((degrees(a) - 240.5 - 45 * j + 180) % 360 - 180) < 14 for j in range(8)): continue
    walker(r * cos(a), r * sin(a), (-sin(a), cos(a)) if i % 4 < 2 else (sin(a), -cos(a)), L.T_GATE + .5)
for i in range(16): a = radians(240.5) + random.uniform(-.22, .22); r = random.uniform(10, 40); walker(r * cos(a), r * sin(a), (-cos(a), -sin(a)) if i % 2 else (cos(a), sin(a)), L.T_GATE, Z + .02, 2.0)
ri = lambda z: float(np.interp(z, [0, 30, 80, 118, 150], [22.5, 21, 15.6, 12.2, 9.6]))
for z in np.arange(18, 158, 4.0):
    for i in range(12 if z < 132 else 6):
        a = random.uniform(0, 2 * pi); r = ri(z) + .75
        if 133 < z < 159 and abs((degrees(a) - 183 + 180) % 360 - 180) < 50: continue
        stand(r * cos(a), r * sin(a), rot_of((-cos(a), -sin(a))) + random.uniform(-.4, .4), z + .02)
for i in range(9): a = radians(183 + random.uniform(-40, 40)); r = 13.6; stand(r * cos(a), r * sin(a), rot_of((cos(a), sin(a))) + random.uniform(-.3, .3), 134.02)
# the ring: walkers and groups on the shore, people in the water, small boats on the lake
dk = np.load(WORK / 'deck.npz'); P, dd, xs = dk['P'], dk['d'], dk['x']; SB = np.load(WORK / 'shrubs.npy'); bare = lambda p: (np.hypot(SB[:, 0] - p[0], SB[:, 1] - p[1]) > .75 + .9 * SB[:, 2]).all(); na, nx = dd.shape; ia = lambda g: int((g % 360) / 360 * na) % na; wz = L.RING_Z + 4.95; n = 0
for i in range(4000):
    g, j = random.uniform(L.DECK[0] + 4, L.DECK[1] - 4), random.randint(2, nx - 3); i_ = ia(g); p, e = P[i_, j], dd[i_, j]
    if .6 < e < 5.5 and n < 190 and bare(p):
        n += 1; tg = np.array([cos(radians(g)), sin(radians(g))]); r = random.random()
        if r < .45: stand(p[0], p[1], random.uniform(0, 6.28), p[2]); 
        elif r < .8: o = PE[random.choice(walk)]; d = tg * random.choice((-1, 1)); q = inst(o, tuple(p), rot_of(d), 1, C); v = o.get('speed', 1.1); look.curves(q, 'location', np.array([0., 899.]), np.array([(p[0] + d[0] * v * (t_ - L.T_RING), p[1] + d[1] * v * (t_ - L.T_RING), p[2]) for t_ in (0, 899 / 30)]))
        else: o = PE[random.choice(sits)]; inst(o, (p[0], p[1], p[2] - o.get('seat', .44) + .06), random.uniform(0, 6.28), 1, C)
n = 0
for i in range(2000):
    g, j = random.uniform(-88, -36), random.randint(2, nx - 3); i_ = ia(g); p, e = P[i_, j], dd[i_, j]
    if -6 < e < -1.0 and n < 46:
        n += 1; o = inst(PE[random.choice(still)], (p[0], p[1], wz - random.uniform(1.15, 1.38)), random.uniform(0, 6.28), 1, C); a = random.uniform(0, 6.28); t = np.arange(0, 30.1, .5); look.curves(o, 'location', t * 30, np.stack([p[0] + .8 * np.sin(t * .5 + a), p[1] + .8 * np.cos(t * .4 + a), o.location.z + .05 * np.sin(t * 2 + a)], 1))
for g, nme, v, sc_, off in ((-44, 'boat_open', 1.0, 1.0, -7), (-51, 'boat_sail', 2.0, .8, 8), (-55, 'boat_open', -1.2, 1.0, 6), (-60, 'boat_open', 1.4, 1.0, -7), (-68, 'boat_sail', 1.5, .9, 7), (-78, 'boat_open', -1.0, 1.0, -4), (-88, 'boat_sail', -1.5, .9, 0)):
    j = int(np.argmin(dd[ia(g)])); R_ = L.RING_R + xs[j] + off; t = np.arange(0, 30.1, .5); a = np.radians(g) + v * (t - L.T_RING) / R_; tint(mover(VE[nme], t, np.stack([L.RING_C[0] + np.sin(a) * R_, L.RING_C[1] - np.cos(a) * R_, np.full(len(t), wz)], 1), sc_), None, HULLS)
# people on the timber walk at the edge of the ring, and on its benches
rw = random.Random(77); hw = lambda a: L.RING_Z + float(np.interp(a % (2 * pi), np.arange(na) / na * 2 * pi, dk['walk'])); W0 = -(L.RING_W / 2 - 1); on = lambda a, x, z: (L.RING_C[0] + sin(a) * (L.RING_R + x), L.RING_C[1] - cos(a) * (L.RING_R + x), z)
for i, (g, s) in enumerate(((-57.5, -1), (-60.6, 1), (-62.9, -1), (-65.2, 1), (-65.45, 1), (-67.6, -1), (-70.3, 1), (-72.6, -1), (-72.85, -1), (-75.8, 1), (-78.4, -1), (-81.5, 1), (-85.0, -1))):
    o = PE[walk[(i * 5 + 2) % len(walk)]]; x = W0 + (1.92 if s > 0 else 1.25) + (.0 if abs(g * 20 % 2) < 1 else .05); v = s * o.get('speed', 1.1) / (L.RING_R + x); t = np.arange(0, 30.1, 1.0); a = radians(g) + v * (t - 2.2)
    q = inst(o, on(radians(g), x, hw(radians(g))), 0, rw.uniform(.96, 1.04), C); look.curves(q, 'location', t * 30, np.array([on(b, x, hw(b)) for b in a])); look.curves(q, 'rotation_euler', t * 30, np.array([(0, 0, rot_of((cos(b) * s, sin(b) * s))) for b in a]))
s_ = 4.8 / (L.RING_R + W0); k0 = radians(L.DECK[0] - 4)
for i, (g, dy) in enumerate(((-59.2, 0), (-61.8, .5), (-61.8, -.4), (-64.3, 0), (-66.5, .3), (-68.9, -.5), (-68.9, .4), (-71.6, 0), (-74.4, .4), (-77.0, -.3))):
    b = round((radians(g) - k0) / s_ - .5); b += next(j for j in range(5) if (b + j) % 5 in (0, 1, 3)); a = k0 + (b + .5) * s_ + dy / L.RING_R; o = PE[sits[(i * 3 + 1) % len(sits)]]; inst(o, on(a, W0 + .40, hw(a) + .445 - o.get('seat', .44)), rot_of((sin(a), -cos(a))), 1, C)
print('INFO moving people', cnt); save('traffic')
