"""Build and render.   tools/bl.sh src/film.py frames=0,150-160,200-300/4 w=960 spp=64 out=work/t1 [grey=1] [parts=lake,land] [blur=0] [cam=x,y,z,tx,ty,tz,lens,fstop] [save=work/film.blend] [check=1 only builds and counts]
With NOGPU=1 in front of tools/bl.sh it renders on the processor (slow, keep w=480 spp=16) and does not wait for the card.
parts=auto takes for every frame the parts that layout.SHOW lists. Frames that exist already are skipped unless over=1. Then grade with: python src/post.py work/t1"""
import sys, time, importlib, traceback; t0 = time.time()
from core import *
import look, mats
ALL = ['land', 'tree', 'lake', 'shop', 'train', 'midnight', 'finale']
A = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:]); G = lambda k, d: type(d)(A.get(k, d))
def frames(s):
    out = []
    for q in s.split(','):
        q, st = (q.split('/') + ['1'])[:2]; a, b = (q.split('-') + [None])[:2]; out += range(int(a), int(b or a) + 1, int(st))
    return out
F = frames(A.get('frames', '0')); P = A.get('parts', 'auto'); w, spp, out = G('w', 960), G('spp', 64), ROOT / A.get('out', 'work/t'); grey = G('grey', 0); os.makedirs(out, exist_ok=True)
ext = 'jpg' if grey else 'exr'; need = [f for f in F if G('over', 0) or not (out / f'{f:04d}.{ext}').exists()]; on = lambda p, f: p in P.split(',') if P != 'auto' else L.shown(p, f); parts = [p for p in ALL if any(on(p, f) for f in need)]
for c in list(D.collections): D.collections.remove(c)
for o in list(D.objects): D.objects.remove(o)
s = bpy.context.scene; look.world(s); look.moon()
for p in parts:
    t = time.time(); use(p); random.seed(7); np.random.seed(7)
    try: importlib.import_module(p).build()
    except ModuleNotFoundError as e: print('WARN no part', p, e)
    except Exception: traceback.print_exc(); print('WARN part failed', p)
    print(f'TIME build {p} {time.time() - t:.1f}s objects {len(D.objects)} meshes {len(D.meshes)}')
look.night(parts); use('look'); look.camera(s); look.haze(); clean_swap()
if 'cam' in A:
    q = [float(x) for x in A['cam'].split(',')]; o = s.camera; o.animation_data_clear(); o.data.animation_data_clear(); o.location = q[:3]; o.rotation_quaternion = (V(q[3:6]) - V(q[:3])).to_track_quat('-Z', 'Y'); o.data.lens = q[6]; o.data.dof.aperture_fstop = q[7]; o.data.dof.focus_distance = q[8] if len(q) > 8 else (V(q[3:6]) - V(q[:3])).length
for o in D.objects:
    if A.get('hide') and any(o.name.split('.')[0] == q for q in A['hide'].split(',')): o.hide_render = True; o.animation_data_clear()
look.settings(s, w, spp, G('blur', 1) == 1, G('thr', .02))
if grey: look.grey(s, w)
if 'save' in A: bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / A['save']), compress=True)
if G('check', 0): dg = bpy.context.evaluated_depsgraph_get(); print('INFO triangles unique', sum(len(m.loops) - 2 * len(m.polygons) for m in D.meshes), 'objects', len(D.objects), 'animated', sum(1 for o in D.objects if o.animation_data), 'lights', sum(1 for o in D.objects if o.type == 'LIGHT')); need = []
print(f'TIME setup {time.time() - t0:.1f}s, {len(need)} frames, parts {parts}'); lc = {c.name: c for c in bpy.context.view_layer.layer_collection.children}; state = None
EF = A.get('endfile')
SM = [o for o in (D.collections['train'].objects if 'train' in parts else ()) if o.name.startswith(('Puff', 'Wisp', 'Dust', 'Crumb', 'Spray', 'Ember'))]      # from 750 on the camera is at the clock, and steam of the passing train would hang in front of the lens
for f in need:
    if EF and os.path.exists(EF) and f in {int(x) for x in open(EF).read().split()}: continue      # tools/render.py gave these frames to another card
    t = time.time(); now = tuple(on(p, f) for p in parts)
    if now != state:
        for p, q in zip(parts, now): lc[p].exclude = not q
        state = now
    if SM and SM[0].visible_camera != (f < 750): [setattr(o, 'visible_camera', f < 750) for o in SM]
    s.frame_set(f); s.render.filepath = str(out / f'tmp_{f:04d}.{ext}'); bpy.ops.render.render(write_still=True); os.replace(out / f'tmp_{f:04d}.{ext}', out / f'{f:04d}.{ext}')
    open(out / 'times.txt', 'a').write(f'{f} {time.time() - t:.2f}\n') if not grey else None
    if not grey or f % 48 == 0: print(f'SAVED {f} {time.time() - t:.1f}s', flush=True)
print(f'TIME total {time.time() - t0:.1f}s')
