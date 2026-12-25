"""Test renders of work/people.blend on a stone floor. Args: a shot name, then frames. Shots: crowd front still kids pair slide. Images go to work/people_test/."""
from core import *
from mats import glass
import time
OUT = WORK / 'people_test'; OUT.mkdir(exist_ok=True)
FILM = 'film' in sys.argv      # the film's own sky and sun instead of the flat test light
def stage(w=1280, h=720, spl=48):
    s = fresh(); r = s.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 93
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]
    c = s.cycles; c.device = 'GPU'; c.samples = spl; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.transparent_max_bounces = 16; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .5
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    if FILM: import look; look.world(s); look.sun()
    w = D.worlds.new('W'); s.world = s.world or w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.30, .52, .95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.1
    l = D.lights.new('Sun', 'SUN'); l.energy = 0 if FILM else 5; l.color = (1, .82, .6); l.angle = .012; put('Sun', l, rot=V(L.SUN).to_track_quat('Z', 'Y').to_euler())
    m = Mesh(); fl = material('Floor', lambda t: t.pbr(t.img(ASSETS / 'tex/granite_tile_diff.jpg', t.pos().scale(.4)), t.img(ASSETS / 'tex/granite_tile_rough.jpg', t.pos().scale(.4), True).xyz()[0] * .6 + .1)); m.grid([[(-60, -60, 0), (-60, 90, 0)], [(60, -60, 0), (60, 90, 0)]], fl, flip=True); m.make('Floor'); return s
