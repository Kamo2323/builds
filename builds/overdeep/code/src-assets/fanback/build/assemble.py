# Blender: build both LODs, armature, materials, export the GLB. args: export|noexport
import sys,os,json; sys.path.insert(0,os.path.dirname(__file__)); from bl import *
def image(p,cs='Non-Color'): im=bpy.data.images.load(TMP+p,check_existing=True); im.colorspace_settings.name=cs; return im
def material(name,color,normal,orm,emit=None,alpha=False,coat=False,metal=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
    def tex(p,cs='Non-Color'): t=nt.nodes.new('ShaderNodeTexImage'); t.image=image(p,cs); return t
    c=tex(color,'sRGB'); L(c.outputs[0],b.inputs['Base Color']); n=tex(normal); nm=nt.nodes.new('ShaderNodeNormalMap'); L(n.outputs[0],nm.inputs['Color']); L(nm.outputs[0],b.inputs['Normal'])
    o=tex(orm); s=nt.nodes.new('ShaderNodeSeparateColor'); L(o.outputs[0],s.inputs[0]); L(s.outputs[1],b.inputs['Roughness']); b.inputs['Metallic'].default_value=0
    g=bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    if not g.interface.items_tree: g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    gn=nt.nodes.new('ShaderNodeGroup'); gn.node_tree=g; L(s.outputs[0],gn.inputs['Occlusion'])
    if emit: e=tex(emit,'sRGB'); L(e.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1.0
    if alpha:   # alpha test at one half, exported as MASK
        r=nt.nodes.new('ShaderNodeMath'); r.operation='GREATER_THAN'; r.inputs[1].default_value=.5; L(c.outputs[1],r.inputs[0]); L(r.outputs[0],b.inputs['Alpha']); m.use_backface_culling=False
    else: m.use_backface_culling=True
    if coat: b.inputs['Coat Weight'].default_value=1; b.inputs['Coat Roughness'].default_value=.03
    m['ov_spec']=1; return m
def materials():
    return [material('fanback_skin','skin_color.jpg','skin_normal.jpg','skin_orm.jpg','skin_emit.jpg'),material('fanback_fin','fin_color.png','fin_normal.jpg','fin_orm.jpg',alpha=True),material('fanback_eye','eye_color.jpg','eye_normal.jpg','eye_orm.jpg',coat=True),material('fanback_teeth','teeth_color.jpg','teeth_normal.jpg','teeth_orm.jpg')]
def armature(J):
    a=bpy.data.armatures.new('fanback_rig'); o=bpy.data.objects.new('fanback_rig',a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o; bpy.ops.object.mode_set(mode='EDIT')
    for n,(h,t,p,x) in J.items():
        b=a.edit_bones.new(n); b.head=B(h); b.tail=B(t); y=(b.tail-b.head).normalized(); X=Vector(B(x)); X=(X-y*X.dot(y)).normalized(); b.align_roll(X.cross(y)); b.use_connect=False
        if p: b.parent=a.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); return o
def lod(name,z,mats,rig):
    v,f,n,uv,mi=[z[k] for k in ('v','f','n','uv','mat')]; o=mesh(name,v,f,None); me=o.data; me.uv_layers.new(name='UVMap'); me.uv_layers[0].data.foreach_set('uv',uv[f.ravel()].astype(np.float32).ravel()); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index',mi.astype(np.int32)); me.normals_split_custom_set_from_vertices(B(n).astype(np.float32))
    names=[str(q) for q in z['names']]; vg=[o.vertex_groups.new(name=q) for q in names]; wi,ww=z['wi'],z['ww']
    for c in range(wi.shape[1]):
        for i,(g,w) in enumerate(zip(wi[:,c].tolist(),ww[:,c].tolist())):
            if w>.002: vg[g].add([i],w,'ADD')
    o.parent=rig; m=o.modifiers.new('rig','ARMATURE'); m.object=rig; return o
def build():
    reset(); d=np.load(TMP+'lods.npz',allow_pickle=True); J=json.load(open(TMP+'bones.json')); rig=armature(J); mats=materials(); obs=[lod(f'fanback_lod{i}',{k[2:]:d[k] for k in d.files if k.startswith(f'{i}_')},mats,rig) for i in (0,1)]; return rig,obs
def export(path):
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_yup=True,export_tangents=True,export_skins=True,export_animations=False,export_image_format='AUTO',export_all_influences=False,export_influence_nb=4,export_def_bones=False,export_extras=False,export_materials='EXPORT',export_rest_position_armature=True)
if __name__=='__main__':
    rig,obs=build()
    for o in obs: o.data.calc_loop_triangles(); print(o.name,'triangles',len(o.data.loop_triangles),'vertices',len(o.data.vertices))
    print('bones',len(rig.data.bones)); bpy.ops.wm.save_as_mainfile(filepath=TMP+'fanback.blend')
    if 'export' in argv(): export(TMP+'fanback.glb'); print('raw glb MB',round(os.path.getsize(TMP+'fanback.glb')/1e6,1),'now run finish_glb.py')      # never straight into the game folder
