"""One old book built around the photo of its spine.
Millimetres here, metres in Blender. The spine faces +y, x runs across the thickness, z goes up from the shelf.
The origin is the middle of the foot, at the front of the spine. shape() needs no Blender."""
import json
import numpy as np
from functools import lru_cache
from pathlib import Path
from random import Random
ROOT=Path(__file__).resolve().parent; A=ROOT/'assets_books'

class Sheet:
    """Collects grids of quads. Each grid carries UVs, a slot and an edge-wear value."""
    def __init__(s): s.v,s.q,s.uv,s.slot,s.edge,s.at,s.n=[],[],[],[],[],[],0
    def grid(s,P,UV,slot,edge=0.,flip=False,close=False,at=None):
        m,n=P.shape[:2]; i=np.arange(m*n).reshape(m,n)+s.n
        if close: i=np.c_[i,i[:,:1]]
        q=np.stack((i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]),-1).reshape(-1,4)
        s.v.append(P.reshape(-1,3)); s.at.append((np.zeros((m*n,2)) if at is None else at.reshape(-1,2)).astype(np.float32)); s.uv.append(UV.reshape(-1,2)); s.q.append(q[:,::-1] if flip else q)
        s.slot.append(np.full(len(q),slot,np.int32)); s.edge.append(np.broadcast_to(np.asarray(edge,np.float32),(m,n)).reshape(-1)); s.n+=m*n
    def done(s): return dict(v=np.concatenate(s.v).astype(np.float32),q=np.concatenate(s.q).astype(np.int32),uv=np.concatenate(s.uv).astype(np.float32),slot=np.concatenate(s.slot),edge=np.concatenate(s.edge).astype(np.float32),at=np.concatenate(s.at))

def wave(rng,n,parts,power=1.):
    """A smooth random curve between about -1 and 1."""
    t=np.linspace(0,1,n); y=0.
    for k in range(1,parts+1): y=y+np.sin(2*np.pi*(k*t*rng.uniform(.6,1.1)+rng.random()))*rng.uniform(.5,1)/k**power
    return y/1.6

def look(a,u,v):
    """Read a map between its pixels."""
    h,w=a.shape; x,y=u*(w-1),v*(h-1); i,j=np.minimum(x.astype(int),w-2),np.minimum(y.astype(int),h-2); f,g=x-i,y-j
    return (a[j,i]*(1-f)+a[j,i+1]*f)*(1-g)+(a[j+1,i]*(1-f)+a[j+1,i+1]*f)*g

@lru_cache(None)
def rows(): return json.loads((ROOT/'spines.json').read_text())
@lru_cache(None)
def spec(i):
    """Read once for each spine. Nobody changes the result."""
    d=np.load(A/f'{i}.npz'); r=rows()[i]; rng=Random('book '+i)
    T,H=(float(k) for k in d['size']); k=r['kind']
    soft=k=='vellum'
    return dict(id=i,T=T,H=H,D=r.get('deep',H*rng.uniform(.66,.76)),round=r.get('round',T*rng.uniform(.15,.26) if not soft else T*rng.uniform(.10,.15)+1),board=r.get('board',(2.1+H*.0055)*(.55 if soft else 1)),
                square=r.get('square',rng.uniform(2.2,3.6)),lift=r.get('lift',1.),torn=r.get('torn',0. if soft or k=='cloth' or rng.random()<.45 else rng.uniform(1.,4.2)),kind=k,bands=d['bands'],relief=d['relief'],tone=d['tone'])

