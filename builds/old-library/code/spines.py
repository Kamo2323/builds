"""Turns one photo of a spine into the skin of one book.
python -B spines.py make [ID ...]     flat colour without the photo's light, relief, roughness, gilding, a piece of the same leather
python -B spines.py sheet OUT.jpg ID ...   the flattened spines beside each other, with a ruler for reading the raised bands
spines.json holds what was read off each photo: four corners in thousandths, how far the ends bow, the height in mm,
the kind of cover and the raised bands in thousandths of the flattened spine. Output goes to assets_books/. 8 pixels per mm."""
import json,os,sys,cv2,numpy as np
from pathlib import Path
cv2.setNumThreads(1); FONTS=Path(os.environ.get('FONTS','C:/Windows/Fonts'))     # Palatino Linotype, only for the lettering
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'assets_books'; PX=8
LUM=np.array((.0722,.7152,.2126),np.float32)
# How bright the clean cover is under white light: median reflectance of the kind, and how far a photo may pull it.
KIND={'calf':.115,'dark':.040,'red':.055,'green':.045,'vellum':.42,'tan':.20,'cloth':.10}
def lin(a): a=a.astype(np.float32)/255; return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def srgb(a): a=np.clip(a,0,1); return np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
def step(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def blur(a,s): return cv2.GaussianBlur(a,(0,0),s)
def photo(i):
    if '_' in i:      # Wellcome Collection: photographed lying down, on black
        im=cv2.imread(str(next((ROOT/'downloads/wellcome').glob(f'{i}_*.jpg')))); return cv2.rotate(im,cv2.ROTATE_90_CLOCKWISE) if im.shape[1]>im.shape[0] else im
    return cv2.imread(str(next(p for d in ('downloads/commons','work/spines') for p in (ROOT/d).glob(f'{i}.*'))))
def seed(i): import zlib; return zlib.crc32(i.encode())
def flatten(im,r,pad=0.):
    """Straighten the spine. pad adds some of the surroundings on every side."""
    h,w=im.shape[:2]; q=np.array(r['q'],np.float32)*(w/1000,h/1000)
    if r.get('turn'): im=cv2.rotate(im,cv2.ROTATE_90_CLOCKWISE); h,w=im.shape[:2]; q=np.array(r['q'],np.float32)*(w/1000,h/1000)
    side=(np.linalg.norm(q[0]-q[1])+np.linalg.norm(q[3]-q[2]))/2; tall=(np.linalg.norm(q[0]-q[3])+np.linalg.norm(q[1]-q[2]))/2
    H=int(r['mm']*PX); W=int(round(H*side/tall*r.get('wide',1.)))
    M=cv2.getPerspectiveTransform(np.array(((0,0),(1,0),(1,1),(0,1)),np.float32),q.astype(np.float32))
    u,v=np.meshgrid(np.linspace(-pad,1+pad,int(W*(1+2*pad))),np.linspace(-pad*.15,1+pad*.15,int(H*(1+.3*pad))))
    p=np.stack((u,v,np.ones_like(u)),-1)@M.T; x,y=p[...,0]/p[...,2],p[...,1]/p[...,2]
    a,b=r.get('bow',(0,0)); y=y+(a*(1-v)+b*v)/1000*h*np.clip(1-(2*u-1)**2,0,1)
    k=max(1.,tall/H); src=blur(im,.45*k) if k>1.3 else im
    return cv2.remap(src,x.astype(np.float32),y.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def fill(rgb,ok,s):
    """Colour of the good pixels around each point."""
    w=blur(ok.astype(np.float32),s)[...,None]; return blur(rgb*ok[...,None],s)/np.maximum(w,1e-4)
def quilt(src,rng,size,patch=72,lap=20):
    """A bigger piece of the same leather, sewn from small pieces along the least visible seams."""
    H,W=size; h,w=src.shape[:2]; patch=min(patch,h-1,w-1); lap=min(lap,patch//3); st=patch-lap
    out=np.zeros((H+patch,W+patch,src.shape[2]),np.float32)
    for y in range(0,H,st):
        for x in range(0,W,st):
            best=None
            for _ in range(24):
                a,b=rng.integers(0,h-patch+1),rng.integers(0,w-patch+1); p=src[a:a+patch,b:b+patch]; e=0.
                if x: e+=((out[y:y+patch,x:x+lap]-p[:,:lap])**2).mean()
                if y: e+=((out[y:y+lap,x:x+patch]-p[:lap])**2).mean()
                if best is None or e<best[0]: best=(e,p)
            p=best[1]; m=np.ones((patch,patch),np.float32)
            def seam(d):
                c=d.copy()
                for i in range(1,len(c)):
                    l=np.r_[9e9,c[i-1,:-1]]; r=np.r_[c[i-1,1:],9e9]; c[i]+=np.minimum(np.minimum(l,c[i-1]),r)
                j=int(c[-1].argmin()); path=[j]
                for i in range(len(c)-2,-1,-1):
                    a=max(0,j-1); j=a+int(c[i,a:j+2].argmin()); path.append(j)
                return path[::-1]
            if x:
                for i,j in enumerate(seam(((out[y:y+patch,x:x+lap]-p[:,:lap])**2).sum(-1))): m[i,:j]=0
            if y:
                for i,j in enumerate(seam(((out[y:y+lap,x:x+patch]-p[:lap])**2).sum(-1).T)): m[:j,i]=0
            m=blur(m,1.2)[...,None]; out[y:y+patch,x:x+patch]=out[y:y+patch,x:x+patch]*(1-m)+p*m
    return out[:H,:W]
def trace(Y,row,reach):
    """Follow one dark crease across the spine, near the row where it was read."""
    h,w=Y.shape; a,b=max(0,row-reach),min(h,row+reach+1); c=Y[a:b].T+.004*np.abs(np.arange(a,b)-row)[None]/max(1,reach)*8
    c=c.astype(np.float64); back=np.zeros(c.shape,int)
    for i in range(1,w):
        o=np.stack([np.r_[[9e9]*max(0,k),c[i-1][:len(c[i])-k if k>0 else None]] if k>=0 else np.r_[c[i-1][-k:],[9e9]*-k] for k in (-1,0,1)]); o[[0,2]]+=.03
        back[i]=np.array((1,0,-1))[o.argmin(0)]*1; c[i]+=o.min(0)
    j=int(c[-1].argmin()); path=[j]
    for i in range(w-1,0,-1): j=int(np.clip(j+(back[i][j]),0,c.shape[1]-1)); path.append(j)
    p=np.array(path[::-1],np.float32)+a
    # A cord is stiff. Keep a gentle curve through the trace and only a trace of its wobble.
    x=np.linspace(-1,1,w); ok=np.ones(w,bool)
    for _ in range(4): c2=np.polyfit(x[ok],p[ok],2); e=np.abs(np.polyval(c2,x)-p); ok=e<=max(1.5,np.percentile(e,65))
    fit=np.polyval(c2,x); return (fit+.35*np.clip(cv2.GaussianBlur((p-fit).astype(np.float32)[None],(0,0),PX*1.5)[0],-.5*PX,.5*PX)).astype(np.float32)
LEATHER=dict(red=(22,28,92),black=(22,24,30),green=(32,46,30),brown=(28,44,74))   # stored blue, green, red
def label(im,r,rng):
    """A gilt title on a thin leather label, pasted on the photographed spine. Gold is missing where the leather below it is rubbed or cracked."""
    from PIL import Image,ImageDraw,ImageFont
    y0,y1,colour,*lines=r['label']; H,W=im.shape[:2]; a,b=int(y0*H/1000),int(y1*H/1000); h=b-a; q=4; ink=Image.new('L',(W*q,h*q),0); d=ImageDraw.Draw(ink); n=len(lines)
    for y in (.045,.085,.915,.955): d.line((0,y*h*q,W*q,y*h*q),fill=255,width=int(.30*PX*q))
    for j,t in enumerate(lines):
        size=int(min(.66*.80*h/n,(7.4 if W>34*PX else 4.6)*PX)*q); 
        while size>8 and d.textlength(t,font=(F:=ImageFont.truetype(str(FONTS/'pala.ttf'),size)))>W*q*.80: size-=2
        x=W*q/2-d.textlength(t,font=F)/2+rng.uniform(-.6,.6)*PX*q; y=(.12+.76*(j+.5)/n)*h*q
        for ch in t:       # every letter was pressed by hand, so none sits quite straight
            d.text((x,y+rng.uniform(-.10,.10)*PX*q),ch,font=F,fill=int(rng.uniform(215,255)),anchor='lm'); x+=d.textlength(ch,font=F)*rng.uniform(1.,1.05)
    ink=blur(np.asarray(ink.resize((W,h),Image.Resampling.BOX),np.float32)/255,1.25); part=im[a:b].astype(np.float32); Y=part@LUM; fine=(np.log(blur(Y,.8)+4)-np.log(blur(Y,2.6*PX)+4))*r.get('show',.35); lone=blur(rng.standard_normal((h,W)).astype(np.float32),.9*PX); lone/=lone.std(); big=blur(rng.standard_normal((h,W)).astype(np.float32),3.2*PX); big/=big.std()
    keep=.16+.62*step(lone*.5+big*.75+fine*2.2,-.95,.55); u=np.abs(np.linspace(-1,1,W))[None]; keep*=1-step(u,.80,1.)*.75; ink*=keep
    skin=np.array(LEATHER[colour],np.float32)*np.exp(np.clip(fine,-.8,.8)*.85+.10*big)[...,None]*(blur(Y,3*PX)/np.median(Y))[...,None]**.6
    edge=np.minimum(np.arange(h),np.arange(h)[::-1])[:,None]/PX+.45*lone+.5*big; on=step(edge,.05,.35)*(1-step(lone+.6*big,2.0,2.5)); out=part*(1-on[...,None])+skin*on[...,None]
    im=im.copy(); im[a:b]=np.clip(out*(1-ink[...,None])+np.array((70,150,196),np.float32)*(.75+.35*step(lone,-1,1))[...,None]*ink[...,None],0,255); return im
def marked(im,r):
    """Shelf labels. stuck: four corners in thousandths of a label that is already in the photo. tag: seed of a new one from shelfmarks.py. Returns the picture and where paper lies."""
    H,W=im.shape[:2]; on=np.zeros((H,W),np.float32)
    if 'stuck' in r: cv2.fillPoly(on,[(np.array(r['stuck'],np.float32)*(W/1000,H/1000)).round().astype(np.int32)],1.); on=blur(on,1.)
    if r.get('tag') is not None:
        import shelfmarks; rng=np.random.default_rng(r['tag']); t,a=shelfmarks.make(r['tag']); c=cv2.getRotationMatrix2D((t.shape[1]/2,t.shape[0]/2),rng.normal(0,1.8),1); c[:,2]+=8; z=(t.shape[1]+16,t.shape[0]+16)
        t,a=cv2.warpAffine(t,c,z,flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),np.clip(cv2.warpAffine(a,c,z),0,1); y=H-int(r.get('foot',rng.uniform(3,9) if rng.random()<.68 else rng.uniform(12,.22*H/PX))*PX)-z[1]+8; x=(W-z[0])//2+int(rng.normal(0,.8)*PX); u0,u1=max(0,-x),min(z[0],W-x); y=max(0,y); v1=min(z[1],H-y)
        t,a=t[:v1,u0:u1].astype(np.float32),a[:v1,u0:u1]; part=im[y:y+v1,x+u0:x+u1].astype(np.float32); L=blur(im.astype(np.float32)@LUM,3*PX); fall=np.median(L[y:y+v1],0); fall=blur((fall/np.median(fall[W//4:-(W//4)]))[None].astype(np.float32),PX)[0][x+u0:x+u1]; t=t*np.clip(fall,.3,1.15)[None,:,None]**.85
        im=im.copy(); im[y:y+v1,x+u0:x+u1]=np.clip(part*(1-a[...,None])+t*a[...,None],0,255); on[y:y+v1,x+u0:x+u1]=np.maximum(on[y:y+v1,x+u0:x+u1],a)
    return im,on
def changed(im,r):
    """A second book from the same photo. erase: [x0,y0,x1,y1,dy] covers a label with leather from dy further down the same spine. flip: x mirrors, y turns it over."""
    H,W=im.shape[:2]
    for x0,y0,x1,y1,dy in r.get('erase',()):
        a,b,c,d=max(3,int(x0*W/1000)),max(3,int(y0*H/1000)),min(W-3,int(x1*W/1000)),min(H-3,int(y1*H/1000)); k=int(dy*H/1000); e0,e1=(0 if x0<=30 else a),(W if x1>=970 else c)
        im[b:d,e0:e1]=im[b+k:d+k,e0:e1].copy(); src=im[b+k:d+k,a:c].copy()
        im=cv2.seamlessClone(src,im,np.full(src.shape[:2],255,np.uint8),((a+c)//2,(b+d)//2),cv2.NORMAL_CLONE)
    f=r.get('flip',''); im=im[:,::-1] if 'x' in f else im; im=im[::-1] if 'y' in f else im; im=np.ascontiguousarray(im)
    return label(im,r,np.random.default_rng(seed(str(r['label'])))) if 'label' in r else im
def make(i,r,copy=''):
    """copy: a second skin of the same book with another shelf label, for books that stand on the shelves more than once."""
    if copy: r={**{k:v for k,v in r.items() if k!='stuck'},**({'tag':r.get('tag',seed(i)%90000)+int(copy)*7} if seed('second '+i)%5<2 else {'tag':None}),'erase':r.get('was',r.get('erase',()))}
    im,paper=marked(changed(flatten(photo(i if r.get('cut') else r.get('of',i)),r),r),r); H,W=im.shape[:2]; rgb=lin(im)+1e-4; bare=rgb.copy(); leaf=paper>.5
    if r['kind'] in ('calf','dark','tan','red') and r.get('veil',1.):
        # A window mirrored in the polish adds the same bluish light to all colours. Brown leather has a steady
        # ratio of blue to red, so every bit of blue above that ratio is mirror light and goes away.
        ratio=blur(rgb[...,0],.8)/blur(rgb[...,2],.8); k=float(np.percentile(ratio,25))*1.12
        veil=blur(np.clip((rgb[...,0]-k*rgb[...,2])/(1.12-k*.92),0,None),1.)
        less=np.maximum(rgb-np.minimum(veil,.6*rgb.min(-1))[...,None]*np.array((1.12,1.,.92),np.float32),1e-4)
        own=np.median(rgb[ratio<=k],axis=0); own=own/own[2]
        rgb=rgb+(less+(less[...,2:]*.86*own-less)*step(ratio,k*1.05,k*1.6)[...,None]-rgb)*r.get('veil',1.)
    Y=rgb@LUM; l=np.log(Y); rng=np.random.default_rng(seed(i))
    hsv=cv2.cvtColor((srgb(rgb)*255).round().astype(np.uint8),cv2.COLOR_BGR2HSV).astype(np.float32); sat=hsv[...,1]/255; hue=hsv[...,0]*2
    near=np.log(cv2.medianBlur(np.clip(srgb(Y)*255,0,255).astype(np.uint8),61).astype(np.float32)/255+.004)*2.2
    # Gold: yellow and clearly brighter than the leather around it.
    gold=step(l-near,.35,.85)*step(hue,26,34)*(1-step(hue,66,80))*step(sat,*r.get('pale',(.16,.30))) if r['kind'] not in ('vellum',) else np.zeros_like(Y)
    gold=gold*r.get('gold',1.)*(1-paper)
    bands=[(a/1000*H,b/1000*H) for a,b in r.get('bands',[])]
    # The photo's light. First the slow fall across the round back.
    mask=(gold<.2)&~leaf
    for a,b in bands: mask[int(max(0,a-6)):int(b+6)]=False
    col=np.array([np.median(l[:,x][mask[:,x]]) if mask[:,x].any() else np.nan for x in range(W)]); col=np.where(np.isfinite(col),col,np.nanmedian(col))
    col=cv2.GaussianBlur(np.pad(col.astype(np.float32),W//4,mode='edge')[None],(0,0),W*.045)[0][W//4:-(W//4)]; mid=np.median(col[W//4:-(W//4)])
    light=np.clip(col-mid,-1.6,.9)[None]*.88
    # Then the slow change from head to foot, keeping half of it as true colour.
    row=np.median(np.where(gold<.2,l-light,np.nan)[:,W//5:-W//5],axis=1) if False else np.nanmedian(np.where((gold<.2)&~leaf,l-light,np.nan)[:,W//5:-W//5],axis=1)
    row=np.where(np.isfinite(row),row,np.nanmedian(row)).astype(np.float32); slow=cv2.GaussianBlur(np.pad(row,H//3,mode='reflect')[None],(0,0),H*.16)[0][H//3:-(H//3)]
    light=light+((slow-np.median(slow))*.5)[:,None]
    # And the bright and dark side of every raised band.
    for a,b in bands:
        w=b-a; o0,o1=int(max(0,a-1.1*w)),int(min(H,b+1.1*w)); base=np.interp(np.arange(o0,o1),(o0,o1),(np.median(row[max(0,o0-8):o0+8]),np.median(row[max(0,o1-8):o1+8])))
        p=np.stack([np.median((l-light)[o0:o1,x0:x1],axis=1) for x0,x1 in zip(range(0,W-W//6+1,W//6),range(W//6,W+1,W//6))],1).astype(np.float32)
        p=cv2.resize(blur(p,1.),(W,o1-o0),interpolation=cv2.INTER_LINEAR)-base[:,None]
        fade=np.minimum(1,np.minimum(np.arange(o1-o0),np.arange(o1-o0)[::-1])/(.5*w+1))[:,None]
        light[o0:o1]=light[o0:o1]+.72*np.clip(p,-.9,1.4)*fade
    flat=rgb*np.exp(-light)[...,None]; f=l-light; ref=np.median(f[gold<.2])
    # Shine that is left: brighter than its surroundings and paler than the book.
    s0=np.median(sat[gold<.2]); shine=step(blur(f,1.5)-ref,.35,.95)*(1-step(blur(sat,1.5),s0*.55,s0*.9))*(1-gold) if r['kind']!='vellum' else step(blur(f,2)-ref,.35,.8)*.5
    shine=shine*(1-paper); around=fill(flat,(shine<.15)&(gold<.3)&~leaf,5*PX); fine=f-blur(f,.45*PX)
    flat=flat*(1-shine[...,None])+around*np.exp(np.clip(fine,-.6,.35))[...,None]*shine[...,None]
    f=np.log(flat@LUM+1e-4); ref=float(np.median(f[gold<.2]))
    want=KIND[r['kind']]*r.get('light',LEVEL[seed(r.get('of','')+str(r['mm'])+str(r['q'][0]))%len(CALF)] if r['kind']=='calf' and 'tone' not in r else 1.); gain=want/np.exp(ref)*np.clip(np.exp(ref)/want,.5,2.)**.35; flat=flat*gain; flat=toned(flat,gold,r,rng); grey=(flat@LUM)[...,None]; flat=np.clip(grey+(flat-grey)*r.get('chroma',.86),.003,.86)
    if leaf.any():     # The paper keeps its own colour and brightness, whatever happened to the leather.
        p=bare*np.exp(-light*.9)[...,None]; m=np.median(p[leaf],0); own=np.array(r.get('paper',(.235,.335,.415)),np.float32)*np.random.default_rng(seed('paper '+i)).uniform(.80,1.12); cast=r.get('cast',.75); p=p*(own/m)**cast*float((own@LUM)/((m*(own/m)**cast)@LUM)); flat=flat*(1-paper[...,None])+np.clip(p,.003,.72)*paper[...,None]
    # Relief in mm. Cracks and pressed gold lie deep, everything else follows the texture of the photo.
    g1,g2=f-blur(f,.35*PX),blur(f,.3*PX)-blur(f,1.6*PX); crack=cv2.morphologyEx(blur(f,.8),cv2.MORPH_BLACKHAT,np.ones((9,9),np.uint8))
    crack=step(crack,.28,.9)*(1-gold)
    relief=.050*np.tanh(g1*1.6)+.075*np.tanh(g2*1.5)*(1-gold)-.10*crack-.05*gold; relief=relief*(1-.72*paper)+.13*paper
    # Rubbed leather is paler than the book and dull. Untouched leather keeps its polish.
    worn=step(blur(f,1.)-np.median(f),.18,.75)*(1-gold)*(1-.5*shine)
    rough=np.clip({'vellum':.46,'cloth':.74}.get(r['kind'],.36)+.20*worn+.25*crack-.10*shine-.12*gold+.05*np.tanh(g2*2),.2,.92); rough=rough*(1-paper)+.80*paper
    paths=[]
    for a,b in bands:
        Q=blur(l-blur(l,2.5*PX),1.2); paths.append((trace(Q,int(a),int(1.0*PX)),trace(Q,int(b),int(1.0*PX))))
    # A calm piece of the same leather for the boards.
    clean=(1-np.maximum(np.maximum(gold,crack*.5),paper*3)); size=min(int(W*.62),18*PX); best=None
    for _ in range(300):
        y,x=rng.integers(0,H-size),rng.integers(int(W*.14),max(int(W*.14)+1,int(W*.86)-size)); c=clean[y:y+size,x:x+size].mean()-.6*np.std(blur(f,PX)[y:y+size,x:x+size])
        if any(y<b+6 and y+size>a-6 for a,b in bands): c-=.4
        if best is None or c>best[0]: best=(c,y,x)
    if copy:
        save=lambda n,a: cv2.imwrite(str(OUT/n),np.clip(a*255+rng.uniform(-.5,.5,a.shape),0,255).round().astype(np.uint8)); save(f'{i}_c{copy}.png',srgb(flat)); save(f'{i}_d{copy}.png',np.dstack((gold,rough,np.clip(relief/.4+.6,0,1)))); return
    _,y,x=best; bit=np.dstack((flat,relief[...,None]*4+.5,rough[...,None]))[y:y+size,x:x+size].astype(np.float32); bit[...,:3]=np.sqrt(bit[...,:3])
    board=quilt(bit,rng,(640,640),patch=min(72,size-2)); board[...,:3]=board[...,:3]**2
    OUT.mkdir(exist_ok=True); save=lambda n,a: cv2.imwrite(str(OUT/n),np.clip(a*255+rng.uniform(-.5,.5,a.shape),0,255).round().astype(np.uint8),[1,95] if n.endswith('jpg') else [])
    save(f'{i}_c.png',srgb(flat)); save(f'{i}_d.png',np.dstack((gold,rough,np.clip(relief/.4+.6,0,1))))   # stored B gold, G rough, R relief
    save(f'{i}_bc.jpg',srgb(board[...,:3])); save(f'{i}_bd.png',np.dstack((np.zeros((640,640)),board[...,4],np.clip((board[...,3]-.5)/4/.4+.6,0,1))))
    np.savez_compressed(OUT/f'{i}.npz',size=(W/PX,H/PX),bands=np.array([[p/PX for p in q] for q in paths],np.float32) if paths else np.zeros((0,2,W)),
                        relief=cv2.resize(blur(relief,.5*PX).astype(np.float32),(max(8,W*2//PX),H*2//PX),interpolation=cv2.INTER_AREA),tone=np.median(flat[gold<.3],axis=0)[::-1])
    return im,srgb(flat)*255,rough*255,np.clip(relief/.4+.6,0,1)*255,bands,paths
# Colour of real leather in linear light. Each photo is pulled part of the way there with one gain per channel, so stains and wear stay.
TONE=dict(calf=(.200,.112,.060),tan=(.330,.196,.102),dark=(.072,.044,.028),red=(.150,.052,.036),vellum=(.455,.366,.240))
CALF=[(.215,.092,.040),(.105,.060,.036),(.290,.165,.075),(.155,.105,.068),(.165,.060,.034),(.060,.038,.026),(.200,.112,.060)]
LEVEL=[1.05,.62,1.45,.9,.8,.42,1.]
def toned(flat,gold,r,rng):
    t=r.get('tone',CALF[seed(r.get('of','')+str(r['mm'])+str(r['q'][0]))%len(CALF)] if r['kind']=='calf' else TONE.get(r['kind']))
    if t is None: return flat
    t=np.array(t[::-1],np.float32); m=np.median(flat[gold<.3],0); g=(t/(t@LUM))/(m/(m@LUM)); g=g**(rng.uniform(.40,.72) if 'pull' not in r else r['pull']); g*=(m@LUM)/((m*g)@LUM); return flat*g.astype(np.float32)
def table(): return json.loads((ROOT/'spines.json').read_text())
if __name__=='__main__':
    T=table()
    if sys.argv[1]=='make':
        for i in sys.argv[2:] or T:
            r=T[i]; ('tag' in r or 'stuck' in r) and make(i,r,'2'); im,c,ro,re,b,p=make(i,r); print(i,im.shape[1]/PX,'x',im.shape[0]/PX,'mm',len(b),'bands',flush=True)
            for a in p:
                for q in a: 
                    for x in range(0,len(q),3): cv2.circle(im,(x,int(q[x])),1,(0,255,0),-1)
            g=cv2.imread(str(OUT/f'{i}_d.png'))[...,0]; prev=cv2.hconcat([im,c.astype(np.uint8),cv2.cvtColor(g,cv2.COLOR_GRAY2BGR),cv2.cvtColor(ro.astype(np.uint8),cv2.COLOR_GRAY2BGR),cv2.cvtColor(re.astype(np.uint8),cv2.COLOR_GRAY2BGR)]); Path('work/skins').mkdir(exist_ok=True); cv2.imwrite(f'work/skins/{i}.jpg',prev,[1,88])
    if sys.argv[1]=='sheet':
        out=[]
        for i in sys.argv[3:]:
            im=flatten(photo(i),T[i],.06); h=1300; full=int(h/(1+.3*.06)); s=cv2.resize(im,(max(60,int(im.shape[1]*h/im.shape[0])),h),interpolation=cv2.INTER_AREA); c=np.full((h+24,s.shape[1]+46,3),245,np.uint8); c[24:,40:40+s.shape[1]]=s; top=24+int(.06*.15*full)
            for k in range(0,101): y=top+int(full*k/100); cv2.line(c,(40-(14 if k%10==0 else 9 if k%5==0 else 5),y),(40,y),(0,0,0),1); (cv2.putText(c,str(k*10),(0,y+4),0,.38,(0,0,0),1) if k%5==0 else None)
            x0,x1=40+int(s.shape[1]*.06/1.12),40+int(s.shape[1]*1.06/1.12); cv2.rectangle(c,(x0,top),(x1,top+full),(255,255,0),1); cv2.putText(c,i,(2,14),0,.36,(0,120,0),1); out.append(c)
        cv2.imwrite(sys.argv[2],cv2.hconcat(out),[1,88])
