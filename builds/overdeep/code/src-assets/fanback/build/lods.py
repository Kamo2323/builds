# gathers body, fins, teeth, claws, eyes into two LOD meshes with weights, and writes the bone table
import json,sys; from body import *; import parts as PT
from scipy.spatial import cKDTree
m,info=build(); d=np.load(TMP+'/low0.npz'); names=[str(n) for n in d['names']]; out={}
for lod in (0,1):
    L,R=PT.export(m,info,lod); BN=bones(R)
    if lod==0: v,f,n,uv,wi,ww=[d[k] for k in ('v','f','n','uv','wi','ww')]
    else: z=np.load(TMP+'/dec1.npz'); v,f,n,uv,wi,ww=[z[k] for k in ('v','f','n','uv','wi','ww')]
    for b in BN: 
        if b not in names: names.append(b)
    V_,F_,N_,U_,WI,WW,M_=[v],[f],[n],[uv],[wi],[ww],[np.zeros(len(f),int)]; o=len(v)
    for pv,pf,pu,pn,mat,b,w in L:
        t=np.concatenate([pf[:,[0,1,2]],pf[:,[0,2,3]]]) if pf.shape[1]==4 else pf; a=pv[t]; t=t[np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)>1e-12]
        # winding must agree with the vertex normals
        a=pv[t]; g=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); flip=((g*pn[t].sum(1)).sum(1)<0); t[flip]=t[flip][:,::-1]
        V_.append(pv);F_.append(t+o);N_.append(pn);U_.append(pu);M_.append(np.full(len(t),mat)); ix=np.vectorize(names.index)(b); q=np.zeros((len(pv),4),int); q[:,:2]=ix; ws=np.zeros((len(pv),4)); ws[:,:2]=w; WI.append(q);WW.append(ws); o+=len(pv)
    fa=np.concatenate(F_); ma=np.concatenate(M_); va=np.concatenate(V_); _,w1=np.unique(np.round(va,6),axis=0,return_inverse=True); q=np.sort(w1.ravel()[fa],1); _,first=np.unique(q,axis=0,return_index=True); ok=np.zeros(len(fa),bool); ok[first]=True; ok&=(q[:,0]!=q[:,1])&(q[:,1]!=q[:,2]); F_=[fa[ok]]; M_=[ma[ok]]; print('dropped doubled or empty triangles',int((~ok).sum()))
    out.update({f'{lod}_v':np.concatenate(V_),f'{lod}_f':np.concatenate(F_).astype(np.int32),f'{lod}_n':np.concatenate(N_),f'{lod}_uv':np.concatenate(U_),f'{lod}_mat':np.concatenate(M_),f'{lod}_wi':np.concatenate(WI),f'{lod}_ww':np.concatenate(WW)}); k=np.concatenate(M_); print('lod',lod,'tris',len(k),dict(skin=int((k==0).sum()),fin=int((k==1).sum()),eye=int((k==2).sum()),teeth=int((k==3).sum())))
for lod in (0,1): out[f'{lod}_names']=np.array(names)
np.savez(TMP+'/lods.npz',**out); json.dump({k:[list(map(float,h)),list(map(float,t)),p,list(map(float,x))] for k,(h,t,p,x) in BN.items()},open(TMP+'/bones.json','w')); print('bones',len(BN))
