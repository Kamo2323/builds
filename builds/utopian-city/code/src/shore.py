"""Shore of the lake on the ring: finely modelled sand with footprints, scanned rocks, gravel, driftwood and tufts of grass. ring.py uses it for the part that the camera flies over."""
from core import *
from rimwalk import at, WALL, WALK
WZ = 4.95; ROCKS = ASSETS / 'ph_ring'; B0, B1 = radians(-87), radians(-40.5)      # height of the lake above the ring's zero, and the angles between which the beach is finely modelled
def lat(x, y, seed=0):
    """Smooth random field between -1 and 1 with one bump per unit."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); i, j = np.floor(x), np.floor(y); u, v = smoother(x - i), smoother(y - j); h = lambda a, b: np.modf(np.sin((a % 4096) * 127.1 + (b % 4096) * 311.7 + seed * 74.7) * 43758.5453)[0]
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def polar(p): p = np.asarray(p, float); return np.arctan2(p[..., 0] - L.RING_C[0], L.RING_C[1] - p[..., 1]), np.hypot(p[..., 0] - L.RING_C[0], p[..., 1] - L.RING_C[1]) - L.RING_R
class Shore:
    """The beach on both sides of the lake: one fine strip per side that lies on the coarse garden ground."""
    def __init__(s, th, x, P, d):
        s.th, s.x, s.d, s.n = th, x, d, len(th); s.base = P[..., 2] - L.RING_Z; a = (th + pi) % (2 * pi) - pi; s.uv = s._uv(P); A_, X_ = np.meshgrid(a, x, indexing='ij'); s.P = P.copy(); s.P[..., 2] += s.relief(A_, X_, d)
        s.low = s.P.copy(); s.low[..., 2] -= .32 * (smooth((d + 7.6) / 4.2) * smooth((4.9 - d) / 1.9) * smooth((x[None] - (WALL + WALK + .4)) / 2.2) * (smooth((a - B0 - .002) / .012) * smooth((B1 - .002 - a) / .012))[:, None])      # the coarse ground dives slowly under the fine strip, so its shading does not change at the border
    def _uv(s, P):       # metres along and across, the same as the coarse ground has
        Q = np.concatenate([P, P[:1]]); du = np.linalg.norm(np.diff(Q, axis=0), axis=2).max(1); dv = np.linalg.norm(np.diff(Q, axis=1), axis=2).max(0); s.U, s.V = np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)]; return np.stack(np.meshgrid(s.U, s.V, indexing='ij'), -1)
    def relief(s, a, x, d):
        """Metres added to the smooth ground: low waves of sand, a flat ridge where the last waves stopped, small bays along the water."""
        p = at(a, x, 0); X, Y = p[..., 0], p[..., 1]; S_ = a * L.RING_R; e = np.sign(x); dry = smooth((d + 2.2) / 1.6)
        r = (.050 * lat(X / 4.2, Y / 4.2, 1) + .030 * lat(X / 1.7 + Y / 6, Y / 1.7, 2) + .014 * lat(X / .75, Y / .75 + X / 3, 3)) * (dry * .7 + .3) + .055 * np.exp(-((d - .55 - .45 * lat(S_ / 3.1, e, 4)) / .5)**2) + .042 * lat(S_ / 2.4, e, 5) * np.exp(-((d + 1.3) / .9)**2)
        return r * smooth((d + 3.9) / .9) * smooth((4.9 - d) / 1.2) * smooth((x - (WALL + WALK + .6)) / 1.3) * smooth((a - B0) / .006) * smooth((B1 - a) / .006)
    def smp(s, A, a, x):
        """Smooth value between the points of the coarse ground."""
        a, x = np.broadcast_arrays(np.asarray(a, float), np.asarray(x, float)); u = (a % (2 * pi)) / (2 * pi) * s.n; v = np.clip((x - s.x[0]) / (s.x[1] - s.x[0]), 0, len(s.x) - 1.001); i, j = np.floor(u).astype(int), np.floor(v).astype(int); f, g = u - i, v - j
        w = lambda t: (-.5 * t + t * t - .5 * t**3, 1 - 2.5 * t * t + 1.5 * t**3, .5 * t + 2 * t * t - 1.5 * t**3, -.5 * t * t + .5 * t**3); wi, wj = w(f), w(g); o = 0
        for m in range(4):
            for n in range(4): o = o + wi[m] * wj[n] * A[(i + m - 1) % s.n, np.clip(j + n - 1, 0, len(s.x) - 1)]
        return o
    def dist(s, a, x): return s.smp(s.d, a, x)
    def z(s, a, x):
        """Height of the ground above the ring's zero."""
        return s.smp(s.base, a, x) + s.relief(np.asarray(a, float), np.asarray(x, float), s.dist(a, x))
    def across(s, a, lv, sg):
        """Offsets from the middle of the ring at which the shore distance reaches the levels lv, on one side of the lake."""
        a = np.atleast_1d(a); xs = np.arange(-27.9, 27.95, .1); D_ = s.dist(a[:, None], xs[None]); o = np.empty((len(a), len(lv)))
        for k in range(len(a)): c = int(np.argmin(D_[k])); q = slice(c, None) if sg > 0 else slice(c, None, -1); o[k] = np.interp(lv, np.maximum.accumulate(D_[k, q]), xs[q])
        return o
    def spots(s, a, d, sg):
        """The same for points: one distance and one side (or one side for all) per angle. Returns the offsets."""
        sg = np.broadcast_to(sg, np.shape(a)); return np.array([s.across(np.array([q]), np.array([v]), w)[0, 0] for q, v, w in zip(a, d, sg)])
    def lean(s, a, x, h):
        """Tilt that lays something flat on the slope when it is turned by h."""
        a, x, h = (np.asarray(q, float) for q in (a, x, h)); e = .25; dr = (s.z(a, x + e) - s.z(a, x - e)) / (2 * e); dt = (s.z(a + e / L.RING_R, x) - s.z(a - e / L.RING_R, x)) / (2 * e); n = np.stack([-(dr * np.sin(a) + dt * np.cos(a)), -(-dr * np.cos(a) + dt * np.sin(a)), np.ones_like(dr)], -1); n /= np.linalg.norm(n, axis=-1)[..., None]
        return np.stack([-np.arcsin(-n[..., 0] * np.sin(h) + n[..., 1] * np.cos(h)), np.arctan2(n[..., 0] * np.cos(h) + n[..., 1] * np.sin(h), n[..., 2])], -1)
    def build(s, m, mat, stones):
        """The fine strips. Sand lies piled against the bigger stones: rows of (x, y, size)."""
        u = np.linspace(0, 1, 1260); w = np.cumsum(np.interp(B0 + (B1 - B0) * u, np.radians([-87, -76, -72, -42.5, -41]), [2.4, 1.9, 1, 1, 1.8])); a = B0 + (B1 - B0) * (w - w[0]) / (w[-1] - w[0]); lv = np.r_[-7.5, -6.7, -5.9, -5.2, -4.6, -4.1, -3.6, -3.2, -2.85, -2.55, np.arange(-2.3, 1.5, .18), np.arange(1.6, 3.4, .28), 3.75, 4.2, 4.6, 5.0]; stones = np.asarray(stones, float).reshape(-1, 3)
        for sg in (-1, 1):
            X = np.clip(s.across(a, lv, sg), WALL + WALK + .62, 26.4); X = X + np.arange(len(lv)) * 1e-4 * sg; A_ = np.broadcast_to(a[:, None], X.shape); Z = s.z(A_, X); p = at(A_, X, 0)
            for q in stones: r = np.hypot(p[..., 0] - q[0], p[..., 1] - q[1]) / q[2]; k = r < 3; Z[k] += (.15 * q[2] * np.exp(-(r[k] / 1.25)**2) * (1 + .5 * lat(p[..., 0][k] / .5, p[..., 1][k] / .5, 7)))
            edge = np.zeros(X.shape); edge[:, [0, -1]] = 1; edge[[0, -1]] = 1; Z = Z - edge * .06; P = at(A_, X, Z); i = (A_ % (2 * pi)) / (2 * pi) * s.n; uv = np.stack([np.interp(i, np.arange(s.n + 1), s.U), np.interp(X, s.x, s.V)], -1); m.grid(P, mat, uv=uv, flip=sg < 0)
