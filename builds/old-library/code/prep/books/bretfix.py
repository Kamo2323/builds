"""Takes the coats of arms off the Breteuil spines, finds the raised bands and saves the spines as br101, br412 and so on."""
import cv2,json,numpy as np
from pathlib import Path
R={p.stem:cv2.imread(str(p)) for p in Path('work/bret').glob('*.png')}
B={1:{0:(160,300,455,590,735),1:(160,295,455,590,740),2:(155,295,450,590,735),3:(155,295,455,590,740),4:(170,315,465,595,740),5:(150,295,440,580,730),6:(160,305,455,600,745),7:(160,305,455,600,735),9:(165,310,450,600,750),10:(155,300,450,600,745),
      11:(175,335,480,640,800),12:(190,325,470,610,765),13:(195,355,500,665,810),14:(170,310,465,615,755),19:(175,310,450,590,740),20:(165,300,430,580,740),26:(180,325,490,635,795),27:(185,325,445,605,765),28:(185,305,445,585,730)},
   2:{**{i:(185,325,470,625,780) for i in range(26)},0:(190,330,475,625,780),1:(195,330,480,630,780),2:(195,332,476,625,775),3:(187,335,477,627,775),4:(185,337,480,627,773),6:(185,325,468,625,775),26:(175,315,475,630,790),27:(165,330,490,660,810),28:(205,345,485,635,770),29:(170,330,460,595,750)},
   3:{0:(185,320,460,600,740),1:(195,330,475,605,745),2:(195,335,478,620,770),3:(180,315,460,605,745),4:(185,322,458,600,742),5:(185,320,452,600,740),6:(190,318,455,598,735),8:(165,305,445,592,745)},
   4:{i:(195,332,475,608,757) for i in range(22)},5:{i:(190,330,470,605,752) for i in range(22)}}
FLAT={'1_08':(785,985,640,785,'1_08'),'1_15':(780,985,620,780,'1_15'),'1_16':(780,985,615,775,'1_16'),'1_17':(815,985,640,812,'1_17'),'1_18':(815,985,625,808,'1_18'),**{f'1_{i}':(835,990,845,990,'1_23') for i in (21,22,24,25)},
      **{f'3_{i}':(830,990,710,842,f'3_{i}') for i in (15,17,18,20)},'3_16':(826,990,692,832,'3_16'),'3_19':(832,992,712,842,'3_19'),'3_21':(662,825,522,652,'3_21'),'3_22':(818,985,678,812,'3_22')}
ARMS={'1_00','1_07','1_09','1_10','1_14','1_19','1_20','1_26','1_27','1_28',*(f'2_{i:02d}' for i in range(26)),*(f'3_{i:02d}' for i in range(1,7)),*(f'4_{i:02d}' for i in range(22)),*(f'5_{i:02d}' for i in range(22))}
SET={**{f'2_{i:02d}':[f'2_{j:02d}' for j in range(0,5)] for i in range(0,5)},**{f'2_{i:02d}':[f'2_{j:02d}' for j in range(5,26)] for i in range(5,26)},**{f'{r}_{i:02d}':[f'{r}_{j:02d}' for j in range(22)] for r in (4,5) for i in range(22)}}
DROP={'1_07','1_16','1_21','1_03'}
def bands(k,im):
    r,n=int(k[0]),int(k[2:]); h,w=im.shape[:2]
    if n not in B[r]: return []
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); c=g[:,int(w*.12):int(w*.80)]; fine=np.abs(c-cv2.GaussianBlur(c,(0,0),2.2,sigmaY=.1)).mean(1)/c.mean(1); along=cv2.GaussianBlur(c,(0,0),1); lum=np.log(np.median(along,1)+4)
    q=lambda a,x0,x1: a[max(0,int(x0*h/1000)):max(1,int(x1*h/1000))].mean(); out=[]
    score=lambda y:(q(lum,y-7,y+2)-q(lum,y+5,y+14))*.8+4.*(q(fine,y-6,y+3)-.5*q(fine,y-20,y-10)-.5*q(fine,y+8,y+18))*(r>1)
    E=np.array(B[r][n],float); wide=r in (2,4,5) and not (r==2 and (n>25 or n<5 or n==6))
    # the five cords keep their spacing, so the whole row of them is moved and stretched first
    best=max(((a,b) for a in range(-26 if wide else -9,27 if wide else 10,2) for b in np.arange(.95,1.051,.01)),key=lambda c:sum(score((e-470)*c[1]+470+c[0]) for e in E)-abs(c[0])*.004)
    for e in E:
        e=(e-470)*best[1]+470+best[0]; out.append(int(max(np.arange(e-7,e+8,1.),key=lambda y:score(y)-abs(y-e)*.012)))
    return out
