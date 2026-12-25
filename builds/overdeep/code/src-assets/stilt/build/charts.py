# Charts of the two atlases, the game mesh cut from them at each level of detail, the skeleton and the weights.
from detail import *
import cloth
D={}
for p in ('low','legs','neck','body'):
    if os.path.exists(TMP+f'/form_{p}.npz'): D.update({k:v for k,v in np.load(TMP+f'/form_{p}.npz').items()})
A=4096
RECT=dict(low=(0,0,A,3968),legF=(0,0,896,A),legB=(904,0,896,A),neck=(1808,0,896,A),body=(2712,0,1384,1600))       # pixels
class Chart:
    def __init__(c,k,P,rho,a=None,flip=False): c.k=k; c.P=P; c.N=gridnormal(P); ds=np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1)*rho; s=np.r_[0,np.cumsum(ds)]; c.v=s/s[-1]; c.a=a; c.x,c.y,c.w,c.h=RECT[k]; c.nr,c.nc=P.shape[0],P.shape[1]-1
    def row(c,v): return np.interp(v,c.v,np.arange(c.nr))
    def base(c,v,u): r,q=c.row(v),np.asarray(u)*c.nc; P=upsample(c.P,r,q); N=nrm(upsample(c.N,r,q,1)).astype(np.float32); return P,N
    def along(c,v): return np.interp(c.row(v),np.arange(c.nr),c.a)
    def uv(c,v,u): return np.stack([(c.x+.5+u*(c.w-1))/A,(c.y+.5+v*(c.h-1))/A],-1)
def charts():
    C={}; P=D['low']; y=P[...,1].mean(1); mid=(y[1:]+y[:-1])/2; sole=np.arange(len(mid))>np.argmax(np.linalg.norm(P[...,[0,2]]-V(0,FOOT_Z),axis=2).mean(1)); C['low']=Chart('low',P,np.where(sole,.42,np.where(mid<3,1.,.78)),y)
    for g in 'FB': ax=D['ax'+g]; m=(ax[1:,1]+ax[:-1,1])/2; C['leg'+g]=Chart('leg'+g,D['leg'+g],np.maximum(1/m,.028),ax[:,1])
    P=D['neck']; n=int(D['nh']); rho=np.ones(len(P)-1); rho[n:]=1.25; rho[n+int(D['no'])+60:]=.5; C['neck']=Chart('neck',P,rho,np.r_[np.linspace(0,1,n),np.linspace(1,1.18,int(D['no'])-1),np.linspace(1.18,1.0,len(P)-n-int(D['no'])+1)]); C['body']=Chart('body',D['body'],np.ones(len(D['body'])-1),np.linspace(-1,1,len(D['body']))); return C
# ---------- the big shapes of the skin that the mesh itself carries
def neck_relief(P,N,tau,t,fine=True):
    """rings that open like bellows when the neck stretches, pleats under the throat and along the bell"""
    M={}; L=tau*17.5; n1=noise(P,.5,3,seed=61); w=L+.10*noise(P,1.2,2,seed=62); nk=(1-sst(.80,.90,tau))*sst(.02,.12,tau); D_=.030*n1+nk*.020*(crease(w/.42)-.6); th_=np.cos(t)     # t 0 = throat
    for a0 in (.16,.34,.52,.70,.955): x=(tau-a0)*17.5/.22+.5*n1; D_=D_+.030*(np.exp(-((x-.55)/.32)**2)+.8*np.exp(-((x+.55)/.32)**2)-.4*np.exp(-(x/.25)**2)); 
    pl=sst(.25,.75,th_)*(1-sst(.86,.93,tau)); D_=D_+pl*.020*(crease(t*7/np.pi*1.6+.08*n1)-.6); bell=sst(1.02,1.08,tau); D_=D_+bell*.020*(crease(t*17/np.pi+.12*n1)-.6); M['pl']=pl; M['bell']=bell
    if fine: r1=np.abs(noise(P*V(1.4,5.,1.4),1.,3,seed=63)); p1=1-.75*(1-sst(0,.12,r1))*(1-bell); p2,_=net(P,15.,1.25,65); M['c1']=p1; M['c2']=1-.45*(1-p2); D_=D_+.012*(p1-1)+.0026*(p2-.7)
    return D_,M
