# Bronze crown towers and elevated rail over the central canyon
def crown(x,y,z,scale,idx):
    C=City(idx)
    for i in range(7):
        a=scale*(1-i*.116);h=scale*(.165 if i else 15)
        C.block(x,y,z,a,a,h,0,2,.81)
        C.block(x,y,z+.01,a*1.04,a*1.04,.023,4 if i%2 else 2,2)
        for u in (-1,1):
            for v in (-1,1):
                C.block(x+u*a*.464,y+v*a*.464,z+.076,.04,.04,h+.12,2)
                C.block(x+u*a*.486,y+v*a*.486,z+.069,.019,.019,min(3,h),4)
        z+=scale*.16
    for i in range(5):
        d=(5-i)*.024
        C.block(x,y,z,d,d,.225,2)
        C.block(x,y,z,d*1.05,d*1.05,.031,4,4);z+=.2
    C.make(None)
for a in [(-1.61,4.35,-2.62,.75,12),(2.81,7.44,-3.9,.92,10),(1.72,10.29,-3.18,.74,8),(-4.38,4.3,-4.33,.81,12),(5.4,9.3,-2.9,.72,8),(-1.77,13.54,-3.44,.89,6)]:crown(*a)
rails=[]
cars=City(12)
def rail(x):
    return 7.38+.78*sin(x*.59),-6.55+.19*cos(x*.68)
for k in [-.19,.19]:
    rails.append([(x,rail(x)[0]+k,rail(x)[1]) for x in np.linspace(-13,13,220)])
tube('Viaduct',rails,steel,.052)
for x in np.arange(-12,12,.179):
    y,z=rail(x);cars.block(x,y,z,.082,.48,.064,1)
    cars.block(x,y-.22,z+.057,.029,.03,.046,4,4)
for x in np.arange(-11,11,2.4):
    y,z=rail(x);cars.block(x,y,z,.17,.21,15,2)
cars.make(None)
coaches=[]
for i in range(9):
    car=City(11)
    car.block(0,0,.24,.53,.27,.198,0,3,.43)
    car.block(0,0,.19,.52,.281,.032,4)
    if i==0:car.block(.265,0,.18,.018,.22,.07,5)
    coaches.append(car.make(None))
# Frozen bubbles at different depths and white mineral fractures
white=solid('Dry snow',(.63,.77,.83),.06,.52,.19)
frazil=[]
for i in range(100):
    x=U(-12,12);y=U(1,21);r=U(.003,.042)
    for j in range(5):
        br=r*U(.43,1.3);h=U(-.108,-.013)
        frazil.append([(x+br*cos(a),y+br*sin(a),h) for a in np.linspace(0,2*pi,14)])
bubbles=tube('Trapped air',frazil,white,.00135)
def fissures():
    vs=[];fs=[];lines=[]
    def fork(x,y,t,L,w):
        k=len(vs);line=[];base=t
        for i in range(L):
            t+=U(-.25,.25)+.12*(base-t)
            dx=.067*cos(t);dy=.067*sin(t)
            z=U(.37,.99)*w*(.18+.82*sin(pi*i/L)**.33)*(.8+.2*sin(i*.27))
            vs.extend([(x,y,.001),(x+z*.44,y+z*.32,-z)])
            if i:fs.append((k+2*i-2,k+2*i-1,k+2*i+1,k+2*i))
            if w>.045 and random.random()<.033:fork(x,y,t+choice([-1,1])*U(.43,1.12),random.randint(6,39),w*.35)
            line.append((x,y,.001))
            x+=dx;y+=dy
        lines.append(line)
    for a in [(-7,1.5,.154,153,.085),(4,1.7,2.1,140,.059),(-2.2,3.8,1.55,160,.087),(-6,13,-.29,186,.066),(9,2,1.77,131,.11),(-11,8,.23,87,.09)]:fork(*a)
    return mesh('Blue veins',vs,fs,[edge]),tube('White veins',lines,white,.0024)
