"""Look tests for vehicles.blend. Run: tools/bl.sh src/test_vehicles.py [lib=veh_wip] [s=48] [check] shot shot ...  Images go to work/veh/."""
from core import *
import time
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; opt = dict(x.split('=') for x in a if '=' in x); names = [x for x in a if '=' not in x]; LIB = opt.get('lib', 'vehicles'); OUT = WORK / 'veh'; OUT.mkdir(exist_ok=True)
sc = fresh(); sc.render.engine = 'CYCLES'; cy = sc.cycles; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
cy.device = 'GPU'; cy.samples = int(opt.get('s', 48)); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 8; cy.transparent_max_bounces = 24; cy.glossy_bounces = 4; cy.diffuse_bounces = 3; cy.sample_clamp_indirect = 6; cy.caustics_reflective = False
sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(opt.get('ev', 0)); sc.render.use_motion_blur = 'mb' in opt; sc.render.motion_blur_shutter = .5; sc.frame_set(int(opt.get('f', 0)))
w = D.worlds.new('sky'); sc.world = w; w.use_nodes = True; t = T(w.node_tree); w.node_tree.nodes.clear(); d = t.node('TexCoord', out='Generated'); x, y, z = d.xyz(); s = d.dot(L.SUN).max(0)
c = t.mix(z.max(0) ** .55, (.50, .66, .86), (.075, .21, .56)); c = t.mix(((s ** 6) * .7 + (s ** 60) * .6).min(1), c, (1.7, 1.12, .62)); cl = t.noise(t.vec(x / (z + .12), y / (z + .12) * 1.8, 0), 1.4, 6, .55).step(.52, .78) * z.step(.02, .2); c = t.mix(cl * .75, c, (1.05, .98, .90))
sky = t.noise(t.vec(t.node('CombineXYZ', X=x, Y=y, Z=0).norm().scale(5), 0, 0) if False else t.node('CombineXYZ', X=x, Y=y, Z=0).norm().scale(6), 1, 4, .7); hill = z < sky * .16; c = t.mix(hill, c, t.mix(.55, (.16, .20, .17), c)); o = t.n('OutputWorld'); b = t.node('Background', Color=c, Strength=1.0); link(t.t, b, o.inputs[0])
su = D.lights.new('sun', 'SUN'); su.energy = 5; su.angle = radians(1.0); su.color = (1, .84, .62); put('sun', su, rot=V(L.SUN).to_track_quat('Z', 'Y').to_euler())
m = Mesh(); white = material('T_beam', lambda t: t.pbr(t.mix(t.noise(t.pos(), .6, 5).step(.3, .7), (.72, .70, .66), (.66, .64, .60)), .45)); stone = material('T_ground', lambda t: (lambda q, n: t.pbr(t.mix(((q[0] / 1.2).frac() < .012).max((q[1] / .8).frac() < .018), t.mix(n, (.46, .41, .35), (.36, .32, .28)), (.10, .09, .08)), .4))(t.pos().xyz(), t.noise(t.pos(), .8, 5).step(.3, .7)))
def water(t):
    p = t.pos(); h = t.noise(p.vmul((1, .6, 1)), .9, 4, .5) * .5 + t.noise(p, 3.5, 3) * .12; return t.pbr((.012, .13, .15), .04, spec=.5, normal=t.bump(h, .16))
water = material('T_water', water)
class Shot:
    def __init__(s, cam, tgt, lens, ground, things, sun=0): s.cam, s.tgt, s.lens, s.ground, s.things, s.sun = cam, tgt, lens, ground, things, sun
R = 320.0
def track(n0, n1, off=0):      # units follow a gentle curve
    r = []
    for i in range(n0, n1): a = i * 17.0 / R; r.append(('train_head' if i == 0 else 'train_car', (R - R * cos(a), R * sin(a) * 1.0, 0), -a))
    return r
