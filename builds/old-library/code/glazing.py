"""Leaded glass and the stone that holds it.

Every window is made in its own frame: x along the wall, y into the hall, z up, glass at y=0.
Each pane is a real slab with its own tilt, wedge, tint and dirt. The UV map of a pane holds the
distance to its nearest edge in decimetres and one random number for the whole pane.
"""
from math import cos, sin, pi, tau, hypot, ceil
from pathlib import Path
from random import Random
import numpy as np

PHOTOS = Path(__file__).resolve().parent/'assets_windows'
STONE_TONE = (1.20,1.48,2.05)          # turns the yellow of the photographed rock into grey limestone

# ---------------------------------------------------------------- mesh writer


class Shape:
    """A mesh under construction. Every corner has a UV, every polygon a material name."""
    def __init__(self):
        self.v,self.uv,self.f,self.keys,self.n = [],[],[],[],0

    def add(self, key, verts, faces, uv=None):
        verts = np.asarray(verts,np.float64).reshape(-1,3)
        faces = np.asarray(faces,np.int64)
        self.v.append(verts)
        self.uv.append(np.zeros((len(verts),2)) if uv is None else np.asarray(uv,np.float64).reshape(-1,2))
        self.f.append(faces+self.n)
        self.keys.append((key,len(faces)))
        self.n += len(verts)

    def mesh(self, name, finish, smooth=()):
        import bpy
        m = bpy.data.meshes.new(name)
        faces = [q for block in self.f for q in block.tolist()]
        m.from_pydata(np.concatenate(self.v).tolist(),[],faces)
        names = list(dict.fromkeys(k for k,_ in self.keys))
        for k in names:
            m.materials.append(finish(k))
        m.polygons.foreach_set('material_index',[i for k,n in self.keys for i in [names.index(k)]*n])
        m.polygons.foreach_set('use_smooth',[s for k,n in self.keys for s in [k in smooth]*n])
        layer = m.uv_layers.new(name='UVMap').data
        flat = np.concatenate(self.uv)[np.concatenate([b.ravel() for b in self.f])]
        if hasattr(layer,'foreach_set'):
            layer.foreach_set('uv',flat.astype(np.float32).ravel())
        else:
            for corner,value in zip(layer,flat.tolist()):
                corner.uv = value
        m.update()
        return m


def put(name, mesh, at=(0,0,0), turn=0., size=1.):
    import bpy
    o = bpy.data.objects.new(name,mesh)
    o.location,o.rotation_euler,o.scale = at,(0.,0.,turn),(size,)*3
    bpy.context.scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- noise in space, for carving

def lattice(p, seed):
    """Smooth random values between -1 and 1 at the points p."""
    base = np.floor(p).astype(np.int64)
    t = p-base
    t = t*t*(3-2*t)
    out = np.zeros(len(p))
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                h = ((base[:,0]+dx)*374761393+(base[:,1]+dy)*668265263+(base[:,2]+dz)*1274126177+seed*974711) & 0xffffffff
                h = ((h ^ (h>>13))*1274126177) & 0xffffffff
                w = ((h ^ (h>>16)) & 0xffff)/32767.5-1.
                out += w*(t[:,0] if dx else 1-t[:,0])*(t[:,1] if dy else 1-t[:,1])*(t[:,2] if dz else 1-t[:,2])
    return out


def rough(p, scale, seed, octaves=3):
    return sum(lattice(p*scale*2.03**k,seed+k)*.55**k for k in range(octaves))


# ---------------------------------------------------------------- flat polygons, for panes

def clip(poly, region):
    """The part of a polygon inside a convex, counterclockwise region."""
    for (ax,az),(bx,bz) in zip(region,region[1:]+region[:1]):
        side = [(bx-ax)*(z-az)-(bz-az)*(x-ax) for x,z in poly]
        out = []
        for i,(p,d) in enumerate(zip(poly,side)):
            q,e = poly[(i+1)%len(poly)],side[(i+1)%len(poly)]
            if d>=0:
                out.append(p)
            if (d>0)!=(e>0) and abs(d-e)>1e-12:
                t = d/(d-e)
                out.append((p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t))
        poly = out
        if len(poly)<3:
            return []
    clean = [p for i,p in enumerate(poly) if hypot(p[0]-poly[i-1][0],p[1]-poly[i-1][1])>.0016]
    return clean if len(clean)>2 else []


def area(poly):
    return .5*sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))


def cut(p, q, region):
    """The part of the line p to q inside the region, or None."""
    lo,hi = 0.,1.
    for (ax,az),(bx,bz) in zip(region,region[1:]+region[:1]):
        d = (bx-ax)*(p[1]-az)-(bz-az)*(p[0]-ax)
        e = (bx-ax)*(q[1]-az)-(bz-az)*(q[0]-ax)
        if d<0 and e<0:
            return None
        if d<0:
            lo = max(lo,d/(d-e))
        elif e<0:
            hi = min(hi,d/(d-e))
    if hi-lo<1e-4:
        return None
    at = lambda t: (p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t)
    return at(lo),at(hi)


