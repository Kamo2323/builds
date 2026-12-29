"""Books on the shelves of the hall."""
import os
from math import cos, log, sin
from random import Random
import kit
import layout as L

PALETTE = {
    'calf0': ((0.13, 0.052, 0.022), 0.26, 0.48),
    'calf1': ((0.235, 0.096, 0.033), 0.31, 0.48),
    'calf2': ((0.11, 0.026, 0.015), 0.34, 0.48),
    'calf3': ((0.061, 0.033, 0.014), 0.38, 0.48),
    'calf4': ((0.245, 0.153, 0.071), 0.42, 0.48),
    'calf5': ((0.185, 0.063, 0.029), 0.26, 0.48),
    'calf6': ((0.074, 0.083, 0.045), 0.31, 0.48),
    'calf7': ((0.323, 0.188, 0.089), 0.34, 0.48),
    'calf8': ((0.356, 0.271, 0.156), 0.38, 0.48),
    'calf9': ((0.09, 0.03, 0.023), 0.42, 0.48),
    'calf10': ((0.155, 0.042, 0.022), 0.26, 0.48),
    'calf11': ((0.044, 0.021, 0.013), 0.31, 0.48),
    'edge': ((0.245, 0.152, 0.076), 0.43, 0.35),
    'oak': ((0.146, 0.08, 0.035), 0.36, 0.44),
    'gilt': ((0.52, 0.267, 0.083), 0.55, 0.4),
    'ebon': ((0.085, 0.04, 0.022), 0.25, 0.48),
    'vellum': ((0.54, 0.409, 0.259), 0.58, 0.72),
}
def spines(key, rgb, rough):
    """Old bindings seen from a few steps away. Every book is one island and gets its own age."""
    from shade import Shade
    s = Shade('Hall | '+key)
    s.mat.diffuse_color = (*rgb,1)
    geo = s.node('NewGeometry')
    p,own = geo.outputs['Position'],geo.outputs['Random Per Island']
    jump = s.node('CombineXYZ')
    for i,k in enumerate((37.,91.,13.)):
        s.plug(jump,i,s.mul(own,k))
    q = s.shift(p,jump.outputs[0])
    tint = s.tone((*rgb,1.),s.line(own,1.05,.42))
    faded = s.op('FRACT',s.mul(own,17.31))
    tint = s.mix(tint,(.235,.150,.078,1.),s.mul(s.smooth(faded,.35,1.),.62))
    tint = s.tone(tint,s.smooth(s.noise(q,19.,5.,.68,.3),.30,.70,.50,1.32))
    tint = s.tone(tint,s.smooth(s.noise(s.stretch(q,(210.,210.,16.)),1.,4.,.7),.32,.68,.64,1.24))
    rubbed = s.smooth(s.noise(q,62.,5.,.70),.585,.68)
    tint = s.mix(tint,(.40,.26,.145,1.),s.mul(rubbed,.60))
    grime = s.node('AmbientOcclusion',samples=3,only_local=False)
    s.plug(grime,'Distance',.05)
    tint = s.tone(tint,s.smooth(grime.outputs['AO'],.15,.70,.34,1.))
    gloss = s.add(rough+.02,s.mul(s.line(s.noise(q,33.,4.,.6),1.,-.5),.5))
    return s.surface(s.principled(tint,gloss,s.bump(s.noise(q,240.,4.,.7),.0004,.6),Specular_IOR_Level=.42))
def finish(key, grey):
    rgb, value, rough = PALETTE[key]
    if key.startswith('calf') and not grey:
        return spines(key,rgb,rough)
    if key in ('oak','edge','ebon') and not grey:
        return kit.timber(key,rgb,rough)
    return kit.simple(key,PALETTE[key],grey)


def volumes(g, rng, left, right, r, z, flush='', near=False):
    """Blocking volumes. In rough light the spine, boards and raised bands read separately."""
    finish = Random(10000*left+100*right+z)
    reverse = flush=='right'
    x = 0.
    last = -1
    while right-left-x>.022:
        w = min(rng.uniform(.028,.066),right-left-x-.0006)
        dep = rng.uniform(.151,.244)
        height = rng.triangular(.185,.326,.259)
        u = right-x-w/2 if reverse else left+x+w/2
        fore = r + rng.uniform(-.026,.006)
        idx = rng.choice((0,0,1,2,3,4,5,6,7,8,9,10,11))
        if last==idx:
            idx = (idx+3)%12
        last = idx
        key = 'calf'+str(idx)
        lean = 0
        if rng.random()<.046 and x>.16 and right-left-x-w>.071:
            lean = rng.uniform(.014,.059)
        # Both intervals bordering the hero start with a square, flush neighbour.
        if x==0 and flush:
            fore,height,dep = r,.247,.179
        shear = -lean if reverse else lean
        g.box(key,u,fore-dep/2,z+height/2,w,dep,height,lean=shear)
        if not g.grey:
            g.box('vellum',u+shear,fore-dep*.54,z+height+.0003,w-.006,dep*.86,.0012)
            band = 'edge' if idx not in (7,8,4) else 'oak'
            if finish.random()<.18:
                band = 'gilt'
            if near or (u<2.74 and finish.random()<.58):
                n = finish.choice((4,4,5,6))
                for i in range(n):
                    t = .078+.844*i/(n-1)
                    g.box(band,u+shear*t,fore+.0003,z+height*t,w-.001,.0035,.0044)
                if idx%3==0:
                    g.box('ebon',u+shear*.766,fore+.0007,z+height*.766,w-.004,.0019,.022)
        x += w+lean+rng.uniform(.0006,.0023)
        if x>.13 and rng.random()<.056:
            x += rng.uniform(.01,.062)


