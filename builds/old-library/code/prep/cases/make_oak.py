"""python -B prep/cases/make_oak.py rail|board   One seamless oak texture from the full-size CC0 museum photos.
4 pixels per mm, 2048 x 512 mm, grain along U. The light in the photo is divided out. Pores, rays and stains stay.
First step per photo: python -B prep/cases/make_oak.py cut A|C   saves the boards as small files, because the photos are large."""
import cv2,sys,numpy as np
cv2.setNumThreads(1)
F={'A':('downloads/oak/146093_full.tif','downloads/oak/146093.jpg',2.36),'C':('downloads/oak/148179_full.tif','downloads/oak/148179.jpg',2.2)}
# photo, how many times lower the photo is than the board (a sloping lid), box in the 3400 pixel version, grain, part to keep after turning, spots to paint out
P={'p0':('A',1,(292,545,470,1580),'v',(0,1035,0,178),[(305,8,30,26),(718,0,32,22),(958,0,30,14),(433,6,14,14),(635,6,12,12),(893,156,26,22),(991,156,24,22)]),
   'p1':('A',1,(500,528,1530,700),'h',(0,1030,0,172),[]),
   'p2':('A',1,(530,1368,2680,1512),'h',(0,2150,2,142),[(140,58,44,44),(742,0,46,96),(1540,58,44,44),(1610,0,46,24)]),
   'p3':('A',1,(1168,750,1308,1350),'v',(0,600,2,138),[]),
   'p4':('A',1,(1720,528,2700,700),'h',(610,980,0,172),[]),
   'p5':('A',1,(2010,750,2160,1350),'v',(0,600,36,150),[]),
   'p6':('A',1,(2850,560,3030,1580),'v',(0,1010,46,180),[]),
   'p7':('C',1.76,(420,470,3000,700),'h',(0,1060,8,222),[]),
   'p8':('C',1.76,(420,470,3000,700),'h',(1240,2580,8,222),[])}