# ---------------------------------------------------------------- glass and lead

def pane(out, key, poly, rng, close):
    """One slab. Both faces are true planes, a fraction of a degree apart, as in blown glass."""
    n = len(poly)
    cx,cz = sum(p[0] for p in poly)/n,sum(p[1] for p in poly)/n
    reach = min(abs((b[0]-a[0])*(cz-a[1])-(b[1]-a[1])*(cx-a[0]))/max(1e-9,hypot(b[0]-a[0],b[1]-a[1]))
                for a,b in zip(poly,poly[1:]+poly[:1]))
    tx,tz = rng.gauss(0,.011),rng.gauss(0,.011)
    wide = .0100 if rng.random()<.7 else .0200
    wx,wz = rng.gauss(0,wide),rng.gauss(0,wide)
    ident = rng.random()
    half = rng.uniform(.0010,.0015)
    # Dirt sinks to the lowest corner of a pane. The first UV value counts from there, so the upper leads stay clean.
    bottom,top = min(p[1] for p in poly),max(p[1] for p in poly)
    def start(z):
        q = 2*(z-bottom)/max(top-bottom,1e-6)-1
        return .034*q if q>0 else .046*q
    pts,uv = [],[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        pts += [(cx,cz),a,b]
        uv += [(reach*10+start(cz),ident),(start(a[1]),ident),(start(b[1]),ident)]
    inner = [(x,half+(x-cx)*(tx+wx)+(z-cz)*(tz+wz),z) for x,z in pts]
    outer = [(x,-half+(x-cx)*tx+(z-cz)*tz,z) for x,z in pts]
    # The polygon runs counterclockwise in x and z, which faces outdoors.
    fan = [(3*k,3*k+1,3*k+2) for k in range(n)]
    out.add(key,outer,fan,uv)
    out.add(key,inner,[f[::-1] for f in fan],uv)


CLOSE = ((-.5,.0013),(-.45,.0030),(-.24,.0040),(0.,.0043),(.24,.0040),(.45,.0030),(.5,.0013))
FAR = ((-.5,.0013),(-.36,.0040),(.36,.0040),(.5,.0013))


def came(out, line, width, rng, close, faces=(1,-1)):
    """A lead strip dressed by hand along a line of points: slightly crooked, of uneven width."""
    line = np.asarray(line,float)
    step = .013 if close else .09
    pts = []
    for a,b in zip(line[:-1],line[1:]):
        k = max(1,ceil(np.linalg.norm(b-a)/step))
        pts.append(a+(b-a)*np.arange(k)[:,None]/k)
    pts = np.concatenate(pts+[line[-1:]])
    m = len(pts)
    run = np.concatenate(([0.],np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))))
    along = np.gradient(pts,axis=0)
    along /= np.linalg.norm(along,axis=1)[:,None]
    side = np.stack((-along[:,1],along[:,0]),1)
    seed = rng.randrange(1<<20)
    walk = np.stack((run*23,np.full(m,.37),np.full(m,seed%977*1.31)),1)
    wob = lattice(walk,seed)*.0010*close
    width = width*(rng.uniform(.86,1.24) if close else 1.)
    wid = width*(1+(.12*lattice(walk*1.7+9,seed+1)+.10*lattice(walk*.35+3,seed+2))*close)
    high = 1+.13*lattice(walk*2.3+5,seed+3)*close
    prof = CLOSE if close else FAR
    n = len(prof)
    for s in faces:
        x = pts[:,None,0]+side[:,None,0]*(wob[:,None]+np.array([p for p,_ in prof])*wid[:,None])
        z = pts[:,None,1]+side[:,None,1]*(wob[:,None]+np.array([p for p,_ in prof])*wid[:,None])
        y = np.broadcast_to(s*np.array([q for _,q in prof])*high[:,None],x.shape)
        i,k = np.meshgrid(np.arange(m-1),np.arange(n-1),indexing='ij')
        a = (i*n+k).ravel()
        quad = np.stack((a,a+n,a+n+1,a+1),1)
        uv = np.stack((np.repeat(run,n),np.tile([p*width for p,_ in prof],m)),1)
        out.add('lead',np.stack((x,y,z),2),quad if s<0 else quad[:,::-1],uv)


def solder(out, x, z, r, rng, faces=(1,)):
    """A flat, uneven drop where the strips cross."""
    k = 11
    lean = rng.uniform(0,tau)
    rim = [r*(1+.13*sin(2*q*tau/k+lean)+rng.uniform(-.07,.07)) for q in range(k)]
    for s in faces:
        pts = [(x+rng.uniform(-.0008,.0008),s*.0062,z)]
        for f,y in ((.55,.0058),(.88,.0044),(1.,.0026)):
            pts += [(x+cos(q*tau/k)*rim[q]*f,s*y,z+sin(q*tau/k)*rim[q]*f) for q in range(k)]
        # Counterclockwise in x and z faces outdoors, so the indoor side runs the other way.
        fan = [(0,1+q,1+(q+1)%k) for q in range(k)]
        ring = [(1+j*k+q,1+(j+1)*k+q,1+(j+1)*k+(q+1)%k,1+j*k+(q+1)%k) for j in range(2) for q in range(k)]
        flip = (lambda f: f) if s<0 else (lambda f: f[::-1])
        uv = [(p[0],p[2]) for p in pts]
        out.add('solder',pts,[flip(f) for f in fan],uv)
        out.add('solder',pts,[flip(f) for f in ring],uv)


