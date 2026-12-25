# Gravity along the animal's flanks, followed by ballistic spray.
import sys,os,numpy as np
sys.path.insert(0,os.path.abspath('src'))
from motion import *
rng=np.random.default_rng(801)
n=71000
stream=rng.integers(0,580,n)
x=rng.uniform(-10.6,6,580)[stream]+rng.normal(0,.044,n)
angle=rng.uniform(.51,1.51,n)
r=np.interp(x,[-11,-10.65,-9.6,-7.3,-4,-1,2,6],[.86,1.44,2.31,3.21,3.91,4.18,4.19,3.82])
born=rng.uniform(9.79,11.44,580)[stream]+rng.exponential(.43,n)
v=rng.uniform(0,1.64,n)
rad=rng.lognormal(-4.42,.51,n)
detach=rng.uniform(-.51,.32,n)
p=np.zeros((n,3))
water=np.zeros_like(p)
dt=1/60
def flank(t):
    yaw=radians(4*sin(t*.71));pitch=stance(t)
    Z=r*np.sin(angle);Y=-(r+.113)*np.cos(angle)
    X=x*cos(pitch)+Z*sin(pitch)
    return np.column_stack([X*cos(yaw)-Y*sin(yaw),Y*cos(yaw)+X*sin(yaw),Z*cos(pitch)-x*sin(pitch)])+cetacean(t)
for k in range(576,900):
    t=k/60;active=(t>=born)
    v+=dt*(9.81*np.cos(angle)-.26*v*v)*active
    angle-=v*dt/r*active
    on=angle>=detach
    q=flank(t)
    water[on]=(q[on]-p[on])/dt;p[on]=q[on]
    water[~on,2]-=dt*9.81
    p[~on]+=water[~on]*dt
    ok=active&(p[:,2]>.01)&(t<born+2.25)
    if k%2==0:
        np.savez('work/r%04d.npz'%(k//2),p=p[ok].astype('f'),v=water[ok].astype('f'),r=rad[ok].astype('f'))