# ---------------------------------------------------------------- the rows of the hall
SAG = .005      # the ends of a shelf stand this much higher than its middle. part_cases.py uses this number too.
# Leather as a camera sees it, linear. Black, brown and red, tan, vellum: each step is about three
# times as bright as the last, and nothing lies between tan and vellum. That is what makes a group countable on a phone.
# Dark hides are a little under the table, because the gold adds some light.
HIDES = {'brown': (.072,.034,.017), 'chestnut': (.088,.038,.017), 'red': (.064,.0145,.0095), 'oxblood': (.072,.013,.009), 'black': (.023,.018,.013), 'green': (.015,.023,.013),
         'navy': (.020,.022,.030), 'drab': (.046,.035,.023), 'tan': (.200,.112,.054), 'vellum': (.375,.285,.170),
         'sunned': (.023,.0092,.0042)}      # stands in for the near black hides on the sunny top shelves, see in_sun()
# What one shelf mostly holds. 'own' is the leather in the photo, darkened to the same table.
THEMES = {'calf': dict(own=5,brown=3.4,chestnut=2.4,tan=1.4,red=.5,oxblood=.5,black=1.2,green=.12,navy=.05,drab=.5),
          'dark': dict(own=2,brown=4,chestnut=1.4,tan=.3,red=.3,oxblood=1.1,black=3.4,green=.3,navy=.1,drab=.3),
          'red': dict(own=2,brown=2.,chestnut=2.,tan=.7,red=3.4,oxblood=2.2,black=.7,green=.2,navy=.05,drab=.2),
          'light': dict(own=2,brown=.8,chestnut=1.4,tan=4.4,red=.2,oxblood=.2,black=.3,green=.1,navy=.05,drab=1.),
          'motley': dict(own=3,brown=2.4,chestnut=2.2,tan=2.2,red=1.,oxblood=.8,black=1.7,green=.5,navy=.35,drab=.8)}


def lum(c):
    return .2126*c[0]+.7152*c[1]+.0722*c[2]


def dye(rng, tone, name, spread=.12):
    """Object colour for one book: the shader greys the photo by 1-alpha and multiplies by rgb. tone is the mean of the photo."""
    b = min(1.28,max(.78,rng.lognormvariate(0,spread)))
    if name=='own':
        f = b*rng.choice((.036,.044,.052,.052,.120))/max(.02,lum(tone))
        return f,f,f,1.
    if name=='vellum':
        # From chalky ivory to parchment that has gone yellow.
        b,old = rng.triangular(.68,1.15,.95),rng.triangular(-.10,.40,.08)
        return tuple(b*c*(1-old*k)/max(.01,t) for c,t,k in zip(HIDES[name],tone,(.0,.22,.95)))+(1.,)
    keep = rng.uniform(.05,.20)
    return tuple(b*c/max(.01,(1-keep)*lum(tone)+keep*t) for c,t in zip(HIDES[name],tone))+(keep,)

def in_sun(rng, tone, name, spread=.12):
    """dye() for the top shelves in the low sun. The picture is exposed for the shade, so there every hide came out peach and black came
    out silver. Deeper, redder hides stay leather. Vellum doesn't stand there."""
    r,g,b,keep = dye(rng,tone,'sunned' if name in ('black','green','navy','drab') else name,spread)
    return (r,g,b,keep) if name in ('black','green','navy','drab','vellum') else (r*.55,g*.495,b*.44,keep)


