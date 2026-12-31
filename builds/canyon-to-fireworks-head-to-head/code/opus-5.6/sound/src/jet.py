# the jet: real recordings + modelled exhaust noise, shock crackle, turbine whine and air over the airframe, moved by the film's own curves
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from dsp import *
dist,vr,az,x,bank,rr,g,speed,alt=[C[k] for k in ('dist','vr','tail','x','bank','rr','g','speed','alt')]
# Doppler from the real change of camera distance; the last seconds use the gentler half of it so the pitch sinks and does not drop out
dop=343/(343+np.clip(vr,-60,80))
spool=env((0,1.0),(.6,1.0),(3,.97),(4.6,1.02),(5.5,1.07),(6.4,1.04),(8.5,1.05),(10.5,1.08),(12,1.10),(13.2,1.0),(14.6,1.05),(16,1.0),(18,1.02),(19.42,1.08),(20,1.08))
pitch=dop*spool*(1+.14*(1-sm(0,.6,T)))      # the first moment: it tears in at full power and settles
def warp(a,r):                            # play a texture at changing speed r(t)
    p=np.cumsum(r); p=p-p[0]; i=np.arange(len(a)); f=lambda c:np.interp(p,i,c).astype('f4'); return f(a) if a.ndim==1 else np.stack([f(a[:,0]),f(a[:,1])],1)
M=int(N*1.35)
def real():
    # tear: pieces of the airshow take with true afterburner crackle; body: three other jets; steady: tied-down afterburner run
    tear=bed([(395419,184.2,187.8),(395419,40.2,42.4),(395419,144.3,147.4),(395419,42.6,45.8),(395419,114.6,117),(395419,200.2,203),(395419,36,39.6),(395419,185.2,188)],M,flat=.5)
    body=bed([(189446,2.6,6.4),(162242,9.2,12.8),(324370,8.0,11.5),(189446,3.0,7.0),(395419,194,196.4),(324370,12,17)],M,flat=.35)
    steady=bed([(104883,9.5,31),(104883,10,30)],M,flat=.5)
    return tear,body,steady
def model():
    # exhaust noise: a broad hump, made steep by its own loudness. One centre layer and two side layers that differ from each other
    hump=lambda f:(f/170)**1.1/(1+(f/170)**2)**1.02*lp(9000,1)(f)
    out=[]
    for s,k in ((11,1.),(12,.8),(13,.8)):
        z=norm(noise(s,M,hump)); z=z*(1+.30*lfo(s+50,7,M)+.18*lfo(s+70,23,M)); z=np.where(z>0,z*1.35,z*.8); z=steepen(z,27*k); out.append(norm(np.tanh(z*.55)))
    c,l,r=out; low=np.stack([c*.8+l*.6,c*.8+r*.6],1)
    # crackle: separate short shocks riding on the roar, in uneven bursts
    r_=rng(21); den=np.exp(1.1*lfo(22,5,M))*95; p=r_.random(M)<den/SR; a=np.zeros((M,2)); i=np.flatnonzero(p); am=r_.pareto(2.6,len(i))+.35; am=np.minimum(am,4); w=r_.uniform(-.75,.75,len(i)); a[i,0]=am*(1-w)**.5; a[i,1]=am*(1+w)**.5
    k=np.arange(int(.012*SR)); sh=np.exp(-k/(.0011*SR))-.42*np.exp(-k/(.0034*SR)); sh[:3]*=[.45,.8,1]; crack=filt(conv(a.astype('f4'),sh.astype('f4')[:,None]),bp(380,11000,1)); return low.astype('f4'),norm(crack)
def whine():
    # two engines a little apart in speed: main fan tone, second spool, their sums, each one slightly unsteady, with a band of rushing air round it
    o=np.zeros((N,2))
    for e,(de,side) in enumerate(((1.0,-.35),(1.0041,.35))):
        wob=1+.0011*lfo(31+e,3)+.0004*lfo(33+e,17); ph=2*np.pi*np.cumsum(pitch*de*wob)/SR
        for j,(f,a) in enumerate(((1180,.34),(1764,.55),(2360,1.),(2945,.42),(3530,.36),(4720,.30),(7080,.14),(590,.22))):
            am=1+.35*lfo(100+e*20+j,6+j); s=np.sin(ph*f+e*1.7+j+.35*np.sin(ph*59))*a*am; o+=pan(s,side*.8)
    nb=np.zeros(N)
    for j,(f,a) in enumerate(((1764,.7),(2360,1.),(4720,.5))):
        q=norm(noise(140+j,N,lp(55,2)))*np.cos(2*np.pi*np.cumsum(pitch)*f/SR); q2=norm(noise(150+j,N,lp(55,2)))*np.sin(2*np.pi*np.cumsum(pitch)*f/SR); nb+=(q+q2)*a
    o=norm(o)+.75*norm(nb)[:,None]; return norm(o).astype('f4')
