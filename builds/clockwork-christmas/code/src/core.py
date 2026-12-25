"""Shared kit: mesh builder with bevelled primitives, objects, instances, animation curves. Read the docstrings, every place uses these."""
import bpy, bmesh, random, sys, os, numpy as np
from math import *
from mathutils import Vector as V, Matrix, Quaternion, Euler, noise
from pathlib import Path as FP
import layout as L
from layout import T, FPS, NF, ease, lin, lock, tick, cl
D = bpy.data; ROOT = FP(__file__).resolve().parent.parent; ASSETS = ROOT / 'assets'; WORK = ROOT / 'work'
rad = radians; TAU = 2 * pi
# ------------------------------------------------------------------ matrices
def loc(x=0, y=0, z=0): return Matrix.Translation((x, y, z) if not hasattr(x, '__len__') else tuple(x))
def rx(a): return Matrix.Rotation(a, 4, 'X')
def ry(a): return Matrix.Rotation(a, 4, 'Y')
def rz(a): return Matrix.Rotation(a, 4, 'Z')
def sc(x, y=None, z=None): return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))
def look(d, up=(0, 0, 1)):
    """Rotation that turns +Y into direction d and keeps Z near up."""
    y = V(d).normalized(); x = y.cross(V(up)); x = x.normalized() if x.length > 1e-6 else V((1, 0, 0)); z = x.cross(y); return Matrix((x, y, z)).transposed().to_4x4()
aim = look      # use this name: after 'import look' the word look means the light and camera file
def hinge(p, axis, a):
    """Turn by angle a around the line through p along axis."""
    return loc(*p) @ Matrix.Rotation(a, 4, V(axis)) @ loc(*(-V(p)))
# ------------------------------------------------------------------ primitives. Each returns (vertices Nx3, list of faces)
def box(sx, sy, sz, b=.02, c=(0, 0, 0)):
    """Box with chamfered edges, full sizes sx sy sz around centre c. b is the chamfer width."""
    b = min(b, .45 * min(sx, sy, sz)); h = np.array([sx, sy, sz]) / 2; v = []; idx = {}
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                for a in range(3): q = np.array([i, j, k]) * (h - b); q[a] = (i, j, k)[a] * h[a]; idx[i, j, k, a] = len(v); v.append(q)
    f = []
    for a in range(3):
        u, w = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            q = []
            for p, r in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0, 0, 0]; k[a] = s; k[u] = p; k[w] = r; q.append(idx[(*k, a)])
            f.append(q if s > 0 else q[::-1])
        for p in (-1, 1):
            for r in (-1, 1): k0 = [0, 0, 0]; k0[u] = p; k0[w] = r; k0[a] = -1; k1 = list(k0); k1[a] = 1; q = [idx[(*k0, u)], idx[(*k1, u)], idx[(*k1, w)], idx[(*k0, w)]]; f.append(q if p * r < 0 else q[::-1])
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1): q = [idx[i, j, k, a] for a in range(3)]; f.append(q if i * j * k > 0 else q[::-1])
    return np.array(v) + np.array(c), f
def lathe(prof, n=48, a0=0., a1=TAU):
    """Turn a profile [(radius, z), ...] around z. Go up on the outside and the faces point outward. Radius 0 closes the end."""
    full = abs(a1 - a0 - TAU) < 1e-6; m = n if full else n + 1; A = a0 + (a1 - a0) * np.arange(m) / n; v = []; row = []
    for r, z in prof:
        if r < 1e-7: row.append([len(v)]); v.append((0, 0, z))
        else: row.append(list(range(len(v), len(v) + m))); v += [(r * c, r * s, z) for c, s in zip(np.cos(A), np.sin(A))]
    f = []
    for p, q in zip(row, row[1:]):
        for i in range(n):
            j = (i + 1) % m
            if len(p) == 1 and len(q) == 1: break
            f.append([p[0], q[j], q[i]] if len(p) == 1 else [p[i], p[j], q[0]] if len(q) == 1 else [p[i], p[j], q[j], q[i]])
    return np.array(v, float), f
def disc(r, h, b=.02, n=64, r0=0.):
    """Round plate from z 0 to h with chamfered rims, with a hole of radius r0."""
    return lathe(([(0, 0)] if r0 == 0 else [(r0, b), (r0 + b, 0)]) + [(r - b, 0), (r, b), (r, h - b), (r - b, h)] + ([(0, h)] if r0 == 0 else [(r0 + b, h), (r0, h - b), (r0, b)]), n)
