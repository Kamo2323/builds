# The jet, an original twin-engine design. Body: smooth distance field, meshed with surface nets. Wings, tails, nozzles, cockpit: lofted.
# frame: nose -z, right +x, up +y, metres. Writes positions, normals, ambient occlusion, material number.
import numpy as np,numba as nb,time,json
nj=nb.njit(fastmath=True,cache=False)
Kz=np.array([-9.6,-9.2,-8.5,-7.,-5.5,-4.,-2.,0.,2.,4.,6.,7.5,8.9]);Ka=np.array([.02,.16,.36,.64,.82,.93,1.0,1.04,1.02,.95,.78,.46,.07]);Kb=np.array([.02,.14,.31,.52,.66,.74,.76,.72,.66,.56,.42,.20,.05]);Kc=np.array([-.16,-.15,-.11,-.03,.05,.10,.12,.14,.15,.14,.12,.07,.03])
@nj
def ip(x,X,Y):
    if x<=X[0]:return Y[0]
    if x>=X[-1]:return Y[-1]
    i=np.searchsorted(X,x)-1;i=max(0,min(i,len(X)-2));h=X[i+1]-X[i];t=(x-X[i])/h
    a=Y[max(i-1,0)];b=Y[i+2] if i+2<len(Y) else Y[i+1]
    m0=(Y[i+1]-a)/(X[i+1]-X[max(i-1,0)])*h;m1=(b-Y[i])/((X[i+2] if i+2<len(X) else X[i+1])-X[i])*h
    return (2*t**3-3*t*t+1)*Y[i]+(t**3-2*t*t+t)*m0+(3*t*t-2*t**3)*Y[i+1]+(t**3-t*t)*m1
@nj
def sm(a,b,k):
    h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25
@nj
def smax(a,b,k):return -sm(-a,-b,k)
@nj
def rbox(x,y,hx,hy,r):
    a=abs(x)-hx+r;b=abs(y)-hy+r;return min(max(a,b),0.)+(max(a,0.)**2+max(b,0.)**2)**.5-r
@nj
def poly(x,z,P): # signed distance to a planform
    d=1e9;s=1.;n=len(P);j=n-1
    for i in range(n):
        ex=P[j,0]-P[i,0];ey=P[j,1]-P[i,1];wx=x-P[i,0];wy=z-P[i,1];t=max(0.,min(1.,(wx*ex+wy*ey)/(ex*ex+ey*ey)));bx=wx-ex*t;by=wy-ey*t;d=min(d,bx*bx+by*by)
        c1=z>=P[i,1];c2=z<P[j,1];c3=ex*wy>ey*wx
        if (c1 and c2 and c3) or ((not c1) and (not c2) and (not c3)):s=-s
        j=i
    return s*d**.5
LEX=np.array([[.0,-6.0],[.72,-5.7],[1.02,-4.1],[1.55,-2.1],[2.35,-.35],[2.35,4.75],[1.9,5.6],[1.9,7.3],[0.,7.3]])
@nj
def body(x,y,z,cut):
    ax=abs(x);a=ip(z,Kz,Ka);b=ip(z,Kz,Kb);c=ip(z,Kz,Kc);u=ax/a;v=(y-c)/b;p=2.25
    k0=(u**p+abs(v)**p)**(1/p);d=(k0-1.)*min(a,b)*.97
    if z<-9.6:d=max(d,((z+9.6)**2+ax*ax+(y+.16)**2)**.5-.02)
    if z>8.9:d=max(d,z-8.9)
    # spine behind the cockpit
    t=min(1.,max(0.,(z+3.4)/9.));sy=.80-.34*t;r=.40-.20*t;ds=((ax*.92)**2+(y-sy)**2+max(0.,-3.4-z)**2*.35+max(0.,z-5.2)**2*.012)**.5-r;d=sm(d,ds,.42)
    # engine tunnels: square at the intake, round at the nozzle
    q=min(1.,max(0.,(z+2.6)/6.2));q=q*q*(3-2*q);cx=1.26-.04*q;cy=-.36+.34*q;hx=.60+.05*q;hy=.62+.03*q;rr=.17+.48*q
    lip=-2.6-.55*(y-cy)+.35*(ax-cx);dn=rbox(ax-cx,y-cy,hx,hy,rr);taper=max(0.,z-6.2);dn=dn+taper*.03;dn=max(dn,z-7.42);dn=smax(dn,lip-z,.05)
    d=sm(d,dn,.30)
    if cut:
        di=rbox(ax-cx,y-cy,hx-.055,hy-.055,max(rr-.05,.06));di=max(di,z-.6);d=smax(d,-max(di,lip-.4-z),.03)
        dz=max(((ax-cx)**2+(y-cy)**2)**.5-.575,7.0-z);d=max(d,-dz)
    # leading edge extension and wing glove
    pl=poly(ax,z,LEX);yy=.12-.02*ax;th=.135+.05*max(0.,1.6-ax);e=max(0.,min(1.,-pl/.9));dl=max(abs(y-yy)-th*e**.55,pl*.8);d=sm(d,dl,.16)
    # cockpit opening
    if cut:
        w=((ax/.40)**2+((y-.70)/.50)**2+((z+4.75)/1.62)**2)**.5;d=smax(d,-(w-1.)*.40,.02)
    return d
