# Version 2 storm: a squall line with a shelf cloud lying across the flight line, flown underneath. Towers are stacks of bubbles as before.
# axes: u along the flight, v to the right, y up. Output: signed distance, metres.
import numpy as np,numba as nb,json,time
LO=np.array([-900.,-4608.,0.]);V=np.array([24.,36.,36.]);N=(144,256,178);BASE=520.
r=np.random.default_rng(8);S=[]
def bub(c,R,lvl,top):
    S.append((*c,R))
    if lvl==0:return
    n={3:15,2:9,1:6}[lvl]
    for _ in range(n):
        d=r.normal(size=3);d[2]=abs(d[2])*1.15-.25;d/=np.linalg.norm(d);q=R*r.uniform(.30,.52);p=np.array(c)+d*(R*.86)*np.array([1,1,.92])
        if p[2]+q>top+R*.4:continue
        bub(tuple(p),q,lvl-1,top)
def tower(u,v,top,R,lean=(0,0),taper=.42,lvl=2,y0=None):
    y=(y0 or BASE+420)+R*.45
    while True:
        f=(y-BASE)/(top-BASE);rr=R*(1-taper*f)*r.uniform(.82,1.12)*(1 if f<.8 else 1-.6*(f-.8)/.2*.5)
        if y+rr*.75>top:bub((u+lean[0]*f+r.normal()*R*.12,v+lean[1]*f+r.normal()*R*.12,top-rr*.8),rr*.9,3,top);break
        k=r.uniform(0,2*np.pi);bub((u+lean[0]*f+np.cos(k)*R*.22,v+lean[1]*f+np.sin(k)*R*.22,y),rr,lvl,top);y+=rr*.55
for v,top,R,du in [(-4300,3300,560,60),(-3500,4300,680,40),(-2800,3500,560,-40),(-2150,5200,760,60),(-1350,4400,640,-30),(-650,5400,760,40),(150,4700,640,0),(850,5300,740,40),(1650,4100,620,-20),(2400,4900,700,50),(3200,3700,600,0),(4000,4400,640,40)]:tower(1000+du+abs(v)*.03,v,top,R,(160,-60))
for v in np.arange(-4400,4500,430):tower(560+r.uniform(-60,60),v+r.uniform(-80,80),r.uniform(1500,2500),r.uniform(300,430),(200,0))
S=np.array(S,'f4');print('bubbles',len(S))
@nb.njit(parallel=True,fastmath=True)
def splat(S,LO,V,nu,nv,ny):
    g=np.full((ny,nv,nu),400.,np.float32)
    for k in nb.prange(ny):
        y=LO[2]+(k+.5)*V[2]
        for s in range(len(S)):
            R=S[s,3];m=R+150
            if abs(y-S[s,2])>m:continue
            for j in range(max(0,int((S[s,1]-m-LO[1])/V[1])),min(nv,int((S[s,1]+m-LO[1])/V[1])+1)):
                b=LO[1]+(j+.5)*V[1]-S[s,1]
                for i in range(max(0,int((S[s,0]-m-LO[0])/V[0])),min(nu,int((S[s,0]+m-LO[0])/V[0])+1)):
                    a=LO[0]+(i+.5)*V[0]-S[s,0];c=y-S[s,2];d=(a*a+b*b+c*c)**.5-R;e=g[k,j,i];h=max(60.-abs(d-e),0.)/60.;g[k,j,i]=min(d,e)-h*h*15.
    return g
