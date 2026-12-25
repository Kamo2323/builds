"""Reconstruct the thick parts of liquid sheets from neighbouring particles."""
import numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
from pathlib import Path
for f in range(285,429):
    B=np.load('work/b%04d.npz'%f)
    P=B['p'];R=B['r']
    if f>=288:
        A=np.load('work/r%04d.npz'%f)
        P=np.vstack((P,A['p']))
        R=np.hstack((R,A['r']*.48))
    step=.053
    origin=[-10.4,9.9,-.26]
    shape=(414,236,163)
    a=np.rint((P-origin)/step).astype('i')
    ok=np.all((a>=1)&(a<np.array(shape)-1),axis=1)
    if ok.sum()>1100:
        D=np.zeros(shape,'f')
        np.add.at(D,tuple(a[ok].T),np.clip(R[ok]*130,.34,1.51))
        D=gaussian_filter(D,(.79,.67,1.35),truncate=2.6)
        level=.396
        if D.max()>level:
            v,fs,_,_=marching_cubes(D,level,allow_degenerate=True,gradient_direction='descent')
            np.savez('work/l%04d.npz'%f,v=(v*step+origin).astype('f'),f=fs.astype('i'))
            if f%10==0:print(f,len(v),len(fs),flush=True)
