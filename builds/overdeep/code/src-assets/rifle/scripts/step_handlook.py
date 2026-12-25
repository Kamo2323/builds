import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *; import view, hand, hand_pose
T = hand.T; a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=T+'rifle_geo.blend'); bpy.ops.preferences.addon_enable(module='cycles')
D = bpy.data.objects; bvh = hand.gun_bvh([D['rifle_body'], D['trigger']])
cam = view.setup(spp=32); view.simple_mats()
for s, c in (('L', (.30, .12, .06)), ('R', (.12, .16, .25))):
    d = hand_pose.posed(s, bvh, fresh='fresh' in a); o = hand_pose.to_obj(d, 'h'+s); m = mat('h'+s); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .5; o.data.materials.append(m)
    print(s, {k: [round(float(x)) for x in v] for k, v in d['P'].items() if k != 'wrist'}, 'wrist', (d['joints']['fore']*1000).round())
    e = d['joints']['fore']; ax = nrm = None
    dirn = (d['M'][:3, :3]@d['G']['fore'][:3, :3])@hand.V(0, 0, 1); f = xf(cyl((0, 0, 0), (0, 0, 1), .036, .5, 'h'+s, 24, .002), M=Matrix.Translation(e+dirn*.04)@Vector((0, 0, 1)).rotation_difference(Vector(dirn)).to_matrix().to_4x4())
S = dict(hip=dict(M=view.cam_from_pose(**view.HIP), res=(1280, 720)), L1=dict(eye=(-.32, .10, .16), at=(-.0, .25, .05), fov=40, res=(900, 700)), L2=dict(eye=(.35, .30, .14), at=(0, .25, .05), fov=40, res=(900, 700)), L3=dict(eye=(-.1, .27, -.4), at=(0, .25, .05), fov=36, res=(900, 700)),
         R1=dict(eye=(-.33, -.05, .06), at=(0, .01, .0), fov=36, res=(900, 700)), R2=dict(eye=(.34, .0, .04), at=(0, .01, .0), fov=36, res=(900, 700)), R3=dict(eye=(.0, .4, -.02), at=(0, .01, .0), fov=32, res=(900, 700)))
for s in [x for x in a if x != 'fresh']: view.shoot(cam, T+'out/p_%s.png' % s, **S[s])
