"""Distance check along the whole camera path. Finds the objects near the path first, then measures exact distances on those. Static parts only."""
from core import *
import time
from mathutils.bvhtree import BVHTree
s = fresh(); t0 = time.time(); LIM = .55
for p in 'ring,joint,city,canal,start,prom'.split(','):
    for n, c in lib(p, p).items(): s.collection.children.link(c)
s.frame_set(450); dg = bpy.context.evaluated_depsgraph_get(); CAM = np.load(WORK / 'cam.npy'); f = np.arange(0, 900, .25); X = CAM[(f * 4).astype(int), :3]; SOFT = ('jet', 'petal', 'wake', 'shock', 'nozzle', 'mist'); bb, ev, out, near = {}, {}, {}, []
for i in dg.object_instances:
    o = i.object
    if o.type != 'MESH' or any(w in o.name.lower() for w in SOFT): continue
    k = o.data.name_full
    if k not in bb: bb[k] = np.array(o.bound_box)
    M = np.array(i.matrix_world); w = bb[k] @ M[:3, :3].T + M[:3, 3]; near.append((k, o.name, M, w.min(0), w.max(0)))
    if k not in ev: ev[k] = o.data.copy() if False else (np.array([v.co for v in o.data.vertices]), [tuple(p.vertices) for p in o.data.polygons]) if False else o.original.name
print('INFO instances', len(near), round(time.time() - t0), 's', flush=True); lo, hi = np.array([n[3] for n in near]), np.array([n[4] for n in near]); cand = []
for i in range(0, len(X), 4): cand.append(np.flatnonzero(((X[i] > lo - 1.6) & (X[i] < hi + 1.6)).all(1)))
C_ = np.unique(np.concatenate(cand)); print('INFO candidates', len(C_), flush=True); tree = {}
for c in C_:
    k, name, M, a, b = near[c]
    if k not in tree:
        me = D.meshes.get(k) or next((q for q in D.meshes if q.name_full == k), None)
        if me is None: tree[k] = None; continue
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); lt = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lt); st = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', st); to = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', to); tree[k] = (BVHTree.FromPolygons(v.reshape(-1, 3).tolist(), [lt[x:x + y].tolist() for x, y in zip(st, to)]), me)
    if tree[k] is None: continue
    T_, me = tree[k]; sc = np.cbrt(abs(np.linalg.det(M[:3, :3]))); inv = np.linalg.inv(M); idx = np.flatnonzero(((X > a - .6) & (X < b + .6)).all(1))
    for i in idx:
        co, no, fi, d = T_.find_nearest(V(inv[:3, :3] @ X[i] + inv[:3, 3]), LIM / sc)
        if co is not None: mt = me.materials[me.polygons[fi].material_index].name if me.materials else ''; out.setdefault((name, mt), []).append((f[i], d * sc))
for k, v in sorted(out.items(), key=lambda q: q[1][0][0]): print('INFO', *k, 'frames', v[0][0], '-', v[-1][0], 'closest', round(min(x[1] for x in v), 2), 'm')
print('INFO done', len(out), 'close objects', round(time.time() - t0), 's')
