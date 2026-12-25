# Builds every part of the animal at two levels of detail. Each vertex: rest position, normal, uv, and bind = [frame, jaw, flutter, phase].
from shape import *
# ---- frames: [name, first, count]. A vertex sits between two frames of one chain.
CH={'body':(0,64),'WL':(64,16),'WR':(80,16),'PL':(96,8),'PR':(104,8),'FL':(112,8),'FR':(120,8),'EL':(128,1),'ER':(129,1),'col':(130,12),'rope':(142,50)}; NF=192
bf=lambda s:np.clip((np.asarray(s,float)+4)/212*63,0,62.999)          # body frame number for a station s
ATL=4096.                                                             # fin atlas, regions in texels: x0 y0 x1 y1
R={'wing':(0,0,4096,1536),'dors1':(0,1536,4096,1920),'dors2':(0,1920,4096,2304),'fluke':(0,2304,2048,3328),'mouth':(2048,2304,3072,3328),'teth':(3072,2304,4096,3328),'frill':(0,3328,1024,3712),'baleen':(0,3712,1024,4096),'eye':(1024,3328,1536,3840),'fila':(1024,3840,2048,4096),'weed':(1536,3328,2048,3840),'barn':(2048,3328,2560,3840),'rope':(2048,3840,3072,4096),'spare':(2560,3328,4096,3840)}
def ruv(k,u,v,pad=3): x0,y0,x1,y1=R[k]; return np.stack([(x0+pad+(x1-x0-2*pad)*np.clip(u,0,1))/ATL,(y0+pad+(y1-y0-2*pad)*np.clip(v,0,1))/ATL],-1)
class Part:
    def __init__(s): s.p=[];s.n=[];s.t=[];s.b=[];s.i=[];s.c=0
    def add(s,p,n,t,b,i):
        p=np.asarray(p,float).reshape(-1,3); s.p.append(p); s.n.append(nrm(np.asarray(n,float).reshape(-1,3))); s.t.append(np.asarray(t,float).reshape(-1,2)); s.b.append(np.broadcast_to(np.asarray(b,float).reshape(-1,4),(len(p),4))); s.i.append(np.asarray(i).reshape(-1,3)+s.c); s.c+=len(p)
    def grid(s,P,t,b,N=None,flip=False,mask=None):
        n,m=P.shape[:2]; N=gridn(P) if N is None else N; a=np.arange(n*m).reshape(n,m); q=np.stack([a[:-1,:-1],a[1:,:-1],a[1:,1:],a[:-1,1:]],-1).reshape(-1,4); 
        if mask is not None: q=q[mask.reshape(-1)]
        f=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); 
        if flip: f=f[:,::-1]; N=-N
        s.add(P,N,t,np.broadcast_to(b,P.shape[:2]+(4,)),f)
    def get(s):
        p,n,t,b,i=[np.concatenate(q) for q in (s.p,s.n,s.t,s.b,s.i)]; a,c,d=p[i[:,0]],p[i[:,1]],p[i[:,2]]; k=np.linalg.norm(np.cross(c-a,d-a),axis=1)>1e-7; i=i[k]; a,c,d=p[i[:,0]],p[i[:,1]],p[i[:,2]]; w=(np.cross(c-a,d-a)*(n[i[:,0]]+n[i[:,1]]+n[i[:,2]])).sum(1)<0; i[w]=i[w][:,::-1]     # winding follows the normals
        u,j=np.unique(i,return_inverse=True); return dict(p=p[u].astype(F),n=n[u].astype(F),t=t[u].astype(F),b=b[u].astype(F),i=j.reshape(-1,3).astype(np.uint32))
def bnd(f,jaw=0,fl=0,ph=0): return np.stack(np.broadcast_arrays(*[np.asarray(q,float) for q in (f,jaw,fl,ph)]),-1)
# ---------------- the skin
def rows(lod):
    a,b=V_of(SM),V_of(183); e=V_of(ES)
    if lod: head=np.linspace(0,a,62); bd=np.linspace(a,b,70)
    else:
        w=np.linspace(0,a,2000); den=1+1.3*ga(w-e,4.2)+.6*ga(w-V_of(46),10)+1.2*ga(w,3); c=np.r_[0,np.cumsum((den[1:]+den[:-1])/2)]; head=np.interp(np.linspace(0,c[-1],190),c,w); bd=np.linspace(a,b,150)
    return head,bd