def tube(out, key, pts, r, n=7):
    """A round wire or bar through the given points. r may change along it."""
    pts = np.asarray(pts,float)
    m = len(pts)
    r = np.broadcast_to(np.asarray(r,float),(m,))
    t = np.gradient(pts,axis=0)
    t /= np.linalg.norm(t,axis=1)[:,None]
    ref = np.array((0.,1.,0.)) if abs(t[:,1]).mean()<.7 else np.array((1.,0.,0.))
    u = np.cross(t,ref)
    u /= np.linalg.norm(u,axis=1)[:,None]
    v = np.cross(t,u)
    a = np.arange(n)*tau/n
    ring = pts[:,None]+r[:,None,None]*(u[:,None]*np.cos(a)[None,:,None]+v[:,None]*np.sin(a)[None,:,None])
    i,k = np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij')
    k2 = (k+1)%n
    quad = np.stack((i*n+k,i*n+k2,(i+1)*n+k2,(i+1)*n+k),-1).reshape(-1,4)
    run = np.concatenate(([0.],np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))))
    out.add(key,ring,quad,np.stack((np.repeat(run,n),np.tile(a*r.mean(),m)),1))
    out.add(key,ring[[0,-1]].reshape(-1,3),[tuple(range(n))[::-1],tuple(range(n,2*n))],np.zeros((2*n,2)))


CLEAR = ('glass0','glass1','glass2','glass3')


