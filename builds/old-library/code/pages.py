"""Real page edges for the page blocks. python -B pages.py [ID ...]   edges.json holds corners in thousandths and the height in mm.
Writes ID_c.jpg (flat colour) and ID_h.png (depth of the gaps) to assets_books/, 8 pixels per mm, leaves upright."""
import json,sys,cv2,numpy as np
import spines as S
def make(i,r):
    im=S.flatten(S.photo(i),r); H,W=im.shape[:2]; rgb=S.lin(im)+1e-4; l=np.log(rgb@S.LUM)
    # The broad light goes. The dark gaps between the clumps stay, because they are real shadow in real depth, but weaker.
    broad=S.blur(l,.9*S.PX) if False else cv2.GaussianBlur(l,(0,0),sigmaX=max(6,W*(.07 if r.get('mono') else .16)),sigmaY=H*.03 if r.get('mono') else H*.06); f=l-broad
    f=np.where(f<0,f*.72,f*.9); med=np.median(rgb.reshape(-1,3),0); tint=S.blur(rgb,1.2)/(S.blur(rgb@S.LUM,1.2)[...,None]); tint=tint*.6+.4*med/(med@S.LUM)
    tint=tint**(.12 if r.get('mono') else .5); tint/=np.median(tint.reshape(-1,3),0); c=np.clip(np.array(r['tone'][::-1])*np.exp(f)[...,None]*tint,.01,.8)
    gap=S.step(-(l-broad),.25,1.1); h=np.clip(.72+.16*np.tanh(1.5*(f-S.blur(f,3)))-.62*gap,0,1); h=cv2.GaussianBlur(h,(0,0),sigmaX=.7,sigmaY=9)
    cv2.imwrite(str(S.OUT/f'{i}_c.jpg'),(S.srgb(c)*255).round().astype(np.uint8),[1,95]); cv2.imwrite(str(S.OUT/f'{i}_h.png'),(h*255).astype(np.uint8))
    p=np.median(cv2.resize(h.astype(np.float32),(W,64),interpolation=cv2.INTER_AREA),0); np.savez(S.OUT/f'{i}_p.npz',width=W/S.PX,gaps=p); return im,S.srgb(c)*255,h*255
if __name__=='__main__':
    T=json.load(open(S.ROOT/'edges.json')); out=[]
    for i in sys.argv[1:] or T:
        a,b,h=make(i,T[i]); print(i,a.shape[1]/S.PX,'x',a.shape[0]/S.PX,'mm'); im=cv2.hconcat([a,b.astype(np.uint8),cv2.cvtColor(h.astype(np.uint8),cv2.COLOR_GRAY2BGR)]); out.append(cv2.resize(im,(int(im.shape[1]*900/im.shape[0]),900),interpolation=cv2.INTER_AREA))
    cv2.imwrite('work/look/edges.jpg',cv2.hconcat(out),[1,90])
