"""Builds the sound of the library film from the recordings in assets_sound/ and the times in layout.py.
    python -P -X utf8 -B sound/mix.py
Writes sound/library_walk_sound.wav (48 kHz, 24 bit, stereo, exactly as long as the film), the separate layers in work/sound/stems/
and work/sound/cues.json with the time of everything that sounds. check.py reads those."""
import sys,json,time,pathlib,subprocess,types,numpy as np
from math import radians,cos,sin
from scipy.signal import butter,sosfiltfilt,sosfilt,fftconvolve,iirnotch,filtfilt
from scipy.ndimage import uniform_filter,gaussian_filter1d
ROOT=pathlib.Path(__file__).resolve().parent.parent; sys.path[:0]=[str(ROOT/'sound')]
import room
SR=room.SR; REC=ROOT/'assets_sound'; WORK=ROOT/'work'/'sound'; OUT=ROOT/'sound'/'library_walk_sound.wav'
TRY=pathlib.Path(sys.argv[sys.argv.index('--try')+1]) if '--try' in sys.argv else None      # --try FILE builds from another timing file into work/sound/try/ and leaves the film's sound alone
if TRY: WORK=WORK/'try'; OUT=WORK/'library_walk_sound.wav'
LOUD=-26.      # loudness of the whole film in LUFS. A quiet room, but the steps still carry on a phone.
def layout():
    """layout.py as it is on disk right now. Somebody else may be saving it, so try again when it is half written."""
    for k in range(6):
        try:
            m=types.ModuleType('layout'); exec(compile((TRY or ROOT/'layout.py').read_text(encoding='utf-8'),'layout.py','exec'),m.__dict__); m.camera(5.); m.foot(5.,True); m.book(15.); return m
        except Exception as e: err=e; time.sleep(2)
    raise err
