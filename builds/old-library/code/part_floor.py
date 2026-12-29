"""Floor and walls. Plaster runs up to the stone of each opening in L.walls().

The floor and the plaster carry maps that prep/floor/paint_floor.py and prep/floor/paint_walls.py paint
from photographed CC0 surfaces. Both scripts read the layout from this file, so paint and boards agree."""
from bisect import bisect_right
from functools import lru_cache
from math import sin, cos, pi, tau
from pathlib import Path
from random import Random
import kit
import layout as L

PALETTE = {
    'floor': ((0.076, 0.049, 0.031), 0.36, 0.48),
    'flank': ((0.034, 0.023, 0.015), 0.12, 0.80),
    'dirt': ((0.042, 0.034, 0.026), 0.16, 0.95),
    'grout': ((0.020, 0.016, 0.012), 0.10, 0.90),
    'plaster': ((0.60, 0.545, 0.455), 0.59, 0.90),
    'plaster_n': ((0.60, 0.545, 0.455), 0.59, 0.90),
    'plaster_w': ((0.60, 0.545, 0.455), 0.59, 0.90),
    'plaster_e': ((0.60, 0.545, 0.455), 0.59, 0.90),
    'oak': ((0.105, 0.064, 0.035), 0.36, 0.44),
}
WALL_KEY = {'Entrance':'plaster','Apse':'plaster_n','West':'plaster_w','East':'plaster_e'}
MAPS = Path(__file__).resolve().parent/'assets_floor'
# The floor maps: file, start and end along the hall. The near half has twice the detail.
FLOOR_MAPS = (('near',0.,13.8),('far',13.8,27.6))
FACE = .073                 # the plaster stands this far inside the wall line
SLOPE = 2.5                 # surface slopes are stored times this number


# ---- Layout of the boards, shared with the painting script.
JOIST = .42

@lru_cache(None)
def joists():
    rng = Random(77)
    return tuple(.20+i*JOIST+rng.uniform(-.012,.012) for i in range(66) if .2+i*JOIST<L.LENGTH-.1)

@lru_cache(None)
def columns():
    """Lines between the rows of boards. Old wide boards differ a lot in width."""
    rng = Random(1373)
    x,out = -L.HALF,[-L.HALF]
    while L.HALF-x>.46:
        x += rng.choice((rng.uniform(.105,.14),rng.uniform(.15,.20),rng.uniform(.16,.215),rng.uniform(.19,.25),rng.uniform(.26,.34)))
        out.append(x)
    return tuple(out[:-1]+[L.HALF]) if L.HALF-out[-1]<.12 else tuple(out+[L.HALF])

def drift(k,y):
    """The lines are not straight. The sawyer followed the tree."""
    if k in (0,len(columns())-1): return 0.
    a,b = 1.7*k,2.9*k
    return .0016*sin(.61*y+a)+.0011*sin(1.9*y+b)+.0005*sin(5.3*y+a+b)