def tri(P):return np.asarray(P,'f8')
@nj
def plate(px,pz,py,x0,x1,l0,l1,t0,t1,h0,h1): # lifting surface for occlusion only
    s=max(0.,min(1.,(px-x0)/(x1-x0)));le=l0+(l1-l0)*s;te=t0+(t1-t0)*s;h=h0+(h1-h0)*s;d=max(max(le-pz,pz-te)*.85,max(x0-px,px-x1));return max(d,abs(py)-h*.5)
CANT=np.radians(25.);CC,SC=np.cos(CANT),np.sin(CANT)
@nj
def full(x,y,z):
    d=body(x,y,z,True);ax=abs(x);d=min(d,plate(ax,z,y-(.12-.02*ax),1.8,6.25,-.95,2.95,4.95,4.55,.26,.07));d=min(d,plate(ax,z,y+.04,1.6,4.05,5.05,7.45,8.35,9.15,.13,.05))
    u=(ax-1.62)*SC+(y-.30)*CC;v=(ax-1.62)*CC-(y-.30)*SC;d=min(d,plate(u,z,v,0.,3.05,3.55,6.15,7.25,7.95,.15,.06))
    r=((ax-1.22)**2+(y+.02)**2)**.5;rn=.655-.10*(z-7.3)/1.6;d=min(d,max(abs(r-rn)-.035,max(7.2-z,z-8.9)));d=min(d,max(r-.5,max(6.9-z,z-7.0)));return d
@nb.njit(parallel=True,fastmath=True)
def grid(o,h,n,which):
    g=np.empty((n[2],n[1],n[0]),np.float32)
    for k in nb.prange(n[2]):
        for j in range(n[1]):
            for i in range(n[0]):
                x,y,z=o[0]+i*h[0],o[1]+j*h[1],o[2]+k*h[2];g[k,j,i]=body(x,y,z,True) if which==0 else full(x,y,z)
    return g
@nj
def nets(g,o,h):
    K,J,I=g.shape;idx=-np.ones(g.shape,np.int32);V=[];F=[]
    for k in range(K-1):
        for j in range(J-1):
            for i in range(I-1):
                m=0;sx=sy=sz=0.;c=0
                for a in range(8):
                    if g[k+(a>>2),j+((a>>1)&1),i+(a&1)]<0:m|=1<<a
                if m==0 or m==255:continue
                for a in range(8):
                    for b in(1,2,4):
                        if a&b:continue
                        e=a|b;va=g[k+(a>>2),j+((a>>1)&1),i+(a&1)];vb=g[k+(e>>2),j+((e>>1)&1),i+(e&1)]
                        if (va<0)!=(vb<0):
                            t=va/(va-vb);sx+=(a&1)+(t if b==1 else 0);sy+=((a>>1)&1)+(t if b==2 else 0);sz+=(a>>2)+(t if b==4 else 0);c+=1
                idx[k,j,i]=len(V);V.append((o[0]+(i+sx/c)*h[0],o[1]+(j+sy/c)*h[1],o[2]+(k+sz/c)*h[2]))
    for k in range(1,K-1):
        for j in range(1,J-1):
            for i in range(1,I-1):
                a=g[k,j,i]<0
                if a!=(g[k,j,i+1]<0):
                    q=(idx[k-1,j-1,i],idx[k-1,j,i],idx[k,j,i],idx[k,j-1,i]);F.append(q if a else q[::-1])
                if a!=(g[k,j+1,i]<0):
                    q=(idx[k-1,j,i-1],idx[k,j,i-1],idx[k,j,i],idx[k-1,j,i]);F.append(q if a else q[::-1])
                if a!=(g[k+1,j,i]<0):
                    q=(idx[k,j-1,i-1],idx[k,j-1,i],idx[k,j,i],idx[k,j,i-1]);F.append(q if a else q[::-1])
    return V,F
