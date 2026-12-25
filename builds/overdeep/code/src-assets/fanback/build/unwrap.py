# Blender: unwrap the charts marked by body.py. Packing happens in body.py with xatlas.
import sys,os,time; sys.path.insert(0,os.path.dirname(__file__)); from bl import *
import bmesh
T0=time.time(); reset(); d=np.load(TMP+'charts.npz'); o=mesh('d',d['mv'],d['f']); cc=d['cc']; me=o.data; bpy.context.view_layer.objects.active=o; o.select_set(True)
bm=bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
for e in bm.edges: e.seam=len(set(int(cc[q.index]) for q in e.link_faces))>1
bm.to_mesh(me); bm.free(); me.uv_layers.new(name='uv')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.unwrap(method=argv()[0] if argv() else 'ANGLE_BASED',fill_holes=True,margin=.002)
bpy.ops.object.mode_set(mode='OBJECT'); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); np.savez(TMP+'uv.npz',uv=uv.reshape(-1,2)); print('uv unwrapped',round(time.time()-T0,1),'s')