@lru_cache(None)
def boards():
    """Every board with its own ends, shrinkage, height, lean and cup. Lengths in metres."""
    rng = Random(4021)
    js,cs,out = joists(),columns(),[]
    before = set()
    for k in range(len(cs)-1):
        i,ends = 0,[]
        while True:
            step = rng.choice((8,9,9,10,10,11,12)) if ends else rng.choice((3,4,5,6,7,8,9,10,11))
            while i+step in before and rng.random()<.86: step += rng.choice((-1,1))
            i += max(3,step)
            if i>len(js)-4: break
            ends.append(i)
        before = {e+d for e in ends for d in (-1,0,1)}
        ys = [0.]+[js[e] for e in ends]+[L.LENGTH]
        for y0,y1 in zip(ys,ys[1:]):
            q = rng.choice(((.0003,.0009),(.0006,.0016),(.0008,.0022),(.0012,.0028),(.0018,.0038)))
            left,right = (tuple(rng.uniform(*q)+(rng.uniform(0,.0018) if rng.random()<.16 else 0) for _ in (0,1)) for _ in (0,1))
            # Some boards have shrunk away from their neighbour. The open joint has filled with dirt.
            if rng.random()<.26:
                wide = rng.uniform(.0025,.0070)
                if rng.random()<.5: left = tuple(v+wide*rng.uniform(.7,1.) for v in left)
                else: right = tuple(v+wide*rng.uniform(.7,1.) for v in right)
            zl,zr = (min(.0002,max(-.0026,rng.gauss(-.0008,.0008))) for _ in (0,1))
            out.append(dict(k=k,y0=y0,y1=y1,left=left,right=right,zl=zl,zr=zr,cup=rng.gauss(.0011,.0008),
                            twist=rng.gauss(0,.0011),bow=rng.gauss(0,.0011),butt=(rng.uniform(.0008,.0036),rng.uniform(.0008,.0036)),
                            seed=rng.randrange(1<<30)))
    # Repairs: three pale boards side by side where the floor was opened, and single ones in a different tone.
    for x,y,kind in ((-.95,7.6,'pale'),(-.74,7.9,'pale'),(-.52,7.4,'pale'),(.83,6.4,'dark'),(1.25,9.3,'red'),(.28,11.6,'pale'),(-1.5,10.7,'dark'),(-2.6,5.4,'red'),
                     (2.45,5.1,'pale'),(-.2,15.2,'dark'),(.9,14.1,'pale'),(-1.1,17.5,'red'),(.5,19.8,'pale'),(-.6,22.6,'dark'),(1.4,3.3,'dark'),(-3.6,8.6,'pale'),(3.4,1.3,'red')):
        b = next(b for b in out if cs[b['k']]<=x<cs[b['k']+1] and b['y0']<=y<b['y1'])
        b['repair'] = kind
    return tuple(out)

# Colour of whole boards, linear: colour, share of the floor, darkest and lightest brightness.
# The spread is kept to the calm end of the allowed ranges, or the floor looks like a patchwork of salvaged planks. The grey is
# warmer than in the table (.070 .062 .052), because the skylight on the floor is blue and turned those boards blue in the shade.
WOOD = {'light':((.120,.080,.050),.20,(.072,.084)), 'middle':((.076,.048,.030),.45,(.045,.058)),
        'dark':((.042,.027,.018),.25,(.029,.036)), 'grey':((.076,.0565,.0415),.10,(.050,.062))}
# The walker's shadow at 9.5 s lies on this stretch, frames 285 to 320. Pale boards under it or dark ones beside it would hide it.
SHADOW,UNDER,TOUCH,BESIDE = (9.4,13.8),(.42,.96),(.10,1.20),(-.50,1.50)

def bright(c): return .2126*c[0]+.7152*c[1]+.0722*c[2]

