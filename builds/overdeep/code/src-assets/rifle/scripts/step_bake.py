"""args: rifle|arms  size  spp  passes(BASE,ORM,NRM)"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mats, view; from hand import T
which, size, spp, passes = sys.argv[sys.argv.index('--')+1:][:4]; size, spp = int(size), int(spp); t = time.time()
bpy.ops.wm.open_mainfile(filepath=T+('rifle_uv.blend' if which == 'rifle' else 'arms_uv.blend')); bpy.ops.preferences.addon_enable(module='cycles')
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.use_adaptive_sampling = False; sc.cycles.use_denoising = False
mats.build_all(); D = bpy.data.objects
objs = [o for o in D if o.type == 'MESH' and o.get('bake')] if which == 'arms' else [D[k] for k in ('rifle_body', 'prongs', 'charging_lever', 'trigger', 'bottle')]
if which == 'rifle':
    for k in ('glass', 'water', 'optic_glass'): D[k].hide_render = True
    g = bpy.data.materials.get('prong_glow')
    if g: mats.flat('prong_glow', (.02, .16, .16), .35)
if which == 'arms':
    with bpy.data.libraries.load(T+'rifle_uv.blend') as (a, b): b.objects = ['rifle_body', 'bottle', 'trigger', 'charging_lever']
    for o in b.objects: sc.collection.objects.link(o)
    mats.build_all()
sc.render.bake.margin = 6; sc.render.bake.margin_type = 'EXTEND'; sc.render.bake.normal_g = 'POS_Y'; sc.render.bake.use_clear = False
for ps in passes.split(','):
    im = bpy.data.images.new('bk_'+ps, size, size, alpha=False, float_buffer=False); im.colorspace_settings.name = 'sRGB' if ps == 'BASE' else 'Non-Color'
    im.generated_color = {'BASE': (.3, .28, .25, 1), 'ORM': (1, .5, 0, 1), 'NRM': (.5, .5, 1, 1)}[ps]
    mats.set_pass(ps); sc.cycles.samples = spp if ps != 'NRM' else max(8, spp//2)
    for m in bpy.data.materials:
        if m.get('done'): n = m.node_tree.nodes.get('BK') or m.node_tree.nodes.new('ShaderNodeTexImage'); n.name = 'BK'; n.image = im; n.select = True; m.node_tree.nodes.active = n
    for o in objs:
        hi = D.get(o['hi']) if o.get('hi') else None; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active = o.data.uv_layers['UVMap']
        kw = dict(type='EMIT' if ps != 'NRM' else 'NORMAL', use_clear=False, margin=6)
        for q in D:
            if q.get('pair'): q.hide_render = q.name != o.name
        if hi:
            hi.select_set(True); kw.update(use_selected_to_active=True, cage_extrusion=.0016, max_ray_distance=.0045)
        bpy.ops.object.bake(**kw)
    im.filepath_raw = T+'bake_%s_%s.png' % (which, ps); im.file_format = 'PNG'; im.save(); print(ps, round(time.time()-t, 1), flush=True)
