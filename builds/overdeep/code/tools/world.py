# Builds the planet's ground, the underside of the sea and the path. Output: app/public/assets/world/{ground,far,fields}.bin + world.json
import numpy as np, json, os
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from scipy.interpolate import PchipInterpolator
out=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','app','public','assets','world')
rng=np.random.default_rng(7)
# play area: x -256..256, z 100..-924 at 0.5 m
X0,X1,Z0,Z1=-256.,256.,100.,-924.; R=.5
W=int((X1-X0)/R); H=int((Z0-Z1)/R)
x=X0+(np.arange(W)+.5)*R; z=Z0-(np.arange(H)+.5)*R
X,Z=np.meshgrid(x,z)
def perlin(X,Z,f,seed):
    r=np.random.default_rng(seed); n=512; a=r.random((n,n))*2*np.pi; gx,gz=np.cos(a),np.sin(a)
    u=X*f; v=Z*f; i=np.floor(u).astype(int); j=np.floor(v).astype(int); fu=u-i; fv=v-j
    s=lambda t:t*t*t*(t*(t*6-15)+10)
    def g(di,dj): 
        ii=(i+di)%n; jj=(j+dj)%n; return gx[jj,ii]*(fu-di)+gz[jj,ii]*(fv-dj)
    su,sv=s(fu),s(fv)
    return ((g(0,0)*(1-su)+g(1,0)*su)*(1-sv)+(g(0,1)*(1-su)+g(1,1)*su)*sv)*1.5
def fbm(X,Z,f,o,seed,ridge=False,gain=.5):
    s=0;a=1;t=0
    for k in range(o):
        n=perlin(X,Z,f*2.03**k,seed+k*17); n=1-2*abs(n) if ridge else n
        s=s+a*n;t+=a;a*=gain
    return s/t
ss=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((t-a)/(b-a),0,1))
# the walk: x, z, y, half width
P=np.array([[0,46,72,9],[0,20,72,10],[4,2,72,9],[22,-6,71,5],[42,-20,64,4],[54,-44,50,4],[48,-72,33,4.5],[30,-94,18,5],[10,-118,9,8],[-8,-140,6.5,11],[-16,-164,6,7],[-8,-188,7,6],[8,-212,8.5,11],[14,-236,12,6],[4,-258,19,4],[-6,-276,26,3.6],[-4,-288,28,3.4],[30,-306,28.5,3.4],[40,-322,28,5],[30,-344,25,12],[8,-368,23,18],[-10,-394,20,9],[-14,-420,14,6],[-2,-446,9.5,8],[8,-472,8.5,11],[4,-498,9,7],[0,-518,10,5],[0,-545,12,6],[0,-570,12,14]],float)
d=np.r_[0,np.cumsum(np.hypot(np.diff(P[:,0]),np.diff(P[:,1])))]
t=np.arange(0,d[-1],.5); path=np.stack([PchipInterpolator(d,P[:,k])(t) for k in range(4)],1)
# nearest path point per texel at quarter res
q=8; Xq,Zq=X[::q,::q],Z[::q,::q]
best=np.full(Xq.shape,1e9); idx=np.zeros(Xq.shape,int)
for k in range(0,len(path),2):
    dd=np.hypot(Xq-path[k,0],Zq-path[k,1]); m=dd<best; best[m]=dd[m]; idx[m]=k
