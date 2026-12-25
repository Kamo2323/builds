"""Train, boats, aircraft, lift capsule and robot. Run: tools/bl.sh src/vehicles.py [names...]. With names it writes work/veh_wip.blend."""
from core import *
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree
import time
A = np.asarray

# ================================================================ curves, surfaces, blended solids
class Spl:
    """Natural cubic spline through y(x). y may have several columns."""
    def __init__(s, x, y):
        s.x = x = A(x, float); s.y = y = A(y, float); n = len(x); h = np.diff(x); M = np.eye(n); r = np.zeros(y.shape)
        for i in range(1, n - 1):
            M[i, i-1:i+2] = h[i-1], 2 * (h[i-1] + h[i]), h[i]; r[i] = 6 * ((y[i+1] - y[i]) / h[i] - (y[i] - y[i-1]) / h[i-1])
        s.m = np.linalg.solve(M, r)
    def __call__(s, t):
        t = A(t, float); i = np.clip(np.searchsorted(s.x, t) - 1, 0, len(s.x) - 2); h = s.x[i+1] - s.x[i]; a = (s.x[i+1] - t); b = (t - s.x[i])
        if s.y.ndim > 1: h, a, b = h[..., None], a[..., None], b[..., None]
        return s.m[i] * a**3 / (6*h) + s.m[i+1] * b**3 / (6*h) + (s.y[i] / h - s.m[i] * h / 6) * a + (s.y[i+1] / h - s.m[i+1] * h / 6) * b
def ss(a, b, x): return smooth((A(x, float) - a) / (b - a))
def curve(P, n=60):
    """C2 curve through points, even spacing."""
    P = A(P, float); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = Spl(k, P)(np.linspace(0, k[-1], 600)); return even(q, n)
def even(q, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, q[:, k]) for k in range(q.shape[1])], 1)
def loop(P, n=160):
    """Smooth closed curve through points."""
    P = A(P, float); k = len(P); Q = np.concatenate([P[-3:], P, P[:4]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    q = Spl(d, Q)(np.linspace(d[3], d[3 + k], 900)); return even(q, n + 1)[:-1]
def rpoly(P, r=.1, d=.06):
    """Closed polygon with rounded corners, sampled every d."""
    P = A(P, float); n = len(P); o = []; r = np.broadcast_to(r, n)
    for i in range(n):
        a, b, c = P[i-1], P[i], P[(i+1) % n]; la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b); q = min(r[i], la * .49, lc * .49)
        p0, p2 = b + (a - b) / la * q, b + (c - b) / lc * q; t = np.linspace(0, 1, 7 if q > .004 else 2)[:, None]; k = .39
        o.append(p0 * (1-t)**3 + 3 * (p0 + (b - p0) * (1 - k) * 1.0) * t * (1-t)**2 + 3 * (p2 + (b - p2) * (1 - k)) * t**2 * (1-t) + p2 * t**3)
    out = []
    for i in range(n):
        out.append(o[i]); a, b = o[i][-1], o[(i+1) % n][0]; k = int(np.linalg.norm(b - a) / d)
        if k > 1: out.append(a + (b - a) * (np.arange(1, k) / k)[:, None])
    q = np.concatenate(out); keep = np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1e-4; return q[keep]
def rect(u0, u1, v0, v1, r=.1, d=.10): return rpoly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], r, d)
def area(p): x, y = p.T; return .5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
def inside(q, line):
    r = np.zeros(len(q), bool); a, b = line, np.roll(line, -1, 0)
    for i in range(0, len(q), 4000):
        x, y = q[i:i+4000, 0:1], q[i:i+4000, 1:2]; c = (a[:, 1] > y) != (b[:, 1] > y)
        with np.errstate(divide='ignore', invalid='ignore'): X = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
        r[i:i+4000] = (np.sum(c & (x < X), 1) % 2).astype(bool)
    return r
class M(Mesh):
    """Mesh builder that can also carry exact normals."""
    def __init__(s): super().__init__(); s.nr = []; s.ctx = []; s.solid = set()
    def box(s, *a, **k): i = len(s.loops); super().box(*a, **k); s.solid |= set(range(i, len(s.loops)))      # already wound outward
    def ball(s, *a, **k): i = len(s.loops); super().ball(*a, **k); s.solid |= set(range(i, len(s.loops)))
    def raw(s, v, f, m, uv=None, smooth=True, nrm=None):
        f = A(f, int); k = len(s.loops); super().raw(v, f, m, uv, smooth)
        if len(s.loops) > k: s.nr.append(np.zeros((f.size, 3)) if nrm is None else A(nrm, float)[f.ravel()])
    def gridn(s, P, N, m, cu=False, flip=False):
        a, b = P.shape[:2]; i, j = np.meshgrid(np.arange(a if cu else a - 1), np.arange(b - 1), indexing='ij'); k = (i + 1) % a
        f = np.stack([i*b+j, k*b+j, k*b+j+1, i*b+j+1], -1).reshape(-1, 4); s.face(P.reshape(-1, 3), f, N.reshape(-1, 3), m)
    def face(s, p, f, n, m, uv=None):
        """Add faces wound so that they agree with the given normals."""
        c = np.cross(p[f[:, 2]] - p[f[:, 0]], p[f[:, 3]] - p[f[:, 1]]) if f.shape[1] == 4 else np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); d = np.sum(c * n[f].mean(1), 1) < 0
        f = f.copy(); f[d] = f[d][:, ::-1]; s.raw(p, f, m, uv, True, n)
    def orient(s):
        """Turn every part without exact normals so that its faces look toward the open side."""
        v = np.concatenate(s.v); V_ = []; polys = []; k0 = 0
        for o in [s] + [q for q in s.ctx if q is not s and q.v]: V_ += np.concatenate(o.v).tolist(); [polys.extend((l.reshape(-1, int(t[0])) + k0).tolist()) for l, t in zip(o.loops, o.tot)]; k0 = len(V_)
        tree = BVHTree.FromPolygons(V_, polys); ground = [i for i, m in enumerate(s.mats) if m.name[2:] in ('soil', 'floor', 'teak', 'cream')]
        for i, (l, t) in enumerate(zip(s.loops, s.tot)):
            if i in s.solid or np.any(s.nr[i]): continue
            c = int(t[0]); f = l.reshape(-1, c); k = f[np.unique(np.linspace(0, len(f) - 1, 14).astype(int))]; q = v[k]; n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) if c == 4 else np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); g = np.linalg.norm(n, axis=1); vote = 0
            for a, b, w in zip(q.mean(1), n, g):
                if w < 1e-12: continue
                b = V(b / w); h = min(.003, .05 * sqrt(w)); d = [min((tree.ray_cast(V(a) + b * (e * h), b * e, 30.0)[3] or 30.0), 30.0) for e in (1, -1)]; vote += (d[0] - d[1]) / (d[0] + d[1])
            if s.mi[i][0] in ground and np.all(np.abs(n[:, 2]) > .9 * g): vote = n[:, 2].sum()
            if vote < 0: s.loops[i] = f[:, ::-1].ravel(); s.uv[i] = s.uv[i].reshape(-1, c, 2)[:, ::-1].reshape(-1, 2)
    def make(s, name, col=None, loc=None):
        if s.v: s.orient()
        o = super().make(name, col, loc); me = o.data
        if s.nr:
            n = np.concatenate(s.nr)
            if len(n) == len(me.loops): me.normals_split_custom_set(n.astype(np.float32))
            else: print('WARN normals dropped on', name, len(n), len(me.loops))
        return o
class Skin:
    """A curved surface fn(u, v). Panels, holes, glass, seals and light strips are cut from outlines in (u, v)."""
    def __init__(s, fn, sign=1): s.fn = fn; s.sign = sign
    def J(s, q, h=2e-3): q = A(q, float); u, v = q.T; return (s.fn(u+h, v) - s.fn(u-h, v)) / (2*h), (s.fn(u, v+h) - s.fn(u, v-h)) / (2*h)
    def N(s, q): a, b = s.J(q); c = np.cross(a, b) * s.sign; return c / (np.linalg.norm(c, axis=1)[:, None] + 1e-12)
    def P(s, q, off=0): q = A(q, float); p = s.fn(q[:, 0], q[:, 1]); return p if np.ndim(off) == 0 and off == 0 else p + s.N(q) * np.reshape(off, (-1, 1))
    def side(s, q):
        """Unit vectors on the surface that point out of a closed outline."""
        p = s.P(q); t = np.roll(p, -1, 0) - np.roll(p, 1, 0); b = np.cross(t, s.N(q)); b /= np.linalg.norm(b, axis=1)[:, None] + 1e-12
        d = np.roll(q, -1, 0) - np.roll(q, 1, 0); o = np.c_[d[:, 1], -d[:, 0]] * np.sign(area(q)); a, c = s.J(q)
        return b * np.sign(np.sum((a * o[:, :1] + c * o[:, 1:]) * b) + 1e-9)
    def grow(s, q, d):
        """Move an outline outward by d metres measured on the surface."""
        q = A(q, float)
        if d == 0: return q
        b = s.side(q) * d; a, c = s.J(q); aa, cc, ac = np.sum(a*a, 1), np.sum(c*c, 1), np.sum(a*c, 1); x, y = np.sum(a*b, 1), np.sum(c*b, 1); k = aa*cc - ac*ac + 1e-12
        return q + np.c_[(x*cc - y*ac) / k, (y*aa - x*ac) / k]
    def sheet(s, m, line, mat, holes=(), off=0, st=.1, flip=False):
        """Fill an outline, minus holes, with a fine triangle mesh that has exact normals."""
        st = np.broadcast_to(st, 2); lines = [A(line, float)] + [A(h, float) for h in holes]; lo, hi = lines[0].min(0), lines[0].max(0)
        gx = np.arange(lo[0] + st[0] * .5, hi[0], st[0]); gy = np.arange(lo[1] + st[1] * .5, hi[1], st[1]); X, Y = np.meshgrid(gx, gy, indexing='ij'); X = X + (np.arange(len(gy)) % 2) * st[0] * .5
        g = np.c_[X.ravel(), Y.ravel()]; g = g[inside(g, lines[0])]
        for h in lines[1:]: g = g[~inside(g, h)]
        b = np.concatenate(lines); keep = np.ones(len(g), bool)
        for i in range(0, len(g), 3000): keep[i:i+3000] = (((g[i:i+3000, None] - b) / st)**2).sum(2).min(1) > .2
        pts = np.concatenate([b, g[keep]]); e = []; k = 0
        for l in lines: n = len(l); e += [(k + i, k + (i + 1) % n) for i in range(n)]; k += n
        r = delaunay_2d_cdt([tuple(x) for x in pts], e, [], 0, 1e-7, False); q = A([tuple(x) for x in r[0]]); f = A(r[2]); c = q[f].mean(1); ok = inside(c, lines[0])
        for h in lines[1:]: ok &= ~inside(c, h)
        n = s.N(q); m.face(s.P(q) + n * off, f[ok], -n if flip else n, mat, q)
    def rim(s, m, line, mat, out=-1, off=0, r=.005, depth=.03):
        """Rounded edge and side wall along an outline. out=1 for the edge of a panel, -1 for the edge of a hole in it."""
        p, n, b = s.P(line), s.N(line), s.side(line) * out; h = [(0, 0), (.62, .22), (1, 1), (1, depth / r)]; k = .7071
        P = np.stack([p + b * r * x + n * (off - r * y) for x, y in h], 1); N = np.stack([n, (n + b) * k, b, b], 1); m.gridn(P, N, mat, cu=True)
    def panel(s, m, line, mat, holes=(), off=0, gap=.005, r=.006, depth=.035, st=.1):
        """A separate body panel with rounded edges. Holes get rounded edges as well."""
        a = s.grow(line, -gap - r); s.sheet(m, a, mat, [s.grow(h, r) for h in holes], off, st); s.rim(m, a, mat, 1, off, r, depth)
        for h in holes: s.rim(m, s.grow(h, r), mat, -1, off, r, depth)
    def wall(s, m, line, a, b, mat, out=1):
        p, n, d = s.P(line), s.N(line), s.side(line) * out; m.gridn(np.stack([p + n * a, p + n * b], 1), np.stack([d, d], 1), mat, cu=True)
    def bead(s, m, line, w, h, mat, off=0, closed=True, n=4):
        """Raised strip along a line: seals, trims, light lines."""
        a = np.linspace(0, pi, n); pr = np.r_[np.c_[np.cos(a) * w / 2, np.sin(a)**.6 * h], [[-w/2, -h * .6], [w/2, -h * .6]]]; m.sweep(s.P(line, off), pr, mat, up=s.N(line), closed=closed)
    def flat(s, m, line, w, mat, off=0):
        """Flat ribbon along an open line."""
        p, n = s.P(line, off), s.N(line); t = np.gradient(p, axis=0); b = np.cross(t, n); b /= np.linalg.norm(b, axis=1)[:, None] + 1e-12; w = np.broadcast_to(w, len(p))[:, None] / 2
        m.gridn(np.stack([p - b * w, p + b * w], 1), np.stack([n, n], 1), mat)

# blended solids from distance functions
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1-h) + a * h - k * h * (1-h)
def smax(a, b, k): return -smin(-a, -b, k)
def U(k, *f):
    r = f[0]
    for x in f[1:]: r = smin(r, x, k)
    return r
def cap(p, a, b, ra, rb=None):
    a, b = A(a, float), A(b, float); rb = ra if rb is None else rb; d = b - a; h = np.clip((p - a) @ d / (d @ d), 0, 1); return np.linalg.norm(p - a - h[:, None] * d, axis=1) - (ra + (rb - ra) * h)
def ell(p, c, r): q = (p - A(c, float)) / A(r, float); k = np.linalg.norm(q, axis=1); return k * (k - 1) / (np.linalg.norm(q / A(r, float), axis=1) + 1e-9)
def rbox(p, c, h, r, rot=None):
    q = p - A(c, float)
    if rot is not None: q = q @ A(Euler(rot).to_matrix())
    q = np.abs(q) - A(h, float) + r; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def iso(m, fn, lo, hi, h, mat, off=0, flip=False, keep=None):
    """Smooth mesh of fn = off (surface nets, then projected onto the exact surface)."""
    lo = A(lo, float) - 2 * h; n = np.ceil((A(hi, float) + 2 * h - lo) / h).astype(int) + 1; ax = [lo[k] + np.arange(n[k]) * h for k in range(3)]
    Y, Z = np.meshgrid(ax[1], ax[2], indexing='ij'); yz = np.c_[Y.ravel(), Z.ravel()]; G = np.empty(n, np.float32)
    for i in range(0, n[0], 8):
        xs = ax[0][i:i+8]; p = np.concatenate([np.c_[np.full(len(yz), x), yz] for x in xs]); G[i:i+8] = (fn(p) - off).reshape(len(xs), n[1], n[2])
    s = G < 0; c = n - 1; acc = np.zeros((*c, 3), np.float32); cnt = np.zeros(c, np.int16); Q = []
    for a in range(3):
        b, d = (a+1) % 3, (a+2) % 3; sl = lambda k, w: tuple(w if i == k else slice(None) for i in range(3))
        x = s[sl(a, slice(None, -1))] != s[sl(a, slice(1, None))]; I = np.argwhere(x)
        g0, g1 = G[tuple(I.T)], G[tuple((I + np.eye(3, dtype=int)[a]).T)]; e = I.astype(np.float32); e[:, a] += g0 / (g0 - g1); eb, ed = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[d]; q = []
        for o in (0*eb, -eb, -eb-ed, -ed):
            J = I + o; np.clip(J, 0, c - 1, out=J); np.add.at(acc, tuple(J.T), e); np.add.at(cnt, tuple(J.T), 1); q.append(np.ravel_multi_index(J.T, c))
        Q.append(np.stack(q, 1))
    act = np.flatnonzero(cnt.ravel()); idx = np.full(cnt.size, -1); idx[act] = np.arange(len(act)); p = lo + acc.reshape(-1, 3)[act] / cnt.ravel()[act][:, None] * h; f = idx[np.concatenate(Q)]
    def grad(p):
        e = h * .25; return np.stack([(fn(p + e * np.eye(3)[k]) - fn(p - e * np.eye(3)[k])) / (2*e) for k in range(3)], 1)
    e0 = np.concatenate([f[:, i] for i in range(4)] * 2); e1 = np.concatenate([f[:, (i + 1) % 4] for i in range(4)] + [f[:, (i - 1) % 4] for i in range(4)]); ct = np.bincount(e0, minlength=len(p)); ct = np.maximum(ct, 1)
    for _ in range(3):
        if _ < 2: p = p * .4 + .6 * np.stack([np.bincount(e0, p[e1, k], len(p)) / ct for k in range(3)], 1)      # even out the mesh, then pull it back onto the surface
        g = grad(p); st = (fn(p) - off)[:, None] * g / (np.sum(g*g, 1)[:, None] + 1e-6); p = p - np.clip(st, -h * .6, h * .6)
    g = grad(p); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
    if keep is not None: f = f[keep(p[f].mean(1))]; u = np.unique(f); r = np.zeros(len(p), int); r[u] = np.arange(len(u)); p, g, f = p[u], g[u], r[f]
    m.face(p, f, -g if flip else g, mat)

