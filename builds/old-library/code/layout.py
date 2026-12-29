"""Library film. Metres and seconds. Y runs up the hall, X to the right, Z up.
All positions, timing marks, the focus pull and the test view live here.
Camera yaw is clockwise from +Y, pitch positive up. Hero angles use Blender XYZ.
"""
import os
from bisect import bisect_right
from math import atan2, cos, degrees, dist, hypot, pi, radians, sin

FPS, COUNT, WIDTH, HEIGHT_PX = 30, 720, 1920, 1080
# Every time in this file is on the clock of the recorded walk. The film joins
# that walk after LEAD seconds. Callers convert with clock() and film_frame().
LEAD = 1.
LENS, SENSOR = 25.0, 36.0
FSTOP = 2.0    # wide open, so only the thing we look at is truly sharp
HALF, LENGTH, HEIGHT, AISLE = 6.2, 27.6, 6.45, 1.65
ROWS = (3.6, 6.8, 10., 13.2, 16.4, 19.6, 22.8, 26.)
BAYS = tuple(round(y-1.6, 2) for y in ROWS)
CASE_DEPTH, LEVELS = .64, (1.03, 1.42, 1.81)
# South wall, left to right: centre, width, stone lights, sill height. The first
# second passes the wide iron-framed opening, so no stone post crosses the view.
START_WINDOWS = ((-5.30,1.28,2,.85), (-2.27,4.36,1,1.08), (1.47,2.73,4,.85), (4.4,2.73,4,.85))
PANEL = .872            # one leaded panel between two iron standards
PANEL_X = -4.45         # left edge of the first panel
HERO_X, HERO_Y, HERO_Z = 4.37, ROWS[2]-CASE_DEPTH/2, LEVELS[1]
BOOK_H, BOOK_W, BOOK_T = .24, .17, .05
TEST_CAM, TEST_AIM, TEST_LENS = (-.131, -.843, 1.59), (.001, .008, 1.33), 49.
SUN = (-.142, -1., .294)
TEST_SUN = (-1.05, -.85, .455)
TEST_SHELF_Z = 1.20
TEST_FRAME = 0
HALL_FRAME = 165
CEILING_FRAME = 132
# Heel strikes sampled at 300 Hz, right foot first. Reproduce with gait_source.py.
HITS = (6110,6265,6430,6585,6751,6910,7073,7225,7385,7539,7696,7846,8004,
        8152,8316,8468,8633,8786,8946,9098,9254,9412,9573,9730,9888,10039,
        10207,10355,10506,10654,10814,10967,11126,11273,11433,11588,11750,11907,12069)
STEPS = tuple((h-HITS[2])*1.10/300 - .23 for h in HITS)
STOP = STEPS[34]
# The camera passes the south windows, arcs into the nave, then turns into bay 3.
# Time, pelvis X and Y. Feet land on this path and stay planted through stance.
PATH = ((-2,-6.61,.78), (0,-4.78,.74), (1.6,-3.35,.699), (3.2,-1.86,.75),
        (4.38,-.83,.96), (5.21,-.254,1.42), (6.6,-.028,2.77), (8.5,-.129,4.62),
        (10.4,.065,6.42), (11.85,.126,7.77), (12.52,.47,8.205), (13.22,1.13,8.35),
        (14.8,2.56,8.415), (15.92,3.407,8.382), (16.88,3.833,8.367),
        (17.59,3.936,8.371), (STOP,3.947,8.37), (27,3.947,8.37))
# Time, yaw, pitch, focus in metres. The gaze never drops to the body.
LOOK_A = ((-.3,135,2,.97), (.42,141,4,.91), (1.25,138,1.4,.95), (2.2,134.5,-9.5,1.02),
        (2.86,126.5,-5,1.14), (3.26,107,1,1.8), (4.45,26,12,6.1), (4.99,-4,18,8.8),
        (5.32,-1,18.7,9.1), (5.98,2,6,8.), (6.49,1,-2.5,6.5),
        (6.93,-10,-3.8,4.7), (7.61,-49,1.7,2.9), (7.94,-47,1,2.8),
        (8.26,-25,-1,4.2), (8.78,32,1.4,3.9), (9.12,55,1.8,4.4), (9.70,57,.2,4.6),
        (10.42,17,-7,5.4), (11.02,5,-9.5,5.2),
        (11.55,7,-4.5,4.6), (11.83,16,1.4,4.6), (12.69,78,2.3,4.7),
        (13.13,93,3.7,4.2), (13.53,87,1.1,4.), (14.02,75,-2.5,3.6),
        (14.61,63,-3.,3.1), (16.,55,-5.,2.6))
