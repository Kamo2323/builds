# Armillary instrument half swallowed by the eastern shore
sphere=obj('Tide clock');sphere.location=(25.4,10.36,-.62);sphere.rotation_euler=(.29,-.23,-1.23)
dialmetal=solid('Verdigris',(.047,.096,.105),.6,.33)
diallamp,power=glow('Limb',(1,.225,.046),4)
for f,k in [(0,3.8),(249,3.8),(257,0)]:power.default_value=k;power.keyframe_insert('default_value',frame=f)
def orbits(idx,r,angle,width,marks=True):
    rot=Euler(angle).to_matrix()
    def orbit(a,d,y=0):return rot@Vector((d*cos(a),y,d*sin(a)))
    def arc(radius,y=0):return [orbit(a,radius,y) for a in np.linspace(0,2*pi,195)]
    v=[];faces=[]
    for i,a in enumerate(np.linspace(0,2*pi,195)):
        v.extend(orbit(a,r+q*width,k*width*.51) for q,k in [(-1,-1),(1,-1),(1,1),(-1,1)])
        if i:
            for j in range(4):faces.append(((i-1)*4+j,(i-1)*4+(j+1)%4,i*4+(j+1)%4,i*4+j))
    mesh('Graven brass',v,faces,[dialmetal],parent=sphere)
    tube('Inscription',[arc(r+q*width,-width*.59) for q in (-.91,.91)],rimGold,.024,sphere)
    if idx in [0,2]:tube('Light channel',[arc(r-.82*width,-width*.69)],diallamp,.017,sphere)
    if marks:
        bars=[];major=[];links=[]
        for j in range(180):
            a=2*pi*j/180
            d=width*(1.9 if j%15==0 else .7 if j%5==0 else .18)
            bars.append([orbit(a,r+width*.73,-width*.57),orbit(a,r-d,-width*.57)])
            if j%15==0:
                major.append([orbit(a-.047,r-.92*width),orbit(a,r-3.68*width),orbit(a+.047,r-.92*width)])
                links.append([orbit(a,r-3.68*width),orbit(a,r-4*width)])
        tube('Ticks',bars,rimGold,.012,sphere)
        tube('Points',major,copper,.039,sphere)
        tube('Nodes',links,diallamp,.071,sphere)
        tube('Orbit',[arc(r-width*3.71)],copper,.036,sphere)
    if idx==0:
        tube('Rime',[ [orbit(a,r+width*1.04,-.013) for a in np.linspace(.29,2.93,130)] ],rime,.064,sphere)
        tube('Glaze',[[orbit(a,r-width,.01),orbit(a,r-width,.01)-Vector((.064,.06,rngSp.uniform(.12,.95)))] for a in np.linspace(.86,2.06,108)],edge,.015,sphere)
for k,(r,ang,w) in enumerate([(7.2,(0,0,0),.202),(6.1,(1.04,.13,-.31),.128),(5.38,(-.59,.41,1.14),.12),(4.5,(1.22,.0,.22),.095),(3.36,(.38,-.22,.19),.111)]):orbits(k,r,ang,w,k!=3)
ax=Vector((.17,-.13,1))
tube('Axle',[[-8.23*ax,8.35*ax]],copper,.10,sphere)
tube('Finial',[[ax*8.34,ax*8.62]],diallamp,.087,sphere)
for k in range(12):
    a=pi*k/6
    tube('Globe',[[Vector((1.89*cos(a)*sin(v),1.89*sin(a)*sin(v),1.89*cos(v))) for v in np.linspace(0,pi,50)]],rimGold,.047,sphere)
b.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=36,radius=1.84)
globe=b.context.object;globe.parent=sphere;globe.data.materials.append(slate)
def lights():
    for pt in [(24.7,10.3,1),(-16.6,8.35,1.8),(-1.66,5.08,-2.14),(1.72,12.12,-2.97)]:
        o=light('Beacon fire','POINT',pt,72 if pt[2]>0 else 12,(1,.255,.044),.044)
        o.data.keyframe_insert('energy',frame=250);o.data.energy=0;o.data.keyframe_insert('energy',frame=259)
lights()
# Mountainside ranks of larch, with snow driven along the base of each slope.
def distant_trees():
    v=[];fs=[];ids=[]
    for i in range(7800):
        a=rngSp.uniform(-2.51,2.51)
        if abs(a)<.16:continue
        d=rngSp.uniform(74,114)
        x=sin(a)*d;y=cos(a)*d
        z=-.21+max(0,d-84)*(.142+.061*sin(15*a)+.083*cos(9*a))
        h=rngSp.uniform(.52,3.39);w=h*rngSp.uniform(.09,.18)
        for k in range(3):
            off=rngSp.random()*pi
            base=z+k*.205*h
            top=z+(.57+k*.215)*h
            width=w*(1-.22*k)
            j=len(v)
            v.extend([(x+width*cos(off+t),y+width*sin(off+t),base) for t in (0,1.57,3.14,4.71)]+[(x,y,top)])
            for q in range(4):
                fs.append((j+q,j+(q+1)%4,j+4));ids.append(1 if q==1 and k==2 and rngSp.random()<.065 else 0)
    mesh('Tree line',v,fs,[solid('Larch',(.013,.029,.037),0,.96),rime],ids=ids)
distant_trees()