# ================================================================ materials
Z = {}
def prop(t, name): return t.node('Attribute', out='Color', props=dict(attribute_type='OBJECT', attribute_name=name))      # per-object colour that survives instancing
def mats():
    def mk(n, f): Z[n] = material('V_' + n, f)
    def paint(c1, c2, r=.32, coat=1.0, sc=1.1):
        def b(t):
            o = t.ob(); n = t.noise(o, sc, 5); s = t.noise(o.vmul((7, 7, .9)), 1, 4); c = t.mix(n.step(.3, .75), c1, c2); return t.pbr(c, s.step(.25, .8, r - .06, r + .12), coat=coat)
        return b
    mk('white', paint((.79, .775, .745), (.735, .72, .69)))
    mk('satin', paint((.70, .685, .65), (.66, .64, .605), .42, .3))
    mk('grey', paint((.30, .31, .32), (.26, .27, .28), .4, .4))
    mk('dark', lambda t: t.pbr((.022, .024, .028), t.noise(t.ob(), 6, 3).step(.2, .8, .35, .55)))
    mk('rubber', lambda t: t.pbr((.012, .012, .013), .62))
    mk('gold', lambda t: t.pbr((.93, .62, .27), t.noise(t.ob().vmul((3, 3, 14)), 1, 4).step(.2, .8, .14, .28), 1))
    mk('champ', lambda t: t.pbr((.80, .68, .52), t.noise(t.ob().vmul((5, 5, 30)), 1, 4).step(.2, .8, .22, .36), 1))
    mk('steel', lambda t: t.pbr((.80, .81, .82), t.noise(t.ob().vmul((2, 30, 2)), 1, 3).step(.2, .8, .10, .22), 1))
    def glass(tint, base=.055, rough=.0, gain=1.0):
        def b(t):
            c = t.nor().dot(t.inc()).abs(); f = (((1 - c).max(0) ** 5) * (1 - base) + base) * gain
            return t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=rough) if hasattr(bpy.types, 'ShaderNodeBsdfGlossy') else t.node('BsdfAnisotropic', Color=(1, 1, 1), Roughness=rough), f.min(1), tuple(tint) + (1,)      # core.material adds the clear part
        return b
    mk('glass', glass((.50, .59, .60), .10)); mk('clear', glass((.90, .945, .94), .05)); mk('smoke', glass((.30, .36, .39), .09)); mk('rail', glass((.80, .90, .88), .06))
    def warm(c, r=.6, e=.35, var=.08):
        def b(t): n = t.noise(t.ob(), 2.2, 4).step(.25, .8, 1 - var, 1 + var); k = t.vec(*c).scale(n); return t.pbr(k, r, emit=t.vec(c[0] * 1.0, c[1] * .74, c[2] * .48), estr=e)
        return b
    mk('lining', warm((.80, .72, .60), .55, .85)); mk('floor', warm((.44, .34, .25), .35, .55))
    def planks(c1, c2, w, e=0, gap=.05):
        def b(t):
            x, y, _ = t.ob().xyz(); k = x / w; i = k.floor(); f = (k.frac() - .5).abs(); g = t.noise(t.vec(x * 26, y * 1.6, i * 3.7), 1, 5, .6)
            tone = t.white(t.vec(i, (y / 2.1 + i * .37).floor(), 0)); c = t.mix(g.step(.25, .75), c1, c2); c = t.mix(tone * .45, c, (c2[0] * .55, c2[1] * .5, c2[2] * .45)); line = f > .5 - gap
            c = t.mix(line, c, (.035, .03, .027)); return t.pbr(c, g.step(.2, .8, .38, .58), coat=.25, normal=t.bump(1 - line, .003), emit=c if e else None, estr=e)
        return b
    mk('teak', planks((.50, .30, .145), (.36, .195, .085), .075)); mk('wood', lambda t: (lambda g: t.pbr(t.mix(g.step(.3, .7), (.46, .245, .105), (.27, .125, .048)), .28, coat=.8))(t.noise(t.ob().vmul((22, 1.4, 22)), 1, 6, .6)))
    def fabric(c, e=.12):
        def b(t): o = t.ob(); w = t.noise(o, 160, 2); n = t.noise(o, 3, 3).step(.3, .8, .86, 1.1); k = t.vec(*c[:3]).scale(n) if not isinstance(c, str) else prop(t, 'tone').scale(n); return t.pbr(k, .85, normal=t.bump(w, .002, .4), emit=k, estr=e)
        return b
    mk('coral', fabric((.84, .235, .15), .14)); mk('teal', fabric((.05, .36, .37), .14)); mk('cream', fabric((.80, .71, .56), .2)); mk('cloth', fabric('obj', .20))
    for n, q, rg, e in (('skin', 'skin', .5, .10), ('hair', 'hair', .45, .03), ('trouser', 'legs', .8, .08), ('shoe', 'shoe', .5, .05)): mk(n, lambda t, q=q, rg=rg, e=e: t.pbr(prop(t, q), rg, emit=prop(t, q), estr=e))
    def glow(c, s): return lambda t: t.emit(c, s)
    mk('lwarm', glow((1, .74, .44), 7)); mk('lgold', glow((1, .50, .12), 5)); mk('lcyan', glow((.20, .85, 1), 6)); mk('lwhite', glow((1, .96, .88), 16)); mk('lred', glow((1, .07, .04), 7)); mk('lgreen', glow((.08, 1, .30), 5))
    def flash(c, base, peak, T, on, w):      # warning lamps of everything that flies: short flashes, each machine in its own rhythm. Only the lens sees them, so they add no noise
        def b(t):
            q = (t.time() / T + t.rand() * 9).frac() * T; k = 0
            for a in on: k = q.step(a, a + .015) * q.step(a + w + .015, a + w) + k
            return t.emit(c, k * S(t.t, t.n('LightPath').outputs['Is Camera Ray']) * peak + base)
        return b
    mk('lbeacon', flash((1, .07, .04), 1.2, 28, 1.15, (0,), .13)); mk('lstrobe', flash((1, .97, .92), .35, 44, 1.30, (0, .17), .05))
    mk('screen', lambda t: (lambda q: t.pbr((.01, .012, .015), .12, emit=t.mix(t.noise(q, 9, 2).step(.42, .6), (.02, .16, .22), (.15, .75, .85)), estr=.9))(t.ob()))
    mk('solar', lambda t: (lambda q: t.pbr(t.mix(((q[0] * 8).frac() < .04).max((q[1] * 8).frac() < .04), (.012, .02, .045), (.25, .27, .30)), .12, coat=1))(t.ob().xyz()))
    mk('leaf', lambda t: (lambda n: t.pbr(t.mix(n, (.055, .16, .03), (.16, .30, .055)), .5, emit=(.06, .14, .02), estr=.12))(t.noise(t.ob(), 9, 2).step(.3, .7)))
    for n, c in (('fcoral', (.90, .22, .16)), ('fpink', (.86, .14, .36)), ('fwhite', (.88, .84, .78)), ('fyellow', (.93, .60, .06)), ('fviolet', (.36, .13, .56))): mk(n, lambda t, c=c: t.pbr((lambda n: t.mix(n, c, tuple(min(1, q * 1.35 + .04) for q in c)))(t.noise(t.ob(), 14, 1).step(.35, .65)), .55, emit=c, estr=.08))
    for n, c in (('orange', (.90, .33, .035)), ('lemon', (.92, .70, .07)), ('apple', (.62, .045, .03)), ('lime', (.34, .52, .06))): mk(n, lambda t, c=c: t.pbr(c, .32, normal=t.bump(t.noise(t.ob(), 90, 2), .002, .3)))
    mk('lip', lambda t: t.pbr((.46, .17, .14), .5)); mk('eye', lambda t: t.emit((.55, .95, 1), 3.2)); mk('rubber2', lambda t: t.pbr((.010, .012, .016), .08, coat=1)); mk('tank', lambda t: t.pbr((.10, .42, .44), .10, coat=1, emit=(.10, .42, .44), estr=.10))
    mk('soil', lambda t: t.pbr((.05, .032, .02), .9))
    def sail(t):
        x, y, z = t.uv().xyz(); c = t.nor().dot(t.inc()).abs(); f = ((1 - c).max(0) ** 5) * .9 + .06; w = t.noise(t.vec(x * .5, y * 3, 0), 1, 3).step(.3, .7, .92, 1.05); q = x + y * 1.15
        k = t.mix(x.step(0, 7), (.52, .78, .80), (.88, .86, .82)); band = ((q - 9.6).abs() < .55).max((q - 10.75).abs() < .22); k = t.mix(band, k, tone(t).scale(1.1)).scale(w); fine = (x * 9).frac() < .06; k = t.mix(fine * .5, k, (.75, .55, .28))
        body = t.mixs(.55, t.pbr(k, .4), t.node('BsdfTranslucent', Color=k)); return t.mixs(f.min(1), body, t.node('BsdfAnisotropic', Color=(1, 1, 1), Roughness=.08)), .60 + f * .40 + band * .15, (.95, .97, .98, 1)
    mk('net', lambda t: (lambda q: (t.pbr((.62, .60, .56), .7), ((q[0] * 14).frac() < .30).max((q[1] * 14).frac() < .30), None))(t.ob().xyz()))
    def dye(t):          # the colour set on the boat. Boats that other parts place without a colour choose one of four by where they lie, else they would be black
        c = t.node('Attribute', out='Color', props=dict(attribute_type='INSTANCER', attribute_name='tone')); g = (t.objloc().xyz()[1] * .37).frac(); d = t.mix(g < .20, (.05, .17, .52), (.80, .19, .11)); d = t.mix((g > .20) * (g < .50), d, (.03, .33, .36)); d = t.mix(g > .80, d, (.90, .50, .06)); return t.mix(c.dot((1, 1, 1)) < .003, c, d)
    def hullp(c, z0, top=9.0, w1=(.79, .775, .745)):          # paint with a dark bottom, a pale boot stripe, a dirty band just above the water, scuffs and drips. top: height up to which the colour of this boat goes
        def b(t):
            p = t.ob(); x, y, z = p.xyz(); n = t.noise(p, 1.1, 5).step(.3, .75); s_ = t.noise(p.vmul((7, 5, .55)), 1, 4, .6); q = t.noise(p.vmul((4, 1.1, 16)), 1, 4, .65); r = t.noise(p.vmul((3, 2.2, 5)), 1, 5, .65)
            k = t.mix(n, w1, tuple(v * .93 for v in w1)); k = t.mix(z < top, k, dye(t)); k = t.mix((z < z0 + .085) * (z > z0 + .040), k, (.86, .84, .79)); k = t.mix(z < z0 + .040, k, c)
            lim = z0 + r * .30; k = t.mix(z.step(z0 + .30, z0 + .02) * r.step(.35, .62) * .62, k, (.105, .110, .055)); k = t.mix(s_.step(.52, .78) * z.step(.02, .5) * .38, k, (.30, .25, .18)); k = t.mix(q.step(.66, .74) * z.step(z0 + .08, z0 + .3) * .45, k, (.16, .15, .14))
            wet = z < z0 + .05 + r * .12; k = t.mix(wet * .55, k, k.scale(.45)); return t.pbr(k, t.fmix(wet, q.step(.25, .8, .22, .42), .06), coat=1)
        return b
    mk('hullteal', hullp((.012, .055, .07), .075, .50)); mk('hullcoral', hullp((.13, .035, .025), .055)); mk('hulldark', hullp((.02, .035, .06), .06, .52)); mk('rope', lambda t: (lambda p: t.pbr(t.mix(t.noise(p, 40, 2).step(.35, .65), (.62, .54, .40), (.42, .35, .25)), .85))(t.ob())); mk('fender', lambda t: (lambda p: t.pbr(t.mix(t.noise(p, 5, 4).step(.4, .75) * .5, (.045, .085, .16), (.20, .19, .17)), .42, coat=.4))(t.ob()))
    # aircraft: seams, windows and stripes come from the position (or from the wing coordinates), so they stay sharp at any distance
    def tone(t, name='tone'): return t.node('Attribute', out='Color', props=dict(attribute_type='INSTANCER', attribute_name=name))      # colour of this one machine, set on its instance
    mk('sail', sail)
    def rr(u, v, cu, cv, hu, hv, r): a = (u - cu).abs() - (hu - r); b = (v - cv).abs() - (hv - r); return (a.max(0) ** 2 + b.max(0) ** 2).sqrt() + a.max(b).min(0) - r      # distance to a rounded window
    def streak(t, p, s=1.0): return t.noise(p.vmul((5.5 * s, .55 * s, 5.5 * s)), 1, 4, .6)
    WHITE, WHITE2, GRAPH, PEARL = (.80, .785, .755), (.75, .735, .705), (.040, .046, .055), (.74, .735, .72)
    def craft(big):
        def b(t):
            p = t.ob(); x, y, z = p.xyz(); ax = x.abs(); back = t.node('NewGeometry', out='Backfacing'); tn = tone(t); u = y + z * .28
            def corner(a, b_, r): a, b_ = a + r, b_ + r; return (a.max(0) ** 2 + b_.max(0) ** 2).sqrt() + a.max(b_).min(0) - r
            if big:
                dw = corner(4.98 - u, .10 + (y - 5.0) * .085 - z, .16); i = ((y + 3.29) / .92).floor(); wy = (y + 3.29) - (i + .5) * .92; d1 = rr(wy, z, 0, .47, .27, .33, .15).max(-3.29 - y).max(y - 4.07); roof = rr(ax, y, 0, 3.6, .40, .95, .16).max(1.0 - z); d2 = roof
                band = corner(-3.55 - y * 1.0, (z - .47).abs() - .40, .30).max(y - 5.2); black = (dw < .07).max(band < 0).max(d2 < .05); e = z - (-.52 + 1.52 * y.step(-1.2, -6.2)); wa = .07 + .22 * y.step(1.5, -5.5); dr = [rr(y, z, 4.52, .10, .44, 1.02, .16)]; gears = [rr(ax, y, .0, -.75, .62, .80, .08), rr(ax, y, 0, 5.4, .24, .60, .06)]; rings = (6.6, 2.5, -.4, -3.9, -5.6); vent = rr(y, z, -4.35, .02, .36, .11, .04); lw = .011
            else:
                dw = corner(1.64 - u, .03 + (y - 1.6) * .085 - z, .12); d1 = rr(u, z, 1.15, .40, .40, .34, .13).min(rr(u, z, .22, .42, .44, .32, .13)); d2 = rr(ax, y, 0, 1.52, .30, .20, .10).max(.8 - z)
                black = (dw.min(d1) < .055).max(d2 < .04); e = z - (-.33 + 1.02 * y.step(-.5, -3.7)); wa = .045 + .15 * y.step(1.2, -3.2); dr = [rr(u, z, 1.15, .14, .47, .68, .15), rr(u, z, .20, .16, .49, .66, .15)]; gears = [rr(ax, y, 0, -.05, .44, .50, .06), rr(ax, y, 0, 2.55, .16, .42, .05)]; rings = (2.95, -1.05, -2.75); vent = rr(y, z, -1.62, .30, .24, .075, .03); lw = .0085
            g = (dw.min(d1).min(d2) < 0) * 1.0; n = t.noise(p, 1.3, 4); s = streak(t, p); low = e < 0
            k = t.mix(n.step(.3, .75), WHITE, WHITE2); c0 = y + ax * (.95 if big else 1.1); chev = ((c0 > (.9 if big else .55)) * (c0 < (2.5 if big else 1.40))).max((c0 > (2.85 if big else 1.58)) * (c0 < (3.25 if big else 1.82))).max((c0 < (-4.4 if big else -2.35)) * (c0 > (-4.8 if big else -2.62)))      # stripes that run across the belly
            k = t.mix(low, k, t.mix(chev * 1.0, PEARL, tn)); k = t.mix((e > 0) * (e < wa), k, tn)
            ln = 0
            for q in rings: ln = ((y - q).abs() < lw).max(ln)
            for q in dr: ln = (q.abs() < lw).max(ln)
            seam = ln * (1 - black)
            for q in gears: seam = seam.max(((q.abs() < lw) + (ax < lw) * (q < 0)) * (z < -.2))
            k = t.mix(seam.min(1) * .72, k, t.mix(low, (.07, .07, .072), (.19, .195, .20)))
            lou = (vent < 0) * 1.0; k = t.mix(lou, k, t.mix((z * (26 if big else 34)).frac() < .62, (.20, .20, .205), (.006, .006, .007)))
            dirt = s.step(.46, .74) * (z.step(.35, -.55) * .55 + y.step(1, -4) * .25); k = t.mix(dirt * .5, k, t.mix(low, (.33, .28, .22), (.105, .098, .088))); k = t.mix(black, k, (.010, .011, .014))
            c = t.nor().dot(t.inc()).abs(); f = (((1 - c).max(0) ** 5) * .9 + .085).min(1); gl = t.node('BsdfAnisotropic', Color=(1, 1, 1), Roughness=0); warm_ = t.vec(.74, .70, .62)
            body = t.mixs(back, t.pbr(k, t.fmix(black, s.step(.25, .8, .24, .42), .07), coat=1), t.pbr(warm_, .6, emit=t.vec(.80, .60, .40), estr=.5)); return t.mixs(g, body, gl), t.fmix(g, 1, f), (.27, .32, .35, 1)
        return b
    mk('fa', craft(False)); mk('fb', craft(True))
    def wingp(flaps, tips, span, chord, under=(.74, .73, .71)):
        """Wing paint. uv: metres along the span, place along the chord with the sign of the side."""
        def b(t):
            q = t.uv().xyz(); s, v = q[0], q[1]; c = v.abs(); lo = v < 0; tn = tone(t); n = t.noise(t.ob(), 1.4, 4); st = t.noise(t.vec(s * 7, c * chord * .8, lo * 9), 1, 4, .6); w = .009 / chord
            k = t.mix(n.step(.3, .75), WHITE, WHITE2); k = t.mix(lo, k, under); bay = (s / .58).floor(); k = t.mix(t.white(t.vec(bay, (c > .42), lo)) * .10, k, (.45, .45, .46)); k = t.mix((s + c * chord * .55) > tips, k, tn)
            ln = ((s / .58).frac() < .018 / .58) * (c > .10) * (c < .70) * .45; ln = ln.max(((c - .10).abs() < w * .6) * .6).max(((c - .42).abs() < w * .6) * .4); hg = 0
            for a, b_ in flaps: hg = ((((c - .715).abs() < w * 1.5) * (s > a) * (s < b_)).max((((s - a).abs() < .012).max((s - b_).abs() < .012)) * (c > .715))).max(hg)
            k = t.mix(ln, k, (.10, .10, .105)); k = t.mix(hg * .85, k, (.03, .03, .032)); k = t.mix(st.step(.48, .75) * c.step(.12, .9) * t.fmix(lo, .16, .30), k, (.30, .26, .21)); edge = c < .032; k = t.mix(edge, k, (.36, .37, .385))
            return t.pbr(k, t.fmix(edge, st.step(.25, .8, .24, .42), .30), edge * .9, coat=1 - edge)
        return b
    mk('wing_a', wingp(((.55, 1.75), (1.80, 3.02)), 2.62, 3.1, 1.1)); mk('wing_b', wingp(((5.95, 6.5),), 6.35, 7.6, 1.5)); mk('wing_c', wingp((), 9, 2, .7))
    def tail(t):
        q = t.uv().xyz(); s, v = q[0], q[1]; c = v.abs(); tn = tone(t); n = t.noise(t.ob(), 1.6, 4); d = s - c * .55; k = t.mix(d > .30, t.mix(n.step(.3, .75), WHITE, WHITE2), tn); k = t.mix((d > .17) * (d < .23), k, tn); hg = ((c - .66).abs() < .012) * (s > .30); k = t.mix(hg, k, (.03, .03, .032)); k = t.mix(c < .035, k, (.36, .37, .385)); st = streak(t, t.ob()); return t.pbr(k, st.step(.25, .8, .24, .42), coat=1)
    mk('tail', tail); mk('pylon', lambda t: (lambda p: t.pbr(t.mix(streak(t, p).step(.5, .75) * .35, t.mix(t.noise(p, 1.4, 4).step(.3, .75), WHITE, WHITE2), (.36, .31, .25)), streak(t, p).step(.25, .8, .24, .42), coat=1))(t.ob()))
    def duct(t):
        p = t.ob(); x, y, z = p.xyz(); s = t.noise(p.vmul((3, 3, .8)), 1, 4); k = t.mix(s.step(.3, .75), WHITE, WHITE2); k = t.mix((z < -.14) * (z > -.27), k, tone(t)); k = t.mix(z < -.285, k, GRAPH); ln = ((z - .165).abs() < .009).max((z + .055).abs() < .007); k = t.mix(ln * .7, k, (.07, .07, .072)); return t.pbr(t.mix(s.step(.5, .8) * .25, k, (.32, .28, .22)), s.step(.25, .8, .24, .42), coat=1)
    mk('duct', duct); mk('liner', lambda t: (lambda z: t.pbr(t.mix((z > -.02) * (z < .13), (.060, .064, .070), (.20, .205, .21)), .45, coat=.3))(t.ob().xyz()[2]))
    mk('carbon', lambda t: (lambda p: t.pbr((.030, .033, .038), t.noise(p.vmul((9, 9, 2)), 1, 3).step(.2, .8, .28, .46), coat=.6))(t.ob())); mk('spin', lambda t: (lambda z: t.pbr(t.mix((z > .09) * (z < .125), (.045, .050, .058), (.85, .84, .80)), .22, coat=1))(t.ob().xyz()[2]))
    def disc(t):          # seven blades smeared over a quarter turn: a grey veil, brighter toward the hub, with soft sectors that jump from frame to frame
        p = t.ob(); x, y, z = p.xyz(); r = (x * x + y * y).sqrt(); a = y._m('ARCTAN2', x) * (7 / (2 * pi)) + t.time() * 11.1; w = ((a + r * .55).frac() - .5).abs() * 2; n = t.noise(t.vec(r * 34, 0, 0), 1, 2).step(.2, .8, .90, 1.10); tip = (r > .795) * (r < .835)
        return t.pbr(t.mix(tip, (.085, .090, .10), (.90, .56, .07)), .36), (r.step(.15, .86, .74, .44) * n * w.step(.1, .9, .80, 1.12)).min(1), None
    mk('disc', disc); mk('strut', lambda t: t.pbr((.30, .305, .31), .35, .6)); mk('mark', lambda t: t.pbr(tone(t), .35, coat=1)); mk('ink', lambda t: t.pbr((.035, .040, .050), .35, coat=1)); mk('mark2', lambda t: t.pbr((.86, .85, .82), .35, coat=1))
    # train paint: white shell, coloured doors and ends, dark skirt, road dirt that climbs from below
    def tpaint(head):
        def b(t):
            p = t.ob(); x, y, z = p.xyz(); tn = tone(t); n = t.noise(p, 1.1, 4); s = t.noise(p.vmul((9, .5, 9)), 1, 4, .6); r = t.noise(p.vmul((5, 6, .7)), 1, 4, .6); k = t.mix(n.step(.3, .75), WHITE, WHITE2)
            if head: zq = .34 + .62 * y.step(-3.5, 6.2) + .55 * y.step(6.0, 8.6); col = (z < zq).max(y + z * .22 < -7.35); pin = ((z - zq - .055).abs() < .018) * (y + z * .22 > -7.35)
            else: q = y.abs() - z * .22; col = (z < .34).max(q > 7.0); pin = ((z - .395).abs() < .018) * (q < 7.0)
            k = t.mix(col, k, tn); k = t.mix(pin, k, (.93, .62, .27)); k = t.mix((z < -.02) * 1.0, k, GRAPH); d = (r.step(.42, .78) * z.step(1.0, -.2) * .55 + s.step(.45, .8) * z.step(2.9, 3.6) * .55 + r.step(.5, .8) * .10).min(1)
            return t.pbr(t.mix(d * .6, k, (.27, .235, .19)), s.step(.25, .8, .22, .40) + d * .25, coat=1)
        return b
    mk('tbody', tpaint(False)); mk('tbody_h', tpaint(True)); mk('tdoor', lambda t: (lambda p: t.pbr(t.mix(t.noise(p.vmul((5, 6, .7)), 1, 4).step(.45, .8) * p.xyz()[2].step(1.2, .3) * .4, tone(t), (.27, .235, .19)), .30, coat=1))(t.ob())); mk('tglass', glass((.37, .445, .47), .125))
    # balloons, airship, ferry, drone
    def silk(kind):
        def b(t):
            x, y, z = t.ob().xyz(); a = (y._m('ARCTAN2', x) / (2 * pi) + 1) * 20; i = a.floor(); f = a.frac(); tn = tone(t); w = t.vec(.90, .86, .77); d = tn.scale(.42); h = z / 20.7
            if kind == 'a': j = ((i / 4).frac() * 4).floor(); k = t.mix(j < 2, w, tn); k = t.mix((h - .56 - (i / 2).frac() * .06).abs() < .045, k, d); k = t.mix((h - .56 - (i / 2).frac() * .06).abs() < .012, k, w); k = t.mix(h > .90, k, d)
            else: j = (((i + (h * 15).floor() + .5) / 3).frac() * 3).floor(); k = t.mix(j < 1, t.mix(j < 2, d, w), tn); k = t.mix((h < .10).max(h > .92), k, tn)
            k = t.mix(((f - .5).abs() > .475) * .5, k, k.scale(.45)); return t.mixs(.42, t.pbr(k, .55, coat=.15), t.node('BsdfTranslucent', Color=k))
        return b
    mk('silk_a', silk('a')); mk('silk_b', silk('b')); mk('silk_s', lambda t: t.pbr(tone(t).scale(.5), .7)); mk('wicker', lambda t: (lambda q: t.pbr(t.mix(((q[2] * 14).frac() > .5) * 1.0, (.42, .25, .11), (.28, .155, .06)), .8))(t.ob().xyz())); mk('flame', lambda t: t.emit((1, .52, .16), 9)); mk('parcel', lambda t: t.pbr(tone(t), .5))
    def shipskin(t):
        p = t.ob(); x, y, z = p.xyz(); tn = tone(t); n = t.noise(p, .10, 4); k = t.mix(n.step(.3, .75), (.82, .81, .78), (.74, .73, .70)); e = z + 5.5 + y.step(20, -58) * -9; k = t.mix(e < 0, k, tn); k = t.mix((e > .5) * (e < 1.3), k, tn); a = (z._m('ARCTAN2', x) / (2 * pi) + 1) * 26; ln = (((y / 5.8).frac() - .5).abs() > .487).max((a.frac() - .5).abs() > .485); k = t.mix(ln * .30, k, (.30, .30, .31))
        top = (z > 10.4) * (y.abs() < 34); cell = ((x / 1.7).frac() < .07).max((y / 2.6).frac() < .05); k = t.mix(top, k, t.mix(cell, (.020, .030, .060), (.32, .34, .37))); return t.pbr(k, t.fmix(top, .38, .12), coat=.6)
    mk('hullship', shipskin); mk('fin', lambda t: t.pbr(t.mix(t.uv().xyz()[0] > 6.5, WHITE, tone(t)), .35, coat=.6))
    def gondola(t):      # a band of dark glass with a warm cabin behind it, the lower half fuller than the upper
        x, y, z = t.ob().xyz(); c = y / 1.6; band = (z > -14.9) * (z < -12.9); r = t.white(t.vec(c.floor(), 1, 0)); w = band * ((c.frac() - .5).abs() < .465) * ((z + 13.75).abs() > .05)
        return t.pbr(t.mix(w, t.mix((z + 15.25).abs() < .10, WHITE, tone(t)), (.014, .020, .026)), .10, coat=1, emit=(1, .74, .46), estr=w * (r * .07 + .05) * z.step(-14.9, -13.2, .5, 1.25))
    mk('gondola', gondola)
    mk('ferryhull', lambda t: (lambda z: t.pbr(t.mix(z < 2.2, WHITE, t.mix(z < .5, tone(t), (.03, .035, .04))), .28, coat=1))(t.ob().xyz()[2])); mk('shipglass', lambda t: (lambda q: t.pbr(t.mix((q[0] / 1.5).frac() < .07, (.012, .018, .024), (.75, .74, .71)), .08, coat=1))(t.uv().xyz()))
    def disc_s(t): q = t.noise(t.ob(), 3, 1); return t.pbr((.10, .105, .115), .4), .34, None
    mk('disc_s', disc_s)

