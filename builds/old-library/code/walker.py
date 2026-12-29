"""Shadow caster and lower body. Stance positions come from the same clock as the eyes."""
from math import cos,sin,pi,sqrt,tau
from mathutils import Vector
import layout as L
from forms import aim,box,lathe,mat,mesh,put,stamp

def oxford(parent,side,leather,sole):
    # Lengthwise profiles extrude a separate welt, sole and leather upper.
    profile=[(-.092,.007,-.048,.011),(-.084,.034,-.068,.046),(-.066,.043,-.071,.050),
             (-.030,.045,-.071,.052),(.008,.045,-.068,.047),(.043,.047,-.060,.032),
             (.078,.051,-.066,.014),(.113,.055,-.072,-.003),(.145,.052,-.071,-.011),
             (.172,.044,-.068,-.018),(.19,.031,-.063,-.023),(.20,.006,-.057,-.034)]
    for layer in range(3):
        n=20
        v=[]
        for y,w,lo,hi in profile:
            for i in range(n):
                angle=tau*i/n
                center=-side*.009*L.ease(y,.081,.204)
                width=w*(1.025 if layer==1 else 1.)
                x=center+width*cos(angle)
                u=(1+sin(angle))/2
                z=lo+u*.012 if layer==0 else lo+.011+u*.006 if layer==1 else lo+.014+(hi-lo-.014)*u
                if layer==2: x=center+(x-center)*(1.02-.11*u)
                v.append((x,y,z))
        f=[(j+i,j+n+i,j+n+(i+1)%n,j+(i+1)%n) for j in range(0,len(v)-n,n) for i in range(n)]
        f.extend([tuple(range(n)),tuple(reversed(range(len(v)-n,len(v))))])
        mesh(('Sole','Welt','Upper')[layer],v,f,leather if layer==2 else sole,parent,True)
    box('Heel',(0,-.046,-.063),(.077,.071,.018),sole,parent,.006)
    for i in range(5):
        y=.027+.012*i
        lace=box('Lace',(0,y,.045-.53*(y-.025)),(.061,.0036,.0032),sole,parent,.001)
        lace.rotation_euler.z=.12*(-1)**i

