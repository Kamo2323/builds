"""Paper shelf labels made only from photographed ones: seven real papers, and real stamped letters and digits lifted off them as ink.
make(seed) gives (picture BGR uint8, cover 0..1) at 8 px per mm. Needs work/tags_raw.npz once, then assets_books/tags.npz."""
import cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parent; STORE=ROOT/'assets_books'/'tags.npz'; SRC=14; PX=8
A,B,C,D,E,F,G='57472466','60651249','62401888','72160096','81994888','81995700','71609045'
INK=[('3',A,80,209,121,296),('5',A,152,209,190,296),('1',A,225,214,260,300),('1',B,97,171,130,243),('1',B,150,171,182,243),('0',B,197,164,236,236),('4',C,106,180,146,248),('6',C,153,178,190,246),('7',E,119,203,162,288),('2',E,179,201,224,288),('2',E,237,199,284,286),
     ('7',F,105,203,146,282),('2',F,162,203,206,282),('3',F,220,201,264,282),('5',G,186,166,226,242),('CH.',B,86,29,235,86),('CH.',C,66,30,191,89),('CH.',E,93,19,261,89),('CH.',F,83,37,244,99),('MM',B,93,101,239,163),('M',C,106,116,165,173),
     ('P',D,147,66,208,126),('P',E,154,113,216,177),('P',F,140,122,199,184),('G',G,130,64,196,124),('CR I P',A,84,104,252,173)]
def prepare():
    raw=np.load(ROOT/'work'/'tags_raw.npz'); out={}; clean={}
    for k in raw.files:
        t=raw[k].astype(np.float32); y=t.mean(2); shade=cv2.GaussianBlur(cv2.morphologyEx(cv2.medianBlur(y.astype(np.uint8),5),cv2.MORPH_CLOSE,np.ones((23,23),np.uint8)).astype(np.float32),(0,0),6); ratio=np.clip(y/np.maximum(shade,1),0,1)
        ink=np.zeros(y.shape,np.uint8)
        for _,s,x0,y0,x1,y1 in INK:
            if s==k: ink[max(0,y0-6):y1+6,max(0,x0-8):x1+8]=255
        if k==D: ink[155:,90:242]=255
        if k==G: ink[160:250,80:282]=255
        clean[k]=ratio; dark=(cv2.dilate((ratio<.90).astype(np.uint8),np.ones((5,5),np.uint8))*ink)
        p=cv2.inpaint(raw[k],dark,7,cv2.INPAINT_TELEA).astype(np.float32); g=np.random.default_rng(5).standard_normal(y.shape).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),1.1); p+=(g/g.std()*2.2*(dark>0))[...,None]; a,b=(12,12) if k not in(C,) else (12,46); out['paper_'+k]=np.clip(p[12:-b,a:-12],0,255).astype(np.uint8)
    for j,(c,k,x0,y0,x1,y1) in enumerate(INK):
        r=clean[k][y0:y1,x0:x1]; r=np.clip((1-r-.10)/.90,0,1); keep=cv2.connectedComponentsWithStats((r>.16).astype(np.uint8))
        lab,st=keep[1],keep[2]; m=np.isin(lab,[i for i in range(1,keep[0]) if st[i,4]>(60 if c not in('CH.',) else 18)]); m=cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)); r=r*m; xs,ys=np.where(r.max(0)>.12)[0],np.where(r.max(1)>.12)[0]; r=r[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1]; out[f'ink_{j:02d}_{c}']=(np.clip(r/np.percentile(r,97),0,1)*255).astype(np.uint8)
    np.savez_compressed(STORE,**out)
_S=None
def store():
    global _S
    if _S is None: _S=dict(np.load(STORE))
    return _S
