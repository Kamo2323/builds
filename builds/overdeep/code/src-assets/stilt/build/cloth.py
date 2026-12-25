# Curtains, mouth-arms, mane and gill plumes: thin sheets with ruffled edges. Every sheet is a grid P(rows,cols) plus uv, hang (how freely it moves) and a home bone.
from form import *
AT=dict(panel=(0,0,1392,2048),arm=(1400,0,312,2048),gill=(1720,0,328,900),fringe=(1720,908,328,1140))   # pixel rectangles in the 2048 atlas
def uvr(k,u,v,pad=3): x,y,w,h=AT[k]; return np.stack([(x+pad+u*(w-2*pad))/2048,(y+pad+v*(h-2*pad))/2048],-1)
def sheet(P,uv,hang,bone,name): return dict(P=P,uv=uv,hang=hang,bone=bone,name=name)
def ruf(s,ph): return np.sin(s+ph)+.45*np.sin(2.13*s+1.7*ph+.6)
def panel(a0,a1,L,nc,nr,seed,taper=.55,flare=.6,out=.25,slope=0.,inset=0.):
    """a tongue of skin hanging from the rim between two angles"""
    p=np.linspace(-1,1,nc); e=np.sign(p)*np.abs(p)**.8; h=np.linspace(0,1,nr)**.95; am=(a0+a1)/2; hw=(a1-a0)/2
    sc=lambda R:V(0,36.05-.25*inset,0)+(R-V(0,36.05,0))*(1-inset); top=sc(RIM(am+hw*e)); cen=sc(RIM(np.array([am])))[0]; n=nrm(V(np.sin(am)*4.75,0,np.cos(am)*3.25)); tan=nrm(np.cross(V(0,1,0),n)); lat=(top-cen)@tan; dep=(top-cen)@n
    H,E=np.meshgrid(h,e,indexing='ij'); w=1-taper*H**1.15; end=1-.30*np.abs(E)**2.2-.05*np.cos(E*9+seed)                   # rounded, slightly notched lower end
    L=L*(1+slope*E); down=L*H*end; x=lat[None]*w; out_=dep[None]*(1-H*.75)+out*np.sin(H*np.pi*.9)*(.6)+flare*H**2*.35
    edge=np.clip(np.maximum(np.abs(E),H**2.2),0,1); ed=edge**2.6; sl=L*H; r=ruf(sl*2.6*np.where(E>0,1,1.12),seed)*ed*np.abs(E)**1.5*.34+ruf(x*3.4,seed+2)*H**3*.30*(1-np.abs(E)**4)+.16*np.sin(x*1.7+seed)*sst(0,.35,H)
    lx=np.cos(sl*2.6+seed)*ed*np.abs(E)*.14; P=cen+tan*(x+lx)[...,None]+n*(out_+r-.12)[...,None]+V(0,-1,0)*(down+.02-r*.12)[...,None]
    return sheet(P,uvr('panel',(E*.5+.5),H),sst(0,1,H)**1.0*H,'mantle',f'panel{seed}')
def fringe(nc=132,nr=6,seed=3):
    a=np.linspace(0,2*np.pi,nc+1); h=np.linspace(0,1,nr); R=RIM(a); n=nrm(np.stack([np.sin(a)*4.75,0*a,np.cos(a)*3.25],-1)); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=1))]; H,S=np.meshgrid(h,s,indexing='ij'); k=2*np.pi/s[-1]
    L=1.45+.45*np.sin(S*k*7+1)+.25*np.sin(S*k*11); r=.42*H**1.3*np.sin(S*k*23+.7*np.sin(S*k*5))+.22*H**1.6*np.sin(S*k*41+1); P=R[None]+n[None]*(-.10+.55*np.sin(H*1.9)*.7+r)[...,None]+V(0,-1,0)*(L*H**1.1+.0)[...,None]
    tiles=6; out=[]; c=nc//tiles
    for i in range(tiles): j=slice(i*c,(i+1)*c+1); q=np.linspace(0,1,c+1); q=q if i%2==0 else 1-q; Q,HH=np.meshgrid(q,h); out.append(sheet(P[:,j],uvr('fringe',HH,Q),HH**1.5*.22,'mantle',f'fringe{i}'))
    return out
def arm(x,z,L,w,seed,nr=44):
    """mouth-arm: a long frilled ribbon under the belly"""
    h=np.linspace(0,1,nr); y=35.4-L*h; cx=x*(1+.25*np.sin(h*2.5+seed))+.35*np.sin(h*5+seed*2)*h; cz=z+.45*np.sin(h*4.1+seed*1.3)*h; tw=seed*1.1+1.3*np.sin(h*2.6+seed); W=w*(np.sin(np.pi*np.clip(h*1.02+.06,0,1))**.55)*(1-.45*h); q=np.array([-1,-.38,.38,1.]); f=.55*W[:,None]*np.abs(q)[None]**2*np.sin(h*L*3.1+seed)[:,None]*np.where(q>0,1,-1.15)[None]
    dx=np.stack([np.cos(tw),0*tw,np.sin(tw)],-1); dn=np.stack([-np.sin(tw),0*tw,np.cos(tw)],-1); P=np.stack([cx,y,cz],-1)[:,None]+dx[:,None]*(W[:,None]*q[None])[...,None]+dn[:,None]*f[...,None]; H,Q=np.meshgrid(h,q*.5+.5,indexing='ij')
    return sheet(P,uvr('arm',Q,H),H**1.2,'mantle',f'arm{seed}')
