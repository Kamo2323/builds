"""Pose definitions for both hands. Edit here."""
import pickle
from hand import *
def pose(side, bvh):
    co, F, w, fs = rest_mesh()
    if side == 'R':
        M = place((.46, .85, -.25), (0.05, .28, .96), 'i1', (.0315, -.004, .0065), 'R')
        P = dict(i=[16, -6, 42, 28], m=[48, -3, 52, 34], r=[48, 3, 58, 34], p=[42, 9, 62, 34], t=[10, 40, -8, 12, 18])
        arm = V(.13, -.93, -.36)
        P, M = refine(P, M, bvh, co, w, ('palm', 'i3', 'm1', 'm2', 'm3', 'r1', 'r2', 'r3', 'p2', 'p3', 't2', 't3'), [('i3', V(.0525, .0165, -.181), V(.000, .0495, .0005))])
    else:
        M = place((.80, .50, -.05), (-.42, .82, .30), 'm1', (-.014, .250, .0165), 'L')
        P = dict(i=[20, -8, 34, 26], m=[28, -3, 40, 28], r=[36, 3, 38, 26], p=[42, 10, 34, 24], t=[8, 6, 10, 0, 4])
        arm = V(-.36, -.82, -.45)
        P, M = refine(P, M, bvh, co, w, ('palm', 'i1', 'i2', 'i3', 'm1', 'm2', 'm3', 'r1', 'r2', 'r3', 'p1', 'p2', 'p3', 't2', 't3'), [('t3', V(.0815, .0247, -.1025), V(-.034, .318, .070))])
    print(side, 'pen mm', pen(P, M, bvh, co, w))
    # forearm direction (wrist -> elbow) in palm rest space
    A = M[:3, :3]; d = nrm(np.linalg.inv(A)@nrm(arm)); q = Vector((0, 0, 1)).rotation_difference(Vector(d)); P['wrist'] = np.array(q.to_matrix())
    return M, P, co, F, w, fs

def posed(side, bvh=None, fresh=False):
    f = T+'pose_%s.pkl' % side
    if not fresh and os.path.exists(f): return pickle.load(open(f, 'rb'))
    M, P, co, F, w, fs = pose(side, bvh); G = fk(P); p = skin(co, w, G)@M[:3, :3].T+M[:3, 3]
    if side == 'L': F = F[:, ::-1]
    jp = {}
    for k, (par, r) in J.items():
        b = k if k in G else par; q = G[b]@np.r_[r, 1]; jp[k] = (M@q)[:3]
    d = dict(co=p, F=F, w=w, fs=fs, rest=co, M=M, P=P, G=G, joints=jp); pickle.dump(d, open(f, 'wb')); return d
def to_obj(d, name):
    me = bpy.data.meshes.new(name); me.from_pydata(d['co'].tolist(), [], d['F'].tolist()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    return o