def body_relief(P,N,s,t,fine=True):
    M={}; n1=noise(P,.45,3,seed=71); bel=sst(.15,-.55,N[...,1]); D_=.05*n1; pl=bel*(1-sst(1.5,2.3,np.abs(P[...,0]))); D_=D_+pl*.028*(crease(P[...,0]*2.6+.25*n1)-.6); rib=sst(.1,.6,N[...,1]); D_=D_+rib*.022*(crease(P[...,2]*1.05+.35*np.abs(P[...,0])+.3*n1)-.6); M['pl']=pl; M['bel']=bel
    if fine: r1=np.abs(noise(P*V(1.2,1.2,3.6),1.,3,seed=73)); p1=1-.75*(1-sst(0,.12,r1)); p2,_=net(P,10.,1.2,75); M['c1']=p1; M['c2']=1-.45*(1-p2); D_=D_+.016*(p1-1)+.004*(p2-.7)
    return D_,M
def relief(c,P,N,v,u,fine=True):
    t=(np.asarray(u)*2-1)*np.pi; t=np.broadcast_to(t[None],P.shape[:2]); a=np.broadcast_to(c.along(v)[:,None],P.shape[:2])
    if c.k=='low':
        aa=np.where(a<2.6,P[...,1],a); D_,M=leg_relief(P,aa,t,'F',fine=fine); F_=toes_relief(P,N,M,fine); w=sst(1.95,1.35,P[...,1]); return D_*(1-w*.75)+F_*w,M,aa,t
    if c.k[:3]=='leg': g=c.k[3]; an=LEG[g][3]; Q=P-V(an[0],0,an[2]); D_,M=leg_relief(Q,a,t,g,fine=fine); fade=1-sst(33.5,35.5,a); return D_*fade,M,a,t
    if c.k=='neck': D_,M=neck_relief(P,N,a,t,fine); return D_*sst(-.01,.08,a),M,a,t
    D_,M=body_relief(P,N,a,t,fine); return D_,M,a,t
def toes_relief(P,N,M,fine=True):
    """knuckle folds across the toes, a ring behind every pad, soft ridges on the pads"""
    q=P-V(0,0,FOOT_Z); rho=np.hypot(q[...,0],q[...,2]); an=np.arctan2(q[...,0],q[...,2]); best=np.full(rho.shape,9.); R=np.ones(rho.shape); 
    ww=0; RR=0
    for a,r,w in TOES: d=np.abs(np.angle(np.exp(1j*(an-np.radians(a))))); best=np.minimum(best,d); k=np.exp(-(d/.22)**2)+1e-9; ww=ww+k; RR=RR+k*r
    R=RR/ww
    f=rho/R; lat=best*rho; top=sst(-.35,.15,N[...,1]); n1=noise(P,1.5,3,seed=81); on=sst(.42,.26,lat); w=f+.045*n1+.10*lat**2; M['pad']=sst(.70,.80,f)*on; M['toe']=on*sst(.30,.45,f); M['web']=(1-on)*sst(.35,.6,f)*top
    D_=.030*n1+on*top*np.exp(-((f-.50)/.17)**2)*.024*(crease(w*13)-.6)-.040*on*top*np.exp(-((f-.725)/.028)**2)+.014*on*top*np.exp(-((f-.69)/.02)**2)+M['web']*.012*(crease(an*113/(2*np.pi)+n1*.6)-.6)
    if fine: u=noise(P,3.,2,seed=83); D_=D_+M['pad']*.0022*(crease((rho-.0)*34+u*1.2)-.6)
    return D_
# ---------- skeleton: every bone sits upright in the bind pose, only heads matter
NB=10
def bones():
    B=[('root',V(0,0,0),None),('body',V(0,36.4,0),'root'),('rump',V(0,36.5,-2.2),'body'),('chest',V(0,36.5,1.6),'body'),('belly',V(0,35.6,-.2),'body')]
    ax=D['axN']; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ax,axis=0),axis=1))]; L/=L[-1]; at=lambda q:np.array([np.interp(q,L,ax[:,i]) for i in range(3)])
    for i in range(NB): B.append((f'neck_{i}',at(NT[i]),f'neck_{i-1}' if i else 'chest'))
    B+=[('head',at(NT[NB]),f'neck_{NB-1}'),('lip',hx((0,0,3.6)),'head'),('gill_L',hx((.42,0,-.45)),'head'),('gill_R',hx((-.42,0,-.45)),'head')]
    for s,m in (('L',1),('R',-1)):
        for g in 'FB':
            h,k1,k2,an=[p*V(m,1,1) for p in LEG[g]]; n=s+g; o=V(an[0],0,an[2]); B+=[(n+'_hip',h,'chest' if g=='F' else 'rump'),(n+'_knee',k1,n+'_hip'),(n+'_mid',k1,n+'_knee'),(n+'_hock',k2,n+'_mid'),(n+'_low',k2,n+'_hock'),(n+'_ankle',an+V(0,.55,0),n+'_low'),(n+'_foot',an,n+'_ankle')]
            for i,(a,R,w) in enumerate(TOES[:5]): a=np.radians(a); B.append((f'{n}_toe{i}',o+V(np.sin(a)*.66*m,.70,np.cos(a)*.66+FOOT_Z),n+'_foot'))
    return B
