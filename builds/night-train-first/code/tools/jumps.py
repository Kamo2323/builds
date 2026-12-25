# uv run --with numpy python tools/jumps.py film.mp4   flags frames that differ from both neighbours far more than usual (pops, flashes, cuts)
import sys,subprocess,numpy as np
w,h=320,180;b=subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-vf',f'scale={w}:{h}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
F=np.frombuffer(b,np.uint8).reshape(-1,h,w).astype(np.float32);d=np.abs(np.diff(F,axis=0)).mean((1,2));m=F.mean((1,2))
med=np.array([np.median(d[max(0,i-8):i+9]) for i in range(len(d))]);r=d/(med+.6)
print(len(F),'frames');print('jumps',[(round((i+1)/30,2),round(float(r[i]),1),round(float(d[i]),1)) for i in np.where(r>1.9)[0]])
print('mean brightness each second',[int(m[i:i+30].mean()) for i in range(0,len(m),30)])
