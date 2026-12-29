"""The binding of the floating book: dark red-brown calf. python -B prep/hero/binding.py assets_hero
Leather grain: Poly Haven brown_leather (assets/leather, CC0). Broad tone, scars and cracks: Gospel Book with Commentaries, Cleveland 1942.152 (CC0).
Inside of the board: Gotha Missal, Cleveland 1962.287 (CC0). Letters of the label: Curtis's Botanical Magazine 1806, page image 36 (public domain).
Every map is laid out in millimetres. cover and back: 165 x 238, spine: about 52 x 238."""
import cv2,numpy as np,sys
cv2.setNumThreads(1); O=sys.argv[1].rstrip('/')+'/'; S='downloads/hero/binding/'; PX=7; BW,BH=165,238; w,h=BW*PX,BH*PX; LUM=np.float32([.0722,.7152,.2126])
lin=lambda b:(np.where(b/255.<=.04045,b/255./12.92,((b/255.+.055)/1.055)**2.4)).astype(np.float32)
def srgb(x): x=np.clip(x,0,1); return np.rint(255*np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)).astype(np.uint8)
def B(x,s):
    k=max(1,int(s/4)); y=cv2.resize(x,None,fx=1/k,fy=1/k,interpolation=cv2.INTER_AREA) if k>1 else x
    return cv2.resize(cv2.GaussianBlur(y,(0,0),s/k,borderType=cv2.BORDER_REPLICATE),(x.shape[1],x.shape[0]),interpolation=cv2.INTER_LINEAR)
def noise(H,W,s,seed):
    r=np.random.default_rng(seed).standard_normal((max(4,round(H/s)+3),max(4,round(W/s)+3))).astype(np.float32); return np.clip(cv2.resize(r,(W,H),interpolation=cv2.INTER_CUBIC),-2.5,2.5)
