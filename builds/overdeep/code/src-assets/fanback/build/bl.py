# Blender helpers: scene, light, cameras, mesh import. Coordinates in are glTF (Y up, +Z forward), converted here.
import bpy, numpy as np, math, os, sys
from mathutils import Vector, Matrix
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..')); TMP=ROOT+'/temp/fanback/'
def B(p): p=np.asarray(p,float); return np.stack([p[...,0],-p[...,2],p[...,1]],-1)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def scene(samples=64,w=960,h=540,sun=(38,-150),sun_e=4.2,sky=1.0,ground=True,view='AgX'):
    sc=bpy.context.scene; sc.render.engine='CYCLES'
    pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices()
    for d in pr.devices: d.use=d.type=='OPTIX'
    c=sc.cycles; cpu=os.environ.get('FB_DEV')=='cpu'; c.device='CPU' if cpu else 'GPU'; c.samples=samples; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE' if cpu else 'OPTIX'; c.denoising_use_gpu=False
    if cpu: sc.render.threads_mode='FIXED'; sc.render.threads=7
    c.max_bounces=8; c.transparent_max_bounces=24; c.use_adaptive_sampling=True
    c.caustics_reflective=False; c.caustics_refractive=False
    sc.render.resolution_x=w; sc.render.resolution_y=h; sc.render.resolution_percentage=100
    sc.view_settings.view_transform=view; sc.view_settings.look='AgX - Medium High Contrast' if view=='AgX' else 'None'
    wo=bpy.data.worlds.new('w'); sc.world=wo; wo.use_nodes=True; n=wo.node_tree.nodes; l=wo.node_tree.links; n.clear()
    out=n.new('ShaderNodeOutputWorld'); bg=n.new('ShaderNodeBackground'); tc=n.new('ShaderNodeTexCoord'); sp=n.new('ShaderNodeSeparateXYZ'); r=n.new('ShaderNodeValToRGB'); mr=n.new('ShaderNodeMapRange')
    mr.inputs[1].default_value=-1; mr.inputs[2].default_value=1
    l.new(tc.outputs['Generated'],sp.inputs[0]); l.new(sp.outputs[2],mr.inputs[0]); l.new(mr.outputs[0],r.inputs[0])
    e=r.color_ramp.elements; e[0].position=0; e[0].color=(.05,.012,.016,1); e[1].position=1; e[1].color=(.10,.42,.46,1)
    for p,col in ((.40,(.085,.022,.026,1)),(.49,(.10,.075,.07,1)),(.53,(.42,.50,.44,1)),(.62,(.20,.42,.42,1)),(.8,(.10,.36,.40,1))): x=e.new(p); x.color=col
    # ripples of light in the sea overhead, gives wet skin something to reflect
    no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=3.2; no.inputs['Detail'].default_value=5; no.inputs['Distortion'].default_value=1.4; l.new(tc.outputs['Generated'],no.inputs['Vector'])
    r2=n.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position=.42; r2.color_ramp.elements[0].color=(.35,.35,.35,1); r2.color_ramp.elements[1].position=.70; r2.color_ramp.elements[1].color=(2.6,2.6,2.4,1); l.new(no.outputs[0],r2.inputs[0])
    mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.clamp_result=False; l.new(r.outputs[0],mx.inputs[6]); l.new(r2.outputs[0],mx.inputs[7]); l.new(mx.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=sky; l.new(bg.outputs[0],out.inputs[0])
    if sun_e:
        s=bpy.data.lights.new('sun','SUN'); s.energy=sun_e; s.angle=math.radians(1.2); s.color=(1.0,.86,.68); o=bpy.data.objects.new('sun',s); sc.collection.objects.link(o)
        el,az=[math.radians(a) for a in sun]; d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))); o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()  # az 0 = in front of the animal
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=60); g=bpy.context.object; g.name='ground'; m=bpy.data.materials.new('ground'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
        t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=9; t.inputs['Detail'].default_value=12; co=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(co.outputs['Object'],t.inputs['Vector'])
        cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(.016,.012,.010,1); cr.color_ramp.elements[1].color=(.10,.045,.035,1); cr.color_ramp.elements[0].position=.35; cr.color_ramp.elements[1].position=.7; nt.links.new(t.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],b.inputs['Base Color'])
        b.inputs['Roughness'].default_value=.7; bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.8; bu.inputs['Distance'].default_value=.06; nt.links.new(t.outputs[0],bu.inputs['Height']); nt.links.new(bu.outputs[0],b.inputs['Normal']); g.data.materials.append(m)
    return sc
def cam(eye,target,fov=50,horizontal=True):
    sc=bpy.context.scene; c=bpy.data.cameras.new('c'); c.sensor_fit='HORIZONTAL' if horizontal else 'VERTICAL'; c.angle=math.radians(fov); c.clip_start=.02; o=bpy.data.objects.new('c',c); sc.collection.objects.link(o)
    e=Vector(B(eye)); t=Vector(B(target)); o.location=e; o.rotation_euler=(t-e).to_track_quat('-Z','Y').to_euler(); sc.camera=o; return o
def shot(path,eye,target,fov=50,horizontal=True,w=None,h=None):
    sc=bpy.context.scene; cam(eye,target,fov,horizontal)
    if w: sc.render.resolution_x=w; sc.render.resolution_y=h
    sc.render.filepath=path; sc.render.image_settings.file_format='JPEG' if path.endswith('jpg') else 'PNG'; sc.render.image_settings.quality=93; bpy.ops.render.render(write_still=True)
def mesh(name,v,f,n=None):
    v=B(v).astype(np.float32); f=np.asarray(f,np.int32); k=f.shape[1]; me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    if n is not None: me.normals_split_custom_set_from_vertices(B(n).astype(np.float32))
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def argv(): return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
