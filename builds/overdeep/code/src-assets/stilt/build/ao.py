# soft shadowing between toes, in the hip joints and under the mantle: rays from the grid points of every patch against the whole animal
from charts import *; import time; t0=time.time(); S=specs(0); by={}
for c,v,u in S: by.setdefault(c.k,[]).append(patch(c,v,u))
def tri(P,mir=False): q=P.reshape(-1,3)*(V(-1,1,1) if mir else 1); return q,gridmesh(P)
VV=[];FF=[];o=0
def add(P,mir=False):
    global o; q,f=tri(P,mir); VV.append(q);FF.append(f+o);o+=len(q)
for k in ('legF','legB'):
    for p in by[k]: add(p['P']); add(p['P'],True)
for k in ('neck','body'):
    for p in by[k]: add(p['P'])
O={}
def run(k,VQ,FQ,R):
    for i,p in enumerate(by[k]): P=p['P']; a=ao(np.concatenate(VQ),np.concatenate(FQ),(P+p['N']*.012).reshape(-1,3),p['N'].reshape(-1,3),160,R).reshape(P.shape[:2]); a[:,-1]=a[:,0]=(a[:,0]+a[:,-1])/2; O[f'{k}_{i}']=a.astype(np.float32); print(k,i,a.shape,round(float(a.mean()),2),round(float(a.min()),2),round(time.time()-t0,1),flush=True)
for k in ('legF','legB','neck','body'): run(k,VV,FF,3.5)
q=[tri(p['P']) for p in by['low']]; n=np.cumsum([0]+[len(x[0]) for x in q]); run('low',[x[0] for x in q],[x[1]+n[i] for i,x in enumerate(q)],1.1); np.savez(TMP+'/ao.npz',**O)
