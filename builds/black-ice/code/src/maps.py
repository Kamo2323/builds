import numpy as np, cv2 as cv, sys, os
from numpy import sin,cos,exp,clip,pi
from pathlib import Path
os.makedirs('tex',exist_ok=True)
cv.setNumThreads(3)
rng=np.random.default_rng(411)
def noise(w,h,f,fy=None):
    a=rng.standard_normal((max(1,round(h/(fy or f))),max(1,round(w/f))),dtype='f')
    return cv.resize(a,(w,h),interpolation=cv.INTER_CUBIC)
def fb(w,h,f,n=7,a=.58,ratio=1):
    return sum(noise(w,h,max(1,f/2**i),max(1,f*ratio/2**i))*a**i for i in range(n))
def save(name,A):
    im=clip(A,0,255).astype('uint8')
    if im.ndim==3:im=im[:,:,::-1]
    cv.imwrite('tex/'+name+'.png',im)
    cv.imwrite('work/'+name+'.jpg',cv.resize(im,(900,round(im.shape[0]*900/im.shape[1])),interpolation=cv.INTER_AREA))
    print(name,flush=True)
def sky():
    w,h=7200,1850
    x=np.arange(w,dtype='f')/20-180
    # Elevations run from +87.5 down to -5 degrees
    layers=[]
    for i in range(4):
        taper=clip(abs(x+3)/26,0,1)
        n=fb(w,1,266,10,.60)[0]
        ridge=clip((4.6+4*taper+np.abs(n)*3.2+1.6*sin(x*.32))*(1-i*.20),.4,23)
        layers.append(ridge*(.22+.78*clip(abs(x-6)/20,0,1)))
    sky=np.empty((h,w,3),'uint8')
    density=fb(w,h,490,9,.63,.24)
    wisps=fb(w,h,210,8,.59,.12)
    stars=rng.random((h,w),dtype='f')
    for s in range(0,h,100):
        y=(87.5-np.arange(s,min(s+100,h),dtype='f')[:,None]/20)
        X=x[None,:]
        d=np.hypot((X-6)*.99,y-8)
        warm=exp(-abs(X-6)/35)
        c=density[s:s+100]; u=wisps[s:s+100]
        cov=clip((c+.22*u-.38)*1.12,0,1)*clip((y-1)/7,0,1)
        rim=clip((c+.32*u+.40)*1.6,0,1)*(1-cov)
        # Separate the chromatic bands of scattered sunlight
        band=exp(-np.maximum(y,0)/10)
        C=np.empty((*d.shape,3),'f')
        for k,(a,b,v,l) in enumerate(zip([5,12,30],[54,94,142],[265,74,14],[255,145,55])):
            C[:,:,k]=a+b*exp(-y/26)+v*band*(.43+.94*warm)+l*(.52*rim*exp(-y/16)+.52*exp(-d/11)+.24*exp(-abs(y-4)/2))
            C[:,:,k]=C[:,:,k]*(1-.82*cov)+cov*([24,24,46][k]+[93,31,9][k]*warm*exp(-y/24))
        # Polar curtain with thin vertical folds
        for i in range(3):
            bend=X+.24*y+.77*sin(X*.33+i)+.63*cos(X*.52+.035*y)+2.4*sin(y*.044)
            arch=26+9*sin(bend*.055)+3*cos(bend*.14)+1.85*sin(bend*.18)+i*2.15+.62*sin(bend*.48+i)
            fold=.45+.21*sin(1.43*bend)+.077*sin(6.7*bend)+.17*cos(bend*.5)+.07*sin(3.43*bend)
            curtain=clip((y-arch)/1.44,0,1)*exp(-abs(y-arch)/7.6)*fold*clip(1.2-.18*c,0,1)
            C+=curtain[:,:,None]*np.array([[2,92,65],[1,45,46],[33,19,44]][i],'f')
        C+=(clip((stars[s:s+100]-.9992)*1250,0,1)**4*clip((y-9)/15,0,1)*(1-cov))[:,:,None]*245
        # The rim is deliberately clipped, then assigned HDR in Blender.
        theta=np.arctan2(y-8,X-6)
        curl=theta+.038*sin(d*2.2+theta*7)+.043*c
        stream=clip(.43+.16*sin(curl*15)+.215*cos(curl*32)+.14*sin(curl*73)+.102*sin(curl*184),0,1)
        C+=exp(-abs(d-5.8)[:,:,None]/.62)*np.array([207,99,19],'f')
        C+=(stream*exp(-abs(d-5.8)*.63))[:,:,None]*np.array([114,89,58],'f')
        C=np.where((d<5.68)[:,:,None],np.array([18,12,22],'f')+4*c[:,:,None]+(d/5.68)[:,:,None]**5*np.array([84,18,3],'f'),C)
        C+=exp(-abs(d-5.8)[:,:,None]/.092)*np.array([499,427,271],'f')
        corona=exp(-np.hypot(X-11.52,y-6.2)*.94)
        C+=corona[:,:,None]*np.array([730,485,231],'f')
        C+=(clip((c+.36*u-.23)*.46,0,.53)*exp(-abs(y-7)/4.3))[:,:,None]*np.array([102,39,24],'f')
        sky[s:s+100]=clip(C,0,255)
    del density,wisps,stars
    from ridges import render
    render(sky,w,rng,fb,noise)
    save('sky',sky)