@lru_cache(None)
def tones():
    """One colour for every board, by its seed. Most neighbours differ by 1.4 times or more, few by more than 2. Some look alike,
    or the floor turns into a pattern."""
    rng,bs,cs = Random(1902),boards(),columns()
    size = [(b['y1']-b['y0'])*(cs[b['k']+1]-cs[b['k']]) for b in bs]
    def may(b):
        x = (cs[b['k']]+cs[b['k']+1])/2
        if b['y1']<SHADOW[0]+.3 or b['y0']>SHADOW[1]-.3 or not BESIDE[0]<x<BESIDE[1]: return set(WOOD)
        if UNDER[0]<x<UNDER[1]: return {'middle','dark'}
        return {'middle','grey'} if TOUCH[0]<x<TOUCH[1] else {'light','middle','grey'}
    may = [may(b) for b in bs]
    calm = [len(m)<4 for m in may]
    kinds,fixed = [None]*len(bs),{'pale':'light','dark':'dark','red':'middle'}
    room = {k:w[1]*sum(size) for k,w in WOOD.items()}
    for i in sorted(range(len(bs)),key=lambda i:('repair' not in bs[i],not calm[i],rng.random())):
        k = fixed.get(bs[i].get('repair')) if not calm[i] else None
        k = k or max(sorted(may[i]),key=lambda k:room[k]/WOOD[k][1]+rng.uniform(0,.3)*sum(size))
        kinds[i] = k
        room[k] -= size[i]
    spot = [rng.random() for _ in bs]
    def lum(i):
        a,b = WOOD[kinds[i]][2]
        return a*(b/a)**spot[i]
    near = [[] for _ in bs]
    for i,a in enumerate(bs):
        for j,b in enumerate(bs):
            both = min(a['y1'],b['y1'])-max(a['y0'],b['y0'])
            if abs(a['k']-b['k'])==1 and both>.3: near[i].append((j,both))
            elif a['k']==b['k'] and i!=j and abs(both)<1e-6: near[i].append((j,.8))
    def fits(i):
        out = 0.
        for j,w in near[i]:
            q = lum(i)/lum(j)
            q = max(q,1/q)
            out += w*(q>=1.4)-1.3*w*(q>2.)
        return out
    total = sum(w for n in near for _,w in n)/2
    now = sum(fits(i) for i in range(len(bs)))/2
    free = [i for i,b in enumerate(bs) if 'repair' not in b]
    def swap(i,j): kinds[i],kinds[j],spot[i],spot[j] = kinds[j],kinds[i],spot[j],spot[i]
    for _ in range(60000):
        if now>.60*total: break
        i,j = rng.sample(free,2)
        if kinds[i]==kinds[j] or not .6<size[i]/size[j]<1.7: continue
        if kinds[j] not in may[i] or kinds[i] not in may[j]: continue
        old = fits(i)+fits(j)
        swap(i,j)
        new = fits(i)+fits(j)
        if new<old: swap(i,j)
        else: now += new-old
    out = {}
    for i,b in enumerate(bs):
        c,warm = WOOD[kinds[i]][0],rng.gauss(0,.03)
        c = (c[0]*(1+warm),c[1],c[2]*(1-1.6*warm))
        if b.get('repair')=='red': c = (c[0]*1.07,c[1]*.985,c[2]*.95)
        k = lum(i)/bright(c)
        out[b['seed']] = (tuple(v*k for v in c),kinds[i])
    return out

def edges(b,y):
    """Left and right edge of a board at the height y along the hall."""
    k,u = b['k'],(y-b['y0'])/(b['y1']-b['y0'])
    cs = columns()
    a,c = b['seed']%628/100,b['seed']%6151/979          # the gap swells and closes along the board
    l = cs[k]+drift(k,y)+(b['left'][0]*(1-u)+b['left'][1]*u)*(1+.55*sin(3.1*y+a)+.30*sin(7.3*y+c))
    r = cs[k+1]+drift(k+1,y)-(b['right'][0]*(1-u)+b['right'][1]*u)*(1+.55*sin(2.7*y+c)+.30*sin(6.7*y+a))
    return l,r

def packed(k,y):
    """Depth of the dirt in a gap. In some places it is trodden flush, elsewhere the gap is open."""
    s = sin(1.31*y+2.3*k)+.8*sin(3.7*y+5.1*k)+.55*sin(9.1*y+1.7*k)+.35*sin(23.*y+.9*k)
    return -.0022-.0085*min(1.,max(0.,.42+.40*s))


# ---- Finishes.
def finish(key, grey):
    if grey: return kit.simple(key if key!='grout' else 'grout',PALETTE[key],True)
    if key=='floor': return floor_finish()
    if key=='oak': return skirting_finish()
    if key.startswith('plaster'): return plaster_finish(key)
    return dark_finish(key)


def place(s):
    xyz = s.node('SeparateXYZ')
    s.plug(xyz,0,s.node('NewGeometry').outputs['Position'])
    return xyz.outputs

def lay(s,a,b,c=0.):
    n = s.node('CombineXYZ')
    for i,v in enumerate((a,b,c)): s.plug(n,i,v)
    return n.outputs[0]

