"""Pack the whole film into one file for the rented machines: tools/bl.sh src/pack.py [out_dir]
Links every part exactly like render.py, makes everything local, packs the used pictures, and removes paths that name this PC."""
from core import *
import look, time, re, air, shutil
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; out = Path(a[0]).resolve() if a else WORK / 'pack'; out.mkdir(parents=True, exist_ok=True); t0 = time.time()
s = fresh()
for p in 'ring,joint,city,canal,start,prom,traffic'.split(','):
    for n, c in lib(p, *([p])).items(): s.collection.children.link(c)
look.world(s); look.sun(); look.camera(s); air.air(s); look.settings(s)
IDS = lambda: [i for i in D.user_map() if i.library]
n0 = len(IDS()); bpy.context.view_layer.update()
N = {}
def state():        # where everything stands and how every figure is posed, at three times of the film
    r = {}
    for f in (0, 225, 700):
        s.frame_set(f)
        for i in bpy.context.evaluated_depsgraph_get().object_instances:
            o = i.object; m = [round(v, 2) for w in i.matrix_world for v in w] + ([round(v, 2) for b in o.pose.bones for v in b.matrix.translation] if o.type == 'ARMATURE' else []); r.setdefault((f, o.type), []).append(m); N.setdefault((f, o.type, m[3], m[7], m[11]), o.name)
    s.frame_set(0); print('INFO places read', round(time.time() - t0, 1), 's', flush=True); return r
before = state(); kin0 = sum(1 for o in D.objects if o.parent); acts0 = sum(1 for o in D.objects if o.animation_data and o.animation_data.action); objs0 = len(D.objects)
print('INFO make local', bpy.ops.object.make_local(type='ALL'), 'left linked', len(IDS()), round(time.time() - t0, 1), 's', flush=True)      # all at once: item by item, Blender cuts objects from their parents and makes copies
for i in IDS():
    if not isinstance(i, bpy.types.Object):
        try: i.make_local()
        except ReferenceError: pass
print('INFO made local', n0, 'left linked', [(type(i).__name__, i.name, i.library.name) for i in IDS()], round(time.time() - t0, 1), 's', flush=True)
for k in D.shape_keys:       # make_local skips the cloth movement on shape keys, so copy it and point the keys at the copy
    ad = k.animation_data; act = ad and ad.action
    if act and act.library: h = ad.action_slot_handle; n = act.copy(); ad.action = n; ad.action_slot = next(q for q in n.slots if q.handle == h)
print('INFO objects', objs0, len(D.objects), 'with a parent', kin0, sum(1 for o in D.objects if o.parent), 'with movement', acts0, sum(1 for o in D.objects if o.animation_data and o.animation_data.action), flush=True)
for l in list(D.libraries): D.libraries.remove(l)
D.orphans_purge(do_recursive=True) if hasattr(D, 'orphans_purge') else bpy.ops.outliner.orphans_purge(do_recursive=True)
used = set(); size = 0
# the moving water is a row of pictures and the clouds are volume files. Blender cannot pack those, so they travel in folders beside the film
nw = 0
for i in D.images:
    if i.source == 'SEQUENCE': n = Path(bpy.path.abspath(i.filepath, library=i.library).replace('\\', '/')).name; assert re.fullmatch(r'[abc]_000\.exr', n), n; i.filepath = '//water/' + n; nw += 1
(out / 'clouds').mkdir(exist_ok=True)
for v in D.volumes: q = Path(bpy.path.abspath(v.filepath)); shutil.copy2(q, out / 'clouds' / q.name); v.filepath = '//clouds/' + q.name
(out / 'src').mkdir(exist_ok=True); [shutil.copy2(ROOT / 'src' / n, out / 'src' / n) for n in ('waves.py', 'caustic.py', 'exr.py')]      # Colab calculates the water itself: python src/waves.py, then src/caustic.py
print('INFO water pictures', nw, 'cloud files', len(D.volumes), flush=True); assert nw
for i in list(D.images):
    if i.source not in ('FILE', 'TILED'): continue
    if not i.packed_file:
        i.filepath = bpy.path.abspath(i.filepath, library=i.library); i.pack()
    size += sum(q.packed_file.size for q in i.packed_files); nm = re.sub(r'[^\w.]', '_', Path(i.filepath.replace('\\', '/')).name)
    for q in i.packed_files: q.filepath = '//tex/' + nm
    i.filepath_raw = '//tex/' + nm
print('INFO pictures', len(D.images), round(size / 1e6), 'MB', flush=True)
for kind in ('sounds', 'fonts', 'movieclips', 'texts', 'cache_files'):
    for i in list(getattr(D, kind)):
        if getattr(i, 'filepath', '') not in ('', '<builtin>'): print('WARN outside file', kind, i.name, flush=True)
lost = [k.user.name for k in D.shape_keys if not (k.animation_data and k.animation_data.action and k.animation_data.action_slot)]; print('INFO cloth without movement:', lost or 'none', 'of', len(D.shape_keys), flush=True); assert not lost
s.render.filepath = '//out/'; f = out / 'film.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=False, relative_remap=False)
blob = f.read_bytes(); blob = re.sub(re.escape(str(Path.home()).encode()).replace(rb'\\', rb'[\\/]') + rb'[^\x00]*', lambda m: b'//'.ljust(len(m[0]), b'\x00'), blob); f.write_bytes(blob)      # the file browser remembers the user folder: blank it, same length
bad = [w for w in (Path.home().name.encode(),) if w in blob]
print('INFO personal words in the file:', bad or 'none', flush=True)
for w in bad:
    for m in list(re.finditer(w, blob))[:6]: print('INFO  ', blob[max(0, m.start() - 60):m.end() + 60], flush=True)
print('SAVED', f, round(len(blob) / 1e6), 'MB', len(D.objects), 'objects', round(time.time() - t0, 1), 's', flush=True)
from mathutils.kdtree import KDTree
after = state(); ok = True         # every object must stand in the same place with the same pose as in the original parts
for k in sorted(set(before) | set(after)):
    x, y = before.get(k, []), after.get(k, []); kd = KDTree(len(y)); w = 0; miss = []
    for n, v in enumerate(y): kd.insert((v[3], v[7], v[11]), n)
    kd.balance()
    for v in x:
        c = [max(map(abs, map(float.__sub__, v, y[n]))) for _, n, _ in kd.find_range((v[3], v[7], v[11]), .1) if len(y[n]) == len(v)]; d = min(c, default=9); miss += [N[(*k, v[3], v[7], v[11])]] * (d > .05); w = max(w, d)
    ok &= len(x) == len(y) and not miss; print('INFO same place', k, len(x), len(y), 'different', len(miss), sorted(set(miss))[:12], 'largest', round(w, 3), flush=True)
print('PASS' if ok else 'FAIL', 'movement check', round(time.time() - t0, 1), 's', flush=True)
