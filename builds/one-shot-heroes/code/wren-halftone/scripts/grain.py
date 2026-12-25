import numpy as np, cv2
rng=np.random.default_rng(7)
n=rng.normal(0,1,(512,512)).astype(np.float32)
n=cv2.GaussianBlur(n,(0,0),0.6)
n=(n-n.min())/(n.max()-n.min())
o=np.zeros((512,512,4),np.uint8); o[...,:3]=0; o[...,3]=(np.clip((n-0.5)*2,0,1)*255).astype(np.uint8)
cv2.imwrite('assets/grain-dark.png',o)
o=np.zeros((512,512,4),np.uint8); o[...,:3]=255; o[...,3]=(np.clip((0.5-n)*2,0,1)*255).astype(np.uint8)
cv2.imwrite('assets/grain-light.png',o)
