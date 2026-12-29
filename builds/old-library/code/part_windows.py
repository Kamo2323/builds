"""Windows. Uses glazing.py and courtyard.py.

build() writes the plain stonework that hall_check.py measures. objects() adds the glass, the lead
and the carved stone as Blender meshes, and shares one mesh between all side windows."""
from math import sin, cos, pi, ceil, sqrt
from random import Random
import courtyard
import glazing
import kit
import layout as L

# Stone posts of the wide south window. They leave 81 percent of the middle line clear in the first
# 31 frames, hall_check.py asks for 80. An empty tuple gives the first frame without stone.
POSTS = (-3.35,-1.19)
POST = .090
PALETTE = {
    'stone': ((.45,.39,.30), .5, .84), 'carved': ((.45,.39,.30), .52, .84), 'sill': ((.45,.39,.30), .58, .84),
    'mortar': ((.36,.32,.26), .46, .92), 'crumb': ((.42,.36,.28), .5, .9),
    'lead': ((.20,.20,.20), .22, .5), 'solder': ((.30,.30,.29), .28, .45),
    'iron': ((.035,.031,.027), .12, .5), 'wire': ((.095,.070,.048), .2, .5),
}
# The hall's exposure is ten times that of the first shot. Glass that the film sees from in there takes
# light from the eye and from reflections only. What it lets into the hall stays the same.
DIM = {'':1., 'side_':.36, 'far_':.22}
for prefix in DIM:
    PALETTE.update({prefix+k:(rgb,.95,.0) for k,rgb in glazing.GLASS.items()})
PALETTE.update(courtyard.PALETTE)
made = {}


def finish(key, grey):
    rgb, value, rough = PALETTE[key]
    if grey:
        rgb = (value,)*3
    if 'glass' in key and key not in courtyard.PALETTE:
        prefix = next(p for p in sorted(DIM,key=len,reverse=True) if key.startswith(p))
        return glazing.glass(key,rgb,grey,DIM[prefix])
    if grey:
        return kit.simple(key,(rgb,value,rough),True)
    if key in courtyard.PALETTE:
        return courtyard.finish(key,rgb)
    if key=='stone':
        return glazing.stone(key,'flat')
    if key in ('carved','sill'):
        return glazing.stone(key,'uv',.95 if key=='carved' else 1.15,light=1. if key=='carved' else 1.12)
    if key in ('mortar','crumb'):
        return glazing.stone(key,'flat',.5,light=.72 if key=='mortar' else .9)
    return glazing.lead(key) if key in ('lead','solder') else glazing.iron(key)


def paint(grey, prefix=''):
    """Material by name, made once."""
    def get(key):
        key = prefix+key if key.startswith('glass') else key
        if (key,grey) not in made:
            made[key,grey] = finish(key,grey)
        return made[key,grey]
    return get


def crown(x, width, top, spring, a, b=0.):
    return x+(width/2+b)*cos(a),spring+(top-spring+b)*sin(a)


def surround(g, x, width, rng, grand=False, lo=.85, front=False):
    """Plain stone round an opening. The plaster around it belongs to part_floor."""
    top,spring = L.opening(width,grand)
    half = width/2
    if front:
        # Cores. The carved jambs and sills of objects() cover them, so they stay 8 mm smaller.
        for s in (-1,1):
            g.box('stone',x+s*(half+.054),-.040,(spring+lo)/2,.072,.250,spring-lo+.097)
        g.box('stone',x,.092,lo-.066,width+.170,.270,.078)
    else:
        for s in (-1,1):
            g.box('stone',x+s*(half+.040),-.060,(spring+lo)/2,.187,.446,spring-lo+.097)
            g.box('stone',x+s*(half+.016),.170,(spring+lo)/2,.112,.040,spring-lo+.05)
            for z in (spring-.105,lo+.029):
                g.box('stone',x+s*(half+.027),-.035,z,.252,.479,.075)
        g.box('stone',x,-.035,lo-.050,width+.30,.565,.107)
        g.box('stone',x,.221,lo-.037,width+.315,.067,.046)
    g.box('stone',x,.134,lo-.125,width+.176,.142,.043)
    n = 30
    for i in range(n):
        a,b = pi*i/n,pi*(i+1)/n
        for off,band,y,d in ((-.055,.15,.006,.326),(-.073,.022,.174,.031),(.096,.045,.112,.087)):
            g.face('stone',[crown(x,width,top,spring,b,off),crown(x,width,top,spring,a,off),
                            crown(x,width,top,spring,a,off+band),crown(x,width,top,spring,b,off+band)],y,d)
    g.box('stone',x,.079,top,.174,.244,.203)


def light(x, width, top, spring, a, b, lo):
    """Outline of the glass between two posts, up to the arch."""
    half = width/2
    z = lambda u: spring+(top-spring)*sqrt(max(0.,1-((u-x)/half)**2))
    return [(a,lo),(b,lo)]+[(b+(a-b)*k/9,z(b+(a-b)*k/9)) for k in range(10)]