S1 = {
 'head': Shot((9.2, 13.2, 1.7), (.2, 2.6, 1.75), 32, 'beam', track(-2, 1)),
 'headsun': Shot((-8.2, 14.0, 3.2), (-.2, 2.8, 1.5), 32, 'beam', track(-2, 1)),
 'headlow': Shot((9.0, 10.0, -7.0), (0, 1.5, .8), 30, 'beam', track(-2, 1)),
 'nose': Shot((3.6, 13.2, 1.5), (0, 7.4, 1.0), 40, 'beam', track(0, 1)),
 'headside': Shot((12.6, 3.5, 1.5), (0, 1.0, 1.7), 30, 'beam', track(-2, 1)),
 'car': Shot((11.5, -5.5, 2.0), (0, 1.0, 1.75), 32, 'beam', [('train_car', (0, 0, 0), 0), ('train_car', (0, 17, 0), 0), ('train_car', (0, -17, 0), 0)]),
 'carclose': Shot((5.6, -1.5, 1.8), (0, 3.6, 1.8), 32, 'beam', [('train_car', (0, 0, 0), 0), ('train_car', (0, 17, 0), 0)]),
 'taxi': Shot((9.5, 9.0, 3.0), (0, .2, 1.0), 38, 'water', [('boat_taxi', (0, 0, 0), 0)]),
 'taxisun': Shot((-10, -7.5, 3.6), (0, 0, 1.0), 38, 'water', [('boat_taxi', (0, 0, 0), 0)]),
 'open': Shot((5.8, 5.2, 2.6), (0, 0, .5), 38, 'water', [('boat_open', (0, 0, 0), 0)]),
 'sail': Shot((20, 17, 3.2), (0, 0, 7.4), 28, 'water', [('boat_sail', (0, 0, 0), 0)]),
 'saillow': Shot((9.5, 7.0, 3.0), (0, 0, 1.2), 32, 'water', [('boat_sail', (0, 0, 0), 0)]),
 'fa': Shot((10.5, 11, 2.2), (0, -.2, .2), 52, 'none', [('flyer_a', (0, 0, 0), 0)]),
 'fclose': Shot((-5.5, 6.0, 3.2), (-1.6, 1.2, .1), 40, 'none', [('flyer_a', (0, 0, 0), 0)]),
 'podface': Shot((3.6, 4.2, 1.7), (-.2, .4, 1.35), 50, 'none', [('lift_pod', (0, 0, 0), 0)]),
 'fatop': Shot((-9, 8.5, 9.5), (0, -.2, .1), 46, 'none', [('flyer_a', (0, 0, 0), 0)]),
 'falow': Shot((8, -10, -7.0), (0, 0, .1), 40, 'none', [('flyer_a', (0, 0, 0), 0)]),
 'fb': Shot((15, 16, 2.5), (0, 0, .4), 42, 'none', [('flyer_b', (0, 0, 0), 0)]),
 'fbtop': Shot((-14, 12, 12), (0, 0, .2), 38, 'none', [('flyer_b', (0, 0, 0), 0)]),
 'pod': Shot((4.6, 5.0, 1.0), (0, 0, 1.35), 30, 'none', [('lift_pod', (0, 0, 0), 0)]),
 'podlow': Shot((-5.2, 4.2, -2.2), (0, 0, 1.2), 30, 'none', [('lift_pod', (0, 0, 0), 0)]),
 'robot': Shot((1.7, 2.3, 1.15), (0, 0, .52), 42, 'stone', [('robot', (0, 0, 0), 0)]),
 'robotside': Shot((-2.2, .1, .8), (0, .05, .52), 62, 'stone', [('robot', (0, 0, 0), 0)]),
 'robotback': Shot((-1.8, -2.0, 1.2), (0, 0, .5), 42, 'stone', [('robot', (0, 0, 0), 0)]),
}
want = sorted({n for k in names if k in S1 for n, *_ in S1[k].things} | ({x for x in opt.get('only', '').split('+') if x})); have = lib(LIB, *want) if want or 'check' in names else {}
if 'check' in names and not want: have = lib(LIB)
gr = {'beam': coll('beam'), 'water': coll('water'), 'stone': coll('stone'), 'none': coll('none')}
a_ = np.linspace(-.35, .35, 90); q = np.c_[R - R * np.cos(a_), R * np.sin(a_), a_ * 0]; m.sweep(q, [(-1.2, -.42), (-1.2, -.03), (-1.17, 0), (1.17, 0), (1.2, -.03), (1.2, -.42), (.7, -1.1), (-.7, -1.1)], white, smooth=False); beam = m.make('beam', gr['beam'])
m = Mesh(); m.box((0, 0, -.55), (2.4, 90, 1.1), white, bevel=.03); straight = m.make('straight', gr['beam'])
m = Mesh(); m.box((0, 0, -9), (4000, 4000, .1), water); m.make('sea', gr['beam']); m = Mesh(); m.box((0, 0, -.05), (4000, 4000, .1), water); sea = m.make('sea2', gr['water']); m = Mesh(); m.box((0, 0, -40), (6000, 6000, .1), water); m.make('sea3', gr['none']); m = Mesh(); m.box((0, 0, -.05), (300, 300, .1), stone); m.make('floor', gr['stone'])
cam = put('cam', D.cameras.new('cam')); sc.camera = cam; cam.data.clip_end = 9000
def outward(c):
    """Rays from outside: share of first hits that show the back of a face, per material."""
    vs, fs, mt = [], [], []; k = 0
    for o in c.objects:
        if o.type != 'MESH': continue
        me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); mw = np.array(o.matrix_basis); v = v @ mw[:3, :3].T + mw[:3, 3]; vs += [tuple(x) for x in v.tolist()]
        for p in me.polygons: fs.append([k + i for i in p.vertices]); mt.append(me.materials[p.material_index].name)
        k += len(v)
    b = BVHTree.FromPolygons(vs, fs); v = np.array(vs); lo, hi = v.min(0), v.max(0); r = random.Random(1); cen = (lo + hi) / 2; rad = np.linalg.norm(hi - lo); bad = {}; tot = {}
    for _ in range(12000):
        d = V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); tg = V([r.uniform(l, h) for l, h in zip(lo, hi)]); h, n, i, dist = b.ray_cast(tg + d * rad, -d)
        if h is None: continue
        g = mt[i]; tot[g] = tot.get(g, 0) + 1; bad[g] = bad.get(g, 0) + (n.dot(d) < 0)
    print('INFO normals', c.name, f'back-facing first hits {sum(bad.values())}/{sum(tot.values())}', {g[2:]: f'{bad[g]}/{tot[g]}' for g in bad if bad[g] > 3}, flush=True)