def leaded(out, region, cx, z0, dx, dz, rng, close, border=0., colour=.03, kinds=CLEAR, bars=2, stanchions=()):
    """Diamond panes in lead for one light. region is convex and counterclockwise."""
    xs,zs = [p[0] for p in region],[p[1] for p in region]
    inner = region
    if border:
        inner = clip(region,[(min(xs)+border,min(zs)+border),(max(xs)-border,min(zs)+border),
                             (max(xs)-border,max(zs)),(min(xs)+border,max(zs))])
    a0,a1 = min(p[0] for p in inner),max(p[0] for p in inner)
    b0,b1 = min(p[1] for p in inner),max(p[1] for p in inner)
    begin,span = len(out.v),dz*max(bars,1)
    moved = {}
    def node(s,t):
        if (s,t) not in moved:
            k = .0043 if close else .0016
            moved[s,t] = (cx+dx*(s+t)/2+rng.uniform(-k,k),z0+dz*(s-t)/2+rng.uniform(-k,k))
        return moved[s,t]
    top = ceil((a1-a0)/dx+(b1-b0)/dz)+3
    s0,t0 = round((a0-cx)/dx+(b0-z0)/dz)-2,round((a0-cx)/dx-(b1-z0)/dz)-2
    crossings = []
    for s in range(s0,s0+top+2):
        for t in range(t0,t0+top+2):
            p = clip([node(s,t),node(s,t+1),node(s+1,t+1),node(s+1,t)],inner)
            if p and area(p)>.00012:
                q = rng.random()
                parts = [p]
                if close and len(p)==4 and area(p)>.006 and rng.random()<.07:
                    # A broken pane, mended with one more lead.
                    i = rng.randrange(2)
                    mid = lambda a,b,u: (a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u)
                    a,b = mid(p[i],p[i+1],rng.uniform(.25,.7)),mid(p[i+2],p[(i+3)%4],rng.uniform(.25,.7))
                    parts = [[a,p[i+1],p[i+2],b],[b,p[(i+3)%4],p[i],a]]
                    came(out,[a,b],.0068,rng,close)
                for part in parts:
                    pane(out,'glass_straw' if q<colour*.55 else 'glass_sea' if q<colour else rng.choice(kinds),part,rng,close)
            x,z = node(s,t)
            if a0-.001<x<a1+.001 and b0-.001<z<b1+.001 and cut((x-1e-4,z),(x+1e-4,z),inner):
                crossings.append((x,z,s,t))
    w = .0086 if close else .0100
    reach = range(top+2)
    for lines in ([[(s0+i,t0+k) for k in reach] for i in reach],[[(s0+k,t0+i) for k in reach] for i in reach]):
        for run in lines:
            line = []
            for a,b in zip(run[:-1],run[1:]):
                c = cut(node(*a),node(*b),inner)
                if c:
                    line += [c[0],c[1]] if not line else [c[1]]
            if len(line)>1 and hypot(line[-1][0]-line[0][0],line[-1][1]-line[0][1])>.012:
                came(out,line,w,rng,close)
    if close:
        for x,z,_,_ in crossings:
            solder(out,x,z,rng.uniform(.0062,.0100),rng)
    # The border strip, its own leads, and the lead round the edge of the light.
    ring = list(inner)+[inner[0]]
    if border:
        lo,hi,left,right = min(zs),max(zs),min(xs),max(xs)
        n = max(2,round((hi-lo)/(2*dz)))
        cuts = [lo+border+(hi-lo-border)*k/n for k in range(n+1)]
        for x0,x1 in ((left,left+border),(right-border,right)):
            for a,b in zip(cuts[:-1],cuts[1:]):
                p = clip([(x0,a),(x1,a),(x1,b),(x0,b)],region)
                if p:
                    pane(out,rng.choice(kinds),p,rng,close)
                    came(out,[(x0,a),(x1,a)],w,rng,close)
            pane(out,'glass_straw',[(x0,lo),(x1,lo),(x1,lo+border),(x0,lo+border)],rng,close)
        n = max(2,round((right-left)/(2*dx)))
        cuts = [left+border+(right-left-2*border)*k/n for k in range(n+1)]
        for a,b in zip(cuts[:-1],cuts[1:]):
            pane(out,rng.choice(kinds),[(a,lo),(b,lo),(b,lo+border),(a,lo+border)],rng,close)
        for a in cuts:
            came(out,[(a,lo),(a,lo+border)],w,rng,close)
        for x in (left+border,right-border):
            came(out,cut((x,lo+border),(x,hi+1),region),w*1.05,rng,close)
        came(out,[(left+border,lo+border),(right-border,lo+border)],w*1.05,rng,close)
        ring = list(region)+[region[0]]
    for a,b in zip(ring[:-1],ring[1:]):
        came(out,[a,b],.017,rng,close)
    if close:
        # Lead is soft. Over the centuries the panel sags and bellies outwards between the bars that hold it.
        seed = rng.randrange(1<<20)
        l,r = min(xs),max(xs)
        for v in out.v[begin:]:
            free = np.sin(pi*(v[:,2]-z0)/span)**2*np.clip(np.minimum(v[:,0]-l,r-v[:,0])/.09,0,1)
            spot = np.stack((v[:,0]*2.6,np.full(len(v),.5),v[:,2]*2.6),1)
            a,b,c = (lattice(spot+7.3*k,seed+k) for k in range(3))
            v[:,0] += free*.0078*a
            v[:,2] -= free*(.0042+.0050*b)
            v[:,1] -= free*(.0050+.0055*c)
    # Iron bars across the room side. Twisted wire holds the lead to them.
    row = z0+dz*bars*ceil((b0+.12-z0)/(dz*bars))
    while bars and row<b1-.05:
        c = cut((a0-1,row),(a1+1,row),region)
        if c:
            k = 9 if close else 3
            bend = rng.uniform(-.0016,.0016)
            pts = [(c[0][0]+(c[1][0]-c[0][0])*i/(k-1),.0123+bend*sin(pi*i/(k-1)),row+.0012*sin(2.1*i+row)) for i in range(k)]
            tube(out,'iron',pts,.0058 if close else .0065,n=9 if close else 5)
            if close:
                for x,z,s,t in crossings:
                    if abs(z-row)<.02 and (s+t)%4==0:
                        tie(out,x,row,rng)
        row += dz*bars
    for x in stanchions:
        c = cut((x,b0-1),(x,b1+1),region)
        if c:
            tube(out,'iron',[(x+.0008*sin(3.*i),.0262,c[0][1]+(c[1][1]-c[0][1])*i/11) for i in range(12)],.0078,n=10 if close else 5)


def tie(out, x, z, rng):
    """Copper wire soldered to the lead, wound round the bar and twisted off."""
    r = .00105
    j = lambda q: rng.uniform(-q,q)
    y,z1 = .0123,z
    for s in (1,-1):
        tube(out,'wire',[(x+s*.0012,.0042,z1+s*.0105+j(.001)),(x+s*.0014,.0100,z1+s*.0078),(x+s*.0014,.0168,z1+s*.0056),
                         (x+s*.0009,.0196,z1+s*.0016),(x,.0204,z1-.0010)],r,n=5)
    tilt,down = rng.uniform(-.006,.006),rng.uniform(.011,.019)
    turns = 7
    for q in (0,pi):
        tube(out,'wire',[(x+tilt*i/turns+.0011*cos(q+i*1.35),.0204+.0009*sin(q+i*1.35)+.0016*i/turns,z1-.001-down*i/turns)
                         for i in range(turns+1)],r*.95,n=5)


# ---------------------------------------------------------------- carved stone