NT=np.r_[.055,.055+(.86-.055)*np.linspace(0,1,NB+1)[1:]]; BN=bones(); IX={b[0]:i for i,b in enumerate(BN)}; HEADS=np.array([b[1] for b in BN])
def seg(x,a,b): return sst(a,b,x)
def legw(W,n,g,a,P,side):
    k1,k2=LEG[g][1][1],LEG[g][2][1]; w1u=seg(a,k1+.40,k1+2.4); w1m=1-seg(a,k1-2.4,k1-.40); w2u=seg(a,k2+.40,k2+2.4); w2l=1-seg(a,k2-2.2,k2-.40); up=a>(k1+k2)/2
    W[:,IX[n+'_hip']]=np.where(up,w1u,0); W[:,IX[n+'_knee']]=np.where(up,1-w1u-w1m,0); W[:,IX[n+'_mid']]=np.where(up,w1m,w2u); W[:,IX[n+'_hock']]=np.where(up,0,1-w2u-w2l); lo=np.where(up,0,w2l)
    w3=seg(a,2.45,3.7); w4=1-seg(a,1.35,2.10); W[:,IX[n+'_low']]=lo*w3; W[:,IX[n+'_ankle']]=lo*(1-w3-w4); ft=lo*w4; o=V(LEG[g][3][0]*side,0,LEG[g][3][2]+FOOT_Z); q=P-o; rho=np.hypot(q[:,0],q[:,2]); an=np.arctan2(q[:,0]*side,q[:,2]); T=np.stack([np.exp(-(np.angle(np.exp(1j*(an-np.radians(b))))/np.radians(27))**2) for b,_,_ in TOES],1)+1e-9; T/=T.sum(1,keepdims=True); on=seg(rho,.55,1.15)
    W[:,IX[n+'_foot']]=ft*(1-on)+ft*on*T[:,5]
    for i in range(5): W[:,IX[f'{n}_toe{i}']]=ft*on*T[:,i]
def bodyw(W,P):
    """the trunk, and how much of a hip or the neck each place belongs to. Same rule for both sides of a joint"""
    n=len(P); rest=np.ones(n); ax=D['axN']; tr=cKDTree(ax); d,i=tr.query(P); tau=i/(len(ax)-1); rn=np.interp(tau,[0,.1,.25],[1.1,1.1,.8]); up=seg(P[:,1]-37.2-.12*np.abs(P[:,2]-2.2),.05,2.2)*(1-seg(d,rn*1.15,rn*1.9)); wn=up; neckw(W,P,wn); rest-=wn
    for s,m in (('L',1),('R',-1)):
        for g in 'FB': h,k1=LEG[g][0]*V(m,1,1),LEG[g][1]*V(m,1,1); u=nrm(k1-h); q=P-h; al=q@u; rr=np.linalg.norm(q-al[:,None]*u,axis=1); w=seg(al,-.9,2.4)*(1-seg(rr,1.15,2.0)); w=np.minimum(w,rest); W[:,IX[f'{s}{g}_hip']]+=w; rest-=w
    ch=seg(P[:,2],.2,3.2); ru=seg(-P[:,2],.2,3.2); be=(1-ch-ru)*seg(-P[:,1],-36.2,-35.0)*(1-seg(np.abs(P[:,0]),1.0,1.9)); W[:,IX['chest']]+=rest*ch; W[:,IX['rump']]+=rest*ru; W[:,IX['belly']]+=rest*be; W[:,IX['body']]+=rest*(1-ch-ru-be)
