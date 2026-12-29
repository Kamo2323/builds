"""Cuts eight letters out of a printed heading (page image 36 of Curtis's Botanical Magazine, volume 24). Run it before binding.py. Writes work/hero/glyphs.npz."""
import cv2,numpy as np
cv2.setNumThreads(1)
p=cv2.imread('downloads/hero/bm_36.jpg',0); H,W=p.shape; t=p[int(H*.05):int(H*.24)]
f=(cv2.GaussianBlur(t,(0,0),25).astype(np.float32)-t); ink=(f>30).astype(np.uint8); n,lab,st,ce=cv2.connectedComponentsWithStats(ink,connectivity=8)
d={}
for c,i in dict(F=42,L=34,O=40,R=45,A=11,T=29,M=41,I=32).items():
    x,y,w,h,a=st[i]; g=np.clip((f[y:y+h,x:x+w]-14)/50,0,1)*(cv2.dilate((lab[y:y+h,x:x+w]==i).astype(np.uint8),np.ones((3,3),np.uint8))); d[c]=g.astype(np.float32)
np.savez('work/hero/glyphs.npz',**d); print({k:v.shape for k,v in d.items()})
