"""Sound effects for the night train: public domain and CC0 recordings (audio/real/sources.json), clips from Lyria 4, and a little noise and low rumble, all placed from the real camera path.
uv run --with numpy --with scipy python tools/sfx.py      writes audio/sfx/*.wav (48 kHz stereo float stems) and audio/sfx.wav"""
import json,pathlib,numpy as np
from scipy.signal import butter,sosfilt,fftconvolve,resample
from scipy.io import wavfile
root=pathlib.Path(__file__).resolve().parent.parent;SR=48000;END=58.0;N=int(SR*END);T=np.arange(N)/SR;rng=np.random.default_rng(15)
DOOR=[15,22.5,30,37.5];EXIT=45.0;WIN=7.5;BEAT=.625
P=np.array(json.loads((root/'audio/path.json').read_text()));PT=np.arange(len(P))/100
cam=np.stack([np.interp(T,PT,P[:,i]) for i in range(3)],1);tgt=np.stack([np.interp(T,PT,P[:,i]) for i in range(3,6)],1)
f=tgt-cam;fl=np.hypot(f[:,0],f[:,1])+1e-6;right=np.stack([-f[:,1]/fl,f[:,0]/fl],1)
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
db=lambda x:10**(x/20)
def flt(x,lo=None,hi=None,o=2):
    if lo and hi:s=butter(o,[lo,min(hi,SR*.49)],'band',fs=SR,output='sos')
    elif lo:s=butter(o,lo,'high',fs=SR,output='sos')
    else:s=butter(o,min(hi,SR*.49),'low',fs=SR,output='sos')
    return sosfilt(s,x,axis=0)
noise=lambda n:rng.standard_normal(n)
def st(x,width=1.,pan=0.):
    """two decorrelated channels when x is a pair, otherwise a constant power pan"""
    a=(np.clip(pan,-1,1)+1)*np.pi/4;return np.stack([x*np.cos(a),x*np.sin(a)],-1)*1.2
def wide(n,lo=None,hi=None,o=2,corr=.3):
    c=noise(n);return np.stack([flt(noise(n)*(1-corr)+c*corr,lo,hi,o),flt(noise(n)*(1-corr)+c*corr,lo,hi,o)],-1)
def norm(x):return x/(np.sqrt((x**2).mean())+1e-9)
def put(buf,x,t,g=1.):
    i=int(round(t*SR))
    if i<0:x=x[-i:];i=0
    n=min(len(x),len(buf)-i)
    if n>0:buf[i:i+n]+=x[:n]*g
def ir(sec,lo=200,hi=6000,pre=.01,dens=1.,seed=3):
    r=np.random.default_rng(seed);n=int(sec*SR);t=np.arange(n)/SR;x=r.standard_normal((n,2))
    if dens<1:x*=(r.random((n,1))<dens)/np.sqrt(dens)
    x=flt(x,lo,hi)*np.exp(-t*6.9/sec)[:,None];x*=ss(0,.004,t)[:,None];x=np.concatenate([np.zeros((int(pre*SR),2)),x]);return x/np.sqrt((x**2).sum(0).mean())
conv=lambda x,h:np.stack([fftconvolve(x[:,i],h[:,i])[:len(x)] for i in(0,1)],-1)
def slow(rate,lo=0.,hi=1.):
    k=int(END*rate)+4;v=rng.random(k);return lo+(hi-lo)*np.interp(T*rate,np.arange(k),v)
def where(pos,ref=6.,p=1.):
    """gain and pan of a point at fixed track coordinates relative to the engine front"""
    d=np.asarray(pos)-cam;l=np.sqrt((d**2).sum(1));return np.minimum(1.,(ref/np.maximum(l,.5))**p),(d[:,0]*right[:,0]+d[:,1]*right[:,1])/np.maximum(l,2.),l
