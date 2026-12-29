"""Old courtyard tree. Trunk and limbs come from Poly Haven's jacaranda_tree (CC0), thinned for distance.
The leaf places are sampled from its crown. Writes assets_windows/tree.npz. Metres, Z up, scale 1 is 19 m high."""
import json,numpy as np,time
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
t0=time.time(); p=Path('downloads/windows/jacaranda_tree'); d=json.loads((p/'jacaranda_tree.gltf').read_text()); buf=np.memmap(p/'jacaranda_tree.bin',np.uint8,'r')
def acc(i):
    a=d['accessors'][i]; b=d['bufferViews'][a['bufferView']]; n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; t={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']]
    o=b.get('byteOffset',0)+a.get('byteOffset',0); return np.frombuffer(buf[o:o+a['count']*n*np.dtype(t).itemsize],t).reshape(-1,n)
part={d['materials'][q['material']]['name'].split('_')[-1]:q for q in d['meshes'][0]['primitives']}
def zup(v): return np.stack((v[:,0],-v[:,2],v[:,1]),1)
def load(n): q=part[n]; return zup(acc(q['attributes']['POSITION'])),acc(q['attributes']['TEXCOORD_0']),acc(q['indices']).reshape(-1,3).astype(np.int64)
def weld(v,f,cell):
    k=np.round(v/cell).astype(np.int64); _,first,inv=np.unique(k[:,0]*73856093^k[:,1]*19349663^k[:,2]*83492791,return_index=True,return_inverse=True)
    n=len(first); s=np.zeros((n,3)); np.add.at(s,inv,v); c=np.bincount(inv,minlength=n)[:,None]; g=inv[f]
    ok=(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,0]!=g[:,2]); g=g[ok]; _,u=np.unique(np.sort(g,1),axis=0,return_index=True); return s/c,g[u],first
v,uv,f=load('trunk'); tv,tf,first=weld(v,f,.07); tuv=uv[first]; print('trunk',len(tv),len(tf),round(time.time()-t0,1))
v,uv,f=load('branches'); wv,wf,_=weld(v,f,.0008)
n=len(wv); e=np.concatenate((wf[:,:2],wf[:,1:])); _,lab=connected_components(coo_matrix((np.ones(len(e),np.int8),(e[:,0],e[:,1])),shape=(n,n)),directed=False)
m=lab.max()+1; lo=np.full((m,3),9e9); hi=-lo; np.minimum.at(lo,lab,wv); np.maximum.at(hi,lab,wv); size=np.linalg.norm(hi-lo,axis=1); cnt=np.bincount(lab); fl=lab[wf[:,0]]; tri=np.bincount(fl,minlength=m)
print('branch parts',m,'size quantiles',np.quantile(size,[.5,.9,.99,1]).round(2),round(time.time()-t0,1))
for lim in (.8,1.5,2.5,4): print(lim,'parts',(size>lim).sum(),'triangles',tri[size>lim].sum())
np.savez('work/windows/jac_tmp.npz',wv=wv.astype(np.float32),wf=wf.astype(np.int32),lab=lab.astype(np.int32),size=size.astype(np.float32),tv=tv.astype(np.float32),tf=tf.astype(np.int32),tuv=tuv)
v,_,_=load('leaves'); q=v[::7]
for c in (.5,.7,.9):
    k=np.unique(np.floor(q/c).astype(int),axis=0,return_counts=True); print('leaf cells',c,len(k[0]),'counts',np.quantile(k[1],[.1,.5,.9]))
print(round(time.time()-t0,1),'s')
