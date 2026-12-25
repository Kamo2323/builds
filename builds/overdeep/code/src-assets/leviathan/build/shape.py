# The Leviathan's skin as a function: s = metres from the snout (0..182), u = -1..1 across a sheet (dorsal or ventral), +u is the animal's left (+X).
import ctypes as C, numpy as np, os
from scipy.interpolate import PchipInterpolator as PC
F=np.float32; HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,'..','..','..')); TMP=os.path.join(ROOT,'temp','leviathan')
_l=C.CDLL(os.path.join(TMP,'k.dll')); _p=lambda a:a.ctypes.data_as(C.c_void_p)
def nrm(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
def ga(x,w): return np.exp(-(x/w)**2)
def noise(p,freq=1.,oct=4,lac=2.03,gain=.5,mode=0,seed=0):
    sh=p.shape[:-1]; q=np.ascontiguousarray(p.reshape(-1,3).astype(F)*np.asarray(freq,F),F); o=np.empty(len(q),F); _l.noise(_p(q),C.c_size_t(len(q)),C.c_size_t(oct),C.c_float(lac),C.c_float(gain),C.c_int(mode),C.c_uint(seed),_p(o)); return o.reshape(sh)
def worley(p,freq=1.,seed=0,jit=1.):
    sh=p.shape[:-1]; q=np.ascontiguousarray(p.reshape(-1,3).astype(F)*np.asarray(freq,F),F); o=np.empty((len(q),3),F); _l.worley(_p(q),C.c_size_t(len(q)),C.c_uint(seed),C.c_float(jit),_p(o)); return o.reshape(sh+(3,))
def occl(tri,p,n,rays=48,far=14.):
    t=np.ascontiguousarray(tri.reshape(-1,9),F); p=np.ascontiguousarray(p,F); n=np.ascontiguousarray(n,F); o=np.empty(len(p),F); _l.occl(_p(t),C.c_size_t(len(t)),_p(p),_p(n),C.c_size_t(len(p)),C.c_size_t(rays),C.c_float(far),_p(o)); return o
# ---- profiles, interpolated over sqrt(s) so the front is round
S=[0,1.5,4,8,14,20,27,34,42,52,62,75,90,108,126,145,160,172,183]
_c=lambda v:PC(np.sqrt(S),v)
YT=_c([.2,1.5,2.4,3.5,5.0,6.6,8.4,9.4,9.5,9.9,10.1,9.7,8.6,6.9,5.2,3.6,2.6,1.9,1.2])
YL=_c([.2,.7,1.2,1.8,2.1,1.3,-1.7,-2.2,-1.7,-1.0,-.5,-.2,0,0,0,0,0,0,0])
YB=_c([.2,-1.7,-3.3,-5.3,-7.7,-9.4,-10.6,-11.,-10.8,-10.3,-9.6,-8.7,-7.3,-5.7,-4.2,-2.9,-2.1,-1.5,-1.0])
WD=_c([0,4.4,7.0,9.3,11.0,11.7,11.6,10.8,10.0,9.9,10.,9.4,8.2,6.5,4.8,3.2,2.3,1.6,.9])
MO=27.                       # the mouth corner
SM=70.                       # texture border between the head sheet and the body sheet
_g=np.linspace(0,14,4001)**2/196*183; _d=np.sqrt(np.diff(_g)**2+.55*np.diff(WD(np.sqrt(_g)))**2+.35*np.diff(YT(np.sqrt(_g)))**2); _V=np.r_[0,np.cumsum(_d)]
def V_of(s): return np.interp(s,_g,_V)     # length along the skin
def s_of(v): return np.interp(v,_V,_g)
def prof(s): q=np.sqrt(np.maximum(s,0)); return YT(q),YL(q),YB(q),WD(q)
_t=(1-np.cos(np.linspace(0,np.pi,140)))/2*np.pi/2
def base(s,u,up):
    """s (n,), u (m,) or (n,m) in -1..1. returns points (n,m,3)"""
    s=np.asarray(s,float); n=len(s); u=np.asarray(u,float); u=np.broadcast_to(u,(n,u.shape[-1])); yt,yl,yb,w=prof(s)
    e=np.interp(s,[0,20,45,80,183],[2.35,2.35,2.1,2.,2.]) if up else np.interp(s,[0,20,45,80,183],[2.6,2.6,2.3,2.05,2.])
    if not up: w=w+.55*sst(MO+3,MO-8,s)*sst(0,3,s)          # the lower lip stands outside the upper one
    hh=(yt-yl) if up else (yb-yl); X=w[:,None]*np.sin(_t)[None]**(2/e[:,None]); Y=hh[:,None]*np.cos(_t)[None]**(2/e[:,None])
    a=np.concatenate([np.zeros((n,1)),np.cumsum(np.hypot(np.diff(X,axis=1),np.diff(Y,axis=1)),1)],1); a/=np.maximum(a[:,-1:],1e-9)
    x=np.empty(u.shape); y=np.empty(u.shape); k=np.abs(u)
    for i in range(n): x[i]=np.interp(k[i],a[i],X[i]); y[i]=np.interp(k[i],a[i],Y[i])
    return np.stack([x*np.sign(u),y+yl[:,None],np.broadcast_to(100-s[:,None],u.shape)],-1)
def gridn(P): a=np.gradient(P,axis=0); b=np.gradient(P,axis=1); return nrm(np.cross(b,a))    # s runs toward -Z, u toward +X
def poly(P,pts,mir=True):
    """distance to a polyline and the parameter 0..1 along it. mirrored in x"""
    Q=P.copy(); 
    if mir: Q[...,0]=np.abs(Q[...,0])
    pts=np.asarray(pts,float); best=np.full(P.shape[:-1],1e9); par=np.zeros(P.shape[:-1]); m=len(pts)-1
    for i in range(m):
        a,b=pts[i],pts[i+1]; ab=b-a; t=np.clip(((Q-a)@ab)/(ab@ab),0,1); d=np.linalg.norm(Q-a-t[...,None]*ab,axis=-1); j=d<best; best[j]=d[j]; par[j]=(i+t[j])/m
    return best,par
def spl(pts,n=24):
    pts=np.asarray(pts,float); from scipy.interpolate import CubicSpline as CS
    return CS(np.arange(len(pts)),pts)(np.linspace(0,len(pts)-1,n))
# ---- the eye
ES,EU,ER=30.8,.80,1.62
def pt(s,u,up=True):
    P=base([s],[[u]],up)[0,0]; e=.05; a=base([s+e],[[u]],up)[0,0]-base([s-e],[[u]],up)[0,0]; b=base([s],[[u+.004]],up)[0,0]-base([s],[[u-.004]],up)[0,0]; return P,nrm(np.cross(b,a))
E0,EN=pt(ES,EU); EN=nrm(EN*np.array([1,.55,1])+np.array([0,.02,.10])); EF=nrm(np.array([0,0.,1.])-EN*EN[2]); EUp=np.cross(EN,EF)*-1; EUp=EUp if EUp[1]>0 else -EUp
EC=E0-EN*.80
def eyelocal(P): Q=P.copy(); Q[...,0]=np.abs(Q[...,0]); Q=Q-EC; return Q@EF,Q@EUp,Q@EN
def almond(a,b):   # 1 on the edge of the opening
    b=b-.10*a; return np.sqrt((a/1.50)**2+(np.where(b>0,b/.92,b/.80))**2)
BROW=spl([[7.2,4.2,82],[10.6,4.6,75],[11.7,4.0,69.6],[11.3,2.0,64.5],[10.2,.2,61]])
UNDER=spl([[11.4,-1.3,72.5],[11.4,-1.2,69],[11.2,-.6,66],[10.8,.6,63]])
CORNER=spl([[11.7,-1.4,74],[11.6,-2.4,71.5],[11.1,-4.0,69],[10.1,-6.2,67.5]])
GILL=[41.0+2.35*k for k in range(6)]
def gill_s(k,y): return GILL[k]+1.9*((y+1.6)/6.2)**2+.25*k*((y+1.6)/6)
def gill_w(y): return sst(4.6,2.6,y)*sst(-9.3,-6.6,y)
COL=[80.,105.,133.]           # brass collars
HOLES=[(1.15,31.2)]
rg=np.random.default_rng(3)
TUB=[]                         # humps on the snout and jaw: x y z radius
for i in range(9): s=3.2+i*2.6; TUB+= [(pt(s,.40+.10*np.sin(i*2.1))[0],.55+.12*rg.random()),(pt(s+1.2,.80-.02*i)[0],.50+.16*rg.random())]
for i in range(8): s=2.2+i*2.4; TUB+= [(pt(s,.86+.03*np.sin(i*1.7),False)[0],.50+.15*rg.random())]
def form(P,s,up):
    """large relief in metres along the normal. P (n,m,3), s (n,)"""
    s=np.broadcast_to(np.asarray(s,float)[:,None],P.shape[:2]); x,y=np.abs(P[...,0]),P[...,1]; h=np.zeros(P.shape[:2]); yt,yl,yb,w=[q for q in prof(s)]
    lat=y-yl; mm=sst(MO+1.5,MO-2.5,s)
    if up:
        h+=.75*ga(x,1.35)*sst(2,7,s)*sst(33,26,s)+.45*ga(x-3.6-.05*s,1.1)*sst(4,10,s)*sst(29,20,s)      # ridge down the snout, two softer ones beside it
        d=np.hypot(x-1.15-.02*(s-31),0); hl=sst(28.6,30,s)*sst(34.2,32.6,s); h+=1.0*ga(x,2.6)*ga(s-30.4,2.6)-.95*ga(d,.34)*hl+.25*ga(d-.75,.4)*hl                                               # blowholes behind a guard
        h+=.16*sst(96,112,s)*sst(178,160,s)*ga(x,.9)*np.cos((s-96)*2*np.pi/2.7)*sst(0,1,y)                                                                       # spine bumps
        h+=.38*mm*ga(lat,.8)                                                                                                                                     # upper lip
    else:
        h+=.62*mm*ga(lat,1.1)*sst(0,3,s)-.22*mm*ga(lat+2.1,.9)
    d,t=poly(P,BROW); h+=1.25*ga(d,1.55)*np.sin(np.pi*np.clip(t*.86+.1,0,1))**.8
    d,t=poly(P,UNDER); h+=.55*ga(d,.9)*np.sin(np.pi*np.clip(t,0,1))**.7
    a,b,c=eyelocal(P); far=c>-3; r=np.hypot(a,b); e=almond(a,b)+(~far)*9; h+=.75*ga(r-1.0,3.6)*far; h-=.42*ga(e-1.9,.55)*far
    h=np.where(far,lerp(h,-1.75,sst(1.16,.92,e)),h)
    for k in (.0,.55,1.1,1.75): h-=.10*ga(e-2.35-k,.17)*far*(1-.3*k)*sst(5.2,3.,r)                                                                               # folds around the lids
    d,t=poly(P,CORNER); h+=-.55*ga(d,.55)*sst(1,.6,t)+.45*ga(d-1.2,.8)*sst(1,.5,t)
    for c_,r_ in TUB: q=P.copy(); q[...,0]=np.abs(q[...,0]); d=np.linalg.norm(q-c_,axis=-1); h+=.62*r_*sst(r_*1.25,r_*.25,d)
    gw=gill_w(y)
    for k in range(6):
        d=s-gill_s(k,y); nx=2.35; h+=gw*np.where((d>=0)&(d<nx),-.55+1.02*np.clip(d/nx,0,1)**1.3,0)
    d=s-gill_s(0,y); h+=gw*.5*sst(-3.4,-.1,d)*(d<0); d=s-gill_s(5,y)-2.35; h+=gw*.47*sst(3.5,0,d)*(d>=0)
    h+=1.35*ga(s-62.5,8.)*ga(y+2.8,3.8)+.55*ga(s-114,5)*ga(y+2.6,2.4)                                                                                            # shoulders and hips
    q=(s+.42*np.abs(y-1)+1.2*np.sin(y*.35))/3.5; rib=.5+.5*np.cos(q*2*np.pi); h+=.30*(rib**1.4-.4)*sst(66,78,s)*sst(150,120,s)*sst(-.80,-.35,y/np.maximum(-yb,.1))*sst(.92,.6,y/yt)*(1-.75*ga(s-114,4))   # ribs
    for c_ in COL: h+=-.42*ga(s-c_,1.25)**2+.30*ga(np.abs(s-c_)-2.5,1.0)                                                                                          # the collars have cut in
    h+=.45*sst(146,162,s)*ga(y,.7)*sst(182,172,s)                                                                                                                # keels on the tail stock
    h+=.26*noise(P,1/9.,3,seed=5)+.10*noise(P,1/2.6,2,seed=6)*sst(1,5,s)
    fold=noise(P*np.array([.10,.10,.62]),1.,3,mode=1,seed=9); h-=.16*np.clip(fold-.35,0,1)*(sst(33,39,s)*sst(76,62,s)+.7*sst(140,160,s))                          # loose skin of the neck
    return h*sst(.0,.9,s)
def surf(s,u,up):
    P=base(s,u,up); N=gridn(P)*(1 if up else -1); P=P+N*form(P,s,up)[...,None]; return P
_D={}
def dense(up,n=1300,m=361):   # the shaped skin on a fine grid, kept in memory for lookups
    if up not in _D: v=np.linspace(V_of(.02),V_of(182.8),n); P=surf(s_of(v),np.linspace(-1,1,m),up); _D[up]=(v,P,gridn(P)*(1 if up else -1))
    return _D[up]
def _look(A,v,s,u):
    n,m=A.shape[:2]; i=np.clip((V_of(s)-v[0])/(v[-1]-v[0])*(n-1),0,n-1.001); j=np.clip((u+1)/2*(m-1),0,m-1.001); a,b=i.astype(int),j.astype(int); f,g=(i-a)[...,None],(j-b)[...,None]
    return (A[a,b]*(1-g)+A[a,b+1]*g)*(1-f)+(A[a+1,b]*(1-g)+A[a+1,b+1]*g)*f
def surf_at(s,u,up):   # scattered points, returns point and normal of the shaped skin
    s,u=np.broadcast_arrays(np.asarray(s,float),np.asarray(u,float)); v,P,N=dense(up); return _look(P,v,s,u),nrm(_look(N,v,s,u))
_B={}
def base_at(s,u,up):   # the same for the plain body without relief
    if up not in _B: v=np.linspace(V_of(.02),V_of(182.8),700); _B[up]=(v,base(s_of(v),np.linspace(-1,1,241),up))
    s,u=np.broadcast_arrays(np.asarray(s,float),np.asarray(u,float)); return _look(_B[up][1],_B[up][0],s,u)
def jawk(s,y,up):       # how much a point follows the lower jaw
    if up: return np.zeros_like(s)
    yt,yl,yb,w=prof(s); d=np.clip((yl-y)/np.maximum(yl-yb,.1),0,1); return np.where(s<MO-2,1.,lerp(1.,sst(0,.55,d),sst(MO-2,MO+.5,s))*sst(MO+22,MO-1,s))
HINGE=np.array([0,-1.6,100-MO-1.5])