def arrange(seed, width, clear, level, sun, spec, used, at, mates={}, deep=.262):
    """One shelf as people leave it. Returns books as dicts, in metres from the left end and from the wood.
    how: up, flat or turned. x is the foot the book stands on, lean is positive when the head goes left."""
    rng = Random('row '+seed)
    names = sorted(spec)
    out = []
    theme = THEMES[rng.choices(('calf','dark','red','light','motley'),(5,3,1.2 if sun else .8,0 if sun and level==2 else .4 if sun else 1.2,2.4))[0]]
    # The top shelves stand in the low sun all afternoon: hardly any gold is left there, and vellum would outshine everything.
    glare = sun and level==2
    vellum = rng.choices((0.,.05,.16,.45),(5,4,0,0) if glare else (3,4,2,.8))[0]
    # Tall books stand low and small ones high, but not in every bookcase.
    mean = {0:.268,1:.232,2:.212}[level]*rng.uniform(.90,1.10)
    base = rng.choice((0.,0.,.004,.008,.016,.028,.045))
    tags = rng.choice((0.,0.,.08,.25,.55,.8))
    fill = rng.choices(('full','loose','half','poor'),(5,4,1.7,.45))[0]
    def make(h, t, k=None, hue=None, soft=None):
        soft = rng.random()<vellum if soft is None else soft
        h = min(h,clear-.010)
        if k is None:
            best = 9e9
            for j in names:
                b = spec[j]
                if (b['kind']=='vellum')!=soft:
                    continue
                cost = abs(log(h/(b['H']*.001)))*.75+abs(log(t/(b['T']*.001)))*.55+rng.uniform(0,.42)+.9*sum(max(0.,1-abs(at+x-u)/1.7) for u in used.get(j.rstrip('v'),()))
                if cost<best:
                    best,k = cost,j
        b = spec[k]
        h = max(min(h,b['H']*.00134,clear-.010),b['H']*.00066)
        h = min(h,clear-.006)
        t = max(min(t,b['T']*.00155),b['T']*.00062)
        used.setdefault(k.rstrip('v'),[]).append(at+x)
        soft = b['kind']=='vellum'
        d = min(b['D']*.001*(h/(b['H']*.001))*rng.uniform(.93,1.1),deep-.02)
        name = hue or rng.choices(list(theme),theme.values())[0]
        return dict(k=k,h=h,t=t,d=d,rgba=(in_sun if glare else dye)(rng,b['tone'],'vellum' if soft else name),rub=rng.uniform(.80,.95) if glare else rng.uniform(.35,.85),smooth=rng.uniform(0,.5),tag=rng.random()<tags,title=not soft and name!='own' and rng.random()<.5,hue=name,soft=soft)
    def thick(h):
        return min(.082,max(.011,rng.lognormvariate(log(.030*(h/.22)**.8),.42)))
    def add(b, x, lean=0., how='up', z=0., back=None):
        if back is None:
            back = base+group+rng.uniform(0,.005)
            q = rng.random()
            back += rng.uniform(.010,.050) if q<.15 else -rng.uniform(.004,.013) if q<.25 else 0.
        b.update(x=x,lean=lean,how=how,z=z,back=max(-.013,min(back,deep-b['d'])),yaw=rng.gauss(0,.012))
        out.append(b)
        return b
    x = rng.uniform(0,.004)
    group = 0.
    last = None      # the upright book at the left of the next free place
    # Where the empty places go, and how wide they are.
    holes = {'full':[rng.uniform(.02,.08) for _ in range(rng.choice((0,1,1,2)))],'loose':[rng.uniform(.03,.17) for _ in range(rng.choice((1,2,3)))],
             'half':[rng.uniform(.30,.62)*width]+[rng.uniform(.04,.10)],'poor':[rng.uniform(.62,.80)*width]}[fill]
    marks = sorted((rng.uniform(.10,.97)*(width-sum(holes)),q) for q in holes)
    if fill in ('half','poor') and rng.random()<.6:
        # Mostly the free end is where the row stops.
        big = max(holes)
        marks = sorted([(p,q) for p,q in marks if q!=big]+[((width-big)*.97,big)])
    laid = 0.
    while True:
        room = width-x
        if room<.014:
            break
        if marks and laid>=marks[0][0]:
            _,hole = marks.pop(0)
            hole = min(hole,room)
            what = rng.random()
            if hole>.20 and what<.62 or .16<hole and what<.35:
                # A pile that somebody put down, the largest at the bottom.
                n = rng.choice((2,3,3,4,5,6))
                first = min(hole-.02,rng.uniform(.17,.29))
                z,start = 0.,x+rng.uniform(.008,max(.009,hole-first-.004))
                for i in range(n):
                    b = make(max(.13,first*(1-.045*i)*rng.uniform(.90,1.0)),rng.uniform(.018,.050))
                    if b['h']>hole-.006 or z+b['t']>clear-.03:
                        break
                    add(b,start+rng.uniform(0,max(.001,first-b['h'])),how='flat',z=z,back=base+rng.uniform(.0,.03)+.004*i)
                    b['yaw'] = rng.gauss(0,.05)
                    z += b['t']+.0006
                x += hole
                last = None
            elif last is not None and last['lean']==0 and what<.93:
                # The books behind the hole slide into it and lean on the row.
                n = rng.choice((1,1,2,3,4))
                bs = [make(mean*rng.uniform(.78,1.18),thick(mean)) for _ in range(n)]
                a = min(rng.choice((.16,.22,.30,.42)),hole/max(b['h'] for b in bs)*.98)
                foot = x+min(bs[0]['h']*sin(a),last['h']*sin(a)/cos(a))
                for b in bs:
                    if foot+b['t']*cos(a)>width-.002:
                        break
                    add(b,foot,a)
                    foot += b['t']/cos(a)+.0006
                    x = foot
                last = None
            else:
                x += hole
                last = None
            laid += .001
            continue
        # A group: a set, one owner's books of like size, or whatever came along.
        kind = rng.choices(('mixed','like','set','folio'),(4.2,3,1.9,.9 if level<2 else .35))[0]
        group = rng.gauss(0,.005)
        size = mean*rng.uniform(.82,1.18) if kind!='folio' else clear*rng.uniform(.90,.965)
        hue,k,t0 = None,None,None
        n = {'mixed':rng.randint(3,11),'like':rng.randint(4,12),'set':rng.randint(3,9),'folio':rng.randint(1,4)}[kind]
        if kind=='set':
            one = make(size,rng.uniform(.018,.044))
            k,t0,look_ = one['k'],one['t'],one['rgba']
            line = mates.get(k,[k])
            first = line.index(k)
            if len(line)<3:
                # Without photos of the other volumes a long set would be the same book many times.
                n = min(n,rng.choice((2,2,3,4)) if one['soft'] else rng.choice((2,3,4,5)))
        elif kind=='like' and rng.random()<.45:
            hue = rng.choices(list(theme),theme.values())[0]
        lost = rng.randint(1,n-1) if kind=='set' and rng.random()<.45 and n>3 else -1
        b = None
        for i in range(n):
            if kind=='mixed':
                h = size*rng.uniform(.74,1.24)
            elif kind=='like':
                h = size*rng.uniform(.955,1.045)
            elif kind=='folio':
                h = size*rng.uniform(.93,1.02)
            else:
                h = size
            b = make(h,t0*rng.uniform(.90,1.12) if k else thick(h),line[(first+i)%len(line)] if k else None,hue)
            if k:
                f = rng.uniform(.88,1.10)
                b['rgba'] = tuple(c*f for c in look_[:3])+(look_[3],)
                b['h'] = one['h']*rng.uniform(.996,1.004)
                b['title'],b['tag'] = one['title'],one['tag'] and rng.random()<.8
            if x+b['t']>width-.001:
                b = None
                break
            if i==lost and last is not None:
                # One volume is missing and its neighbour has tipped into the place.
                a = min(.30,rng.uniform(.6,1.)*t0/b['h'])
                foot = x+min(b['h']*sin(a),last['h']*sin(a)/cos(a))
                if foot+b['t']/cos(a)<width-.002:
                    add(b,foot,a)
                    x = foot+b['t']/cos(a)+.0005
                    laid += b['t']
                    last = None
                    continue
            last = add(b,x)
            step = b['t']+rng.uniform(.0003,.0012)+(rng.random()<.04)*rng.uniform(.002,.009)
            x += step
            laid += step
            if marks and laid>=marks[0][0]:
                break
        if b is None:
            break
    # Books on top of the row, where a few of one height stand together.
    ups = [b for b in out if b['how']=='up' and b['lean']==0]
    for _ in range(rng.choice((0,0,1,1,2,3))):
        h = rng.uniform(.15,.25)
        spots = []
        for b in ups:
            under = [q for q in ups if q['x']+q['t']>b['x'] and q['x']<b['x']+h]
            if under and under[-1]['x']+under[-1]['t']>b['x']+h*.86 and sum(q['t'] for q in under)>h*.9:
                hi = sorted(q['h'] for q in under)
                # It needs a tall book under each end.
                ends = [max((q['h'] for q in under if test(q['x']+q['t']/2-b['x'])),default=0) for test in (lambda u:u<h*.42,lambda u:u>h*.58)]
                if hi[-1]-min(ends)<.006 and hi[-1]+.045<clear and not any(q['how']=='flat' and q['x']<b['x']+h and q['x']+q['h']>b['x'] for q in out):
                    spots.append((b['x'],hi[-1]))
        if spots:
            x,z = rng.choice(spots)
            for i in range(rng.choice((1,1,1,2,3))):
                b = make(h*rng.uniform(.88,1.),rng.uniform(.016,.040))
                if z+b['t']+.008>clear or x+b['h']>width:
                    break
                add(b,x+rng.uniform(0,.012),how='flat',z=z+.0006,back=base+rng.uniform(.002,.035))
                b['yaw'] = rng.gauss(0,.06)
                z += b['t']+.0006
    for b in out:
        if b['how']=='up' and b['lean']==0 and not b['soft'] and rng.random()<.006:
            b['how'] = 'turned'
    return out


