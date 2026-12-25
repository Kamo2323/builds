# What the skin is made of. Relief in metres and colour as functions of the place on the animal, evaluated per texel and per vertex.
from form import *
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, gaussian_filter1d
CREAM=V(.97,.875,.77); PALE=V(.985,.945,.88); CORAL=V(.97,.60,.50); DEEP=V(.86,.33,.33); PLUM=V(.43,.13,.33); TEAL=V(.10,.60,.61); BARN=V(.86,.84,.76)
def lin(c): return np.asarray(c)**2.2          # colours are picked by eye in sRGB and mixed in linear light
def cmix(a,b,t): t=t[...,None]; return a+(b-a)*t
NODES={'F':[(24.4,.052,.34),(11.6,.055,.34),(17.9,.026,.17),(30.2,.022,.18),(7.2,.030,.17),(4.55,.018,.13),(2.30,.034,.20)],'B':[(24.7,.052,.34),(11.9,.055,.34),(18.2,.026,.17),(30.4,.022,.18),(7.2,.030,.17),(4.55,.018,.13),(2.30,.034,.20)]}
JOINT={'F':[(24.4,1.),(11.6,1.),(2.1,.55)],'B':[(24.7,1.),(11.9,1.),(2.1,.55)]}
def crease(x): return np.abs(np.sin(np.pi*x))**.55                       # round folds with a sharp valley between them
def net(Q,f,asp,seed,warp=.25):
    """polygon wrinkles: 0 in the cracks, 1 on the plates"""
    q=Q*V(f,f*asp,f); q=q+warp*np.stack([noise(q,.6,2,seed=seed+k) for k in range(3)],-1)*1.6; w=worley(q,1.,seed,.95); return sst(.0,.34,w[...,1]-w[...,0]),w[...,2]
def leg_relief(Q,a,t,g,foot=None,fine=True):
    """Q: place in leg space, a: height along the leg, t: angle, 0 in front. returns relief and masks"""
    M={}; n1=noise(Q,.55,3,seed=5); wob=.10*noise(Q*V(1,.35,1),1.1,2,seed=9); x_=a+wob; D=.030*n1
    band=np.zeros(a.shape); jo=np.zeros(a.shape)
    for a0,A,w in NODES[g]: x=(x_-a0)/w; D=D+A*(np.exp(-((x-.55)/.30)**2)+.85*np.exp(-((x+.55)/.32)**2)-.45*np.exp(-(x/.24)**2)+.35*np.exp(-(x/1.7)**2)); band=np.maximum(band,np.exp(-(x/.95)**4)*(1. if A>.03 or a0==7.2 else .55))
    for a0,k in JOINT[g]: jo=np.maximum(jo,k*np.exp(-((np.abs(a-a0)-.72)/.42)**2))
    fw=a+.09*noise(Q*V(1,.5,1),1.7,3,seed=21); D=D+jo*(.026*(crease(fw/.185)-.6)+.010*(crease(fw/.083+.3)-.6))*(1-band)
    # two cords down the back of the leg and a shin in front, slack at the joints
    mid=1-np.clip(jo*1.2+band,0,1); side=1 if g=='F' else -1; da=lambda c:np.angle(np.exp(1j*(t-c)))
    for c in (np.pi-.48,-np.pi+.48): D=D+.040*mid*np.exp(-(da(c)/.26)**2)*sst(2.2,3.6,a)
    D=D-.022*mid*np.exp(-(da(np.pi)/.20)**2)*sst(2.2,3.6,a)+.014*mid*np.exp(-(da(0)/.34)**2)
    v=np.abs(noise(Q*V(1,.33,1)+.35*np.stack([n1,n1*0,-n1],-1),2.1,2,seed=33)); M['vein']=np.exp(-(v/.035)**2)*mid*sst(-.25,.25,noise(Q,.8,2,seed=35)); D=D+.011*M['vein']
    M['band']=band; M['jo']=jo
    if fine:
        # soft skin: wandering wrinkles that mostly run around the leg, deep at the joints and faint where the skin is taut, over a fine grain
        q=Q+.05*np.stack([noise(Q,3.,2,seed=60+i) for i in range(3)],-1); r1=np.abs(noise(q*V(1.5,6.6,1.5),1.,3,seed=41)); r2=np.abs(noise(q*V(4.2,13.,4.2),1.,2,seed=43)); r3=np.abs(noise(q*V(3.2,1.1,3.2),1.,2,seed=44)); lo=sst(3.4,.6,a)
        k=np.clip(.20+.80*jo+.35*band+.25*lo+.22*sst(-.1,.35,noise(Q,1.0,2,seed=50)),0,1); c1=1-k*(1-sst(.0,.13,r1)); c2=1-(.30+.55*k)*(1-sst(.0,.15,r2)); c4=1-.45*(1-sst(0,.07,r3))*sst(.2,.6,noise(Q,.7,2,seed=51)+.4); p2,_=net(Q,27.,1.25,45); p3,_=net(Q,62.,1.1,47,.15)
        M['c1']=c1*c4; M['c2']=c2*(1-.22*(1-p2)); M['c3']=p3; D=D+.0125*(c1-1)+.0055*(c2-1)+.004*(c4-1)+.0019*(p2-.7)+.0007*(p3-.7)+.0014*noise(Q,14.,3,seed=52)
    return D,M
