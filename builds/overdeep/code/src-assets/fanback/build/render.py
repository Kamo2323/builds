# Blender: check renders. args: blend|glb  outdir  view[:pose] ...   options: res=WxH spp=N
import sys,os,json; sys.path.insert(0,os.path.dirname(__file__)); from bl import *
A=argv(); src,outd=A[0],A[1]; opt=dict(a.split('=') for a in A[2:] if '=' in a); jobs=[a for a in A[2:] if '=' not in a]; W,H=[int(q) for q in opt.get('res','1280x720').split('x')]; spp=int(opt.get('spp','64'))
if src=='blend': bpy.ops.wm.open_mainfile(filepath=TMP+'fanback.blend')
else: reset(); bpy.ops.import_scene.gltf(filepath=ROOT+'/app/public/assets/fanback.glb' if src=='glb' else src)
lod=opt.get('lod','0'); rig=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=f'lod{lod}' not in o.name
    if o.name.startswith('Icosphere'): o.hide_render=True
for m in bpy.data.materials:   # the game shader adds light passing through the fins, imitate it from the thickness channel
    if m.name.startswith('fanback_fin') and m.node_tree:
        nt=m.node_tree; L=nt.links.new; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]; out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]; tx=[n for n in nt.nodes if n.type=='TEX_IMAGE']; c=[t for t in tx if b.inputs['Base Color'].is_linked and any(l.to_node==b and l.to_socket.name=='Base Color' for l in t.outputs[0].links)] or tx; c=c[0]
        sep=[n for n in nt.nodes if n.type=='SEPARATE_COLOR'][0]; al=b.inputs['Alpha'].links[0].from_socket if b.inputs['Alpha'].is_linked else c.outputs[1]
        for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
        b.inputs['Metallic'].default_value=0; b.inputs['Alpha'].links and nt.links.remove(b.inputs['Alpha'].links[0]); b.inputs['Alpha'].default_value=1
        g=nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value=.62; L(c.outputs[0],g.inputs[0]); tr=nt.nodes.new('ShaderNodeBsdfTranslucent'); L(g.outputs[0],tr.inputs[0]); mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY_ADD'; mu.inputs[1].default_value=-.72; mu.inputs[2].default_value=.72; L(sep.outputs[2],mu.inputs[0]); mx=nt.nodes.new('ShaderNodeMixShader'); L(mu.outputs[0],mx.inputs[0]); L(b.outputs[0],mx.inputs[1]); L(tr.outputs[0],mx.inputs[2])
        tp=nt.nodes.new('ShaderNodeBsdfTransparent'); m2=nt.nodes.new('ShaderNodeMixShader'); th=nt.nodes.new('ShaderNodeMath'); th.operation='GREATER_THAN'; th.inputs[1].default_value=.5; L(c.outputs[1],th.inputs[0]); L(th.outputs[0],m2.inputs[0]); L(tp.outputs[0],m2.inputs[1]); L(mx.outputs[0],m2.inputs[2]); L(m2.outputs[0],out.inputs[0])
    if m.name.startswith('fanback_skin') and 'sss' in opt:
        b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; b.inputs['Subsurface Weight'].default_value=float(opt['sss']); b.inputs['Subsurface Scale'].default_value=.012; b.inputs['Subsurface Radius'].default_value=(1,.32,.22)
P=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','poses.json')))
def pose(name):
    for b in rig.pose.bones: b.rotation_mode='QUATERNION'; b.rotation_quaternion=(1,0,0,0); b.location=(0,0,0)
    for k,q in P.get(name,{}).items():
        if k=='_': continue
        b=rig.pose.bones[k]
        if len(q)==4: b.rotation_quaternion=(q[3],q[0],q[1],q[2])
        if k=='pelvis' and '_' in P[name]: b.location=b.bone.matrix_local.to_3x3().inverted()@Vector(B(P[name]['_']))
    bpy.context.view_layer.update()
SUN=(40,58); sc=scene(samples=spp,w=W,h=H,sun=SUN,sun_e=4.0)
if opt.get('view'): sc.view_settings.look=opt['view']
V=dict(nose=((.25,1.42,1.75),(.02,1.30,1.28),22,True),gz=((.62,1.10,.98),(.10,1.215,.66),24,True),speck=((1.0,1.02,1.0),(.17,1.03,.47),20,True),leap=((2.6,1.5,3.3),(0,1.72,.15),52,False),leap2=((3.4,1.75,-.6),(0,1.70,0),52,False),pit=((1.55,1.25,.95),(.22,1.0,.25),40,True),nape=((.9,2.35,1.55),(0,1.25,.65),46,True),chest=((.55,1.05,1.15),(.08,1.03,.48),34,True),q=((1.35,1.55,2.30),(.05,1.08,.25),70,False),Q=((1.55,1.35,2.35),(.0,1.08,.25),52,False),head=((.66,1.44,1.93),(.01,1.27,1.05),46,True),jaw=((.30,1.40,2.18),(0,1.24,1.08),40,True),side=((5.9,1.35,-.15),(0,1.10,-.25),36,True),back=((-1.9,1.05,2.5),(0,1.25,.15),58,False),
 legs=((1.55,.62,1.35),(.32,.55,.40),44,True),flank=((1.75,1.25,-.25),(.1,1.05,-.15),44,True),rear=((2.1,1.7,-2.3),(0,1.0,-.2),50,True),eye=((.42,1.45,1.42),(.06,1.375,1.02),30,True),foot=((.95,.35,1.35),(.42,.10,.62),32,True),top=((.9,2.9,1.6),(0,1.2,0),50,True),front=((.10,1.50,2.9),(0,1.05,.5),52,False),belly=((1.3,.35,.6),(0,.95,.05),60,True),neck=((1.0,1.35,1.0),(.05,1.25,.62),40,True),plant=((2.1,1.5,2.6),(0,.75,0),52,False),lod=((3.2,1.55,5.6),(0,1.0,0),40,True))
sunob=bpy.data.objects['sun']; sr=sunob.rotation_euler.copy()
for j in jobs:
    v,p=(j.split(':')+['rest'])[:2]; pose(p); sunob.rotation_euler=sr
    if v=='back':   # sun behind the fins, low
        d=Vector(B(V['back'][0]))-Vector(B((0,1.4,.1))); d.z=-abs(d.z)-1.25; sunob.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); 
    shot(f'{outd}/{v}_{p}.jpg',*V[v])