# ================================================================ people and small props
def hide(name): c = hidden(name); c.use_fake_user = True; return c
def place(col, data, loc=(0, 0, 0), rot=0, color=None, scale=None, name=None):
    o = put(name or data.name, data, col, loc, rot if np.ndim(rot) else (0, 0, rot), scale)
    if color is not None: o['tone'] = [float(x) for x in color[:3]]
    return o
def store(m, name): o = m.make(name); d = o.data; D.objects.remove(o); return d
SKIN = [(.66, .40, .28), (.42, .225, .145), (.72, .48, .36), (.24, .125, .08), (.55, .33, .215)]; HAIR = [(.02, .014, .010), (.055, .028, .015), (.17, .09, .038), (.36, .22, .10), (.03, .022, .02)]
LEGS = [(.055, .07, .11), (.52, .45, .35), (.12, .13, .14), (.62, .60, .55), (.18, .13, .09)]; SHOE = [(.75, .73, .70), (.05, .04, .035), (.28, .15, .075)]
CLOTH = [(.78, .70, .56), (.80, .24, .15), (.05, .33, .36), (.88, .56, .12), (.20, .30, .50), (.74, .40, .38), (.33, .44, .24), (.80, .79, .76), (.55, .28, .44), (.09, .16, .30)]
def person(name, pose='stand', dress=False, hair='short', long=True, vox=.021, seed=0):
    """Simple figure facing +Y, feet or floor at z=0. Clothes, skin and hair are separate smooth shells."""
    s = -1 if seed % 2 else 1; sit = pose == 'sit'; L_, R_ = -1, 1; k = .86 if dress else 1.0; m = M(); J = {}
    for q in (-1, 1):
        if sit: J[q] = [(q*.095, 0, .50), (q*.115, .44, .53), (q*.115, .47 + .06*q*s, .09), (q*.17*k, -.10, 1.015), (q*.225, -.03, .765), (q*.12, .21, .665)]
        else: J[q] = [(q*.09, 0, .93), (q*(.095 - .02*dress), .03 + .03*q*s, .51), (q*.10, -.02 + .05*q*s, .09), (q*.172*k, -.01, 1.415), (q*.222, -.045, 1.16), (q*.208, .05, .92)]
        if pose == 'hold' and q == s: J[q][4:] = [(q*.31, .13, 1.29), (q*.27, .30, 1.50)]
        if pose == 'rail': J[q][4:] = [(q*.190, .045, 1.17), (q*.13, .27, 1.10)]
        if pose == 'point' and q == s: J[q][4:] = [(q*.29, .20, 1.36), (q*.25, .46, 1.46)]
    ty = -.05 if sit else 0; tz = .50 if sit else .93; hd = A((0, (-.085 if sit else .015), (1.245 if sit else 1.645)))
    def torso(p, i=0):
        a = ell(p, (0, ty*.9 - .005, tz + .375), (.158*k + i, .108 + i, .19 + i)); b = ell(p, (0, ty*.5, tz + .17), (.128*k + i, .095 + i, .17 + i)); c = ell(p, (0, 0, tz + .03), (.155 + i, .115 + i, .125 + i)); d = cap(p, J[-1][3], J[1][3], .052*k + i); nk = A((0, ty*1.7 - .012, tz + .555)); e = np.minimum(*[cap(p, nk, A(J[q][3]) * (.62, 1, 1) + (0, 0, .012), .040 + i, .046 + i) for q in (-1, 1)]); return U(.06, a, b, c, d, e)
    def arms(p, i=0, to=2):
        r = []
        for q in (-1, 1): a, b, c = J[q][3:]; r.append(U(.02, cap(p, a, b, .054*k + i, .042*k + i), *([cap(p, b, c, .042*k + i, .030*k + i)] if to == 2 else [])))
        return np.minimum(*r)
    def legs(p, i=0): return np.minimum(*[U(.03, cap(p, J[q][0], J[q][1], .083 + i, .058 + i), cap(p, J[q][1], J[q][2], .056 + i, .040 + i)) for q in (-1, 1)])
    def top(p):
        a = U(.035, torso(p, .008), arms(p, .008, 2 if long else 1)); a = smax(a, tz - .06 - p[:, 2], .01)
        return a
    def low(p):
        if dress:
            if sit: return U(.08, ell(p, (0, 0, .53), (.175, .15, .12)), cap(p, (-.07, .05, .53), (-.09, .47, .52), .095, .085), cap(p, (.07, .05, .53), (.09, .47, .52), .095, .085), cap(p, (0, .1, .52), (0, .50, .42), .09, .10))
            z = p[:, 2]; r = .135 + .15 * np.clip((1.12 - z) / .72, 0, 1)**1.15 + .012 * np.sin(np.arctan2(p[:, 1], p[:, 0]) * 9) * np.clip((1.0 - z) / .5, 0, 1); f = (np.hypot(p[:, 0], (p[:, 1] - .005) * 1.2) - r) * .85; return smax(smax(f, z - 1.12, .03), .42 - z, .02)
        a = U(.05, legs(p, .010), ell(p, (0, 0, tz + .02), (.160, .118, .12))); return smax(smax(a, p[:, 2] - tz - .06, .01), .075 - p[:, 2], .008)
    def skin(p):
        h = U(.03, ell(p, hd, (.073, .090, .108)), ell(p, hd + (0, .022, -.055), (.052, .066, .066)), cap(p, hd + (0, .086, .004), hd + (0, .106, -.024), .008, .013)); ear = np.minimum(*[ell(p, hd + (q*.075, -.004, -.012), (.012, .021, .032)) for q in (-1, 1)])
        n = cap(p, hd + (0, -.022, -.07), (0, ty*1.6 - .012, tz + .53), .049, .056); r = U(.02, h, n, ear)
        for q in (-1, 1): e, w = A(J[q][4]), A(J[q][5]); d = (w - e) / np.linalg.norm(w - e); r = U(.015, r, ell(p, w + d * .065, (.030, .042, .058)))
        if not long: r = np.minimum(r, arms(p))
        if dress: r = np.minimum(r, legs(p, -.008))
        return r
    def hr(p):
        q = p - hd; e = ell(p, hd + (0, -.010, .014), (.086, .104, .116)); c = q[:, 1] * .80 - q[:, 2] * .60 - (.016 if hair == 'short' else .030); r = smax(e, c, .012)
        if hair == 'bun': r = U(.02, r, ell(p, hd + (0, -.115, .055), (.045, .042, .045)))
        if hair == 'long': r = U(.03, r, ell(p, hd + (0, -.072, -.11), (.082, .050, .17)))
        return smax(r, -q[:, 2] - (.27 if hair == 'long' else .030 if hair == 'short' else .062), .015)
    lo, hi = (-.42, -.35, 0), (.42, .62, 1.9)
    iso(m, top, (-.42, -.3, tz - .1), (.42, .55, tz + .62), vox, Z['cloth']); iso(m, low, lo, (.42, .62, tz + .22), vox, Z['cloth'] if dress else Z['trouser']); iso(m, skin, lo, hi, vox, Z['skin']); iso(m, hr, hd - (.15, .2, .35), hd + (.15, .15, .2), vox * .8, Z['hair'])
    for q in (-1, 1):
        a = A(J[q][2]); iso(m, lambda p: smax(U(.03, ell(p, a + (0, .055, -.045), (.043, .125, .045)), cap(p, a + (0, -.01, -.03), a + (0, -.01, .03), .045)), .004 - p[:, 2], .006), a - (.08, .12, .1), a + (.08, .22, .1), vox * .8, Z['shoe'])
    if vox < .02:      # simple face
        for q in (-1, 1): m.ball(hd + (q*.031, .0815, .008), .0095, Z['dark'], 10, .8); m.tube([hd + (q*x, .0855 - .012 * (x / .045)**2, .030 + .004 * sin(x / .045 * 2.4)) for x in (.017, .031, .045)], [.0022, .003, .0018], Z['hair'], 6)
        m.tube([hd + (x, .0885 - 6 * x * x, -.056 + 5 * x * x) for x in (-.020, -.010, 0, .010, .020)], [.002, .0042, .0046, .0042, .002], Z['lip'], 6)
    return store(m, name)
FOLK = {}
KINDS = dict(a=dict(pose='stand', hair='short'), b=dict(pose='rail', dress=True, hair='bun', long=False), c=dict(pose='hold', hair='short', long=False, seed=1), d=dict(pose='hold', dress=True, hair='long'), s1=dict(pose='sit', hair='short'), s2=dict(pose='sit', dress=True, hair='long', long=False), s3=dict(pose='sit', hair='bun', seed=1), g=dict(pose='point', hair='long', long=False))
def folk(fine=''):
    for k in KINDS:
        if 'p_' + k not in FOLK: FOLK['p_' + k] = person('p_' + k, vox=.031, **KINDS[k])
    for k in fine.split():
        if 'f_' + k not in FOLK: FOLK['f_' + k] = person('f_' + k, vox=.018, **KINDS[k])
def hat(col, loc, rot=0, tone=(.80, .62, .36), sit=True):
    if 'hat' not in D.meshes:
        m = M(); m.revolve([(.205, .004), (.20, .010), (.15, .004), (.108, .010), (.103, .050), (.092, .086), (.06, .102), (0, .106)], Z['cloth'], n=36, sy=1.12); m.revolve([(0, .02), (.10, -.002), (.15, -.004), (.20, .000), (.205, .004)], Z['cloth'], n=36, sy=1.12); m.revolve([(.110, .014), (.112, .024), (.108, .040)], Z['coral'], n=36, sy=1.12); store(m, 'hat')
    c, q = cos(rot), sin(rot); y, z = (-.10, 1.300) if sit else (.0, 1.70); return place(col, D.meshes['hat'], (loc[0] - y * q, loc[1] + y * c, loc[2] + z), (radians(-5), 0, rot), tone)
def who(col, rnd, kind, loc, rot=0, color=None, size=None):
    s = size or rnd.uniform(.95, 1.05) * (.95 if kind[-1] in 'bdg' or kind.endswith('s2') else 1.02); o = place(col, FOLK[kind], loc, rot, color or rnd.choice(CLOTH), s); o['skin'], o['hair'], o['legs'], o['shoe'] = [list(rnd.choice(x)) for x in (SKIN, HAIR, LEGS, SHOE)]; return o
def seat_mesh(name='seat', w=.25):
    if name in D.meshes: return D.meshes[name]
    m = M(); B = (radians(-13), 0, 0)
    iso(m, lambda p: U(.05, rbox(p, (0, .06, .42), (w - .02, .23, .065), .06), rbox(p, (0, -.19, .73), (w - .025, .055, .31), .05, B), rbox(p, (0, -.262, 1.07), (w * .62, .05, .095), .045, B)), (-w, -.4, .3), (w, .35, 1.25), .046, Z['cloth'])
    iso(m, lambda p: U(.04, rbox(p, (0, .04, .365), (w, .25, .04), .035), rbox(p, (0, -.248, .74), (w, .032, .38), .03, B)), (-w, -.45, .28), (w, .35, 1.2), .046, Z['white'])
    m.revolve([(.0, .34), (.07, .33), (.045, .22), (.05, .04), (.16, .015), (.16, 0)][::-1], Z['steel'], n=16); return store(m, name)
def flowers(m, rnd, pts, r=.05, cols=('fcoral', 'fpink', 'fwhite', 'fyellow'), leaf=2, up=.6):
    """Small open blossoms and leaves on the given points."""
    for p in pts:
        p = A(p, float); n = A((rnd.gauss(0, .5), rnd.gauss(0, .5), up + rnd.random())); n /= np.linalg.norm(n); a = np.cross(n, (.3, .8, .1)); a /= np.linalg.norm(a); b = np.cross(n, a); s = r * rnd.uniform(.7, 1.25); c = Z[rnd.choice(cols)]; k = 5; v = [p]; f = []
        for i in range(k):
            w = i * 2 * pi / k + rnd.random() * .3
            for dw, q, h in ((-.60, .74, .16), (0, 1.0, .34), (.60, .74, .16)): v.append(p + (a * cos(w + dw) + b * sin(w + dw)) * s * q + n * s * h)
            j = 1 + i * 3; f.append((0, j, j + 1, j + 2))
        m.raw(v, f, c, smooth=True); m.raw([p + n * s * .22 + (a * cos(t) + b * sin(t)) * s * .2 for t in (0, 1.57, 3.14, 4.71)], [(0, 1, 2, 3)], Z['fyellow'])
        for _ in range(leaf):
            w = rnd.random() * 6.28; d = a * cos(w) + b * sin(w); e = np.cross(n, d); l = s * rnd.uniform(1.3, 2.2); q = p - n * s * .35 + d * s * .3; m.raw([q, q + d * l * .5 + e * l * .22, q + d * l + n * l * .15, q + d * l * .5 - e * l * .22], [(0, 1, 2, 3)], Z['leaf'])