# Groups for the shelves that the film sees closely. Each entry: share of the shelf, kind, height as a part of the free height, and settings.
#   set      volumes of one work: run is the photographed set, hide the leather, label one or two title pieces (r, g, b, t = red, green, black, tan)
#   vellum   plain pale spines        small    thin little volumes        folio   a few big plain backs
#   plain    single calf books of one owner, alike in height            worn     whatever came along. lean=n lets the last n books slide into a gap
RUNS = {'gilt': ('universelle1',0,12), 'gilt2': ('universelle1',12,12), 'long': ('universelle2',0,22), 'buffon': ('buffon',0,14), 'romain': ('romain nuits siecles',0,13), 'mineraux': ('mineraux br22',0,11),
        'letters': ('lettres',0,5), 'histnat': ('histnat',0,5), 'sweden': ('skokloster',0,10)}
def _set(share, run, hide, label, h, **o): return share,'set',h,dict(run=run,hide=hide,label=label,**o)
def _other(share, kind, h, **o): return share,kind,h,o
# The bookcase of the floating book. Key: level, stretch from left to right. The right half has two stretches on level 1, left and right of the floating book.
HERO_PLAN = {
    (2,0): [_other(.15,'worn',.72,lean=2),_set(.26,'long','tan','bb',.70,first=8,depth=.012),_other(.15,'folio',.94,hide='brown'),_set(.24,'gilt','black','r',.66,depth=.02),_other(.20,'small',.50,hide='brown')],
    # Film seconds 14.6 to 15.6: the dark red book floats in front of x 4.60 to 5.35, level 1 and the lower half of level 2. Nothing dark may stand there.
    (2,1): [_set(.24,'gilt2','black','g',.70),_other(.13,'folio',.93,hide='chestnut',depth=.004),_set(.20,'mineraux','tan','b',.66,depth=.016),_other(.15,'small',.50,hide='chestnut'),_set(.18,'romain','tan','r',.64,depth=.01),_other(.10,'worn',.68,lean=1,hide='brown')],
    (1,0): [_set(.24,'romain','brown','r',.76,depth=.01),_other(.24,'vellum',.74),_set(.22,'buffon','black','g',.64,depth=.02,over=1),_other(.14,'worn',.72,lean=2),_other(.16,'folio',.92,hide='brown')],
    (1,1): [_set(.35,'mineraux','tan','b',.68,n=7,depth=.012),_other(.65,'vellum',.81,quiet=True)],
    (1,2): [_other(.40,'vellum',.80,quiet=True),_other(.33,'vellum',.86,quiet=True,wide=.036),_set(.27,'buffon','tan','b',.70,depth=.010)],
    (0,0): [_other(.18,'folio',.95,hide='tan'),_set(.27,'long','black','r',.74,first=11,depth=.014),_other(.17,'worn',.74,lean=2),_other(.18,'vellum',.64),_other(.20,'small',.52,hide='red')],
    (0,1): [_other(.13,'folio',.94,hide='brown',quiet=True),_set(.40,'long','brown','b',.76,depth=.010,quiet=True),_set(.27,'gilt','drab','',.72,depth=.012,quiet=True),_other(.20,'plain',.70,hide='brown',depth=.016,quiet=True)]}
# Other bookcases that the walk passes closely take turns with these. low is for the two lower shelves, top for the sunny one.
LOW = [[_other(.17,'folio',.93,hide='brown'),_set(.24,'long','black','g',.72,depth=.012),_other(.21,'vellum',.78),_set(.20,'romain','brown','r',.70,depth=.01,over=2),_other(.18,'small',.50)],
       [_other(.18,'worn',.76,lean=2),_set(.24,'gilt','tan','bb',.72,depth=.01),_set(.20,'buffon','black','r',.62,depth=.02,over=1),_other(.18,'plain',.84,hide='brown'),_other(.20,'vellum',.66)],
       [_set(.22,'mineraux','red','b',.68,depth=.012),_other(.22,'vellum',.80),_other(.17,'small',.52,hide='brown'),_set(.23,'gilt2','brown','g',.74,depth=.008),_other(.16,'worn',.80,lean=1)],
       [_other(.20,'small',.50,hide='black'),_other(.18,'folio',.95,hide='tan'),_set(.22,'buffon','oxblood','t',.66,depth=.016,over=3),_other(.18,'worn',.78,lean=2),_set(.22,'long','black','g',.72,first=9,depth=.01)],
       [_other(.26,'vellum',.74),_set(.24,'gilt2','brown','r',.70,depth=.012),_other(.16,'folio',.94,hide='oxblood'),_other(.16,'small',.52),_other(.18,'worn',.74,lean=2)],
       [_set(.28,'long','chestnut','b',.76),_other(.18,'worn',.70,lean=1),_set(.24,'romain','tan','r',.66,depth=.014),_other(.14,'vellum',.60),_other(.16,'folio',.93,hide='brown')]]
