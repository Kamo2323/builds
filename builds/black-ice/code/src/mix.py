"""Stereo 48 kHz field mix. Cue impacts from solver events and camera contacts."""
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal,ndimage as ndi
from pathlib import Path
from motion import camera,stride,ease
import json
rng=np.random.default_rng(116)
F=48000
T=np.arange(15*F)/F
bus=np.zeros((len(T),2))
events=np.load('work/events.npz')
sounds={p.stem:sf.read(p,always_2d=True)[0] for p in Path('sfx').glob('*.wav')}
cues=[]
def filt(x,cut,mode='lowpass',order=2):
    return signal.sosfilt(signal.butter(order,cut,mode,fs=F,output='sos'),x,axis=0)
def tone(duration):return np.arange(int(F*duration))/F
def put(x,t,db,pan=0,rate=1,lp=None,length=None,attack=.002,rel=.027,reverse=False,tag=None):
    if isinstance(x,str):
        tag=tag or x
        x=sounds[x]
    if x.ndim==1:x=np.stack([x,x],1)
    if reverse:x=x[::-1]
    if length:x=x[:int(length*F*rate)]
    if rate!=1:
        i=np.arange(0,len(x)-1,rate)
        x=np.column_stack([np.interp(i,np.arange(len(y)),y) for y in x.T])
    if lp:x=filt(x,lp)
    x=x/(np.max(abs(x))+1e-8)
    q=np.arange(len(x))/F
    env=np.minimum(np.clip(q/attack,0,1),np.clip((len(x)/F-q)/rel,0,1))
    pan=np.clip(pan,-.97,.97)
    x*=env[:,None]*10**(db/20)*np.sqrt([1-pan,1+pan])
    i=round(t*F)
    if i<0:x=x[-i:];i=0
    if i>=len(bus):return
    bus[i:i+len(x)]+=x[:len(bus)-i]
    if tag:cues.append([round(t,4),round(t*30),tag,round(float(pan),2)])
def call(t,duration,db,drift,pan):
    # A descending moan with unstable upper harmonics and resonant throat noise.
    q=tone(duration);u=q/duration
    hz=np.interp(u,[0,.12,.29,.43,.69,.92,1],[58,74,78,67,48,53,43])*drift
    hz+=.98*np.sin(q*7.7)+.75*np.sin(q*13.4)+.19*np.sin(q*44)
    phase=2*np.pi*np.cumsum(hz)/F
    rough=filt(rng.normal(size=len(q)),67)*2
    sound=sum(np.sin(phase*i+.6*np.sin(q*4+i)+.35*rough*i)*a for i,a in enumerate([0,1,.46,.39,.2,.17,.08,.074,.027,.02]))
    sound*=np.sin(np.pi*u)**1.37*(1+rough)
    put(sound,t,db,pan,tag='whale')
    put(sound,t+.287,db-10,-pan,rate=.986,lp=365)
def hit(t,db,hz=53,duration=.71):
    q=tone(duration)
    phase=2*np.pi*(q*hz*.68+1.23*(1-np.exp(-q*58))+hz*.054*(1-np.exp(-q*8)))
    A=np.sin(phase)*np.exp(-q*4.4)+np.sin(2*phase)*.31*np.exp(-q*8)
    put(A,t,db,tag='pressure')
def song(t,db,pan,ratio=1):
    # Flexural waves disperse. The high frequencies reach the listener first.
    q=tone(.93)
    x=np.zeros(len(q))
    for j in (0,1,2,3,4):
        base=(215+j*86)*ratio
        phase=(base*q+ratio*(225+j*13)*(1-np.exp(-q*(8+j))))*2*np.pi
        x+=np.sin(phase+rng.uniform(-.2,.2))*np.exp(-(3.81+j*1.14)*q)/(1+j)
    put(x,t,db,pan,attack=.007,tag='lake ice')
    put(x,t+.193,db-10,-pan,rate=.97,lp=1200)
def noise(duration,low,high):
    return filt(rng.normal(size=(round(duration*F),2)),[low,high],'bandpass')
