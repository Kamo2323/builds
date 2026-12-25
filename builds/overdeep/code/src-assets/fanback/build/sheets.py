# paints the fin sheet (2048), the eye (1024) and the teeth and claw sheet (1024 x 1024)
import cv2,sys; from parts import *
W=2048; lerp=lambda a,b,t: a+(b-a)*t; col=lambda *c: np.array(c,F); X=lambda q: q[...,None]
def nz(*c,oct=3,mode=0,seed=0):
    c=np.broadcast_arrays(*[np.asarray(q,F) for q in c]); p=np.stack([q.ravel() for q in c]+[np.zeros(c[0].size,F)]*(3-len(c)),1); return noise(p,1.,oct,mode=mode,seed=seed).reshape(c[0].shape)
save=lambda n,im,q=93: cv2.imwrite(TMP+'/'+n,np.clip(im[...,::-1] if im.shape[2]==3 else im[...,[2,1,0,3]],0,1).__mul__(255).__add__(.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,q,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420 if 'color' in n else cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444] if n.endswith('jpg') else [cv2.IMWRITE_PNG_COMPRESSION,6])
def nrmmap(h,px,py,s=1.):
    gx=cv2.Sobel(h,-1,1,0,ksize=3)/8/px*s; gy=cv2.Sobel(h,-1,0,1,ksize=3)/8/py*s; n=np.stack([-gx,gy,np.ones_like(h)],-1); return n/np.linalg.norm(n,axis=-1,keepdims=True)*.5+.5