def settle(sh, o):
    """Lets the coarse garden ground in the finished ring body dive under the fine strips, and gives it the same map coordinates as them."""
    me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); P, Q = (np.concatenate([q, q[:1]]).reshape(-1, 3) for q in (sh.P, sh.low)); n = len(P)
    k = next(i for i in np.flatnonzero(np.abs(v[:-n + 1 or None] - P[0]).max(1) < .002) if np.abs(v[i:i + n] - P).max() < .002)      # the ground is one block of points in the mesh
    v[k:k + n] = Q; me.vertices.foreach_set('co', v.ravel()); i = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', i); g = (i >= k) & (i < k + n)
    q = me.uv_layers['UV'].data; u = np.empty(len(i) * 2, np.float32); q.foreach_get('uv', u); u = u.reshape(-1, 2); u[g] = sh.uv.reshape(-1, 2)[i[g] - k]; q.foreach_set('uv', u.ravel()); me.update()
def sand(t, P, z, old, lum, wet, wob):
    """Dry beach sand: warm and pale, trodden by many feet, with coarser grains, shell pieces and damp patches. Returns the colour and the height in units of the bump of the ground."""
    x, y, _ = P.xyz(); h = t.img(ASSETS / 'ring_sand_height.png', t.vec(x * .1193 + y * .0393, y * .1193 - x * .0393), True) * .09 - .055; far = t.node('CameraData', out='View Distance').step(16, 60, 1, .25); n = t.noise(P, 1.3, 5, .68); g = t.noise(P, 26, 3, .7); dry = 1 - wet
    c = t.mix(n.step(.30, .70), (.365, .258, .150), (.500, .375, .230)).scale(lum * .55 + .68).scale(h * 7.0 + 1.06).scale((g - .5) * .35 + 1); c = t.mix(.22, c, old); b = t.voro(P, 15, out=0); w = t.white(P.scale(15).vadd((.5, .5, .5))); fl = b.step(.10, .22, 1, 0) * (w > .80)      # small flakes of shell and dark grit
    c = t.mix(fl * .75, c, t.mix(w.step(.90, .91), (.13, .10, .075), (.86, .80, .70))); c = c.scale(1 - wet * .40); c = t.mix(z.step(-1.0, -.10), old, c); return c, (h * (dry * .75 + .25) + (g - .5) * .004 + fl * .006) * 14.0 * far
