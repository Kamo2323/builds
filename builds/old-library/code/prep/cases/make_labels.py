"""python -B prep/cases/make_labels.py   One sheet: 16 painted case letters (gilt on black, own strokes) and 24 small paper shelf labels.
Every letter is drawn here from lines and curves. No font file is used."""
import cv2,numpy as np
cv2.setNumThreads(1); rng=np.random.default_rng(41); SW,SH=256,336; S=np.zeros((1376,2048,3),np.float32)
def cloud(w,h,s): return cv2.resize(rng.standard_normal((int(h/s)+3,int(w/s)+3)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
# Letters in a box 0..1 wide, 0..1.3 high, y down. T thick stroke, t thin stroke, C arc (cx,cy,rx,ry,from,to), thick at its sides.
L={'A':[('t',.5,0,.06,1.3),('T',.5,0,.94,1.3),('t',.24,.86,.76,.86)],'B':[('T',.2,0,.2,1.3),('C',.2,.32,.52,.32,-90,90),('C',.2,.97,.62,.33,-90,90)],'C':[('C',.58,.65,.50,.65,48,312)],'D':[('T',.18,0,.18,1.3),('C',.18,.65,.74,.65,-90,90)],
 'E':[('T',.2,0,.2,1.3),('t',.2,.02,.86,.02),('t',.2,.62,.68,.62),('t',.2,1.28,.9,1.28)],'F':[('T',.2,0,.2,1.3),('t',.2,.02,.86,.02),('t',.2,.62,.68,.62)],'G':[('C',.58,.65,.50,.65,50,325),('T',.88,.72,.88,1.12),('t',.62,.72,.98,.72)],'H':[('T',.14,0,.14,1.3),('T',.86,0,.86,1.3),('t',.14,.62,.86,.62)],
 'I':[('T',.5,0,.5,1.3)],'K':[('T',.18,0,.18,1.3),('t',.86,0,.2,.72),('T',.42,.5,.92,1.3)],'L':[('T',.22,0,.22,1.3),('t',.22,1.28,.88,1.28)],'M':[('t',.08,0,.08,1.3),('T',.08,0,.5,1.1),('t',.5,1.1,.92,0),('T',.92,0,.92,1.3)],'N':[('t',.12,0,.12,1.3),('T',.12,0,.88,1.3),('t',.88,0,.88,1.3)],
 'O':[('C',.5,.65,.46,.65,0,360)],'P':[('T',.2,0,.2,1.3),('C',.2,.36,.62,.36,-90,90)],'Q':[('C',.5,.62,.46,.62,0,360),('T',.52,.9,.98,1.42)],
 '1':[('t',.3,.25,.52,.02),('T',.52,0,.52,1.3)],'2':[('C',.48,.36,.34,.36,180,400),('t',.74,.6,.14,1.26),('T',.14,1.26,.88,1.26)],'3':[('C',.42,.32,.36,.32,-150,90),('C',.42,.96,.42,.34,-90,150)],'4':[('t',.62,0,.08,.9),('t',.08,.9,.95,.9),('T',.66,0,.66,1.3)],'5':[('t',.26,.02,.82,.02),('t',.26,.02,.2,.56),('C',.4,.9,.42,.38,-110,140)],'6':[('C',.5,.88,.38,.42,0,360),('C',.86,.88,.74,.86,180,262)]}
def glyph(c,w,h,x0,y0,size,thick,shake=0.):
    m=np.zeros((h,w),np.float32)
    def dot(x,y,r): cv2.circle(m,(int((x0+x*size)*16),int((y0+y*size)*16)),int(max(r,.6)*16),1.,-1,cv2.LINE_AA,4)
    for k in L[c]:
        t=np.linspace(0,1,110)
        if k[0]=='C':
            a=np.radians(k[5]+(k[6]-k[5])*t); x,y=k[1]+k[3]*np.cos(a),k[2]+k[4]*np.sin(a); r=thick*(.22+.78*np.abs(np.cos(a))**1.3)
        else:
            x,y=k[1]+(k[3]-k[1])*t,k[2]+(k[4]-k[2])*t; r=np.full(110,thick*(1. if k[0]=='T' else .30))
            if not shake:           # small serifs
                for e in (0,-1):
                    if abs(k[4]-k[2])>.9 and y[e] in (0.,1.3): 
                        for u in np.linspace(-1.9,1.9,24): dot(x[e]+u*thick/size,y[e],thick*.24)
        if shake: x=x+shake*np.sin(t*5+rng.uniform(0,6)); y=y+shake*np.sin(t*4+rng.uniform(0,6))
        for a,b,q in zip(x,y,r): dot(a,b,q)
    return m
def edges(w,h):
    y,x=np.mgrid[0:h,0:w].astype(np.float32); return np.minimum(np.minimum(x,w-1-x),np.minimum(y,h-1-y))
for i,c in enumerate('ABCDEFGHIKLMNOPQ'):
    w,h=SW,SH; e=edges(w,h); n=cloud(w,h,26); f=cloud(w,h,4)
    im=np.float32([.030,.034,.040])*(1+.25*n+.10*f)[...,None]
    line=np.clip(1.6-np.abs(e-22)/1.7,0,1); letter=glyph(c,w,h,w/2-62,h/2-82,124,13.5)
    worn=np.clip(1.15-.9*np.clip(cloud(w,h,11)+.5*f-.75,0,1.3),0,1); gold=np.float32([.13,.36,.56])*(1+.18*n+.12*f)[...,None]
    im+= (gold-im)*(np.maximum(letter,line*.8)*worn)[...,None]
    bare=np.clip(1.25-e/7+.5*f,0,1)*.8; im+=(np.float32([.10,.17,.26])-im)*bare[...,None]
    y,x=divmod(i,8); S[y*h:(y+1)*h,x*w:(x+1)*w]=im
W2,H2=256,117
for i in range(48):
    w,h=W2,H2; e=edges(w,h); f=cloud(w,h,5); im=np.float32([.52,.68,.78])*(rng.uniform(.80,1.05)+.06*cloud(w,h,40)+.035*f)[...,None]
    im*=(1-.38*np.exp(-e/9))[...,None]; x0=24
    ink=np.zeros((h,w),np.float32); text='ABCDEFGH'[i%8]+str(1+i//8%3)+str(1+i//24)
    for k,c in enumerate(text): ink=np.maximum(ink,glyph(c,w,h,x0+k*66+rng.normal(0,2)+(14 if k else 0),24+rng.normal(0,2),50,4.6,.035))
    rule=np.clip(1.4-np.abs(e-9)/.9,0,1)*.6; ink=np.maximum(ink,rule); im+=(np.float32([.10,.13,.18])-im)*(ink*np.clip(.84+.12*f,0,1))[...,None]
    y,x=divmod(i,8); S[2*SH+y*h:2*SH+(y+1)*h,x*w:(x+1)*w]=im
out=(S.clip(0,1)*255).astype(np.uint8); cv2.imwrite('assets_cases/labels.png',out); cv2.imwrite('work/cases/v_labels.jpg',cv2.resize(out,(960,645),interpolation=cv2.INTER_AREA))