# ================================================================ train
def train(name):
    head = name == 'train_head'; col = hide(name); m = M(); I = M(); G = M(); rnd = random.Random(7 if head else 3); EN = 8.22; TB = Z['tbody_h' if head else 'tbody']
    h = [(0, 3.60), (.55, 3.56), (1.04, 3.345), (1.42, 2.87), (1.61, 2.22), (1.69, 1.52), (1.70, .95), (1.655, .45), (1.565, .05), (1.44, -.24)]
    P = A([(-x, z) for x, z in h[:0:-1]] + h); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k -= k[-1] / 2; sec = Spl(k, P); VB = k[-1]
    vv = np.linspace(1, VB, 4000); zz = sec(vv)[:, 1]; vz = lambda z: float(np.interp(-z, -zz, vv)); u0, Ln, zn = 1.9, 6.6, .74
    def yt(u): a = np.clip((A(u, float) - u0) / Ln, 0, pi / 2); t = np.sin(a); return np.where(u > u0, u0 + Ln * t, u), t
    def shape(t): return (1 - t**3.0)**.5, (1 - t**1.95)**.5 * (1 - .25 * smooth(t)), (1 - .44 * smooth(t / .70)) * (1 - t**5)**.5
    def fn(u, v):
        q = sec(v); x, z = q[..., 0], q[..., 1]
        if not head: return np.stack([x, u, z], -1)
        y, t = yt(u); w, ht, hb = shape(t); b = smooth((z - zn + .5) / 1.0); return np.stack([x * w, y, zn + (z - zn) * (hb + (ht - hb) * b)], -1)
    B = Skin(fn, -1); UE = u0 + Ln * pi / 2 * .968 if head else EN; vs, vt, vg, vh = vz(.92), .42, vz(.375), vz(.255); f0, f1 = (-EN + .1, EN - .1 if not head else 1e3)
    def sweep(q, back=.55):          # ribs lean back toward the roof
        q = A(q, float).copy(); s = np.clip((vs - np.abs(q[:, 1])) / (vs - vt), 0, 1); q[:, 0] -= back * s**1.7 * ss(f0, f0 + 2.6, q[:, 0]) * (1 - ss(f1 - 2.6, f1, q[:, 0])); return q
    def win(a, b, lo=vs, hi=vt, r=.17): return sweep(rect(a, b, hi, lo, r))
    mir = lambda q: q * (1, -1); W = [win(-7.86, -6.16), win(-4.14, -2.12), win(-1.98, .0 if head else -.07)]; doors = [win(-5.97, -4.33, vz(.415), vt + .12, .13)]; other = []
    if not head: W += [win(.07, 1.98), win(2.12, 4.14), win(6.16, 7.86)]; doors.append(win(4.33, 5.97, vz(.415), vt + .12, .13))
    else:
        up = curve([(1.0, vt), (1.52, .98), (2.25, 1.66), (3.3, 2.26), (4.5, 2.68), (5.8, 2.98), (7.0, 3.13)], 50); dn = curve([(6.7, 3.24), (5.4, 3.44), (3.6, 3.60), (1.9, vs), (.5, vs)], 40)
        sw = rpoly(np.concatenate([sweep([(.14, vs - .001 - (vs - vt) * i / 14) for i in range(15)]), up, dn]), .0, .07); sw = sw[np.r_[True, np.linalg.norm(np.diff(sw, axis=0), axis=1) > .02]]; other = [sw]
        hw = [(1.42, 0), (1.50, .50), (1.98, 1.22), (3.0, 1.90), (4.4, 2.36), (5.9, 2.46), (7.1, 2.10), (7.85, 1.20), (8.05, 0)]; screen = loop(hw + [(a, -b) for a, b in hw[-2:0:-1]], 200)
        lamp = loop([(8.35, 2.02), (9.1, 1.94), (10.0, 1.90), (10.55, 2.02), (9.9, 2.26), (9.0, 2.42), (8.3, 2.40), (8.05, 2.2)], 60)
    glassy = W + other; H = [x for w in glassy + doors for x in (w, mir(w))] + ([screen, lamp, mir(lamp)] if head else [])
    # white upper shell in separate sections, split along the ribs
    def edge(u): v = np.linspace(-vg, vg, 90); return sweep(np.c_[np.full(90, u), v])
    cuts = [-EN, -6.06, -4.235, 4.235, 6.06, EN] if not head else [-EN, -6.06, -4.235, UE]
    for a, b in zip(cuts[:-1], cuts[1:]):
        lo, hi = edge(a), edge(b)
        if b == UE: hi[:, 0] = UE
        n = int(abs(b - a) / .09); line = np.concatenate([lo, np.c_[np.linspace(lo[-1, 0], hi[-1, 0], n)[1:-1], np.full(n - 2, vg)], hi[::-1], np.c_[np.linspace(hi[0, 0], lo[0, 0], n)[1:-1], np.full(n - 2, -vg)]])
        B.panel(m, line, TB, [x for x in H if x[:, 0].mean() > a and x[:, 0].mean() < b], st=(.13, .09), gap=.005 if abs(b) < 8 else .001)
        if abs(b) < 7: B.flat(m, edge(b), .05, Z['dark'], -.032)
    # windows: deep edge, rubber seal, glass, inner lining
    lin = -.095
    for w in glassy + ([screen] if head else []):
        for q in ((w, mir(w)) if w is not (screen if head else None) else (w,)):
            B.wall(m, q, -.03, lin, Z['satin'], -1); B.bead(m, B.grow(q, -.013), .030, .010, Z['rubber'], -.022); B.sheet(G, B.grow(q, -.004), Z['tglass'], off=-.018, st=.18)
    for w in doors:
        for q in (w, mir(w)):
            B.wall(m, q, -.03, lin, Z['dark'], -1); sg = np.sign(q[:, 1].mean()); c = q[:, 0].max() * .5 + q[:, 0].min() * .5; mid = w[:, 0][np.argmax(np.abs(w[:, 1]))]
            a, b = (-5.97, -4.33) if c < 0 else (4.33, 5.97); cc = (a + b) / 2; lo_, hi_ = vz(.43), vt + .135
            for x0, x1 in ((a + .012, cc - .006), (cc + .006, b - .012)):
                leaf = sweep(rect(x0, x1, hi_, lo_, .06)); gl = sweep(rect(x0 + .075, x1 - .075, hi_ + .09, vz(.80), .11)); leaf, gl = (leaf, gl) if sg > 0 else (mir(leaf), mir(gl))
                B.panel(m, leaf, Z['tdoor'], [gl], off=-.014, gap=0, r=.005, depth=.05, st=(.09, .09)); B.bead(m, B.grow(gl, -.009), .02, .006, Z['rubber'], -.02); B.sheet(G, B.grow(gl, -.003), Z['tglass'], off=-.026, st=.2)
            hx = np.c_[np.full(12, cc - .045), np.linspace(vz(1.45), vz(1.05), 12) * sg]
            for d in (0, .09): B.bead(m, hx + (d, 0), .016, .022, Z['gold'], -.012, closed=False)
            B.flat(m, np.c_[np.linspace(a + .1, b - .1, 24), np.full(24, vz(.395) * sg)], .012, Z['lwhite'], .001)
    # inner lining: same openings, facing inward
    iu = u0 + Ln * asin(.80) if head else EN; ve = vz(.43); hl = [B.grow(x, .004) for x in H if not (head and (x is H[-1] or x is H[-2]))]
    B.sheet(I, rect(-EN, iu, -ve, ve, 0, .09), Z['lining'], hl, off=lin, st=(.2, .16), flip=True)
    for sg in (-1, 1):                      # ceiling light lines
        q = np.c_[np.linspace(-EN + .15, 1.2 if head else EN - .15, 60), np.full(60, .255 * sg)]; B.flat(I, q, .05, Z['lwarm'], lin - .012); [I.nr.__setitem__(-1, -I.nr[-1])]
        for w in ([W[0]] + W[1:]): c = w[:, 0].mean()
    B.sheet(m, rect(-EN + .4, 1.0 if head else EN - .4, -.17, .17, .16, .07), Z['solar'], off=.006, st=.15); B.bead(m, rect(-EN + .4, 1.0 if head else EN - .4, -.17, .17, .16, .07), .014, .010, Z['steel'], .002)
    for sg in (-1, 1): q = np.c_[np.linspace(-EN + .25, .95 if head else EN - .25, 90), np.full(90, .285 * sg)]; B.bead(m, q, .016, .008, Z['gold'], 0, closed=False)
    # gold light line along the skirt and dark structure behind the lower panels
    ue = UE - .02 if head else EN
    for sg in (-1, 1):
        n = 190 if head else 130; us = np.linspace(-EN, ue, n); vm = (vg + vh) / 2
        g = np.stack([B.P(np.c_[us, np.full(n, v * sg)], -.034) for v in np.linspace(vz(.62), VB - .02, 10)], 1); nn = np.stack([B.N(np.c_[us, np.full(n, v * sg)]) for v in np.linspace(vz(.62), VB - .02, 10)], 1); m.gridn(g, nn, Z['dark'])
        ul = us[us < (u0 + Ln * asin(.992) if head else 99)]; B.bead(m, np.c_[ul, np.full(len(ul), vm * sg)], .034, .012, Z['lgold'], -.026, closed=False)
        for v in (vg + .010, vh - .010): B.bead(m, np.c_[ul, np.full(len(ul), v * sg)], .012, .010, Z['gold'], -.012, closed=False)
        ed = np.linspace(-EN, EN, 7) if not head else np.r_[-EN, -5.48, -2.74, 0, 2.74, 5.2, UE]
        for i, (a, b) in enumerate(zip(ed[:-1], ed[1:])):       # lower panels, some with louvres
            n = int((b - a) / .1); o = np.array([(a, vh), (b, vh), (b, VB - .01), (a, VB - .01)]); hs = []; c = (a + b) / 2
            if i in (1, 4) and c < 4.5: hs = [rect(c - .62, c + .62, vh + .13, VB - .17, .05, .05)]
            hs = [q if sg > 0 else mir(q) for q in hs]; q = rpoly(o, .02, .09); q = q if sg > 0 else mir(q); B.panel(m, q, TB, hs, st=(.12, .08), depth=.03)
            for q in hs:
                for j in range(15): x = c - .56 + j * .08; B.bead(m, np.c_[np.linspace(x, x + .02, 4), np.linspace(vh + .15, VB - .19, 4) * sg], .016, .014, Z['steel'], -.028, closed=False)
            if not hs and c < 5: B.bead(m, rect(c + .35, c + .75, vh + .12, vh + .30, .03, .04) * (1, sg), .006, .001, Z['dark'], .0); B.bead(m, rect(c + .41, c + .47, vh + .19, vh + .23, .02, .02) * (1, sg), .008, .004, Z['steel'], .0)
    # underside with lift magnets that leave room for the beam
    n = 120; us = np.linspace(-EN, UE, n); r = B.P(np.c_[us, np.full(n, VB - .005)]); x, y, z = r.T; d = np.maximum(z, .075); row = [(x, z), (np.maximum(x - .09, 0), z - .0), (np.maximum(x - .115, 0), d), (x * 0, d)]
    G_ = np.stack([np.c_[a, y, b] for a, b in row] + [np.c_[-a, y, b] for a, b in row[-2::-1]], 1); k = int(np.argmax(us > 6.6)) if head else n; m.grid(G_[:k + 1], Z['dark'], smooth=False, flip=True)
    if head: m.grid(G_[k:], TB, smooth=False, flip=True)
    for sg in (-1, 1):
        for c in np.arange(-7.2, 3.2 if head else 7.6, 2.4): m.box((sg * .72, c, .062), (.55, 1.9, .05), Z['steel'], bevel=.015); m.box((sg * .72, c, .035), (.03, 1.8, .012), Z['lcyan'])
    # floor, ends, gangway
    fz = .43; ys = np.linspace(-EN, 6.0 if head else EN, 60); t = np.clip((ys - u0) / Ln, 0, 1); fx = np.interp(fz, -zz[::-1] * -1, vv[::-1]) * 0 + 1.555; wx = fx * (shape(t)[0] if head else np.ones(60)); I.grid(np.stack([np.c_[-wx, ys, ys*0 + fz], np.c_[-wx*.18, ys, ys*0 + fz], np.c_[wx*.18, ys, ys*0 + fz], np.c_[wx, ys, ys*0 + fz]], 1), Z['floor'], smooth=False)
    I.grid(np.stack([np.c_[-wx*.2, ys, ys*0 + fz + .004], np.c_[wx*.2, ys, ys*0 + fz + .004]], 1), Z['cream'], smooth=False)
    for sg in (-1, 1): I.grid(np.stack([np.c_[sg*wx*.21, ys, ys*0 + fz + .005], np.c_[sg*wx*.222, ys, ys*0 + fz + .005]], 1), Z['lwarm'], smooth=False)
    full = sec(np.linspace(-VB, VB, 120)); full = np.r_[full, [[1.30, -.24], [1.28, .07], [-1.28, .07], [-1.30, -.24]]]
    gate = lambda s: np.c_[np.clip(full[:, 0], -1.28, 1.28) * s * .80, np.clip((full[:, 1] - .44) * (s * .80) + .44, .40, 9)]; door = np.c_[np.clip(full[:, 0] * .62, -.72, .72), np.clip(full[:, 1] * .80, .43, 2.62)]
    for e in ((-1,) if head else (-1, 1)):
        y = lambda a: np.full(len(full), e * a); R = lambda a, q: np.c_[q[:, 0], y(a), q[:, 1]]
        m.grid(np.stack([R(EN - .001, full), R(EN + .012, full * (.992, .992) + (0, .012)), R(EN + .012, full * (.93, .93) + (0, .10)), R(EN - .03, full * (.925, .925) + (0, .11)), R(EN - .03, gate(1.0))], 1), Z['satin'], cu=True, smooth=False, flip=e > 0)
        rings = [R(EN - .03 + .037 * i, gate(1.0 if i % 2 else .945)) for i in range(11)]; m.grid(np.stack(rings, 1), Z['rubber'], cu=True, smooth=False, flip=e > 0); m.grid(np.stack([R(EN + .34, gate(.945)), R(EN + .34, door), R(EN - .10, door)], 1), Z['grey'], cu=True, smooth=False, flip=e > 0)
        for sg in (-1, 1): B.flat(m, np.c_[np.full(14, e * (EN - .06)), np.linspace(vs + .05, vs + .28, 14) * sg], .022, Z['lred'] if head else Z['lgold'], .0015)
    # roof: cooling units with grilles, cable duct, aerials
    for c in (-5.15,) if head else (-5.15, 5.15):
        iso(m, lambda p: rbox(p, (0, c, 3.60), (.66, 1.25, .235), .11), (-.8, c - 1.4, 3.3), (.8, c + 1.4, 3.95), .055, Z['satin'], keep=lambda q: q[:, 2] > 3.40)
        for e in (-.58, .58):
            lathe(m, [(.40, 3.832), (.40, 3.868), (.37, 3.872), (.355, 3.85)], Z['steel'], 28, (0, c + e, 0)); m.revolve([(.355, 3.842), (0, 3.842)], Z['dark'], (0, c + e, 0), 28)
            for j in range(3): m.box((0, c + e, 3.858), (.71, .022, .014), Z['grey'], (0, 0, j * pi / 3))
        for sg in (-1, 1):
            for j in range(9): m.box((sg * .655, c - .92 + j * .23, 3.66), (.03, .15, .13), Z['dark'], bevel=.004)
    for y_, h_ in ((-7.35, .30), (-3.35, .20)) if head else ((-3.35, .20), (3.35, .20)): blade(m, (0, y_, 3.59), h_, .20, .04, 'dark', .4)
    # line number on a round sign beside the doors
    for c in (-4.19, ) if head else (-4.19, 4.19):
        for sg in (-1, 1):
            q = np.linspace(0, 2 * pi, 36, endpoint=False); v0 = vz(.80); B.sheet(m, np.c_[c + .19 * np.cos(q), sg * v0 + .19 * np.sin(q)], Z['mark2'], off=.004, st=.06); w7 = write('7', .22)[0]; nn = lambda u, v, sg=sg, c=c: (B.P(np.c_[c + sg * u, sg * (v0 - v)], .007), B.N(np.c_[c + sg * u, sg * (v0 - v)])); decal(m, w7, nn, .042, Z['ink'])
    # nose
    if head:
        tip = A((0, u0 + Ln, zn)); n = 60; a = B.P(np.c_[np.full(n, UE), np.linspace(-VB + .01, VB - .01, n)]); m.grid(np.stack([a * (1 - q) + (tip * (1, 1, 1)) * q + A((0, .035 * q * (2 - q) * 0, 0)) for q in (0, .35, .7, 1)], 1), TB, flip=False, cu=True)
        for q in (lamp, mir(lamp)):
            B.wall(m, q, -.03, -.075, Z['dark'], -1); B.sheet(m, q, Z['dark'], off=-.07, st=.09); B.sheet(G, B.grow(q, -.002), Z['clear'], off=-.007, st=.09); B.bead(m, B.grow(q, -.004), .010, .006, Z['steel'], -.004); sg = np.sign(q[:, 1].mean())
            for dv, w_, k_ in ((0, .030, 'lwhite'), (.105, .014, 'lwhite')): c = curve([(8.35, 2.16 + dv), (9.1, 2.07 + dv), (9.9, 2.02 + dv * .9), (10.32, 2.05 + dv * .4)], 30) * (1, sg); B.bead(m, c, w_, .015, Z[k_], -.055, closed=False)
        B.bead(m, B.grow(screen, .028), .012, .007, Z['gold'], -.001)
        for v in (-.55, .55): B.bead(m, curve([(8.45, v * 1.2), (9.6, v * 1.35), (10.9, v * 2.4)], 30), .007, .0012, Z['dark'], 0, closed=False)
        c = np.linspace(-1, 1, 30); I.grid(np.stack([np.c_[c * 1.05, 5.75 - c**2 * .75, c*0 + .43], np.c_[c * 1.08, 5.62 - c**2 * .75, c*0 + 1.02], np.c_[c * 1.08, 5.72 - c**2 * .75, c*0 + 1.08], np.c_[c * 1.05, 6.35 - c**2 * .9, c*0 + 1.0]], 1), Z['lining'])
        I.box((0, 5.60, 1.12), (.9, .05, .13), Z['screen'], rot=(radians(-25), 0, 0), bevel=.012)
    # tables, poles, screens
    ctr = [-3.13, -1.0] + ([1.02, 3.13] if not head else []); 
    for c in ctr:
        for sg in (-1, 1): I.box((sg * 1.17, c - .1, 1.14), (.60, .42, .03), Z['wood'], bevel=.012); I.tube([(sg * 1.30, c - .1, .43), (sg * 1.30, c - .1, 1.13)], .025, Z['gold'], 10)
    for c in [-5.15] + ([5.15] if not head else []):
        for x in (-.62, .62): I.tube([(x, c, .43), (x, c, 2.0), (x * .8, c, 3.25)], .018, Z['gold'], 10)
        I.box((0, c - .75 * np.sign(c), 2.62), (.95, .04, .24), Z['screen'], bevel=.01)
    for e in (-1,) if head else (-1, 1):       # planters at the ends
        for sg in (-1, 1): I.box((sg * 1.12, e * 7.7, .70), (.62, .55, .54), Z['white'], bevel=.05); flowers(I, rnd, [(sg * 1.12 + rnd.gauss(0, .16), e * 7.7 + rnd.gauss(0, .15), 1.02 + rnd.random() * .42) for _ in range(46)], .05, ('fwhite', 'fcoral', 'leaf', 'leaf'), 5)
    for q, n in ((m, 'body'), (I, 'inside'), (G, 'glass')): q.ctx = [m, I, G]; q.make(f'{name}_{n}', col)
    # seats and passengers
    folk(); st = seat_mesh(); sc = [(.80, .71, .56), (.80, .25, .16), (.05, .33, .34)]
    for i, c in enumerate(ctr):
        for sg in (-1, 1):
            for x in (.80, 1.29):
                for d in (-1, 1):
                    q = (sg * x, c - .1 + d * .72, .43); place(col, st, q, 0 if d < 0 else pi, sc[0] if x < 1 else sc[1 + (i + (sg > 0)) % 2])
                    if rnd.random() < .42: who(col, rnd, rnd.choice(('p_s1', 'p_s2', 'p_s3')), q, 0 if d < 0 else pi)
    for x, y, k, r in [(.55, -4.9, 'p_c', 1.2), (-.45, -5.5, 'p_a', 2.4), (1.0, -5.2, 'p_d', -1.4)] + ([(-.55, 4.8, 'p_d', -1.0), (.7, 5.3, 'p_a', -1.3), (-.95, 5.6, 'p_g', 1.6)] if not head else [(-.75, 4.55, 'p_b', -.2), (.15, 4.85, 'p_g', .1)]): who(col, rnd, k, (x, y, .43), r)
    if head:
        for x, y, r in ((-.95, 1.5, -.15), (-.32, 1.5, 0), (.62, 1.6, .1), (.95, 3.1, .25), (-1.0, 3.1, -.2)):
            place(col, st, (x, y, .43), r, sc[abs(int(x * 7)) % 3])
            if x != -.32: who(col, rnd, 'p_s2' if x > .7 else 'p_s1' if x < -.98 else 'p_s3', (x, y, .43), r)
    return col

# ================================================================ boats
def pad_mesh(name='pad', size=(.60, .56, .15), r=.055):
    if name in D.meshes: return D.meshes[name]
    m = M(); h = A(size) / 2; iso(m, lambda p: rbox(p, (0, 0, h[2]), h, r) + .006 * np.exp(-((np.abs(p[:, 0]) - h[0] * .82) / .012)**2), (-h[0], -h[1], 0), (h[0], h[1], size[2]), .043, Z['cloth']); return store(m, name)
def lathe_rail(m, path, h=.55, every=1.0, mat='gold', r=.018, mid=True):
    p = A(path, float); m.tube(p + (0, 0, h), r, Z[mat], 10); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    if mid: m.tube(p + (0, 0, h * .52), r * .55, Z['steel'], 8)
    for q in np.linspace(0, s[-1], max(2, int(round(s[-1] / every)) + 1)): b = A([np.interp(q, s, p[:, k]) for k in range(3)]); m.tube([b, b + (0, 0, h)], r * .8, Z['steel'], 8); m.revolve([(.0, .012), (.035, .010), (.038, 0)][::-1], Z['steel'], b, 10)
def cleat(m, p, rot=0): 
    for d in (-.05, .05): m.tube([A(p) + (0, d, 0), A(p) + (0, d, .05)], .012, Z['steel'], 8)
    m.tube([A(p) + (0, y, .055) for y in (-.13, -.06, .06, .13)], [.007, .013, .013, .007], Z['steel'], 8)
class Hull:
    """Boat shell. The bow (or both ends) closes along a curved stem. v runs over the bottom from port to starboard."""
    def __init__(s, ya, u0, yb, B, sheer, keel=-.42, vm=1.9, pw=2.6, qz=1.7, k=(2.3, .72), kp=7, stern=.25, both=False):
        s.ya, s.u0, s.Ln, s.B, s.zs, s.k, s.vm, s.both, s.stern = ya, u0, yb - u0, B, sheer, k, vm, both, stern; s.ue = u0 + s.Ln * pi / 2 * .985
        def fn(u, v):
            a_ = np.abs(u) if both else u; a = np.clip((a_ - u0) / s.Ln, 0, pi / 2); t = np.sin(a); y = np.where(a_ > u0, u0 + s.Ln * t, a_); y = np.sign(u) * y if both else y; b = s.half(y); q = np.clip(np.abs(v) / vm, 0, 1.2); zs = sheer(y); zk = keel + (0 if both else .12 * np.clip((-2.5 - y) / 3, 0, 1)**2)
            return np.stack([np.sign(v) * b * (1 - np.clip(1 - q, 0, 1)**pw), y, zk + (zs - zk) * t**kp + (zs - (zk + (zs - zk) * t**kp)) * q**qz], -1)
        s.skin = Skin(fn, 1)
    def half(s, y):
        y = A(y, float); a = np.abs(y) if s.both else y; t = np.clip((a - s.u0) / s.Ln, 0, 1); return s.B * (1 - t**s.k[0])**s.k[1] - (0 if s.both else s.stern * np.clip((s.u0 - y) / (s.u0 - s.ya), 0, 1)**2)
    def shell(s, m, mat, st=.12):
        a = -s.ue if s.both else s.ya; s.skin.sheet(m, rect(a, s.ue, -s.vm, s.vm, 0, .08), mat, st=st)
    def line(s, v, a=None, b=None, n=90): return np.c_[np.linspace((-s.ue if s.both else s.ya) if a is None else a, s.ue if b is None else b, n), np.full(n, v)]
    def deck(s, crown=.05, up=.012): return Skin(lambda y, x: np.stack([x, y, s.zs(y) + up + crown * (1 - np.clip(x / (s.half(y) + 1e-6), -1, 1)**2)], -1), -1)
    def plan(s, inset=0, y0=None, y1=None, n=80):
        y1 = (s.u0 + s.Ln) if y1 is None else y1; y = s.ya + 0 if y0 is None else y0; w = np.linspace(0, 1, n)**.8; ys = y + (y1 - y) * w; x = np.maximum(s.half(ys) - inset, 0); ok = x > .012; ys, x = ys[ok], x[ok]; return even(np.r_[np.c_[ys, x], np.c_[ys, -x][::-1], np.c_[ys, x][:1]], int(2.4 * (y1 - y) / .09))[:-1]