t0=time.time();h=np.array([.026,.026,.040]);lo=np.array([-2.5,-1.15,-9.72]);hi=np.array([2.5,1.45,9.05]);n=np.ceil((hi-lo)/h).astype(int)+1;g=grid(lo,h,n,0);V,F=nets(g,lo,h);V=np.array(V);F=np.array(F);print('body',V.shape,F.shape,time.time()-t0)
@nb.njit(parallel=True,fastmath=True)
def grad(V):
    N=np.empty_like(V);e=.012
    for i in nb.prange(len(V)):
        x,y,z=V[i];a=body(x+e,y,z,True)-body(x-e,y,z,True);b=body(x,y+e,z,True)-body(x,y-e,z,True);c=body(x,y,z+e,True)-body(x,y,z-e,True);l=(a*a+b*b+c*c)**.5+1e-9;N[i,0]=a/l;N[i,1]=b/l;N[i,2]=c/l
    return N
@nb.njit(parallel=True,fastmath=True)
def snap(V):
    for i in nb.prange(len(V)):
        for _ in range(3):
            x,y,z=V[i];e=.01;d=body(x,y,z,True);a=body(x+e,y,z,True)-body(x-e,y,z,True);b=body(x,y+e,z,True)-body(x,y-e,z,True);c=body(x,y,z+e,True)-body(x,y,z-e,True);l2=(a*a+b*b+c*c)/(4*e*e)+1e-6;s=max(-.012,min(.012,d/l2))/(2*e);V[i,0]-=a*s;V[i,1]-=b*s;V[i,2]-=c*s
    return V
V=snap(V);N=grad(V);P=[];NN=[];M=[];T=[];base=0
def add(v,nrm,f,m):
    global base
    v=np.asarray(v,'f8');P.append(v);NN.append(np.asarray(nrm,'f8'));M.append(np.full(len(v),m,'f4') if np.isscalar(m) else np.asarray(m,'f4'));T.append(np.asarray(f,'i4')+base);base+=len(v)
q=lambda f:np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]])
ax=np.abs(V[:,0]);inlet=((np.abs(ax-1.25)<.56)&(V[:,2]>-2.5)&(V[:,2]<.7)&(N[:,1]*(V[:,1]+.3)+N[:,0]*np.sign(V[:,0])*(ax-1.25)<0));tub=(((ax/.40)**2+((V[:,1]-.70)/.50)**2+((V[:,2]+4.75)/1.62)**2)**.5<1.22)&(V[:,0]*N[:,0]/.16+(V[:,1]-.70)*N[:,1]/.25+(V[:,2]+4.75)*N[:,2]/2.62<-.35)&(np.abs(V[:,2]+4.75)<1.75);bay=(V[:,2]>6.95)&(np.hypot(ax-1.22,V[:,1]+.02)<.60)
mt=np.zeros(len(V));mt=np.where(inlet,9.,mt);mt=np.where(tub,5.,mt);mt=np.where(bay,3.,mt);add(V,N,q(F),mt)
def grid_mesh(X,m,closed_u=False,flip=False): # X[u,v,3]; normals by central differences
    U,W=X.shape[:2];du=(np.roll(X,-1,0)-np.roll(X,1,0)) if closed_u else np.gradient(X,axis=0);dv=np.gradient(X,axis=1);nr=np.cross(du,dv);l=np.linalg.norm(nr,axis=-1,keepdims=True);nr=nr/np.maximum(l,1e-12);i=np.arange(U*W).reshape(U,W);a=i if closed_u else i[:-1];b=np.roll(i,-1,0) if closed_u else i[1:];f=np.stack([a[:,:-1],b[:,:-1],b[:,1:],a[:,1:]],-1).reshape(-1,4)
    if flip:nr=-nr;f=f[:,::-1]
    add(X.reshape(-1,3),nr.reshape(-1,3),q(f),m)
