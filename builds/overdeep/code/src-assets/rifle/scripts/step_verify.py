"""Empty scene -> import app/public/assets/rifle.glb -> checks -> renders from the reloaded file.
args: any of proof hip aim glass left right side (proof = untouched file; the others clip the water to 60 percent and show the prongs idle)"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, view; from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')); OUT = ROOT+'/src-assets/rifle/renders/'; os.makedirs(OUT, exist_ok=True); a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles'); bpy.ops.import_scene.gltf(filepath=ROOT+'/app/public/assets/rifle.glb')
D = bpy.data.objects; ms = [o for o in D if o.type == 'MESH']; need = 'rifle_body glass water prongs charging_lever trigger optic_glass bottle arm_L arm_R muzzle eject sight_eye hand_L_target'.split()
nt = lambda o: sum(len(p.vertices)-2 for p in o.data.polygons)
print('MISSING NODES', [n for n in need if n not in D]); print('EXTRA', [o.name for o in D if o.name not in need]); print('TRIS', sum(nt(o) for o in ms), {o.name: nt(o) for o in ms})
print('MATERIALS', {o.name: [m.name for m in o.data.materials] for o in ms}); print('IMAGES', [(i.name, tuple(i.size)) for i in bpy.data.images if i.size[0]])
for o in D:
    if o.type == 'EMPTY': print('EMPTY', o.name, [round(v, 4) for v in o.matrix_world.translation])
for s in 'LR':
    o = D['arm_'+s]; c = o.matrix_world.translation; print('arm', s, 'origin', [round(v, 3) for v in c], 'farthest vertex from palm m', round(max((o.matrix_world@v.co-c).length for v in o.data.vertices), 3))
cam = view.setup(spp=96)
def frac(M, names, w=1600, h=900):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = w, h; cam.data.angle_y = math.radians(55); cam.matrix_world = M; bpy.context.view_layer.update(); xs, ys = [], []
    for n in names:
        o = D[n]
        for v in list(o.data.vertices)[::7]:
            p = world_to_camera_view(sc, cam, o.matrix_world@v.co)
            if p.z > .01 and 0 <= p.x <= 1 and 0 <= p.y <= 1: xs.append(p.x); ys.append(1-p.y)
    return [round(q, 3) for q in (min(xs), max(xs), min(ys), max(ys))]
hipM = view.cam_from_pose(**view.HIP); aimM = Matrix.Translation(D['sight_eye'].matrix_world.translation)@Matrix.Rotation(math.radians(90), 4, 'X')
gun = ['rifle_body', 'prongs', 'bottle', 'glass']; print('HIP on screen x0 x1 y0 y1: gun', frac(hipM, gun), 'glass', frac(hipM, ['glass']), 'with arms', frac(hipM, gun+['arm_L', 'arm_R']))
S = dict(proof=dict(M=hipM, res=(1600, 900)), hip=dict(M=hipM, res=(1920, 1080)), aim=dict(M=aimM, res=(1920, 1080)), glass=dict(eye=(-.17, -.13, .20), at=(-.03, .06, .085), fov=34, res=(1400, 1000)), left=dict(eye=(-.32, .10, .16), at=(-.04, .25, .04), fov=26, res=(1400, 1000)),
         right=dict(eye=(-.31, -.13, .10), at=(0, -.01, .005), fov=28, res=(1400, 1000)), arm=dict(eye=(-.20, -.02, .22), at=(-.115, .16, .0), fov=36, res=(1400, 1000)), rear=dict(eye=(-.13, -.26, .19), at=(-.01, -.03, .070), fov=36, res=(1400, 1000)), front=dict(eye=(-.30, .56, .20), at=(-.0, .36, .065), fov=30, res=(1400, 1000)), offside=dict(eye=(.45, -.1, .25), at=(0, .08, .04), fov=36, res=(1400, 1000)))
name = dict(proof='reload_hip', hip='hip', aim='aim', glass='closeup_glass', left='closeup_left_hand', right='closeup_right_hand')
if 'proof' in a: view.shoot(cam, OUT+'reload_hip.png', **S['proof'])
w = D['water']; c = w.matrix_world.translation
for v in w.data.vertices:      # what the game shader will do: keep the part of the water above the level
    p = w.matrix_world@v.co; p.z = max(p.z, c.z-.0032); v.co = w.matrix_world.inverted()@p
for s in a:
    if s in S and s != 'proof': view.shoot(cam, (OUT+name[s] if s in name else ROOT+'/temp/rifle/out/v_'+s)+'.png', **S[s])
