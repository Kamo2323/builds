# Distant urban floor seen between the higher buildings
import cv2 as cv,numpy as np
rng=np.random.default_rng(954)
n=3072
canvas=np.zeros((n,n,3),'f')+[5,13,20]
for y in range(0,n,192):
    for x in range(0,n,192):
        ox=rng.integers(0,20);oy=rng.integers(0,20)
        block=canvas[y:y+192,x:x+192]
        for j in range(5):
            lane=3+j*3
            color=[255,150,51] if j%2 else [244,193,118]
            for k in range(14):
                a=rng.integers(0,191)
                block[lane:lane+2,a:a+rng.integers(1,14)]=color
                block[a:a+rng.integers(2,7),lane:lane+2]=color
        for j in range(4):
            for i in range(4):
                a=20+i*42;b=20+j*42
                W,H=rng.integers(23,39,2)
                block[b:b+H,a:a+W]=rng.choice([[13,25,32],[17,28,40],[29,34,41],[4,21,30]])
                block[b+3:b+H-3,a+3:a+W-3]*=.68
                for ii in range(14):
                    u=a+rng.integers(0,W-3);v=b+rng.integers(0,H-3)
                    block[v:v+3,u:u+3]=rng.choice([[53,58,66],[255,157,48],[9,26,38],[77,97,126],[36,65,68]])
for j in range(4):
    pts=np.array([(int(i),int(1541+320*np.sin(i*.004+j*.007)+j*9)) for i in range(0,n,4)],dtype='i')
    cv.polylines(canvas,[pts],False,(232,137,64),2)
canvas+=cv.GaussianBlur(canvas,(27,27),5)*.51
cv.imwrite('tex/floor.png',np.clip(canvas[:,:,::-1],0,255).astype('uint8'))