def ball(r=1., n=24, c=(0, 0, 0), squash=1.):
    m = max(n // 2, 4); v, f = lathe([(r * sin(pi * j / m) if 0 < j < m else 0, -r * cos(pi * j / m) * squash) for j in range(m + 1)], n); return v + np.array(c), f
def tube(P, r, n=8, closed=False, caps=True):
    """Round rod along points P. r is one radius or one per point."""
    P = np.array(P, float); m = len(P); R = np.full(m, r, float) if np.isscalar(r) else np.array(r, float); t = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    x = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); X = [x]
    for i in range(1, m): x = X[-1] - t[i] * (X[-1] @ t[i]); X.append(x / (np.linalg.norm(x) + 1e-12))
    X = np.array(X)
    if closed:      # spread the leftover twist
        y = X[-1] - t[0] * (X[-1] @ t[0]); y /= np.linalg.norm(y); w = atan2(np.cross(y, X[0]) @ t[0], y @ X[0]); a = w * np.arange(m) / m; Yb = np.cross(t, X); X = X * np.cos(a)[:, None] + Yb * np.sin(a)[:, None]
    Y = np.cross(t, X); a = TAU * np.arange(n) / n; v = (P[:, None] + R[:, None, None] * (X[:, None] * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None])).reshape(-1, 3)
    f = [[i * n + j, i * n + (j + 1) % n, ((i + 1) % m) * n + (j + 1) % n, ((i + 1) % m) * n + j] for i in range(m if closed else m - 1) for j in range(n)]
    if caps and not closed: f += [list(range(n))[::-1], [(m - 1) * n + j for j in range(n)]]
    return v, f
def grid(fn, nu, nv):
    """Surface fn(u, v) -> point for u, v in 0..1. Faces point along du x dv."""
    v = np.array([fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)], float); w = nu + 1; return v, [[j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i] for j in range(nv) for i in range(nu)]
def sheet(fn, nu, nv, th):
    """A thin bent sheet with real thickness th (petals, sails, curved panels). fn as in grid."""
    v, f = grid(fn, nu, nv); w = nu + 1; e = 1e-3; N = []
    for j in range(nv + 1):
        for i in range(nu + 1): u, q = i / nu, j / nv; a = np.array(fn(min(u + e, 1), q)) - np.array(fn(max(u - e, 0), q)); b = np.array(fn(u, min(q + e, 1))) - np.array(fn(u, max(q - e, 0))); c = np.cross(a, b); N.append(c / (np.linalg.norm(c) + 1e-12))
    m = len(v); B = v - np.array(N) * th; rim = [i for i in range(w)] + [j * w + nu for j in range(1, nv + 1)] + [nv * w + i for i in range(nu - 1, -1, -1)] + [j * w for j in range(nv - 1, 0, -1)]
    return np.vstack([v, B]), f + [[m + q for q in p[::-1]] for p in f] + [[rim[(i + 1) % len(rim)], rim[i], m + rim[i], m + rim[(i + 1) % len(rim)]] for i in range(len(rim))]
def _curve(c):
    """Turns a curve into vertices and faces without touching the scene, so it stays fast however many objects exist."""
    o = D.objects.new('tmp', c); m = o.to_mesh(); v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); f = [list(p.vertices) for p in m.polygons]; o.to_mesh_clear(); D.objects.remove(o); D.curves.remove(c) if c.users == 0 else None; return v.reshape(-1, 3), f