T=4.
def lin(b): x=b.astype(np.float32)/255; return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def srgb(x): x=np.clip(x,0,1); return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)
def blur(x,su,sv):
    # A wide blur on a small copy.
    h,w=x.shape[:2]; q=cv2.resize(x,(w//8,h//8),interpolation=cv2.INTER_AREA); one=np.ones(q.shape[:2],np.float32); k=dict(ksize=(0,0),sigmaX=su/8,sigmaY=sv/8,borderType=cv2.BORDER_CONSTANT)
    q=cv2.GaussianBlur(q,**k)/cv2.GaussianBlur(one,**k)[...,None]; return cv2.resize(q,(w,h),interpolation=cv2.INTER_LINEAR)
def cut(which):
    full,small,s=F[which]; a=cv2.imread(full); b=cv2.imread(small); k=a.shape[1]/b.shape[1]; print(full,a.shape,'scale',round(k,3),'pixels per mm',round(s*k,2)); del b
    for n,(w,tall,(x0,y0,x1,y1),g,(u0,u1,v0,v1),spots) in P.items():
        if w!=which: continue
        im=a[int(y0*k):int(y1*k),int(x0*k):int(x1*k)].copy()
        if g=='v': im=cv2.rotate(im,cv2.ROTATE_90_CLOCKWISE)
        if spots:
            m=np.zeros(im.shape[:2],np.float32)
            for x,y,ww,h in spots: m[int(max(y,0)*k):int((y+h)*k),int(x*k):int((x+ww)*k)]=1
            sh=np.roll(im,int(70*k),1); m=cv2.GaussianBlur(m,(0,0),3*k)[...,None]; im=(im*(1-m)+sh*m).astype(np.uint8)
        im=im[int(v0*k):int(v1*k),int(u0*k):int(u1*k)]; f=T/(s*k)
        im=cv2.resize(im,None,fx=f,fy=f*tall,interpolation=cv2.INTER_AREA if f*tall<1 else cv2.INTER_CUBIC); cv2.imwrite(f'work/cases/board_{n}.png',im); print(n,im.shape)
def patch(n,gain):
    l=np.log(lin(cv2.imread(f'work/cases/board_{n}.png')[:,:,::-1])+.002); m=l.reshape(-1,3).mean(0); r=l-blur(l,300,140)
    g=(r@np.float32([.35,.5,.15]))[...,None]; c=.6*(r-g)
    # Fine grain counts more than broad stains, because the film's dark tones press contrast together.
    fine=g-cv2.GaussianBlur(g,(0,0),9)[...,None]; return (g+(gain-1)*fine+c).astype(np.float32),np.exp(m)-.002
def build(names,seed,mean,gain,W=8192,H=2048):
    rng=np.random.default_rng(seed); got={n:patch(n,gain)[0] for n in names}
    for n,r in got.items(): print(n,r.shape,'spread',r.std((0,1)).round(2))
    R=np.zeros((H,W,3),np.float32); last=None; v=0; many=len(names)>2; rows=[]
    low=min(r.shape[0] for r in got.values()); step=H/round(H/(low*.80))
    while v<H-1:
        u=int(rng.integers(0,W)); end=u+W
        while u<end:
            n=rng.choice([k for k in names if k!=last or not many]); last=n; r=got[n]; w=min(r.shape[1],int(rng.integers(1100,1900))); rows.append((int(v)+int(rng.integers(-12,12)),u,n,int(rng.integers(0,r.shape[1]-w+1)),w)); u+=w-280
        v+=step
    ramp=lambda k,f:np.clip(np.minimum(np.arange(k),np.arange(k)[::-1])/f,0,1)
    for v,u,n,x,w in rows:
        r=got[n][:,x:x+w]
        if many and rng.random()<.5: r=r[:,::-1]
        if many and rng.random()<.5: r=r[::-1]
        h=r.shape[0]; a=np.outer(ramp(h,34),ramp(w,260)).astype(np.float32); a=(a*a*(3-2*a))[...,None]; ix=np.ix_(np.arange(v,v+h)%H,np.arange(u,u+w)%W); R[ix]=R[ix]*np.sqrt(1-a*a)+a*r
    R-=R.reshape(-1,3).mean(0); np.clip(R,-1.9,1.6,out=R); np.exp(R,out=R); R*=np.float32(mean)/R.reshape(-1,3).mean(0); return R
def bump(x):
    l=np.log(x@np.float32([.3,.6,.1])+.003); w=lambda q,s:cv2.GaussianBlur(q,(0,0),s,borderType=cv2.BORDER_REFLECT); h=w(l,.7)-w(l,14); return np.clip(.5+h/(6*h.std()),0,1)
if __name__=='__main__':
    MEAN=(.078,.0435,.0235); what=sys.argv[1]
    if what=='cut': cut(sys.argv[2]); sys.exit()
    names,seed,gain=dict(rail=(('p0','p1','p2','p3','p4','p5','p6','p3'),5,1.9),board=(('p7','p8'),11,1.8))[what]
    x=build(tuple(dict.fromkeys(names)),seed,MEAN,gain); out=np.empty(x.shape,np.uint8)
    for i in range(0,len(x),256): out[i:i+256]=np.rint(srgb(x[i:i+256])*255)[:,:,::-1]
    cv2.imwrite(f'assets_cases/oak_{what}.jpg',out,[1,92]); del out; cv2.imwrite(f'assets_cases/oak_{what}_height.jpg',np.rint(bump(x)*255).astype(np.uint8),[1,90])
    s=cv2.imread(f'assets_cases/oak_{what}.jpg'); cv2.imwrite(f'work/cases/v_{what}.jpg',np.vstack([cv2.resize(s[:1600,:3800],(960,404),interpolation=cv2.INTER_AREA),s[300:800,1000:1960]]),[1,88])
