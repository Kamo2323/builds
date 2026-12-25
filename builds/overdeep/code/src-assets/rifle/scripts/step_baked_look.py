"""Preview with baked textures. args: shots"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *; import view; from hand import T
a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=T+'rifle_uv.blend'); bpy.ops.preferences.addon_enable(module='cycles'); cam = view.setup(spp=64); view.glassy()
def tex_mat(which):
    m = mat('tx_'+which); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    def im(p, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(T+'bake_%s_%s.png' % (which, p)); n.image.colorspace_settings.name = cs; u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; L(u.outputs[0], n.inputs[0]); return n
    c, o, n = im('BASE', 'sRGB'), im('ORM', 'Non-Color'), im('NRM', 'Non-Color'); s = nt.nodes.new('ShaderNodeSeparateColor'); L(o.outputs[0], s.inputs[0]); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = .5; L(c.outputs[0], mx.inputs[6]); L(s.outputs[0], mx.inputs[7])
    L(mx.outputs[2], b.inputs['Base Color']); L(s.outputs[1], b.inputs['Roughness']); L(s.outputs[2], b.inputs['Metallic']); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; L(n.outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal']); return m
R = tex_mat('rifle'); view.simple_mats()
for k in ('rifle_body', 'prongs', 'charging_lever', 'trigger', 'bottle'):
    for i, m in enumerate(bpy.data.objects[k].data.materials):
        if m.name != 'prong_glow': bpy.data.objects[k].data.materials[i] = R
if os.path.exists(T+'arms_uv.blend') and 'noarms' not in a:
    with bpy.data.libraries.load(T+'arms_uv.blend') as (x, y): y.objects = [o for o in x.objects if o.startswith('low_')]
    A = tex_mat('arms')
    for o in y.objects: bpy.context.scene.collection.objects.link(o); o.data.materials.clear(); o.data.materials.append(A); o.data.polygons.foreach_set('material_index', [0]*len(o.data.polygons)); o.hide_render = False
# water at 60 percent for looks: hangs from the top
w = bpy.data.objects['water']; lv = .001*(85-4); c = extrude([(-60, 40), (0, 40), (0, 81), (-60, 81)], 'y', 30, 170, 'water', 0); xf(c, M=Matrix.Scale(.001, 4)); md = w.modifiers.new('c', 'BOOLEAN'); md.object = c; md.solver = 'EXACT'; c.hide_render = True
S = dict(hip=dict(M=view.cam_from_pose(**view.HIP), res=(1600, 900)), cham=dict(eye=(-.17, -.13, .20), at=(-.03, .06, .085), fov=34, res=(1200, 860)), rear=dict(eye=(-.13, -.26, .19), at=(-.01, -.03, .070), fov=36, res=(1200, 860)), side=dict(eye=(-.42, .02, .13), at=(0, .03, .06), fov=30, res=(1200, 860)),
         front=dict(eye=(-.30, .56, .20), at=(-.0, .36, .065), fov=30, res=(1200, 860)), arm=dict(eye=(-.20, -.02, .22), at=(-.115, .16, .0), fov=36, res=(1200, 860)), L1=dict(eye=(-.32, .10, .16), at=(-.04, .25, .04), fov=26, res=(1200, 860)), R1=dict(eye=(-.31, -.13, .10), at=(0, -.01, .005), fov=28, res=(1200, 860)), R2=dict(eye=(.34, -.02, .10), at=(0, 0, .0), fov=30, res=(1200, 860)),
         ads=dict(M=Matrix.Translation((0, -.125, .131))@Matrix.Rotation(math.radians(90), 4, 'X'), res=(1600, 900)), right=dict(eye=(.45, -.1, .25), at=(0, .08, .04), fov=36, res=(1200, 860)))
if 'poses' in a:
    sc = bpy.context.scene; sc.cycles.samples = 24
    for i, p in enumerate([x for x in a if x.startswith('p=')]):   # p=x,y,z,pitch,yaw,roll
        v = [float(q) for q in p[2:].split(',')]
        view.shoot(cam, T+'out/pose_%d.png' % i, M=view.cam_from_pose(v[:3], v[3:]), res=(960, 540))
for s in [x for x in a if x in S]: view.shoot(cam, T+'out/k_%s.png' % s, **S[s])
