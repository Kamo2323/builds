"""Edge of the ring garden: a timber walk along the glass rail, and a stone wall with benches, planters and climbers. ring.py uses it for the part that the camera flies over."""
from core import *
import mats as M
H = L.RING_W / 2; WALL = -(H - 1.0); WALK = 2.25; A0, A1 = radians(L.DECK[0] - 4), radians(L.DECK[1] + 4); BAY = 4.8      # the wall stands 28 m inside the middle of the ring, the walk lies in front of it
def at(a, x, z):
    """Points on the ring: angle, metres outward from its middle line, height above its zero."""
    a, x, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(x, float), np.asarray(z, float)); return np.stack([L.RING_C[0] + np.sin(a) * (L.RING_R + x), L.RING_C[1] - np.cos(a) * (L.RING_R + x), L.RING_Z + z], -1)
def bars(m, a, x0, x1, lo, hi, mat, ends=True, v0=None):
    """Many straight blocks along the ring at once. a: (n, 2) angles of both ends. The other values may be one number, one per block, or one per end."""
    a = np.asarray(a, float).reshape(-1, 2); n = len(a); e = lambda v: np.broadcast_to(np.asarray(v, float).reshape(n, 1) if np.ndim(v) == 1 else np.asarray(v, float), (n, 2)); x0, x1, lo, hi = e(x0), e(x1), e(lo), e(hi)
    P = np.stack([at(a[:, i], x[:, i], z[:, i]) for z in (lo, hi) for x in (x0, x1) for i in (0, 1)], 1); u = a * (L.RING_R + WALL); b = lo if v0 is None else e(v0); c = lambda *k: np.stack(k, 1); X, Z = (x0, x1), (lo - b, hi - b)
    F = [(4, 5, 7, 6), (0, 2, 3, 1), (0, 1, 5, 4), (2, 6, 7, 3)] + ([(0, 4, 6, 2), (1, 3, 7, 5)] if ends else [])
    for j, f in enumerate(F):
        uv = np.stack([c(u[:, q & 1], X[q >> 1 & 1][:, q & 1]) if j < 2 else c(u[:, q & 1], Z[q >> 2][:, q & 1]) if j < 4 else c(u[:, 0] + X[q >> 1 & 1][:, q & 1], Z[q >> 2][:, q & 1]) for q in f], 1); m.raw(P.reshape(-1, 3), np.arange(n)[:, None] * 8 + np.array(f), mat, uv, False)
def band(m, a, prof, mat, smooth=False):
    """Continuous strip along the ring through (offset, height) pairs. UVs: metres along, metres across."""
    P = np.stack([at(a, x, z) for x, z in prof], 1); v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).max(0))]; m.grid(P, mat, uv=np.stack(np.broadcast_arrays((a * (L.RING_R + WALL))[:, None], v[None]), -1), smooth=smooth)
def limestone(t):
    """Honed limestone slabs: every slab has its own tone, water has drawn faint streaks below the coping, and the foot is a little damp."""
    P = t.pos(); u, v, _ = t.uv().xyz(); i = (u / 2.4).floor(); r = t.white(t.vec(i, 7, 3)); g = t.noise(P, .8, 5, .65); f = t.noise(P, 7, 5, .7); bed = t.noise(P.vmul((.5, .5, 5)), 1.1, 5, .65); im = t.img(str(M.TEX / 'white_plaster_02_diff.jpg'), t.uv().scale(.5)).dot((.3, .5, .2)); st = t.noise(P.vmul((1.5, 1.5, .10)), 1.0, 5, .65).step(.50, .78)
    c = t.mix(bed.step(.3, .7), (.40, .325, .235), (.54, .465, .360)).scale((r - .5) * .20 + (f - .5) * .16 + (im - .6) * .5 + 1.0); c = t.mix(st * .34, c, (.27, .23, .18)); c = t.mix(v.step(0, .22, 1, 0) * (g * .9 + .1) * .62, c, (.20, .19, .13)); return t.pbr(c, f * .22 + .40, normal=t.bump(f * .5 + im * .6 + bed * .4, .010, .6), spec=.4)