TOP = [[_set(.26,'long','black','g',.68),_set(.20,'mineraux','red','b',.60,depth=.016),_other(.18,'worn',.72,lean=2),_set(.20,'romain','tan','b',.64,depth=.01),_other(.16,'small',.46)],
       [_other(.18,'small',.48,hide='red'),_set(.28,'gilt','brown','r',.68,depth=.01),_other(.16,'folio',.93,hide='brown'),_set(.22,'buffon','black','r',.60,depth=.018),_other(.16,'worn',.70,lean=2)],
       [_other(.20,'worn',.74,lean=2),_set(.22,'gilt2','tan','g',.68,depth=.01),_set(.32,'long','brown','b',.64,first=5,depth=.014),_other(.26,'small',.48)],
       [_other(.17,'folio',.92,hide='black'),_other(.17,'small',.46,hide='chestnut'),_set(.24,'romain','brown','r',.66,depth=.01),_other(.20,'worn',.70,lean=1),_set(.22,'long','black','t',.64,depth=.018)]]
LOOK = {(1,2,-1),(1,1,-1),(-1,1,-1),(1,3,-1),(-1,2,-1),(-1,3,-1),(1,1,1),(1,4,-1),(-1,4,-1)}
FOLIOS = ('67551383','57543184','71609045','67551383v','57543184v','a2wbsbkh_967')
PLAIN = ('57543184v','67551383v','a24qme7r_1','a73scmj2_1','bdswd86p_1','a2wbsbkh_967v','60651249','a64xhthq_260','81995700')
PALE = ('a2syy7vf_277','ac7eze5k_1','a6zaujec_313v','60557717','72155357','72160096','ahrv7gva_1','ap27smvg_561','78992145','atgbe3ey_1')
WRITTEN = ('ahrv7gva_1','78992145','a2syy7vf_277','72160096','atgbe3ey_1')      # vellum with old writing or damage that a viewer would know again
TURNED = ('ac7eze5k_1','a6zaujec_313v')       # nothing on these says which end is up
def plan_of(side, row, direction, level, half):
    """Which groups stand on this shelf. half is 0 beside the aisle and 1 at the wall."""
    if (side,row,direction)==(1,2,-1):
        return HERO_PLAN[level,half]
    turn = row*2+(side<0)*3+(direction>0)
    return (TOP[(turn+half*2)%4] if level==2 else LOW[(turn+half*3+level*2)%6])


# Single books changed by hand after the second review, so that every other book stays exactly where it was. x is the middle of the book that goes.
# photo None keeps the book and changes only its height and how far back it stands.
TOUCHED = {     # (side, row, direction, level): (x, photo, hide, height, set back)
    (1,2,-1,1): ((4.061,'60651249','brown',.216,.003),(4.193,None,'',.238,.012),            # pale run left of the floating book
                 (4.919,'81994888','tan',.226,.003),(5.042,None,'',.243,.009),(5.238,'bdswd86p_1','brown',.224,.002)),     # and right of it, dark only at the far end
    (1,1,-1,0): ((2.267,None,'',.231,.010),(2.489,None,'',.239,.004)),
    (1,1,-1,1): ((1.942,'sk426','brown',.200,.004),(2.070,None,'',.219,.006),(2.160,None,'',.288,.003))}
LAID = {        # (side, row, direction, level): (x where it begins, photo, hide, length, thickness, set back, turned)
    (1,1,-1,0): ((1.850,'a2wbsbkh_967v','tan',.262,.034,.016,.03),(1.872,'bdswd86p_1','brown',.214,.024,.030,-.07)),
    (-1,1,-1,0): ((1.935,'60651249','tan',.238,.030,.020,-.05),)}
def touch(where, level, a, row, spec):
    def dress(k, name, h, seed):
        b = spec[k]
        return dict(k=k,h=h,d=min(b['D']*h/b['H'],.250),rgba=dye(Random(seed),b['tone'],name,.08),rub=.80,smooth=.45,way=0,title=(),tag=False,hue=name,soft=False)
    end = a+max(q['x']+q['t'] for q in row)
    for x,k,name,h,back in TOUCHED.get((*where,level),()):
        if not a<x<end:
            continue
        q = min((q for q in row if q['how']=='up' and not q['lean']),key=lambda q:abs(a+q['x']+q['t']/2-x))
        if abs(a+q['x']+q['t']/2-x)>.008:
            raise ValueError(f'No book stands at {x} on {where} {level}')
        q.update(dress(k,name,h,f'touch {x}') if k else dict(h=h),back=back)
    for x,k,name,long,t,back,yaw in LAID.get((*where,level),()):
        if not a<x<end:
            continue
        under = [q for q in row if a+q['x']<x+long and a+q['x']+q['t']>x]
        z = max(q['z']+(q['t'] if q['how']=='flat' else q['h']) for q in under)
        row.append(dict(dress(k,name,long,f'laid {x}'),t=t,x=x-a,lean=0.,how='flat',z=z+.0006,back=back,yaw=yaw))
    return row


