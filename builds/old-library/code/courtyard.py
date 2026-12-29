"""Old college court behind the glass.

The low sun stands in the south, a little to the west. The chapel and the gate tower are turned
15 degrees, as in a court that grew over centuries, so their long sides catch that sun while their
fronts stay in cool shade. build() writes everything solid, and hall_check.py tests every polygon of
it against the sunlight that has to reach the hall. objects() adds leaves, grass and the far trees.
"""
import json
from math import cos, sin, pi, tau, hypot, radians, atan2
from random import Random
import layout as L

PALETTE = {
    'ashlar': ((.47,.385,.265), .52, .88), 'rubble': ((.36,.29,.20), .42, .92), 'old_ashlar': ((.44,.355,.24), .48, .9),
    'dressing': ((.52,.45,.33), .56, .85), 'slate': ((.215,.190,.155), .30, .74), 'void': ((.010,.009,.008), .05, .9),
    'court_glass': ((.020,.024,.026), .10, .12), 'court_lead': ((.09,.085,.08), .2, .5),
    'lawn': ((.050,.062,.018), .25, .95), 'path': ((.43,.36,.26), .50, .96), 'soil': ((.070,.050,.034), .2, .95),
    'blade': ((.115,.165,.030), .33, .60), 'straw': ((.36,.29,.12), .5, .7), 'bark': ((.115,.088,.062), .24, .95),
    'maple': ((.60,.34,.02), .42, .55), 'olive': ((.34,.33,.06), .40, .55), 'elm': ((.80,.55,.03), .5, .55),
    'ivy': ((.055,.088,.028), .26, .42), 'creeper': ((.42,.07,.02), .30, .55), 'hedge': ((.040,.060,.020), .22, .8),
    'backdrop': ((.6,.6,.6), .6, 1.),
}
TURN = radians(15)
ALONG,OUT = (-sin(TURN),cos(TURN)),(-cos(TURN),-sin(TURN))     # north along the chapel, and out of its long wall
CHAPEL,TOWER = (12.9,-12.5),(5.78,-19.45)
GROUND = -.23

# ---------------------------------------------------------------- solid things


def arcs(x, z, w, h, sharp=1.75, n=7, rise=None):
    """Outline of a pointed opening from the left springing over the apex to the right one."""
    half = w/2
    rise = rise or .80*w
    spring = z+h-rise
    left = [(x-half*(1-(k/n)**sharp),spring+rise*sin(.5*pi*k/n)) for k in range(n+1)]
    return left+[(2*x-u,v) for u,v in left[-2::-1]],spring


def lancet(g, x, z, w, h, depth=.20, lights=1, key='dressing', n=7):
    """Window in a wall whose face lies at y=0: moulded frame, posts, tracery, dark leaded glass."""
    line,spring = arcs(x,z,w,h,n=n)
    half = w/2
    g.face('court_glass',[(x-half,z),(x+half,z)]+line[::-1],.006,.008)
    for s in (-1,1):
        g.box(key,x+s*(half+.085),.055,(z+spring)/2,.17,depth,spring-z)
        g.box(key,x+s*(half+.020),.075,(z+spring)/2,.05,depth+.07,spring-z)
    for (a,b),(c,d) in zip(line[:-1],line[1:]):
        m = hypot(c-a,d-b)
        ox,oz = -(d-b)/m,(c-a)/m
        g.bar(key,a+ox*.085,b+oz*.085,c+ox*.085,d+oz*.085,.055,.17,depth)
        g.bar(key,a+ox*.225,b+oz*.225,c+ox*.225,d+oz*.225,.10,.085,.17)
    g.prism(key,[(x-half-.26,-.02,z-.17),(x+half+.26,-.02,z-.17),(x+half+.26,.20,z-.17),(x-half-.26,.20,z-.17)],
            [(x-half-.26,-.02,z+.02),(x+half+.26,-.02,z+.02),(x+half+.26,.17,z-.09),(x-half-.26,.17,z-.09)])
    p = w/lights
    foot = spring-.30*p
    for k in range(1,lights):
        u = x-half+p*k
        g.box(key,u,.055,(z+spring+.30*w*(1-abs(2*k/lights-1)))/2,.085,.11,spring-z+.30*w*(1-abs(2*k/lights-1)))
    if lights>1:
        for k in range(lights):
            a = x-half+p*(k+.5)
            head,_ = arcs(a,foot-.2,p,.2+.62*p,n=4,rise=.62*p)
            for (q,r),(s,t) in zip(head[:-1],head[1:]):
                g.bar(key,q,r,s,t,.050,.065,.10)
    m = max(2,round((spring-z)/.30))
    for k in range(1,m):
        g.box('court_lead',x,.016,z+(spring-z)*k/m,w,.010,.016)


def buttress(g, x, top, w=.62, key='old_ashlar', reach=1.):
    """Stepped support with sloping weatherings."""
    for a,b,d in ((-.3,.42*top,.95*reach),(.42*top,.76*top,.68*reach),(.76*top,top,.42*reach)):
        g.box(key,x,d*.5,(a+b)*.5,w,d,b-a)
        g.prism('dressing',[(x-w*.54,0,b),(x+w*.54,0,b),(x+w*.54,d+.05,b),(x-w*.54,d+.05,b)],
                [(x-w*.54,0,b+.36),(x+w*.54,0,b+.36),(x+w*.54,.03,b+.36),(x-w*.54,.03,b+.36)])


