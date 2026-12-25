import sys
"""World, moon, camera, render settings, and the light rig that every place uses."""
from core import *
import mats
from mats import Tree, S
MAPK = [float(x) for x in next((a[5:] for a in sys.argv if a.startswith('mapk=')), '5.5,5,.5,.6').split(',')]      # map from above: strength of streets, windows, strings of light, and the moon
def world(s):
    """The camera sees a night sky with stars and an aurora. Metal sees a dark photo studio with soft boxes (CC0 HDRI)."""
    w = D.worlds.new('Night'); s.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); t = Tree(w.node_tree); g = t.n('TexCoord'); d = S(t.nt, g.outputs['Generated']); x, y, z = t.xyz(d)
    e = t.n('TexEnvironment'); e.image = D.images.load(str(ASSETS / 'hdri' / 'studio_small_09.hdr')); m = t.n('Mapping'); m.inputs['Rotation'].default_value = (0, 0, rad(40)); t.links.new(d.k, m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0]); hd = S(t.nt, e.outputs[0]); hd = t.mix(.35, hd, (.10, .16, .30)); hd = t.mix(S(t.nt, t.n('LightPath').outputs['Is Diffuse Ray']), hd, (.035, .115, .34))      # snow and wood get blue night air, metal keeps the studio
    sky = t.mix(z.step(-.05, .55), (.013, .030, .062), (.0025, .006, .022)); hh = (x * x + y * y)._m('SQRT') + 1e-4; cx, cy, el = x / hh, y / hh, z / hh
    # aurora: three thin folded curtains with a sharp foot, fine vertical rays and a coloured top. They drift in a circle, so the film loops, and every place has its own colours
    val = lambda n: (lambda q: (setattr(q, 'name', n), S(t.nt, q.outputs[0]))[1])(t.n('Value')); rgb = lambda n: (lambda q: (setattr(q, 'name', n), S(t.nt, q.outputs[0]))[1])(t.n('RGB')); ax, ay, gain, lo, up = val('AuX'), val('AuY'), val('AuGain'), rgb('AuLow'), rgb('AuTop')
    for k, (seed, amp, base, thick, fold) in enumerate(((0., .50, .02, .050, .34), (5.3, .34, .11, .036, .26), (9.7, .22, .19, .028, .20))):
        w1 = 1 - .55 * k; c = lambda q, zz=0., m=1.: t.vec(cx * q + seed + ax * (.55 * m * w1), cy * q + ay * (.55 * m * w1), zz + seed); u = el - (t.noise(c(2.4), 1., 3, .5, .5) * fold - fold * .32 + base); foot = u.step(-.005, .012) * ((u * (-1 / thick))._m('EXPONENT') * .8 + (u * (-1 / (thick * 3.6)))._m('EXPONENT') * .30); ray = t.noise(c(46., el * .9, 6.), 1., 2, .6).step(.28, .74) * .8 + .2
        sky = t.nt_add(sky, t.mix(u.step(.01, .17 + .03 * k), lo, up), foot * ray * t.noise(c(1.6, 3.), 1., 2).step(.40, .62) * gain * amp)
    st = t.voro(d, 160.); r = t.noise(d, 21., 1); star = (1 - st.step(.0, .055)) * r.step(.5, .62); sky = t.mix(star, sky, (1.1, 1.05, .95)); cam = S(t.nt, t.n('LightPath').outputs['Is Camera Ray']); b1 = t.n('Background'); b2 = t.n('Background'); t.links.new(hd.k, b1.inputs[0]); b1.inputs[1].default_value = .30; t.links.new(sky.k, b2.inputs[0]); mx = t.n('MixShader'); t.links.new(cam.k, mx.inputs[0]); t.links.new(b1.outputs[0], mx.inputs[1]); t.links.new(b2.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], t.n('OutputWorld').inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 512
    fr = np.arange(0, NF + 6, 6); a = 2 * pi * 3 * fr / NF; nt = w.node_tree; curves(nt, 'nodes["AuX"].outputs[0].default_value', fr, np.sin(a)); curves(nt, 'nodes["AuY"].outputs[0].default_value', fr, np.cos(a))
    # frame, strength, colour at the foot, colour at the top
    M = [(0, 1.0, (.012, .62, .30), (.16, .16, .70)), (225, 1.0, (.012, .62, .30), (.16, .16, .70)), (262, 1.1, (.02, .56, .70), (.10, .22, .95)), (410, 1.1, (.02, .56, .70), (.10, .22, .95)), (455, .75, (.05, .50, .34), (.42, .08, .55)), (580, .75, (.05, .50, .34), (.42, .08, .55)), (625, 1.25, (.02, .60, .42), (.52, .07, .72)), (735, 1.25, (.02, .60, .42), (.52, .07, .72)), (770, 1.35, (.10, .34, .62), (.55, .10, .90)), (L.SWAP - 1, 1.35, (.10, .34, .62), (.55, .10, .90)), (L.SWAP, 1.0, (.012, .62, .30), (.16, .16, .70)), (NF, 1.0, (.012, .62, .30), (.16, .16, .70))]
    f_ = [m[0] for m in M]; curves(nt, 'nodes["AuGain"].outputs[0].default_value', f_, [m[1] for m in M]); curves(nt, 'nodes["AuLow"].outputs[0].default_value', f_, [(*m[2], 1.) for m in M]); curves(nt, 'nodes["AuTop"].outputs[0].default_value', f_, [(*m[3], 1.) for m in M])
