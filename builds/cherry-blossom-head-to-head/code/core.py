import bpy, math, sys, os, random, time, numpy as np
from math import *
from mathutils import Vector as V, Matrix, Euler, Quaternion
from random import uniform as U, choice as pick, randint as ri
from pathlib import Path
ROOT=Path.cwd()
scene=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.render.fps=30
scene.frame_start=0; scene.frame_end=899
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - High Contrast'
scene.view_settings.exposure=-.25
cy=scene.cycles
cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=2; cy.transmission_bounces=3
cy.sample_clamp_indirect=4
cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE'
cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
cy.adaptive_threshold=.055
cy.adaptive_min_samples=4
scene.render.use_persistent_data=True
random.seed(231)
Z=V((0,0,1)); X=V((1,0,0)); Y=V((0,1,0))
def rgb(s):
 if not isinstance(s,str): return s
 return tuple(((int(s[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def node(t,k,*args,**kw):
 n=t.nodes.new('ShaderNode'+k)
 for i,a in enumerate(args):
  if a is not None: plug(t,n.inputs[i],a)
 for name,v in kw.items(): setattr(n,name,v)
 return n
def plug(t,s,a):
 if isinstance(a,bpy.types.NodeSocket): t.links.new(a,s)
 else:s.default_value=a
def op(t,k,a,b=None):return node(t,'Math',a,b,operation=k).outputs[0]
def ramp(t,x,points):
 r=node(t,'ValToRGB',x)
 for j,(p,c) in enumerate(points):
  e=r.color_ramp.elements[j] if j<2 else r.color_ramp.elements.new(p)
  e.position=p;e.color=rgb(c)
 return r.outputs[0]
def mix(t,x,a,b):return node(t,'MixRGB',x,rgb(a),rgb(b)).outputs[0]
def tex(t,co,scale,d=4,r=.6):
 n=node(t,'TexNoise',co);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=d;n.inputs['Roughness'].default_value=r;return n.outputs[0]
def mat(name,c,rough=.45,met=0,emit=0,c2=None,scale=3,bump=0,stretch=None,trans=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree
 b=t.nodes.get('Principled BSDF');v=rgb(c)
 if c2 or bump:
  co=node(t,'NewGeometry').outputs['Position']
  if stretch:co=node(t,'VectorMath',co,stretch,operation='MULTIPLY').outputs[0]
  no=tex(t,co,scale,5)
  if c2:v=ramp(t,no,[(.29,c),(.7,c2)])
  if bump:
   h=node(t,'Bump');h.inputs['Strength'].default_value=.48;h.inputs['Distance'].default_value=bump
   plug(t,h.inputs['Height'],no);plug(t,b.inputs['Normal'],h.outputs[0])
 plug(t,b.inputs[0],v);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=met
 if emit:
  plug(t,b.inputs['Emission Color'],v);b.inputs['Emission Strength'].default_value=emit
 if trans:
  s=node(t,'BsdfTranslucent',v)
  m1=node(t,'MixShader',trans,b.outputs[0],s.outputs[0])
  plug(t,t.nodes.get('Material Output').inputs[0],m1.outputs[0])
 return m
def obj(name,data):
 o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);return o
def lamp(name,loc,watts,col,size,aim=None):
 l=bpy.data.lights.new(name,'AREA' if aim else 'POINT');l.energy=watts;l.color=rgb(col)[:3]
 o=obj(name,l);o.location=loc
 if aim:l.shape='DISK';l.size=size;o.rotation_euler=(V(aim)-V(loc)).to_track_quat('-Z','Y').to_euler()
 else:l.shadow_soft_size=size
 return o
def sky():
 w=scene.world=bpy.data.worlds.new('April sky');w.use_nodes=True;t=w.node_tree
 co=node(t,'TexCoord').outputs['Generated']
 coords=node(t,'VectorRotate',rotation_type='Z_AXIS');plug(t,coords.inputs['Vector'],co)
 coords.inputs['Angle'].default_value=-.48
 env=node(t,'TexEnvironment',coords.outputs[0]);env.image=bpy.data.images.load(str(next((ROOT/'assets').glob('*.hdr'))))
 # Preserve the HDR sky for reflections but avoid duplicating its sun.
 limited=node(t,'VectorMath',env.outputs[0],(3.9,4.2,4.5),operation='MINIMUM').outputs[0]
 hue=node(t,'HueSaturation');plug(t,hue.inputs['Color'],limited)
 hue.inputs['Saturation'].default_value=1.38
 color=node(t,'VectorMath',hue.outputs[0],(.96,1.31,1.36),operation='MULTIPLY').outputs[0]
 color=mix(t,node(t,'LightPath').outputs['Is Diffuse Ray'],color,'aec7e8')
 bg=t.nodes['Background'];plug(t,bg.inputs[0],color);bg.inputs[1].default_value=1.08
 sun=bpy.data.lights.new('April','SUN');sun.energy=7.21;sun.angle=.043;sun.color=(1,.775,.533)
 o=obj('April',sun);o.rotation_euler=V((.72,.35,-.84)).to_track_quat('-Z','Y').to_euler()
sky()
class Batch:
 def __init__(self):
  self.v=[];self.f=[];self.idx=[];self.ms={};self.sm=[]
 def face(self,ids,m,s=False):
  self.f.append(ids);self.idx.append(self.ms.setdefault(m,len(self.ms)));self.sm.append(s)
 def quad(self,a,b,c,d,m):
  i=len(self.v);self.v.extend([a,b,c,d]);self.face((i,i+1,i+2,i+3),m)
 def box(self,p,size,m,rot=None):
  i=len(self.v);x,y,z=p;a,b,c=[q*.5 for q in size]
  v=[(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),(-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)]
  if rot is not None:
   R=rot if isinstance(rot,Matrix) else Euler(rot).to_matrix()
   self.v.extend(V(p)+R@V(q) for q in v)
  else:self.v.extend((x+u,y+w,z+h) for u,w,h in v)
  for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:self.face(tuple(i+j for j in face),m)
 def link(self,i,j,n,m,s=True):
  for k in range(n):
   l=(k+1)%n;self.face((i+k,i+l,j+l,j+k),m,s)
 def lathe(self,p,profile,m,n=20,aspect=1,s=True,cap=True,rot=None):
  i=len(self.v);x,y,z=p
  for k,(r,h) in enumerate(profile):
   for a,b in circle(n):
    v=(r*a,r*b*aspect,h)
    self.v.append(V(p)+rot@V(v) if rot else (x+v[0],y+v[1],z+h))
   if k:self.link(i+(k-1)*n,i+k*n,n,m[k-1] if isinstance(m,list) else m,s)
  if cap:
   self.face(tuple(range(i+n-1,i-1,-1)),m[0] if isinstance(m,list) else m)
   j=i+(len(profile)-1)*n;self.face(tuple(range(j,j+n)),m[-1] if isinstance(m,list) else m)
 def cyl(self,p,r,h,m,n=16):
  self.lathe(p,[(r,-h*.5),(r,h*.5)],m,n)
 def ball(self,p,r,m,n=10,rot=None):
  a,b,c=r if isinstance(r,(tuple,list,V)) else (r,r,r)
  self.lathe(p,[(a*max(.015,sin(pi*j/(n//2))),-c*cos(pi*j/(n//2))) for j in range(n//2+1)],m,n,b/a,rot=rot)
 def tube(self,pts,r,m,n=8,cap=True):
  pts=[V(p) for p in pts];i=len(self.v);b=None
  for k,p in enumerate(pts):
   d=(pts[min(k+1,len(pts)-1)]-pts[max(0,k-1)]).normalized()
   if b is None:b=X if abs(d.x)<.9 else Y
   a=b.cross(d).normalized();b=d.cross(a)
   radius=r[k] if isinstance(r,(list,tuple,np.ndarray)) else r
   self.v.extend(p+(a*u+b*v)*radius for u,v in circle(n))
   if k:self.link(i+(k-1)*n,i+k*n,n,m)
  if cap:
   self.face(tuple(range(i+n-1,i-1,-1)),m);j=len(self.v);self.face(tuple(range(j-n,j)),m)
 def bar(self,p,q,r,m,n=8):self.tube([p,q],r,m,n)
 def ring(self,p,r,w,m,n=32,aspect=1):
  x,y,z=p;self.tube([(x+r*a,y+r*b*aspect,z) for a,b in circle(n)+[(1,0)]],w,m,6,False)
 def build(self,name):
  me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f)
  for m in self.ms:me.materials.append(m)
  me.polygons.foreach_set('material_index',np.asarray(self.idx,dtype=np.int32))
  me.polygons.foreach_set('use_smooth',np.asarray(self.sm,dtype=bool));me.update()
  return me
 def done(self,name,*a):return put(self.build(name),*a)
def put(me,p=(0,0,0),scale=1,angle=0):
 o=obj(me.name,me);o.location=p;o.scale=(scale,)*3 if isinstance(scale,(int,float)) else scale
 if isinstance(angle,(int,float)):o.rotation_euler.z=angle
 else:o.rotation_euler=angle
 return o
from functools import lru_cache
@lru_cache(None)
def circle(n):return [(cos(tau*i/n),sin(tau*i/n)) for i in range(n)]
def rot(a):return Matrix.Rotation(a,3,'Z')
gold=mat('Sun leaf','ffbb43',.24,.78,.085)
brass=mat('Antique gold','bc7230',.32,.68)
ink=mat('Ink','101b32',.33,.25)
red=mat('Vermilion','df2914',.29,.21,0,'981213',2,.008)
wood=mat('Hinoki','51241d',.42,0,0,'c67339',1,.022,(1.2,12,4))
dark=mat('Chestnut','1e1020',.43,0,0,'73332b',2,.02,(9,9,1))
cream=mat('Plaster','fff1ce',.59,0,0,'e9c79c',4,.024)
white=mat('Bone','fffdf4',.28,.19)
stone=mat('Granite','344052',.65,0,0,'958d86',1.42,.15)
jade=mat('Verdigris','087476',.33,.36,0,'27ac98',1.7,.012)
blue=mat('Aizome','172449',.34,.33,0,'414775',1.5,.015)
tile=mat('Cobalt glaze','101d32',.3,.33,0,'226177',2,.027)
rice=mat('Washi','ffcc78',.54,0,.68)
glow=mat('Fire','ff992a',.28,0,4.2)
scarlet=mat('Akari','ff3410',.44,0,1.05)
ice=mat('Opal','57ffff',.21,.2,2.1)
glass=mat('Sea glass','146182',.16,.64,.04)
leaf=[mat('Leaves',c,.57,0,0,c2,2,.08,trans=.16) for c,c2 in [('123c32','45953d'),('2c631f','91c633'),('0c4239','328862')]]
pink=[mat('Petal',c,.46,0,.12,trans=.36) for c in ('fa649c','ffb0ca','ffdfec','fff0ed','fe86ad','ffd0dc')]
bark=mat('Sakura bark','221624',.69,0,0,'8d5644',1.65,.32,(2,2,.45))

def finish():
 c=bpy.data.node_groups.new('Halation','CompositorNodeTree');scene.compositing_node_group=c
 c.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
 layer=c.nodes.new('CompositorNodeRLayers')
 g=c.nodes.new('CompositorNodeGlare')
 for k,v in [('Type','Fog Glow'),('Threshold',1.68),('Smoothness',.36),('Strength',.21),('Size',.32)]:
  g.inputs[k].default_value=v
 plug(c,g.inputs['Image'],layer.outputs['Image'])
 out=c.nodes.new('NodeGroupOutput');plug(c,out.inputs[0],g.outputs['Image'])
finish()
