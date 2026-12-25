import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *; import view, hand, hand_pose, glove
T = hand.T; a = sys.argv[sys.argv.index('--')+1:]; t = time.time()
bpy.ops.wm.open_mainfile(filepath=T+'rifle_geo.blend'); bpy.ops.preferences.addon_enable(module='cycles')
cam = view.setup(spp=40); view.simple_mats()
for s in 'LR':
    d = hand_pose.posed(s); H = glove.build_hand(d, s); o = glove.mesh_obj('glove_'+s, H['hi'], H['F'], H['attr'])
    pl = glove.plates(H, s)
    for q in pl: finish(q, 60, weighted=False); xf(q, M=Matrix.Scale(.001, 4))
    A = glove.Fore(d, H, s, view.cam_from_pose(**view.HIP).translation); sl = np.load(T+'sleeve.npz'); parts, so = glove.forearm(A, sl)
    for q in parts: finish(q, 60, weighted=not q.name.startswith('bracer'))
    fa = join(parts); xf(fa, M=Matrix.Scale(.001, 4)); xf(so, M=Matrix.Scale(.001, 4)); print('fore', tris(fa), 'cam angle', round(math.degrees(A.cam)), 'thumb', round(math.degrees(A.thumb)))
    print(s, len(H['hi']), 'plates', len(pl), sum(tris(q) for q in pl), round(time.time()-t, 1))
m = mat('glove'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .62
def at(n): x = nt.nodes.new('ShaderNodeAttribute'); x.attribute_name = n; return x.outputs['Fac']
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.075, .115, .135, 1); mx.inputs[7].default_value = (.030, .031, .036, 1); nt.links.new(at('leather'), mx.inputs[0])
mx2 = nt.nodes.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.inputs[7].default_value = (.018, .02, .023, 1); nt.links.new(at('ribs'), mx2.inputs[0]); nt.links.new(mx.outputs[2], mx2.inputs[6]); 
st = nt.nodes.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(at('st_s'), ab.inputs[0]); nt.links.new(ab.outputs[0], st.inputs[0]); st.inputs[1].default_value = .42
dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'WRAP'; dv.inputs[1].default_value = 0; dv.inputs[2].default_value = 2.9; nt.links.new(at('st_t'), dv.inputs[0]); lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 1.9; nt.links.new(dv.outputs[0], lt.inputs[0])
mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(st.outputs[0], mu.inputs[0]); nt.links.new(lt.outputs[0], mu.inputs[1])
mx3 = nt.nodes.new('ShaderNodeMix'); mx3.data_type = 'RGBA'; mx3.inputs[7].default_value = (.55, .47, .34, 1); nt.links.new(mu.outputs[0], mx3.inputs[0]); nt.links.new(mx2.outputs[2], mx3.inputs[6]); nt.links.new(mx3.outputs[2], b.inputs['Base Color'])
view.SIMPLE.update(strap=((.23, .075, .028), 0, .48), cuff=((.030, .031, .036), 0, .55), sleeve=((.075, .115, .135), 0, .8), dial2=((.8, .78, .7), 0, .1)); view.simple_mats()
S = dict(cham=dict(eye=(-.17, -.13, .20), at=(-.03, .06, .085), fov=40, res=(1000, 760)), arm=dict(eye=(-.20, -.02, .22), at=(-.115, .16, .0), fov=42, res=(1000, 760)), hip=dict(M=view.cam_from_pose(**view.HIP), res=(1280, 720)), L1=dict(eye=(-.32, .10, .16), at=(-.03, .25, .045), fov=30, res=(1000, 760)), L2=dict(eye=(.32, .33, .10), at=(0, .25, .05), fov=30, res=(1000, 760)), L3=dict(eye=(-.28, .33, -.25), at=(-.02, .245, .035), fov=30, res=(1000, 760)),
         R1=dict(eye=(-.33, -.09, .06), at=(0, -.01, .0), fov=30, res=(1000, 760)), R2=dict(eye=(.34, .02, .10), at=(0, 0, .0), fov=30, res=(1000, 760)))
for s in a: view.shoot(cam, T+'out/g_%s.png' % s, **S[s])