def roof(g, x0, x1, eaves, ridge, depth, rng, sag=.05):
    """Stone slates over old rafters. The ridge sinks in the middle and the courses run a little wild."""
    n = 14
    dip = lambda u: -sag*sin(pi*(u-x0)/(x1-x0))-.018*sin(2.3*u)
    rows = max(4,round(hypot(depth/2,ridge-eaves)/.62))
    for side in (0,1):
        for r in range(rows):
            for k in range(n):
                a,b = x0+(x1-x0)*k/n,x0+(x1-x0)*(k+1)/n
                pts = []
                for u,t in ((a,r/rows),(b,r/rows),(b,(r+1)/rows),(a,(r+1)/rows)):
                    y,z = .26-(depth/2+.26)*t,eaves-.12+(ridge-eaves+.12)*t+dip(u)*t+.012*sin(5.1*u+r)
                    pts.append((u,-depth-y if side else y,z))
                if side:
                    pts = pts[::-1]
                g.prism('slate',[(p[0],p[1],p[2]-.06) for p in pts],pts)
    for k in range(n):
        a,b = x0+(x1-x0)*k/n,x0+(x1-x0)*(k+1)/n
        z,w = ridge+dip(a)-.03,ridge+dip(b)-.03
        g.prism('dressing',[(a,-depth/2-.15,z-.09),(b,-depth/2-.15,w-.09),(b,-depth/2+.15,w-.09),(a,-depth/2+.15,z-.09)],
                [(a,-depth/2-.05,z+.09),(b,-depth/2-.05,w+.09),(b,-depth/2+.05,w+.09),(a,-depth/2+.05,z+.09)])


def gable(g, x, w, eaves, apex, depth, key='ashlar'):
    g.face(key,[(x-w*.5,-.3),(x+w*.5,-.3),(x+w*.5,eaves),(x,apex),(x-w*.5,eaves)],-depth*.5,depth)
    for s in (-1,1):
        g.bar('dressing',x+s*(w*.5+.10),eaves-.05,x,apex+.10,-.09,.20,.46)
        g.box('dressing',x+s*(w*.5+.03),-.05,eaves-.02,.44,.52,.30)
    g.rod('dressing',(x,-.09,apex+.05),(x,-.09,apex+.62),.07,.035,n=8)
    g.rod('dressing',(x,-.09,apex+.40),(x,-.09,apex+.52),.12,.09,n=8)


def chimney(g, x, y, base, top):
    g.box('ashlar',x,y,(base+top)*.5,1.02,.62,top-base)
    for z,w in ((top-.05,1.16),(top-.42,1.10)):
        g.box('dressing',x,y,z,w,.76,.11)
    for s in (-1,1):
        g.rod('ashlar',(x+s*.26,y,top),(x+s*.26,y,top+.62),.15,.12,n=8)


def arcade(g, x, w, z, h, top, thick, y=0., key='ashlar', rise=None, moulded=True):
    """The wall above an open arch, from its springing up to top. Piers stand to both sides."""
    line,spring = arcs(x,z,w,h,n=8,rise=rise)
    for (a,b),(c,d) in zip(line[:-1],line[1:]):
        g.face(key,[(a,b),(c,d),(c,top),(a,top)],y-thick/2,thick)
        if moulded:
            m = hypot(c-a,d-b)
            ox,oz = -(d-b)/m,(c-a)/m
            g.bar('dressing',a+ox*.07,b+oz*.07,c+ox*.07,d+oz*.07,y-thick/2,.16,thick+.07)
            g.bar('dressing',a+ox*.21,b+oz*.21,c+ox*.21,d+oz*.21,y+.03,.075,.14)
    return spring


def cloister(g, rng):
    """South range. Kept low, so that the sun clears its ridge and reaches the near grass."""
    g.space((0,-17.6,0))
    x0,x1,pitch,w = -22.,3.3,2.62,1.92
    g.box('rubble',(x0+x1)/2,-3.25,1.15,x1-x0,.30,2.7)
    g.box('path',(x0+x1)/2,-1.6,-.20,x1-x0,3.1,.10)
    n = 9
    left = x0
    for k in range(n):
        x = x1-1.35-(n-1-k)*pitch
        a,b = x-w/2,x+w/2
        g.box('ashlar',(left+a)/2,-.24,1.10,a-left,.48,2.64)
        arcade(g,x,w,.34,1.74,2.42,.48,rise=.86)
        # Low wall below, a post and two small arches inside, all open to the dark walk.
        g.box('ashlar',x,-.24,.08,w,.44,.56)
        g.box('dressing',x,-.22,.38,w+.05,.56,.09)
        g.box('dressing',x,-.24,1.02,.10,.16,1.25)
        for s in (-1,1):
            head,_ = arcs(x+s*w/4,1.10,w/2,.72,n=5,rise=.46)
            for (p,q),(r,t) in zip(head[:-1],head[1:]):
                g.bar('dressing',p,q,r,t,-.24,.075,.13)
        buttress(g,(left+a)/2 if k else a-.35,1.86,.40,reach=.62)
        left = b
    g.box('ashlar',(left+x1)/2,-.24,1.10,x1-left,.48,2.64)
    g.box('dressing',(x0+x1)/2,.03,2.38,x1-x0,.18,.13)
    g.box('dressing',(x0+x1)/2,.05,-.10,x1-x0,.20,.20)
    roof(g,x0,x1,2.46,3.58,3.5,rng,.04)


def chapel(g, rng):
    ox,oy = CHAPEL
    half,deep,wall,ridge = 7.5,7.4,6.2,9.9
    g.space((ox,oy,0),ALONG,OUT)
    g.box('ashlar',0,-deep/2,wall/2-.15,2*half,deep,wall+.3)
    for z,h,d in ((.16,.24,.26),(1.28,.13,.17),(wall-.10,.24,.30)):
        g.box('dressing',0,.02,z,2*half+.12,d,h)
    roof(g,-half+.25,half-.25,wall+.10,ridge,deep,rng,.09)
    for k in range(5):
        x = -half+1.62+k*2.94
        lancet(g,x,1.62,1.62,3.95,lights=3,n=9)
        if k:
            buttress(g,x-1.47,5.35,.50,reach=.52)
    for x in (-half+.3,half-.3):
        buttress(g,x,5.6,.62,reach=.62)
    # Lead pipes with hoppers, one of them bent.
    for x,q in ((-half+3.6,.0),(half-4.0,.05)):
        g.rod('court_lead',(x,.12,wall-.35),(x+q,.12,.1),.055,.055,n=8)
        g.box('court_lead',x,.14,wall-.28,.26,.22,.24)
    # North gable, towards the library.
    c = (ox+half*ALONG[0],oy+half*ALONG[1],0)
    g.space(c,(-OUT[0],-OUT[1]),ALONG)
    gable(g,deep/2,deep+.1,wall+.2,ridge+.45,.6)
    lancet(g,deep/2,1.9,2.9,4.9,.26,lights=4,n=11)
    lancet(g,deep/2,7.5,.60,1.0,.18)
    for z in (.16,1.40):
        g.box('dressing',deep/2,.04,z,deep+.2,.22,.20)
    for x in (.32,deep-.32):
        buttress(g,x,5.5,.66)


