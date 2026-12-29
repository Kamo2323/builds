"""Cuts every spine out of the Breteuil photo, upright, without the strap. work/bret/R_NN.png and sheets with thousandths."""
import cv2,json,numpy as np
from pathlib import Path
im=cv2.imread('downloads/commons/11254081.jpg'); L=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); H,W=L.shape; S=cv2.GaussianBlur(L,(0,0),1.5)
G={int(k):v for k,v in json.load(open('work/bret_gaps.json')).items()}
ROW={1:(60,625,275,325),2:(815,1420,1030,1085),3:(1585,2305,1905,1955),4:(2495,3235,2825,2878),5:(3415,4185,3795,3840)}
ZONE={1:(.325,.435),2:(.345,.462),'1_11':(.35,.468),'1_13':(.375,.475),'1_04':(.335,.45),'2_27':(.35,.475),'2_28':(.35,.465),**{f'1_{i}':(.345,.49) for i in range(21,26)}}
WAY={3:[*range(92,122)],4:[*range(88,122)],5:[*range(92,122)]}
out=Path('work/bret'); out.mkdir(exist_ok=True); info={}
def warp(P,w,h): return cv2.warpPerspective(im,cv2.getPerspectiveTransform(np.float32(P),np.float32([(0,0),(w,0),(w,h),(0,h)])),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
for r,(a,b,s0,s1) in ROW.items():
    A,B=a-50,b+60; sheet=[]
    at=lambda q,y: q[0]+q[1]*((y-(a+b)/2)/(b-a))
    for n,(p,q) in enumerate(zip(G[r],G[r][1:])):
        if at(p,b)<2 or at(q,a)>W-4: continue
        w=int(q[0]-p[0]); c=warp([(at(p,A),A),(at(q,A),A),(at(q,B),B),(at(p,B),B)],w,B-A); g=cv2.GaussianBlur(cv2.cvtColor(c,cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),1.2); h=B-A
        # strap: the only bright thing in the two gaps at the sides
        side=np.maximum(g[:,:3].mean(1),0); z=slice(s0-A-26,s1-A+26); on=np.nonzero(side[z]>62)[0]; t0,t1=(on.min()+z.start,on.max()+z.start) if len(on)>10 else (s0-A,s1-A)
        side=g[:,-3:].mean(1); on=np.nonzero(side[z]>62)[0]
        if len(on)>10: t0,t1=min(t0,on.min()+z.start),max(t1,on.max()+z.start)
        t0-=5; t1+=5
        # left and right edge, above and below the strap
        def edge(y0,y1):
            v=np.median(g[y0:y1],0); m=np.percentile(v,75); k=np.nonzero(v>.36*m)[0]; return k.min(),k.max()+1
        (l0,r0),(l1,r1)=edge(110,t0-4),edge(t1+4,h-60)
        # head: where the black behind the books ends. foot: where the white board starts in the dark gaps at the sides
        v=np.median(g[:,int(w*.25):int(w*.75)],1); m=np.median(v[110:t0-10]); sky=np.median(v[:18]); y0=int(np.nonzero(v[14:140]>sky+.42*(m-sky))[0].min()+14)
        foot=[]
        for q_ in (g[:,:3].mean(1),g[:,-3:].mean(1)):
            z=q_[t1+60:]; k=np.nonzero((z>120)&(np.r_[z[6:],[255]*6]>135))[0]; foot.append(k.min()+t1+60 if len(k) else 10**6)
        y1=min(foot)-3; y1=min(y1,h-1)
        bot_=11 if r==3 else 5; t1+=bot_-5
        if r in (1,2):
            z0,z1=ZONE.get(f'{r}_{n:02d}',ZONE[r]); t0,t1=min(t0,int(y0+z0*(y1-y0))),max(t1,int(y0+z1*(y1-y0)))
        # fill the strap with the best matching piece further up or down the same spine
        f=c.astype(np.float32); n0,n1=t0-14,t1+14; best=None
        for d in (WAY[r] if r>2 else range(t1-t0,t1-t0+26)):
            if n0+d<2 or n1+d>h-2: continue
            e=((f[n0:t0,l0:r0]-f[n0+d:t0+d,l0:r0])**2).mean()+((f[t1:n1,l0:r0]-f[t1+d:n1+d,l0:r0])**2).mean()
            if best is None or e<best[0]: best=(e,d)
        d=best[1]; hh=t1-t0; ramp=np.linspace(0,1,hh)[:,None,None]; top=(cv2.blur(f[t0-8:t0],(9,1)).mean(0)-cv2.blur(f[t0+d-8:t0+d],(9,1)).mean(0))[None]; bot=(cv2.blur(f[t1:t1+8],(9,1)).mean(0)-cv2.blur(f[t1+d:t1+d+8],(9,1)).mean(0))[None]
        new=f.copy(); new[t0:t1]=f[t0+d:t1+d]+np.clip(top*(1-ramp)+bot*ramp,-40,40); new=np.clip(new,0,255)
        P=np.float32([(l0,y0),(r0,y0),(r1,y1),(l1,y1)]); ww=int(max(r0-l0,r1-l1)); hh=y1-y0
        o=cv2.warpPerspective(new,cv2.getPerspectiveTransform(P,np.float32([(0,0),(ww,0),(ww,hh),(0,hh)])),(ww,hh),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        name=f'{r}_{n:02d}'; cv2.imwrite(str(out/f'{name}.png'),np.clip(o,0,255).astype(np.uint8)); info[name]=dict(w=int(ww),h=int(hh),strap=[int((t0-y0)/hh*1000),int((t1-y0)/hh*1000)],dy=d)
        k=1000/hh; s=cv2.resize(np.clip(o,0,255).astype(np.uint8),(int(ww*k),1000),interpolation=cv2.INTER_CUBIC); c2=np.full((1022,s.shape[1]+26,3),245,np.uint8); c2[22:,26:]=s
        for y in range(0,1000,10): cv2.line(c2,(26-(12 if y%50==0 else 5),22+y),(26,22+y),(0,0,0),1); (cv2.putText(c2,str(y),(0,20+y),0,.3,(0,0,0),1) if y%50==0 else None)
        cv2.putText(c2,name,(26,12),0,.42,(0,0,200),1); sheet.append(c2)
    for j in range(0,len(sheet),11): cv2.imwrite(f'work/look/br{r}_{j//11}.jpg',cv2.hconcat(sheet[j:j+11]),[1,86])
    print(r,len(sheet),[ (k,v['w'],v['h'],v['dy']) for k,v in info.items() if k[0]==str(r)][:6])
json.dump(info,open('work/bret/info.json','w'))