def moon():
    use('look'); l = D.lights.new('Moon', 'SUN'); l.energy = .85; l.color = (.22, .46, 1.); l.angle = rad(9); o = put('Moon', l); curves(l, 'energy', [0, 900, 940, L.SWAP - 1, L.SWAP], [.85, .85, MAPK[3], MAPK[3], .85]); o.rotation_euler = (V((0, 0, 0)) - V((14, 26, 26))).to_track_quat('-Z', 'Y').to_euler()
def rig(c, r, az=-60, warm=1., cool=1., top=1., h=None):
    """Light for a place at c with radius r, seen by a camera at compass angle az (degrees, 0 = +x): a warm key strip from the left, a cool rim from behind on the right, a soft box above. warm, cool, top scale the power."""
    c = V(c); h = h or r; k = r * r; p = lambda a, d, z: c + V((cos(rad(az + a)) * d * r, sin(rad(az + a)) * d * r, z)); g = c + V((0, 0, h * .35))
    return only([area(p(-62, 1.7, h * 1.35), g, r * .5, r * 1.7, 26 * k * warm, (1., .70, .40), 'Key'), area(p(142, 1.8, h * 1.1), g, r * .4, r * 1.9, 24 * k * cool, (.40, .62, 1.), 'Rim'), area(p(205, 1.8, h * .7), g, r * .35, r * 1.4, 11 * k * warm, (1., .50, .20), 'Kick'), area(c + V((0, 0, h * 2.3)), c, r * 1.1, r * 1.1, 13 * k * top, (.86, .90, 1.), 'Top')], 'land', block=True)      # the land is lit by moon, windows and lamps only
def night(parts):
    """Studio lights of a place never reach the land around it, only lights named Spill, Pool or Under do. No place lights the medallion and the plaque, those have their own lights, so nothing jumps at L.SWAP. film.py calls this after building."""
    def shut(o, names):
        names = [n for n in names if D.collections.get(n)]; c = o.light_linking.receiver_collection
        if not names: return
        if not c: only([o], *names, block=True); return
        for n in names:
            if not any(q.name == n for q in c.children): c.children.link(D.collections[n]); c.collection_children[len(c.collection_children) - 1].light_linking.link_state = 'EXCLUDE'
    for p in parts:
        for o in (D.collections[p].objects if p not in ('land', 'finale') else ()):
            if o.type == 'LIGHT': shut(o, ['finale'] + (['shop'] if p == 'train' else []) + (['land'] if o.data.type == 'AREA' and not any(k in o.name for k in ('Spill', 'Pool', 'Under')) else []))
    for o in (D.collections['train'].objects if 'train' in parts else ()):      # the lamps that travel with the train wake up when it is about to leave, before that they lit snow in front of the workshop
        if o.type == 'LIGHT' and o.data.type == 'AREA' and not o.data.animation_data: e = o.data.energy; curves(o.data, 'energy', [0, 545, 575], [e * .06, e * .06, e])
    gk, rk, ek = MAPK[:3]
    for n, k in (('ground', gk), ('room', rk), ('eave0', ek), ('eave1', ek * .86), ('eave2', ek * .72), ('eave3', ek * .86)):
        m = D.materials.get(n)
        if m and m.node_tree.nodes.get('Streets'): fr = [0, 895, 935, L.SWAP - 1, L.SWAP]; curves(m.node_tree, 'nodes["Streets"].outputs[0].default_value', fr, [1., 1., k, k, 1.])      # streets and strings of light glow stronger when the camera climbs over the map
