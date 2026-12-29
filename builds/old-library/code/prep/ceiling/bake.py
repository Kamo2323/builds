"""Step 2. Paint the whole ceiling, bay by bay, from the photographed panels.   python bake.py BAY[,BAY] [px per metre]
Every panel gets its own flip, warp, fading and tint. Damp, soot, shakes, nails and mended boards run across the panels.
Row 0 of a picture is the far end of the bay, so v grows with y."""
import sys,cv2,numpy as np
from pathlib import Path
import plan
from cells import srgb,lin,W,H,M
cv2.setNumThreads(1)
CAST=np.float32((1.03,1.0,.80))          # the museum light was violet, the petals are old lead white
SRC=np.load('cells.npz')['cells']          # half precision, one panel at a time becomes float
USE=[i for i in range(15) if i!=7]          # 7 carries a religious monogram
LUM=np.float32([.2126,.7152,.0722])
def field_noise(rng,shape,cell,octaves=4,rough=.55,stretch=(1,1)):
    """Smooth noise about 0, one standard deviation about 1. cell is the size of the largest blob in pixels, stretch is (rows, columns)."""
    h,w=shape; out=np.zeros(shape,np.float32); a=1.
    for k in range(octaves):
        c=cell/2**k; gh,gw=max(2,int(h/c/stretch[0])+3),max(2,int(w/c/stretch[1])+3)
        g=rng.standard_normal((gh,gw)).astype(np.float32); big=cv2.resize(g,(int(gw*c*stretch[1])+1,int(gh*c*stretch[0])+1),interpolation=cv2.INTER_CUBIC)
        y,x=(rng.integers(0,max(1,big.shape[0]-h+1)),rng.integers(0,max(1,big.shape[1]-w+1))); out+=a*big[y:y+h,x:x+w]; a*=rough
        if c<2.5: break
    return out/out.std()
