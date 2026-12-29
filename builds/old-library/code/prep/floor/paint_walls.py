"""Paints one map per plaster wall, seen from inside the hall. Needs numpy and OpenCV, no Blender.
python -B prep/floor/paint_walls.py Entrance|Apse|West|East|fine
The fine grain comes from Poly Haven painted_plaster_wall and plastered_wall_03, CC0, in downloads/floor.
The data picture holds slope along the wall, slope up the wall and roughness."""
import sys, time
from math import cos, sin, pi
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
import layout as L, part_floor as P
cv2.setNumThreads(2)
F = np.float32; RES = 300; SRC = ROOT/'downloads/floor'; Z = L.HEIGHT
def lin(x): x = x.astype(F)/255; return np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4).astype(F)
def srgb(x): x = np.clip(x,0,1); return np.where(x<.0031308,x*12.92,1.055*np.power(x,1/2.4,dtype=F)-.055)
def smooth(x,a,b): t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def fine():
    """Two square tiles, 2 m wide: fine tone around middle grey, and fine relief."""
    c = lin(cv2.imread(str(SRC/'painted_plaster_wall_diff.jpg')))@np.array((.1,.6,.3),F)
    h = cv2.imread(str(SRC/'painted_plaster_wall_disp.png'),-1).astype(F)/65535
    def wrap(x,s):
        n = int(4*s); return cv2.GaussianBlur(np.pad(x,n,mode='wrap'),(0,0),s)[n:-n,n:-n]
    t = c/wrap(c,170); r = h-wrap(h,40); r = np.clip(.5+.5*r/(4*r.std()),0,1)
    cv2.imwrite(str(ROOT/'assets_floor/plaster_tone.jpg'),np.rint(np.clip(.5+(t-1)*1.6,0,1)*255).astype(np.uint8),[1,93])
    cv2.imwrite(str(ROOT/'assets_floor/plaster_relief.jpg'),np.rint(r*255).astype(np.uint8),[1,95])
    print('fine',t.std(),r.std())

