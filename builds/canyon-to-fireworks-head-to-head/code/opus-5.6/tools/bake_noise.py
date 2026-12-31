# blue noise by void and cluster, 64x64, two independent channels, plus the 1D rock bed profile
import numpy as np,numba as nb
@nb.njit(fastmath=True)
def vc(n,seed):
    np.random.seed(seed);s=1.9;G=np.zeros((n,n))
    for y in range(n):
        for x in range(n):
            a=min(y,n-y);b=min(x,n-x);G[y,x]=np.exp(-(a*a+b*b)/(2*s*s))
    E=np.zeros((n,n));P=np.zeros((n,n),np.bool_);R=np.zeros((n,n))
    def add(E,y,x,k):
        for j in range(n):
            for i in range(n):E[j,i]+=k*G[(j-y)%n,(i-x)%n]
    m=n*n//10;c=0
    while c<m:
        y=np.random.randint(n);x=np.random.randint(n)
        if not P[y,x]:P[y,x]=True;add(E,y,x,1.);c+=1
    while True:
        by=bx=vy=vx=0;b=-1e9;v=1e9
        for j in range(n):
            for i in range(n):
                if P[j,i] and E[j,i]>b:b=E[j,i];by=j;bx=i
        P[by,bx]=False;add(E,by,bx,-1.)
        for j in range(n):
            for i in range(n):
                if (not P[j,i]) and E[j,i]<v:v=E[j,i];vy=j;vx=i
        P[vy,vx]=True;add(E,vy,vx,1.)
        if vy==by and vx==bx:break
    P0=P.copy();E0=E.copy()
    for k in range(m-1,-1,-1):
        b=-1e9
        for j in range(n):
            for i in range(n):
                if P[j,i] and E[j,i]>b:b=E[j,i];by=j;bx=i
        P[by,bx]=False;add(E,by,bx,-1.);R[by,bx]=k
    P=P0;E=E0
    for k in range(m,n*n):
        v=1e9
        for j in range(n):
            for i in range(n):
                if (not P[j,i]) and E[j,i]<v:v=E[j,i];vy=j;vx=i
        P[vy,vx]=True;add(E,vy,vx,1.);R[vy,vx]=k
    return R/(n*n)
a=np.stack([vc(64,1),vc(64,2)],-1);(a*65535).astype('u2').tofile('assets/blue.bin');print(a.shape,a.mean())
r=np.random.default_rng(12);n=4096;top=400.
def beds(lo,hi,soft):
    o=np.zeros(n);y=0;prev=0
    while y<top:
        t=np.exp(r.uniform(np.log(lo),np.log(hi)));v=r.uniform(-1,1);v=-prev*.6+v*.7;prev=v
        i0,i1=int(y/top*n),min(n,int((y+t)/top*n)+1);k=np.linspace(0,1,max(i1-i0,1));o[i0:i1]=v-(1-k)**2*soft*r.uniform(.2,1)+.15*k;y+=t
    return o
c=beds(7,46,.9);f=beds(.5,4.5,.7);t=beds(3,24,.0);t2=beds(1,7,0)
np.stack([c,f,t,t2],-1).astype('f4').tofile('assets/beds.bin');print(c.min(),c.max())