S={}
W_={};SLIDE=(2.15,3.2)
def real(name,a=0.,b=None,ratio=1.,fi=.004,fo=.03,g=1.):
    """part of a recording, played at `ratio` times its speed"""
    if name not in W_:r,x=wavfile.read(root/f'audio/real/wav/{name}.wav');W_[name]=x.astype(np.float64)/32768
    x=W_[name][int(a*SR):int(b*SR) if b else None]
    if abs(ratio-1)>1e-3:x=resample(x,int(len(x)/ratio))
    if len(x)<3*SR:x=x/(np.abs(x).max()+1e-9)
    u=np.arange(len(x))/SR;return x*(ss(0,fi,u)*(1-ss(len(x)/SR-fo,len(x)/SR,u)))[:,None]*g
def mono(x,pan=0.):return st(x.mean(1),1,pan)
CLIPS=[('4-sounds',.85,8.85,.0,.55,.02,1.6,None),('8-ocean',.2,7.5,22.25,.85,.8,1.2,None),('8-ocean',16.0,19.5,25.75,1.5,.5,1.0,420)]
out=1-ss(WIN-.10,WIN+.45,T)+ss(EXIT-.15,EXIT+.5,T)                     # 1 outdoors, 0 in the carriages
inside=1-np.clip(out,0,1)
zone=[ss(WIN-.1,WIN+.4,T)*(1-ss(DOOR[0]-1.5,DOOR[0]-.9,T))]+[ss(DOOR[i]-.55,DOOR[i]+.35,T)*(1-ss((DOOR[i+1] if i<3 else 99)-1.5,(DOOR[i+1] if i<3 else 99)-.9,T)) for i in range(4)]
zone[4]=zone[4]*(1-ss(EXIT-.2,EXIT+.5,T))
gang=sum(ss(d-1.75,d-1.2,T)*(1-ss(d-.35,d+.45,T)) for d in DOOR)
valley=ir(3.4,180,2600,.09,.02,5);hall=ir(3.8,160,5200,.028,1,6);deep=ir(4.5,60,1500,.03,1,7);room=ir(.42,220,7000,.004,1,8);glassy=ir(1.3,350,9000,.008,1,9)
# ---- 1 engine: four exhaust beats to each turn of the wheels, three to each beat of the music
ch=np.zeros(N);body=np.zeros(N);CH=BEAT/3
for i in range(int(END/CH)+1):
    t=i*CH+rng.normal(0,.0016);n=int(.34*SR);u=np.arange(n)/SR;a=[1.,.70,.86,.66][i%4]*rng.uniform(.9,1.1)
    e=(1-np.exp(-u/.006))*np.exp(-u/.072)+.22*np.exp(-u/.17)*(1-np.exp(-u/.03))
    x=noise(n);c=rng.uniform(.9,1.12);w=flt(x,140*c,900*c)*1.5+flt(x,900*c,3800*c)*.55+flt(x,3800,9000)*.12
    put(ch,w*e,t,a);put(body,np.sin(2*np.pi*(52*u+26*.03*(1-np.exp(-u/.03))))*np.exp(-u/.075)*(1-np.exp(-u/.004)),t,a)
g,pan,l=where([-2.62,0,4.6],13.,.95);near=np.clip(g,0,1)
far=flt(ch,None,700);eng=st(ch*near+far*(1-near)*.8,1,pan*.8)*(g*out)[:,None]+st(flt(body,None,160)*g*out*1.9,1,pan*.25)
hiss=flt(noise(N),2600,9500)*(.35+.65*np.interp((T/CH)%1,[0,.12,.6,1],[1,.8,.25,.35]));g2,p2,_=where([-3.,1.3,1.2],5.,1.35);eng+=st(hiss*g2*out*.20,1,p2*.9)
# rods and valve gear: small ringing hits of iron
rod=np.zeros(N)
for i in range(int(END/(CH*2))+1):
    n=int(.22*SR);u=np.arange(n)/SR;x=sum(np.exp(-u*k)*np.sin(2*np.pi*q*rng.uniform(.99,1.01)*u)*a for q,k,a in[(410,38,.9),(978,52,.6),(1710,70,.45),(2890,95,.3),(4300,130,.16)]);put(rod,x,i*CH*2+.05,rng.uniform(.6,1))
