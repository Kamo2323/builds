"""How a sound reaches the walker's ears in this hall. All sizes come from layout.py.
Direct sound and first echoes: mirror images of the source behind each wall, for the place where he stands at that moment.
Late echo: noise that dies away as fast as Sabine's formula says for this volume, with the full bookcases taking most of it.
The echo is calculated, not recorded. Everything that goes into it is a real recording."""
import numpy as np
from scipy.fft import next_fast_len,rfft,irfft,rfftfreq
SR=48000; C=343.; HEAD=.0875
POINTS=np.log2([62.,125.,500.,2000.,8000.,16000.])
# How much each surface swallows at the six frequencies above.
SWALLOW=dict(stone=(.10,.08,.05,.05,.08,.12),glass=(.30,.25,.10,.05,.05,.08),ceiling=(.20,.18,.12,.11,.16,.22),floor=(.16,.14,.09,.08,.11,.15),books=(.22,.30,.42,.48,.58,.65))
AIR=(0.,0.,.0006,.0024,.024,.06)          # per metre, at 50 % humidity
def bands(v,f): return np.interp(np.log2(np.maximum(f,20.)),POINTS,np.asarray(v,float))
class Hall:
    def __init__(s,L):
        s.L=L; s.W=2*L.HALF; s.half=L.CASE_DEPTH/2
        n=len(L.ROWS); run=L.HALF-.385-L.AISLE; high=L.LEVELS[-1]+.45
        books=n*2*2*run*high; ends=n*2*high*L.CASE_DEPTH; vol=s.W*L.LENGTH*L.HEIGHT-n*2*run*L.CASE_DEPTH*high
        plan=s.W*L.LENGTH; walls=2*(s.W+L.LENGTH)*L.HEIGHT; a=lambda k: np.array(SWALLOW[k])
        area=plan*a('ceiling')+(plan-n*2*run*L.CASE_DEPTH)*a('floor')+walls*(.72*a('stone')+.28*a('glass'))+books*a('books')+ends*a('ceiling')+4*np.array(AIR)*vol
        s.rt=.161*vol/area; s.late=1/(.00325*vol/s.rt)   # late energy against the direct sound at one metre
        s.tails=[s.tail(k) for k in range(5)]
    def tail(s,k,length=2.2):
        """Two unlike channels of noise. Each frequency dies away at its own rate, after the first separate echoes."""
        rng=np.random.default_rng(100+k); n=int(length*SR); t=np.arange(n)/SR; out=np.zeros((2,n)); f=rfftfreq(n,1/SR); edges=(0,90,250,1000,4000,11000,24001)
        for b,rt in enumerate(s.rt):
            lo,hi=edges[b:b+2]; m=1/(1+(np.maximum(f,1)/hi)**12)*(1/(1+(lo/np.maximum(f,1))**12) if lo else 1)
            nz=irfft(rfft(rng.standard_normal((2,n)))*m,n); nz/=np.sqrt((nz**2).mean())
            e=10**(-3*t/rt)*np.clip((t-.018)/.04,0,1); nz*=e; nz*=np.sqrt(s.late[b]*(m**2).mean()/((e**2).sum()/SR)/SR); out+=nz
        return out
    def bay(s,p):
        """The two book fronts to the south and north of a place between the cases, or nothing in the aisle."""
        L=s.L
        if abs(p[0])<L.AISLE: return None
        lo=max([y+s.half for y in L.ROWS if y<p[1]],default=0.); hi=min([y-s.half for y in L.ROWS if y>p[1]],default=L.LENGTH); return lo,hi
    def paths(s,src,ear):
        """Mirror images: place, how much each frequency keeps, how open the way is."""
        L=s.L; x,y,z=src; H=L.HALF; k=lambda m: np.sqrt(1-np.array(SWALLOW[m])); one=np.ones(6); a,b=s.bay(src),s.bay(ear); inside=a is not None and a==b and a[1]-a[0]<4
        far=.35 if inside else 1.; out=[((x,y,z),one,1.)]
        if z>.15: out.append(((x,y,-z),k('floor'),1.))
        out.append(((x,y,2*L.HEIGHT-z),k('ceiling'),.8))
        south=k('stone')*.45+k('glass')*.55
        if not inside or a[0]==0: out.append(((x,-y,z),south,.95)); out.append(((x,-y,2*L.HEIGHT-z),south*k('ceiling'),.7))
        out.append(((x,2*L.LENGTH-y,z),south,.6 if not inside else .15))
        out.append(((-2*H-x,y,z),k('stone'),.6*far if x>-1.65 else .9)); out.append(((2*H-x,y,z),k('stone'),.6*far if x<1.65 else .9))
        if inside:
            lo,hi=a
            for q,w in (((x,2*lo-y,z),.85),((x,2*hi-y,z),.85),((x,2*(hi-lo)+y,z),.6),((x,y-2*(hi-lo),z),.6)): out.append((q,k('books')**(1 if w>.7 else 2),w))
        elif y>L.ROWS[0]-1.6:      # the aisle: ends of the oak cases, with gaps between them
            for e in (-1,1): out.append(((2*e*L.AISLE-x,y,z),k('ceiling'),.30))
        return out
    def ears(s,q,ear,yaw,f):
        """Delay and shadow of the head for one arriving sound. Returns left, right."""
        d=np.subtract(q,ear); r=max(.30,float(np.linalg.norm(d))); a=np.radians(yaw); side=float(d[0]*np.cos(a)-d[1]*np.sin(a))/r; front=float(d[0]*np.sin(a)+d[1]*np.cos(a))/r; side=float(np.clip(side,-1,1))
        ramp=np.clip(np.log2(np.maximum(f,20)/300)/4.3,0,1); lag=HEAD/C*(np.arcsin(abs(side))+abs(side)); back=-2.5*max(0,-front); base=np.exp(-r*bands(AIR,f)*.5)/r; res=[]
        for sgn in (-1,1):
            t=sgn*side; g=(2.5*t if t>0 else 10*t)+back; res.append(base*10**(g*ramp/20)*np.exp(-2j*np.pi*f*((r/C)+(lag if t<0 else 0))))
        return res
    def place(s,x,src,ear,yaw,k=0,wet=1.):
        """One short recording at one place, as he hears it at that moment. Level 1 means one metre away."""
        n=next_fast_len(len(x)+len(s.tails[0][0])); f=rfftfreq(n,1/SR); X=rfft(x,n); H=[0,0]
        for q,keep,open_ in s.paths(src,ear):
            e=s.ears(q,ear,yaw,f); m=bands(keep,f)*open_; H[0]=H[0]+e[0]*m; H[1]=H[1]+e[1]*m
        T=s.tails[k%len(s.tails)]; return np.stack([irfft(X*(H[c]+wet*rfft(T[c],n)),n) for c in (0,1)])
