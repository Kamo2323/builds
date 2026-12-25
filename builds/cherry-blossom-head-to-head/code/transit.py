from core import *
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
R=26.42;L=138;C=2*(L+pi*R)
def route(u):
 u%=C
 if u<L:x,y,a=10.72,u-148,0
 elif u<L+pi*R:
  a=(u-L)/R;x,y=10.72+R*(1-cos(a)),-10+R*sin(a)
 elif u<2*L+pi*R:x,y,a=10.72+2*R,-10-(u-L-pi*R),pi
 else:
  a=pi+(u-2*L-pi*R)/R;x,y=10.72+R*(1-cos(a)),-148+R*sin(a)
 return V((x,y,8.35+(x-10.72)*.427)),a
m=Batch()
samples=560
pts=[route(u) for u in np.linspace(0,C,samples+1)]
def cross(idx,x,z):
 p,a=pts[idx];return p+X*(cos(a)*x)-Y*(sin(a)*x)+Z*z
for j in range(samples):
 profile=[(-.57,-1.266),(-1.28,-.38),(-1.35,-.2),(-1.35,.037),(1.35,.037),(1.35,-.2),(1.28,-.38),(.57,-1.266),(-.57,-1.266)]
 for k,c in enumerate([white,ice,ink,glass,ink,ice,white,jade]):
  a=profile[k];b=profile[k+1]
  m.quad(cross(j,*a),cross(j+1,*a),cross(j+1,*b),cross(j,*b),c)
 if j%2==0:m.bar(cross(j,-1.29,.047),cross(j,1.29,.047),.041,brass,5)
 if j%35==15 and (pts[j][0].x>14 or min(abs(pts[j][0].y-y) for y in [-102,-68,-43])>9.2):
  p,a=pts[j];q=p.copy();q.z=0
  m.tube([q,q+Z*2,p-Z*4,p-Z*.97],[.48,.317,.36,.78],white,12)
  m.bar(p-Z*2.15,p-Z*2.07,.59,gold,10)
for x in [-1.12,1.12]:
 m.tube([cross(j,x,.116) for j in range(samples+1)],.108,white,7)
 m.tube([cross(j,x,.215) for j in range(samples+1)],.034,ice,5)
rail=m.done('Kohaku line')
# Keep a swept corridor clear for the full car width, including its outboard mirrors.
m=Batch()
for j in range(samples+1):
 m.v.extend(cross(j,x,z) for x,z in [(-2,-1.31),(2,-1.31),(2,3.98),(-2,3.98)])
 if j:m.link(j*4-4,j*4,4,ink)
sweep=BVHTree.FromPolygons(m.v,m.f)
def test_buildings():
 bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get()
 tracks=BVHTree.FromObject(rail,dg)
 tested=removed=0;bad=[]
 for o in list(scene.objects):
  if o.type!='MESH' or not o.name.startswith(('Skyline','Hondo','Machiya','Kissaten','Roost','Torii','Taikobashi','Floating garden','Western garden','Mother tree')):continue
  box=[o.matrix_world@V(v) for v in o.bound_box]
  if max(v.x for v in box)<8 or min(v.x for v in box)>66 or max(v.y for v in box)<-179 or min(v.y for v in box)>20 or max(v.z for v in box)<0 or min(v.z for v in box)>35:continue
  tested+=1
  me=o.data;mx=o.matrix_world
  bv=BVHTree.FromPolygons([mx@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
  if tracks.overlap(bv) or sweep.overlap(bv):
   if o.name.startswith(('Hondo','Skyline')):
    bpy.data.objects.remove(o,do_unlink=True);removed+=1
   else:bad.append(o.name)
 print('Rail buildings tested',tested,'excluded',removed,'remaining conflicts',bad,flush=True)
 assert not bad
trains=[]
for j in range(5):
 m=Batch()
 profile=[(-4.21,.85),(-3.89,1),(-3.5,1),(3.39,1),(3.69,.99),(4.16,.85)]
 if j in [0,4]:profile=[(-4.21,.85),(-3.89,1),(-3.5,1),(2,1),(3.1,.98),(4,.93),(4.68,.78),(5.4,.53),(5.9,.26),(6,.01)]
 def shell(y,s,a):
  return V((1.58*s*copysign(abs(cos(a))**.61,cos(a)),y,1.78+(s-1)*.52+1.55*s*copysign(abs(sin(a))**.61,sin(a))))
 for (y,r),(u,s) in zip(profile,profile[1:]):
  for k in range(32):
   a=tau*k/32;b=tau*(k+1)/32
   c=white
   if sin((a+b)*.5)>-.29 and sin((a+b)*.5)<.59 and y<4.59:c=ink
   if k in [18,29]:c=red
   if k in [19,28]:c=ice
   m.quad(shell(y,r,a),shell(y,r,b),shell(u,s,b),shell(u,s,a),c)
 for side in (-1,1):
  for k in range(-3,3):
   y=1.02*k
   m.box((side*1.592,y,1.95),(.065,.911,.86),glass)
   m.box((side*1.634,y,1.68),(.019,.911,.033),glow)
  if j in [0,4]:
   m.tube([(side*1.32,3.17,.92),(side*1.1,4.19,.97),(side*.46,5.68,1.07)],.089,ice)
 m.box((0,-4.18,1.77),(2.54,.12,2.1),ink)
 trains.append(m.done('Tsubasa'))
def express(sec):
 for j,o in enumerate(trains):
  u=L-5.1-(sec-11.5)*C/30+j*8.75
  p,a=route(u)
  o.location=p+Z*.13;o.rotation_euler=(atan(.427*sin(a))*(-1 if j!=4 else 1),0,-a+(pi if j!=4 else 0))
