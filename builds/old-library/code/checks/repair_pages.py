"""Repairs nine frames of the film, in the graded pictures. python -B checks/repair_pages.py [try]
A leaf that lands sinks about a hair into the page below, so for a few frames ink of the wrong page shows (657 to 661) or its own ink is missing (668 to 671).
Only ink is moved. Paper, light and shadow stay those of the frame itself. The source is a later frame of the same page, moved into place with the camera.
The first versions go to before_pages/. With 'try' it writes to work/repair/ and leaves the film alone."""
import sys,os,shutil,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent; D=ROOT/'work'/'film'; P=D/'png'; OLD=D/'before_pages'; TRY=ROOT/'work'/'repair'
def load(f): p=OLD/f'{f:04d}.png'; return cv2.imread(str(p if p.exists() else P/f'{f:04d}.png')).astype(np.float32)
def paper(x,k=17):
    """The page without its ink: thin dark strokes closed, then smoothed."""
    c=cv2.morphologyEx(x,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))); return cv2.GaussianBlur(c,(0,0),7)
def match(a,b,right):
    """Where the points of frame b lie in frame a, from the print they share."""
    s=cv2.SIFT_create(4000,contrastThreshold=.01); g=lambda x: cv2.cvtColor(np.clip(x,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY); m=np.zeros(a.shape[:2],np.uint8); m[right[1]:right[3],right[0]:right[2]]=255
    ka,da=s.detectAndCompute(g(a),m); kb,db=s.detectAndCompute(g(b),m); q=[u for u,v in cv2.BFMatcher().knnMatch(db,da,k=2) if u.distance<.7*v.distance]
    H,ok=cv2.estimateAffine2D(np.float32([kb[u.queryIdx].pt for u in q]),np.float32([ka[u.trainIdx].pt for u in q]),ransacReprojThreshold=1.); r=np.float32([ka[u.trainIdx].pt for u in q])-cv2.transform(np.float32([[kb[u.queryIdx].pt for u in q]]),H)[0]; ok=ok.ravel()>0
    return H,int(ok.sum()),float(np.hypot(*r[ok].T).mean())
def soft(m,s): return cv2.GaussianBlur(m.astype(np.float32),(0,0),s)[...,None]
def one(f):
    x=load(f); out=x.copy(); h,w=x.shape[:2]
    if f<664:         # ink of the page below comes through a page that is blank here: take the ink away, keep the paper
        base=paper(x,21); g=cv2.GaussianBlur((base-x).max(2)/np.maximum(base.max(2),1),(0,0),.8); ink=(g>.06)&BOX(h,w); ink=cv2.morphologyEx(ink.astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2))); a=soft(cv2.dilate(ink,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))),1.5)
        blank=np.zeros((h,w),bool); blank[640:800,560:800]=True; level=np.median((x/np.maximum(base,1))[blank]); r=x/np.maximum(cv2.GaussianBlur(x,(0,0),3),1); tile=r[640:800,560:800]; grain=np.pad(tile,((0,h-160),(0,w-240),(0,0)),mode='reflect')
        out=x*(1-a)+base*level*grain*a; info=f'ink on {100*ink.mean():.2f} % of the picture, paper {level:.3f}'
    else:             # its own ink is missing on the right part of the page: bring it from 673
        src=load(673); H,n,e=match(x,src,(470,230,900,870)); s=cv2.warpAffine(src,H,(w,h),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
        qs=s/np.maximum(paper(s),1); a0=SEAM(f,h,w); blank2=(np.abs(qs-np.median(qs))<.02).all(2)&(a0[...,0]>.5); lv=np.median((x/np.maximum(paper(x),1))[blank2])/np.median(qs[blank2])
        out=x*(1-a0)+paper(x)*qs*lv*a0; info=f'{n} shared points, {e:.2f} px apart'
    return np.clip(out,0,255),info
def BOX(h,w): m=np.zeros((h,w),bool); m[255:622,500:852]=True; return m
SEAMS={668:712,669:612,670:612,671:698}      # x just before the page's own ink starts to fade
def SEAM(f,h,w):
    m=np.zeros((h,w),np.float32); m[225:868,SEAMS[f]:866]=1; return cv2.GaussianBlur(m,(0,0),6)[...,None]
def main():
    test='try' in sys.argv; (TRY if test else OLD).mkdir(exist_ok=True)
    for f in (*range(657,662),*range(668,672)):
        y,info=one(f); name=f'{f:04d}.png'
        if not test and not (OLD/name).exists(): shutil.move(P/name,OLD/name)
        cv2.imwrite(str((TRY if test else P)/name),np.round(y).astype(np.uint8)); print(f,info)
if __name__=='__main__': main()