def plate(outlines, h, b=.012, res=1):
    """Flat metal plate cut from closed outlines [[(x, y), ...], ...] with bevelled rims, z from 0 to h. An outline inside another one is a hole. Good for gears, fretwork, facades, ornaments."""
    c = D.curves.new('plate', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; b = min(b, h * .45); c.extrude = h / 2 - b; c.bevel_depth = b; c.bevel_resolution = res; c.offset = -b
    for P in outlines: s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.points.foreach_set('co', np.c_[np.array(P, float)[:, :2], np.zeros(len(P)), np.ones(len(P))].ravel()); s.use_cyclic_u = True
    v, f = _curve(c); v[:, 2] += h / 2; return v, f
def glyphs(key, make):
    """Letters as finished meshes in work/glyph, so a rented machine without the font builds exactly the same ones."""
    import hashlib; c = WORK / 'glyph' / (hashlib.md5(repr(key).encode()).hexdigest() + '.npz')
    if c.exists(): z = np.load(c); return z['v'], [q.tolist() for q in np.split(z['f'], z['n'])]
    if os.name != 'nt': raise SystemExit(f'WARN letters {key} are not in work/glyph, build once on the PC first')
    v, f = make(); c.parent.mkdir(exist_ok=True); np.savez_compressed(c, v=v, f=np.concatenate([np.array(q) for q in f]), n=np.cumsum([len(q) for q in f])[:-1]); return v, f
def text(s, size=1., h=.05, b=.01, font='constanb.ttf', space=1.1, res=2):
    """Raised letters, centred, standing up from z 0 to h, reading along x."""
    def make():
        c = D.curves.new('text', 'FONT'); c.body = s; c.font = D.fonts.load('C:/Windows/Fonts/' + font, check_existing=True); c.size = size; c.extrude = h / 2 - b; c.bevel_depth = b; c.bevel_resolution = res; c.offset = -b * .5; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = space; c.resolution_u = 6
        v, f = _curve(c); v[:, 2] += h / 2; return v, f
    return glyphs(('text', s, size, h, b, font, space, res), make)
def ring_pts(r, n=48, z=0., a0=0., a1=TAU): return [(r * cos(a0 + (a1 - a0) * i / n), r * sin(a0 + (a1 - a0) * i / n), z) for i in range(n if abs(a1 - a0 - TAU) < 1e-6 else n + 1)]
def gear(r, teeth, h=.08, spokes=5, hub=.22, rim=.80, depth=None, b=.008, hole=.07):
    """Watch gear with curved teeth, spoke windows and hub, z 0 to h. r is the pitch radius. Two gears mesh when the distance is the sum of their r and their teeth have the same size: teeth proportional to r."""
    d = depth or TAU * r / teeth * .36; P = []
    for i in range(teeth):
        for u, q in ((-.27, -1), (-.235, -.35), (-.17, .45), (-.09, 1), (.09, 1), (.17, .45), (.235, -.35), (.27, -1), (.5, -1.12)): a = TAU * (i + u) / teeth; P.append(((r + d * q) * cos(a), (r + d * q) * sin(a)))
    out = [P]; r1, r0 = (r - d) * rim, r * hub
    if spokes:
        w = r * .055
        for i in range(spokes):
            a, e = TAU * i / spokes, TAU * (i + 1) / spokes; A = np.linspace(a + asin(min(w / r1, .9)), e - asin(min(w / r1, .9)), 10); B = np.linspace(e - asin(min(w / r0, .9)), a + asin(min(w / r0, .9)), 6); out.append([(r1 * cos(q), r1 * sin(q)) for q in A] + [(r0 * cos(q), r0 * sin(q)) for q in B])
    if hole: out.append([(r * hole * cos(q), r * hole * sin(q)) for q in np.linspace(0, TAU, 14, endpoint=False)])
    return plate(out, h, b)
def screw(r=.05, h=.03):
    """Slotted screw head, z 0 to h."""
    v, f = lathe([(r * .96, 0), (r, h * .35), (r * .9, h * .8), (r * .72, h), (0, h)], 20); a = box(r * 1.5, r * .22, h * .3, .001, (0, 0, h * .98)); return join((v, f), a)
def join(*gs):
    v = []; f = []; n = 0
    for a, b in gs: v.append(a); f += [[i + n for i in q] for q in b]; n += len(a)
    return np.vstack(v), f
def move(g, M): v, f = g; M = np.array(M); w = v @ M[:3, :3].T + M[:3, 3]; return w, (f if np.linalg.det(M[:3, :3]) > 0 else [q[::-1] for q in f])
# ------------------------------------------------------------------ building objects
class Geo:
    """Collects primitives with materials into one mesh.   g = Geo(); g.add(box(1, 1, 1), 'gold', loc(0, 0, .5)); o = g.make('Name')"""
    def __init__(s): s.v = []; s.f = []; s.m = []; s.n = 0; s.names = []; s.flat = []
    def add(s, g, mat, M=None, flat=False):
        v, f = move(g, M) if M is not None else g; s.v.append(v); s.f += [[i + s.n for i in q] for q in f] if s.n else f; s.n += len(v)
        if mat not in s.names: s.names.append(mat)
        s.m += [s.names.index(mat)] * len(f); s.flat += [flat] * len(f); return s
    def mesh(s, name='m', angle=38):
        from mats import mat
        m = D.meshes.new(name); m.from_pydata(np.vstack(s.v).tolist(), [], s.f); m.polygons.foreach_set('material_index', np.array(s.m, np.int32)); m.polygons.foreach_set('use_smooth', ~np.array(s.flat, bool)); m.set_sharp_from_angle(angle=rad(angle))
        for q in s.names: m.materials.append(mat(q) if isinstance(q, str) else q)
        m.update(); return m
    def make(s, name='o', M=None, parent=None, angle=38): return put(name, s.mesh(name, angle), M, parent)
_coll = [None]
def use(name):
    """All objects made after this call go into the collection of that part."""
    c = D.collections.get(name)
    if not c: c = D.collections.new(name); bpy.context.scene.collection.children.link(c)
    _coll[0] = c; return c
def put(name, data=None, M=None, parent=None):
    """New object for a mesh, light or None (an empty). Many objects may share one mesh, that costs almost no memory."""
    o = D.objects.new(name, data); (_coll[0] or bpy.context.scene.collection).objects.link(o)
    if parent: o.parent = parent
    if M is not None: o.matrix_local = M
    return o
def one(g, mat, name='o', M=None, parent=None, angle=38): return Geo().add(g, mat).make(name, M, parent, angle)
def scatter(name, meshes, Ms, pick=None):
    """Thousands of still copies: a cloud of instances. meshes is a list of mesh data, Ms a list of 4x4 matrices, pick the index of the mesh for each. Much lighter than objects."""
    Ms = np.array([np.array(m) for m in Ms]).reshape(-1, 4, 4); pick = np.array(pick if pick is not None else np.arange(len(Ms)) % len(meshes), np.int32); out = []
    for k, me in enumerate(meshes):
        S = Ms[pick == k]
        if not len(S): continue
        p = D.meshes.new(f'{name}{k}pts'); p.vertices.add(len(S)); p.vertices.foreach_set('co', S[:, :3, 3].astype(np.float32).ravel()); s = np.linalg.norm(S[:, :3, :3], axis=1); q = np.array([Matrix((S[i, :3, :3] / s[i]).tolist()).to_quaternion() for i in range(len(S))], np.float32)
        for n, t, a in (('sca', 'FLOAT_VECTOR', s), ('rot', 'QUATERNION', q)): at = p.attributes.new(n, t, 'POINT'); at.data.foreach_set('vector' if t == 'FLOAT_VECTOR' else 'value', np.asarray(a, np.float32).ravel())
        src = D.objects.new(f'{name}{k}src', me); hid = D.collections.get('sources') or D.collections.new('sources'); hid.objects.link(src); o = put(f'{name}{k}', p); md = o.modifiers.new('scatter', 'NODES'); md.node_group = _scatter_group(src); out.append(o)
    return out
def _scatter_group(src):
    g = D.node_groups.new('Scatter_' + src.name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = g.nodes.new; k = g.links.new
    i, o, p, s = n('NodeGroupInput'), n('NodeGroupOutput'), n('GeometryNodeInstanceOnPoints'), n('GeometryNodeObjectInfo'); s.inputs['Object'].default_value = src; s.inputs['As Instance'].default_value = True; a, b = n('GeometryNodeInputNamedAttribute'), n('GeometryNodeInputNamedAttribute'); a.data_type = 'QUATERNION'; a.inputs['Name'].default_value = 'rot'; b.data_type = 'FLOAT_VECTOR'; b.inputs['Name'].default_value = 'sca'
    mp = n('GeometryNodeMeshToPoints'); k(i.outputs[0], mp.inputs['Mesh']); k(mp.outputs[0], p.inputs['Points']); k(s.outputs['Geometry'], p.inputs['Instance']); k(a.outputs['Attribute'], p.inputs['Rotation']); k(b.outputs['Attribute'], p.inputs['Scale']); k(p.outputs[0], o.inputs[0]); return g
# ------------------------------------------------------------------ animation
def curves(idb, path, fr, A):
    """Straight-line keys for a property of an ID, one column per channel."""
    A = np.asarray(A, float).reshape(len(fr), -1); ad = idb.animation_data or idb.animation_data_create()
    if not ad.action: ad.action = D.actions.new(idb.name); ad.action_slot = ad.action.slots.new(idb.id_type, idb.name); ad.action.layers.new('L').strips.new(type='KEYFRAME')
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    for j in range(A.shape[1]):
        c = bag.fcurves.new(path, index=j if A.shape[1] > 1 else 0) if A.shape[1] > 1 else bag.fcurves.new(path); c.keyframe_points.add(len(fr)); c.keyframe_points.foreach_set('co', np.stack([fr, A[:, j]], 1).astype(np.float32).ravel()); c.keyframe_points.foreach_set('interpolation', np.ones(len(fr), np.int32)); c.update()
def anim(o, fn, f0, f1, step=1, wrap=None):
    """Animate object o. fn(f) returns its local 4x4 matrix at frame f (floats are fine). Keys run from f0 to f1, before and after it stands still. Channels that never change get no keys.
    wrap (only for the Great Tree): 'end' adds keys from L.SWAP to the last frame, 'fold' adds one jump at L.SWAP."""
    f0, f1 = max(f0, -2), min(f1, NF + 1); fr = np.arange(f0, f1 + 1e-6, step); ev = fr; P = []; Q = []; S = []; q0 = None
    if wrap: tail = np.arange(L.SWAP, NF + 2) if wrap == 'end' else np.array([L.SWAP]); ev = np.r_[fr, fr[-1], tail]; fr = np.r_[fr, L.SWAP - 1, tail]
    for f in ev:
        l, q, s = fn(float(f)).decompose()
        if q0 and q0.dot(q) < 0: q.negate()
        q0 = q; P.append(l); Q.append(q); S.append(s)
    P, Q, S = np.array(P), np.array(Q), np.array(S); o.rotation_mode = 'QUATERNION'; o.location = P[0]; o.rotation_quaternion = Q[0]; o.scale = S[0]
    for path, A in (('location', P), ('rotation_quaternion', Q), ('scale', S)):
        if np.ptp(A, axis=0).max() > 1e-6: curves(o, path, _thin(fr, A), A[_keep(A)])
def _keep(A):
    """Drops keys in the middle of straight stretches."""
    k = np.ones(len(A), bool)
    if len(A) > 2: k[1:-1] = np.abs(A[2:] - 2 * A[1:-1] + A[:-2]).max(1) > 1e-7
    return k
def _thin(fr, A): return fr[_keep(A)]
def show(o, f0, f1=None):
    """Object exists only from frame f0 to f1."""
    ks = [(0, f0 > 0), (f0, False)] + ([(f1, True)] if f1 else [])
    for f, h in ks: o.hide_render = h; o.keyframe_insert('hide_render', frame=f); o.hide_viewport = h; o.keyframe_insert('hide_viewport', frame=f)
def spin(o, M, w, axis='Z', per=None, f0=0, f1=NF):
    """Turn o around its own axis with w turns per second. per makes it move in clock ticks of that many seconds."""
    anim(o, lambda f: M @ Matrix.Rotation(TAU * w * (tick(f / FPS, per) if per else f / FPS), 4, axis), f0, f1)
# ------------------------------------------------------------------ lights
def area(p, to, sx, sy, e, col=(1, 1, 1), name='area', cam=False, spread=180):
    """Soft box or strip light. e in watts, seen in reflections but not by the camera."""
    l = D.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = col; l.spread = rad(spread); o = put(name, l); o.matrix_world = loc(*p) @ (V(to) - V(p)).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); o.visible_camera = cam; return o
def bulb(p, e, col=(1, .55, .22), r=.05, name='bulb', parent=None):
    l = D.lights.new(name, 'POINT'); l.energy = e; l.color = col; l.shadow_soft_size = r; o = put(name, l, loc(*p), parent); return o
def only(lights, *parts, block=False):
    """Light linking: these lights reach only the named parts, or with block=True everything except them."""
    key = ('all but ' if block else 'only ') + ' '.join(parts); c = D.collections.get(key)
    if not c:
        c = D.collections.new(key)
        for p in parts:
            q = D.collections.get(p) or D.collections.new(p); c.children.link(q); c.collection_children[len(c.collection_children) - 1].light_linking.link_state = 'EXCLUDE' if block else 'INCLUDE'
    for l in lights: l.light_linking.receiver_collection = c
    return lights
def glow(o, fn, f0, f1): curves(o.data, 'energy', np.arange(f0, f1 + 1), [fn(f) for f in range(int(f0), int(f1) + 1)])

def clean_swap():
    """At L.SWAP the finale jumps to its small copy. Moves the jump half a frame earlier and makes it a hard step, so motion blur cannot mix both sides. film.py calls this once."""
    k = L.SWAP; n = 0
    for a in D.actions:
        for c in a.layers[0].strips[0].channelbags[0].fcurves:
            m = len(c.keyframe_points); co = np.empty(m * 2, np.float32); c.keyframe_points.foreach_get('co', co); x = co[::2]; i = int(np.searchsorted(x, k - .01))
            if 0 < i < m and abs(x[i] - k) < .01:
                v = co[2 * i + 1]; j = i - 1
                if x[j] > k - .75: c.keyframe_points[j].co[1] = v; j -= 1
                else: c.keyframe_points.insert(k - .5, v, options={'FAST'}).interpolation = 'LINEAR'
                c.keyframe_points[j].interpolation = 'CONSTANT'; c.update(); n += 1
    print('INFO hard steps at the swap', n)
