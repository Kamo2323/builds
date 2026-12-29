"""Finds every spine on the five shelves of the Breteuil photo. Writes work/bret.json (row, corners in photo pixels) and draws them for a check."""
import cv2,json,numpy as np
im=cv2.imread('downloads/commons/11254081.jpg'); L=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); H,W=L.shape
ROW={1:(60,625,275,325),2:(815,1420,1030,1085),3:(1585,2305,1905,1955),4:(2495,3235,2825,2878),5:(3415,4185,3795,3840)}   # head, foot, strap from and to
S=cv2.GaussianBlur(L,(0,0),1.6); out={}
for r,(a,b,s0,s1) in ROW.items():
    ys=np.r_[np.arange(a+70,s0-6,6),np.arange(s1+6,b-22,6)]; mid=(a+b)/2; reach=np.arange(-34,35,2)
    xs=np.arange(-6,W+6,2); best=np.full(len(xs),1e9); lean=np.zeros(len(xs))
    for d in reach:
        X=xs[:,None]+d*((ys-mid)/(b-a))[None]; v=cv2.remap(S,X.astype(np.float32),np.broadcast_to(ys[None],X.shape).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        c=v.mean(1)+.6*np.percentile(v,85,axis=1); m=c<best; best[m]=c[m]; lean[m]=d
    # a gap is a local minimum, clearly darker than the leather on both sides
    g=[]
    for i in range(len(xs)):
        w=best[max(0,i-14):i+15]
        if best[i]==w.min() and best[i]<.62*np.percentile(best[max(0,i-40):i+41],70): g.append(i)
    gaps=[(float(xs[i]),float(lean[i]),float(best[i])) for i in g]; keep=[]
    for q in gaps:
        if keep and q[0]-keep[-1][0]<40: keep[-1]=min(keep[-1],q,key=lambda t:t[2])
        else: keep.append(q)
    print(r,len(keep),[int(q[0]) for q in keep]); out[r]=keep
json.dump(out,open('work/bret_gaps.json','w'))
v=im.copy()
for r,(a,b,_,_) in ROW.items():
    for x,d,_ in out[r]: cv2.line(v,(int(x-d/2),a),(int(x+d/2),b),(0,255,0),3)
cv2.imwrite('work/look/gaps.jpg',cv2.resize(v,(1400,int(1400*H/W)),interpolation=cv2.INTER_AREA),[1,85])