def neckw(W,P,k):
    ax=D['axN']; tr=cKDTree(ax); _,i=tr.query(P); tau=i/(len(ax)-1.); c=np.r_[(NT[1:]+NT[:-1])/2]; f=np.interp(tau,c,np.arange(NB)); i0=np.clip(np.floor(f).astype(int),0,NB-2); fr=np.clip(f-i0,0,1); fr=fr*fr*(3-2*fr); hd=seg(tau,NT[NB]-.035,NT[NB]+.03); r=np.arange(len(P)); 
    W[r,IX['neck_0']+i0]+=k*(1-fr)*(1-hd); W[r,IX['neck_0']+i0+1]+=k*fr*(1-hd); q=(P-HEAD)@HR.T; l=seg(q[:,2],2.7,4.1)*hd; W[:,IX['head']]+=k*hd*(1-l); W[:,IX['lip']]+=k*l; return tau
# ---------- meshes
def rows(c,step):
    """row positions with a wanted spacing in metres, given as a function of the height"""
    r=np.linspace(0,1,6000); P=upsample(c.P,c.row(r),np.array([0,.25,.5,.75])*c.nc,1); ds=np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1); a=c.along(r); y=P[...,1].mean(1); q=np.r_[0,np.cumsum(ds/step((a[1:]+a[:-1])/2,(y[1:]+y[:-1])/2,(r[1:]+r[:-1])/2))]; n=max(2,int(round(q[-1]))); return np.interp(np.linspace(0,q[-1],n+1),q,r)
def near(a,L,w): return np.max([np.exp(-((a-x)/w)**4) for x in L],0)
def specs(lod):
    C=charts(); S=[]; k=[1,3.0][lod]; g=np.minimum.reduce
    lo=C['low']; big=[x[0] for x in NODES['F']]
    f=lambda a,y,r:np.where(y>2.75,.42-.30*near(y,big,.28),np.where(r>.86,.17,.085))*[1,2.7][lod]; v=rows(lo,f); yj=np.interp(v,lo.v,lo.P[...,1].mean(1)); j=int(np.argmax(yj<2.7)); nc=[72,28][lod]; S+=[(lo,v[:j+1],np.linspace(0,1,nc//2+1)),(lo,v[j:],np.linspace(0,1,nc+1))]
    for q in 'FB':
        nb=[x[0] for x in NODES[q][:4]]; J=[x[0] for x in JOINT[q][:2]]; f=lambda a,y,r:(1.15-.75*near(a,J,1.4)-.29*near(a,nb,.42))*[1,2.6][lod]; c=C['leg'+q]; S.append((c,rows(c,f),np.linspace(0,1,[22,10][lod]+1)))
    c=C['neck']; f=lambda a,y,r:np.where(a<1.0,.46-.2*near(a*17.5,[17.5*x for x in (.16,.34,.52,.70,.955)],.3),np.where(r<.93,.13,.26))*[1,2.6][lod]; v=rows(c,f); j=int(np.argmax(c.along(v)>=.96)); S+=[(c,v[:j+1],np.linspace(0,1,[22,10][lod]+1)),(c,v[j:],np.linspace(0,1,[44,20][lod]+1))]
    c=C['body']; S.append((c,np.linspace(0,1,[38,14][lod]+1),np.linspace(0,1,[44,20][lod]+1))); return S
def patch(c,v,u):
    P0,N0=c.base(v,u); D_,M,a,t=relief(c,P0,N0,v,u,False); P=P0+N0*D_[...,None]; P[:,-1]=P[:,0]
    if c.k=='low': P[...,1]=np.maximum(P[...,1],0)
    N=gridnormal(P); T=np.empty_like(P); T[:,1:-1]=P[:,2:]-P[:,:-2]; T[:,0]=T[:,-1]=P[:,1]-P[:,-2]; T=nrm(T-N*(T*N).sum(-1,keepdims=True)); dv=np.gradient(P,axis=0); w=np.sign((np.cross(N,T)*-dv).sum(-1)); w=np.where(w==0,1,w); return dict(P=P,N=N,T=T,w=float(np.sign(w.sum())),uv=c.uv(np.broadcast_to(v[:,None],P.shape[:2]),np.broadcast_to(u[None],P.shape[:2])),a=np.broadcast_to(c.along(v)[:,None],P.shape[:2]))
