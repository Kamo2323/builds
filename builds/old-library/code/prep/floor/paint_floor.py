"""Paints the maps of the whole floor from photographed boards. Needs numpy and OpenCV, no Blender.
python -B prep/floor/paint_floor.py near|far [first strip] [last strip]     then: ... near|far pack
'quick' alone paints the floor that frames 165 and 310 see, at half size into work/floor/quick.
Sources are in downloads/floor: Poly Haven wood_floor, wood_planks, dark_wooden_planks. All are CC0.
Colour is stored as a normal picture. The data picture holds slope x, slope y and roughness."""
import sys, time
from math import cos, sin, pi
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import layout as L, part_floor as P
cv2.setNumThreads(1)
QUICK = sys.argv[-1]=='quick'
SRC,TMP = ROOT/'downloads/floor',ROOT/('work/floor/quick' if QUICK else 'work/floor/paint')
W0,W1 = -L.HALF,L.HALF
F = np.float32
RES = {'near':300,'far':150} if QUICK else {'near':600,'far':300}        # pixels per metre
COARSE = 100                        # pixels per metre of the slow fields
DARK,PALE = 1.19,1.43                 # brightness of a board away from the path and on it, before dirt and marks
def lin(x): x = x.astype(F)/255; return np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4).astype(F)
def srgb(x): x = np.clip(x,0,1); return np.where(x<.0031308,x*12.92,1.055*np.power(x,1/2.4,dtype=F)-.055)
def sharp_(grain): return np.clip(1-grain,0,1)
def smooth(x,a,b): t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

# ---- Photographed boards
CUTS = {'wood_floor':[(3,224),(230,451),(457,679),(685,907),(913,1134),(1140,1362),(1368,1589),(1595,1816),(1822,2044)],
        'wood_planks':[(6,274),(288,506),(518,754),(766,963),(975,1173),(1185,1420),(1432,1628),(1640,1838),(1850,2040)],
        'dark_wooden_planks':[(121,324),(336,545),(557,772),(784,1016),(1028,1250),(1711,1926)]}
