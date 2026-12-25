# The sculpt: skeleton, distance field, and the base surface of every chart (a chart is one rectangle of a texture atlas).
# Metres, Y up, facing +Z, left is +X.
from sk import *
# ---------- skeleton in bind pose
LEG={'F':[V(1.75,35.3,2.75),V(3.70,24.4,1.7),V(4.35,11.6,4.5),V(4.35,1.62,4.5)], 'B':[V(1.75,35.3,-2.75),V(3.75,24.7,-1.7),V(4.5,11.9,-5.4),V(4.5,1.62,-5.4)]} # hip, knee, hock, ankle
FOOT_Z=.20                                       # the foot reaches forward of the ankle
TOES=[(0,1.98,.255),(48,1.86,.245),(-48,1.86,.245),(112,1.56,.23),(-112,1.56,.23),(180,1.12,.21)]   # degrees from +Z toward +X, reach, thickness. The last one is the heel
SPINE=[V(0,36.0,-4.5),V(0,36.5,-3.2),V(0,36.75,-1.2),V(0,36.8,1.2),V(0,36.65,3.2),V(0,36.3,4.5)]
NECK=[V(0,37.6,2.5),V(0,39.5,4.0),V(0,41.9,5.0),V(0,44.5,5.7),V(0,47.0,6.5),V(0,49.2,7.8),V(0,50.8,9.6)]
HEADF=nrm(V(0,.55,1)); HEAD=NECK[-1]              # head direction, head centre is at the end of the neck
HR=np.stack([V(1,0,0),nrm(np.cross(HEADF,V(1,0,0))),HEADF])   # rows: right, up, forward
def hx(p): return np.asarray(p,float)@HR+HEAD
SEAMY=7.2                                        # below this height both leg shapes are the same and share one texture
RIM=lambda a:np.stack([3.25*np.sin(a),36.05+.18*np.cos(2*a),4.75*np.cos(a)],-1)   # edge of the mantle, the curtain hangs from it
def build(foot=False):
    m=Model([('torso',.0),('legF',.0),('legB',.0),('neck',.0),('foot',.0)])
    if foot: return footsdf(m)
    m.ell('torso',(0,36.45,-.1),(2.30,1.75,3.75),k=.6); m.ell('torso',(0,36.05,0),(3.35,.42,4.85),k=1.6)      # dome and the thin edge around it
    m.ell('torso',(0,35.5,-.3),(1.45,1.35,2.7),k=1.2); m.tube('torso',[V(0,36.4,-4.5),V(0,37.55,-3.0),V(0,38.35,-1.0),V(0,38.35,.9),V(0,37.9,2.5)],[.25,.50,.66,.78,.9],[.28,.50,.72,.9,1.0],k=.9,n=40)  # belly, keel along the back
    for g in 'FB':
        h,k1,k2,an=LEG[g]; sg=1 if g=='F' else -1; a=[V(1.15,36.6,h[2]*.93),h,mix(h,k1,.30)+V(.10,0,.10*sg),mix(h,k1,.66)+V(.06,0,.05*sg),k1]
        m.tube('leg'+g,a+[mix(k1,k2,.10),mix(k1,k2,.35)+V(.05,0,-.10*sg),mix(k1,k2,.65)+V(.05,0,-.06*sg),mix(k1,k2,.90),k2,V(k2[0],k2[1]-1.2,k2[2]),V(k2[0],SEAMY+1,k2[2]),V(k2[0],SEAMY-2,k2[2])],
               [.95,1.02,.66,.47,.48,.42,.375,.36,.38,.43,.37,.355,.35],[.80,.84,.56,.42,.46,.40,.35,.335,.36,.42,.35,.335,.335],up=(0,0,1),k=.3,n=150)
        m.ell('leg'+g,k1+V(0,-.05,-.12*sg),(.50,.70,.52),k=.45); m.ell('leg'+g,k2+V(0,.05,.10*sg),(.47,.64,.52),k=.42)
    m.tube('neck',[V(0,36.4,1.5)]+NECK+[hx((0,0,1.0)),hx((0,0,2.0))],[1.0,1.12,.80,.60,.49,.43,.40,.42,.36,.31],[.95,1.05,.74,.56,.46,.41,.39,.42,.36,.31],up=(0,1,-.3),k=.4,n=90)
    # head: long skull, brow over the eyes, soft cheeks, all flowing into the trumpet
    m.ell('neck',hx((0,.08,.05)),(.50,.52,1.10),HR,k=.5); m.ell('neck',hx((0,-.16,.50)),(.42,.38,1.0),HR,k=.4)
    for s in (1,-1): m.ell('neck',hx((s*.37,.16,.26)),(.23,.25,.40),HR,k=.22); m.ell('neck',hx((s*.34,.36,.16)),(.16,.11,.46),HR,k=.16)
    return m
