"""Render frames: tools/bl.sh src/render.py out_dir width samples frames parts [skip] [noblur] [cam=...]. frames: 0,45,120 or 0-899 or 0-899:3. parts: names or all."""
from core import *
import look, time, importlib, air
a = sys.argv[sys.argv.index('--') + 1:]; out, w, sp, fr, parts = a[0], int(a[1]), int(a[2]), a[3], a[4]; opt = a[5:] 
s = fresh(); t0 = time.time(); P = 'ring,joint,city,canal,start,prom,traffic'.split(',') if parts == 'all' else parts.split(',')
for p in P:
    for n, c in lib(p, *([p])).items(): s.collection.children.link(c)
look.world(s); look.sun(); look.camera(s); air.air(s); look.settings(s, w, sp, 'noblur' not in opt)
for o in opt:
    if o.startswith('cam='):        # cam=x,y,z,yaw,pitch,lens for test views
        x, y, z, yaw, pit, le = map(float, o[4:].split(',')); c = put('Test', D.cameras.new('Test')); s.camera = c; c.location = (x, y, z); c.data.lens = le; c.data.clip_end = 30000; c.data.clip_start = .1
        c.rotation_euler = (radians(90 + pit), 0, -radians(yaw))
F = []
for q in fr.split(','):
    st = int(q.split(':')[1]) if ':' in q else 1; q = q.split(':')[0]; F += range(int(q.split('-')[0]), int(q.split('-')[1]) + 1, st) if '-' in q else [int(q)]
from card import take_lock, drop_lock, HOLD
od = ROOT / out; od.mkdir(parents=True, exist_ok=True); F = [f for f in F if not ((od / f'f{f:04d}.exr').exists() and 'skip' in opt)]; print('TIME link', round(time.time() - t0, 1), flush=True)
if F: take_lock()
t1 = time.time()
for i, f in enumerate(F):
    if time.time() - t1 > HOLD: print('INFO more', len(F) - i, 'frames left', flush=True); break
    p = od / f'f{f:04d}.exr'; b = time.time(); s.frame_set(f); s.render.filepath = str(p); bpy.ops.render.render(write_still=True); print('RENDER', f, round(time.time() - b, 1), 's', flush=True)
import subprocess; print('INFO card memory in use', subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader'], capture_output=True, text=True).stdout.strip(), 'of 8192 MiB', flush=True)
drop_lock()