def chip(pos, s, normal, edge, run, seed, wear):
    """Knock pieces off the convex edges. Every loss is two flat facets that meet, as when stone splits."""
    r = np.random.default_rng(seed*7919+5)
    n = len(edge)
    high = edge>.45
    starts = [i for i in range(n) if high[i] and not high[i-1]]
    for i in starts:
        k = i
        while high[(k+1)%n] and k-i<n:
            k += 1
        col = ((i+k)//2)%n
        length = s[-1]-s[0]
        near = np.abs(run-run[col])
        near = np.minimum(near,run[-1]-near)<.030
        few = r.poisson(length*1.5*max(0.,wear-.35))
        for j in range(r.poisson(length*11*wear)+few):
            big = j<few
            d = r.uniform(.0055,.0125) if big else r.uniform(.0010,.0034)
            a,b = r.uniform(.10,.30,2) if big else r.uniform(.12,.55,2)
            at = r.uniform(s[0],s[-1])
            lo,hi = np.searchsorted(s,(at-d/b,at+d/a))
            row = min(len(s)-1,int(np.searchsorted(s,at)))
            if hi-lo<2:
                continue
            away = normal[col]+r.normal(0,.30,3)*(np.abs(normal).sum(0)>1e-6)
            away /= np.linalg.norm(away)
            part = pos[lo:hi]
            ds = s[lo:hi]-at
            loss = d+(part-pos[row,col].copy())@away-(np.where(ds>0,a*ds,-b*ds))[:,None]
            pos[lo:hi] = part-(np.clip(loss,0,1.3*d)*near)[:,:,None]*away


def carve(out, key, ring, span, at, step, seed, wear=1., joints=(), size=.005):
    """Pull a profile along a straight line and wear it down.
    ring is a counterclockwise outline (p, q). at maps arrays (p, q, s) to x, y, z and keeps the handedness."""
    ring = np.asarray(ring,float)
    pts = []
    for a,b in zip(ring,np.roll(ring,-1,0)):
        k = max(1,ceil(np.linalg.norm(b-a)/size))
        pts.append(a+(b-a)*np.arange(k)[:,None]/k)
    p = np.concatenate(pts)
    for _ in range(max(1,round(3*wear)) if size<.01 else 0):
        p = .5*p+.25*(np.roll(p,1,0)+np.roll(p,-1,0))
    n = len(p)
    nxt,prv = np.roll(p,-1,0),np.roll(p,1,0)
    t = nxt-prv
    t /= np.maximum(np.linalg.norm(t,axis=1),1e-9)[:,None]
    normal = np.stack((t[:,1],-t[:,0]),1)
    u,w = nxt-p,p-prv
    turn = np.arctan2(w[:,0]*u[:,1]-w[:,1]*u[:,0],(w*u).sum(1))
    edge = np.maximum(turn,0)
    for _ in range(3 if size<.01 else 0):
        edge = .5*edge+.25*(np.roll(edge,1)+np.roll(edge,-1))
    edge = np.minimum(1.,edge/.16)
    a,b = span
    s = np.linspace(a,b,max(2,ceil((b-a)/step)+1))
    if len(joints):
        s = np.array(sorted(set(np.round(np.concatenate([s]+[j+np.array((-.0034,-.0019,0.,.0019,.0034)) for j in joints]),5))))
        s = s[(s>=a)&(s<=b)]
    m = len(s)
    P,S = np.repeat(p[None],m,0).reshape(-1,2),np.repeat(s,n)
    pos = np.stack(at(P[:,0],P[:,1],S),1)
    N,E = np.tile(normal,(m,1)),np.tile(edge,m)
    push = .0023*rough(pos,5.5,seed)+.0007*rough(pos,34.,seed+11)
    push -= E*(.0016+.0010*rough(pos,7.,seed+23,1))
    push *= wear
    mortar = np.zeros(m,bool)
    for j in joints:
        near = abs(s-j)
        push -= np.repeat(np.where(near<.0025,.0032,0.),n)*(1+.6*lattice(pos*60,seed+41))
        mortar |= near<.0025
    q = P+N*push[:,None]
    pos = np.stack(at(q[:,0],q[:,1],S),1)
    if size<.03:
        zero = np.zeros(n)
        flat = np.stack(np.broadcast_arrays(*at(normal[:,0],normal[:,1],zero)),1)-np.stack(np.broadcast_arrays(*at(zero,zero,zero)),1)
        solid = pos.reshape(m,n,3)
        chip(solid,s,flat,edge,np.concatenate(([0.],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1)))),seed,wear)
        pos = solid.reshape(-1,3)
    run = np.concatenate(([0.],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))))
    i,k = np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij')
    k2 = (k+1)%n
    quad = np.stack((i*n+k,i*n+k2,(i+1)*n+k2,(i+1)*n+k),-1).reshape(-1,4)
    # The last strip closes the outline, so its texture jumps there. Outlines start at a hidden corner.
    uv = np.stack((np.tile(run,m)+seed*.137%3.,S+seed*.311%3.),1)
    grey = (mortar[:-1]&mortar[1:])[i.ravel()]
    out.add(key,pos,quad[~grey],uv)
    if grey.any():
        out.add('mortar',pos,quad[grey],uv)


def upright(cx):
    return lambda p,q,s: (cx+p,q,s)


def lying(p, q, s):
    return s,p,q


def mirror(ring):
    return [(-x,y) for x,y in ring[::-1]]