def camera(s):
    o = put('Cam', D.cameras.new('Cam')); c = o.data; s.camera = o; c.clip_start = .05; c.clip_end = 500; c.dof.use_dof = True; c.dof.aperture_blades = 9; c.dof.aperture_rotation = .3; A = L.camera(2); fr = np.arange(len(A)) / 2; P = []; Q = []; q0 = None
    for a in A:
        e, g = V(a[:3]), V(a[3:6]); q = (g - e).to_track_quat('-Z', 'Y')
        if q0 and q0.dot(q) < 0: q.negate()
        q0 = q; P.append(e); Q.append(q)
    # looking straight down the up vector flips, so the finale and the lake keep a tiny tilt toward +y (north is up)
    o.rotation_mode = 'QUATERNION'; curves(o, 'location', fr, P); curves(o, 'rotation_quaternion', fr, Q); curves(c, 'lens', fr, A[:, 6:7]); curves(c, 'dof.aperture_fstop', fr, A[:, 7:8]); curves(c, 'dof.focus_distance', fr, A[:, 8:9]); return o
def haze():
    g = mats.air(); fr = np.arange(0, NF); F = np.array([L.fog(f) for f in fr])
    for i, n in enumerate(('Start', 'Depth')): curves(g, f'nodes["{n}"].outputs[0].default_value', fr, F[:, i])
def settings(s, w=1920, spp=128, blur=True, thr=.02):
    s.render.engine = 'CYCLES'; c = s.cycles; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.refresh_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    c.device = 'GPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.adaptive_min_samples = min(16, spp); c.max_bounces = 8; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.transmission_bounces = 6; c.transparent_max_bounces = 12; c.volume_bounces = 0; c.sample_clamp_indirect = 5; c.sample_clamp_direct = 40; c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = .3; c.use_light_tree = True
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; s.render.use_persistent_data = True; c.texture_limit_render = '2048'
    if os.environ.get('NOGPU'): c.device = 'CPU'; c.denoising_use_gpu = False; c.denoising_prefilter = 'FAST'
    s.render.use_motion_blur = blur; s.render.motion_blur_shutter = .5; s.render.resolution_x = w; s.render.resolution_y = w * 9 // 16; s.render.resolution_percentage = 100; s.render.fps = FPS; s.frame_start = 0; s.frame_end = NF - 1; s.view_settings.view_transform = 'Raw'; i = s.render.image_settings; i.file_format = 'OPEN_EXR'; i.color_depth = '16'; i.exr_codec = 'DWAA'; i.color_mode = 'RGB'
def grey(s, w=640):
    """Quick viewport look for timing checks: material colours, soft shadows of cavities."""
    s.render.engine = 'BLENDER_WORKBENCH'; d = s.display; d.shading.light = 'STUDIO'; d.shading.color_type = 'MATERIAL'; d.shading.show_cavity = True; d.shading.cavity_type = 'BOTH'; d.shading.show_shadows = False; d.shading.show_object_outline = False; d.render_aa = '5'; d.shading.background_type = 'WORLD' if hasattr(d.shading, 'background_type') else 'THEME'
    s.render.use_motion_blur = False; s.render.resolution_x = w; s.render.resolution_y = w * 9 // 16; s.render.resolution_percentage = 100; s.view_settings.view_transform = 'Standard'; i = s.render.image_settings; i.file_format = 'JPEG'; i.quality = 90; s.world.color = (.02, .035, .07)
    tint = dict(bgold=(.95, .62, .22), bbrass=(.75, .5, .2), bcopper=(.8, .4, .2), bsteel=(.55, .6, .66), bblue=(.1, .18, .5), field=(.03, .07, .24), bruby=(.7, .03, .05), bemer=(.03, .45, .18), bteal=(.02, .33, .4), blamp=(1., .7, .3), bglass=(.62, .02, .05), bback=(.3, .01, .03), gold=(.95, .62, .22), brass=(.75, .5, .2), copper=(.8, .4, .2), steel=(.55, .6, .66), silver=(.85, .88, .92), bluesteel=(.1, .18, .5), iron=(.12, .13, .16), ruby=(.7, .03, .05), emerald=(.03, .45, .18), teal=(.02, .33, .4), navy=(.04, .1, .32), ivory=(.9, .84, .7), iceblue=(.5, .78, .95), gemruby=(.9, .05, .08), gememerald=(.05, .75, .3), gemice=(.7, .9, 1), glass=(.8, .9, 1), frost=(.7, .88, 1), snow=(.86, .9, 1), walnut=(.2, .1, .05), warm=(1, .7, .3), candle=(1, .8, .4), win=(1, .7, .25), roadglow=(1, .72, .25), white=(1, 1, .9), house0=(.6, .1, .06), house1=(.8, .62, .38), house2=(.1, .26, .34), house3=(.86, .8, .7), house4=(.14, .3, .16), house5=(.72, .34, .12), house6=(.2, .2, .42), house7=(.55, .3, .24))
    for m in D.materials: m.diffuse_color = (*next((c for n, c in tint.items() if m.name.startswith(n)), (.4, .42, .5)), 1)
