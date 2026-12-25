"""Poses the CC0 Blender Studio 'Realistic hand' (Dan Ulrich) on the rifle. Metres, right hand rest pose: fingers -Z, back of hand -Y, thumb +X."""
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')); T = ROOT+'/temp/rifle/'
V = lambda *a: np.array(a, float)
# joints: name -> (parent, position)
WR = V(0, 0, -.004)
J = {'fore': (None, WR), 'palm': ('fore', WR),
     'i1': ('palm', V(.0327, -.0035, -.0985)), 'i2': ('i1', V(.0450, -.0008, -.1416)), 'i3': ('i2', V(.0511, .0071, -.1671)), 'i4': ('i3', V(.0535, .0120, -.1900)),
     'm1': ('palm', V(.0105, -.0042, -.1025)), 'm2': ('m1', V(.0141, -.0015, -.1492)), 'm3': ('m2', V(.0173, .0078, -.1800)), 'm4': ('m3', V(.0195, .0125, -.2040)),
     'r1': ('palm', V(-.0105, -.0006, -.1015)), 'r2': ('r1', V(-.0136, .0024, -.1463)), 'r3': ('r2', V(-.0129, .0132, -.1701)), 'r4': ('r3', V(-.0115, .0190, -.1930)),
     'p1': ('palm', V(-.0315, .0072, -.0950)), 'p2': ('p1', V(-.0438, .0109, -.1287)), 'p3': ('p2', V(-.0484, .0159, -.1458)), 'p4': ('p3', V(-.0515, .0190, -.1660)),
     't1': ('palm', V(.0290, .0100, -.0290)), 't2': ('t1', V(.0597, .0175, -.0625)), 't3': ('t2', V(.0754, .0234, -.0909)), 't4': ('t3', V(.0885, .0262, -.1140))}
NAIL = {'i': V(-.015, -.899, -.353), 'm': V(-.127, -.888, -.329), 'r': V(-.163, -.834, -.389), 'p': V(-.345, -.858, -.24), 't': V(.726, -.443, .438)}
BONES = [k for k in J if not k.endswith('4')]
nrm = lambda v: v/np.linalg.norm(v)

def axes(j):
    """bone dir, dorsal, flex axis, abduction axis in rest space"""
    f = j[0]; nx = f+str(int(j[1])+1); d = nrm(J[nx][1]-J[j][1]); n = NAIL[f]; n = nrm(n-d*n.dot(d)); return d, n, np.cross(n, d), n

def rot(ax, deg): return np.array(Matrix.Rotation(math.radians(deg), 3, Vector(ax)))
def about(p, R3):
    M = np.eye(4); M[:3, :3] = R3; M[:3, 3] = p-R3@p; return M

def rest_mesh():
    """Subdivided rest hand + weights, cached as npz."""
    f = T+'hand_rest.npz'
    if os.path.exists(f): z = np.load(f); return z['co'], z['faces'], z['w'], z['fs']
    with bpy.data.libraries.load(T+'hbm/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend') as (a, b): b.objects = ['Hand  - Realistic']
    o = b.objects[0]; bpy.context.scene.collection.objects.link(o); o.location = (0, 0, 0)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    o.modifiers[0].levels = 1; bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
    s = o.modifiers.new('s', 'SUBSURF'); s.levels = 1; bpy.ops.object.modifier_apply(modifier='s')
    arm = bpy.data.armatures.new('a'); ao = bpy.data.objects.new('a', arm); bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    def eb(n, a, b): e = arm.edit_bones.new(n); e.head = a; e.tail = b; return e
    eb('fore', WR+V(0, 0, .08), WR)
    for x, e in (('i', 'i1'), ('m', 'm1'), ('r', 'r1'), ('p', 'p1')): eb('palm_'+x, WR+V(J[e][1][0]*.45, 0, -.004), J[e][1])
    for k in BONES[2:]: eb(k, J[k][1], J[k[0]+str(int(k[1])+1)][1])
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    me = o.data; n = len(me.vertices); w = np.zeros((n, len(BONES))); gi = {g.index: BONES.index('palm' if g.name.startswith('palm') else g.name) for g in o.vertex_groups}
    for v in me.vertices:
        for g in v.groups: w[v.index, gi[g.group]] += g.weight
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    co = np.array([v.co[:] for v in me.vertices]); F = np.array([p.vertices[:] for p in me.polygons]); fs = np.array([d.value for d in me.attributes['.sculpt_face_set'].data])
    # drop the arm cap so the sleeve can take over
    np.savez(f, co=co, faces=F, w=w, fs=fs); bpy.data.objects.remove(o); bpy.data.objects.remove(ao)
    return co, F, w, fs

