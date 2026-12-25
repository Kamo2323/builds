from core import *
from mathutils.bvhtree import BVHTree
def run(path,update):
 import tea,life,district
 dynamic=set([tea.drop,*life.drifts,*district.trains])
 for p,kids,*_ in life.birds:dynamic.update([p,*kids])
 for a,b,c,*_ in life.fish:dynamic.update([a,b,c])
 update(0);bpy.context.view_layer.update()
 allgeo=[o for o in scene.objects if o.type in {'MESH','FONT'}]
 # Keep only solids within the shot's swept box. Each local BVH is shared by its instances.
 geo=[];cache={}
 P=path[:,:3];span=np.minimum(P[1:],P[:-1]);end=np.maximum(P[1:],P[:-1])
 mins=span.min(axis=0);maxs=end.max(axis=0)
 def box(o):
  pts=np.array([o.matrix_world@V(v) for v in o.bound_box])
  return pts.min(axis=0),pts.max(axis=0)
 for o in allgeo:
  if o in dynamic:continue
  lo,hi=box(o)
  if (lo>maxs+1).any() or (hi<mins-1).any():continue
  geo.append((o,lo,hi))
 lo=np.array([a for _,a,b in geo]);hi=np.array([b for _,a,b in geo])
 best={};contacts=[];epsilon=.035
 def test(o,A,B,k,mx,last=None):
  if o.hide_render:return
  scale=min(abs(q) for q in mx.to_scale())
  if scale<.00001:return
  key=o.data.name
  if key not in cache:cache[key]=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
  bv=cache[key];inv=mx.inverted()
  a=(last.inverted() if last is not None else inv)@A;b=inv@B;d=b-a
  hit=bv.ray_cast(a,d,d.length)[0] if d.length else None
  if hit is not None:contacts.append((k,o.name,'intersection'))
  # Bound distance to the entire segment by adaptively subdividing near geometry.
  def probe(a,b):
   r=(a-b).length*.5
   p=(a+b)*.5
   h=bv.find_nearest(p,r+max(.18,epsilon)/scale)
   if h[0] is None:return
   dist=h[3]*scale
   if dist<best.get(o.name,(999,0))[0]:best[o.name]=(round(dist,5),k)
   if dist<epsilon:contacts.append((k,o.name,round(dist,4)))
   elif dist<=epsilon+r*scale and r*scale>.00015:
    probe(a,p);probe(p,b)
  probe(a,b)
 dynbounds={o:(V(o.bound_box[0]).lerp(V(o.bound_box[6]),.5),(V(o.bound_box[0])-V(o.bound_box[6])).length*.5) for o in dynamic}
 def tr(o):
  m=Matrix.LocRotScale(o.location,o.rotation_euler,o.scale)
  return tr(o.parent)@m if o.parent else m
 prev={o:tr(o) for o in dynamic if not o.hide_render}
 for k in range(900):
  A=V(P[k]);B=V(P[k+1])
  for idx in np.where(((lo<=end[k]+.2)&(hi>=span[k]-.2)).all(axis=1))[0]:
   o=geo[idx][0];test(o,A,B,k,o.matrix_world)
  for j in range(1,5):
   for mod in (tea,life,district):mod.animate((k+j/4)/30)
   U1=A.lerp(B,(j-1)/4);U2=A.lerp(B,j/4)
   for o,(center,r) in dynbounds.items():
    if o.hide_render:
     prev.pop(o,None);continue
    mx=tr(o);old=prev.get(o,mx);prev[o]=mx
    if min(old.to_scale())<.00001:continue
    if (mx@center-U1).length<r*max(mx.to_scale())+(U1-U2).length+(mx@center-old@center).length+.2:
     test(o,U1,U2,k,mx,old)
 print('Geometry',len(allgeo),'instances,',len(cache),'BVHs tested')
 print('Closest',sorted(best.items(),key=lambda x:x[1][0])[:16])
 print('Contacts',len(contacts),contacts[:30])
 print('Frames',len(set(i for i,_,_ in contacts)),'of 900 within',epsilon,'m or intersecting')
 print('Loop pose max difference',np.max(np.abs(path[0]-path[900])))
 assert not contacts