def cols(up,lod):
    n=21 if lod else 58
    if lod: return np.linspace(-1,1,n)
    k=np.linspace(-1,1,2000); den=1+(1.3*ga(np.abs(k)-EU,.09) if up else 0)+.8*ga(np.abs(k)-1,.05); c=np.r_[0,np.cumsum((den[1:]+den[:-1])/2)]; return np.interp(np.linspace(0,c[-1],n),c,k)
def skin(H,B,lod):
    hv,bv=rows(lod); vv=np.r_[hv,bv[1:]]; s=s_of(vv); s[0]=.004; nh=len(hv); cu={k:cols(k,lod) for k in (True,False)}
    # fine normals, both sheets as one ring so the side line is smooth behind the mouth
    D={}
    for up in (True,False):
        fu=np.linspace(-1,1,201); P=surf(s,fu,up); N=gridn(P)*(1 if up else -1); D[up]=(fu,P,N)
    for e in (0,-1): 
        a,b=D[True][2][:,e],D[False][2][:,e]; k=sst(MO-1,MO+1.5,s)[:,None]; m=nrm(a+b); D[True][2][:,e]=nrm(lerp(a,m,k)); D[False][2][:,e]=nrm(lerp(b,m,k))
    if not lod: np.savez(TMP+'/skinrows.npz',vv=vv,s=s,**{f'u{int(k)}':cu[k] for k in cu},**{f'N{int(k)}':nrm(np.stack([np.stack([np.interp(cu[k],D[k][0],D[k][2][i,:,c]) for c in range(3)],-1) for i in range(len(s))])) for k in cu})
    for up in (True,False):
        fu,P,N=D[up]; u=cu[up]; Pi=np.stack([np.stack([np.interp(u,fu,P[i,:,c]) for c in range(3)],-1) for i in range(len(s))]); Ni=nrm(np.stack([np.stack([np.interp(u,fu,N[i,:,c]) for c in range(3)],-1) for i in range(len(s))]))
        S2=np.broadcast_to(s[:,None],Pi.shape[:2]); tu=(.5+.25*u if up else (.0-.25*u))     # across the texture: dorsal middle .5, belly middle 0 and 1
        J=jawk(S2,Pi[...,1],up); b=bnd(bf(100-Pi[...,2]),J,0,0)
        for part,sl,v0,v1 in ((H,slice(0,nh),0,V_of(SM)),(B,slice(nh-1,None),V_of(SM),V_of(183))):
            v=(vv[sl]-v0)/(v1-v0); tt=np.stack(np.broadcast_arrays(tu[None],v[:,None]),-1)
            part.grid(Pi[sl],tt,b[sl],Ni[sl])
def lids(H,lod):
    n=14 if lod else 44; ps=np.linspace(0,2*np.pi,n+1); prof_=[(.93,.02),(.97,.20),(1.10,.34),(1.30,.26),(1.62,None)]
    for sd in (1,-1):
        rowsP=[];rowsT=[]
        for k,(sc,z) in enumerate(prof_):
            a=1.50*sc*np.cos(ps); bb=sc*np.where(np.sin(ps)>0,.92,.80)*np.sin(ps)+.10*a; ss=ES-a; 
            t=base(np.array([ES]),np.array([[EU-.004,EU+.004]]),True)[0]; du=.008/np.linalg.norm(t[1]-t[0]); uu=EU-bb*du*1.0
            Ps,Ns=surf_at(ss,uu,True); 
            if z is None: Q=Ps-Ns*.06
            else: rr=ER+.02; zz=np.sqrt(np.maximum(rr*rr-a*a-bb*bb,.02)); q=EC+a[:,None]*EF+bb[:,None]*EUp+(zz+z)[:,None]*EN; k_={0:0,1:0,2:.12,3:.55}[k]; Q=lerp(q,Ps+Ns*(.10 if k==3 else .2),k_)
            Q=Q*np.array([sd,1,1]); rowsP.append(Q); v=V_of(ss)/V_of(SM); rowsT.append(np.stack([.5+.25*uu*sd,v],-1))
        P=np.array(rowsP); T=np.array(rowsT); N=gridn(P); N[:,0]=N[:,-1]=nrm(N[:,0]+N[:,-1]); out=np.sign((N[2]@(EN*np.array([sd,1,1]))).mean()); H.grid(P,T,bnd(bf(100-P[...,2])),N*out if out<0 else N,flip=False) if out>0 else H.grid(P,T,bnd(bf(100-P[...,2])),N,flip=True)