def mullion_ring(w, front, back):
    """A post with a hollow chamfer on all four corners and full width where the glass sits."""
    h,nose = w/2,w*.17
    def bow(y0,y1):
        return [(h-(h-nose)*sin(.5*pi*i/5),y0+(y1-y0)*(1-cos(.5*pi*i/5))) for i in range(1,5)]
    right_in = [(h,.024)]+bow(.024,front-.009)+[(nose,front-.009),(nose,front)]
    right_out = [(h,-.028)]+bow(-.028,back+.011)+[(nose,back+.011),(nose,back)]
    return [(-x,y) for x,y in right_out]+right_out[::-1]+right_in+[(-x,y) for x,y in right_in[::-1]]


def jamb_ring():
    """The right-hand side of an opening. x=0 is the edge of the clear width, positive x goes into the wall."""
    front = [(.034-.040*sin(.5*pi*i/5),.108-.066*(1-cos(.5*pi*i/5))) for i in range(6)]
    back = [(-.006+.030*(1-cos(.5*pi*i/5)),-.070-.150*sin(.5*pi*i/5)) for i in range(6)]
    return [(.098,-.238),(.098,.1155),(.040,.1155),(.034,.112)]+front+back+[(.024,-.238)]


# ---------------------------------------------------------------- surfaces

def flat_map(s, scale, jump=False):
    """Lay a photo flat on any straight face: along the wall and up, or along the ground."""
    g = s.node('NewGeometry')
    p,n = s.node('SeparateXYZ'),s.node('SeparateXYZ')
    s.plug(p,0,g.outputs['Position'])
    s.plug(n,0,g.outputs['True Normal'])
    x,y,z = p.outputs
    nx,ny,_ = n.outputs
    h = s.op('MAXIMUM',s.op('POWER',s.add(s.mul(nx,nx),s.mul(ny,ny)),.5),.02)
    wall = s.op('DIVIDE',s.op('SUBTRACT',s.mul(y,nx),s.mul(x,ny)),h)
    steep = s.smooth(h,.20,.21)
    level = s.op('SUBTRACT',1.,steep)
    u = s.add(s.mul(wall,steep),s.mul(x,level))
    v = s.add(s.mul(s.op('DIVIDE',z,h),steep),s.mul(y,level))
    if jump:      # every separate stone shows another piece of the photo
        r = g.outputs['Random Per Island']
        u,v = s.add(u,s.mul(r,7.31)),s.add(v,s.mul(r,3.77))
    c = s.node('CombineXYZ')
    s.plug(c,0,s.mul(u,1./scale))
    s.plug(c,1,s.mul(v,1./scale))
    return c.outputs[0]


def uv_map(s, scale):
    return s.stretch(s.node('TexCoord').outputs['UV'],(1./scale,1./scale,1.))


def stone(key, mapping='uv', scale=.95, tone=STONE_TONE, light=1.):
    """Limestone from a photographed rock face, with damp, soot and lime."""
    from shade import Shade
    s = Shade('Hall | '+key)
    s.mat.diffuse_color = (.45,.39,.30,1)
    p = s.node('NewGeometry').outputs['Position']
    uv = uv_map(s,scale) if mapping=='uv' else flat_map(s,scale,True)
    base = s.photo(PHOTOS/'stone.jpg',uv,True)
    tint = s.tone(base,(*(c*light for c in tone),1.))
    grey = s.node('RGBToBW')
    s.plug(grey,0,tint)
    tint = s.mix(tint,grey.outputs[0],.34)
    broad = s.noise(p,2.3,5.,.62,.4)
    mid = s.noise(p,14.,5.,.64,.5)
    tint = s.tone(tint,s.smooth(broad,.28,.72,.64,1.20))
    tint = s.tone(tint,s.smooth(mid,.25,.75,.70,1.20))
    damp = s.smooth(s.noise(p,3.7,4.,.6,.9),.53,.68)
    tint = s.mix(tint,(.120,.098,.066,1),s.mul(damp,.42))
    rust = s.smooth(s.noise(s.shift(p,(3.,7.,1.)),5.1,4.,.6,.7),.60,.72)
    tint = s.mix(tint,(.34,.185,.075,1),s.mul(rust,.34))
    lime = s.smooth(s.noise(s.stretch(p,(9.,9.,2.4)),1.,5.,.7,.4),.60,.72)
    tint = s.mix(tint,(.62,.59,.52,1),s.mul(lime,.38))
    if key=='carved':
        import layout as L
        xyz = s.node('SeparateXYZ')
        s.plug(xyz,0,p)
        below = s.op('FRACT',s.line(xyz.outputs[2],1/.37,10-(L.START_WINDOWS[1][3]+.1265)/.37))     # 1 just under a bar
        trail = s.mul(s.smooth(below,.55,.97),s.smooth(s.noise(s.stretch(p,(34.,34.,4.)),1.,4.,.6,.3),.44,.62))
        tint = s.mix(tint,(.185,.085,.036,1),s.mul(trail,.62))
    height = s.photo(PHOTOS/'stone_h.jpg',uv)
    pits = s.smooth(s.cells(p,78.),.05,.19,1.,0.)
    pits = s.mul(pits,s.smooth(s.noise(p,9.,3.),.46,.62))
    tint = s.tone(tint,s.line(pits,-.45,1.))
    corner = s.node('AmbientOcclusion',samples=4,only_local=False)
    s.plug(corner,'Distance',.05)
    tint = s.tone(tint,s.smooth(corner.outputs['AO'],.25,.80,.55,1.))
    grain = s.bump(height,.0062,.9)
    grain = s.bump(s.noise(p,210.,4.,.7),.0005,.6,grain)
    grain = s.bump(pits,-.0012,.7,grain)
    if mapping!='uv':
        soft = s.node('Bevel',samples=3)
        s.plug(soft,'Radius',.006)
        s.plug(soft,'Normal',grain)
        grain = soft.outputs[0]
    return s.surface(s.principled(tint,.84,grain,Specular_IOR_Level=.3))