def sheet(s,path,uv,colour=False):
    n = s.photo(path,uv,colour).node
    n.extension = 'EXTEND'
    return n.outputs[0]


def floor_finish():
    """Colour, slope and roughness come from the painted maps in hall position. Wax gives one soft sheen."""
    from shade import Shade
    s = Shade('Hall | floor')
    s.mat.diffuse_color = (*PALETTE['floor'][0],1)
    x,y,_ = place(s)
    u = s.line(x,1/(2*L.HALF),.5)
    half = s.op('ADD',s.op('MULTIPLY',s.line(y,1.,-FLOOR_MAPS[1][1]),4000.),0.,True)
    colour,data = [],[]
    for name,a,b in FLOOR_MAPS:
        uv = lay(s,u,s.line(y,1/(b-a),-a/(b-a)))
        colour.append(sheet(s,MAPS/f'floor_{name}_colour.jpg',uv,True))
        data.append(sheet(s,MAPS/f'floor_{name}_data.jpg',uv))
    tint,info = s.mix(*colour,half),s.mix(*data,half)
    parts = s.node('SeparateXYZ')
    s.plug(parts,0,info)
    bend = s.node('NormalMap',space='WORLD')
    s.plug(bend,'Color',lay(s,parts.outputs[0],parts.outputs[1],(1+SLOPE)/2))
    gloss = parts.outputs[2]
    return s.surface(s.principled(tint,gloss,bend.outputs[0],Specular_IOR_Level=.30))


def dark_finish(key):
    """Board sides, the dirt between them and the dark under the floor."""
    from shade import Shade
    s = Shade('Hall | '+key)
    rgb,_,rough = PALETTE[key]
    s.mat.diffuse_color = (*rgb,1)
    p = s.node('NewGeometry').outputs['Position']
    speck = s.smooth(s.noise(s.stretch(p,(1.,.35,1.)),95.,4.,.7),.35,.68,.55,1.45)
    return s.surface(s.principled(s.tone((*rgb,1.),speck),rough,Specular_IOR_Level=.25))


def skirting_finish():
    """Photographed oak along the wall. Dark old wax, kicked and dusty low down, grey dust on the ledge."""
    from shade import Shade
    s = Shade('Hall | oak')
    rgb,_,rough = PALETTE['oak']
    s.mat.diffuse_color = (*rgb,1)
    geo = s.node('NewGeometry')
    p = geo.outputs['Position']
    x,y,z = place(s)
    along = s.add(x,s.mul(y,1.))
    n = s.node('SeparateXYZ')
    s.plug(n,0,geo.outputs['Normal'])
    uv = lay(s,s.mul(along,.52),s.add(s.mul(z,1.15),s.mul(geo.outputs['Random Per Island'],3.7)))
    folder = Path(__file__).resolve().parent/'assets'/'oak'
    luma = s.node('RGBToBW')
    s.plug(luma,0,s.photo(folder/'diff.jpg',uv,True))
    figure = s.op('MINIMUM',s.op('MAXIMUM',s.line(luma.outputs[0],1.7,-.10),.45),1.35)
    tint = s.tone((*rgb,1.),figure)
    tint = s.tone(tint,s.line(geo.outputs['Random Per Island'],.26,.87))
    blot = s.noise(p,2.3,5.,.65)
    tint = s.tone(tint,s.smooth(blot,.30,.72,.70,1.22))
    # Shoes, brooms and buckets rub the lower half pale and dull. The top edge is rubbed by hands and cloths.
    low = s.smooth(z,.015,.21,1.,0.)
    kicks = s.mul(low,s.smooth(s.noise(s.stretch(p,(5.,5.,16.)),1.6,5.,.72),.47,.66))
    tint = s.mix(tint,(.185,.135,.092,1.),s.mul(kicks,.55))
    scrape = s.smooth(s.noise(s.stretch(p,(3.,3.,120.)),1.,3.,.6),.63,.70)
    tint = s.mix(tint,(.24,.175,.115,1.),s.mul(s.mul(scrape,low),.45))
    foot = s.smooth(z,.0,.035,.45,1.)
    tint = s.tone(tint,foot)
    ledge = s.mul(s.smooth(n.outputs[2],.45,.93),s.smooth(s.noise(p,9.,4.,.6),.30,.62,.45,1.))
    tint = s.mix(tint,(.26,.235,.20,1.),s.mul(ledge,.62))
    gloss = s.add(s.add(rough-.04,s.mul(kicks,.16)),s.add(s.mul(ledge,.38),s.mul(s.line(blot,1.,-.5),.22)))
    grain = s.bump(luma.outputs[0],.0005,.5)
    grain = s.bump(blot,.004,.20,grain)
    grain = s.bump(kicks,-.0007,.45,grain)
    soft = s.node('Bevel',samples=3)
    s.plug(soft,'Radius',.0018)
    s.plug(soft,'Normal',grain)
    return s.surface(s.principled(tint,gloss,soft.outputs[0],Specular_IOR_Level=.42))