L=layout(); N=round(L.COUNT/L.FPS*SR); HALL=room.Hall(L); cues=[]
at=lambda t: L.film_frame(t)/L.FPS                 # clock of the walk -> seconds of film
def db(v): return 10**(v/20)
# ---- recordings ----
SHEET=json.loads((ROOT/'sound'/'sources.json').read_text(encoding='utf-8'))
_seen={}
def rec(key,a=0.,b=None,ch=1):
    if (key,ch) not in _seen:
        r=subprocess.run(['ffmpeg','-v','error','-i',str(REC/SHEET[key]['file']),'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
        _seen[key,ch]=np.frombuffer(r,np.float32).reshape(-1,ch).T.astype(float)
    x=_seen[key,ch]; return x[:,int(a*SR):int(b*SR) if b else None].copy()
def pass_(x,lo=None,hi=None,order=2):
    if lo: x=sosfiltfilt(butter(order,lo,'high',fs=SR,output='sos'),x)
    if hi: x=sosfiltfilt(butter(order,hi,'low',fs=SR,output='sos'),x)
    return x
def clean(x,noise,cut=16.,n=1024):
    """Take tape hiss down by up to `cut` dB, measured in a pause of the same recording. Never to nothing, or it warbles."""
    h=n//4; w=np.hanning(n+1)[:n]; pad=np.pad(x,(n,2*n)); S=np.stack([np.fft.rfft(pad[i:i+n]*w) for i in range(0,len(pad)-n,h)])
    P=np.mean([abs(np.fft.rfft(noise[i:i+n]*w))**2 for i in range(0,len(noise)-n,h)],0); q=uniform_filter(abs(S)**2,(3,5)); g=np.sqrt(np.clip(1-2.2*P/np.maximum(q,1e-20),db(-cut)**2,1)); g=uniform_filter(g,(1,3)); out=np.zeros(len(pad))
    for k,i in enumerate(range(0,len(pad)-n,h)): out[i:i+n]+=np.fft.irfft(S[k]*g[k],n)*w
    return out[n:n+len(x)]/1.5
def fade(x,a,b):
    x=x.copy(); i,j=max(1,int(a*SR)),max(1,int(b*SR)); x[:i]*=np.sin(np.linspace(0,np.pi/2,i))**2; x[-j:]*=np.cos(np.linspace(0,np.pi/2,j))**2; return x
def level(x,want,win=.05):
    """Bring the loudest 50 ms to `want` dB."""
    e=np.convolve(x*x,np.ones(int(win*SR))/int(win*SR),'same').max(); return x*db(want)/np.sqrt(e)
def start_of(x,drop=14.):
    """Sample where a knock begins: the first moment within `drop` dB of its peak."""
    e=np.sqrt(np.convolve(x*x,np.ones(24)/24,'same')); return int(np.argmax(e>e.max()*db(-drop)))
stems={k:np.zeros((2,N+4*SR)) for k in ('room','birds','steps','creak','book','pages')}
def listener(t): c=L.camera(t); return c[0],c[1]
def put(stem,x,t,src,name,anchor=0,k=0,wet=1.,**more):
    """The sample `anchor` of the clip sounds at time t of the walk, at the place src."""
    ear,yaw=listener(t); y=HALL.place(x,src,ear,yaw,k,wet); i=round(at(t)*SR)-anchor; a=max(0,-i); m=min(y.shape[1]-a,stems[stem].shape[1]-(i+a))
    if m>0: stems[stem][:,i+a:i+a+m]+=y[:,a:a+m]
    cues.append(dict(stem=stem,name=name,film=round(at(t),4),frame=round(L.film_frame(t),1),place=[round(float(v),2) for v in src],metres=round(float(np.linalg.norm(np.subtract(src,ear))),2),**more))
# ---- steps ----
def takes():
    """Every clean step of one walk on one wooden floor, cut from just before the heel to the end of its echo."""
    x=rec('steps')[0]; s=SHEET['steps']; hiss=x[int(s['pause'][0]*SR):int(s['pause'][1]*SR)]; y=pass_(clean(x,hiss,12.),45); out=[]
    for t in s['impacts']:
        i=int(t*SR); w=y[i-int(.05*SR):i+int(.08*SR)]; j=i-int(.05*SR)+start_of(w); out.append(fade(y[j-int(.006*SR):j+int(.46*SR)],.005,.30))
    return out
def steps():
    clips=takes(); order=SHEET['steps']['order']; assert len(set(order))==len(order); used=0; feet=[]
    for i,t in enumerate(L.STEPS):
        if at(t)<-.35 or at(t)>L.COUNT/L.FPS or i>34: continue
        right=i%2==0; x,y=L.foot(t+.03,right)[:2]; px,py=L.foot(t-.45,right)[:2]; go=float(np.hypot(x-px,y-py)); feet.append((i,t,x,y,go))
    for i,t,x,y,go in feet:
        c=clips[order[used]]; used+=1
        # A short step lands softly. Next to the window the boards lie on the wall and sound tight, in the aisle they span and boom.
        soft=min(1.,go/.85); g=-19.+(20*np.log10(max(soft,.02))*.8); wall=float(np.clip((3.0-y)/2.,0,1)); case=float(np.clip((abs(x)-L.AISLE)/.6,0,1))
        c=c-pass_(c,hi=170)*(1-db(-6*wall-3*case)) if wall+case>0 else c; c=c+pass_(c,lo=1800)*(.55*wall)
        if soft<.7: c=pass_(c,hi=900+3000*soft,order=1)
        put('steps',c*db(g)/db(-17.),t,(x,y,.02),f'step {i} {"right" if i%2==0 else "left"}',anchor=int(.006*SR),k=used,wet=.8,travel=round(go,2),take=order[used-1])
    return feet
def creak(feet):
    """One loose board in the aisle. It speaks just after the foot has taken the weight."""
    i,t,x,y,go=min(feet,key=lambda f: abs(f[3]-5.4)+(9 if abs(f[2])>1 else 0)); s=SHEET['creak']; c=fade(pass_(clean(rec('creak',*s['cut'])[0],rec('creak',*s['pause'])[0],14.),110),.02,.12); put('creak',level(c,-29.),t+.085,(x,y+.25,.0),f'board under step {i}',k=3)
# ---- the book ----
def grain(key,a,b,seconds,lo,hi,seed):
    """A longer even rub from one recording: pieces of it overlapped at places that never repeat in order."""
    x=pass_(rec(key,a,b)[0],lo,hi); e=np.sqrt(np.convolve(x*x,np.ones(2400)/2400,'same')); x=x/np.maximum(e,np.median(e)*.35); n=int(seconds*SR); p=int(.28*SR); out=np.zeros(n+p); rng=np.random.default_rng(seed); w=np.hanning(p); last=-9e9
    for i in range(0,n,p//2):
        while True:
            j=int(rng.integers(0,len(x)-p))
            if abs(j-last)>p//2: break
        last=j; out[i:i+p]+=x[j:j+p]*w
    return out[:n]
def book():
    """The leather sounds exactly as fast as the book slides in the picture, and only while its boards still touch the neighbours."""
    ts=np.arange(L.FLIGHT[1][0]-.1,L.FALL[0]+.4,1/200); y=np.array([L.book(t)[1] for t in ts]); v=np.abs(np.gradient(y,1/200)); inside=np.clip((y+L.BOOK_W-L.HERO_Y)/L.BOOK_W,0,1); clear=float(ts[np.argmax(inside<=.001)])
    grip=np.clip(inside*6,0,1)*np.clip(v/.42,0,1.15)**1.1; n=int((ts[-1]-ts[0])*SR); env=np.interp(np.arange(n)/SR,ts-ts[0],grip); env=np.maximum(sosfilt(butter(1,30,fs=SR,output='sos'),env),0)
    rub=grain('leather',*SHEET['leather']['cut'],n/SR,160,7000,5); src=lambda t: (L.HERO_X,L.HERO_Y+.02,L.book(t)[2]); mid=ts[0]+.5*(ts[-1]-ts[0])
    ear,yaw=listener(clear-.15); wetrub=HALL.place(rub*env*db(-35.),src(mid),ear,yaw,1); i=round(at(ts[0])*SR); m=min(wetrub.shape[1],stems['book'].shape[1]-i); stems['book'][:,i:i+m]+=wetrub[:,:m]
    cues.append(dict(stem='book',name='leather rubs on its neighbours',film=round(at(ts[0]+float(np.argmax(grip>.05))/200),3),end=round(at(clear),3),frame=round(L.film_frame(clear),1),metres=round(float(np.linalg.norm(np.subtract(src(mid),ear))),2)))
    # Each time the book lets go with a jerk, the leather clicks.
    for k in range(3,len(v)-3):
        if v[k]==v[max(0,k-24):k+24].max() and v[k]>.15 and inside[k]>.12 and v[k]>1.6*v[max(0,k-16)]:
            t=float(ts[k])-.03; a,b=SHEET['leather']['ticks'][k%len(SHEET['leather']['ticks'])]; put('book',level(fade(pass_(rec('leather',a,b)[0],120,6000),.004,.08),-38.+6*min(1,v[k]/.45)),t,src(t),'leather lets go',anchor=int(.02*SR),k=k)
    # The neighbour tips into the gap: a brush of leather on the way, then the soft knock, then a second touch.
    a,b=L.FALL; hit=(L.HERO_X,L.HERO_Y+.06,L.HERO_Z+.22)
    s=grain('leather',*SHEET['leather']['cut'],b-a,250,5000,9); put('book',s*np.linspace(0,1,len(s))**2*db(-43.),a,hit,'neighbour starts to tip',k=2)
    for t,g,w,hi in ((b,-23.,0,1500),(b+.19,-37.,1,900)):
        q=SHEET['knock']['hits'][w]; c=pass_(clean(rec('knock',q-.03,q+.42)[0],rec('knock',*SHEET['knock']['pause'])[0],14.),70,hi,1); j=start_of(c); put('book',level(fade(c[max(0,j-240):],.003,.25),g),t,hit,'neighbour knocks' if w==0 else 'neighbour settles',anchor=min(j,240),k=4)
    return clear
def page(q,lo=190,hi=None):
    x=pass_(clean(rec(q[0],q[1],q[2])[0],rec(q[0],*SHEET[q[0]]['pause'])[0],16.),lo,hi); return fade(x,.03,.07)
def pages():
    """The cover pulls the leather of the spine, then each leaf gets its own piece of paper. The loudest part comes as the leaf passes upright and lands."""
    a,b=L.OPEN; pos=lambda t: (lambda q: (q[0],q[1],q[2]+.1))(L.book(t)); n=int((b-a)*SR); u=np.linspace(0,1,n); env=(6*u*(1-u)/1.5)**.8
    put('pages',grain('leather',*SHEET['leather']['cut'],b-a,200,4500,21)*env*db(-52.),a,pos((a+b)/2),'cover opens, leather bends',k=1)
    s=SHEET['paper']['cover']; c=page(s); put('pages',level(c,-44.),a+.30*(b-a),pos(a),'first leaves loosen',k=2)
    for i,((p,q),clip) in enumerate(zip(L.PAGE_TIMES[:-1],SHEET['paper']['leaves'])):      # the last entry is the plate itself. It never turns (action.build), so it makes no sound
        c=page(clip); e=np.convolve(c*c,np.ones(2400)/2400,'same'); peak=int(np.argmax(e)); t=p+.62*(min(q,p+1.2)-p); g=-38. if i in (0,3,7,10) else -41.
        put('pages',level(c,g),t,pos(t),f'leaf {i}',anchor=peak,k=i,wet=.9)
# ---- the room ----
def calm(y):
    """Hold back single ticks and far-off knocks that stick out of a quiet room, so nothing there asks for attention."""
    for lo,win,most in ((3000,.004,2.2),(220,.10,1.5)):
        h=pass_(y,lo); e=np.sqrt(np.convolve((h**2).mean(0),np.ones(int(win*SR))/int(win*SR),'same')); g=np.minimum(1,most*np.median(e)/np.maximum(e,1e-9)); g=gaussian_filter1d(g,win*SR/3); y=y-h*(1-g)
    return y
def bed():
    """A real reading room without anybody speaking. It runs through the whole film."""
    s=SHEET['room']; x=None; f=int(1.5*SR)
    for a,b in s['cuts']:
        y=pass_(rec('room',a,b,2),60)
        for q in s.get('notch',[]): y=filtfilt(*iirnotch(q,9 if q==100 else 14,fs=SR),y)     # mains hum of that building
        y=calm(y)
        y/=np.sqrt((pass_(y,220,6000)**2).mean())          # the pieces come from different minutes, so make them equally loud
        if x is None: x=y
        else: r=np.sqrt(np.linspace(0,1,f)); x[:,-f:]=x[:,-f:]*r[::-1]+y[:,:f]*r; x=np.concatenate((x,y[:,f:]),1)
    assert x.shape[1]>=N; x=x[:,:N]; stems['room'][:,:N]+=x*db(s['level'])/np.sqrt((x**2).mean()); cues.append(dict(stem='room',name='reading room',film=0.,frame=0.))
def birds():
    """Birds in the courtyard. They come in through each window, so they turn with his head and fade as he walks into the hall."""
    s=SHEET['birds']; x=rec('birds',s['cut'][0],s['cut'][0]+N/SR+1.,2)[:,:N+SR]; f0=np.fft.rfftfreq(x.shape[1],1/SR); loss=np.interp(np.log2(np.maximum(f0,20)),np.log2([60,250,1000,3000,8000,16000]),[-30,-20,-5,-7,-15,-26]); x=np.fft.irfft(np.fft.rfft(x)*10**(loss/20),x.shape[1]); x/=np.sqrt((x**2).mean())
    win=[]
    for wall in L.walls().values():
        (ox,oy,_),(ax,ay),_=wall['frame']
        for c,w,n,sill in wall['openings']: win.append((ox+ax*c,oy+ay*c,sill+1.3,w))
    B=4096; f=np.fft.rfftfreq(2*B,1/SR); W=np.hanning(B+1)[:B]; out=np.zeros((2,N+3*B)); mono=x.mean(0); T=HALL.tails[0][:,:int(1.2*SR)]
    # How much of each window he hears at every picture. It never switches, it swells and fades over about a second.
    open_=np.zeros((L.COUNT+1,len(win)))
    for k in range(L.COUNT+1):
        ear,_=listener(L.clock(k)); here=HALL.bay(ear)
        for j,(wx,wy,wz,w) in enumerate(win):
            d=float(np.linalg.norm(np.subtract((wx,wy,wz),ear))); front=1. if wy<.5 else .5         # the court lies outside the entrance wall
            if abs(wx)>L.HALF-.1 and HALL.bay((wx*.6,wy,wz))!=here: front*=.2                         # behind the cases
            open_[k,j]=front*np.sqrt(w)/max(d,1.6)
    open_=gaussian_filter1d(open_,12,axis=0,mode='nearest')
    for i in range(-B//2,N,B//2):
        fr=(i+B/2)/SR*L.FPS; ear,yaw=listener(L.clock(fr)); H=[0,0]; now=open_[int(np.clip(round(fr),0,L.COUNT))]
        for (wx,wy,wz,w),g in zip(win,now):
            if g<.02: continue
            r=max(.3,float(np.linalg.norm(np.subtract((wx,wy,wz),ear)))); e=HALL.ears((wx,wy,wz),ear,yaw,f)
            for c in (0,1): H[c]=H[c]+e[c]*r*g*np.exp(2j*np.pi*f*r/room.C)
        a=max(0,i); seg=np.zeros(B); m=min(B-(a-i),x.shape[1]-a); seg[a-i:a-i+m]=mono[a:a+m]; X=np.fft.rfft(seg*W,2*B)
        for c in (0,1):
            if np.ndim(H[c]): y=np.fft.irfft(X*H[c],2*B); j=i+B//2; out[c,j:j+2*B]+=y[:max(0,out.shape[1]-j)]
    near=out[:,B//2:B//2+N]; total=np.sqrt((open_**2).sum(1)); total=np.interp(np.arange(N)/SR*L.FPS,np.arange(L.COUNT+1),(total/total[:60].mean())**.5)
    far=np.stack([fftconvolve(x[c][:N],T[c])[:N] for c in (0,1)]); far/=np.sqrt((far**2).mean()); near/=np.sqrt((near[:,:3*SR]**2).mean())
    stems['birds'][:,:N]+=db(s['level'])*(near+far*total*db(-6)); cues.append(dict(stem='birds',name='birds behind the glass',film=0.,frame=0.))
def main():
    feet=steps(); creak(feet); clear=book(); pages(); bed(); birds(); n=int(.35*SR); stems['steps'][:,:n]*=np.sin(np.linspace(0,np.pi/2,n))**2      # the film starts 53 ms after a heel, the rest of that step would be a knock at the very start
    mix=sum(v[:,:N] for v in stems.values()); mix=pass_(mix,28)
    import pyloudnorm; have=pyloudnorm.Meter(SR).integrated_loudness(mix.T); g=db(LOUD-have); peak=np.abs(mix).max()*g
    if peak>db(-2.5): g*=db(-2.5)/peak; print('level held back by the loudest peak')
    e=int(.02*SR); shape=np.ones(N); shape[:e]=np.linspace(0,1,e); shape[-int(.25*SR):]=np.cos(np.linspace(0,np.pi/2,int(.25*SR)))**2
    def save(x,p): subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_s24le',str(p)],input=(x*g*shape).T.astype(np.float32).tobytes(),check=True)
    (WORK/'stems').mkdir(parents=True,exist_ok=True); save(mix,OUT); [save(v[:,:N],WORK/'stems'/(k+'.wav')) for k,v in stems.items()]
    json.dump(dict(gain=round(20*np.log10(g),2),clear=round(at(clear),3),cues=sorted(cues,key=lambda c:c['film'])),open(WORK/'cues.json','w'),indent=0)
    print(OUT,round(N/SR,3),'s, gain',round(20*np.log10(g),1),'dB,',len(cues),'cues'); [print(f"{c['film']:7.3f} s  frame {c['frame']:6.1f}  {c['stem']:6} {c['name']}") for c in sorted(cues,key=lambda c:c['film']) if '-v' in sys.argv]
if __name__=='__main__': main()
