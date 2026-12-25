# Blender: collapse the dense mesh. args: triangle target
import sys,os; sys.path.insert(0,os.path.dirname(__file__)); from bl import *
a=argv(); reset(); d=np.load(TMP+'dense.npz'); o=mesh('d',d['v'],d['f']); bpy.context.view_layer.objects.active=o; n=int(a[0])
m=o.modifiers.new('t','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='t'); k=len(o.data.polygons); m=o.modifiers.new('d','DECIMATE'); m.ratio=n/k; bpy.ops.object.modifier_apply(modifier='d')
me=o.data; v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); f=np.empty(len(me.polygons)*3,np.int32); me.polygons.foreach_get('vertices',f)
np.savez(TMP+'dec0.npz',v=np.stack([v[:,0],v[:,2],-v[:,1]],1),f=f.reshape(-1,3)); print('decimated',k,'->',len(me.polygons))