def rough_noise(H,W,seed,top=60): return sum(noise(H,W,top/2**k,seed+k)*.62**k for k in range(6))/1.5
def step(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def warp(name,quad,W,H): a=cv2.imread(S+name); return lin(cv2.warpPerspective(a,cv2.getPerspectiveTransform(np.float32(quad),np.float32([(0,0),(W,0),(W,H),(0,H)])),(W,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE))
u8=lambda x:np.rint(np.clip(x,0,1)*255).astype(np.uint8)
# --- grain from the photographed hide, laid so that one pore is about half a millimetre
hide=cv2.imread('assets/leather/diff.jpg',cv2.IMREAD_REDUCED_COLOR_2); hide=np.log(np.maximum(lin(hide)@LUM,.002)); hide=hide-B(hide,40); gloss=cv2.imread('assets/leather/rough.jpg',cv2.IMREAD_REDUCED_GRAYSCALE_2).astype(np.float32)/255; gloss=gloss-B(gloss,60)
def tile(a,W,H,x0=0,y0=0): return np.take(np.take(a,(np.arange(H)+y0)%a.shape[0],0),(np.arange(W)+x0)%a.shape[1],1)
# --- colour: a ramp from sooty oxblood to rubbed red, BGR linear. t=0 is the quiet middle of the leather.
RAMP=np.float32([(.0030,.0036,.016),(.0055,.0068,.046),(.0115,.0160,.112),(.0170,.0275,.178),(.0360,.0720,.250)]); AT=np.float32([-1.3,-.6,0,.7,1.5])
def dye(t): return np.dstack([np.interp(t,AT,RAMP[:,k]) for k in range(3)]).astype(np.float32)*.90
SUEDE=np.float32([.068,.135,.300]); CORE=np.float32([.140,.225,.330]); GOLD=np.float32([.130,.330,.500])
def board(photo,quad,hinge_left,seed,x0):
    l=np.log(np.maximum(warp(photo,quad,w,h)@LUM,.0015)); X,Y=np.meshgrid((np.arange(w)+.5)/PX,(np.arange(h)+.5)/PX)
    if not hinge_left: X=BW-X
    # Broad, slow changes stay, the mottling is held down to a tenth, and only sharp marks of the real cover come through.
    broad=np.clip(B(l,130)-B(l,420),-.5,.5); mid=np.clip(B(l,14)-B(l,130),-.6,.6); fine=l-B(l,14); marks=np.clip(fine-.16,0,.7); lines=np.clip(-fine-.18,0,.6)
    d=np.minimum(np.minimum(BW-X,Y),BH-Y); corner=np.minimum(np.hypot(BW-X,Y),np.hypot(BW-X,BH-Y)); n=rough_noise(h,w,seed); n2=rough_noise(h,w,seed+20,22)
    t=.85*broad+.24*mid+.30*tile(hide,w,h,x0,300)+.10*n-.25*lines
    t=t-.42*np.exp(-np.maximum(d-2,0)/9.)-.34*np.exp(-np.maximum(d,0)/34.)                # hands have darkened the borders
    # Wear: along the three edges, broad at the corners, and in scattered scuffs near them, hardly any in the middle.
    wear=step(.75+.75*n2+.45*n-d*.80,-.15,.65); wear=np.maximum(wear,step(8.4+2.8*n+1.6*n2-corner,-.4,1.8)); near=np.exp(-d/16.); wear=np.maximum(wear,np.clip(marks*(.35+2.6*near),0,.75))
    core=step(4.4+1.4*n2-corner,-.2,.9)
    # The joint: dirt in the groove, rubbed ridges left and right of it, and fine cracks along it.
    groove=np.exp(-((X-4.4)/2.4)**2); ridge=np.exp(-((X-9.6)/1.3)**2)+.9*np.exp(-(X/.9)**2); streak=np.clip(.55+.8*cv2.resize(noise(h//10,w,2,seed+40),(w,h),interpolation=cv2.INTER_CUBIC)*.5+.6*n2,0,1.3)
    t=t-1.05*groove; wear=np.maximum(wear,np.clip(ridge*streak*.80,0,.85)); crack=np.clip(np.abs(noise(h//24+4,w,3,seed+50)),0,1); crack=cv2.resize(crack.astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); crack=(crack<.10)*np.exp(-((X-3)/3.5)**2); t=t-.8*crack
    # Use has gone over the tooling: a darkened patch where thumbs hold the board, an old damp stain with a soft rim, and darker clouds. All cross the panel's edge.
    big=noise(h,w,300,seed+70)*.6+noise(h,w,130,seed+71)*.4+.10*n2; thumb=np.exp(-(((BW-X)/44.)**2+((Y-138)/46.)**2)*(1+.35*big)); e=np.hypot((X-62)/1.15,Y-196)-34-7*big-1.5*n2; stain=step(-e,-1.5,2.5); rim=np.exp(-(e/1.6)**2)
    e2=np.hypot(X-108,(Y-42)/1.3)-19-6*big-1.2*n2; stain2=step(-e2,-3,4); t=t-.42*thumb-.20*stain-.20*rim-.24*stain2-.30*step(big,.25,1.3)+.16*step(-big,.3,1.3)
    # Tooling: a double gold fillet near the edges and a blind panel inside it.
    def frame(inset,left): return np.maximum(np.maximum(left-X,X-(BW-inset)),np.maximum(inset-Y,Y-(BH-inset)))      # 0 on the line, negative inside
    line=lambda f,wide:np.clip((wide/2-np.abs(f))*PX/1.2+.5,0,1); wob=.10*noise(h,w,90,seed+60); g=np.maximum(line(frame(7.6,16.4)+wob,2.0),line(frame(10.7,19.5)+wob,.85)); lost=np.clip(.86+.45*n+.30*n2,.2,1.); gold=g*lost*(1-np.clip(wear*1.5,0,1))
    b=np.maximum(np.maximum(line(frame(30.,37.)+wob,.75),line(frame(31.7,38.7)+wob,.45)),line(frame(35.,42.)+wob,.75)); band=step(-frame(30.,37.),0,.4)*(1-step(-frame(35.,42.),0,.4)); zone=step(-frame(12.,20.8),0,.6)*(1-step(-frame(30.,37.),0,.4)); centre=step(-frame(35.,42.),0,.6); t=t-.75*b-.34*band-.20*zone-.13*centre-.30*g
    c=dye(t); c=c*(1-wear[...,None])+wear[...,None]*(SUEDE*(1-core[...,None])+CORE*core[...,None])*np.exp(.35*tile(hide,w,h,x0,300)+.18*n2)[...,None]
    c=c*(1-.70*gold[...,None])+.70*gold[...,None]*GOLD
    rough=.33+.30*tile(gloss,w,h,x0,300)+.045*n+.05*np.clip(mid,-.4,.4)+.40*wear+.12*groove-.05*b; height=.60+.16*tile(hide,w,h,x0,300)-.10*wear-.10*lines+.05*marks-.22*g-.30*b-.25*crack+.035*n
    quiet=(d>12)&(X>20); print(photo,'middle, linear BGR',c[quiet].mean(0).round(3),'brightness',round(float((c[quiet]@LUM).mean()),3),'spread',round(float(np.std(np.log(B(c@LUM,10)[quiet]))),3),'worn share',round(float((wear>.5).mean()),3)); return c,np.dstack((gold,np.clip(rough,.22,.95),np.clip(height,0,1)))
for name,file,q,left,seed,x0 in (('cover','121708_1.jpg',[(650,262),(2590,285),(2604,3095),(650,3150)],True,11,0),('back','121708_2.jpg',[(212,292),(2135,285),(2135,3140),(192,3075)],False,31,900)):
    c,m=board(file,q,left,seed,x0); cv2.imwrite(O+name+'.jpg',srgb(c),[1,94]); cv2.imwrite(O+name+'_d.png',u8(m))
# --- letters of the label, cut out of the printed heading "Symphytum Asperrimum. Prickly Comfrey." of page image 36, cut out by prep/hero/glyphs.py into work/hero/glyphs.npz
CORDS=(.081,.044,.007,-.031,-.070)      # the same heights as in hero.py, metres above the middle
def title(W,H,words):
    """Gold lettering as a mask."""
    m=np.zeros((H,W),np.float32); d=np.load('work/hero/glyphs.npz')
    for text,cy,size in words:
        g=[None if c==' ' else d[c] for c in text]; g=[np.zeros((10,round(size*.45)),np.float32) if x is None else cv2.resize(x,(max(1,round(x.shape[1]*size/x.shape[0])),size),interpolation=cv2.INTER_AREA) for x in g]; gap=max(1,round(size*.16)); wide=sum(x.shape[1] for x in g)+gap*(len(g)-1); x=(W-wide)//2; y=round(cy*H-size/2)
        for q in g:
            if q.shape[0]==size: m[y:y+size,x:x+q.shape[1]]=np.maximum(m[y:y+size,x:x+q.shape[1]],q)
            x+=q.shape[1]+gap
    return m
def spine():
    W,H=364,h; l=np.log(np.maximum(warp('121708_2.jpg',[(700,300),(1240,300),(1240,3110),(700,3110)],W,H)@LUM,.0015)); u=(np.arange(W)+.5)/W; z=(.5-(np.arange(H)+.5)/H)*BH; U,Z=np.meshgrid(u,z); a=np.abs(2*U-1); n=rough_noise(H,W,71,40); n2=rough_noise(H,W,91,14)
    raw=warp('121708_6.jpg',[(330,1235),(2980,1240),(3040,2185),(305,2185)],H,W)@LUM; raw=cv2.rotate(raw,cv2.ROTATE_90_CLOCKWISE); crack=np.clip(np.log(np.maximum(raw,.002)/np.maximum(B(raw,9),.002)),-.9,.3); crack[(Z>22)&(Z<112)]*=.45        # the label of the real spine sat here
    t=.10*np.clip(B(l,14)-B(l,90),-.6,.6)+.30*tile(hide,W,H,1500,300)+.10*n+.55*np.minimum(crack,0); wear=np.zeros((H,W),np.float32); gold=wear.copy(); press=wear.copy()
    for k,q in enumerate(CORDS):
        s=Z-q*1000+.25*noise(H,W,60,100+k); top=np.exp(-(s/1.7)**2)*np.exp(-(a/.86)**8); wear=np.maximum(wear,np.clip(top*(.52+.40*n2+.30*n),0,.92)); t=t-.85*(np.exp(-((np.abs(s)-3.7)/1.0)**2)); g=np.clip((.75-np.abs(np.abs(s)-5.8))*PX/1.2+.5,0,1); gold=np.maximum(gold,g*np.clip(.72+.55*n+.35*n2,.1,1)); press=np.maximum(press,g)
    for e in (118.9-np.abs(Z),): wear=np.maximum(wear,step(2.2+1.3*n2+.8*n-e,-.2,1.2)); t=t-.35*np.exp(-np.maximum(e-3,0)/6.); g=np.clip((.5-np.abs(e-7.))*PX/1.2+.5,0,1); gold=np.maximum(gold,g*np.clip(.7+.5*n,.1,1))
    wear=np.maximum(wear,np.clip(np.exp(-((1-a)/.05)**2)*(.30+.22*n2+.18*n),0,.5)); t=t-.35*step(a,.72,1.)
    # A black label with worn gold rules in the second field from the top.
    y0,y1=CORDS[1]*1000+7.4,CORDS[0]*1000-7.4; edge=np.minimum(np.minimum(Z-y0,y1-Z),(.74-a)*26)+.12*n2; lab=np.clip(edge*PX/1.5,0,1); c=dye(t); chip=step(.9+.8*n2-edge,0,.5)*lab; black=np.float32([.0125,.0150,.0170])*np.exp(.5*tile(hide,W,H,700,900)+.25*n)[...,None]; c=c*(1-lab[...,None])+lab[...,None]*(black*(1-.7*chip[...,None])+.7*chip[...,None]*SUEDE*.6); wear=wear*(1-lab)
    r=np.maximum(np.clip((.42-np.abs(edge-1.5))*PX/1.2+.5,0,1),np.clip((.25-np.abs(edge-2.7))*PX/1.2+.5,0,1))*(np.abs(np.minimum(Z-y0,y1-Z)-edge)<.6); rows=(Z<y1)&(Z>y0); i=np.where(rows.any(1))[0]; mask=np.zeros((H,W),np.float32); mask[i[0]:i[-1]+1]=title(W,len(i),(('FLORA',.40,40),('TOM I',.70,23))); g=np.maximum(r,mask)*lab*np.clip(.86+.40*n+.25*n2,.25,1); gold=np.maximum(gold*(1-lab),g); press=np.maximum(press,g)
    c=c*(1-wear[...,None])+wear[...,None]*SUEDE*np.exp(.3*tile(hide,W,H,1500,300)+.2*n2)[...,None]; c=c*(1-.78*gold[...,None])+.78*gold[...,None]*GOLD
    rough=.36+.28*tile(gloss,W,H,1500,300)+.05*n+.36*wear-.05*lab; height=.55+.14*tile(hide,W,H,1500,300)+.25*crack-.10*wear-.18*press+.10*lab
    print('spine brightness',round(float((c@LUM).mean()),3)); cv2.imwrite(O+'spine.jpg',srgb(c),[1,94]); cv2.imwrite(O+'spine_d.png',u8(np.dstack((gold,np.clip(rough,.22,.95),np.clip(height,0,1)))))
def inside():
    """Red-brown turn-ins, then a sheet of paper pasted over them with a calm, slightly wavy edge."""
    z=warp('138023_2.jpg',[(1770,130),(3200,130),(3200,2200),(1770,2200)],w,h); holes=cv2.morphologyEx(srgb(z),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17))); z=lin(holes)*.6+z*.4; l=z@LUM; f=np.clip(l/B(l,45),.7,1.2)**.45
    X,Y=np.meshgrid((np.arange(w)+.5)/PX,(np.arange(h)+.5)/PX); d=np.minimum(np.minimum(X-11.,Y-12.),BH-11.5-Y)+.55*noise(h,w,150,5)+.22*noise(h,w,40,6); paper=np.clip(d*PX/1.6,0,1); e=np.maximum(d,0); stain=np.exp(-e/7.); PAPER=np.float32([.400,.560,.660])
    sheet=(f*(1+.05*noise(h,w,160,8)))[...,None]*PAPER*(1-stain[...,None]*np.float32([.55,.36,.25]))*(1-.18*np.exp(-e/22.))[...,None]; leather=dye(.35*tile(hide,w,h,200,100)+.12*rough_noise(h,w,9)-.35)*(1-.45*np.exp(-np.abs(d)/.8))[...,None]
    cv2.imwrite(O+'paste.jpg',srgb(paper[...,None]*sheet+(1-paper[...,None])*leather),[1,93])
def edges():
    """Page edges, cut from the photographed text block. Clearly lighter than the leather, with single dark lines between the gatherings."""
    f=warp('121708_5.jpg',[(365,860),(3060,890),(2995,2085),(260,2095)],1600,440); g=warp('121708_4.jpg',[(625,960),(2595,1185),(2595,2090),(535,2090)],1600,480)
    for name,q,mean in (('fore',f,(.265,.440,.600)),('head',g[:,::-1],(.200,.335,.455)),('tail',g,(.265,.440,.600))):
        l=q@LUM; r=np.clip(np.log(np.maximum(l,.003)/np.maximum(B(l,70),.003)),-.9,.35); r=np.where(r<0,r*.62,r*.40); k=noise(*l.shape,130,3)*.05+r; H,W=l.shape; y=(np.arange(H)+.5)[:,None]/H; G=np.random.default_rng(len(name)); sag=.010*cv2.resize(noise(3,W,260,9),(W,1),interpolation=cv2.INTER_CUBIC); at=np.cumsum(G.uniform(.7,1.3,15)); at=at/at[-1]*.94+.03      # fourteen sewn gatherings
        for a0,a1 in zip(at[:-1],at[1:]): k=k+G.uniform(-.10,.07)*((y+sag>=a0)&(y+sag<a1)); k=k-G.uniform(.30,.75)*np.exp(-((y+sag-a0)/.0050)**2)
        c=np.exp(k)[...,None]*np.float32(mean)*np.exp(np.minimum(r,0)[...,None]*np.float32([.55,.25,0]))
        for _ in range(3): c=c*(np.float32(mean)/np.clip(c,0,1).reshape(-1,3).mean(0))
        shade=np.minimum(y,1-y)-.03; c=c*(1-.72*np.exp(-np.maximum(shade,0)/.035))[...,None]      # the boards stand over the paper and shade it
        cv2.imwrite(O+name+'.jpg',srgb(c),[1,93])
if __name__=='__main__':
    spine(); inside(); edges()
    r=lambda n,W,H:cv2.resize(cv2.imread(O+n),(W,H),interpolation=cv2.INTER_AREA); a=np.hstack([r('cover.jpg',485,700),r('back.jpg',485,700),r('spine.jpg',153,700),r('paste.jpg',485,700)])
    cv2.imwrite('work/hero/r2_tex.jpg',np.vstack([a]+[r(n,a.shape[1],70) for n in ('fore.jpg','head.jpg')]),[1,90])
