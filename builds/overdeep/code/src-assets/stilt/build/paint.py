# paints one atlas: base colour, normal (against the game mesh), and occlusion / roughness / light mask. usage: paint.py low|high [scale]
import sys,time; from charts import *; from PIL import Image
which=sys.argv[1]; SCL=float(sys.argv[2]) if len(sys.argv)>2 else 1.; t0=time.time(); mk=np.load(TMP+'/marks.npz'); C=charts(); S=specs(0); W=int(A*SCL)
I,NP=[int(x) for x in sys.argv[3].split('/')] if len(sys.argv)>3 else (0,1); fn=lambda k:TMP+f'/tex_{which}_{k}.npy'
if I==-1: # make the empty sheets, the workers fill them
    for k,c0 in dict(c=(190,160,130),n=(128,128,255),o=(255,170,0)).items(): z=np.lib.format.open_memmap(fn(k),'w+',np.uint8,(W,W,3)); z[:]=c0; z.flush()
    sys.exit()
if I==-2:
    for k in 'cno': z=np.load(fn(k),mmap_mode='r'); Image.fromarray(np.ascontiguousarray(z[::max(1,W//2048),::max(1,W//2048)])).save(TMP+f'/tex_{which}_{k}.jpg',quality=90)
    sys.exit()
SRF={k:np.load(fn(k),mmap_mode='r+') for k in 'cno'}; JOB=[0]
AO=np.load(TMP+'/ao.npz') if os.path.exists(TMP+'/ao.npz') else None
def lerp1(p,v,u): # the same bilinear the graphics card does over the mesh grid
    return np.interp(v,p[0],np.arange(len(p[0]))),np.interp(u,p[1],np.arange(len(p[1])))
def bil(G,r,q): i=np.clip(np.floor(r).astype(int),0,G.shape[0]-2); j=np.clip(np.floor(q).astype(int),0,G.shape[1]-2); a=(r-i)[:,None,None]; b=(q-j)[None,:,None]; G=G.astype(np.float32); return (G[i][:,j]*(1-a)+G[i+1][:,j]*a)*(1-b)+(G[i][:,j+1]*(1-a)+G[i+1][:,j+1]*a)*b
def speck(Q,f,seed,dens,rad):
    """round islands: returns 0..1 inside each, distance and its number"""
    w=worley(Q,f,seed,.8); return np.where(w[...,2]<dens,1-np.clip(w[...,0]/rad,0,1),0),w[...,0]/rad,w[...,2]
def leg_paint(c,P,N,D_,M,a,t,mark,low):
    Q=P if low else P-V(LEG[c.k[3]][3][0],0,LEG[c.k[3]][3][2]); f1=noise(Q,.42,4,seed=101); f2=noise(Q,1.9,4,seed=103); f3=noise(Q,9.,3,seed=105); inner=np.cos(t-np.pi/2)*-.5+.5
    col=cmix(lin(CREAM),lin(CORAL),np.clip(sst(-.12,.45,f1+.25*f2)*.80+M['jo']*.5,0,1)); col=cmix(col,lin(PALE),sst(.0,.45,noise(Q,1.1,3,seed=107))*.70); col=cmix(col,lin(V(.60,.84,.80)),sst(.02,.45,noise(Q,.62,3,seed=108)+.12*f2)*.62)
    m=mark+.10*f3; pl=sst(.0,.20,m); edge=np.exp(-((m+.075)/.075)**2); soft=.62+.38*sst(-.3,.3,f2); col=cmix(col,lin(TEAL),edge*.80*soft); MK=cmix(lin(V(.50,.16,.40)),lin(V(.05,.42,.48)),sst(-.12,.22,noise(Q,.55,2,seed=109))); col=cmix(col,MK*(1+.35*f3)[...,None],pl*.88*soft)
    bn=M['band']; col=cmix(col,lin(PLUM)*1.05,sst(.40,.95,bn+.25*f2)*.66); col=cmix(col,lin(V(.97,.66,.58)),sst(.55,1.,bn)*sst(.2,.9,D_*18)*.6)
    fr,_,fid=speck(Q*V(1,.8,1),9.5,111,.30,.30); fr=sst(.05,.5,fr)*(1-pl)*(1-bn); col=cmix(col,lin(TEAL)*1.1,fr*.70)
    col=cmix(col,lin(V(.62,.60,.78)),M['vein']*.30)
    c1,c2=M['c1'],M['c2']; col=cmix(col,lin(V(.66,.36,.45)),(1-c1)*.50); col=cmix(col,lin(V(.80,.55,.55)),(1-c2)*.36); cav=(1-c1)*.42+(1-c2)*.22; col=col*(1-cav*.55)[...,None]; col=col*(1+.09*f3+.06*noise(Q,34.,2,seed=113))[...,None]
    rough=.50+.10*f2+.16*(1-c2)*.5-.08*pl+.06*f3; ao_=1-.45*(1-c1)**1.4-.20*(1-c2); glow=fr*.9
    if low:
        # life on the leg: moss from the ground up, algae streaks under the rings, barnacles, pale old rings from suckers
        up=N[...,1]; hi=sst(5.4,.3,a+1.6*f1); fb=noise(Q,1.35,4,seed=121); wt=np.cos(t+2.2)*.5+.5; mo=sst(.10,.34,fb*.95+hi*.62+np.clip(up,-.3,1)*.42+wt*.22-.74-M.get('pad',0)*1.2)*hi; mo=mo*(1-.35*(1-c1))
        w=worley(Q,15.,123,.9); fl=.5+.5*noise(Q,24.,3,seed=125); mc=cmix(lin(V(.10,.24,.15)),lin(V(.52,.56,.16)),sst(.35,.85,fl+.5*noise(Q,2.2,2,seed=127))); mc=cmix(mc,lin(V(.05,.34,.33)),sst(-.05,.3,noise(Q,.9,3,seed=129))*.6)*(.45+.9*fl)[...,None]
        st=sst(.05,.5,noise(Q*V(6.5,.55,6.5),1.,3,seed=131))*sst(6.5,2.,a); col=col*(1-.24*st[...,None]*V(.8,1.1,1.0)); g_=sst(.0,.45,noise(Q*V(4.,.5,4.),1.,3,seed=133)+hi*.35-.25); col=cmix(col,lin(V(.24,.55,.45)),g_*.30)
        b1,bd,bi=speck(Q,11.,135,.42*1.,.34); clu=sst(.02,.26,noise(Q,1.05,3,seed=137)+.12*hi)*sst(.25,.9,a)*sst(6.6,4.6,a)*(1-M.get('pad',0)); on=(b1>0)*(bi/.42<clu); ang=noise(Q,60.,2,seed=139); ring=np.exp(-((bd-.50-.06*ang)/.20)**2)*on; hole=sst(.34,.18,bd)*on; body_=sst(1.0,.75,bd)*on
        sk,sd,si=speck(Q*V(1,.9,1),2.3,141,.10,.24); scar=np.exp(-((sd-.7)/.09)**2)*(si<.10)*(1-mo); col=cmix(col,lin(PALE)*.95,scar*.6)
        col=cmix(col,mc,mo); rough=mix(rough,.93,mo); ao_=ao_*(1-.45*mo*(1-fl)); col=cmix(col,lin(BARN)*(.72+.28*ang)[...,None],body_*.92); col=cmix(col,lin(V(.10,.07,.10)),hole); rough=mix(rough,.62,body_); ao_=ao_*(1-.7*hole)
        pad=M.get('pad',np.zeros_like(a)); pc=cmix(lin(V(.92,.62,.52)),lin(V(.95,.84,.72)),sst(-.3,.4,f2)); col=cmix(col,pc*(1-.35*(1-c2))[...,None],pad*.72*(1-body_)); rough=mix(rough,.36,pad*.8); so=sst(.05,-.5,up)*sst(.6,.1,a); col=cmix(col,lin(V(.70,.38,.36))*(1-.3*(1-c1))[...,None],so*.8)
        web=M.get('web',pad*0); col=cmix(col,lin(V(.84,.40,.33)),web*.35); wet=sst(.55,.0,a); rough=rough-.10*wet*(1-mo); col=col*(1-.22*wet)[...,None]
        D_=D_+mo*(.010+.016*fl)+ring*.016-hole*.012+body_*.007-scar*.003; glow=fr*(1-mo)*(1-body_)*.9
    return col,rough,ao_,glow,D_
def neck_paint(c,P,N,D_,M,a,t,mark):
    f1=noise(P,.38,4,seed=151); f2=noise(P,1.7,4,seed=153); f3=noise(P,8.,3,seed=155); thr=sst(.1,.8,np.cos(t)); ins=a*0
    col=cmix(lin(CREAM),lin(CORAL),sst(.0,.5,f1+.2*f2)*.65); col=cmix(col,lin(PALE),thr*.75); m=mark+.08*f3; pl=sst(.0,.2,m)*(1-thr*.8); edge=np.exp(-((m+.055)/.06)**2)*(1-thr*.75); col=cmix(col,lin(TEAL),edge*.62); MK=cmix(lin(V(.50,.16,.40)),lin(V(.05,.42,.48)),sst(-.1,.2,noise(P,.35,2,seed=109))); col=cmix(col,MK*(1+.3*f3)[...,None],pl*.84)
    bl=M['bell']; col=cmix(col,lin(V(.98,.62,.50)),bl*.75); col=cmix(col,lin(DEEP),sst(1.09,1.17,a)*.8)
    c1,c2=M['c1'],M['c2']; col=cmix(col,lin(V(.66,.36,.45)),(1-c1)*.42*(1-bl)); col=cmix(col,lin(V(.60,.84,.80)),sst(.05,.45,noise(P,.5,3,seed=158))*.5*(1-bl)); cav=(1-c1)*.4+(1-c2)*.3; col=col*(1-.45*cav*(1-bl*.7))[...,None]*(1+.1*f3)[...,None]; glow=sst(-.15,.35,noise(P*V(1,1,1),2.6,3,seed=157))*.35+.65*thr; return col,.42+.1*f2+.1*(1-c2),1-.4*(1-c1)**1.4,glow,D_
def body_paint(c,P,N,D_,M,a,t,mark):
    f1=noise(P,.32,4,seed=161); f2=noise(P,1.4,4,seed=163); f3=noise(P,7.,3,seed=165); bel=M['bel']; col=cmix(lin(CREAM),lin(CORAL),sst(-.1,.5,f1+.2*f2)*.75); col=cmix(col,lin(V(.98,.80,.72)),bel*.7); m=mark+.08*f3; pl=sst(.0,.2,m)*(1-bel*.6); col=cmix(col,lin(TEAL),np.exp(-((m+.055)/.06)**2)*.62*(1-bel*.5)); MK=cmix(lin(V(.50,.16,.40)),lin(V(.05,.42,.48)),sst(-.1,.2,noise(P,.35,2,seed=109))); col=cmix(col,MK*(1+.3*f3)[...,None],pl*.84)
    rim=sst(.62,.98,(P[...,0]/3.4)**2+(P[...,2]/4.9)**2); col=cmix(col,lin(V(1.0,.66,.58)),rim*.7); c1,c2=M['c1'],M['c2']; col=col*(1-.5*((1-c1)*.55+(1-c2)*.3))[...,None]*(1+.1*f3)[...,None]; return col,.48+.1*f2,1-.5*(1-c1)**1.4,bel*.3*0+0*a,D_
def run(c):
    x0,y0,w,h=[int(round(q*SCL)) for q in (c.x,c.y,c.w,c.h)]; pp=[(v,u,patch(c,v,u)) for cc,v,u in S if cc.k==c.k]; H=256; u=(np.arange(-1,w+1)+.5)/w; mg=mk[c.k]; U=np.clip(u,0,1) if False else u%1.0
    if AO is not None and c.k+'_0' in AO: aos=[AO[f'{c.k}_{i}'] for i in range(len(pp))]
    else: aos=None
    for r0 in range(0,h,H):
        JOB[0]+=1
        if JOB[0]%NP!=I: continue
        n=min(H,h-r0); v=np.clip((np.arange(r0-1,r0+n+1)+.5)/h,0,1); P0,N0=c.base(v,U); D0,M,a,t=relief(c,P0,N0,v,U,True); mark=upsample(mg,np.linspace(0,1,c.nr)[0]+c.row(v)/(c.nr-1)*(mg.shape[0]-1),U*(mg.shape[1]-1))[...,0]
        if c.k in ('low','legF','legB'): col,ro,ao_,gl,D_=leg_paint(c,P0,N0,D0,M,a,t,mark,c.k=='low')
        elif c.k=='neck': col,ro,ao_,gl,D_=neck_paint(c,P0,N0,D0,M,a,t,mark)
        else: col,ro,ao_,gl,D_=body_paint(c,P0,N0,D0,M,a,t,mark)
        if c.k=='neck': # lining of the bell: crimson with pale ribs, dark throat
            ri=c.row(v)-(int(D['nh'])+int(D['no'])-1); ins=sst(-6,14,ri)[:,None]*np.ones_like(a); dp=np.clip(ri/(c.nr-(int(D['nh'])+int(D['no']))),0,1)[:,None]*np.ones_like(a); rib=.5+.5*np.cos(t*34+noise(P0,2.,2,seed=171)*1.5); ic=cmix(lin(V(.95,.55,.38)),lin(V(.62,.10,.16)),sst(.0,.42,dp)); ic=cmix(ic,lin(PALE),rib*.35*(1-dp)); ic=cmix(ic,lin(V(.10,.03,.07)),sst(.40,.85,dp)); col=cmix(col,ic,ins); ro=mix(ro,.30,ins); gl=mix(gl,sst(.25,.7,dp),ins)
        Pd=P0+N0*D_[...,None]; du=Pd[1:-1,2:]-Pd[1:-1,:-2]; dv=Pd[2:,1:-1]-Pd[:-2,1:-1]; Nd=nrm(np.cross(dv,du)); G=np.zeros((n,w,3),np.float32); T=np.zeros_like(G); aov=np.ones((n,w)); vv=v[1:-1]; uu=u[1:-1]; Bw=pp[0][2]['w']
        for i,(pv,pu,p) in enumerate(pp):
            k=(vv>=pv[0])&(vv<=pv[-1]) if i==0 else (vv>pv[0])
            if not k.any(): continue
            r,q=lerp1((pv,pu),vv[k],uu); G[k]=bil(p['N'],r,q); T[k]=bil(p['T'],r,q)
            if aos is not None: aov[k]=bil(aos[i][...,None],r,q)[...,0]
        G=nrm(G); T=nrm(T-G*(T*G).sum(-1,keepdims=True)); Bt=np.cross(G,T)*Bw; ts=np.stack([(Nd*T).sum(-1),(Nd*Bt).sum(-1),np.maximum((Nd*G).sum(-1),.15)],-1); ts=nrm(ts)
        s=(slice(1,-1),slice(1,-1)); cc=np.clip(col[s],0,1)**(1/2.2); cc=cc*(.72+.28*aov[...,None]); sl=(slice(y0+r0,y0+r0+n),slice(x0,x0+w)); SRF['c'][sl]=(np.clip(cc,0,1)*255+.5).astype(np.uint8); SRF['n'][sl]=((ts*.5+.5)*255+.5).astype(np.uint8); SRF['o'][sl]=(np.clip(np.stack([np.clip(ao_[s],.12,1)*aov,np.clip(ro[s],.08,1),np.clip(gl[s],0,1)],-1),0,1)*255+.5).astype(np.uint8)
    print(c.k,round(time.time()-t0,1),'s',flush=True)
for k in (['low'] if which=='low' else ['legF','legB','neck','body']): run(C[k])
if which=='low' and I==0: # strip for the barnacle shells: ribs along the wall, dark inside
    y=int(3972*SCL); hh=W-y; x=np.linspace(0,1,W); yy=np.linspace(0,1,hh); X,Y=np.meshgrid(x,yy); q=np.stack([np.cos(X*2*np.pi*4)*6,np.sin(X*2*np.pi*4)*6,Y*4],-1); r=noise(q,3.,4,seed=181); rb=np.abs(np.sin(X*np.pi*96+r*1.5)); l=(.62+.3*rb+.35*r)*(1-.35*Y); cc=lin(BARN)*l[...,None]; cc=cmix(cc,lin(V(.55,.36,.42)),sst(.1,.5,noise(q,.8,3,seed=183))*.6); cc=cmix(cc,lin(V(.20,.36,.24)),sst(.55,1.,Y+.4*r)*.7); cc=np.where(X[...,None]>.962,lin(V(.09,.05,.08)),cc); SRF['c'][y:]=(np.clip(cc,0,1)**(1/2.2)*255).astype(np.uint8); SRF['o'][y:,:,1]=165; SRF['o'][y:,:,0]=(255*(1-.4*Y)).astype(np.uint8)
if which=='high' and I==0: # eye disc (front half of the ball, seen straight on) and a patch of lid skin
    q=lambda x:int(round(x*SCL)); n=q(520); Y,X=np.mgrid[0:n,0:n]; X=(X+.5)/n*2-1; Y=(Y+.5)/n*2-1; r=np.hypot(X,Y); an=np.arctan2(Y,X); fb=noise(np.stack([np.cos(an)*9,np.sin(an)*9,r*1.6],-1),1.,3,seed=191); c=cmix(lin(V(.10,.03,.09)),lin(V(.95,.60,.18)),sst(.74,.55,r)*np.clip(.75+.6*fb,0,1)); c=cmix(c,lin(V(.20,.75,.70)),np.exp(-((r-.56)/.07)**2)*.7); pu=sst(.03,-.03,(np.abs(X)/.46)**2.6+(np.abs(Y+.02)/.17)**2.2-1); c=cmix(c,lin(V(.012,.01,.02)),pu); c=cmix(c,lin(V(.30,.08,.16)),sst(.80,.95,r))
    s=(slice(q(1620),q(1620)+n),slice(q(2730),q(2730)+n)); SRF['c'][s]=(np.clip(c,0,1)**(1/2.2)*255).astype(np.uint8); SRF['n'][s]=(128,128,255); SRF['o'][s]=(255,14,0)
    s=(slice(q(2160),q(2160)+n),slice(q(2730),q(2730)+n)); w=noise(np.stack([X*1.2,Y*7,X*0],-1),1.,3,seed=193); f=sst(0,.16,np.abs(w)); c=cmix(lin(PLUM),lin(V(.93,.62,.55)),sst(-1,.2,Y))*(.6+.4*f)[...,None]; SRF['c'][s]=(np.clip(c,0,1)**(1/2.2)*255).astype(np.uint8); g=np.gradient(f,axis=0)*6; SRF['n'][s]=((nrm(np.stack([0*g,g,1+0*g],-1))*.5+.5)*255).astype(np.uint8); SRF['o'][s]=(235,90,0)
for z in SRF.values(): z.flush()
print('done',round(time.time()-t0,1))
