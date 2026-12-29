"""Makes assets_books/titles.jpg: 96 leather title labels with worn gold lettering, drawn here. Seen only from 3 m or more."""
import os,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1); rng=np.random.default_rng(812); W,H=144,152; rows=[]
FONTS=Path(os.environ.get('FONTS','C:/Windows/Fonts'))
F=[str(FONTS/n) for n in ('timesbd.ttf','georgiab.ttf','GARABD.TTF') if (FONTS/n).exists()]
A='BIBLIA;OPERA;HISTORIA;EPISTOLAE;SERMONES;LEXICON;ANNALES;COMMENT.;TRACTATUS;POEMATA;MEMOIRES;VOYAGES;SERMONS;WORKS;LETTERS;STATUTES;HOMILIES;ESSAYS;DICTION.;CHRONICLE'.split(';'); B='SACRA;OMNIA;ROMANA;GRAECA;LATINA;ANGLIAE;IN PSALMOS;VETERUM;ECCLES.;MORALIA;DE LA FRANCE;OF ENGLAND;PRACTICAL;SELECTA;NATURALIS'.split(';'); C='TOM. I;TOM. II;TOM. III;VOL. 1;VOL. 2;VOL. IV;II;III;V;1702;1688;1741;1659;;;'.split(';')
P=[(86,24,18),(104,34,22),(70,20,16),(30,25,22),(24,22,20),(40,30,24),(32,40,28),(118,78,40),(96,60,32)]
for r in range(8):
    row=[]
    for c in range(12):
        im=Image.new('L',(W*3,H*3),0); d=ImageDraw.Draw(im); f=F[rng.integers(len(F))]; lines=[str(rng.choice(A)),str(rng.choice(B)),str(rng.choice(C))]; y=H*3*.17
        for q,k in zip(lines,(1.,.82,.7)):
            if not q: continue
            size=int(84*k); font=ImageFont.truetype(f,size)
            while font.getlength(q)>W*3*.86: size-=3; font=ImageFont.truetype(f,size)
            d.text((W*1.5+rng.uniform(-6,6),y+rng.uniform(-3,3)),q,fill=int(rng.uniform(190,255)),font=font,anchor='ma'); y+=size*1.25+8
        for yy in ((10,18) if rng.random()<.6 else (12,)):
            for a in (yy,H*3-yy): d.line((0,a,W*3,a),fill=230,width=5)
        g=cv2.resize(np.asarray(im),(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
        n=cv2.GaussianBlur(rng.standard_normal((H,W)).astype(np.float32),(0,0),2.2); n/=n.std(); m=cv2.GaussianBlur(rng.standard_normal((H,W)).astype(np.float32),(0,0),14); m/=m.std()
        g*=np.clip(1.05+.35*n+.3*m-rng.uniform(0,.6),0,1); base=np.array(P[rng.integers(len(P))],np.float32)*rng.uniform(.8,1.2); t=base*(1+.10*n+.14*m)[...,None]; X=np.abs(np.linspace(-1,1,W)); t*=(1-.25*X**4)[None,:,None]
        rub=np.clip(n*.8+m*.5-1.7,0,1)[...,None]*.6; t=t*(1-rub)+np.array((120,84,54))*rub; t=t*(1-g[...,None])+np.array((206,162,88))*g[...,None]; row.append(np.clip(t,0,255).astype(np.uint8)[...,::-1])
    rows.append(cv2.hconcat(row))
im=cv2.vconcat(rows); cv2.imwrite('assets_books/titles.jpg',im,[1,93]); cv2.imwrite('work/books/titles_small.jpg',cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