def foil(c): # half thickness of a thin supersonic section with a sharp trailing edge, c from 0 to 1
    return np.where(c<.012,np.sqrt(np.maximum(c,0)/.012)*.13,np.where(c<.45,.13+.87*np.sin((c-.012)/.438*np.pi/2),1-((c-.45)/.55)**1.6*.965))
def surface(x0,x1,l0,l1,t0,t1,h0,h1,put,m,ns=60,nc=70,tip=.10,inv=False):
    s=np.concatenate([np.linspace(0,1-tip*.25,ns),1-tip*.25*(1-np.linspace(0,1,12)[1:])**2.0]);cc=np.concatenate([np.linspace(0,1,24)**2.2*.08,np.linspace(.08,1,nc)[1:]])
    le=l0+(l1-l0)*s;te=t0+(t1-t0)*s;k=np.clip((s-(1-tip*.6))/(tip*.6),0,1);le=le+k**2.4*(te-le)*.34;hh=(h0+(h1-h0)*s)*np.sqrt(np.clip((1-s)/(tip*.10),0,1)*.9+.1*(s<1))
    for sd in(1,-1):
        X=np.empty((len(s),len(cc),3))
        for i in range(len(s)):
            z=le[i]+(te[i]-le[i])*cc;u=x0+(x1-x0)*s[i];X[i,:,0],X[i,:,1],X[i,:,2]=put(u,sd*.5*hh[i]*foil(cc),z)
        for mir in(1,-1):
            Y=X.copy();Y[...,0]*=mir;grid_mesh(Y,m,False,((sd*mir)>0)!=inv)
surface(1.75,6.25,-1.02,2.95,4.97,4.55,.27,.075,lambda u,h,z:(np.full_like(z,u),.12-.02*u+h,z),20.)
surface(1.45,4.05,4.90,7.45,8.33,9.15,.15,.05,lambda u,h,z:(np.full_like(z,u),-.04+h,z),21.,40,50)
surface(0.,3.05,3.45,6.15,7.25,7.95,.17,.06,lambda u,h,z:(1.62+u*SC+h*CC,.30+u*CC-h*SC,z),22.,46,54,inv=True)
# nozzles: sixteen overlapping outer petals, inner petals, hot duct, flame holder
def nozzle(cx):
    cy=-.02;NP=16
    for i in range(NP):
        a0=i/NP*2*np.pi
        for lay,(w,dr,m) in enumerate([(.80,.0,2.),(.46,-.022,2.)]):
            c=a0+(np.pi/NP if lay else 0);z=np.linspace(7.30,8.90,22);s=(z-7.3)/1.6;r=.668-.018*s-.098*s**1.7+dr+.012*np.sin(s*np.pi);aa=np.linspace(-1,1,7);X=np.empty((7,22,3))
            for k,t in enumerate(aa):
                ang=c+t*w*np.pi/NP*(1-.10*s);rr=r-.010*abs(t)**6;X[k,:,0]=cx+rr*np.cos(ang);X[k,:,1]=cy+rr*np.sin(ang);X[k,:,2]=z
            grid_mesh(X,m,False,False)
            Y=X.copy();ctr=np.array([cx,cy,0]);d=Y-ctr;d[...,2]=0;d/=np.linalg.norm(d,axis=-1,keepdims=True);Y-=d*.02;grid_mesh(Y,3.,False,True);e=np.stack([X[:,-1],Y[:,-1]],0);grid_mesh(e,2.,False,True)
    th=np.linspace(0,2*np.pi,96,endpoint=False);z=np.concatenate([np.linspace(8.86,8.05,26),np.linspace(8.05,6.35,30)[1:]]);s=np.clip((z-8.05)/.81,0,1);r=np.where(z>8.05,.405+.125*s**.85,.405+.085*np.clip((8.05-z)/.35,0,1));wav=1+.012*np.cos(th*16)[:,None]*(z>8.05);X=np.empty((96,len(z),3));X[...,0]=cx+r*wav*np.cos(th)[:,None];X[...,1]=cy+r*wav*np.sin(th)[:,None];X[...,2]=z;grid_mesh(X,3.,True,False)
    rr=np.linspace(.49,.01,24);X=np.empty((96,24,3));X[...,0]=cx+rr*np.cos(th)[:,None];X[...,1]=cy+rr*np.sin(th)[:,None];X[...,2]=6.36+.10*np.cos(rr*30);grid_mesh(X,10.,True,False)
    z=np.linspace(7.02,7.34,5);X=np.empty((96,5,3));X[...,0]=cx+.655*np.cos(th)[:,None];X[...,1]=cy+.655*np.sin(th)[:,None];X[...,2]=z;grid_mesh(X,2.,True,False)
