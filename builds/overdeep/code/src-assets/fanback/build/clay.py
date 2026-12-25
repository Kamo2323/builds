# quick look at the sculpture. args: views (letters) out prefix
import sys,os; sys.path.insert(0,os.path.dirname(__file__)); from bl import *
a=argv(); views=a[0] if a else 'sqfh'
reset(); sc=scene(samples=32,w=960,h=600,sun=(42,62),sun_e=3.6)
d=np.load(TMP+'clay.npz'); o=mesh('body',d['v'],d['f'],d['n']); hd=mesh('head',d['hv'],d['hf'],d['hn']) if 'hv' in d else None
m=bpy.data.materials.new('clay'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.33,.24,.24,1); b.inputs['Roughness'].default_value=.42; o.data.materials.append(m); hd and hd.data.materials.append(m)
if 'ev' in d:
    e=mesh('eyes',d['ev'],d['ef']); k=bpy.data.materials.new('eye'); k.use_nodes=True; k.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.4,.03,1); k.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.05; e.data.materials.append(k)
for a_,col,ro in (('t',(.75,.62,.42,1),.12),('c',(.05,.03,.03,1),.25)):
    if a_+'v' in d:
        e=mesh(a_,d[a_+'v'],d[a_+'f']); k=bpy.data.materials.new(a_); k.use_nodes=True; k.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=col; k.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=ro; e.data.materials.append(k)
if 'pv' in d:
    k=bpy.data.materials.new('fin'); k.use_nodes=True; nt=k.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.40,.03,.035,1); tr=nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value=(.6,.05,.04,1); mx=nt.nodes.new('ShaderNodeMixShader'); nt.links.new(b.outputs[0],mx.inputs[1]); nt.links.new(tr.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
    mesh('fin',d['pv'],d['pf']).data.materials.append(k); mesh('sp',d['sv'],d['sf']).data.materials.append(m)
V=dict(r=((1.7,1.15,-.35),(.1,1.0,-.2),42),s=((4.6,1.25,-.15),(0,.85,-.2),42),q=((1.75,1.55,2.55),(.05,.95,.05),52),f=((.15,1.45,3.2),(0,.95,.4),40),b=((2.3,1.9,-2.6),(0,.9,-.1),46),h=((.62,1.44,1.86),(0,1.29,1.02),40),H=((1.25,1.36,1.10),(0,1.36,.98),42),n=((1.35,1.30,.75),(0,1.22,.52),44),t=((.0,3.6,.2),(0,.9,-.1),45),
  L=((1.5,.55,1.3),(.3,.45,.45),36),K=((1.9,.7,-.9),(.25,.6,-.55),40),M=((1.8,.6,.1),(.35,.55,.0),40),m=((.12,1.24,1.95),(0,1.33,1.1),30))
for c in views:
    e,t,f=V[c]
    if hd: hd.hide_render=c not in 'hHm'; o.hide_render=c in 'hHm'
    shot(TMP+f'clay_{c}.jpg',e,t,f)