def footsdf(m):
    # foot in its own space: ankle over the origin. Long soft toes that end in broad pads, a thin web between them
    z=FOOT_Z; m.tube('foot',[(0,9,0),(0,6,0),(0,3,0),(0,2.1,0),(0,1.62,0),(0,1.20,z*.4),(0,.75,z*.8),(0,.25,z)],[.355,.345,.335,.36,.44,.55,.72,.80],[.335,.325,.32,.35,.43,.55,.74,.82],up=(0,0,1),k=.3,n=50); m.ell('foot',(0,.10,z),(1.42,.17,1.42),k=.30)
    for a,R,w in TOES:
        a=np.radians(a); d=V(np.sin(a),0,np.cos(a)); q=lambda r,y:V(0,0,z)+d*r+V(0,y,0); p=nrm(np.cross(d,V(0,1,0))); f=nrm(d-V(0,.16,0)); fr=np.stack([p,np.cross(f,p),f])
        m.tube('foot',[q(.22,1.02),q(R*.32,.90),q(R*.52,.66),q(R*.70,.40),q(R*.86,.24)],[w*1.25,w*1.22,w*1.12,w*.92,w*.70],[w*1.2,w*1.18,w*1.08,w*.98,w*1.0],k=.24,n=24)
        m.ell('foot',q(R*.50,.72),(w*1.18,w*.80,w*.95),k=.16); m.ell('foot',q(R*.69,.43),(w*1.06,w*.72,w*.62),k=.12)    # knuckles
        m.ell('foot',q(R-w*1.28,.19),(w*1.62,.185,w*1.36),fr,k=.12)     # pad
    return m
def ray(m,g,o,d,R,n=40,it=12,extra=None):
    """first exit of group g along rays. o,d: (...,3)"""
    gi=m.gn.index(g); f=lambda t:m.eval(o+d*t[...,None],lab=True)[1][...,gi]; ts=np.linspace(0,1,n+1)[1:]*R; lo=np.zeros(d.shape[:-1]); hi=np.full(d.shape[:-1],float(R)); done=np.zeros(d.shape[:-1],bool)
    for t in ts:
        v=f(np.full(d.shape[:-1],t))>0; h=v&~done; hi[h]=t; lo[~done&~v]=t; done|=v
        if done.all(): break
    for _ in range(it): mm=(lo+hi)/2; v=f(mm)>0; hi=np.where(v,mm,hi); lo=np.where(v,lo,mm)
    return (lo+hi)/2
def frames(c,up):
    T=nrm(np.gradient(c,axis=0)); u=np.broadcast_to(up,c.shape); N=nrm(u-T*(u*T).sum(1,keepdims=True)); return T,N,np.cross(N,T)     # N: theta 0, B: theta +90
def blendout(m,P,own,k=1.0,maxd=.8):
    """move a part's own surface outward onto the smooth union with its neighbours, so both sides of a joint lie on the same skin"""
    G=[m.gn.index(g) for g in ('torso','legF','legB','neck')]; o=m.gn.index(own); P=P.copy(); P0=P.copy(); sx=np.sign(P[...,0:1]); one=own in('legF','legB')
    def D(q):
        a=np.abs(q[...,:1]) if not one else q[...,:1]; q=np.concatenate([a,q[...,1:]],-1); l=m.eval(q,lab=True)[1]; l=np.minimum(l[...,G],3.); d=l[...,0]
        for i in range(1,len(G)): d=smin(d,l[...,i],k)
        return d,l
    e=.02; n=None
    d,l=D(P); near=(d<-.004); idx=np.nonzero(near)
    if len(idx[0])==0: return P
    q=P[idx]
    for _ in range(14):
        d0,l0=D(q); g=np.stack([D(q+V(*(np.eye(3)[i]*e)))[0]-D(q-V(*(np.eye(3)[i]*e)))[0] for i in range(3)],-1)/(2*e); gl=np.maximum(np.linalg.norm(g,axis=-1),.3); q=q-g*(np.clip(d0/gl**2,-.2,.2))[...,None]; w=q-P0[idx]; L=np.linalg.norm(w,axis=-1,keepdims=True); q=P0[idx]+w*np.minimum(1,maxd/np.maximum(L,1e-9))
    P[idx]=q; return P