def fk(P):
    """P: dict finger -> angles. returns skin matrices per bone in rest space (palm = identity)."""
    G = {'palm': np.eye(4), 'fore': about(WR, P.get('wrist', np.eye(3)))}
    for f in 'imrp':
        mcp, abd, pip, dip = P[f]; _, _, fx, ab = axes(f+'1')
        G[f+'1'] = about(J[f+'1'][1], rot(ab, abd)@rot(fx, mcp))
        G[f+'2'] = G[f+'1']@about(J[f+'2'][1], rot(axes(f+'2')[2], pip)); G[f+'3'] = G[f+'2']@about(J[f+'3'][1], rot(axes(f+'3')[2], dip))
    fl, ab_, tw, mcp, ip = P['t']; d, n, fx, ab = axes('t1')
    G['t1'] = about(J['t1'][1], rot(ab, ab_)@rot(fx, fl)@rot(d, tw)); G['t2'] = G['t1']@about(J['t2'][1], rot(axes('t2')[2], mcp)); G['t3'] = G['t2']@about(J['t3'][1], rot(axes('t3')[2], ip))
    return G

def skin(co, w, G, mix=.55):
    """Blend of dual quaternion and linear skinning."""
    Ms = np.stack([G[b] for b in BONES]); h = np.c_[co, np.ones(len(co))]
    lin = np.einsum('vb,bij,vj->vi', w, Ms[:, :3], h)
    q = np.array([list(Matrix(M[:3, :3].tolist()).to_quaternion()) for M in Ms]); q[(q@q[1]) < 0] *= -1
    def qm(a, b):
        w0, x0, y0, z0 = a.T; w1, x1, y1, z1 = b.T
        return np.stack([w0*w1-x0*x1-y0*y1-z0*z1, w0*x1+x0*w1+y0*z1-z0*y1, w0*y1-x0*z1+y0*w1+z0*x1, w0*z1+x0*y1-y0*x1+z0*w1], -1)
    t = np.c_[np.zeros(len(Ms)), Ms[:, :3, 3]]; dq = .5*qm(t, q)
    s = np.sign(np.einsum('bk,bk->b', q, np.tile(q[1], (len(q), 1)))); s[s == 0] = 1
    b0 = w@q; b1 = w@dq; L = np.linalg.norm(b0, axis=1, keepdims=True); b0 /= L; b1 /= L
    cj = b0*V(1, -1, -1, -1); r = qm(qm(b0, np.c_[np.zeros(len(co)), co]), cj)[:, 1:]; tr = 2*qm(b1, cj)[:, 1:]
    return mix*(r+tr)+(1-mix)*lin

def place(f, thumb_up, anchor, at, side, scale=1.):
    """World matrix: rest finger dir -> f, thumb side -> thumb_up, joint `anchor` lands on `at`. side 'L' mirrors X."""
    f = nrm(V(*f)); u = V(*thumb_up); u = nrm(u-f*u.dot(f)); m = -1 if side == 'L' else 1
    # rest axes: x=thumb, y=palmar, z=-fingers
    x = u*m; z = -f; y = np.cross(z, x)       # proper frame; palmar = y
    R = np.stack([x, y, z], 1); S = np.diag([m, 1, 1])*scale; A = R@S; M = np.eye(4); M[:3, :3] = A; M[:3, 3] = V(*at)-A@J[anchor][1]
    return M