# Two versions of the glances on the same walk. A is the film. LIBRARY_WALK=b picks B.
# B: a quicker turn into the hall, a long look at the ceiling, then the way ahead. One short glance at the carved end on the right,
# none to the left. The look at the right case rests for about nine frames. From 11.55 on it is A again.
LOOK_B = ((-.3,135,2,.97), (.42,141,4,.91), (1.25,138,1.4,.95), (2.2,134.5,-9.5,1.02),
        (2.86,126.5,-5,1.14), (3.18,106,1,1.9), (4.14,22,11,6.4), (4.56,-5,17.4,8.8), (4.98,-2.5,19.6,9.2),
        (5.62,3.5,20.8,9.), (6.26,1,18.4,8.6), (6.82,.5,-1.5,6.6), (7.2,2.5,-5.2,6.), (7.70,0,-3.2,5.8),
        (7.97,30,-.4,4.6), (8.26,32.5,-.2,4.3), (8.59,2,-3.4,5.4), (9.05,-8,-4.4,5.6), (9.75,2,-3.4,5.6),
        (10.42,9,-7.6,5.4), (11.02,5,-9.5,5.2),
        (11.55,7,-4.5,4.6), (11.83,16,1.4,4.6), (12.69,78,2.3,4.7),
        (13.13,93,3.7,4.2), (13.53,87,1.1,4.), (14.02,75,-2.5,3.6),
        (14.61,63,-3.,3.1), (16.,55,-5.,2.6))
WALK = os.environ.get('LIBRARY_WALK','a')
LOOK = {'a':LOOK_A,'b':LOOK_B}[WALK]
LEAN = {'a':(3.38,4.33,5.51),'b':(3.34,4.12,5.10)}[WALK]     # the head tilts into the turn from the window
# Spine hinge location, pitch away, roll and angle around world Z. Keep the
# fore edge parallel to adjacent books until it clears the shelf completely.
FLIGHT = ((0,HERO_X,HERO_Y,HERO_Z+.12,0,0,90),
          (14.68,HERO_X,HERO_Y,HERO_Z+.12,0,0,90),
          (14.74,HERO_X,9.675,1.540,0,0,90),          # the leather sticks to its neighbours
          (14.83,HERO_X,9.634,1.542,0,0,90),          # and lets go
          (14.95,HERO_X,9.637,1.541,0,0,90),
          (15.00,HERO_X,9.633,1.541,0,0,90),
          (15.09,HERO_X,9.600,1.541,0,0,90),
          (15.36,HERO_X,9.478,1.546,0,0,90),          # out of the row: the last corner swings it round to us
          (15.48,4.371,9.429,1.553,-2.5,2.2,75),
          (15.66,4.379,9.366,1.585,-6.5,3.4,42),
          (15.88,4.396,9.297,1.638,-10.5,1.2,20),     # and it rises clear of the shelf
          (16.25,4.430,9.190,1.697,-15.,-2.2,7),       # leaning back, so the light edge of the pages shows below
          (16.62,4.466,9.092,1.706,-17.,-1.4,2.5),
          (17.00,4.497,8.987,1.684,-15.,1.4,-1),
          (17.40,4.522,8.868,1.625,-11.5,2.1,-6),       # from here the cover turns slowly and evenly, so the sheen runs over the leather
          (17.84,4.535,8.735,1.530,-12.4,.9,-15.5),
          (18.28,4.538,8.622,1.466,-14.6,-.4,-27),
          (18.68,4.577,8.569,1.470,-14.9,-2.6,-42),
          (19.15,4.60,8.515,1.446,-17.4,-3,-65),
          (19.96,4.602,8.451,1.437,-21,-1,-83),
          (20.88,4.576,8.464,1.455,-19,1,-79),
          (22.68,4.555,8.477,1.451,-20,-1.7,-77.7),
          (24.55,4.475,8.458,1.465,-21,-.6,-78.2),    # in the last two seconds the page comes closer
          (25.2,4.473,8.4585,1.4655,-20.8,-.4,-78.1))
