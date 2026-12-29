"""Step 5. Bare carved oak from the photographed Spanish friezes (Met 451373, CC0): three bands of leaves and beasts, each 1 high and 11.3 long.
Gold leaf becomes oak, the blue ground becomes a dark hollow. Also puts all finished pictures into assets_ceiling/."""
import cv2,numpy as np,shutil,sys
from pathlib import Path
from cells import srgb,lin
from noise import field_noise,step,LUM
cv2.setNumThreads(1); BH,BW=300,3390; OUT=Path('../../assets_ceiling'); k=4000/1500
BAND={152:((2,163),(1396,154),(1396,268),(2,281)),162:((96,243),(1498,232),(1498,372),(96,384)),166:((48,168),(1498,164),(1498,288),(48,292))}
def run():
    rng=np.random.default_rng(8); C=[];R=[]
    oak=lin(cv2.imread('bake/oak1.png')[:,:,::-1])
    for b,(n,q) in enumerate(BAND.items()):
        a=lin(cv2.imread(f'../../downloads/ceiling/met_451373_{n}.jpg')[:,:,::-1]); a=cv2.warpPerspective(a,cv2.getPerspectiveTransform(np.float32(q)*k,np.float32([(0,0),(BW,0),(BW,BH),(0,BH)])),(BW,BH),flags=cv2.INTER_LINEAR)
        l=a@LUM; warm=np.log(a[...,0]+.01)-np.log(a[...,2]+.01); m=cv2.GaussianBlur(step(warm,.45,1.15),(0,0),1.6); m=step(m,.25,.75)
        mean=cv2.GaussianBlur(l*m,(0,0),45)/(cv2.GaussianBlur(m,(0,0),45)+.02); rel=np.clip(l/np.maximum(mean,.02),.2,2.4)**.62
        w=oak[10+b*150:10+b*150+BH//2,:BW]; w=cv2.resize(w,(BW,BH)); w=w/w.mean((0,1))*np.float32((.176,.114,.070)); w=w.mean((0,1))+(w-w.mean((0,1)))*.7
        near=cv2.GaussianBlur(m,(0,0),7); c=w*(m*rel*1.12+(1-m)*(.50-.26*near))[...,None]
        c*=np.exp(.13*field_noise(rng,(BH,BW),140,4))[...,None]; h=np.clip(cv2.GaussianBlur(m,(0,0),2.4)*(.62+.30*cv2.GaussianBlur(rel,(0,0),1.6)),0,1); C.append(np.clip(c,.004,.6)); R.append(h)
    return np.vstack(C),np.vstack(R)
if __name__=='__main__':
    OUT.mkdir(exist_ok=True); q=[1,92]
    if 'skins' not in sys.argv:
        c,r=run(); print('carved',c.shape,c.mean((0,1)).round(3)); cv2.imwrite(str(OUT/'carved.jpg'),(srgb(c)*255+.5).astype(np.uint8)[:,:,::-1],q); cv2.imwrite(str(OUT/'carved_h.jpg'),(r*255).astype(np.uint8),q); np.save(OUT/'carved.npy',(cv2.resize(r,(BW//2,450),interpolation=cv2.INTER_AREA)*255).astype(np.uint8))
        np.save(OUT/'frieze.npy',cv2.imread('bake/frieze_h.jpg',0)); cv2.imwrite('carved_small.jpg',(srgb(c)*255).astype(np.uint8)[:,900:2300,::-1],[1,88])
        for n in ('frieze','frieze_h'): shutil.copy2(f'bake/{n}.jpg',OUT/f'{n}.jpg')
        for i in range(9): shutil.copy2(f'bake/bay{i}_{280 if 1<i<7 else 400}.jpg',OUT/f'bay{i}.jpg')
    for i in range(5):
        cv2.imwrite(str(OUT/f'oak{i}.jpg'),cv2.imread(f'bake/oak{i}.png'),q); cv2.imwrite(str(OUT/f'oak{i}_h.jpg'),cv2.imread(f'bake/oak{i}_h.png',0),q)
    print(round(sum(p.stat().st_size for p in OUT.iterdir())/1e6,1),'MB')