def shape(i,fine=.5,wide=None,start=0.):
    """fine is the size of the smallest faces on the spine, in mm. wide is the width of the photographed page edge."""
    b=spec(i); s=Sheet(); rng=np.random.default_rng(abs(hash_(i))); T,H,D,R=b['T'],b['H'],b['D'],b['round']; bt,sq=b['board'],b['square']
    # --- the back
    nu=max(14,int(T/fine/1.0)); nz=max(24,int(H/fine)); a=np.linspace(-np.pi/2,np.pi/2,nu); p=2.3
    tx=np.sign(np.sin(a))*np.abs(np.sin(a))**(2/p); x=tx*T/2; arch=-R*(1-np.abs(np.cos(a))**(2/p))
    nx=np.abs(np.sin(a))**(2-2/p)*np.sign(np.sin(a))/(T/2); ny=np.abs(np.cos(a))**(2-2/p)/R; l=np.hypot(nx,ny)+1e-9; nx,ny=nx/l,ny/l
    top=np.linspace(0,H,nz)            # distance from the head, as in the photo
    X,Z=np.meshgrid(x,top); U=np.clip(X/T+.5,.004,.996)
    d=look(b['relief'],U,Z/H)*1.15
    d=d+(np.outer(wave(rng,nz,5),wave(rng,nu,2)+1.3)*.22)
    rest=np.ones_like(Z)
    for j,(p0,p1) in enumerate(b['bands']):
        u=np.linspace(0,1,len(p0)); a0,a1=np.interp(U[0],u,p0),np.interp(U[0],u,p1); wide_=(a1-a0).mean(); half=np.maximum(.8,(wide_+.22*(a1-a0-wide_))/2); mid=(a0+a1)/2; mid=mid.mean()+.55*(mid-mid.mean())
        t=(Z-mid)/half; high=np.clip(half.mean()*.85,1.0,2.9)*b['lift']*rng.uniform(.8,1.12)
        # Pulled tight over the cord: steep flanks, a top rubbed flat, and a sharp crease on both sides.
        lean=rng.uniform(-.12,.12); q=np.abs(t+lean*(1-t*t)); body=np.where(q<1,(1-np.minimum(q,1)**2.6)**.72,0)
        shoulder=1-np.abs(tx)**7*.75; rubbed=1-.10*np.exp(-(tx/.5)**2)*rng.uniform(.4,1.6)
        d=d+np.minimum(body*high,high*rng.uniform(.86,.97))*shoulder*rubbed*(1+.05*wave(rng,nu,4))
        for sign in (-1,1): d=d-rng.uniform(.16,.34)*np.exp(-(((t-sign*1.05)*half)/.60)**2)*shoulder
    # Head and tail: a little roll where the leather turns in over the cord of the headband.
    for z0 in (Z,H-Z): d=d+.55*np.exp(-((z0-2.2)/1.5)**2)-.35*np.exp(-((z0-5.)/1.4)**2)-1.6*np.clip(1-z0/1.3,0,1)**2
    d=d*(1-.6*np.abs(tx)**12)
    low=np.zeros(nu)
    if b['torn']: low=b['torn']*np.clip(wave(rng,nu,5,.6)+.25,0,1)**1.5
    hill=np.exp(-Z/9.); Zt=H-Z-low[None]*hill+.35*(wave(rng,nu,4)[None])*np.exp(-Z/3.)
    Y=arch[None]+ny[None]*d; Xs=X+nx[None]*d
    P=np.dstack((Xs,Y,Zt)); s.grid(P[::-1],np.dstack((U,1-Z/H))[::-1],0,.0)
    # The leather turned in at the head and tail.
    for end,sg in ((0,1),(-1,-1)):
        e=P[end]; rows=[e]
        for back,down in ((.7,-.25),(1.7,.1),(2.6,1.2),(2.9,4.)):
            r=e.copy(); r[:,1]=np.maximum(e[:,1]-back*(.4+.6*ny),-R-bt); r[:,2]=e[:,2]-sg*down; r[:,0]=e[:,0]*(1-back*.35/T); rows.append(r)
        uv=np.stack([np.c_[U[end],np.full(nu,(1-k*.004) if sg>0 else k*.004)] for k in range(5)]); s.grid(np.stack(rows),uv,0,np.linspace(.8,.1,5)[:,None],flip=sg<0)
    # --- the boards, with rounded and rubbed edges and the hinge in front
    ny_=max(8,int(D/(fine*10))); y=-R*.93-np.r_[0,1.5,3,4.5,6,7.5,10,np.linspace(14,D-R*.93,ny_)]
    groove=(1.15 if b['kind']!='vellum' else 1.5)*np.exp(-((y+R*.93+4.6)/(2.1 if b['kind']!='vellum' else 2.6))**2)+.3*np.exp(-((y+R*.93)/1.5)**2)
    for side in (-1,1):
        c=min(.9,bt*.35); H0,H1=0.,H; sec=[(0,H0+c),(.3*c,H0+.3*c),(c,H0),(bt-c,H0),(bt-.3*c,H0+.3*c),(bt,H0+c)]
        zs=np.linspace(H0+c,H1-c,max(6,int(H/(fine*24)))); sec+=[(bt,z) for z in zs[1:-1]]+[(bt,H1-c),(bt-.3*c,H1-.3*c),(bt-c,H1),(c,H1),(.3*c,H1-.3*c),(0,H1-c)]+[(0,z) for z in zs[1:-1][::-1]]
        sec=np.array(sec); m=len(sec); W=wave(rng,len(y),3)*.35; rows=[]; bump=wave(rng,m,6)*.12
        for k,yy in enumerate(y):
            outx=T/2-groove[k]-sec[:,0]*np.clip(1-groove[k]/bt*.4,.5,1); near=(D+yy)/18
            bend=1.4*np.clip(1-near,0,1)**2*np.clip(np.abs(sec[:,1]/H-.5)*2-.86,0,1)/.14*rng.uniform(.4,1.2)
            rows.append(np.c_[side*(outx+W[k]*(.3 if k<7 else 1)-W[0]*.3-bend+bump*.5),np.full(m,yy)-bump*(k==len(y)-1),sec[:,1]+.22*W[k]*(sec[:,1]>H/2)])
        rows=np.array(rows); per=np.r_[0,np.cumsum(np.hypot(*np.diff(sec,axis=0).T))]; uv=np.dstack(np.broadcast_arrays(-y[:,None]/80,per[None]/80))
        e=np.clip(1-np.minimum(np.abs(sec[:,1]-H0),np.abs(sec[:,1]-H1))/2.4,0,1)*np.where(sec[:,0]<bt*.98,1,.6); s.grid(rows,uv,1,np.broadcast_to(e,(len(y),m)),flip=side>0,close=True,at=np.dstack(np.broadcast_arrays((-R*.93-y)[:,None],sec[:,1][None])))
        cap=rows[-1]; mid=cap.mean(0); s.grid(np.stack((cap,mid+(cap-mid)*.0)),np.stack((uv[-1],uv[-1]*.99)),1,.9,flip=side>0,close=True)
    # --- the page block: head, tail and fore edge from photographed edges
    w0=T/2-bt-.15; nx_=max(10,int(2*w0/(fine*1.0))); px=np.linspace(-w0,w0,nx_); front=-R*(np.abs(px/w0)**2.2)*.8-3.; fore=-(D-sq)+np.abs(1-(px/w0)**2)*min(4.,T*.07)
    leaf=wave(rng,nx_,9,.35); clump=np.where(rng.random(nx_)<.05,rng.uniform(-.9,.7,nx_),0)*min(1,2*fine)
    ys=np.linspace(0,1,max(6,int(D/(fine*12)))); ux=start+(px+w0)/(wide or 2*w0)
    # Head and tail show the sewn gatherings: each one a little round, a little higher or lower than the next, with single leaves that stand out.
    more=np.random.default_rng(int(abs(T*1000+H*7+D))); nh=max(nx_,int(2*w0/(max(fine,.5)*.55))); ph=np.linspace(-w0,w0,nh); cuts=[-w0]
    while cuts[-1]<w0: cuts.append(cuts[-1]+more.uniform(3.4,7.5)*(1. if T>16 else .7))
    cuts=np.array(cuts); at=np.clip(np.searchsorted(cuts,ph,side='right')-1,0,len(cuts)-2); t=(ph-cuts[at])/(cuts[at+1]-cuts[at])*2-1; step_=more.normal(0,.13,len(cuts))[at]
    # Stronger steps look like corrugated card. Real page tops are nearly flat.
    head_=step_-.16*np.abs(t)**3+.07*more.normal(0,1,nh)+np.where(more.random(nh)<.02,more.uniform(.15,.6,nh),0); hu=start+(ph+w0)/(wide or 2*w0)
    fr,fo=np.interp(ph,px,front),np.interp(ph,px,fore)
    for z,sg in ((H-sq,1),(sq,-1)):
        Yb=fr[None]+(fo-fr)[None]*ys[:,None]; Zb=z+sg*(head_[None]*(1+.35*wave(more,len(ys),2)[:,None])+.5*wave(more,len(ys),2,.8)[:,None]*np.interp(ph,px,leaf)[None])
        s.grid(np.dstack((np.broadcast_to(ph,Yb.shape),Yb,Zb)),np.dstack((np.broadcast_to(hu,Yb.shape),np.broadcast_to(ys[:,None],Yb.shape))),2,(ys[:,None]*0+.5),flip=sg>0)
        # The headband: linen thread sewn over a cord behind the turned-in leather. Many are gone on books this old.
        if fine<=1.5 and T>14 and more.random()<.8:
            a=np.linspace(-.5,np.pi+.3,7); r=min(1.5,sq*.55); knots=.10*np.sin(ph*2*np.pi/1.15)
            Y=fr[None]-1.1-(r+knots[None])*np.cos(a)[:,None]; Z=z+sg*(-.2+(r+knots[None])*np.sin(a)[:,None]*1.15)
            s.grid(np.dstack((np.broadcast_to(ph*.985,Y.shape),Y,Z)),np.dstack((np.broadcast_to(hu,Y.shape),np.broadcast_to(.02+a[:,None]*.004,Y.shape))),2,.25,flip=sg>0)
    zz=np.linspace(sq,H-sq,max(8,int(H/(fine*8)))); Yf=(fore+.5*leaf*.6+clump*.6)[None]*np.ones((len(zz),1))+.35*wave(rng,len(zz),3)[:,None]
    s.grid(np.dstack((np.broadcast_to(px,Yf.shape),Yf,np.broadcast_to(zz[:,None],Yf.shape))),np.dstack((np.broadcast_to(ux,Yf.shape),np.broadcast_to(zz[:,None]/H,Yf.shape))),2,0.,flip=False)
    # Old books sag. The back leans to one side, the block hangs forward a little, and the boards are no longer flat.
    g=s.done(); v=g['v']; z=v[:,2]/H; y_=np.clip(-v[:,1]/D,0,1); cock,belly,roll=np.clip(rng.normal(0,1.2),-1.8,1.8)*min(1.3,T/22),np.clip(rng.normal(0,.8),-1.2,1.2)*min(1.,T/24),rng.normal(0,1.)*min(1.5,T/20)
    v[:,0]+=cock*(z-.5)*(1-y_*.7)*1.6+belly*np.sin(np.pi*z)*(1-.6*y_)+roll*np.sin(np.pi*y_)*(.4+z); v[:,2]-=np.clip(rng.uniform(.2,1.6)*T/30,0,2.2)*y_**2*z; g['v']=v.astype(np.float32); return b,g

