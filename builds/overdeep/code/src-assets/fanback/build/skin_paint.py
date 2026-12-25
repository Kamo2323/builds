from fb import *; import cv2, time; from scipy.spatial import cKDTree
def lerp(a,b,t): return a+(b-a)*t
def run(K):
    RES=K.RES; log=K.log; m=K.m; info=K.info; SS=K.SS; V=K.V
    B=np.load(TMP+f'/base{RES}.npz'); k=B['k']; P=B['p']; Nn=B['n']; AO=B['ao']; cc=B['cc']; N=len(k); good=(Nn*B['nl']).sum(1)>.12; log('texels rejected (landed on the wrong side of a thin part)',int((~good).sum()))
    # ---------------- scale seeds, spread over the surface with a size field
    import os; cf=TMP+'/seeds.npz'; fresh=os.path.exists(cf) and os.path.getmtime(cf)>os.path.getmtime(TMP+'/low0.npz')
    d=np.load(TMP+'/low0.npz'); v=d['v']; f=d['f']; tr=v[f]; ar=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1); rg=np.random.default_rng(8); ns=1500000
    ti=rg.choice(len(f),ns,p=ar/ar.sum()); a,b=rg.random((2,ns)); q=a+b>1; a[q],b[q]=1-a[q],1-b[q]; sp=None if fresh else (tr[ti,0]+a[:,None]*(tr[ti,1]-tr[ti,0])+b[:,None]*(tr[ti,2]-tr[ti,0])).astype(F)
    def size(p,R):
        D=R['D']; wl=R['wl']; s=R['sa']; t=R['tau']; a=np.interp(s,[SS('tail'),SS('pelvis'),SS('spine_4'),SS('neck_2'),SS('head'),SS('head')+.15,SS('snout')],[.0042,.0082,.0100,.0080,.0062,.0046,.0036])*lerp(.55,1.12,sst(-.5,.7,D))
        b=np.interp(t,[0,1,2,3,4,5],[.0095,.0085,.0066,.0056,.0050,.0036]); return (lerp(a,b,wl)*(1+.22*noise(p,9.,2,seed=61))).astype(F)
    if not fresh:
        sp=sp[spatial(sp)]; sp,sn=m.project(sp,h=.002,steps=1,maxd=.004); R=K.region(sp,sn); sz=size(sp,R); o=rg.permutation(len(sp)); sp,sn,sz=sp[o],sn[o],sz[o]; keep=thin(sp,sz*.86); sc,sf,snn,sz=sp[keep],R['fl'][o][keep],sn[keep],sz[keep]; sf=nrm(sf+noise(sc,14.,2,seed=71)[:,None]*np.cross(snn,sf)*.8).astype(F); np.savez(cf,sc=sc,sf=sf,snn=snn,sz=sz)
    z=np.load(cf); sc,sf,snn,sz=[z[q] for q in ('sc','sf','snn','sz')]; log('scales',len(sc))
    sP,sW=K.scars(); sT=cKDTree(sP); gP,gR=K.photophores(); gT=cKDTree(gP); log('scar points',len(sP),'glow points',len(gP)); GC=K.MM.gillcut(info); TG=K.MM.tongue()
    H=np.zeros(N,F); C=np.zeros((N,3),np.float16); RO=np.zeros(N,np.float16); EM=np.zeros((N,3),np.float16); CH=1<<20
    col=lambda *c: np.array(c,F)
    for a in range(0,N,CH):
        s=slice(a,min(a+CH,N)); p=P[s]; n=Nn[s]; ao=AO[s]; R=K.region(p,n); wl,D,sa,tau,wi=R['wl'],R['D'],R['sa'],R['tau'],R['wi']; L,J,low,mi,edge,lip=K.mouthmask(p,n); ax=1-wl; X=lambda q:q[:,None]
        head=ax*sst(SS('head')-.06,SS('head')+.02,sa); neck=ax*sst(SS('spine_4')+.06,SS('neck_1'),sa)*(1-head); tail=ax*sst(SS('pelvis')-.05,SS('pelvis')-.22,sa); body=np.clip(ax-head-neck-tail,0,1)
        cum=R['cumL'][wi]; sl=np.zeros(len(p),F)
        for i in range(3): j=wi==i; sl[j]=np.interp(tau[j],np.arange(6),R['cumL'][i])
        jn=lambda j,w: wl*np.exp(-((sl-cum[:,j])/w)**2)
        shoulder,elbow,wrist,knuck=jn(1,.10),jn(2,.055),jn(3,.040),jn(4,.030); joint=np.clip(elbow*.9+wrist*.8+knuck*.6,0,1); toes=wl*sst(3.8,4.1,tau); lower=wl*sst(1.9,2.2,tau)
        out=n[:,0]*np.sign(p[:,0]); inner=wl*sst(.25,-.45,out)*(1-toes); belly=np.clip(ax*sst(-.12,-.70,D)*(1-head*.35)+inner*.75,0,1); back=np.clip(ax*sst(.05,.65,D)+wl*sst(-.2,.6,out)*sst(2.4,.8,tau)*.7,0,1)
        eyes=[(K.EYE,K.EYE_R)]+[(q[0],q[1]) for q in K.EYES2]; La=L*col(1,1,1); La[:,0]=np.abs(La[:,0]); de=np.minimum.reduce([(np.linalg.norm(La-q[0].astype(F),axis=1)-q[1])/(q[1]/.034)**.6 for q in eyes]); rim=np.exp(-np.maximum(de-.002,0)/.0055)*(L[:,2]>0); socket=sst(.0022,.0008,de)
        gd=GC.eval(p); gill=sst(.0040,.0004,gd)*neck; tong=sst(.004,.001,TG.eval(p))*mi; gumm=mi*(1-tong)*sst(.036,.024,edge); mi=np.maximum(mi,0)
        wet=np.clip(mi+rim*.9+gill,0,1)
        # ---- coordinates that follow the body: arc length and offset from the limb axis
        cx=np.stack([sa,R['ra'][:,0],R['ra'][:,1]],1); cl=np.stack([sl+5+wi*3,R['rl'][:,0],R['rl'][:,2]],1)
        def along(fs,fp,oct,mode,seed,warp=0):
            o=np.zeros(len(p),F); A=np.array([fs,fp,fp],F)
            for w,c in ((ax,cx),(wl,cl)):
                j=w>.004
                if j.any(): q=c[j]*A; q=q+noise(p[j],22.,2,seed=seed+5)[:,None]*warp if warp else q; o[j]+=w[j]*noise(q,1.,oct,mode=mode,seed=seed)
            return o
        big=noise(p,5.5,3,seed=1); mid=noise(p,19.,4,seed=2); fine=noise(p,75.,3,seed=3); micro=noise(p,260.,2,seed=4)
        # ---- height, metres
        soft=np.clip(belly*.95+joint*.75+rim*.9+wet+toes*.25*sst(.2,-.5,n[:,1]),0,1); S=scales(sc,sf,snn,sz,p); szf=size(p,R); sm=np.clip(1-soft,0,1)*np.clip(lerp(.85,.45,head)+.25*mid,0,1)*(1-gill)
        h=.0016*mid*(1-head*.5)+.0005*fine
        sh=S[:,0]; h=h+sm*szf*.155*(sh-.35)
        long_=along(7.,70.,4,1,11,.35); h=h-.0011*np.clip(long_-.30,0,1)**1.5*(1-wet)*(1-head*.6)*lerp(1,.6,back)*1.6      # creases that run with the body
        ring=along(95.,16.,3,1,13,.55); rm=np.clip(neck*(.35+.65*sst(.4,-.5,D))+joint*1.15+tail*.30+ax*belly*.45+shoulder*.25+knuck*.5,0,1.2)*(1-wet); h=h-.0026*rm*np.clip(ring-.25,0,1)**1.6    # folds across it
        rs=np.abs(np.sin(np.pi*(np.where(wl>.5,sl/.0105,sa/.021)+1.1*noise(p,26.,3,seed=15)))); h=h-.0017*np.clip(joint+neck*sst(.2,-.6,D)*.8,0,1)*(1-wet)*(1-rs)**2.4
        pl=worley(p,lerp(300.,470.,head)[:,None].astype(F),seed=21); pore=np.clip(1-pl[:,0]*2.1,0,1); h=h+lerp(.00016,.00010,head)*(sst(.02,.25,pl[:,1]-pl[:,0])-.5)*(1-sm*.6)*(1-mi*.7)            # pebbling of the soft skin
        vn=noise(p+.03*noise(p,9.,2,seed=33)[:,None],15.,3,mode=1,seed=31); vein=sst(.80,.93,vn)*np.clip(belly*.8+neck*.5+inner*.7+joint*.2+lower*.5,0,1)*(1-wet); h=h+.0011*vein
        wt=worley(p,np.float32(34.),seed=41); wart=sst(.42,.10,wt[:,0])*(wt[:,2]>.70)*np.clip(back*1.1+head*.55*sst(-.2,.3,D)-joint,0,1)*(1-wet); h=h+.0030*wart*(.5+.5*wt[:,2])
        dS,iS=sT.query(p,distance_upper_bound=.03,workers=6); bad=~np.isfinite(dS); iS[bad]=0; dS=np.where(bad,1.,dS).astype(F); w_=sW[iS].astype(F); u=dS/w_*(1+.30*noise(p,90.,2,seed=51)+.55*noise(p,28.,2,seed=52)); scar=sst(1.35,.55,u); rimS=np.exp(-((u-1.35)/.42)**2); h=h*(1-.85*scar)-.0022*scar+.0005*rimS+scar*.0010*(noise(p*col(1,3.2,1),130.,2,mode=1,seed=53)-.5)
        dG,iG=gT.query(p,distance_upper_bound=.02,workers=6); bg=~np.isfinite(dG); iG[bg]=0; gr=np.where(bg,9.,dG/gR[iG]).astype(F)*(1+.18*fine); core=sst(1.0,.55,gr); halo=np.exp(-np.maximum(gr-.8,0)*1.1); ringG=np.exp(-((gr-1.35)/.33)**2); h=h+gR[iG].astype(F)*(.32*core+.26*ringG)*(~bg)
        # mouth: palate rugae come from the sculpture, here only slick lumps; tongue papillae
        tp=worley(p,np.float32(330.),seed=43); h=h*(1-mi*.75)+mi*(.0007*noise(p,60.,3,seed=44)+tong*.0006*sst(.5,.15,tp[:,0]))
        h=h*(1-socket*.9)
        H[s]=h
        # ---- colour, in display space
        plum,bronze,wine,rose,cream,black=col(.225,.095,.185),col(.480,.300,.135),col(.430,.085,.130),col(.760,.455,.420),col(.850,.715,.580),col(.070,.030,.055)
        c=lerp(plum,bronze,X(sst(-.12,.42,big+.55*mid))*.85); c=lerp(c,wine,X(np.clip(sst(.55,-.25,D)*ax*.75+wl*.45*sst(1.4,2.6,tau)+.25*sst(.0,.5,mid),0,.9)))
        # lionfish bars: broad wine bars with thin cream edges, broken up
        ph=np.where(wl>.5,sl/.085,sa/np.interp(sa,[0,SS('pelvis'),SS('spine_4'),SS('head'),SS('snout')],[.075,.120,.150,.125,.110])); ph=ph+(.62+.55*head)*noise(p,6.5,3,seed=81)+.16*noise(p,30.,2,seed=82)+D*.35*ax; fr=ph-np.floor(ph); tri_=np.abs(fr-.5)*2; bar=sst(.38,.52,tri_); line=np.exp(-((tri_-.42)/.085)**2)*sst(-.32,.12,noise(p,17.,3,seed=83)); bs=np.clip(tail*.9+lower*.95+wl*.55+neck*.70+head*.50*sst(.95,.55,D)+body*(.30+.40*sst(.35,-.2,D)),0,1)*(1-belly*.55)
        c=lerp(c,c*col(.50,.38,.44),X(bar*bs*.85)); c=lerp(c,cream*lerp(1.,.80,X(back)),X(line*bs*.62))
        # irregular dark blotches with a worn pale edge
        bl=worley(p+.035*np.stack([noise(p,13.,2,seed=91),noise(p,13.,2,seed=92),noise(p,13.,2,seed=93)],1),np.float32(15.),seed=94); bq=bl[:,0]+.18*mid; spot=sst(.36,.28,bq)*(bl[:,2]>.40)*(1-lower*.6)*(1-head*.4); ed=np.exp(-((bq-.385)/.045)**2)*(bl[:,2]>.40); c=lerp(c,black+wine*.12,X(spot*.72*(1-belly*.7))); c=lerp(c,bronze*1.45+col(.05,.03,.01),X(ed*.20*(1-lower*.7)*(1-belly)))
        bc=lerp(rose,cream,X(sst(-.25,.45,mid+.4*big))*.55); bc=lerp(bc,wine*1.35,X(sst(.05,.5,noise(p,42.,4,seed=95)))*.38); c=lerp(c,bc,X(belly*.86*(1-.35*spot)))
        c=lerp(c,rose*.80+wine*.18,X(np.clip(joint*.38,0,1)))
        # scale by scale variation, dark seams, worn tips with a bronze sheen
        jit=S[:,2]-.5; c=c*(1+X(sm*(.50*jit)))+X(sm*sst(.62,.95,S[:,2]))*col(.055,.036,.012); c=c*(1-X(sm*.50*sst(.28,.02,S[:,1]))); tip=sm*sst(.45,.95,S[:,0])*sst(.1,.8,S[:,3]); c=lerp(c,c*1.35+col(.060,.040,.022),X(tip*.55))
        c=c*(1+X(.20*fine+.14*micro)); c=lerp(c,c*col(.78,.62,.80)+col(.0,.008,.022),X(vein*.55)); c=c*(1-X(.32*rm*np.clip(ring-.25,0,1)*(1-wet))); c=c*(1-X(.18*(1-sm)*pore*(1-mi)))
        c=lerp(c,black*1.2,X(toes*sst(4.35,4.95,tau)*.62)); c=lerp(c,c*.55+bronze*.12,X(wart*.6))
        c=lerp(c,rose*.86+col(.03,.02,.03),X(scar*(.42+.22*sst(-.3,.3,fine)))); c=lerp(c,wine*.55,X(rimS*.45)); c=lerp(c,black,X(np.clip(ringG*.75,0,1)*(~bg))); c=lerp(c,col(.10,.46,.50),X(core))
        # lips, gums, tongue, throat, eyelids, gills
        lipm=np.exp(-(lip/.0095)**2)*head; c=lerp(c,black*1.5+wine*.25,X(lipm*.72)); gc=lerp(col(.235,.050,.075),col(.52,.155,.175),X(sst(.004,.022,edge)*sst(-.3,.4,mid+.5*fine))); pal=lerp(col(.36,.115,.135),col(.17,.040,.065),X(sst(.10,-.03,L[:,2]))); tc=lerp(col(.50,.185,.205),col(.27,.085,.135),X(sst(-.1,.45,noise(p,34.,3,seed=96)))); mc=lerp(pal,gc,X(gumm)); mc=lerp(mc,tc,X(tong)); mc=lerp(mc,mc*col(.75,.45,.62),X(sst(.86,.97,noise(p,55.,3,mode=1,seed=97))*.6)); c=lerp(c,mc,X(mi))
        c=lerp(c,black*.85+col(.012,.0,.004),X(rim*.86)); c=lerp(c,col(.20,.035,.055),X(gill*.92)); 
        c=c*X(.60+.40*sst(.30,.92,ao)); c=c*lerp(1.,.72,X(sst(-.0012,-.0040,h)))
        C[s]=np.clip(c,.012,.95)
        # ---- roughness: wet ridges, matt folds
        cav=np.clip(h/.0011,-1,1); r=.50-.115*cav-.10*tip+.08*sm*sst(.30,.04,S[:,1])+.09*mid+.07*fine+.10*joint+.05*belly; wp=sst(-.02,.38,noise(p,7.,4,seed=99)+.18*n[:,1]); r=r-wp*.17; r=lerp(r,.42,scar*.8); r=lerp(r,.17+.07*fine,mi); r=lerp(r,.16,rim*.85); r=lerp(r,.14,gill); r=lerp(r,.24,lipm*.7); r=lerp(r,.15,core)
        RO[s]=np.clip(r+(1-ao)*.12*(1-wet),.10,.92)
        gl=gill*sst(.50,.12,ao)*(.35+.65*sst(-.25,.35,noise(p*col(.5,1.6,.5),210.,3,seed=98))); on=.35+.65*((iG*7919%97)/97.); e=X(gl*.50)*col(.08,.80,.92)+X((core*on+.10*halo*on*(gr<3.2))*(~bg))*col(.05,.80,.95); EM[s]=np.clip(e,0,1)
        log('painted',min(a+CH,N),'/',N)
    # ---------------- height gradient -> normal, in the sheet, one sided at island borders
    idx=np.full(RES*RES,-1,np.int32); idx[k[good]]=np.arange(N,dtype=np.int32)[good]; g=np.empty((N,3),F)
    for a in range(0,N,CH):
        s=slice(a,min(a+CH,N)); kk=k[s]; me=np.arange(s.start,s.stop); x=kk%RES; y=kk//RES
        def df(ox,oy):
            def nb(sg): 
                xx,yy=x+sg*ox,y+sg*oy; ok=(xx>=0)&(xx<RES)&(yy>=0)&(yy<RES); j=np.where(ok,idx[np.clip(yy,0,RES-1)*RES+np.clip(xx,0,RES-1)],-1); return np.where((j>=0)&(cc[j]==cc[s]),j,me)
            i,j=nb(1),nb(-1); return P[i]-P[j],H[i]-H[j]
        Pu,hu=df(1,0); Pv,hv=df(0,1); n=Nn[s]; Pu=Pu-n*(Pu*n).sum(1,keepdims=True); Pv=Pv-n*(Pv*n).sum(1,keepdims=True); E=(Pu*Pu).sum(1); G=(Pv*Pv).sum(1); Fm=(Pu*Pv).sum(1); dt=np.maximum(E*G-Fm*Fm,1e-18+.02*E*G); A=(G*hu-Fm*hv)/dt; B_=(E*hv-Fm*hu)/dt
        q=Pu*A[:,None]+Pv*B_[:,None]; l=np.linalg.norm(q,axis=1,keepdims=True); q=q*np.minimum(1,1.6/np.maximum(l,1e-6)); g[s]=nrm(n-q)
    log('normals')
    nl,tl,sg=B['nl'],B['tl'],B['sg']; tl=nrm(tl-nl*(tl*nl).sum(1,keepdims=True)).astype(F); bt=np.cross(nl,tl)*sg[:,None]; T=np.stack([(g*tl).sum(1),(g*bt).sum(1),np.maximum((g*nl).sum(1),.05)],1); T=nrm(T).astype(F)
    # fine occlusion from the height itself
    him=np.zeros(RES*RES,F); him[k]=H; wim=np.zeros(RES*RES,F); wim[k]=1; sg_=RES/4096*7; bl=lambda q:cv2.GaussianBlur(q.reshape(RES,RES),(0,0),sg_).ravel()[k]; cavity=np.clip((H-bl(him)/np.maximum(bl(wim),1e-3))/.0010,-1,1); del him,wim
    ao2=np.clip(AO*(1+.30*np.minimum(cavity,0)),0,1); C=C.astype(F)*(1+.16*cavity[:,None]); 
    def sheet(vals,fill):
        im=np.zeros((RES*RES,3),F); im[k[good]]=vals[good]; w=np.zeros(RES*RES,F); w[k[good]]=1; L=[(im.reshape(RES,RES,3),w.reshape(RES,RES))]
        while L[-1][0].shape[0]>4:      # every empty texel takes the colour of what lies around it, so mip maps and rejected texels stay clean
            a,b=L[-1]; q=a.shape[0]//2; b2=cv2.resize(b,(q,q),interpolation=cv2.INTER_AREA); a2=cv2.resize(a*b[...,None],(q,q),interpolation=cv2.INTER_AREA)/np.maximum(b2,1e-6)[...,None]; L.append((a2,np.minimum(b2*4,1.)))
        o=L[-1][0]
        for a,b in L[-2::-1]: o=cv2.resize(o,(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR); o=a*b[...,None]+o*(1-b[...,None])
        return o
    wr=lambda n,im,q=93: cv2.imwrite(TMP+f'/{n}.jpg' if q else TMP+f'/{n}.png',np.clip(im[...,::-1]*255+.5,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,q,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444 if n!='skin_color' else cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420] if q else [])
    wr('skin_color',sheet(C,(.25,.12,.14)),94); wr('skin_normal',sheet(T*.5+.5,(.5,.5,1.)),92); wr('skin_orm',sheet(np.stack([ao2,RO.astype(F),RO.astype(F)*0],1),(1,.5,0)),90); e=sheet(EM.astype(F),(0,0,0)); wr('skin_emit',cv2.resize(e,(2048,2048),interpolation=cv2.INTER_AREA) if RES>2048 else e,93); log('sheets written')