def rib(out, pts, w, front=.075, back=-.085):
    """A moulded stone rib along a line of points, for tracery and posts further away."""
    import numpy as np
    pts = np.asarray(pts,float)
    t = np.gradient(pts,axis=0)
    t /= np.linalg.norm(t,axis=1)[:,None]
    side = np.stack((-t[:,1],t[:,0]),1)
    h,q = w/2,w*.20
    ring = np.array([(-h,-.022),(-h*.62,-.040),(-q,back),(q,back),(h*.62,-.040),(h,-.022),(h,.020),(h*.62,.036),(q,front),(-q,front),(-h*.62,.036),(-h,.020)])
    n,m = len(ring),len(pts)
    # Across the rib, positive is to the left of the way it runs. That mirrors x, so the faces turn round.
    x = pts[:,None,0]+side[:,None,0]*ring[None,:,0]
    z = pts[:,None,1]+side[:,None,1]*ring[None,:,0]
    y = np.broadcast_to(ring[None,:,1],x.shape)
    i,k = np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij')
    k2 = (k+1)%n
    quad = np.stack((i*n+k,(i+1)*n+k,(i+1)*n+k2,i*n+k2),-1).reshape(-1,4)
    run = np.concatenate(([0.],np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))))
    per = np.concatenate(([0.],np.cumsum(np.linalg.norm(np.diff(ring,axis=0),axis=1))))
    out.add('carved',np.stack((x,y,z),2),quad[:,::-1],np.stack((np.tile(per,m)+pts[0,0]*.7,np.repeat(run,n)+pts[0,1]),1))


def pointed(a, b, z, rise, n=9):
    """A pointed arch from (a, z) over the middle to (b, z), as two lines."""
    half,mid = (b-a)/2,(a+b)/2
    left = [(mid-half*(1-(k/n)**1.75),z+rise*sin(.5*pi*k/n)) for k in range(n+1)]
    return left,[(2*mid-x,w) for x,w in left]


def frame_and_glass(x, width, count, lo, top, spring, rng, close, grey, grand=False, dx=.131, dz=.200, border=0.):
    """Posts, tracery and leaded lights of one window."""
    stone,glass = glazing.Shape(),glazing.Shape()
    half,w = width/2,width/count
    arch = lambda u: spring+(top-spring)*sqrt(max(0.,1-((u-x)/half)**2))
    post = .088 if grand else .078
    lines = lambda u,a,b: [(u,a+(b-a)*k/12) for k in range(13)]
    for i in range(1,count):
        u = x-half+i*w
        rib(stone,lines(u,lo-.01,arch(u)+.03),post)
    foot,rise = (spring-.30,.52) if grand else (spring-.44,w*.60)
    for i in range(count):
        a,b = x-half+i*w,x-half+(i+1)*w
        for arc in pointed(a,b,foot,rise):
            rib(stone,arc,post*.8,.060,-.070)
        if grand:
            u = (a+b)/2
            rib(stone,lines(u,foot+rise-.02,arch(u)+.03),post*.62,.050,-.060)
            rib(stone,[(a+(b-a)*k/6,lo+.50*(foot-lo)) for k in range(7)],post*.8,.060,-.070)
        glazing.leaded(glass,light(x,width,top,spring,a+.022,b-.022,lo),(a+b)/2,lo,dx,dz,rng,close and not grey,
                       border=border,colour=.045,bars=4 if not close else 2)
    return stone,glass


def crumbs(out, x0, x1, z, rng, n):
    """Grit that falls from old stone and stays where nobody dusts."""
    for _ in range(n):
        r = rng.uniform(.0007,.0016) if rng.random()<.86 else rng.uniform(.0018,.0036)
        x,y = rng.uniform(x0,x1),abs(rng.gauss(0,.055))+.012
        if y>.235:
            continue
        pts = [(x+sx*r*rng.uniform(.5,1.2),y+sy*r*rng.uniform(.5,1.2),z+(0 if sz<0 else r*rng.uniform(.7,1.5)))
               for sz in (-1,1) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
        out.add('crumb',pts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])