# ---------- charts. Each returns P (rows x cols x 3), column 0 and the last column are the same line (the seam, at the back)
def th(nc): return np.linspace(-np.pi,np.pi,nc+1)
def foot_low(m,nc=360):
    """leg from SEAMY down to the ankle, over the toes and under the sole, as one skin. Leg space: axis on x=z=0"""
    t=th(nc); dirs=np.stack([np.sin(t),0*t,np.cos(t)],-1); y0=1.62
    ys=np.linspace(SEAMY,y0,260); o=np.zeros((260,nc+1,3)); o[...,1]=ys[:,None]; r=ray(m,'foot',o,np.broadcast_to(dirs,o.shape),1.4,28); A=o+dirs*r[...,None]
    c=V(0,.34,FOOT_Z*.8); a0=np.arctan2(A[-1,:,1]-c[1],np.linalg.norm((A[-1]-c)[:,[0,2]],axis=1)); hd=nrm((A[-1]-c)*V(1,0,1)); az=np.arctan2(hd[:,0],hd[:,2]); az=np.unwrap(az); q=sst(0,.25,np.linspace(0,1,620))[:,None]
    e=np.concatenate([np.linspace(0,1,460,endpoint=False)**1.0*.80,np.linspace(.80,1,160)]); az2=az+(t-az)*q; el=a0+(-np.pi/2-a0)*e[:,None]; d=np.stack([np.sin(az2)*np.cos(el),np.sin(el),np.cos(az2)*np.cos(el)],-1)
    o=np.broadcast_to(c,d.shape); r=ray(m,'foot',o,d,2.4,48); fl=np.where(d[...,1]<-1e-3,-c[1]/np.minimum(d[...,1],-1e-3),9.); r=smin(r,fl,.10); r[-1]=c[1]*1.; B=o+d*r[...,None]; B[...,1]=np.maximum(B[...,1],0)
    return relax(m,np.concatenate([A,B[1:]]))
def relax(m,P,it=70):
    """slide the grid along the skin until its cells are even. Reaches the sides of the toes and under the pads, where no ray gets"""
    gi=m.gn.index('foot'); D=lambda q:smax(m.eval(q,lab=True)[1][...,gi],-q[...,1],.05); k0=215; Q=P[k0:].copy(); e=.012; fix=sst(0,30,np.arange(len(Q)))[:,None,None]; tet=np.array([[1,-1,-1],[-1,-1,1],[-1,1,-1],[1,1,1]],float)
    for i in range(it):
        up=np.concatenate([Q[:1],Q[:-1]]); dn=np.concatenate([Q[1:],Q[-1:]]); R=Q[:,:-1]; l=np.roll(R,1,1); r=np.roll(R,-1,1); wu=np.linalg.norm(Q[:,1:]-Q[:,:-1],axis=2).mean(1)[:,None,None]; lap=(l+r+up[:,:-1]+dn[:,:-1])/4-R
        q=R+lap*.9*fix; q[-1]=R[-1]
        g=np.zeros_like(q); d=0
        for t in tet: v=D(q+t*e); g+=t*v[...,None]; d=d+v/4
        g/=4*e; gl=np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),.4); q=q-g/gl**2*np.clip(d,-.06,.06)[...,None]; q[-1]=R[-1]; Q=np.concatenate([q,q[:,:1]],1)
    P=np.concatenate([P[:k0],Q]); P[...,1]=np.maximum(P[...,1],0); return P
def arc(P): return np.concatenate([np.zeros((1,P.shape[1])),np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2),0)])
def resample(P,frac):
    """rows at given fractions of each column's own length"""
    L=arc(P); o=np.empty((len(frac),P.shape[1],3))
    for j in range(P.shape[1]):
        l=L[:,j]
        for c in range(3): o[:,j,c]=np.interp(frac[:,j]*l[-1] if frac.ndim>1 else frac*l[-1],l,P[:,j,c])
    return o
def limb(m,g,axis,up,own,nc,R,k=.9,maxd=.9,blend=True):
    T,N,B=frames(axis,up); t=th(nc); d=N[:,None]*np.cos(t)[None,:,None]+B[:,None]*np.sin(t)[None,:,None]; o=np.broadcast_to(axis[:,None],d.shape); r=ray(m,own,o,d,R,36); P=o+d*r[...,None]
    return blendout(m,P,own,k,maxd) if blend else P
