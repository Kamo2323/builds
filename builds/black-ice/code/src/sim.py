"""Run in Blender. Six degrees of freedom for floating ice, shallow water, ballistic spray."""
import bpy, numpy as np, json, os, sys
sys.path.insert(0,os.path.abspath('src'))
from motion import *
rng=np.random.default_rng(42)
P=[np.array(p) for p in json.load(open('work/cells.json'))]
c=np.array([p.mean(0) for p in P])
n=len(P)
r=np.array([np.sqrt(np.mean(((p-m)**2).sum(1))) for p,m in zip(P,c)])
x,y=c.T
d=np.hypot(x*.74,y-21)
release=9.21+d/18+.064*rng.random(n)
release[d>14.1]=100
pos=np.column_stack([c,np.zeros(n)])
vel=np.zeros_like(pos)
omega=np.zeros_like(pos)
R=np.tile(np.eye(3),(n,1,1))
I=np.column_stack([r*r*.27+.002,r*r*.27+.002,r*r*.5+.002])
A=rng.normal(size=(n,3))
G=257
Y,X=np.mgrid[3:35:complex(G),-16:16:complex(G)].astype('f')
w=np.zeros_like(X);u=w.copy()
def sample(p):
    ix=np.clip(np.rint((p[:,0]+16)*8).astype(int),0,G-1)
    iy=np.clip(np.rint((p[:,1]-3)*8).astype(int),0,G-1)
    return w[iy,ix]
def rotate(V):
    a=np.linalg.norm(V,axis=1)
    x,y,z=(V/np.maximum(a[:,None],1e-10)).T
    C=np.zeros_like(R)
    C[:,0,1]=-z;C[:,1,0]=z;C[:,1,2]=-x;C[:,2,1]=x;C[:,0,2]=y;C[:,2,0]=-y
    return np.eye(3)+np.sin(a)[:,None,None]*C+(1-np.cos(a))[:,None,None]*(C@C)
M=26000
source=rng.choice(n,M,p=np.exp(-((d-6)/3.3)**2)/np.exp(-((d-6)/3.3)**2).sum())
born=release[source]+rng.exponential(.59,M)+.03
sp=np.column_stack([c[source]+rng.normal(0,.27,(M,2)),np.zeros(M)])
sv=rng.normal(0,2.1,(M,3))
sv[:,:2]+=(sp[:,:2]-[0,21])/np.maximum(1,d[source,None]) * 2
sv[:,2]=rng.gamma(2.4,1.98,M)+1
rad=rng.lognormal(-4.75,.65,M)
dt=1/150
previous=0
hit=[]
for f in range(270,N):
    for sub in range(5):
        t=f/30+(sub-4)*dt
        center=np.array(cetacean(t))
        speed=(center-np.array(cetacean(t-dt)))/dt
        # Integrate pressure waves from the rising hull and its bow.
        D=np.hypot((X-center[0])*.42,Y-center[1])
        q=np.sqrt(np.clip(4.5**2-center[2]**2,0,20))
        delta=(q-previous);previous=q
        lap=np.roll(w,1,0)+np.roll(w,-1,0)+np.roll(w,1,1)+np.roll(w,-1,1)-4*w
        u+=dt*(lap*6.3**2*64-1.94*u-5*w)
        u+=np.exp(-((D-q)/.7)**2)*min(delta, .15)*3.2
        u+=dt*np.exp(-((D-4.1)/1.52)**2)*max(0,-speed[1])*2.12
        u[[0,-1]]=0;u[:,[0,-1]]=0
        w+=u*dt
        free=release<=t
        now=free&(release>t-dt)
        strength=(1+np.exp(-((d-4)/3.45)**2)*6)*rng.uniform(.43,1.54,n)
        vel[now,:2]=(c[now]-[0,21])/np.maximum(1,d[now,None])*strength[now,None]*.47
        vel[now,2]=strength[now]
        omega[now]=A[now]*strength[now,None]*.84
        # Four floating pads per rigid plate, including local velocity and torque.
        vel[free,2]-=9.81*dt
        for axis in (0,1):
            for sign in (-1,1):
                arm=R[:,:,axis]*(sign*r[:,None]*.61)
                p=pos+arm
                dep=sample(p)-p[:,2]
                wet=np.clip((dep+.092)/.104,0,1)*free
                vz=(vel+np.cross(omega,arm))[:,2]
                acc=np.clip(11*wet+np.maximum(0,dep)*29*wet-vz*wet*5,0,96)*free
                impulse=np.column_stack([-vel[:,:2]*wet[:,None]*1.48,acc])*dt*.25
                vel+=impulse
                omega+=np.cross(arm,impulse)/I
                omega*=1-.86*wet[:,None]*dt
        # Frictional moving ellipsoid contact
        B=np.array([12,4.14,4.23])
        diff=pos-center
        q=np.linalg.norm(diff/B,axis=1)
        coll=(q<1)&free
        normal=diff[coll]/B**2
        normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],.0001)
        impact=np.maximum(0,((speed-vel[coll])*normal).sum(1))
        vel[coll]+=normal*impact[:,None]*1.12
        pos[coll]+=normal*(1-q[coll,None])*3.6
        omega[coll]+=.22*np.cross(R[coll,:,2],normal)*impact[:,None]
        impactwater=(pos[:,2]>.01)&(pos[:,2]+vel[:,2]*dt<=.01)&(vel[:,2]<-2.7)
        hit.extend([(t,*pp[:2],-vv[2]) for pp,vv in zip(pos[impactwater],vel[impactwater])])
        pos+=vel*dt
        R=rotate(omega*dt)@R
        active=born<=t
        sv[active,2]-=9.81*dt
        sv[active]*=1-.19*dt
        sp[active]+=sv[active]*dt
        born[active&(sp[:,2]<-.11)]=100
    mask=(born<=t)
    np.savez('work/%04d.npz'%f,pos=pos,R=R,w=w,sp=sp[mask],sv=sv[mask],rad=rad[mask])
    if f%30==0:print(f,round(float(w.max()),2),int(mask.sum()),round(float(pos[:,2].max()),2),flush=True)
np.savez('work/events.npz',hits=hit,release=release,c=c,r=r)
