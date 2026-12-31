# mixes the layers into four stems and one master. The bus gain is one curve for all stems, so the stems add up to the master exactly.
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from dsp import *
k2=lambda a:np.asarray(a)[:,None]
def kweight(x):                           # BS.1770 filter as a frequency response
    def bq(b,a):
        def g(f): z=np.exp(-2j*np.pi*f/SR); return np.abs((b[0]+b[1]*z+b[2]*z*z)/(1+a[1]*z+a[2]*z*z))
        return g
    s=bq((1.53512485958697,-2.69169618940638,1.19839281085285),(1,-1.69065929318241,.73248077421585)); h=bq((1.,-2.,1.),(1,-1.99004745483398,.99007225036621)); return filt(x,lambda f:s(f)*h(f))
def blocks(x,ln=.4,hop=.1):
    p=(kweight(x)**2).sum(1) if x.ndim==2 else 2*kweight(x)**2; c=np.concatenate([[0],np.cumsum(p.astype('f8'))]); a=np.arange(0,len(x)-int(ln*SR)+1,int(hop*SR)); return (c[a+int(ln*SR)]-c[a])/(ln*SR)
L_=lambda p:-.691+10*np.log10(np.maximum(p,1e-12))
def lufs(x):
    b=blocks(x); b=b[L_(b)>-70]; r=L_(b.mean())-10; return float(L_(b[L_(b)>r].mean()))
def tp(x):                                # true peak per sample, four times oversampled
    n=len(x); o=np.zeros(n)
    for c in (0,1):
        X=np.fft.rfft(np.concatenate([x[:,c],np.zeros(4096,'f4')])); m=n+4096; Y=np.zeros(2*m+1,'c16'); Y[:len(X)]=X; y=np.abs(np.fft.irfft(Y,4*m)*4)[:4*n].reshape(-1,4).max(1); o=np.maximum(o,np.maximum(y,np.concatenate([y[1:],[0]])))
    return o
def slide(a,n,f):                         # running minimum or maximum over n samples, centred
    k=n//2; p=np.pad(a,(k,2*n),constant_values=1 if f is np.minimum else 0); m=len(p)//n*n; q=p[:m].reshape(-1,n); l=f.accumulate(q,1).reshape(-1); r=f.accumulate(q[:,::-1],1)[:,::-1].reshape(-1); return f(r[:len(a)],l[n-1:n-1+len(a)])