def upsample(A,rows,cols,order=3):
    """sample a coarse grid (rows x cols, last column equals the first) at fractional places"""
    r,c=np.meshgrid(rows,cols,indexing='ij'); A=A[...,None] if A.ndim==2 else A; pad=6; B=np.concatenate([A[:,-1-pad:-1],A,A[:,1:1+pad]],1); return np.stack([map_coordinates(B[...,k],[r,c+pad],order=order,mode='nearest',output=np.float32) for k in range(A.shape[-1])],-1)
# ---------- markings: short range attraction, longer range repulsion, run on points spread over the real skin
def turing(pts,nrmls,lam,bias,seed,it=34,start=None):
    import scipy.sparse as sp; tr=cKDTree(pts); R=lam*1.15; pr=tr.query_pairs(R,output_type='ndarray'); i,j=pr[:,0],pr[:,1]; ok=(nrmls[i]*nrmls[j]).sum(1)>.1; i,j=i[ok],j[ok]; d=np.linalg.norm(pts[i]-pts[j],axis=1)/lam
    def ker(s): w=np.exp(-(d/s)**2).astype(np.float32); W=sp.coo_matrix((np.r_[w,w,np.ones(len(pts),np.float32)],(np.r_[i,j,np.arange(len(pts))],np.r_[j,i,np.arange(len(pts))])),(len(pts),)*2).tocsr(); return sp.diags(1/np.asarray(W.sum(1)).ravel())@W
    A,B=ker(.30),ker(.62); x=np.random.default_rng(seed).normal(0,.4,len(pts)); x=x if start is None else start+x*.3
    for _ in range(it): x=np.tanh(5.5*(A@x-.93*(B@x)+bias*.11)+.35*x)
    return A@x
def scatter(P,n,seed):
    """points spread evenly over a grid surface"""
    a=P[:-1,:-1]; b=P[:-1,1:]; c=P[1:,:-1]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=-1); r=np.random.default_rng(seed); k=r.choice(ar.size,n,p=ar.ravel()/ar.sum()); i,j=np.unravel_index(k,ar.shape); u,v=r.random((2,n)); N=gridnormal(P)[i,j]; return a[i,j]+(b[i,j]-a[i,j])*u[:,None]+(c[i,j]-a[i,j])*v[:,None],N,i+v,j+u
def spread(pts,val,P,k=10,s=.06):
    d,i=cKDTree(pts).query(P.reshape(-1,3),k=k,workers=6); w=np.exp(-(d/s)**2)+1e-9; return ((val[i]*w).sum(1)/w.sum(1)).reshape(P.shape[:2])
