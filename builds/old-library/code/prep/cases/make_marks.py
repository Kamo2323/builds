"""python -B prep/cases/make_marks.py   Marks of use on desk tops (scratches, ink, dullness) and one handwritten shelf list. All drawn here."""
import cv2,numpy as np
cv2.setNumThreads(1); rng=np.random.default_rng(8); W,H=4096,880     # 4.2 m x 0.9 m
def cloud(w,h,s): return cv2.resize(rng.standard_normal((int(h/s)+3,int(w/s)+3)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
scr=np.zeros((H,W),np.float32); ink=np.zeros_like(scr)
def line(n,l0,l1,spread,lo,hi,t=1):
    for _ in range(n):
        x,y=rng.uniform(0,W),rng.uniform(0,H); a=rng.normal(0,spread); l=rng.uniform(l0,l1); k=np.linspace(0,1,14); c=rng.normal(0,.05)
        p=np.stack([x+k*l*np.cos(a+c*k),y+k*l*np.sin(a+c*k)],-1); m=np.zeros_like(scr); cv2.polylines(m,[np.rint(p*16).astype(np.int32)],False,float(rng.uniform(lo,hi)),t,cv2.LINE_AA,4); np.maximum(scr,m,out=scr)
line(170,20,150,.5,.25,.8); line(60,60,420,.25,.3,.9); line(40,40,260,.7,.6,1.,2); line(9,30,120,.9,.8,1.,3)
def blot(x,y,r,s):
    a=np.linspace(0,2*np.pi,40)[:-1]; q=r*(1+.22*np.sin(3*a+rng.uniform(0,6))+.16*np.sin(5*a+rng.uniform(0,6))+.08*rng.standard_normal(39)); m=np.zeros_like(ink); cv2.fillPoly(m,[np.rint(np.stack([x+q*np.cos(a),y+q*np.sin(a)],-1)*16).astype(np.int32)],float(s),cv2.LINE_AA,4); np.maximum(ink,m,out=ink)
for _ in range(24):
    x,y=rng.uniform(0,W),rng.uniform(H*.1,H*.9); blot(x,y,rng.uniform(7,24),rng.uniform(.45,.9))
    for _ in range(rng.integers(4,14)): blot(x+rng.normal(0,70),y+rng.normal(0,45),rng.uniform(1.2,4.5),rng.uniform(.4,.95))
for _ in range(16):
    x,y,r=rng.uniform(0,W),rng.uniform(0,H),rng.uniform(22,34); m=np.zeros_like(ink); a=rng.uniform(0,360); cv2.ellipse(m,(int(x),int(y)),(int(r),int(r)),0,a,a+rng.uniform(150,330),float(rng.uniform(.3,.65)),3,cv2.LINE_AA); np.maximum(ink,cv2.GaussianBlur(m,(0,0),.8),out=ink)
ink*=np.clip(.8+.25*cloud(W,H,9),0,1); scr*=np.clip(.75+.4*cloud(W,H,20),0,1); dull=np.clip(.5+.30*cloud(W,H,190)+.14*cloud(W,H,40),0,1)
cv2.imwrite('assets_cases/desk_marks.png',np.rint(np.stack([dull,ink,scr],-1).clip(0,1)*255).astype(np.uint8))   # red scratches, green ink, blue dullness
w,h=720,1000; page=np.float32([.60,.73,.83])[None,None]*(1+.05*cloud(w,h,120)+.03*cloud(w,h,14)+.012*cloud(w,h,2))[...,None]
y,x=np.mgrid[0:h,0:w].astype(np.float32); edge=np.minimum(np.minimum(x,w-x),np.minimum(y,h-y)); page*=(1-.35*np.exp(-edge/45))[...,None]; page*=(1-.22*np.clip(cloud(w,h,90)-.8,0,1))[...,None]
m=np.zeros((h,w),np.float32)
for r in range(23):
    yy=95+r*37+rng.normal(0,2); xx=70+(rng.uniform(0,60) if r%6==0 else 26); end=w-rng.uniform(80,330)
    if r in (0,): xx,end=230,500
    while xx<end:
        l=rng.uniform(22,95); k=np.arange(0,l,2.2); s=np.stack([xx+k,yy+4.8*np.sin(k*.95+rng.uniform(0,6))*np.clip(1+.6*np.sin(k*.31),.3,1.6)-(11*(np.sin(k*.37+rng.uniform(0,6))>.82))+rng.normal(0,.5,len(k))],-1)
        cv2.polylines(m,[np.rint(s*16).astype(np.int32)],False,float(rng.uniform(.55,.95)),2,cv2.LINE_AA,4); xx+=l+rng.uniform(9,20)
    if r%6 and r: 
        n=np.arange(0,24,2.2); s=np.stack([w-90+n,yy+5*np.sin(n*.8+r)],-1); cv2.polylines(m,[np.rint(s*16).astype(np.int32)],False,.8,2,cv2.LINE_AA,4)
m=cv2.GaussianBlur(m,(0,0),.6)[...,None]; page=page*(1-.8*m)+np.float32([.12,.17,.24])*.8*m; cv2.imwrite('assets_cases/shelf_list.jpg',(page.clip(0,1)*255).astype(np.uint8),[1,93])
cv2.imwrite('work/cases/v_marks.jpg',np.vstack([cv2.resize(cv2.imread('assets_cases/desk_marks.png'),(1280,275),interpolation=cv2.INTER_AREA),cv2.copyMakeBorder(cv2.resize((page.clip(0,1)*255).astype(np.uint8),(432,600),interpolation=cv2.INTER_AREA),0,0,0,848,0)]))
