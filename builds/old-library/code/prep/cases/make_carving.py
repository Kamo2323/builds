"""python -B prep/cases/make_carving.py [name ...]   Carved oak as height maps, my own drawing in the manner of 1600 to 1650.
Saves assets_cases/carve_NAME.npy, 1 point per mm, float16, channels: height in mm, worn high place, dirt in the hollow."""
import sys,cv2,numpy as np
from math import *
cv2.setNumThreads(1)
Q=3
class Field:
    def __init__(s,w,h,seed):
        s.w,s.h=w,h; s.z=np.zeros((h*Q,w*Q),np.float32); s.rng=np.random.default_rng(seed)
        s.y,s.x=np.mgrid[0:h*Q,0:w*Q].astype(np.float32)/Q
        s.cut=np.zeros_like(s.z)
    def mask(s,polys):
        m=np.zeros(s.z.shape,np.uint8); cv2.fillPoly(m,[np.rint(np.array(p)*Q*16).astype(np.int32) for p in polys],1,shift=4); return m
    def lines(s,polys,t):
        m=np.zeros(s.z.shape,np.uint8)
        for p in polys: cv2.polylines(m,[np.rint(np.array(p)*Q*16).astype(np.int32)],False,1,max(1,int(t*Q)),cv2.LINE_AA,4)
        return m
    def edge(s,m): return cv2.distanceTransform(m,cv2.DIST_L2,5)/Q
    def far(s,polys): return cv2.distanceTransform(1-s.lines(polys,.34),cv2.DIST_L2,5)/Q
    def up(s,m,height,soft=2.,shape=None):
        """Leave wood standing: steep side, rounded shoulder."""
        d=s.edge(m); z=height*(1-np.exp(-d/soft))
        if shape is not None: z=z*shape
        s.z=np.where(m>0,np.maximum(s.z,z),s.z)
    def groove(s,polys,depth,width): s.z=s.z-depth*np.exp(-(s.far(polys)/width)**2)*(s.z>.8)
    def noise(s,scale):
        n=s.rng.standard_normal((int(s.h/scale)+3,int(s.w/scale)+3)).astype(np.float32)
        return cv2.resize(n,(s.z.shape[1],s.z.shape[0]),interpolation=cv2.INTER_CUBIC)
    def done(s,name,ground=True,sway=1.):
        # A hand never repeats a shape: shift everything by up to 1 mm, then add gouge marks and a punched ground.
        z=cv2.remap(s.z,(s.x+.8*sway*s.noise(34)+.25*s.noise(9))*Q,(s.y+.6*sway*s.noise(30)+.25*s.noise(9))*Q,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        z=z+.35*s.noise(28)+.12*s.noise(5)
        if ground:
            low=np.clip(1-z/1.6,0,1); n=int(s.w*s.h/13); m=np.zeros_like(z)
            for x,y in zip(s.rng.uniform(0,s.w*Q,n),s.rng.uniform(0,s.h*Q,n)): cv2.circle(m,(int(x),int(y)),int(1.1*Q),1.,-1)
            z=z-.7*low*cv2.GaussianBlur(m,(0,0),.5*Q)
        z=cv2.GaussianBlur(z,(0,0),.35*Q)
        a=cv2.GaussianBlur(z,(0,0),4*Q); worn=np.clip((z-a)/2.2,0,1); dirt=np.clip((a-z)/2.4+.35*np.clip(1-z/2.,0,1)*(1 if ground else 0),0,1)
        out=np.stack([cv2.resize(k,(s.w,s.h),interpolation=cv2.INTER_AREA) for k in(z,worn,dirt)],-1)
        np.save(f'assets_cases/carve_{name}.npy',out.astype(np.float16)); print(name,out.shape,'height mm',out[...,0].min().round(1),out[...,0].max().round(1)); return out

def leaf(f,p,a,length,width,bend,lobes=4,height=7.5):
    """A lobed oak leaf along a bent rib that starts at p in direction a."""
    n=90; s=np.linspace(0,1,n); t=a+bend*s**1.15
    c=np.array(p,float)+np.stack([np.cumsum(np.cos(t)),np.cumsum(np.sin(t))],-1)*length/n; nn=np.stack([-np.sin(t),np.cos(t)],-1)
    body=np.sin(pi*np.clip(s,0,1)**.72)**.75
    sides=[]; veins=[c[4:-5]]
    for k in(-1,1):
        ph=f.rng.uniform(-.12,.12); lob=.60+.40*np.abs(np.sin(pi*(lobes*s**.92+ph)))**.7
        w=width*body*lob*f.rng.uniform(.9,1.08); sides.append(c+k*nn*w[:,None])
        for j in range(lobes):
            i=int(n*((j+.42-ph)/lobes)**1.09); i=min(max(i,6),n-8); i0=max(i-11,2)
            q=np.linspace(0,1,10)[:,None]; tip=c[i]+k*nn[i]*w[i]*.80; veins.append(c[i0]*(1-q)+tip*q+k*0*q)
    m=f.mask([np.vstack([sides[0],sides[1][::-1]])]); d=f.far(veins)
    # The leaf blade swells between its veins and dips along them.
    f.up(m,height,3.2,shape=.70+.30*np.clip(d/7.,0,1)); f.groove([veins[0]],2.0,1.5); f.groove(veins[1:],1.1,1.1); return c

def band(f,poly,t,height,soft=1.6,lines=()):
    m=f.lines([poly],t); f.up(m,height,soft)
    if lines:
        d=f.far([poly])
        for o,depth in lines: f.z=f.z-depth*np.exp(-((d-o)/.8)**2)*(m>0)

def rosette(f,cx,cy,r,petals,height=6.):
    dx,dy=f.x-cx,f.y-cy; q=np.hypot(dx,dy); a=np.arctan2(dy,dx)+f.rng.uniform(0,2)
    rim=r*(.80+.20*np.abs(np.cos(petals*a/2))**.6); m=(q<rim).astype(np.uint8)
    cup=.55+.45*np.abs(np.cos(petals*a/2))**.8; f.up(m,height,2.2,shape=cup*np.clip(.55+q/r*.6,0,1)); f.up((q<r*.27).astype(np.uint8),height,2.)

def border(f,b,height):
    m=np.ones(f.z.shape,np.uint8); k=int(b*Q); m[k:-k,k:-k]=0; f.up(m,height,1.2)

def vine(w=1978,h=86,seed=3):
    f=Field(w,h,seed); lam=w/6.; A=21.; x=np.linspace(-20,w+20,900); y=h/2+A*np.sin(2*pi*x/lam)
    for i in range(-1,13):
        x0=lam*(i/2+.02); up=1 if i%2 else -1
        # The leaf leaves the stem near the crossing and turns back into the hollow of the wave.
        p=(x0+lam*.02,h/2+A*sin(2*pi*(x0+lam*.02)/lam)); leaf(f,p,up*.50+f.rng.uniform(-.07,.07),f.rng.uniform(146,158),f.rng.uniform(33,37),-up*.92,lobes=4,height=8.)
        q=x0+lam*.44; r=[(q+7*cos(t)*(1-t/14),h/2-up*A*.12+up*0+7*sin(t)*(1-t/14)) for t in np.linspace(0,7,40)]
        rosette(f,x0+lam*.43,h/2+up*(-4),5.2,5,5.)
    band(f,np.stack([x,y],-1),8.5,9.5,3.2)
    return f.done('vine')

def lunette(w=560,h=86,seed=5):
    f=Field(w,h,seed); n=5; p=w/n; R=p/2-1
    for i in range(n):
        cx=(i+.5)*p; q=np.hypot(f.x-cx,(f.y-(h-6))*.80); a=np.arctan2((h-6)-f.y,f.x-cx)
        up=(f.y<h-6)
        f.up(((q<R)&(q>R-8)&up).astype(np.uint8),7.,1.3); f.z-=2*np.exp(-((q-R+4)/.9)**2)*up*(f.z>1)
        k=7; blade=np.abs(np.sin(k*a)); m=((q<(R-11)*(.70+.30*blade**.7))&(q>11)&up&(blade>.18)).astype(np.uint8); f.up(m,6.2,2.6,shape=.62+.38*blade)
        f.up(((q<9)&up).astype(np.uint8),6.5,3.)
        for s in(-1,): leaf(f,(cx+p/2,h-10),-pi/2+s*.0,44,8.5,.0,lobes=3,height=6.)
    m=np.zeros(f.z.shape,np.uint8); m[int((h-6)*Q):]=1; f.up(m,6.5,1.2)
    return f.done('lunette')

def guilloche(w=1978,h=54,seed=8,name='guilloche',n=None):
    f=Field(w,h,seed); n=n or round(w/62); lam=2*w/n; A=h/2-9; k=2*pi/lam
    x=np.linspace(-9,w+9,1600)
    for i in range(n+1): rosette(f,(i+.5)*lam/2,h/2,8.6,6,5.2)
    a=f.z.copy(); f.z[:]=0; sets=[]
    for s in(1,-1):
        band(f,np.stack([x,h/2+s*A*np.sin(k*x)],-1),11,6.6,1.5,lines=((0.,1.5),(3.6,1.3))); sets.append(f.z.copy()); f.z[:]=0
    # One strap passes over, then under.
    c=np.floor(f.x/(lam/2)+.5).astype(int)%2; top=np.where(c==0,sets[0],sets[1]); low=np.where(c==0,sets[1],sets[0])
    f.z=np.maximum(np.where(top>.7,top,np.minimum(low,6.6)),a)
    return f.done(name)

def arch(w=452,h=920,seed=13,name='arch'):
    f=Field(w,h,seed); cx=w/2; pw=52; imp=250; R1=cx-pw+6; R0=R1-40; X=np.abs(f.x-cx); q=np.hypot(f.x-cx,f.y-imp); a=np.arctan2(imp-f.y,f.x-cx)
    border(f,9,8.)
    # Pilasters with three grooves, a base and an impost block.
    pil=((X<cx-12)&(X>cx-12-pw+10)&(f.y>imp+24)&(f.y<h-42)).astype(np.uint8); f.up(pil,7.5,1.2)
    for o in(-11,0,11):
        u=np.abs(X-(cx-12-21)-o); g=np.clip(1-(u/4.2)**2,0,1)*np.clip((f.y-imp-44)/8,0,1)*np.clip((h-62-f.y)/8,0,1); f.z-=4.2*np.sqrt(g)*(f.z>1)
    for y0,y1,o,z in((imp,imp+9,2,11),(imp+9,imp+17,5,9),(imp+17,imp+24,8,8),(h-42,h-34,7,9),(h-34,h-9,3,10.5)):
        f.up(((X<cx-9+0*o)&(X>cx-pw-8+o)&(f.y>=y0)&(f.y<y1)).astype(np.uint8),z,1.4)
    ring=((q<R1)&(q>R0)&(f.y<=imp)).astype(np.uint8); f.up(ring,8.,1.3)
    n=21; blade=np.abs((a/pi*n)%1-.5)*2; t=np.clip((q-R0-7)/(R1-R0-14),0,1)*((q>R0+7)&(q<R1-7)&(f.y<=imp))
    f.z=np.where((ring>0)&(t>0),3.4+4.6*np.sqrt(np.clip(1-(blade/(.45+.45*np.sqrt(t)))**2,0,1))*np.clip((1-t)/.10,0,1)**.5*np.clip(t/.08,0,1),f.z)
    for s in(-1,1):
        x0=cx+s*(cx-16); y0=18
        ang=pi/2+s*.80; leaf(f,(x0,y0),ang,112,19,s*.25,lobes=4,height=7.); leaf(f,(x0-s*4,y0),pi/2+s*1.35,120,10,-s*.12,lobes=4,height=6.); leaf(f,(x0,y0+4),pi/2+s*.18,120,10,s*.10,lobes=4,height=6.)
    if name=='scrolls':
        scrolls(f,cx,imp,h); return f.done(name,sway=.45)
    # A plant with two pairs of leaves and a flower stands in the arch.
    base=h-60; xs=lambda y:cx+3*np.sin((y-base)/60.); yy=np.linspace(base,imp-40,80); band(f,np.stack([xs(yy),yy],-1),8,6.8,2.4)
    for i,(y,l,wd,b) in enumerate(((base-20,206,37,1.0),(base-165,192,36,1.05),(base-305,170,33,1.1),(base-430,122,25,1.1))):
        for s in(-1,1): leaf(f,(cx,y),-pi/2+s*1.16,l*f.rng.uniform(.96,1.03),wd,-s*b*(.9 if i<2 else 1),lobes=5,height=7.)
    for s in(-1,1): leaf(f,(cx,imp+22),-pi/2+s*.62,104,21,s*.30,lobes=3,height=6.6); leaf(f,(cx+s*8,base-70),-pi/2+s*.46,120,13,s*.55,lobes=3,height=6.); leaf(f,(cx+s*6,base-200),-pi/2+s*.44,112,12,s*.55,lobes=3,height=6.)
    rosette(f,cx,imp-34,46,8,8.)
    for s in(-1,1): rosette(f,cx+s*104,imp+118,19,6,6.); rosette(f,cx+s*112,imp+262,18,6,6.); rosette(f,cx+s*112,h-88,22,7,6.)
    f.up(f.mask([[(cx-46,h-10),(cx-36,h-48),(cx+36,h-48),(cx+46,h-10)]]),7.5,2.); f.up((np.hypot((f.x-cx)/1.25,(f.y-(h-52))*2.2)<34).astype(np.uint8),9.,2.5)
    return f.done('arch',sway=.45)

def lozenge(w=452,h=470,seed=21):
    f=Field(w,h,seed); cx,cy=w/2,h/2; border(f,9,7.5); d=np.abs(f.x-cx)/(cx-16)+np.abs(f.y-cy)/(cy-16)
    for lo,hi,z in((.88,1.0,7.),(.70,.76,5.5)): f.up(((d<hi)&(d>lo)).astype(np.uint8),z,1.3)
    f.z-=1.8*np.exp(-((d-.94)/.010)**2)*(f.z>1)
    for i in range(8):
        a=i*pi/4+pi/8*0; l=96 if i%2==0 else 62; leaf(f,(cx+24*cos(a),cy+24*sin(a)),a,l,17 if i%2==0 else 12,0,lobes=3,height=6.6)
    rosette(f,cx,cy,34,8,8.)
    for sx in(-1,1):
        for sy in(-1,1):
            c=(cx+sx*(cx-20),cy+sy*(cy-20)); a=atan2(-sy,-sx); leaf(f,c,a,100,24,.0,lobes=4,height=7.); leaf(f,c,a+.62,84,11,.12,lobes=3,height=6.); leaf(f,c,a-.62,84,11,-.12,lobes=3,height=6.)
    return f.done('lozenge',sway=.6)

def spiral(cx,cy,r,turns,start,way,n=90):
    t=np.linspace(0,1,n); a=start+way*turns*2*pi*t; q=r*(1-.80*t); return np.stack([cx+q*np.cos(a),cy+q*np.sin(a)],-1)

def scrolls(f,cx,imp,h):
    """Inside the arch: pairs of S-shaped scrolls, one above the other, with roses and long leaves."""
    base=h-70; mid=np.stack([np.full(40,cx),np.linspace(base,imp-60,40)],-1); band(f,mid,9,6.5,2.4)
    for i,(y,r) in enumerate(((base-70,62),(base-235,60),(base-400,56))):
        for s in(-1,1):
            c=spiral(cx+s*70,y,r,1.45,pi if s>0 else 0,s); band(f,c,11,7.5,2.2,lines=((3.4,1.2),)); rosette(f,cx+s*70,y,20,6,7.)
            leaf(f,(cx+s*70+s*r*.7,y-r*.72),-pi/2+s*.55,64,15,-s*.3,lobes=3,height=6.4); leaf(f,(cx+s*8,y+r*.9),-pi/2+s*1.2,60,12,s*.3,lobes=3,height=6.)
    for s in(-1,1): leaf(f,(cx,imp+10),-pi/2+s*.75,128,24,-s*.35,lobes=4,height=7.)
    f.up(f.mask([[(cx,imp-140),(cx+40,imp-92),(cx+30,imp-30),(cx,imp-6),(cx-30,imp-30),(cx-40,imp-92)]]),8.5,3.); f.groove([[(cx-16,imp-110),(cx-9,imp-20)],[(cx+16,imp-110),(cx+9,imp-20)]],2.2,1.6)
    f.up((np.hypot((f.x-cx)/1.2,(f.y-(h-44))*1.5)<44).astype(np.uint8),8.,2.6)

def linen(w=452,h=920,seed=31,name='linen',folds=3):
    """Linenfold: folded cloth in oak, with the hem cut in curves at both ends."""
    f=Field(w,h,seed); p=(w-44)/folds; u=((f.x-22)/p)%1; k=np.floor((f.x-22)/p); side=(f.x>22)&(f.x<w-22)
    v=np.abs(u-.5)*2
    roll=np.where(v<.16,9.-1.5*(v/.16)**2,np.where(v<.42,3.2+4.*np.clip((v-.16)/.26,0,1)**2,np.where(v<.72,7.4-2.2*np.sin(pi*(v-.42)/.30),7.2*np.sqrt(np.clip(1-((v-.72)/.28)**2,0,1))+.3)))
    hem=26+15*np.cos(2*pi*u)+9*np.cos(4*pi*u+.4)+3*np.sin(k*2.1); d=np.minimum(f.y-hem-14,(h-14-hem)-f.y)
    f.z=np.where(side,roll*(1-np.exp(-np.clip(d,0,99)/1.3)),0).astype(np.float32); f.z-=1.6*np.exp(-((d-9)/1.3)**2)*(f.z>1)
    return f.done(name,ground=False,sway=.6)

def strap(w=452,h=920,seed=37):
    """Strapwork: one long band that crosses itself into rings and lozenges, with a rose in every eye."""
    f=Field(w,h,seed); cx=w/2; border(f,10,8.); n=3; p=(h-60)/n; sets=[]
    t=np.linspace(0,1,900); y=30+t*(h-60)
    for s in(1,-1):
        a=np.sin(pi*n*t); band(f,np.stack([cx+s*150*np.sign(a)*np.abs(a)**.8,y],-1),19,7.5,1.6,lines=((0.,1.4),(6.2,1.4))); sets.append(f.z.copy()); f.z[:]=0
    f.z=np.maximum(np.where((np.floor((f.y-30)/p+.5).astype(int)%2==0),np.where(sets[0]>1,sets[0],sets[1]),np.where(sets[1]>1,sets[1],sets[0])),0)
    for i in range(n):
        c=30+p*(i+.5); q=np.hypot(f.x-cx,f.y-c); f.up(((q<92)&(q>78)).astype(np.uint8),6.5,1.4); rosette(f,cx,c,58,8+2*(i%2),8.5)
        for k in range(4): leaf(f,(cx+100*cos(k*pi/2+pi/4)*.80,c+100*sin(k*pi/2+pi/4)*.80),k*pi/2+pi/4,34,10,0,lobes=2,height=5.6)
    for i in range(n+1):
        for s in(-1,1):
            c=30+p*i; g=1 if i<n else -1
            if i==0: g=1
            leaf(f,(cx+s*196,min(max(c,26),h-26)),(pi/2*g if i in(0,n) else pi/2)+s*.5*(1 if g>0 else -1),96,20,0,lobes=3,height=6.4)
            if 0<i<n: leaf(f,(cx+s*196,c),-pi/2-s*.5,96,20,0,lobes=3,height=6.4)
    b=np.zeros(f.z.shape,np.uint8); k=int(10*Q); b[:k]=1; b[-k:]=1; b[:,:k]=1; b[:,-k:]=1; f.up(b,8.,1.2)
    return f.done('strap',sway=.6)

def roundel(w=452,h=470,seed=41):
    f=Field(w,h,seed); cx,cy=w/2,h/2; border(f,10,7.5); q=np.hypot(f.x-cx,f.y-cy); a=np.arctan2(f.y-cy,f.x-cx); R=cx-22
    f.up(((q<R)&(q>R-13)).astype(np.uint8),8.,1.4); f.up(((q<R-62)&(q>R-72)).astype(np.uint8),7.,1.4)
    n=26; b=np.abs((a/(2*pi)*n)%1-.5)*2; t=np.clip((q-(R-60))/45,0,1); lobe=(q<R-15)&(q>R-60)
    f.z=np.where(lobe,np.maximum(f.z,1.5+6.*np.sqrt(np.clip(1-(b/(.5+.4*t))**2,0,1))*np.clip((1-t)/.12,0,1)**.5),f.z).astype(np.float32)
    rosette(f,cx,cy,R-80,8,8.5); rosette(f,cx,cy,36,6,10.)
    for sx in(-1,1):
        for sy in(-1,1): c=(cx+sx*(cx-18),cy+sy*(cy-18)); leaf(f,c,atan2(-sy,-sx),74,22,0,lobes=3,height=6.8)
    return f.done('roundel',sway=.6)

ALL=dict(vine=vine,lunette=lunette,guilloche=guilloche,arch=arch,lozenge=lozenge,scrolls=lambda:arch(seed=17,name='scrolls'),linen=linen,strap=strap,roundel=roundel,linen_low=lambda:linen(h=470,seed=33,name='linen_low',folds=3))
if __name__=='__main__':
    for n in sys.argv[1:] or ALL: ALL[n]()