g3,p3,_=where([-6.,1.1,.9],5.,1.5);eng+=st(rod*g3*out*.30,1,p3*.9)
lo=flt(eng,None,170)
rec=np.zeros((N,2));put(rec,real('steam-engine',36.9,45.35,1.066,.02,.9),0.,1.);put(rec,real('steam-engine',22.,38.,1.155,.5,2.),44.9,1.)
g,pan,l=where([-2.62,0,4.6],12.,.95);rf=flt(rec,None,1500);nr=np.clip(g*1.25,0,1)[:,None];r2=(rec*nr+rf*(1-nr))*(g*out)[:,None];a_=(np.clip(pan*.7,-1,1)+1)*np.pi/4;r2=np.stack([r2[:,0]*np.cos(a_),r2[:,1]*np.sin(a_)],-1)*1.25
S['engine']=(lo*.30+(r2+conv(flt(r2,None,2600),valley)*.10)*.85)*(1-.35*ss(3.2,4.2,T)*(1-ss(40,44,T))+.8*ss(45,47,T))[:,None]
# ---- 2 whistle: steam noise squeezed through narrow pipes, with the real Doppler shift of the passing engine
F4=349.23;nt=lambda s:F4*2**(s/12)
def blast(dur): # attack and release of one real steam whistle, lowered 8 percent so its three notes are A flat, C and F
    q=.922;return flt(real('whistle',12.95-dur*q,14.7,q,.07,.6),260,None) # cut where the pitch is steady
g,pan,l=where([-5.2,0,4.4],15.,.62);w=np.zeros((N,2))
for t0,dur,a in((.10,.32,.9),(.92,1.25,1.),(47.35,.30,1.),(48.1,1.5,1.)):put(w,blast(dur),t0,a)
w=st(w.mean(1)*g,1,pan*.6);fw=np.zeros((N,2));put(fw,blast(1.1),54.95,1.);S['whistle']=(w+conv(flt(w,None,2600),valley)*.35)*.62*(1+1.1*ss(44,46,T))[:,None]+(flt(fw,None,1200)*.006+conv(flt(fw,None,1400),valley)*.014)
# ---- 3 wheels: rail joints land on the beat, two axles and then two axles
ck=np.zeros(N);th=np.zeros(N)
for i in range(int(END/BEAT)+1):
    for off,a in[(0,1.),(.118,.84),(.312,.70),(.430,.60)]:
        t=i*BEAT+off+rng.normal(0,.0015);n=int(.16*SR);u=np.arange(n)/SR;k=a*rng.uniform(.85,1.12)
        put(ck,(flt(noise(n),900,5200)*np.exp(-u/.010)+.5*np.sin(2*np.pi*1180*u)*np.exp(-u/.020)+.35*np.sin(2*np.pi*2240*u)*np.exp(-u/.012)),t,k)
        put(th,(np.sin(2*np.pi*(74*u-40*u*u))*np.exp(-u/.050)+flt(noise(n),70,420)*np.exp(-u/.034)*1.1)*(1-np.exp(-u/.002)),t,k)
roll=norm(wide(N,32,210,2,.5))*.5+norm(wide(N,210,900,1,.4))*.14;roll*=(.8+.4*slow(3))[:,None]
sing=norm(wide(N,1500,4800,2,.1))*.035*(.4+.6*slow(1.3))[:,None]
lvl=zone[0]*.50+zone[1]*.34+zone[2]*.12+zone[3]*.20+zone[4]*.36+gang*.62;bright=zone[0]*.22+zone[1]*.16+zone[2]*.0+zone[3]*.06+zone[4]*.22+gang*.40
d=np.sqrt(np.maximum(0,np.maximum(cam[:,0]-0,-130-cam[:,0]))**2+cam[:,1]**2+(cam[:,2]-.5)**2);og=np.minimum(1.2,(4.5/np.maximum(d,1.))**1.1)*out
o=.22*np.sin(T*.7)
S['wheels']=(st(th,1,o)*(lvl+og*.6)[:,None]*.85+st(ck,1,-o)*(bright+og*.75)[:,None]*.42+roll*(lvl+og*.8)[:,None]*.62+sing*(bright+og*.8)[:,None])*.42
S['wheels']+=conv(S['wheels']*inside[:,None],room)*.30
# ---- 4 wind, and the rush as the camera goes through the window and out of the back door
gust=slow(.8,.35,1.)*slow(2.2,.75,1.);wi=norm(wide(N,180,900,1,.15))*.6+norm(wide(N,900,4200,1,.05))*.30
whis=np.zeros((N,2))
for k in range(4):
    fr=[420,560,710,930][k]*(1+.14*(slow(.6)-.5)*2);x=np.sin(2*np.pi*np.cumsum(fr)/SR+k)*flt(noise(N),None,30)*7;whis+=st(x*slow(.7)**3,1,[-.8,.6,-.3,.9][k])*.10
