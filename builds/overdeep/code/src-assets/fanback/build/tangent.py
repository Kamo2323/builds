# Blender: MikkTSpace tangents for the low mesh, per vertex (vertices are already split at seams)
import sys,os; sys.path.insert(0,os.path.dirname(__file__)); from bl import *
reset(); d=np.load(TMP+'low0.npz'); f=d['f']; o=mesh('d',d['v'],f,d['n']); me=o.data; me.uv_layers.new(name='uv'); me.uv_layers[0].data.foreach_set('uv',d['uv'][f.ravel()].astype(np.float32).ravel()); me.calc_tangents(uvmap='uv')
n=len(me.loops); t=np.empty(n*3,np.float32); s=np.empty(n,np.float32); me.loops.foreach_get('tangent',t); me.loops.foreach_get('bitangent_sign',s); t=t.reshape(-1,3); li=np.empty(n,np.int32); me.loops.foreach_get('vertex_index',li)
T=np.zeros((len(d['v']),3)); S=np.zeros(len(T)); [np.add.at(T[:,i],li,t[:,i]) for i in range(3)]; np.add.at(S,li,s); T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9)
np.savez(TMP+'tan0.npz',t=np.stack([T[:,0],T[:,2],-T[:,1]],1).astype(np.float32),s=np.sign(S).astype(np.float32)); print('tangents ok, mixed signs',int((np.abs(S)/np.maximum(np.bincount(li,minlength=len(T)),1)<.99).sum()))