def cam(loc, at, mm=35, f=None, stop=4):
    c = D.cameras.new('Cam'); c.lens = mm; o = put('Cam', c, None, loc); o.rotation_euler = (V(at) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o
    if f: c.dof.use_dof = True; c.dof.focus_distance = f; c.dof.aperture_fstop = stop
    return o
def shoot(s, name, frames):
    for f in frames: t = time.time(); s.frame_set(f); s.render.filepath = str(OUT / f'{name}{"_film" * FILM}_{f:03d}.jpg'); bpy.ops.render.render(write_still=True); print('RENDER', name, f, round(time.time() - t, 1), 's', flush=True)
def walker(c, x, y, rot, at=0):
    """Instance that really moves at the stored speed. It stands at (x, y) on frame `at`."""
    o = inst(c, (0, 0, 0), rot); v = c['speed'] / L.FPS; d = (-sin(rot) * v, cos(rot) * v)
    for f in (0, 900): o.location = (x + d[0] * (f - at), y + d[1] * (f - at), 0); o.keyframe_insert('location', frame=f)
    for b in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for k in b.keyframe_points: k.interpolation = 'LINEAR'
    return o
def slide(P):
    """Foot slide while each figure moves at its stored speed. Planted: the stillest sole point touching the ground in each frame. All: mean over every sole point within 12 mm of the ground, which includes natural heel and toe roll."""
    s = bpy.context.scene
    for n, c in P.items():
        if 'speed' not in c: continue
        s.collection.children.link(c); T = int(c['period']); res = []
        for o in [o for o in c.objects if o.type == 'MESH' and o.vertex_groups.get('Bip01 L Toe0')]:
            tr = []; ids = []
            for f in range(T + 1):
                s.frame_set(f); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); v = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', v); e.to_mesh_clear(); w = np.array(o.matrix_world); v = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; v[:, 1] += c['speed'] * f / L.FPS; tr.append(v)
            tr = np.array(tr); low = tr[..., 2] < .012; d = np.linalg.norm(np.diff(tr[..., :2], axis=0), axis=-1); on = low[1:] & low[:-1]; per = [d[i][on[i]].mean() * 1000 for i in range(T) if on[i].any()]; pl = [np.sort(d[i][on[i]])[:max(3, on[i].sum() // 10)].mean() * 1000 for i in range(T) if on[i].any()]
            print('INFO', n, 'speed', round(c['speed'], 3), 'm/s | planted slide mm per frame', round(float(np.mean(pl)), 2), 'worst', round(float(np.max(pl)), 2), '| all', round(float(np.mean(per)), 2), '| lowest point mm', round(float(tr[..., 2].min() * 1000), 1), '| frames without contact', T - len(per), 'of', T, '| loop gap mm', round(float(np.abs(tr[0] + [0, c['speed'] * T / L.FPS, 0] - tr[-1]).max() * 1000), 2))
        s.collection.children.unlink(c)
def main(shot, frames):
    if shot == 'slide': fresh(); slide(lib('people')); return
    big = shot in ('pair', 'pairclose'); s = stage(); P = lib('people'); g = lambda k: [P[n] for n in sorted(P) if n.startswith(k)]
    if shot == 'crowd':          # walking away and across, seen from 3 to 9 m, sun ahead of the camera
        for i, c in enumerate(g('walk')): walker(c, (-3.0, -1.9, -.8, .5, 1.7, 2.9, 4.1)[i % 7], 3.3 + 3.2 * (i // 7) + (i * .37) % 1.1, (0 if i % 3 else pi) + (i % 2) * .1, frames[0])
        cam((0, 0, 1.6), (0, 5, 1.05), 28)
    if shot == 'front':          # everyone walks toward the camera
        for i, c in enumerate(g('walk') + g('robe')): walker(c, -3.6 + (i % 7) * 1.2 + (i // 7) * .5, 3.8 + 2.0 * (i // 7) + (i % 2) * .5, pi, frames[0])
        cam((0, 0, 1.55), (0, 5, 1.0), 30)
    if shot in ('backs', 'faces'):   # everyone who walks, 3 m from the lens, four at a time (frame number picks the group)
        W = g('walk') + g('robe') + g('kid'); k = frames[0] // 100; frames = [f % 100 + k * 100 for f in frames]
        for i, c in enumerate(W[k * 4:k * 4 + 4]): walker(c, -1.2 + i * .8, 3.0, 0 if shot == 'backs' else pi, frames[0])
        cam((0, 0, 1.5), (0, 3, 1.02), 32)
    if shot == 'still':
        w = material('Seat', lambda t: t.pbr((.6, .5, .4), .6)); m = Mesh()
        for i, c in enumerate(g('sit')):
            x, y, r = -2.4 + i * 1.6, 3.4, pi + .5 * (i % 2) - .25; inst(c, (x, y, 0), r); h = c['seat_xy']; q = (x + h[0] * cos(r) - h[1] * sin(r), y + h[0] * sin(r) + h[1] * cos(r)); m.box((q[0], q[1], c['seat'] / 2 - .01), (.42, .42, c['seat'] - .02), w, (0, 0, r))
        m.make('Seats')
        for i, c in enumerate(g('talk')): inst(c, (-3.4 + i * 1.0 + (i // 2) * 2.8, 5.6, 0), pi + (.7 if i % 2 else -.7))
        for i, c in enumerate(g('idle')): inst(c, (-2.6 + i * 1.7, 7.2, 0), pi + .5 * (i % 3 - 1))
        cam((0, 0, 1.55), (0, 5, .95), 28)
    if shot == 'kids':
        for i, c in enumerate(g('kid')): walker(c, -.8 + i * 1.3, 3.4, pi + .5 - i * .9, frames[0])
        for i, c in enumerate(g('robe')): walker(c, 1.3 + i * 1.2, 4.2, pi if i else .2, frames[0])
        cam((0, 0, 1.4), (.6, 4, .85), 30)
    if shot in ('pair', 'pairclose'):
        c = P['pair_view']; inst(c, (0, 0, 0)); ry, rz = c['rail_y'], c['rail_z']; m = Mesh(); st = material('Rail', lambda t: t.pbr((.75, .7, .62), .25, 1)); gl = glass('RailGlass')
        m.tube([(-4, ry, rz - .03), (4, ry, rz - .03)], .03, st, 16); m.box((0, ry, .52), (8, .012, .84), gl); [m.tube([(x, ry, 0), (x, ry, rz - .03)], .014, st) for x in np.arange(-4, 4.1, 1.6)]; m.make('Railing')
        if shot == 'pair': cam((.5, -5, 1.62), (.25, 0, 1.0), 30, 5, 2.8)
        else: cam((.9, -2.2, 1.55), (0, 0, 1.1), 35, 2.4, 4)
    shoot(s, shot, frames)
a = sys.argv[sys.argv.index('--') + 1:] or ['crowd']; [main(q, [int(x) for x in a[1:] if x != 'film'] or [0]) for q in a[0].split(',')]