def main(name):
    t0 = time.time(); wall = L.walls()[name]; u0,u1 = wall['span']; ops = wall['openings']; seed = {'Entrance':1,'Apse':2,'West':3,'East':4}[name]
    W,H = round((u1-u0)*RES),round(Z*RES); rng = np.random.default_rng(700+seed); px = 1000/RES
    u = (u0+(np.arange(W)+.5)/RES)[None].astype(F); z = ((np.arange(H)+.5)/RES)[:,None].astype(F)
    q = 4; w4,h4 = W//q,H//q          # slow fields at a quarter of the size
    def cloud(cell,octaves=4,rough=.55,sx=1.,sz=1.):
        out = np.zeros((h4,w4),F); amp = 1.
        for o in range(octaves):
            c = cell/2**o; out += amp*cv2.resize(rng.standard_normal((max(3,int(Z/c/sz)+3),max(3,int((u1-u0)/c/sx)+3)),dtype=F),(w4,h4),interpolation=cv2.INTER_CUBIC); amp *= rough
        return (out-out.mean())/out.std()
    big = lambda f: cv2.resize(f.astype(F),(W,H),interpolation=cv2.INTER_CUBIC)
    zq = cv2.resize(np.broadcast_to(z,(H,1)).copy(),(1,h4),interpolation=cv2.INTER_AREA).reshape(h4,1); uq = u0+(np.arange(w4)+.5)[None]*q/RES
    tone = np.zeros((h4,w4),F); warm = np.zeros((h4,w4),F); rub = np.zeros((h4,w4),F)
    tone += .060*cloud(1.9,2,.45)+.016*cloud(.32,4,.62); warm += .22*cloud(2.3,2,.4)
    # limewash brushed on in crossing strokes
    for a in (.62,-.55,.1):
        n = rng.standard_normal((h4,w4),dtype=F); k = np.zeros((41,41),F); c = (20,20); d = (int(19*cos(a)),int(19*sin(a))); cv2.line(k,(c[0]-d[0],c[1]-d[1]),(c[0]+d[0],c[1]+d[1]),1.,1,cv2.LINE_AA); n = cv2.filter2D(n,-1,k/k.sum()); tone += .015*n/n.std()*np.clip(.8+.5*cloud(.9,2),0,2)
    # photographed large mottling, 4 m wide, at low strength
    m = lin(cv2.imread(str(SRC/'plastered_wall_03_diff.jpg')))@np.array((.1,.6,.3),F); m = m/cv2.GaussianBlur(m,(0,0),420); s = round(3.7*RES/q); m = cv2.resize(m,(s,s),interpolation=cv2.INTER_AREA)
    m = np.tile(m,(h4//s+2,w4//s+2)); o1,o2 = rng.integers(0,s,2); tone += .30*(m[o1%s:o1%s+h4,o2:o2+w4]-1) if m.shape[1]-o2>=w4 and m.shape[0]-o1%s>=h4 else .30*(np.roll(m,(o1,o2),(0,1))[:h4,:w4]-1)
    # dirt: above the skirting, near the ground, where hands and shoulders touch, up under the ceiling
    n1,n2 = cloud(.6),cloud(.25,4,.65); d = zq-.306
    tone -= .36*np.exp(-np.maximum(d,0)/.026)*(1+.25*n2)+.10*np.exp(-np.maximum(d,0)/.22)*(1+.35*n1)
    touch = np.exp(-((zq-1.22)/.33)**2)*np.clip(.55+.6*n1,0,1.6); near = np.zeros_like(uq)
    for c,w,_,sill in ops: near = np.maximum(near,np.exp(-np.maximum(np.abs(uq-c)-w/2-.10,0)/.28))
    if name in ('West','East'):
        for r in L.ROWS: near = np.maximum(near,.7*np.exp(-((uq-r)/.55)**2))
    touch = touch*near; tone -= .15*touch; warm += .7*touch; rub += .8*touch
    tone -= .10*smooth(zq,4.3,Z)*(1+.35*n1); tone -= .10*np.exp(-np.minimum(uq-u0,u1-uq)/.14)*(1+.4*n2)
    # soft soot over the reading lamps, which stand under the side windows
    if name in ('West','East'):
        for b in L.BAYS[1:]:
            for s in (-1,1): tone -= .035*np.exp(-((uq-b-s*1.02)/.17)**2-((zq-1.75)/.6)**2)*(1+.6*n2)
    # damp: rising from the ground, and running down from the corners of the sills
    base = np.interp(uq[0],u0+np.arange(0,int(u1-u0)+3)*1.,rng.uniform(-.25,.42,int(u1-u0)+3)).astype(F)[None]+.306
    lev = base+.07*n1+.035*n2; tide = np.exp(-((zq-lev)/.018)**2)*(base>.36); inside = (zq<lev)*(base>.36); tone -= .042*tide*np.clip(.7+.6*n2,0,1.6)+.030*inside*(1+.7*n2); warm += .6*tide+.35*inside
    for c,w,_,sill in ops:
        for s in (-1,1):
            for _ in range(rng.integers(1,4)):
                p = c+s*(w/2+rng.uniform(-.05,.17)); l = rng.uniform(.12,.5); wd = rng.uniform(.008,.035); k = np.exp(-((uq-p-.012*np.sin(9*zq+p*7))/wd)**2)*smooth(zq,sill-.15-l,sill-.15)*(zq<sill-.12); a = rng.uniform(.04,.13); tone -= a*k*(1+.4*n2); warm += .8*k
    for _ in range(max(1,int((u1-u0)/6))):      # a leak that came through the roof long ago
        p = rng.uniform(u0+.4,u1-.4); wd = rng.uniform(.15,.5); r = np.sqrt(((uq-p)/wd)**2+((zq-Z)/rng.uniform(.5,1.4))**2)+.10*n1+.05*n2; k = np.exp(-((r-1)/.035)**2); tone -= .075*k+.030*(r<1); warm += 1.1*k+.5*(r<1)
    # scuffed, dirty plaster under the sills and behind chairs, worn through the limewash in flakes
    fl = smooth(cloud(.11,5,.78),.55,1.5)*np.clip(.7+.6*n1,0,1.4); zone = np.zeros_like(tone)
    for c,w,_,sill in ops: zone = np.maximum(zone,np.exp(-(np.maximum(np.abs(uq-c)-w/2-.15,0)/.3)**2)*smooth(zq,.30,.42)*(1-smooth(zq,sill-.25,sill+.15)))
    fl = fl*(.18+.82*zone); tone -= .085*fl; warm += .35*fl; height0 = -.25*fl
    height = height0+3.9*cloud(.62,2,.35)+.55*cloud(.19,3,.5,1.25,.9)
    tone,warm,rub,height = big(tone),big(np.clip(warm,0,2)),big(rub),big(height)
    # repaired patches: a plasterer cut them out by hand and used a slightly different lime
    def poly(cx,cz,a,b,n=72):
        t = np.arange(n)*2*pi/n; sq = rng.uniform(2.1,3.4); r = (np.abs(np.cos(t))**sq+np.abs(np.sin(t))**sq)**(-1/sq)
        for f in (2,3,5,8,13,21): r = r*(1+rng.normal(0,.16/f**.8)*np.sin(f*t+rng.uniform(0,2*pi)))
        w = rng.uniform(-.35,.35); x,y = a*r*np.cos(t),b*r*np.sin(t); return np.stack((cx+x*cos(w)-y*sin(w),cz+x*sin(w)+y*cos(w)),1)
    spots = [(c+s*(w/2+rng.uniform(.08,.35)),rng.choice((sill-rng.uniform(.1,.4),rng.uniform(1.,3.2)))) for c,w,_,sill in ops for s in (-1,1) if rng.random()<.6]
    spots += [(rng.uniform(u0,u1),rng.uniform(.5,5.8)) for _ in range(int((u1-u0)*.8))]
    spots += [(9.52,1.72),(.62,1.45)] if name=='East' else []
    for x,y in spots:
        a,b = (rng.uniform(.06,.34),rng.uniform(.06,.40)) if (x,y) not in ((9.52,1.72),(.62,1.45)) else (.13,.21); pts = np.round((poly(x,y,a,b)-np.array((u0,0)))*RES*16).astype(np.int32)
        i0,i1 = max(0,pts[:,0].min()//16-30),min(W,pts[:,0].max()//16+30); j0,j1 = max(0,pts[:,1].min()//16-30),min(H,pts[:,1].max()//16+30)
        if i1-i0<8 or j1-j0<8: continue
        k = np.zeros((j1-j0,i1-i0),np.uint8); cv2.fillPoly(k,[pts-np.array((i0*16,j0*16),np.int32)],255,cv2.LINE_AA,4); k = cv2.GaussianBlur(k.astype(F)/255,(0,0),rng.uniform(1.,3.5)); s = (slice(j0,j1),slice(i0,i1))
        amt = rng.choice((-1,1,1))*rng.uniform(.030,.105); rim = 4*k*(1-k); tone[s] += amt*k*np.clip(1+.35*np.random.default_rng(i0).standard_normal(),.5,1.4)-.045*rim*rng.random(); warm[s] += rng.uniform(-.35,.25)*k; height[s] = height[s]*(1-.6*k)+k*rng.uniform(-.35,.5)+(.10*rim*rng.random()*np.clip(tone[s]*0+.5+.5*np.sin(np.arange(k.shape[1])[None]*.021+i0),0,1)); rub[s] += rng.uniform(-.1,.3)*k
    # cracks: a dark hairline that wanders and forks, on some a wider line of old filler
    hair = np.zeros((H,W),np.uint8); fill = np.zeros((H,W),np.uint8)
    def crack(x,y,a,l,s,old,depth=0):
        n = max(4,int(l/.022)); th = a+np.cumsum(rng.normal(0,.20,n))*.55+rng.normal(0,.33,n); p = np.stack((x+np.cumsum(np.cos(th))*.022,y+np.cumsum(np.sin(th))*.022),1); q16 = np.round((p-np.array((u0,0)))*RES*16).astype(np.int32)
        if old: cv2.polylines(fill,[q16],False,int(255*rng.uniform(.5,1)),int(rng.integers(4,9)),cv2.LINE_AA,4)
        for k in range(n-1): cv2.line(hair,tuple(map(int,q16[k])),tuple(map(int,q16[k+1])),int(255*min(1,max(.06,s*(1-.85*k/n)*rng.uniform(.55,1.25)))),1,cv2.LINE_AA,4)
        if depth<2:
            for k in range(n):
                if rng.random()<.028: crack(*p[k],th[k]+rng.choice((-1,1))*rng.uniform(.5,1.2),l*rng.uniform(.15,.5),s*.6,False,depth+1)
    for c,w,_,sill in ops:
        top,spring = L.opening(w,name=='Apse')
        for s in (-1,1):
            if rng.random()<.80: crack(c+s*(w/2+.06),spring+rng.uniform(-.05,.35),pi/2-s*rng.uniform(.25,.9),rng.uniform(.35,1.1),rng.uniform(.35,.85),rng.random()<.4)
            if rng.random()<.80: crack(c+s*(w/2+.08),sill-.08,-pi/2+s*rng.uniform(.2,.85),rng.uniform(.2,.6),rng.uniform(.4,.9),rng.random()<.35)
            if rng.random()<.45: crack(c+s*(w/2+.10),rng.uniform(1.2,3.4),(0 if s>0 else pi)+rng.normal(0,.4),rng.uniform(.15,.5),rng.uniform(.25,.6),False)
        if rng.random()<.6: crack(c+rng.normal(0,.2),top+.12,pi/2+rng.normal(0,.35),rng.uniform(.3,1.),rng.uniform(.4,.8),rng.random()<.4)
    # Cracks beside the windows that the film passes closely: position, direction, length, strength, old filler
    for x,y,a,l,k,o in {'East':((9.29,2.30,1.05,.75,1.,False),(9.30,1.38,.25,.42,.9,False),(7.50,1.95,2.2,.6,1.,True),(1.07,2.55,2.25,1.05,1.,False),(1.10,.78,-2.1,.45,1.,False)),
                        'Entrance':((5.90,3.3,1.2,.8,1.,False),(5.88,.78,-.9,.4,1.,False)),'West':((9.30,2.2,1.1,.8,1.,False),(5.3+.95,1.6,.6,.6,1.,True))}.get(name,()):
        crack(x,y,a,l,k,o)
    for _ in range(int((u1-u0)*1.3)): crack(rng.uniform(u0,u1),rng.uniform(.4,6.2),rng.uniform(0,2*pi),rng.uniform(.15,.9),rng.uniform(.15,.5),rng.random()<.12)
    del n1,n2,m,zone,fl,height0,tide,inside,touch,near,d
    fill = cv2.GaussianBlur(fill,(0,0),1.6); halo = cv2.GaussianBlur(hair,(0,0),2.5); rows = [slice(i,min(H,i+240)) for i in range(0,H,240)]     # blocks keep the script under 700 MB
    for i in rows:
        hk,fk = hair[i].astype(F)/255,fill[i].astype(F)/255
        tone[i] += .055*fk-.62*hk-.10*halo[i].astype(F)/255; warm[i] += .5*hk; height[i] += .22*fk-.45*hk
    del fill,halo,hk,fk
    # knocks, filled nail holes and scrapes from chairs and ladders
    for _ in range(int((u1-u0)*6)):
        x,y = rng.uniform(u0,u1),(rng.uniform(.35,Z) if rng.random()<.4 else rng.normal(1.05,.4)); r = rng.choice((rng.uniform(1.2,3),rng.uniform(3,9))); i,j = (x-u0)*RES,y*RES; n = int(r/px*2)+2; i0,i1,j0,j1 = max(0,int(i)-n),min(W,int(i)+n),max(0,int(j)-n),min(H,int(j)+n)
        if i1-i0<2 or j1-j0<2: continue
        yy,xx = np.ogrid[j0:j1,i0:i1]; an = rng.uniform(0,pi); a,b = (xx-i)*px,(yy-j)*px; k = np.exp(-(((a*cos(an)+b*sin(an))/r)**2+((b*cos(an)-a*sin(an))/(r*rng.uniform(.4,1)))**2)**2).astype(F)
        kind = rng.random(); tone[j0:j1,i0:i1] += k*(-.22 if kind<.45 else -.07 if kind<.75 else .06); height[j0:j1,i0:i1] -= k*rng.uniform(.1,.6)*(1 if kind<.75 else -.25)
    line = np.zeros((H,W),np.uint8)
    for _ in range(int((u1-u0)*9)):
        x,y = rng.uniform(u0,u1),rng.choice((rng.normal(.86,.10),rng.normal(1.2,.35),rng.uniform(.4,5))); a = rng.normal(0,.35)+(pi/2 if rng.random()<.25 else 0); l = min(.5,rng.lognormal(-2.6,.7)); p = np.array(((x-l*cos(a)/2,y-l*sin(a)/2),(x,y+rng.normal(0,.006)),(x+l*cos(a)/2,y+l*sin(a)/2))); cv2.polylines(line,[np.round((p-np.array((u0,0)))*RES*16).astype(np.int32)],False,int(rng.uniform(40,230)),1,cv2.LINE_AA,4)
    base = np.array((.600,.548,.462),F); stain = np.array((.92,.80,.60),F); mark = np.sign(np.sin(u*3.1)+.3)
    col,dat = np.empty((H,W,3),np.uint8),np.empty((H,W,3),np.uint8); spread = []
    for i in rows:
        lk = line[i].astype(F)/255; height[i] -= .15*lk
        k = tone[i]-.12*lk*mark+.010*cv2.GaussianBlur(rng.standard_normal(lk.shape,dtype=F),(0,0),1.); spread.append(float(k.std())); k = np.clip(1+k*1.15,.25,1.25); w = np.clip(warm[i],-.5,1.6)
        for c in range(3): col[i][...,2-c] = np.rint(srgb(base[c]*k*(1+(stain[c]-1)*.42*np.maximum(w,0)+.03*np.minimum(w,0)*(c==0)))*255)
    del tone,warm,line; height = cv2.GaussianBlur(height,(0,0),.7); lean = []
    for i in rows:
        a0,a1 = max(0,i.start-2),min(H,i.stop+2); cut = slice(i.start-a0,i.start-a0+i.stop-i.start)
        sx,sz = (cv2.Sobel(height[a0:a1],cv2.CV_32F,1-q,q,ksize=3)[cut]/(8*px) for q in (0,1)); lean.append(float(sx.std()))
        dat[i][...,2] = np.rint(np.clip(.5-.5*P.SLOPE*sx,0,1)*255); dat[i][...,1] = np.rint(np.clip(.5-.5*P.SLOPE*sz,0,1)*255)
        dat[i][...,0] = np.rint(np.clip(.90-.24*rub[i]+.05*hair[i].astype(F)/255,.45,.97)*255)
    del height,rub,hair
    f = ROOT/'assets_floor'; tag = name.lower()
    cv2.imwrite(str(f/f'wall_{tag}_colour.jpg'),np.ascontiguousarray(col[::-1]),[1,93]); cv2.imwrite(str(f/f'wall_{tag}_data.jpg'),np.ascontiguousarray(dat[::-1]),[1,92,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    print(name,W,H,'slope std',round(float(np.mean(lean)),4),'tone std',round(float(np.mean(spread)),3),round(time.time()-t0,1),'s')
if __name__=='__main__': fine() if sys.argv[1]=='fine' else main(sys.argv[1])