def build(grey,frames):
    cloth=mat('Coat',(.153,)*3 if grey else (.041,.036,.029),.86)
    wool=mat('Charcoal twill',(.35,)*3 if grey else (.058,.061,.067),.84)
    ox=mat('Dark oxblood',(.113,)*3 if grey else (.06,.024,.016),.37)
    rubber=mat('Sole',(.058,)*3 if grey else (.013,.011,.008),.69)
    coat=lathe('Coat',[(.99,.172,.128,0,.006),(1.14,.167,.119,0,.012),(1.36,.224,.14,0,.021),(1.415,.217,.131,0,.022),
                      (1.45,.180,.112,0,.021),(1.478,.127,.096,0,.019),(1.505,.084,.086,0,.018),(1.53,.066,.078,0,.02)],cloth)
    skirt=lathe('Coat skirt',[(-.42,.222,.172,0,-.006),(-.30,.210,.160,0,-.002),(-.14,.200,.149,0,.002),(.04,.173,.128,0,.006)],cloth)
    head=lathe('Head',[(-.07,.060,.068,0,-.006),(0,.058,.070,0,0),(.035,.068,.090,0,.012),(.09,.084,.104,0,.010),(.155,.092,.111,0,.002),
                      (.205,.084,.102,0,-.004),(.24,.061,.075,0,-.006),(.258,.026,.032,0,-.006)],cloth,coat)
    head.location=(0,.028,1.525)
    # The glance ends above the shoes. Body, knees and arms only throw the shadow.
    for o in (head,coat,skirt): o.visible_camera=False
    def pose(t):
        """Shoulders turn against the hips. arms is 1 when the right arm is in front, which is when the left foot lands."""
        x,y,h,yaw=L.body(t)
        going=1-L.ease(t,15.9,L.STOP)
        w=pi*L.phase(t)
        return x,y,h,yaw,going,w,yaw+.095*going*cos(w-.12)
    for frame in frames:
        t=L.clock(frame)
        x,y,h,yaw,going,w,chest=pose(t)
        coat.location=(x,y,h)
        coat.rotation_euler=(-.018*going+.010*going*cos(2*w-.5),.016*going*sin(w-.2),-chest)
        stamp(coat,frame)
        turn=(L.camera(t)[1]*pi/180-chest+pi)%tau-pi
        head.rotation_euler=(0,0,-max(-1.1,min(1.1,turn)))
        stamp(head,frame,'rotation_euler')
        # The cloth hangs from the waist. The thighs push it, so it comes a little after them.
        skirt.location=(x,y,h+.99)
        skirt.rotation_euler=(going*(.030+.085*sin(2*w-1.5)),going*.070*sin(w-1.0),-yaw-.05*going*cos(w-.9))
        stamp(skirt,frame)
    for side in (-1,1):
        shoe=put('Right' if side>0 else 'Left',None)
        oxford(shoe,side,ox,rubber)
        shin=lathe('Cuff',[(0,.076,.073,0,.0),(.042,.079,.084,0,.001),
                   (.11,.074,.071,0,.006),(.22,.07,.07,0,.003),
                   (.56,.079,.079,0,-.007),(.82,.073,.078,0,-.003),
                   (1.02,.079,.081,0,.003)],wool)
        thigh=lathe('Thigh',[(-.045,.076,.079,0,0),(.13,.077,.081,0,0),
                     (.66,.091,.095,0,0),(1.12,.094,.108,0,.008)],wool)
        # Each segment runs from 0 to 1 and is stretched to its length: upper arm, then forearm, then the hand.
        upper=lathe('Sleeve',[(-.12,.036,.036,0,0),(-.02,.068,.068,0,0),(.2,.073,.075,0,0),(.8,.065,.068,0,0),(1.03,.058,.062,0,0)],cloth)
        lower=lathe('Forearm',[(-.04,.058,.062,0,0),(.4,.061,.063,0,0),(.85,.056,.058,0,0),(1.,.057,.059,0,0)],cloth)
        hand=lathe('Hand',[(-.1,.026,.032,0,0),(.2,.030,.045,0,0),(.55,.031,.048,0,0),(.85,.024,.036,0,0),(1.,.010,.017,0,0)],cloth)
        for o in (upper,lower,hand): o.visible_camera=False
        thigh.visible_camera=False
        prev={}
        for frame in frames:
            t=L.clock(frame)
            x,y,h,yaw=L.body(t)
            forward=Vector((sin(yaw),cos(yaw),0))
            across=Vector((cos(yaw),-sin(yaw),0))*side
            mid=Vector((x,y,h))
            hip=mid+.099*across+Vector((0,0,.926))
            a,b,z,r,pitch=L.foot(t,side>0)
            ankle=Vector((a,b,z))
            axis=(hip-ankle).normalized()
            bend=(forward-axis*axis.dot(forward)).normalized()
            knee=(hip+ankle)*.5+bend*sqrt(max(.001,.437**2-(hip-ankle).length_squared/4))
            shoe.location=ankle
            shoe.rotation_euler=(pitch,0,-r)
            stamp(shoe,frame)
            _,_,_,_,going,w,chest=pose(t)
            ahead=Vector((sin(chest),cos(chest),0))
            out=Vector((cos(chest),-sin(chest),0))*side
            down=Vector((0,0,-1))
            # Opposite arm and leg go forward together. The arms lag a little and are not quite alike.
            swing=-side*going*cos(w-(.20 if side>0 else .34))
            lift=.05+(.36 if side>0 else .43)*swing
            bend=lift+.20+.26*max(0,swing)+.07*going
            shoulder=mid+out*.196+Vector((0,0,1.405))
            elbow=shoulder+.300*(down*cos(lift)+ahead*sin(lift)+out*.17).normalized()
            wrist=elbow+.255*(down*cos(bend)+ahead*sin(bend)+out*.02).normalized()
            tips=wrist+.170*(down*cos(bend+.12)+ahead*sin(bend+.12)-out*.10).normalized()
            for o,a,b in ((shin,ankle,knee),(thigh,knee,hip),(upper,shoulder,elbow),(lower,elbow,wrist),(hand,wrist,tips)):
                aim(o,a,b)
                if o in prev and o.rotation_quaternion.dot(prev[o])<0:
                    o.rotation_quaternion.negate()
                prev[o]=o.rotation_quaternion.copy()
                stamp(o,frame,'location','rotation_quaternion','scale')
