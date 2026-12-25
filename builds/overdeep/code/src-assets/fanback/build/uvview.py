import numpy as np, cv2; from fb import *
d=np.load(TMP+'/low0.npz'); uv=d['uv']; t,b=raster(np.c_[uv[:,0],1-uv[:,1]],d['f'],1200,1200,0); rg=np.random.default_rng(1); c=rg.integers(60,255,(d['cc'].max()+1,3)); im=np.zeros((1200*1200,3),np.uint8); k=t>=0; im[k]=c[d['cc'][t[k]]]; cv2.imwrite(TMP+'/uv.png',im.reshape(1200,1200,3))