def south(grey):
    """The entrance wall. The camera passes its wide window at 0.7 m, so that one is carved in full."""
    G = glazing
    for index,(x,width,count,lo) in enumerate(L.START_WINDOWS):
        rng = Random(911+index)
        top,spring = L.opening(width)
        near = index in (1,2) and not grey
        a,b = x-width/2,x+width/2
        name = ('left','wide','third','fourth')[index]
        stone = G.Shape()
        step = .006 if index==1 and not grey else .016 if near else .08
        fine = .005 if near else .02
        # Jambs run up in stones of uneven height.
        for ring,u,seed in ((G.mirror(G.jamb_ring()),a,31),(G.jamb_ring(),b,37)):
            for z0,z1,q in ((lo-.055,2.75,step),(2.75,spring+.06,max(step,.03))):
                joints = [] if grey else [z for z in (1.02,1.31,1.68,1.96,2.33,2.61) if z0+.02<z<z1-.02]
                G.carve(stone,'carved',ring,(z0,z1),G.upright(u),q,seed+index*7,.9 if near else .5,joints,fine)
        if index==1:
            glass = G.Shape()
            edges = [a,*POSTS,b]
            for k,u in enumerate(POSTS):
                ring = G.mullion_ring(POST,.052,-.088)
                for z0,z1,q in ((lo-.01,2.70,step),(2.70,spring+.9,.03 if not grey else .2)):
                    G.carve(stone,'carved',ring,(z0,z1),G.upright(u),q,61+k*5,.95,
                            [] if grey or z0>2 else ((1.52+.23*k,2.21-.12*k)),fine)
            for k,(l,r) in enumerate(zip(edges[:-1],edges[1:])):
                l,r = l+(POST/2-.007 if k else -.002),r-(POST/2-.007 if k<len(edges)-2 else -.002)
                n = max(1,round((r-l)/.70))
                G.leaded(glass,light(x,width,top,spring,l,r,lo),(l+r)/2,lo+.034+.0925,.120,.185,rng,not grey,border=.034,
                         colour=.034,stanchions=[l+(r-l)*q/n for q in range(1,n)])
        else:
            ribs,glass = frame_and_glass(x,width,count,lo,top,spring,rng,near,grey,dx=.114,dz=.176)
            G.put(f'Hall | Courtyard {name} window tracery',ribs.mesh(f'South tracery {name}',paint(grey),('carved',)))
        G.put(f'Hall | Courtyard {name} south glass',glass.mesh(f'South glass {name}',paint(grey),('lead','solder','wire','iron')))
        # Sill of long slabs. Its room side is rubbed round by elbows, the outer side sheds the rain.
        inside = [(-.060,lo-.105),(.204,lo-.105),(.204,lo-.066),(.257,lo-.060),(.2625,lo-.050),(.2625,lo-.014),(.252,lo-.003),(.236,lo+.001),(-.060,lo+.006)]
        # part_floor's wall box ends flat at height lo, 0.369 m outside. The outer slab lies over and around it.
        outside = [(-.392,lo-.150),(-.030,lo-.150),(-.030,lo+.009),(-.060,lo+.010),(-.380,lo+.007),(-.392,lo-.004)]
        q = .0065 if index==1 and not grey else .016 if near else .1
        joints = [] if grey else [a+.02+u for u in (.61,1.52,2.31,3.28,4.02) if u<width-.2]
        G.carve(stone,'sill',inside,(a-.095,b+.095),G.lying,q,83+index,1.15 if near else .7,joints,fine)
        G.carve(stone,'sill',outside,(a-.095,b+.095),G.lying,max(q,.012),97+index,1.,joints,max(fine,.01))
        if near:
            crumbs(stone,a,b,lo+.0035,rng,420 if index==1 else 160)
        # Light linking knows outdoor things by this name. These stones stand in the open sun.
        G.put(f'Hall | Courtyard {name} window stone',stone.mesh(f'South stone {name}',paint(grey),('carved','sill','mortar')))


def objects(grey):
    made.clear()
    south(grey)
    top,spring = L.opening(1.57)
    stone,glass = frame_and_glass(0.,1.57,2,.85,top,spring,Random(37),False,grey)
    a = stone.mesh('Side window stone',paint(grey),('carved',))
    b = glass.mesh('Side window glass',paint(grey,'side_'),('lead','iron'))
    for name,turn,x in (('West',-pi/2,-L.HALF),('East',pi/2,L.HALF)):
        for k,(y,*_) in enumerate(L.walls()[name]['openings']):
            glazing.put(f'Hall | {name} window stone {k}',a,(x,y,0.),turn)
            glazing.put(f'Hall | {name} window glass {k}',b,(x,y,0.),turn)
    top,spring = L.opening(4.18,True)
    stone,glass = frame_and_glass(0.,4.18,5,.85,top,spring,Random(41),False,grey,True,.139,.215)
    glazing.put('Hall | End window stone',stone.mesh('End window stone',paint(grey),('carved',)),(0.,L.LENGTH,0.),pi)
    glazing.put('Hall | End window glass',glass.mesh('End window glass',paint(grey,'far_'),('lead','iron')),(0.,L.LENGTH,0.),pi)
    courtyard.objects(grey,paint(grey))


def build(g):
    rng = Random(1373)
    for name,wall in L.walls().items():
        g.chunk('Daylight | '+name)
        g.space(*wall['frame'])
        for i,(x,w,n,sill) in enumerate(wall['openings']):
            surround(g,x,w,rng,name=='Apse',sill,name=='Entrance')
            top,spring = L.opening(w,name=='Apse')
            # Cores of the posts. objects() carves the real ones around them.
            posts = POSTS if name=='Entrance' and i==1 else [x-w/2+w*k/n for k in range(1,n)]
            if name=='Entrance':
                for u in posts:
                    g.box('stone',u,-.002,(sill+spring)/2,POST*.90 if i==1 else .058,.040,spring-sill)
                    g.box('stone',u,-.018,(sill+spring)/2,.016,.108,spring-sill)
    courtyard.build(g)