def planned(seed, plan, width, clear, sun, spec, works, tally, exact=False):
    """One shelf in groups that a viewer can count on a phone. Returns the same kind of books as arrange(). exact: the row ends right at its neighbour.
    tally counts how often this bookcase has used each photo. It is shared by all shelves of the bookcase, so that no photo is seen twice close together."""
    rng = Random('plan '+seed)
    out,x = [],0. if exact else rng.uniform(.0005,.003)
    free = width-x-(.0006 if exact else rng.uniform(.002,.006))
    share = sum(g[0] for g in plan)
    last = None
    def tallest(k):
        return .00156 if spec[k]['kind']=='vellum' else .00138      # plain skin can be enlarged more than a spine with bands and gilding
    def book(k, h, t, name, group, o, label=()):
        b = spec[k]
        h = max(b['H']*.00060,min(h,b['H']*tallest(k),clear-.008))
        quiet = o.get('quiet')
        rub = rng.uniform(.80,.95) if sun else rng.uniform(.70,.90) if quiet else group['rub']+rng.uniform(-.08,.08)
        seen = tally.get(k,0)
        tally[k] = seen+1
        flat = o.get('smooth',.20 if name=='vellum' else .70 if quiet else .55 if group['kind'] in ('folio','plain') else .30)
        if group['kind']!='set':
            # The same photo again: with weaker stains and writing, mirrored, or standing on its head.
            flat = flat+.10*(seen%4) if name=='vellum' else min(.85,flat+.22*seen)
        way = (seen+seen//4)%(4 if k in TURNED else 2) if name=='vellum' else 0
        return dict(k=k,h=h,t=max(t,b['T']*h/b['H']*.55),way=way,d=min(b['D']*h/b['H'],.262-.012),rgba=(in_sun if sun else dye)(group['rng'] if group['one'] else rng,b['tone'],name,.03 if group['one'] else .05 if quiet else .12),rub=min(.95,max(0.,rub)),
                    smooth=flat,tag=group['kind']=='worn' and rng.random()<.3,title=label,hue=name,soft=name=='vellum')
    for share_,kind,tall,o in plan:
        room = free*share_/share
        size = tall*clear
        group = dict(kind=kind,one=kind=='set',rng=Random(f'{seed} {kind} {x:.3f}'),rub=rng.uniform(.45,.75))
        depth = o.get('depth',0.)
        bs = []
        if kind=='set':
            name,i0,n0 = RUNS[o['run']]
            line = [k for part in name.split() for k in works.get(part,())][i0:i0+n0]
            line = line[o.get('first',0)%len(line):]+line[:o.get('first',0)%len(line)]
            size = min(size,spec[line[0]]['H']*.00136)
            s = size/spec[line[0]]['H']
            mean = sum(spec[k]['T'] for k in line)*s/len(line)
            n = o.get('n') or max(3,round(room/(mean*1.02)))
            # All title pieces of a work sit at one height, in the second field from the top.
            bands = next((spec[k]['bands'] for k in line if len(spec[k]['bands'])>2),None)
            f = [float(sum(map(float,q))/len(q)) for e in bands[:3] for q in e] if bands is not None else None
            H = spec[line[0]]['H']
            at = [(f[1]/H,f[2]/H),(f[3]/H,f[4]/H)] if f and f[2]-f[1]>.07*H else [(.155,.275),(.325,.43)]
            if len(o['label'])==2:
                at = [at[0],(.60,.71)]
            for i in range(n):
                # Glued on by hand: a few millimetres up or down, and now and then one has come off.
                slip = rng.choice((-.006,0.,0.,0.,.005,.009))
                marks = tuple((c,(round(u+slip,3),round(v+slip,3))) for c,(u,v) in zip(o['label'],at)) if rng.random()>.07 else ()
                k = line[i%len(line)]
                group['rng'] = Random(f'{seed} {kind} {x:.3f} {i%3}')
                bs.append(book(k,size*(rng.gauss(1.,.006)-(rng.random()<.10)*.014),spec[k]['T']*s*rng.uniform(.88,1.14),o['hide'],group,o,marks))
        else:
            pool = {'vellum':[k for k in PALE if k in spec],'folio':[k for k in FOLIOS if k in spec],'plain':[k for k in PLAIN if k in spec],
                    'small':[k for k,b in spec.items() if b['kind']!='vellum' and b['T']<24 and b['H']<232],'worn':[k for k,b in spec.items() if b['kind']!='vellum' and k[:2]!='br' or b['kind']=='vellum' and k in PALE]}[kind]
            wide = {'vellum':.031,'folio':.052,'plain':.036,'small':.0135,'worn':.030}[kind] if 'wide' not in o else o['wide']
            n = max(2,round(room/wide))
            ago = []
            for i in range(n):
                h = size*(1 if kind=='folio' and i==0 else rng.uniform(*{'vellum':(.93,1.09),'folio':(.94,1.02),'plain':(.94,1.05),'small':(.92,1.08),'worn':(.74,1.22)}[kind]))
                t = wide*rng.uniform(*{'vellum':(.50,1.75),'folio':(.75,1.25),'plain':(.75,1.3),'small':(.65,1.35),'worn':(.5,1.7)}[kind])
                fits = [k for k in pool if .00066*spec[k]['H']<h<tallest(k)*spec[k]['H']] or pool
                fits = [k for k in fits if k not in ago] or fits
                k = min(fits,key=lambda k:abs(log(t/(spec[k]['T']*.001)))+.5*abs(log(h/(spec[k]['H']*.001)))+rng.uniform(0,.5)+.42*tally.get(k,0)+3.*max(0.,log(t/h*spec[k]['H']/spec[k]['T'])-.45)+.9*(o.get('quiet',False) and k in WRITTEN))
                ago = (ago+[k])[-min(4,len(pool)-1):]
                soft = spec[k]['kind']=='vellum'
                theme = THEMES['motley' if kind=='worn' else 'calf']
                name = 'vellum' if soft else o.get('hide') or rng.choices(list(theme),theme.values())[0]
                if sun and soft:
                    k,name = '67803519','tan'
                bs.append(book(k,h,t,name,group,o))
        # The volumes of a group share what is left or missing, so the next group starts where the plan says.
        lean = bs[-o['lean']:] if o.get('lean') and len(bs)>o['lean']+2 else []
        up = bs[:len(bs)-len(lean)]
        tilt = rng.uniform(.13,.24)
        need = sum(b['t']+.0007 for b in up)+(max(b['h'] for b in lean[:1])*sin(tilt)+sum(b['t']/cos(tilt)+.0006 for b in lean) if lean else 0.)
        f = (room-(need-sum(b['t'] for b in up)))/max(.01,sum(b['t'] for b in up)) if up else 1.
        f = min(1.4,max(.75,f))
        for b in up:
            b['t'] *= f
            back = depth+(rng.uniform(0,.0025) if o.get('quiet') or exact else rng.uniform(0,.005)+(rng.random()<.14)*rng.uniform(.006,.022))
            b.update(x=x,lean=0.,how='up',z=0.,back=back,yaw=rng.gauss(0,.004 if o.get('quiet') else .009))
            out.append(b)
            last = b
            x += b['t']+.0007
        if o.get('over') and len(up)>4:
            # No room left in the row, so somebody laid a few on top.
            under = up[1:-1]
            z = max(b['h'] for b in under)
            wide = under[-1]['x']+under[-1]['t']-under[0]['x']
            pool = [k for k in PLAIN+FOLIOS if k in spec and spec[k]['H']*.00068<wide<spec[k]['H']*.0016]
            for i in range(o['over'] if pool else 0):
                b = book(rng.choice(pool),wide*rng.uniform(.80,.96),rng.uniform(.018,.032),rng.choice(('brown','chestnut','tan','black')),dict(group,kind='plain',one=False),{})
                if z+b['t']+.010>clear:
                    break
                b.update(x=under[0]['x']+rng.uniform(0,.01),lean=0.,how='flat',z=z+.0006,back=depth+rng.uniform(.006,.03),yaw=rng.gauss(0,.05))
                out.append(b)
                z += b['t']+.0006
        if lean:
            foot = x+min(lean[0]['h']*sin(tilt),last['h']*sin(tilt)/cos(tilt))
            for b in lean:
                b.update(x=foot,lean=tilt,how='up',z=0.,back=depth+rng.uniform(.002,.012),yaw=rng.gauss(0,.01))
                out.append(b)
                foot += b['t']/cos(tilt)+.0006
            x = foot
    if exact:
        # Pressed against the neighbour on both sides.
        f = (width-.0008)/x
        for b in out:
            b['x'] *= f
            b['t'] *= f
        out[0]['yaw'] = out[-1]['yaw'] = 0.
    return [b for b in out if b['x']+(b['h'] if b['how']=='flat' else b['t']/cos(b['lean']))<=width]


def sag(t):
    """How far the wood stands above its middle, t from 0 to 1 along the shelf. The same curve as in part_cases.py."""
    return SAG*(1-abs(sin(3.14159265*min(1.,max(0.,t))))**.8)


NEAR = {(1,2,-1):.9, (1,1,1):.9}


def objects(grey):
    """The real books: one mesh for each photographed spine, used again farther away."""
    if grey:
        return
    import bpy, json
    import numpy as np
    from mathutils import Matrix
    import folio
    spines = [i for i,v in json.loads((folio.ROOT/'spines.json').read_text()).items() if not v.get('hide') and (folio.A/f'{i}_c.png').exists()]
    edges = [(float(np.load(folio.A/f'{i}_p.npz')['width']),i) for i in json.loads((folio.ROOT/'edges.json').read_text()) if (folio.A/f'{i}_p.npz').exists()]
    spec = {i:folio.spec(i) for i in spines}
    H,T,D = ({i:b[k]*.001 for i,b in spec.items()} for k in 'HTD')
    marks = Random(77)
    slips = [folio.slip_mesh(marks,paper_slip) for paper_slip in [folio.slip()] for _ in range(9)]
    paper = {i:folio.pages(i) for _,i in edges}
    # Bindings and page edges are made when a shelf first uses them.
    finish_,twin = {},{}
    def finish_of(i):
        if i not in finish_:
            finish_[i] = [folio.skin(i,spec[i]['kind']),folio.leather(i,spec[i]['kind'])]
        return finish_[i]
    def second(i):
        if i not in twin:
            twin[i] = folio.skin(i,spec[i]['kind'],'2') if (folio.A/f'{i}_c2.png').exists() else None
        return twin[i]
    cache = {}
    def leaf(i):
        pick = Random('pages '+i)
        return pick,min(edges,key=lambda e:abs(e[0]-spec[i]['T']*.8)+pick.uniform(0,14))
    plain = {i for i in spines if leaf(i)[1][1] not in ('43074415','43097082')}     # those two have a pattern pressed into the edge
    def mesh(i,fine):
        if (i,fine) not in cache:
            pick,(wide,name) = leaf(i)
            b,m = folio.shape(i,fine,wide,pick.random())
            cache[i,fine] = folio.to_mesh(f'Book {i} {fine}',m,finish_of(i)+[paper[name]])
        return cache[i,fine]
    home = bpy.data.collections.new('Books')
    bpy.context.scene.collection.children.link(home)
    r = L.CASE_DEPTH/2
    rng = Random(52011)
    works = {}
    for i,v in json.loads((folio.ROOT/'spines.json').read_text()).items():
        if v.get('run') and i in spec:
            works.setdefault(v.get('set','skokloster'),[]).append((v['run'],i))
    works = {k:[i for _,i in sorted(v)] for k,v in works.items()}
    works['br22'] = [i for i in ('br226','br227','br228','br229') if i in spec]      # four more volumes in the same binding, without a set of their own
    mates = {i:run for run in works.values() for i in run}
    order = sorted(L.compartments(),key=lambda c:NEAR.get((c[0],c[1],c[2]),9)+.01*c[3])
    count = 0
    shown = {}
    used,tally = {},{}
    labels = {}
    glued = {False:folio.label(),True:folio.title()}
    def labelled(k,title,colour='',at=None):
        if (k,title,colour,at) not in labels:
            labels[k,title,colour,at] = folio.label_mesh(k,spec[k],glued[title],title,colour,at)
        return labels[k,title,colour,at]
    def put_up(k,m,fine,q,where):
        nonlocal count
        o = bpy.data.objects.new('Hall | Book',mesh(k,fine))
        o.matrix_world = m
        o.color = q['rgba']
        o.pass_index = folio.worn_index(q['rub'],q['smooth'])
        home.objects.link(o)
        shown[where,k] = shown.get((where,k),0)+1
        if shown[where,k]%2==0 and second(k):
            o.material_slots[0].link = 'OBJECT'
            o.material_slots[0].material = twin[k]
        count += 1
        if q['how']=='turned':
            return
        glue = [('Hall | Book label',labelled(k,False))] if q['tag'] else []
        if q['title']:
            glue += [('Hall | Book title '+c,labelled(k,True,c,at)) for c,at in q['title']] if q['title'] is not True else [('Hall | Book title',labelled(k,True))]
        for name,me in glue:
            if me:
                e = bpy.data.objects.new(name,me)
                e.matrix_world = m
                home.objects.link(e)
    for side,row,direction,level,left,right,hero in order:
        where = side,row,direction
        top = L.LEVELS[level+1]-.056 if level<2 else L.LEVELS[2]+.355
        z0 = L.LEVELS[level]
        turn = Matrix.Translation((0,L.ROWS[row],0))@Matrix(((side,0,0,0),(0,direction,0,0),(0,0,1,0),(0,0,0,1)))
        # Seen from the front the book's x runs to the left. One mirror image too few or too many turns the titles round.
        flip = Matrix.Diagonal((-1,1,1,1)) if side*direction>0 else Matrix.Identity(4)
        half = int((left+right)/2>3.73)
        sun = direction==-1 and row<3
        # The floating book and the pale one that tips into its place are built in hero.py. Both rows end right beside them.
        spans = [(left,L.HERO_X-L.BOOK_T/2-.002,half),(L.HERO_X+L.BOOK_T/2+.047,right,half+1)] if hero else [(left,right,half)]
        for a,b,part in spans:
            if where in LOOK:
                row_ = planned(f'{side} {row} {direction} {level} {a:.2f}',plan_of(*where,level,part),b-a,top-z0,sun and level==2,spec,works,tally.setdefault(where,{}),hero)
            else:
                row_ = arrange(f'{side} {row} {direction} {level} {a:.2f}',b-a,top-z0,level,sun,spec,used.setdefault(where,{}),a,mates)
            row_ = touch(where,level,a,row_,spec)
            for q in row_:
                k = q['k']
                size = Matrix.Diagonal((q['t']/T[k],q['d']/D[k],q['h']/H[k],1))
                # The wood is higher near the posts. The shelf of the floating book is level.
                t = (a-left+q['x']+(q['h'] if q['how']=='flat' else q['t'])/2)/(right-left)
                m = Matrix.Translation((a+q['x'],r-.004-q['back'],z0+q['z']+(0. if hero else sag(t))+.0002))
                if q['how']=='flat':
                    m = m@Matrix.Translation((q['h']/2,0,q['t']/2))@Matrix.Rotation(q['yaw'],4,'Z')@Matrix.Translation((-q['h']/2,0,0))@Matrix.Rotation(1.5707963,4,'Y')
                else:
                    m = m@Matrix.Rotation(-q['lean'],4,'Y')@Matrix.Translation((q['t']/2,0,0))@Matrix.Rotation(q['yaw'],4,'Z')
                    if q['how']=='turned' and k in plain:
                        m = m@Matrix.Rotation(3.14159265,4,'Z')@Matrix.Translation((0,q['d']-.002,0))
                fine = NEAR.get(where,2. if row<3 else 4.)
                m = turn@m@flip@size
                if q.get('way',0)&1:
                    m = m@Matrix.Diagonal((-1,1,1,1))
                if q.get('way',0)&2:
                    m = m@Matrix.Translation((0,0,H[k]))@Matrix.Rotation(3.14159265,4,'Y')
                put_up(k,m,fine,q,where)
                if q['how']=='up' and rng.random()<.05 and not hero:
                    strip = bpy.data.objects.new('Hall | Paper slip',rng.choice(slips))
                    strip.matrix_world = m@Matrix.Translation((rng.uniform(-.25,.25)*T[k],-rng.uniform(.10,.45)*D[k],H[k]-spec[k]['square']*.001))
                    home.objects.link(strip)
    print('BOOKS',count,'from',len(spines),'photographed spines,',len(cache),'meshes',sum(len(m.polygons) for m in cache.values()),'faces',flush=True)


def build(g):
    rng = Random(23778)
    r = L.CASE_DEPTH/2
    last = None
    for side,row,direction,level,left,right,hero in L.compartments() if g.grey else ():
        if (side,row)!=last:
            g.chunk('Books %+.0f | %d'%(side,row))
            last = side,row
        g.space((0,L.ROWS[row],0),(side,0),(0,direction))
        z = L.LEVELS[level]
        if hero:
            volumes(g,rng,left,L.HERO_X-.022,r,z,flush='right',near=True)
            volumes(g,rng,L.HERO_X+.067,right,r,z,flush='left',near=True)
        else:
            volumes(g,rng,left,right,r,z,near=(side==1 and (row==1 or row==2 and direction==-1)))
    g.chunk('Open books')
    for side,row,direction in ((1,1,1),(-1,2,-1),(1,3,-1),(-1,4,1)):
        g.space((0,L.ROWS[row],0),(side,0),(0,direction))
        # One folded gathering, with the dip of the sewing channel.
        u = 2.57 if row==1 else 3.986
        for s in (-1,1):
            g.box('calf2',u+s*.079,r+.177,.8515,.158,.214,.007,tilt=-.131)
            p = [(u,.855),(u+s*.15,.855),(u+s*.15,.887),(u+s*.063,.901),(u,.871)]
            g.prism('vellum',[(x,r+.279,z-.01336) for x,z in p[::s]],
                    [(x,r+.075,z+.01336) for x,z in p[::s]])