def air():
    # air over the airframe: noise whose colour rises with speed; hard banks and rolls make it louder and rougher
    z=norm(noise(41,N,None,2)*.75+noise(42)[:,None]*.65); f0=900+1500*np.clip((speed-280)/560,0,1)
    fr=lambda t:np.interp(t,T,f0); G=lambda t,f:-7.5*(np.log2(f/fr(t))/1.05)**2*(f<fr(t))-3.6*(np.log2(f/fr(t)))**2*(f>=fr(t)); y=tveq(z,G)
    return norm(filt(norm(y),lambda f:db(7/(1+(6000/f)**3))))*(1+.22*lfo(43,9))[:,None]
def make():
    tear,body,steady=real(); low,crack=model(); q=pitch; tear,body,steady,low,crack=[warp(a,q) for a in (tear,body,steady,low,crack)]
    tear=filt(tear,lambda f:hp(70)(f)*bell(3500,8,1.0)(f)); body=filt(body,lambda f:hp(45)(f)*bell(3800,5,1.)(f)); steady=filt(steady,lambda f:hp(90)(f)*bell(4200,5,.9)(f)*bell(150,-5,.6)(f)); low=filt(low,lambda f:hp(36)(f)*bell(72,7,.6)(f)*bell(7500,5,1.)(f)); shine=lambda f:db(6/(1+(5200/f)**3)); tear,body,steady,crack=[filt(a,shine) for a in (tear,body,steady,crack)]
    side=sm(18,70,az); ahead=sm(85,135,az); ride_=sm(9.0,9.5,T)*(1-sm(10.5,11.0,T))  # 0 straight behind, 1 out to the side; ahead of the wing; camera on the airframe
    load=.8*sm(2,6,g)+.95*sm(25,170,np.abs(rr))
    ba=np.unwrap(np.radians(bank)); swirl=sm(60,200,np.abs(rr))     # the roll turns the two jet pipes round each other: the sound breathes and its comb moves
    def roll(a): w=delay(a.mean(1),.0009+.0016*(1+np.cos(ba))); return a*k(1+.28*swirl*np.sin(ba))+np.stack([w,-w*.0+w],1)*k(.55*swirl)
    k=lambda a:np.asarray(a)[:,None] if np.ndim(a) else a
    L={ 'tear':roll(tear)*k(db(-0.5+2.5*load-1.5*side-2*ride_-4*ahead+4*(1-sm(0,.6,T)))), 'body':roll(body)*k(db(-5.0-1.0*load-2*ahead)), 'steady':roll(steady)*k(db(-9+3*side)), 'low':low*k(db(-3.5+1.5*load)),
        'crack':crack*k(db(env((0,2),(.35,-1.5),(1.2,-2.5),(3.4,-3.5),(4.2,-6),(5.4,-9),(6.5,-7.5),(8.2,-9),(9.2,-15),(10.6,-15),(11.5,-7),(14,-4.5),(16,-5),(19.4,-4),(20,-4))-2.5*ahead)),
        'whine':whine()*k(db(env((0,-9.5),(3.4,-9.5),(5.4,-9),(7.4,-9.5),(8.6,-10),(9.4,-8.5),(10.6,-8.5),(11.4,-12),(12.2,-15),(14,-13.5),(15.5,-10),(17,-10),(20,-9.5))+1.5*side+5.0*ahead)),
        'air':air()*k(db(env((0,-13),(5,-12),(7,-11),(8.6,-9),(9.3,-4.5),(10.5,-4.5),(11.2,-11),(12.2,-22),(14,-17),(16,-13),(20,-12))+4*load)) }
    return L
if __name__=='__main__':
    L=make(); np.savez(f'{ROOT}/work/jet.npz',**{a:b.astype('f4') for a,b in L.items()})
    for a,b in L.items(): print(a,[round(float(20*np.log10(np.sqrt((b[int(t*SR):int(t*SR+SR)]**2).mean())+1e-9)),1) for t in range(0,20,2)],b.shape)