up=lambda a:map_coordinates(a,[np.arange(H)/q,np.arange(W)/q][0][:,None]*np.ones(W)[None] if 0 else np.stack(np.meshgrid(np.arange(H)/q,np.arange(W)/q,indexing='ij')),order=1,mode='nearest')
pd=up(best); py=up(gaussian_filter(path[idx,2],1.2)); pw=up(gaussian_filter(path[idx,3],1.2))
nb=fbm(X,Z,1/90,5,3); nr=fbm(X+20*nb,Z-20*nb,1/70,6,11,True); nd=fbm(X,Z,1/14,4,29); nf=fbm(X,Z,1/3.2,3,41)
# base: forest valley floor
valley=5+4*nb+1.4*nd
# the Ledge headland: a plateau with a broken cliff line facing -z
edge=-15+7*fbm(X,Z,1/38,4,51)+3.2*fbm(X,Z,1/9,3,57)-0.0016*(X)**2*np.where(X<0,1,.25)
k=ss(-13,0,Z-edge)      # 0 below the cliff, 1 on top
ledge=71.5+.9*nd+.2*nf+7*ss(26,120,np.abs(X))*nr+10*ss(50,100,Z)*(1+nr)
g=valley*(1-k**1.6)+ledge*k**1.6
# side ranges that close the valley in
side=ss(92,215,np.abs(X+8*nb*3))
g+=side*(74+60*nr)*ss(110,-60,Z)*(1-.75*k)
# the canyon ridge between forest and meadow, with a gorge cut through it
rid=np.exp(-((Z+292+14*nb)/34)**4)
wall=62+34*nr+8*nd
gor=np.abs(X-(16+10*np.sin(Z/26)))           # gorge centre line
cut=ss(15+5*nd,38+7*nd,gor)
g=g*(1-rid)+rid*(-6+1.5*nd)*(1-cut)+rid*cut*wall
# meadow: a raised open bowl
me=np.exp(-(((X-8)/80)**4+((Z+366)/42)**4)); g=g*(1-me)+me*(22.5+1.6*nb+.5*nd)
# Lull: rock wall with a gate, then a flat terrace around the lake
gw=np.exp(-((Z+528+5*nb)/15)**4); g=g*(1-gw)+gw*(64+26*nr+4*nd)
lr=np.hypot(X,Z+640); c=ss(118,92,lr); g=g*(1-c)+c*11.6
lk=ss(63.5,61.5,lr); g=g*(1-lk)+lk*3.5
# press the path in
wob=pd+1.6*nd
pm=1-ss(pw*.75,pw*1.9+3,wob); g=g*(1-pm)+(py+.35*nd+.09*nf)*pm
# bridge gap: the path line crosses the gorge in the air
br=(1-ss(2,9,np.abs(np.hypot(X-13,Z+297.3)-0)-15))
g=np.where(br>0,g*(1-br)+br*np.minimum(g,-5+1.2*nd+cut*30),g)
# gate tunnel is flat
gt=(np.abs(X)<6.2)&(Z<-509)&(Z>-552); g=np.where(gt,np.minimum(g,11.4),g)
g=gaussian_filter(g,.7)
gy,gx=np.gradient(g,R); slope=np.sqrt(gx**2+gy**2)
# fields at 4 m: sea underside height, sea thickness (light), canopy density, wetness
fz=8; Xf,Zf=X[::fz,::fz],Z[::fz,::fz]
bump=lambda cx,cz,rx,rz:np.exp(-(((Xf-cx)/rx)**2+((Zf-cz)/rz)**2))
nn=fbm(Xf,Zf,1/160,3,71)
sea=158+13*nn
sea+=-26*bump(6,-250,260,110)
sea+=-62*bump(4,-395,230,95)
sea+=-34*bump(-4,-480,200,75)
sea+=16*bump(0,-650,190,90)
thick=.34+.16*nn+1.0*bump(-4,-463,120,44)-.16*bump(8,-366,90,34)-.34*bump(0,-640,90,80)-.12*bump(0,0,90,60)
thick=np.clip(thick,.04,1.3)
json.dump(dict(rect=[X0,X1,Z0,Z1],res=R,w=W,h=H,fw=Xf.shape[1],fh=Xf.shape[0],path=np.round(path[::4],2).tolist(),lake=[0,-640,62,11.1],ymin=float(g.min()),ymax=float(g.max())),open(os.path.join(out,'world.json'),'w'))
lo,hi=g.min(),g.max(); np.round((g-lo)/(hi-lo)*65535).astype('<u2').tofile(os.path.join(out,'ground.bin'))
np.stack([sea,thick],-1).astype('<f4').tofile(os.path.join(out,'sea.bin'))
m=np.zeros((H,W,4),np.uint8)
m[...,0]=np.clip(ss(.65,1.25,slope),0,1)*255                                  # rock
m[...,1]=np.clip(1-ss(pw*.35,pw*.95,wob),0,1)*255                              # trodden path
m[...,2]=np.clip(ss(-.1,.5,nd+nb*.8)*(1-ss(.3,.8,slope)),0,1)*255              # moss
wet=np.clip(ss(.25,.6,-nd+.25*fbm(X,Z,1/7,3,91))*(1-ss(.12,.3,slope)),0,1); m[...,3]=wet*255
m[::1].tofile(os.path.join(out,'mask.bin'))
from PIL import Image
sh=np.clip(.55+.45*(-(gx*.6)+(gy*.6))/np.sqrt(1+slope**2),0,1); v=(g-lo)/(hi-lo)
im=np.stack([sh*(120+110*v),sh*(90+130*v),sh*(90+100*v)],-1); im[pm>.6]=im[pm>.6]*.5+np.array([120,110,20])
Image.fromarray(np.clip(im,0,255).astype(np.uint8)).resize((W//2,H//2)).save(os.path.join(out,'..','..','..','..','temp','ground.png'))
print('ground',W,H,round(lo,1),round(hi,1),'path m',round(d[-1]),'bytes',W*H*2)
