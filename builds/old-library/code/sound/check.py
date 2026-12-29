"""Measures the finished sound. Nobody has listened to it, so this is what we know about it.
    python -P -X utf8 -B sound/check.py           numbers and pictures in work/sound/pic/
    python -P -X utf8 -B sound/check.py speech    also lets a speech recogniser try to write down words"""
import sys,json,re,pathlib,subprocess,numpy as np,cv2
from scipy.signal import butter,sosfiltfilt,resample_poly
cv2.setNumThreads(1); ROOT=pathlib.Path(__file__).resolve().parent.parent; W=ROOT/'work'/'sound'; SR=48000; FILM=ROOT/'sound'/'library_walk_sound.wav'
def read(p): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).T.astype(float)
dB=lambda v: 20*np.log10(np.maximum(v,1e-9)); info=json.load(open(W/'cues.json')); cues=info['cues']; x=read(FILM); m=x.mean(0); N=len(m); stems={k:read(W/'stems'/(k+'.wav')) for k in ('room','birds','steps','creak','book','pages')}; bad=[]
def say(ok,text): print('ok  ' if ok else 'LOOK',text); bad.append(text) if not ok else None
p=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,sample_rate,channels,duration','-of','csv=p=0',str(FILM)],capture_output=True,text=True).stdout.strip(); say(p.startswith('pcm_s24le,48000,2,24.000000') and N==1152000,f'file: {p}, {N} samples')
e=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(FILM),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[-1]; I,R,P=[float(re.search(k+r':\s+(-?[\d.]+)',e)[1]) for k in ('I','LRA','Peak')]; say(-28<I<-20 and P<-1,f'loudness {I} LUFS, range {R} LU, true peak {P} dBTP')
env=lambda s,n=24: np.sqrt(np.convolve(s*s,np.ones(n)/n,'same'))
def hit(s,t,a=.05,b=.07):
    """First moment within 14 dB of the loudest point around t."""
    i=max(0,int((t-a)*SR)); w=env(s[i:int((t+b)*SR)]); return (i+int(np.argmax(w>w.max()*10**(-14/20))))/SR
import types; L=types.ModuleType('L'); exec(compile((ROOT/'layout.py').read_text(encoding='utf-8'),'layout.py','exec'),L.__dict__)
steps=[c for c in cues if c['stem']=='steps']; off=[]; offm=[]
hp=sosfiltfilt(butter(2,150,'high',fs=SR,output='sos'),m)
for c in steps:
    t=L.film_frame(L.STEPS[int(c['name'].split()[1])])/L.FPS
    if t<.06: continue
    off.append((hit(stems['steps'].mean(0),t)-t)*1000); loud=env(stems['steps'].mean(0)[int(t*SR):int((t+.1)*SR)],480).max()>10**(-26/20); offm+=[(hit(m,t)-t)*1000] if loud else []
say(max(map(abs,off))<15,f'{len(off)} steps against the table in layout.py: {min(off):+.1f} to {max(off):+.1f} ms on the step layer, {min(offm):+.1f} to {max(offm):+.1f} ms in the full mix for the {len(offm)} louder ones (sound needs 5 ms from floor to ear)')
from numpy.fft import rfft,irfft
def alike(a,b): n=len(a)*2; c=irfft(rfft(a,n)*np.conj(rfft(b,n)),n); return np.abs(c).max()/np.sqrt((a*a).sum()*(b*b).sum())
cut=[stems['steps'].mean(0)[int(c['film']*SR):int((c['film']+.35)*SR)] for c in steps if c['film']>0]; q=[alike(a,b) for i,a in enumerate(cut) for b in cut[:i]]; say(max(q)<.9 and len({c['take'] for c in steps})==len(steps),f'{len(steps)} steps from {len({c["take"] for c in steps})} different takes, most alike pair {max(q):.2f} (1 = the same)')
lv=[dB(env(s,2400).max()) for s in cut]; say(True,f'step loudness {min(lv):.0f} to {max(lv):.0f} dB, walking steps vary by {np.std(lv[:-4]):.1f} dB')
for stem,name in (('book','neighbour knocks'),('creak','board')):
    for c in cues:
        if c['stem']==stem and c['name'].startswith(name): g=(hit(stems[stem].mean(0),c['film'],.03,.12)-c['film'])*1000; say(abs(g)<(15 if stem=='book' else 60),f"{c['name']}: {g:+.1f} ms from its time {c['film']} s, frame {c['frame']}")