def plaster_finish(key):
    """One painted map per wall for its history, and photographed fine grain on top."""
    from shade import Shade
    name = next(n for n,k in WALL_KEY.items() if k==key)
    wall = L.walls()[name]
    (_,along,inward),(a,b) = wall['frame'],wall['span']
    s = Shade('Hall | '+key)
    s.mat.diffuse_color = (*PALETTE[key][0],1)
    x,y,z = place(s)
    u = x if along[0] else y
    uv = lay(s,s.line(u,1/(b-a),-a/(b-a)),s.mul(z,1/L.HEIGHT))
    tag = name.lower()
    tint = sheet(s,MAPS/f'wall_{tag}_colour.jpg',uv,True)
    info = s.node('SeparateXYZ')
    s.plug(info,0,sheet(s,MAPS/f'wall_{tag}_data.jpg',uv))
    # The slopes are stored along the wall and up the wall. Turn them into a direction in the room.
    run,rise = s.line(info.outputs[0],1.,-.5),info.outputs[1]
    part = [s.line(run,float(along[i]),.5+.5*SLOPE*inward[i]) for i in (0,1)]
    bend = s.node('NormalMap',space='WORLD')
    s.plug(bend,'Color',lay(s,part[0],part[1],rise))
    # Two sizes of the same photographed grain, so its 2 m tile never lines up with itself.
    near = lay(s,s.mul(u,.5),s.mul(z,.5))
    wide = lay(s,s.line(z,.271,.37),s.line(u,.271,.11))
    tone = s.add(s.photo(MAPS/'plaster_tone.jpg',near),s.photo(MAPS/'plaster_tone.jpg',wide))
    tint = s.tone(tint,s.line(tone,.13,.87))
    relief = s.bump(s.photo(MAPS/'plaster_relief.jpg',near),.0012,.34,bend.outputs[0])
    return s.surface(s.principled(tint,info.outputs[2],relief,Specular_IOR_Level=.28))