# Time and degrees added to the pitch above. One slow nod: the top leans towards us while the cover turns, so the head of the pages
# shows between the boards. It leans back as the cover opens. From 20.2 on there is nothing left of it.
NOD = ((17.10,0), (18.36,22.6), (18.72,24.2), (19.06,23.8), (19.35,18.3), (19.65,9.8), (19.95,2.2), (20.18,0))
OPEN = (19.62,21.06)
PAGES = (21.05,21.24,21.41,21.53,21.67,21.82,21.96,22.09,22.26,22.48,22.82,23.31)
PAGE_TIMES = tuple((a, a+.69+.06*cos(i*1.6) if i<11 else 24.44) for i,a in enumerate(PAGES))
FALL = (16.42,16.71)

# Time, yaw, pitch of the walker's head from 14 s on, the same in both versions. He looks at the bright end of the bay, notices the
# book late, turns too far, stays with the neighbour that tips while the book drifts off, and has to catch up twice.
GAZE = ((14.,70,-2.6), (14.55,67,-2.4), (15.22,65,-3.), (15.66,33,-4.4), (15.76,32.6,-4.2), (16.04,36.6,-2.4), (16.38,35,-1.4),
        (16.62,30.5,-2.), (16.84,30.,-2.), (17.22,49.5,-1.), (17.42,48,-2.), (17.84,49,-6.5), (18.22,64.5,-13.6), (18.5,66,-15.))

def clock(frame):
    return frame/FPS+LEAD

def film_frame(t):
    return (t-LEAD)*FPS

def clamp(x):
    return min(1., max(0.,x))

def ease(t,a,b):
    v=clamp((t-a)/(b-a))
    return v*v*(3-2*v)

def mix(a,b,u):
    return a+(b-a)*u

def sample(table,t):
    """C1 shape-preserving Hermite. Stop at extrema, carry velocity between marks."""
    if t<=table[0][0]: return table[0][1:]
    if t>=table[-1][0]: return table[-1][1:]
    i=bisect_right(table,(t,float('inf')))-1
    a,b=table[i:i+2]
    h=b[0]-a[0]
    u=(t-a[0])/h
    def slope(k,j):
        if k<=0 or k>=len(table)-1: return 0.
        x,y,z=table[k-1:k+2]
        p=(y[j]-x[j])/(y[0]-x[0])
        q=(z[j]-y[j])/(z[0]-y[0])
        return 2*p*q/(p+q) if p*q>0 else 0.
    return tuple(mix(a[j],b[j],u*u*(3-2*u))+h*u*(1-u)*((1-u)*slope(i,j)-u*slope(i+1,j))
                 for j in range(1,len(a)))

def phase(t):
    i=max(0,min(len(STEPS)-2,bisect_right(STEPS,t)-1))
    return i+(t-STEPS[i])/(STEPS[i+1]-STEPS[i])

def body(t):
    x,y=sample(PATH,t)
    a,b=sample(PATH,t-.18)
    c,d=sample(PATH,t+.18)
    yaw=mix(atan2(c-a,d-b),pi/2,ease(t,16.9,17.74))
    strength=1-ease(t,15.7,STOP+.1)
    w=pi*phase(t)
    side=strength*(.022*sin(w-.10)+.003*cos(2*w+.2))
    forward=strength*(-.007*sin(2*w-.84))
    bounce=strength*(-.0165*cos(2*w-.43)+.0027*sin(4*w-.3)+.002*cos(w))
    return (x+cos(yaw)*side+sin(yaw)*forward,y-sin(yaw)*side+cos(yaw)*forward,bounce,yaw)

