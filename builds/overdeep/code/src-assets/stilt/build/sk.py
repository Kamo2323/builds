# numpy side of the sculpting kernel. Everything outside is in metres, the kernel works at 1/8 scale.
import ctypes as C, numpy as np, os
from scipy.interpolate import PchipInterpolator, CubicSpline
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..')); TMP=os.path.join(ROOT,'temp','stilt')
_l=C.CDLL(os.path.join(TMP,'sk.dll')); F=np.float32; SC=.125
def _p(a): return a.ctypes.data_as(C.c_void_p) if a is not None else C.c_void_p(0)
def V(*a): return np.array(a,float)
def nrm(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def bump(x,c,w): return np.exp(-((x-c)/w)**2)
def mix(a,b,t): return a+(b-a)*t
def smin(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k): return -smin(-a,-b,k)
class Model:
    def __init__(s,groups): s.gn=[g[0] for g in groups]; s.groups=np.array([[0,g[1]*SC] for g in groups],F); s.P=[]; s.S=[]; s._c=None; s.warp=np.zeros(2,F)
    def _add(s,typ,k,g,segs,lo,hi): s.P.append([typ,0,k,s.gn.index(g),0,len(s.S),len(segs),0,*lo,*hi,0,0]); s.S+=segs; s._c=None
    def tube(s,g,pts,rn,rb=None,up=(0,1,0),k=.12,n=40):
        """swept ellipse. rn: radius along up, rb: radius across"""
        pts=np.asarray(pts,float)*SC; k=k*SC; m=len(pts); rn=np.broadcast_to(np.asarray(rn,float),(m,))*SC; rb=rn if rb is None else np.broadcast_to(np.asarray(rb,float),(m,))*SC
        L=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(pts,axis=0),axis=1),1e-6)**.75)]; L/=L[-1]; t=np.linspace(0,1,max(n,m)+1); f=lambda a:PchipInterpolator(L,a)(t) if m>2 else np.interp(t,L,a)
        c=CubicSpline(L,pts,bc_type='natural')(t) if m>3 else np.stack([f(pts[:,i]) for i in range(3)],1); rn=f(rn);rb=f(rb); T=nrm(np.gradient(c,axis=0)); u=np.broadcast_to(np.asarray(up,float),c.shape); N=nrm(u-T*(u*T).sum(1,keepdims=True))
        s._add(0,k,g,[[*c[i],*c[i+1],*N[i],*N[i+1],rn[i],rn[i+1],rb[i],rb[i+1],0,0,0,0] for i in range(len(c)-1)],(c-np.maximum(rn,rb)[:,None]).min(0),(c+np.maximum(rn,rb)[:,None]).max(0))
    def ell(s,g,c,r,rot=None,k=.12):
        r=np.broadcast_to(np.asarray(r,float)*SC,(3,)); R=np.eye(3) if rot is None else np.asarray(rot,float); c=np.asarray(c,float)*SC; e=np.sqrt(((R*r[:,None])**2).sum(0)); s._add(1,k*SC,g,[[*c,*R.ravel(),*r,0,0,0,0,0]],c-e,c+e)
    def _a(s):
        if s._c is None: s._c=(np.array(s.P,F),np.array(s.S,F))
        P,S=s._c; return _p(P),C.c_size_t(len(P)),_p(S),C.c_size_t(len(S)),_p(s.groups),C.c_size_t(len(s.groups)),_p(s.warp),C.c_size_t(len(s.warp))
    def eval(s,p,lab=False):
        sh=p.shape[:-1]; p=np.ascontiguousarray(p.reshape(-1,3)*SC,F); n=len(p); d=np.empty(n,F); l=np.empty((n,len(s.groups)),F) if lab else None
        _l.sdf_eval(*s._a(),_p(p),C.c_size_t(n),_p(d),_p(None),C.c_float(.001),_p(l)); return (d.reshape(sh)/SC,l.reshape(*sh,-1)/SC) if lab else d.reshape(sh)/SC
def noise(p,freq=1.,oct=4,lac=2.03,gain=.5,mode=0,seed=0):
    sh=p.shape[:-1]; p=np.ascontiguousarray((np.asarray(p,F)*np.asarray(freq,F)).reshape(-1,3),F); o=np.empty(len(p),F)
    _l.noise(_p(p),C.c_size_t(len(p)),C.c_size_t(oct),C.c_float(lac),C.c_float(gain),C.c_int(mode),C.c_uint(seed),_p(o)); return o.reshape(sh)