def lead(key):
    """Weathered lead: dull grey oxide, paler where hands and cloths rubbed the ridge."""
    from shade import Shade
    s = Shade('Hall | '+key)
    s.mat.diffuse_color = (.2,.2,.2,1)
    p = s.node('NewGeometry').outputs['Position']
    mid = s.noise(p,55.,4.,.65)
    fine = s.noise(p,420.,3.,.6)
    if key=='lead':
        uv = s.node('SeparateXYZ')
        s.plug(uv,0,s.node('TexCoord').outputs['UV'])
        across = s.op('MAXIMUM',uv.outputs[1],s.mul(uv.outputs[1],-1.))
        ridge = s.smooth(across,.0012,.0046,1.,0.)
        tint = s.mix((.105,.104,.103,1),(.265,.262,.255,1),s.mul(ridge,s.smooth(mid,.30,.68,.25,1.)))
        up = s.node('SeparateXYZ')
        s.plug(up,0,s.node('NewGeometry').outputs['Normal'])
        dust = s.mul(s.smooth(up.outputs[2],.10,.55,0.,.80),s.smooth(mid,.25,.6,.55,1.))
        tint = s.mix(tint,(.46,.43,.37,1),dust)
        rough_,metal,rise = s.smooth(mid,.3,.7,.42,.66),s.line(dust,-.45,.45),.0005
    else:
        tint = s.mix((.17,.168,.163,1),(.36,.355,.34,1),s.smooth(mid,.32,.70))
        rough_,metal,rise = s.smooth(mid,.3,.7,.34,.58),.55,.0008
    grain = s.bump(mid,rise,.8)
    grain = s.bump(fine,.00012,.7,grain)
    return s.surface(s.principled(tint,rough_,grain,Metallic=metal,Specular_IOR_Level=.4))


def iron(key):
    """Hand forged bar under old black paint, rusty where water runs. The wire is dull copper."""
    from shade import Shade
    s = Shade('Hall | '+key)
    p = s.node('NewGeometry').outputs['Position']
    mid = s.noise(p,38.,5.,.65)
    rust = s.smooth(s.noise(p,17.,5.,.7,.3),.50,.66)
    a,b = ((.030,.028,.026,1),(.105,.050,.024,1)) if key=='iron' else ((.095,.070,.048,1),(.085,.112,.088,1))
    s.mat.diffuse_color = a
    tint = s.mix(s.tone(a,s.smooth(mid,.3,.7,.7,1.5)),b,s.mul(rust,.75))
    grain = s.bump(mid,.0009,.8)
    return s.surface(s.principled(tint,s.line(rust,.28,.46),grain,Specular_IOR_Level=.45))


GLASS = {'glass0':(.925,.945,.900), 'glass1':(.820,.890,.815), 'glass2':(.940,.915,.810), 'glass3':(.825,.880,.890),
         'glass_straw':(.900,.760,.430), 'glass_sea':(.660,.830,.700)}