t=time.time();g=splat(S,LO,V,*N);print('splat',time.time()-t)
from scipy import ndimage as nd
def noise(shape,c,seed):
    q=np.random.default_rng(seed).normal(size=[s//c+4 for s in shape]);z=nd.zoom(q,c,order=3);return z[:shape[0],:shape[1],:shape[2]].astype('f4')

u=LO[0]+(np.arange(N[0])+.5)*V[0];v=LO[1]+(np.arange(N[1])+.5)*V[1];y=LO[2]+(np.arange(N[2])+.5)*V[2]
from scipy import ndimage as nd
def noise(shape,c,seed):
    c=np.broadcast_to(c,(len(shape),));q=np.random.default_rng(seed).normal(size=[int(s//k)+4 for s,k in zip(shape,c)]);z=nd.zoom(q,c,order=3);return z[tuple(slice(0,s) for s in shape)].astype('f4')
U,W_=np.meshgrid(u,v);n1=noise((N[1],N[0]),(14,20),5);n2=noise((N[1],N[0]),(5,8),6);Y=y[:,None,None]
front=np.where(v<0,-.07*np.abs(v),.10*np.abs(v))+70*noise((N[1],),(16,),3)+26*noise((N[1],),(6,),4)             # the leading edge bows towards the flight on the left
e=U-front[:,None]                                                                                                 # metres behind the leading edge
bot=BASE-60+44*n1+22*n2-190*np.exp(-((e-60)/210)**2)                                                               # the lip of the shelf hangs lowest
top=np.where(e<900,300+190+1.05*np.maximum(e,0)**.93,1100+0*e)+26*n1
end=1390+90*noise((N[1],),(9,),12)[:,None]+40*n2
d=np.maximum(np.maximum(bot[None]-Y,Y-top[None])*.92,np.maximum(-e,U-end)[None]*.8);h=np.clip(170-np.abs(d-g),0,None)/170;g=np.minimum(d,g)-h*h*42
g=np.maximum(g,(bot-10)[None]-Y)
# rags of scud under the base and tiers on the face of the shelf
sc=noise(N[::-1],(3,9,7),21);k=np.exp(-((Y-(bot-55)[None])/46)**2)*np.clip((e-40)/80,0,1)[None]*np.clip((1250-U)/100,0,1)[None];g=g-k*np.clip(sc-.75,0,2)*110
an=np.hypot((U-1500)/1500,(W_+900)/4200);nn=noise(N[::-1],(6,14,16),8)*90+noise(N[::-1],(4,6,8),9)*36;th=260*np.clip(1-an,0,1)**.5+20;d=np.maximum(np.abs(Y-5150)-th[None],(an[None]-1)*1500)+nn;h=np.clip(160-np.abs(d-g),0,None)/160;g=np.minimum(d,g)-h*h*40
g=nd.gaussian_filter(g,(.45,.6,.8));np.clip(g,-400,400).astype('f2').tofile('assets/storm2.bin');json.dump(dict(lo=LO.tolist(),v=V.tolist(),n=N),open('assets/storm2.json','w'));print('filled',(g<0).mean(),time.time()-t)
# look at it from the sea, plain grey, sun low on the right
@nb.njit(parallel=True,fastmath=True)
def view(g,LO,V,eye,yaw,pit,W,H,fov):
    I=np.zeros((H,W),np.float32);ny,nv,nu=g.shape;t=np.tan(fov/2);f=np.array([np.cos(yaw)*np.cos(pit),np.sin(yaw)*np.cos(pit),np.sin(pit)]);r=np.array([-np.sin(yaw),np.cos(yaw),0.]);U=np.array([-np.cos(yaw)*np.sin(pit),-np.sin(yaw)*np.sin(pit),np.cos(pit)]);L=np.array([-.90,.40,.25])/1.02
    def s(p):
        a=(p[0]-LO[0])/V[0];b=(p[1]-LO[1])/V[1];c=(p[2]-LO[2])/V[2];i,j,k=int(a),int(b),int(c)
        if a<0 or b<0 or c<0 or i>=nu or j>=nv or k>=ny:return 150.
        return g[k,j,i]
    for y in nb.prange(H):
        for x in range(W):
            d=f+r*(2*x/W-1)*t+U*(1-2*y/H)*t*H/W;d=d/np.sqrt((d*d).sum());q=5.;I[y,x]=.75-.3*d[2]
            for _ in range(400):
                p=eye+d*q;e=s(p)
                if e<4:
                    e0=40.;n=np.array([s(p+np.array([e0,0.,0.]))-s(p-np.array([e0,0.,0.])),s(p+np.array([0.,e0,0.]))-s(p-np.array([0.,e0,0.])),s(p+np.array([0.,0.,e0]))-s(p-np.array([0.,0.,e0]))]);n=n/(np.sqrt((n*n).sum())+1e-6);sh=1.;z=60.
                    for _ in range(40):
                        e1=s(p+n*50+L*z)
                        if e1<0:sh=0.;break
                        z+=max(e1,40.)
                    I[y,x]=.12+.10*n[2]+.75*max(0.,(n*L).sum())*sh;break
                q+=max(e*.8,14.)
                if q>20000:break
    return I
from PIL import Image
im=[view(g,LO,V,np.array(e,'f8'),yw,p,800,450,np.radians(66)) for e,yw,p in[((-1300.,0.,20.),-1.3,.14),((-900.,0.,20.),-1.,.14),((-500.,0.,20.),-.6,.14),((-250.,0.,30.),-.2,.14),((300.,0.,45.),0.,.14),((900.,0.,100.),0.,.1)]]
Image.fromarray((np.clip(np.vstack([np.hstack(im[0:2]),np.hstack(im[2:4]),np.hstack(im[4:6])]),0,1)**.6*255).astype('u1')).save('t2/storm_cpu.png')
