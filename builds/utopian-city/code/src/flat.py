"""Fast draft of the camera move: the real city in flat colours, without lighting. tools/bl.sh src/flat.py out_dir width frames [skip]
frames: 0-899:2 or 0,45,90. Takes the graphics card in pieces of 4 minutes, like render.py."""
from core import *
import look, time
a = sys.argv[sys.argv.index('--') + 1:]; out, w, fr = a[0], int(a[1]), a[2]; s = fresh()
for p in 'ring,joint,city,canal,start,prom,traffic'.split(','):
    for n, c in lib(p, *([p])).items(): s.collection.children.link(c)
look.camera(s); s.camera.data.dof.use_dof = False
HUE = (('leaf_a', 'e8dcc0'), ('leaf_b', 'e8dcc0'), ('sail', 'efe2c4'), ('canal_water', '1f97a0'), ('water', '1f97a0'), ('lake', '1f97a0'), ('sea', '3a86a8'), ('column', 'dfeefa'), ('fall', 'dfeefa'), ('jet', 'e6f4fa'), ('wake', 'e6f4fa'), ('glass', '7fa3bd'), ('facade', '9a9484'), ('window', '7fa3bd'), ('light', 'fff0c0'), ('glow', 'fff0c0'), ('core', 'fff0c0'), ('gold', 'c99a4e'), ('wood', 'a8764a'), ('oak', 'c08a54'), ('magenta', 'd0307c'), ('coral', 'e2583c'), ('purple', '8d62b8'), ('jaca', '8d62b8'), ('lavender', '8d7cc4'), ('rock', '7a7468'), ('mount', '7a7468'), ('ground', '6d7a4c'), ('deck', '6f9440'), ('lawn', '6f9440'), ('grass', '6f9440'), ('leaf', '4f7d34'), ('crown', '4f7d34'), ('tree', '4f7d34'), ('vine', '4f7d34'), ('bush', '4f7d34'), ('plant', '4f7d34'), ('skin', 'b98360'), ('hair', '3a2a20'), ('paving', 'a59a88'), ('stone', 'cfc4ae'), ('plaster', 'e6dfd0'), ('white', 'e6dfd0'))
for o in D.objects:
    if any(m_ and m_.name.startswith(('FarBeam', 'Shock')) for m_ in getattr(o.data, 'materials', []) or []): o.hide_render = True
    if o.name.startswith('canal_water'): o.data.materials.clear(); m_ = D.materials.new('canal_water'); o.data.materials.append(m_)
un = []
for m in D.materials:
    n = m.name.lower(); h = next((c for k, c in HUE if k in n), None)
    if not h: un.append(m.name); h = 'cfc6b4'
    try: m.diffuse_color = hexc(h)
    except Exception: pass
print('INFO without a colour:', sorted(set(un))[:60], flush=True)
F = []
for q in fr.split(','):
    st = int(q.split(':')[1]) if ':' in q else 1; q = q.split(':')[0]; F += range(int(q.split('-')[0]), int(q.split('-')[1]) + 1, st) if '-' in q else [int(q)]
od = ROOT / out; od.mkdir(parents=True, exist_ok=True); F = [f for f in F if not ((od / f'f{f:04d}.jpg').exists() and 'skip' in a)]
s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.background_type = 'WORLD'; wd = D.worlds.new('flat'); s.world = wd; wd.color = (.45, .66, .92); s.display.render_aa = 'FXAA'; s.view_settings.view_transform = 'Standard'; s.view_settings.exposure = .55
s.render.resolution_x, s.render.resolution_y = w, w * 9 // 16; s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 88; s.render.use_motion_blur = False
from card import take_lock, drop_lock, HOLD
if F: take_lock()
t1 = time.time()
for i, f in enumerate(F):
    if time.time() - t1 > HOLD: print('INFO more', len(F) - i, 'frames left', flush=True); break
    b = time.time(); s.frame_set(f); s.render.filepath = str(od / f'f{f:04d}.jpg'); bpy.ops.render.render(write_still=True)
    if i < 3 or i % 100 == 0: print('RENDER', f, round(time.time() - b, 2), 's', flush=True)
drop_lock()
