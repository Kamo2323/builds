"""Step 3. Five photographed friezes (Met 451373, CC0) straightened into four strips of 3.4 m x 0.34 m, aged, with a relief map."""
import cv2,numpy as np
from cells import lin,srgb
from bake import field_noise,step,LUM
cv2.setNumThreads(1); P=500; HH=int(.34*P); k=4000/1500
Q={150:((18,57),(1484,60),(1475,203),(16,200)),154:((10,56),(1485,47),(1485,194),(20,207)),152:((0,96),(1453,84),(1453,336),(0,346)),162:((24,163),(1498,157),(1498,447),(16,460)),166:((34,95),(1498,92),(1498,345),(45,357))}
LEN={150:3.42,154:3.42,152:1.96,162:1.73,166:1.96}
def piece(n):
    im=lin(cv2.imread(f'../../downloads/ceiling/met_451373_{n}.jpg')[:,:,::-1]); w=int(LEN[n]*P); q=np.float32(Q[n])*k
    f=q[2][1]-q[1][1]; im=cv2.GaussianBlur(im,(0,0),max(.1,f/HH*.45)) if f>HH else im
    return cv2.warpPerspective(im,cv2.getPerspectiveTransform(q,np.float32([(0,0),(w,0),(w,HH),(0,HH)])),(w,HH),flags=cv2.INTER_LINEAR)
def run():
    rng=np.random.default_rng(5); p={n:piece(n) for n in Q}; W=int(3.4*P); red=int(.09*P)
    rows=[p[150][:,:W],p[154][:,:W],np.hstack([p[162],p[152][:,::-1]])[:,:W],np.hstack([p[166],p[162][:,::-1]])[:,:W]]
    a=np.vstack([r if r.shape[1]>=W else np.pad(r,((0,0),(0,W-r.shape[1]),(0,0)),mode='reflect') for r in rows]); h,w=a.shape[:2]
    gold=step(np.log(a[...,0]+.01)-np.log(a[...,2]+.01),.55,1.35)*step(a@LUM,.03,.16)
    l=(a@LUM)[...,None]; rel=cv2.GaussianBlur(gold,(0,0),2.2)*.65+cv2.GaussianBlur(np.clip(l[...,0]*2.2,0,1),(0,0),1.)*.35
    # Four hundred years of candles: duller gold, dark hollows, rubbed red bole and flat grey dust.
    a=l+(a-l)*.74; hollow=np.clip(cv2.GaussianBlur(rel,(0,0),9)-rel,0,1)[...,None]; a*=1-1.1*np.clip(hollow,0,.6)
    worn=step(field_noise(rng,(h,w),70,5,.62),.7,1.9)[...,None]*gold[...,None]; a=a*(1-.62*worn)+.62*worn*np.float32((.19,.082,.045))
    lost=step(field_noise(rng,(h,w),46,5,.65),1.7,2.3)[...,None]; a=a*(1-.8*lost)+.8*lost*np.float32((.21,.145,.092))
    dirt=np.exp(-.42*(1+.45*field_noise(rng,(h,w),240,4)))[...,None]; a=a*dirt*np.float32((1.02,1.,.93))
    a=a*.95+.05*np.float32((.32,.28,.22)); return np.clip(a*1.15,.004,.7),np.clip(rel,0,1)
if __name__=='__main__':
    a,r=run(); print(a.shape,a.mean((0,1)).round(3)); cv2.imwrite('bake/frieze.jpg',(srgb(a)*255+.5).astype(np.uint8)[:,:,::-1],[1,92]); cv2.imwrite('bake/frieze_h.jpg',(r*255).astype(np.uint8),[1,92])