def hash_(i): import zlib; return zlib.crc32(i.encode())

# ------------------------------------------------------------------ Blender
def dusty(s,colour,amount=1.):
    """Grey dust that lies on everything that faces up."""
    geo=s.node('NewGeometry'); xyz=s.node('SeparateXYZ'); s.plug(xyz,0,geo.outputs['True Normal']); up=s.smooth(xyz.outputs[2],.35,.95)
    n=s.smooth(s.noise(geo.outputs['Position'],160.,4.,.62),.30,.62); t=s.mul(s.mul(up,n),.55*amount); return s.mix(colour,(.235,.205,.165,1),t),t

def own_look(s,colour,by=.28):
    """The same photo on two books: each copy gets its own brightness, and leans to red or to yellow."""
    r=s.node('ObjectInfo').outputs['Random']; c=s.tone(colour,s.line(r,2*by,1.02-by)); f=s.op('FRACT',s.mul(r,13.7)); g=s.op('FRACT',s.mul(r,5.3))
    c=s.mix(c,s.mix(c,(.97,1.,.90,1),1.,'MULTIPLY'),f); return s.mix(c,s.mix(c,(1.04,.90,.86,1),1.,'MULTIPLY'),s.mul(g,.8))

def worn_index(rub,smooth):
    """Two numbers in one object index: how much gold is rubbed off, and how even the leather is. 0 leaves the photo as it is."""
    return int(round(min(.99,rub)*100))+100*int(round(min(.9,smooth)*10))