def eyes(A,lod):
    n,m=(6,12) if lod else (14,28)
    for sd,fr in ((1,CH['EL'][0]),(-1,CH['ER'][0])):
        M=np.array([sd,1,1]); th=np.linspace(0,1.35,n); ph=np.linspace(0,2*np.pi,m+1); t,p=np.meshgrid(th,ph,indexing='ij'); d=np.sin(t)[...,None]*(np.cos(p)[...,None]*EF+np.sin(p)[...,None]*EUp)+np.cos(t)[...,None]*EN; r=t/1.35*.5
        bump=1+.085*ga(t,.50); P=(EC+ER*bump[...,None]*d)*M; A.grid(P,ruv('eye',.5+r*np.cos(p),.5-r*np.sin(p)),bnd(fr,0,0,0),d*M,flip=sd<0)
        # the lid: a shell that turns down over the eye. jaw=2 marks it for the shader
        th=np.linspace(0,np.pi,m//2+1); ph=np.linspace(.78,2.25,6 if not lod else 3); t,p=np.meshgrid(th,ph,indexing='ij'); ax=EF; d=np.cos(t)[...,None]*ax+np.sin(t)[...,None]*(np.sin(p)[...,None]*EUp*1.+np.cos(p)[...,None]*EN); P=(EC+ER*1.10*d)*M; A.grid(P,ruv('spare',t/np.pi*.3,(p-.7)/1.6),bnd(bf(ES),2,0,0),d*M,flip=sd>0)
# ---------------- mouth
def rim(q): s=MO*q*q; s=np.maximum(s,.01); P=np.stack([base(np.array([a]),np.array([[1.]]),True)[0,0] for a in s]); P[:,0]*=np.sign(q+1e-9); return s,P
def mouth(A,lod):
    nr=22 if lod else 64; nc=8 if lod else 22; t=np.linspace(.02,1,nr); s=np.where(t<.72,MO*(t/.72)**2,MO+(t-.72)/.28*17); yt,yl,yb,w=prof(np.minimum(s,MO)); thr=np.clip((s-MO)/17,0,1); wl=w+.55*sst(MO+3,MO-8,s)*sst(0,3,s)
    x=np.linspace(-1,1,nc); x=np.sign(x)*np.abs(x)**.7; edge=1-np.abs(x)
    for up in (True,False):
        W=(w if up else wl)[:,None]*(1-.62*thr[:,None]); xx=x[None]*(W-.10); inset=(1-np.abs(x))[None]*W; ymid=yl[:,None]*(1-thr[:,None])+(-3.2)*thr[:,None]
        dep=2.7*sst(1,12,s)*(1-thr)**.8+.25 if up else -((yl-yb)*.80*sst(0,5,s)*(1-thr)**.7+.25)
        y=ymid+dep[:,None]*(1-np.abs(x[None])**2.6)**.8*sst(0,1.2,inset)+(-.45 if up else .42)*ga(inset-.30,.42)*(1-thr[:,None])
        if up: y=y-.9*ga(xx,1.1)*sst(5,14,s)[:,None]*(1-thr[:,None])
        else: y=y+2.3*np.exp(-(np.abs(xx)/4.3)**3)*sst(3,11,s)[:,None]*(1-thr[:,None])-.5*ga(xx,.35)*sst(3,11,s)[:,None]*(1-thr[:,None])      # tongue
        P=np.stack([xx,y,np.broadcast_to(100-s[:,None],xx.shape)],-1); u=.5+.5*xx/12.5; v=np.broadcast_to(t[:,None],u.shape)*.5+(0 if up else .5)
        jaw=0 if up else np.broadcast_to((1-thr[:,None]),u.shape); A.grid(P,ruv('mouth',u,v),bnd(bf(s)[:,None],jaw,0,0),flip=False) if up else A.grid(P,ruv('mouth',u,v),bnd(bf(s)[:,None],jaw,0,0),flip=True)
def baleen(A,lod):
    for lay in range(1 if lod else 2):
        n=(70 if lod else (220 if lay==0 else 110)); q=np.linspace(-.985,.985,n); s,P=rim(q); s2,P2=rim(np.clip(q*1.0+.002,-1,1)); T=nrm(np.stack([P2[:,0]-P[:,0],0*s,P2[:,2]-P[:,2]],-1)); I=np.stack([T[:,2],0*s,-T[:,0]],-1); mid=np.array([0,0,78.]); f=np.sign(((mid-P)*I).sum(1)); I=I*f[:,None]
        Ln=(4.6-1.0*lay)*(.50+.50*sst(0,9,s))*sst(MO+.3,MO-7,s)**.7+.25; r=np.linspace(0,1,3 if lod else 6); zz=((np.arange(n)%2)-.5)*(.0 if lod else .30); arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        G=np.stack([P+I*(1.15+.95*lay+zz*(.3+.7*k)+.55*k**2)[:,None]+np.array([0,1.,0])*(.35-Ln*k)[:,None] for k in r],1); A.grid(G,ruv('baleen',np.broadcast_to((arc/arc[-1]*(5 if lay==0 else 3)%1.0001)[:,None],G.shape[:2]),np.broadcast_to(r[None],G.shape[:2])),bnd(bf(100-G[...,2]),0,r[None]**2*.18,q[:,None]*9),mask=np.broadcast_to((np.diff(arc/arc[-1]*(5 if lay==0 else 3)%1.0001)>0)[:,None],(n-1,len(r)-1)))
def frills(A,lod):
    n=12 if lod else 56; m=3 if lod else 5
    for sd in (1,-1):
        for k in range(6):
            y=np.linspace(4.0,-9.2,n); s=gill_s(k,y)+.12; yt,yl,yb,w=prof(s); up=y>yl; P=[];N=[]
            for i in range(n):
                uu=np.linspace(0,1,120); b=base_at(s[i],uu,bool(up[i])); j=np.argmin(np.abs(b[:,1]-y[i])); p,nn=surf_at([s[i]],[uu[j]],bool(up[i])); P.append(p[0]); N.append(nn[0])
            P=np.array(P); N=np.array(N); arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; wd=gill_w(y)*(2.5+.35*np.sin(k*2.+y*.9))+.05; r=np.linspace(0,1,m); T=nrm(np.gradient(P,axis=0)); out=nrm(N*.62+np.array([0,0,-1.])*.80); side=nrm(np.cross(T,out))
            G=np.stack([P-N*.55+out*(wd*q+.30*(q>0))[:,None]+side*(.55*q**1.4*np.sin(arc*4.6+k*1.7)*gill_w(y)*(0 if lod else 1))[:,None] for q in r],1)*np.array([sd,1,1]); A.grid(G,ruv('frill',np.broadcast_to((arc/arc[-1])[:,None],G.shape[:2]),np.broadcast_to(r[None],G.shape[:2])),bnd(bf(100-G[...,2]),jawk(s,y,False)[:,None]*(~up)[:,None],r[None]**1.3*.55,arc[:,None]*.9+k*2+(sd<0)*3),flip=sd<0)
# ---------------- wings
WR=52.; WROOT=np.array([7.6,-3.3,40.5])                                 # left wing root
wchord=PC([0,.08,.2,.38,.6,.8,.92,1],[21,20.2,19.4,17.4,13.8,9.0,5.0,.8]); warm=PC([0,.15,.35,.6,.8,1],[0,2.4,3.2,-1.2,-7.6,-18.5]); wthk=PC([0,.1,.3,.6,.85,1],[1.75,1.35,.85,.48,.22,.05])
def wingpt(r,c,side=1):
    """r along the span, c across the chord 0 front .. 1 back; side 1 top, -1 bottom. local metres, x outward"""
    ch=wchord(r); z=warm(r)+ch*(.22-c); t=wthk(r)*np.where(c<.20,np.sqrt(np.clip(c/.20,0,1)),np.clip(1-(c-.20)/.34,0,1)**1.4)+.02
    y=side*t-.055*ch*np.clip(c-.25,0,1)**1.5*1.6+.012*ch*np.sin(np.pi*c); return np.stack([r*WR,y,z],-1)
def wing(A,lod,root=WROOT,sc=1.,chains=('WL','WR')):
    n,m,mb=(16,7,4) if lod else ((66,22,9) if sc==1 else (30,12,6)); r=np.linspace(0,1,n)**.94; c=np.linspace(0,1,m)**1.25; cb=np.linspace(0,.54,mb)**1.0
    for sd,ch in ((1,chains[0]),(-1,chains[1])):
        for side,cc in ((1,c),(-1,cb)):
            g,h=np.meshgrid(r,cc,indexing='ij'); P=(wingpt(g,h,side)*sc+root)*np.array([sd,1,1]); f0,nf=CH[ch]; f=f0+np.minimum(g*(nf-1),nf-1.001); w=np.clip((h-.35)/.65,0,1)**1.6*(.35+.65*g)*1.0*sc
            A.grid(P,ruv('wing',g,h),bnd(f,0,w,g*5+(sd<0)*1.3),flip=(sd*side)>0)
FR0=np.array([.55,.05,-73.]); FSP=21.5
fchord=PC([0,.12,.35,.65,.88,1],[13.5,12.6,10.4,7.2,3.8,.5]); farm=PC([0,.2,.5,.8,1],[0,-.4,-3.4,-9.0,-14.5])
def fluke(A,lod):
    n,m=(10,5) if lod else (36,16); r=np.linspace(0,1,n); c=np.linspace(0,1,m)**1.15
    for sd,ch in ((1,'FL'),(-1,'FR')):
        for side,cc in ((1,c),(-1,c[c<=.62])):
            g,h=np.meshgrid(r,cc,indexing='ij'); cl=fchord(g); th=(.62*(1-g)**1.2+.05)*np.where(h<.25,np.sqrt(h/.25),np.clip(1-(h-.25)/.4,0,1)**1.3)+.015; P=(np.stack([g*FSP,side*th,farm(g)+cl*(.12-h)],-1)+FR0)*np.array([sd,1,1]); f0,nf=CH[ch]
            A.grid(P,ruv('fluke',g,h),bnd(f0+np.minimum(g*(nf-1),nf-1.001),0,np.clip((h-.3)/.7,0,1)**1.5*.8,g*4+sd),flip=(sd*side)>0)
DH=PC([33,37,41,48,60,78,100,125,150,168,181],[2.0,10.5,13.5,9.6,7.2,8.0,7.4,6.2,4.8,3.0,.6]); LEAN=.62
def dorsal(A,lod):
    n=50 if lod else 330; m=3 if lod else 7
    for s0,s1,k in ((33,107,'dors1'),(107,181,'dors2')):
        s=np.linspace(s0,s1,n//2); r=np.linspace(0,1,m); P0,_=surf_at(s,np.zeros(len(s)),True); H=DH(s); g,h=np.meshgrid(s,r,indexing='ij'); hh=H[:,None]*h; G=np.stack([0*g,P0[:,1][:,None]-.5+hh,100-g-LEAN*hh],-1); N=np.zeros_like(G); N[...,0]=1
        A.grid(G,ruv(k,(g-s0)/(s1-s0),1-h),bnd(bf(100-G[...,2]),0,h**1.3*(.6+.14*H[:,None]),g*.16),N)
    s=np.linspace(126,176,n//4); H=3.4*sst(126,140,s)*sst(178,160,s)+.1; P0,_=surf_at(s,np.zeros(len(s)),False); g,h=np.meshgrid(s,np.linspace(0,1,3),indexing='ij'); hh=H[:,None]*h; G=np.stack([0*g,P0[:,1][:,None]+.4-hh,100-g-LEAN*hh],-1); N=np.zeros_like(G); N[...,0]=1; A.grid(G,ruv('dors2',(g-107)/74,1-h),bnd(bf(100-G[...,2]),0,h**1.3*.9,g*.16),N)
def filaments(A,lod):
    n=8 if lod else 26
    F_=[(33.5,1.1,2.0,9.2,46,.62),(34.5,2.7,3.4,7.0,36,.52),(36,4.4,5.4,4.8,27,.44)]
    for sd in (1,-1):
        for i,(s0,x0,x1,lift,ln,wd) in enumerate(F_):
            t=np.linspace(0,1,n); s=s0+t*ln; yb0=surf_at([s0],[x0/10*.55],True)[0][0]; y=yb0[1]-.4+lift*np.sin(np.minimum(t*1.5,1)*np.pi/2)*(1-.35*t); x=x0+(x1-x0)*t**.6; C0=np.stack([x,y,100-s],-1); W=wd*(.55+.0*t)+1.5*ga(t-.93,.05)*(wd/.6)
            for ax in ((1,0,0),(0,1,0)): G=np.stack([C0+np.array(ax)*(W*q)[:,None] for q in (-1,1)],1)*np.array([sd,1,1]); A.grid(G,ruv('fila',np.broadcast_to(t[:,None],G.shape[:2]),np.broadcast_to(np.array([[0,1.]]),G.shape[:2])),bnd(bf(100-G[...,2]),0,(t[:,None]**.9)*2.6,t[:,None]*7+i*2+sd))
        for i,(s0,u0,ln) in enumerate([(7,.35,15),(11,.55,11)]):   # chin barbels
            t=np.linspace(0,1,n//2+2); p0=surf_at([s0],[u0],False)[0][0]; C0=np.stack([p0[0]+0*t+1.2*t,p0[1]-4.2*np.sin(t*1.4),p0[2]-ln*t],-1); W=.26*(1-t)**.5+.05+.42*ga(t-.95,.05)
            for ax in ((1,0,0),(0,1,0)): G=np.stack([C0+np.array(ax)*(W*q)[:,None] for q in (-1,1)],1)*np.array([sd,1,1]); A.grid(G,ruv('fila',np.broadcast_to(t[:,None],G.shape[:2]),np.broadcast_to(np.array([[0,1.]]),G.shape[:2])),bnd(bf(s0+.0*t)[:,None]*0+bf(100-G[...,2]),(1-.0*t)[:,None],(t[:,None]**1.2)*1.4,t[:,None]*6+i*2+sd))
# ---------------- barnacles, weed
def seats(seed=11):
    """clusters of barnacles: station, across, sheet, radius"""
    r=np.random.default_rng(seed); L=[]; CL=[(2.5,.55,1,2.2,16),(5,.15,1,2.0,12),(9,.62,1,2.4,16),(15,.38,1,2.6,18),(24,.52,1,2.4,14),(26,.30,1,1.8,10),(37.5,.55,1,2.2,14),(4,.80,0,2.4,18),(8,.62,0,2.6,18),(13,.88,0,2.2,14),(20,.90,0,2.0,12),(55,.30,1,3.2,16),(66,.12,1,3.0,16),(90,.45,1,2.6,12),(112,.2,1,2.4,12),(128,.5,1,2.2,10),(150,.3,1,1.8,9),(60,.95,0,2.6,14),(96,.6,0,2.4,9)]
    for sd in (1,-1):
        for s,u,up,rad,n in CL:
            s=s+r.normal()*1.1; u=u+r.normal()*.035
            for i in range(n): a=r.random()*6.283; q=rad*r.random()**.65; sz=.62*(1-q/rad*.45)*(.55+.75*r.random()**2); y=prof(np.array([s]))[3][0]*1.57; L.append((np.clip(s+q*np.cos(a)*1.3,.6,176),np.clip(sd*u+q*np.sin(a)/y,-.985,.985),up,sz))
    return L
def barnacles(A,lod):
    if lod: return
    L=seats(); r=np.random.default_rng(5); k=8; ph=np.arange(k+1)/k*2*np.pi
    for s,u,up,sz in L:
        P,N=surf_at([s],[u],bool(up)); P,N=P[0],nrm(N[0]+r.normal(size=3)*.16); t=nrm(np.cross(N,[.3,.2,1.])); b=np.cross(N,t); jw=float(jawk(np.array([s]),np.array([P[1]]),bool(up))[0]); f=bf(100-P[2]); j=1+.13*r.normal(size=k+1); j[-1]=j[0]; hgt=sz*(.75+.5*r.random())
        G=[]
        for q,h in ((1.05,-.18),(.80,.45),(.52,1.0),(.36,.96),(.26,.35)): G.append(P+N*hgt*h+(np.cos(ph)*j*q*sz)[:,None]*t+(np.sin(ph)*j*q*sz)[:,None]*b)
        G=np.array(G); A.grid(G,ruv('barn',np.broadcast_to(np.linspace(0,1,k+1)[None],(5,k+1)),np.broadcast_to(np.array([1,.62,.3,.2,0.])[:,None],(5,k+1))),bnd(f,jw,0,0),flip=False)
def weed(A,lod):
    r=np.random.default_rng(21); L=seats(); n=5 if lod else 9; pick=r.permutation(len(L))[:26 if lod else 78]
    for i in pick:
        s,u,up,sz=L[i]; P,N=surf_at([s],[u],bool(up)); P,N=P[0],N[0]; ln=r.uniform(3.,8.5); wd=r.uniform(.35,.8); t=np.linspace(0,1,n); side=nrm(np.cross(N,[0,0,-1.])+r.normal(size=3)*.25); C0=P+N*(.1+1.7*np.sin(t*1.6)[:,None]*r.uniform(.5,1.1))+np.array([0,0,-1.])*(t*ln)[:,None]; jw=float(jawk(np.array([s]),np.array([P[1]]),bool(up))[0])
        G=np.stack([C0+side*(wd*q)*np.ones((n,1)) for q in (-1,1)],1); A.grid(G,ruv('weed',np.broadcast_to(np.array([[0,1.]]),(n,2))*.25+.25*(i%4),np.broadcast_to(t[:,None],(n,2))),bnd(bf(100-G[...,2]),jw,t[:,None]**1.1*1.1,t[:,None]*5+i))
# ---------------- what is left of the machine's harness
def tethers(M,lod):
    col0=CH['col'][0]; ropes=[]
    for ci,c in enumerate(COL):
        ss=np.array([c-1.35,c-1.1,c+1.1,c+1.35]); w=1.35
        for seg in range(4):
            f=col0+ci*4+seg; g0=seg*.25+.012; g1=g0+(.226 if not (ci==1 and seg==2) else .13); m=6 if lod else 22; a=np.linspace(g0,g1,m)
            def ring(s,a,off):
                q=np.asarray(a)%1.; up=q<.5; p=np.where(up[:,None],base_at(s,(.25-q)*4*up,True),base_at(s,(q-.75)*4*~up,False)); e=p*np.array([1,1,0]); return p+nrm(e)*off
            # band: outer face with raised rims, and a white ceramic plate over the middle
            prof_=[(-w,.02),(-w,.62),(-w+.32,.70),(-w+.38,.50),(w-.38,.50),(w-.32,.70),(w,.62),(w,.02)]
            G=np.array([ring(c+z,a,o) for z,o in prof_]); T=ruv('teth',np.broadcast_to(np.linspace(0,1,m)[None],G.shape[:2]),np.broadcast_to(np.linspace(0,.48,len(prof_))[:,None],G.shape[:2])); M.grid(G,T,bnd(f),flip=False)
            for e in (0,-1): q=G[:,e]; k=len(q); M.add(q,np.broadcast_to(nrm(np.cross(q[1]-q[0],q[2]-q[1]))[None],q.shape),ruv('teth',np.full(k,.02+.96*(e==-1)),np.linspace(0,.48,k)),bnd(f),[[0,i,i+1] for i in range(1,k-1)]+[[0,i+1,i] for i in range(1,k-1)])
            for pl in range(3):
                b=np.linspace(lerp(g0,g1,.06+.31*pl),lerp(g0,g1,.06+.31*pl+.26),3 if lod else 7); pr=[(-.82,.48),(-.80,.86),(-.66,.96),(.66,.96),(.80,.86),(.82,.48)]; G=np.array([ring(c+z,b,o) for z,o in pr]); M.grid(G,ruv('teth',np.broadcast_to(np.linspace(.0,.32,G.shape[1])[None]+.33*pl,G.shape[:2]),np.broadcast_to(np.linspace(.52,.98,len(pr))[:,None],G.shape[:2])),bnd(f))
                for e in (0,-1): q=G[:,e]; k=len(q); M.add(q,np.broadcast_to(nrm(np.cross(q[1]-q[0],q[2]-q[1]))[None],q.shape),ruv('teth',np.full(k,.05),np.linspace(.52,.98,k)),bnd(f),[[0,i,i+1] for i in range(1,k-1)]+[[0,i+1,i] for i in range(1,k-1)])
            # lug
            if not lod:
                p=ring(c,np.array([lerp(g0,g1,.965)]),.5)[0]; n_=nrm(np.array([p[0],p[1],0])); t_=np.array([0,0,1.]); b_=np.cross(n_,t_); ph=np.linspace(0,np.pi,9); th=np.linspace(0,2*np.pi,7); G=np.array([[p+n_*(np.sin(q)*(.75+.2*np.cos(h)))+t_*(np.cos(q)*(.75+.2*np.cos(h)))+b_*.2*np.sin(h) for h in th] for q in ph]); M.grid(G,ruv('teth',np.broadcast_to(th[None]/6.3*.1,G.shape[:2]),np.broadcast_to(ph[:,None]/3.2*.3,G.shape[:2])),bnd(f))
        # cables
        for j,(ang,ln) in enumerate(([(.08,34),(.44,26)],[(.30,40),(.93,30)],[(.60,36)])[ci]): ropes.append((ci,ang,ln))
    info=[]
    for k,(ci,ang,ln) in enumerate(ropes):
        c=COL[ci]; q=ang; up=q<.5; u=(.25-q)*4 if up else (q-.75)*4; p=base_at(c,u,up); n_=nrm(np.array([p[0],p[1],0])); r0=p+n_*1.2; seg=int((ang%1)*4); f0=CH['rope'][0]+k*10; info.append(dict(frame=f0,seg=CH['col'][0]+ci*4+seg,at=r0.tolist(),len=ln))
        m=10 if lod else 60; h=5 if lod else 7; t=np.linspace(0,1,m); th=np.linspace(0,2*np.pi,h); rad=np.full(m,.24); 
        if not lod: rad=.21+.05*np.cos(t*ln*7); 
        G=np.stack([np.stack([r0[0]+rad*np.cos(a),r0[1]+rad*np.sin(a),r0[2]-t*ln],-1) for a in th],1); M.grid(G,ruv('rope',np.broadcast_to(t[:,None]*8%1.0001,G.shape[:2]),np.broadcast_to(th[None]/6.284,G.shape[:2])),bnd(f0+np.minimum(t*9,8.999)[:,None]),flip=True)
        for q in np.arange(.12,.97,.17):   # ceramic beads with brass caps
            z=np.linspace(-1,1,4 if lod else 9); rr=.72*np.sqrt(np.clip(1-(z*.93)**4,0,1)); tt=q+z*1.15/ln; G=np.stack([np.stack([r0[0]+rr*np.cos(a),r0[1]+rr*np.sin(a),r0[2]-tt*ln],-1) for a in np.linspace(0,2*np.pi,5 if lod else 11)],1); M.grid(G,ruv('teth',np.broadcast_to(np.linspace(0,.3,G.shape[1])[None],G.shape[:2]),np.broadcast_to((.53+.44*(z*.5+.5))[:,None],G.shape[:2])),bnd(f0+np.minimum(tt*9,8.999)[:,None]),flip=True)
    return info
def build(lod):
    H,B,A,M=Part(),Part(),Part(),Part(); skin(H,B,lod); lids(H,lod); eyes(A,lod); mouth(A,lod); baleen(A,lod); frills(A,lod); wing(A,lod); wing(A,lod,np.array([4.4,-2.6,-13.]),.40,('PL','PR')); fluke(A,lod); dorsal(A,lod); filaments(A,lod); barnacles(A,lod); weed(A,lod); ropes=tethers(M,lod)
    return dict(head=H.get(),body=B.get(),fins=A.get(),harness=M.get()),ropes
def restframes():
    P=np.zeros((NF,3)); T=np.zeros((NF,3)); f=np.arange(64); P[:64,2]=100-(f/63*212-4); T[:64,2]=-212/63
    def ch(n,fn,sd):
        a,c=CH[n]; r=np.linspace(0,1,c); q=np.array([fn(x) for x in r])*np.array([sd,1,1]); P[a:a+c]=q; T[a:a+c]=np.gradient(q,axis=0)
    for sd,s in ((1,'L'),(-1,'R')):
        ch('W'+s,lambda r:WROOT+np.array([r*WR,0,float(warm(r))]),sd); ch('P'+s,lambda r:np.array([4.4,-2.6,-13.])+.4*np.array([r*WR,0,float(warm(r))]),sd); ch('F'+s,lambda r:FR0+np.array([r*FSP,0,float(farm(r))]),sd); P[CH['E'+s][0]]=EC*np.array([sd,1,1])
    for i,c in enumerate(COL): P[130+i*4:134+i*4]=[0,0,100-c]
    return P,T
if __name__=='__main__':
    import json,time; t=time.time(); out={}
    for lod in (0,1):
        d,ropes=build(lod); print('lod',lod,{k:(len(v['p']),len(v['i'])) for k,v in d.items()},'tris',sum(len(v['i']) for v in d.values()),round(time.time()-t,1),'s')
        for k,v in d.items():
            for a,b in v.items(): out[f'{k}{lod}_{a}']=b
    P,T=restframes()
    for i,r in enumerate(ropes): z=np.linspace(0,1,10); P[r['frame']:r['frame']+10]=np.array(r['at'])-np.outer(z*r['len'],[0,0,1.]); T[r['frame']:r['frame']+10]=[0,0,-r['len']/9]
    np.savez(TMP+'/mesh.npz',**out); json.dump(dict(frames=P.round(4).tolist(),tang=T.round(4).tolist(),chains=CH,ropes=ropes,collars=COL,eye=dict(c=EC.tolist(),n=EN.tolist(),f=EF.tolist(),u=EUp.tolist(),r=ER,s=ES),hinge=HINGE.tolist(),atlas=R),open(TMP+'/rig.json','w'))
