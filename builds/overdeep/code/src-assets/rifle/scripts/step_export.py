"""Baked meshes + JPG textures -> app/public/assets/rifle.glb"""
import sys, os, json, struct; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *; import hand_pose; from hand import T, ROOT
bpy.ops.wm.open_mainfile(filepath=T+'rifle_uv.blend'); sc = bpy.context.scene; D = bpy.data.objects; TX = ROOT+'/src-assets/rifle/textures/'
def pbr(name, which):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    def im(p, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(TX+'%s_%s.jpg' % (which, p)); n.image.colorspace_settings.name = cs; n.image.name = which+'_'+p; return n
    c, o, n = im('basecolor', 'sRGB'), im('orm', 'Non-Color'), im('normal', 'Non-Color'); s = nt.nodes.new('ShaderNodeSeparateColor'); L(o.outputs[0], s.inputs[0]); L(c.outputs[0], b.inputs['Base Color']); L(s.outputs[1], b.inputs['Roughness']); L(s.outputs[2], b.inputs['Metallic'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); L(n.outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal']); m.use_backface_culling = True; return m
def plain(name, col, rough, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    return m
R, A = pbr('rifle_mat', 'rifle'), pbr('arms_mat', 'arms')
glow = plain('prong_glow_mat', (.01, .10, .10), .35, Emission_Color=(.02, .85, .80, 1), Emission_Strength=1.)
special = {'glass': plain('glass_mat', (.97, 1, .99), .03, Transmission_Weight=1., IOR=1.45), 'water': plain('water_mat', (.45, .92, .90), .02, Transmission_Weight=1., IOR=1.33), 'optic_glass': plain('optic_glass_mat', (.92, 1, .98), .02, Transmission_Weight=1., IOR=1.1)}
def remat(o, new):
    keep = [i for i, m in enumerate(o.data.materials) if m.name.startswith('prong_glow')]; idx = [1 if p.material_index in keep else 0 for p in o.data.polygons]; o.data.materials.clear(); o.data.materials.append(new)
    if any(idx): o.data.materials.append(glow)
    o.data.polygons.foreach_set('material_index', idx)
for k in ('rifle_body', 'prongs', 'charging_lever', 'trigger', 'bottle'): remat(D[k], R)
for k, m in special.items(): remat(D[k], m)
# optic glass and glass get plain UVs: optic 0..1 across the lens for a reticle
u = D['optic_glass'].data; L = u.uv_layers.new(name='UVMap')
for l in u.loops: v = u.vertices[l.vertex_index].co; L.data[l.index].uv = ((v.x/.0194+1)/2, ((v.z-.131)/.0194+1)/2)
with bpy.data.libraries.load(T+'arms_uv.blend') as (a, b): b.objects = [o for o in a.objects if o.startswith('low_')]
for o in b.objects: sc.collection.objects.link(o); o.hide_render = False
for s in 'LR':
    o = join([D['low_hard_'+s], D['low_glove_'+s], D['low_sleeve_'+s]], 'arm_'+s); remat(o, A)
wr = {s: hand_pose.posed(s)['joints'] for s in 'LR'}; palm = {s: (wr[s]['m1']*.55+wr[s]['palm']*.45) for s in 'LR'}
org = dict(charging_lever=(-.0264, .014, .065), trigger=(0, .047, .022), bottle=(0, .112, 0), prongs=(0, .404, .064), glass=(-.034, .102, .085), water=(-.034, .102, .085), optic_glass=(0, .013, .131), arm_L=palm['L'], arm_R=palm['R'])
ex = []
for o in list(sc.objects):
    if o.type != 'MESH' or o.name not in ('rifle_body', 'glass', 'water', 'prongs', 'charging_lever', 'trigger', 'optic_glass', 'bottle', 'arm_L', 'arm_R'): continue
    for uvl in [x.name for x in o.data.uv_layers if x.name == 'decal']: o.data.uv_layers.remove(o.data.uv_layers[uvl])
    for a in [x.name for x in o.data.attributes if x.name in ('wv',)]: o.data.attributes.remove(o.data.attributes[a])
    if o.name in org: v = Vector(org[o.name]); o.data.transform(Matrix.Translation(-v)); o.location = v
    o.data.name = o.name; o.pop('bake', None); o.pop('hi', None); o.pop('pair', None); ex.append(o)
for n, p in dict(muzzle=(0, .481, .064), eject=(.0245, .076, .066), sight_eye=(0, -.125, .131), hand_L_target=tuple(palm['L'])).items():
    e = bpy.data.objects.new(n, None); e.location = p; e.empty_display_size = .01; sc.collection.objects.link(e); ex.append(e)
root = bpy.data.objects.new('rifle', None); sc.collection.objects.link(root)
for o in ex: o.parent = root
sel(ex+[root]); out = ROOT+'/app/public/assets/rifle.glb'; os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_image_format='AUTO', export_texcoords=True, export_normals=True, export_tangents=False, export_animations=False, export_extras=False, export_cameras=False, export_lights=False)
# add occlusion (red channel of the same ORM texture)
b = open(out, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); rest = b[20+n:]
for m in j['materials']:
    t = m.get('pbrMetallicRoughness', {}).get('metallicRoughnessTexture')
    if t: m['occlusionTexture'] = dict(index=t['index'], strength=1.0)
js = json.dumps(j, separators=(',', ':')).encode(); js += b' '*(-len(js) % 4); open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20+len(js)+len(rest))+struct.pack('<I4s', len(js), b'JSON')+js+rest)
tot = sum(tris(o) for o in ex if o.type == 'MESH'); print({o.name: tris(o) for o in ex if o.type == 'MESH'}); print('TOTAL TRIS', tot, 'MB', round(os.path.getsize(out)/1e6, 1), 'materials', [m['name'] for m in j['materials']], 'nodes', [x['name'] for x in j['nodes']])