# Low turbulent wind stereo bed and a thermocline hum, both interrupted by the outage.
put('wind_open',-.5,-18,.16,.74,4800)
put('wind_mountain',-.35,-18,-.34,.83,3500)
put('wind_open',11,-22,.37,1.12,7200,attack=1.3)
put('thunder_roll',-.7,-22,.15,.61,580)
put('train_pass',-.84,-15,-.21,.86,690)
put('train_horn',.53,-23,.27,.54,417)
for i in range(5):put('rumble_quake',2*i-.3,-21,0,.81,115,attack=.28,rel=.29)
call(.05,3.8,-19,.72,.24);call(4.09,4.6,-14,.85,-.37)
put('floor_creak',2.45,-17,-.72,.49,1200)
song(2.6,-21,-.51,1.05);song(5.43,-19,.73,.71)
for i in range(6):put('ice_crack',i*1.33+.36,-23+i*.9,(-1)**i*.61,rng.uniform(.36,.79),2400)
# Clock tolls from the two shores
for t,pitch,pan in [(2.74,179,-.36),(5.83,134,.44),(7.56,116,.15),(11.32,114,-.34)]:
    q=tone(3.55)
    bell=sum(np.sin(q*pitch*2*np.pi*j)*np.exp(-q*(.91+j*.38)) for j in [1,1.006,2.38,3.76,4.97,6.11])
    put(bell,t,-19.5,pan,attack=.012,tag='bronze')
    put(bell,t+.41,-26,-pan,rate=.994,lp=636)
bus*=np.interp(T,[0,.38,5.4,7.88,8.35,8.81,9.21,9.74,12,15],[.93,1,.87,1.12,.47,.047,.027,.37,.67,.24])[:,None]
hit(.002,-7,57);put('boom_heavy',0,-14,0,.82,670)
contacts=np.flatnonzero(np.diff(np.floor(np.array([stride(t) for t in T])))>0)/F
for i,t in enumerate(contacts[contacts<8.48]):
    p=(-1)**i*.21;D=rng.uniform(-1.9,1.2)
    put('step_tile',t-.04,-11+D,p,rng.uniform(.69,.85),3100)
    put('step_powder',t-.06,-12+D,p,rng.uniform(.77,1.11))
    put('step_snow',t+.034,-17+D,p,rng.uniform(.79,1.14))
    put('cloth_rustle',t-.24,-21+D,-p,rng.uniform(.78,1.18),4100)
    hit(t,-17+D,89,.29)
for t in (1.51,3.96,6.34,8.55):
    put(noise(1.13,400,2400),t,-23,.13,attack=.24,rel=.7,tag='breath')
# Outage in strips, then one final click
for i in range(16):
    t=7.82+i*.091
    put('glass_break',t,-22+(i%3)*1.8,np.sin(i*1.46)*.84,1.19-i*.04,1700,length=.114,rel=.048)
put('whoosh_heavy',7.72,-12,.22,.46,900)
q=tone(1.45)
put(np.sin(2*np.pi*162*(1-np.exp(-q*1.7)))*np.sin(q*np.pi/1.45),7.65,-14)
hit(8.67,-12,56,.39)
put('cloth_rustle',8.62,-24,-.11,.8,3000)
put('ice_crack',8.94,-18,.03,1.24,length=.193)

# Follow the propagating fracture. Retard each source by the path through air.
pos=events['c'];rad=events['r'];release=events['release']
def relative(t,x,y):
    pt,angles=camera(t)
    angle=np.arctan2(x-pt[0],y-pt[1])-np.deg2rad(angles[0])
    D=np.hypot(x-pt[0],y-pt[1])
    return np.sin(angle),D
picked=[]
for i in np.argsort(release):
    t=release[i]
    if t>11:break
    x,y=pos[i]
    if y<9.2 or abs(x)>12 or rad[i]<.21:continue
    pan,d=relative(t,x,y)
    if any((x-X)**2+(y-Y)**2<1.38 for X,Y in picked):continue
    picked.append((x,y))
    t+=d/343
    db=-20+np.clip((12-d)*.91,-8,8)+rng.uniform(-4,1)
    put('ice_crack',t,db-4,pan,rng.uniform(.52,1.63),min(12500,21000/(1+.24*d)),length=.19,rel=.07,tag='fracture')
    if len(picked)%25==0:song(t,db-5,pan,rng.uniform(.49,1.28))
for i,(t,x,y,speed) in enumerate(events['hits']):
    pan,d=relative(t,x,y)
    if d>19 or i%3:continue
    db=-26+min(5,speed-4)-d*.37
    put('splash_big' if i%2 else 'splash_plunge',t+d/343,db,pan,rng.uniform(.56,1.53),7300,length=.52,rel=.31,tag='plate splash')
    if i%9==0:put('break_glass',t,db-2,pan,.67,5200,length=.19)
