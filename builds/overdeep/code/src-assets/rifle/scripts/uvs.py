"""Hidden face removal, decal UVs, visibility weighted UV packing."""
from rlib import *
import numpy as np, json, view, random
from mathutils.bvhtree import BVHTree
from hand import T
META = None
def meta():
    global META
    if META is None: META = json.load(open(T+'decals.json'))
    return META
def to_uv(sheet, u, v):
    m = meta()[sheet]; return ((m['x']+(u-m['u0'])*m['px'])/m['W'], 1-(m['y']+(m['v1']-v)*m['px'])/m['H'])
def inside(sheet, u, v): b = meta()[sheet]['box']; return b[0] <= u <= b[2] and b[1] <= v <= b[3]

def decal_uv(o, fn):
    """fn(material, polygon) -> (sheet, f(co)->(u,v)) or None. Coordinates in mm."""
    me = o.data; L = me.uv_layers.get('decal') or me.uv_layers.new(name='decal'); co = [v.co for v in me.vertices]; ms = [m.name for m in me.materials]
    for p in me.polygons:
        r = fn(ms[p.material_index], p)
        if not r: continue
        sh, f = r; q = [f(co[v]) for v in p.vertices]
        if not all(inside(sh, *a) for a in q): continue
        for li, a in zip(p.loop_indices, q): L.data[li].uv = to_uv(sh, *a)

SPH = None
def sphere(n=90):
    out = []
    for i in range(n): z = 1-2*(i+.5)/n; a = i*2.399963; r = math.sqrt(1-z*z); out.append(Vector((r*math.cos(a), r*math.sin(a), z)))
    random.Random(1).shuffle(out); return out

def bvh_of(objs):
    V, F = [], []
    for o in objs:
        k = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [[i+k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)

def cull(o, bvh, eps=.02, far=400.):
    """Delete faces no outside viewpoint can see. mm units."""
    D = sphere(54); me = o.data; dead = []; co = [v.co for v in me.vertices]
    for p in me.polygons:
        n = p.normal; c = p.center; vs = [co[v] for v in p.vertices]; pts = [c]+[c.lerp(v, k) for k in (.85, .5) for v in vs]; vis = False
        if len(vs) == 4 and max((vs[0]-vs[1]).length, (vs[1]-vs[2]).length) > 12: pts += [vs[0].lerp(vs[1], a).lerp(vs[3].lerp(vs[2], a), b) for a in (.06, .28, .72, .94) for b in (.06, .28, .72, .94)]
        for q in pts:
            s = q+n*eps
            for d in D:
                if d.dot(n) > .05 and bvh.ray_cast(s, d, far)[0] is None: vis = True; break
            if vis: break
        if not vis: dead.append(p.index)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES'); bm.to_mesh(me); bm.free(); return len(dead)

def face_weight(o, bvh, eyes, base):
    """1 = fills the player's view, smaller = seldom seen. eyes: [(point mm, weight)]"""
    W = np.zeros(len(o.data.polygons))
    for p in o.data.polygons:
        w = base(p)
        for e, k in eyes:
            d = e-p.center; l = d.length; d /= l; f = d.dot(p.normal)
            if f > .02 and bvh.ray_cast(p.center+p.normal*.03, d, l)[0] is None: w = max(w, k*(.62+.38*f)*min(1.25, (420/l)**.45))
        W[p.index] = w
    return W

def unwrap(objs, weights, angle=62, margin=.0010, presplit=None, shape='CONCAVE'):
    """Smart project all objects into one square, scale islands by visibility, pack."""
    for o in objs:
        L = o.data.uv_layers.get('UVMap') or o.data.uv_layers.new(name='UVMap'); o.data.uv_layers.active = L; L.active_render = True
    todo = [o for o in objs if not (presplit and o.name in presplit)]
    if todo:
        sel(todo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0., area_weight=.3, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    # normalise density, then weight
    info = []
    for o, W in zip(objs, weights):
        me = o.data; n = len(me.loops); uv = np.empty(n*2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2).astype(float); vi = np.empty(n, int); me.loops.foreach_get('vertex_index', vi); par = np.arange(len(me.polygons))
        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        key = {}
        for p in me.polygons:
            for li in p.loop_indices:
                k = (vi[li], round(uv[li, 0]*1e5), round(uv[li, 1]*1e5))
                if k in key: a, b = find(p.index), find(key[k]); par[a] = b
                else: key[k] = p.index
        isl = {}
        for p in me.polygons: isl.setdefault(find(p.index), []).append(p)
        for ps in isl.values():
            A = sum(p.area for p in ps); li = np.array([l for p in ps for l in p.loop_indices]); a2 = 0.
            for p in ps: q = uv[list(p.loop_indices)]; a2 += abs(np.sum(q[:, 0]*np.roll(q[:, 1], -1)-q[:, 1]*np.roll(q[:, 0], -1)))/2
            w = sum(W[p.index]*p.area for p in ps)/max(A, 1e-9); w = .5*w+.5*max(W[p.index] for p in ps); s = math.sqrt(A/max(a2, 1e-12))*w; c = uv[li].mean(0); uv[li] = (uv[li]-c)*s*.001+c; info.append(w)
        me.uv_layers['UVMap'].data.foreach_set('uv', uv.astype(np.float32).ravel())
    sel(list(objs)); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin, shape_method=shape, rotate_method='CARDINAL'); bpy.ops.object.mode_set(mode='OBJECT')
    # report
    A = U = 0.
    for o in objs:
        me = o.data; uv = np.empty(len(me.loops)*2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        for p in me.polygons: q = uv[p.loop_start:p.loop_start+p.loop_total]; U += abs(np.sum(q[:, 0]*np.roll(q[:, 1], -1)-q[:, 1]*np.roll(q[:, 0], -1)))/2; A += p.area
    print('islands', len(info), 'uv fill %.2f' % U, 'mean density px/mm at 4096: %.1f' % (4096*math.sqrt(U/A))); return info
