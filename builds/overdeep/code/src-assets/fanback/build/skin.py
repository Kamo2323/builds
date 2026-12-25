# paints the skin sheet: height, normal, colour, roughness, occlusion, glow. usage: skin.py <resolution> [base]
import sys,time,cv2; from anatomy import *; import parts as PT, mask_models as MM
from scipy.spatial import cKDTree
RES=int(sys.argv[1]) if len(sys.argv)>1 else 2048; t0=time.time(); log=lambda *a: print(*a,round(time.time()-t0,1),'s',flush=True)
m,info=build(); AXP=np.array([TAIL[-1]+V(0,.04,-.1)]+TAIL[::-1]+[SPINE[k] for k in ('pelvis','spine_1','spine_2','spine_3','spine_4','neck_1','neck_2','head')]+[xf(HX,V(0,0,.25)),xf(HX,V(0,0,.52))])
AXS=np.r_[0,np.cumsum(np.linalg.norm(np.diff(AXP,axis=0),axis=1))]
SS=lambda k: float(AXS[{'tail':1,'pelvis':8,'spine_1':9,'spine_2':10,'spine_3':11,'spine_4':12,'neck_1':13,'neck_2':14,'head':15,'snout':17}[k]])
def base():
    """texel -> surface point on the sculpture, smooth normal, occlusion. cached because it only depends on the low mesh"""
    d=np.load(TMP+'/low0.npz'); tg=np.load(TMP+'/tan0.npz'); uv=d['uv']; f=d['f']; id,ba=raster(np.c_[uv[:,0],1-uv[:,1]],f,RES,RES,3.); k=np.flatnonzero(id>=0).astype(np.int64); t=f[id[k]]; b=np.clip(np.c_[ba[k],1-ba[k].sum(1)],-1.,2.).astype(np.float32); b=b/b.sum(1,keepdims=True); b[~np.isfinite(b).all(1)|(np.abs(b)>3).any(1)]=1/3; o=spatial((d["v"][t]*b[...,None]).sum(1),.004); k,t,b=k[o],t[o],b[o]; log('texels',len(k))
    I=lambda a:(a[t[:,0]]*b[:,:1]+a[t[:,1]]*b[:,1:2]+a[t[:,2]]*b[:,2:]).astype(np.float32)
    p=I(d['v']); nl=nrm(I(d['n'])).astype(np.float32); tl=nrm(I(tg['t'])).astype(np.float32); sg=tg['s'][t[:,0]]; cc=d['cc'][id[k]].astype(np.int32)
    n=np.empty_like(p); ao=np.empty(len(p),np.float32); C_=1<<19
    for a in range(0,len(p),C_):
        s=slice(a,a+C_); q=p[s]
        for _ in range(3): q=q-nl[s]*np.clip(m.eval(q),-.006,.006)[:,None]
        p[s]=q; hd=m.project(q,h=.0014,steps=0)[1]; bd=m.project(q,h=.0032,steps=0)[1]; w=sst(.35,.55,np.linalg.norm(q-xf(HX,V(0,0,.2)),axis=1))[:,None]; n[s]=nrm(hd*(1-w)+bd*w)
        o=0
        for h,wt in ((.006,.20),(.016,.24),(.035,.24),(.070,.18),(.13,.14)): dd=m.eval(q+n[s]*F(h)); o=o+wt*np.clip((h-dd)/h,0,1)
        ao[s]=1-o
    np.savez(TMP+f'/base{RES}.npz',k=k,p=p,n=n,ao=ao,nl=nl,tl=tl,sg=sg,cc=cc); log('base done')
def poly(p,P,S):
    """nearest point on a polyline: arc length, offset, tangent, distance"""
    best=np.full(len(p),9e9,F); s=np.zeros(len(p),F); c=np.zeros_like(p); T=np.zeros_like(p)
    for i in range(len(P)-1):
        a=P[i].astype(F); ab=(P[i+1]-P[i]).astype(F); l=np.linalg.norm(ab); t=np.clip((p-a)@ab/(l*l),0,1); q=a+t[:,None]*ab; d=((p-q)**2).sum(1); j=d<best; best[j]=d[j]; s[j]=S[i]+t[j]*l; c[j]=q[j]; T[j]=ab/l
    return s,p-c,T,np.sqrt(best)
