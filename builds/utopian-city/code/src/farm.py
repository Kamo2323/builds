"""Render film.blend anywhere, headless, with nothing else from this project:
blender -b film.blend -P farm.py -- OUT FRAMES WIDTH SAMPLES THRESHOLD [PART/OF]
FRAMES: 0-899, 0-899:3 or 5,40,99. PART/OF: 0/4 takes every fourth frame starting at the first. Frames that already exist and are complete are skipped."""
import bpy, sys, os, time, json
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; out = Path(a[0]).resolve(); w, sp, thr = int(a[2]), int(a[3]), float(a[4]); k, n = map(int, (a[5] if len(a) > 5 else '0/1').split('/')); out.mkdir(parents=True, exist_ok=True)
F = []
for q in a[1].split(','):
    st = int(q.split(':')[1]) if ':' in q else 1; q = q.split(':')[0]; v = [int(x) for x in q.split('-')]; F += [v[0]] if len(v) == 1 else range(v[0], v[1] + 1, st) if v[1] >= v[0] else range(v[0], v[1] - 1, -st)      # 899-0 counts down
F = F[k::n]; s = bpy.context.scene; c = s.cycles; p = bpy.context.preferences.addons['cycles'].preferences; use = None
for t in ('OPTIX', 'CUDA'):
    try: p.compute_device_type = t; p.refresh_devices()
    except TypeError: continue
    g = [d for d in p.devices if d.type == t]
    if g: use = t; break
assert use, 'no graphics card found'
for d in p.devices: d.use = d.type == use
print('INFO', bpy.app.version_string, bpy.app.build_hash.decode(), use, [d.name for d in p.devices if d.use], len(F), 'frames', flush=True)
c.device = 'GPU'; c.samples = sp; c.adaptive_threshold = thr; c.adaptive_min_samples = min(12, sp); c.texture_limit_render = 'OFF'; s.render.resolution_x = w; s.render.resolution_y = w * 9 // 16; s.render.use_persistent_data = True
import math      # soft shutter: it opens and closes slowly, so bright lines blur into a soft streak and not a bar with hard ends
u = s.render.motion_blur_shutter_curve; v = u.curves[0]
if v.points[0].location[1] > .5:
    while len(v.points) > 2: v.points.remove(v.points[1])
    v.points[0].location = (0, 0); v.points[-1].location = (1, 0)
    for x in range(1, 10): v.points.new(x / 10, math.exp(-((x / 10 - .5) / .17)**2 / 2))
    u.update()
    for l in s.animation_data.action.layers:
        for b in (b for st in l.strips for b in st.channelbags):
            for q in (q for q in b.fcurves if q.data_path == 'render.motion_blur_shutter'):
                for z in q.keyframe_points: z.co[1] *= 1.38; z.handle_left[1] *= 1.38; z.handle_right[1] *= 1.38
                q.update(); s.frame_set(90); print('INFO soft shutter', len(v.points), 'points, length at frame 90', round(s.render.motion_blur_shutter, 3), flush=True)
dv = Path(bpy.data.filepath).parent / 'dove.blend'      # better doves for the tower, for a film.blend that was packed with the simple birds
if dv.exists() and not any(q.name.startswith('dove') for q in bpy.data.collections):
    with bpy.data.libraries.load(str(dv), link=False) as (fr, to): to.collections = [q for q in fr.collections if q.startswith('dove')]
    own = [g for g in bpy.data.node_groups if g.name == 'Haze' and not g.library]; assert len(own) == 1, 'film.blend has no haze of its own'
    nh = 0      # dove.blend links the haze from a file that only the home computer has, so use the film's own
    for q in {m for c_ in to.collections for o in c_.all_objects if o.data for m in o.data.materials if m}:
        for z in q.node_tree.nodes:
            if z.bl_idname == 'ShaderNodeGroup': assert z.node_tree and z.node_tree.name == 'Haze', q.name; z.node_tree = own[0]; nh += 1
        assert all(z.node_tree is own[0] for z in q.node_tree.nodes if z.bl_idname == 'ShaderNodeGroup')
    print('INFO dove materials with haze', nh, flush=True); assert nh == 4
    nd = 0
    for o in bpy.data.objects:
        q = o.instance_collection; h = o.animation_data and o.animation_data.action
        if q and q.name[:4] == 'bird' and h and abs(h.frame_range[0] - 273) < .6: o.instance_collection = bpy.data.collections['dove' + q.name[4]]; nd += 1
    print('INFO doves', nd, flush=True); assert nd == 16
T0 = time.time()
for f in F:
    q = out / f'f{f:04d}.exr'
    if q.exists() and q.stat().st_size > 20000: continue
    b = time.time(); tmp = out / f'tmp{k}_{f:04d}.exr'; s.frame_set(f); s.render.filepath = str(tmp); bpy.ops.render.render(write_still=True); os.replace(tmp, q); print('RENDER', f, round(time.time() - b, 1), 's', flush=True)
    if time.time() - T0 + (time.time() - b) > float(os.environ.get('HOLD', 1e9)): break      # this PC shares its card and stops in time
print('INFO finished', flush=True)