def tower(g):
    """Gate tower. Its passage is open, so sunlight falls through it onto the grass."""
    w,deep,top = 3.7,3.7,10.4
    g.space((*TOWER,0),(-OUT[0],-OUT[1]),ALONG)
    for y,arch,h in ((0.,2.05,2.95),(-deep+.55,2.70,3.05)):
        side = (w-arch)/2
        for s in (-1,1):
            g.box('old_ashlar',s*(w/2-side/2),y-.275,1.55,side,.55,3.8)
        arcade(g,0,arch,GROUND,h-GROUND,3.55,.55,y,'old_ashlar',rise=1.15,moulded=y==0)
    for s in (-1,1):
        g.box('old_ashlar',s*(w/2-.15),-deep/2,1.55,.30,deep,3.8)
    g.box('old_ashlar',0,-deep/2,(3.45+top)/2,w,deep,top-3.45)
    g.box('path',0,-deep/2,GROUND+.02,w-.5,deep+.8,.05)
    for z in (3.62,6.75,9.35):
        g.box('dressing',0,-deep/2,z,w+.20,deep+.20,.16)
    for s in (-1,1):
        buttress(g,s*(w/2-.24),8.2,.46,reach=.62)
    for k in range(5):
        u = -w/2+.27+k*(w-.54)/4
        for a,b in ((u,-.17),(u,-deep+.17)):
            g.box('old_ashlar',a,b,top+.40,.50,.34,.80)
            g.box('dressing',a,b,top+.84,.58,.44,.09)
        for s in (-1,1):
            g.box('old_ashlar',s*(w/2-.17),-.27-k*(deep-.54)/4,top+.40,.34,.50,.80)
            g.box('dressing',s*(w/2-.17),-.27-k*(deep-.54)/4,top+.84,.44,.58,.09)
    lancet(g,0,4.15,1.10,1.95,.22,lights=2)
    for s in (-1,1):
        lancet(g,s*.62,7.15,.70,1.75,.22)
    # Window and arrow slit in the west side, where the sun rakes along.
    g.space((TOWER[0]+OUT[0]*w/2,TOWER[1]+OUT[1]*w/2,0),ALONG,OUT)
    lancet(g,-deep/2,7.15,.80,1.75,.22)
    lancet(g,-deep/2,4.35,.42,1.30,.18)
    # Stair turret on the far corner.
    g.space((*TOWER,0),(-OUT[0],-OUT[1]),ALONG)
    for a,b,r,q,key in ((-.3,11.7,.86,.84,'old_ashlar'),(11.7,11.9,.98,.98,'dressing'),(11.9,13.7,.92,.04,'slate')):
        g.rod(key,(w/2,-.42,a),(w/2,-.42,b),r,q,n=8)
    # Garden wall from the tower to the chapel, with a door.
    a,b = (7.75,-19.35),(13.3,-20.3)
    l = hypot(b[0]-a[0],b[1]-a[1])
    u = ((b[0]-a[0])/l,(b[1]-a[1])/l)
    g.space((*a,0),u,(-u[1],u[0]))
    g.box('rubble',l/2,-.25,1.35,l,.50,3.3)
    for k in range(9):
        g.prism('dressing',[(l*k/9+.01,-.56,3.0),(l*(k+1)/9-.01,-.56,3.0),(l*(k+1)/9-.01,.06,3.0),(l*k/9+.01,.06,3.0)],
                [(l*k/9+.01,-.31,3.22),(l*(k+1)/9-.01,-.31,3.22),(l*(k+1)/9-.01,-.19,3.22),(l*k/9+.01,-.19,3.22)])
    lancet(g,2.6,-.2,1.0,2.2,.18)


def east_range(g, rng):
    g.space((22.4,4.,0),(-sin(.17),cos(.17)),(-cos(.17),-sin(.17)))
    g.box('ashlar',0,-2.6,2.65,44,5.2,5.9)
    for z,h in ((.12,.20),(2.92,.15),(5.42,.18)):
        g.box('dressing',0,.03,z,44.1,.18,h)
    roof(g,-22,22,5.55,8.45,5.2,rng,.10)
    for k,x in enumerate((-18.4,-14.9,-11.3,-7.9,-4.1,-.6,3.2,6.9,10.4)):
        lancet(g,x,.80,1.30 if k%3 else 1.75,1.62,lights=2 if k%3 else 3)
        if k%4!=2:
            lancet(g,x+.12*((k*5)%3-1),3.45,1.18,1.42+.16*((k*7)%3),lights=2)
        if k%2:
            buttress(g,x+1.75,3.9,.55)
    for x,w,top in ((-9.6,3.7,8.9),(1.4,3.1,8.4),(12.6,3.9,9.0)):
        g.box('ashlar',x,.20,2.6,w,.5,5.9)
        g.face('ashlar',[(x-w/2,5.4),(x+w/2,5.4),(x,top)],.2,.5)
    for x,top in ((-15.4,10.7),(-3.2,10.3),(7.7,10.9)):
        chimney(g,x,-2.6,7.6,top)