def worn(s):
    n=s.line(s.node('ObjectInfo').outputs['Object Index'],.01,.0005); rub=s.op('FRACT',n); return rub,s.mul(s.op('SUBTRACT',n,rub),.1)

def dyed(s,c,tone,smooth):
    """The object colour turns one photo into many hides: alpha is how much of its own colour stays, rgb multiplies. White leaves the photo as it is.
    tone is the mean of the photo. An even hide keeps less of the photo's light and dark."""
    c=s.mix(c,(*map(float,tone),1.),smooth); o=s.node('ObjectInfo').outputs; g=s.node('RGBToBW'); s.plug(g,0,c); return s.mix(s.mix(g.outputs[0],c,o['Alpha']),o['Color'],1.,'MULTIPLY')

def rubbed(s,c,kind,t):
    """Edges, bands and corners: worn leather is up to twice as light as the rest, never the same cream on every hide."""
    return s.mix(c,s.mix(s.tone(c,(1.75,1.7,1.6,1.) if kind!='vellum' else (.80,.76,.70,1.)),(.30,.19,.10,1),.05),t)

def skin(i,kind,copy=''):
    from shade import Shade
    s=Shade('Skin '+i+copy); uv=s.node('TexCoord').outputs['UV']; c=s.photo(A/f'{i}_c{copy}.png',uv,True); q=s.node('SeparateXYZ'); s.plug(q,0,s.photo(A/f'{i}_d{copy}.png',uv)); h,rough,gold=q.outputs; rub,smooth=worn(s); gold=s.mul(gold,s.line(rub,-1.,1.))
    c=own_look(s,c,.10 if i[:2] in ('br','sk') else .22); c=dyed(s,c,spec(i)['tone'],smooth); edge=s.node('Attribute',attribute_name='edge').outputs['Fac']; c=rubbed(s,c,kind,s.mul(edge,.7)); c,dust=dusty(s,c,.8)
    c=s.mix(c,(.50,.33,.13,1),s.mul(gold,.72)); n=s.bump(h,.00040,1.); rough=s.add(rough,s.add(s.mul(dust,.4),s.mul(edge,.12))); gilt=s.mul(gold,.85); dry=kind not in ('vellum','cloth')
    rough=s.op('MAXIMUM',s.mul(rough,s.line(gold,-.25,.96)),.35)
    if dry: rough=s.line(rough,.45,.52)       # old calf is dry. With any shine the low sun behind the walker mirrors in it, and dark leather looks like silver.
    return s.surface(s.principled(c,rough,n,Metallic=gilt,Specular_IOR_Level=.10 if dry else .5 if kind=='vellum' else .40))

