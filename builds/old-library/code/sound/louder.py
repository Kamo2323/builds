"""Makes the louder version of the finished sound from its layers, for phones.
    python -P -X utf8 -B sound/louder.py [LUFS]
The room and the birds get 10 dB, which is the difference between -26 and -16 LUFS, and are never turned down, so nothing pumps between the steps.
Steps, board, book and leaves are each made louder until their own loudness has risen by the same amount, so the balance stays.
Each goes through its own limiter, which holds back single peaks for about 12 milliseconds.
Writes sound/library_walk_sound_louder.wav (48 kHz, 24 bit, stereo) and work/sound/louder.json with what the limiter did."""
import sys,json,pathlib,subprocess,re,numpy as np
from scipy.ndimage import minimum_filter1d
from scipy.signal import resample_poly,fftconvolve
ROOT=pathlib.Path(__file__).resolve().parent.parent; STEMS=ROOT/'work'/'sound'/'stems'; OUT=ROOT/'sound'/'library_walk_sound_louder.wav'; SR=48000
WANT=float(sys.argv[1]) if len(sys.argv)>1 else -16.; TOP=-1.8      # a little below -1.5, because AAC moves the peaks by some tenths of a dB
db=lambda v: 10**(v/20); dB=lambda v: 20*np.log10(np.maximum(v,1e-9))
def read(p): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).T.astype(float)
def true(x): return np.abs(resample_poly(x,4,1,axis=1)).reshape(2,-1,4).max((0,2))      # the loudest point between the samples too, both ears together
def hann(x,n): k=np.hanning(2*n+1); return fftconvolve(np.pad(x,n,mode='edge'),k/k.sum(),'valid')
def smooth(g,ahead,back):
    """Goes down within `ahead` seconds before the peak and comes back evenly within about `back` seconds."""
    n=max(1,int(ahead*SR)); m=minimum_filter1d(g,2*n+1,mode='nearest'); a=float(np.exp(-1/(back*SR))); out=[]; v=0.
    for w in (1-m).tolist(): v=max(w,v*a); out.append(v)
    return 1-hann(np.array(out),n)
def limit(x,top,ahead=.002,back=.012): p=true(x); g=smooth(np.minimum(1,db(top)/np.maximum(p,1e-9)),ahead,back); return x*g,g
def even(x,mid=-7.5):
    """Brings whole steps half way towards the same level, heel, sole and echo together, at most 4 dB down and 1.5 dB up. His last soft steps stay soft."""
    p=true(x); n=int(.18*SR); e=dB(hann(-minimum_filter1d(-p,2*n+1),n)); return x*db(np.clip((mid-e)/2,-4,1.5))
def measure(p):
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(p),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[-1]; return [float(re.search(k+r':\s+(-?[\d.]+)',r)[1]) for k in ('I','LRA','Peak')]
def lift(x,want,M,top=TOP-.7):
    """Makes one layer louder until its own loudness has risen by `want` dB, with the limiter in it."""
    have=M.integrated_loudness(x.T); G=want
    for _ in range(8):
        y,g=limit(x*db(G),top); d=M.integrated_loudness(y.T)-have
        if abs(d-want)<.05: break
        G+=(want-d)*1.5
    return y,dict(gain=round(G,1),louder_by=round(float(d),1),peaks_down=round(float(-dB(g.min())),1),share_of_time=round(float((g<db(-1)).mean()*100),1))
def main():
    import pyloudnorm; M=pyloudnorm.Meter(SR); S={k:read(STEMS/(k+'.wav')) for k in ('room','birds','steps','creak','book','pages')}; S['steps']=even(S['steps']); D=WANT+26.
    for _ in range(4):
        out=(S['room']+S['birds'])*db(10.); info={}
        for k in ('steps','creak','book','pages'): y,info[k]=lift(S[k],D,M); out=out+y
        out,g=limit(out,TOP); info['together']=round(float(-dB(g.min())),1); have=M.integrated_loudness(out.T); print(f'layers up by {D:.2f} dB: {have:.2f} LUFS',info,flush=True)
        if abs(have-WANT)<.15: break
        D+=WANT-have
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_s24le',str(OUT)],input=out.T.astype(np.float32).tobytes(),check=True)
    I,R,P=measure(OUT); json.dump(dict(loudness=I,range=R,peak=P,limiter=info),open(ROOT/'work'/'sound'/'louder.json','w'),indent=1); print(OUT.name,f'{I} LUFS, range {R} LU, highest peak {P} dBTP')
if __name__=='__main__': main()
