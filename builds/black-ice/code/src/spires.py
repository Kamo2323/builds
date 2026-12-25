# The town marks the hour with astronomical clocks around its bell towers.
import random
rngSp=random.Random(44)
ash=solid('Blue slate',(.027,.043,.051),.33,.54)
copper=solid('Oxidised brass',(.138,.075,.035),.64,.34)
rimGold=solid('Inlaid metal',(.56,.291,.122),.65,.23)
rime=solid('Snow cap',(.57,.72,.83),.06,.7,.045)
dial,dpower=glow('Opaline',(1,.423,.112),2.72)
lancet,lpower=glow('Tracery',(1,.244,.041),3.7)
for socket in [dpower,lpower]:
    v=socket.default_value
    for f,k in [(0,1),(251,1),(256,.1),(259,.94),(261,.07),(265,0),(327,0),(353,1)]:
        socket.default_value=k*v;socket.keyframe_insert('default_value',frame=f)
def clocktower(name,location,scale,angles,parent=None,ruin=False):
    base=obj(name,None,parent);base.location=location;base.scale=(scale,)*3;base.rotation_euler=tuple(map(radians,angles))
    vs=[];fs=[];mi=[];mats=[ash,copper,rimGold,rime,dial,lancet,slate]
    def face(points,m):
        k=len(vs);vs.extend(points);fs.append(tuple(range(k,k+len(points))));mi.append(m)
    def frustum(x,y,z1,z2,r1,r2,m,n=8,offset=pi/8):
        def rim(r,z):return [(x+r*cos(a*2*pi/n+offset),y+r*sin(a*2*pi/n+offset),z) for a in range(n)]
        bot=rim(r1,z1);top=rim(r2,z2)
        for i in range(n):face([bot[i-1],bot[i],top[i],top[i-1]],m)
        if r2>0:face(top,m)
    def ring(r,z,W,m):frustum(0,0,z,z+W,r,r,m,16)
    def arc(r,z):return [(r*cos(a),r*sin(a),z) for a in np.linspace(0,2*pi,41)]
    # Stone core and graduated copper spire
    frustum(0,0,-6,1.43,.88,.68,0)
    for z in [-2.4,-1.52,-.65,.12,1.36,1.48]:
        frustum(0,0,z,z+.08,.82,.824,1)
        frustum(0,0,z+.08,z+.099,.848,.82,3 if ruin else 2)
        frustum(0,0,z-.045,z,.751,.82,2)
    frustum(0,0,1.51,2.38,.568,.482,0)
    frustum(0,0,2.38,2.55,.638,.493,1)
    frustum(0,0,2.55,3.54,.475,.234,0)
    frustum(0,0,3.54,4.73,.234,.038,1)
    frustum(0,0,4.73,5.51,.045,.009,2)
    for z,r in [(2.61,.513),(2.77,.461),(3.23,.35),(3.51,.297),(3.59,.248),(4.59,.094),(4.84,.069)]:
        ring(r,z,.033,2)
    ribs=[];snow=[];brass=[];markers=[]
    for j in range(8):
        t=(j+.5)*pi/4
        X,Y=cos(t),sin(t)
        for k,r in enumerate([.79,.596]):
            z=(-3.72 if k==0 else 1.53)
            top=(1.74 if k==0 else 2.56)
            frustum(X*r,Y*r,z,top,.111,.055,1)
            frustum(X*r,Y*r,top,top+.39,.079,.014,2)
            frustum(X*r,Y*r,top+.39,top+.56,.013,.004,1)
            brass.append([(X*r,Y*r,top+.22),(X*r*.89,Y*r*.89,top+.34),(X*r*.67,Y*r*.67,top+.62)])
        ribs.append([(.54*X,.54*Y,2.45),(.32*X,.32*Y,3.28),(.209*X,.209*Y,3.77),(.032*X,.032*Y,4.7)])
        for k in range(3):
            a=t+(k+1)*pi/16
            u,v=cos(a),sin(a)
            for rad,low,high in [(.514,1.63,2.27),(.696,-2.14,-1.57),(.687,-1.35,-.73),(.682,-.5,.014)]:
                d=.048
                face([(u*rad+d*v,v*rad-d*u,low),(u*rad-d*v,v*rad+d*u,low),(u*rad-d*v,v*rad+d*u,high-.12),(u*rad,v*rad,high),(u*rad+d*v,v*rad-d*u,high-.12)],5 if (k+j)%5 else 0)
    for j in range(4):
        t=j*pi/2
        def unit(u,v,d):return (u*cos(t)+d*sin(t),u*sin(t)-d*cos(t),.796+v)
        def disc(r,d,m):
            face([unit(r*cos(a),r*sin(a),d) for a in np.arange(64)*pi/32],m)
        disc(.545,.687,1);disc(.488,.699,4);disc(.418,.71,0);disc(.394,.72,4);disc(.076,.77,2)
        for k in range(60):
            a=k*pi/30
            p=.349 if k%5==0 else .444
            markers.append([unit(p*cos(a),p*sin(a),.738),unit(.475*cos(a),.475*sin(a),.738)])
        for a,L in [(1.31,.397),(3.551,.275)]:
            markers.append([unit(-.06*cos(a),-.06*sin(a),.761),unit(L*cos(a),L*sin(a),.761)])
            for q in (-1,1):
                markers.append([unit(.081*cos(a+q*.261),.081*sin(a+q*.261),.76),unit(L*cos(a),L*sin(a),.761)])
        brass.append([unit(.523*cos(a),.523*sin(a),.702) for a in np.linspace(0,2*pi,57)])
        if ruin:snow.append([unit(.549*cos(a),.549*sin(a),.701) for a in np.linspace(.53,2.61,38)])
    if ruin:
        for i in range(155):
            a=rngSp.random()*2*pi;L=rngSp.uniform(.038,.273)
            z=rngSp.choice([1.414,1.538,2.473])
            r=.821 if z<2 else .608
            frustum(cos(a)*r,sin(a)*r,z-L,z,.0005,rngSp.uniform(.002,.016),3,5)
    tower=mesh('Clock house',vs,fs,mats,ids=mi,parent=base)
    tube('Ribs',ribs,copper,.018,base)
    tube('Indices',markers,ash,.012,base)
    tube('Bezels',brass,rimGold,.017,base)
    if snow:tube('Drift',snow,rime,.025,base)
    return base
clocktower('First hour',(-1.65,5.52,-3.02),.507,(0,0,11))

clocktower('Belfry',(-2.01,-1.36,4.22),.773,(0,0,0),whale)
clocktower('Outpost',(-17.76,9.37,.09),1.29,(8,-12,64),ruin=True)
clocktower('Outpost II',(-22.8,20.8,-1.79),1.27,(8,-8,40),ruin=True)

# Frayed wires that still connect the two towers
cables=[];insulators=[]
for k in range(4):
    a=Vector((-17.96+k*.137,9.11+k*.24,1.93+k*.04))
    z=Vector((-22.97+k*.13,20.53+k*.182,.17+k*.06))
    cables.append([a.lerp(z,float(u))+Vector((0,0,-(1.27+.11*k)*4*u*(1-u))) for u in np.linspace(0,1,77)])
tube('Wire',cables,ash,.014)
