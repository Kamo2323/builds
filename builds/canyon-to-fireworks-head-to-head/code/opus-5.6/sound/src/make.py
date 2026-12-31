# the whole sound: python3 src/make.py  (after tools/build.py). Writes stems/ and jet-sound-2.wav and prints what matters.
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mix import *; import mix, time
t0=time.time(); S=stems(load()); TRIM=((0,0),(20,0))
if os.path.exists(f'{ROOT}/src/trim.json'): TRIM=json.load(open(f'{ROOT}/src/trim.json'))
g,h=bus(S,trim=TRIM); q=2**23; I={k:np.round(np.clip(v*k2(g),-1,1)*(q-1)).astype('i4') for k,v in S.items()}; m=sum(I.values()); assert np.abs(m).max()<q
os.makedirs(f'{ROOT}/stems',exist_ok=True); [wav24(f'{ROOT}/stems/{i+1}-{k}.wav',v) for i,(k,v) in enumerate(I.items())]; wav24(f'{ROOT}/jet-sound-2.wav',m)
x=(m/q).astype('f4'); F={k:(v/q).astype('f4') for k,v in I.items()}; H=10*SR
print(f'whole {lufs(x):.2f}  0-10 {lufs(x[:H]):.2f}  10-20 {lufs(x[H:]):.2f} LUFS  true peak {20*np.log10(tp(x).max()):.2f}  limiter max {20*np.log10(h.min()):.1f} dB, mean {20*np.log10(h).mean():.2f}')
ph=lambda a:filt(a.mean(1),lambda f:hp(380,3)(f)*lp(14000,2)(f)); s=lambda a:np.array([10*np.log10((a[int(t*SR):int(t*SR+SR/2)]**2).mean()+1e-10) for t in np.arange(0,20,.5)])
b=[L_(blocks(x,.5,.5))]+[L_(blocks(v,.5,.5)) for v in F.values()]; p=[s(ph(x))]+[s(ph(v)) for v in F.values()]; mo=lufs(np.repeat(x.mean(1)[:,None],2,1)); print(f'mono fold {mo:.2f} LUFS')
print('  sec |  loudness: all '+' '.join(f'{k:>7s}' for k in F)+' | phone, mono: all '+' '.join(f'{k:>7s}' for k in F)+' | correlation')
for i,t in enumerate(np.arange(0,20,.5)): z=x[int(t*SR):int(t*SR+SR/2)]; print(f'{t:5.1f} | {b[0][i]:14.1f} '+' '.join(f'{max(v[i],-99):7.1f}' for v in b[1:])+f' | {p[0][i]:16.1f} '+' '.join(f'{max(v[i],-99):7.1f}' for v in p[1:])+f' | {np.corrcoef(z.T)[0,1]:5.2f}')
print(round(time.time()-t0,1),'s')
