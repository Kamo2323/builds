"""Mean brightness of every cover photo, for folio.py. Run it after spines.py make. Writes assets_books/boards.json."""
import json,cv2,numpy as np,sys; sys.path.insert(0,'.'); import folio
cv2.setNumThreads(1); d=json.load(open('spines.json',encoding='utf-8')); out={}
for k in d:
    f=folio.A/f'{k}_bc.jpg'
    if f.exists():
        c=((cv2.imread(str(f),cv2.IMREAD_REDUCED_COLOR_4)[...,::-1]/255.)**2.2).reshape(-1,3).mean(0); out[k]=round(float(c@np.array((.2126,.7152,.0722))),4)
(folio.A/'boards.json').write_text(json.dumps(out)); v=sorted(out.values()); print('board brightness, linear: min',v[0],'median',v[len(v)//2],'lifted',sum(q<.07 for q in v),'of',len(v))