def region(p,n):
    _,lab=m.eval(p,lab=True); g={k:lab[:,i] for i,k in enumerate(m.gn)}; ax=np.minimum.reduce([g['torso'],g['neck'],g['tail'],g['head'],g['jaw']]); lg=np.stack([g['LF'],g['LM'],g['LB']],1); wi=lg.argmin(1); lm=lg.min(1); wl=1/(1+np.exp(np.clip((lm-ax)/.010,-30,30))).astype(F)
    sa,ra,Ta,da=poly(p,AXP,AXS); hr=np.interp(sa,[0,SS('tail'),SS('pelvis')-.15,SS('pelvis'),SS('spine_2'),SS('spine_4'),SS('neck_1'),SS('head'),SS('snout')],[.012,.018,.10,.15,.17,.25,.18,.12,.05]).astype(F); D=np.clip(.55*ra[:,1]/hr+.45*n[:,1],-1,1)
    q=p*np.array([1,1,1],F); q[:,0]=np.abs(q[:,0]); sl=np.zeros(len(p),F); rl=np.zeros_like(p); Tl=np.zeros_like(p); 
    for i,k in enumerate('FMB'):
        j=(wi==i)&(wl>.004)
        if j.any():
            J=np.array(LEG[k]); L=np.linalg.norm(np.diff(J,axis=0),axis=1); s,r,T,_=poly(q[j],J,np.arange(6)*1.); 
            # tau counts joints: 1 shoulder, 2 elbow or knee, 3 wrist or hock, 4 knuckles
            sl0=np.zeros(j.sum(),F); 
            cum=np.r_[0,np.cumsum(L)]; s,r,T,_=poly(q[j],J,cum); sl[j]=np.interp(s,cum,np.arange(6)); rl[j]=r; Tl[j]=T
    Tl[:,0]*=np.where(p[:,0]<0,-1,1); rl[:,0]*=np.where(p[:,0]<0,-1,1); cumL=np.array([np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(LEG[k]),axis=0),axis=1))] for k in 'FMB'])
    slm=np.array([np.interp(t,np.arange(6),cumL[i]) for i,t in ()]) if False else None
    fl=-Ta*(1-wl)[:,None]+Tl*wl[:,None]; fl=fl+np.array([0,-.35,0],F)*((1-wl)*np.clip(1-np.abs(D),0,1))[:,None]; fl=fl-n*(fl*n).sum(1,keepdims=True); fl=nrm(fl).astype(F)
    return dict(g=g,wl=wl,wi=wi,sa=sa,ra=ra,D=D.astype(F),tau=sl,rl=rl,fl=fl,cumL=cumL)
def mouthmask(p,n):
    L=xf(np.linalg.inv(HX),p).astype(F); J=xf(np.linalg.inv(JX),p).astype(F); nl=n@HX[:3,:3].astype(F); nj=n@JX[:3,:3].astype(F); x=np.abs(L[:,0]); xj=np.abs(J[:,0])
    ang=np.arctan2(-(L[:,1]-HINGE[1]),L[:,2]-HINGE[2]); low=sst(-.02,.02,ang-JAW_OPEN*.5)*(L[:,2]>-.2)
    xi=np.interp(L[:,2],UPLIP[:,2],UPLIP[:,0]); yi=np.interp(L[:,2],UPLIP[:,2],UPLIP[:,1]); xk=np.interp(J[:,2],LOLIP[:,2],LOLIP[:,0]); yk=np.interp(J[:,2],LOLIP[:,2],LOLIP[:,1])
    ez=sst(.514,.500,L[:,2]); ej=sst(.528,.512,J[:,2])
    up=sst(.0015,.0065,xi-x)*sst(.055,.035,L[:,1]-yi)*sst(.60,.25,nl[:,1])*ez*sst(-.10,-.05,L[:,2]); lo=sst(.0015,.0065,xk-xj)*sst(-.060,-.040,J[:,1]-yk)*sst(-.60,-.25,nj[:,1])*ej*sst(-.10,-.05,J[:,2])
    mi=np.where(low>.5,lo,up)*sst(.30,.20,x); e=np.where(low>.5,xk-xj,xi-x); lip=np.where(low>.5,np.hypot(xj-xk,J[:,1]-yk),np.hypot(x-xi,L[:,1]-yi)); return L,J,low,mi.astype(F),e.astype(F),lip.astype(F)
