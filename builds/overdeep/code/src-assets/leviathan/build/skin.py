# Paints the skin. args: head|body resolution. Writes <set>_color/normal/orm/emit.webp
from mesh import *; import cv2,sys,time
from PIL import Image
SET=sys.argv[1]; RES=int(sys.argv[2]); T0=time.time(); log=lambda *a:print(SET,*a,round(time.time()-T0,1),'s',flush=True)
V0,V1=(0,V_of(SM)) if SET=='head' else (V_of(SM),V_of(183)); LO=RES//2; K=RES/4096
col=lambda *c:np.array(c,F); X=lambda q:q[...,None]
z=np.load(TMP+'/skinrows.npz')
def place(n):   # texture columns -> sheet and u
    U=(np.arange(n)+.5)/n; up=(U>.25)&(U<.75); u=np.where(up,(U-.5)*4,np.where(U<=.25,-U*4,(1-U)*4)); return U,up,u
def lowres():
    v=V0+(V1-V0)*(np.arange(LO)+.5)/LO; s=s_of(v); U,up,u=place(LO); P=np.empty((LO,LO,3),F); Tn=np.empty((LO,LO,3),F); FM=np.empty((LO,LO),F); du=np.empty((LO,LO),F)
    for a in range(0,LO,256):
        i=np.arange(max(a-2,0),min(a+258,LO)); keep=slice(a-i[0],a-i[0]+min(256,LO-a))
        for sh in (True,False):
            j=np.nonzero(up==sh)[0]; j=j[np.argsort(u[j])]; uu=u[j]; B=base(s[i],uu,sh); o_=1 if sh else -1; N0=gridn(B)*o_; f=form(B,s[i],sh); Q=B+N0*f[...,None]; N=gridn(Q)*o_
            iv=np.interp(v[i],z['vv'],np.arange(len(z['vv']))); ju=np.interp(uu,z[f'u{int(sh)}'],np.arange(len(z[f'u{int(sh)}']))); A=z[f'N{int(sh)}']; ia=np.minimum(iv.astype(int),len(z['vv'])-2); ja=np.minimum(ju.astype(int),A.shape[1]-2); fi=(iv-ia)[:,None,None]; fj=(ju-ja)[None,:,None]
            M=nrm((A[ia][:,ja]*(1-fj)+A[ia][:,ja+1]*fj)*(1-fi)+(A[ia+1][:,ja]*(1-fj)+A[ia+1][:,ja+1]*fj)*fi)
            tu=np.gradient(Q,axis=1); du_=np.linalg.norm(tu,axis=-1)/np.abs(np.gradient(uu))[None]*4/RES; sg=1 if sh else -1; t=tu*sg; t=nrm(t-M*(t*M).sum(-1,keepdims=True)); bv=np.gradient(Q,axis=0); bv=nrm(bv-M*(bv*M).sum(-1,keepdims=True)-t*(bv*t).sum(-1,keepdims=True))
            tn=np.stack([(N*t).sum(-1),(N*bv).sum(-1),np.maximum((N*M).sum(-1),.12)],-1); P[a:a+256][:,j]=Q[keep]; Tn[a:a+256][:,j]=nrm(tn)[keep]; FM[a:a+256][:,j]=f[keep]; du[a:a+256][:,j]=du_[keep]
    return s,P,Tn,FM,du