def ground(g):
    g.space()
    z = GROUND-.05
    for x0,x1,y0,y1 in ((-40,40,-70,-.45),(6.75,40,-.45,28.),(-60,60,28.4,72),(-60,-6.75,-.45,28.4)):
        g.box('lawn',(x0+x1)/2,(y0+y1)/2,z,x1-x0,y1-y0,.10)
    z = GROUND+.004
    for x0,x1,y0,y1 in ((-30,34,-2.45,-.62),(-24,3.2,-17.4,-16.0)):
        g.box('path',(x0+x1)/2,(y0+y1)/2,z,x1-x0,y1-y0,.014)
    # The walk from the gate to the library bends a little.
    pts = [(5.5,-19.0),(4.9,-15.5),(4.6,-11.),(4.75,-6.5),(5.1,-2.4)]
    for (a,b),(c,d) in zip(pts[:-1],pts[1:]):
        g.prism('path',[(a-.8,b,z-.005),(a+.8,b,z-.005),(c+.8,d,z-.005),(c-.8,d,z-.005)],
                [(a-.8,b,z+.004),(a+.8,b,z+.004),(c+.8,d,z+.004),(c-.8,d,z+.004)])
    # Edging stones, each set a little differently.
    rng = Random(5)
    x = -12.
    while x<20.:
        w = rng.uniform(.55,.95)
        if not 4.2<x+w/2<5.95:
            g.box('dressing',x+w/2,-2.52+rng.uniform(-.012,.012),GROUND+rng.uniform(.012,.034),w-.012,.12,.10,lean=rng.uniform(-.01,.01))
        x += w
    # A sundial on two worn steps.
    x,y = 1.95,-8.3
    for r,a,b in ((.74,-.02,.15),(.50,.15,.31)):
        g.rod('dressing',(x,y,GROUND+a),(x,y,GROUND+b),r,r*.985,n=8)
    for r,q,a,b in ((.20,.17,.31,.44),(.125,.105,.44,1.22),(.17,.19,1.22,1.30),(.225,.225,1.30,1.355)):
        g.rod('dressing',(x,y,GROUND+a),(x,y,GROUND+b),r,q,n=14)
    g.prism('court_lead',[(x-.004,y-.09,1.13),(x+.004,y-.09,1.13),(x+.004,y+.10,1.13),(x-.004,y+.10,1.13)],
            [(x-.004,y+.085,1.27),(x+.004,y+.085,1.27),(x+.004,y+.10,1.27),(x-.004,y+.10,1.27)])
    # Garden walls to the west and north. The northern one is low, so the end window looks out over it.
    g.box('rubble',0,41.5,.42,70,.5,1.4)
    g.box('dressing',0,41.5,1.16,70,.66,.12)
    for x in (-1.75,1.55):
        g.box('ashlar',x,41.5,.80,.62,.62,2.1)
        g.box('dressing',x,41.5,1.90,.80,.80,.14)
        g.rod('dressing',(x,41.5,1.97),(x,41.5,2.42),.25,.03,n=10)
    g.prism('path',[(-1.,28.6,GROUND-.004),(1.1,28.6,GROUND-.004),(.9,41.4,GROUND-.004),(-1.1,41.4,GROUND-.004)],
            [(-1.,28.6,GROUND+.006),(1.1,28.6,GROUND+.006),(.9,41.4,GROUND+.006),(-1.1,41.4,GROUND+.006)])
    g.box('rubble',-19,12,1.0,.5,60,2.6)
    g.box('dressing',-19,12,2.36,.66,60,.14)


def build(g):
    rng = Random(774130)
    for name,part in (('Ground',ground),('Cloister',lambda g: cloister(g,rng)),('Chapel',lambda g: chapel(g,rng)),
                      ('Tower',tower),('East range',lambda g: east_range(g,rng))):
        g.chunk('Courtyard | '+name)
        part(g)
    g.space()


# ---------------------------------------------------------------- leaves, grass, far trees

def shades(p, margin=.10):
    """True when something at p would keep the sun from the south windows."""
    x,y,z = p
    return y<0 and z+margin-y*L.SUN[2]/L.SUN[1]>.84 and abs(x-y*L.SUN[0]/L.SUN[1])<L.HALF+margin


def leaf(out, key, kind, at, size, rng, normal=(0,0,1), loose=1.):
    """One leaf cut to the outline of a photographed one. loose tips it away from the given normal."""
    n = [c+rng.gauss(0,.45*loose) for c in normal]
    m = hypot(*n) or 1.
    n = [c/m for c in n]
    a = (rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1)-.35*loose)
    d = sum(p*q for p,q in zip(a,n))
    u = [p-d*q for p,q in zip(a,n)]
    m = hypot(*u) or 1.
    u = [c/m for c in u]
    v = (n[1]*u[2]-n[2]*u[1],n[2]*u[0]-n[0]*u[2],n[0]*u[1]-n[1]*u[0])
    fold = rng.uniform(.0,.35)
    pts = []
    for p,q in kind['shape']:
        up = fold*abs(q)*size
        pts.append(tuple(c+size*(p*i+q*j)+up*k for c,i,j,k in zip(at,u,v,n)))
    out.add(key,pts,[tuple(range(len(pts)))],kind['uv'])


def sprays(kinds, key, size, count, reach, flat, seed, number, paint, droop=.25):
    """Small leafy twigs. A crown is made of a few hundred copies of these."""
    from glazing import Shape, tube
    made = []
    for k in range(number):
        rng = Random(seed+k)
        s = Shape()
        ends = []
        for j in range(4):
            a,l = tau*j/4+rng.uniform(-.5,.5),reach*rng.uniform(.6,1.)
            line = [(cos(a)*l*q+rng.gauss(0,.02)*reach,sin(a)*l*q+rng.gauss(0,.02)*reach,flat*l*(.5*q-droop*2*q*q)) for q in (0,.35,.7,1.)]
            tube(s,'bark',line,[.010*reach/.4,.007*reach/.4,.005*reach/.4,.002*reach/.4],n=4)
            ends += line[1:]
        for j in range(count):
            p = rng.choice(ends)
            at = tuple(c+rng.gauss(0,reach*q) for c,q in zip(p,(.20,.20,.16*flat+.05)))
            leaf(s,key,rng.choice(kinds),at,size*rng.uniform(.65,1.2),rng,(0,0,1),1.25)
        made.append(s.mesh(f'{key} spray {seed}-{k}',paint))
    return made