JOINT = [1868,1444,760,1876,1418,763,276,1976,808]      # butt joints in wood_floor, start of a clean run
def library(res):
    out = []
    for n,cuts in CUTS.items():
        c = cv2.imread(str(SRC/f'{n}_diff.jpg')); r = cv2.imread(str(SRC/f'{n}_rough.jpg'),0); h = cv2.imread(str(SRC/f'{n}_disp.png'),-1).astype(F)/65535
        if n!='wood_floor': c,r,h = (np.ascontiguousarray(np.swapaxes(q,0,1)) for q in (c,r,h))
        for i,(a,b) in enumerate(cuts):
            q = [np.ascontiguousarray(z[:,a:b]) for z in (c,r,h)]
            if n=='wood_floor': q = [np.roll(z,-(JOINT[i]+10),0)[:-24] for z in q]
            w,l = max(24,round(.19*res)),round(2.6*res)
            col,rough,high = (cv2.resize(z,(w,l),interpolation=cv2.INTER_AREA if res<=600 else 1) for z in (lin(q[0]),q[1].astype(F)/255,q[2]))
            slow = cv2.GaussianBlur(cv2.resize(col,(12,60),interpolation=cv2.INTER_AREA),(0,0),2.2)
            slow = .90*cv2.resize(slow,(w,l),interpolation=cv2.INTER_CUBIC)+.10*col.mean((0,1))      # a stain in the scan would stop at the board's edge
            ratio = np.clip(col/np.maximum(slow,.004),.12,3.)
            grey = (ratio@np.array((.15,.55,.30),F))[...,None]; ratio = grey+(ratio-grey)*(.55 if n=='wood_floor' else .28)
            rough = rough-rough.mean(); high = high-cv2.blur(high,(1+2*(w//8),1+2*(w//4))); high /= high.std()+1e-6
            out.append((n,ratio,np.clip(rough,-.2,.2),np.clip(high,-4,3)))
    return out

def choose(lib):
    """One scan for each board, never the same one within two columns or in the board before."""
    got,done = {},[]
    for b in P.boards():
        rng = np.random.default_rng(b['seed']+7); q = rng.random()
        kind = 'wood_floor' if q<.46 or b.get('repair') else 'wood_planks' if q<.78 else 'dark_wooden_planks'
        near = {i for k,y0,y1,i in done if abs(k-b['k'])<=2 and y0<b['y1']+.6 and y1>b['y0']-.6}
        pool = [i for i,m in enumerate(lib) if m[0]==kind and i not in near] or [i for i in range(len(lib)) if i not in near]
        i = pool[rng.integers(len(pool))]; got[b['seed']] = i; done.append((b['k'],b['y0'],b['y1'],i))
    return got
def chips(rng,n,res):
    """How far an edge is broken away along a board, in mm. Mostly nothing, some short chips, a few long splinters."""
    out = np.zeros(n,F)
    for cell,limit,size in ((.012,1.3,2.2),(.045,1.15,4.6),(.16,1.4,7.5)):
        k = rng.standard_normal(max(4,int(n/res/cell)+4)).astype(F); w = np.interp(np.arange(n)/res/cell,np.arange(len(k)),k)
        out += np.clip(w-limit,0,1.3)*size
    return out.astype(F)

# ---- Slow fields over the whole floor, 1 cm per pixel. Row 0 is y = 0.
NX,NY = round(2*L.HALF*COARSE),round(L.LENGTH*COARSE)
def cloud(seed,cell,octaves=4,rough=.55,stretch=1.):
    """Smooth noise around 0, standard deviation 1. cell in metres."""
    rng = np.random.default_rng(seed); out = np.zeros((NY,NX),F); amp = 1.
    for o in range(octaves):
        c = cell/2**o; ny,nx = max(3,int(L.LENGTH/c/stretch)+3),max(3,int(2*L.HALF/c)+3)
        out += amp*cv2.resize(rng.standard_normal((ny,nx),dtype=F),(NX,NY),interpolation=cv2.INTER_CUBIC); amp *= rough
    return (out-out.mean())/out.std()
def fields():
    x = ((np.arange(NX)+.5)/COARSE+W0)[None].astype(F); y = ((np.arange(NY)+.5)/COARSE)[:,None].astype(F)
    rng = np.random.default_rng(5)
    keep = np.ones((NY,NX),F)
    def tread(a,w): keep[:] *= 1-a*np.clip(w,0,1)
    mid = .10*np.sin(.41*y+.6)+.05*np.sin(1.3*y)
    tread(.97,np.exp(-(np.abs(x-mid)/.60)**2.4)*smooth(y,.5,1.3)*(1-.25*smooth(y,9,26)))
    tread(.80,np.exp(-((y-1.02-.06*np.sin(1.1*x))/.46)**2)*smooth(5.9-np.abs(x),0,.8))
    for i,b in enumerate(L.BAYS):
        for s in (-1,1):
            a = rng.uniform(.45,.85) if i else .5
            tread(a,np.exp(-((y-b-.08*np.sin(2.1*x+i))/.40)**2)*smooth(s*x,.3,1.4)*(1-smooth(s*x,3.6,5.3)))
    for r in L.ROWS:
        for s in (-1,1):
            for d in (-1,1):       # people stand and sit in front of the sloping desks
                tread(rng.uniform(.25,.6),np.exp(-((y-r-d*.98)/.27)**2-((s*x-rng.uniform(2.4,4.7))/.75)**2))
    n1,n2,n3 = cloud(11,.9),cloud(12,.22,4,.6),cloud(13,.5,4,.55,2.6)
    wear = cv2.GaussianBlur(np.clip(1-keep+.035*n3,0,1),(0,0),7)      # slow change, no edges
    free = np.ones((NY,NX),np.uint8)*255
    def solid(x0,x1,y0,y1): free[max(0,int(y0*COARSE)):int(y1*COARSE)+1,max(0,int((x0-W0)*COARSE)):int((x1-W0)*COARSE)+1] = 0
    under = np.zeros((NY,NX),F)
    for r in L.ROWS:
        for s in (-1,1):
            a,b = sorted((s*L.AISLE,s*(L.HALF-.385))); solid(a,b,r-.36,r+.36)
            under[int((r-.74)*COARSE):int((r+.74)*COARSE),int((a-W0)*COARSE):int((b-W0)*COARSE)] = 1
    for b in L.BAYS[1:]:
        for s in (-1,1):
            a,c = sorted((s*(L.HALF-.12),s*(L.HALF-.70))); under[int((b-.6)*COARSE):int((b+.6)*COARSE),int((a-W0)*COARSE):int((c-W0)*COARSE)] = 1
    solid(W0,W0+.14,0,L.LENGTH); solid(W1-.14,W1,0,L.LENGTH); solid(W0,W1,0,.14); solid(W0,W1,L.LENGTH-.14,L.LENGTH)
    corner = cv2.distanceTransform(free,cv2.DIST_L2,5)/COARSE
    under = cv2.GaussianBlur(under,(0,0),9)
    grime = np.clip(np.exp(-corner/.045)*(1+.30*n2)+.62*np.exp(-corner/.30)*(1+.22*n1),0,1.2)      # brooms and mops push the dirt against the cases
    dust = np.clip((np.exp(-((corner-.02)/.05)**2)*(.6+.4*n2)+.22*under*(1-wear)*(1+.15*n1)),0,1)
    lift = 1+1.1*np.exp(-np.abs(np.abs(x)-L.HALF)/.9)+.9*np.exp(-y/1.1)       # sun and damp by the windows curl the boards
    return dict(wear=wear,grime=grime,dust=dust,wax=n3,blot=cloud(14,.35,5,.62),seep=cloud(21,.45,3,.55,2.6),sway=cloud(22,.60,2,.4),walk=cloud(31,.46,4,.55,3.2),broad=n1,lift=np.broadcast_to(lift,(NY,NX)).astype(F).copy(),
                bend=cloud(15,.55,3,.5),under=under)

# ---- Marks. Lists for the whole floor, positions in metres, sizes in millimetres.
def marks(fd):
    rng = np.random.default_rng(99); wear = fd['wear']
    def spots(n,power,floor=.05):
        """Random places, more of them where people walk."""
        x,y = rng.uniform(W0+.15,W1-.15,n*6),rng.uniform(.15,L.LENGTH-.15,n*6)
        w = wear[np.minimum((y*COARSE).astype(int),NY-1),np.minimum(((x-W0)*COARSE).astype(int),NX-1)]
        k = np.flatnonzero(rng.random(n*6)<floor+(1-floor)*w**power)[:n]
        return x[k],y[k],w[k]
    dents = []          # x, y, radius mm, depth mm, half moon angle or None, dirt
    for x,y,w in zip(*spots(11000,1.2)): dents.append((x,y,rng.uniform(1.4,3.6),rng.uniform(.05,.28),None,rng.uniform(0,.35)))
    for x,y,w in zip(*spots(3600,1.6)): dents.append((x,y,rng.uniform(3.2,5.5),rng.uniform(.10,.42),rng.uniform(0,2*pi),rng.uniform(.05,.4)))
    for r in L.ROWS:
        for s in (-1,1):
            for d in (-1,1):
                for _ in range(46): dents.append((s*rng.normal(3.1,.75),r+d*rng.normal(1.05,.16),rng.uniform(5,9),rng.uniform(.12,.5),None,rng.uniform(.15,.55)))
    nails = []
    rnd = np.random.default_rng(3)
    js = P.joists()
    for b in P.boards():
        ys = [j for j in js if b['y0']+.05<j<b['y1']-.05]+[b['y0']+.024,b['y1']-.024]
        for j in ys:
            l,r = P.edges(b,min(max(j,b['y0']),b['y1']))
            for side in (0,1):
                if rnd.random()<.05: continue
                o = rnd.uniform(.021,.036); nails.append(((l+o) if side==0 else (r-o),j+rnd.normal(0,.0035),rnd.uniform(4.3,6.8),rnd.random()))
    lines = []          # points in metres, strength -1 dark to 1 light, depth mm
    def wander(x,y,a,l,bend,n=7):
        t = np.linspace(-.5,.5,n)*l; q = a+bend*np.linspace(-1,1,n)
        px = x+np.concatenate(([0],np.cumsum(np.cos((q[1:]+q[:-1])/2)*np.diff(t)))); py = y+np.concatenate(([0],np.cumsum(np.sin((q[1:]+q[:-1])/2)*np.diff(t))))
        return np.stack((px,py),1)
    for x,y,w in zip(*spots(9500,1.1,.03)):
        a = rng.normal(pi/2,.55) if rng.random()<.45 else rng.uniform(0,pi)
        lines.append((wander(x,y,a,min(.30,rng.lognormal(-3.0,.7)),rng.normal(0,.10)),rng.uniform(.25,1.1)*(1 if rng.random()<.6 else -1),rng.uniform(.01,.07)))
    for _ in range(420):   # chairs pushed back: pairs of short curved marks in front of the desks
        r,s,d = rng.choice(L.ROWS),rng.choice((-1,1)),rng.choice((-1,1))
        x,y,a = s*rng.normal(3.2,.8),r+d*rng.normal(1.1,.2),pi/2+rng.normal(0,.35)
        l,b,st = rng.uniform(.08,.34),rng.normal(0,.4),rng.uniform(.25,.7)
        for off in (0,rng.uniform(.33,.40)):
            for k in range(rng.integers(1,4)): lines.append((wander(x+off+k*.0021,y+rng.normal(0,.01),a,l*rng.uniform(.7,1),b),st*(1 if rng.random()<.7 else -1),.06))
    for _ in range(46):    # heavy things dragged over the boards: ladders, benches, crates of books
        x,y,a,l = rng.normal(0,1.1),rng.uniform(1.,L.LENGTH-1),rng.normal(pi/2,.65),rng.uniform(.35,1.5); b,st = rng.normal(0,.25),rng.uniform(.45,1.1)*(1 if rng.random()<.55 else -1)
        for k in range(rng.integers(2,6)):
            o = rng.uniform(-.018,.018); lines.append((wander(x-sin(a)*o,y+cos(a)*o,a+rng.normal(0,.01),l*rng.uniform(.45,1),b,12),st*rng.uniform(.6,1.1),.12))
    for b in P.boards():   # splits that run in from the board ends
        q = np.random.default_rng(b['seed'])
        for end in (0,1):
            if q.random()<.24:
                y = b['y0'] if end==0 else b['y1']; l,r = P.edges(b,y); x = l+(r-l)*q.uniform(.15,.85); n = int(q.integers(6,16)); step = q.uniform(.02,.05)
                pts = np.stack((x+np.cumsum(q.normal(0,.0011,n)),y+(1 if end==0 else -1)*np.arange(n)*step),1); lines.append((pts,-1.6,.5))
    stains = []         # x, y, radius m, kind. Each one has a cause.
    for r in (L.ROWS[0],L.ROWS[1],L.ROWS[2],L.ROWS[4]):      # a wet basket stood here once
        for s in (-1,1):
            if rng.random()<.6: stains.append((s*(L.AISLE+.177+rng.uniform(-.05,.11)),r+rng.choice((-1,1))*(.608+rng.uniform(.03,.10)),rng.uniform(.105,.12),'ring'))
    for s,b in ((1,L.BAYS[0]),(-1,L.BAYS[1]),(1,L.BAYS[3]),(-1,L.BAYS[5])): stains.append((s*rng.uniform(5.55,5.85),b+rng.normal(0,.3),rng.uniform(.30,.45),'damp'))   # rain under a window
    for _ in range(6): stains.append((rng.choice((-1,1))*rng.uniform(2.3,4.6),rng.choice(L.ROWS)+rng.choice((-1,1))*rng.uniform(.55,.95),rng.uniform(.005,.022),'ink'))   # beside a desk
    scuffs = []         # soft pale or dark smears from soles: x, y, angle, half length m, half width m, strength
    for x,y,w in zip(*spots(3800,1.0,.04)): scuffs.append((x,y,rng.normal(pi/2,.6),rng.uniform(.02,.13),rng.uniform(.003,.013),rng.uniform(.06,.26)*(1 if rng.random()<.65 else -1)))
    for x,y,w in zip(*spots(170,1.,.04)):   # black heel marks
        scuffs.append((x,y,rng.normal(pi/2,.7),rng.uniform(.018,.05),rng.uniform(.003,.007),-rng.uniform(.30,.55)))
    return dents,nails,lines,stains,scuffs

def grit(first,rows,W):
    """Fine noise for the rows of the whole map from 'first' on, two pixels per grain."""
    a = first//2-1; b = (first+rows)//2+2; N = 128
    parts = [np.random.default_rng(k+90000).standard_normal((N,W//2+1),dtype=F)[max(a-k*N,0):min(b-k*N,N)] for k in range(a//N,(b-1)//N+1)]
    m = np.concatenate(parts); at = np.arange(rows)+first-2*a
    return cv2.resize(m,(W,2*len(m)),interpolation=1)[at]

# ---- Painting, one strip of the hall at a time
def strip(lib,pick,fd,mk,res,ya,yb,rows):
    H,W = rows,round(2*L.HALF*res); px = 1000./res
    ys = ya+(np.arange(H,dtype=F)+.5)/res; xs = (W0+(np.arange(W,dtype=np.float64)+.5)/res).astype(F)
    mx,my = np.meshgrid((xs-W0)*COARSE-.5,ys*COARSE-.5); mx = mx.astype(F); my = my.astype(F)
    up = lambda k: cv2.remap(fd[k],mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    wear = np.clip(up('wear'),0,1)
    ratio = np.ones((H,W,3),F); rough = np.zeros((H,W),F); high = np.zeros((H,W),F); dist = np.full((H,W),-9.,F)
    sx = np.zeros((H,W),F); sy = np.zeros((H,W),F); gain = np.ones((H,W),F); hue = np.ones((H,W,3),F); cs = P.columns()
    for b in P.boards():
        if b['y1']<=ya or b['y0']>=yb: continue
        rng = np.random.default_rng(b['seed'])
        r0,r1 = max(0,int((b['y0']-ya)*res)-1),min(H,int((b['y1']-ya)*res)+2)
        e = np.array([P.edges(b,min(max(y,b['y0']),b['y1'])) for y in ys[r0:r1]],F); l,r = e[:,:1],e[:,1:]
        c0,c1 = max(0,int((l.min()-W0)*res)-1),min(W,int((r.max()-W0)*res)+2)
        x = xs[None,c0:c1]; y = ys[r0:r1,None]
        t = (x-l)/(r-l); v = np.broadcast_to((y-b['y0'])/(b['y1']-b['y0']),t.shape)
        fix = b.get('repair')
        n,ph_c,ph_r,ph_h = lib[pick[b['seed']]]
        h,w = ph_h.shape; span = min(1.,(b['y1']-b['y0'])/4.2*rng.uniform(.85,1.)+.18); start = rng.uniform(0,1-span)
        cut = rng.uniform(.0,.12); fx = t if rng.random()<.5 else 1-t; fy = v if rng.random()<.5 else 1-v
        mu = (np.clip(cut/2+fx*(1-cut),0,1)*(w-1)).astype(F); mv = ((start+span*np.clip(fy,0,1))*(h-1)).astype(F)
        full = int((b['y1']-b['y0'])*res)+4; at = np.clip(((ys[r0:r1]-b['y0'])*res).astype(int),0,full-1); cr = np.random.default_rng(b['seed']+9)
        cl,cr_ = (chips(cr,full,res)[at][:,None]/1000 for _ in (0,1))
        a = np.minimum(np.minimum(x-l-cl,r-x-cr_),np.minimum(y-b['y0']-b['butt'][0]/2,b['y1']-b['butt'][1]/2-y))*1000
        old = dist[r0:r1,c0:c1]; m = a>old
        def put(dst,val): dst[r0:r1,c0:c1] = np.where(m if dst.ndim==2 else m[...,None],val,dst[r0:r1,c0:c1])
        strong = {'wood_floor':.95,'wood_planks':1.10,'dark_wooden_planks':.95}[n]*rng.uniform(.8,1.15)
        put(ratio,np.power(cv2.remap(ph_c,mu,mv,1),strong)); put(rough,cv2.remap(ph_r,mu,mv,1)); put(high,cv2.remap(ph_h,mu,mv,1)*{'wood_floor':.030,'wood_planks':.045,'dark_wooden_planks':.055}[n])
        tint = np.array(P.tones()[b['seed']][0],F)
        along = np.exp(.09*np.sin(v*rng.uniform(2,6)+rng.uniform(0,6))+.05*np.sin(v*rng.uniform(8,15)+rng.uniform(0,6)))[...,None]; put(hue,(tint*along).astype(F)); put(gain,np.full(t.shape,np.exp(rng.normal(0,.07))*(.85 if fix else 1),F))
        wide = (r-l)
        lean = (b['zr']-b['zl'])/wide; put(sx,lean+4*b['cup']*(2*t-1)/wide*fd['lift'][min(NY-1,int(ys[r0]*COARSE)),min(NX-1,int((xs[c0]-W0)*COARSE))])
        put(sy,np.broadcast_to(np.sin(v*pi*2+b['seed']%7)*b['bow']*1.6,t.shape).astype(F))
        put(dist,a.astype(F))
    wear = np.clip(wear*gain,0,1); del gain
    pad = 24; first = round(ya*res)-pad                                      # the noise belongs to the hall, so strips meet without a seam
    fine = grit(first,H+2*pad,W)*(.5 if QUICK else 1); rub = (cv2.blur(fine,(1,max(3,int(.035*res)|1)))*4.2)[pad:-pad].copy(); fine = fine[pad:-pad].copy()      # rub: short streaks along the hall
    # colour: dark old wax, brown wood, grey trodden wood
    # Every board keeps its own colour. Feet make it a little paler and greyer, old wax and dirt near the cases darker.
    col = hue*(DARK+(PALE-DARK)*smooth(wear,.0,.95))[...,None]; col += ((col@np.array((.2126,.7152,.0722),F))[...,None]*np.array((1.06,1.,.92),F)-col)*(.10*wear)[...,None]
    grain = np.clip(ratio@np.array((.3,.55,.15),F),.1,2.5)
    band = np.exp(-((wear-.30)/.17)**2)                                       # dirty wax gathers beside the path
    ratio = np.power(ratio,(1.05-.35*wear)[...,None])                        # trodden wood is smoother, its figure is weaker
    col *= ratio*(1+.022*up('blot')+.02*up('broad')-.16*band+.085*rub)[...,None]; del ratio,hue,band
    soil = smooth(up('walk'),-.3,2.2)*(.35+.65*wear)*np.clip(.72+1.1*sharp_(grain)+.10*fine,0,1.6)      # dirt trodden in across the boards, more in the open grain
    col *= 1-np.clip(.42*soil,0,.6)[...,None]*np.array((.90,1.,1.08),F)
    sharp = np.clip(1-grain,0,1)                                             # open pores and dark grain
    col *= (1-.35*sharp*wear)[...,None]                                      # dirt walked into the pores
    edge = np.exp(-np.maximum(dist,0)/(2.3+1.1*np.clip(up('bend'),-1,1)))*np.clip(.46+.10*fine+.22*up('blot'),.05,.8)+.13*np.exp(-np.maximum(dist,0)/9.)*np.clip(up('wax')+.3,0,1.5)
    col *= (1-np.clip(edge*(.95-.25*wear),0,.85))[...,None]
    grime,dust = np.clip(up('grime'),0,1),np.clip(up('dust')+.10*fine*up('dust'),0,1)
    col *= (1-.62*grime)[...,None]
    soot = np.array((.058,.050,.041),F); col += (soot-col)*(.34*dust)[...,None]
    gloss = .345+.305*wear+.012*up('wax')+.42*rough+.09*sharp+.040*rub+.05*soil+.10*grime+.14*dust; del rough,soil
    height = high*(1.1-.45*wear)-.05*sharp*wear; del high
    R = 4.0+4.0*wear; height -= (.50+.75*wear)*np.square(np.clip(1-dist/R,0,1)); del R
    dents,nails,lines,stains,scuffs = mk
    # Dirt creeps out of the gaps, further in some places than in others.
    seep = np.clip(.5+.55*up('seep'),0,1.6); near = np.exp(-np.maximum(dist,0)/(2.+12.*seep*seep)); col *= (1-np.clip((.06+.52*seep)*near,0,.85))[...,None]; gloss += .04*near*seep
    del seep,near
    light = np.zeros((H,W),np.uint8); dark = np.zeros((H,W),np.uint8); cutin = np.zeros((H,W),np.uint8)
    for pts,s,d in lines:
        if pts[:,1].max()<ya-.01 or pts[:,1].min()>yb+.01: continue
        q = np.round(((pts-np.array((W0,ya)))*res-.5)*16).astype(np.int32)[None]
        cv2.polylines(light if s>0 else dark,q,False,int(min(255,150*abs(s))),1,cv2.LINE_AA,4); cv2.polylines(cutin,q,False,int(min(255,500*d)),1,cv2.LINE_AA,4)
    lt,dk = np.minimum(light.astype(F)/150,1.3),np.minimum(dark.astype(F)/150,1.4); thin = min(1.,res/600+.0)
    col += (np.array((.20,.150,.104),F)-col)*(np.clip(lt*.30*thin,0,1)*(.35+.65*wear))[...,None]
    col *= (1-np.clip(dk*.42*thin,0,.9))[...,None]; gloss += .20*lt+.10*dk; height -= cutin.astype(F)/500*1.2; del light,dark,cutin,lt,dk
    def patch(x,y,rad):
        i,j = (x-W0)*res-.5,(y-ya)*res-.5; n = int(rad*res/1000*1.6)+2
        a0,a1,b0,b1 = max(0,int(j)-n),min(H,int(j)+n+2),max(0,int(i)-n),min(W,int(i)+n+2)
        if a0>=a1 or b0>=b1: return None
        yy,xx = np.ogrid[a0:a1,b0:b1]; return (slice(a0,a1),slice(b0,b1)),(xx-i)*px,(yy-j)*px
    for x,y,a,l,w,k in scuffs:
        if not ya-l<y<yb+l: continue
        p = patch(x,y,l*1000)
        if p is None: continue
        s,u,v = p; m = np.exp(-((u*cos(a)+v*sin(a))/(l*600))**4-((v*cos(a)-u*sin(a))/(w*1000))**2)*np.clip(.6+.5*fine[s],0,1.4)
        if k>0: col[s] += (np.array((.125,.097,.072),F)-col[s])*(k*m)[...,None]
        else: col[s] *= (1+k*1.3*m)[...,None]
        gloss[s] += .09*m
    for x,y,r,d,moon,dirt in dents:
        if not ya-.02<y<yb+.02: continue
        p = patch(x,y,r)
        if p is None: continue
        s,u,v = p; q = np.exp(-((u*u+v*v)/(r*r))**2)
        if moon is not None: q = np.clip(q-np.exp(-(((u-cos(moon)*r*.55)**2+(v-sin(moon)*r*.55)**2)/(r*r))**2),0,1)
        height[s] -= (d*q).astype(F); col[s] *= (1-dirt*q)[...,None]; gloss[s] += .10*q
    for x,y,r,tone in nails:
        if not ya-.03<y<yb+.03: continue
        p = patch(x,y,r*4.2)
        if p is None: continue
        s,u,v = p; d = np.sqrt(u*u+v*v); disc = np.clip((r-d)/px+.5,0,1); halo = np.exp(-(d/(r*1.6))**2)*(.34+.30*tone)+np.exp(-(u/(r*1.1))**2-(v/(r*3.4))**2)*.30*tone      # iron stains run along the grain
        col[s] *= (1-halo)[...,None]; iron = np.array((.050,.040,.033),F)*(1+1.4*tone); col[s] += (iron-col[s])*(disc*.92)[...,None]
        gloss[s] += (.40+.15*tone-gloss[s])*disc; height[s] -= (.22+.45*tone)*disc
    for i,(x,y,r,kind) in enumerate(stains):
        if not ya-2*r<y<yb+2*r: continue
        p = patch(x,y,r*1500)
        if p is None: continue
        s,u,v = p; a = np.arctan2(v,u); d = np.sqrt(u*u+v*v)/(r*1000)/(1+.10*np.sin(3*a+i)+.07*np.sin(5*a+2*i)+.04*np.sin(9*a+i))
        if kind=='ink': k = np.clip((1-d)*8,0,1)*.72; col[s] += (np.array((.020,.021,.028),F)-col[s])*k[...,None]
        elif kind=='ring': k = np.exp(-((d-.92)/.05)**2)*.38+np.clip((.92-d)*9,0,1)*.07; col[s] *= (1-k)[...,None]; gloss[s] += .07*np.clip((1-d)*6,0,1)
        else: k = smooth(1.15-d,0,.5)*.24+.16*np.exp(-((d-1.)/.045)**2); col[s] *= 1-k[...,None]*np.array((.85,1.,1.1),F); gloss[s] += .05*smooth(1.15-d,0,.5)
    del wear,grain,sharp,edge,grime,dust,rub; on = np.clip(dist/px+.5,0,1); fill = (np.array((.012,.009,.007),F)+np.array((.030,.025,.019),F)*np.clip((.15+.55*up('seep'))*(1+.35*fine),0,1)[...,None]); col = fill*(1-on[...,None])+col*on[...,None]; gloss = .85*(1-on)+gloss*on
    height = cv2.GaussianBlur(height,(0,0),.55)
    sx += cv2.Sobel(height,cv2.CV_32F,1,0,ksize=3)/(8*px); sy += cv2.Sobel(height,cv2.CV_32F,0,1,ksize=3)/(8*px)
    bend = up('bend'); sx += .0045*bend; sy += .0030*up('sway')
    out = np.empty((H,W,3),np.uint8); out[...] = np.rint(srgb(col[...,::-1])*255)
    data = np.empty((H,W,3),np.uint8)
    data[...,2] = np.rint(np.clip(.5-.5*P.SLOPE*sx,0,1)*255); data[...,1] = np.rint(np.clip(.5-.5*P.SLOPE*sy,0,1)*255); data[...,0] = np.rint(np.clip(gloss,.16,.92)*255)
    return out,data

# Strips of 60 cm keep the script under 700 MB.
def shape(part):
    a,b = next((a,b) for n,a,b in P.FLOOR_MAPS if n==part); return a,b,round((b-a)*RES[part]),round(2*L.HALF*RES[part])
def main():
    TMP.mkdir(parents=True,exist_ok=True)
    if QUICK:
        fd = fields(); mk = marks(fd)
        paint('near',7,22,fd,mk); paint('far',0,14,fd,mk)
        return
    part,*rest = sys.argv[1:]; a,b,H,W = shape(part)
    names = [TMP/f'{part}_{k}.npy' for k in ('colour','data')]
    if rest==['pack']:
        for n in names:
            m = np.load(n,mmap_mode='r')
            f = ROOT/'assets_floor'/f'floor_{n.stem}.jpg'      # row 0 of a picture is its top, so turn it over
            cv2.imwrite(str(f),np.ascontiguousarray(m[::-1]),[cv2.IMWRITE_JPEG_QUALITY,92,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444 if 'data' in n.stem else cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420]); print(f,f.stat().st_size>>20,'MB')
        return
    fd = fields(); paint(part,*((int(rest[0]),int(rest[1])) if rest else (0,H//round(.60*RES[part])-1)),fd,marks(fd))
def paint(part,first,last,fd,mk):
    a,b,H,W = shape(part); names = [TMP/f'{part}_{k}.npy' for k in ('colour','data')]; step = round(.60*RES[part])
    for n in names:
        if not n.exists(): np.lib.format.open_memmap(n,'w+',np.uint8,(H,W,3)).flush()
    t = time.time(); lib = library(RES[part]); pick = choose(lib); print('ready',round(time.time()-t,1),'s',flush=True)
    for i in range(first,last+1):
        t = time.time(); ya = a+i*step/RES[part]; M = 6     # a margin keeps slopes and blurs seamless
        got = strip(lib,pick,fd,mk,RES[part],ya-M/RES[part],ya+(step+M)/RES[part],step+2*M)
        for n,q in zip(names,got):
            m = np.load(n,mmap_mode='r+'); m[i*step:(i+1)*step] = q[M:-M]; del m
        if i in (first,last): print(part,'strip',i,round(time.time()-t,1),'s',flush=True)
if __name__=='__main__': main()