def windows():
    w,h=2048,2048
    im=np.zeros((h,w,3),'f')+np.array([7,13,18],'f')
    for j in range(32):
        for i in range(32):
            a,b=i*64,j*64
            sl=im[b:b+64,a:a+64]
            sl[:,:6]=[21,29,33];sl[:,6:8]=[65,53,43]
            sl[:5]+=17;sl[8:10]+=30
            c=rng.choice([[255,151,53],[254,195,116],[255,218,156],[168,219,251],[255,103,23]],p=[.44,.22,.11,.08,.15])
            v=(rng.random()**.75 if rng.random()<.54 else .023)*1.25
            sl[13:59,14:59]=c*v
            sl[13:19,14:59]*=1.6
            sl[13:59,14:59]*=np.linspace(1,.36,46)[:,None,None]
            for z in range(7):
                m=rng.integers(16,54);n=rng.integers(4,22)
                sl[59-n:59,m:m+6]*=.3
            sl[13:,35:37]*=.13;sl[23:25]*=.33
    save('windows',im)
    im=np.zeros((h,w,3),'f')+[4,12,18]
    for j in range(0,h,128):
        for i in range(0,w,128):
            im[j:j+6,i:i+128]=[220,103,28];im[j:j+128,i:i+3]=[153,83,41]
            for a in range(12):
                x,y=rng.integers(9,113,2)
                im[j+y:j+y+10,i+x:i+x+12]=rng.choice([[23,38,53],[10,25,29],[205,141,48]])
    save('floor',im)
def skin():
    w=2048
    a=fb(w,w,220,9,.78,.62)
    b=fb(w,w,30,6,.72)
    A=47+a*10+b*7+clip((b+a*.7-2.6)*82,0,145)
    for i in range(1200):
        x,y=rng.integers(0,w,2)
        cv.line(A,(int(x),int(y)),(int(x+rng.normal()*65),int(y+rng.normal()*23)),rng.uniform(43,142),1)
    save('skin',A)
    y,x=(np.indices((w,w),dtype='f')-1024)/1024
    r=np.hypot(x,y);t=np.arctan2(y,x)
    D=np.array([np.interp(t.ravel(),np.linspace(-pi,pi,k),rng.normal(size=k)).reshape(r.shape).astype('f') for k in (141,534,1150,3025)]).sum(0)
    fiber=cv.remap(D,(x*1024+1024+8*a).astype('f'),(y*1024+1024+7*b).astype('f'),cv.INTER_CUBIC)
    light=(.65+.14*D+.16*fiber+.14*a+.081*b)*clip(1.3-r,0,1)+.25*exp(-abs(r-.51-.027*a)*21)
    light*=.94+.16*sin(r*92+2*b)*exp(-abs(r-.74)*6)
    light*=clip((r-.395)*88,0,1)*clip((1-r)*9,0,1)
    save('iris',np.stack([light*458,light**2*317,light**2*108],2))
def frost():
    w=4096
    A=np.zeros((w,w),'uint8')
    def crack(x,y,t,L,depth):
        T=t
        for i in range(L):
            t+=rng.normal()*.14+.1*(T-t)
            dx,dy=cos(t)*13,sin(t)*13
            cv.line(A,(int(x),int(y)),(int(x+dx),int(y+dy)),int(rng.uniform(76,247)),depth,cv.LINE_AA)
            if depth>1 and rng.random()<.064:crack(x,y,t+rng.choice([-1,1])*rng.uniform(.4,1.3),rng.integers(3,36),depth-1)
            x+=dx;y+=dy
    for _ in range(21):crack(*rng.random(2)*w,rng.random()*6.28,rng.integers(48,180),rng.integers(1,4).item())
    for i in range(700):
        x,y=rng.random(2)*w
        for j in range(23):
            p=tuple((rng.normal(size=2)*16+[x,y]).astype('i'))
            cv.circle(A,p,int(rng.exponential(1.75)),int(rng.uniform(50,205)),1,cv.LINE_AA)
    B=fb(w,w,339,9,.7,.56)
    S=clip(B-1.57,0,2)
    A=clip(A.astype('f')+S*(43+noise(w,w,2)*56)+abs(B)*3,0,255)
    save('frost',A)
for name in sys.argv[1:] or ['sky','windows','skin','frost']:globals()[name]()

