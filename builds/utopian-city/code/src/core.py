"""Shared toolkit: mesh builder, shader expressions, materials with built-in haze, linking between part files."""
import bpy, sys, os, random, numpy as np
from math import *
from pathlib import Path
from mathutils import Vector as V, Matrix, Euler, Quaternion
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))
import layout as L
WORK = ROOT / 'work'; MAIN = Path((WORK / '.main').read_text().strip()) if (WORK / '.main').exists() else ROOT      # a helper's private copy (tools/wt.sh) uses the downloads of the main folder
ASSETS = MAIN / 'assets'
D = bpy.data

def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.fps = L.FPS; s.frame_start = 0; s.frame_end = L.NF - 1
    return s
def hexc(h):
    if not isinstance(h, str): return tuple(h) if len(h) == 4 else tuple(h) + (1,)
    return tuple(((int(h[i:i+2], 16) / 255 + .055) / 1.055)**2.4 if int(h[i:i+2], 16) > 10 else int(h[i:i+2], 16) / 255 / 12.92 for i in (0, 2, 4)) + (1,)

# ---------------------------------------------------------------- mesh builder
class Mesh:
    """Collects quads, triangles and n-gons with UVs in metres, then writes one Blender mesh."""
    def __init__(s): s.v = []; s.nv = 0; s.loops = []; s.tot = []; s.uv = []; s.mi = []; s.sm = []; s.mats = []
    def mat(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def raw(s, v, f, m, uv=None, smooth=True):
        """v: (n,3). f: (k,c) faces of equal size. uv: (n,2) per vertex or (k,c,2) per corner."""
        v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f, int)
        if len(f) == 0: return
        s.v.append(v); k, c = f.shape
        s.loops.append((f + s.nv).ravel()); s.tot.append(np.full(k, c)); s.nv += len(v)
        if uv is None: u = np.zeros((k * c, 2))
        else:
            uv = np.asarray(uv, float); u = uv.reshape(-1, 2) if uv.ndim == 3 else uv[f].reshape(-1, 2)
        s.uv.append(u); s.mi.append(np.full(k, s.mat(m))); s.sm.append(np.full(k, smooth))
    def grid(s, P, m, cu=False, cv=False, uv=None, smooth=True, flip=False):
        """Surface through P[i,j]. cu/cv close it along i/j. UVs default to metres along each direction."""
        P = np.asarray(P, float); a, b = P.shape[:2]
        if cu: P = np.concatenate([P, P[:1]], 0)
        if cv: P = np.concatenate([P, P[:, :1]], 1)
        A, B = P.shape[:2]
        if uv is None:
            du = np.linalg.norm(np.diff(P, axis=0), axis=2).max(1); dv = np.linalg.norm(np.diff(P, axis=1), axis=2).max(0)
            U, W = np.meshgrid(np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)], indexing='ij'); uv = np.stack([U, W], -1)
        i, j = np.meshgrid(np.arange(A - 1), np.arange(B - 1), indexing='ij'); q = (i * B + j).ravel()
        f = np.stack([q, q + B, q + B + 1, q + 1], 1)
        if flip: f = f[:, ::-1]
        s.raw(P.reshape(-1, 3), f, m, np.asarray(uv).reshape(-1, 2), smooth)
    def ngon(s, pts, m, up=True, uvs=1.0):
        pts = np.asarray(pts, float); n = len(pts); f = np.arange(n)[None]
        s.raw(pts, f if up else f[:, ::-1], m, pts[:, :2] * uvs, False)
    def slab(s, outline, z0, z1, side, top=None, bottom=None, smooth=True):
        """Extrude a closed 2D outline between two heights."""
        o = np.asarray(outline, float); n = len(o)
        P = np.stack([np.c_[o, np.full(n, z0)], np.c_[o, np.full(n, z1)]], 1); s.grid(P, side, cu=True, smooth=smooth)
        s.ngon(np.c_[o, np.full(n, z1)], top or side); s.ngon(np.c_[o, np.full(n, z0)], bottom or side, up=False)
    def box(s, c, size, m, rot=None, bevel=0):
        a = np.asarray(size, float) / 2
        if bevel:
            b = min(bevel, a.min() * .49); o = []
            for sx, sy, k in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
                for t in (0, .5, 1):
                    w = (k + t) * pi / 2; o.append((sx * (a[0] - b) + b * cos(w), sy * (a[1] - b) + b * sin(w)))
            o = np.array(o); pro = [(-a[2], -b), (-a[2] + b, 0), (a[2] - b, 0), (a[2], -b)]
            rings = []
            for z, ins in pro:
                sc = np.sign(o) * np.minimum(np.abs(o), np.abs(o)) + np.sign(o) * ins * .8; rings.append(np.c_[sc, np.full(len(o), z)])
            P = np.stack(rings, 1).reshape(-1, 3); q = np.stack(rings, 1).shape
            f = s._xf(P, c, rot).reshape(q); s.grid(f, m, cu=True, smooth=False)
            s.ngon(f[:, -1], m); s.ngon(f[:, 0], m, up=False); return
        x, y, z = a
        p = np.array([(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)])
        f = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        uv = np.array([[(0,0),(1,0),(1,1),(0,1)]] * 6, float) * np.array([[(2*x,2*y)]]*2 + [[(2*x,2*z)],[(2*y,2*z)]]*2)
        s.raw(s._xf(p, c, rot), f, m, uv, False)
    @staticmethod
    def _xf(p, c, rot):
        if rot is not None:
            R = np.array(rot if isinstance(rot, Matrix) else Euler(rot).to_matrix())[:3, :3]; p = p @ R.T
        return p + np.asarray(c, float)
    def revolve(s, prof, m, c=(0, 0, 0), n=32, rot=None, a0=0, a1=2 * pi, sx=1, sy=1, smooth=True):
        pr = np.asarray(prof, float); full = abs(a1 - a0 - 2 * pi) < 1e-6; a = np.linspace(a0, a1, n, endpoint=not full)
        P = np.stack([np.outer(np.cos(a) * sx, pr[:, 0]), np.outer(np.sin(a) * sy, pr[:, 0]), np.tile(pr[:, 1], (n, 1))], -1)
        s.grid(s._xf(P.reshape(-1, 3), c, rot).reshape(P.shape), m, cu=full, smooth=smooth)
    def sweep(s, path, prof, m, scale=None, twist=None, up=(0, 0, 1), closed=False, cap=True, smooth=True, prof_closed=True):
        """Move a 2D profile along a path. Profile x goes sideways, y goes along 'up'."""
        p = np.asarray(path, float); n = len(p); pr = np.asarray(prof, float)
        t = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0) - np.roll(p, 1, 0)
        t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; U = np.broadcast_to(np.asarray(up, float), p.shape).copy() if np.ndim(up) == 1 else np.asarray(up, float)
        x = np.cross(t, U); x /= np.linalg.norm(x, axis=1)[:, None] + 1e-12; y = np.cross(x, t)
        sc = np.ones((n, 2)) if scale is None else np.asarray(scale, float).reshape(n, -1) * np.ones((n, 2))
        tw = np.zeros(n) if twist is None else np.asarray(twist, float)
        a = pr[None, :, 0] * sc[:, 0:1]; b = pr[None, :, 1] * sc[:, 1:2]; ct, st = np.cos(tw)[:, None], np.sin(tw)[:, None]
        P = p[:, None] + x[:, None] * (a * ct - b * st)[..., None] + y[:, None] * (a * st + b * ct)[..., None]
        s.grid(P, m, cu=closed, cv=prof_closed, smooth=smooth, flip=True)
        if cap and not closed and prof_closed: s.ngon(P[0], m); s.ngon(P[-1], m, up=False)
    def tube(s, path, r, m, n=8, closed=False, cap=True):
        a = np.linspace(0, 2 * pi, n, endpoint=False); p = np.asarray(path, float); t = p[-1] - p[0]
        up = (0, 0, 1) if closed or abs(t[2]) < .95 * np.linalg.norm(t) else (0, 1, 0)
        s.sweep(p, np.c_[np.cos(a), np.sin(a)], m, scale=np.broadcast_to(np.asarray(r, float).reshape(-1, 1) if np.ndim(r) else r, (len(p), 1)), up=up, closed=closed, cap=cap)
    def ball(s, c, r, m, n=16, sz=1):
        a = np.linspace(-pi / 2, pi / 2, n // 2 + 1); s.revolve(np.c_[np.cos(a) * r, np.sin(a) * r * sz], m, c, n)
    def make(s, name, col=None, loc=None):
        me = D.meshes.new(name)
        if s.v:
            v = np.concatenate(s.v); lo = np.concatenate(s.loops); tot = np.concatenate(s.tot); st = np.r_[0, np.cumsum(tot)[:-1]]
            me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
            me.loops.add(len(lo)); me.loops.foreach_set('vertex_index', lo.astype(np.int32))
            me.polygons.add(len(tot)); me.polygons.foreach_set('loop_start', st.astype(np.int32))
            me.polygons.foreach_set('material_index', np.concatenate(s.mi).astype(np.int32)); me.polygons.foreach_set('use_smooth', np.concatenate(s.sm))
            me.uv_layers.new(name='UV').data.foreach_set('uv', np.concatenate(s.uv).astype(np.float32).ravel())
        for m in s.mats: me.materials.append(m)
        me.update(calc_edges=True); me.validate()
        return put(name, me, col, loc)
def put(name, data, col=None, loc=None, rot=None, scale=None):
    o = D.objects.new(name, data); (col or bpy.context.scene.collection).objects.link(o)
    if loc is not None: o.location = loc
    if rot is not None: o.rotation_euler = rot
    if scale is not None: o.scale = (scale,) * 3 if np.isscalar(scale) else scale
    return o
def coll(name, parent=None):
    c = D.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c
def hidden(name): return D.collections.new(name)      # a collection used only through instances
def inst(c, loc, rot=0, scale=1, col=None, name=None):
    o = put(name or c.name, None, col, loc, rot if np.ndim(rot) else (0, 0, rot), scale); o.instance_type = 'COLLECTION'; o.instance_collection = c; o.empty_display_size = .1; return o
def bez(*p, n=24):
    """Bezier through 3 or 4 control points."""
    p = [np.asarray(q, float) for q in p]; t = np.linspace(0, 1, n)[:, None]
    while len(p) > 1: p = [a * (1 - t) + b * t for a, b in zip(p[:-1], p[1:])]
    return p[0]
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def smoother(x): x = np.clip(x, 0, 1); return x**3 * (x * (6 * x - 15) + 10)
def cat(P, n=200):
    """Smooth curve through points, spaced evenly."""
    P = np.asarray(P, float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]; a, b, c, d = Q[i-1:i+3]
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    o = np.concatenate(o + [P[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, o[:, k]) for k in range(P.shape[1])], 1)

# ---------------------------------------------------------------- shader expressions
class S:
    """A node socket that supports normal arithmetic."""
    def __init__(s, t, k): s.t = t; s.k = k
    def _m(s, op, *a, **kw):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((s,) + a): link(s.t, x, n.inputs[i])
        for k, v in kw.items(): setattr(n, k, v)
        return S(s.t, n.outputs[0])
    def __add__(s, o): return s._m('ADD', o)
    __radd__ = __add__
    def __mul__(s, o): return s._m('MULTIPLY', o)
    __rmul__ = __mul__
    def __sub__(s, o): return s._m('SUBTRACT', o)
    def __rsub__(s, o): return s._m('MULTIPLY', -1)._m('ADD', o)
    def __truediv__(s, o): return s._m('DIVIDE', o)
    def __rtruediv__(s, o): return s._m('POWER', -1)._m('MULTIPLY', o)
    def __pow__(s, o): return s._m('POWER', o)
    def __gt__(s, o): return s._m('GREATER_THAN', o)
    def __lt__(s, o): return s._m('LESS_THAN', o)
    def __neg__(s): return s._m('MULTIPLY', -1)
    def floor(s): return s._m('FLOOR')
    def frac(s): return s._m('FRACT')
    def abs(s): return s._m('ABSOLUTE')
    def sin(s): return s._m('SINE')
    def exp(s): return s._m('EXPONENT')
    def sqrt(s): return s._m('SQRT')
    def min(s, o): return s._m('MINIMUM', o)
    def max(s, o): return s._m('MAXIMUM', o)
    def clamp(s): return s._m('ADD', 0, use_clamp=True)
    def step(s, a, b, lo=0, hi=1, kind='SMOOTHSTEP'):
        n = s.t.nodes.new('ShaderNodeMapRange'); n.interpolation_type = kind
        for i, x in enumerate((s, a, b, lo, hi)): link(s.t, x, n.inputs[i])
        return S(s.t, n.outputs[0])
    # vectors
    def _v(s, op, *a, out=0):
        n = s.t.nodes.new('ShaderNodeVectorMath'); n.operation = op
        for i, x in enumerate((s,) + a):
            if op == 'SCALE' and i == 1: link(s.t, x, n.inputs['Scale'])
            else: link(s.t, x, n.inputs[i])
        return S(s.t, n.outputs[out])
    def vadd(s, o): return s._v('ADD', o)
    def vsub(s, o): return s._v('SUBTRACT', o)
    def vmul(s, o): return s._v('MULTIPLY', o)
    def scale(s, o): return s._v('SCALE', o)
    def dot(s, o): return s._v('DOT_PRODUCT', o, out=1)
    def cross(s, o): return s._v('CROSS_PRODUCT', o)
    def length(s): return s._v('LENGTH', out=1)
    def norm(s): return s._v('NORMALIZE')
    def xyz(s):
        n = s.t.nodes.new('ShaderNodeSeparateXYZ'); link(s.t, s, n.inputs[0]); return [S(s.t, o) for o in n.outputs]
def link(t, a, sock):
    if isinstance(a, S): t.links.new(a.k, sock)
    elif isinstance(a, bpy.types.NodeSocket): t.links.new(a, sock)
    elif a is not None:
        if isinstance(a, str): a = hexc(a)
        if sock.type in ('VECTOR', 'RGBA') and np.isscalar(a): a = (a,) * len(sock.default_value)
        if sock.type == 'VECTOR' and len(a) == 4: a = a[:3]
        if sock.type == 'RGBA' and len(a) == 3: a = tuple(a) + (1,)
        sock.default_value = a
class T:
    """Short names for building one node tree."""
    def __init__(s, tree): s.t = tree
    def n(s, kind, **kw):
        n = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def node(s, kind, out=0, props=None, **inp):
        n = s.n(kind, **(props or {}))
        for k, v in inp.items(): link(s.t, v, n.inputs[k.replace('_', ' ')])
        return S(s.t, n.outputs[out])
    def val(s, x):
        n = s.n('Value'); n.outputs[0].default_value = x; return S(s.t, n.outputs[0])
    def vec(s, x=0, y=0, z=0): return s.node('CombineXYZ', X=x, Y=y, Z=z)
    def pos(s): return s.node('NewGeometry', out='Position')
    def nor(s): return s.node('NewGeometry', out='Normal')
    def inc(s): return s.node('NewGeometry', out='Incoming')
    def uv(s): return s.node('UVMap')
    def ob(s): return s.node('TexCoord', out='Object')
    def rand(s): return s.node('ObjectInfo', out='Random')
    def objloc(s): return s.node('ObjectInfo', out='Location')
    def mix(s, f, a, b):
        n = s.n('Mix', data_type='RGBA'); link(s.t, f, n.inputs[0]); link(s.t, a, n.inputs[6]); link(s.t, b, n.inputs[7]); return S(s.t, n.outputs[2])
    def fmix(s, f, a, b):
        n = s.n('Mix', data_type='FLOAT'); link(s.t, f, n.inputs[0]); link(s.t, a, n.inputs[2]); link(s.t, b, n.inputs[3]); return S(s.t, n.outputs[0])
    def noise(s, co, scale=1, detail=4, rough=.55, dist=0, w=None, out=0):
        n = s.n('TexNoise', noise_dimensions='4D' if w is not None else '3D')
        link(s.t, co, n.inputs['Vector']); link(s.t, scale, n.inputs['Scale']); link(s.t, detail, n.inputs['Detail']); link(s.t, rough, n.inputs['Roughness']); link(s.t, dist, n.inputs['Distortion'])
        if w is not None: link(s.t, w, n.inputs['W'])
        return S(s.t, n.outputs[out])
    def white(s, co, out=0): n = s.n('TexWhiteNoise'); link(s.t, co, n.inputs['Vector']); return S(s.t, n.outputs[out])
    def voro(s, co, scale=1, feature='F1', out=0, rnd=1):
        n = s.n('TexVoronoi', feature=feature); link(s.t, co, n.inputs['Vector']); n.inputs['Scale'].default_value = scale; n.inputs['Randomness'].default_value = rnd; return S(s.t, n.outputs[out])
    def img(s, path, co, data=False, out=0):
        n = s.n('TexImage'); n.image = image(path, data); link(s.t, co, n.inputs[0]); return S(s.t, n.outputs[out])
    def ramp(s, x, pts):
        n = s.n('ValToRGB'); link(s.t, x, n.inputs[0]); e = n.color_ramp.elements
        for i, (p, c) in enumerate(pts):
            q = e[i] if i < 2 else e.new(p); q.position = p; q.color = hexc(c)
        return S(s.t, n.outputs[0])
    def bump(s, h, dist=.02, strength=1, normal=None):
        n = s.n('Bump'); link(s.t, h, n.inputs['Height']); n.inputs['Distance'].default_value = dist; link(s.t, strength, n.inputs['Strength'])
        if normal is not None: link(s.t, normal, n.inputs['Normal'])
        return S(s.t, n.outputs[0])
    def nmap(s, path, co, strength=1):
        n = s.n('NormalMap'); link(s.t, s.img(path, co, True), n.inputs['Color']); n.inputs['Strength'].default_value = strength; return S(s.t, n.outputs[0])
    def pbr(s, color, rough=.5, metal=0, normal=None, emit=None, estr=0, alpha=None, coat=0, spec=None, trans=0, sss=0):
        b = s.n('BsdfPrincipled')
        for k, v in (('Base Color', color), ('Roughness', rough), ('Metallic', metal), ('Normal', normal), ('Emission Color', emit), ('Emission Strength', estr if emit is not None else None),
                     ('Alpha', alpha), ('Coat Weight', coat or None), ('Specular IOR Level', spec), ('Transmission Weight', trans or None), ('Subsurface Weight', sss or None)):
            if v is not None: link(s.t, v, b.inputs[k])
        return S(s.t, b.outputs[0])
    def emit(s, color, strength=1): return s.node('Emission', Color=color, Strength=strength)
    def add(s, a, b):
        n = s.n('AddShader'); link(s.t, a, n.inputs[0]); link(s.t, b, n.inputs[1]); return S(s.t, n.outputs[0])
    def mixs(s, f, a, b):
        n = s.n('MixShader'); link(s.t, f, n.inputs[0]); link(s.t, a, n.inputs[1]); link(s.t, b, n.inputs[2]); return S(s.t, n.outputs[0])
    def time(s): return s.group(clock())
    def wave(s):            # 0 before the light wave arrives, 1 after. WAVE_AT gives far cities their own moment.
        return s.group(wave_group()) if WAVE_AT is None else (s.time() - WAVE_AT).step(0, .5)
    def group(s, g, out=0, **inp):
        n = s.n('Group'); n.node_tree = g
        for k, v in inp.items(): link(s.t, v, n.inputs[k])
        return S(s.t, n.outputs[out])
WAVE_AT = None
_im = {}
def image(path, data=False):
    k = (str(path), data)
    if k not in _im or k[0] not in [i.filepath for i in D.images]:
        im = D.images.load(str(path), check_existing=not data)
        if data: im.colorspace_settings.name = 'Non-Color'
        _im[k] = im
    return _im[k]
SHARED, _sh = WORK / 'shared.blend', {}
def _shared(kind):
    """Names in the shared library. Haze, light wave, clock and the common building materials live there, so tuning them needs one quick rebuild."""
    if os.environ.get('BUILD_SHARED') or not SHARED.exists(): return ()
    if not _sh:
        with D.libraries.load(str(SHARED), link=True) as (a, b): _sh.update(node_groups=set(a.node_groups), materials=set(a.materials))
    return _sh[kind]
def _take(kind, name):
    with D.libraries.load(str(SHARED), link=True) as (a, b): setattr(b, kind, [name])
    return getattr(b, kind)[0]
def _group(name, build, ins=(), outs=(('NodeSocketFloat', 'Out'),)):
    if name in D.node_groups: return D.node_groups[name]
    if name in _shared('node_groups'): return _take('node_groups', name)
    g = D.node_groups.new(name, 'ShaderNodeTree')
    for k, n in ins: g.interface.new_socket(n, in_out='INPUT', socket_type=k)
    for k, n in outs: g.interface.new_socket(n, in_out='OUTPUT', socket_type=k)
    t = T(g); gi = g.nodes.new('NodeGroupInput'); go = g.nodes.new('NodeGroupOutput')
    r = build(t, *[S(g, o) for o in list(gi.outputs)[:len(ins)]])
    for i, x in enumerate(r if isinstance(r, tuple) else (r,)): link(g, x, go.inputs[i])
    return g
def clock():
    def b(t):
        n = t.n('Value'); f = n.outputs[0].driver_add('default_value'); f.driver.expression = f'frame/{L.FPS}'; return S(t.t, n.outputs[0])
    return _group('Clock', b)
def wave_group():
    def b(t):
        d = t.pos().vsub((0, 0, L.JOINT_Z)).length(); x = (t.time() - L.T_LOCK) * L.WAVE_V - d; return x.step(0, 45) * .3 + .7
    return _group('WaveOn', b)
HAZE_NEAR, HAZE_SIDE, HAZE_BACK, HAZE_WARM = (.18, .41, .84), (.58, .80, 1.04), (.68, .88, 1.10), (1.80, 1.37, .88)      # a little air, then the horizon at the side, away from the sun and close to it. src/sky.py paints the same horizon
def haze_color(t, c, f=None):
    """Colour of the air. c is the cosine of the angle to the sun, f how much air lies in between. A little air looks blue. The more there is, the closer it comes to the colour of the horizon: pale blue at the side, lighter away from the sun, gold toward it."""
    s = c.max(0); far = t.mix((s ** 8) * .9, t.mix((c * -1).step(-.35, .75), HAZE_SIDE, HAZE_BACK), HAZE_WARM)
    return far if f is None else t.mix(f ** .8, t.mix((s ** 8) * .9, HAZE_NEAR, far), far)
def fog_group():
    """Haze from distance and height, warmer toward the sun, plus the moving band of light. Applied by every material."""
    def b(t, sh):
        d = t.node('CameraData', out='View Distance'); P = t.pos(); z = P.xyz()[2]; inc = t.inc(); view = inc.scale(-1); lp = t.n('LightPath'); zc = z + inc.xyz()[2] * d
        zs, zk = z.max(0), zc.max(0); lo_ = zs.min(zk); gap = (zk - zs).abs().max(.6); layer = lambda H: (lo_ * (-1 / H)).exp() * (1 - (gap * (-1 / H)).exp()) * H / gap      # mean thickness of a haze layer along the whole line of sight, counted from its lower end. The difference of both ends fell to nothing at eye level and drew a dark line across the city
        air = d * (layer(240.0) * .75 + .25) * .00011 * ((d * (1 / 1500)).min(1) ** .6); patch = t.noise(P.vmul((1, 1, .3)), .0042, 4, .6).step(.34, .72, .15, 1.6); mist = d * layer(45.0) * .0006 * patch * (d * (1 / 700)).min(1)      # thin air everywhere, and mist that lies between the buildings
        f = 1 - (-(air + mist)).exp(); c = view.dot(L.SUN); s = c.max(0)
        col = haze_color(t, c, f); cam = S(t.t, lp.outputs['Is Camera Ray']).max(S(t.t, lp.outputs['Is Glossy Ray']))
        out = t.mixs((f * cam).min(.96), sh, t.emit(col, 1.0 + (s ** 40) * .4))
        r = P.vsub((0, 0, L.JOINT_Z)).length(); x = (t.time() - L.T_LOCK) * L.WAVE_V - r
        band = x.step(-5, 0) * x.step(0, 46, 1, 0) ** 2.4 * (r * (-1 / 620)).exp() * (t.time() > L.T_LOCK)
        tex = t.noise(P, .05, 3).step(.3, .75, .75, 1.2)
        n = t.node('NewGeometry', out='Normal'); face = n.dot(P.vsub((0, 0, L.JOINT_Z)).norm()) * -.5 + .5      # surfaces turned to the tower catch more of it. Nearly white and weak: an orange light turns teal water brown by day
        return t.add(out, t.emit((1, .88, .66), band * tex * cam * (face ** 3 * .11 + .006) * (1 - f)))
    return _group('Haze', b, (('NodeSocketShader', 'Shader'),), (('NodeSocketShader', 'Out'),))
def material(name, build, fog=True, disp=False):
    """build(t) returns a shader, or (shader, cover, tint) for see-through things: haze then only lands on the covered part.
    Haze is added here so no material can miss it."""
    if name in D.materials: return D.materials[name]
    if name in _shared('materials'): return _take('materials', name)
    m = D.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); t = T(m.node_tree); sh = build(t)
    o = t.n('OutputMaterial'); sh, cover, tint = sh if isinstance(sh, tuple) else (sh, None, None); r = t.group(fog_group(), Shader=sh) if fog else sh
    if cover is not None: r = t.mixs(cover, t.node('BsdfTransparent', Color=tint or (1, 1, 1)), r)
    link(t.t, r, o.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m

def scan(a, names=None, out=None, leafy=True):
    """Bring in a scanned Poly Haven model and give its materials the shared haze."""
    with D.libraries.load(str(ASSETS / 'ph' / a / f'{a}.blend')) as (x, y): y.objects = [n for n in x.objects if names is None or n in names]
    ob = [o for o in y.objects if o and o.type == 'MESH']
    for o in ob:
        o.modifiers.clear(); o.location = (0, 0, 0)
        for m in o.data.materials:
            if m.get('hz'): continue
            m['hz'] = 1; nt = m.node_tree; im = {n.image.name.split('.')[0].rsplit('_', 1)[-1]: n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image}; nt.nodes.clear(); t = T(nt); uv = t.node('TexCoord', out='UV')
            def tx(i, data=False): n = t.n('TexImage'); n.image = i; link(nt, uv, n.inputs[0]); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return S(nt, n.outputs[0])
            c = tx(im['diff']); nm = t.n('NormalMap'); g = next((v for k, v in im.items() if k in ('gl', 'nor')), None)
            if g: link(nt, tx(g, True), nm.inputs['Color'])
            pot = 'pot' in m.name and 'leaves' not in m.name; b = t.pbr(c, tx(im['rough'], True) if 'rough' in im else .5, normal=S(nt, nm.outputs[0]) if g else None)
            if leafy and not pot: b = t.mixs(.30, b, t.node('BsdfTranslucent', Color=c.vmul((1.2, 1.2, .8))))
            al = im.get('alpha') or im.get('opacity')
            b = t.group(fog_group(), Shader=b)
            if al and not pot: b = t.mixs(tx(al, True) > .5, t.node('BsdfTransparent'), b)
            link(nt, b, t.n('OutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'
    return ob
# ---------------------------------------------------------------- part files
def save(part):
    D.use_autopack = False
    for l in D.libraries:      # parts find each other in their own folder, so a private copy of the scene stays private
        if Path(bpy.path.abspath(l.filepath)).parent == WORK: l.filepath = '//' + Path(l.filepath.replace('\\', '/')).name
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / f'{part}.blend'), compress=False, relative_remap=False)
    print('SAVED', part, len(D.objects), 'objects', sum(len(m.polygons) for m in D.meshes), 'faces', flush=True)
def lib(part, *names):
    """Link collections from another part file."""
    p = str(WORK / f'{part}.blend')
    with D.libraries.load(p, link=True) as (a, b): b.collections = [n for n in a.collections if not names or n in names]
    return {c.name: c for c in b.collections if c}
def key(o, path, frames, values, interp='LINEAR', index=-1):
    """Keyframe a property from arrays in one go."""
    ad = o.animation_data or o.animation_data_create()
    for f, v in zip(frames, values):
        if index >= 0: getattr(o, path)[index] = v
        else: setattr(o, path, v)
        o.keyframe_insert(path, frame=float(f), index=index)

# ---------------------------------------------------------------- scattering with geometry nodes
_ma = {}
def _arrays(o):
    """Vertices, faces, UVs, material numbers and smoothing of a linked mesh as arrays."""
    me = o.data; k = me.name_full
    if k not in _ma:
        g = lambda c, a, n, t: (lambda b: (c.foreach_get(a, b), b)[1])(np.empty(n, t)); nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
        _ma[k] = (g(me.vertices, 'co', nv * 3, np.float32).reshape(-1, 3), g(me.loops, 'vertex_index', nl, np.int32), g(me.polygons, 'loop_start', nf, np.int32), g(me.uv_layers[0].data, 'uv', nl * 2, np.float32).reshape(-1, 2), g(me.polygons, 'material_index', nf, np.int32), list(me.materials))
    return _ma[k]
def bake(name, groups, col, seed=0):
    """Merge many plants into one mesh. groups: (collection, points, scales, headings). One mesh per building keeps the renderer's work per frame small."""
    r = np.random.default_rng(seed); Vs, Ls, Ss, Us, Ms, mats_ = [], [], [], [], [], []; nv = nl = 0
    for c, pts, scl, rot in groups:
        obs = list(c.objects); pick_ = r.integers(0, len(obs), len(pts))
        for j, o in enumerate(obs):
            i = np.flatnonzero(pick_ == j)
            if not len(i): continue
            v, li, ls, uv, mi, ml = _arrays(o); n = len(i); cs, sn = np.cos(rot[i])[:, None], np.sin(rot[i])[:, None]; q = v[None] * np.asarray(scl)[i][:, None, None]; w = np.stack([q[..., 0] * cs - q[..., 1] * sn, q[..., 0] * sn + q[..., 1] * cs, q[..., 2]], -1) + np.asarray(pts, np.float32)[i][:, None]
            lut = np.array([mats_.index(m) if m in mats_ else (mats_.append(m), len(mats_) - 1)[1] for m in ml]); Vs.append(w.reshape(-1, 3)); Ls.append((li[None] + nv + np.arange(n)[:, None] * len(v)).ravel()); Ss.append((ls[None] + nl + np.arange(n)[:, None] * len(li)).ravel()); Us.append((uv[None] + np.stack([r.uniform(-.17, .17, n), np.zeros(n)], 1)[:, None]).reshape(-1, 2)); Ms.append(np.tile(lut[mi], n)); nv += n * len(v); nl += n * len(li)
    if not Vs: return None
    me = D.meshes.new(name); S_ = np.concatenate(Ss); me.vertices.add(nv); me.vertices.foreach_set('co', np.concatenate(Vs).astype(np.float32).ravel()); me.loops.add(nl); me.loops.foreach_set('vertex_index', np.concatenate(Ls).astype(np.int32)); me.polygons.add(len(S_)); me.polygons.foreach_set('loop_start', S_.astype(np.int32))
    [me.materials.append(m) for m in mats_]; me.polygons.foreach_set('material_index', np.concatenate(Ms).astype(np.int32)); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(Us).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(S_), bool)); me.update(); return put(name, me, col)
