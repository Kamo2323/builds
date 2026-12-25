# Tileable sea textures: wave normal+height (FFT spectrum) and light caustics (photons refracted through that surface).
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter
out=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','app','public','assets','world')
N=1024
def surf(seed,kp,spread,wind):
    r=np.random.default_rng(seed); k=np.fft.fftfreq(N,1/N); KX,KY=np.meshgrid(k,k); K=np.hypot(KX,KY); K[0,0]=1
    a=np.arctan2(KY,KX); S=np.exp(-1.25*(kp/K)**2)/K**3.1*(.35+np.abs(np.cos(a-wind))**spread)*np.exp(-(K/260)**2)
    h=np.fft.ifft2((r.normal(size=(N,N))+1j*r.normal(size=(N,N)))*np.sqrt(S)).real; h-=h.mean(); return h/h.std()
h=surf(3,5,3,.6)
# sharpen crests a little so the surface looks like water and not like cloth
h=h+.18*(h*h-1); h/=h.std()
gy,gx=np.gradient(np.pad(h,1,mode='wrap')); gx=gx[1:-1,1:-1]; gy=gy[1:-1,1:-1]; s=1/np.percentile(np.hypot(gx,gy),97)*.75
n=np.stack([-gx*s,-gy*s,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
hh=np.clip(h/7+.5,0,1)
Image.fromarray(np.dstack([(n*.5+.5)*255,hh*255]).round().astype(np.uint8),'RGBA').save(os.path.join(out,'waves.png'))
def caustic(seed):
    h=surf(seed,4,1.2,1.1+seed); h=gaussian_filter(h,2.2,mode='wrap'); gy,gx=np.gradient(np.pad(h,1,mode='wrap')); gx=gx[1:-1,1:-1];gy=gy[1:-1,1:-1]
    s=1/np.hypot(gx,gy).std(); M=3; acc=np.zeros((N,N)); r=np.random.default_rng(seed+9)
    from scipy.ndimage import map_coordinates
    for i in range(M*M*2):
        jx=r.random((N,N)); jy=r.random((N,N)); yy,xx=np.mgrid[0:N,0:N]; px=xx+jx; py=yy+jy
        dx=map_coordinates(gx,[py,px],order=1,mode='wrap')*s; dy=map_coordinates(gy,[py,px],order=1,mode='wrap')*s
        for f in (17,21):
            tx=(px+dx*f)%N; ty=(py+dy*f)%N; acc+=np.bincount((ty.astype(int)%N*N+tx.astype(int)%N).ravel(),minlength=N*N).reshape(N,N)
    acc/=acc.mean(); return gaussian_filter(acc,.8,mode='wrap')
a,b=caustic(5),caustic(12)
print('caustic max',a.max(),np.percentile(a,[5,50,95,99]))
enc=lambda c:np.clip(np.sqrt(c/9),0,1)*255
foam=surf(21,11,.2,0); foam=np.clip(.5+foam*.22,0,1)*255
Image.fromarray(np.dstack([enc(a),enc(b),foam]).round().astype(np.uint8)).save(os.path.join(out,'caustics.png'))
