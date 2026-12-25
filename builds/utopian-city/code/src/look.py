"""Sky, sun, camera and render settings. Used by every render."""
from core import *
import os
knob = lambda name, value: tuple(float(q) for q in os.environ.get(name, value).split(','))      # settings that a test can change from outside
SKY, SKY_LOW = ASSETS / 'hdri' / 'light_sky.exr', 2.7                # the picture goes on this many degrees below the horizon (src/sky.py)
SHADE, SHADE_SIZE, SHADE_Y = ASSETS / 'light_shade.png', 16000, 1500      # the map covers this many metres, its middle lies this far north of the tower (src/clouds.py)
FILL, (GLITTER,), (POWER,) = knob('FILL', '.42,.56,.82'), knob('GLITTER', '9'), knob('PW', '15')      # colour of the light from the sky, strength of the sun in water and glass, strength of the sun
def world(s):
    """The sky picture, turned so that its sun stands where ours does. Camera and mirrors see it as it is. The camera also sees the disc of the sun, water and glass a wider and weaker one, which gives sparkle without noise. The light that it throws on things is weaker and bluer, which leaves the sun as the clear main light."""
    w = D.worlds.new('Sky'); s.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); t = T(w.node_tree); d = t.node('TexCoord', out='Generated').norm(); x, y, z = d.xyz(); s0 = d.dot(L.SUN).max(0)
    u = (x._m('ARCTAN2', y) * (180 / pi) - L.SUN_AZ) / 360 + .5; v = 1 - (.5 - z._m('ARCSINE') / pi) / ((90 + SKY_LOW) / 180); e = t.n('TexImage', extension='EXTEND', interpolation='Cubic'); e.image = image(SKY, True); link(t.t, t.vec(u._m('FRACT'), v, 0), e.inputs[0]); c = S(t.t, e.outputs[0])
    p = t.n('LightPath').outputs; cam, gl = S(t.t, p['Is Camera Ray']), S(t.t, p['Is Glossy Ray']); c = t.mix(cam.max(gl).max(S(t.t, p['Is Transmission Ray'])), c.vmul(FILL), c); g = t.val(GLITTER); g.k.node.name = 'Glitter'
    sun_ = ((s0 > cos(radians(.42))) * 60 + (s0 ** 2600) * 5) * cam + (s0 ** 500) * g * gl; b = t.node('Background', Color=c.vadd(t.vec(1, .86, .62).scale(sun_)), Strength=1.0); link(t.t, b, t.n('OutputWorld').inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024
FADE = 14      # frames before and after KEY_CUT in which one sun goes down while the other comes up, so nobody sees the light change
def sun(power=POWER):
    """Three lamps. Until the camera is deep inside the tower, Sun1 lights the ring and the traffic and Sun2 everything else. Then Sun0 slowly takes over and lights everything."""
    own = [D.collections[n] for n in ('city', 'canal', 'joint', 'prom', 'start') if n in D.collections]; sheets = []; lamps = []; f0, f1 = L.KEY_CUT - FADE, L.KEY_CUT + FADE
    for i, key in enumerate((L.KEY, L.KEY2, L.KEY3)):
        l = D.lights.new(f'Sun{i}', 'SUN'); l.angle = radians(.6); l.color = (1, .835, .645); o = put(f'Sun{i}', l); o.rotation_euler = V(key).to_track_quat('Z', 'Y').to_euler(); lamps.append(o); hide = [(o, f1 if i else f0)]
        for f, e in ((f0, bool(i)), (f1, not i)): l.energy = power * e; l.keyframe_insert('energy', frame=f)
        if i != 1: sheets.append(cloud_shadows(key, i)); hide.append((sheets[-1], f0 if i else f1))      # no cloud sheets while both suns shine, or each would shade the light of the other
        for q, f_ in hide:
            for f, off in ((0, i == 0), (f_, i > 0)): q.hide_render = off; q.keyframe_insert('hide_render', frame=f)
    for i, st in ((1, 'EXCLUDE'), (2, 'INCLUDE')):
        r = D.collections.new(f'LitBySun{i}'); lamps[i].light_linking.receiver_collection = r
        for c in own: r.children.link(c)
        for q in r.collection_children: q.light_linking.link_state = st
    b = D.collections.new('ShadeSun1'); lamps[1].light_linking.blocker_collection = b; b.objects.link(sheets[1]); b.collection_objects[0].light_linking.link_state = 'EXCLUDE'      # the cloud sheet belongs to the sun of the city
def cloud_shadows(key, i):
    """Shade of the drifting clouds on the city: a map of the ground (src/clouds.py) on a wide bowl that only shadow rays can see. It starts below the big ring, so the ring stays in the sun, and rises toward the mountains."""
    def b(t):
        P = t.pos(); g = P.vsub(t.vec(*(float(q / key[2]) for q in key)).scale(P.xyz()[2])).xyz(); T_ = t.time(); e = t.n('TexImage', extension='MIRROR'); e.image = image(SHADE, True); link(t.t, t.vec((g[0] + T_ * 7) / SHADE_SIZE + .5, (g[1] - SHADE_Y + T_ * 4) / SHADE_SIZE + .5, 0), e.inputs[0])
        return t.node('BsdfTransparent', Color=t.mix(S(t.t, e.outputs[0]).xyz()[0 if i else 1], (.13, .15, .18), (1, 1, 1)))
    m = Mesh(); m.revolve([(0, 330), (700, 330), (9500, 2790)], material(f'CloudShadow{i}', b, fog=False), n=64); o = m.make(f'cloud_shadow{i}', None)
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False; return o
def camera(s, sub=2):
    """Keys at half frames so motion blur follows the real curve."""
    o = put('Cam', D.cameras.new('Cam')); c = o.data; s.camera = o; c.clip_start = .08; c.clip_end = 30000; c.dof.use_dof = True; c.dof.aperture_blades = 0; c.dof.aperture_ratio = 1.35
    C = np.load(WORK / 'cam.npy'); o.rotation_mode = 'QUATERNION'; q0 = None; n = L.NF * sub; fr = np.arange(n) / sub; loc = []; rot = []; k = (np.arange(n) * 4 // sub)
    for i in k:
        x, y, z, yaw, pit, roll, *_ = C[i]; q = (Matrix.Rotation(-radians(yaw), 4, 'Z') @ Matrix.Rotation(radians(90 + pit), 4, 'X') @ Matrix.Rotation(-radians(roll), 4, 'Z')).to_quaternion()
        if q0 and q0.dot(q) < 0: q.negate()
        q0 = q; loc.append((x, y, z)); rot.append(tuple(q))
    curves(o, 'location', fr, np.array(loc)); curves(o, 'rotation_quaternion', fr, np.array(rot))
    curves(c, 'lens', fr, C[k, 6:7]); curves(c, 'dof.focus_distance', fr, C[k, 7:8]); curves(c, 'dof.aperture_fstop', fr, C[k, 8:9]); return o
def curves(o, path, fr, A, interp='LINEAR'):
    """Write animation curves straight from arrays."""
    ad = o.animation_data or o.animation_data_create()
    if not ad.action:
        ad.action = D.actions.new(o.name + 'A'); sl = ad.action.slots.new(o.id_type, o.name); ad.action_slot = sl; st = ad.action.layers.new('L').strips.new(type='KEYFRAME'); st.channelbag(sl, ensure=True)
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    for j in range(A.shape[1]):
        idx = j if A.shape[1] > 1 else 0; fc = bag.fcurves.new(path, index=idx); fc.keyframe_points.add(len(fr)); fc.keyframe_points.foreach_set('co', np.stack([fr, A[:, j]], 1).astype(np.float32).ravel())
        fc.keyframe_points.foreach_set('interpolation', np.full(len(fr), 1 if interp == 'LINEAR' else 2, np.int32) if False else np.ones(len(fr), np.int32)); fc.update()
def soft_shutter(s):
    """The shutter opens and closes slowly, so a bright line blurs into a soft streak. With Blender's square default it becomes a bar with hard ends."""
    c = s.render.motion_blur_shutter_curve; k = c.curves[0]
    while len(k.points) > 2: k.points.remove(k.points[1])
    k.points[0].location = (0, 0); k.points[-1].location = (1, 0)
    for x in range(1, 10): k.points.new(x / 10, float(np.exp(-((x / 10 - .5) / .17)**2 / 2)))
    c.update()
def settings(s, w=1920, samples=48, blur=True, thr=.03):
    s.render.engine = 'CYCLES'; c = s.cycles; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.refresh_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    c.device = 'GPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.adaptive_min_samples = min(12, samples); c.max_bounces = 6; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 24; c.volume_bounces = int(os.environ.get('VB', '0'))
    c.sample_clamp_indirect = 8; c.sample_clamp_direct = 30; c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = .2; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
    c.use_auto_tile = False; c.debug_use_spatial_splits = False; s.render.use_persistent_data = True; c.texture_limit_render = '4096' if w < 1000 else 'OFF'
    s.render.use_motion_blur = blur; s.render.motion_blur_shutter = .18; soft_shutter(s); K = np.array([(0, .18), (900, .18)]); curves(s, 'render.motion_blur_shutter', K[:, 0], K[:, 1:])      # a short exposure keeps the city sharp. Long blur makes it look like a model
    s.render.resolution_x = w; s.render.resolution_y = w * 9 // 16; s.render.resolution_percentage = 100; s.render.film_transparent = False; c.film_exposure = 1; s.view_settings.view_transform = 'Raw'
    i = s.render.image_settings; i.file_format = 'OPEN_EXR'; i.color_depth = '16'; i.exr_codec = 'DWAA'; i.color_mode = 'RGB'