def decking(name='RimDeck', w=.14, a=(.120, .062, .030), b=(.345, .200, .100), grey=.28):
    """Hardwood boards that run along the walk. Each board has its own tone, worn to silver where people go."""
    def f(t):
        u, v, _ = t.uv().xyz(); q = v / w; i = q.floor(); r = t.white(t.vec(i, (u / 3.7 + t.white(t.vec(i, 4, 1)) * 7).floor(), 2)); end = (u / 3.7 + t.white(t.vec(i, 4, 1)) * 7).frac().step(0, .004); e = ((q.frac() - .5).abs() * -1 + .5).step(.02, .08) * end; g = t.noise(t.vec(u * .7 + r * 17, v * 26, r * 31), 1.5, 5, .7); wn = t.noise(t.pos(), .45, 5, .65).step(.38, .70)
        c = t.mix(g, a, b).scale((r - .5) * .70 + 1); c = t.mix(wn * grey, c, t.vec(.40, .355, .30).scale(g * .6 + .7)); return t.pbr(c.scale(e * .85 + .15), .50 + g * .22, normal=t.bump(e + g * .25, .008, .7), spec=.4)
    return material(name, f)
def ground(th, x, z):
    """Fits the garden to the walk: gives the height of the walk along the ring, and the ground heights with the bank beside it cut back to a gentle slope."""
    n = len(th); dt = th[1] - th[0]; g = z[:, 2]; r = np.stack([np.roll(g, i) for i in range(-4, 5)]).max(0); s = np.real(np.fft.ifft(np.fft.fft(r) * np.exp(-2 * (pi * np.fft.fftfreq(n, dt * L.RING_R) * 7)**2))); h = np.clip(s + .04, 5.50, 6.35)
    new = np.minimum(z, h[:, None] + .12 + np.maximum(x[None] - (WALL + WALK), 0) * .24); u = x < WALL + WALK - .1; new[:, u] = np.minimum(new[:, u], h[:, None] - .14); mid = (A0 + A1) / 2; q = np.abs((th - mid + pi) % (2 * pi) - pi); k = smooth(((A1 - A0) / 2 + radians(3) - q) / radians(3))[:, None]; return h, z * (1 - k) + new * k
