# barnacles and small plants on the lower legs and feet. They sit where the painted moss is, and move with the skin under them
from charts import *; from PIL import Image
Y0,Y1=(3972+4)/A,(A-3)/A; SH=[]
im=np.load(TMP+'/tex_low_c.npy',mmap_mode='r'); IW=im.shape[0]
def shell(P,N,r,h,rg,ns,lod):
    """a ribbed crater: wall, rolled rim, dark well"""
    a=rg.random()*7; e=nrm(np.cross(N,V(np.sin(a),.3,np.cos(a)))); b=np.cross(N,e); N=nrm(N+e*rg.normal(0,.18)+b*rg.normal(0,.18)); t=np.linspace(0,2*np.pi,ns+1); wob=1+.13*np.sin(t*3+a)+.08*np.sin(t*5+2*a); prof=[(1.12,-.25,.98),(.86,.38,.55),(.56,.96,.10),(.46,1.0,.02)] if lod==0 else [(1.12,-.2,.98),(.55,1.,.05)]
    G=np.stack([P+(e*np.cos(t)[:,None]+b*np.sin(t)[:,None])*(r*q*wob)[:,None]+N*(h*y) for q,y,_ in prof]); u0=rg.random()*.68; U=np.stack([np.stack([u0+.2*t/(2*np.pi),0*t+Y0+(Y1-Y0)*v],-1) for _,_,v in prof]); n=gridnormal(G); 
    if ((n[0]*(G[0]-P)).sum(-1)).mean()<0: n=-n
    T=np.repeat((-e*np.sin(t)[:,None]+b*np.cos(t)[:,None])[None],len(prof),0); f=gridmesh(G); q=G.reshape(-1,3); nn=n.reshape(-1,3); F0=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]]); f=f if (F0*nn[f[:,0]]).sum()>0 else f[:,::-1]
    # the well
    w=np.stack([G[-1],P+(G[-1]-P)*.7-N*h*.15+0*G[-1]]) if lod==0 else G[-1:]; c=(P+N*h*.18)[None]; q2=np.r_[w.reshape(-1,3),c]; m=len(q); f2=[]; k=ns+1
    if lod==0: g=gridmesh(w); f2+=[*g]; o=k
    else: o=0
    f2+=[[o+i,o+i+1,len(q2)-1] for i in range(ns)]; f2=np.array(f2); n2=np.repeat(N[None],len(q2),0); F1=np.cross(q2[f2[:,1]]-q2[f2[:,0]],q2[f2[:,2]]-q2[f2[:,0]]); s=(F1@N); f2=np.where((s>0)[:,None],f2,f2[:,::-1]); 
    return np.r_[q,q2],np.r_[nn,n2],np.r_[T.reshape(-1,3),np.repeat(e[None],len(q2),0)],np.r_[U.reshape(-1,2),np.repeat(V(.985,(Y0+Y1)/2)[None],len(q2),0)],np.r_[f,f2+m]
def frond(P,N,kind,L,rg):
    """two crossed curved strips"""
    o=[]; a0=rg.random()*np.pi; up=nrm(N*.75+V(0,.8,0)+rg.normal(0,.22,3)); e0=nrm(np.cross(up,V(np.sin(a0),.1,np.cos(a0)))); 
    for k in range(2):
        e=e0 if k==0 else nrm(np.cross(up,e0)); d=np.cross(e,up); s=np.linspace(0,1,4); w=L*.30; c=P-up*.03+up*(L*s*(1-.12*s))[:,None]+d*(L*.30*s**2*rg.uniform(-1,1))[:,None]+V(0,-1,0)*(L*.10*s**2)[:,None]; G=np.stack([c-e*w/2,c+e*w/2],1); u=np.array([.02,.98]); uv=np.stack(np.broadcast_arrays((kind+u)[None]/4,(1-s)[:,None]),-1); n=nrm(np.repeat((d*.5+up)[None],8,0)); o.append((G.reshape(-1,3),n,np.repeat(e[None],8,0),uv.reshape(-1,2),gridmesh(G),s.repeat(2)))
    return o