nozzle(1.22);nozzle(-1.22)
# canopy glass, frame, seat and pilot
def ell(c,r,m,th=(0,np.pi),nu=40,nv=48,rot=0.):
    a=np.linspace(0,2*np.pi,nu,endpoint=False);b=np.linspace(th[0]+1e-3,th[1]-1e-3,nv);X=np.empty((nu,nv,3));X[...,0]=r[0]*np.cos(a)[:,None]*np.sin(b);X[...,1]=r[1]*np.cos(b);X[...,2]=r[2]*np.sin(a)[:,None]*np.sin(b);y,z=X[...,1].copy(),X[...,2].copy();X[...,1]=y*np.cos(rot)-z*np.sin(rot);X[...,2]=y*np.sin(rot)+z*np.cos(rot);grid_mesh(X+np.array(c),m,True,False)
CN=(0,.60,-4.62);CR=(.475,.70,2.02);ell(CN,CR,4.,(0,np.pi*.47),96,60)
def bow(z,w,m):
    t=np.linspace(-1.42,1.42,60);s=np.sqrt(max(0,1-((z-CN[2])/CR[2])**2));X=np.empty((60,6,3))
    for k,(o,dz) in enumerate([(-.028,-w),(.006,-w),(.010,-w*.5),(.010,w*.5),(.006,w),(-.028,w)]):X[:,k,0]=(CR[0]*s+o)*np.sin(t);X[:,k,1]=CN[1]+(CR[1]*s+o)*np.cos(t);X[:,k,2]=z+dz
    grid_mesh(X,m,False,True)
bow(-5.62,.032,5.);bow(-3.35,.06,0.)
t=np.linspace(0,2*np.pi,120,endpoint=False);X=np.empty((120,5,3))
for k,(o,y) in enumerate([(.030,-.02),(.034,.03),(.014,.065),(-.03,.06),(-.03,-.02)]):X[:,k,0]=(CR[0]*.995+o)*np.cos(t);X[:,k,2]=CN[2]+(CR[2]*.995+o)*np.sin(t);X[:,k,1]=CN[1]+.02+y
grid_mesh(X,0.,True,False)
ell((0,.94,-4.86),(.125,.145,.155),6.,nu=48,nv=40);ell((0,.925,-4.915),(.112,.085,.118),7.,nu=30,nv=24);ell((0,.84,-4.99),(.055,.07,.07),5.,nu=20,nv=16);ell((0,.60,-4.80),(.235,.22,.15),8.,nu=40,nv=30)
for sx in(1,-1):ell((sx*.185,.665,-4.84),(.085,.085,.095),8.,nu=26,nv=20);ell((sx*.245,.50,-4.95),(.062,.075,.21),8.,nu=26,nv=20,rot=.35);ell((sx*.125,.905,-4.85),(.022,.05,.055),5.,nu=18,nv=14)
def box(c,s,m,rx=0.):
    for a in range(3):
        for sg in(1,-1):
            u,v=(a+1)%3,(a+2)%3;X=np.zeros((2,2,3))
            for i in(0,1):
                for j in(0,1):X[i,j,a]=sg*s[a];X[i,j,u]=(i*2-1)*s[u];X[i,j,v]=(j*2-1)*s[v]
            y,z=X[...,1].copy(),X[...,2].copy();X[...,1]=y*np.cos(rx)-z*np.sin(rx);X[...,2]=y*np.sin(rx)+z*np.cos(rx);grid_mesh(X+np.array(c),m,False,sg<0)