if 'check' in names:
    for n, c in sorted(have.items()):
        outward(c); rot = [o for o in c.objects if o.animation_data]
        if rot: 
            i = inst(c, (0, 0, 0)); res = []
            for f in (0, 1, 30):
                sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); res.append([np.array(x.matrix_world) for x in dg.object_instances if x.is_instance and x.object.name.startswith('rotor')])
            print('INFO rotors', n, len(rot), 'moved between frame 0 and 1:', bool(np.abs(np.array(res[0]) - np.array(res[1])).max() > .01), 'difference between frame 0 and 30:', float(np.abs(np.array(res[0]) - np.array(res[2])).max()), flush=True); D.objects.remove(i); sc.frame_set(0)
for k in names:
    if k not in S1: continue
    s = S1[k]; t0 = time.time(); ob = [inst(have[n], p, r) for n, p, r in s.things]
    for g, c in gr.items(): c.hide_render = g != s.ground
    straight.hide_render = not k.startswith('car'); beam.hide_render = k.startswith('car')
    cam.location = s.cam; cam.rotation_euler = (V(s.tgt) - V(s.cam)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = float(opt.get('lens', s.lens)); sc.render.filepath = str(OUT / f"{k}{'_blur' if 'mb' in opt else ''}.png"); bpy.ops.render.render(write_still=True); print(f'RENDER {k} {time.time() - t0:.1f}s', flush=True)
    for o in ob: D.objects.remove(o)