# The force arrives before the jet. Leave space for the first crack.
put('thunder_crack',9.39,-11,-.26,.84,4210)
put('boom_heavy',9.47,-9,.19,.68,460)
put('whoosh_heavy',9.18,-10,.18,.72,2600,reverse=True)
put('break_glass',9.71,-11,-.44,.55,6600)
put('ice_crack',9.84,-7,.42,.49)
put('boom_deep',10.02,-8,-.08,.72)
put('rumble_quake',10.53,-16,.18,.64,330)
for t,db,hz in [(9.47,-6,57),(9.83,-5,59),(10.1,-3,49),(11.23,-6,56),(12.47,-11,52),(13.32,-8,60),(14.16,-5,55),(14.84,-6,48)]:hit(t,db,hz)
# Water hiss follows airborne particle counts, with decorrelated channels.
times=np.arange(288,450)
amount=[]
for f in times:
    with np.load('work/r%04d.npz'%f) as r,np.load('work/b%04d.npz'%f) as b:
        amount.append(len(r['r'])+.75*len(b['r']))
amp=np.interp(T,times/30,np.sqrt(amount),left=0,right=0)
put(noise(15,370,11600)*amp[:,None],0,-14,tag='runoff')
put(noise(15,75,750)*amp[:,None],0,-11)
for j in range(13):
    put('water_plop',rng.uniform(10.27,13.43),-16,rng.uniform(-.95,.95),rng.uniform(.52,1.34),3200)
for j in range(20):
    put('water_drop',rng.uniform(11,14.61),-22,rng.uniform(-.9,.9),rng.uniform(.55,1.65),5600)
call(10.66,3.8,-7.2,1.26,-.1)
put('bear_growl',10.4,-12,-.22,.47,362,length=3.33,rel=.63)
put('bubble_rise',13.37,-16,-.21,.56,2540)
put('whoosh_heavy',13.61,-12,0,.91,4800,reverse=True)
put('wind_mountain',12.46,-18,-.21,.94,2800,attack=.53)
song(14.16,-13,-.09,.75)
call(13.71,2.1,-9,.82,.16)
# Discrete early reflections, diffuse tail and compressor with lookahead.
bus*=np.interp(T,[0,8.35,8.76,9.21,9.51,13.16,13.58,14.06,14.19,15],[1,1,.24,.135,1,1,.55,.44,1,.94])[:,None]
dry=bus.copy()
for i,delay in enumerate([.043,.089,.147,.245,.37,.617]):
    start=round(delay*F)
    bus[start:]+=filt(dry[:-start,::-1],3850/(1+i*.36))*(.145*.84**i)
for j in range(2):
    q=tone(2.42)
    ir=filt(rng.normal(size=len(q)),[136,3960],'bandpass')*np.exp(-3.37*q)*np.clip((q-.061)*12,0,1)
    bus[:,j]+=.165*signal.fftconvolve(dry[:,j],ir/np.linalg.norm(ir))[:len(T)]
bus=filt(bus,28,'highpass',3)
level=ndi.uniform_filter1d(np.mean(bus*bus,axis=1),int(.24*F))
bus*=np.power(.0038/(np.maximum(level,0)+.0038),.259)[:,None]
bus*=np.interp(T,[0,.55,2.1,3.8,5.1,7.37,8.52,8.86,9.34,9.73,10.48,11.1,12.58,13.43,14.01,14.21,15],[1.08,.94,.79,.69,.66,.85,1,.62,.65,1.31,1.28,1.15,.98,.79,.66,1.23,1])[:,None]
bus*=np.clip((15-T)/.036,0,1)[:,None]
meter=pyln.Meter(F)
for j in range(5):
    bus*=10**((-14.01-meter.integrated_loudness(bus))/20)
    peak=ndi.maximum_filter1d(np.max(abs(bus),axis=1),size=2000)
    gain=np.minimum(1,.812/np.maximum(peak,.00001))
    bus*=ndi.uniform_filter1d(gain,1270)[:,None]
sf.write('out/sfx.wav',bus,F,subtype='PCM_24')
Path('work/cues.json').write_text(json.dumps(sorted(cues),indent=1))
print('samples',len(bus),'events',len(cues),'loudness',meter.integrated_loudness(bus),'sample peak',20*np.log10(abs(bus).max()))
print('rms dB each second',np.round(10*np.log10(np.mean(bus.reshape(15,F,2)**2,axis=(1,2))),1))