vel=np.sqrt((np.gradient(cam,1/SR,axis=0)**2).sum(1));vel=flt(vel,None,6)
S['wind']=(wi*(gust*(.35+.030*np.clip(vel,0,16)))[:,None]+whis*gust[:,None])*(out*(1-.25*ss(49.,55,T)))[:,None]*.20*(1+.5*ss(45.5,47,T))[:,None]
def rush(c,up,dn,lo,hi,g,pan0,pan1):
    n=int((up+dn)*SR);u=np.arange(n)/SR-up;e=np.where(u<0,np.exp(u/(up*.32)),np.exp(-u/(dn*.30)))*ss(-up,-up*.8,u);a=noise(n);m=ss(-up,0,u)*(1-.6*ss(0,dn,u))
    x=flt(a,lo,lo*3.)*(1-m)+flt(a,lo*2,hi)*m;return c-up,st(norm(x)*e*g,1,np.linspace(pan0,pan1,n))
ev=np.zeros((N,2))
for r in[(7.50,1.5,.8,150,5200,.40,-.5,.5),(45.02,.45,2.6,90,1900,.40,0,0)]:t0,x=rush(*r);put(ev,x,t0)
n=int(1.6*SR);u=np.arange(n)/SR;boom=np.sin(2*np.pi*(34*u+22*.12*(1-np.exp(-u/.12))))*np.exp(-u/.42)*(1-np.exp(-u/.004));put(ev,st(boom*1.1),45.0);put(ev,st(boom*.34),7.50)
# ---- 5 doors: latch, slide on brass rollers, soft stop
def slide(dur):
    n=int((dur+.25)*SR);u=np.arange(n)/SR;v=np.sin(np.pi*np.clip(u/dur,0,1))**.8;x=flt(noise(n),160,900)*v*.7+flt(noise(n),1500,4200)*v*.07
    for q in np.arange(0,dur,.021):put(x,np.sin(2*np.pi*1900*np.arange(480)/SR)*np.exp(-np.arange(480)/90)*.10*rng.uniform(.3,1),q)
    return x
def knock(f0=150,k=26,g=1.):
    n=int(.3*SR);u=np.arange(n)/SR;return g*(np.sin(2*np.pi*f0*u)*np.exp(-u*k)+.5*np.sin(2*np.pi*f0*2.32*u)*np.exp(-u*k*1.6)+flt(noise(n),300,2600)*np.exp(-u*130)*.9)
def latch():
    n=int(.16*SR);x=np.zeros(n)
    for t,a in[(0,.7),(.045,1.)]:
        u=np.arange(n-int(t*SR))/SR;x[int(t*SR):]+=a*sum(np.exp(-u*k)*np.sin(2*np.pi*q*u)*b for q,k,b in[(2350,75,.5),(3720,100,.4),(5480,140,.25),(1240,60,.35)])
    return x
dr=np.zeros((N,2))
for k,dd in enumerate(DOOR):
    put(dr,real('metalLatch',ratio=[1.,.92,1.06,.97][k]),dd-2.14,.30);put(dr,real('door-slide',*SLIDE,1.0+.05*k,.04,.12),dd-2.05,.26);put(dr,real('doorClose_%d'%(1+k),ratio=.9),dd-1.30,.22)
    put(dr,real('metalLatch',ratio=[.9,1.04,.95,1.1][k]),dd-.84,.34);put(dr,real('door-slide',*SLIDE,1.22-.04*k,.03,.10)[:,::-1],dd-.74,.32);put(dr,real('doorClose_%d'%(4-k),ratio=.82),dd-.20,.26)