def gun_bvh(objs):
    vs, fs = [], []
    for o in objs:
        k = len(vs); vs += [o.matrix_world@v.co for v in o.data.vertices]; fs += [[i+k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs)

def sdist(bvh, p):
    h = bvh.find_nearest(Vector(p))
    if h[0] is None: return 1
    d = h[3]; return d if (Vector(p)-h[0]).dot(h[1]) >= 0 else -d

def close(P, M, bvh, co, w, fingers='mrp', gap=.0012, lim=(80, 95, 60), report=True):
    """Flex MCP, PIP, DIP in turn until each segment touches."""
    dom = w.argmax(1)
    for f in fingers:
        P[f] = list(P[f])
        for k, seg, mx in ((0, '1', lim[0]), (2, '2', lim[1]), (3, '3', lim[2])):
            b = BONES.index(f+seg); ids = np.where((dom == b) & (w[:, b] > .75))[0][::3]
            a0 = P[f][k]
            for a in np.arange(a0, mx, 2.):
                P[f][k] = float(a); G = fk(P); pts = skin(co[ids], w[ids], G); pts = pts@M[:3, :3].T+M[:3, 3]
                if min(sdist(bvh, p) for p in pts) < gap: break
    return P

def pen(P, M, bvh, co, w):
    """Deepest signed distance per bone in mm (negative = inside the gun)."""
    G = fk(P); p = skin(co, w, G)@M[:3, :3].T+M[:3, 3]; dom = w.argmax(1); out = {}
    for b, n in enumerate(BONES):
        if n == 'fore': continue
        ids = np.where(dom == b)[0][::6]
        if len(ids): out[n] = round(min(sdist(bvh, q) for q in p[ids])*1000, 1)
    return out

def refine(P, M, bvh, co, w, contact, target=None, its=40, tmax=6., gap=.0016):
    """Coordinate descent on joint angles and a small hand shift: no penetration, listed segments touch, stay near the start pose."""
    dom = w.argmax(1); rng = np.random.default_rng(1); S = {}
    for b, n in enumerate(BONES):
        if n == 'fore': continue
        ids = np.where((dom == b) & (w[:, b] > .5))[0]; S[n] = rng.choice(ids, min(len(ids), 60 if n == 'palm' else 16), replace=False)
    allv = np.concatenate(list(S.values())); sl = {}; k = 0
    for n, i in S.items(): sl[n] = slice(k, k+len(i)); k += len(i)
    C, W = co[allv], w[allv]; keys = [(f, i) for f in 'imrpt' for i in range(4 if f != 't' else 5)]
    P = {k: (list(v) if k != 'wrist' else v) for k, v in P.items()}; x0 = np.array([P[f][i] for f, i in keys]+[0, 0, 0], float); x = x0.copy()
    sig = np.array([(12, 1.2, 12, 9)[i] if f != 't' else (16, 14, 10, 14, 16)[i] for f, i in keys]+[tmax]*3)
    lo = np.array([(-15, -20, 0, 0)[i] if f != 't' else (-30, -20, -30, -10, -15)[i] for f, i in keys]+[-15]*3); hi = np.array([(88, 20, 100, 65)[i] if f != 't' else (50, 60, 30, 50, 60)[i] for f, i in keys]+[15]*3)
    def unpack(x):
        for (f, i), v in zip(keys, x): P[f][i] = float(v)
        N = M.copy(); N[:3, 3] += x[-3:]*.001; return N
    def cost(x):
        N = unpack(x); G = fk(P); p = skin(C, W, G)@N[:3, :3].T+N[:3, 3]; d = np.array([sdist(bvh, q) for q in p])-gap; c = .02*(((x-x0)/sig)**2).sum()
        for n, s in sl.items():
            q = d[s]*1000; c += (np.minimum(q, 0)**2).mean()*.6
            if n in contact: c += .05*min(q.min(), 30)**2
        if target:
            for b, r, t in target: q = (N@(G[b]@np.r_[r, 1]))[:3]; c += .03*(np.linalg.norm(q-t)*1000)**2
        return c
    c = cost(x); st = np.array([6., 3, 6, 6]*4+[6, 6, 5, 6, 6]+[3, 3, 3])
    for it in range(its):
        moved = False
        for i in range(len(x)):
            for s in (1, -1):
                y = x.copy(); y[i] = np.clip(y[i]+s*st[i], lo[i], hi[i]); cy = cost(y)
                if cy < c-1e-4: x, c, moved = y, cy, True; break
        if not moved: st *= .5
        if st.max() < .4: break
    N = unpack(x); print('refine cost', round(c, 2), 'its', it, 'shift', x[-3:].round(1)); return P, N