# ---- Geometry.
def floor(g):
    g.space()
    g.chunk('Oak and peg floor')
    g.box('grout',0,L.LENGTH/2,-.058,2*L.HALF,L.LENGTH,.038)
    cs = columns()
    for b in boards():
        y0,y1 = b['y0']+b['butt'][0]/2,b['y1']-b['butt'][1]/2
        n = 1 if g.grey else max(2,round((y1-y0)/.21))
        rows = []
        for i in range(n+1):
            y = y0+(y1-y0)*i/n
            l,r = edges(b,y)
            t = b['twist']*(i/n-.5)
            rows.append(((l,y,min(.0003,b['zl']-t)),(r,y,min(.0003,b['zr']+t))))
        top = [p for row in rows for p in row]
        g.add('floor',top,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n)])
        # The sides go down into the dark. Their top edge is shared in place, not in the mesh.
        for side in (0,1):
            v = [q for row in rows for q in (row[side],(row[side][0],row[side][1],-.032))]
            f = [(2*i,2*i+2,2*i+3,2*i+1) if side==0 else (2*i,2*i+1,2*i+3,2*i+2) for i in range(n)]
            g.add('flank',v,f)
        for row,turn in ((rows[0],0),(rows[-1],1)):
            v = [row[0],row[1],(row[1][0],row[1][1],-.032),(row[0][0],row[0][1],-.032)]
            g.add('flank',v,[(3,2,1,0) if not turn else (0,1,2,3)])
    if g.grey: return
    step,count = L.LENGTH/200,200
    for k in range(1,len(cs)-1):
        v = []
        for i in range(count+1):
            y = i*step
            x = cs[k]+drift(k,y)
            v += [(x-.0085,y,packed(k,y)-.0011),(x+.0085,y,packed(k,y))]
        g.add('dirt',v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(count)])
    for b in boards():
        if b['y0']>0:
            l,r = edges(b,b['y0'])
            z = -.0016-.004*abs(sin(b['seed']))
            g.add('dirt',[(l-.001,b['y0']-.005,z),(r+.001,b['y0']-.005,z-.001),(r+.001,b['y0']+.005,z),(l-.001,b['y0']+.005,z)],[(0,1,2,3)])


def around(g, key, x, width, lo, grand):
    """Plaster under and over one opening, with the two corners above its arch."""
    top,spring = L.opening(width,grand)
    g.box(key,x,-.148,lo*.5,width,.442,lo)
    g.box(key,x,-.148,(top+L.HEIGHT)/2,width,.442,L.HEIGHT-top)
    def crown(a):
        return x+width/2*cos(a),spring+(top-spring)*sin(a)
    for i in range(30):
        l,r = crown(pi*(i+1)/30),crown(pi*i/30)
        p = [l,r,(r[0],top),(l[0],top)]
        if i in (14,15):
            p.pop(3 if i==14 else 2)
        g.face(key,p,-.148,.442)


# Profile of the oak skirting: distance from the wall line, height. A plain board with a worn moulded top.
SKIRT = ((FACE,0.),(.139,0.),(.139,.238),(.137,.243),(.133,.246),(.133,.252),(.1405,.257),(.1435,.265),(.1430,.274),
         (.138,.282),(.129,.2875),(.118,.290),(.113,.294),(.111,.300),(.106,.3035),(FACE,.306))


def skirting(g, a, b, seed):
    """Lengths of board with butt joints. Each piece has moved a little since it was nailed on."""
    rng = Random(seed)
    x = a
    while x<b-1e-6:
        e = x+rng.uniform(2.9,4.6)
        if b-e<1.1: e = b
        off = [(rng.uniform(-.0012,.0012),rng.uniform(-.0016,.0008)) for _ in (0,1)]
        gap = .0007
        ends = [[(u,p+(d if p>FACE else 0),max(0.,z+(h if z>0 else 0))) for p,z in SKIRT]
                for (d,h),u in zip(off,(x+gap,e-gap))]
        n = len(SKIRT)
        faces = [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        g.add('oak',ends[0]+ends[1],faces+[tuple(reversed(range(n))),tuple(range(n,2*n))])
        x = e


def walls(g):
    for name,wall in L.walls().items():
        # Bare plaster keeps the name of the wall it shares with the window part.
        g.chunk('Daylight | '+name)
        g.space(*wall['frame'])
        key = WALL_KEY[name]
        last,end = wall['span']
        for x,w,n,sill in wall['openings']+((end,0,0,0),):
            a = x-w/2
            g.box(key,(last+a)/2,-.148,L.HEIGHT/2,a-last,.442,L.HEIGHT)
            if n:
                around(g,key,x,w,sill,name=='Apse')
            last = x+w/2
        skirting(g,*wall['span'],seed=len(name)*31+7)


def build(g):
    floor(g)
    walls(g)
