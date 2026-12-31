# the places: canyon echoes at the real wall distances, sea, storm, open air, thin air. And the single events: boom, thunder, passes.
from dsp import *
k2=lambda a:np.asarray(a)[:,None]
dist,x,speed=C['dist'],C['x'],C['speed']
def lagged(a,sec):                        # soften a measured distance so the echo glides
    n=int(sec*SR); w=np.hanning(n); w/=w.sum(); p=np.concatenate([np.full(n,a[0]),a,np.full(n,a[-1])]); m=1<<int(np.ceil(np.log2(len(p)+n))); y=np.fft.irfft(np.fft.rfft(p,m)*np.fft.rfft(w,m),m)[n+n//2:n+n//2+len(a)]; return y
def canyon(jet):
    # the jet's own sound thrown back by each wall. Delay = the way there and back at 343 m/s. The film has walls until 3.95 s left, 3.8 s right
    m=jet.mean(1); dl=np.clip(np.where(T<3.9,W['L'],60),40,130); dr=np.clip(np.where(T<3.75,W['R'],70),30,110); rl,rr_=(80/lagged(dl,.10))**1.25,(68/lagged(dr,.10))**1.25; dl,dr=lagged(dl,.35),lagged(dr,.30)
    tl=(np.hypot(2*dl,dist)-dist)/343+.02; tr=(np.hypot(2*dr,dist)-dist)/343+.02; gl=1-sm(3.72,4.05,T); gr=1-sm(3.55,3.90,T)
    pre=np.concatenate([m[SR:0:-1],m])                                                                    # the canyon is already ringing when the film starts
    pad=lambda a:np.concatenate([np.full(SR,a[0]),a]); D=lambda d:delay(pre,pad(d))[SR:]
    wall=lambda f:filt(f,lambda q:bp(140,5200,1)(q)*bell(1500,3,1.)(q)); o=np.zeros((N,2),'f4')
    for d,p,a,gt in ((tl,-.95,.95*rl,gl),(tr,.95,1.05*rr_,gr),(tl*.62+.013,-.6,.42,gl),(tr*.58+.009,.65,.45,gr),(tl+tr,.45,.62,np.minimum(gl,gr)),(tl*2+tr*.3,-.85,.42,gl),(tr*2+tl*.4,.85,.40,gr),(2*tl+2*tr,0,.25,np.minimum(gl,gr))): o+=pan(wall(D(d))*a*gt,p)
    ring=conv(np.concatenate([m[SR:0:-1],m])[:,None]*np.ones((1,2),'f4'),hall(201,1.9,.05,130,5200,.6)); ring=ring[SR:]*k2(1-sm(3.65,4.10,T)); return o*.62+ring*.30
def seaside():
    s=rec(872553,20,46); s=filt(s[:N+SR],lambda f:hp(420)(f)*bell(3500,4,1.2)(f)); s=norm(s)[:N]
    z=norm(noise(211,N,lambda f:bp(500,9000,1)(f)*(f/2000)**-.35,2)); sl=1+.55*lfo(212,8.5)+.30*lfo(213,19); z2=norm(noise(214,N,bp(1400,12000,1),2))*np.stack([1+.6*lfo(215,14),1+.6*lfo(216,14)],1)
    low=norm(noise(217,N,bp(70,260,2),2))*k2(np.maximum(0,.6+.9*lfo(218,6)))
    g1=db(env((0,-140),(2.9,-70),(3.3,-40),(3.6,-19),(3.95,-9.5),(5.45,-7.5),(5.65,-14),(6.1,-7.5),(6.8,-9),(7.6,-15),(8.6,-28),(9.4,-140)))
    return (s*.8+z*k2(np.maximum(.1,sl))*.75+z2*.42+low*.55)*k2(g1)
def storm():
    rain=np.concatenate([rec(56311,62,78)]); rain=norm(filt(rain,lambda f:hp(600,2)(f)*bell(6500,5,1.)(f))); n=int(6*SR); a=np.zeros((N,2),'f4'); s=int(6.6*SR); a[s:s+n]=rain[:n]; b=np.zeros((N,2),'f4'); b[s:s+n]=rain[n:2*n,::-1]
    # rain hitting the flying camera: thousands of tiny hits, denser with the gusts
    r_=rng(221); gust=lfo(222,3.1); den=2600*np.clip(1+.5*gust,.2,2); p=np.flatnonzero(r_.random(N)<den/SR); d=np.zeros((N,2)); am=np.minimum(r_.pareto(2.2,len(p))+.2,5); w=r_.uniform(-1,1,len(p)); d[p,0]=am*np.sqrt(1-w)*r_.choice([-1,1],len(p)); d[p,1]=am*np.sqrt(1+w)*r_.choice([-1,1],len(p)); d=norm(filt(d.astype('f4'),lambda f:bp(1500,11000,1)(f)))
    gr=db(env((0,-140),(6.6,-80),(6.8,-50),(7.2,-26),(7.8,-16),(8.4,-10),(9.0,-7),(10.1,-6.5),(10.8,-8),(11.3,-12),(11.8,-22),(12.3,-46),(12.6,-140)))
    wind=norm(rec(117513,140,140+DUR)[:N]); wind=wind*k2(db(4*lfo(223,1.7)+2.5*lfo(224,4.3))); howl=norm(np.stack([noise(225),noise(226)],1)); fc=lambda t:np.interp(t,T[::480],(520*2**(.28*lfo(227,1.3)+.22*lfo(228,3.7)))[::480])
    howl=norm(tveq(howl,lambda t,f:-20*(np.log2(f/fc(t)))**2*(f<fc(t)*3)-50*(f>=fc(t)*3)))*k2(db(5*lfo(229,1.1)))
    gw=db(env((0,-140),(6.0,-80),(6.4,-50),(7.0,-24),(7.8,-14),(8.6,-8),(9.4,-5.5),(10.3,-5.5),(10.9,-7.5),(11.4,-12),(11.9,-22),(12.4,-44),(12.7,-140)))
    # the air shakes the aeroplane: uneven low thuds, with enough middle to be heard on a phone
    th=np.maximum(0,lfo(231,6.5)-.25)**1.5; th2=np.maximum(0,lfo(232,8.1)-.35)**1.5; q=norm(noise(233,N,lambda f:bp(55,420,2)(f)*(f/100)**-.4,2)); buf=q*np.stack([th+.35*th2,th*.55+th2],1)
    gb=db(env((0,-140),(7.2,-80),(7.5,-40),(8.1,-15),(9.0,-6),(10.5,-5),(11.0,-10),(11.6,-30),(12,-140)))
    return (a+b*.6)*.75*k2(gr*1.15)+d*.50*k2(gr)+(wind*.75+howl*.40)*k2(gw)+buf*k2(gb)
def openair():
    # the bay at night: wide quiet air over water, small waves, and from 15.5 s the water torn up under the jet
    z=norm(noise(241,N,lambda f:bp(200,6000,1)(f)*(f/900)**-.6,2)); s=rec(872553,48,48+DUR+1); s=norm(filt(s[:N],lambda f:bp(500,9000,1)(f)))
    w=norm(noise(243,N,bp(700,9000,1),2))*np.stack([1+.5*lfo(244,7),1+.5*lfo(245,7)],1)
    return z*k2(db(env((0,-140),(11.4,-60),(12.0,-8),(14,-8),(16,-12),(19,-16),(19.5,-140)))*(1+.25*lfo(242,1.6)))+s*k2(db(env((0,-140),(11.5,-60),(12.2,-12),(15,-10),(16.5,-9),(18,-14),(19.4,-140))))*.8+w*k2(db(env((0,-140),(15.2,-60),(15.9,-14),(16.6,-8),(17.6,-9),(18.6,-20),(19.4,-140))))
# ---- events
def swish(seed,t0,t1,p0,p1,lo,hi,peak=.55):   # something large passes close: noise that rises, brightens, falls, with the comb of a near surface
    z=norm(noise(seed,N,None)); u=np.clip((T-t0)/(t1-t0),0,1); e=np.where(u<peak,(u/peak)**2.6,((1-u)/(1-peak))**1.6); e[(T<t0)|(T>t1)]=0
    fc=lambda t:np.interp(t,[t0,t0+(t1-t0)*peak,t1],[lo,hi,lo*.8]); y=tveq(z.astype('f4'),lambda t,f:-5*np.log2(f/fc(t))**2); dl=.0045-.0035*e; y=y+.7*delay(y,dl); i=e>.05; y=y/np.sqrt((y[i]**2).mean()); return pan(y*e,p0+(p1-p0)*u)
def passes():
    # rock close to the lens at 3.0 s, then the two pillars and the low rock behind the jet
    return swish(301,2.45,3.30,.35,1.,500,2700,.66)*db(4)+swish(302,3.36,4.02,.75,-.95,600,2400,.55)*db(3)+swish(303,3.84,4.44,.7,-.9,600,2900,.55)*db(1)+swish(304,4.26,4.80,.5,-.9,900,2600,.55)*db(-4)
def boom(t0=BOOM):
    n=int(4.2*SR); t=np.arange(n)/SR; r=rng(311)
    # two shocks, nose and tail, 17 m apart at 347 m/s
    def shock(a,rise,seed):
        e=np.exp(-t/a); z=noise(seed,n,lambda f:(f/300)**-.55*bp(60,14000,1)(f),2); z=z/np.abs(z).max(); return np.minimum(1,t/rise)[:,None]*e[:,None]*z
    q=lambda y,d:put(y,d,n)
    crack=shock(.045,.0006,312)*1.9+q(shock(.060,.0008,313),.049)*1.7+shock(.22,.002,314)*.95
    f=34+112*np.exp(-t/.10)+26*np.exp(-t/.5); sub=np.sin(2*np.pi*np.cumsum(f)/SR)*np.minimum(1,t/.003)*np.exp(-t/.62); sub=np.tanh(sub*2.6)*.8; kick=np.sin(2*np.pi*np.cumsum(60+420*np.exp(-t/.028))/SR)*np.exp(-t/.11)
    r1=rec(182050,.765,3.2); r1=put(r1/np.abs(r1).max(),0,n)*np.exp(-t/.9)[:,None]; r2=rec(347853,1.02,5.2); r2=put(r2/np.abs(r2).max(),0,n)*np.exp(-t/1.5)[:,None]; r3=rec(574412,2.54,5.5); r3=put(filt(r3,bell(1400,7,1.2)),0,n); r3=r3/np.abs(r3).max()*np.exp(-t/.8)[:,None]
    dry=crack*.95+(sub*.85+kick*.55)[:,None]+r1*.55+r2*.75+r3*.85; dry=np.tanh(dry*1.25)
    # the sea answers: the shock runs out over the water and comes back from the coast behind
    wet=conv(dry,hall(315,2.6,.03,90,6000,.6)); spray=norm(noise(316,n,bp(900,9000,1),2))*(sm(.05,.22,t)*np.exp(-t/.55))[:,None]; o=dry*.9+wet*.42+spray*.13+np.roll(filt(dry,bp(150,2200,1)),int(.41*SR),0)*(t>.41)[:,None]*np.array([.30,.12])+np.roll(filt(dry,bp(150,1800,1)),int(.63*SR),0)*(t>.63)[:,None]*np.array([.08,.22]); o*=(1-sm(3.2,4.15,t))[:,None]; return put(o,t0)
def zap(seed,strokes,p,n):                # the electric tear of a close strike: hundreds of tiny sparks on each stroke of the flash
    r=rng(seed); d=np.zeros((n,2))
    for s,a in strokes:
        m=520; at=((s+r.exponential(.016,m))*SR).astype(int); at=at[at<n-1]; v=r.standard_normal(len(at))*a*np.exp(-((at/SR-s)/.05)); q=np.clip(p+r.uniform(-.5,.5,len(at)),-1,1); d[at,0]+=v*np.sqrt(1-q); d[at,1]+=v*np.sqrt(1+q)
    y=filt(d.astype('f4'),bp(700,12000,1)); return y/np.abs(y).max()
def strike(seed,src,on,length,at,p,gain,strokes,rt=.8,z=.8,rate=1.0,low=.6,dark=20000):
    n=int(length*SR); s=rec(src,on-.004,on+length*rate+.1); s=np.stack([np.interp(np.arange(n)*rate,np.arange(len(s)),s[:,c]) for c in (0,1)],1); s=filt(s.astype('f4'),lambda f:hp(38)(f)*bell(1700,9,1.3)(f)); s=s/np.abs(s).max(); t=np.arange(n)/SR
    f=36+90*np.exp(-t/.07); b=np.tanh(np.sin(2*np.pi*np.cumsum(f)/SR)*2.2)*np.minimum(1,t/.002)*np.exp(-t/.38); cr=noise(seed+1,n,lambda f:(f/900)**-.35*bp(260,9500,1)(f),2); cr=cr/np.abs(cr).max()*np.exp(-t/.09)[:,None]
    y=np.tanh((s*np.exp(-t/rt)[:,None]*1.1+cr*z*2.0+b[:,None]*low+zap(seed,strokes,p,n)*z*.9)*1.3); y=filt(y,lp(dark,1))*sm(0,.02,t)[:,None] if dark<19000 else y*np.minimum(1,t/.001)[:,None]; y=y*db(env((0,5),(.09,5),(.30,0),(.7,-2),(3,-2),t=t))[:,None]; y=y+conv(y,hall(seed+2,2.2,.02,70,3500,.5))*.30; y*=(1-sm(length*.72,length*.99,t))[:,None]; a=(p*.55+1)*np.pi/4; return put(y*np.array([np.cos(a),np.sin(a)])*1.4142*db(gain),at)
def thunder():
    # the six bolts of the film. Each has its main stroke and the second one 0.10 to 0.13 s later
    rg=lambda i:.115; S=lambda m:((0,1),(.115,.6),(.21,.3)); f={e['bolt']:e['t'] for e in EV_['flash'] if e['bolt']}
    o =strike(405,534023,2.15,2.4,f[1],.55,-7,((0,.5),(.115,.3)),1.2,.35,.9,.7,3800)
    o+=strike(413,717909,3.81,2.2,f[2],.45,-2.0,S(1),.7,.8,1.05,.7)
    o+=strike(417,574412,2.55,2.0,f[2],-.2,-6.0,S(1),.6,.4,1.0,.4)
    o+=strike(421,717909,4.14,2.4,f[3],-.45,0.0,S(1),.62,1.05,.92,1.0)
    o+=strike(425,574412,2.55,2.4,f[3],.1,-4.0,S(1),.55,.4,.9,.5)
    o+=strike(429,574412,4.20,2.4,f[4],.45,-1.0,S(1),.75,1.05,1.0,.95)
    o+=strike(433,347853,1.03,2.6,f[5],-.4,1.0,S(1),.8,1.05,1.0,1.1)
    o+=strike(437,574412,2.55,2.6,f[5],.15,-2.5,S(1),.7,.5,.85,.8)
    o+=strike(441,534023,2.53,2.6,f[6],.4,-5.0,((0,.7),(.115,.4)),1.1,.5,.85,.8,5200)
    return o