def leather(p):
    g=p.reshape(-1,3).astype(np.float32); l=g.mean(1); return np.median(g[l<=np.percentile(l,60)],0)
def across(p):
    """How the light falls across the round back."""
    g=np.median(p.astype(np.float32)@np.float32((.114,.587,.299)),0); return cv2.GaussianBlur(np.maximum(g,3)[None],(0,0),len(g)*.06,borderType=cv2.BORDER_REPLICATE)[0]
def swap(im,y0,y1,src,s0,s1,flip):
    h,w=im.shape[:2]; a,b=int(y0*h/1000),int(y1*h/1000); H=src.shape[0]; p=src[int(s0*H/1000):int(s1*H/1000)]
    if flip: p=p[:,::-1]
    p=cv2.resize(p,(w,b-a),interpolation=cv2.INTER_CUBIC).astype(np.float32); m=int(.03*h); near=np.concatenate((im[a-m:a-2],im[b+1:b+max(4,m//2)] if b+4<h else im[a-m:a-2])); c=leather(near)/leather(p); c=c.mean()*(c/c.mean())**.35; p*=np.clip(c,.55,1.2)**.8
    u,v=across(im[max(0,a-int(.25*h)):a]),across(p); f=(u/np.median(u))/(v/np.median(v)); p*=np.clip(f,.35,1.6)[None,:,None]
    k=np.minimum(1,np.minimum(np.arange(b-a)+1,np.arange(b-a)[::-1]+1)/max(3,.010*h))[:,None,None]; o=im.astype(np.float32); o[a:b]=o[a:b]*(1-k)+p*k; return np.clip(o,0,255).astype(np.uint8)
N={}; sheets={r:[] for r in range(1,6)}
ROWMM={1:166,2:168,3:201,4:203,5:203}; RUN={}
for a,(s,ks) in enumerate({'lettres':['1_01','1_02','1_04','1_05','1_06'],'jesus':['1_09','1_10'],'nature':['1_17','1_18'],'nord':['1_19','1_20','1_27','1_28'],'essais':['1_22','1_23','1_24','1_25'],'histnat':SET['2_00'],'buffon':[f'2_{j:02d}' for j in range(5,19)],'mineraux':[f'2_{j}' for j in range(19,26)],'cook':['3_00','3_01'],'banks':['3_04','3_05','3_06'],
      'siecles':['3_10','3_11','3_12'],'nuits':['3_13','3_14'],'romain':[f'3_{j}' for j in range(15,23)],'universelle1':['3_02','3_03',*SET['4_00']],'universelle2':SET['5_00']}.items()):
    for j,k in enumerate(ks): RUN[k]=(s,j+1)
for k in sorted(R):
    if k in DROP: continue
    im=R[k]; bd=bands(k,im); r=int(k[0]); n=int(k[2:])
    if k in ARMS:
        o=SET.get(k,[k]); j=o.index(k); other=o[(j+max(1,len(o)//2))%len(o)]; s=bands(other,R[other])
        im=swap(im,bd[4]+15,986,R[other],14,s[0]-14,False)
    if k in FLAT: a,b,c,d,o=FLAT[k]; im=swap(im,a,b,R[o],c,d,False)
    i='br'+k.replace('_',''); cv2.imwrite(f'work/spines/{i}.png',im)
    v=dict(of='11254081',cut=1,kind='calf',q=[[0,0],[1000,0],[1000,1000],[0,1000]],mm=ROWMM[r],bands=[[y-11,y+11] for y in bd],veil=0,pull=.22,chroma=.94,mark=9.,tone=[.215,.122,.058] if r!=1 else [.17,.098,.055],light=[0,.92,1.0,1.25,1.05,.9][r],torn=0,pale=[.05,.14])
    if k in RUN: v['set'],v['run']=RUN[k]
    N[i]=v; h,w=im.shape[:2]; z=1000/h; s=cv2.resize(im,(int(w*z),1000),interpolation=cv2.INTER_CUBIC)
    for y in bd: cv2.line(s,(0,y),(14,y),(0,255,0),2); cv2.line(s,(s.shape[1]-14,y),(s.shape[1],y),(0,255,0),2)
    s=cv2.copyMakeBorder(s,20,0,3,3,cv2.BORDER_CONSTANT,value=(245,245,245)); cv2.putText(s,k,(3,13),0,.42,(0,0,200),1); sheets[r].append(s)
for r,s in sheets.items():
    for j in range(0,len(s),15): cv2.imwrite(f'work/look/bf{r}_{j//15}.jpg',cv2.hconcat(s[j:j+15]),[1,86])
print(len(N),'spines cut. spines.json already holds their final numbers, so it stays as it is')