CRIM,WINE,CREAM,PLUM=col(.560,.060,.055),col(.215,.028,.050),col(.860,.690,.520),col(.130,.050,.085)
def fins(m):
    R=spines(m); C=np.zeros((W,W,4),F); C[...,:3]=CRIM; N=np.zeros((W,W,3),F)+col(.5,.5,1); O=np.zeros((W,W,3),F)+col(1,.45,0); fins_={}
    for r in R: fins_.setdefault(r['fin'],[]).append(r)
    rg=np.random.default_rng(77)
    for fi,(fin,rs) in enumerate(fins_.items()):
        y0,hh,step=ATLAS[fin]; 
        for q in range(len(rs)-1):
            x0=(q+(8 if fin=='pec_R' else 0))*step; w=step; La,Lb=rs[q]['L'],rs[q+1]['L']; gx,gy=np.meshgrid(np.arange(w),np.arange(hh)); s=np.clip((gx-3+.5)/(w-6),0,1).astype(F); t=((hh-3-gy-.5)/(hh-6)).astype(F)
            rho=t*lerp(La,Lb,s); ph=(q+s)*1.0+fi*31; wid=np.linalg.norm(rs[q]['pts'][-1]-rs[q+1]['pts'][-1])*np.clip(t,.12,1)
            # how far the skin reaches between two rays, frayed
            lo=rg.uniform(.60,.74) if fin=='crest' else rg.uniform(.66,.80); e=lo+(.985-lo)*(1-s)**(3.2+rg.uniform(-1,1))+(.93-lo)*s**(5.5+rg.uniform(-1.5,1.5)); e=e+.060*nz(ph*5.5,seed=5)+.034*nz(ph*24,rho*9,oct=3,seed=6)+.016*nz(ph*70,rho*30,seed=7)
            sd=(e-t)*hh*.8
            for _ in range(rg.integers(1,4)):      # rips running down from the edge
                c=rg.uniform(.1,.9); dp=rg.uniform(.10,.42); ww=rg.uniform(.03,.10); u=np.clip((t-(lo-dp))/(dp+.08),0,1); xs=c+.07*nz(t*7+q*3.1,s*0+_,seed=8)+.02*nz(t*40+q,s*0,seed=9); sd=np.minimum(sd,np.where(t>lo-dp,(np.abs(s-xs)-ww*u**.8*(1+.5*nz(t*30,s*0+q,seed=10)))*w,99))
            hole=np.zeros_like(s)
            for _ in range(rg.poisson(2.2)):       # holes with a scarred rim
                c,h_,ra=rg.uniform(.12,.88),rg.uniform(.18,lo-.05),rg.uniform(3,13); dd=np.hypot((s-c)*w,(t-h_)*hh*.62)-ra*(1+.45*nz(s*9+_,t*30,seed=11)); sd=np.minimum(sd,dd); hole=np.maximum(hole,np.exp(-np.clip(dd,0,99)/2.6))
            a=np.clip(.5+sd/3.,0,1)
            # secondary rays that fork, and a net of veins
            fork=np.zeros_like(s); 
            for c0 in (.22,.5,.78): 
                sp=.035+.11*sst(.35,.8,t); wv=.018*nz(t*6+q*7,s*0+c0*9,seed=12)
                for g in (-1,1): fork=np.maximum(fork,np.exp(-((s-c0-wv-g*sp*sst(.30,.75,t))*w/lerp(2.3,1.2,t))**2))
            edge_r=np.exp(-(np.minimum(s,1-s)*w/3.2)**2); vn=nz(ph*7+.5*nz(ph*4,rho*8,seed=13),rho*20,oct=3,mode=1,seed=14); vein=sst(.86,.965,vn); fold=nz(ph*13,rho*5,oct=3,seed=15); seg=.5+.5*np.sin(rho*900+4*nz(ph*3,rho*5,seed=16))
            # lionfish bars on arcs around the fin root
            b=rho/.150+.30*nz(ph*1.7,rho*5,seed=17)+.10*nz(ph*9,rho*24,seed=18)+.10*np.abs(s-.5)*2+fi*.23; fr=b-np.floor(b); dark=sst(.30,.36,fr)*sst(.80,.72,fr); cr=np.exp(-((fr-.255)/.050)**2)+.85*np.exp(-((fr-.845)/.042)**2); cr=cr*sst(-.38,.05,nz(ph*6,rho*15,seed=19)); dots=sst(.36,.22,worley(np.stack([(ph*4.2).ravel(),(rho*26).ravel(),(ph*0).ravel()],1),1.,seed=20)[:,0].reshape(s.shape))*sst(.2,.0,dark)
            c=np.broadcast_to(CRIM,s.shape+(3,))*(1+X(.30*nz(ph*3,rho*9,seed=21))); c=lerp(c,WINE,X(dark*.88)); c=lerp(c,CREAM,X(np.clip(cr*.86,0,1))); c=lerp(c,WINE*1.15,X(dots*.5*(1-cr))); c=lerp(c,CREAM*.92,X(sst(.09,.0,e-t)*.50*sst(-.2,.3,nz(ph*18,rho*20,seed=22)))); c=lerp(c,PLUM,X(sst(.16,.0,t)*.85))
            c=lerp(c,c*.42,X(vein*.60*(1-cr*.5))); c=lerp(c,lerp(c*.60,CREAM*.55,X(cr)),X(fork*.62)); c=c*(1+X(.16*fold)); c=lerp(c,col(.36,.10,.09),X(hole*.6))
            hgt=.00055*vein+.0011*fork*(1+.25*seg)+.0016*edge_r+.0010*fold+.0006*hole; n=nrmmap(hgt,np.maximum(wid/w,.0002),(La+Lb)/2/hh); thin=np.clip(.94-.42*vein-.60*fork-.55*dark-.75*edge_r-.35*hole-.5*sst(.16,.0,t)+.05*fold,.04,1); ro=np.clip(.40+.10*fold-.10*fork+.08*dark,.18,.8); ao=np.clip(1-.35*sst(.10,.0,t)-.10*vein,0,1)
            sl=(slice(y0,y0+hh),slice(x0,x0+w)); C[sl]=np.concatenate([c,X(a)],-1); N[sl]=n; O[sl]=np.stack([ao,ro,thin],-1)
    y0,h=STRIP; l=h/11
    for k in range(22):
        c0,r0=(k//11)*1024,y0+int(round((k%11)*l)); r1=y0+int(round((k%11+1)*l)); gx,gy=np.meshgrid(np.arange(1024),np.arange(r1-r0)); t=((gx-4)/1016).astype(F); u=((gy+.5)/(r1-r0)).astype(F); an=u*2*np.pi; ca,sa=np.cos(an)*.6,np.sin(an)*.6; st=nz(ca*5,sa*5,t*3+k,oct=3,seed=30); b=t*5.6+.12*nz(ca*2,sa*2,t*9+k*3,seed=31)+k*.37; fr=b-np.floor(b)
        dark=sst(.42,.47,fr)*sst(.93,.88,fr); cr=np.exp(-((fr-.20)/.13)**2); c=lerp(np.broadcast_to(CRIM*.85,t.shape+(3,)),WINE*.85,X(dark)); c=lerp(c,CREAM*.96,X(cr*.88)); c=lerp(c,CREAM*.8+col(.05,.02,.02),X(sst(.86,1.,t)*.8)); c=lerp(c,PLUM,X(sst(.085,.02,t))); c=c*(1+X(.30*st)); c=c*(1-X(.22*sst(.45,.8,nz(ca*6,sa*6,t*60+k,seed=32))))
        if k==21: c=lerp(col(.30,.10,.13),col(.78,.50,.44),X(np.clip(t,0,1)**1.6))*(1+X(.25*st)); 
        hgt=.0004*st+.00022*nz(ca*9,sa*9,t*2.5,oct=2,mode=1,seed=33)+.00018*nz(ca*2,sa*2,t*85+k,seed=34); sl=(slice(r0,r1),slice(c0,c0+1024)); C[sl]=np.concatenate([c,X(np.ones_like(t))],-1); N[sl]=nrmmap(hgt,.8/1016,.034/(r1-r0)); O[sl]=np.stack([np.clip(1-.4*sst(.08,.0,t),0,1),np.clip(.34+.14*st,.15,.7),.10+.35*t**2],-1)
    O[...,2]=1-O[...,2]   # blue = thickness, 1 thick and opaque, 0 thin and lets the light through (the game reads it this way)
    save('fin_color.png',C); save('fin_normal.jpg',N,95); save('fin_orm.jpg',O,93)
def eye():
    S=1024; g=(np.arange(S)+.5)/S*2-1; x,y=np.meshgrid(g,-g); r=np.hypot(x,y); th=(np.minimum(r,1.2)**(1/.6)*np.pi*.72).astype(F); a=np.arctan2(y,x).astype(F); ca,sa=np.cos(a),np.sin(a); ex,ey=th*ca,th*sa; IR=1.02
    fib=nz(ca*16,sa*16,th*1.6,oct=4,mode=1,seed=1); fib2=nz(ca*38,sa*38,th*2.5,oct=3,mode=1,seed=2); blot=nz(ex*3.2,ey*3.2,oct=4,seed=3); cr=nz(ex*9,ey*9,oct=3,mode=1,seed=4); q=th/IR
    gold,amber,rust,pale=col(.92,.56,.085),col(.62,.27,.025),col(.23,.060,.012),col(1.,.83,.36)
    c=lerp(np.broadcast_to(gold,x.shape+(3,)),amber,X(np.clip(sst(.45,1.,q)*.8+.35*blot,0,1))); c=lerp(c,pale,X(sst(.55,.9,fib)*.45*sst(1.,.4,q))); c=lerp(c,rust,X(sst(.62,.95,fib2)*.40)); 
    # horizontal slit, wavy lower lip, pale halo round it
    hw=.60*(1-0*q); sl=.098*np.clip(1-(ex/hw)**2,0,1)**.55*(1+.05*np.sin(ex*17+.6)); pd=np.abs(ey+.012*np.cos(ex*4))-sl; pd=np.where(np.abs(ex)>hw,np.maximum(pd,np.abs(ex)-hw),pd); c=lerp(c,pale*1.02,X(np.exp(-np.clip(pd-.012,0,9)/.055)*.55)); c=lerp(c,rust*.35,X(sst(.040,.010,pd))); c=lerp(c,col(.004,.004,.006),X(sst(.012,-.004,pd)))
    lim=sst(.86,1.0,q); c=lerp(c,col(.050,.014,.012),X(lim*.94)); scl=sst(1.0,1.06,q); vs=nz(ca*9,sa*9,th*5,oct=4,mode=1,seed=5); sc=lerp(col(.10,.035,.035),col(.34,.030,.030),X(sst(.82,.97,vs))); c=lerp(c,sc,X(scl)); c=np.clip(c*(1+.12*X(blot))*X(lerp(1.,.42,sst(.10,.85,ey))),0,1)
    hgt=(.0010*fib+.0006*fib2-.0006*cr)*(1-scl)*sst(.0,.05,pd)-.0045*np.clip(1-(q)**2,0,1)*(1-scl); n=nrmmap(hgt.astype(F),.15/S,.15/S,.8); save('eye_color.jpg',c,95); save('eye_normal.jpg',n,94); save('eye_orm.jpg',np.stack([np.ones_like(th),lerp(.22,.12,scl),th*0],-1),92)
def teeth_sheet():
    S=1024; g=(np.arange(S)+.5)/S; x,y=np.meshgrid(g,1-g); C=np.zeros((S,S,3),F); H=np.zeros((S,S),F); O=np.zeros((S,S,3),F); u=(x%.5)*2; t=np.clip((y-.01)/.98,0,1).astype(F); a=u*2*np.pi*1.087; ca,sa=np.cos(a).astype(F),np.sin(a).astype(F); L=x<.5
    st=nz(ca*7,sa*7,t*1.5,oct=3,mode=1,seed=1); mo=nz(ca*1.6,sa*1.6,t*4,oct=4,seed=2); cr=nz(ca*4,sa*4,t*14,oct=3,mode=1,seed=3)
    c=lerp(col(.600,.440,.270),col(.800,.735,.600),X(sst(.02,.34,t))); c=lerp(c,col(.660,.700,.670),X(sst(.45,.95,t)*.85)); c=lerp(c,col(.33,.13,.09),X(sst(.12,.0,t)*.85)); c=c*(1+X(.14*mo)); c=lerp(c,c*col(.70,.55,.42),X(sst(.72,.95,st)*.30*(1-t))); c=lerp(c,c*.72,X(sst(.90,.98,cr)*.35)); h1=.00012*st+.00010*mo
    gr=nz(ca*2.2,sa*2.2,t*7,oct=4,seed=5); sc=nz(ca*11,sa*11,t*1.6,oct=3,mode=1,seed=6); d=lerp(col(.120,.070,.070),col(.052,.034,.040),X(sst(.05,.5,t))); d=lerp(d,col(.42,.33,.26),X(sst(.72,1.,t+.10*mo)*.80)); d=d*(1+X(.35*gr)); d=lerp(d,col(.34,.26,.21),X(sst(.80,.96,sc)*.45)); d=lerp(d,col(.26,.10,.10),X(sst(.10,.0,t)*.8)); h2=.0003*gr-.00016*sc
    C=np.where(X(L),c,d); H=np.where(L,h1,h2).astype(F); r=np.where(L,.16+.06*mo+.10*sst(.9,.98,cr),.34+.16*gr+.14*sst(.8,.95,sc)); O=np.stack([np.where(t<.12,.55+.45*t/.12,1.),r,t*0],-1); save('teeth_color.jpg',C,94); save('teeth_normal.jpg',nrmmap(H,.02/512,.05/S),93); save('teeth_orm.jpg',O,92)
if __name__=='__main__':
    m,_=build(); w=sys.argv[1:] or ['f','e','t']
    if 'f' in w: fins(m)
    if 'e' in w: eye()
    if 't' in w: teeth_sheet()