def scatter(name, pts, variants, scale=1.0, rot=None, idx=None, col=None, tilt=None, seed=0):
    """Instance the children of a collection on points. rot: heading per point, tilt: (n,2) lean, idx: which child."""
    pts = np.asarray(pts, np.float32).reshape(-1, 3); n = len(pts); rg = np.random.default_rng(seed); k = max(1, len(variants.children) or len(variants.objects))
    if n == 0: return None
    me = D.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co', pts.ravel())
    r = np.zeros((n, 3), np.float32); r[:, 2] = rg.uniform(0, 2 * pi, n) if rot is None else rot
    if tilt is not None: r[:, :2] = tilt
    for nm, ty, dt, ar in (('rot', 'FLOAT_VECTOR', 'vector', r.ravel()), ('scl', 'FLOAT', 'value', np.broadcast_to(np.asarray(scale, np.float32), (n,)).copy()), ('idx', 'INT', 'value', (rg.integers(0, k, n) if idx is None else np.asarray(idx) % k).astype(np.int32))):
        me.attributes.new(nm, ty, 'POINT').data.foreach_set(dt, ar)
    o = put(name, me, col); g = D.node_groups.new('Scatter ' + name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, K = g.nodes, g.links; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); ip = N.new('GeometryNodeInstanceOnPoints'); ci = N.new('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = variants; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; ip.inputs['Pick Instance'].default_value = True
    def at(nm, ty): a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = ty; a.inputs['Name'].default_value = nm; return next(s for s in a.outputs if s.enabled and s.name == 'Attribute')
    K.new(gi.outputs[0], ip.inputs['Points']); K.new(ci.outputs[0], ip.inputs['Instance']); K.new(at('idx', 'INT'), ip.inputs['Instance Index']); K.new(at('rot', 'FLOAT_VECTOR'), ip.inputs['Rotation']); K.new(at('scl', 'FLOAT'), ip.inputs['Scale']); K.new(ip.outputs[0], go.inputs[0])
    o.modifiers.new('Scatter', 'NODES').node_group = g; return o