def boat_taxi(name):
    col = hide(name); m = M(); I = M(); G = M(); rnd = random.Random(5); sheer = lambda y: .80 + .40 * np.clip((A(y, float) + 1) / 6.6, 0, 1)**2
    h = Hull(-5.0, .4, 5.6, 1.66, sheer); K = h.skin; h.shell(m, Z['hullteal']); vm = h.vm
    for sg in (-1, 1):          # rails, spray strake, light line, hull panel lines
        K.bead(m, h.line(sg * vm * .985), .085, .045, Z['gold'], 0, closed=False, n=6); K.bead(m, h.line(sg * vm * .935, b=h.ue * .985), .030, .028, Z['rubber'], 0, closed=False); K.bead(m, h.line(sg * vm * .60, -4.6, 5.2), .05, .035, Z['white'], 0, closed=False)
        K.bead(m, h.line(sg * vm * .895, -4.8, h.ue * .975), .018, .008, Z['lwarm'], 0, closed=False); K.flat(m, h.line(sg * vm * .80, -4.9, 4.9), .007, Z['dark'], .0015)
        for u in (-3.2, -.6, 2.0): K.flat(m, np.c_[np.full(16, u) + np.linspace(0, .12, 16), np.linspace(.80, .885, 16) * vm * sg], .007, Z['dark'], .0015)
        for u in (-4.2, -3.9, -3.6): K.bead(m, rect(u, u + .2, vm * .70, vm * .745, .035, .03) * (1, sg), .014, .010, Z['steel'], 0); K.sheet(m, rect(u, u + .2, vm * .70, vm * .745, .035, .03) * (1, sg), Z['dark'], off=.003)
        q = curve([(5.6, 1.62), (6.5, 1.60), (7.4, 1.63), (8.0, 1.70)], 24) * (1, sg); K.bead(m, q, .030, .012, Z['lwhite'], 0, closed=False)
    a = K.P(np.c_[np.full(60, h.ya), np.linspace(-vm, vm, 60)]); r = []      # stern
    for q in np.linspace(0, 1, 12): b = a * (1 - q, 1, 1); b[:, 1] = h.ya - .14 * (1 - (1 - q)**2) * (1 - 0 * q); r.append(b)
    m.grid(np.stack(r, 1), Z['hullteal'], flip=False)
    q = np.linspace(-1, 1, 40); bx = float(h.half(h.ya)); zt = float(sheer(h.ya)) + .014; m.grid(np.stack([np.c_[q * bx, q*0 + h.ya + .02, q*0 + zt + .03 * (1 - q*q)], np.c_[q * bx, h.ya - .145 * (1 - q*q), q*0 + zt]], 1), Z['white'], flip=False); m.tube(np.c_[q * bx, h.ya - .150 * (1 - q*q), q*0 + zt - .012], .024, Z['gold'], 10)
    m.slab(rpoly([(-1.2, -5.62), (1.2, -5.62), (1.32, -4.95), (-1.32, -4.95)], .16), .20, .29, Z['white']); m.slab(rpoly([(-1.10, -5.54), (1.10, -5.54), (1.22, -5.02), (-1.22, -5.02)], .12), .29, .298, Z['teak'])
    dk = h.deck(); sole = .12; cy = lambda y: np.where(y < .6, 1.28 - .10 * np.clip((.6 - y) / 4.4, 0, 1)**2, 1.28 * (1 - np.clip((y - .6) / 2.8, 0, 1)**2.6)**.5)
    ys = .6 + 2.8 * np.sin(np.linspace(0, pi / 2, 26)); ys = np.r_[np.linspace(-3.9, .5, 40), ys]; well = np.r_[np.c_[ys, cy(ys)], np.c_[ys, -cy(ys)][::-1][1:]]
    dk.sheet(m, h.plan(.02), Z['white'], [well], st=.12); fore = h.plan(.16, 1.2); fore = fore[fore[:, 0] > 1.2]
    fr = np.r_[np.c_[ys, cy(ys) + .13][ys > 1.9], [[3.56, .30], [3.585, 0], [3.56, -.30]], np.c_[ys, -cy(ys) - .13][::-1][ys[::-1] > 1.9]]; fr = fr[np.r_[True, np.linalg.norm(np.diff(fr, axis=0), axis=1) > .02]]; yy = np.linspace(5.25, 1.95, 44); out = np.r_[np.c_[yy, -(h.half(yy) - .13)][:-1][::1], fr[::-1][:0]]
    pl = np.r_[np.c_[yy[::-1], h.half(yy[::-1]) - .13], np.c_[yy, -(h.half(yy) - .13)], fr[::-1]]; dk.sheet(m, pl, Z['teak'], off=.010, st=.12); dk.bead(m, pl, .022, .014, Z['steel'], .002)
    aft = rpoly([(-4.86, 1.22), (-4.02, 1.26), (-4.02, -1.26), (-4.86, -1.22)], .12); dk.sheet(m, aft, Z['teak'], off=.010, st=.12); dk.bead(m, aft, .022, .014, Z['steel'], .002)
    w3 = dk.P(well); m.grid(np.stack([w3 + (0, 0, .05), w3 * (1, 1, 0) + (0, 0, sole)], 1), Z['lining'], cu=True, flip=True); dk.bead(m, well, .07, .05, Z['satin'], .0)
    flat = Skin(lambda y, x: np.stack([x, y, 0 * x + sole], -1), -1); flat.sheet(I, well * (.995, .99), Z['teak'], st=.3)
    # canopy
    hp = [(0, 1.56), (.42, 1.535), (.84, 1.385), (1.13, 1.06), (1.255, .55), (1.28, 0)]; P = A([(-x, z) for x, z in hp[:0:-1]] + hp); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k -= k[-1] / 2; sec = Spl(k, P); vc = k[-1]
    def cf(u, v): q = sec(v); a = np.clip((u - .6) / 2.8, 0, pi / 2); t = np.sin(a); y = np.where(u > .6, .6 + 2.8 * t, u); w = np.where(u > .6, (1 - t**2.6)**.5, cy(y) / 1.28); H = (1 - t**1.9)**.5 * (1 - .12 * smooth(t)) * (1 - .10 * np.clip((-1 - u) / 3, 0, 1)**2); return np.stack([q[..., 0] * w, y, sheer(y) + .055 + q[..., 1] * H], -1)
    C_ = Skin(cf, -1); ue = .6 + 2.8 * pi / 2 * .975; re = lambda v: -3.85 + 1.35 * (np.abs(v) / vc)**2.4; v = np.linspace(-vc, vc, 70); n = 60; br = lambda u, v: u - .30 * (1 - np.abs(v) / vc)**1.6
    line = np.r_[np.c_[re(v), v], np.c_[np.linspace(re(vc), ue, n)[1:], np.full(n - 1, vc)], np.c_[np.full(20, ue), np.linspace(vc, -vc, 22)[1:-1]], np.c_[np.linspace(ue, re(vc), n)[:-1], np.full(n - 1, -vc)]]
    lo, hi = .09, vc - .13; H = []
    for sg in (-1, 1):
        q = rpoly(np.r_[[(re(x) + .16, x) for x in np.linspace(lo, hi, 12)], [(-1.42, hi), (-1.42, lo)]], .13, .08); H.append(np.c_[np.where(q[:, 0] > -1.9, br(q[:, 0], q[:, 1]), q[:, 0] - 0), q[:, 1]] * (1, sg)); q = rpoly([(-1.33, lo), (-1.33, hi), (.30, hi), (.30, lo)], .13, .08); H.append(np.c_[br(q[:, 0], q[:, 1]), q[:, 1]] * (1, sg))
    e = hi; q = rpoly([(.39, -e), (.39, -.8), (.39, 0), (.39, .8), (.39, e), (2.0, e + .02), (3.1, e - .10), (3.95, 1.62), (4.42, .85), (4.52, 0), (4.42, -.85), (3.95, -1.62), (3.1, -e + .10), (2.0, -e - .02)], .5, .08); q[:, 0] = np.where(q[:, 0] < 1.2, br(q[:, 0], q[:, 1]), q[:, 0]); H.append(q)
    C_.panel(m, line, Z['white'], H, st=.10, gap=.001, r=.012, depth=.05); C_.sheet(I, C_.grow(line, -.01), Z['lining'], [C_.grow(q, .012) for q in H], off=-.05, st=.14, flip=True); C_.bead(m, C_.grow(line, -.05), .012, .008, Z['gold'], 0)
    for q in H: C_.bead(m, C_.grow(q, -.010), .026, .010, Z['rubber'], -.018); C_.sheet(G, C_.grow(q, -.002), Z['glass'], off=-.016, st=.14)
    for sg in (-1, 1): C_.flat(I, np.c_[np.linspace(-3.5, .1, 30), np.full(30, .045 * sg)], .03, Z['lwarm'], -.056); I.nr[-1] = -I.nr[-1]
    m.tube([(0, -2.3, 2.38), (0, -2.42, 2.72)], [.022, .012], Z['white'], 10); m.ball((0, -2.42, 2.75), .035, Z['lwhite'], 12); m.revolve([(0, .10), (.12, .09), (.17, .04), (.17, 0)][::-1], Z['white'], (0, -1.55, 2.43), 24)
    # signs, fenders on ropes, life ring, coiled line
    def side(txt, u0, v0, h_, w_, mat, sg):
        k_ = float(np.linalg.norm(K.J(A([[u0, sg * v0]]))[1])); f = lambda a, b: (K.P(np.c_[u0 + sg * a, sg * (v0 + b / k_)], .005), K.N(np.c_[u0 + sg * a, sg * (v0 + b / k_)])); decal(m, write(txt, h_)[0], f, w_, Z[mat])
    for sg in (-1, 1):
        side('WATER TAXI', -.20, vm * .70, .20, .033, 'mark2', sg); side('ZT 12', 4.05, vm * .838, .15, .026, 'ink', sg)
        for y_ in (-4.1, -1.55, 1.15, 3.15):
            q = A((sg * (float(h.half(y_)) + .10), y_, .40)); z1 = float(sheer(y_)) + .03; lathe(m, np.r_[[(.02, -.32), (.06, -.31), (.095, -.26)], [(.105, .0)], [(.095, .26), (.06, .31), (.025, .34)]], Z['fender'], 18, q, side=1); lathe(m, [(.030, .33), (.030, .37)], Z['steel'], 12, q); m.tube([q + (0, 0, .36), q + (-sg * .03, 0, z1 - .40 + .02), (sg * (float(h.half(y_)) - .06), y_, z1)], .012, Z['rope'], 6)
    a_ = np.linspace(0, 2 * pi, 40, endpoint=False); o_ = np.array([(cos(q) * .055, sin(q) * .075) for q in np.linspace(0, 2 * pi, 12, endpoint=False)]); ring = np.c_[.30 * np.cos(a_), 0 * a_, .30 * np.sin(a_)] + (float(-h.half(-4.2)) + .02, -4.20, 1.08); R_ = Matrix.Rotation(pi / 2, 3, 'Z'); ring = (np.c_[.30 * np.cos(a_), 0 * a_, .30 * np.sin(a_)]) @ A(R_).T + (-(float(h.half(-4.2)) - .02), -4.20, 1.10)
    for i in range(4): j = np.arange(i * 10, i * 10 + 11) % 40; m.sweep(ring[j], o_, Z['fcoral' if i % 2 else 'white'], up=(1, 0, 0), cap=False)
    for r_, z_ in ((.24, 0), (.18, .003), (.21, .026), (.13, 0)): q = np.linspace(0, 2 * pi, 30, endpoint=False); m.tube(np.c_[.55 + r_ * np.cos(q), 4.25 + r_ * np.sin(q), sheer(4.25 + r_ * np.sin(q)) + .075 + z_ + .02 * (1 - (.55 / 1.0)**2)], .013, Z['rope'], 6, closed=True)
    # deck gear
    y = np.linspace(2.7, 5.2, 26); lathe_rail(m, np.r_[np.c_[h.half(y) - .07, y, sheer(y) + .02], np.c_[-(h.half(y) - .07), y, sheer(y) + .02][::-1]], .34, 1.0, mid=False); 
    for sg in (-1, 1):
        y = np.linspace(-4.85, -3.3, 12); lathe_rail(m, np.c_[sg * (h.half(y) - .08), y, sheer(y) + .02], .50, .75); cleat(m, (sg * (float(h.half(3.0)) - .10), 2.4, float(sheer(2.4)) + .03)); cleat(m, (sg * (float(h.half(-3)) - .10), -3.05, .83)); m.box((sg * 1.50, 1.45, .905), (.05, .16, .05), Z['steel'], bevel=.015); m.ball((sg * 1.525, 1.47, .912), .024, Z['lgreen' if sg > 0 else 'lred'], 12)
    # inside
    pd = pad_mesh(); cc = [(.84, .25, .16), (.05, .36, .37), (.82, .74, .60)]
    for sg in (-1, 1):
        I.box((sg * .93, -.85, .31), (.56, 3.5, .38), Z['wood'], bevel=.03); I.box((sg * .64, -.85, .16), (.02, 3.4, .02), Z['lwarm'])
        for i in range(6): y = -2.32 + i * .59; place(col, pd, (sg * .92, y, .50), pi / 2, cc[0 if i % 3 else 2]); place(col, pd, (sg * 1.19, y, .60), (0, -sg * radians(78), 0), cc[0 if i % 3 else 2], (.72, 1.02, .8))
    for i in range(4): place(col, pd, (-.92 + i * .61, -3.55, .50), 0, cc[1]); place(col, pd, (-.92 + i * .61, -3.86, .60), (radians(80), 0, 0), cc[1], (1, .72, .8))
    I.box((0, -3.55, .31), (2.4, .56, .38), Z['wood'], bevel=.03); iso(I, lambda p: U(.06, rbox(p, (.42, 1.95, .50), (.40, .20, .38), .08), rbox(p, (.42, 1.86, .93), (.42, .22, .05), .04, (radians(-22), 0, 0))), (0, 1.6, .1), (.9, 2.3, 1.1), .05, Z['white']); I.box((.42, 1.80, .985), (.56, .24, .012), Z['screen'], rot=(radians(22), 0, 0))
    I.revolve([(.13, 0), (.145, .012), (.16, 0), (.145, -.012)], Z['gold'], (.42, 1.62, .92), 24, rot=(radians(62), 0, 0)); I.tube([(.42, 1.62, .92), (.42, 1.78, .84)], .018, Z['steel'], 8)
    folk(); who(col, rnd, 'p_b', (.42, 1.33, sole), 0, (.10, .20, .38))
    for sg, y, k_ in ((-1, -1.75, 's1'), (-1, -.55, 's2'), (1, -1.15, 's3'), (1, .05, 's2')): who(col, rnd, 'p_' + k_, (sg * .92, y, sole - .02), sg * pi / 2, {'s1': CLOTH[4], 's2': CLOTH[5] if sg < 0 else CLOTH[6], 's3': CLOTH[0]}[k_])
    folk('s1 s2'); who(col, rnd, 'f_s2', (-.30, -3.55, sole + .02), 0, CLOTH[3], 1.0); who(col, rnd, 'f_s1', (.31, -3.55, sole + .02), 0, CLOTH[1], 1.0); hat(col, (-.30, -3.55, sole + .02))
    for q, n in ((m, 'body'), (I, 'inside'), (G, 'glass')): q.ctx = [m, I, G]; q.make(f'{name}_{n}', col)
    return col
def boat_open(name):
    col = hide(name); m = M(); rnd = random.Random(11); sheer = lambda y: .46 + np.where(A(y, float) > 0, .62, .42) * (np.abs(A(y, float)) / 3.5)**2.7
    h = Hull(0, .5, 3.5, .80, sheer, keel=-.20, vm=1.12, pw=2.3, qz=1.75, k=(2.0, .86), kp=5, both=True); K = h.skin; h.shell(m, Z['hullcoral'], .09); K.sheet(m, rect(-h.ue * .97, h.ue * .97, -h.vm, h.vm, 0, .08), Z['wood'], off=-.035, st=.12, flip=True); vm = h.vm
    for sg in (-1, 1):
        g = K.P(h.line(sg * vm)); m.sweep(g + (0, 0, .012), [(-.045, -.018), (.045, -.018), (.045, .008), (.032, .020), (-.032, .020), (-.045, .008)], Z['wood']); K.bead(m, h.line(sg * vm * .90), .020, .010, Z['gold'], 0, closed=False)
        for v in (.52, .70): K.bead(m, h.line(sg * vm * v, -h.ue * .95, h.ue * .95), .012, .006, Z['white'], 0, closed=False)
        K.bead(m, h.line(sg * vm * .855, -h.ue * .9, h.ue * .9), .010, .006, Z['lwarm'], 0, closed=False)
    for y in np.arange(-2.7, 2.8, .45):      # ribs
        u = float(np.interp(y, *[q for q in (K.P(np.c_[np.linspace(-h.ue, h.ue, 200), np.zeros(200)])[:, 1], np.linspace(-h.ue, h.ue, 200))])); q = np.c_[np.full(26, u), np.linspace(-vm * .97, vm * .97, 26)]; m.sweep(K.P(q, -.045), [(-.018, -.012), (.018, -.012), (.018, .012), (-.018, .012)], Z['wood'], up=-K.N(q))
    for e in (-1, 1):
        t = K.P(np.c_[np.full(2, e * h.ue), [0, vm]])[1]; m.ball(t + (0, 0, .05), .045, Z['gold'], 14); m.revolve([(.05, -.05), (.052, .02), (.03, .05)], Z['gold'], t, 14); y = e * np.linspace(2.45, 3.32, 12); w = h.half(y) - .02; z = sheer(y) + .015; m.grid(np.stack([np.c_[-w, y, z], np.c_[w * 0, y, z + .03], np.c_[w, y, z]], 1), Z['teak'], smooth=False, flip=e < 0)
    for sg in (-1, 1):
        for y_ in (-1.5, 0, 1.5): q = A((sg * (float(h.half(y_)) + .055), y_, .27)); lathe(m, [(.015, -.17), (.05, -.15), (.062, 0), (.05, .15), (.015, .17)], Z['rope'], 14, q); m.tube([q + (0, 0, .16), (sg * float(h.half(y_)), y_, float(sheer(y_)) + .03)], .008, Z['rope'], 5)
    for r_, z_ in ((.13, 0), (.095, .002), (.11, .016)): q = np.linspace(0, 2 * pi, 24, endpoint=False); m.tube(np.c_[r_ * np.cos(q), 2.78 + r_ * np.sin(q), sheer(2.78 + r_ * np.sin(q)) + .055 + z_], .009, Z['rope'], 5, closed=True)
    y = np.linspace(-2.2, 2.2, 30); w = h.half(y) * .62; m.grid(np.stack([np.c_[-w, y, y*0 + .03], np.c_[w, y, y*0 + .03]], 1), Z['teak'], smooth=False, flip=False)
    for y, d in ((-1.95, .30), (1.75, .26)): w = float(h.half(y)) - .13; m.box((0, y, .36), (2 * w, d, .035), Z['wood'], bevel=.01)
    def crate(c, a, fill, n):
        c = A(c, float); R_ = lambda q: A(c) + A((q[0] * cos(a) - q[1] * sin(a), q[0] * sin(a) + q[1] * cos(a), q[2])); sx, sy, H = .27, .19, .24
        for k in range(3):
            for s_ in (-1, 1): m.box(R_((0, s_ * sy, .04 + k * .083)), (sx * 2, .012, .066), Z['wood'], (0, 0, a)); m.box(R_((s_ * sx, 0, .04 + k * .083)), (.012, sy * 2, .066), Z['wood'], (0, 0, a))
        for p in ((-1, -1), (1, -1), (1, 1), (-1, 1)): m.box(R_((p[0] * (sx - .015), p[1] * (sy - .015), H / 2)), (.03, .03, H), Z['wood'], (0, 0, a))
        m.box(R_((0, 0, .10)), (sx * 1.96, sy * 1.94, .16), Z['soil'], (0, 0, a))
        if isinstance(fill, str):
            i = 0
            for ix in range(7):
                for iy in range(5): x, y_ = (ix - 3) * .070 + (iy % 2) * .032 - .015, (iy - 2) * .067; m.ball(R_((x, y_, .205 + rnd.random() * .02)), rnd.uniform(.035, .042), Z[fill], 10)
            for _ in range(11): m.ball(R_((rnd.uniform(-.17, .17), rnd.uniform(-.10, .10), .272 + rnd.random() * .015)), .038, Z[fill], 10)
            flowers(m, rnd, [R_((rnd.uniform(-.24, .24), rnd.uniform(-.16, .16), .26)) for _ in range(5)], .03, ('leaf',), 2)
        else: flowers(m, rnd, [R_((max(-.36, min(.36, rnd.gauss(0, .17))), max(-.27, min(.27, rnd.gauss(0, .12))), .27 + rnd.random() * .24)) for _ in range(n)], .046, fill, 2)
    for c, a, f in (((-.24, 1.16, .09), .06, 'orange'), ((.25, 1.20, .09), 1.52, ('fpink', 'fwhite')), ((-.24, .62, .07), 1.6, 'lemon'), ((.27, .58, .07), -.05, ('fviolet', 'fwhite', 'fpink')), ((-.28, .06, .07), .02, ('fcoral', 'fyellow')), ((.28, .06, .07), .0, 'apple'), ((.0, .92, .33), .10, ('fcoral', 'fpink', 'fwhite')), ((.02, .30, .32), -.08, 'orange'), ((.05, -.50, .07), .0, 'lime')): crate(c, a, f, 120)
    for x, y, c in ((-.36, -.50, ('fviolet', 'fwhite')), (.42, -.95, ('fpink', 'fcoral')), (-.38, -1.02, ('fyellow', 'fwhite')), (.02, -1.12, ('fwhite', 'fpink')), (.0, 2.24, ('fpink', 'fcoral', 'fwhite')), (-.02, -2.32, ('fviolet', 'fyellow'))):       # buckets
        m.revolve([(.09, .04), (.125, .33), (.135, .335), (.128, .34), (.115, .33)], Z['champ'], (x, y, z0_ := .10 if abs(y) > 2 else .03), 18); flowers(m, rnd, [(x + rnd.gauss(0, .09), y + rnd.gauss(0, .09), z0_ + .38 + rnd.random() * .30) for _ in range(64)], .046, c, 2)
        for _ in range(8): m.tube([(x, y, .2), (x + rnd.gauss(0, .07), y + rnd.gauss(0, .07), .5)], .004, Z['leaf'], 4)
    m.tube([(.02, -2.72, .70), (.10, -2.35, .72), (.17, -1.98, .74)], .016, Z['gold'], 10); m.revolve([(.0, .50), (.05, .49), (.065, .40), (.065, .20), (.04, .1)][::-1], Z['white'], (0, -2.75, .25), 16)
    folk('s1 s2'); who(col, rnd, 'f_s1', (0, -1.92, -.06), 0, (.80, .74, .62), 1.0); hat(col, (0, -1.92, -.06), 0); who(col, rnd, 'f_s2', (.05, 1.74, -.06), pi, (.80, .24, .15), 1.0); hat(col, (.05, 1.74, -.06), pi, (.86, .78, .62))
    m.make(name + '_body', col); return col