def step(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def ground_mask(c):
    r=np.log(c[...,0]+1e-3)-np.log(c[...,1]+1e-3); l=c@LUM
    return step(r,.30,.55)*(1-step(l,.13,.22))
def cell_picture(rng,i,flip,bay):
    c=SRC[i].astype(np.float32)*CAST; hh,ww=c.shape[:2]
    # No two flowers alike: a slow warp of up to 9 mm moves every line of the drawing.
    dx=field_noise(rng,(hh,ww),260,2)*3.4; dy=field_noise(rng,(hh,ww),260,2)*3.0
    yy,xx=np.mgrid[0:hh,0:ww].astype(np.float32); edge=np.clip(np.minimum(np.minimum(xx-M,M+W-xx),np.minimum(yy-M,M+H-yy))/90,0,1)
    c=cv2.remap(c,xx+dx*edge,yy+dy*edge,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    if flip&1: c=c[:,::-1]
    if flip&2: c=c[::-1]
    g=ground_mask(c)[...,None]; l=(c@LUM)[...,None]
    # Several painters, several winters: ground from brick red to umber and grey green.
    warm=[(1.,1.,1.),(.93,1.02,1.0),(.84,1.03,1.02),(1.05,.97,.92),(.90,1.04,1.10),(1.02,1.0,.9),(.80,1.02,1.08),(1.,1.02,1.),(.93,1.,.95)][bay]
    t=np.float32(warm)*(1+.05*rng.standard_normal(3).astype(np.float32)); c=c*(1-g+g*t)
    sat=np.clip(rng.normal(1.0,.09),.75,1.15); c=l+(c-l)*sat
    # Paint thins out in patches and shows the grey brown board through it.
    fade=step(field_noise(rng,(hh,ww),170,4,stretch=(.6,1.6)),.2,1.9)[...,None]*rng.uniform(.04,.42)
    c=c*(1-fade)+fade*(np.float32((.150,.092,.056))*(.55+.45*l/.09).clip(.4,1.7))
    return np.clip(c*np.exp(rng.normal(0,.13)),.004,1),g
# Panels whose painted boards were lost and replaced by plain ones: bay, left edge of the field, column, row.
PLAIN={(2,-3.6,0,2),(2,-3.6,1,2),(4,.14,1,1),(4,.14,2,1),(5,-3.6,1,1)}
def plain(rng,shape,i):
    hh,ww=shape[:2]; t=cv2.resize(WOOD,(int(ww*1.7),int(ww*1.7)),interpolation=cv2.INTER_AREA); u=(i*ww)%(t.shape[1]-ww+1) if t.shape[1]>ww else 0; o=np.zeros(shape,np.float32); m=hh//2
    for a,b,g in ((0,m,.92),(m,hh,1.12)): v=int(rng.integers(0,t.shape[0]-(b-a))); o[a:b]=t[v:v+b-a,u:u+ww]*g
    l=(o@LUM)[...,None]; o=l+(o-l)*.35; o=o/o.mean()*np.float32((.108,.080,.055)); return o*np.exp(.16*field_noise(rng,(hh,ww),240,4,stretch=(.5,2.)))[...,None]
# Leaks from the roof: middle x, y, size and strength. Only bay 3 has the big one. The paint is washed off and the bare grey boards show.
LEAKS={2:[(4.7,8.4,.55,.30)],3:[(1.75,11.0,1.15,1.)],4:[(-2.6,13.5,.6,.12)],6:[(2.2,20.6,1.0,.45)]}
def leak(im,rng,X,Y,s,fine):
    h,w=X.shape
    for cx,cy,r,power in LEAKS.get(int(BAY[0]),[]):
        d=np.sqrt(((X-cx)/1.35)**2+(Y-cy)**2)/r+.15*field_noise(rng,(h,w),.9*s,3,.5,(.9,1.4))+.035*field_noise(rng,(h,w),.16*s,4,.6)
        n=field_noise(rng,(h,w),.20*s,5,.66,(.30,3.2)); m=field_noise(rng,(h,w),.55*s,4,.6,(.7,1.6))
        # Salts bleach the paint first, then it lets go in flakes along the grain, most of all in the middle.
        salt=power*(1-step(d,.72,1.02))[...,None]; l=(im@LUM)[...,None]; im=im*(1-.72*salt)+.72*salt*(np.float32((.50,.445,.36))*(.60+.9*l))
        gone=step(n*.42+m*.22+(.62-d)*1.55-(1-power)*.6,-.10,.38)[...,None]
        board=np.float32((.40,.345,.270))*np.clip(fine,.45,1.35)[...,None]*np.exp(.30*field_noise(rng,(h,w),.5*s,5,.62,(.4,2.6)))[...,None]
        im=im*(1-.90*gone)+.90*gone*board
        for t,a,k in ((1.12,.92,.20),(.90,.62,.09),(.68,.46,.08),(.45,.34,.07)):
            t=t+.03*m; q=np.exp(-np.maximum(0,(t-d)/k))*(d<=t)+np.exp(-((d-t)/.012)**2)*(d>t); im=im*(1-a*(.5+.5*power)*np.clip(q,0,1)[...,None]*np.float32((.55,.78,1.)))
        im=im*(1-.45*(step(d,1.05,1.12)*(1-step(d,1.12,1.6)))[...,None])
        mould=step(field_noise(rng,(h,w),.045*s,4,.7)+.7*m,1.7,2.8)*step(1.1-d,.0,.3); im=im*(1-.5*mould[...,None])
    return im
BAY=[0]
def warp(canvas,weight,src,quad_src,quad_dst,mask):
    x0,y0=np.floor(quad_dst.min(0)).astype(int)-3; x1,y1=np.ceil(quad_dst.max(0)).astype(int)+3
    x0,y0=max(0,x0),max(0,y0); x1,y1=min(canvas.shape[1],x1),min(canvas.shape[0],y1)
    if x1<=x0 or y1<=y0: return
    A=cv2.getPerspectiveTransform(np.float32(quad_src),np.float32(quad_dst-[x0,y0])); size=(int(x1-x0),int(y1-y0))
    p=cv2.warpPerspective(src,A,size,flags=cv2.INTER_LINEAR); m=cv2.warpPerspective(mask,A,size,flags=cv2.INTER_LINEAR)[...,None]
    canvas[y0:y1,x0:x1]=canvas[y0:y1,x0:x1]*(1-m)+p*m
def feather(h,w,k):
    a=np.minimum(np.arange(h)+.5,h-np.arange(h)-.5); b=np.minimum(np.arange(w)+.5,w-np.arange(w)-.5)
    return np.clip(np.minimum(a[:,None],b[None])/k,0,1).astype(np.float32)
def strips():
    """Photographed battens, 60 pixels wide with their mouldings, all lying down."""
    r=30; v=[];h=[];edge=[]
    for i in range(15):
        c=SRC[i].astype(np.float32)*CAST; row,col=divmod(i,3)
        if col<2: v.append(c[M:M+H,M+W-r:M+W+r].transpose(1,0,2))
        if row<4: h.append(c[M+H-r:M+H+r,M:M+W])
        if col==0: edge.append(c[M:M+H,M-r+6:M+r+6].transpose(1,0,2))
    return v,h,edge
def nodes(rng,f):
    b,x0,x1,n,y0,y1,m=f
    X=np.linspace(x0,x1,n+1)[None].repeat(m+1,0); Y=np.linspace(y0,y1,m+1)[:,None].repeat(n+1,1)
    e=rng.normal(0,.007,(2,n+1)); d=rng.normal(0,.007,(2,m+1)); e[:,[0,-1]]*=.3; d[:,[0,-1]]*=.3
    v=np.linspace(0,1,m+1)[:,None]; u=np.linspace(0,1,n+1)[None]
    return X+e[0][None]*(1-v)+e[1][None]*v, Y+d[0][:,None]*(1-u)+d[1][:,None]*u
def bake(bay,ppm):
    BAY[0]=bay; edges=(0.,)+plan.TRUSS+(plan.LENGTH,); ya,yc=edges[bay],edges[bay+1]
    rng=np.random.default_rng(4100+bay); w,h=int(round(12.4*ppm)),int(round((yc-ya)*ppm)); s=ppm
    px=lambda x,y: np.stack([(np.asarray(x)+6.2)*s,(yc-np.asarray(y))*s],-1)
    im=np.full((h,w,3),(.05,.034,.025),np.float32); V,Hs,E=strips(); gaps=[]
    lay=np.random.default_rng(77)          # the same drawing of nodes as in part_ceiling.py
    plans=[(f,nodes(lay,f)) for f in plan.fields()]; last=[]
    for f,(X,Y) in plans:
        if f[0]!=bay: continue
        n,m=f[3],f[6]
        for j in range(m):
            for i in range(n):
                free=[k for k in USE if k not in last[-9:]]; k=int(rng.choice(free)); last.append(k); fl=int(rng.integers(4))
                c,_=cell_picture(rng,k,fl,bay)
                if (bay,round(f[1],2),i,j) in PLAIN: c=plain(np.random.default_rng(60+i),c.shape,i)
                q=px([X[j+1,i],X[j+1,i+1],X[j,i+1],X[j,i]],[Y[j+1,i],Y[j+1,i+1],Y[j,i+1],Y[j,i]])
                warp(im,None,c,[(M,M),(M+W,M),(M+W,M+H),(M,M+H)],q,np.ones(c.shape[:2],np.float32))
        half=.052
        def lay_strip(p,q,src,trim=0.):
            p,q=np.float64(p),np.float64(q); d=(q-p)/np.linalg.norm(q-p); p,q=p+d*trim,q-d*trim; o=np.array([-d[1],d[0]])*half
            a=[p+o,q+o,q-o,p-o]; a=np.stack([px(z[0],z[1]) for z in a]); g=np.exp(rng.normal(0,.10))
            t=src[:, ::-1] if rng.random()<.5 else src; hh,ww=t.shape[:2]
            t=t*g; l=(t@LUM)[...,None]; t=l+(t-l)*rng.uniform(.8,1.05); fd=step(field_noise(rng,(hh,ww),150,3,stretch=(.5,2)),.3,1.8)[...,None]*rng.uniform(.1,.6); t=t*(1-fd)+fd*np.float32((.145,.092,.057))
            warp(im,None,np.ascontiguousarray(t),[(0,0),(ww,0),(ww,hh),(0,hh)],a,feather(hh,ww,5))
        for i in range(n+1):
            for j in range(m):
                out=i in (0,n); src=E[rng.integers(len(E))] if out else V[rng.integers(len(V))]
                lay_strip((X[j,i],Y[j,i]),(X[j+1,i],Y[j+1,i]),src,rng.uniform(0,.006))
        for j in range(m+1):
            for i in range(n): lay_strip((X[j,i],Y[j,i]),(X[j,i+1],Y[j,i+1]),E[rng.integers(len(E))] if j in (0,m) else Hs[rng.integers(len(Hs))],rng.uniform(0,.003))
    return age(im,bay,rng,s,ya,yc,plans)
WOOD=lin(cv2.resize(cv2.imread('../../downloads/ceiling/raw_wooden_floor_01_diff_2k.jpg'),(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1])
def age(im,bay,rng,s,ya,yc,plans):
    h,w=im.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); X=xx/s-6.2; Y=yc-yy/s; l=(im@LUM)[...,None]
    # The photo is darker than the paint. Lift the dark ground, keep the whites below lead white.
    l=np.maximum(l,.002); im=im*(1.85/(1+1.45*l))+.003
    fine=cv2.resize(WOOD@LUM,(int(2.*s),int(2.*s)),interpolation=cv2.INTER_AREA); fine=fine/cv2.GaussianBlur(fine,(0,0),s*.05); fine=np.tile(fine,(h//fine.shape[0]+2,w//fine.shape[1]+2))[37:37+h,91:91+w]
    thread=field_noise(rng,(h,w),.030*s,3,.7,(.35,9.)); im*=np.exp(.045*thread)[...,None]
    # A few boards were mended with plain pine, long ago.
    for _ in range(rng.integers(1,4)):
        f=list(plan.XS)[rng.integers(4)]; cw=(f[1]-f[0])/f[2]; a=f[0]+rng.integers(f[2])*cw+.05; y0=rng.uniform(ya+.3,yc-.7); hh=rng.uniform(.16,.30)
        i0,i1=int((a+6.2)*s),int((a+cw-.10+6.2)*s); j0,j1=int((yc-y0-hh)*s),int((yc-y0)*s)
        t=cv2.resize(WOOD,(int(2*s),int(2*s)),interpolation=cv2.INTER_AREA); u=rng.integers(0,int(.7*s)); v=rng.integers(0,int(1.5*s)); p=t[v:v+j1-j0,u:u+i1-i0]*rng.uniform(.36,.6)*np.float32((1,.93,.86))
        hh,ww=min(p.shape[0],j1-j0),min(p.shape[1],i1-i0); m=feather(hh,ww,2.5)[...,None]*rng.uniform(.75,.97); im[j0:j0+hh,i0:i0+ww]=im[j0:j0+hh,i0:i0+ww]*(1-m)+p[:hh,:ww]*m
    # Shakes along the boards, and nails with a little rust.
    for _ in range(int(150*(yc-ya)/3.2)):
        x0=rng.uniform(-6,5.7); y0=rng.uniform(ya+.1,yc-.1); n=rng.integers(8,26); q=np.cumsum(np.stack([np.full(n,rng.uniform(.018,.045)),rng.normal(0,.0016,n)],1),0)+[x0,y0]
        p=np.stack([(q[:,0]+6.2)*s,(yc-q[:,1])*s],1); lay=np.zeros((h,w),np.uint8) if _==0 else lay; cv2.polylines(lay,[np.round(p*8).astype(np.int32)],False,int(rng.uniform(60,210)),1,cv2.LINE_AA,3)
    im*=1-.72*(cv2.GaussianBlur(lay,(0,0),.55)[...,None]/255.)
    nails=np.zeros((h,w),np.float32)
    for f,(NX,NY) in plans:
        if f[0]!=bay: continue
        for j in range(f[6]):
            for i in range(f[3]):
                for e in (NX[j,i]+.072,NX[j,i+1]-.072):       # each board is nailed near its ends
                    for v in (.14,.40,.60,.86):
                        if rng.random()<.62: cv2.circle(nails,(int((e+rng.normal(0,.012)+6.2)*s*8),int((yc-NY[j,i]-(v+rng.normal(0,.03))*(NY[j+1,i]-NY[j,i]))*s*8)),max(4,int(.0045*s*8)),float(rng.uniform(.4,1)),-1,cv2.LINE_AA,3)
    rust=cv2.GaussianBlur(nails,(0,0),.010*s); im*=1-np.clip(nails,0,1)[...,None]*.6; im*=1-np.clip(rust*1.3,0,.45)[...,None]*np.float32((.45,.8,1.))
    # Flaking: the paint is gone in bands along the grain and the old pine shows.
    n1=field_noise(rng,(h,w),.22*s,5,.62,(.45,2.4)); where=field_noise(rng,(h,w),1.6*s,2)
    bare=step(n1+.55*where,2.25,2.9)[...,None]*.55; im=im*(1-bare)+bare*np.float32((.235,.155,.098))*(np.clip(fine,.5,1.3)[...,None])
    im=leak(im,rng,X,Y,s,fine)
    # Damp from the roof: pale salts inside, brown tide lines at the edge.
    spots={0:[(4.6,1.2,.7)],1:[(-5.0,4.9,.62),(2.4,3.9,.42)],2:[(5.1,7.3,.85)],3:[(-2.3,11.2,.55)],4:[(-5.4,14.1,.7),(.9,13.6,.38)],5:[(3.2,17.6,.6)],6:[(-4.6,20.4,.8)],7:[(5.2,23.6,.5)],8:[(-1.4,26.4,.6)]}[bay]
    for (cx,cy,r) in spots:
        d=np.sqrt(((X-cx)/1.35)**2+(Y-cy)**2)/r+.20*field_noise(rng,(h,w),.55*s,4,.55,(.8,1.4))
        inside=1-step(d,.80,1.02); im=im*(1-.28*inside[...,None])+.28*inside[...,None]*np.float32((.33,.29,.235))
        for t,a in ((1.,.42),(.78,.20),(.57,.13)):
            tide=np.exp(-np.maximum(0,(t-d)/.075)**1.*1.)*(d<=t)+np.exp(-((d-t)/.012)**2)*(d>t); im*=1-a*np.clip(tide,0,1)[...,None]*np.float32((.55,.78,1.))
    # Soot. It climbs the walls, gathers above the windows and lies thick along the big timbers.
    wall=6.2-np.abs(X); up=np.zeros_like(X)
    for y in plan.ROWS: up=np.maximum(up,np.exp(-((Y-(y-1.6))/.75)**2))
    cloud=field_noise(rng,(h,w),1.3*s,4)
    soot=(.30+.42*up)*np.exp(-wall/(.40+.42*up))*(1+.30*cloud)
    near=np.full_like(X,9.)
    for x0,x1,_ in plan.XS: inside=(X>=x0-.12)&(X<=x1+.12); near=np.where(inside,np.minimum(X-x0,x1-X),near)
    near=np.minimum(near,np.minimum(Y-ya-plan.RIB,yc-plan.RIB-Y))
    soot+=.36*np.exp(-np.maximum(near,0)/.075)*(1+.35*field_noise(rng,(h,w),.4*s,4))+.055*np.maximum(cloud,0)
    soot+=.10*step(field_noise(rng,(h,w),2.2*s,3),.4,1.8)
    joist=.035*np.cos(2*np.pi*(X+.13)/.46)+.045*field_noise(rng,(h,w),.8*s,3)
    k=np.clip(1-soot,.12,1.05)*(1+joist); im*=k[...,None]**np.float32((.92,1.,1.09))
    l=(im@LUM)[...,None]; d=im-l; k=np.abs(d).max(-1,keepdims=True)/np.maximum(l,.02); im=l+d*(1/(1+np.maximum(0,k-.62)*1.1))          # chroma limit, no pigment stays that fresh
    # Dust and old limewash haze.
    haze=.05*step(field_noise(rng,(h,w),1.1*s,5,.6,(.7,1.5)),-.4,2.2)[...,None]; im=im*(1-haze)+haze*np.float32((.42,.37,.30))
    return np.clip(im,.004,.8)
if __name__=='__main__':
    bays=[int(b) for b in sys.argv[1].split(',')]; ppm=int(sys.argv[2]) if len(sys.argv)>2 else 400
    out=Path('bake'); out.mkdir(exist_ok=True)
    for b in bays:
        c=bake(b,ppm); print(b,c.shape,'mean albedo',c.mean((0,1)).round(3),'luminance median',np.median(c@LUM).round(3)); cv2.imwrite(str(out/f'bay{b}_{ppm}.jpg'),np.vstack([(srgb(q)*255+.5).astype(np.uint8) for q in np.array_split(c,8)])[:,:,::-1],[1,93])
