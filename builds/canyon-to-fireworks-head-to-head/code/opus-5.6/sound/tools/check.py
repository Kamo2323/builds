# checks the finished master and stems: exact sum, attack times against the film, biggest moments, octave balance, clicks, tail, the turbine line, the canyon echo
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'src')); from mix import *
def r24(f): b=np.frombuffer(open(f,'rb').read()[44:],'u1').reshape(-1,3); return (b[:,0].astype('i4')|(b[:,1].astype('i4')<<8)|(b[:,2].astype('i1').astype('i4')<<16)).reshape(-1,2)
n=sorted(os.listdir(f'{ROOT}/stems')); I={k[2:-4]:r24(f'{ROOT}/stems/{k}') for k in n}; m=r24(f'{ROOT}/jet-sound-2.wav'); print('samples',m.shape,'stems add up exactly:',bool((sum(I.values())==m).all())); q=2.**23; x=(m/q).astype('f4'); S={k:(v/q).astype('f4') for k,v in I.items()}
def env_(y,h=24): return 10*np.log10(np.convolve((y**2).sum(1) if y.ndim==2 else y**2,np.ones(96)/96,'same')[::h]+1e-10)
E={k:env_(v) for k,v in S.items()}; X=env_(x); PH=env_(filt(x.mean(1),lambda f:hp(380,3)(f)*lp(14000,2)(f)))
def attack(e,t,a=.05,b=.09):                 # steepest rise near t, seconds and how far it jumps
    i=int((t-a)*2000); w=e[i:i+int((a+b)*2000)]; best=max(range(16,len(w)-10),key=lambda k:w[k:k+8].mean()-w[k-14:k-2].mean()); return (i+best)/2000,w[best:best+40].max()-w[best-16:best-2].mean()
print('attacks: event, film time, sound in its stem, difference in frames | jump in the stem, in the master, on a phone (dB)')
L=[('boom',BOOM,'events')]+[(f'strike {e["bolt"]}',e['t'],'events') for e in EV_['flash'] if e['bolt']]+[(f'{s["kind"]} {s["dist"]} m',s['t'],'fireworks') for s in sorted(EV_['shells'],key=lambda s:s['t'])]
for nm,t,k in L: a,j=attack(E[k],t); f=lambda e:e[int(t*2000):int(t*2000)+60].max()-e[int(t*2000)-40:int(t*2000)-4].mean(); print(f'  {nm:16s} {t:6.2f} {a:7.3f} {(a-t)*60:5.1f} | {j:5.1f} {f(X):5.1f} {f(PH):5.1f}')
for ln in (.4,.1): b=L_(blocks(x,ln,.02)); o=np.argsort(-b); p=[]; [p.append(int(i)) for i in o if all(abs(i-j)*.02>.6 for j in p) and len(p)<7]; print(f'loudest {ln*1000:.0f} ms:',' '.join(f'{i*.02:.2f}s {b[i]:.1f}' for i in p))
y_=filt(x.mean(1),lambda f:hp(380,3)(f)*lp(14000,2)(f)); print('on a phone, loudest 400 and 100 ms (dB):',' '.join(f'{n_} {max(10*np.log10((y_[int((a+q*.01)*SR):int((a+q*.01+l_)*SR)]**2).mean()+1e-12) for q in range(max(1,int((b-a-l_)*100)))):.1f}' for l_ in (.4,.1) for n_,a,b in (('start',0,.6),('boom',5.6,6.2),('strike 5',10.78,11.3),('show',16,19.3),('last',19.42,19.99))))
Fq=(31,63,125,250,500,1000,2000,4000,8000,14000); print('octaves        '+' '.join(f'{f:6d}' for f in Fq))
for nm,a,b in (('canyon',.3,3.3),('sea',4.1,5.4),('boom',5.6,6.0),('after',6.3,7.2),('storm',8.6,10.9),('bay',12,14),('show',16,19.3),('last',19.42,19.9)):
    for k,y in (('all',x),('jet',S['jet'])): z=y[int(a*SR):int(b*SR)].mean(1); P=np.abs(np.fft.rfft(z*np.hanning(len(z))))**2; f=np.fft.rfftfreq(len(z),1/SR); print(f'{nm:7s}{k:5s} '+' '.join(f'{10*np.log10(P[(f>=c/1.414)&(f<c*1.414)].sum()/len(z)**2*4+1e-14):6.1f}' for c in Fq))