def tooled(s,i,c,rough):
    """What large covers have and flat colour lacks: a pressed frame, a darker rim, handling marks and scratches. Millimetres on the board."""
    b=spec(i); rng=Random('frame '+i); q=s.node('SeparateXYZ'); s.plug(q,0,s.node('UVMap',uv_map='Board').outputs['UV']); x,z=q.outputs[0],q.outputs[1]; D=b['D']-b['round']*.93; H=b['H']
    near=s.op('MINIMUM',s.op('MINIMUM',s.op('SUBTRACT',x,7.),s.line(x,-1.,D)),s.op('MINIMUM',z,s.line(z,-1.,H)))
    line=lambda at,w: s.smooth(s.op('ABSOLUTE',s.op('SUBTRACT',near,at)),w*.4,w,1.,0.)
    a=rng.uniform(4,8); press=s.op('MAXIMUM',line(a,.6),line(a+rng.uniform(1.8,3.2),.55)); 
    if rng.random()<.45: press=s.op('MAXIMUM',press,line(a+rng.uniform(16,30),.7))
    press=s.mul(press,0. if b['kind'] in ('vellum','cloth') else 1.); p=s.node('NewGeometry').outputs['Position']; own=s.node('ObjectInfo').outputs['Random']; shift=s.node('CombineXYZ')
    for k,m in enumerate((13.,29.,47.)): s.plug(shift,k,s.mul(own,m))
    p=s.shift(p,shift.outputs[0])
    c=s.tone(c,s.smooth(near,0.,rng.uniform(14,34),rng.uniform(.45,.65) if b['kind']!='vellum' else rng.uniform(.70,.85),1.)); c=s.tone(c,s.smooth(s.noise(p,9.,5.,.66,.4),.30,.70,*((.55,1.30) if b['kind']!='vellum' else (.80,1.12)))); c=s.tone(c,s.line(press,-.62,1.))
    scratch=s.mul(s.smooth(s.noise(s.stretch(p,(30.,900.,60.)),1.,3.,.6),.655,.70),s.smooth(s.noise(p,14.,3.,.6),.5,.62)); c=rubbed(s,c,b['kind'],s.mul(scratch,.8))
    return c,s.add(rough,s.add(s.mul(scratch,.2),s.mul(s.smooth(s.noise(p,17.,4.,.6),.35,.7),.16))),press

