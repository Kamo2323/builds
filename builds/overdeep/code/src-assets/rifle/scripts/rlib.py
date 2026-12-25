"""Small hard-surface toolkit for the OVERDEEP rifle. Units: millimetres. +Y muzzle, +X right, +Z up."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

MATS = {}
def mat(name):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
    return m

def obj_from(verts, faces, m='gunmetal', name='p'):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.materials.append(mat(m))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return o

# ---------- 2D ----------
def rpoly(pts, seg=4, r=None):
    """Round polygon corners. pts: (u,v[,r]). Returns CCW list with a constant count per corner."""
    P = [(p[0], p[1], (p[2] if len(p) > 2 else (r or 0))) for p in pts]
    a = sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P)))
    if a < 0: P = P[::-1]
    out = []
    n = len(P)
    for i in range(n):
        p = Vector(P[i][:2]); a = Vector(P[i-1][:2]); b = Vector(P[(i+1)%n][:2]); rr = P[i][2]
        if rr <= 1e-6: out.append(p[:]); continue
        d1 = (a-p); d2 = (b-p); l1, l2 = d1.length, d2.length; d1 /= l1; d2 /= l2
        ang = math.acos(max(-1, min(1, d1.dot(d2)))); 
        if abs(ang-math.pi) < 1e-3: out.append(p[:]); continue
        t = min(rr/math.tan(ang/2), l1*.499, l2*.499); rr = t*math.tan(ang/2)
        c = p+(d1+d2).normalized()*(rr/math.sin(ang/2))
        s = p+d1*t-c; e = p+d2*t-c
        a0 = math.atan2(s.y, s.x); a1 = math.atan2(e.y, e.x); da = a1-a0
        while da > math.pi: da -= 2*math.pi
        while da < -math.pi: da += 2*math.pi
        for k in range(seg+1):
            t_ = a0+da*k/seg; out.append((c.x+rr*math.cos(t_), c.y+rr*math.sin(t_)))
    return out

def circle(r, n=24, c=(0, 0), a0=0.):
    return [(c[0]+r*math.cos(a0+2*math.pi*i/n), c[1]+r*math.sin(a0+2*math.pi*i/n)) for i in range(n)]

def stadium(cu, cv, L, W, ang=0, seg=6, r=None):
    r = W/2*.999 if r is None else r
    P = rpoly([(-L/2, -W/2, r), (L/2, -W/2, r), (L/2, W/2, r), (-L/2, W/2, r)], seg)
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(cu+x*c-y*s, cv+x*s+y*c) for x, y in P]

def inset(poly, d):
    n = len(poly); out = []
    P = [Vector(p) for p in poly]
    for i in range(n):
        e1 = P[i]-P[i-1]; e2 = P[(i+1)%n]-P[i]
        if e1.length < 1e-7: e1 = P[i]-P[i-2]
        if e2.length < 1e-7: e2 = P[(i+2)%n]-P[i]
        n1 = Vector((-e1.y, e1.x)).normalized(); n2 = Vector((-e2.y, e2.x)).normalized()
        b = n1+n2
        if b.length < 1e-6: b = n1
        b.normalize(); k = max(.35, b.dot(n1))
        out.append(tuple(P[i]+b*(d/k)))
    return out

AX = {'x': lambda u, v, w: (w, u, v), 'y': lambda u, v, w: (u, w, v), 'z': lambda u, v, w: (u, v, w)}
def _skin(rings, cap=(True, True)):
    n = len(rings[0]); V = [v for r in rings for v in r]; F = []
    for k in range(len(rings)-1):
        for i in range(n):
            j = (i+1) % n
            F.append((k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i))
    if cap[0]: F.append(tuple(range(n-1, -1, -1)))
    if cap[1]: F.append(tuple((len(rings)-1)*n+i for i in range(n)))
    return V, F

def extrude(poly, axis, a, b, m='gunmetal', bev=.8, bseg=2, bev2=None):
    """Extrude a 2D polygon along an axis with rounded cap edges. axis x: poly=(y,z); y: (x,z); z: (x,y)."""
    if a > b: a, b = b, a
    bev2 = bev if bev2 is None else bev2
    f = AX[axis]; R = []
    for k in range(bseg if bev > 0 else 0):
        t = math.pi/2*k/bseg
        R.append([f(u, v, a+bev*(1-math.cos(t))) for u, v in inset(poly, bev*(1-math.sin(t)))])
    R.append([f(u, v, a+max(bev, 0)) for u, v in poly])
    R.append([f(u, v, b-max(bev2, 0)) for u, v in poly])
    if bev2 > 0:
        for k in range(bseg-1, -1, -1):
            t = math.pi/2*k/bseg; R.append([f(u, v, b-bev2*(1-math.cos(t))) for u, v in inset(poly, bev2*(1-math.sin(t)))])
    return obj_from(*_skin(R), m)

def loft(secs, m='ceramic', end=1.5, eseg=3, axis='y', ends=(True, True)):
    """secs: [(pos, poly)], same point count. Ends are rounded by radius `end`."""
    f = AX[axis]; R = []
    if secs[0][0] > secs[-1][0]: secs = secs[::-1]
    if ends[0] and end > 0:
        p, q = secs[0]
        for k in range(eseg):
            t = math.pi/2*k/eseg; R.append([f(u, v, p+end*(1-math.cos(t))-0*end) for u, v in inset(q, end*(1-math.sin(t)))])
        secs = [(p+end, q)]+list(secs[1:])
    tail = []
    if ends[1] and end > 0:
        p, q = secs[-1]
        for k in range(eseg-1, -1, -1):
            t = math.pi/2*k/eseg; tail.append([f(u, v, p-end*(1-math.cos(t))) for u, v in inset(q, end*(1-math.sin(t)))])
        secs = list(secs[:-1])+[(p-end, q)]
    for p, q in secs: R.append([f(u, v, p) for u, v in q])
    return obj_from(*_skin(R+tail), m)

def frame(d):
    d = Vector(d).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0))
    x = up.cross(d).normalized(); y = d.cross(x)
    return Matrix((x, y, d)).transposed()

def lathe(prof, o=(0, 0, 0), d=(0, 1, 0), n=32, m='brass', knurl=None, closed=False):
    """prof: [(h, r)] along direction d from origin o. r=0 closes. knurl=(h0,h1,count,depth)."""
    M = frame(d); o = Vector(o); V = []; F = []; rings = []
    for h, r in prof:
        if r < 1e-6:
            rings.append([len(V)]); V.append(o+M@Vector((0, 0, h))); continue
        ids = []
        for i in range(n):
            a = 2*math.pi*i/n; rr = r
            if knurl and knurl[0] <= h <= knurl[1]: rr = r-(knurl[3] if i % 2 else 0)
            ids.append(len(V)); V.append(o+M@Vector((rr*math.cos(a), rr*math.sin(a), h)))
        rings.append(ids)
    pairs = list(zip(rings[:-1], rings[1:]))
    if closed: pairs.append((rings[-1], rings[0]))
    for A, B in pairs:
        for i in range(n):
            j = (i+1) % n
            if len(A) == 1 and len(B) == 1: continue
            if len(A) == 1: F.append((A[0], B[i], B[j]))
            elif len(B) == 1: F.append((A[i], A[j], B[0]))
            else: F.append((A[i], A[j], B[j], B[i]))
    if not closed:
        if len(rings[0]) > 1: F.append(tuple(rings[0][::-1]))
        if len(rings[-1]) > 1: F.append(tuple(rings[-1]))
    return obj_from(V, F, m)

def cyl(o, d, r, L, m='brass', n=24, bev=.6):
    b = min(bev, r*.45, L*.45)
    return lathe([(0, r-b), (b*.3, r-b*.3), (b, r), (L-b, r), (L-b*.3, r-b*.3), (L, r-b)], o, d, n, m)

def ring(o, d, r1, r2, L, m='brass', n=32, bev=.5):
    b = bev
    return lathe([(0, r1+b), (0, r2-b), (b, r2), (L-b, r2), (L, r2-b), (L, r1+b), (L-b, r1), (b, r1)], o, d, n, m, closed=True)

def torus(o, d, R, r, m='rubber', n=32, k=8):
    return lathe([(r*math.sin(2*math.pi*i/k), R+r*math.cos(2*math.pi*i/k)) for i in range(k)], o, d, n, m, closed=True)

def fillet(pts, r, seg=6):
    P = [Vector(p[:3]) for p in pts]; out = [P[0]]
    for i in range(1, len(P)-1):
        a, p, b = P[i-1], P[i], P[i+1]; d1 = (a-p); d2 = (b-p); l1, l2 = d1.length, d2.length; d1 /= l1; d2 /= l2
        rr = pts[i][3] if len(pts[i]) > 3 else r
        ang = d1.angle(d2)
        if abs(ang-math.pi) < .02: out.append(p); continue
        t = min(rr/math.tan(ang/2), l1*.49, l2*.49); rr = t*math.tan(ang/2)
        c = p+(d1+d2).normalized()*(rr/math.sin(ang/2)); s = p+d1*t-c; e = p+d2*t-c
        th = s.angle(e); axis = s.cross(e).normalized()
        for k in range(seg+1): out.append(c+Quaternion(axis, th*k/seg)@s)
    out.append(P[-1]); return out

def sweep(path, prof, m='brass', up=(0, 0, 1), cap=True, scale=None, closed=False):
    """Sweep a 2D profile (list of (a,b)) along a path with parallel transport."""
    P = [Vector(p) for p in path]; R = []; n = len(P)
    t0 = (P[1]-P[0]).normalized(); u = Vector(up); u = (u-t0*u.dot(t0)).normalized()
    for i in range(n):
        if i == 0: t = t0
        elif i == n-1: t = (P[-1]-P[-2]).normalized()
        else: t = ((P[i]-P[i-1]).normalized()+(P[i+1]-P[i]).normalized()).normalized()
        u = (u-t*u.dot(t)).normalized(); s = t.cross(u); k = scale(i/(n-1)) if scale else 1
        R.append([P[i]+s*a*k+u*b*k for a, b in prof])
    return obj_from(*_skin(R, (cap, cap)), m)

def tube(pts, r, m='brass', n=12, fr=8, seg=6, scale=None):
    return sweep(fillet(pts, fr, seg), circle(r, n), m, scale=scale)

def box(c, s, m='gunmetal', bev=.8, bseg=2, r=None, axis='z', cseg=2):
    """Rounded box: footprint corners radius r, cap edges bevelled."""
    x, y, z = [v/2 for v in s]; r = bev*1.3 if r is None else r
    if axis == 'z': o = extrude(rpoly([(c[0]-x, c[1]-y, r), (c[0]+x, c[1]-y, r), (c[0]+x, c[1]+y, r), (c[0]-x, c[1]+y, r)], cseg), 'z', c[2]-z, c[2]+z, m, bev, bseg)
    elif axis == 'x': o = extrude(rpoly([(c[1]-y, c[2]-z, r), (c[1]+y, c[2]-z, r), (c[1]+y, c[2]+z, r), (c[1]-y, c[2]+z, r)], cseg), 'x', c[0]-x, c[0]+x, m, bev, bseg)
    else: o = extrude(rpoly([(c[0]-x, c[2]-z, r), (c[0]+x, c[2]-z, r), (c[0]+x, c[2]+z, r), (c[0]-x, c[2]+z, r)], cseg), 'y', c[1]-y, c[1]+y, m, bev, bseg)
    return o

def screw(p, d, r=2.4, m='brass', kind='hex', h=1.1, sink=.25, ang=0.):
    """Button head screw with a real recess, sits `sink` into the surface."""
    M = frame(d); o = Vector(p)-Vector(d).normalized()*sink; n = 12 if (kind == 'hex' and r <= 2.3) else 18; V = []; F = []; R = []
    for hh, rr in (((0, r), (h*.55, r), (h*.9, r*.86), (h, r*.68)) if n == 18 else ((0, r), (h*.6, r), (h, r*.74))):
        R.append([o+M@Vector((rr*math.cos(2*math.pi*i/n), rr*math.sin(2*math.pi*i/n), hh)) for i in range(n)])
    if kind == 'hex':
        q = [(r*.46*math.cos(ang+math.pi/3*k), r*.46*math.sin(ang+math.pi/3*k)) for k in range(6)]
        pts = []
        for k in range(6):
            a, b = Vector(q[k]), Vector(q[(k+1)%6])
            for j in range(n//6): pts.append(a.lerp(b, j/(n//6)))
    else:
        w, L = r*.17, r*.62; pts = []
        base = [(L, -w), (L, 0), (L, w), (L*.75, w), (L*.5, w), (L*.25, w), (0, w), (-L*.25, w), (-L*.5, w), (-L, w), (-L, 0), (-L, -w), (-L*.5, -w), (-L*.25, -w), (0, -w), (L*.25, -w), (L*.5, -w), (L*.75, -w)]
        c, s = math.cos(ang), math.sin(ang); pts = [Vector((x*c-y*s, x*s+y*c)) for x, y in base]
        k0 = min(range(n), key=lambda k: (Vector((r*.68*math.cos(2*math.pi*k/n), r*.68*math.sin(2*math.pi*k/n)))-pts[1]).length)
        pts = [pts[(i-k0+1) % n] for i in range(n)]
    R.append([o+M@Vector((v[0], v[1], h*.98)) for v in pts]); R.append([o+M@Vector((v[0]*.94, v[1]*.94, h*.35)) for v in pts])
    return obj_from(*_skin(R, (False, True)), m, 'screw')

# ---------- ops ----------
def sel(o):
    bpy.ops.object.select_all(action='DESELECT')
    for x in (o if isinstance(o, (list, tuple)) else [o]): x.select_set(True)
    bpy.context.view_layer.objects.active = o[0] if isinstance(o, (list, tuple)) else o

def join(objs, name=None):
    objs = [o for o in objs if o]
    sel(objs)
    if len(objs) > 1: bpy.ops.object.join()
    o = objs[0]
    if name: o.name = name; o.data.name = name
    return o

def xf(o, M=None, t=None, r=None, piv=(0, 0, 0), s=None):
    """r: (axis, degrees) about piv."""
    if M is None:
        M = Matrix.Identity(4)
        if s: M = Matrix.Diagonal((*s, 1))
        if r: M = Matrix.Translation(piv)@Matrix.Rotation(math.radians(r[1]), 4, r[0])@Matrix.Translation(-Vector(piv))@M
        if t: M = Matrix.Translation(t)@M
    o.data.transform(M)
    if M.determinant() < 0: o.data.flip_normals()
    return o

def dup(o, **k):
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    return xf(c, **k) if k else c

def mirx(o): return dup(o, s=(-1, 1, 1))

def cut(o, cutters, rim=.4, rseg=1, inner=None, op='DIFFERENCE', solver='MANIFOLD'):
    """Boolean cut, then bevel only the rim edges created by the cut. inner: material of cut walls."""
    cutters = cutters if isinstance(cutters, (list, tuple)) else [cutters]
    base = o.data.materials[0].name; im = inner or base
    tag = mat('__cut')
    for c in cutters:
        c.data.materials.clear(); c.data.materials.append(tag)
        for p in c.data.polygons: p.material_index = 0
    c = join(list(cutters))
    md = o.modifiers.new('b', 'BOOLEAN'); md.object = c; md.operation = op; md.solver = solver; md.material_mode = 'TRANSFER'
    sel(o); n0 = len(o.data.polygons)
    bpy.ops.object.modifier_apply(modifier='b')
    if len(o.data.polygons) == 0: print('!! boolean emptied', o.name)
    bpy.data.objects.remove(c)
    ti = [i for i, m in enumerate(o.data.materials) if m and m.name == '__cut']
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.004)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.004)
    if rim > 0 and ti:
        E = [e for e in bm.edges if len(e.link_faces) == 2 and (e.link_faces[0].material_index in ti) != (e.link_faces[1].material_index in ti)]
        bmesh.ops.bevel(bm, geom=E, offset=rim, offset_type='OFFSET', segments=rseg, profile=.5, affect='EDGES', clamp_overlap=True, material=-1)
    bm.to_mesh(o.data); bm.free()
    for i in ti: o.data.materials[i] = mat(im)
    return o

def slab(poly, axis, a, b): return extrude(poly, axis, a, b, '__cut', 0)

def finish(o, ang=48, tri=False, weighted=True):
    """Smooth shading with sharp edges by angle, then weighted normals."""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002)
    for f in bm.faces: f.smooth = True
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(3.2) > math.radians(ang))
    bm.to_mesh(me); bm.free()
    sel(o)
    if tri:
        md = o.modifiers.new('t', 'TRIANGULATE'); md.quad_method = 'BEAUTY'; md.ngon_method = 'BEAUTY'; bpy.ops.object.modifier_apply(modifier='t')
    if not weighted: return o
    md = o.modifiers.new('w', 'WEIGHTED_NORMAL'); md.keep_sharp = True; md.mode = 'FACE_AREA_WITH_ANGLE'; md.weight = 60
    bpy.ops.object.modifier_apply(modifier='w')
    return o

def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)