def make(seed,wide=24.):
    S=store(); rng=np.random.default_rng(seed); pick=lambda c: S[rng.choice([k for k in S if k.startswith('ink') and k.split('_',2)[2]==c])].astype(np.float32)/255
    f=rng.uniform(.66,1.); w,h=int(rng.uniform(22,27)*f*SRC),int(rng.uniform(19,25)*f*SRC); names=[k for k in S if k.startswith('paper')]; t=S[rng.choice(names,p=np.array([.12,.20,.10,.20,.19,.19,0.]))]
    if rng.random()<.5: t=t[:,::-1]
    if rng.random()<.5: t=t[::-1]
    z=max(w/t.shape[1],h/t.shape[0]); t=cv2.resize(t,None,fx=z*1.01,fy=z*1.01,interpolation=cv2.INTER_CUBIC)[:h,:w].astype(np.float32); ink=np.zeros((h,w),np.float32)
    def stamp(r,x,y,tall,force):
        a=rng.uniform(-3,3); s=tall/r.shape[0]; r=cv2.resize(r,(max(2,int(r.shape[1]*s)),int(tall)),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC); q=int(max(r.shape)*.12)+3; r=cv2.copyMakeBorder(r,q,q,q,q,cv2.BORDER_CONSTANT); r=np.clip(cv2.warpAffine(r,cv2.getRotationMatrix2D((r.shape[1]/2,r.shape[0]/2),a,1),r.shape[::-1]),0,1)
        x0,y0=int(x-q),int(y-q); u0,v0=max(0,-x0),max(0,-y0); u1,v1=min(r.shape[1],w-x0),min(r.shape[0],h-y0)
        if u1>u0 and v1>v0: ink[y0+v0:y0+v1,x0+u0:x0+u1]=np.maximum(ink[y0+v0:y0+v1,x0+u0:x0+u1],r[v0:v1,u0:u1]*force)
        return r.shape[1]-2*q
    force=rng.uniform(.6,.95); big=rng.uniform(4.8,5.9)*f*SRC; small=big*rng.uniform(.62,.75); lines=[]
    if rng.random()<.72: lines.append((pick(rng.choice(['CH.','CR I P'],p=[.75,.25])),small))
    lines.append((pick(str(rng.choice(['P','M','MM','G']))),small)); gap=(h-big-sum(l[1] for l in lines))/(len(lines)+2); y=gap*rng.uniform(.8,1.1)
    for r,tall in lines: ww=r.shape[1]*tall/r.shape[0]; stamp(r,(w-ww)/2+rng.uniform(-1.4,1.4)*SRC,y,tall,force*rng.uniform(.8,1.05)); y+=tall+gap*.8
    digits=[str(rng.choice(list('12345678')))]+[str(rng.choice(list('0123456789'))) for _ in range(rng.choice([1,2,2,2,3]))]; art=[]
    for d in digits: r=pick('6')[::-1,::-1] if d=='9' else pick('3') if d=='8' else pick(d); art.append(np.maximum(r,r[:,::-1]) if d=='8' else r)
    ws=[r.shape[1]*big/r.shape[0] for r in art]; space=rng.uniform(.7,1.6)*SRC; x=(w-sum(ws)-space*(len(ws)-1))/2+rng.uniform(-1.2,1.2)*SRC
    for r,ww in zip(art,ws): stamp(r,x+rng.uniform(-.15,.15)*SRC,y+rng.uniform(-.35,.35)*SRC,big,force*rng.uniform(.75,1.1)); x+=ww+space
    tone=np.array(((176,200,212),(188,208,217),(166,190,204),(140,172,192),(104,140,166))[rng.choice(5,p=[.22,.15,.25,.23,.15])],np.float32)*rng.uniform(.94,1.05); t*=(tone/np.median(t,(0,1)))**.94
    t=t*(1-np.clip(ink,0,1)[...,None]*np.array((.80,.86,.88),np.float32)); n=cv2.GaussianBlur(rng.standard_normal((h,w)).astype(np.float32),(0,0),SRC*1.1); n/=n.std(); f=cv2.GaussianBlur(rng.standard_normal((h,w)).astype(np.float32),(0,0),2.2); f/=f.std()
    # Cut corners, a frayed rim, sometimes a missing piece, and dirt that gathers along the edge.
    c=rng.uniform(.4,2.6)*SRC; X,Y=np.meshgrid(np.arange(w),np.arange(h)); dx,dy=np.minimum(X,w-1-X),np.minimum(Y,h-1-Y); d=np.minimum(dx,dy); k=(dx<c)&(dy<c); d=np.where(k,c-np.hypot(c-dx,c-dy),d)
    if rng.random()<.25: cx,cy=rng.choice([0,w]),rng.choice([0,h]); d=np.minimum(d,np.hypot(X-cx,Y-cy)-rng.uniform(2,6)*SRC*(1+.12*n))
    if rng.random()<.15: cx=rng.uniform(.15,.85)*w; cy=rng.choice([0,h]); d=np.minimum(d,np.hypot((X-cx)*rng.uniform(.5,1),Y-cy)-rng.uniform(1,3)*SRC*(1+.15*n))
    on=np.clip((d+.45*n+.30*f-1.5)/2.2,0,1); rub=np.clip((n*.6+f*.55-rng.uniform(1.9,3.0))*2.5,0,1); on*=1-rub; t*=(1-.30*np.exp(-np.maximum(d,0)/(SRC*rng.uniform(.5,1.4)))*np.clip(.7+.5*n,0,1.4))[...,None]*(1-.03*np.clip(n,-1,2))[...,None]
    s=PX/SRC; z=(int(w*s),int(h*s)); return np.clip(cv2.resize(t,z,interpolation=cv2.INTER_AREA),0,255).astype(np.uint8),cv2.resize(on,z,interpolation=cv2.INTER_AREA)
if __name__=='__main__':
    prepare(); print(list(store())); rows=[]
    for r in range(4):
        row=[]
        for c in range(9):
            t,on=make(100+r*9+c); b=np.full((200,220,3),(28,44,74),np.float32); b[4:4+t.shape[0],4:4+t.shape[1]]=b[4:4+t.shape[0],4:4+t.shape[1]]*(1-on[...,None])+t*on[...,None]; row.append(b)
        rows.append(cv2.hconcat(row))
    cv2.imwrite('work/look/tagsheet.png',cv2.vconcat(rows))
