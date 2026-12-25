"""An original 48 beat loop. Synthesis, mix and convolution at 48 kHz."""
import numpy as np
from scipy import signal
from scipy.io.wavfile import write,read
from math import pi
sr=48000
N=30*sr
rng=np.random.default_rng(411)
u=rng.uniform
buf=np.zeros((N,2))
tau=2*pi
def seconds(d):return np.arange(int(sr*d))/sr
def filtered(n,lo,hi):
 noise=rng.standard_normal(n)
 out=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=sr,output='sos'),noise)
 return out/(out.std()+1e-10)
def add(at,wave,level,pan=0):
 wave=wave*level
 n=round(at*sr)%N
 gains=np.sqrt([.5-.48*pan,.5+.48*pan])
 l=min(len(wave),N-n)
 buf[n:n+l]+=wave[:l,None]*gains
 if l<len(wave):buf[:len(wave)-l]+=wave[l:,None]*gains
def note(m):return 440*2**((m-69)/12)
def string(at,m,level=.14,pan=0,d=2.7,bell=False):
 t=seconds(d);f=note(m)
 phase=tau*f*(t+.00034*(1-np.exp(-66*t)))
 wave=0
 for j,ratio in enumerate([1,2.008,2.69,4.075,5.51,7.77] if bell else [1,2.002,3.012,4.018,5.036,6.077]):
  wave+=np.sin(phase*ratio+u(-.11,.11))*np.exp(-(3.81+.77*j)*t/d)/(j+1)**1.39
 wave+=.065*filtered(len(t),1100,5500)*np.exp(-86*t)
 add(at,wave*(1-np.exp(-t*700))*(1-np.exp(-16*(d-t))),level,pan)
def chord(at,notes,d,gain):
 t=seconds(d)
 for j,m in enumerate(notes):
  f=note(m);vib=.12*np.sin(tau*u(3.88,5.1)*t)
  ph=tau*f*t+vib
  wave=np.sin(ph)+.25*np.sin(ph*2+.21)+.119*np.sin(ph*3-.14)+.13*np.cos(tau*f*1.003*t)
  add(at+j*.055,wave*np.sin(pi*t/d)**1.31,gain*(.75**(j*.57)),u(-.5,.5))
def drum(at,level):
 t=seconds(1.33);ph=tau*(50*t+3.45*(1-np.exp(-19*t)))
 wave=np.sin(ph)+.34*np.sin(ph*1.59)+.22*filtered(len(t),115,860)*np.exp(-30*t)
 add(at,wave*(1-np.exp(-360*t))*np.exp(-5.96*t),level)
def gust(at,d,gain,lo,hi,pan=0):
 t=seconds(d);w=filtered(len(t),lo,hi)
 add(at,w*np.sin(pi*t/d)**2.2,gain,pan)
def water(at,d,gain,pan):
 gust(at,d,gain,310,3800,pan)
 for _ in range(round(d*91)):
  t=seconds(.09);f=u(390,2550);wave=np.sin(tau*f*(t+3.8*t*t))*np.exp(-t*84)*(1-np.exp(-800*t))
  add(at+u(0,d),wave,gain*u(.08,.38),np.clip(pan+u(-.28,.28),-1,1))
for at,ns,d,g in [(-1.72,[38,45,57,64,69],5.93,.077),(2.05,[35,42,50,57,62],5.81,.062),(5.9,[31,38,47,54,57],5.21,.055),(9.63,[33,40,52,59,64],4.64,.061),(13.28,[38,57,64],3.54,.022),(15.51,[35,42,50,54,61],5.8,.062),(19.17,[31,43,50,57,62],5.9,.073),(22.39,[38,45,54,57,64,69],5.67,.086),(26.42,[33,45,52,59,62],4.4,.064)]:
 chord(at,ns,d,g)
for beat,m in [(0,74),(1.5,81),(2,78),(3.5,76),(5,69),(5.5,71),(6,74),(7,69),(8,62),(10,59),(11,62),(12,66),(13,69),(13.5,74),(14.5,71),(16,69),(17.5,64),(18,66),(19,69),(20,76),(21,74),(26,62),(27,66),(28.5,69),(29,71),(30,74),(31,78),(32,76),(33.5,71),(34,74),(35,76),(36,78),(37,81),(38,86),(40,81),(41.5,78),(43,76),(43.5,74),(44,69),(46,64),(47,69)]:
 string(beat*.625,m,.106 if beat%2==0 else .071,u(-.57,.57),2.85)
for at,m in [(.02,86),(2.02,81),(6.85,78),(11.49,86),(14.92,90),(17.95,76),(18.3,81),(20.49,86),(21.64,90),(22.06,93),(23.91,98),(26.63,93),(28.81,81)]:
 string(at,m,.052,u(-.7,.7),3.29,True)
for beat in [0,5,8,10,11.5,12,15,16,18.5,20,26,28,30,31,32,33.5,35,36,37.5,38,42,44]:
 drum(beat*.625,.16 if beat%4==0 else .083)
for start in (1.63,3.16,6.94,9.23,10.94,13.3,16.3,17.92,20,22.58,23.24,24.78,25.39,26.01,27.28):
 gust(start-.2,.73,.027,80,680,u(-.7,.7))
for a in [-2,1.27,5,7.3,10.6,15.78,19.5,23.12,26.49]:
 gust(a,4.62,.009,215,3200,u(-.71,.71))
water(3.38,2.92,.048,-.74)
water(6.27,7.21,.017,.19)
for at,pan in [(7.88,-.75),(8.02,.75),(8.48,-.56),(8.81,.65)]:
 water(at,.58,.051,pan);gust(at,.24,.046,90,790,pan)
for a in (7.21,9.49,11.17):gust(a-.27,.59,.041,50,250,0)
t=seconds(.87)
add(14.913,np.sin(tau*(733*t+1893*t*t))*(1-np.exp(-870*t))*np.exp(-20*t),.105,-.13)
for at,pan in [(24.59,.66),(25.21,-.32),(25.78,-.77),(26.14,.42)]:
 t=seconds(.472);ph=tau*np.cumsum(704+141*np.sin(pi*t/.472)+13*np.sin(71*t))/sr
 wave=np.sin(ph)+.52*np.sin(2*ph)+.37*np.sin(3*ph)+.12*np.sin(4*ph)
 add(at,wave*np.sin(pi*t/.472)**2.5,.017,pan)
# Circular reverb keeps the tail audible on the first beat.
for j in range(2):
 t=seconds(2.82);ir=filtered(len(t),135,6220)*np.exp(-2.51*t)
 ir[:1347]=0;ir*=.179/np.linalg.norm(ir)
 for k in [.073,.119,.283,.469]:ir[int(k*sr)]+=.071
 buf[:,j]+=np.fft.irfft(np.fft.rfft(ir,N)*np.fft.rfft(buf[:,j]),N)
buf=np.tanh(buf*1.53);buf*=.894/np.abs(buf).max()
target='out/astra-cbc-score.wav'
write(target,sr,np.round(32767*buf).astype(np.int16))
rate,y=read(target)
assert y.shape==(1440000,2) and rate==48000
print('Audio',rate,'Hz',y.shape,'peak',abs(y.astype(float)).max(),'RMS dBFS',round(20*np.log10(np.mean(buf**2)**.5),2))
print('Loop step',y[0]-y[-1],'channel samples, clipped samples',np.sum(np.abs(y)==32767))