def edge(m, site, k, th, h, rn):
    """The walk with its steps, the wall with a coping, benches and planters, and small lamps. h: height of the walk at the angles th."""
    a = np.arange(A0, A1, .9 / L.RING_R); hz = lambda q: np.interp(np.asarray(q) % (2 * pi), th, h); z = hz(a); ST_, WD, SL = material('RimStone', limestone), decking(), decking('RimSlat', 9.0, (.20, .105, .048), (.50, .31, .16), .22); MT, LT = k['mt'], k['lt']; W0 = WALL; W1 = WALL + WALK; TOP = 6.80
    band(m, a, [(W0 + .0, z), (W1 + .03, z)], WD); band(m, a, [(W1 + .03, z), (W1 + .03, z - .05), (W1 - .01, z - .05), (W1 - .01, z - .30)], WD); band(m, a, [(W1 - .005, z - .065), (W1 - .005, z - .085)], LT)
    band(m, a, [(W1 - .1, z - .17), (W1 + .42, z - .17), (W1 + .44, z - .19), (W1 + .44, z - .75)], ST_)      # a stone step between the boards and the grass
    s = 2.4 / (L.RING_R + W0); q = np.arange(A0, A1, s); j = .018 / (L.RING_R + W0); bars(m, np.stack([q + j, q + s - j], 1), W0 + .005, W0 + .055, hz(np.stack([q, q + s], 1)) - .02, TOP, ST_, v0=hz(np.stack([q, q + s], 1)))
    pq = q[::2]; bars(m, np.stack([pq - .16 / L.RING_R, pq + .16 / L.RING_R], 1), W0, W0 + .13, hz(np.stack([pq, pq], 1)) - .02, TOP + .02, ST_)
    band(m, a, [(W0 + .10, TOP), (W0 + .165, TOP + .012), (W0 + .175, TOP + .035), (W0 + .175, TOP + .085), (W0 + .15, TOP + .115), (W0 + .10, TOP + .125), (W0 - .06, TOP + .125), (W0 - .08, TOP + .10), (W0 - .08, TOP + .05)], ST_); band(m, a, [(W0 - .08, TOP + .128), (W0 - .58, TOP + .128)], k['lawn']); band(m, a, [(W0 - .64, TOP + .128), (W0 - 1.08, TOP + .128)], k['lawn'])
    for i, t0 in enumerate(pq[:-1]):
        t1 = pq[i + 1]; tm = (t0 + t1) / 2; zz = float(hz(tm)); f = i % 5; dz = TOP - zz; e = .30 / L.RING_R; inside = lambda n, lo=e: np.stack([np.linspace(t0 + lo, t1 - lo, n + 1)[:-1], np.linspace(t0 + lo, t1 - lo, n + 1)[1:]], 1)
        if f in (0, 1, 3) and dz > .62:       # bench: five slats, a low back, steel feet
            for n_ in range(5): bars(m, inside(2), W0 + .17 + n_ * .098, W0 + .17 + n_ * .098 + .085, zz + .405, zz + .445, SL, v0=n_ * 9.0 + i * 3 + .1)
            for n_ in range(2): bars(m, inside(2), W0 + .075, W0 + .105, zz + .53 + n_ * .12, zz + .62 + n_ * .12, SL, v0=n_ * 9.0 + i * 5 + .3) if dz > .80 else None
            ft = np.linspace(t0 + 2 * e, t1 - 2 * e, 4); bars(m, np.stack([ft - .02 / L.RING_R, ft + .02 / L.RING_R], 1), W0 + .06, W0 + .62, zz + .345, zz + .405, MT); bars(m, np.stack([ft - .02 / L.RING_R, ft + .02 / L.RING_R], 1), W0 + .50, W0 + .57, zz, zz + .345, MT)
        elif f == 2:        # stone trough with flowers
            hh = min(.46, dz - .1); bars(m, inside(1), W0 + .06, W0 + .13, zz, zz + hh, ST_); bars(m, inside(1), W0 + .60, W0 + .68, zz, zz + hh, ST_, v0=zz); ed = inside(1)[0]; bars(m, np.stack([ed, ed + .08 / L.RING_R * np.array([1, -1])], 1), W0 + .06, W0 + .68, zz, zz + hh, ST_); bars(m, inside(1), W0 + .12, W0 + .61, zz + .02, zz + hh - .07, k['lawn'])
            for n_ in range(9): site.add(rn.choice(('lavender', 'bush_white', 'lavender', 'bush_coral', 'bush_magenta', 'grass')), at(rn.uniform(t0 + 2 * e, t1 - 2 * e), W0 + rn.uniform(.28, .48), zz + hh - .10), rn.uniform(.45, .75))
        if rn.random() < .42:       # flowers and green that tumble down the wall
            b = rn.uniform(t0, t1); kn = rn.choice(('bush_magenta', 'bush_coral', 'bush', 'bush_white', 'bush_purple', 'bush_magenta', 'bush'))
            for n_ in range(rn.randint(5, 9)): f_ = rn.random(); site.add(kn, at(b + rn.gauss(0, .42) * (1 - f_ * .5) / L.RING_R, W0 + .16 + .10 * f_, TOP + .02 - f_ * min(.85, dz * .75)), rn.uniform(.22, .40) * (1.15 - .4 * f_))
        kn = rn.choice((('lavender', 'bush_purple', 'lavender'), ('bush_white', 'grass', 'bush'), ('bush_magenta', 'bush_coral', 'bush'), ('bush', 'fern', 'bush_white'), ('bush_coral', 'lavender', 'bush')))       # one mix of plants per bay
        for n_ in range(11): site.add(kn[0 if rn.random() < .55 else rn.randint(1, 2)], at(t0 + (t1 - t0) * (n_ + rn.random()) / 11, W0 - rn.uniform(.16, .48), TOP + .11), rn.uniform(.30, .55))
    bars(m, np.stack([q - .022 / L.RING_R, q + .022 / L.RING_R], 1), -H + .36, -H + .44, TOP + .09, 8.02, MT); bars(m, np.stack([q - .05 / L.RING_R, q + .05 / L.RING_R], 1), -H + .33, -H + .47, TOP + .09, TOP + .16, MT)      # posts of the glass rail
    lp = pq[1::2]
    for b in lp: c = at(b, W1 + .20, float(hz(b)) - .17); m.tube([c, c + (0, 0, .78)], .045, MT, 8); m.revolve([(.045, .60), (.047, .60), (.047, .72), (.045, .72)], LT, tuple(c), 8)