def boat_sail(name):
    col = hide(name); m = M(); G = M(); rnd = random.Random(8); sheer = lambda y: .92 + .34 * np.clip((A(y, float) + 1) / 8, 0, 1)**2
    h = Hull(-6.4, .6, 7.3, 1.02, sheer, keel=-.5, vm=1.6, pw=1.9, qz=1.35, k=(2.0, .80), kp=9, stern=.18); K = h.skin; h.shell(m, Z['hulldark'], .12); vm = h.vm
    a = K.P(np.c_[np.full(50, h.ya), np.linspace(-vm, vm, 50)]); m.grid(np.stack([a * (1 - q, 1, 1) - (0, .10 * (1 - (1 - q)**2), 0) for q in np.linspace(0, 1, 10)], 1), Z['hulldark']); dk = h.deck(.06)
    q = np.linspace(-1, 1, 40); bx = float(h.half(h.ya)); zt = float(sheer(h.ya)) + .014; m.grid(np.stack([np.c_[q * bx, q*0 + h.ya + .02, q*0 + zt + .06 * (1 - q*q)], np.c_[q * bx, h.ya - .105 * (1 - q*q), q*0 + zt]], 1), Z['white'], flip=False); m.tube(np.c_[q * bx, h.ya - .110 * (1 - q*q), q*0 + zt - .012], .020, Z['gold'], 10)      # closes the deck to the stern
    well = rpoly([(-5.7, .62), (-5.7, -.62), (-1.9, -.70), (-1.9, .70)], .22, .08); dk.sheet(m, h.plan(.02), Z['white'], [well], st=.13)
    y = np.linspace(6.7, 3.2, 50); pl = np.r_[np.c_[y[::-1], h.half(y[::-1]) - .12], np.c_[y, -(h.half(y) - .12)]]; dk.sheet(m, pl, Z['teak'], off=.010, st=.14); dk.bead(m, pl, .02, .014, Z['steel'], .002)
    w3 = dk.P(well); m.grid(np.stack([w3 + (0, 0, .05), w3 * (1, 1, 0) + (0, 0, .42)], 1), Z['satin'], cu=True, flip=True); dk.bead(m, well, .09, .06, Z['wood'], 0); Skin(lambda y, x: np.stack([x, y, 0*x + .42], -1), -1).sheet(m, well, Z['teak'], st=.3)
    for sg in (-1, 1):
        K.bead(m, h.line(sg * vm * .985), .06, .035, Z['gold'], 0, closed=False, n=6); K.bead(m, h.line(sg * vm * .90, -6.2, h.ue * .97), .016, .008, Z['lwarm'], 0, closed=False); K.flat(m, h.line(sg * vm * .80, -6.2, h.ue * .95), .007, Z['dark'], .0015)
        for u in (-1.6, -.2, 1.2): q = rect(u, u + .95, vm * .70, vm * .79, .07, .04) * (1, sg); K.sheet(m, q, Z['smoke'], off=.004); K.sheet(m, q, Z['dark'], off=.001); K.bead(m, q, .020, .010, Z['steel'], 0)
        # outrigger
        sh2 = lambda y: .50 + .20 * np.clip((A(y, float)) / 4, 0, 1)**2; o = Hull(0, .4, 4.5, .26, sh2, keel=-.34, vm=.75, pw=2.1, qz=1.5, k=(1.9, .85), kp=6, both=True); b = M(); o.shell(b, Z['hulldark'], .11); b2 = M(); d2 = o.deck(.05, 0); yy = np.linspace(-4.3, 4.3, 60); wd = np.maximum(o.half(yy), .01); b.grid(np.stack([d2.P(np.c_[yy, wd * q]) for q in (-1, -.5, 0, .5, 1)], 1), Z['white'], flip=True)
        for s2 in (-1, 1): o.skin.bead(b, o.line(s2 * .75 * .93, -o.ue * .97, o.ue * .97), .02, .012, Z['gold'], 0, closed=False)
        ob = b.make(f'{name}_float', col, (sg * 3.25, .4, 0))
        for y0, y1, w in ((2.6, 1.7, 1.0), (-1.4, -2.0, 1.05)):          # swept arms
            P = bez((sg * .30, y0, .955), (sg * 1.5, y0 + .10, 1.24), (sg * 2.75, y1 + .1, 1.36), (sg * 3.25, y1, .50), n=30); q = np.linspace(0, 1, 30); a_ = np.linspace(0, 2*pi, 20, endpoint=False); m.sweep(P, np.c_[np.sign(np.cos(a_)) * np.abs(np.cos(a_))**.8 * .30, np.sin(a_) * .085], Z['white'], scale=np.c_[w * (1.45 - .75 * smooth(q * 2.0) + .25 * smooth((q - .8) * 5)), .55 + .65 * smooth(q * 2.5) - .2 * q])
            m.sweep((P + (0, 0, .096))[9:-3], np.c_[np.cos(a_) * .010, np.sin(a_) * .006], Z['lgold'], scale=(q * 0 + 1)[9:-3])
        x = np.linspace(.92, 3.10, 14); yv = np.linspace(-1.65, 2.15, 18); X, Y = np.meshgrid(x, yv, indexing='ij'); zn = 1.02 - .45 * ((X - .92) / 2.18)**1.6 - .10 * np.sin((X - .92) / 2.18 * pi) * np.sin((Y + 1.65) / 3.8 * pi); m.grid(np.stack([X * sg, Y, zn], -1), Z['net'], flip=sg < 0)
        for i in range(3): place(col, pad_mesh(), (sg * .47, -4.95 + i * .61, .72), pi / 2, CLOTH[0] if i % 2 else (.05, .36, .37), (.98, .55, .9))
        m.box((sg * .47, -4.35, .56), (.34, 1.95, .30), Z['white'], bevel=.03); y = np.linspace(-6.2, -2.6, 16); lathe_rail(m, np.c_[sg * (h.half(y) - .06), y, sheer(y) + .03], .55, .9); y = np.linspace(5.2, 7.05, 10); lathe_rail(m, np.c_[sg * (h.half(y) - .03), y, sheer(y) + .03], .55, .9)
        m.tube([(sg * .50, -3.05, .42), (sg * .50, -3.05, 1.18)], .03, Z['white'], 10); m.revolve([(.29, 0), (.305, .014), (.32, 0), (.305, -.014)], Z['gold'], (sg * .50, -3.12, 1.24), 30, rot=(radians(75), 0, 0))
        for k in range(5): a_ = k * 2*pi/5; m.tube([(sg * .50, -3.12, 1.24), (sg * .50 + .30 * cos(a_), -3.12 - .30 * sin(a_) * .26, 1.24 + .30 * sin(a_) * .966)], .007, Z['steel'], 6)
    hp = [(0, .56), (.30, .545), (.54, .44), (.66, .24), (.70, 0)]; P = A([(-x, z) for x, z in hp[:0:-1]] + hp); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k -= k[-1] / 2; sec = Spl(k, P); vc = k[-1]       # low glass coach roof
    def cf(u, v): q = sec(v); t = np.clip((u + .2) / 3.2, 0, 1); a = np.sin(t * pi / 2); y = np.where(u > -.2, -.2 + 3.2 * a, u); return np.stack([q[..., 0] * (1 - a**2.6)**.5, y, sheer(y) + .055 + q[..., 1] * (1 - a**2)**.5], -1)
    C_ = Skin(cf, -1); ue = 2.92; line = rect(-1.85, ue, -vc, vc, 0, .08); H = [rpoly([(-1.6, .10), (-1.6, vc - .12), (-.1, vc - .12), (-.1, .10)], .1, .07) * (1, s_) for s_ in (-1, 1)] + [rpoly([(.0, -vc + .12), (0, 0), (.0, vc - .12), (1.5, vc - .14), (2.3, .5), (2.45, 0), (2.3, -.5), (1.5, -vc + .14)], .3, .07)]
    C_.panel(m, line, Z['white'], H, st=.10, gap=.001, r=.01, depth=.04)
    for q in H: C_.bead(m, C_.grow(q, -.008), .02, .008, Z['rubber'], -.012); C_.sheet(G, q, Z['smoke'], off=-.012, st=.14); C_.sheet(m, C_.grow(q, .05), Z['dark'], off=-.10, st=.2)
    e = C_.P(np.c_[np.full(40, -1.85), np.linspace(-vc, vc, 40)]); m.grid(np.stack([e, e * (1, 1, 0) + (0, 0, float(sheer(-1.85)) + .05)], 1), Z['white'], flip=True); m.box((0, -1.87, 1.12), (.62, .02, .40), Z['smoke'], bevel=.006)
    # rigid wing: white leading spar, translucent panels, trailing flap
    S_ = M(); ch = lambda q: 3.95 * (1 - .92 * q**2.3)**.5; rk = lambda q: 1.75 * q**2.2; z0, HT = 1.95, 14.2; zq = np.r_[np.linspace(0, .90, 26), .93, .955, .975, .99, 1.0]; th = lambda x: .15 / .2 * (.2969 * np.sqrt(np.maximum(x, 0)) - .126 * x - .3516 * x**2 + .2843 * x**3 - .1036 * x**4)
    def foil(x0, x1, mat, n=12, bow=0, sc=1.0, inset=0):
        for s_ in (-1, 1):
            x = x0 + (x1 - x0) * np.linspace(0, 1, n)**(1.6 if x0 == 0 else 1); c = ch(zq); Pm = np.stack([np.stack([s_ * (th(x) * sc * cc - inset), .62 * 0 + (.27 * cc - x * cc) + .25 * (1 - 0) - rk(q), np.full(n, z0 + q * HT)], -1) for cc, q in zip(c, zq)], 0); u = np.stack(np.meshgrid(zq * HT, x * 3, indexing='ij'), -1); S_.grid(Pm, mat, uv=u, flip=s_ > 0)
    foil(0, .16, Z['white'], 14); foil(.163, .60, Z['sail'], 10); foil(.60, .635, Z['white'], 3)
    for tx, zc in (('ZN', 4.55), ('44', 3.35)):      # sail number on both sides
        for s_ in (-1, 1):
            def on(u, v): q = (zc + v) / HT; c = ch(q); Y = .25 - rk(q) - .115 * c + s_ * u; x = (.27 * c + .25 - rk(q) - Y) / c; return np.stack([s_ * (th(x) * c + .007), Y, z0 + q * HT], -1), np.stack([0 * u + s_, 0 * u, 0 * u], -1)
            decal(S_, write(tx, .92)[0], on, .115, Z['ink'])
    F = M()        # flap with its own thin section
    for s_ in (-1, 1):
        x = np.linspace(0, 1, 12)**1.3; uo = 1.95; Pm = np.stack([np.stack([s_ * (.10 * cc * .36 * (2.2 * np.sqrt(x) - 1.6 * x - .6 * x**2) * .8), -x * cc * .36, np.full(12, z0 + q * HT)], -1) + (0, .27 * cc - .648 * cc + .25 - rk(q), 0) for cc, q in zip(ch(zq), zq)], 0); F.grid(Pm, Z['sail'], uv=np.stack(np.meshgrid(zq * HT, uo + x * 1.1, indexing='ij'), -1), flip=s_ > 0)
    for q in np.linspace(0, .965, 12):         # ribs and battens
        c = float(ch(q)); x = np.linspace(.0, .63, 22); f = th(x) * c; Y = .27 * c - x * c + .25 - rk(q); z = z0 + q * HT; o = np.r_[np.c_[f, Y], np.c_[-f, Y][::-1][:-1]]; S_.slab(o * (1.012, 1) + 0, z - .022, z + .022, Z['white'])
        xx = np.linspace(.02, .98, 10); g = .10 * c * .36 * (2.2 * np.sqrt(xx) - 1.6 * xx - .6 * xx**2) * .8 + .004; Y = -xx * c * .36 + .27 * c - .648 * c + .25 - rk(q); F.slab(np.r_[np.c_[g, Y], np.c_[-g, Y][::-1]], z - .018, z + .018, Z['white'])
    c = ch(zq); S_.tube(np.c_[c * 0, .25 - rk(zq) + .27 * c + .004, z0 + zq * HT], .022, Z['gold'], 8); S_.tube(np.c_[c * 0, .25 - rk(zq) - .05 * c, z0 + zq * HT][:27], np.linspace(.13, .05, 27), Z['champ'], 14); S_.tube([(0, .25 - .05 * 3.95, .95), (0, .25 - .05 * 3.95, z0 + .1)], .13, Z['champ'], 14); S_.revolve([(.0, .30), (.17, .29), (.22, .16), (.30, .02), (.34, 0)][::-1], Z['white'], (0, .25, 1.55), 24); S_.ball((0, .25 - 1.75 - .1, z0 + HT + .05), .05, Z['lwhite'], 12)
    rot = radians(13); w = S_.make(name + '_wing', col, (0, .75, 0)); w.rotation_euler = (0, 0, rot); f = F.make(name + '_flap', col, (0, .75, 0)); f.rotation_euler = (0, 0, rot)
    folk(); who(col, rnd, 'p_c', (.50, -3.55, .42), .0, (.86, .84, .80)); who(col, rnd, 'p_s2', (-.47, -4.35, .28), -pi / 2, CLOTH[1]); who(col, rnd, 'p_s1', (.47, -4.75, .28), pi / 2, CLOTH[2]); who(col, rnd, 'p_b', (0, 6.35, 1.22), .15, CLOTH[4])
    m.make(name + '_body', col); G.make(name + '_glass', col); return col

# ================================================================ aircraft
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
class Loft:
    """Body through stations along y, nose first. Columns: y, half width, top, bottom, height of the widest line, corner exponent above and below."""
    def __init__(s, st, n=110, k=96):
        st = A(st, float); g = st[1:4][::-1].copy(); g[:, 1] *= -1; g[:, [2, 3]] = g[:, [3, 2]]; q = np.r_[g, st]        # mirrored stations keep the nose round
        d = np.r_[0, np.cumsum(np.sqrt(np.diff(q[:, 0])**2 + np.diff(q[:, 1])**2 + .25 * np.diff(q[:, 2] - q[:, 3])**2))]; u = np.linspace(0, 1, n); t = d[3] + (d[-1] - d[3]) * (.35 * u + .65 * u**1.7)
        s.q = f = Spl(d, q)(t); f[:, 1] = np.maximum(f[:, 1], 1e-4); y, w, zt, zb, zc, nt, nb = (c[:, None] for c in f.T); a = np.linspace(0, 2 * pi, k, endpoint=False)[None]; c, e = np.cos(a), np.sin(a); up = e >= 0; o = np.where(up, nt, nb); h = np.maximum(np.where(up, zt - zc, zc - zb), 1e-4)
        X = w * np.sign(c) * np.abs(c)**(2 / o); dz = h * np.sign(e) * np.abs(e)**(2 / o); s.P = np.stack([X, y + 0 * X, zc + dz], -1); gx = np.sign(X) * (np.abs(X) / w)**(o - 1) / w; gz = np.sign(dz) * (np.abs(dz) / h)**(o - 1) / h
        s.N = unit(np.cross(np.stack([-gz, 0 * gz, gx], -1), np.gradient(s.P, t, axis=0))); s.N[0] = (0, 1, 0)
    def make(s, m, mat): m.gridn(s.P.transpose(1, 0, 2), s.N.transpose(1, 0, 2), mat, cu=True)
    def at(s, y): return [np.interp(y, s.q[::-1, 0], c) for c in s.q[::-1, 1:].T]
    def wide(s, y, z): w, zt, zb, zc, nt, nb = s.at(y); up = z >= zc; h = np.where(up, zt - zc, zc - zb); o = np.where(up, nt, nb); return w * np.clip(1 - np.clip(np.abs(z - zc) / h, 0, 1)**o, 0, 1)**(1 / o)
    def side(s, y, z, sg=1, off=0, h=.01):
        """Point and normal on the flank at length y and height z."""
        y, z = np.broadcast_arrays(A(y, float), A(z, float)); f = s.wide(y, z); n = unit(np.stack([f * 0 + sg, -(s.wide(y + h, z) - s.wide(y - h, z)) / (2*h), -(s.wide(y, z + h) - s.wide(y, z - h)) / (2*h)], -1)); return np.stack([sg * f, y, z], -1) + n * off, n
    def deck(s, x, y, up=1, off=0, h=.01):
        """Point and normal on the back or the belly."""
        x, y = np.broadcast_arrays(A(x, float), A(y, float))
        def f(x, y): w, zt, zb, zc, nt, nb = s.at(y); o = nt if up > 0 else nb; k = zt - zc if up > 0 else zb - zc; return zc + k * np.clip(1 - np.clip(np.abs(x) / w, 0, 1)**o, 0, 1)**(1 / o)
        z = f(x, y); n = unit(np.stack([-up * (f(x + h, y) - f(x - h, y)) / (2*h), -up * (f(x, y + h) - f(x, y - h)) / (2*h), z * 0 + up], -1)); return np.stack([x, y, z], -1) + n * off, n
def wing(m, st, mat, sides=(1, -1), n=44, k=20, cam=.02, tip=.10):
    """Lifting surface through stations: x, front edge y, z, chord, thickness. Curved spans and fins work too. UV: metres along the span, place along the chord (plus on top, minus below)."""
    st = A(st, float); s = np.r_[0, np.cumsum(np.hypot(np.diff(st[:, 0]), np.diff(st[:, 2])))]; f = Spl(s, st); q = np.linspace(0, s[-1], n); c = f(q); e = np.linspace(0, 1, 7)[1:] * pi / 2; l = c[-1]; g = unit(c[-1] - c[-2]) if False else (c[-1] - c[-2]) / (q[-1] - q[-2])
    T_ = l + g * (np.sin(e) * tip)[:, None]; T_[:, 3] = l[3] * (.55 + .45 * np.cos(e)); T_[:, 1] -= (l[3] - T_[:, 3]) * .35; T_[:, 4] = l[4] * np.maximum(np.cos(e), .02); c = np.r_[c, T_]; q = np.r_[q, s[-1] + np.sin(e) * tip]
    d = np.gradient(c[:, [0, 2]], q, axis=0); d = unit(d); x = .5 * (1 - np.cos(np.linspace(0, pi, k))); y = 5 * (.2969 * np.sqrt(x) - .126 * x - .3516 * x**2 + .2843 * x**3 - .1036 * x**4); b = cam * 4 * x * (1 - x); X, YT, B, V_ = np.r_[x[::-1], x[1:]], np.r_[y[::-1], -y[1:]], np.r_[b[::-1], b[1:]], np.r_[x[::-1], -x[1:]]
    H = (YT[None] * c[:, 4:5] + B[None]) * c[:, 3:4]; P = np.stack([c[:, 0:1] - H * d[:, 1:2], c[:, 1:2] - X[None] * c[:, 3:4], c[:, 2:3] + H * d[:, 0:1]], -1); N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); w = k // 2
    if np.mean(-N[:n, w, 0] * d[:n, 1] + N[:n, w, 2] * d[:n, 0]) < 0: N = -N
    uv = np.stack(np.broadcast_arrays(q[:, None], V_[None]), -1); a, r = P.shape[:2]; i, j = np.meshgrid(np.arange(a - 1), np.arange(r - 1), indexing='ij'); F_ = np.stack([i*r+j, (i+1)*r+j, (i+1)*r+j+1, i*r+j+1], -1).reshape(-1, 4)
    for sg in sides: m.face((P * (sg, 1, 1)).reshape(-1, 3), F_, (N * (sg, 1, 1)).reshape(-1, 3), mat, uv.reshape(-1, 2))
    def at(u, v, sg=1, off=0):
        """Point and normal at span u and chord place v."""
        u, v = np.broadcast_arrays(A(u, float), A(v, float)); i = np.clip(np.searchsorted(q, u) - 1, 0, a - 2); fu = np.clip((u - q[i]) / (q[i+1] - q[i]), 0, 1)[..., None]; j = np.clip(np.searchsorted(-V_, -v) - 1, 0, r - 2); fv = np.clip((v - V_[j]) / (V_[j+1] - V_[j]), 0, 1)[..., None]
        g = lambda G: (G[i, j] * (1-fu) + G[i+1, j] * fu) * (1-fv) + (G[i, j+1] * (1-fu) + G[i+1, j+1] * fu) * fv; nn = unit(g(N)); return (g(P) + nn * off) * (sg, 1, 1), nn * (sg, 1, 1)
    at.len = s[-1]; at.chord = lambda u: np.interp(u, q, c[:, 3]); at.front = lambda u: np.interp(u, q, c[:, 1]); return at
GLYPH = dict(Z='0,4 2,4 0,0 2,0', E='2,4 0,4 0,0 2,0|0,2 1.6,2', N='0,0 0,4 2,0 2,4', I='1,0 1,4', T='0,4 2,4|1,4 1,0', H='0,0 0,4|2,0 2,4|0,2 2,2', A='0,0 1,4 2,0|.4,1.4 1.6,1.4', L='0,4 0,0 2,0', R='0,0 0,4 1.5,4 2,3.5 2,2.5 1.5,2 0,2|1.2,2 2,0', S='2,3.4 1.5,4 .5,4 0,3.4 0,2.6 2,1.4 2,.6 1.5,0 .5,0 0,.6', O='.5,0 0,.5 0,3.5 .5,4 1.5,4 2,3.5 2,.5 1.5,0 .5,0', V='0,4 1,0 2,4', M='0,0 0,4 1,2 2,4 2,0', U='0,4 0,.5 .5,0 1.5,0 2,.5 2,4', Y='0,4 1,2 2,4|1,2 1,0', D='0,0 0,4 1.3,4 2,3.3 2,.7 1.3,0 0,0', B='0,0 0,4 1.5,4 1.9,3.5 1.9,2.6 1.5,2.1 0,2.1|1.5,2.1 2,1.6 2,.5 1.5,0 0,0', F='0,0 0,4 2,4|0,2 1.5,2', C='2,3.4 1.5,4 .5,4 0,3.5 0,.5 .5,0 1.5,0 2,.6', W='0,4 .7,0 1.5,3 2.3,0 3,4', X='0,0 2,4|0,4 2,0', P='0,0 0,4 1.5,4 2,3.5 2,2.5 1.5,2 0,2', G='2,3.4 1.5,4 .5,4 0,3.5 0,.5 .5,0 1.5,0 2,.6 2,1.8 1.1,1.8', K='0,0 0,4|2,4 0,1.6|.7,2.4 2,0',
         **{'0': '.5,0 0,.5 0,3.5 .5,4 1.5,4 2,3.5 2,.5 1.5,0 .5,0', '1': '.3,3.3 1,4 1,0', '2': '0,3.4 .5,4 1.5,4 2,3.4 2,2.6 0,0 2,0', '3': '0,4 2,4 1,2.4 1.5,2.4 2,1.8 2,.6 1.5,0 .5,0 0,.6', '4': '1.5,0 1.5,4 0,1.2 2.1,1.2', '5': '2,4 0,4 0,2.4 1.5,2.4 2,1.8 2,.6 1.5,0 .5,0 0,.5', '6': '1.8,4 .4,2.4 0,1.6 0,.5 .5,0 1.5,0 2,.5 2,1.7 1.5,2.2 .3,2.2', '7': '0,4 2,4 .6,0', '8': '.5,2.2 0,2.7 0,3.5 .5,4 1.5,4 2,3.5 2,2.7 1.5,2.2 2,1.6 2,.5 1.5,0 .5,0 0,.5 0,1.6 .5,2.2 1.5,2.2', '9': '.2,0 1.6,1.6 2,2.4 2,3.5 1.5,4 .5,4 0,3.5 0,2.3 .5,1.8 1.7,1.8'})
GLYPH = {k: [A([tuple(map(float, q.split(','))) for q in l.split()]) / 4 for l in v.split('|')] for k, v in GLYPH.items()}
def write(text, h=1.0, gap=.26):
    """Letters as strokes: a list of polylines in metres, centred, height h."""
    o = []; u = 0
    for c in text:
        if c == ' ': u += h * .30; continue
        o += [l * h + (u, 0) for l in GLYPH[c]]; u += h * (max(.5, max(l[:, 0].max() for l in GLYPH[c])) + gap)
    w = max(p[:, 0].max() for p in o); return [p - (w / 2, h / 2) for p in o], w
def ribbon(m, P, N, w, mat, ends=True):
    t = unit(np.gradient(P, axis=0)); P = P.copy()
    if ends: P[0] -= t[0] * w / 2; P[-1] += t[-1] * w / 2
    b = unit(np.cross(t, N)) * w / 2; m.gridn(np.stack([P - b, P + b], 1), np.stack([N, N], 1), mat)
def decal(m, lines, fn, w, mat, d=.06):
    """Paint strokes onto a surface. fn(u, v) gives point and normal."""
    for l in lines:
        for a, b in zip(l[:-1], l[1:]): q = np.linspace(a, b, max(2, int(np.linalg.norm(b - a) / d) + 2)); ribbon(m, *fn(q[:, 0], q[:, 1]), w, mat)
def lathe(m, prof, mat, n=64, c=(0, 0, 0), rot=None, side=1):
    """Turned part with exact normals. side=1: outside is to the right when walking along the outline (r, z)."""
    p = A(prof, float); t = unit(np.gradient(p, axis=0)); a = np.linspace(0, 2 * pi, n, endpoint=False); ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]; R = np.eye(3) if rot is None else A(Euler(rot).to_matrix())
    P = np.stack([ca * p[:, 0], sa * p[:, 0], np.tile(p[:, 1], (n, 1))], -1); nr, nz = t[:, 1] * side, -t[:, 0] * side; N = np.stack([ca * nr, sa * nr, np.tile(nz, (n, 1))], -1); m.gridn(P @ R.T + A(c, float), N @ R.T, mat, cu=True)
def fan_mesh():
    """Ducted fan of radius 1, intake up. The blades turn far faster than the shutter, so the eye sees a grey disc with a coloured ring from the painted tips."""
    if 'fan' in D.meshes: return D.meshes['fan']
    m = M(); q = curve([(.884, -.36), (.944, -.25), (.985, -.09), (1.0, .06), (.992, .18), (.968, .262), (.930, .295), (.892, .270), (.868, .19), (.860, .08), (.862, -.08), (.870, -.22), (.880, -.36)], 64); i1 = int(np.argmax(q[:, 1])); a0 = next(i for i in range(64) if q[i, 1] > .222); a1 = max(i for i in range(64) if q[i, 1] > .205)
    lathe(m, q[:a0 + 1], Z['duct'], 72); lathe(m, q[a0:a1 + 1], Z['steel'], 72); lathe(m, q[a1:], Z['liner'], 72); r = np.linspace(.15, .858, 6)
    lathe(m, np.c_[r, r * 0 + .070], Z['disc'], 72, side=-1); a = np.linspace(0, pi / 2, 12); lathe(m, np.c_[np.cos(a) * .165, .075 + .20 * np.sin(a)], Z['spin'], 36); lathe(m, [(.168, .04), (.168, .072)], Z['steel'], 36)
    lathe(m, curve([(.012, -.40), (.07, -.34), (.13, -.22), (.158, -.08), (.160, .03)], 14), Z['carbon'], 36)
    for i in range(4):          # struts behind the blades: one thick one with the cables, three slim ones
        w = i * pi / 2 + .30; t, c_ = (.040, .15) if i == 0 else (.012, .075); o = np.array([(cos(u) * t, sin(u) * c_) for u in np.linspace(0, 2 * pi, 12, endpoint=False)]); L_ = [np.stack([r * cos(w) - o[:, 0] * sin(w), r * sin(w) + o[:, 0] * cos(w), o[:, 1] - .17], -1) for r in (.13, .872)]
        m.grid(np.stack(L_), Z['strut'], cv=True)
    return store(m, 'fan')
def lamp(m, c, r, mat, d=(0, 0, 1)): m.revolve([(0, r * .8), (r * .5, r * .66), (r * .86, r * .3), (r, 0)][::-1], Z[mat], c, 14, rot=tuple(V(d).to_track_quat('Z', 'Y').to_euler())); m.revolve([(r * 1.25, -.01), (r * 1.25, .012), (r, .014)], Z['rubber'], c, 14, rot=tuple(V(d).to_track_quat('Z', 'Y').to_euler()))
def blade(m, c, h, l, w, mat, rake=.5, up=1):
    """Aerial: a thin raked fin."""
    o = A([(cos(u) * w * .5, sin(u) * l * .5) for u in np.linspace(0, 2 * pi, 14, endpoint=False)]); m.grid(np.stack([np.c_[o * k + (0, -rake * h * q), np.full(14, up * h * q)] + A(c) for q, k in ((0, 1), (.5, .82), (.92, .62), (1, .30))], 1), Z[mat], cu=True)