def grow(name, at, scale, turn, twigs, spacing, rng, paint, keep=1., avoid=None, size=1.):
    """Plant the old tree: trunk and limbs of the scanned model, and leafy twigs where its crown has leaves."""
    import numpy as np
    from glazing import Shape, put, PHOTOS
    z = np.load(PHOTOS/'tree.npz')
    c,s = cos(turn),sin(turn)
    move = lambda v: np.stack((at[0]+scale*(v[:,0]*c-v[:,1]*s),at[1]+scale*(v[:,0]*s+v[:,1]*c),at[2]+scale*v[:,2]),1)
    bad = lambda q: shades(q,.12) or (avoid is not None and avoid(q))
    wood = Shape()
    wood.add('bark',move(z['trunk_v']),z['trunk_f'],z['trunk_uv'])
    limbs = move(z['limb_v'])
    drop = np.array([bad(q) for q in limbs.tolist()])
    faces = z['limb_f'][~drop[z['limb_f']].any(1)]
    wood.add('bark',limbs,faces,limbs[:,[0,2]])
    put(f'Hall | Courtyard {name} wood',wood.mesh(f'{name} wood',paint,('bark',)))
    count = 0
    for p,n in zip(move(z['leaf_p']).tolist(),z['leaf_n'].tolist()):
        if rng.random()>keep*(.55+.45*min(1.,n/150)) or bad((p[0],p[1],p[2]+.22*size)):
            continue
        o = put(f'Hall | Courtyard {name} twig {count}',rng.choice(twigs),p,rng.uniform(0,tau),size*rng.uniform(.8,1.25))
        o.rotation_euler = (rng.gauss(0,.35),rng.gauss(0,.35),rng.uniform(0,tau))
        count += 1
    return count


def turf(seed, blades, paint, tall=1.):
    """One square metre of old lawn, uneven, with some dry stalks."""
    import numpy as np
    from glazing import Shape, lattice
    r = np.random.default_rng(seed)
    n = blades
    root = r.uniform(-.53,.53,(n,2))
    clump = .5+.5*lattice(np.column_stack((root*7.,np.full(n,seed*1.7))),seed)
    h = (.026+.040*clump*r.uniform(.4,1.,n))*tall
    a,lean = r.uniform(0,tau,n),r.uniform(.15,1.05,n)*h
    wide = r.uniform(.0016,.0030,n)
    d = np.stack((np.cos(a),np.sin(a)),1)
    e = np.stack((-d[:,1],d[:,0]),1)
    p = np.zeros((n,5,3))
    for k,(up,out,w) in enumerate(((0.,0.,1.),(0.,0.,-1.),(.62,.30,-.8),(.62,.30,.8),(1.,1.,0.))):
        p[:,k,:2] = root+d*(lean*out)[:,None]+e*(wide*w)[:,None]
        p[:,k,2] = h*up*(1-.25*(lean/h)*out)
    base = np.arange(n)[:,None]*5
    s = Shape()
    dry = r.random(n)<.10+.10*(clump>.8)
    uv = np.tile([(0,0),(1,0),(1,.6),(0,.6),(.5,1)],(n,1,1)).astype(float)
    for key,pick in (('blade',~dry),('straw',dry)):
        q = p[pick]
        b = np.arange(len(q))[:,None]*5
        s.add(key,q,b+np.array([[0,1,2,3]]),uv[pick])
        s.add(key,q,b+np.array([[3,2,4]]),uv[pick])
    return s.mesh(f'Turf {seed}',paint)


def climber(name, wall, spots, patch, rng):
    """Hang leafy patches on a wall. wall is its origin and the direction it faces. spots are (along, up, size)."""
    from glazing import put
    (ox,oy),(nx,ny) = wall
    ux,uy = ny,-nx
    for k,(a,z,size) in enumerate(spots):
        p = (ox+ux*a+nx*.05,oy+uy*a+ny*.05,z)
        if shades((p[0]+nx*.2,p[1]+ny*.2,z+.62*size)):
            continue
        put(f'Hall | Courtyard {name} {k}',rng.choice(patch),p,atan2(-nx,ny),size)


def patches(kinds, key, size, count, seed, number, paint, thick=.13):
    """A square metre of climber, thinner towards its rim. It faces +y."""
    from glazing import Shape
    out = []
    for k in range(number):
        rng = Random(seed+k)
        s = Shape()
        for _ in range(count):
            x,z = rng.gauss(0,.30),rng.gauss(0,.30)
            if hypot(x,z)>.72:
                continue
            y = max(.015,rng.gauss(.4,.35)*thick*(1.15-hypot(x,z)))
            leaf(s,key,rng.choice(kinds),(x,y,z),size*rng.uniform(.6,1.25),rng,(0,1,.35),.7)
        out.append(s.mesh(f'{key} patch {seed}-{k}',paint))
    return out


def spread(rng, root, width, height, stems):
    """Places for climber patches. Each stem wanders up its own way, thins out and stops where it likes."""
    out = []
    for k in range(stems):
        x,z = root+rng.gauss(0,.16)*width,GROUND+.22
        top = height*(1. if k==0 else rng.uniform(.30,.92))
        lean = rng.uniform(-.42,.42)*width
        while z<top:
            t = z/top
            size = (1.12-.62*t)*rng.uniform(.62,1.15)
            if rng.random()<.90-.25*t:
                out.append((x+rng.gauss(0,.13)*width,z,size))
            x += lean*.16+rng.gauss(0,.13)*width
            z += rng.uniform(.18,.40)*(1.1-.4*t)
    return out


def hedge(name, a, b, wide, high, seed, paint, step=.05, wild=1.):
    """A clipped hedge that nobody clips straight."""
    import numpy as np
    from glazing import Shape, rough, put
    l = hypot(b[0]-a[0],b[1]-a[1])
    m,ring = max(2,round(l/step)),[]
    for p,q in (((-.5,0.),(-.5,1.)),((-.5,1.),(.5,1.)),((.5,1.),(.5,0.))):
        k = round((high if p[0]==q[0] else wide)/step)
        ring += [(p[0]+(q[0]-p[0])*i/k,p[1]+(q[1]-p[1])*i/k) for i in range(k)]
    ring = np.array(ring+[(.5,0.)])*(wide,high)
    n = len(ring)
    t = np.linspace(0,1,m)
    u = np.array(((b[0]-a[0])/l,(b[1]-a[1])/l))
    side = np.array((-u[1],u[0]))
    P = np.zeros((m,n,3))
    P[:,:,:2] = (np.array(a)+np.outer(t,np.array(b)-np.array(a)))[:,None]+ring[None,:,:1]*side
    P[:,:,2] = GROUND+ring[None,:,1]
    flat = P.reshape(-1,3)
    out = np.zeros((n,3))
    out[:,:2] = (ring[:,:1]/wide*1.6)*side
    out[:,2] = np.clip(ring[:,1]/high*1.6-.6,0,1)
    out /= np.maximum(np.linalg.norm(out,axis=1),.2)[:,None]
    push = wild*(.055*rough(flat,2.2/wild,seed)+.045*rough(flat,9./wild,seed+5)+.03*rough(flat,24./wild,seed+9))
    flat = flat+np.tile(out,(m,1))*push[:,None]
    i,k = np.meshgrid(np.arange(m-1),np.arange(n-1),indexing='ij')
    c = (i*n+k).ravel()
    s = Shape()
    s.add('hedge',flat,np.stack((c,c+n,c+n+1,c+1),1),flat[:,[0,2]])
    put(f'Hall | Courtyard {name}',s.mesh(name,paint))


