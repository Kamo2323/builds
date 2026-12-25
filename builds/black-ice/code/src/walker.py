# Layered clothing over a posed adult figure, dimensions in metres.
def dress():
    rand=random.Random(726)
    coat=solid('Expedition canvas',(.245,.044,.014),0,.76)
    charcoal=solid('Gaiters',(.029,.034,.048),0,.49)
    hide=solid('Leather',(.035,.024,.021),.07,.42)
    metal=solid('Gunmetal',(.09,.104,.121),.82,.26)
    trim=solid('Waxed cord',(.32,.23,.112),.2,.51)
    wool=solid('Scarf',(.28,.019,.008),0,.81,.083)
    pelt=solid('Pelt',(.45,.32,.21),.09,.77,.033)
    darkfur=solid('Undercoat',(.22,.125,.061),.14,.55,.031)
    glass=solid('Goggles',(.011,.026,.037),.67,.086)
    def drape(name,m,sections,freq=8,depth=.038,k=48):
        points=[]
        a=np.array(sections)
        for t in np.linspace(0,len(a)-1,(len(a)-1)*5+1):
            x,y,z,w,d=[np.interp(t,np.arange(len(a)),q) for q in a.T]
            for j,u in enumerate(np.linspace(0,2*pi,k+1)):
                fold=sin(u*freq+t*.78)+.72*sin(2.36*t+3*cos(u*3+t))+.41*sin(31*u+4*sin(2*t))
                r=1+depth*fold
                points.append((x+w*r*cos(u),y+d*r*sin(u),z+depth*.26*(cos(3*u+t)+.5*sin(7*u))))
        points.extend([(a[-1,0],a[-1,1],a[-1,2]+.002)]*(k+1))
        return reflect(grid(name,points,(len(a)-1)*5+2,k+1,[m],parent=walkbody))
    def ring(x,y,z,w,d,th,m):
        limb([(x+w*cos(t),y+d*sin(t),z+.003*sin(5*t)) for t in np.linspace(0,2*pi,48)],th,m)
    def line(a,b,r,m):limb([a,b],r,m)
    # Weight is on the forward boot. The rear knee flexes under the pack.
    for sign,foot,knee,hip in [(-1,(-.223,.13),(-.176,.154),(-.091,.033)),(1,(.247,-.115),(.177,.055),(.107,-.02))]:
        x,y=foot;u,v=knee;a,h=hip
        drape('Overtrousers',charcoal,[(x,y,.136,.065,.067),(x,y,.217,.078,.073),(x,y,.248,.082,.084),(x,y,.34,.075,.08),(u,v,.421,.084,.093),(u,v,.471,.075,.094),(u,v,.501,.082,.089),(u,v,.543,.094,.1),(a,h,.758,.109,.116),(a,h,.949,.106,.114)],7,.046)
        drape('Boot',hide,[(x,y+.05,.024,.069,.151),(x,y+.051,.076,.073,.15),(x,y+.042,.104,.067,.126),(x,y,.16,.069,.08),(x,y,.227,.072,.077)],4,.022)
        ring(x,y+.048,.033,.066,.148,.019,rubber)
        ring(x,y+.049,.078,.073,.15,.0032,charcoal)
        for j in range(5):
            ya=y+.155-.017*j;z=.108+.011*j
            line((x-.04,ya,z),(x+.04,ya-.018,z+.009),.0042,trim)
            line((x+.04,ya,z),(x-.04,ya-.018,z+.009),.0042,trim)
        limb([(x+.061*cos(t),y+.104+.048*sin(t),.101+.011*sin(t)) for t in np.linspace(0,pi,29)],.004,metal)
        ring(x,y,.23,.078,.082,.012,metal)
        for j in range(6):
            z=.11+j*.016
            line((x-.04,y+.1-j*.004,z),(x+.04,y+.1-j*.004,z+.008),.004,trim)
        drape('Gaiter',charcoal,[(x,y,.16,.076,.08),(x,y,.28,.086,.091),(x,y,.349,.075,.08),(x*.95,y-.023,.405,.078,.084),(x*.87,y-.044,.479,.085,.081),(x*.78,y-.097,.529,.083,.086),(x*.75,y-.14,.573,.082,.084)],8,.029)
        ring(x,y,.335,.078,.082,.007,hide)
    # Bent torso, storm flap, bellows pockets, straps and a cinched waist.
    drape('Anorak',coat,[(.025,-.027,.69,.239,.181),(.021,-.021,.739,.238,.177),(.016,-.016,.86,.216,.166),(.015,-.026,1.005,.183,.141),(.014,-.02,1.049,.174,.143),(.015,-.022,1.107,.203,.157),(.018,-.015,1.238,.22,.151),(.03,.003,1.343,.236,.153),(.025,.013,1.451,.208,.115),(.03,.013,1.488,.123,.119)],11,.032)
    ring(.025,-.024,.701,.242,.179,.012,charcoal)
    ring(.014,-.021,1.038,.189,.147,.025,hide)
    limb([(.022,.161,.714),(.011,.157,.861),(.01,.136,1.05),(.027,.148,1.239),(.039,.169,1.451)],.012,hide)
    for i in range(10):pebble((.04,.159,.765+i*.065),(.007,.005,.008),metal)
    for s in (-1,1):
        cx=.017+s*.13
        drape('Pocket',coat,[(cx,.106,.758,.062,.025),(cx,.126,.798,.074,.042),(cx,.131,.921,.068,.04),(cx,.121,.94,.068,.032)],7,.025)
        line((cx-.067,.168,.91),(cx+.067,.168,.91),.011,hide)
        pebble((cx,.174,.886),(.008,.009,.009),trim)
        limb([(cx,-.21,1.17),(cx,-.12,1.45),(cx,.033,1.472),(cx,.139,1.326),(cx,.129,1.19),(.018+s*.164,.064,1.027)],.025,charcoal)
        limb([(cx-.012,.16,1.34),(cx-.012,.152,1.21)],.004,trim)
    pebble((.024,-.202,1.246),(.227,.13,.348),charcoal)
    limb([(-.17,-.219,1.39),(.218,-.219,1.39)],.091,hide)
    for s in (-1,1):ring(s*.173,-.22,1.455,.041,.093,.014,charcoal)
    # Sleeves, articulated gloves and a raised lantern hand
    for s,P in [(-1,[(-.16,0,1.405),(-.254,.012,1.314),(-.304,.083,1.184),(-.356,.167,1.15),(-.464,.272,1.278),(-.493,.299,1.34)]),(1,[(.204,-.01,1.391),(.272,-.03,1.299),(.311,-.028,1.116),(.341,.015,1.045),(.382,.14,.922),(.407,.199,.88)])]:
        for i in range(len(P)-1):
            start=Vector(P[i]);end=Vector(P[i+1]);D=(end-start).normalized()
            a=D.cross(Vector((0,1,0))).normalized();b=D.cross(a)
            points=[]
            for j,q in enumerate(np.linspace(0,1,11)):
                mid=start.lerp(end,q);r=.107-.008*(i+q)
                for t in np.linspace(0,2*pi,33):
                    R=r*(1+.056*sin(8*t+i+q*4)+.065*sin(t*4+q*12))
                    points.append(mid+float(R)*(cos(t)*a+sin(t)*b))
            reflect(grid('Sleeve',points,11,33,[coat],parent=walkbody))
            pebble(start,(.103-i*.008,)*3,coat)
        hand=Vector(P[-1])
        pebble(hand,(.066,.064,.069),hide)
        for j in range(4):pebble(hand+Vector(((j-1.5)*.021,.046,.014)),(.013,.026,.038),charcoal)
        pebble(hand+Vector((-s*.04,.029,.03)),(.024,.028,.041),hide)
    # Insulated hood, curved visor and individual guard hairs
    pebble((.025,.016,1.601),(.131,.142,.159),coat)
    pebble((.025,.107,1.613),(.106,.091,.143),rubber)
    pebble((.026,.184,1.646),(.105,.031,.042),glass)
    limb([(-.069,.198,1.669),(-.014,.213,1.679),(.068,.211,1.677),(.119,.192,1.666)],.004,metal)
    lens,_=glow('Sky in visor',(.7,.39,.149),.39)
    limb([(-.056,.211,1.649),(-.019,.216,1.656),(.029,.217,1.654),(.055,.216,1.653)],.006,lens)
    for i in range(4):ring(.03,.048,1.457+i*.028,.146,.146,.037,wool)
    fur=[[],[]]
    for j in range(2100):
        t=rand.random()*2*pi
        base=Vector((.026+.125*cos(t),.13+rand.uniform(-.041,.032),1.621+.146*sin(t)))
        d=Vector((cos(t)+rand.gauss(0,.35),rand.random(),sin(t)+rand.gauss(0,.35)))
        length=rand.uniform(.018,.056)
        fur[j%2].append([base,base+d*length*.6,base+d*length+Vector((.008,0,-.013))])
    for i,m in enumerate([pelt,darkfur]):reflect(tube('Guard hair',fur[i],m,.00156,walkbody))
    # Wire bail, oil reservoir, lamp chimney and cage
    x,y,z=-.493,.307,1.142
    limb([(x+.081*cos(t),y,z+.088+.118*sin(t)) for t in np.linspace(0,pi,27)],.0052,metal)
    drape('Tank',metal,[(x,y,z-.123,.064,.064),(x,y,z-.109,.076,.076),(x,y,z-.079,.058,.058)],4,0)
    drape('Chimney',metal,[(x,y,z+.055,.067,.067),(x,y,z+.067,.079,.079),(x,y,z+.081,.043,.043),(x,y,z+.119,.029,.029)],4,0)
    pebble((x,y,z-.009),(.035,.035,.057),glint)
    for t in np.linspace(0,2*pi,9):
        line((x+.061*cos(t),y+.061*sin(t),z-.089),(x+.061*cos(t),y+.061*sin(t),z+.067),.0065,metal)
    ring(x,y,z-.029,.064,.064,.0036,metal)
    rim=light('Snow bounce','POINT',(.61,.55,2.14),17,(.41,.63,1),.084);rim.parent=walkbody
    rim.data.keyframe_insert('energy',frame=405);rim.data.energy=0;rim.data.keyframe_insert('energy',frame=381)
    lamp=light('Flame','POINT',(x,y+.035,z),11,(1,.324,.083),.083)
    lamp.parent=walkbody
    for f in range(400,451):
        lamp.data.energy=16+1.6*sin(f*1.11)+.83*cos(.73*f);lamp.data.keyframe_insert('energy',frame=f)
    lamp.data.energy=0;lamp.data.keyframe_insert('energy',frame=383)