def mane(nr=70):
    ax=curve([V(0,36.9,1.7)]+NECK,nr); T,N,B=frames(ax,V(0,-1,.6)); h=np.linspace(0,1,nr); rad=np.interp(h,[0,.2,.5,.8,1],[1.0,.72,.42,.36,.42]); W=(.35+.95*np.sin(np.pi*np.clip(h*.93+.05,0,1))**.8*(1-.42*h))*(1+.22*np.sin(h*46)+.1*np.sin(h*83)); q=np.linspace(0,1,4); f=.16*np.sin(h*58)[:,None]*q[None]**1.5
    P=ax[:,None]-N[:,None]*((rad*.86)[:,None]+W[:,None]*q[None])[...,None]+B[:,None]*f[...,None]; P[...,1]-=0; v=(h*3.2)%2; v=np.where(v>1,2-v,v); VV,Q=np.meshgrid(v,q,indexing='ij'); return sheet(P,uvr('fringe',Q,VV),Q**1.5*.10,'neck','mane')
def plume(side,i,nr=14):
    """one feathery gill, swept back from behind the jaw"""
    h=np.linspace(0,1,nr); b=hx((side*.40,.10-.20*i,-.42-.18*i)); L=2.5-.35*i; d0=nrm(V(side*1.0,.55-.62*i,-.55)); d1=nrm(V(side*.45,.95-.8*i,-1.1)); dr=nrm(mix(d0[None],d1[None],h[:,None]**.9)); wd=np.stack([dr[:,0]*HR[0,k]+dr[:,1]*HR[1,k]+dr[:,2]*HR[2,k] for k in range(3)],-1); c=b+np.cumsum(wd*L/nr,0)-wd*L/nr
    T=nrm(np.gradient(c,axis=0)); up=nrm(np.cross(T,HR[0]*side)); out=[]
    for r in (0,1):
        s=up if r==0 else nrm(np.cross(T,up)); W=.46*np.sin(np.pi*np.clip(h*.95+.05,0,1))**.6*(1-.3*r); q=np.array([-1,0,1.]); P=c[:,None]+s[:,None]*(W[:,None]*q[None])[...,None]+(nrm(np.cross(T,s))*.12)[:,None]*(np.abs(q)[None]*W[:,None])[...,None]; H,Q=np.meshgrid(h,q*.5+.5,indexing='ij'); out.append(sheet(P,uvr('gill',Q,H),H**1.5*.16,'gill_L' if side>0 else 'gill_R',f'gill{side}{i}{r}'))
    return out
def sheets(lod=0):
    r=np.radians; k=1 if lod==0 else .5; n=lambda a:max(3,int(round(a*k)))
    S=[panel(r(50),r(126),8.2,n(26),n(52),1,.42,.5,.25,.42),panel(-r(126),-r(50),8.2,n(26),n(52),2,.42,.5,.25,-.42),panel(r(146),r(214),15.0,n(24),n(74),4,.52,1.9),panel(-r(30),r(30),3.9,n(20),n(26),5,.40,.3)]
    S+=[panel(r(a-h),r(a+h),L,n(18),n(62),sd,.42,fl,.15,sl,ins) for a,h,L,sd,fl,sl,ins in ((131,26,13.0,6,1.3,.2,.12),(-131,26,12.2,7,1.3,-.2,.12),(95,30,11.0,8,.4,.25,.36),(-95,30,11.8,9,.4,-.25,.36),(180,34,18.0,12,1.5,.1,.32))]
    S+=fringe(132 if lod==0 else 66,6 if lod==0 else 3); S+=[arm(x,z,L,w,i+1,n(56)) for i,(x,z,L,w) in enumerate([(.55,.9,14.5,.62),(-.6,.5,16.5,.60),(.7,-.9,12.5,.55),(-.65,-1.2,14,.62),(.05,-.2,18.5,.70),(0,1.9,9,.5)][:6 if lod==0 else 4])]; S+=[mane(n(70))]
    for sd in (1,-1):
        for i in range(3): S+=plume(sd,i,n(14))[:2 if lod==0 else 1]
    return S
if __name__=='__main__':
    print(sum((s['P'].shape[0]-1)*(s['P'].shape[1]-1)*2 for s in sheets()),sum((s['P'].shape[0]-1)*(s['P'].shape[1]-1)*2 for s in sheets(1)))
