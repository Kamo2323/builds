"""All printed pages: real sheets, one paper tone, darker in the fold, ghosts of the facing print. Writes assets_hero/pages/."""
import cv2,numpy as np,os
cv2.setNumThreads(1); S='downloads/hero/'; O='assets_hero/pages/'; os.makedirs(O,exist_ok=True)
lin=lambda b:(np.where(b/255.<=.04045,b/255./12.92,((b/255.+.055)/1.055)**2.4)).astype(np.float32)
def srgb(x): x=np.clip(x,0,1); return np.rint(255*np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)).astype(np.uint8)
def B(x,s):
    k=max(1,int(s/4)); y=cv2.resize(x,None,fx=1/k,fy=1/k,interpolation=cv2.INTER_AREA) if k>1 else x
    return cv2.resize(cv2.GaussianBlur(y,(0,0),s/k),(x.shape[1],x.shape[0]),interpolation=cv2.INTER_LINEAR)
PAPER=np.float32([.600,.800,.905]); LUM=np.float32([.0722,.7152,.2126]); ASPECT=.231/.161
def ground(x):
    """Tone of the bare paper everywhere, without the print."""
    small=cv2.resize(x,None,fx=.125,fy=.125,interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(cv2.morphologyEx(small,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)),(0,0),5),(x.shape[1],x.shape[0]),interpolation=cv2.INTER_LINEAR)
def plain(x):
    """Keep what is on the paper as a factor of the paper tone, keep half of the uneven tone itself."""
    g=ground(x); m=np.median(g.reshape(-1,3),0); return x/np.maximum(g,.02)*np.clip((g/m)@LUM,.6,1.2)[...,None]**.8
CROP={'163992':(.020,.045,.034,.034)}      # blank margin that stays outside the page: left, right, top, bottom. The plate mark stays in.
def inner(c,l,r,t,b):
    a,e,f,d=c; p=lambda u,v:(a*(1-u)+e*u)*(1-v)+(d*(1-u)+f*u)*v; return np.float32([p(l,t),p(1-r,t),p(1-r,1-b),p(l,1-b)])
def fresh(x):
    """The hand colouring, a little cleaner. The film's shade takes a third of its light, so blue and red get the most back and the big dark leaves step behind them. Engraved lines keep their contrast."""
    st=lambda v,a,b:(lambda q:q*q*(3-2*q))(np.clip((v-a)/(b-a),0,1)); y=cv2.GaussianBlur(x,(0,0),1.6*x.shape[1]/1180); m=np.maximum(y.max(2),.02); blue=st((y[...,0]-y[...,2])/m,.05,.28); red=st((y[...,2]-y[...,1])/m,.28,.55); green=st((y[...,1]-y[...,2])/m,.0,.22)*(1-blue); yellow=st((y[...,1]-y[...,0])/m,.30,.60)*(1-red)*(1-green)
    l=(x@LUM)[...,None]; ink=1-st(l[...,0],.60,.86); blue,red,green,yellow=(k*ink for k in (blue,red,green,yellow)); gain=1+.98*blue+.70*red+.72*green+.10*yellow; sat=1+.34*blue+.16*red-.50*green+.10*yellow; z=(l+(x-l)*sat[...,None])*gain[...,None]; z=z*(1-green[...,None]*np.float32([.10,0,-.10])); return np.clip(z,0,1.15)
