# uv run --with numpy --with scipy --with librosa --with matplotlib python tools/hear.py a.wav ... : pictures and numbers for a take
import sys,numpy as np,librosa,pathlib,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
fs=sys.argv[1:];fig,ax=plt.subplots(len(fs)*2,1,figsize=(19,5.2*len(fs)),squeeze=False)
for k,f in enumerate(fs):
    y,sr=librosa.load(f,sr=None,mono=False);m=y.mean(0);d=len(m)/sr
    S=librosa.amplitude_to_db(librosa.feature.melspectrogram(y=m,sr=sr,n_mels=160,fmax=16000,hop_length=1024)**.5,ref=np.max)
    a=ax[2*k][0];a.imshow(S,origin='lower',aspect='auto',extent=[0,d,0,160],vmin=-75,vmax=0,cmap='magma');a.set_title(pathlib.Path(f).name,loc='left')
    for g in[7.5,15,22.5,30,37.5,45,52.5]:a.axvline(g,c='c',lw=.8)
    h=int(sr*.05);r=np.array([np.sqrt((m[i:i+h]**2).mean()) for i in range(0,len(m)-h,h)]);b=ax[2*k+1][0];b.plot(np.arange(len(r))*.05,20*np.log10(r+1e-5),lw=1);b.set_xlim(0,d);b.set_ylim(-60,0);b.grid(alpha=.3);b.set_xticks(np.arange(0,d,2.5))
    o=librosa.onset.onset_strength(y=m,sr=sr,hop_length=256);t=librosa.times_like(o,sr=sr,hop_length=256)
    # how well a 96 BPM pulse fits, and at which offset
    P=.625;best=max((sum(np.interp(np.arange(p,d,P),t,o)),p) for p in np.arange(0,P,.01));tempo=librosa.feature.tempo(onset_envelope=o,sr=sr,hop_length=256)[0]
    pk=[(round(t[i],2),round(float(o[i]),1)) for i in np.argsort(-o)[:14]]
    print(f'{pathlib.Path(f).name} {d:.2f}s sr{sr} peak {abs(y).max():.2f} tempo~{tempo:.1f} pulse offset {best[1]:.2f} (mean on grid {best[0]/(d/P):.2f} vs all {o.mean():.2f}) flat {librosa.feature.spectral_flatness(y=m).mean():.4f}')
    print('  strongest onsets',sorted(pk));print('  level per section dB',[round(float(20*np.log10(np.sqrt((m[int(a*sr):int(b*sr)]**2).mean())+1e-6)),1) for a,b in zip([0,7.5,15,22.5,30,37.5,45,52.5],[7.5,15,22.5,30,37.5,45,52.5,d]) if a<d])
fig.tight_layout();fig.savefig('audio/look/takes.png',dpi=75)