def fly(name, big):
    col = hide(name); m = M(); I = M(); rnd = random.Random(21 if big else 9); K = 'fb' if big else 'fa'; tone, dark = Z['mark'], Z['ink']
    if big:
        B = Loft([(7.55, 0, -.16, -.16, -.16, 2, 2), (7.46, .20, .02, -.33, -.16, 2, 2), (7.05, .50, .30, -.56, -.15, 2.05, 2.1), (6.2, .79, .74, -.78, -.12, 2.1, 2.25), (5.0, 1.02, 1.15, -.95, -.06, 2.15, 2.4), (3.4, 1.13, 1.34, -1.02, 0, 2.2, 2.5), (.8, 1.15, 1.36, -1.02, 0, 2.2, 2.5), (-1.6, 1.12, 1.35, -.99, .04, 2.2, 2.45), (-3.4, .96, 1.30, -.78, .16, 2.15, 2.3), (-5.0, .66, 1.19, -.36, .34, 2.1, 2.2), (-6.4, .36, 1.05, .12, .55, 2.05, 2.1), (-7.4, .13, .95, .52, .72, 2, 2), (-7.62, .035, .90, .66, .77, 2, 2)], 130, 112)
        HP = Loft([(1.35, 0, 1.24, 1.24, 1.24, 2, 2), (1.05, .30, 1.40, 1.1, 1.20, 2.2, 2), (.2, .62, 1.60, 1.0, 1.18, 2.5, 2), (-1.2, .66, 1.63, 1.0, 1.18, 2.5, 2), (-2.6, .46, 1.52, 1.0, 1.18, 2.3, 2), (-3.8, .20, 1.36, 1.0, 1.15, 2, 2), (-4.3, .05, 1.26, 1.05, 1.12, 2, 2)], 60, 56)
        W = wing(m, [(0, .35, 1.42, 2.30, .15), (1.2, .22, 1.42, 2.02, .145), (3.4, -.16, 1.45, 1.55, .13), (5.7, -.60, 1.52, 1.14, .12), (6.5, -.82, 1.68, .92, .11), (6.92, -1.12, 2.12, .66, .10), (7.08, -1.48, 2.72, .40, .09)], Z['wing_b'], n=60)
        C_ = wing(m, [(0, 5.10, -.34, .98, .13), (1.0, 5.02, -.34, .86, .125), (2.5, 4.74, -.27, .56, .11)], Z['wing_c'], n=26); T_ = wing(m, [(.18, -4.95, .92, 1.75, .11), (.75, -5.55, 1.62, 1.34, .105), (1.62, -6.42, 2.68, .82, .10)], Z['tail'], n=30, cam=0); FN = [(1.62 + i * .545, None, None, .272, W, 82) for i in range(8)] + [(1.22 + i * .46, None, None, .228, C_, 84) for i in range(3)]
    else:
        B = Loft([(4.36, 0, -.12, -.12, -.12, 2, 2), (4.29, .17, .02, -.25, -.12, 2, 2), (3.96, .40, .22, -.42, -.11, 2.05, 2.1), (3.2, .68, .58, -.57, -.07, 2.1, 2.2), (2.2, .88, .89, -.65, 0, 2.15, 2.35), (1.0, .96, 1.04, -.67, .05, 2.2, 2.4), (-.2, .90, 1.03, -.60, .10, 2.2, 2.35), (-1.3, .68, .95, -.40, .20, 2.15, 2.25), (-2.3, .43, .82, -.08, .34, 2.1, 2.15), (-3.3, .27, .72, .20, .46, 2.05, 2.05), (-4.3, .15, .65, .38, .52, 2, 2), (-4.62, .035, .57, .46, .52, 2, 2)], 112, 96)
        HP = Loft([(1.25, 0, .98, .98, .98, 2, 2), (1.0, .22, 1.10, .86, .95, 2.2, 2), (.35, .42, 1.23, .8, .94, 2.5, 2), (-.6, .42, 1.23, .8, .93, 2.5, 2), (-1.6, .27, 1.10, .75, .88, 2.3, 2), (-2.5, .06, .90, .7, .80, 2, 2)], 50, 48)
        W = wing(m, [(0, .70, 1.10, 1.56, .15), (.8, .68, 1.10, 1.42, .15), (1.9, .56, 1.08, 1.12, .135), (3.12, .44, 1.06, .86, .13)], Z['wing_a'], n=36)
        C_ = wing(m, [(0, -3.36, .66, .74, .13), (.82, -3.46, .70, .60, .13)], Z['wing_c'], n=12); T_ = wing(m, [(.10, -3.10, .60, 1.12, .11), (.42, -3.44, 1.12, .90, .105), (.98, -4.02, 2.02, .54, .10)], Z['tail'], n=26, cam=0); FN = [(4.12, -.08, 1.05, 1.0, None, 72), (1.46, -3.78, .70, .66, None, 72)]
    B.make(m, Z[K]); HP.make(m, Z['pylon']); fm = fan_mesh(); q = 0
    for x, y, z, r, on, tilt in FN:
        for sg in (1, -1):
            if on is not None: p = on(x, 1.0)[0]; f = on(x, .60)[0]; y, z = p[1] + (.02 if on is C_ else .06), p[2] + (f[2] - p[2]) * .3 + r * .12
            place(col, fm, (sg * x, y, z), (-radians(tilt), 0, 0), scale=r, name=f'fan_{name}_{q}'); q += 1
        if on is None:           # pivot between wing tip and duct, with a dark collar
            for sg in (1, -1): l = .30 if r > .8 else .18; lathe(m, np.c_[[r * .17, r * .17, r * .15, r * .11], [-l, -.02, .05, .12]], Z['pylon'], 28, (sg * (x - r + .06), y, z), (0, sg * pi / 2, 0)); lathe(m, [(r * .176, -.06), (r * .176, -.02)], Z['dark'], 28, (sg * (x - r + .06), y, z), (0, sg * pi / 2, 0))
    if big:           # flap that carries the row of fans, and the pods of its hinges
        for on, a, b in ((W, 1.30, 5.86), (C_, .95, 2.42)):
            u = np.linspace(a, b, 24)
            for sg in (1, -1): p = on(u, 1.0, sg)[0]; k = .272 if on is W else .228; m.sweep(p + (0, .05, k * .10), rpoly([(-k * .80, -.035), (k * .80, -.035), (k * .80, .035), (-k * .80, .035)], .03, .2), Z['carbon'], up=(0, 0, 1))
        for x in (1.0, 2.6, 4.2, 5.75):
            for sg in (1, -1): p, n = W(x, -.62, sg); e = np.linspace(0, pi, 10); m.revolve(np.c_[np.sin(e) * .075, np.cos(e) * .52], Z['pylon'], p + (0, -.10, -.035), 14, rot=(pi / 2, 0, 0))
    else:
        for x in (.95, 2.15, 2.95):
            for sg in (1, -1): p, n = W(x, -.66, sg); e = np.linspace(0, pi, 10); m.revolve(np.c_[np.sin(e) * .050, np.cos(e) * .30], Z['pylon'], p + (0, -.05, -.02), 14, rot=(pi / 2, 0, 0))
    # registration under the wing and on the flanks (an invented number)
    h = .74 if big else .46; tx = ('ZN', '417') if not big else ('ZN', '82'); u0 = 3.40 if big else 1.62      # between two hinge pods
    for sg, s_ in ((1, tx[0]), (-1, tx[1])): decal(m, write(s_, h)[0], lambda u, v, sg=sg: W(u0 - sg * u, -(.47 - v / W.chord(u0)), sg, .007), h * .17, dark)
    h = .34 if big else .23; ly, lz = (-4.35, .62) if big else (-2.42, .53)
    for sg in (1, -1): decal(m, write(tx[0] + ' ' + tx[1], h)[0], lambda u, v, sg=sg: B.side(ly + sg * u, lz + v, sg, .004), h * .17, dark)
    # aerials, lamps, probes, sensor ball
    f = lambda x, y, up: B.deck(x, y, up)[0]
    if big:
        blade(m, f(0, 3.2, 1), .30, .30, .035, 'white'); blade(m, f(0, 1.6, -1), .26, .28, .035, 'white', up=-1); blade(m, f(0, -2.6, -1), .20, .22, .03, 'dark', up=-1); lamp(m, f(0, .2, -1) + (0, 0, .01), .07, 'lbeacon', (0, 0, -1)); lamp(m, HP.deck(0, -1.4, 1)[0], .07, 'lbeacon'); m.ball(f(0, 6.55, -1) + (0, 0, -.04), .15, Z['rubber2'], 20); lathe(m, [(.17, -.03), (.17, .03)], Z['steel'], 24, f(0, 6.55, -1) + (0, 0, .03))
        for sg in (1, -1): lamp(m, W(W.len, .3, sg)[0], .05, 'lgreen' if sg > 0 else 'lred', (sg, 0, 0)); lamp(m, W(W.len, .62, sg)[0], .045, 'lstrobe', (sg, 0, 0)); p, n = B.side(6.9, -.22, sg); lamp(m, p, .085, 'lwhite', n); p, n = B.side(6.35, .02, sg); m.tube([p, p + n * .10, p + n * .11 + (0, .26, 0)], .013, Z['steel'], 6)
        lamp(m, (0, -7.60, .78), .05, 'lwhite', (0, -1, 0))
    else:
        blade(m, f(0, -1.15, -1), .19, .22, .028, 'white', up=-1); blade(m, HP.deck(0, -.7, 1)[0], .22, .24, .028, 'white'); lamp(m, f(0, -.45, -1) + (0, 0, .01), .05, 'lbeacon', (0, 0, -1)); lamp(m, HP.deck(0, .1, 1)[0], .05, 'lbeacon'); m.ball(f(0, 3.45, -1) + (0, 0, -.03), .105, Z['rubber2'], 18); lathe(m, [(.12, -.025), (.12, .025)], Z['steel'], 20, f(0, 3.45, -1) + (0, 0, .02))
        for sg in (1, -1): lamp(m, (sg * 5.12, -.02, 1.08), .045, 'lgreen' if sg > 0 else 'lred', (sg, 0, 0)); lamp(m, (sg * 5.095, -.24, 1.08), .036, 'lstrobe', (sg, 0, 0)); p, n = B.side(3.92, -.16, sg); lamp(m, p, .06, 'lwhite', n); p, n = B.side(3.55, .0, sg); m.tube([p, p + n * .08, p + n * .09 + (0, .20, 0)], .010, Z['steel'], 6)
        lamp(m, (0, -4.60, .515), .04, 'lwhite', (0, -1, 0))
    # cabin: floor, end wall, dashboard, seats, people
    fz, y0, y1 = (-.72, -3.5, 5.9) if big else (-.42, -.72, 3.35); yy = np.linspace(y0, y1, 40); hw = B.wide(yy, np.full(40, fz)) - .03; I.grid(np.stack([np.c_[-hw, yy, yy*0 + fz], np.c_[hw, yy, yy*0 + fz]], 1), Z['floor'], smooth=False)
    w, zt, zb, zc, nt, nb = B.at(y0); a = np.linspace(0, 2 * pi, 40, endpoint=False); I.ngon(np.c_[np.cos(a) * w * .97, np.full(40, y0), zc + np.sin(a) * np.where(np.sin(a) > 0, zt - zc, zc - zb) * .97], Z['lining'])
    folk(); st = seat_mesh(); cc = [(.82, .74, .60), (.78, .30, .20), (.05, .34, .35)]
    if big:
        for i, y in enumerate(np.arange(-2.75, 4.0, .92)):
            for s_ in (-1, 1): place(col, st, (s_ * .60, y, fz), 0, cc[(i + (s_ > 0)) % 3]); (rnd.random() < .78) and who(col, rnd, rnd.choice(('p_s1', 'p_s2', 'p_s3')), (s_ * .60, y, fz), 0)
        for s_ in (-1, 1): place(col, st, (s_ * .42, 4.95, fz + .06), 0, cc[0])
        who(col, rnd, 'p_s1', (-.42, 4.95, fz + .06), 0, (.85, .83, .78)); I.box((0, 5.66, .10), (1.25, .06, .26), Z['screen'], (radians(-35), 0, 0), bevel=.01); iso(I, lambda p: rbox(p, (0, 5.78, -.20), (.66, .16, .26), .10), (-.8, 5.5, -.6), (.8, 6.1, .2), .08, Z['dark'])
        for s_ in (-1, 1): I.tube(np.c_[np.full(20, s_ * .34), np.linspace(-3.1, 4.4, 20), np.full(20, 1.20)], .016, Z['lwarm'], 6); I.tube(np.c_[B.wide(np.linspace(-3.0, 4.2, 20), np.full(20, .86)) * s_ - s_ * .16, np.linspace(-3.0, 4.2, 20), np.full(20, .90)], .07, Z['lining'], 8)
    else:
        for x, y, c, k_ in ((-.37, 1.85, 0, 's3'), (.37, 1.85, 0, None), (-.38, .55, 1, 's1'), (.38, .55, 2, 's2')): place(col, st, (x, y, fz), 0, cc[c]); k_ and who(col, rnd, 'p_' + k_, (x, y, fz), 0, None, .97)
        I.box((0, 2.72, .07), (.80, .05, .20), Z['screen'], (radians(-38), 0, 0), bevel=.01); iso(I, lambda p: rbox(p, (0, 2.82, -.10), (.44, .13, .17), .07), (-.6, 2.5, -.4), (.6, 3.1, .2), .06, Z['dark']); I.tube(np.c_[np.zeros(12), np.linspace(-.4, 1.5, 12), np.full(12, .90)], .016, Z['lwarm'], 6)
    m.ctx = I.ctx = [m, I]; m.make(name + '_body', col); I.make(name + '_inside', col); return col

# ================================================================ far away: balloons, airship, ferry, parcel drone
def balloon(name):
    """Hot air balloon, 21 m high. Every cloth panel bulges a little between its seams."""
    col = hide(name); m = M(); n = 20; k = 6; g = np.array([(.30, .35), (.62, .55), (1.4, 1.15), (3.2, 3.1), (5.6, 6.2), (7.4, 9.6), (8.1, 12.4), (7.9, 14.8), (6.6, 17.6), (4.3, 19.5), (2.0, 20.45), (0, 20.7)]); p = curve(g[2:], 44); a = np.arange(n * k) * 2 * pi / (n * k); b = 1 + .030 * np.abs(np.sin(a * n / 2))
    P = np.stack([np.outer(b * np.cos(a), p[:, 0]), np.outer(b * np.sin(a), p[:, 0]), np.tile(p[:, 1], (n * k, 1))], -1); N = unit(np.cross(np.roll(P, -1, 0) - np.roll(P, 1, 0), np.gradient(P, axis=1))); N[:, -1] = (0, 0, 1); q = Z['silk_a' if name[-1] == 'a' else 'silk_b']; m.gridn(P, N, q, cu=True)
    c = np.array([(1.45, 1.12), (1.30, .25), (1.42, -.35)]); m.revolve(c, Z['silk_s'], n=48); m.revolve(c[::-1] * (.985, 1), Z['silk_s'], n=48)
    m.slab(rpoly([(-.80, -.62), (.80, -.62), (.80, .62), (-.80, .62)], .16), -5.1, -3.95, Z['wicker']); m.tube(np.c_[rpoly([(-.80, -.62), (.80, -.62), (.80, .62), (-.80, .62)], .16), np.full(len(rpoly([(-.80, -.62), (.80, -.62), (.80, .62), (-.80, .62)], .16)), -3.93)], .06, Z['dark'], 8, closed=True)
    for i in range(8): w = (i + .5) * pi / 4; m.tube([(1.40 * cos(w), 1.40 * sin(w), -.33), (.74 * np.sign(cos(w)), .56 * np.sign(sin(w)), -3.95)], .018, Z['dark'], 5)
    for x in (-.25, .25): m.tube([(x, 0, -2.9), (x, 0, -2.3)], .11, Z['steel'], 10); m.revolve([(.0, .95), (.10, .55), (.13, .25), (.06, 0)][::-1], Z['flame'], (x, 0, -2.28), 12)
    m.box((0, 0, -2.95), (.9, .5, .06), Z['steel']); folk('a b'); rnd = random.Random(4); who(col, rnd, 'f_a', (-.32, .1, -4.95), .6, CLOTH[1]); who(col, rnd, 'f_b', (.34, -.12, -4.95), -1.1, CLOTH[3]); m.make(name + '_body', col); return col
def airship(name):
    """Passenger airship, 118 m long, with a glass gondola, solar cloth on its back and six quiet propellers."""
    col = hide(name); m = M(); B = Loft([(59, 0, 0, 0, 0, 2, 2), (58, 3.4, 3.3, -3.3, 0, 2, 2), (54, 6.9, 6.6, -6.4, 0, 2, 2), (44, 10.8, 10.3, -9.7, 0, 2, 2), (28, 13.6, 13.0, -12.0, 0, 2.1, 2.1), (8, 14.5, 13.9, -12.8, 0, 2.1, 2.1), (-14, 13.5, 13.0, -11.7, 0, 2.1, 2.1), (-34, 10.2, 10.0, -8.6, .3, 2, 2), (-50, 5.6, 5.9, -4.4, .6, 2, 2), (-58, 1.6, 2.0, -.7, .8, 2, 2), (-59, .2, 1.0, .5, .8, 2, 2)], 90, 96); B.make(m, Z['hullship'])
    G_ = Loft([(30, 0, -13.0, -13.0, -13.0, 2, 2), (29, 1.3, -12.2, -14.2, -13.0, 2.2, 2.2), (24, 2.9, -11.6, -16.0, -13.4, 2.4, 2.6), (6, 3.3, -11.6, -16.7, -13.6, 2.4, 2.8), (-6, 2.7, -11.6, -16.0, -13.4, 2.4, 2.6), (-12, .8, -11.8, -13.6, -12.6, 2, 2), (-13, .1, -12.0, -12.6, -12.3, 2, 2)], 60, 56); G_.make(m, Z['gondola'])
    for s_ in (-1, 1):
        for up in (-1, 1): wing(m, [(2.6, -36, 2.6 * up, 15.5, .10), (8.0, -41, 8.0 * up, 11.5, .09), (13.0, -46, 12.6 * up, 7.5, .08)], Z['fin'], sides=(s_,), n=16, cam=0, tip=.6)
    fm = fan_mesh(); q = 0
    for y in (26, 2, -24):
        for s_ in (-1, 1): w = float(B.wide(np.float64(y), np.float64(-5.0))); place(col, fm, (s_ * (w + 3.4), y, -6.0), (-pi / 2, 0, 0), scale=1.9, name=f'fan_{name}_{q}'); q += 1; m.tube([(s_ * (w - .6), y, -5.0), (s_ * (w + 1.7), y, -5.8)], .34, Z['pylon'], 12)
    for sg in (-1, 1): decal(m, write('ZENITH', 7.5)[0], lambda u, v, sg=sg: B.side(6 + sg * u, 2.5 + v, sg, .06), 1.15, Z['mark'], 1.5)
    lamp(m, B.deck(0, 6, 1)[0], .36, 'lbeacon'); lamp(m, G_.deck(0, 6, -1)[0], .36, 'lbeacon', (0, 0, -1)); lamp(m, (0, -58.95, .8), .26, 'lstrobe', (0, -1, 0))
    m.make(name + '_body', col); return col
def ferry(name):
    """Fast ferry with two hulls, 42 m."""
    col = hide(name); m = M(); W_ = Z['white']
    for s_ in (-1, 1): L_ = Loft([(21, 0, 3.6, 3.6, 3.6, 2, 2), (20.4, .25, 3.7, 1.2, 3.4, 2, 2), (17, .95, 3.6, -.8, 3.0, 3, 2), (6, 1.45, 3.3, -1.2, 2.6, 4, 2.2), (-20, 1.45, 3.2, -1.1, 2.6, 4, 2.4), (-20.6, 1.4, 3.2, -1.0, 2.6, 4, 2.4)], 40, 32); q = len(m.v); L_.P[..., 0] += s_ * 4.3; L_.make(m, Z['ferryhull'])
    o = lambda a, b, w, n_, r=1.2: rpoly([(-w, a), (w, a), (w, b - n_), (w * .45, b), (-w * .45, b), (-w, b - n_)], r, .8)
    m.slab(o(-20.4, 17.5, 5.7, 5.5), 3.1, 3.7, W_); m.slab(o(-17.5, 15.0, 5.2, 5.0), 3.7, 6.3, Z['shipglass'], Z['white'], W_); m.slab(o(-17.8, 15.4, 5.45, 5.0), 6.2, 6.6, W_); m.slab(o(-14.5, 10.5, 4.7, 4.0), 6.6, 8.9, Z['shipglass'], W_, W_); m.slab(o(-15.2, 11.2, 5.0, 4.0), 8.8, 9.15, W_); m.slab(o(1.5, 8.2, 2.7, 2.4), 9.15, 11.2, Z['shipglass'], W_, W_); m.slab(o(1.0, 8.8, 3.0, 2.5), 11.1, 11.4, W_)
    m.tube([(0, 2.5, 11.4), (0, 1.8, 15.2)], [.28, .10], W_, 10); m.box((0, 1.9, 14.2), (3.0, .18, .30), W_); m.box((0, -8, 9.35), (6.2, 9.5, .3), Z['solar'])
    for s_ in (-1, 1): lathe_rail(m, np.c_[np.full(18, s_ * 5.0), np.linspace(-14.5, 9.5, 18), np.full(18, 9.15)], 1.05, 2.4, 'steel', .04)
    m.make(name + '_body', col); return col
def drone(name):
    """Parcel drone, 1.5 m: a white shell, four arms with blurred rotors, a box below."""
    col = hide(name); m = M(); iso(m, lambda p: U(.05, ell(p, (0, .04, .06), (.20, .34, .11)), rbox(p, (0, -.10, .04), (.13, .22, .07), .05)), (-.3, -.5, -.15), (.3, .5, .25), .036, Z['white']); m.box((0, 0, -.17), (.36, .44, .26), Z['parcel'], bevel=.015); m.box((0, 0, -.035), (.30, .36, .03), Z['dark'])
    for sx in (-1, 1):
        for sy in (-1, 1): c = A((sx * .47, sy * .43 + .02, .13)); m.tube([(sx * .10, sy * .16, .06), c - (0, 0, .03)], [.030, .020], Z['carbon'], 8); lathe(m, [(.045, -.06), (.045, .03), (.02, .06), (.002, .065)], Z['dark'], 12, c); lathe(m, np.c_[np.linspace(.04, .30, 4), np.full(4, .055)], Z['disc_s'], 28, c, side=-1); m.tube([(sx * .16, sy * .20, 0), (sx * .20, sy * .22, -.36)], .010, Z['carbon'], 5)
    m.ball((0, .33, .02), .045, Z['rubber2'], 10); m.ball((0, -.30, .10), .032, Z['lbeacon'], 8); m.make(name + '_body', col); return col