def rockmat(name, folder, key, gain, warm=(1.0, .93, .82)):
    """Photographed stone. Dark and shiny where the water reaches it."""
    def b(t):
        uv = t.uv(); q = ROCKS / folder; c = t.img(q / 'textures' / f'{folder}_diff_1k.jpg', uv); P = t.pos(); g = t.noise(P, .7, 4, .6); l = c.dot((.3, .5, .2)); o = t.rand(); c = t.mix(.42, c, t.vec(l, l, l)).vmul(warm).scale(gain * (g * .5 + .75)).scale(o * .40 + .80); z = P.xyz()[2] - (L.RING_Z + WZ)
        w = (z + (g - .5) * .16).step(.04, .24, 1, 0); c = c.scale(1 - w * .52); c = t.mix(w * z.step(-.30, .02) * .35, c, (.020, .030, .012)); return t.pbr(c, t.fmix(w, l * -.3 + .86, .20), normal=t.nmap(q / f'ring_nor_{key}.png', uv, 1.0), spec=.45)
    return material(name, b)
def scanned(folder, mat, sink=.30, faces=None):
    """Meshes of a scanned set. Each one stands on its own middle and reaches one metre from there."""
    kinds = (D.objects, D.meshes, D.materials, D.images); had = [set(q) for q in kinds]
    with D.libraries.load(str(ROCKS / folder / f'{folder}.blend')) as (a, b): b.objects = list(a.objects)
    out = []
    for o in sorted((o for o in b.objects if o and o.type == 'MESH'), key=lambda o: o.name):
        me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = (v.reshape(-1, 3) * np.array(o.scale)) @ np.array(o.rotation_euler.to_matrix()).T; lo, hi = v.min(0), v.max(0); v = (v - ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * sink)) / (max(hi[0] - lo[0], hi[1] - lo[1]) / 2); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update()
        if faces and len(me.polygons) > faces * 1.3: q = put('_dec', me, bpy.context.scene.collection); w = q.modifiers.new('d', 'DECIMATE'); w.ratio = faces / len(me.polygons); me = D.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(q)
        me.materials.clear(); me.materials.append(mat); me.polygons.foreach_set('material_index', np.zeros(len(me.polygons), np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); me.name = f'{folder[:9]}{len(out)}'; out.append(me); print('INFO scanned', me.name, len(me.polygons), np.round(np.ptp(v, axis=0), 2), flush=True)
    for q, h in zip(kinds, had): [q.remove(i) for i in set(q) - h - set(out)]      # the file keeps only the finished shapes
    return out
def pile(name, parts):
    """Meshes as separate children of one collection, ready for scatter()."""
    c = hidden(name)
    for i, me in enumerate(parts): h = hidden(f'{name}{i}'); me.make(f'{name}{i}', h) if isinstance(me, Mesh) else put(me.name, me, h); c.children.link(h)
    return c
def pebbles(m, r, p, rad, mat, warm=0):
    """Many small rounded stones in one mesh. p: positions, rad: sizes."""
    n = len(rad); nu, nv = 8, 5; u = np.linspace(0, 2 * pi, nu, endpoint=False); v = np.linspace(-pi / 2, pi / 2, nv); B = np.stack([np.outer(np.cos(u), np.cos(v)), np.outer(np.sin(u), np.cos(v)), np.outer(np.ones(nu), np.sin(v))], -1).reshape(-1, 3); k = r.normal(0, 1, (n, 3)); k2 = r.normal(0, 1, (n, 3)); q = 1 + .13 * np.sin(k @ B.T * 1.7 + r.uniform(0, 6, (n, 1))) + .08 * np.sin(k2 @ B.T * 2.9)
    V_ = B[None] * q[..., None] * r.uniform((1.0, .72, .42), (1.35, 1.0, .75), (n, 3))[:, None]; t = r.normal(0, .16, n)[:, None]; V_[..., 2] += V_[..., 0] * t; a = r.uniform(0, 6.28, n)[:, None]; X = V_[..., 0] * np.cos(a) - V_[..., 1] * np.sin(a); Y = V_[..., 0] * np.sin(a) + V_[..., 1] * np.cos(a); V_ = np.stack([X, Y, V_[..., 2]], -1) * np.asarray(rad)[:, None, None] + np.asarray(p)[:, None]
    i, j = np.meshgrid(np.arange(nu), np.arange(nv - 1), indexing='ij'); f = np.stack([i * nv + j, (i + 1) % nu * nv + j, (i + 1) % nu * nv + j + 1, i * nv + j + 1], -1).reshape(-1, 4); F = (np.arange(n)[:, None, None] * nu * nv + f).reshape(-1, 4); m.raw(V_.reshape(-1, 3), F, mat, np.repeat(r.uniform(0, 1, (n, 2)), nu * nv, 0), True)
def gravelm(t):
    a, b, _ = t.uv().xyz(); P = t.pos(); z = P.xyz()[2] - (L.RING_Z + WZ); n = t.noise(P, 34, 3, .6); c = t.ramp(a, [(0, '5f5a53'), (.22, '8d8577'), (.42, 'b3a48a'), (.60, '7a6a58'), (.72, 'cfc6b4'), (.84, '9a6f50'), (.93, 'e6dfd0'), (1, '4b4a49')]).scale(b * .45 + .62).scale(n * .5 + .75); w = (z + (n - .5) * .06).step(.02, .16, 1, 0)
    return t.pbr(c.scale(1 - w * .45), t.fmix(w, .72, .16), spec=.45)
def twigm(t):
    a, b, _ = t.uv().xyz(); n = t.noise(t.pos(), 22, 3, .6); return t.pbr(t.mix(a, (.20, .145, .095), (.42, .36, .28)).scale(b * .5 + .6).scale(n * .6 + .7), .8)
def gravel():
    """Patches of gravel, thick in the middle and thin at the rim."""
    c = []; mt = material('Gravel', gravelm)
    for i in range(6): r = np.random.default_rng(200 + i); n = (150, 130, 110, 90, 70, 46)[i]; m = Mesh(); a = r.uniform(0, 6.28, n); d = np.abs(r.normal(0, (.42, .50, .36, .55, .45, .6)[i], n)); rad = np.clip(.013 * r.pareto(1.7, n) + .010, .010, .058); pebbles(m, r, np.stack([np.cos(a) * d * 1.35, np.sin(a) * d * .8, rad * .18], 1), rad, mt); c.append(m)
    return pile('gravel', c)
def wrack():
    """What the water leaves behind: small sticks, dark weed, a few white shells."""
    c = []; tm, gm = material('Twig', twigm), material('Weed', lambda t: t.pbr(t.mix(t.uv().xyz()[0], (.030, .034, .012), (.10, .075, .025)), .45, spec=.4)); sh = material('Shell', lambda t: t.pbr(t.mix(t.uv().xyz()[0], (.80, .74, .64), (.62, .40, .30)), .35, spec=.5))
    for i in range(5):
        r = np.random.default_rng(300 + i); m = Mesh()
        for k in range(26): x, y, a, l = r.normal(0, .55), r.normal(0, .13), r.normal(0, .7), r.uniform(.05, .32) * (1.8 if k < 3 else 1); q = np.array([[-1, 0, 0], [-.3, r.normal(0, .06), .02], [.4, r.normal(0, .08), .03], [1, 0, 0]]) * (l, l, .5) @ np.array([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]]) + (x, y, .008); n0 = m.nv; m.tube(q, np.array([1, .9, .7, .35]) * r.uniform(.003, .010) * (1.5 if k < 3 else 1), tm, 4); m.uv[-1][:] = m.uv[-1] * 0 + r.uniform(0, 1, 2)
        for k in range(30): x, y, a = r.normal(0, .5), r.normal(0, .10), r.uniform(0, 6.28); l = r.uniform(.05, .16); s_ = np.linspace(0, 1, 5)[:, None]; q = np.c_[s_ * l, np.sin(s_ * 5 + a) * .02, .006 + .012 * np.sin(s_ * 3.1)]; q = q @ np.array([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]]) + (x, y, 0); e = np.array([-sin(a), cos(a), 0]) * .007; m.grid(np.stack([q - e, q + e], 1), gm, uv=np.full((5, 2, 2), r.uniform(0, 1)))
        p = np.c_[r.normal(0, .6, 7), r.normal(0, .2, 7), np.full(7, .006)]; pebbles(m, r, p, r.uniform(.010, .022, 7), sh); c.append(m)
    return pile('wrack', c)