dress()
# Inextensible wool strip. Verlet integration, distance projections and bending springs.
def scarf():
    rows=25
    base=np.array([.136,.064,1.514])
    step=.036
    P=np.tile(base,(rows,1))+np.arange(rows)[:,None]*np.array([.03,-.014,-.012])
    last=P.copy()
    def shape(P):
        T=np.gradient(P,axis=0)
        U=np.cross(T,[0,1,0])
        U/=np.maximum(np.linalg.norm(U,axis=1)[:,None],1e-8)
        return (P[:,None,:]+U[:,None,:]*np.linspace(-.051,.051,5)[None,:,None]).reshape(-1,3)
    obj=reflect(grid('Windblown wool',shape(P),rows,5,[solid('Crimson',(.505,.012,.003),.02,.52,.33)],parent=walkbody))
    obj.shape_key_add(name='Rest')
    dt=1/120
    for f in range(336,451):
        for j in range(4):
            t=(f+j/4)/30
            q=P.copy()
            wind=np.column_stack([np.full(rows,20+6*sin(14*t)),np.full(rows,-9),-6+15*np.sin(17*t-P[:,0]*10)+13*cos(7*t)])
            P+=.972*(P-last)+wind*dt**2
            last=q
            P[1:-1]+=.145*(P[2:]+P[:-2]-2*P[1:-1])
            for i in range(12):
                for k in (0,1):
                    D=P[1+k::2]-P[k:-1:2]
                    push=.5*D*(1-step/np.maximum(np.linalg.norm(D,axis=1)[:,None],1e-6))
                    P[1+k::2]-=push;P[k:-1:2]+=push;P[0]=base
        if f<374:continue
        key=obj.shape_key_add(name=str(f))
        key.data.foreach_set('co',shape(P).astype('f').ravel())
        for frame,value in [(f-1,0),(f,1),(f+1,0)]:
            key.value=value;key.keyframe_insert('value',frame=frame)
scarf()
