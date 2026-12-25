# assembles the skinned game meshes: skin of the low atlas, skin of the high atlas, sheets
from charts import *
def stitch(r0,r1):
    """triangles between a coarse row (n+1) and a fine row (2n+1)"""
    f=[]
    for i in range(len(r0)-1): a,b=r0[i],r0[i+1]; c,d,e=r1[2*i:2*i+3]; f+=[[a,c,d],[a,d,b],[b,d,e]]
    return f
class Out:
    def __init__(s): s.v=[];s.n=[];s.t=[];s.uv=[];s.c=[];s.W=[];s.f=[];s.o=0
    def add(s,P,N,T,w,uv,col,W,f): s.v.append(P);s.n.append(N);s.t.append(np.c_[T,np.full(len(P),w)]);s.uv.append(uv);s.c.append(col);s.W.append(W);s.f.append(np.asarray(f)+s.o);s.o+=len(P)
    def done(s):
        W=np.concatenate(s.W); top=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,top,1); w/=np.maximum(w.sum(1,keepdims=True),1e-9); top=np.where(w>0,top,0); return dict(v=np.concatenate(s.v),n=np.concatenate(s.n),t=np.concatenate(s.t),uv=np.concatenate(s.uv),c=np.concatenate(s.c),j=top,w=w,f=np.concatenate(s.f))
def build_mesh(lod):
    S=specs(lod); lowO,hiO,shO=Out(),Out(),Out(); by={}
    for c,v,u in S: by.setdefault(c.k,[]).append(patch(c,v,u))
    M=V(-1,1,1)
    for k,pp in by.items():
        P=np.concatenate([p['P'].reshape(-1,3) for p in pp]); N=np.concatenate([p['N'].reshape(-1,3) for p in pp]); T=np.concatenate([p['T'].reshape(-1,3) for p in pp]); uv=np.concatenate([p['uv'].reshape(-1,2) for p in pp]); a=np.concatenate([p['a'].ravel() for p in pp]); w=pp[0]['w']; f=[gridmesh(pp[0]['P'])]; n0=pp[0]['P'].shape[0]*pp[0]['P'].shape[1]
        if len(pp)==2: # the finer patch takes over: weld its first row to the coarse one
            r,c=pp[1]['P'].shape[:2]; c0=pp[0]['P'].shape[1]; g=gridmesh(pp[1]['P']); f.append(g+n0); i0=np.arange(c)+n0; e=i0[::2]; b=np.arange(c0)+n0-c0; P[e]=P[b]; N[i0[::2]]=N[b]=nrm(N[b]+N[e]); mid=i0[1::2]; P[mid]=(P[e[:-1]]+P[e[1:]])/2; N[mid]=nrm(N[e[:-1]]+N[e[1:]]); T[e]=T[b]
        f=np.concatenate(f)
        if k=='low':
            for g in 'FB':
                an=LEG[g][3]
                for s,m in (('L',1),('R',-1)): Q=(P+V(an[0],0,an[2]))*V(m,1,1); W=np.zeros((len(P),len(BN))); legw(W,s+g,g,np.where(a<3,P[:,1],a),Q,m); lowO.add(Q,N*V(m,1,1),T*V(m,1,1),w*m,uv,col(len(P)),W,f if m>0 else f[:,::-1])
        elif k[:3]=='leg':
            g=k[3]
            for s,m in (('L',1),('R',-1)):
                Q=P*V(m,1,1); W=np.zeros((len(P),len(BN))); Wb=np.zeros_like(W); legw(W,s+g,g,a,Q,m); bodyw(Wb,Q); b=seg(a,31.5,33.0)[:,None]; hiO.add(Q,N*V(m,1,1),T*V(m,1,1),w*m,uv,col(len(P)),W*(1-b)+Wb*b,f if m>0 else f[:,::-1])
        elif k=='neck':
            W=np.zeros((len(P),len(BN))); bodyw(W,P); W2=np.zeros_like(W); tau=neckw(W2,P,np.ones(len(P))); b=seg(a,.10,.20)[:,None]; hiO.add(P,N,T,w,uv,col(len(P),np.clip(np.where(a>1,1,a),0,1)),W*(1-b)+W2*b,f)
        else: W=np.zeros((len(P),len(BN))); bodyw(W,P); hiO.add(P,N,T,w,uv,col(len(P)),W,f)
    eyes(hiO,lod)
    for i,s in enumerate(cloth.sheets(lod)):
        P=s['P']; r,c=P.shape[:2]; N=gridnormal(P,False); T=nrm(np.gradient(P,axis=1)); T=nrm(T-N*(T*N).sum(-1,keepdims=True)); W=np.zeros((r*c,len(BN))); q=P.reshape(-1,3); 
        if s['bone']=='mantle': root=np.repeat(P[:1],r,0).reshape(-1,3); z=root[:,2]; ch=seg(z,.2,3.2); ru=seg(-z,.2,3.2); W[:,IX['chest']]=ch; W[:,IX['rump']]=ru; W[:,IX['body']]=1-ch-ru
        elif s['bone']=='neck': bodyw(W,q); W2=np.zeros_like(W); neckw(W2,q,np.ones(len(q))); tau=np.linspace(0,1,r)[:,None].repeat(c,1).ravel(); b=seg(tau,.08,.2)[:,None]; W=W*(1-b)+W2*b
        else: W[:,IX[s['bone']]]=1
        shO.add(q,N.reshape(-1,3),T.reshape(-1,3),1.,s['uv'].reshape(-1,2),col(len(q),np.repeat(np.linspace(0,1,r),c),s['hang'].ravel(),(i*.137+.11)%1),W,gridmesh(P))
    return dict(low=lowO.done(),high=hiO.done(),sheet=shO.done())