def legaxis(g,n=700):
    h,k1,k2,an=LEG[g]; sg=1 if g=='F' else -1; pts=np.array([V(1.25,36.45,h[2]*.94),h,mix(h,k1,.30)+V(.10,0,.10*sg),mix(h,k1,.66)+V(.06,0,.05*sg),k1,mix(k1,k2,.35)+V(.05,0,-.10*sg),mix(k1,k2,.65)+V(.05,0,-.06*sg),k2,V(k2[0],SEAMY+1.5,k2[2]),V(k2[0],SEAMY,k2[2])])
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; s=np.linspace(0,L[-1],4000); c=CubicSpline(L,pts)(s); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; q=np.linspace(0,l[-1],n); return np.stack([np.interp(q,l,c[:,i]) for i in range(3)],1)
def curve(pts,n,sm=4000):
    pts=np.asarray(pts,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; c=CubicSpline(L,pts)(np.linspace(0,L[-1],sm)); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; q=np.linspace(0,l[-1],n); return np.stack([np.interp(q,l,c[:,i]) for i in range(3)],1)
# trumpet: outer skin, rolled lip with soft lobes, and the lining back into the throat. (z along the head, radius) 
TR_OUT=[(2.0,.33),(2.6,.35),(3.2,.44),(3.7,.62),(4.1,.92),(4.32,1.24),(4.30,1.46),(4.16,1.55)]; TR_IN=[(4.16,1.55),(4.24,1.53),(4.38,1.38),(4.36,1.18),(4.12,.84),(3.7,.55),(3.2,.37),(2.5,.27),(1.7,.20)]
def trumpet(nc,n_out=150,n_in=190):
    t=th(nc)
    lob=lambda:1+.055*np.cos(6*t+.5+.5*np.sin(t))+.035*np.cos(11*t+1.7)
    def ring(q,k): z,r=q[:,0:1],q[:,1:2]; w=sst(.55,1.5,r); rr=r*(1+(lob()-1)*w); zz=z+(.12*np.cos(6*t+.5+.5*np.sin(t)+.9)+.07*np.cos(11*t+2.6))*w**1.5; rr=rr*(1+.10*w*np.cos(t)); return rr,zz
    a=np.array(TR_OUT); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]; s=np.linspace(0,L[-1],n_out); A=CubicSpline(L,a)(s)
    b=np.array(TR_IN); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(b,axis=0),axis=1))]; s=np.linspace(0,L[-1],n_in)[1:]; Bq=CubicSpline(L,b)(s)
    r,z=ring(np.concatenate([A,Bq]),0); return hx(np.stack([-np.sin(t)*r,-np.cos(t)*r,z],-1)),n_out
def neckhead(m,nc=192):
    ax=curve([V(0,36.6,1.7)]+NECK+[hx((0,0,1.0)),hx((0,0,2.0))],620); up=np.repeat(V(0,-1,.6)[None],620,0); P=limb(m,'neck',ax,up,'neck',nc,2.6,1.2,1.8); Q,no=trumpet(nc)
    # soft handover from the snout to the bell
    k=40; w=sst(0,1,np.linspace(0,1,k))[:,None,None]; last=P[-k:]; P[-k:]=last+(Q[0]-P[-1])*w; return np.concatenate([P,Q[1:]]),ax,len(P),no
def body(m,nc=256,n=360):
    """rows go from the rump to the chest like lines of latitude, columns go around. theta 0 is the belly"""
    t=th(nc); s=np.linspace(-1,1,n); la=s*np.pi/2*.999; c=V(0,36.2,0); d=np.stack([-np.sin(t)[None]*np.cos(la)[:,None]*3.35,-np.cos(t)[None]*np.cos(la)[:,None]*1.5,np.sin(la)[:,None]*4.85+0*t[None]],-1); d=nrm(d)
    o=np.broadcast_to(c,d.shape); r=ray(m,'torso',o,d,5.4,44); P=o+d*r[...,None]; return blendout(m,P,'torso',1.2,1.3),np.repeat(c[None],n,0)
if __name__=='__main__':
    import time,sys; t0=time.time(); w=sys.argv[1]; o={}; m=build(w=='low')
    if w=='low': o['low']=foot_low(m)
    if w=='legs':
        for g in 'FB': ax=legaxis(g); o['leg'+g]=limb(m,'leg',ax,np.repeat(V(0,0,1)[None],len(ax),0),'leg'+g,96,2.6,1.2,1.3); o['ax'+g]=ax
    if w=='neck': o['neck'],o['axN'],o['nh'],o['no']=neckhead(m)
    if w=='body': o['body'],o['axB_']=body(m)
    np.savez(TMP+f'/form_{w}.npz',**o); print(w,{k:np.shape(v) for k,v in o.items()},round(time.time()-t0,1),'s')
