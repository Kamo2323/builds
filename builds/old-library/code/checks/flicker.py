"""Flicker in neighbouring frames: follows every spot with optical flow and measures how far a frame stands out from the mean of its two neighbours.
python -B checks/flicker.py FOLDER FIRST LAST [OUT.jpg]     prints per frame the share of the picture that jumps by more than 6 of 255, and saves a map of the worst places.
It also counts the end of motion blur: a frame where a head turn stops looks like a jump. Compare with the turn speed from layout.camera before calling it flicker.
The calm areas have no edges, so a jump there is noise."""
import sys
from pathlib import Path
import cv2, numpy as np
cv2.setNumThreads(3)
def main(d,a,b,out='work/flicker.jpg'):
    a,b=int(a),int(b); im={}
    def read(f):
        x=cv2.imread(str(next(Path(d).glob(f'{f:04d}*.png')))); return cv2.resize(x,(960,540),interpolation=cv2.INTER_AREA)
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); rim=np.zeros((540,960),bool); rim[60:-60,90:-90]=True; yy,xx=np.mgrid[0:540,0:960].astype(np.float32); heat=np.zeros((540,960),np.float32); rows=[]
    im={f:read(f) for f in range(a,b+1)}; g={f:cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for f,x in im.items()}
    for f in range(a+1,b):
        w=[]
        for n in (f-1,f+1):
            u=dis.calc(g[f],g[n],None); w.append(cv2.remap(g[n].astype(np.float32),xx+u[...,0],yy+u[...,1],cv2.INTER_LINEAR,borderValue=-999))
        good=rim&(np.abs(w[0]-w[1])<10)&(w[0]>0)&(w[1]>0)          # where both neighbours agree, a difference in the middle is flicker and not movement
        e=np.where(good,cv2.GaussianBlur(np.abs(g[f]-(w[0]+w[1])/2),(0,0),1.5),0); heat=np.maximum(heat,e); soft=cv2.GaussianBlur(g[f],(0,0),1.5); flat=good&(np.hypot(cv2.Sobel(soft,cv2.CV_32F,1,0),cv2.Sobel(soft,cv2.CV_32F,0,1))<12); rows.append((f,float((e>6).sum()/good.sum()*100),float((e>6)[flat].sum()/flat.sum()*100),float(e[flat].mean())))
    for f,s,c,m in rows: print(f'{f}: {s:5.2f} % jump, in calm areas {c:5.2f} %, mean there {m:.2f}')
    s=[r[1] for r in rows]; c=[r[2] for r in rows]; print(f'whole picture: median {np.median(s):.2f} %, worst {max(s):.2f} % at frame {rows[int(np.argmax(s))][0]} | calm areas (noise only): median {np.median(c):.2f} %, worst {max(c):.2f} % at frame {rows[int(np.argmax(c))][0]}')
    h=cv2.applyColorMap(np.clip(heat*12,0,255).astype(np.uint8),cv2.COLORMAP_INFERNO); mid=im[(a+b)//2]; cv2.imwrite(str(out),np.vstack([mid,h]))
if __name__=='__main__': main(*sys.argv[1:])
