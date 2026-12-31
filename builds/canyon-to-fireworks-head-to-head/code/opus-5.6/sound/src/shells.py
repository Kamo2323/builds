# the fireworks: every shell and comet of the film at its own burst time, distance and direction. Real close booms, a modelled shock, falling sparks, and the bay that answers
from dsp import *
CLIPS=((455453,3.57,1.5),(376660,.15,1.3),(325668,1.61,1.5),(422079,.012,1.3),(552699,.09,1.6),(394174,.0,1.0))
def onset(x): e=np.abs(x).max(1); i=int(np.argmax(e>.25*e.max())); return max(0,i-24)
def clip(i,rate,n):
    r,a,l=CLIPS[i]; s=rec(r,max(0,a-.05),a+l); s=s[onset(s):]; s=np.stack([np.interp(np.arange(n)*rate,np.arange(len(s)),s[:,c],right=0) for c in (0,1)],1); t=np.arange(n)/SR; s=s*np.exp(-t/.42)[:,None]*(1-sm(.75,1.1,t))[:,None]; return (s/np.abs(s).max()).astype('f4')
SP={'peony':(.16,.75,420,.55),'chrys':(.10,1.25,900,.9),'brocade':(.08,1.7,1500,1.25),'palm':(.10,1.5,700,1.1),'pistil':(.06,.9,900,.8)}    # start, length, sparks a second, level
def pops(r,p,am,w,n):                     # single cracks, each with one of six small bodies, so no pitch builds up
    o=np.zeros((n,2),'f4'); q=np.arange(400); b=r.integers(0,6,len(p))
    for j,(fc,dc) in enumerate(((1300,.0011),(2100,.0007),(3300,.0005),(5000,.00035),(7400,.00025),(10500,.00018))):
        d=np.zeros((n,2),'f4'); i=b==j; np.add.at(d[:,0],p[i],am[i]*np.sqrt(1-w[i])); np.add.at(d[:,1],p[i],am[i]*np.sqrt(1+w[i])); ir=np.exp(-q/(dc*SR))*(np.cos(2*np.pi*fc*q/SR)*.45+noise(int(fc)+j,400)*.8); ir/=np.sqrt((ir**2).sum()); o+=conv(d,ir.astype('f4')[:,None])*(1.35,1.2,1.0,.72,.42,.20)[j]
    return o
def sparks(seed,kind,n):                  # falling sparks: thousands of tiny cracks over a soft fizz
    a,l,den,lv=SP[kind]; t=np.arange(n)/SR; e=sm(a*.3,a+.18,t)*np.exp(-np.maximum(0,t-a-.18)/(l*.42))*(1-sm(l*1.1,l*1.6,t)); r=rng(seed); p=np.flatnonzero(r.random(n)<den*e/SR); am=np.minimum(r.pareto(1.9,len(p))+.25,7)*r.choice([-1,1],len(p)); w=r.uniform(-.9,.9,len(p)); c=filt(pops(r,p,am,w,n),bp(900,13500,1)); f=noise(seed+3,n,bp(1500,6500,1),2)*e[:,None]; return norm(c)*lv+norm(f)*lv*.33
def burst(i,s,n=int(2.6*SR),big=False):
    t=np.arange(n)/SR; r=rng(700+i); seed=720+i*10
    a=clip(i%6,.82+.30*r.random(),n); b=clip((i*5+2)%6,.9+.3*r.random(),n)
    z=noise(seed,n,lambda f:(f/700)**-.5*bp(130,13000,1)(f),2); z=z/np.abs(z).max(); cr=z*np.exp(-t/.018)[:,None]*1.5+z[::-1]*np.exp(-t/.075)[:,None]*.6
    f=44+95*np.exp(-t/.045); th=np.tanh(np.sin(2*np.pi*np.cumsum(f)/SR)*2.0)*np.minimum(1,t/.0015)*np.exp(-t/.20)
    hit=np.tanh((a*1.1+b*.6+cr*.95+th[:,None]*.62)*1.25)*np.minimum(1,t/.0006)[:,None]*(1+.7*np.exp(-t/.05))[:,None]; sp=sparks(seed+5,s['kind'],n)
    tr=np.array(s['tr'] if s['tr'] else [[s['dist'],s['az']]],'f8'); tt=np.arange(len(tr))*.05; d=np.interp(t,tt,tr[:,0]); x=np.sin(np.radians(np.interp(t,tt,np.degrees(np.unwrap(np.radians(tr[:,1])))))); d0=tr[0,0]
    cut=float(np.clip(15500*(210/d0)**.85,1500,15500)); behind=abs(tr[0,1])>95; cut*=.6 if behind else 1; g=(210/max(d0,90))**.80*np.clip(s['I'],.8,1.5)**.35*(.8 if behind else 1)
    hit=filt(hit,lp(cut,1)); sp=filt(sp,lp(min(15500,cut*1.3),1))
    spg=(210/np.maximum(d,60))**.95*np.clip(s['I'],.8,1.5)**.3*.115                                      # the sparks follow the shell as it goes past
    wd=lambda y,x_:(y*.45+pan(y.mean(1),x_,.92)*.62)
    return wd(hit,np.full(n,x[0]*.85))*g,wd(sp,x)*spg[:,None]