EYE=[V(.445,.17,.40),.215]                       # in head space: right, up, forward, and the radius
def eyes(O,lod):
    """a ball that looks out and a little down, with a heavy upper lid and a thin lower one"""
    e0,R=EYE
    for m in (1,-1):
        X=V(m,1,1); c=hx(e0*X); fw=nrm(HR.T@(V(.90,-.12,.36)*X)); up=nrm(HR.T@V(0,1,.05)); up=nrm(up-fw*(up@fw)); rt=np.cross(up,fw); nr,nc=((9,18),(4,8))[lod]; f=lambda r,a:(rt*np.cos(a)[...,None]+up*np.sin(a)[...,None])*np.sin(r)[...,None]+fw*np.cos(r)[...,None]
        r,a=np.meshgrid(np.linspace(.02,1.75,nr),np.linspace(0,2*np.pi,nc+1),indexing='ij'); d=f(r,a); P=c+d*R; N=nrm(d+fw*0); s=np.minimum(np.sin(np.minimum(r,np.pi/2)),1); uv=np.stack([2730+260+s*np.cos(a)*252,1620+260-s*np.sin(a)*252],-1)/A
        def put(P,N,uv):
            q=P.reshape(-1,3); n=N.reshape(-1,3); g=gridmesh(P); F0=np.cross(q[g[:,1]]-q[g[:,0]],q[g[:,2]]-q[g[:,0]]); g=g if (F0*n[g[:,0]]).sum()>0 else g[:,::-1]; W=np.zeros((len(q),len(BN))); W[:,IX['head']]=1; T=nrm(np.cross(up,n)+1e-6); O.add(q,n,T,1.,uv.reshape(-1,2),col(len(q)),W,g)
        put(P,N,uv)
        for sg,op,th_ in ((1,.40,.055),(-1,-.62,.040)): # lids: bands that wrap the ball, thick at the edge
            k,j=((8,16),(3,8))[lod]; h,b=np.meshgrid(np.linspace(0,1,k),np.linspace(-1.42,1.42,j+1),indexing='ij'); el=(op*np.cos(b)**.8+(1.65*sg-op*np.cos(b)**.8)*h); d=nrm((rt*np.sin(b)[...,None]+fw*np.cos(b)[...,None])*np.cos(el)[...,None]+up*np.sin(el)[...,None]); rad=R*(1.03+th_*4*np.sin(np.pi*np.clip(h*1.5+.12,0,1))**.7*np.cos(b)**.5-.35*sst(.55,1.,h)-.0); P=c+d*rad[...,None]; N=gridnormal(P,False); N=N*np.sign((N*d).sum(-1,keepdims=True)); put(P,N,np.stack([2730+260+b/1.42*240,2160+20+h*480],-1)/A)
def col(n,r=0,g=0,b=0,a=1): return np.stack([np.broadcast_to(np.asarray(x,float),(n,)) for x in (r,g,b,a)],1)
if __name__=='__main__':
    for l in (0,1):
        m=build_mesh(l); print('lod',l,{k:(len(x['v']),len(x['f'])) for k,x in m.items()},sum(len(x['f']) for x in m.values())); np.savez(TMP+f'/mesh{l}.npz',**{f'{k}_{q}':z for k,x in m.items() for q,z in x.items()})