def worley(p,freq=1.,seed=0,jit=1.):
    sh=p.shape[:-1]; p=np.ascontiguousarray((np.asarray(p,F)*np.asarray(freq,F)).reshape(-1,3),F); o=np.empty((len(p),3),F); _l.worley(_p(p),C.c_size_t(len(p)),C.c_uint(seed),C.c_float(jit),_p(o)); return o.reshape(*sh,3)
def ao(v,f,p,n,rays=96,maxd=2.,bias=.01):
    v,p,n=[np.ascontiguousarray(a.reshape(-1,3),F) for a in (v,p,n)]; f=np.ascontiguousarray(f,np.int32); o=np.empty(len(p),F); _l.ao(_p(v),C.c_size_t(len(v)),_p(f),C.c_size_t(len(f)),_p(p),_p(n),C.c_size_t(len(p)),C.c_size_t(rays),C.c_float(maxd),C.c_float(bias),_p(o)); return o
def pch(x,y,q): return PchipInterpolator(x,y)(q)
def view(path,v,f,n,eye,tgt,fov=50,w=900,h=700,col=None,ss=2,two=True):
    """quick clay view: teal sky, warm low sun, crimson bounce"""
    from PIL import Image
    W,H=w*ss,h*ss; e=np.asarray(eye,float); fw=nrm(np.asarray(tgt,float)-e); r=nrm(np.cross(fw,[0,1,0])); u=np.cross(r,fw); d=v-e; z=d@fw; k=.5*H/np.tan(np.radians(fov)/2); iz=np.where(z>.05,1/np.maximum(z,.05),-1.); vp=np.ascontiguousarray(np.stack([W/2+d@r*iz*k,H/2-d@u*iz*k,iz],1),F)
    f=np.ascontiguousarray(f,np.int32); id=np.full(W*H,-1,np.int32); ba=np.zeros((W*H,2),F); zb=np.zeros(W*H,F); _l.zras(_p(vp),_p(f),C.c_size_t(len(f)),C.c_size_t(W),C.c_size_t(H),_p(id),_p(ba),_p(zb))
    m=id>=0; t=f[id[m]]; b=np.c_[ba[m],1-ba[m].sum(1)]; it=lambda a:(a[t]*b[...,None]).sum(1); N=nrm(it(n)); Pw=it(v); vd=nrm(e-Pw); bk=(N*vd).sum(1)<0; N=np.where(bk[:,None]&two,-N,N)
    L=nrm(V(.42,.8,-.5)) if path.endswith('b.jpg') else nrm(V(.55,.65,.5)); kd=np.clip((N@L)*.85+.15,0,1)[:,None]; sk=(N[:,1:]*.5+.5)[:,:1]; c=np.broadcast_to(V(.72,.62,.52),N.shape) if col is None else it(col); hv=nrm(L+vd); sp=np.clip((N*hv).sum(1),0,1)[:,None]**40*.25
    o=c*(kd*V(1.25,1.05,.8)+sk*V(.20,.36,.40)+(1-sk)*V(.22,.09,.08))+sp; bgc=np.linspace(0,1,H)[:,None,None]*V(-.18,-.16,-.12)+V(.42,.60,.62); im=np.broadcast_to(bgc,(H,W,3)).copy().reshape(-1,3); im[m]=o; im=(np.clip(im,0,1)**(1/2.0)).reshape(H,W,3).reshape(h,ss,w,ss,3).mean((1,3)); Image.fromarray((im*255).astype(np.uint8)).save(path,quality=92)
def gridmesh(P,flip=False):
    r,c=P.shape[:2]; i=np.arange(r*c).reshape(r,c); a,b,d,e=i[:-1,:-1].ravel(),i[:-1,1:].ravel(),i[1:,:-1].ravel(),i[1:,1:].ravel(); f=np.concatenate([np.stack([a,d,b],1),np.stack([b,d,e],1)]); return f[:,::-1] if flip else f
def gridnormal(P,wrap=True):
    du=np.empty_like(P); du[:,1:-1]=P[:,2:]-P[:,:-2]
    if wrap: du[:,0]=du[:,-1]=P[:,1]-P[:,-2]
    else: du[:,0]=P[:,1]-P[:,0]; du[:,-1]=P[:,-1]-P[:,-2]
    dv=np.gradient(P,axis=0); return nrm(np.cross(dv,du))