def rot(y,z,o,rx):return (y*np.cos(rx)-z*np.sin(rx)+o[1],y*np.sin(rx)+z*np.cos(rx)+o[2])
def rbx(c,s,m,rx=0.,r=.02): # box with rounded edges
    n=9;u=np.linspace(-1,1,n)
    for a in range(3):
        for sg in(1,-1):
            b,d=(a+1)%3,(a+2)%3;X=np.zeros((n,n,3));A,B=np.meshgrid(np.sign(u)*np.abs(u)**.6,np.sign(u)*np.abs(u)**.6,indexing='ij');X[...,a]=sg*s[a];X[...,b]=A*s[b];X[...,d]=B*s[d]
            S=np.array(s)-r;Q=np.clip(X,-S,S);D=X-Q;l=np.linalg.norm(D,axis=-1,keepdims=True);X=Q+D/np.maximum(l,1e-9)*np.minimum(l,r)
            y,z=X[...,1].copy(),X[...,2].copy();X[...,1]=y*np.cos(rx)-z*np.sin(rx);X[...,2]=y*np.sin(rx)+z*np.cos(rx);grid_mesh(X+np.array(c),m,False,sg<0)
# the ejection seat: shell, rails, head box with its two loops, straps
rbx((0,.70,-4.50),(.185,.34,.055),17.,.30,.03);rbx((0,.985,-4.405),(.125,.085,.060),17.,.30,.03);rbx((0,1.045,-4.345),(.085,.045,.045),16.,.30,.015)
for sx in(1,-1):
    rbx((sx*.196,.78,-4.44),(.016,.40,.040),16.,.30,.008);rbx((sx*.152,1.00,-4.43),(.014,.080,.095),16.,.30,.010);rbx((sx*.075,.775,-4.665),(.020,.008,.125),15.,-.62,.004)
    th=np.linspace(0,2*np.pi,28,endpoint=False);ph=np.linspace(0,2*np.pi,9);X=np.empty((28,9,3));X[...,0]=sx*.055+(.034+.0075*np.cos(ph))*np.cos(th)[:,None];X[...,1]=1.095+(.034+.0075*np.cos(ph))*np.sin(th)[:,None];X[...,2]=-4.375+.0075*np.sin(ph);grid_mesh(X,14.,True,False)
    rbx((sx*.312,.455,-4.62),(.062,.030,.62),18.,0.,.008);rbx((sx*.335,.545,-4.72),(.030,.020,.40),16.,0.,.010)
    rbx((sx*.262,.50,-5.02),(.016,.055,.020),5.,-.25,.008)
rbx((0,.70,-5.62),(.27,.10,.17),5.,0.,.04);rbx((0,.62,-5.44),(.235,.105,.012),19.,.18,.004);rbx((0,.845,-5.60),(.075,.035,.09),5.,0.,.015);box((0,.95,-5.55),(.085,.095,.005),4.,-.5)
for sx in(1,-1):rbx((sx*.092,.935,-5.565),(.004,.085,.010),16.,-.5,.002)
# probes and aerials
def cyl(p,r0,r1,z0,z1,m,x=0.):
    th=np.linspace(0,2*np.pi,16,endpoint=False);z=np.linspace(z0,z1,6);r=np.linspace(r0,r1,6);X=np.empty((16,6,3));X[...,0]=p[0]+r*np.cos(th)[:,None];X[...,1]=p[1]+r*np.sin(th)[:,None];X[...,2]=z;grid_mesh(X,m,True,False)