C=charts()['low']; Z=[dict(np.load(TMP+f'/mesh{l}.npz')) for l in (0,1)]
def places(leg):
    """barnacle colonies and plant roots in leg space"""
    rg=np.random.default_rng(77+leg); v=np.linspace(.01,.90,700); u=np.linspace(0,1,241)[:-1]; P,N=C.base(v,u); D_,M,a,t=relief(C,P,N,v,u,False); P=P+N*D_[...,None]; px=im[np.clip(((C.y+v*(C.h-1))/A*IW).astype(int),0,IW-1)[:,None],np.clip((u*(C.w-1)/A*IW).astype(int),0,IW-1)[None]].astype(int); green=np.clip((px[...,1]-px[...,0])/40.,0,1)*(P[...,1]>.22)
    y=P[...,1]; pad=M.get('pad',y*0); f=P.reshape(-1,3); fn=N.reshape(-1,3); B=[]; area=np.linalg.norm(np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)),axis=-1)
    w=(area*sst(.25,.6,y)*sst(6.8,2.0,y)*(pad<.1)*sst(-.2,.2,N[...,1]+.35)*sst(-.05,.35,noise(P,.9,3,seed=300+leg))*sst(2.75,3.3,np.abs(y-2.3)+2.75)).ravel(); cen=rg.choice(len(f),13,p=w/w.sum()); tr=cKDTree(f); T=[]
    for c in cen:
        rad=rg.uniform(.12,.34); idx=np.array(tr.query_ball_point(f[c],rad)); 
        for i in rg.permutation(idx)[:rg.integers(5,16)]:
            r=rg.uniform(.022,.060)*(1.25-.6*np.linalg.norm(f[i]-f[c])/rad)
            if all(np.linalg.norm(f[i]-q[0])>(r+q[2])*.95 for q in B): B.append((f[i],fn[i],r,r*rg.uniform(.8,1.35)))
    w=(area*green*sst(-.2,.3,N[...,1]+.25)).ravel()+1e-12; L=[(f[i],fn[i],int(rg.choice(4,p=[.24,.34,.2,.22])),rg.uniform(.16,.42)*(1.2 if y.ravel()[i]<1.4 else .8)) for i in rg.choice(len(f),46,p=w/w.sum())]; return B,L,rg
o=[{},{}]; cnt=[]
ACC=[{k:[[] for _ in range(8)] for k in ('barn','plant')} for _ in (0,1)]
def push(l,kind,q,n,T,uv,f,c,off,m,near_,j,w):
    L=ACC[l][kind]; b=sum(len(x) for x in L[0]); X=V(m,1,1); L[0].append((q+off)*X); L[1].append(n*X); L[2].append(np.c_[T*X,np.full(len(q),float(m))]); L[3].append(uv); L[4].append(c); L[5].append(np.repeat(j[None],len(q),0)); L[6].append(np.repeat(w[None],len(q),0)); L[7].append((f if m>0 else f[:,::-1])+b)
trees=[cKDTree(z['low_v']) for z in Z]
for leg,(g,m) in enumerate((('F',1),('B',1),('F',-1),('B',-1))):
    B,L,rg=places(leg); an=LEG[g][3]; off=V(an[0],0,an[2]); cnt.append((len(B),len(L)))
    for i,(P,N,r,h) in enumerate(B):
        for l in (0,1):
            if l and r<.045: continue
            _,k=trees[0].query((P+off)*V(m,1,1)); q,n,T,uv,f=shell(P,N,r*(1.15 if l else 1),h,np.random.default_rng(i+leg*999),(9 if r>.05 else 7 if r>.036 else 6) if l==0 else 5,l if r>.030 else 1); push(l,'barn',q,n,T,uv,f,np.tile([0,0,rg.random(),1.],(len(q),1)),off,m,k,Z[0]['low_j'][k],Z[0]['low_w'][k])
    for i,(P,N,kd,Ln) in enumerate(L):
        _,k=trees[0].query((P+off)*V(m,1,1)); fr=frond(P,N,kd,Ln,rg); ph=rg.random()
        for l in (0,1):
            for q,n,T,uv,f,s in (fr if l==0 else (fr[:1] if i%2==0 else [])): push(l,'plant',q,n,T,uv,f,np.stack([s,s*.35,0*s+ph,0*s+1],-1),off,m,k,Z[0]['low_j'][k],Z[0]['low_w'][k])
for l in (0,1):
    d={f'{k}_{q}':np.concatenate(ACC[l][k][i]) for k in ACC[l] for i,q in enumerate(('v','n','t','uv','c','j','w','f'))}; np.savez(TMP+f'/garden{l}.npz',**d); print('lod',l,{k:len(d[k+'_f']) for k in ('barn','plant')})
print('barnacles, plants per leg',cnt)