put(dr,real('doorOpen_1',ratio=.85),44.25,.6);put(dr,real('doorClose_2',ratio=.7),44.86,.8)
S['doors']=(dr+conv(dr,room)*.35)*.62;S['rush']=ev*.27*(1-.0*T)[:,None]
# ---- 6 dining car: real glass, plates and cutlery that tremble on the rail joints, and wood that creaks
ti=np.zeros((N,2))
for i in range(int(7.5/BEAT),int(14.3/BEAT)):
    for off,a in((0,1.),(.118,.6),(.312,.8),(.43,.5)):
        for _ in range(rng.integers(0,3)):
            kind=rng.choice(['impactGlass_light','impactPlate_light','impactGlass_light','impactMetal_light']);x=real(f'{kind}_00{rng.integers(0,5)}',ratio=rng.uniform(1.05,1.5),fo=.05);put(ti,mono(flt(x,700,None),rng.uniform(-.9,.9)),i*BEAT+off+rng.uniform(0,.03),a*rng.uniform(.03,.13)*(.35 if 'Metal' in kind else 1))
cr=np.zeros((N,2))
for k,t in enumerate((8.4,10.1,12.2,16.8,19.4,32.4,38.6,41.2,43.0)):put(cr,mono(real(f'creak{1+k%3}',ratio=rng.uniform(.6,.8)),rng.uniform(-.8,.8)),t,.16)
S['dining']=(ti+conv(ti,room)*.5)*zone[0][:,None]*2.6+(cr+conv(cr,room)*.5)*inside[:,None]
# ---- 7 greenhouse: leaves that brush past the lens, from recordings of grass and cloth
gh=np.zeros((N,2))
for k,t in enumerate((14.95,15.5,16.15,16.8,17.4,18.0,18.55,19.2,19.8,20.35,20.9)):
    pa=(-1)**k*rng.uniform(.5,.95);put(gh,mono(flt(real(f'footstep_grass_00{k%5}',ratio=rng.uniform(.5,.7),fi=.05,fo=.25),300,None),pa),t,rng.uniform(.5,.8));put(gh,mono(real(f'cloth{1+k%4}',ratio=rng.uniform(.55,.75),fi=.06,fo=.2),-pa*.6),t+.2,rng.uniform(.10,.2))
S['greenhouse']=(gh+conv(gh,glassy)*.25)*zone[1][:,None]*4.8
# ---- 8 sea: a real humpback at half speed, so its call lands on F. Water and bubbles are Lyria's, see 11
se=norm(wide(N,24,95,2,.6))*.07*(.7+.5*slow(.5))[:,None]
wl=np.zeros((N,2));c1=flt(real('whale2',31.25,34.6,.701,.35,1.2),90,5200);put(wl,c1.mean(1)[:,None]*np.stack([np.linspace(.35,.6,len(c1)),np.linspace(1.,.8,len(c1))],-1),23.0,1.)
c2=flt(real('whale2',20.9,23.9,.60,.3,1.2),90,5200);put(wl,c2.mean(1)[:,None]*np.array([.3,.6]),27.3,.55)
S['sea']=(se+wl*.16+conv(wl,deep)*.10)*zone[2][:,None]
# ---- 9 library: real pages and book covers in a very tall room
lb=np.zeros((N,2))
for k,t in enumerate(np.sort(rng.uniform(30.1,35.9,17))):put(lb,mono(real(f'bookFlip{1+k%3}',ratio=rng.uniform(.75,1.05)),rng.uniform(-1,1)),t,rng.uniform(.25,.6))
for t in(30.9,32.0,33.3,34.6): # a book flies by: covers beat like wings, from cloth
    p0=rng.choice([-1,1]);m=rng.integers(5,8);r=rng.uniform(.13,.17)
    for k in range(m):put(lb,mono(real(f'cloth{1+rng.integers(0,4)}',0,.36,rng.uniform(1.1,1.4),.01,.08),p0*(1-2*k/m)),t+k*r,.55*np.sin(np.pi*(k+.6)/m))
