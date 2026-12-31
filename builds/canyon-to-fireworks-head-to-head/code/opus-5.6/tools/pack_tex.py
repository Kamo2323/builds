# scans -> two texture arrays: colour+height, normal xy+roughness+occlusion
import numpy as np
from PIL import Image
names=['cliff_side','marble_cliff_01','marble_cliff_03','rock_boulder_dry','aerial_rocks_02'];A=[];B=[]
for n in names:
    import glob
    o=lambda k:Image.open(glob.glob(f'assets/tex/{n}_{k}.*')[0])
    c=np.asarray(o('Diffuse').convert('RGB').resize((1024,1024),Image.LANCZOS));h=np.asarray(o('Displacement')).astype('f8');h=h[...,0] if h.ndim==3 else h;h=(h-np.percentile(h,.5))/(np.percentile(h,99.5)-np.percentile(h,.5))
    h=np.asarray(Image.fromarray((np.clip(h,0,1)*255).astype('u1')).resize((1024,1024),Image.LANCZOS));N=np.asarray(o('nor_gl').convert('RGB').resize((1024,1024),Image.LANCZOS));M=np.asarray(o('arm').convert('RGB').resize((1024,1024),Image.LANCZOS))
    A.append(np.dstack([c,h]));B.append(np.dstack([N[...,0],N[...,1],M[...,1],M[...,0]]));print(n,c.reshape(-1,3).mean(0),h.mean(),h.std())
np.stack(A).tofile('assets/scan_col.bin');np.stack(B).tofile('assets/scan_nrm.bin')