BOARDS=json.loads((A/'boards.json').read_text()) if (A/'boards.json').exists() else {}     # mean brightness of each cover photo, linear
def leather(i,kind):
    """The covers, as bright as their own spine. Where a tall book stands beside short ones its bare side shows, and a black side reads as a hole. So a little dust lies on every one."""
    from shade import Shade
    s=Shade('Board '+i); uv=s.node('TexCoord').outputs['UV']; c=s.photo(A/f'{i}_bc.jpg',uv,True); q=s.node('SeparateXYZ'); s.plug(q,0,s.photo(A/f'{i}_bd.png',uv)); h,rough,_=q.outputs
    b=spec(i); mean=float(.2126*b['tone'][0]+.7152*b['tone'][1]+.0722*b['tone'][2]); lift=min(6.,max(.4,mean/max(.004,BOARDS.get(i,mean)))); c=s.tone(c,(lift,lift,lift,1.)); c=dyed(s,own_look(s,c,.18),b['tone'],worn(s)[1]); c=s.mix(c,(.105,.074,.048,1),.12 if kind!='vellum' else 0.); p=s.node('NewGeometry').outputs['Position']; c=s.tone(c,s.smooth(s.noise(p,24.,4.,.62),.3,.7,.72,1.2)); edge=s.node('Attribute',attribute_name='edge').outputs['Fac']
    c,rough,press=tooled(s,i,c,rough); rub=s.mul(s.smooth(s.add(edge,s.mul(s.noise(p,420.,4.,.7),.8)),.75,1.25),.8); c=rubbed(s,c,kind,rub); c,dust=dusty(s,c,.7)
    return s.surface(s.principled(c,s.add(rough,s.add(s.mul(rub,.2),s.mul(dust,.4))),s.bump(s.add(h,s.mul(press,-1.1)),.0004,1.),Specular_IOR_Level=.4))

def pages(name,tone=(1,1,1,1)):
    from shade import Shade
    s=Shade('Pages '+name); uv=s.node('TexCoord').outputs['UV']; c=s.photo(A/f'{name}_c.jpg',uv,True); h=s.photo(A/f'{name}_h.png',uv); c=own_look(s,s.mix(c,tone,1.,'MULTIPLY'),.14)
    # Every third or fourth book has edges sprinkled with red or brown, some faint, some strong.
    r=s.node('ObjectInfo').outputs['Random']; w=s.op('FRACT',s.mul(r,31.7)); at=s.node('TexCoord').outputs['Object']; dots=s.smooth(s.noise(at,620.,2.,.5),.57,.64); c=s.mix(c,s.mix(c,(.30,.075,.045,1),.8),s.mul(dots,s.smooth(w,.66,.82)))
    top=s.node('Attribute',attribute_name='edge').outputs['Fac']; p=s.node('NewGeometry').outputs['Position']; c=s.tone(c,s.line(s.mul(top,s.smooth(s.noise(p,55.,4.,.65),.28,.7)),-.75,1.)); c,dust=dusty(s,c,1.25)
    return s.surface(s.principled(c,.86,s.bump(h,.0005,1.),Specular_IOR_Level=.22))

def slip():
    """A strip of old paper that marks a page."""
    from shade import Shade
    s=Shade('Paper slip'); r=s.node('ObjectInfo').outputs['Random']; p=s.node('NewGeometry').outputs['Position']; c=s.mix((.62,.53,.38,1),(.44,.32,.19,1),r)
    return s.surface(s.principled(s.tone(c,s.smooth(s.noise(p,90.,4.,.6),.3,.7,.78,1.08)),.85,s.bump(s.noise(p,260.,3.,.6),.0003,.6),Specular_IOR_Level=.25))

def slip_mesh(rng,material):
    """In millimetres like the books. The foot sits 30 mm down between the pages."""
    w,up=rng.uniform(7,15),rng.uniform(9,34); n=9; z=np.linspace(-30,up,n); t=np.clip(z/up,0,1); bend,curl=rng.uniform(-7,7),rng.uniform(-9,3); y=np.linspace(-w/2,w/2,4); s=Sheet()
    P=np.dstack((np.repeat((bend*t**2)[:,None],4,1)+.4*np.sin(y/w*3)[None]*t[:,None],y[None]+(curl*t**2)[:,None],z[:,None]-np.abs(bend)*.25*(t**2)[:,None]+(t[:,None]>.99)*rng.uniform(-1.5,1.5)*y[None]/w))
    s.grid(P,P[...,1:]*.01,0); return to_mesh('Slip',s.done(),[material])

