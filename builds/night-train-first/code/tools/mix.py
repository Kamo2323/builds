"""uv run --with numpy --with scipy --with soundfile python tools/mix.py take.wav out.wav [music offset seconds] [sfx gain dB] [music gain dB]
Rides the Lyria take against the sound effects and limits the result."""
import sys,pathlib,numpy as np,soundfile as sf
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from scipy.signal import butter,sosfilt,resample_poly,fftconvolve
root=pathlib.Path(__file__).resolve().parent.parent;SR=48000;N=int(57.5*SR);T=np.arange(N)/SR
take,out=sys.argv[1:3];off=float(sys.argv[3]) if len(sys.argv)>3 else 0.;gs=float(sys.argv[4]) if len(sys.argv)>4 else 0.;gm=float(sys.argv[5]) if len(sys.argv)>5 else 0.
db=lambda x:10**(np.asarray(x)/20)
def load(p):
    x,r=sf.read(p,always_2d=True);assert r==SR;return x[:,:2]
def fit(x,o=0.):
    i=int(round(o*SR));x=x[i:] if i>=0 else np.concatenate([np.zeros((-i,2)),x]);return np.concatenate([x,np.zeros((max(0,N-len(x)),2))])[:N]
ride=lambda K:db(np.interp(T,[k[0] for k in K],[k[1] for k in K]))[:,None]
m=fit(load(take),off);s=fit(load(root/'audio/sfx.wav'))
# keys in seconds and decibels
MU=[(0,-1),(6.8,-.5),(7.6,2),(14.2,2),(15.2,2),(21.8,1.5),(23,0),(29,0),(30.2,1),(36.8,.5),(44.2,-1),(44.9,-5),(44.99,1),(52,-.5),(53.4,5),(57.5,6)]
SX=[(0,-1.5),(3.4,-3),(7.4,-1.5),(7.8,0),(14,-1),(21,-2),(23.5,0),(30,-1),(37.5,0),(44.5,0),(45.0,1),(46.5,0),(57.5,0)]
# a hall tail under the moment the orchestra stops at 52.5 s, so the music box enters out of the echo
rng=np.random.default_rng(4);n=int(3.6*SR);u=np.arange(n)/SR;h=sosfilt(butter(1,[160,4200],'band',fs=SR,output='sos'),rng.standard_normal((n,2)),axis=0)*np.exp(-u*2.1)[:,None];h/=np.sqrt((h**2).sum(0))
w=(np.clip((T-50.4)/.8,0,1)*np.clip((52.75-T)/.15,0,1))[:,None];m=m+np.stack([fftconvolve(m[:,i]*w[:,0],h[:,i])[:N] for i in(0,1)],-1)*.30
x=m*ride(MU)*db(gm)+s*ride(SX)*db(gs)
x=sosfilt(butter(2,28,'high',fs=SR,output='sos'),x,axis=0)*db(-1.2)
# look-ahead limiter on the four times oversampled peak
pk=np.abs(resample_poly(x,4,1,axis=0)).max(1).reshape(-1,4).max(1);g=np.minimum(1,db(-1.3)/np.maximum(pk,1e-9));w=int(.006*SR);g=uniform_filter1d(minimum_filter1d(g,2*w+1),w);x*=g[:,None]
x*=np.clip((57.5-T)/.08,0,1)[:,None];sf.write(root/out,x,SR,subtype='PCM_24');print('limiter takes at most',round(float(20*np.log10(g.min())),1),'dB, active',round(float((g<.99).mean()*100)),'%')