def comet(i,f):                           # a gold comet from a barge: thump, then a rising hiss that is loudest where the jet passes it
    n=int(1.7*SR); t=np.arange(n)/SR; tr=np.array(f['tr'],'f8'); tt=np.arange(len(tr))*.05; d=np.interp(t,tt,tr[:,0]); x=np.sin(np.radians(np.interp(t,tt,np.degrees(np.unwrap(np.radians(tr[:,1]))))))
    fr=70+60*np.exp(-t/.02); th=np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-t/.07)*.5+noise(900+i,n,bp(200,2600,1))*np.exp(-t/.02)*.5; fz=norm(noise(930+i,n,bp(1300,9000,1)))*(1+.5*lfo(950+i,38,n))*sm(0,.12,t)*(1-sm(1.15,1.6,t)); return pan(th*(200/max(f['d0'],80))**.8*.42,float(x[0]))+pan(fz*(60/np.maximum(d,40))**1.15*.085,x)
def make():
    H=np.zeros((N,2),'f4'); S=np.zeros((N,2),'f4'); K=np.zeros((N,2),'f4'); far=np.zeros((N,2),'f4')
    for i,s in enumerate(EV_['shells']):
        if s['t']>=LAST-.001: continue                                                                    # the last burst has its own sound
        h,p=burst(i,s); (far if s['t']<14.7 else H)[:]+=put(h,s['t']); S+=put(p,s['t'])
    for i,f in enumerate(EV_['fans']): K+=put(comet(i,f),f['t'])
    # the bay answers: a long dark hall, and the hills one second later
    dry=H+far+S*.35; wet=conv(dry,hall(801,2.8,.03,110,4600,.5)); hill=np.zeros((N,2),'f4')
    for d,a,b in ((.62,.30,.12),(.94,.10,.28),(1.37,.16,.10)): k=int(d*SR); hill[k:]+=filt(H+far*1.5,bp(110,1500,1))[:-k]*np.array([a,b],'f4')
    return {'near':H,'far':far*1.25,'sparks':S,'comets':K,'bay':wet*.34+hill*.8}
def last():
    # the last burst, from its first frame at 19.42 s. Light fills the picture at 19.6 to 19.8 s, so the sparks swell there
    n=int(.58*SR); t=np.arange(n)/SR; o=np.zeros((n,2)); m=int(2.6*SR)
    for i,(rt,g) in enumerate(((.78,1.),(.84,1.),(.92,1.05),(.9,.6),(.8,.7),(1.,.5))): o+=clip(i,rt,m)[:n]*g*[[1.15,.85],[.85,1.15]][i%2]
    z=noise(861,n,lambda f:(f/500)**-.5*bp(90,14000,1)(f),2); z=z/np.abs(z).max(); f=46+150*np.exp(-t/.07); sub=np.tanh(np.sin(2*np.pi*np.cumsum(f)/SR)*2.6)*np.minimum(1,t/.0015)*np.exp(-t/.36)
    k=np.sin(2*np.pi*np.cumsum(70+380*np.exp(-t/.022))/SR)*np.exp(-t/.09); cr=z*np.exp(-t/.03)[:,None]*2+z[::-1]*np.exp(-t/.16)[:,None]*1.0
    o=filt(o.astype('f4'),bell(1000,10,1.1)); hit=np.tanh((o*.62+cr*.8+(sub*.9+k*.6)[:,None])*1.7)*np.minimum(1,t/.0006)[:,None]
    r=rng(866); e=sm(.02,.22,t); p=np.flatnonzero(r.random(n)<7000*e/SR); am=np.minimum(r.pareto(1.8,len(p))+.25,7)*r.choice([-1,1],len(p)); w=r.uniform(-1,1,len(p)); c=norm(filt(pops(r,p,am,w,n),bp(900,14000,1)))
    wet=conv(hit.astype('f4'),hall(868,1.6,.012,90,6000,.6)[:n]); y=hit*.95+wet*.55+c*e[:,None]*.17
    i=max(range(len(EV_['shells'])),key=lambda i:EV_['shells'][i]['t']); s=EV_['shells'][i]; h,_=burst(i,dict(s,I=1.5)); h=h/np.abs(h).max()      # the small cyan shell that opens behind the jet at 19.60 s
    return put(y.astype('f4'),LAST)+put(h[:int((20-s['t'])*SR)],s['t'])*.85
