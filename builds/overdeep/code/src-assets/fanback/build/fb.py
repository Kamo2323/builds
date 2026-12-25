# numpy side of the sculpting kernel: primitive builder and wrappers around fbk.dll
import ctypes as C, numpy as np, os
from scipy.interpolate import PchipInterpolator
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
TMP=os.path.join(ROOT,'temp','fanback')
_l=C.CDLL(os.path.join(TMP,'fbk.dll'))
F=np.float32
def _p(a): return a.ctypes.data_as(C.c_void_p) if a is not None else C.c_void_p(0)
def nrm(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
class Model:
    def __init__(s,groups,warp=(0,0)):
        s.gn=[g[0] for g in groups]; s.groups=np.array([[0 if g[1]=='add' else 1,g[2]] for g in groups],F)
        s.P=[];s.S=[];s.warp=np.array(warp,F); s.xf=None; s._c=None; s.rs=1.; s.ks=1.; s.nm=1.
    def _t(s,p): p=np.asarray(p,float); return p if s.xf is None else p@s.xf[:3,:3].T+s.xf[:3,3]
    def _r(s,v): v=np.asarray(v,float); return v if s.xf is None else v@s.xf[:3,:3].T
    def _add(s,typ,op,k,g,mirror,segs,inf,lo,hi):
        op='add' if s.groups[s.gn.index(g)][0]>.5 else op   # cutter groups are plain unions, the group itself subtracts
        s.P.append([typ,0 if op=='add' else 1,k,s.gn.index(g),1 if mirror else 0,len(s.S),len(segs),inf,*lo,*hi,0,0]); s.S+=segs; s._c=None
    def tube(s,g,pts,rn,rb=None,up=(0,1,0),k=0.015,op='add',mirror=True,n=14,inf=0.):
        n=int(n*s.nm); k=k*s.ks; rn=np.asarray(rn,float)*s.rs; rb=None if rb is None else np.asarray(rb,float)*s.rs
        pts=np.asarray(pts,float); m=len(pts); rn=np.broadcast_to(np.asarray(rn,float),(m,)) if np.ndim(rn)==0 else np.asarray(rn,float)
        rb=rn if rb is None else (np.full(m,float(rb)) if np.ndim(rb)==0 else np.asarray(rb,float))
        up=np.asarray(up,float); up=np.broadcast_to(up,(m,3)) if up.ndim==1 else up
        L=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(pts,axis=0),axis=1),1e-6)**0.75)]; L/=L[-1]
        n=max(n,m); t=np.linspace(0,1,n+1)
        if m>2:
            from scipy.interpolate import CubicSpline
            c=CubicSpline(L,pts,bc_type='natural')(t) if m>3 else PchipInterpolator(L,pts)(t)
            f=lambda a:PchipInterpolator(L,a)(t)
        else: c=np.stack([np.interp(t,L,pts[:,i]) for i in range(3)],1); f=lambda a:np.interp(t,L,a)
        rn=f(rn);rb=f(rb);u=np.stack([np.interp(t,L,up[:,i]) for i in range(3)],1)
        c=s._t(c);u=s._r(u); T=nrm(np.gradient(c,axis=0)); N=nrm(u-T*(u*T).sum(1,keepdims=True))
        segs=[[*c[i],*c[i+1],*N[i],*N[i+1],rn[i],rn[i+1],rb[i],rb[i+1],0,0,0,0] for i in range(n)]
        R=np.maximum(rn,rb)[:,None]+inf; s._add(0,op,k,g,mirror,segs,inf,(c-R).min(0),(c+R).max(0)); return c
    def ell(s,g,c,r,rot=None,k=0.015,op='add',mirror=True,inf=0.):
        k=k*s.ks; r=np.broadcast_to(np.asarray(r,float)*s.rs,(3,)); R=np.eye(3) if rot is None else np.asarray(rot,float)  # rows = local axes
        R=s._r(R); c=s._t(c); e=np.sqrt(((R*r[:,None])**2).sum(0))+inf
        s._add(1,op,k,g,mirror,[[*c,*R.ravel(),*r,0,0,0,0,0]],inf,c-e,c+e)
    def _a(s):
        if s._c is None: s._c=(np.array(s.P,F),np.array(s.S,F))
        P,S=s._c; return _p(P),C.c_size_t(len(P)),_p(S),C.c_size_t(len(S)),_p(s.groups),C.c_size_t(len(s.groups)),_p(s.warp),C.c_size_t(len(s.warp))
    def eval(s,p,grad=False,h=0.001,lab=False):
        p=np.ascontiguousarray(p,F); n=len(p); d=np.empty(n,F); g=np.empty((n,3),F) if grad else None; l=np.empty((n,len(s.groups)),F) if lab else None
        _l.sdf_eval(*s._a(),_p(p),C.c_size_t(n),_p(d),_p(g),C.c_float(h),_p(l)); r=[d]+([g] if grad else [])+([l] if lab else []); return r[0] if len(r)==1 else r
    def project(s,p,h=0.001,steps=4,maxd=0.02):
        p=np.array(p,F,order='C'); g=np.empty_like(p); _l.sdf_project(*s._a(),_p(p),C.c_size_t(len(p)),C.c_float(h),C.c_size_t(steps),C.c_float(maxd),_p(g)); return p,g
    def mesh(s,vx,lo=None,hi=None):
        a=s._a(); P=s._c[0]
        if lo is None:
            ad=P[P[:,1]==0]; lo=ad[:,8:11].min(0)-0.03; hi=ad[:,11:14].max(0)+0.03; lo[0]=-hi[0]
        lo=np.array(lo,F);hi=np.array(hi,F); o=np.zeros(3,np.int64); _l.nets(*a,_p(lo),_p(hi),C.c_float(vx),_p(o))
        v=np.empty((o[0],3),F); f=np.empty((o[1],4),np.int32); _l.nets_get(_p(v),_p(f)); return v,f