import jet
def tnr(y,t,f0,ln=.18): z=y[int(t*SR):int((t+ln)*SR)].mean(1); P=np.abs(np.fft.rfft(z*np.hanning(len(z)),1<<15))**2; f=np.fft.rfftfreq(1<<15,1/SR); w=np.abs(f-f0)<f0*.02; i=np.argmax(P*w); near=(np.abs(f-f[i])<14); cb=(np.abs(f-f[i])<f0*.08)&(np.abs(f-f[i])>24); return 10*np.log10(P[near].sum()/(P[cb].sum()))
print('turbine against its band, dB:','  '.join(f'{t}s {max(tnr(x,t,2360*jet.pitch[int(t*SR)]),tnr(x,t,2945*jet.pitch[int(t*SR)])):.0f}' for t in (.3,1,2,3,4.5,5.2,6.8,7.8,9,9.6,10.4,11.3,12.5,14,15,16.3,17.2,18.2,18.9)))
for k,y in S.items():
    d2=np.abs(np.diff(y,n=2,axis=0)).max(1); qn=np.sqrt((np.diff(y,n=2,axis=0)**2).mean(1)); loc=np.sqrt(np.convolve(qn**2,np.ones(2400)/2400,'same')+1e-12); r=np.where(qn>2e-3,d2/loc,0); o=[]
    for i in np.argsort(-r)[:3000]:
        if all(abs(i-j)>4800 for j in o): o.append(int(i))
        if len(o)>4: break
    print(f'{k:9s} offset {y.mean():.5f} sharpest:',' '.join(f'{i/SR:.3f}s x{r[i]:.0f}' for i in o))
e=[10*np.log10((x[int(a*SR):int(a*SR)+480]**2).mean()+1e-12) for a in np.arange(19.4,20,.02)]; print('19.40 on, 20 ms steps:',' '.join(f'{v:.0f}' for v in e)); print('last sample',m[-1],'first',m[0],m[1]); e=[10*np.log10((x[int(a*SR):int(a*SR)+1200]**2).mean()+1e-12) for a in np.arange(0,.6,.025)]; print('first 0.6 s:',' '.join(f'{v:.0f}' for v in e))

import shells as SH_, places as PL_                # every shell alone: does its bang start at once? And one click in the canyon, to read the echo times
z=[]
for i,s in enumerate(EV_['shells'][:-0 or None]): h,p=SH_.burst(i,s); e=np.abs(h).max(1); z.append(int(np.argmax(e>.3*e[:4800].max()))/SR*1000)
print('each burst alone: time from its film moment to the bang, ms, largest',round(max(z),1))
for t0 in (.6,1.6,2.6):
    c=np.zeros((N,2),'f4'); c[int(t0*SR):int(t0*SR)+24]=1; y=np.abs(PL_.canyon(c)); o=[]
    for ch,wl in ((0,'L'),(1,'R')): e=np.convolve(y[int(t0*SR):int((t0+.9)*SR),ch],np.ones(48)/48,'same'); i=int(np.argmax(e[int(.24*SR):]))+int(.24*SR); w=W[wl][int(t0*SR)+i]; d=C['dist'][int(t0*SR)+i]; o.append(f'{wl} {i/SR*1000:.0f} ms (wall {w:.0f} m gives {((np.hypot(2*w,d)-d)/343+.02)*1000:.0f})')
    print(f'click at {t0} s comes back:',', '.join(o))