def lines(p3,step=.0012):
    q=curve(np.array(p3),np.linspace(0,1,24)); q,_=m.project(q,h=.002,steps=8,maxd=.08); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; t=np.arange(0,L[-1],step); return np.stack([np.interp(t,L,q[:,i]) for i in range(3)],1),t/L[-1]
SCARS=[([(.34,1.33,.33),(.36,1.24,.40),(.36,1.12,.45),(.36,1.0,.44)],.0052),([(.33,1.36,.38),(.37,1.27,.45),(.37,1.15,.50),(.36,1.06,.50)],.0062),([(.31,1.37,.43),(.36,1.29,.50),(.36,1.18,.545)],.0045),   # three claw marks over the left shoulder
       ([(-.12,1.43,1.00),(-.13,1.40,1.05),(-.13,1.34,1.09),(-.12,1.28,1.13)],.0042),                                                      # across the right eye corner
       ([(-.05,1.46,1.18),(.0,1.46,1.20),(.06,1.42,1.23),(.12,1.36,1.25)],.0036),                                                           # over the bridge of the snout
       ([(-.30,1.12,-.42),(-.32,1.04,-.36),(-.32,.96,-.36)],.0070),([(-.30,1.14,-.47),(-.32,1.05,-.42),(-.32,.95,-.43)],.0050)]           # bite on the right haunch
def scars():
    P_,W_,T_=[],[],[]
    for q,w in SCARS: a,t=lines(q); P_.append(a); W_.append(w*(.35+.65*np.sin(np.pi*np.clip(t,.02,.98))**.6)); T_.append(t)
    return np.concatenate(P_),np.concatenate(W_)
def photophores():
    """glowing points: a broken row along the flank, a second scattered one, a few on limbs, brow and jaw"""
    r=np.random.default_rng(31); q=[]; rad=[]
    for side in (1,-1):
        for i,s in enumerate(np.arange(SS('tail')+.12,SS('neck_1')+.02,.047)):
            c=np.array([np.interp(s,AXS,AXP[:,j]) for j in range(3)]); 
            for y0,pr,rr in ((.02,.90,.0044),(-.055,.42,.0030),(.075,.34,.0028)):
                if r.random()<pr:
                    o=c+V(0,y0*np.interp(s,[SS('tail'),SS('pelvis')],[.25,1.])+r.normal(0,.007),r.normal(0,.009)); q.append([o+V(side*.45,0,0),V(-side,0,0)]); rad.append(rr*r.uniform(.6,1.2)*np.interp(s,[SS('tail'),SS('pelvis')],[.55,1]))
        for k in 'FMB':
            J=np.array(LEG[k])
            for t in (1.2,1.42,1.66,2.2,2.42,2.62):
                if r.random()<.8: i=int(t); o=J[i]+(J[i+1]-J[i])*(t-i); q.append([o*V(side,1,1)+V(side*.25,0,0)+r.normal(0,.01,3),V(-side,0,0)]); rad.append(r.uniform(.0018,.0034))
        for i in range(11): t=.17+i*.068; o=curve(UPLIP,t)+V(.004,.0195+.004*np.sin(i*1.7),0); q.append([xf(HX,o+V(.05,0,0))*V(side,1,1),V(-side,0,0)]); rad.append(.0024*(1.1-.05*i))
        for z in (.02,.06,.10,.14): q.append([xf(HX,V(.2,.105-.1*(.14-z),z))*V(side,1,1),V(-side,0,0)]); rad.append(.0022)
    O=np.array([a[0] for a in q],F); Dd=np.array([a[1] for a in q],F); t=np.zeros(len(O),F)
    for _ in range(90): d=m.eval(O+Dd*t[:,None]); t+=np.clip(d,-.01,.02)*.8
    h=O+Dd*t[:,None]; ok=(np.abs(m.eval(h))<.002)&(t<.6); return h[ok],np.array(rad,F)[ok]
if __name__=='__main__':
    import os
    if 'base' in sys.argv or not os.path.exists(TMP+f'/base{RES}.npz') or os.path.getmtime(TMP+f'/base{RES}.npz')<os.path.getmtime(TMP+'/tan0.npz'): base()
    import skin_paint; skin_paint.run(sys.modules['__main__'])