def tufts(blade, heads):
    """Clumps of beach grass, some with small flowers."""
    c = []
    for i in range(8):
        r = np.random.default_rng(400 + i); n = (120, 90, 150, 70, 110, 90, 60, 130)[i]; h = (.16, .26, .12, .34, .20, .15, .24, .10)[i]; rad = (.13, .10, .20, .09, .16, .14, .10, .24)[i]; m = Mesh(); a, d = r.uniform(0, 6.28, n), np.abs(r.normal(0, rad, n)); p = np.stack([np.cos(a) * d, np.sin(a) * d, 0 * a - .01], 1); out = np.stack([np.cos(a), np.sin(a), 0 * a], 1) + r.normal(0, .5, (n, 3)) * (1, 1, 0); H_ = h * r.uniform(.5, 1.25, n)[:, None]; w = r.uniform(.0035, .0075, n)[:, None]; b = r.uniform(0, 6.28, n); sd = np.stack([np.cos(b), np.sin(b), 0 * b], 1); up = np.array([0, 0, 1.0]); ln = out * H_ * r.uniform(.2, .8, n)[:, None]
        v = np.stack([p - sd * w, p + sd * w, p + ln * .3 + up * H_ * .62 - sd * w * .8, p + ln * .3 + up * H_ * .62 + sd * w * .8, p + ln + up * H_ * .92], 1).reshape(-1, 3); k = np.arange(n)[:, None] * 5; u = r.uniform(0, 1, n); uv = np.stack([np.repeat(u, 5), np.tile([.1, .1, .6, .6, 1], n)], 1); m.raw(v, k + [0, 1, 3, 2], blade, uv, True); m.raw(v, k + [2, 3, 4], blade, uv, True)
        if i in (0, 2, 5, 7): f = np.stack([np.cos(a), np.sin(a), 0 * a], 1)[:22] * (d[:22, None] * .9 + .01) + np.c_[np.zeros((22, 2)), h * r.uniform(.75, 1.2, 22)]; pebbles(m, r, f, np.full(22, .0135), heads[(0, 2, 5, 7).index(i)])
        c.append(m)
    return pile('tufts', c)