put(lb,mono(real('bookClose',ratio=.7),-.4),31.45,.7);put(lb,mono(real('bookClose',ratio=.62),.5),34.1,.7)
air=norm(wide(N,90,360,1,.1))*.02;S['library']=(lb*.75+conv(lb,hall)*.45+air)*zone[3][:,None]*1.25
# ---- 10 observatory: a real clock, its ticks cut out and set on the beat of the music
ob=np.zeros((N,2));cx=W_.setdefault('clock',wavfile.read(root/'audio/real/wav/clock.wav')[1].astype(np.float64)/32768).mean(1);h=int(.004*SR);en=np.array([np.abs(cx[i:i+h]).max() for i in range(0,len(cx)-h,h)]);on=[]
for i in np.argsort(-en):
    if all(abs(i-j)>50 for j in on) and 5<i<len(en)-60:on.append(i)
    if len(on)==14:break
tk=[cx[max(0,i*h-int(.006*SR)):i*h+int(.16*SR)] for i in on];tk=[flt(x/np.abs(x).max()*np.exp(-np.arange(len(x))/SR*14),None,5200) for x in tk]
for i in range(int((EXIT-37.4)/(BEAT/2))):
    t=37.5+i*BEAT/2;put(ob,st(tk[i%len(tk)],1,.25*(-1)**i),t,[.8,.5][i%2])
    if i%4==3:put(ob,mono(real('metalClick',ratio=1.3),.3),t+BEAT/4,.12)
g,pan,_=where([-(30.9+19.9*5)+.55,-.14,2.6],1.6,1.1)
S['observatory']=(st(ob.mean(1)*1.4,1,pan)*(.25+.75*g)[:,None]+conv(ob,glassy)*.16)*zone[4][:,None]*.42
# ---- 11 Lyria's own recordings, cut to the picture: (file, from, to, where it lands, gain, fade in, fade out, high cut)
def clip(name,a,b,g,fi,fo,cut=None):
    r,x=wavfile.read(root/f'audio/lyria/{name}.wav');x=x.astype(np.float64)/(np.iinfo(x.dtype).max if x.dtype.kind=='i' else 1);x=x[int(a*SR):int(b*SR),:2].copy();u=np.arange(len(x))/SR;x*=(ss(0,fi,u)*(1-ss(b-a-fo,b-a,u)))[:,None]*g
    return flt(x,None,cut) if cut else x
ly=np.zeros((N,2))
for name,a,b,at,g,fi,fo,cut in CLIPS:put(ly,clip(name,a,b,g,fi,fo,cut),at)
S['lyria']=ly
# ---- everything together
fade=(1-ss(56.3,57.48,T))[:,None];(root/'audio/sfx').mkdir(exist_ok=True);mix=np.zeros((N,2))
for k,x in S.items():
    if k in('engine','wheels','wind'):q=ss(48,55.5,T)[:,None];x=(x*(1-q)+flt(x,None,900)*q*1.5)*(1-.15*q)
    x=x*fade*ss(0,.02,T)[:,None];mix+=x;wavfile.write(root/f'audio/sfx/{k}.wav',SR,x.astype(np.float32));print(f'{k:12s} peak {abs(x).max():.2f}  loudest second {20*np.log10(max(np.sqrt((x[i:i+SR]**2).mean()) for i in range(0,N-SR,SR//2))+1e-9):.1f} dB')
wavfile.write(root/'audio/sfx.wav',SR,mix.astype(np.float32));print('mix peak',round(float(abs(mix).max()),2),[round(float(20*np.log10(np.sqrt((mix[int(a*SR):int(b*SR)]**2).mean())+1e-9)),1) for a,b in[(0,7.5),(7.5,15),(15,22.5),(22.5,30),(30,37.5),(37.5,45),(45,52.5),(52.5,57.5)]])