def sheet(i,w):
    """The Cleveland sheets lie on a paler mount. Find the four edges of the sheet, then add paper in the fold."""
    x=cv2.imread(S+f'cma_{i}.jpg'); lab=cv2.cvtColor(cv2.resize(x,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2LAB).astype(np.float32); b=cv2.GaussianBlur(lab[...,2],(0,0),2); H,W=b.shape; mount=np.median(np.r_[b[:,:6].ravel(),b[:,-6:].ravel()]); inside=np.median(b[H//20:H//10,W//4:W//2]); on=b>(mount+inside)/2
    def edge(lines,rev):
        a=np.argmax(lines[:,::-1] if rev else lines,1); a=lines.shape[1]-1-a if rev else a; t=np.arange(len(a)); ok=slice(len(a)//6,-len(a)//6); return np.polyfit(t[ok],np.where(np.abs(a[ok]-np.median(a[ok]))<9,a[ok],np.median(a[ok])),1)
    l,r,t,d=edge(on,0),edge(on,1),edge(on.T,0),edge(on.T,1)
    def cross(v,q): y=np.polyval(q,W/2); 
    def corner(v,q):
        X=np.polyval(v,H/2)
        for _ in range(6): Y=np.polyval(q,X); X=np.polyval(v,Y)
        return X,Y
    c=np.float32([corner(l,t),corner(r,t),corner(r,d),corner(l,d)]); print(i,'mount',mount,'sheet',inside,c.round().tolist())
    mid=c.mean(0); c=(mid+(c-mid)*np.float32([.985,.992]))*4; c=inner(c,*CROP.get(str(i),(0,0,0,0))); h=round(w*ASPECT); tw=min(w,round(h*np.linalg.norm(c[1]-c[0])/np.linalg.norm(c[3]-c[0])))
    y=cv2.warpPerspective(cv2.GaussianBlur(x,(0,0),.9),cv2.getPerspectiveTransform(c,np.float32([(0,0),(tw,0),(tw,h),(0,h)])),(tw,h),flags=cv2.INTER_LINEAR)
    y=lin(y); m=np.median(y[h//40:h//16,w//3:w//2].reshape(-1,3),0); y=y/m
    # New paper in the fold: the tone of the sheet's own edge, never its flowers.
    n=w-tw; side=np.median(y[:,:12],1,keepdims=True); side=np.clip(cv2.GaussianBlur(np.repeat(side,8,1),(0,0),14)[:,:1],.8,1.1); new=np.repeat(side,n,1)*(1+.012*np.random.default_rng(3).standard_normal((h,n,1)).astype(np.float32)); return np.concatenate((new,y),1)
def pad(y,left,w,out):
    """Room in the fold and a little at the outer edge, in the tone of the sheet's own edge."""
    h,n=y.shape[:2]; o=int(w*out); g=w-n-o
    def strip(side,m): side=np.clip(cv2.GaussianBlur(np.repeat(np.median(side,1,keepdims=True),8,1),(0,0),16)[:,:1],.86,1.08); return np.repeat(side,m,1)*(1+.012*np.random.default_rng(m).standard_normal((h,m,1)).astype(np.float32))
    a,b=(o,g) if left else (g,o); return np.concatenate((strip(y[:,2:16],a),y,strip(y[:,-16:-2],b)),1)
PLATES={32,39,43,47,51,55}
def volume(k,w,left):
    """Curtis's Botanical Magazine, volume 24, the book that plate 929 was printed for."""
    x=cv2.imread(S+f'bm_{k}.jpg')[14:-14,16:-16]; h=round(w*ASPECT); n=round(h*x.shape[1]/x.shape[0]); x=lin(cv2.resize(x,(n,h),interpolation=cv2.INTER_AREA))
    y=x/np.percentile(x[h//30:h//8,n//8:n//2].reshape(-1,3),60,0).astype(np.float32) if k in PLATES else plain(x); return pad(np.clip(y,0,1.15),left,w,.075)
def cloud(w,h,s,seed):
    r=np.random.default_rng(seed).standard_normal((max(4,round(h/s)),max(4,round(w/s)))).astype(np.float32); return np.clip(cv2.resize(r,(w,h),interpolation=cv2.INTER_CUBIC)/2,-1,1)
def aged(x,left,seed,ghost=None,back=None):
    """x is a factor of paper. Fold on the right for a left page."""
    h,w=x.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); q=(xx+.5)/w; q=1-q if left else q; v=(yy+.5)/h
    if back is not None: x=x*(1-.055*np.clip(1-cv2.GaussianBlur(cv2.resize(back,(w,h))[:,::-1]@LUM,(0,0),1.6*w/800),0,1))[...,None]
    if ghost is not None: x=x*(1-np.clip(1-cv2.GaussianBlur(cv2.resize(ghost,(w,h))[:,::-1]@LUM,(0,0),2.4*w/800),0,1)[...,None]*np.float32([.26,.19,.14]))
    mm=lambda a:a/161.
    d=np.minimum(np.minimum(1-q,v*ASPECT),(1-v)*ASPECT); d=d+mm(5)*cloud(w,h,w/9,seed)+mm(1.5)*cloud(w,h,w/40,seed+1)
    brown=.55*np.exp(-np.maximum(d,0)/mm(4.5))+.30*np.exp(-np.maximum(d,0)/mm(19)); x=x*np.exp(-brown[...,None]*np.float32([.62,.36,.20]))
    # The damp stain in the lower outer corner went through the whole block, a little smaller from leaf to leaf.
    e=np.hypot((1-q)*1.0,(1-v)*ASPECT*.80)+.05*cloud(w,h,w/4,7)+.018*cloud(w,h,w/14,8+seed%3); size=.235; wet=1/(1+np.exp(np.clip((e-size)/.004,-40,40))); rim=np.exp(-((e-size)/.0075)**2); x=x*np.exp(-(wet*.10+rim*.17)[...,None]*np.float32([1.5,.95,.65]))
    # Thumbs: grey dirt where the page is turned.
    x=x*np.exp(-(.13*np.exp(-(((1-q)/.10)**2+((v-.80)/.10)**2))*(1+.7*cloud(w,h,w/30,seed+2)))[...,None]*np.float32([1.1,1.,.95]))
    n=np.random.default_rng(seed+3)     # foxing
    for _ in range(int(n.integers(16,30))):
        a,b,r,s=n.random()*w,n.random()*h,w*n.uniform(.0012,.0055),n.uniform(.10,.42); x0,x1,y0,y1=(int(max(0,a-5*r)),int(min(w,a+5*r+1)),int(max(0,b-5*r)),int(min(h,b+5*r+1)))
        k=s*np.exp(-((xx[y0:y1,x0:x1]-a)**2+(yy[y0:y1,x0:x1]-b)**2)/(2*r*r))*(1+.5*cloud(w,h,6,seed+4)[y0:y1,x0:x1]); x[y0:y1,x0:x1]*=np.exp(-k[...,None]*np.float32([1.5,.85,.35]))
    x=x*(1+.030*cloud(w,h,w/6,seed+5)+.018*cloud(w,h,w/60,seed+6))[...,None]
    fold=1-.70*np.exp(-q*161/6.5)-.30*np.exp(-q*161/32); return np.clip(x*PAPER*fold[...,None]**np.float32([1.12,1.,.93]),0,.90)
if __name__=='__main__':
    import sys; only=sys.argv[1:]      # names to make, for example: plate r07. Nothing means all.
    # Right side of a leaf, then its back. L lies on the left before the first leaf turns.
    order=[(55,44),(48,49),(51,52),(56,45),(47,40),(44,41),(39,31),('163993',53),(52,45),(32,37),(40,36)]
    get=lambda k,w,left: sheet(k,w) if isinstance(k,str) else volume(k,w,left)
    def save(name,x): cv2.imwrite(O+name+'.jpg',srgb(x),[1,93])
    if not only or 'left' in only: save('left',aged(volume(57,760,True),True,900,back=volume(56,760,False)))
    for i,(a,b) in enumerate(order):
        if only and not {f'r{i:02d}',f'v{i:02d}'}&set(only): continue
        w=1180 if i==len(order)-1 else 760; F,K=get(a,w,False),get(b,w,True); F=fresh(F) if isinstance(a,str) or a in PLATES else F; K=fresh(K) if b in PLATES else K; after=get(order[i+1][0],w,False) if i+1<len(order) else get('163992',w,False)
        save(f'r{i:02d}',aged(F.copy(),False,40+i*11,back=K)); save(f'v{i:02d}',aged(K.copy(),True,41+i*11,ghost=after,back=F))
    if not only or 'plate' in only: save('plate',aged(fresh(sheet('163992',1180)),False,977,back=1-(1-volume(37,1180,True))*.6))
    if not only: t=[cv2.resize(cv2.imread(O+n+'.jpg'),(420,603),interpolation=cv2.INTER_AREA) for n in ('v10','plate','r04','v06','r09','v09')]; cv2.imwrite('work/hero/p2.jpg',np.hstack(t),[1,90])
