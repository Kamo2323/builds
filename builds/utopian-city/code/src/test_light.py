"""Compare the film's light with Blender's physical sky: how bright is a white card in the sun, in the shade, and lying flat? tools/bl.sh src/test_light.py"""
from core import *
import look
from card import take_lock, drop_lock
s = fresh(); az, el = L.SUN_AZ, L.SUN_EL; h = lambda a, e: V((sin(radians(a)) * cos(radians(e)), cos(radians(a)) * cos(radians(e)), sin(radians(e))))
CARDS = dict(to_sun=h(az, 0), side=h(az + 90, 0), shade=h(az + 180, 0), flat=V((0, 0, 1)))
mt = D.materials.new('card'); mt.use_nodes = True; mt.node_tree.nodes.clear(); t = T(mt.node_tree); link(t.t, t.node('BsdfDiffuse', Color=(.8, .8, .8)), t.n('OutputMaterial').inputs[0])
gr = D.materials.new('gr'); gr.use_nodes = True; gr.node_tree.nodes.clear(); t = T(gr.node_tree); link(t.t, t.node('BsdfDiffuse', Color=(.18, .17, .15)), t.n('OutputMaterial').inputs[0])
def quad(c, n, r, m):
    n = n.normalized(); u = n.cross(V((0, 0, 1))) if abs(n.z) < .9 else V((1, 0, 0)); u.normalize(); v = n.cross(u); me = D.meshes.new('q'); me.from_pydata([tuple(c + u * a * r + v * b * r) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); me.materials.append(m); return put('q', me)
quad(V((0, 0, 0)), V((0, 0, 1)), 4000, gr); cam = put('C', D.cameras.new('C')); s.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1; cam.data.clip_start = .01; P = {}
for i, (k, n) in enumerate(CARDS.items()): c = V((i * 60, 0, 12)); quad(c, n, 2, mt); P[k] = (c, n)
look.settings(s, 32, 256, False); s.render.resolution_y = 32; s.cycles.use_denoising = False; s.cycles.use_adaptive_sampling = False; take_lock()
def measure(tag):
    o = {}
    for k, (c, n) in P.items():
        cam.location = c + n * 3; cam.rotation_euler = n.to_track_quat('Z', 'Y').to_euler(); s.render.filepath = str(WORK / 'v' / f'card_{k}.exr'); bpy.ops.render.render(write_still=True); im = D.images.load(s.render.filepath); px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3].mean(0); D.images.remove(im); o[k] = px
    l = {k: float(v @ (.2126, .7152, .0722)) for k, v in o.items()}; print('INFO', tag, 'sun/shade', round(l['to_sun'] / l['shade'], 2), 'sun/side', round(l['to_sun'] / l['side'], 2), 'sun/flat', round(l['to_sun'] / l['flat'], 2), '|', {k: tuple((v / l['to_sun']).round(3)) for k, v in o.items()}, 'level', round(l['to_sun'], 3), flush=True)
look.world(s); look.sun(); [D.objects.remove(o) for o in list(D.objects) if o.name.startswith('cloud_shadow')]; measure('film')
[D.objects.remove(o) for o in list(D.objects) if o.name.startswith('Sun')]; w = D.worlds.new('Phys'); s.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); t = T(w.node_tree); n = t.n('TexSky', sky_type='MULTIPLE_SCATTERING'); n.sun_elevation = radians(el); n.sun_rotation = radians(az); n.sun_disc = True; n.sun_intensity = 1.0
b = t.node('Background', Color=S(t.t, n.outputs[0]), Strength=1.0); link(t.t, b, t.n('OutputWorld').inputs[0]); measure('physical'); drop_lock()