cyl((0,-.16),.006,.022,-10.45,-9.55,2.)
def fin(x,y,z,c,hh,th,m,dn=1):
    s=np.linspace(0,1,5);k=np.linspace(0,1,9)
    for sd in(1,-1):
        X=np.empty((5,9,3))
        for i,a in enumerate(s):X[i,:,0]=x+sd*th*np.sin(np.pi*k)**.7*(1-.5*a);X[i,:,1]=y+dn*a*hh;X[i,:,2]=z+c*(k*(1-.45*a)+.45*a)
        grid_mesh(X,m,False,sd*dn>0)
fin(0,1.10,-1.6,.42,.26,.014,1.);fin(0,-.62,-3.2,.36,.22,.012,1.,-1);fin(0,.98,1.2,.30,.16,.012,1.)
for sx in(1,-1):
    for x,z in[(6.0,4.57),(5.5,4.60),(5.0,4.64),(4.4,4.70)]:cyl((sx*x,.12-.02*x),.007,.002,z,z+.20,5.)
    for x,z in[(3.95,9.12),(3.6,9.0)]:cyl((sx*x,-.04),.007,.002,z,z+.18,5.)
    ell((sx*6.22,.0,3.55),(.05,.035,.16),11. if sx>0 else 12.,nu=16,nv=12)
    u=2.98;ell((sx*(1.62+u*SC),.30+u*CC,7.88),(.03,.035,.07),13.,nu=12,nv=10)
P=np.concatenate(P);NN=np.concatenate(NN);M=np.concatenate(M);T=np.concatenate(T);print('verts',len(P),'tris',len(T))
# occlusion through the full shape
gh=np.array([.07,.07,.07]);gl=np.array([-6.8,-1.6,-10.8]);gn=np.array([195,90,300]);G=grid(gl,gh,gn,1)
@nb.njit(parallel=True,fastmath=True)
def occl(P,N,G,gl,gh):
    A=np.empty((len(P),4),np.float32);K,J,I=G.shape;R=56
    for v in nb.prange(len(P)):
        nx,ny,nz=N[v];s=0.;bx=by=bz=0.;w=0.
        for i in range(R):
            zc=1-2*(i+.5)/R;r=(1-zc*zc)**.5;a=i*2.399963+v*.7;dx,dy,dz=r*np.cos(a),r*np.sin(a),zc;c=dx*nx+dy*ny+dz*nz
            if c<=.02:continue
            t=.10;o=1.
            for _ in range(26):
                x=(P[v,0]+nx*.05+dx*t-gl[0])/gh[0];y=(P[v,1]+ny*.05+dy*t-gl[1])/gh[1];z=(P[v,2]+nz*.05+dz*t-gl[2])/gh[2];a0,b0,c0=int(x),int(y),int(z)
                if x<0 or y<0 or z<0 or a0>=I-1 or b0>=J-1 or c0>=K-1:break
                fx,fy,fz=x-a0,y-b0,z-c0;d=0.
                for m in range(8):d+=G[c0+(m>>2),b0+((m>>1)&1),a0+(m&1)]*(fx if m&1 else 1-fx)*(fy if m&2 else 1-fy)*(fz if m>>2 else 1-fz)
                if d<.012:o=0.;break
                t+=max(d,.05)
                if t>5.:break
            w+=c;s+=c*o;bx+=dx*c*o;by+=dy*c*o;bz+=dz*c*o
        l=(bx*bx+by*by+bz*bz)**.5+1e-6;A[v,0]=s/max(w,1e-6);A[v,1]=bx/l;A[v,2]=by/l;A[v,3]=bz/l
    return A
t1=time.time();A=occl(P,NN,G,gl,gh);print('occlusion',time.time()-t1,A[:,0].mean(),'nan',np.isnan(P).sum(),np.isnan(NN).sum())
out=np.concatenate([P,np.nan_to_num(NN),A[:,:1],M[:,None]],1).astype('f4');out.tofile('assets/jet_v.bin');T.astype('u4').tofile('assets/jet_i.bin');json.dump(dict(verts=len(P),tris=len(T)),open('assets/jet.json','w'));print(out.shape,P.min(0),P.max(0),time.time()-t0)