def backdrop(paint):
    """Photographed autumn trees and evening sky, far away. Only eyes see it. It gives no light and no shadow."""
    from glazing import Shape, put
    cx,cy,cz,r,low,top = 0.,4.,1.64,74.,-5.,52.
    s = Shape()
    yaw = [k*3. for k in range(121)]
    rise = [low,-2.,0.,3.,6.,10.,15.,21.,28.,36.,44.,top]
    pts,uv = [],[]
    for e in rise:
        for a in yaw:
            c = cos(radians(e))
            pts.append((cx+r*c*sin(radians(a)),cy+r*c*cos(radians(a)),cz+r*sin(radians(e))))
            # The photo's sun stands at 215.95 degrees from its left edge, ours at 188.1.
            uv.append(((a+27.85)/360.,(e-low)/(top-low)))
    n = len(yaw)
    s.add('backdrop',pts,[(j*n+k,(j+1)*n+k,(j+1)*n+k+1,j*n+k+1) for j in range(len(rise)-1) for k in range(n-1)],uv)
    o = put('Hall | Courtyard far trees',s.mesh('Far trees',paint))
    for way in ('diffuse','glossy','volume_scatter','shadow'):
        setattr(o,'visible_'+way,False)


def objects(grey, paint):
    from glazing import PHOTOS, put
    if grey:
        return
    rng = Random(2207)
    leaves = json.loads((PHOTOS/'leaves.json').read_text())
    warm = lambda q: q['colour'][1]>.36*q['colour'][0] and q['colour'][0]>.25
    gold = [q for q in leaves['maple'] if warm(q)]
    red = [q for q in leaves['maple'] if not warm(q) and q['colour'][0]>.2]
    backdrop(paint)

    # Trees. The small one on the grass glows in front of the cloister, the others stand clear of the hall's sun.
    big = sprays(gold,'maple',.115,46,.50,.55,100,8,paint)+sprays(gold,'olive',.115,46,.50,.55,140,7,paint)
    small = sprays(gold,'maple',.085,30,.30,.6,200,8,paint)
    in_chapel = lambda q: ((q[0]-CHAPEL[0])*OUT[0]+(q[1]-CHAPEL[1])*OUT[1]<.55 and
                           (q[0]-CHAPEL[0])*ALONG[0]+(q[1]-CHAPEL[1])*ALONG[1]<7.9 and q[2]<10)
    tally = [grow('mulberry',(-.95,-12.9,GROUND),.205,1.1,small,0,rng,paint,.36,size=.95),
             grow('lime by the chapel',(10.2,-2.3,GROUND),.300,2.6,small,0,rng,paint,.62,in_chapel,1.25),
             grow('old lime',(15.4,8.4,GROUND),.50,.4,big,0,rng,paint,.80),
             grow('north lime',(-5.6,47.5,GROUND),.50,3.9,big,0,rng,paint,.30,size=1.0),
             grow('north elm',(8.6,55.,GROUND),.62,5.2,big,0,rng,paint,.40,size=1.2)]

    # Lawn. Shared square metres of real blades, turned at random.
    near = [turf(k,2600,paint) for k in range(4)]
    walk = lambda x,y: abs(x-(4.6+.035*(y+11)**2/8))<.98
    for i in range(-8,14):
        for j in range(3,17):
            x,y = i+.5,-j-.02
            a = (x-CHAPEL[0])*OUT[0]+(y-CHAPEL[1])*OUT[1]
            if walk(x,y) or a<.2 or y<-15.55 or hypot(x-1.95,y+8.3)<.62:
                continue
            o = put(f'Hall | Courtyard turf {i} {j}',near[(i*7+j*3)%4],(x,y,GROUND-.004),pi/2*rng.randrange(4),1.)
            o.scale = (1.,1.,rng.uniform(.75,1.25))

    # Fallen leaves, thick under the crowns and in the corners where the wind leaves them.
    from glazing import Shape
    litter = []
    for k in range(5):
        r = Random(300+k)
        s = Shape()
        for _ in range(17):
            leaf(s,'creeper' if r.random()<.12 else 'maple',r.choice(gold+red),(r.uniform(-.6,.6),r.uniform(-.6,.6),r.uniform(.022,.050)),
                 r.uniform(.060,.105),r,(0,0,1),.42)
        litter.append(s.mesh(f'Litter {k}',paint))
    spots = [(rng.gauss(-.95,1.9),rng.gauss(-12.7,1.7)) for _ in range(34)]+[(rng.gauss(10.,2.2),rng.gauss(-2.6,1.5)) for _ in range(40)]
    spots += [(rng.uniform(-5,9),rng.uniform(-15.4,-.75)) for _ in range(46)]+[(rng.uniform(-6,9),rng.gauss(-.85,.12)) for _ in range(14)]
    for k,(x,y) in enumerate(spots):
        a = (x-CHAPEL[0])*OUT[0]+(y-CHAPEL[1])*OUT[1]
        if y>-.7 or a<.6:
            continue
        ground_ = GROUND-.012 if walk(x,y) or y>-2.4 else GROUND
        put(f'Hall | Courtyard litter {k}',litter[k%5],(x,y,ground_),rng.uniform(0,tau),rng.uniform(.8,1.15))

    # Climbers.
    green = patches(leaves['ivy'],'ivy',.105,210,400,4,paint)
    crimson = patches(red+gold[:3],'creeper',.115,190,440,4,paint)
    front = (TOWER[0]+OUT[0]*1.85,TOWER[1]+OUT[1]*1.85)
    # climber() counts along the wall to the right of someone who looks at it. On fronts that face
    # north that leads east, away from the corner. On walls that face the lawn it leads north.
    climber('tower ivy',(front,ALONG),spread(rng,.42,.55,5.6,6),green,rng)
    climber('tower side ivy',(front,OUT),[(-abs(a),z,s) for a,z,s in spread(rng,.7,1.2,4.6,6)],green,rng)
    north = (CHAPEL[0]+7.5*ALONG[0],CHAPEL[1]+7.5*ALONG[1])
    climber('gable ivy',(north,ALONG),[(a,z,s) for a,z,s in spread(rng,1.25,1.0,5.6,9) if a>.1 and (a<2.0 or z<1.6)],green,rng)
    climber('cloister creeper',((-3.35,-17.0),(0.,1.)),spread(rng,.2,1.9,2.1,9),crimson,rng)
    climber('north wall ivy',((0.,41.24),(0.,-1.)),[(s*rng.uniform(2.1,9),rng.uniform(.0,1.1),1.1) for s in (-1,1) for _ in range(26)],green,rng)

    # A hedge in front of the cloister, with a gap at its door, and shrubs along the chapel.
    hedge('hedge left',(-13.,-15.62),(-2.2,-15.62),.52,.66,3,paint)
    hedge('hedge right',(-.6,-15.62),(3.0,-15.62),.52,.62,7,paint)
    # Yew and holly grow against the end wall and darken the foot of its window.
    for k,(a,b,h) in enumerate(((-4.2,-1.75,2.25),(-2.3,-.75,1.70),(1.05,2.45,1.85),(1.9,4.3,2.45))):
        hedge(f'yew {k}',(a,30.6+.5*(k%2)),(b,30.9+.4*(k%2)),1.3,h,31+k,paint,.07,4.2)
    # Dark holly and yew at the edge of the wood. It hides the sports ground in the photo.
    hedge('thicket',(-34.,61.),(36.,63.),3.,3.9,21,paint,.17,9.)
    hedge('north hedge west',(-16.,40.2),(-2.9,40.2),.8,.85,9,paint)
    hedge('north hedge east',(2.8,40.2),(16.,40.2),.8,.75,13,paint)
    return tally


