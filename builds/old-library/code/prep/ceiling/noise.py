"""Smooth noise and soft steps, without loading any photograph."""
import cv2,numpy as np
LUM=np.float32([.2126,.7152,.0722])
def field_noise(rng,shape,cell,octaves=4,rough=.55,stretch=(1,1)):
    """Smooth noise about 0, one standard deviation about 1. cell is the size of the largest blob in pixels, stretch is (rows, columns)."""
    h,w=shape; out=np.zeros(shape,np.float32); a=1.
    for k in range(octaves):
        c=cell/2**k; gh,gw=max(2,int(h/c/stretch[0])+3),max(2,int(w/c/stretch[1])+3)
        g=rng.standard_normal((gh,gw)).astype(np.float32); big=cv2.resize(g,(int(gw*c*stretch[1])+1,int(gh*c*stretch[0])+1),interpolation=cv2.INTER_CUBIC)
        y,x=(rng.integers(0,max(1,big.shape[0]-h+1)),rng.integers(0,max(1,big.shape[1]-w+1))); out+=a*big[y:y+h,x:x+w]; a*=rough
        if c<2.5: break
    return out/out.std()
def step(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
