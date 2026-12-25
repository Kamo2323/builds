# Blender: LOD1 body from LOD0, keeps UVs and weights. args: triangles
import sys,os; sys.path.insert(0,os.path.dirname(__file__)); from bl import *
reset(); d=np.load(TMP+'low0.npz'); f=d['f']; v=d['v']; key,inv=np.unique(np.round(v,5),axis=0,return_inverse=True); inv=inv.ravel(); first=np.zeros(len(key),int); first[inv]=np.arange(len(v)); g=inv[f].astype(np.int32); ok=(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,2]!=g[:,0]); g=g[ok]; f=f[ok]
o=mesh('d',v[first],g); me=o.data; me.uv_layers.new(name='uv'); me.uv_layers[0].data.foreach_set('uv',d['uv'][f.ravel()].astype(np.float32).ravel()); names=list(d['names']); [o.vertex_groups.new(name=str(n)) for n in names]
wi,ww=d['wi'][first],d['ww'][first]
for c in range(4):
    for i,(a,w) in enumerate(zip(wi[:,c].tolist(),ww[:,c].tolist())):
        if w>.002: o.vertex_groups[a].add([i],w,'ADD')
bpy.context.view_layer.objects.active=o; m=o.modifiers.new('d','DECIMATE'); m.ratio=int(argv()[0])/len(g); m.use_collapse_triangulate=True; bpy.ops.object.modifier_apply(modifier='d'); me=o.data
n=len(me.vertices); V=np.empty(n*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); F=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',F); u=np.empty(len(F)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,2)
W=np.zeros((n,len(names)),np.float32)
for x in me.vertices:
    for q in x.groups: W[x.index,q.group]=q.weight
k=np.unique(np.c_[F,np.round(u*65536).astype(np.int64)],axis=0,return_index=True,return_inverse=True); s=F[k[1]]; t=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,t,1); w/=w.sum(1,keepdims=True)
N=np.empty(n*3,np.float32); me.vertices.foreach_get('normal',N); N=N.reshape(-1,3); G=lambda a:np.stack([a[:,0],a[:,2],-a[:,1]],1)
np.savez(TMP+'dec1.npz',v=G(V)[s],n=G(N)[s],uv=u[k[1]],f=k[2].reshape(-1,3).astype(np.int32),wi=t[s],ww=w[s]); print('lod1 body',len(F)//3)