def foot(t,right):
    """Ankle centre at rest is 72 mm up. Both shoes stay still after the last step."""
    first=0 if right else 1
    side=1 if right else -1
    i=max(first,min(34-first,first+2*((bisect_right(STEPS,t)-1-first)//2)))
    def plant(k):
        a=STEPS[k]
        x,y=sample(PATH,a+.309)
        yaw=body(a+.15)[3]
        return x+side*.091*cos(yaw),y-side*.091*sin(yaw),yaw+side*.069
    x,y,r=plant(i)
    if i+2>34: return x,y,.072,r,0.
    u=clamp((t-mix(STEPS[i],STEPS[i+2],.631))/((STEPS[i+2]-STEPS[i])*.369))
    v=ease(u,0,1)
    xx,yy,rr=plant(i+2)
    height=.086*sin(pi*u)**1.35
    pitch=radians(-17*sin(2*pi*u)*sin(pi*u))
    # A heel strike rolls onto a flat sole over the first 90 ms of stance.
    heel=radians(7)*(1-ease(t,STEPS[i],STEPS[i]+.09))
    pitch+=heel+radians(7)*ease(u,.83,1)
    return mix(x,xx,v),mix(y,yy,v),.072+height+.081*max(0,pitch),mix(r,rr,v),pitch

def book(t):
    x,y,z,a,b,c=sample(FLIGHT,t)
    return x,y,z,a+sample(NOD,t)[0],b,c

def camera(t):
    x,y,z,heading=body(t)
    w=pi*phase(t)
    moving=1-ease(t,15.82,STOP+.1)
    breathing=sin(1.48*t+.33)
    # The eyes take the first few degrees, followed by the head. A fast turn runs a little too far and comes back.
    yaw,pitch,_=sample(LOOK,t)
    ey,ep,_=sample(LOOK,t+.132)
    oy,op,_=sample(LOOK,t-.24)
    yaw+=.23*(ey-yaw)+.055*(yaw-oy)
    pitch+=.23*(ep-pitch)+.055*(pitch-op)
    lean=ease(t,18.8,23.9)
    offset=.099+.049*lean+.003*breathing
    x+=sin(heading)*offset
    y+=cos(heading)*offset
    z+=1.638+.0038*breathing-.046*lean
    def middle(at):
        """Middle of the closed cover. Once open, a little right of the fold."""
        bx,by,bz,_,_,rz=book(at)
        reach=mix(.073,.004,ease(t,*OPEN))+.052*ease(t,23.1,24.55)
        return bx+cos(radians(rz))*reach,by+sin(radians(rz))*reach,bz
    # We see the book only after it has moved, and we follow it late and smoothly.
    seen=[middle(t-d) for d in (.05,.13,.21,.29)]
    bx,by,bz=(sum(q)/4 for q in zip(*seen))
    u=ease(t,14.,14.45)
    look,nod=sample(GAZE,t)
    yaw,pitch=mix(yaw,look,u),mix(pitch,nod,u)
    u=ease(t,18.25,18.8)
    yaw=mix(yaw,degrees(atan2(bx-x,by-y)),u)
    pitch=mix(pitch,degrees(atan2(bz-z,hypot(bx-x,by-y))),u)
    # The lens reacts late, runs past the distance and comes back. Seconds of delay and how far it has got.
    pull=((0.,0.),(.10,0.),(.17,.30),(.24,.86),(.31,1.20),(.38,1.24),(.46,1.06),(.54,.94),(.62,.96),(.72,1.))
    sharp=0.
    for (d0,a),(d1,b) in zip(pull,pull[1:]):
        at=t-(d0+d1)/2
        far=1/sample(LOOK,at)[2]
        # From the moment he notices, first between the gap and the book, then on the book alone.
        near=mix(1/dist((x,y,z),(HERO_X,HERO_Y,HERO_Z+.12)),1/dist((x,y,z),middle(at)),.5+.5*ease(at,16.72,16.98))
        sharp+=(b-a)*mix(far,near,ease(at,15.22,15.34))
    # Twice it has to search: when he turns to the book, and when the book has come close and he turns back to it.
    focus=1/(sharp+sample(((15.40,0.),(15.53,.17),(15.63,.12),(15.80,-.07),(15.96,0.),(16.90,0.),(17.12,-.30),(17.22,-.28),(17.38,.15),(17.52,-.04),(17.65,0.)),t)[0])
    yaw+=moving*(.43*sin(w+.39)+.076*sin(3*w))+.14*sin(2.26*t)+.052*sin(6.6*t+.5)
    pitch+=moving*(.215*cos(2*w+.15)+.103*sin(w))+.095*sin(1.57*t)+.049*sin(5.3*t)
    roll=moving*(.43*sin(w-.79)+.13*sin(2.8*t))+.17*sin(1.28*t+.51)
    roll+=1.48*(ease(t,LEAN[0],LEAN[1])-ease(t,LEAN[1],LEAN[2]))-1.61*(ease(t,11.68,12.58)-ease(t,12.58,13.55))
    roll+=1.05*(ease(t,15.18,15.48)-ease(t,15.48,16.05))-.95*(ease(t,16.82,17.08)-ease(t,17.08,17.6))
    # Nobody holds a direction exactly. The view drifts off slowly and is put right with a quick small turn.
    # Time of each correction, and how far yaw and pitch had drifted by then.
    hold=((.6,0,0),(1.62,.35,-.2),(2.55,-.4,.25),(3.7,.5,-.4),(5.05,.8,.5),(5.78,-1.,.45),(6.42,.9,-.6),(7.5,-.7,.5),(8.12,.9,.35),
          (9.42,-.9,-.5),(10.25,.8,.55),(10.88,-1.,.4),(11.62,.9,-.55),(12.9,-.7,.5),(13.9,.8,-.4),(14.52,-.7,-.5),(15.75,.9,.7),
          (16.7,-1.1,.8),(17.9,1.,-.6),(18.9,-.7,.5),(20.1,.5,-.4),(21.4,-.45,.3),(22.7,.4,-.3),(24.2,-.3,.2),(26.,.2,-.1))
    for (t0,_,_),(t1,a,b) in zip(hold,hold[1:]):
        if t0<=t<t1+.26:
            k=clamp((t-t0-.1)/(t1-t0-.1))**1.6*(1-ease(t,t1,t1+.26))
            yaw+=a*k; pitch+=b*k
    # Every heel strike runs through the body into the camera. Next to the window we hold it steadier.
    i=bisect_right(STEPS,t)-1
    if i>=0:
        d=t-STEPS[i]
        knock=moving*(.35+.65*ease(t,2.9,3.9))*(.8+.3*sin(i*2.4))*sin(27*d)*2.718281828**(-d/.085)
        pitch-=.42*knock
        roll+=(.26 if i%2 else -.26)*knock
    return (x,y,z),yaw,pitch,roll,focus

def shutter(frame):
    """Opens on a sharp picture. Next to the bright window the exposure is short, as in any camera.
    It gets longer while the eye adapts to the darker hall, up to the usual 160 degrees."""
    return .09+.08*ease(frame,0,16)+.27*ease(frame,66,114)


def exposure(t):
    # From 3.2 to 5.1 s the eye adapts to the darker hall, as soon as it enters the picture.
    # In version B the hall comes into view earlier.
    turn=((3.2,-2.2),(3.5,-1.45),(3.8,-.45),(4.1,.85),(4.4,1.85),(4.7,2.45)) if WALK=='a' else ((3.12,-2.2),(3.35,-1.45),(3.58,-.45),(3.82,.85),(4.05,1.85),(4.31,2.45))
    return sample(((0,-2.75),(1.,-2.72),(2.7,-2.56),*turn,(5.1,2.84),(5.5,2.94),(6.5,2.74),(9.33,2.50),
                   # At the end the sun falls on the open page, so the camera closes a little and the window goes down with it.
                   (11.33,2.88),(13.8,2.72),(16.,3.0),(19.67,2.80),(22.33,2.10),(23.6,1.92),(25.,1.90)),t)[0]

PAGE_W, PAGE_H = .161, .231
SWEEP = radians(175)
FOLD_SHUT, FOLD_OPEN = (.004,-.0030), (-.010,.0150)

def swing(t):
    """Progress of the front board and the first pages that travel with it."""
    return ease(t,*OPEN)

def bulge(t):
    """How far the pages that stay on the right have settled into their curve."""
    return ease(swing(t),.32,1.)

def cover(t):
    """Hinge x, hinge y and angle of the front board. The spine carries the hinge
    round from the front of the block until it lies flat behind the pages."""
    p=swing(t)
    a=-pi/2-pi/2*p
    flutter=radians(1.55)*sin(pi*ease(t,21.03,21.67))
    return .004+.037*cos(a),.0185+.037*sin(a),-(SWEEP*p+flutter)

def rest_angle(q,amount):
    """Paper leaves the sewing almost upright and falls flat within a third of its
    width. The fore edge drops a little. This is the angle at arc length q."""
    return -amount*2.718281828**(-q/.10)+.07*amount*q

RIGHT_CURL, LEFT_CURL = 1.25, .50

def curve(start,angle,nx):
    """Points of one line across the paper. Unit tangents keep its length exact."""
    x,y=start
    for k in range(nx+1):
        yield x,y
        a=angle((k+.5)/nx)
        x+=cos(a)*PAGE_W/nx
        y+=sin(a)*PAGE_W/nx

def paper_vertices(i,progress,nx,ny,settled=1.):
    """One turning leaf. The fold leads, the free edge follows, one corner last."""
    n=len(PAGES)
    lag=.30+.07*sin(i*1.7)
    corner=.13*cos(i*2.1)
    right=-(n-i+1)*.00021
    left=-(i+1)*.00021
    x=mix(FOLD_SHUT[0],FOLD_OPEN[0],settled)
    y=mix(FOLD_SHUT[1],FOLD_OPEN[1],settled)+mix(right,left,progress)
    lift=sin(pi*progress)
    for j in range(ny+1):
        v=j/ny
        late=v if corner>0 else 1-v
        def angle(q):
            drag=lag*q+abs(corner)*late*q
            p=ease(progress*(1+lag+abs(corner))-drag,0,1)
            a=settled*rest_angle(q,RIGHT_CURL)
            b=-SWEEP-rest_angle(q,LEFT_CURL)
            return mix(a,b,p)+.05*lift*sin(5.1*q+i)
        z=(v-.5)*PAGE_H
        for k,(px,py) in enumerate(curve((x,y),angle,nx)):
            u=k/nx
            yield px,py,z+.0006*sin(u*5+v*1.6+i*.3)*u

def block_vertices(side,t,nx,layers):
    """Layers of a bound half of the block, from the open page down to its board.
    side 1 stays on the back board, side -1 travels with the front board."""
    p,o=swing(t),bulge(t)
    for n in range(layers+1):
        k=n/layers
        # Pack the first layers closely so the open page keeps its round shoulder.
        k=k*k*(3-2*k)*.35+k*.65
        if side>0:
            start=(mix(FOLD_SHUT[0],mix(FOLD_OPEN[0],.002,k),o),
                   mix(FOLD_SHUT[1]+.0185*k,FOLD_OPEN[1]+.0015*k,o))
            angle=lambda q:o*(1-k)*rest_angle(q,RIGHT_CURL)
        else:
            depth=mix(.0088,.0015,p)*k
            cx,cy=mix(FOLD_SHUT[0],FOLD_OPEN[0],p),mix(-.0056,FOLD_OPEN[1],p)
            start=(cx-depth*sin(pi*p),cy-depth*cos(pi*p))
            def angle(q):
                g=min(p,ease(p*1.12-.12*q,0,1))     # paper never turns faster than its board
                return -g*(SWEEP+(1-k)*rest_angle(q,LEFT_CURL))
        yield from curve(start,angle,nx)

def spine_vertices(t,nz,na):
    """Flexible leather back between both joints. Outer then inner surface."""
    hx,hy,_=cover(t)
    bx,by=.004,.0185
    p=swing(t)
    cords=(-.089,-.045,.004,.055,.092)
    dx,dy=hx-bx,hy-by
    span=hypot(dx,dy)
    nxv,nyv=dy/span,-dx/span     # away from the pages at every angle
    for skin in (0.,.0016):
        for j in range(nz+1):
            z=(j/nz-.5)*.238
            cord=sum(max(0.,1-((z-c)/.0032)**2) for c in cords)*.0013
            for i in range(na+1):
                u=i/na
                arch=(1-(2*u-1)**2)
                out=arch*(mix(.0095,.0030,p)+cord)-skin
                yield bx+dx*u+nxv*out,by+dy*u+nyv*out,z

# ---- Shared measurements of the building. Parts read these and never repeat them.
def opening(width,grand=False):
    """Top of the arch and the height where it springs, for a window of this width."""
    top=5.66 if grand else 5.19
    return top,top-(.50*width if grand else .32*width)

def walls():
    """Each wall with its local frame (origin, along, inward), its ends and its openings.
    An opening is centre, width, number of lights and sill height."""
    side=tuple((y,1.57,2,.85) for y in BAYS)
    return {'Entrance':{'frame':((0,0,0),(1,0),(0,1)),'span':(-HALF,HALF),'openings':START_WINDOWS},
            'Apse':{'frame':((0,LENGTH,0),(1,0),(0,-1)),'span':(-HALF,HALF),'openings':((0,4.18,5,.85),)},
            'West':{'frame':((-HALF,0,0),(0,1),(1,0)),'span':(0.,LENGTH),'openings':side},
            'East':{'frame':((HALF,0,0),(0,1),(-1,0)),'span':(0.,LENGTH),'openings':side}}

def compartments():
    """Every shelf space: side, row, direction, level, left, right, and whether the hero book stands in it.
    Local X runs from the aisle to the wall. The front edge of the books is CASE_DEPTH/2 from the middle."""
    x0,x1=AISLE,HALF-.385
    xc=(x0+x1)/2
    for s in (-1,1):
        for row,y in enumerate(ROWS):
            for direction in (-1,1):
                for level,z in enumerate(LEVELS):
                    for left,right in ((x0+.111,xc-.059),(xc+.059,x1-.111)):
                        hero=(s==1 and direction==-1 and abs(y-CASE_DEPTH/2-HERO_Y)<1e-4
                              and abs(z-HERO_Z)<1e-5 and left<HERO_X<right)
                        yield s,row,direction,level,left,right,hero