sl,Pl,Tl,Fl,dul=lowres(); log('form')
up4=lambda a,m=cv2.INTER_CUBIC:cv2.resize(a,(RES,RES),interpolation=m)
v=V0+(V1-V0)*(np.arange(RES)+.5)/RES; s=s_of(v); U,upc,u=place(RES); dv=(V1-V0)/RES; MPU=up4(dul,cv2.INTER_LINEAR)       # metres per texel across
arcU=lambda st:np.interp(st,s,MPU[:,RES//2])   # metres per texel at a station on the back
# ---- things drawn with a brush: scars
def brush():
    r=np.random.default_rng(77 if SET=='head' else 78); g=np.zeros((RES,RES),np.uint8); dp=np.zeros((RES,RES),np.uint8); sk=np.zeros((RES,RES),np.uint8)
    pxv=1/dv; toy=lambda st:(V_of(st)-V0)/(V1-V0)*RES
    def line(im,st,uc,ang,ln,bend,w,val,taper=True):
        n=26; t=np.linspace(0,1,n); a=ang+bend*(t-.5); st_=st+np.cumsum(np.cos(a))*ln/n; ac=np.cumsum(np.sin(a))*ln/n; mu=np.interp(np.clip(st_,s[0],s[-1]),s,MPU.mean(1)); x=uc*RES+ac/mu; y=toy(st_); p=(np.stack([x,y],1)*16).astype(np.int32)
        for i in range(n-1):
            k=np.sin(np.pi*(i+.5)/(n-1))**.5 if taper else 1; cv2.line(im,tuple(int(q) for q in p[i]),tuple(int(q) for q in p[i+1]),int(val*k),max(1,int(round(w*k/dv))),cv2.LINE_AA,4)
    a,b=(6,68) if SET=='head' else (72,176)
    for _ in range(46 if SET=='head' else 60):     # rakes, a few parallel lines
        st=r.uniform(a,b); uc=r.uniform(.0,1.); ang=r.normal(0,.5)+(np.pi if r.random()<.5 else 0); ln=r.uniform(3,17); be=r.normal(0,.7); gap=r.uniform(.22,.7)
        for k in range(r.integers(1,6)): line(g,st+k*gap*.4+r.normal()*.2,uc+k*gap/70,ang+r.normal()*.03,ln*r.uniform(.6,1),be,r.uniform(.03,.10),r.uniform(90,230))
    for _ in range(220): line(g,r.uniform(a,b),r.random(),r.uniform(0,6.28),r.uniform(.5,3.),r.normal(0,.6),.03,r.uniform(50,150))
    for st,uc,ang,ln in ([(16,.62,.5,9),(44,.40,2.9,11),(58,.70,.2,13)] if SET=='head' else [(90,.36,.3,14),(118,.63,2.8,12),(140,.44,.15,10)]): line(dp,st,uc,ang,ln,.5,.36,255)
    for _ in range(16 if SET=='head' else 20):     # sucker rings
        st=r.uniform(a,b); uc=r.uniform(.22,.78); R_=r.uniform(.45,1.35); mu=np.interp(st,s,MPU.mean(1)); c=(int(uc*RES*16),int(toy(st)*16)); cv2.ellipse(sk,c,(int(R_/mu*16),int(R_/dv*16)),0,0,360,int(r.uniform(120,230)),max(1,int(.10/dv)),cv2.LINE_AA,4)
    return g,dp,sk
BG,BD,BS=[q.astype(F)/255 for q in brush()]; BDw=cv2.GaussianBlur(BD,(0,0),max(.8,.22/dv)); BDt=cv2.GaussianBlur(BD,(0,0),max(.6,.07/dv)); log('brush')
# ---- lights along the flank
def lights():
    r=np.random.default_rng(9); L=[]
    for row,(lat,gap,rad,s0,s1) in enumerate([(.74,3.6,.20,36,170),(.96,2.3,.27,37,178),(1.13,3.1,.17,40,168)]):
        st=s0
        while st<s1: 
            for sd in (1,-1): L.append((st+r.normal()*.18,sd,lat+.05*np.sin(st*.13+row)+r.normal()*.008,rad*r.uniform(.65,1.25)))
            st+=gap*(1+.35*np.sin(st*.21+row*2))*r.uniform(.75,1.2)
    for i in range(30):     # along the lower lip and above the brow
        st=2+i*.86
        for sd in (1,-1): L.append((st,sd,1.10+.012*np.sin(i),.10+.05*(i%3==0)))
    for i in range(16):
        for sd in (1,-1): L.append((19+i*1.25,sd,.52-.10*np.sin(i/15*np.pi),.09+.07*(i%4==0)))
    return L
Lt=lights(); GL=np.full((RES,RES),9.,F); GI=np.zeros((RES,RES),F)
for st,sd,lat,rad in Lt:
    if not (s[0]-1<st<s[-1]+1): continue
    uc=.5+sd*lat*.25; y0=(V_of(st)-V0)/(V1-V0)*RES; row=int(np.clip(y0,0,RES-1)); mu=MPU[row,int(uc%1*RES)%RES]; ry=int(rad*5/dv)+2; rx=int(rad*5/mu)+2; yy=np.arange(max(0,row-ry),min(RES,row+ry)); xx=np.arange(int(uc*RES)-rx,int(uc*RES)+rx); d=np.hypot((yy[:,None]+.5-y0)*dv/1.35,(xx[None]+.5-uc*RES)*mu)/rad; xi=xx%RES; blk=GL[yy[0]:yy[-1]+1][:,xi]; k=d<blk; blk[k]=d[k]; GL[np.ix_(yy,xi)]=blk; b2=GI[np.ix_(yy,xi)]; b2[k]=(st*7.31+sd)%1; GI[np.ix_(yy,xi)]=b2
log('lights',len(Lt))
CLU=[]                       # barnacle clusters: centre and radius
for st,uu,up_,rad,n in [(q[0],q[1],q[2],0,0) for q in seats()][::3]: CLU.append(surf_at([st],[uu],bool(up_))[0][0])
from scipy.spatial import cKDTree; CT=cKDTree(np.array(CLU))
H=np.empty((RES,RES),F); C_=np.empty((RES,RES,3),np.float16); RO=np.empty((RES,RES),np.float16); EM=np.empty((RES,RES,3),np.float16); ST=256 if RES>2048 else 512
for a in range(0,RES,ST):
    b=min(RES,a+ST); n=b-a; M=np.array([[.5,0,-.25+0],[0,.5,.5*a-.25]],F); P=cv2.warpAffine(Pl,M,(RES,n),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE); fm=cv2.warpAffine(Fl,M,(RES,n),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    S_=np.broadcast_to(s[a:b,None],(n,RES)).astype(F); lat=np.where(upc,np.abs(u),2-np.abs(u)).astype(F); lat=np.broadcast_to(lat,(n,RES)); y=P[...,1]; ax=np.abs(P[...,0]); yt,yl,yb,w=[q[:,None].astype(F) for q in prof(s[a:b])]
    n1=noise(P,1/13.,4,seed=1); n2=noise(P,1/3.4,4,seed=2); n3=noise(P,1/.9,3,seed=3); n4=noise(P,1/.22,3,seed=4); flow=noise(P*col(.75,.75,.13),1.,4,seed=7); flow2=noise(P*col(2.6,2.6,.34),1.,3,seed=8)
    mouth=(S_<MO); head=sst(46,34,S_); jaw=(~upc)*sst(MO+6,MO-6,S_); js=sst(MO+13,MO-3,S_)
    ea,eb,ec=eyelocal(P); eo=ec>-3.2; er=np.hypot(ea,eb)+(~eo)*50; ee=almond(ea,eb)+(~eo)*50; lidz=sst(3.3,1.0,ee)*sst(6,3,er)
    # throat pleats: grooves of constant count, every second one gives up where they crowd
    pw=np.r_[0,np.cumsum(np.random.default_rng(5).uniform(.62,1.5,40))]; vq=np.interp(np.where(upc,9,np.abs(u))[None]*22.+.55*noise(P*col(.085,.085,.030),1.,2,seed=61)+.16*noise(P*col(.5,.5,.09),1.,2,seed=62),pw*40/pw[-1],np.arange(41.)).astype(F); vq=np.where(upc[None],9,vq); gi=np.floor(vq); fr=np.abs(vq-gi-.5)*2; hsh=np.modf(np.sin(gi*12.9898)*43758.5453)[0]%1; end=92+16*hsh-9*(vq/22)**2; beg=np.where(gi%2==0,1.4,9.5)+2*hsh; pm=(~upc)*sst(end,end-9,S_)*sst(beg,beg+3,S_)*sst(21.2-1.1*jaw,19.8-1.3*jaw,vq+.35*n2)
    gw=fr**3.; ridge=1-gw**2; pwd=np.broadcast_to(np.interp(s[a:b],[0,8,30,60,90],[.07,.15,.34,.27,.07])[:,None],(n,RES)); h=pm*pwd*(ridge-.8)
    pcol=pm*sst(.60,.97,fr)
    # crust of small barnacles
    di,_=CT.query(P.reshape(-1,3)[:],workers=6,distance_upper_bound=7.); di=np.where(np.isfinite(di),di,9.).reshape(n,RES).astype(F); cm=sst(3.2,.9,di+2.6*n2+1.3*n3+1.2*n1)
    w1=worley(P,1/.42,seed=21); w2=worley(P,1/.24,seed=22); br=.62+.3*w1[...,2]; q1=w1[...,0]/br; bar=cm*(w1[...,2]>.30); ring=ga(q1-.42,.20)*bar; pit=sst(.30,.16,q1)*bar; body1=sst(.95,.45,q1)*bar; q2=w2[...,0]/.75; b2=sst(4.6,1.6,di+2.6*n2+1.6*n3)*(w2[...,2]>.72)*(1-body1); body2=sst(.72,.38,q2)*b2
    h=h+.085*body1+.055*ring-.09*pit+.035*body2-.03*sst(.22,.1,q2)*b2
    # wrinkles and leather
    cr=noise(P*col(1.5,1.5,.24),1.,3,mode=1,seed=11); h=h-.045*np.clip(cr-.45,0,1)*(1-pm*.8)*(1-cm)
    nk=noise(P*col(.32,.32,1.7)+.35*X(n2),1.,3,mode=1,seed=12); nkm=np.clip(sst(31,37,S_)*sst(78,60,S_)*(~upc*.35+.65)+sst(140,158,S_)*.8+lidz*.9,0,1); h=h-.075*nkm*np.clip(nk-.40,0,1)*(1-cm)
    lw=worley(P*col(1,1,.8)+.10*X(n3),1/.36,seed=13); lea=sst(.02,.22,lw[...,1]-lw[...,0]); lk=np.clip(.35+.65*head+.4*nkm-pm*.55,0,1); h=h+.016*lea*lk+.012*n3+.0045*n4
    ed=np.minimum.reduce([ga(ee-q,.10) for q in (1.45,1.85,2.35)])*0+sum(ga(ee-q-.07*n2,.11) for q in (1.5,1.95,2.5,3.1)); h=h-.05*ed*lidz
    # scars
    g=BG[a:b]; dw=BDw[a:b]; dt=BDt[a:b]; sk=BS[a:b]; h=h-.020*g*(1-cm)-.16*np.clip(dw*1.6,0,1)+.13*np.clip(dt*1.2,0,1)*(.6+.5*n3)+.03*sk*sst(.0,.5,w2[...,2]-.3)
    gl=GL[a:b]; gd=GI[a:b]; core=sst(1.05,.75,gl); rim=ga(gl-1.35,.30); h=h+.07*core*(1-gl.clip(0,1)**2*.5)+.045*rim
    H[a:b]=h
    # ---- colour, display space
    teal,ink,plum,flank,wine,rose,cream,bone=col(.045,.185,.215),col(.022,.062,.090),col(.205,.070,.170),col(.120,.330,.350),col(.430,.120,.170),col(.780,.440,.400),col(.885,.815,.690),col(.730,.690,.600)
    c=lerp(teal,ink,X(sst(-.25,.35,n1+.4*n2)))*1.; c=lerp(c,plum,X(sst(.00,.42,noise(P,1/19.,3,seed=31)+.35*n2)*.80)); c=lerp(c,flank,X(sst(.35,.95,lat+.45*n1+.25*flow)*(1-.5*head)*.85))
    # stars: pale spots in loose rows, small and close on the head
    sp=worley(P*col(1,1,.8)+.25*X(n2),1/1.9,seed=41); rr=.06+.13*sp[...,2]**2; st1=sst(rr+.035,rr,sp[...,0]+.02*n3)*(sp[...,2]>.18); s2=worley(P,1/.85,seed=42); r2=.08+.12*s2[...,2]; st2=sst(r2+.05,r2,s2[...,0]+.02*n3)*(s2[...,2]>.45); star=np.clip(st1*(1-head*.6)+st2*(.35+.65*head),0,1)*sst(1.02,.70,lat+.12*n1)*(1-cm)
    c=lerp(c,col(.56,.80,.76),X(star*.80)); hal=sst(rr+.22,rr,sp[...,0])*(1-star)*sst(1.0,.7,lat); c=c*(1-X(.35*hal))
    # torn border between dark back and pale belly, drawn out along the body
    bd=1.07+.10*np.sin(S_*.11)-.10*sst(120,170,S_)-.16*ga(S_-38,7.); nk_=(1-js*.86); e=lat+(.34*flow+.16*flow2+.10*n1)*nk_+.03*js*n2; bdj=lerp(bd,1.13,js); bel=sst(bdj-.055,bdj+.075,e); mid=ga(e-bdj+.07,.12)
    c=lerp(c,wine,X(mid*.55*(1-jaw*.4))); cb=lerp(cream,rose,X(np.clip(sst(-.1,.5,n1+.5*n2)*.28+sst(1.35,1.05,lat)*.24,0,1))); cb=cb*(1-X(.10*np.clip(n3,0,1))); c=lerp(c,cb,X(bel))
    c=lerp(c,ink*1.6+wine*.10,X(bel*sst(.34,.44,noise(P*col(.6,.6,.22),1.,4,seed=33)+.12*n3)*.85))                                                              # dark flecks on the belly
    c=lerp(c,wine*.95+rose*.10,X(pcol*.80)); c=lerp(c,c*col(1.06,.98,.90),X(pm*ridge))
    c=lerp(c,col(.045,.030,.050),X(sst(1.28,1.02,ee)*.94)); c=lerp(c,plum*.9+ink*.3,X(sst(2.4,1.2,ee)*.75)); c=lerp(c,rose*.75,X(ga(ee-1.22,.07)*.55))                    # lids
    lip=mouth*ga(lat-1.,.018*np.maximum(1,6/np.maximum(w,1))); c=lerp(c,ink*.8+wine*.15,X(np.clip(lip*1.2,0,1)*.85))
    gk=np.minimum.reduce([np.where(S_-gill_s(k,y)>-.25,np.abs(S_-gill_s(k,y)),9) for k in range(6)]); gm=sst(.75,.05,gk)*gill_w(y); c=lerp(c,wine*.8,X(gm*.85))
    film=sst(.16,.50,noise(P,1/5.5,4,seed=35)+.22*n3)*sst(.9,.2,lat)*.5+cm*.35; c=lerp(c,col(.40,.36,.10),X(film*.42*(1-bel)))                                                 # algae
    c=c*(1+X(.13*n2+.12*n3+.09*n4)); c=c*(1-X(.32*np.clip(cr-.45,0,1)*(1-bel*.5))); c=c*(1-X(.40*nkm*np.clip(nk-.40,0,1))); c=c*(1-X((1-lea)*lk*.16))
    c=lerp(c,col(.80,.74,.68),X(np.clip(g*.62*(1-cm),0,1)*(1-bel*.55))); c=lerp(c,rose*.9,X(np.clip(g*.5,0,1)*bel)); c=lerp(c,rose*.85+cream*.1,X(np.clip(dt*1.3,0,1)*.75)); c=lerp(c,wine*.75,X(np.clip(dw*1.5-dt*1.4,0,1)*.55)); c=lerp(c,col(.72,.66,.60),X(sk*.5*(1-bel)))
    c=lerp(c,ink+col(.06,.05,.03),X(sst(3.6,1.4,di+2*n2+n3)*.45*(1-bel*.5))); bc=lerp(bone,col(.50,.47,.42),X(w1[...,2]))*(.80+.30*X(n3)); c=lerp(c,bc,X(body1*.95)); c=lerp(c,col(.05,.04,.05),X(pit*.9)); c=lerp(c,bone*.85,X(body2*.8)); c=lerp(c,ink,X(sst(.22,.1,q2)*b2*.7))
    c=lerp(c,ink*.8,X(rim*.7)); c=lerp(c,col(.12,.52,.56),X(core)); C_[a:b]=np.clip(c,.01,.95)
    r=.40+.10*n2+.07*n3-.05*head+.10*film+.12*np.clip(cr-.45,0,1)-.07*bel; r=lerp(r,.55,pcol*.6); r=lerp(r,.33,np.clip(g,0,1)*.6); r=lerp(r,.80,np.maximum(body1,body2)); r=lerp(r,.22,sst(2.2,1.1,ee)*.8); r=lerp(r,.24,gm*.8); r=lerp(r,.18,core); RO[a:b]=np.clip(r,.16,.92)
    EM[a:b]=np.clip(X(core*(.55+.45*gd)+.16*np.exp(-np.maximum(gl-1.,0)*1.3)*(gl<5))*col(.06,.80,.95),0,1)
log('painted')
# ---- height -> normal, on top of the sculpted normal
hu=(np.roll(H,-1,1)-np.roll(H,1,1))/(2*np.maximum(MPU,dv*.35)); hv=np.gradient(H,axis=0)/dv
for q in (hu,hv): np.clip(q,-1.7,1.7,out=q)
bad=mouthrow=(s<MO+.5)[:,None]&((np.abs(U-.25)<1.6/RES)|(np.abs(U-.75)<1.6/RES))[None]; hu[bad]=0
nx=up4(Tl[...,0]); ny=up4(Tl[...,1]); nz=np.maximum(up4(Tl[...,2]),.12); nx=nx/nz-hu; ny=ny/nz-hv; l=1/np.sqrt(nx*nx+ny*ny+1); N=np.stack([nx*l,-ny*l,l],-1)          # green points to the top of the image
gb=lambda q,m:cv2.GaussianBlur(q,(0,0),max(.6,m/dv)); cav=np.clip((H-gb(H,.35))/.05,-1,1); big=np.clip((up4(Fl)-gb(up4(Fl),1.6))/.42,-1,1); ao=np.clip(1+.55*np.minimum(cav,0)+.50*np.minimum(big,0),.12,1)
C=C_.astype(F)*(1+.12*cav[...,None])*(1+.14*big[...,None])*(.55+.45*ao[...,None]); RO=RO.astype(F)-.07*cav
def save(n,im,q): Image.fromarray(np.clip(im*255+.5,0,255).astype(np.uint8)).save(TMP+f'/{SET}_{n}.webp',quality=q,method=4); log(n,round(os.path.getsize(TMP+f'/{SET}_{n}.webp')/1e6,2),'MB')
save('color',C,90); save('normal',N*.5+.5,90); save('orm',np.stack([ao,np.clip(RO,.14,.95),np.zeros_like(ao)],-1),86); e=EM.astype(F); save('emit',cv2.resize(e,(RES//2,RES//2),interpolation=cv2.INTER_AREA),86)