# ---------------------------------------------------------------- surfaces

def hazy(s, shader, plain):
    """Evening air. It pales what is far away, most of all towards the sun. Only eyes see it."""
    g = s.node('NewGeometry')
    away = s.node('VectorMath',operation='DISTANCE')
    s.plug(away,0,g.outputs['Position'])
    s.plug(away,1,(-3.,0.,1.6))
    look = s.node('VectorMath',operation='DOT_PRODUCT')
    s.plug(look,0,g.outputs['Incoming'])
    s.plug(look,1,tuple(-c/hypot(*L.SUN) for c in L.SUN))
    toward = s.smooth(look.outputs['Value'],-.10,.98,.22,1.)
    path = s.node('LightPath')
    eye = s.op('MAXIMUM',path.outputs['Is Camera Ray'],path.outputs['Is Transmission Ray'])
    air = s.node('Emission')
    s.plug(air,'Color',(1.,.80,.56,1.))
    s.plug(air,'Strength',1.9)
    both = s.node('MixShader')
    s.plug(both,0,s.mul(eye,s.mul(toward,s.smooth(away.outputs['Value'],5.,60.,0.,.34))))
    s.plug(both,1,shader)
    s.plug(both,2,air.outputs[0])
    m = plain(both.outputs[0])
    if hasattr(m,'cycles'):
        m.cycles.emission_sampling = 'NONE'       # it is no lamp
    return m


def leafy(s, key, colour, rough, glow, vary):
    """Light falls through a leaf and comes out warmer."""
    lot = s.node('NewGeometry').outputs['Random Per Island']
    tint = s.tone(colour,s.smooth(lot,0.,1.,1.-vary,1.+vary))
    flat = s.principled(tint,rough,Specular_IOR_Level=.35)
    through = s.node('BsdfTranslucent')
    s.plug(through,0,s.mix(tint,glow,1.,'MULTIPLY'))
    both = s.node('MixShader')
    s.plug(both,0,.50)
    s.plug(both,1,flat)
    s.plug(both,2,through.outputs[0])
    return both.outputs[0]