def limiter(x,ceil,look=.0025,rel=.06):
    g=np.minimum(1,ceil/np.maximum(tp(x),1e-9)); n=int(look*2*SR)|1; h=slide(g,n,np.minimum); w=np.hanning(n+2)[1:-1]; w/=w.sum()
    # slow part first: a wide soft dip follows dense peaks, the fast part catches what is left
    m=int(rel*SR)|1; s=slide(g,m,np.minimum); w2=np.hanning(m+2)[1:-1]; w2/=w2.sum(); F=lambda a,v:np.convolve(np.pad(a,(len(v)//2,len(v)//2),mode='edge'),v,'valid') if len(v)<400 else (lambda p,M_:np.fft.irfft(np.fft.rfft(p,M_)*np.fft.rfft(v,M_),M_)[len(v)-1:len(v)-1+len(a)])(np.pad(a,(len(v)//2,len(v)//2),mode='edge'),1<<21)
    slow=F(s,w2)**.6; g2=np.minimum(1,ceil/np.maximum(tp(x*k2(slow)),1e-9)); return slow*F(slide(g2,n,np.minimum),w)
def load():
    o={}
    for f in ('jet','places','shells','music'): z=np.load(f'{ROOT}/work/{f}.npz'); o[f]={k:z[k] for k in z.files}
    return o
G_=lambda f,c,w:np.exp(-.5*(np.log2(f/c)/w)**2)
def jetbus(J):
    j=sum(J.values()); mid=j.mean(1); sd=(j[:,0]-j[:,1])/2
    def G(t,f):
        e=lambda *k:env(*k,t=t); hpf=e((0,40),(11.6,40),(12.8,60),(14.5,42),(20,40))
        lpf=e((0,17000),(5.46,17000),(5.54,900),(5.62,700),(5.95,2600),(6.4,12000),(6.9,17000),(8.4,17000),(9.2,8500),(10.6,8500),(11.4,15000),(12.0,9000),(13.0,6500),(13.8,9500),(14.8,17000),(20,17000))
        can=1-sm(3.6,4.05,t); sea=sm(3.6,4.05,t)*(1-sm(7.0,8.0,t)); ridg=sm(8.8,9.4,t)*(1-sm(10.6,11.3,t)); bay=sm(11.4,12.2,t)*(1-sm(14.6,15.6,t)); show=sm(15.2,16,t)
        s=can*(4.0*G_(f,310,.75)+1.5*G_(f,900,.5)-1.5*G_(f,6500,.8))+sea*(-2.6*G_(f,320,.8)+2.6*G_(f,5200,1.))+ridg*(2.5*G_(f,240,.6)-2.5*G_(f,1100,.6)+2.0*G_(f,5000,.8))+bay*(3.0*G_(f,130,.8)+1.5*G_(f,750,.7))+show*(2.0*G_(f,2600,.8)+1.5*G_(f,700,.7)-1.5*G_(f,80,.6))
        return s-10*np.log10(1+(hpf/f)**4)-10*np.log10(1+(f/lpf)**2.6)+1.2*G_(f,2400,1.0)+(5.0-1.5*ridg)*G_(f,150,1.0)+1.8*G_(f,850,.7)+(4.5-2.5*bay)/(1+(5800/f)**3)
    mid=tveq(mid,G); sd=tveq(sd,G); far=-.62*20*np.log10(np.maximum(C['dist'],9)/32)
    wid=env((0,1.),(8.6,1.),(9.4,1.35),(10.6,1.35),(11.6,.8),(12.8,.4),(13.6,.6),(15,1.),(20,1.)); g=db(far); y=pan(mid*g,C['x']*1.6,.8); s=sd*g*wid; return y+np.stack([s,-s],1)
# wanted loudness of every part over time, LUFS. The rides are slow (0.6 s), so the life inside the sounds stays
TG=dict(jet=((0,-12.6),(.5,-14.6),(1.4,-15.6),(2.3,-15.2),(3.05,-12.6),(3.5,-14.2),(4.0,-16.6),(5.2,-15.8),(6.2,-17.0),(7.2,-16.6),(8.6,-14.8),(9.3,-14.2),(10.5,-13.2),(11.3,-14.4),(12.2,-18.4),(13.1,-19.0),(13.8,-16.4),(14.6,-15.6),(15.6,-14.9),(17,-14.3),(18.5,-13.2),(19.4,-12.4),(20,-12.4)),
 music=((0,-19.2),(3.4,-20.4),(5.4,-20.4),(6.4,-23.5),(7.6,-21.5),(9,-19.8),(11.3,-18.6),(12.1,-20.4),(13.8,-19.8),(15.2,-18.6),(16.2,-17.4),(18,-16.8),(19.4,-16.2),(20,-16.2)),
 shells=((12,-60),(12.35,-24),(13.5,-21.5),(14.9,-19.0),(15.8,-15.6),(16.6,-14.4),(17.6,-13.0),(18.5,-12.2),(19.3,-11.7),(20,-11.7)))
PL=dict(canyon=(0.3,3.4,-16.8),sea=(4.2,5.4,-18.6),storm=(8.8,10.9,-17.2),open=(12.4,14.5,-24.5))
EV=dict(boom=-8.6,rockR=-16.0,rockL=-16.5,thunder=-9.8,last=-2.0)
SH=dict(near=0.,far=3.,sparks=-8.0,comets=-1.0,bay=0.)
MUS=dict(low=0,ost=1.0,brass=0.5,perc=3.5,high=-5.0,rise=-60)
def ride(x,target,sec=.6,amount=1.):
    l=20*np.log10(smooth_env(kweight(x),sec)*1.4142+1e-7)-.691; d=np.clip(env(*target)-l,-40,40); a0=np.median(d[SR//2:int(18*SR)]); d=a0+(d-a0)*amount; w=np.hanning(int(.35*SR)); w/=w.sum(); n=len(w); m=1<<21; p=np.pad(d,(n//2,n),mode='edge'); return db(np.fft.irfft(np.fft.rfft(p,m)*np.fft.rfft(w,m),m)[n-1:n-1+len(d)])
def level(x,t0,t1,to): return x*db(to-float(L_(blocks(x[int(t0*SR):int(t1*SR)]).mean())))
shelf=lambda f:db(11/(1+(420/f)**2)-2)         # a phone plays nothing below 300 Hz, so a bang has to live in the middle too
PUNCH=((0,0),(5.15,4),(5.25,4),(5.42,0),(5.75,-3),(6.4,-4.5),(20,-4.5))   # a bang is a hit first and a rumble second
def top(x,to,drive=0,shape=None):
    if drive: x=filt(x,lambda f:shelf(f)*hp(31,2)(f)); x=x/np.abs(x).max(); x=np.tanh(x*drive)/np.tanh(drive)
    if shape: x=x*k2(db(env(*shape)))
    return x*db(to-float(L_(blocks(x,.4,.02).max())))
def fast(x,sec): return slide(smooth_env(x,sec),int(.03*SR),np.maximum)
def stems(o):
    P=o['places']; J=jetbus(o['jet']); J=J*k2(ride(J,TG['jet'])*db(env((0,4.5),(.22,3.6),(.8,.6),(1.4,0),(20,0))+1.1*lfo(77,2.1)+.9*lfo(78,5.3))); F=o['shells']
    # before the shock and before the last burst everything holds its breath for a tenth of a second
    jd=db(env((0,0),(BOOM-.14,0),(BOOM-.03,-15),(BOOM,-12),(BOOM+.35,-8),(BOOM+.8,0),(LAST-.12,0),(LAST-.02,-10),(LAST+.01,-7),(LAST+.10,-3.5),(20,-3))); fall=db(env((0,0),(19.70,0),(19.80,-4),(19.88,-13),(19.94,-30),(19.975,-60),(19.99,-140),(20,-140)))
    boom=top(filt(P['boom'],bell(950,5,1.1)),EV['boom'],2.6,((0,0),(BOOM,4),(BOOM+.1,4),(BOOM+.27,0),(BOOM+.6,-3),(BOOM+1.25,-4.5),(20,-4.5))); last=top(F['last'],EV['last'],2.4)
    th=top(P['thunder'],EV['thunder'],1.2)
    sh=sum(F[k]*db(v) for k,v in SH.items()); l=20*np.log10(smooth_env(kweight(sh),1.2)*1.4142+1e-7)-.691; r=np.clip(env(*TG['shells'])-l,-60,40); r=np.where(T<12.3,r[int(12.6*SR)],r); w=np.hanning(int(1.0*SR)); w/=w.sum(); n=len(w); m=1<<21; p=np.pad(r,(n//2,n),mode='edge'); r=np.fft.irfft(np.fft.rfft(p,m)*np.fft.rfft(w,m),m)[n-1:n-1+N]; sh=sh*k2(db(r)); sh=(np.tanh(sh*1.25)/1.25).astype('f4')
    ev=boom+th+last; e=fast(ev,.05); f=fast(sh,.05); R=.30; d1=k2(np.maximum(1/np.sqrt(1+(e/R)**2),db(-5))*np.maximum(1/np.sqrt(1+(f/.30)**2),db(-4))); d2=k2(np.maximum(1/np.sqrt(1+(e/(R*.7))**2),db(-6))*np.maximum(1/np.sqrt(1+(f/.30)**2),db(-4)))
    S={}; S['jet']=J*k2(jd*fall)*d1
    S['places']=sum(level(P[k],*v)*(k2(jd) if k in ('sea','open') else 1) for k,v in PL.items())*d1*k2(fall)
    ps=P['passes']; w=lambda a,b:ps*k2((T>a)&(T<b)); S['events']=boom+th+top(w(2.4,3.33),EV['rockR'])+top(w(3.33,4.9),EV['rockL'])
    S['fireworks']=(sh*k2(jd)+last)*k2(fall)
    m=sum(norm(v)*db(MUS[k]) for k,v in o['music'].items() if k!='rise'); m=m*k2(ride(m,TG['music'],2.0,.75)); rs=norm(o['music']['rise'])*db(-36.5); mj=db(env((0,0),(BOOM-.14,0),(BOOM-.03,-15),(BOOM+.9,-6),(BOOM+1.6,0),(LAST-.12,0),(LAST-.02,-9),(LAST+.012,0),(20,0))); S['music']=rs*k2(fall)+m*np.maximum(d2,k2(np.where(T>LAST,.80,0)))*k2(mj*fall)
    head=np.minimum(1,T/.003); return {k:(v*k2(head)).astype('f4') for k,v in S.items()}
def bus(S,ceil=-2.0,target=-14.,trim=((0,0),(20,0))):
    x=sum(S.values()); g=db(env(*trim)); k=1.
    for _ in range(4): h=limiter(x*k2(g*k),db(ceil)*.995); l=lufs(x*k2(g*k*h)); k*=db((target-l)*1.05)
    h=limiter(x*k2(g*k),db(ceil)*.995); print(f'final gain {20*np.log10(k):.1f} dB'); return (g*k*h),h
def wav24(f,a):                           # integers, 24 bit
    b=np.zeros((len(a),2,3),'u1'); v=a.astype('<i4'); 
    for i in range(3): b[:,:,i]=(v>>(8*i))&255
    d=b.tobytes(); import struct; hd=b'RIFF'+struct.pack('<I',36+len(d))+b'WAVEfmt '+struct.pack('<IHHIIHH',16,1,2,SR,SR*6,6,24)+b'data'+struct.pack('<I',len(d)); open(f,'wb').write(hd+d)
