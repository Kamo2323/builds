"""Step 4. Five skins of old hewn oak, 12.6 m long and 1.76 m round, from two Poly Haven photos (rough_wood, dark_wooden_planks, CC0).
Four faces of 0.44 m lie one above the other: front, underside, back, top. Also a relief map."""
import cv2,numpy as np
from cells import lin,srgb
from noise import field_noise,step,LUM
cv2.setNumThreads(1); P=650; LN,GI=12.6,1.76; FW=int(.44*P); W=int(LN*P)
TONES=np.float32([(.212,.137,.084),(.172,.111,.068),(.246,.163,.102),(.158,.099,.060),(.204,.150,.106)])
def ratio(c,s): b=cv2.GaussianBlur(c,(0,0),s); return c/np.maximum(b,1e-3)
rough=lin(cv2.imread('../../downloads/ceiling/rough_wood_diff_2k.jpg')[:,:,::-1]); rough=np.rot90(rough).copy()          # grain lies along x
plk=cv2.resize(cv2.imread('../../downloads/ceiling/dark_wooden_planks_diff_4k.jpg'),(2740,2740),interpolation=cv2.INTER_AREA)[:,:,::-1]; kk=2740/420
PL=[lin(plk[int((a+2.2)*kk):int((b-2.2)*kk)]).astype(np.float32) for a,b in ((25,68),(68,113),(113,160),(160,209),(209,257),(257,304),(304,348))]
rough=rough/rough.mean((0,1)); PL=[p/p.mean((0,1)) for p in PL]
def run(rng,make,width):
    """Lay random pieces end to end with long soft joints until the timber is covered."""
    out=np.zeros((FW,W+900,3),np.float32); wt=np.zeros((1,W+900,1),np.float32); x=-int(rng.uniform(0,300))
    while x<W+100:
        p=make(); n=p.shape[1]; f=int(.22*P); a=np.minimum(np.clip((np.arange(n)+1)/f,0,1),np.clip((n-np.arange(n))/f,0,1))[None,:,None].astype(np.float32); s=max(0,-x); e=min(n,W+900-x)
        out[:,x+s:x+e]+=(p*a)[:,s:e]; wt[:,x+s:x+e]+=a[:,s:e]; x+=n-f
    return (out/np.maximum(wt,1e-3))[:,:W]
def plank(rng):
    def two():
        ps=[]
        for q in range(2):
            p=PL[rng.integers(len(PL))]; p=p[:,::-1] if rng.random()<.5 else p; p=p[::-1] if rng.random()<.5 else p; p=np.roll(p,int(rng.integers(2740)),1); ps.append(cv2.resize(p,(int(2.2*P),FW//2+14),interpolation=cv2.INTER_AREA))
        o=np.zeros((FW,int(2.2*P),3),np.float32); h=FW//2; o[:h+14]=ps[0]; m=np.clip(np.arange(28)/28,0,1)[:,None,None]
        o[h-14:h+14]=o[h-14:h+14]*(1-m)+ps[1][:28]*m; o[h+14:]=ps[1][28:28+FW-h-14]; return o
    return two
def hewn(rng,size=.5):
    def one():
        p=np.roll(rough,(int(rng.integers(2048)),int(rng.integers(2048))),(0,1)); p=p[:,::-1] if rng.random()<.5 else p; p=p[::-1] if rng.random()<.5 else p
        st=rng.uniform(1.05,1.6); return cv2.resize(p[:int(2048*.44/size)],(int(size*st*P),FW),interpolation=cv2.INTER_AREA)
    return one
def shakes(rng,n):
    """Long drying cracks. They follow the grain, open in the middle and close at both ends."""
    m=np.zeros((FW,W),np.uint8)
    for _ in range(n):
        ln=rng.choice([.5,.9,1.6,2.8,4.2],p=[.3,.28,.22,.13,.07])*rng.uniform(.7,1.2); k=max(12,int(ln/.03)); t=np.linspace(0,1,k); x=rng.uniform(-.3,12.4)+t*ln
        y=rng.uniform(.03,.41)+np.cumsum(rng.normal(0,.0011,k))+rng.normal(0,.016)*t; wd=np.sin(np.pi*t)**.6*rng.uniform(.0012,.0046)*(1+.35*np.cumsum(rng.normal(0,.25,k))/3).clip(.35,1.7)
        poly=np.concatenate([np.stack([x,y-wd/2],1),np.stack([x,y+wd/2],1)[::-1]])*P; cv2.fillPoly(m,[np.round(poly*16).astype(np.int32)],int(rng.uniform(150,255)),cv2.LINE_AA,4)
    return m.astype(np.float32)/255
def skin(i):
    rng=np.random.default_rng(900+i); faces=[];hs=[]
    for f in range(4):
        a=run(rng,plank(rng),0); b=run(rng,hewn(rng),0); la,lb=(a@LUM)[...,None],(b@LUM)[...,None]
        a=np.clip(a,.25,2.2); b=np.clip(b,.12,2.2); c=(a**.95)*(b**.55)
        g=c@LUM; c=g[...,None]*(1+.55*(c/np.maximum(g,1e-3)[...,None]-1))
        c=c*TONES[i]*(1+.07*rng.standard_normal())*(1+.012*rng.standard_normal(3)); patch=field_noise(rng,(FW,W),1.5*P,4,.55,(.35,1.6)); c*=np.exp(.20*patch)[...,None]
        # Old wax, smoke and handling: darker blots, then pale rubbed places where the grey dust sits.
        blot=step(field_noise(rng,(FW,W),.5*P,5,.6,(.5,2.)),1.0,2.4)[...,None]; c*=1-.45*blot*np.float32((.85,1.,1.1))
        grey=step(field_noise(rng,(FW,W),.8*P,5,.6,(.5,2.2)),.5,2.3)[...,None]*.38; l=(c@LUM)[...,None]; c=c*(1-grey)+grey*(l*np.float32((1.27,1.03,.80))*1.25)
        sh=shakes(rng,int(rng.integers(26,40))); c*=(1-.86*sh)[...,None]
        edge=np.minimum(np.arange(FW),FW-1-np.arange(FW))/P; c=cv2.resize(np.clip(c,.004,.6),(4536,FW),interpolation=cv2.INTER_AREA); faces.append((srgb(c)*255+.5).astype(np.uint8));  lum=cv2.GaussianBlur(np.clip(b@LUM,0,1.6),(0,0),1.)/1.6
        hs.append(cv2.resize(np.clip(.35+.5*lum-.62*cv2.GaussianBlur(sh,(0,0),.8),0,1).astype(np.float32),(4536,FW),interpolation=cv2.INTER_AREA))
    return np.vstack(faces),np.vstack(hs)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1].split(',')):
        a,h=skin(i); q=lin(a[::4,::4]); print(i,a.shape,q.mean((0,1)).round(3),'spread',np.percentile(q@LUM,[2,50,98]).round(3)); cv2.imwrite(f'bake/oak{i}.png',a[:,:,::-1]); cv2.imwrite(f'bake/oak{i}_h.png',(h*255).astype(np.uint8))
