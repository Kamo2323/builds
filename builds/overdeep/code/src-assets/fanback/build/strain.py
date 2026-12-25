# measures how far skin edges stretch in every test pose. prints the worst places
import json,numpy as np; from fb import TMP; import poses as PS
def skin(v,wi,ww,names,W,O):
    A=np.zeros((len(names),3,3)); t=np.zeros((len(names),3))
    for i,k in enumerate(names):
        if k in W: A[i]=W[k]@PS.R0[k].T; t[i]=O[k]-A[i]@PS.H[k]
    return sum(ww[:,c:c+1]*(np.einsum('nij,nj->ni',A[wi[:,c]],v)+t[wi[:,c]]) for c in range(wi.shape[1]))
if __name__=='__main__':
    d=np.load(TMP+'/low0.npz'); v,f,wi,ww=d['v'],d['f'],d['wi'],d['ww']; names=[str(q) for q in d['names']]; P=json.load(open('../poses.json')); e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0); l0=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); mid=(v[e[:,0]]+v[e[:,1]])/2; tot=np.zeros(len(e))
    for k in P:
        if k=='rest': continue
        W,O=PS.fk({a:(b if a!='_' else b) for a,b in P[k].items()}); q=skin(v,wi,ww,names,W,O); l=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1); g=l-l0; b=(l>2.2*l0)&(g>.008); tot=np.maximum(tot,np.where(b,g,0)); print(f'{k:9s} edges over 2.2x and 8 mm: {b.sum():4d}   worst growth {g.max()*1e3:.0f} mm')
    b=tot>0; c=np.round(mid[b]/.08).astype(int); u,i=np.unique(c,axis=0,return_inverse=True); n=np.bincount(i.ravel()); w=np.zeros(len(u)); np.maximum.at(w,i.ravel(),tot[b])
    for j in np.argsort(-n*w)[:14]: 
        s=np.where(b)[0][i.ravel()==j]; vv=np.unique(e[s]); bw=np.zeros(len(names)); np.add.at(bw,wi[vv].ravel(),ww[vv].ravel()); o=np.argsort(-bw)[:4]; print(np.round(u[j]*.08,2),'edges',n[j],'worst %.0f mm'%(w[j]*1e3),[names[a] for a in o])