def set_mag(L=[]): a=np.array(L,F).reshape(-1,6); _l.set_mag(_p(a),C.c_size_t(len(a)))
def noise(p,freq=1.,oct=4,lac=2.03,gain=.5,mode=0,seed=0):
    p=np.ascontiguousarray(np.asarray(p,F)*F(freq) if np.ndim(freq)==0 else np.asarray(p,F)*np.asarray(freq,F),F); o=np.empty(len(p),F)
    _l.noise(_p(p),C.c_size_t(len(p)),C.c_size_t(oct),C.c_float(lac),C.c_float(gain),C.c_int(mode),C.c_uint(seed),_p(o)); return o
def worley(p,freq=1.,seed=0,jit=1.):
    p=np.ascontiguousarray(np.asarray(p,F)*np.asarray(freq,F),F); o=np.empty((len(p),3),F); _l.worley(_p(p),C.c_size_t(len(p)),C.c_uint(seed),C.c_float(jit),_p(o)); return o
def scales(c,f,n,sz,p):
    c,f,n,sz,p=[np.ascontiguousarray(a,F) for a in (c,f,n,sz,p)]; o=np.empty((len(p),4),F)
    _l.scales(_p(c),_p(f),_p(n),_p(sz),C.c_size_t(len(c)),C.c_float(float(sz.max())*1.62),_p(p),C.c_size_t(len(p)),_p(o)); return o
def thin(p,r):
    p,r=[np.ascontiguousarray(a,F) for a in (p,r)]; k=np.zeros(len(p),np.uint8); _l.thin(_p(p),_p(r),C.c_size_t(len(p)),C.c_float(float(r.max())),_p(k)); return k.astype(bool)
def raster(uv,f,w,h,grow=3.):
    uv=np.ascontiguousarray(uv*np.array([w,h]),F); f=np.ascontiguousarray(f,np.int32); i=np.full(w*h,-1,np.int32); b=np.zeros((w*h,2),F); _l.raster(_p(uv),_p(f),C.c_size_t(len(f)),C.c_size_t(w),C.c_size_t(h),C.c_float(grow),_p(i),_p(b)); return i,b