# ================================================================ lift capsule
def lift_pod(name):
    col = hide(name); m = M(); I = M(); G = M(); R0 = 2.10; pr = Spl([0, .1, 1.5, 2.95, 3.05], [2.045, 2.06, 2.15, 2.06, 2.045]); rnd = random.Random(2)
    B = Skin(lambda u, v: np.stack([pr(v) * np.sin(u / R0), pr(v) * np.cos(u / R0), v], -1), -1); C2 = 2 * pi * R0; n = 10; w = C2 / n       # u = 0 is the door side, +Y
    for i in range(n):
        u = (i - n / 2 + .0) * w; q = rect(u - w / 2 + .030, u + w / 2 - .030, .115, 2.935, .16, .09)
        if i == n // 2: continue
        B.sheet(G, q, Z['clear'], st=.16); B.sheet(G, q, Z['clear'], off=-.022, st=.3, flip=True); B.wall(m, q, .002, -.024, Z['steel'], 1); B.bead(m, B.grow(q, -.006), .022, .008, Z['rubber'], -.004)
        B.bead(m, np.c_[np.full(30, u + w / 2), np.linspace(.05, 3.0, 30)], .050, .032, Z['white'], -.012, closed=False, n=8); B.bead(m, np.c_[np.full(30, u + w / 2), np.linspace(.05, 3.0, 30)], .010, .005, Z['gold'], .019, closed=False)
        if i in (2, 3, 4, 6, 7): B.sheet(G, rect(u - w / 2 + .07, u + w / 2 - .07, .16, .30, .05, .06), Z['smoke'], off=.002, st=.2)
    B.bead(m, np.c_[np.full(30, -w / 2), np.linspace(.05, 3.0, 30)], .050, .032, Z['white'], -.012, closed=False, n=8)
    for a, b in ((-w / 2 + .034, -.004), (.004, w / 2 - .034)):       # door leaves
        q = rect(a, b, .10, 2.95, .05, .06); g = rect(a + .075, b - .075, .24, 2.80, .10, .06); B.panel(m, q, Z['gold'], [g], off=.004, gap=0, depth=.045, st=.08); B.sheet(I, B.grow(q, -.004), Z['champ'], [B.grow(g, .003)], off=-.045, st=.1, flip=True); B.bead(m, B.grow(g, -.006), .018, .008, Z['rubber'], -.008); B.sheet(G, g, Z['clear'], off=-.014, st=.16)
        s_ = 1 if a > 0 else -1; B.bead(m, np.c_[np.full(12, s_ * .042), np.linspace(.85, 1.45, 12)], .020, .030, Z['steel'], .008, closed=False)
    B.flat(m, np.c_[np.linspace(-.5, .5, 20), np.full(20, 3.0)], .018, Z['lcyan'], .004)
    # base and roof caps, in rings with real gaps
    def ring(P, mat, n=128, **k): m.revolve(P, Z[mat], n=n, **k)
    ring([(2.045, .055), (2.12, .055), (2.165, .045), (2.185, .02), (2.185, -.075), (2.17, -.10), (2.13, -.105)][::-1], 'white'); ring([(2.13, -.105), (2.13, -.150)][::-1], 'dark'); ring([(2.14, -.112), (2.196, -.112), (2.2, -.118), (2.2, -.142), (2.196, -.148), (2.14, -.148)][::-1], 'gold')
    ring([(1.62, -.545), (1.80, -.46), (2.00, -.335), (2.12, -.215), (2.15, -.165), (2.14, -.152)], 'white'); ring([(1.58, -.535), (1.62, -.52)], 'dark'); ring([(1.50, -.585), (1.52, -.600), (1.58, -.575), (1.59, -.555)], 'lwarm'); ring([(.62, -.755), (.9, -.735), (1.2, -.685), (1.47, -.605), (1.49, -.585)], 'white'); ring([(.60, -.74), (.62, -.74)], 'dark'); ring([(0, -.78), (.40, -.775), (.57, -.76), (.60, -.745)], 'gold'); ring([(0, -.784), (.20, -.782), (.22, -.77)], 'lwhite', 40)
    ring([(2.045, 2.985), (2.12, 2.985), (2.165, 2.995), (2.185, 3.02), (2.185, 3.10), (2.17, 3.125), (2.13, 3.13)], 'white'); ring([(2.13, 3.13), (2.13, 3.18)], 'dark'); ring([(2.14, 3.137), (2.196, 3.137), (2.2, 3.143), (2.2, 3.167), (2.196, 3.173), (2.14, 3.173)], 'gold')
    ring([(2.14, 3.178), (2.15, 3.19), (2.12, 3.245), (2.00, 3.36), (1.80, 3.475), (1.62, 3.555)], 'white'); ring([(1.62, 3.53), (1.58, 3.545)], 'dark'); ring([(1.585, 3.535), (1.59, 3.572), (1.56, 3.588), (1.515, 3.590), (1.51, 3.560)], 'white'); ring([(1.51, 3.578), (1.485, 3.582)], 'rubber'); ring([(.40, 3.795), (.385, 3.822), (.355, 3.830), (.15, 3.848), (0, 3.852)], 'champ'); ring([(.40, 3.795), (.405, 3.770), (.36, 3.755)][::-1], 'champ')
    DO = Spl([0, .36, .62, .9, 1.2, 1.5], [3.835, 3.808, 3.783, 3.742, 3.680, 3.578]); q = np.linspace(1.50, .38, 14); G.revolve(np.c_[q, DO(q)], Z['clear'], n=128)      # a glass dome: from above one looks down on the people
    for i in range(12): a = (i + .5) * 2 * pi / 12; m.tube(np.c_[q * sin(a), q * cos(a), DO(q) + .006], np.full(14, .017), Z['gold'], 8); m.tube(np.c_[q * sin(a), q * cos(a), DO(q) - .030], np.full(14, .024), Z['white'], 8)
    m.tube([(.95 * sin(a), .95 * cos(a), DO(.95) + .004) for a in np.linspace(0, 2 * pi, 97)], .012, Z['gold'], 8)
    for z, zz, mt, s_ in ((3.30, 3.52, 'dark', 1), (-.265, -.49, 'dark', -1)):
        for i in range(20):
            a = (i + .5) * 2 * pi / 20; r0, r1 = 2.115, 1.622; q = np.linspace(0, 1, 10); r_ = r0 + (r1 - r0) * q; P = Spl([1.62, 1.80, 2.0, 2.12], [3.555, 3.475, 3.36, 3.245] if s_ > 0 else [-.545, -.46, -.335, -.215])(r_); m.tube(np.c_[r_ * sin(a), r_ * cos(a), P], .0045, Z['dark'], 6)
    for s_ in (-1, 1):            # guide carriage at the back, -Y
        m.box((s_ * .42, -2.26, 1.5), (.16, .20, 2.7), Z['white'], bevel=.04)
        for z in (.30, 1.1, 1.9, 2.7): m.box((s_ * .42, -2.385, z), (.24, .09, .34), Z['steel'], bevel=.02); m.box((s_ * .42, -2.435, z), (.10, .02, .26), Z['lcyan'])
    # inside
    I.revolve([(1.42, .0), (0, 0)], Z['teak'], n=64, smooth=False); I.revolve([(1.46, .002), (1.42, .002)], Z['gold'], n=96, smooth=False); I.revolve([(1.96, 0), (1.46, 0)], Z['cream'], n=96, smooth=False); I.revolve([(2.02, .012), (1.965, .010), (1.96, 0)], Z['lwarm'], n=96)
    I.revolve([(1.55, 2.95), (1.50, 2.97), (1.50, 3.52), (1.56, 3.54)][::-1], Z['lining'], n=96); I.revolve([(.44 + .035 * cos(b), 3.02 + .035 * sin(b)) for b in np.linspace(0, 2 * pi, 13)], Z['lwarm'], n=72); [I.tube([(.44 * sin(a), .44 * cos(a), 3.05), (.33 * sin(a), .33 * cos(a), 3.77)], .006, Z['steel'], 6) for a in (0, 2 * pi / 3, 4 * pi / 3)]
    I.revolve([(1.55, 2.95), (1.57, 2.93), (1.64, 2.93), (1.66, 2.95)], Z['lwarm'], n=96); I.revolve([(1.66, 2.95), (2.05, 2.96)], Z['lining'], n=96, smooth=False)
    for i in range(40): a = i * 2 * pi / 40; I.box((1.275 * sin(a), 1.275 * cos(a), 3.00), (.022, .45, .07), Z['wood'], (0, 0, -a))      # sun blades of wood under the edge of the dome
    I.revolve([(1.055, 2.955), (1.07, 2.955), (1.07, 3.045), (1.055, 3.045), (1.055, 2.955)], Z['wood'], n=72)
    a = np.linspace(radians(38), radians(322), 90); I.tube(np.c_[1.90 * np.sin(a), 1.90 * np.cos(a), a*0 + 1.05], .024, Z['gold'], 12); I.tube(np.c_[1.93 * np.sin(a), 1.93 * np.cos(a), a*0 + .18], .010, Z['steel'], 8)
    for q in np.linspace(a[0], a[-1], 11): I.tube([(1.92 * sin(q), 1.92 * cos(q), 0), (1.92 * sin(q), 1.92 * cos(q), .95), (1.90 * sin(q), 1.90 * cos(q), 1.04)], .013, Z['steel'], 8)
    def arc(p, r0, wr, z0, hz, ang, k): q, t = np.hypot(p[:, 0], p[:, 1]), np.arctan2(p[:, 0], -p[:, 1]); d = np.stack([np.abs(q - r0) - wr + k, np.abs(p[:, 2] - z0) - hz + k, (np.abs(t) - ang) * r0 + k], 1); return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - k
    iso(I, lambda p: arc(p, 1.46, .225, .47, .075, .74, .05), (-1.5, -1.8, .35), (1.5, -.7, .6), .036, Z['coral']); iso(I, lambda p: arc(p, 1.48, .17, .10, .30, .69, .03), (-1.4, -1.8, -.1), (1.4, -.7, .42), .045, Z['white'], keep=lambda c: c[:, 2] > -.06)
    for x, y in ((1.52, -.42), (-1.55, -.30)): I.revolve([(.0, .02), (.13, .02), (.19, .20), (.20, .44), (.185, .45), (.175, .40), (0, .39)], Z['white'], (x, y, 0), 28); flowers(I, rnd, [(x + rnd.gauss(0, .10), y + rnd.gauss(0, .10), .50 + rnd.random() * .42) for _ in range(60)], .055, ('leaf', 'fwhite', 'leaf', 'fcoral'), 5)
    folk('a b c'); who(col, rnd, 'f_b', (.80, 1.25, 0), -.5, (.86, .55, .12), .97); who(col, rnd, 'f_a', (-.35, .35, 0), .5, (.05, .33, .36), 1.03); who(col, rnd, 'f_c', (-1.42, .72, 0), .75, (.80, .24, .15), 1.0)
    for q, k in ((m, 'body'), (I, 'inside'), (G, 'glass')): q.ctx = [m, I, G]; q.make(f'{name}_{k}', col)
    return col

# ================================================================ garden robot
def robot(name):
    col = hide(name); m = M(); rnd = random.Random(6); v = .0115; ax = lambda p: np.c_[np.abs(p[:, 0]), p[:, 1:]]; W = Z['white']
    bod = lambda p: U(.05, ell(p, (0, 0, .43), (.255, .235, .285)), ell(p, (0, .02, .33), (.235, .235, .17))); lo, hi = (-.34, -.34, .1), (.34, .34, .8); z = lambda p: p[:, 2]; k = .015
    iso(m, bod, lo, hi, .03, Z['dark'], off=-.014)
    iso(m, lambda p: smax(smax(bod(p), .175 - z(p), .03), z(p) - .505, k), lo, hi, v, W); iso(m, lambda p: smax(smax(bod(p) - .004, .513 - z(p), k), z(p) - .565, k), lo, hi, v, Z['fcoral']); iso(m, lambda p: smax(smax(bod(p), .573 - z(p), k), z(p) - .685, k), lo, hi, v, W)
    m.revolve([(.115, .665), (.10, .70), (.085, .735), (.10, .76)], Z['dark'], n=32); m.revolve([(.118, .690), (.124, .697), (.118, .704)], Z['gold'], n=40)
    hd = lambda p: U(.06, ell(p, (0, .01, .85), (.215, .175, .140)), ell(p, (0, .03, .83), (.19, .165, .115))); vis = lambda p: ell(p, (0, .16, .85), (.180, .16, .098)); lo, hi = (-.3, -.25, .65), (.3, .25, 1.05)
    iso(m, lambda p: smax(hd(p), -(vis(p) - .006), .020), lo, hi, .0095, W); iso(m, lambda p: smax(hd(p) + .006, vis(p) - .010, .006), lo, hi, .0105, Z['rubber2'])
    def face(x, z_, up=0):
        a, b = 0.0, .4
        for _ in range(30): c = (a + b) / 2; a, b = (c, b) if hd(A([[x, c, z_]]))[0] + .006 < 0 else (a, c)
        return a
    for s_ in (-1, 1):
        n = 40; a = np.linspace(0, 2 * pi, n, endpoint=False); P = []
        for r in (1, .8, .5, .2, .01): P.append([(s_ * .070 + .026 * r * cos(q), face(s_ * .070 + .026 * r * cos(q), .860 + .036 * r * sin(q)) + .0016, .860 + .036 * r * sin(q)) for q in a])
        m.grid(np.stack(P, 1), Z['eye'], cu=True, flip=True)
        m.revolve([(0, .030), (.030, .028), (.047, .018), (.052, 0), (.050, -.02)][::-1], Z['fcoral'], (s_ * .205, 0, .85), 28, rot=(0, s_ * pi / 2, 0)); m.revolve([(.030, .0305), (.034, .033), (.038, .027)], Z['gold'], (s_ * .205, 0, .85), 28, rot=(0, s_ * pi / 2, 0))
    x = np.linspace(-.022, .022, 12); m.tube([(q, face(q, .818 + 10 * q * q) + .001, .818 + 10 * q * q) for q in x], .0028, Z['eye'], 6)
    m.tube(bez((0, -.02, .985), (0, -.03, 1.02), (.004, -.02, 1.05), n=8), .005, Z['leaf'], 8)       # sprout
    for s_, l, r_ in ((1, .085, .35), (-1, .070, -.25)):
        t = np.linspace(0, 1, 9); w = .026 * np.sin(t**.8 * pi)**.9; c = np.c_[s_ * t * l, -.02 + t * l * r_, 1.05 + .045 * np.sin(t * 2.0)]; m.grid(np.stack([c + (0, 1, 0) * w[:, None] * A((0, 1, 0)) + A((0, 0, .008)) * (w / .026)[:, None], c, c - A((0, 1, 0)) * w[:, None] + A((0, 0, .008)) * (w / .026)[:, None]], 1), Z['leaf'])
    for s_ in (-1, 1):          # wheels
        wc, rt = A((s_ * .285, -.03, .155)), (0, s_ * pi / 2, 0); m.revolve([(0, .040), (.030, .040), (.062, .034), (.096, .030), (.103, .026)][::-1], W, wc, 40, rot=rt); tr = [(.100, -.036), (.128, -.036), (.143, -.030)]
        for k_ in (-.022, -.0075, .0075, .022): tr += [(.150, k_ - .0055), (.1545, k_ - .0045), (.1545, k_ + .0045), (.150, k_ + .0055), (.1475, k_ + .0065)]
        m.revolve((tr + [(.143, .030), (.128, .036), (.100, .036), (.098, .024)]), Z['rubber'], wc, 56, rot=rt); m.revolve([(0, .050), (.022, .048), (.030, .038)][::-1], Z['fcoral'], wc, 24, rot=rt); m.revolve([(.086, .0325), (.090, .036), (.094, .031)][::-1], Z['gold'], wc, 40, rot=rt); m.revolve([(.10, -.03), (0, -.03)], Z['dark'], wc, 32, rot=rt); m.tube([wc * (.2, 1, 1), wc], .028, Z['steel'], 12)
        a = np.linspace(radians(8), radians(172), 34); e = np.sqrt(np.clip(1 - np.abs(np.linspace(-1, 1, 34))**8, 0, 1)); pr = [(.050 * np.sign(cos(q)) * abs(cos(q))**.7, .011 * np.sign(sin(q)) * abs(sin(q))**.7) for q in np.linspace(0, 2 * pi, 20, endpoint=False)]; arc = np.c_[a*0 + wc[0] - s_ * .004, wc[1] + .182 * np.cos(a), wc[2] + .182 * np.sin(a)]
        m.sweep(arc, pr, W, scale=np.c_[.25 + .75 * e, .3 + .7 * e], up=np.c_[a*0, np.cos(a), np.sin(a)]); m.tube([wc * (.6, 1, 1) + (0, 0, .165), wc + (0, 0, .180)], .020, W, 12)
        P = [A((s_ * .245, .02, .575)), A((s_ * .318, .10, .475)), A((s_ * .225, .335, .455))]; m.ball(P[0], .046, Z['fcoral'], 20)        # arms
        iso(m, lambda p: cap(p, P[0] + (P[1] - P[0]) * .28, P[1], .028, .024), (s_ * .28 - .12, -.1, .4), (s_ * .28 + .12, .2, .65), .010, W); m.ball(P[1], .029, Z['dark'], 16); iso(m, lambda p: cap(p, P[1] + (P[2] - P[1]) * .10, P[2], .025, .021), (s_ * .28 - .12, .0, .38), (s_ * .28 + .12, .4, .55), .010, W); m.revolve([(.027, -.012), (.029, 0), (.027, .012)], Z['gold'], P[1] + (P[2] - P[1]) * .72, 20, rot=tuple(V(P[2] - P[1]).to_track_quat('Z', 'Y').to_euler())); m.ball(P[2] + (0, .008, 0), .030, Z['fcoral'], 16)
    m.revolve([(0, .062), (.030, .055), (.050, .030), (.052, 0), (.045, -.03), (0, -.05)][::-1], Z['rubber'], (0, .185, .052), 20, rot=(0, pi / 2, 0)); iso(m, lambda p: rbox(p, (0, .175, .125), (.075, .055, .055), .035), (-.1, .1, .05), (.1, .25, .2), .012, W)
    tr = rpoly([(-.235, .285), (.235, .285), (.235, .505), (-.235, .505)], .055, .02); k_ = lambda s_, z_: np.c_[(tr - (0, .395)) * s_ + (0, .395), np.full(len(tr), z_)]       # flower tray
    m.grid(np.stack([k_(.84, .405), k_(.92, .412), k_(1.0, .52), k_(1.03, .526), k_(1.03, .534), k_(.97, .534), k_(.95, .515)], 1), W, cu=True); m.ngon(k_(.84, .405), W, up=False); m.ngon(k_(.955, .516), Z['soil']); m.grid(np.stack([k_(1.004, .497), k_(1.012, .497), k_(1.014, .506), k_(1.006, .506)], 1), Z['fcoral'], cu=True)
    flowers(m, rnd, [(rnd.uniform(-.19, .19), rnd.uniform(.315, .475), .55 + rnd.random() * .13) for _ in range(120)], .023, ('fviolet', 'fwhite', 'fyellow', 'fpink'), 4)
    for _ in range(50): x, y = rnd.uniform(-.19, .19), rnd.uniform(.315, .475); m.tube([(x, y, .50), (x + rnd.gauss(0, .02), y + rnd.gauss(0, .02), .60)], .0016, Z['leaf'], 4)
    iso(m, lambda p: smax(ell(p, (0, -.215, .46), (.135, .085, .150)), -bod(p), .018), (-.2, -.34, .28), (.2, -.1, .65), .012, Z['tank']); m.revolve([(0, .03), (.026, .028), (.030, .02), (.030, 0)][::-1], Z['gold'], (0, -.235, .600), 20)       # water tank and hose
    m.tube(cat([(.10, -.25, .37), (.20, -.27, .30), (.27, -.17, .37), (.285, -.04, .53), (.262, .02, .60)], 30), .008, Z['fcoral'], 8)
    q = np.linspace(0, .3, 600); yb = float(q[np.argmax(bod(np.c_[q * 0, q, q * 0 + .635]) > 0)])
    for i in range(3): m.revolve([(0, .004), (.006, .003), (.007, 0)][::-1], Z['lgreen' if i == 0 else 'lwarm'], (-.03 + i * .03, yb, .635), 10, rot=(-pi / 2, 0, 0))
    m.make(name + '_body', col); return col

# ================================================================ run
PARTS = {}
def part(*names):
    def d(f):
        for n in names: PARTS[n] = f
        return f
    return d
part('train_head', 'train_car')(train); part('boat_taxi')(boat_taxi); part('boat_open')(boat_open); part('boat_sail')(boat_sail); part('flyer_a')(lambda n: fly(n, False)); part('flyer_b')(lambda n: fly(n, True)); part('lift_pod')(lift_pod); part('robot')(robot); part('balloon_a', 'balloon_b')(balloon); part('airship')(airship); part('ferry')(ferry); part('drone')(drone)
def tally(c):
    r = {}
    for o in c.objects:
        if o.type != 'MESH': continue
        mi = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('material_index', mi)
        for i, k in enumerate(np.bincount(mi, minlength=len(o.data.materials))): key_ = o.data.name.split('.')[0][:12] + ':' + o.data.materials[i].name[2:]; r[key_] = r.get(key_, 0) + int(k)
    return ' '.join(f'{k}={v}' for k, v in sorted(r.items(), key=lambda x: -x[1])[:16])
def count(c): return sum(len(o.data.polygons) for o in c.objects if o.type == 'MESH')
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; fresh(); mats()
    for n in PARTS:
        if a and not any(n.startswith(x) for x in a): continue
        t = time.time(); c = PARTS[n](n)
        if n in ('lift_pod', 'boat_open', 'boat_taxi'):       # same model without its people
            q = hide(n + '_empty'); [q.objects.link(o) for o in c.objects if o.data.name[:2] not in ('p_', 'f_') and o.data.name != 'hat']
        b = [o.matrix_world @ V(q) for o in c.objects if o.type == 'MESH' for q in o.bound_box] if bpy.context.view_layer.update() is None else 0
        lo, hi = np.min(b, 0), np.max(b, 0); print('INFO', n, 'faces', count(c), 'unique', sum(len(x.polygons) for x in {o.data for o in c.objects if o.type == 'MESH'}), 'min', lo.round(2), 'max', hi.round(2), f'{time.time() - t:.1f}s', flush=True); print('INFO  ', tally(c))
    save('veh_wip' if a else 'vehicles')