def tone(c):
    w=stems['steps'].mean(0)[int(c['film']*SR):int((c['film']+.25)*SR)]; F=np.abs(np.fft.rfft(w,1<<15))**2; f=np.fft.rfftfreq(1<<15,1/SR); b=[F[(f>a)&(f<z)].sum() for a,z in ((40,170),(170,1500),(1500,9000))]; return [10*np.log10(b[0]/b[1]),10*np.log10(b[2]/b[1])]
zone={'window':[c for c in steps if c['film']>0 and c['place'][1]<1.2 and c['place'][0]<-1.4],'aisle':[c for c in steps if abs(c['place'][0])<1 and c['place'][1]>3],'bay':[c for c in steps if 1.7<c['place'][0]<3.6]}
print('     step tone, boom below 170 Hz and brightness above 1500 Hz against the middle, in dB:',{k:[round(float(v),1) for v in np.mean([tone(c) for c in q],0)] for k,q in zone.items()})
last=stems['pages'].mean(0); k_=env(last,2400); pe=int(np.where(k_>k_.max()*10**(-30/20))[0][-1])/SR; say(abs(pe-L.film_frame(L.PAGE_TIMES[-2][1])/L.FPS)<.6,f'paper falls quiet at {pe:.2f} s, the last leaf that turns lands at {L.film_frame(L.PAGE_TIMES[-2][1])/L.FPS:.2f} s in the picture')
q=float(dB(np.abs(stems['steps'][:,:int(.1*SR)]).max())); say(q<-30,f'the step before the first frame is gone, {q:.0f} dB in the first tenth of a second')
# clicks: a click is a burst above 12 kHz for less than a millisecond, where the old recordings have nothing
h=sosfiltfilt(butter(6,13000,'high',fs=SR,output='sos'),x,axis=1); k=N//24; e=np.sqrt((h[:,:k*24].reshape(2,k,24)**2).mean(2)).max(0); base=np.array([np.median(e[max(0,i-40):i+40]) for i in range(k)]); c_=[(round(i*24/SR,3),round(float(dB(e[i])),0)) for i in range(k) if e[i]>10*base[i] and dB(e[i])>-75]; who=lambda t: max(stems,key=lambda k: np.abs(sosfiltfilt(butter(6,13000,'high',fs=SR,output='sos'),stems[k].mean(0)[max(0,int((t-.05)*SR)):int((t+.05)*SR)])).max()); c_=[(t,v,who(t)) for t,v in c_]; say(not [c for c in c_ if c[2]!='room' or c[1]>-50],f'clicks: {len(c_)} {c_[:8]} (a faint tick on the room layer is in the original recording)')
j=np.abs(np.diff(x,axis=1)).max(); say(j<.45,f'largest jump between two samples {j:.3f}')
r=dB(np.sqrt((m[:N//4800*4800].reshape(-1,4800)**2).mean(1))); r2=r[2:-4]; say(r2.min()>-62,f'never silent: quietest tenth of a second {r2.min():.1f} dB, room layer {dB(np.sqrt((stems["room"]**2).mean())):.1f} dB, birds {dB(np.sqrt((stems["birds"][:,:SR*2]**2).mean())):.1f} dB at the window and {dB(np.sqrt((stems["birds"][:,SR*8:SR*10]**2).mean())):.1f} dB in the aisle')
bed=(stems['room']+stems['birds']).mean(0); F=np.abs(np.fft.rfft(bed*np.hanning(N))); f=np.fft.rfftfreq(N,1/SR); H={}
for a in (50,60,100,120,150,180,200,240,300): z=(f>a-.4)&(f<a+.4); s=(f>a-12)&(f<a+12)&~((f>a-1.5)&(f<a+1.5)); H[a]=round(float(dB(F[z].max())-dB(np.sqrt((F[s]**2).mean()))-6),0)
say(max(H.values())<8,f'hum above its surroundings in dB: {H}')
lr=np.corrcoef(x)[0,1]; mono=dB(np.sqrt((m**2).mean()))-dB(np.sqrt((x**2).mean())); say(lr>.2 and mono>-3,f'left and right alike {lr:.2f}, loss in mono {mono:.1f} dB, dc {abs(x.mean(1)).max():.5f}'); b=stems['birds']; s=[round(float(dB(np.sqrt((b[1,i*SR:i*SR+SR]**2).mean()))-dB(np.sqrt((b[0,i*SR:i*SR+SR]**2).mean()))),1) for i in range(0,24,2)]; print('     birds, right minus left in dB, every 2 s:',s)
import faster_whisper.vad as V
def talk(s): y=resample_poly(s,1,3).astype(np.float32); y=y/max(1e-6,np.abs(y).max())*.5; y=np.pad(y,(0,-len(y)%512)); return V.get_vad_model()(y).ravel()
for n,s in [('full mix',m),('room layer',stems['room'].mean(0)),('birds layer',stems['birds'].mean(0)),('book and paper',(stems['book']+stems['pages']).mean(0))]: q=talk(s); say((q>.5).mean()<.01,f'speech detector on {n}: highest {q.max():.2f}, above one half for {100*(q>.5).mean():.1f} % of the time'+(f', at {[round(i*.032,1) for i in np.where(q>.5)[0][:12]]} s' if (q>.5).any() else ''))
if 'speech' in sys.argv:
    from faster_whisper import WhisperModel
    w=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
    for n,s in (('full mix',m),('room, 20 dB louder',stems['room'].mean(0)*10)):
        g,_=w.transcribe(resample_poly(s,1,3).astype(np.float32),beam_size=1,condition_on_previous_text=False,language='en'); print('     recogniser on',n,':',[(round(a.start,1),a.text.strip(),'not speech %.2f'%a.no_speech_prob) for a in g] or 'no words')
# pictures
def spec(s,H=300,w=1500):
    n=2048; hop=(N-n)//w; win=np.hanning(n); S=np.stack([dB(np.abs(np.fft.rfft(s[i*hop:i*hop+n]*win))/(n/4)) for i in range(w)],1); g=np.fft.rfftfreq(n,1/SR); y=np.geomspace(18000,40,H); im=np.clip((S[np.clip(np.searchsorted(g,y),1,len(g)-1)]+115)/85,0,1); im=cv2.applyColorMap((im*255).astype(np.uint8),cv2.COLORMAP_INFERNO)
    for fr in (100,1000,10000): cv2.putText(im,str(fr),(2,int(np.argmin(abs(y-fr)))),0,.4,(255,255,255),1)
    return im
col=dict(room=(150,150,150),birds=(120,220,120),steps=(90,170,255),creak=(80,80,255),book=(255,160,90),pages=(255,120,230)); im=spec(m); ln=np.full((330,1500,3),18,np.uint8); w=N//1500
for d in range(-70,-9,10): y=int(320-(d+75)*4.6); cv2.line(ln,(0,y),(1500,y),(50,50,50),1); cv2.putText(ln,f'{d}',(2,y-2),0,.38,(150,150,150),1)
for k,v in stems.items():
    r=dB(np.sqrt((v.mean(0)[:w*1500].reshape(1500,w)**2).mean(1))); cv2.polylines(ln,[np.stack([np.arange(1500),np.clip(320-(r+75)*4.6,0,328)],1).astype(np.int32)],False,col[k],1); cv2.putText(ln,k,(1420,20+18*list(stems).index(k)),0,.45,col[k],1)
for fr in range(0,721,60): X=min(1499,int(fr/720*1500)); cv2.line(ln,(X,0),(X,6),(255,255,255),1); cv2.putText(ln,f'f{fr}',(X+2,14),0,.38,(255,255,255),1)
for c in steps: X=int(c['film']/24*1500); cv2.line(im,(X,0),(X,10),(0,255,0),1)
cv2.imwrite(str(W/'pic'/'mix.jpg'),np.vstack((im,ln)),[cv2.IMWRITE_JPEG_QUALITY,85])
print('to look at:',len(bad),'| picture work/sound/pic/mix.jpg')