def finish(key, rgb):
    """Weathered outdoor surfaces. Photographs laid along each wall, so nothing needs unwrapping."""
    from shade import Shade
    from glazing import PHOTOS, flat_map
    s = Shade('Hall | '+key)
    s.mat.diffuse_color = (*rgb,1)
    plain = s.surface
    colour = (*rgb,1.)
    if key=='backdrop':
        photo = s.photo(PHOTOS/'trees_and_sky.exr',s.node('TexCoord').outputs['UV'])
        grey_ = s.node('RGBToBW')
        s.plug(grey_,0,photo)
        rgb_ = s.node('SeparateXYZ')
        s.plug(rgb_,0,photo)
        blue = s.smooth(s.op('SUBTRACT',rgb_.outputs[2],rgb_.outputs[0]),.02,.16)       # 1 in the sky, 0 in the trees
        tint = s.mix(photo,grey_.outputs[0],s.line(blue,.44,.10))
        tint = s.tone(tint,(1.14,1.,.86,1.))
        look = s.node('VectorMath',operation='DOT_PRODUCT')
        s.plug(look,0,s.node('NewGeometry').outputs['Incoming'])
        s.plug(look,1,tuple(-c/hypot(*L.SUN) for c in L.SUN))
        near = s.smooth(look.outputs['Value'],.45,1.,0.,1.)
        tint = s.mix(tint,(.66,.59,.47,1),s.mul(near,s.line(blue,.55,.25)))
        light = s.node('Emission')
        s.plug(light,'Color',tint)
        s.plug(light,'Strength',7.)
        m = plain(light.outputs[0])
        if hasattr(m,'cycles'):
            m.cycles.emission_sampling = 'NONE'
        return m
    done = lambda shader: hazy(s,shader,plain)
    p = s.node('NewGeometry').outputs['Position']
    uv = s.node('TexCoord').outputs['UV']
    if key in ('maple','olive','elm','creeper','ivy'):
        photo = s.photo(PHOTOS/{'ivy':'ivy.jpg','elm':'elm.jpg'}.get(key,'maple.jpg'),uv,True)
        by = {'maple':(1.05,1.10,1.4,1),'olive':(.62,.92,2.2,1),'elm':(.9,.95,1.5,1),'creeper':(.72,.62,.8,1),'ivy':(.34,.40,.26,1)}[key]
        glow = {'ivy':(1.3,1.8,.7,1),'creeper':(1.7,1.1,1.,1)}.get(key,(1.45,1.35,.8,1))
        return done(leafy(s,key,s.tone(photo,by),.5 if key!='ivy' else .38,glow,.35))
    if key in ('blade','straw'):
        wide = s.noise(p,.8,3.,.6)
        t = s.tone(colour,s.smooth(wide,.3,.7,.72,1.25))
        t = s.mix(t,(.23,.21,.055,1),s.mul(s.smooth(s.noise(p,.45,4.,.65,.6),.46,.68),.5))
        return done(leafy(s,key,t,.42,(1.25,1.45,.75,1),.35))
    if key=='court_glass':
        return done(s.principled(colour,.07,s.bump(s.noise(p,4.,2.),.010,.7),Specular_IOR_Level=.7))
    mid = s.noise(p,3.1,5.,.62)
    fine = s.noise(p,38.,3.,.6)
    if key in ('ashlar','old_ashlar','rubble','dressing'):
        name,size,tone,deep = {'ashlar':('ashlar',3.0,(1.05,1.07,1.08),.012),'old_ashlar':('worn',2.7,(.62,.75,.88),.022),
                               'rubble':('rubble',2.2,(1.24,1.34,1.39),.030),'dressing':('stone',1.7,(1.09,1.31,1.81),.012)}[key]
        at = flat_map(s,size,key=='dressing')
        broad = s.noise(p,.55,4.,.6)
        photo = s.photo(PHOTOS/(name+'.jpg'),at,True)
        tint = s.tone(photo,(*tone,1.))
        if name=='ashlar':           # the photo is of a clean new wall, so its blocks and joints get more contrast
            grey_ = s.node('RGBToBW')
            s.plug(grey_,0,photo)
            tint = s.tone(tint,s.op('MINIMUM',s.op('POWER',s.mul(grey_.outputs[0],1/.300),2.6),1.6))
        # Rain washes some courses pale and leaves soot below the ledges. Damp climbs from the ground.
        tint = s.tone(tint,s.smooth(broad,.28,.72,.72,1.18))
        tint = s.tone(tint,s.smooth(mid,.25,.75,.74,1.18))
        run = s.noise(s.stretch(p,(2.9,2.9,.22)),1.,4.,.6)
        tint = s.tone(tint,s.smooth(run,.46,.72,1.,.80))
        lichen = s.smooth(s.noise(p,6.4,5.,.66,.6),.60,.72)
        tint = s.mix(tint,(.46,.41,.22,1),s.mul(lichen,.42))
        xyz = s.node('SeparateXYZ')
        s.plug(xyz,0,p)
        wet = s.smooth(s.add(xyz.outputs[2],s.line(mid,1.1,-.55)),-.2,1.0,1.,0.)
        tint = s.mix(tint,(.085,.085,.048,1),s.mul(wet,.55))
        shut = s.node('AmbientOcclusion',samples=3,only_local=False)
        s.plug(shut,'Distance',.35)
        tint = s.tone(tint,s.smooth(shut.outputs['AO'],.2,.8,.55,1.))
        grain = s.bump(s.photo(PHOTOS/(name+'_h.jpg'),at),deep,.9)
        grain = s.bump(mid,.014,.4,grain)
        if key=='dressing':
            soft = s.node('Bevel',samples=2)
            s.plug(soft,'Radius',.022)
            s.plug(soft,'Normal',grain)
            grain = soft.outputs[0]
        return done(s.principled(tint,.92,grain,Specular_IOR_Level=.2))
    if key=='slate':
        at = flat_map(s,3.0)
        tint = s.tone(s.photo(PHOTOS/'slate.jpg',at,True),(0.60,0.64,0.71,1.))
        tint = s.tone(tint,s.smooth(mid,.25,.75,.66,1.3))
        moss = s.smooth(s.noise(p,1.9,5.,.65,.5),.52,.68)
        tint = s.mix(tint,(.125,.120,.040,1),s.mul(moss,.60))
        return done(s.principled(tint,.70,s.bump(s.photo(PHOTOS/'slate_h.jpg',at),.024,.9),Specular_IOR_Level=.35))
    if key=='path':
        tint = s.tone(s.photo(PHOTOS/'path.jpg',flat_map(s,1.6),True),(1.83,1.99,2.80,1.))
        tint = s.tone(tint,s.smooth(mid,.25,.75,.66,1.25))
        return done(s.principled(tint,.95,s.bump(fine,.010,.8),Specular_IOR_Level=.15))
    if key=='bark':
        photo = s.tone(s.photo(PHOTOS/'bark.jpg',uv,True),(.55,.52,.50,1.))
        return done(s.principled(s.tone(photo,s.smooth(mid,.25,.75,.6,1.3)),.92,s.bump(fine,.010,.8),Specular_IOR_Level=.2))
    if key=='hedge':
        t = s.tone(colour,s.smooth(s.noise(p,26.,4.,.7),.30,.70,.25,2.1))
        t = s.tone(t,s.smooth(mid,.25,.75,.65,1.35))
        return done(s.principled(t,.62,s.bump(s.noise(p,30.,4.,.7),.05,1.),Specular_IOR_Level=.3))
    tint = s.tone(colour,s.smooth(mid,.25,.75,.60,1.4))
    if key=='lawn':
        tint = s.tone(tint,s.smooth(s.noise(s.stretch(p,(1.,1.,.3)),70.,3.,.7),.28,.72,.45,1.7))
    return done(s.principled(tint,PALETTE_ROUGH.get(key,.9),s.bump(fine,.010,.7),Specular_IOR_Level=.2))


PALETTE_ROUGH = {k:v[2] for k,v in PALETTE.items()}
