import numpy as np
from numpy import exp,clip,sin,cos
def render(sky,w,rng,fb,noise):
    x=np.arange(w,dtype='f')/20-180
    # Perspective depth buffer by scanning forward from the far ridge towards the viewer
    H=590
    for i in range(4):
        taper=.18+.82*clip(abs(x-6)/22,0,1)
        n=fb(w,1,345,7,.54)[0]
        M=(11-i*2.35)*taper
        h=fb(w,H,204,8,.50,.92)
        rock=fb(w,H,38,6,.63,1.3)
        f=fb(w,H,160,6,.56,.67)
        field=1.1*h-1.42*abs(f)+.116*rock
        zz=np.arange(H,dtype='f')[:,None]/H
        Z=(M*(1+.2*n+field*.18)*20-(zz-.32)**2*780-zz*75)
        Z+=noise(w,H,3,7)*.46
        dz,dx=np.gradient(Z)
        for j in range(H):
            elev=Z[j]
            y=(1750-elev).astype('i')
            length=np.sqrt(dx[j]**2+dz[j]**2+1)
            sunward=clip((dx[j]*np.sign(x-6)*.86+dz[j]*.5+.24)/length,0,1)
            snow=clip((1/length-.43+rock[j]*.124+elev*.0009)*6,0,1)
            fog=clip(exp(-np.maximum(0,elev)/47)*.34+(.56-i*.183)-j*.00022,0,1)
            warmth=exp(-abs(x-6)/23)
            base=np.array([5,12,23])+(snow*(.31+.19*sunward))[:,None]*[92,140,183]
            base+=(snow*sunward*clip(elev/100,0,1))[:,None]*[192,105,46]
            A=base*(1-fog[:,None])+fog[:,None]*([83,107,138]+warmth[:,None]*[159,39,-6])
            A+=warmth[:,None]*np.array([57,18,6])*(1-i*.28)
            if j:
                for q in range(0,20):
                    idx=np.nonzero((y-q>=prev)&(y-q<1850)&(y-q>=0))[0]
                    if not len(idx):break
                    sky[y[idx]-q,idx]=clip(A[idx],0,255)
            prev=y