def glass(key, rgb, grey, dim=1.):
    """Old glass. Eyes see its waves, dust and scratches. Sunlight for the hall passes straight through.
    dim takes light from the eye only, for windows the film sees at an indoor exposure."""
    from shade import Shade
    s = Shade('Hall | '+key)
    s.mat.diffuse_color = (*rgb,1)
    half = tuple(c**.5 for c in rgb)+(1.,)
    clear = s.node('BsdfTransparent')
    s.plug(clear,0,half)
    if grey:
        return s.surface(clear.outputs[0])
    geo = s.node('NewGeometry')
    room = s.op('SUBTRACT',1.,geo.outputs['Backfacing'])       # 1 on the face towards the eye
    tex = s.node('TexCoord')
    split = s.node('SeparateXYZ')
    s.plug(split,0,tex.outputs['UV'])
    d,ident = split.outputs[0],split.outputs[1]                # distance to the edge in decimetres, and the pane's number
    def dice(k):
        return s.op('FRACT',s.mul(ident,k))
    here = s.node('SeparateXYZ')
    s.plug(here,0,tex.outputs['Object'])
    x,z = here.outputs[0],here.outputs[2]
    # The glazier cut his panes out of blown sheets in any direction, so the waves run another way in each.
    turn = s.mul(ident,40.)
    c,sn = s.op('SINE',s.add(turn,1.5708)),s.op('SINE',turn)
    lane = s.add(s.mul(x,c),s.mul(z,sn))
    down = s.op('SUBTRACT',s.mul(z,c),s.mul(x,sn))
    sheet = s.node('CombineXYZ')
    s.plug(sheet,0,s.mul(lane,12.5))
    s.plug(sheet,1,s.mul(down,3.2))
    s.plug(sheet,2,s.mul(ident,77.))
    wave = s.noise(sheet.outputs[0],1.,1.,.4,.3)
    ripple = s.noise(s.stretch(sheet.outputs[0],(4.6,4.2,1.)),1.,1.,.5)
    much = dice(13.7)
    much = s.smooth(much,.66,.90,.16,1.)                        # one pane in four waves strongly
    normal = s.bump(wave,.00105,s.mul(much,room))
    normal = s.bump(ripple,.00009,s.mul(much,room),normal)
    # The thick and thin places gather the sun into faint streaks and leave weaker light between them.
    lens = s.node('CombineXYZ')
    s.plug(lens,0,s.mul(lane,7.5))
    s.plug(lens,1,s.mul(down,2.3))
    s.plug(lens,2,s.mul(ident,53.))
    fold = s.op('ABSOLUTE',s.op('SUBTRACT',s.noise(lens.outputs[0],1.,1.,.4,.4),.5))
    # The low sun comes through the crowns of the trees, so the light on the shelves is broken into soft patches.
    crown = s.node('CombineXYZ')
    s.plug(crown,0,s.mul(lane,3.4))
    s.plug(crown,1,s.mul(down,2.9))
    leaves = s.smooth(s.noise(crown.outputs[0],1.,3.,.55,.3),.37,.60,.34,1.12)
    s.plug(clear,0,s.tone(half,s.mul(s.smooth(fold,.0,.17,1.16,.74),leaves)))
    tint = s.tone(half,s.line(dice(7.1),.20*dim**.5,.80*dim**.5))
    body = s.node('BsdfGlass')
    s.plug(body,'Color',tint)
    s.plug(body,'Roughness',0.)
    s.plug(body,'IOR',1.5)
    s.plug(body,'Normal',normal)
    # Dirt. Cement and dust sit along the lead, water left specks, every pane was wiped another way.
    fine = s.noise(tex.outputs['Object'],120.,3.,.65)
    cloud = s.noise(tex.outputs['Object'],16.,4.,.62,.5)
    ragged = s.add(d,s.line(cloud,.030,-.015))
    rim = s.mul(s.smooth(ragged,.050,.082,.34,0.),s.smooth(cloud,.36,.62,.10,1.))
    skirt = s.mul(s.smooth(ragged,.055,.26,.034,0.),s.line(cloud,1.2,.2))
    old = dice(3.3)
    old = s.line(s.mul(old,old),1.05,.12)                      # some panes were cleaned or replaced
    rim,skirt = s.mul(rim,old),s.mul(skirt,old)
    haze = dice(5.3)
    haze = s.line(s.mul(haze,s.mul(haze,haze)),.050,.003)
    haze = s.add(haze,s.smooth(dice(11.9),.90,.94,0.,.085))       # a few panes have gone dull
    haze = s.mul(haze,s.smooth(cloud,.25,.75,.55,1.5))
    spot = s.node('CombineXYZ')
    s.plug(spot,0,s.add(s.mul(x,2.6),s.mul(ident,31.)))
    s.plug(spot,1,s.add(s.mul(z,2.6),s.mul(ident,17.)))
    specks = s.mul(s.photo(PHOTOS/'specks.jpg',spot.outputs[0]),s.mul(s.smooth(dice(9.9),.33,1.,.004,.25),s.smooth(d,.06,.50,1.5,.40)))
    dirt = s.op('MINIMUM',s.add(s.add(rim,skirt),s.add(haze,specks)),.85)
    film = s.node('BsdfTranslucent')
    s.plug(film,0,(*(c*dim**.5 for c in (.74,.73,.68)),1.))
    face = s.node('MixShader')
    s.plug(face,0,s.mul(dirt,room))
    s.plug(face,1,body.outputs[0])
    s.plug(face,2,film.outputs[0])
    path = s.node('LightPath')
    seen = s.op('MAXIMUM',path.outputs['Is Camera Ray'],path.outputs['Is Transmission Ray'])
    if dim<1:
        seen = s.op('MAXIMUM',seen,path.outputs['Is Glossy Ray'])
    seen = s.mul(seen,s.op('SUBTRACT',1.,path.outputs['Is Shadow Ray']))
    both = s.node('MixShader')
    s.plug(both,0,seen)
    s.plug(both,1,clear.outputs[0])
    s.plug(both,2,face.outputs[0])
    return s.surface(both.outputs[0])
