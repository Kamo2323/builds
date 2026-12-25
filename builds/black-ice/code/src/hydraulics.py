"""Short waves, turbulent foam and ejected spray. Run in Blender after the bulk water bake."""
import sys,os,numpy as np
sys.path.insert(0,os.path.abspath('src'))
from motion import *
rng=np.random.default_rng(5150)
G=385
Y,X=np.mgrid[3:35:complex(G),-16:16:complex(G)].astype('f')
def sample(H,p):
    ix=np.clip(np.rint((p[:,0]+16)*12).astype(int),0,G-1)
    iy=np.clip(np.rint((p[:,1]-3)*12).astype(int),0,G-1)
    return H[iy,ix]
H=np.zeros_like(X);V=H.copy();white=H.copy()
ev=np.load('work/events.npz')
r=ev['r']
release=ev['release']
def lap(A):
    return np.roll(A,1,0)+np.roll(A,-1,0)+np.roll(A,1,1)+np.roll(A,-1,1)-4*A
def impulse(A,p,magnitude):
    y=np.clip(np.rint((p[:,1]-3)*12).astype(int),1,G-2)
    x=np.clip(np.rint((p[:,0]+16)*12).astype(int),1,G-2)
    np.add.at(A,(y,x),magnitude)
# Parcels leave the leading edge of each bow wave in correlated ribbons.
M=125000
group=rng.integers(0,480,M)
begin=rng.uniform(9.54,11.76,480)[group]+rng.exponential(.138,M)
x=rng.uniform(-8.1,12,480)[group]+rng.normal(0,.122,M)
p=np.empty((M,3));v=p.copy()
p[:,0]=x
p[:,1]=rng.uniform(14,22,480)[group]+rng.normal(0,.051,M)
p[:,2]=0
which=begin>10.23
p[which,1]=23-4.1*np.sqrt(1-((x[which]-3)/13)**2)+rng.normal(0,.21,which.sum())
v[:,0]=x*.22+rng.normal(0,1.05,480)[group]+rng.normal(0,.31,M)
v[:,1]=-rng.uniform(1,5.8,480)[group]+rng.normal(0,.3,M)
v[:,2]=rng.uniform(2,8.35,480)[group]+rng.normal(0,.57,M)
radius=rng.lognormal(-5.3,.74,M)
dt=1/120
old=None
for f in range(277,N):
    t=f/30
    with np.load('work/%04d.npz'%f) as A:
        pos=A['pos']; bulk=A['w']
    if old is None:old=pos.copy()
    wet=pos[:,2]-sample(H,pos)
    vel=(pos-old)*30
    packed=np.zeros_like(H)
    contact=(wet<.14)&(old[:,2]>.01)&(vel[:,2]<-.75)&(release<t)
    impulse(packed,pos[contact],-np.clip(abs(vel[contact,2])*r[contact]*7,0,22))
    source=(release<=t)&(release>t-1/30)
    impulse(packed,pos[source],rng.uniform(-5,-1,source.sum()))
    ix=np.clip(np.rint((pos[:,0]+16)*12).astype(int),0,G-1)
    iy=np.clip(np.rint((pos[:,1]-3)*12).astype(int),0,G-1)
    old=pos
    for s in range(4):
        now=t+(s-3)*dt
        active=begin<=now
        v[active,2]-=9.81*dt;v[active]*=1-.29*dt
        p[active]+=v[active]*dt
        back=active&(p[:,2]<-.014)
        if back.any():
            impulse(packed,p[back],np.maximum(-.66,v[back,2]*.039))
            begin[back]=100
        x0,y0,z0=cetacean(now)
        D=np.hypot((X-x0)*.39,Y-y0)
        wake=np.exp(-((D-4)/.75)**2)*ease((now-10.08)/.65)
        V+=dt*(lap(H)*3.1**2*144-1.6*V-18*H)
        V+=.25*(packed+.12*lap(packed))+wake*rng.standard_normal(H.shape,dtype='f')*.66
        V[[0,-1]]=0;V[:,[0,-1]]=0
        H+=V*dt
        white=np.maximum(white*.985,np.clip(np.abs(V)*.245-.09,0,1))
        white+=lap(white)*.041
    live=(begin<=t)&(p[:,2]>-.01)
    np.savez('work/b%04d.npz'%f,h=H.astype('f2'),foam=(white*255).astype('uint8'),p=p[live].astype('f'),v=v[live].astype('f'),r=radius[live].astype('f'))
    if f%20==0:print(f,live.sum(),H.min(),H.max(),flush=True)