LOGS = ((-51.22, .5, -1, 1.1, 1.9), (-60.35, .8, -1, .4, 2.3), (-65.3, .7, -1, 1.3, 1.7), (-70.3, .9, -1, .8, 2.1), (-55.4, .6, 1, 2.2, 2.0), (-63.6, .8, 1, .9, 2.2))      # driftwood: angle, distance from the water line, side, heading, half length
def finish(sh, C, deck, blade, BP, BS, busy, seed=31):
    """Everything that lies on the beach. BP, BS: positions and sizes of the stones that ring.py has spread."""
    for i in D.images:       # the ground does well with small copies of its two pictures, this saves 125 MB on the card
        if '_4k_' in i.name and (ROCKS / i.name.replace('_4k_', '_1k_')).exists(): i.filepath = str(ROCKS / i.name.replace('_4k_', '_1k_'))
    r = np.random.default_rng(seed); BP, BS = np.asarray(BP, float), np.asarray(BS, float); small = BS < .115; keep = ~small | (r.random(len(BS)) < .30); free = lambda p, more=0.0: ~((np.hypot(np.asarray(p)[:, None, 0] - busy[None, :, 0], np.asarray(p)[:, None, 1] - busy[None, :, 1]) < busy[None, :, 2] + more).any(1)); keep &= free(BP) & free(BP, .8 * np.minimum(BS, 1)[:, None]); BP, BS = BP[keep], BS[keep]; BP[np.hypot(BP[:, 0] + 391.4, BP[:, 1] - 275.67) < .3] += (1.04, .60, -.04); big = BS > .30; m = Mesh(); sh.build(m, deck, np.c_[BP[big, :2], BS[big]]); m.make('beach', C)
    BS = np.where(BS > .30, BS * 1.28, BS); rk = pile('riverrocks', scanned('rock_moss_set_01', rockmat('RockA', 'rock_moss_set_01', '1024', 2.3), .30, 6500) + scanned('rock_moss_set_02', rockmat('RockB', 'rock_moss_set_02', '1024', 1.8), .30, 6500)); scatter('stones', BP, rk, BS, rot=r.uniform(0, 6.28, len(BS)), tilt=r.normal(0, .16, (len(BS), 2)), col=C, seed=seed)
    g, d, sg, h, z_ = np.array(LOGS).T; a_ = np.radians(g); x_ = sh.spots(a_, d, sg); scatter('driftwood', at(a_, x_, sh.z(a_, x_) + .05), pile('logs', scanned('dead_tree_trunk_02', rockmat('Driftwood', 'dead_tree_trunk_02', '512', 1.7, (1.0, .92, .82)), .30, 9000)), z_, rot=h, tilt=sh.lean(a_, x_, h), col=C, seed=seed)
    def strew(name, kinds, step, dist, keep, size, flat=True):
        """Lay things along both shores. dist(S, u): distance from the water line at S metres along, u random. keep(x, y, d, S): chance to stay."""
        A_, X_ = [], []
        for sg in (-1, 1): a = np.arange(B0 + .012, B1 - .012, step / L.RING_R) + r.uniform(-.5, .5, len(np.arange(B0 + .012, B1 - .012, step / L.RING_R))) * step / L.RING_R; S_ = a * L.RING_R; d = dist(S_ + 500 * sg, r.normal(0, 1, len(a))); p = at(a, 0, 0); x = sh.spots(a, d, sg); p = at(a, x, 0); k = (r.random(len(a)) < keep(p[:, 0], p[:, 1], d, S_ + 500 * sg)) & free(p) & (x > WALL + WALK + .9) & (x < 25.5); A_.append(a[k]); X_.append(x[k])
        a, x = np.concatenate(A_), np.concatenate(X_); h = r.uniform(0, 6.28, len(a)) if flat != 'along' else a + r.normal(0, .25, len(a)) + pi * r.integers(0, 2, len(a)); scatter(name, at(a, x, sh.z(a, x) + .004), kinds, r.uniform(*size, len(a)), rot=h, tilt=sh.lean(a, x, h) if flat else r.normal(0, .08, (len(a), 2)), col=C, seed=seed); print('INFO', name, len(a), flush=True)
    G = gravel(); strew('gravel_low', G, .55, lambda S_, u: -.75 + .8 * lat(S_ / 8, 3, 1) + .38 * u, lambda X, Y, d, S_: smooth(lat(S_ / 6.5, 9, 2) * 2.4 + .55 + .9 * lat(X / 1.9, Y / 1.9, 13)), (.7, 1.35)); strew('gravel_high', G, .8, lambda S_, u: 1.0 + .9 * lat(S_ / 11, 5, 1) + .55 * u, lambda X, Y, d, S_: smooth(lat(S_ / 5, 2, 6) * 2.4 + .05 + .9 * lat(X / 1.9, Y / 1.9, 14)), (.55, 1.2))
    k = np.flatnonzero(BS > .28); a, x = polar(BP[k]); q = np.repeat(np.arange(len(k)), 2); f = r.uniform(0, 6.28, len(q)); p = BP[k][q, :2] + np.stack([np.cos(f), np.sin(f)], 1) * BS[k][q, None] * .95; a, x = polar(np.c_[p, p[:, :1]]); ok = free(p) & (a > B0) & (a < B1) & (np.abs(sh.dist(a, x)) < 4) & (r.random(len(a)) < .7); a, x = a[ok], x[ok]; h = r.uniform(0, 6.28, len(a)); scatter('gravel_rocks', at(a, x, sh.z(a, x) + .01), G, r.uniform(.6, 1.1, len(a)), rot=h, tilt=sh.lean(a, x, h), col=C, seed=seed); print('INFO gravel_rocks', len(a))
    strew('wrack', wrack(), .75, lambda S_, u: .15 + .55 * lat(S_ / 7, 1, 4) + .16 * u, lambda X, Y, d, S_: smooth(lat(S_ / 9, 4, 3) * 1.5 + .45), (.8, 1.5), 'along')
    heads = [material(f'Bloom{i}', lambda t, c=c: t.mixs(.4, t.node('BsdfDiffuse', Color=c), t.node('BsdfTranslucent', Color=c))) for i, c in enumerate(((.86, .30, .46), (.90, .84, .72), (.92, .62, .08), (.80, .24, .44)))]
    T_ = tufts(blade, heads); [strew(f'tufts{i}', T_, .17, lambda S_, u: 2.55 + .9 * lat(S_ / 5, 7, 8) - np.abs(u) * lo, lambda X, Y, d, S_: smooth((d - .1) / 1.6) * smooth(lat(X / 1.6, Y / 1.6, 9) * 1.5 + .70), (.7, 1.5), False) for i, lo in enumerate((.35, .8, 1.3))]
