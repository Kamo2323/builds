import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *; import hand, hand_pose, glove, view, uvs
from mathutils.kdtree import KDTree
T = hand.T; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sz = np.load(T+'sleeve.npz'); hipM = view.cam_from_pose(**view.HIP); lows, W = [], []
with bpy.data.libraries.load(T+'rifle_uv.blend') as (a, b): b.objects = ['rifle_body', 'bottle']
gun = list(b.objects)
for o in gun: bpy.context.scene.collection.objects.link(o)
gv = uvs.bvh_of(gun); parts_all = {}
for s, ntri, lod in (('L', 11600, 1.), ('R', 5800, .62)):
    d = hand_pose.posed(s); H = glove.build_hand(d, s); hi = glove.mesh_obj('hi_glove_'+s, H['hi'], H['F'], H['attr'])
    lo = dup(hi); lo.name = 'low_glove_'+s; bm = bmesh.new(); bm.from_mesh(lo.data)
    # the wrist end is hidden under strap and cuff
    zr = H['rest'][:, 2]; bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if zr[v.index] > .040], context='VERTS'); bm.to_mesh(lo.data); bm.free()
    for a in list(lo.data.attributes):
        if a.name in H['attr']: lo.data.attributes.remove(a)
    sel(lo); md = lo.modifiers.new('d', 'DECIMATE'); md.ratio = ntri/tris(lo); md.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    kd = KDTree(len(H['hi'])//3+1); [kd.insert(H['hi'][i], i) for i in range(0, len(H['hi']), 3)]; kd.balance()
    ni = np.array([kd.find(v.co)[1] for v in lo.data.vertices]); web = np.array([17., 15., 16., 14., 14.])
    pal = H['attr']['palm'][ni] > 0; fid = np.where(H['T'][ni] > web[H['fid'][ni]], H['fid'][ni], 5); cls = fid*2+pal
    E = np.array([e.vertices[:] for e in lo.data.edges]); F = np.array([p.vertices[:] for p in lo.data.polygons]); fc = np.array([np.bincount(cls[f]).argmax() for f in F])
    ef = {}
    for i, p in enumerate(lo.data.polygons):
        for k in p.edge_keys: ef.setdefault(k, []).append(i)
    for _ in range(4):        # majority filter removes slivers
        nb = [[] for _ in F]
        for k, v in ef.items():
            if len(v) == 2: nb[v[0]].append(v[1]); nb[v[1]].append(v[0])
        fc = np.array([np.bincount(fc[[i]+n]).argmax() if len(n) == 3 and (fc[n] == fc[i]).sum() == 0 else fc[i] for i, n in enumerate(nb)]); fc2 = fc.copy()
        for i, n in enumerate(nb):
            m = np.bincount(fc[n]); 
            if len(n) and m.max() >= 2: fc2[i] = m.argmax()
        fc = fc2
    lo.data.uv_layers.new(name='UVMap')
    for e in lo.data.edges: v = ef[tuple(sorted(e.vertices))]; e.use_seam = bool(len(v) == 2 and fc[v[0]] != fc[v[1]])
    sel(lo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0); bpy.ops.object.mode_set(mode='OBJECT'); print(s, 'glove', len(H['hi']), '->', tris(lo), round(time.time()-t, 1))
    A = glove.Fore(d, H, s, hipM.translation); fp, sl = glove.forearm(A, sz, lod); pl = glove.plates(H, s)
    for q in pl: finish(q, 60, weighted=False)
    for q in fp: finish(q, 60, weighted=not q.name.startswith('bracer'))
    hd = join(fp+pl, 'low_hard_'+s); xf(hd, M=Matrix.Scale(.001, 4)); xf(sl, M=Matrix.Scale(.001, 4)); sl.name = 'hi_sleeve_'+s
    # sleeve low: every nth ring of the same grid
    NA, NZ = int(sz['NA']), int(sz['NZ']); P = np.array([v.co[:] for v in sl.data.vertices]).reshape(NZ, NA, 3); c = 2 if s == 'L' else 6; zz = np.linspace(glove.SLV0, glove.SLV1, NZ); r = [0]
    while r[-1] < NZ-1: r.append(min(NZ-1, r[-1]+((2 if zz[r[-1]] < 215 else 6) if s == 'L' else (4 if zz[r[-1]] < 230 else 10))))
    r = np.array(r); ca = np.arange(0, NA, c); K = len(ca); Q = P[r][:, ca].reshape(-1, 3); Fq = [(i*K+j, i*K+(j+1) % K, (i+1)*K+(j+1) % K, (i+1)*K+j) for i in range(len(r)-1) for j in range(K)]
    if Vector(np.cross(Q[1]-Q[0], Q[K]-Q[0])).dot(Vector(Q[0]-Q[:K].mean(0))) < 0: Fq = [f[::-1] for f in Fq]; rev = True
    else: rev = False
    so = glove.mesh_obj('low_sleeve_'+s, Q, np.array(Fq), None, 'sleeve'); L = so.data.uv_layers.new(name='UVMap'); vv = np.cumsum(np.r_[0, np.diff(zz[r])*np.where(zz[r][1:] < 240, 1., .22)])
    for p in so.data.polygons:
        for li, vi in zip(p.loop_indices, p.vertices):
            i, j = divmod(vi, K); jj = K if j == 0 and any(x % K == K-1 for x in p.vertices) else j; L.data[li].uv = (jj*2*math.pi*48/K*.001*(1 if s == 'R' else 1), vv[i]*.001)
    parts_all[s] = (lo, hd, so)
print('built', round(time.time()-t, 1))
for s, (lo, hd, so) in parts_all.items():
    n0 = tris(hd)
    for o in (hd, lo, so): xf(o, M=Matrix.Scale(1000, 4))
    bv = uvs.bvh_of([hd, lo, so]); uvs.cull(hd, bv, .03); print(s, 'hard', n0, '->', tris(hd), 'glove', tris(lo), 'sleeve', tris(so), round(time.time()-t, 1))
for o in gun: xf(o, M=Matrix.Scale(1000, 4))
allo = [o for v in parts_all.values() for o in v]; bv = uvs.bvh_of(allo+gun); hip = hipM.translation*1000; eyes = [(hip, 1.), (hip+Vector((-50, 30, 30)), .85), (Vector((-300, 40, 180)), .55), (Vector((-60, -260, 210)), .6)]
W = [uvs.face_weight(o, bv, eyes, (lambda p: .22) if o.name.endswith('R') else (lambda p: .27)) for o in allo]
uvs.unwrap(allo, W, 66, .0022, [o.name for o in allo if 'hard' not in o.name], os.environ.get('PACK', 'CONCAVE'))
for o in allo: xf(o, M=Matrix.Scale(.001, 4)); o['bake'] = 1
for s in 'LR':
    for k in ('glove', 'sleeve'): o = bpy.data.objects['low_%s_%s' % (k, s)]; o['hi'] = 'hi_%s_%s' % (k, s); o['pair'] = 1
for o in gun: bpy.data.objects.remove(o)
print('ARMS TOTAL', sum(tris(o) for o in allo), round(time.time()-t, 1)); bpy.ops.wm.save_as_mainfile(filepath=T+'arms_uv.blend')
