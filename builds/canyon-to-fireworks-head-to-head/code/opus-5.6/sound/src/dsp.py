# small audio toolbox: numpy only. Signals are float32 arrays, (n,) mono or (n,2) stereo, 48 kHz.
import numpy as np, json, os
SR=48000; DUR=20.0; N=int(SR*DUR); T=np.arange(N,dtype='f8')/SR
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
db=lambda x:10**(np.asarray(x,dtype='f8')/20)
rng=lambda s:np.random.default_rng(int(round(s*10)))
def sm(a,b,x):
    x=np.clip((np.asarray(x,dtype='f8')-a)/(b-a),0,1); return x*x*(3-2*x)
def env(*kv,t=None):                      # straight lines between (time, value) pairs
    k=np.array(kv,dtype='f8'); return np.interp(T if t is None else t,k[:,0],k[:,1])
def rd(f):
    b=open(f,'rb').read(); i=b.find(b'data')+8; n=(len(b)-i)//8*8; return np.frombuffer(b[i:i+n],'<f4').reshape(-1,2).copy()
import subprocess,functools
@functools.lru_cache(2)
def whole(i):                             # a recording, decoded in memory.
    f=f'{ROOT}/rec/{i}.mp3'
    b=subprocess.run(['ffmpeg','-v','error','-i',f,'-ar','48000','-ac','2','-f','f32le','-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL).stdout; return np.frombuffer(b,'<f4').reshape(-1,2)
def rec(i,a,b): return whole(i)[int(a*SR):int(b*SR)].copy()
def filt(x,g):                            # static filter: g(f)->linear gain
    n=x.shape[0]; m=1<<int(np.ceil(np.log2(n+SR//2))); f=np.fft.rfftfreq(m,1/SR); G=g(np.maximum(f,1.))
    X=np.fft.rfft(x,m,axis=0); X*=G if x.ndim==1 else G[:,None]; return np.fft.irfft(X,m,axis=0)[:n].astype('f4')
hp=lambda c,o=4:(lambda f:1/np.sqrt(1+(c/f)**(2*o)))
lp=lambda c,o=4:(lambda f:1/np.sqrt(1+(f/c)**(2*o)))
bp=lambda a,b,o=3:(lambda f:hp(a,o)(f)*lp(b,o)(f))
bell=lambda c,g,w=.5:(lambda f:db(g*np.exp(-.5*(np.log2(f/c)/w)**2)))
def noise(seed,n=N,g=None,ch=1):
    r=rng(seed); x=r.standard_normal((n,ch) if ch>1 else n).astype('f4'); return filt(x,g) if g else x
def lfo(seed,rate,n=N,lo=-1,hi=1):        # smooth random curve, unit deviation, clipped
    m=int(n/SR*rate)+6; v=rng(seed).standard_normal(m); x=np.arange(n)*(rate/SR)+1; i=x.astype(int); f=x-i; a,b,c,d=v[i-1],v[i],v[i+1],v[i+2]
    return np.clip(b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a))),-2.5,2.5)
def tveq(x,G,win=1024):                   # time-varying filter: G(t[frames,1], f[1,bins]) -> dB
    if x.ndim==2: return np.stack([tveq(x[:,0],G,win),tveq(x[:,1],G,win)],1)
    h=win//4; n=len(x); pad=np.concatenate([np.zeros(win,'f4'),x,np.zeros(win*2,'f4')]); k=(n+2*win)//h; w=np.hanning(win+1)[:win].astype('f4')
    ix=np.arange(k)[:,None]*h; F=np.lib.stride_tricks.sliding_window_view(pad,win)[::h][:k]*w; S=np.fft.rfft(F,axis=1)
    t=((np.arange(k)*h+win/2-win)/SR)[:,None]; f=np.maximum(np.fft.rfftfreq(win,1/SR),10.)[None]; S*=db(G(t,f)); Y=np.fft.irfft(S,win,axis=1)*w
    o=np.zeros(k*h+win); 
    for j in range(4): q=Y[j::4]; o[j*h:j*h+q.size]+=q.reshape(-1)
    return (o[win:win+n]/1.5).astype('f4')
def smooth_env(x,sec):                    # running rms
    p=(x**2).mean(1) if x.ndim==2 else x.astype('f8')**2; n=max(1,int(sec*SR)); c=np.cumsum(np.concatenate([np.full(n,p[:n].mean()),p,np.full(n,p[-n:].mean())])); y=(c[n+n//2:n+n//2+len(p)]-c[n//2:n//2+len(p)])/n; return np.sqrt(np.maximum(y,1e-14))
def norm(x): return x/np.sqrt((x**2).mean()+1e-14)
def bed(parts,n=N,xf=.35,flat=.4,amount=.85):   # one long steady texture out of pieces of recordings
    out=None; X=int(xf*SR); k=0
    while out is None or len(out)<n:
        p=parts[k%len(parts)]; k+=1; p=rec(*p).astype('f8') if isinstance(p,tuple) else p; p=p/(smooth_env(p,flat)[:,None]**amount); p=p/np.sqrt((p**2).mean())
        if out is None: out=p; continue
        r=np.sin(np.linspace(0,np.pi/2,X))[:,None]; out=np.concatenate([out[:-X],out[-X:]*r[::-1]+p[:X]*r,p[X:]])
    return norm(out[:n]).astype('f4')
def steepen(x,k):                         # large sound waves steepen into shocks: this is what the crackle of a jet is
    n=len(x); t=np.arange(n)-k*x.astype('f8'); t=np.maximum.accumulate(t)+np.arange(n)*1e-7; return np.interp(np.arange(n),t,x).astype('f4')
def delay(x,d):                           # x delayed by d(t) seconds, linear interpolation
    n=len(x); return np.interp(np.arange(n)-np.asarray(d)*SR,np.arange(n),x,left=0).astype('f4')
def conv(x,ir):
    n=len(x); m=1<<int(np.ceil(np.log2(n+len(ir)))); f=lambda a:np.fft.rfft(a,m,axis=0); X=f(x); H=f(ir)
    if x.ndim==1 and ir.ndim==2: X=X[:,None]
    return np.fft.irfft(X*H,m,axis=0)[:n].astype('f4')
def hall(seed,rt,pre=.012,lo=120,hi=7000,damp=.5,n=None):   # stereo reverb response: noise that dies away, treble faster
    n=n or int(SR*min(rt*1.3,6)); t=np.arange(n)/SR; r=rng(seed); out=np.zeros((n,2))
    for c,k in ((300,1.15),(1200,1.),(4800,damp),(12000,damp*.55)):
        z=filt(r.standard_normal((n,2)).astype('f4'),lambda f:np.exp(-.5*(np.log2(f/c)/.75)**2)); out+=z*np.exp(-6.9*t/(rt*k))[:,None]
    out=filt(out,bp(lo,hi,2)); a=sm(0,.02,t)[:,None]; out*=a; p=int(pre*SR); out=np.concatenate([np.zeros((p,2)),out])[:n]; return (out/np.sqrt((out**2).sum()/2)).astype('f4')
def pan(x,p,w=1.0):                       # equal power, p -1..1; keeps some of the sound in both ears
    a=(np.clip(np.asarray(p),-1,1)*w+1)*np.pi/4; return np.stack([x*np.cos(a)*1.4142,x*np.sin(a)*1.4142],1).astype('f4')
def put(x,at,n=N,on=0.0):                 # place a clip so that its own moment `on` falls on the film time `at`
    o=np.zeros((n,2),'f4'); s=int(round((at-on)*SR)); x=x if x.ndim==2 else np.stack([x,x],1); a=max(0,s); b=min(n,s+len(x)); o[a:b]=x[a-s:b-s]; return o
C={k:np.interp(T,np.arange(2401)/120,np.array(v)) for k,v in json.load(open(f'{ROOT}/work/curves.json')).items() if k!='t'}
W={k:np.interp(T,np.arange(2401)/120,np.array(v)) for k,v in json.load(open(f'{ROOT}/work/walls.json')).items()}

EV_=json.load(open(f'{ROOT}/work/events.json'))
BOOM=5.60; LAST=19.42; k2=lambda a:np.asarray(a)[:,None]
