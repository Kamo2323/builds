"""Softens the light ray flecks in the oak photo. On upright posts they looked like scratches across the flutes."""
import cv2,numpy as np
a=cv2.imread('assets_cases/oak_rail.jpg').astype(np.float32)/255; l=np.log(np.maximum((a**2.2)@np.float32([.0722,.7152,.2126]),1e-4))
P=60; q=cv2.copyMakeBorder(l,P,P,P,P,cv2.BORDER_WRAP); s=cv2.resize(q,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA); m=cv2.resize(cv2.GaussianBlur(s,(0,0),7),(q.shape[1],q.shape[0]))[P:-P,P:-P]
d=l-m; k=np.where(d>.34,.34+(d-.34)*.2,d); y=a*np.exp((k-d)/2.2)[...,None]; cv2.imwrite('assets_cases/oak_calm.jpg',np.clip(y*255,0,255).astype(np.uint8),[1,94]); print('p99.5 excess',np.percentile(d,99.5),np.percentile(k,99.5))
cv2.imwrite('work/look/calm.jpg',np.vstack([(a[300:900,1000:2600]*255),(y[300:900,1000:2600]*255)]).clip(0,255).astype(np.uint8))