veins=fissures()
# Flurries advected across the lens by a gusting crosswind
snowMat=solid('Flakes',(.81,.87,.96),.1,.42,.65)
snow=rng.uniform([-15,-2,-1],[15,34,14],(14500,3))
wind=rng.uniform([.57,-.19,-1.23],[1.41,.03,-.43],snow.shape)
snowrad=rng.lognormal(-5.1,.53,len(snow))
flurry=particles('Wind',snow,snowrad,snowMat,wind)
flakebase=np.array([v.co[:] for v in flurry.data.vertices]).reshape(-1,6,3)-snow[:,None,:]
# A layer of illuminated mist over open water
def mist():
    m,out=mat('Spindrift');geo=node('NewGeometry').outputs['Position']
    sep=node('SeparateXYZ');plug(geo,sep,0)
    z=sep.outputs[2]
    n=node('TexNoise');plug(geo,n,0);plug(.47,n,'Scale');plug(5,n,'Detail')
    v=node('VolumeScatter');plug((.49,.74,.87,1),v,0)
    mask=mathop('MAXIMUM',0,mathop('SUBTRACT',1,mathop('MULTIPLY',z,.255)))
    weight=node('Value');plug(mathop('MULTIPLY',mathop('MULTIPLY',mask,mathop('POWER',n.outputs[0],3)),weight.outputs[0]),v,1)
    plug(.34,v,'Anisotropy');plug(v.outputs[0],out,'Volume')
    mesh('Haze',[(x,y,z) for z in (.004,4.15) for x,y in [(-43,-30),(43,-30),(43,61),(-43,61)]],[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],[m])
    return weight.outputs[0]
fog=mist()
def details(t):
    for i,coach in enumerate(coaches):
        x=-3.98+2.48*t-i*.59
        y,z=rail(x)
        coach.location=(x,y,z)
        coach.rotation_euler.z=atan(.46*cos(x*.59))
    for ob in (*veins,bubbles):ob.hide_render=t>=9.37
    fog.default_value=.043+.114*ease((t-9.46)/.93)-.116*ease((t-11.18)/3.3)
    v=snow+wind*t
    v[:,2]=(v[:,2]+1)%15-1;v[:,0]=(v[:,0]+15)%30-15
    v[:,0]+=.16*np.sin(1.7*t+snow[:,1]);v[:,1]+=.124*np.cos(t*2+snow[:,0])
    flurry.data.vertices.foreach_set('co',(v[:,None,:]+flakebase*np.clip((np.linalg.norm(v-np.array(camera(t)[0]),axis=1)-.37)/1.78,0,1)[:,None,None]).astype('f').ravel());flurry.data.update()

# Distant avenues curve into the central station
avenue=City(14)
for i in range(-4,5):
    for j in range(-3,15):
        for k in range(3):
            u=i*3.1+U(-1.3,1.3);v=j*3.1+U(-1.34,1.34)
            if abs(u)<.68:continue
            w=U(.32,.98)
            avenue.block(u,v,-U(12.6,20.3),w,w,9,0,3,.8)
for lane in (-.39,-.27,.23,.35):
    for j in range(310):
        y=-3+j*.121;x=lane+.24*sin(.42*y)
        if random.random()>.43:
            avenue.block(x,y,-14,.049,.067,.028,4 if lane>0 else 5,4 if lane>0 else 5)
    tube('Expressway',[[(lane+.24*sin(.42*y),y,-14.12) for y in np.linspace(-3,36,110)]],steel,.094)
avenue.make(None)
# Rooftop aerials, cable stays and visual navigation lights
for x,y,z in [(-1.61,4.35,-1.47),(2.81,7.44,-2.53),(1.72,10.29,-1.87),(-4.38,4.3,-3.02),(5.4,9.3,-1.73),(-1.77,13.54,-2.04)]:
    tube('Stays',[[(x+.34*cos(t),y+.34*sin(t),z-1.11),(x+.083*cos(t),y+.083*sin(t),z-.05)] for t in np.arange(0,6.27,pi/6)],gold,.0041)
    tube('Crown',[[ (x+.18*cos(t),y+.18*sin(t),z-.3) for t in np.linspace(0,2*pi,44)]],steel,.024)