def near(p, clear, more=0.0):
    """Which of the points lie inside the clearings, rows of (x, y, radius)."""
    p = np.asarray(p, float); return (np.hypot(p[:, None, 0] - clear[None, :, 0], p[:, None, 1] - clear[None, :, 1]) < clear[None, :, 2] + more).any(1)
def mow(name, kinds, lists, col, deckz, clear_, busy):
    """Lays the meadow once more: no grass on the walk and under the beach things (busy), and the row beside the walk stands at its edge. lists: positions, sizes, kinds, headings, tilts."""
    o = D.objects[name]; D.batch_remove([o, o.data, o.modifiers[0].node_group])
    q = np.array(lists[0]); x = np.hypot(q[:, 0] - L.RING_C[0], q[:, 1] - L.RING_C[1]) - L.RING_R; a = np.arctan2(q[:, 0] - L.RING_C[0], L.RING_C[1] - q[:, 1]); e = WALL + WALK + 1.4; on = (a > A0) & (a < A1); rug = clear_[clear_[:, 2] > 1.2]; path = clear_[clear_[:, 2] < 1.2]; cut = (near(q, path, .85) | near(q, busy, .85)) & (x > e - .9); go = (on & (x < e - .9)) | near(q, rug, .75) | cut; mv = on & ~go & (x < e); r = np.random.default_rng(12); new = [[] for _ in lists]
    for i in np.flatnonzero(mv): p = at(a[i], e, 0); lists[0][i] = (float(p[0]), float(p[1]), float(deckz(degrees(a[i]), e)) - .015)
    def small(ang, off, sc, tilt): p = at(ang, off, 0); [n.append(v) for n, v in zip(new, ((float(p[0]), float(p[1]), float(deckz(degrees(ang), off)) - .012), sc, int(r.integers(0, 4)), r.uniform(0, 6.28), tilt))]
    for i in np.flatnonzero(cut & ~near(q, rug, .75)):       # short grass beside the stone paths: four small patches for a big one
        for u, v in ((-.45, -.45), (-.45, .45), (.45, -.45), (.45, .45)):
            b, w = a[i] + (u + r.uniform(-.1, .1)) / L.RING_R, x[i] + v + r.uniform(-.1, .1)
            if not near(at(b, w, 0)[None], busy, .28)[0]: small(b, w, r.uniform(.40, .58), (0.0, 0.0))
    for b in np.arange(A0, A1, .62 / L.RING_R): small(b, WALL + WALK + .82 + r.uniform(-.08, .12), r.uniform(.38, .60), (0.0, 0.0))      # and along the kerb of the walk
    for l, n in zip(lists, new): l[:] = [v for v, g in zip(l, go) if not g] + n
    p, sc, i, h, tl = lists; scatter(name, p, kinds, sc, rot=h, tilt=tl, idx=i, col=col, seed=5); print('INFO', name, 'mown', len(p), flush=True)
def clear(site, deckz, clear_):
    """Keeps trees and shrubs off the walk. Trees move to its edge, shrubs in the way go."""
    lim = WALL + WALK
    for n, v in site.p.items():
        if n.startswith('vine'): continue
        out = []; bad = near(np.array(v)[:, :2], clear_, .35 if not n.startswith(('tree', 'palm', 'cypress')) else .1) if len(v) else ()
        for p, b_ in zip(v, bad):
            if b_: continue
            r = float(np.hypot(p[0] - L.RING_C[0], p[1] - L.RING_C[1])) - L.RING_R; a = atan2(p[0] - L.RING_C[0], L.RING_C[1] - p[1]); room = 1.0 if n.startswith(('tree', 'palm', 'cypress')) else max(1.0, .85 * p[3])      # a wide shrub stands further out, or it hangs over the walk and people walk through it
            if r > lim + room or not A0 < a < A1: out.append(p); continue
            if n.startswith(('tree', 'palm', 'cypress')): x = lim + 1.1
            elif r > lim + .45 and p[3] < 1.2: out.append(p); continue
            elif r > lim + 1.0 or int(p[0] * 7) % 3 == 0: x = lim + room
            else: continue
            q = at(a, x, 0); out.append((float(q[0]), float(q[1]), float(deckz(degrees(a), x)), *p[3:]))
        site.p[n] = out
