# octave balance and crackle of the jet stem next to real jets on full afterburner, each set to the same loudness
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'src')); from mix import *
def r24(f): b=np.frombuffer(open(f,'rb').read()[44:],'u1').reshape(-1,3); return ((b[:,0].astype('i4')|(b[:,1].astype('i4')<<8)|(b[:,2].astype('i1').astype('i4')<<16)).reshape(-1,2)/2**23).astype('f4')
Fq=(31,63,125,250,500,1000,2000,4000,8000,14000); print('                 '+' '.join(f'{f:6d}' for f in Fq)+'   slope skew, crest')
def show(nm,z):
    z=z*db(-18-float(L_(blocks(z,.4,.1)).mean())); m=z.mean(1); P=np.abs(np.fft.rfft(m*np.hanning(len(m))))**2; f=np.fft.rfftfreq(len(m),1/SR); h=filt(m,hp(250,2)); d=np.diff(h); print(f'{nm:16s} '+' '.join(f'{10*np.log10(P[(f>=c/1.414)&(f<c*1.414)].sum()/len(m)**2*4+1e-14):6.1f}' for c in Fq)+f'   {((d-d.mean())**3).mean()/d.std()**3:5.2f}  {20*np.log10(np.abs(h).max()/h.std()):4.1f}')
for nm,i,a,b in (('F/A-18 close',395419,184.2,187.8),('F/A-18 pass',395419,40.2,42.4),('US jet flyby',189446,2.6,6.4),('Eurofighter',162242,9.2,12.8),('F-15',324370,8,11.5),('ground run',104883,10,20)): show(nm,rec(i,a,b))
j=r24(f'{ROOT}/stems/1-jet.wav'); 
for nm,a,b in (('jet canyon',.5,3.3),('jet sea',4,5.3),('jet storm',8.8,11),('jet bay',12.2,14),('jet show',16,19.2)): show(nm,j[int(a*SR):int(b*SR)])