TILES=(12,8)     # labels in assets_books/labels.jpg, across and down
# The leather of each title piece in assets_books/titles.jpg, row by row: red, black, green, tan.
TITLES='rrrbrrbtrbrtbbbbgbtbbrrbrrtgttgrrtrbrgbrrrrbrrtrbtrbrrrtbrbrrtbrgtrrbgrbgbbrgbtrrbbbtrtrrtgrgtrg'
def label_mesh(i,b,material,title=False,colour='',at=None):
    """A paper label glued low on the spine. It follows the round back and lies just above the leather.
    A title piece can have a colour (a letter from TITLES) and a place, top and bottom as parts of the height."""
    rng=Random('label '+i); T,H,R=b['T'],b['H'],b['round']; w=min(T*.74,rng.uniform(17,25)); low=max([float(np.mean(q[1])) for q in b['bands']]+[H*.80]); room=H-low; h=min(rng.uniform(19,28),max(14.,room-6.)); z0=min(max(3.,(room-h)/2),rng.uniform(5,12))
    if T<11: return None
    if title:
        # The leather title piece fills the second field from the top, almost from joint to joint.
        q=[(float(np.mean(e[0])),float(np.mean(e[1]))) for e in b['bands']]; p0,p1=(q[0][1],q[1][0]) if len(q)>1 and 14<q[1][0]-q[0][1]<70 else (H*.15,H*.15+min(34.,H*.16)); p0,p1=(at[0]*H,at[1]*H) if at else (p0,p1); h=p1-p0-1.4; z0=H-p1+.7; w=T*rng.uniform(.88,.93); rng=Random(f'title {i} {at}')
    x=np.linspace(-w/2,w/2,9)+rng.uniform(-.02,.02)*T*(not title); z=np.linspace(z0,z0+h,5); p=2.3; q=np.clip(np.abs(2*x/T),0,1)**(p/2); y=-R*(1-np.sqrt(1-q*q)**(2/p))
    X,Z=np.meshgrid(x,z); d=look(b['relief'],np.clip(X/T+.5,.004,.996),1-Z/H)*1.15; Y=y[None]+np.maximum(d,np.median(d))+(.45 if title else .75); tilt=rng.uniform(-.05,.05)*(.2 if title else 1.); Z=Z+tilt*X
    n=rng.choice([j for j,k in enumerate(TITLES) if k==colour]) if colour else int(rng.random()*TILES[0]*TILES[1]); u=(n%TILES[0]+np.linspace(.03,.97,9))/TILES[0]; v=1-(n//TILES[0]+1-np.linspace(.03,.97,5))/TILES[1]; U,V=np.meshgrid(u,v)
    s=Sheet(); s.grid(np.dstack((X,Y,Z)),np.dstack((U,V)),0,flip=False); return to_mesh('Label '+i,s.done(),[material])

def title():
    from shade import Shade
    s=Shade('Title label'); c=s.photo(A/'titles.jpg',s.node('TexCoord').outputs['UV'],True); r=s.node('ObjectInfo').outputs['Random']
    return s.surface(s.principled(s.tone(c,s.line(r,.6,.65)),.5,Specular_IOR_Level=.4))

def label():
    from shade import Shade
    s=Shade('Shelf label'); c=s.photo(A/'labels.jpg',s.node('TexCoord').outputs['UV'],True); r=s.node('ObjectInfo').outputs['Random']; c=s.tone(c,s.line(r,.55,.50)); f=s.op('FRACT',s.mul(r,7.7)); c=s.mix(c,s.mix(c,(.95,.78,.55,1),1.,'MULTIPLY'),f)
    return s.surface(s.principled(c,.8,Specular_IOR_Level=.25))

def to_mesh(name,g,slots):
    import bpy
    me=bpy.data.meshes.new(name); n=len(g['q']); me.vertices.add(len(g['v'])); me.vertices.foreach_set('co',(g['v']*.001).ravel()); me.loops.add(4*n); me.loops.foreach_set('vertex_index',g['q'].ravel()); me.polygons.add(n)
    me.polygons.foreach_set('loop_start',np.arange(0,4*n,4)); me.polygons.foreach_set('material_index',g['slot']); me.polygons.foreach_set('use_smooth',np.ones(n,bool))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',g['uv'][g['q'].ravel()].ravel()); me.uv_layers.new(name='Board').data.foreach_set('uv',g['at'][g['q'].ravel()].ravel()); me.attributes.new('edge','FLOAT','POINT').data.foreach_set('value',g['edge'])
    for m in slots: me.materials.append(m)
    me.update(calc_edges=True); return me