def spatial(p,c=.016):
    q=np.floor(np.asarray(p)/c).astype(np.int64)+512; g=np.zeros(len(q),np.int64)
    for b in range(10):
        for i in range(3): g|=((q[:,i]>>b)&1)<<(3*b+i)
    return np.argsort(g,kind='stable')
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def tri(f): f=np.asarray(f); return np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]])
def vnormals(v,t):
    n=np.zeros_like(v,dtype=np.float64); c=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
    for i in range(3): np.add.at(n,t[:,i],c)
    return nrm(n)
def pack(U,isl,area,W=512,pad=1,seconds=40):
    """U: faces x 3 x 2 at one texel density. returns packed U in 0..1. greedy bitmap packing with free rotation"""
    import time,cv2; t0=time.time(); ids=np.argsort(-np.bincount(isl,area)); tot=np.abs(area).sum(); rg=np.random.default_rng(0)
    base={}
    for i in ids:
        q=U[isl==i]; h=cv2.convexHull(q.reshape(-1,2).astype(np.float32))[:,0]; best=None
        for a in np.linspace(0,np.pi/2,46)[:-1]:
            c,s=np.cos(a),np.sin(a); r=h@np.array([[c,-s],[s,c]]).T; e=np.ptp(r,axis=0).prod()
            if best is None or e<best[0]: best=(e,a)
        base[i]=(q,best[1])
    def attempt(sc):
        occ=np.zeros((W,W),np.uint8); T={}; o=np.zeros(2,np.int32)
        for i in ids:
            q,a0=base[i]; cand=None
            for a in a0+np.arange(4)*np.pi/2:
                c,s=np.cos(a),np.sin(a); r=(q@np.array([[c,-s],[s,c]]).T)*sc; mn=r.reshape(-1,2).min(0); r=r-mn+pad+.5; mw,mh=(np.ceil(r.reshape(-1,2).max(0))+pad+1).astype(int); 
                if max(mw,mh)>W: continue
                k=raster(r.reshape(-1,2)/[mw,mh],np.arange(len(q)*3).reshape(-1,3),mw,mh,pad+.3)[0].reshape(mh,mw)>=0; ys,xs=np.nonzero(k); d=np.maximum(np.abs(xs-mw/2)/mw,np.abs(ys-mh/2)/mh); od=np.argsort(-d); p=np.ascontiguousarray(np.stack([xs,ys],1)[od],np.int32)
                if _l.place(_p(occ),C.c_size_t(W),C.c_size_t(W),_p(p),C.c_size_t(len(p)),C.c_size_t(mw),C.c_size_t(mh),_p(o)): 
                    e=o[1]+mh+o[0]*.02
                    if cand is None or e<cand[0]: cand=(e,o.copy(),a,mn,p)
            if cand is None: return None
            _,off,a,mn,p=cand; occ[p[:,1]+off[1],p[:,0]+off[0]]=1; T[i]=(a,mn,off)
        return T
    lo,hi,bT=0,np.sqrt(W*W/tot),None; sc=hi*.80
    while time.time()-t0<seconds and hi-lo>.006*hi:
        T=attempt(sc)
        #print('pack try',round(sc,2),bool(T))
        if T: lo,bT,bs=sc,T,sc
        else: hi=sc
        sc=(lo+hi)/2 if lo else hi*.94
    out=np.empty_like(U); out[:]=[[.0005,.0005],[.0007,.0005],[.0005,.0007]]
    for i,(a,mn,off) in bT.items(): c,s=np.cos(a),np.sin(a); out[isl==i]=((U[isl==i]@np.array([[c,-s],[s,c]]).T)*bs-mn+pad+.5+off)/W
    print('packed fill',round(float(tot*bs*bs/W/W),3),round(time.time()-t0,1),'s'); return out
