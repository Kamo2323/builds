"""Static Pompeii sets. Geometry in metres. No scene changes on import."""
from math import sin, cos, pi, tau, exp, sqrt, atan2
from pathlib import Path
from random import Random

ASSETS=Path(__file__).parent/'assets'
MAPS={
 'rubble':('rustic_stone_wall',.145),'course':('old_stone_wall_02',.19),'grit':('stone_wall_03',.29),
 'lime':('rough_plaster_03',.23),'decay':('damaged_plaster',.24),
 'wall':('plaster_stone_wall_01',.26),'wood':('medieval_wood',.15),
 'lava':('dark_rock',.014),'soil':('dirt_floor',.3),'clay':('clay_plaster',.115),
 'bark':('pine_bark',.094),'grass':('aerial_grass_rock',.132)}
PW1_BOUNDS=((2.,1.9,.65),(2.3,4.2,3.2))
PW1_MATERIAL='A_PW1'
LAMP_POS=(3.7,2.45,.55)

def surface(name,color,tex=None,size=2,bump=.008,rough=.76,wear=0):
    import bpy
    m=bpy.data.materials.new('A_'+name)
    m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    def node(t):
        return nt.nodes.new('ShaderNode'+t)
    def feed(s,v):
        if hasattr(v,'node'): nt.links.new(v,s)
        else: s.default_value=v
    def math(op,a,b=0):
        n=node('Math')
        n.operation=op
        feed(n.inputs[0],a)
        feed(n.inputs[1],b)
        return n.outputs[0]
    def mix(t,a,b,op='MIX'):
        n=node('MixRGB')
        n.blend_type=op
        for s,v in zip(n.inputs,[t,a,b]): feed(s,v)
        return n.outputs[0]
    pos=node('NewGeometry').outputs['Position']
    def noise(scale,detail=5):
        n=node('TexNoise')
        feed(n.inputs[0],pos)
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.68
        return n.outputs[0]
    def sample(key,span):
        img,avg=MAPS[key]
        n=node('TexImage')
        n.image=bpy.data.images.load(str(next(ASSETS.glob(img+'_diff*.jpg'))),check_existing=True)
        n.projection='BOX'
        n.projection_blend=.16
        v=node('VectorMath')
        v.operation='SCALE'
        feed(v.inputs[0],pos)
        feed(v.inputs['Scale'],1/span)
        feed(n.inputs[0],v.outputs[0])
        return math('DIVIDE',n.outputs[0],avg)
    c=(*color,1)
    if tex:
        factor=sample(tex,size)
        large=noise(2.2/size)
        factor=math('MULTIPLY',factor,math('ADD',.24,math('MULTIPLY',large,1.48)))
        if name.startswith('pot'): factor=mix(.46,(1,1,1,1),factor)
        if name=='vineyard':
            factor=math('MULTIPLY',factor,math('MULTIPLY',1.9,noise(.048)))
        col=mix(1,c,factor,'MULTIPLY')
        height=factor
        if wear:
            z=node('SeparateXYZ')
            feed(z.inputs[0],pos)
            dirt=math('MAXIMUM',0,math('SUBTRACT',1,math('MULTIPLY',z.outputs[2],.91)))
            erosion=math('ADD',noise(1.35),math('MULTIPLY',dirt,.21))
            edge=math('MULTIPLY',22,math('SUBTRACT',erosion,wear))
            worn=sample('course',2.45)
            col=mix(edge,col,mix(1,(.25,.182,.123,1),worn,'MULTIPLY'))
            height=mix(edge,factor,math('SUBTRACT',worn,1.5))
            col=mix(dirt,col,(.44,.415,.375,1),'MULTIPLY')
        if name in ('PW1','restoration','survey','washed') or name.startswith('jar'):
            xyz=node('SeparateXYZ')
            feed(xyz.inputs[0],pos)
            x,y,z=xyz.outputs
            def add(a,b): return math('ADD',a,b)
            def mul(a,b): return math('MULTIPLY',a,b)
            def sub(a,b): return math('SUBTRACT',a,b)
            def mask(a,threshold,k): return mul(sub(a,threshold),k)
            def clamp(a): return math('MINIMUM',1,math('MAXIMUM',0,a))
            if name.startswith('jar'):
                dust=name.endswith('old')
                tooth=noise(64,3)
                rings=math('SINE',add(mul(z,850),mul(large,16)))
                height=add(mul(.34,height),add(mul(.03,rings),tooth))
                patina=add(mul(large,.52),mul(tooth,.24))
                col=mix(.32,c,col)
                col=mix(mask(patina,.352 if dust else .5,6),col,(.401,.326,.266,1))
                col=mix(mask(sub(.22,z),.02,3),col,(.24,.185,.135,1),'MULTIPLY')
                col=mix(.17,col,add(.94,mul(.38,rings)),'MULTIPLY')
            else:
                if name=='PW1':
                    # Painted scheme on the north face, seen in the night shot: dark dado,
                    # red and ochre panels with fine frames, one small picture, pale upper wall.
                    wobble=mul(sub(noise(7),.5),.014)
                    u,v=add(y,wobble),add(z,wobble)
                    north=math('GREATER_THAN',x,2.298)
                    flakes=clamp(mask(noise(2.6,6),.625,22))
                    keep=mul(north,sub(1,mul(flakes,.92)))
                    shade=mul(add(.45,mul(noise(17,4),1.1)),add(.50,mul(noise(2.1,4),1.0)))
                    def box(u0,u1,v0,v1):
                        return mul(mul(math('GREATER_THAN',u,u0),math('LESS_THAN',u,u1)),
                                   mul(math('GREATER_THAN',v,v0),math('LESS_THAN',v,v1)))
                    def frame(u0,u1,v0,v1,w):
                        return sub(box(u0,u1,v0,v1),box(u0+w,u1-w,v0+w,v1-w))
                    def paint(base,where,rgb):
                        return mix(mul(where,keep),base,mix(1,(*rgb,1),shade,'MULTIPLY'))
                    red,ochre,black=(.25,.028,.013),(.44,.215,.045),(.030,.021,.016)
                    cream,dark=(.66,.50,.27),(.15,.012,.006)
                    col=paint(col,box(1.6,5.3,-.1,.72),black)
                    col=paint(col,box(1.6,5.3,.585,.605),cream)
                    col=paint(col,box(1.6,5.3,.72,.81),red)
                    for u0,u1,ground,line in ((1.66,2.36,red,cream),(2.47,3.66,ochre,dark),(3.77,4.74,red,cream)):
                        col=paint(col,box(u0,u1,.86,2.26),ground)
                        col=paint(col,frame(u0+.075,u1-.075,.935,2.185,.017),line)
                    sag=sub(u,3.065)
                    swag=add(1.34,mul(mul(sag,sag),1.5))
                    leaf=mul(sub(noise(34,2),.22),.13)
                    garland=mul(math('LESS_THAN',math('ABSOLUTE',sub(v,swag),0),leaf),
                                mul(math('GREATER_THAN',u,2.70),math('LESS_THAN',u,3.43)))
                    col=paint(col,garland,(.040,.082,.018))
                    for end in (2.70,3.43):
                        col=paint(col,box(end-.014,end+.014,1.14,1.57),dark)
                    col=paint(col,box(1.6,5.3,2.33,2.45),red)
                    col=paint(col,box(1.6,5.3,2.55,2.572),dark)
                if name in ('restoration','survey'):
                    old=name=='survey'
                    n=noise(3.35)
                    detail=noise(32,3)
                    border=add(add(mul(n,.63),mul(detail,.165)),mul(y,.105))
                    boundary=mask(sub(z,border),.27 if old else .16,56)
                    patch=sample('decay',2.52)
                    col=mix(boundary,mix(1,(.4,.285,.178,1),patch,'MULTIPLY'),col)
                    height=mix(boundary,patch,add(factor,.58))
                    exposed=mask(sub(add(mul(n,.72),mul(detail,.146)),z),-.19 if old else .067,46)
                    rock=sample('rubble',1.91)
                    col=mix(exposed,col,mix(1,(.29,.242,.199,1),rock,'MULTIPLY'))
                    height=mix(exposed,height,sub(rock,1.4))
                    if old: col=mix(.25,col,(.45,.42,.385,1))
                col=mix(clamp(sub(.77,mul(z,1.12))),col,(.35,.315,.29,1),'MULTIPLY')
        feed(bs.inputs['Base Color'],col)
        gloss=math('ADD',rough-.22,math('MULTIPLY',large,.44))
        if name.startswith('basalt'):
            coord=node('SeparateXYZ')
            feed(coord.inputs[0],pos)
            x,y,z=coord.outputs
            drift=math('MULTIPLY',.043,math('SINE',math('MULTIPLY',y,.56)))
            lane=math('ABSOLUTE',math('ADD',x,drift))
            track=math('ABSOLUTE',math('SUBTRACT',lane,.702))
            amount=math('MAXIMUM',0,math('SUBTRACT',1,math('MULTIPLY',track,7.23)))
            gloss=math('SUBTRACT',gloss,math('MULTIPLY',amount,.24))
            feed(bs.inputs['Base Color'],mix(amount,col,(.62,.65,.68,1),'MULTIPLY'))
        feed(bs.inputs['Roughness'],gloss)
        if bump:
            n=node('Bump')
            feed(n.inputs['Height'],height)
            feed(n.inputs['Distance'],bump)
            feed(n.inputs['Strength'],.62)
            feed(bs.inputs['Normal'],n.outputs[0])
    else:
        feed(bs.inputs['Base Color'],c)
        feed(bs.inputs['Roughness'],rough)
    return m

class Set:
    def __init__(self,scene,name,seed):
        import bpy
        self.scene=scene
        self.cols=[]
        self.collection(name)
        self.r=Random(seed)
        self.u=self.r.uniform
        self.pick=self.r.choice
        self.batches={}
        self.m={}
        self.objects=[]
    def collection(self,name):
        import bpy
        self.col=bpy.data.collections.new('A_'+name)
        self.scene.collection.children.link(self.col)
        self.cols.append(self.col)
    def mat(self,name,*args,**kw):
        self.m[name]=surface(name,*args,**kw)
    def palette(self):
        for k,c in enumerate([(.43,.151,.072),(.34,.094,.045),(.5,.223,.118),(.29,.103,.057),(.55,.28,.144)]):
            self.mat('pot'+str(k),c,'lime',.93,.00085,.68)
        for k,c in enumerate([(.13,.057,.024),(.22,.116,.048),(.074,.034,.017),(.24,.18,.115)]):
            self.mat('oak'+str(k),c,'wood',1.45,.004)
        self.mat('stone',(.36,.304,.222),'lime',1.3,.011)
        self.mat('mortar',(.234,.19,.132),'wall',2,.019)
        self.mat('dust',(.215,.155,.095),'soil',1.8,.009)
        self.mat('iron',(.043,.029,.019),'lava',1,.002,.44)
        self.mat('red',(.32,.036,.014),'decay',3,.005,.76,.627)
        self.mat('white',(.683,.555,.38),'lime',2,.005,.8,.625)
        self.mat('gold',(.605,.292,.056),'decay',3.3,.006,.78,.62)
        self.mat('black',(.073,.064,.052),'decay',3,.007,.77,.62)
        self.mat('chalk',(.72,.607,.434),'lime',1,.002)
        self.mat('ink',(.235,.024,.009),'lime',.7,.001)
        self.mat('void',(.009,.005,.003))
    def mesh(self,mat,v,f,b=0,smooth=False,name=''):
        verts,faces=self.batches.setdefault((self.col,mat,b,smooth,name),([],[]))
        offset=len(verts)
        verts.extend(v)
        faces.extend(tuple(offset+i for i in face) for face in f)
    def flush(self):
        import bpy
        for (col,m,b,sm,name),(v,f) in self.batches.items():
            me=bpy.data.meshes.new(name or 'A_'+m)
            me.from_pydata(v,[],f)
            me.materials.append(self.m[m])
            me.update()
            if sm: me.polygons.foreach_set('use_smooth',[True]*len(f))
            o=bpy.data.objects.new(me.name,me)
            col.objects.link(o)
            self.objects.append(o)
            if b:
                mod=o.modifiers.new('Worn edges','BEVEL')
                mod.width=b
                mod.segments=2
                mod.use_clamp_overlap=False
                mod.harden_normals=True
        self.batches.clear()
    def result(self,notes):
        self.flush()
        return dict(objects=self.objects,collections=self.cols,lights=[],events=[],notes=notes)
    def prism(self,m,points,base,top,b=0,name=''):
        n=len(points)
        v=[(x,y,h(x,y) if callable(h) else h) for h in (base,top) for x,y in points]
        f=[tuple(reversed(range(n))),tuple(range(n,n*2))]
        f.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        self.mesh(m,v,f,b,name=name)
    def box(self,m,x,y,z,w,d,h,b=0,angle=0,name=''):
        self.prism(m,[(x+i*w*cos(angle)-j*d*sin(angle),y+j*d*cos(angle)+i*w*sin(angle)) for i,j in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],z-h/2,z+h/2,b,name)
    def rings(self,m,rows,cap=True,smooth=True):
        n=len(rows[0])
        v=[p for row in rows for p in row]
        f=[(j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i) for j in range(0,len(v)-n,n) for i in range(n)]
        if cap: f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
        self.mesh(m,v,f,smooth=smooth)
    def tube(self,m,path,r,n=9,smooth=True):
        from mathutils import Vector
        rows=[]
        axis=None
        for i,p in enumerate(path):
            t=(Vector(path[min(len(path)-1,i+1)])-Vector(path[max(0,i-1)])).normalized()
            if axis is None: axis=Vector((0,0,1)) if abs(t.z)<.92 else Vector((1,0,0))
            side=t.cross(axis).normalized()
            axis=side.cross(t)
            radius=r[i] if isinstance(r,(list,tuple)) else r
            rows.append([tuple(Vector(p)+radius*(cos(tau*k/n)*axis+sin(tau*k/n)*side)) for k in range(n)])
        self.rings(m,rows,True,smooth)
    def ball(self,m,x,y,z,w,d,h,n=10,jitter=0):
        rows=[]
        for i in range(n//2+1):
            a=pi*(i/n*2-.5)*.995
            row=[]
            for j in range(n):
                t=j*tau/n
                k=self.u(1-jitter,1+jitter) if jitter else 1
                row.append((x+w*cos(a)*cos(t)*k,y+d*cos(a)*sin(t)*k,z+h*sin(a)*k))
            rows.append(row)
        self.rings(m,rows)
    def turn(self,m,x,y,z,profile,n=32,warp=0):
        rows=[]
        for r,h in profile:
            row=[]
            for i in range(n):
                a=tau*i/n
                rad=r*(1+warp*(sin(3*a+9*h)+.55*cos(5*a+11*y)+.18*sin(12*a)))
                row.append((x+rad*cos(a),y+rad*sin(a),z+h+warp*r*sin(4*a+5*x)))
            rows.append(row)
        self.rings(m,rows)
    def jar(self,x,y,z,h,w,m,a,n=28):
        profile=[(.28,0),(.32,.02),(.35,.07),(.59,.16),(.84,.3),(.98,.45),(1,.54),(.98,.61),(.91,.68),(.79,.74),(.63,.79),(.39,.84),(.29,.86),(.27,.89),(.27,.944),(.31,.951),(.335,.959),(.33,.989),(.315,1),(.247,1),(.226,.988),(.218,.93),(.225,.87),(.45,.794),(.78,.70),(.88,.52)]
        if n>=48:
            spread=.032*sin(13*y)
            profile=[(.47,0),(.54,.012),(.65,.052),(.75,.134),(.85,.252),(.945,.392),(.992,.496),(1,.565),(.983,.619),(.945,.677),(.875,.719),(.756,.767),(.634,.803),(.476,.831),(.307,.858),(.253,.879),(.25,.946),(.269,.966),(.281,.974),(.28,.99),(.246,1),(.191,1),(.18,.99),(.178,.947),(.184,.886),(.33,.833),(.683,.76),(.887,.639),(.916,.532)]
            profile=[(r+spread*sin(t*5.2),t) for r,t in profile]
        self.turn(m,x,y,z,[(w*r,h*t) for r,t in profile],n,.007)
        for side in (-1,1):
            path=[(x+cos(a)*w*r*side,y+sin(a)*w*r*side,z+h*t) for r,t in [(.216,.948),(.333,.951),(.46,.945),(.508,.935),(.542,.916),(.573,.868),(.61,.821),(.648,.786),(.641,.762),(.59,.747)]]
            self.tube(m,path,[w*r for r in (.127,.099,.085,.084,.085,.091,.102,.116,.13,.125)],12)


def paving(s):
    u,pick=s.u,s.pick
    colors=[(.073,.073,.068),(.103,.092,.084),(.123,.124,.12),(.086,.08,.078),(.145,.132,.105)]
    for i,c in enumerate(colors): s.mat('basalt'+str(i),c,'lava',2.45,.004,.52)
    s.box('dust',0,30,-.101,3.3,80,.145)
    seeds=[((i+u(.13,.87))*.64-1.6,(j+u(.11,.89))*.74) for j in range(-14,96) for i in range(5)]
    for x,y in seeds:
        poly=[(-1.61,y-1.5),(1.61,y-1.5),(1.61,y+1.5),(-1.61,y+1.5)]
        for a,b in seeds:
            dx,dy=a-x,b-y
            if (dx==dy==0) or dx*dx+dy*dy>3.1: continue
            def signed(p): return (p[0]-(a+x)*.5)*dx+(p[1]-(b+y)*.5)*dy
            clipped=[]
            for l,r in zip(poly,poly[1:]+poly[:1]):
                dl,dr=signed(l),signed(r)
                if dl<0: clipped.append(l)
                if (dl<0)!=(dr<0):
                    clipped.append(tuple(i+(j-i)*dl/(dl-dr) for i,j in zip(l,r)))
            poly=clipped
        points=[]
        for i,p in enumerate(poly):
            for other in (poly[i-1],poly[(i+1)%len(poly)]):
                frac=u(.051,.18)
                points.append(tuple(c+((v-c)*(1-frac)+(w-c)*frac)*u(.942,.99) for v,w,c in zip(p,other,(x,y))))
        z=u(.002,.021)
        def height(a,b): return z-.048*exp(-((abs(a+.043*sin(b*.56))-.702)/.128)**2)-.009*abs(a)
        s.prism('basalt'+str(s.r.randrange(5)),points,-.103,height,.012)
    for sign in (-1,1):
        s.box('mortar',sign*2.58,30,.138,1.51,80,.373)
        s.box('dust',sign*2.58,30,.323,1.505,80,.039)
        y=-10
        while y<70:
            d=u(.45,1.14)
            s.box(pick(['stone','mortar','basalt4']),sign*u(1.71,1.74),y+d/2,.154,.257,d-.008,u(.37,.415),.023,u(-.019,.019))
            y+=d
    for x in (-1.12,0,1.12):
        s.prism('basalt4',[(x+.34*cos(tau*i/16)*u(.94,1.06),11+.53*sin(tau*i/16)*u(.94,1.06)) for i in range(16)],-.07,.355,.045)
    for i in range(1200):
        x=pick([-1,1])*(1.59-u(0,1)**4*.74)
        r=u(.006,.036)
        s.ball(pick(['dust','stone','basalt1']),x,u(1,21),.012,r,r*.75,r*.54,6,.24)

def slope(s,side,x,y,z,width,length,rise,detail=True):
    # x is eave position. Roof rises away from the street.
    def h(a,b): return z+(a-x)*side*rise/width
    x2=x+side*width
    l,r=sorted([x,x2])
    s.prism('oak2',[(l,y),(r,y),(r,y+length),(l,y+length)],lambda a,b:h(a,b)-.091,h,.008)
    count=max(1,round(length/.32))
    depth=length/count
    rows=max(1,round(width/.495)) if detail else 1
    for i in range(count):
        v=y+i*depth
        for j in range(rows):
            a=x+side*(j*width/rows-.067)
            b=x+side*((j+1)*width/rows)
            lo,hi=sorted([a,b])
            m=s.pick(['pot0','pot1','pot2','pot3'])
            s.prism(m,[(lo,v),(hi,v),(hi,v+depth),(lo,v+depth)],h,lambda a,b:h(a,b)+.042,.006)
            if detail or j==0:
                s.tube(s.pick(['pot0','pot1','pot2']),[(a,v,h(a,v)+.055),(b,v,h(b,v)+.055)],[.077,.059],10)
        if i%2==0:
            s.box('oak0',x+side*.24,v,z-.133,.51,.117,.164,.012)

def notice(s,side,y,z,label,height):
    import bpy
    from mathutils import Matrix
    cu=bpy.data.curves.new('Brushwork','FONT')
    cu.body=label
    cu.size=height
    cu.space_character=1.09
    cu.align_x='CENTER'
    cu.materials.append(s.m['ink'])
    ob=bpy.data.objects.new('A_Dipinto',cu)
    s.col.objects.link(ob)
    ob.matrix_world=Matrix(((0,0,-side,side*3.294),(-side,0,0,y),(0,1,0,z),(0,0,0,1)))
    s.objects.append(ob)

def shop(s,side,y,end,height,door,width,wall,base,open_shop=False):
    length=end-y
    mid=y+length/2
    x=side*3.3
    u,pick=s.u,s.pick
    lint=u(2.5,2.77)
    band=u(1.25,1.61)
    def panel(a,b,z1,z2,m,extra=0):
        if b>a and z2>z1: s.box(m,x+side*(.21-extra),.5*(a+b),.5*(z1+z2),.42,b-a,z2-z1,.004)
    for a,b in [(y,door-width/2),(door+width/2,end)]:
        panel(a,b,.30,.57,'black')
        panel(a,b,.57,band,base)
        panel(a,b,band,height,wall)
        panel(a,b,band+.045,band+.071,base,.006)
        panel(a,b,band-.105,band-.082,'chalk',.006)
    panel(door-width/2,door+width/2,lint,height,wall)
    s.box('oak2',x,door,lint,.46,width+.54,.213,.015)
    s.box('stone',x,door,.377,.75,width+.36,.106,.017)
    jamb=pick(['stone','pot3','mortar'])
    for k in (-1,1):
        yy=door+k*(width/2+.102)
        n=22 if jamb=='pot3' else 6
        step=(lint-.47)/n
        for i in range(n):
            s.box(jamb if n<10 else pick(['pot0','pot3','pot1']),x+side*.11,yy,.37+(i+.5)*step,u(.388,.415),u(.207,.264),step-.005,.009)
        s.box('stone',x+side*.11,yy,lint-.163,.499,.32,.115,.008)
    if open_shop:
        s.box('void',x+side*2.15,door,1.45,.4,width+.4,2.4)
        for k in (-1,1): s.box('mortar',x+side,door+k*width/2,1.4,2,.21,2.5)
        s.box('oak2',x+side,door,2.5,2,width,.107)
        s.box('red',x-side*.23,door-.22,.766,.89,width-.31,.73,.021)
        s.box('stone',x-side*.23,door-.22,1.136,.94,width-.26,.096,.014)
        for i in range(3):
            yy=door-.21+(i-1)*.605
            s.turn('pot3',x-side*.31,yy,1.18,[(.22,0),(.227,.023),(.213,.055),(.184,.055),(.168,.026),(.167,.001)])
            s.turn('void',x-side*.31,yy,1.185,[(.169,0),(.169,.001)])
            s.jar(x+side*.34,yy,1.163,u(.34,.55),.123,pick(['pot1','pot2']),1.3)
        s.box('oak0',x+side*.4,door,1.12,.39,width,.101,.01)
    else:
        wood=pick(['oak0','oak1','oak2','oak3'])
        s.box('void',x+side*.27,door,1.45,.12,width+.1,2.26)
        count=round(width/u(.149,.224))
        for i in range(count):
            s.box(wood,x+side*u(.129,.143),door-width/2+(i+.5)*width/count,(lint+.33)/2,.095,width/count-.006,lint-.45,.005)
        for z in (.6,u(1.23,1.54),lint-.29):
            s.box(wood,x+side*.073,door,z,.074,width,.108,.007)
            for i in range(count):
                s.ball('iron',x+side*.031,door-width/2+(i+.5)*width/count,z,.014,.017,.017,8)
        for k in (-1,1):
            s.box(wood,x+side*.02,door+k*(width/2-.078),1.4,.069,.094,2.05,.006)
            s.tube('iron',[(x-side*.008,door+k*.126+.056*sin(tau*i/16),1.32+.061*cos(tau*i/16)) for i in range(17)],.009)
    reserved=side==-1 and y<8 and end>-.4
    eave,span,rise,base=(3.63,3.8,1.31,5.08) if reserved else (2.94,3.34,1.1,height)
    near,far=sorted([side*(3.624 if reserved else 3.317),side*(eave+span-.11)])
    s.prism(wall,[(near,y+.039),(far,y+.039),(far,end-.039),(near,end-.039)],lint+.03,
            lambda a,b:base+(abs(a)-eave)*rise/span-.068,.006)
    if reserved:
        panel(y,end,4.031,4.217,'black',.002)
        for i in range(10):
            s.box('void',x+.006,y+i*.84,4.12,.02,.14,.133)
    else:
        slope(s,side,side*2.94,y,height,3.34,length,1.1,y<19)
        if height>4.5:
            for i in (-1,1):
                yy=mid+i*length*.225
                s.box('void',x-side*.012,yy,height-1.18,.05,.89,1.16)
                s.box('stone',x-side*.063,yy,height-1.78,.31,1.09,.105,.009)
                s.box('oak0',x-side*.044,yy,height-.58,.16,1.08,.114,.007)
                for j in range(5):
                    s.box('oak2',x-side*.049,yy-.36+j*.18,height-1.19,.084,.085,1.11,.005)
    if door-width/2-y>1.3 and wall!='red':
        notice(s,side,(door-width/2+y)*.5,band+.32,pick(['VINA','PANIS','AVE','OVF','OLEA']),.384)


def fountain(s):
    x,y=2.34,6.8
    for i in (-1,1):
        s.box('basalt4',x+i*.496,y,.662,.154,1.56,.66,.032)
        s.box('basalt4',x,y+i*.699,.662,.86,.162,.66,.029)
    s.mat('pool',(.027,.064,.053),rough=.081)
    s.box('pool',x,y,.899,.866,1.267,.034)
    s.box('basalt2',x,y+.716,1.313,.683,.337,.84,.036)
    s.ball('stone',x,y+.513,1.387,.186,.09,.207,20,.022)
    for k in (-1,1):
        s.ball('basalt1',x+.066*k,y+.427,1.417,.035,.017,.024)
        s.tube('stone',[(x+k*.15,y+.466,1.41),(x+k*.08,y+.417,1.47),(x,y+.422,1.438)],.022)
    s.ball('stone',x,y+.413,1.388,.037,.048,.077)
    s.tube('iron',[(x,y+.44,1.313),(x,y+.32,1.313)],.029)
    s.box('stone',x,y+.715,1.776,.75,.41,.122,.021)

def mountain(s):
    s.mat('vineyard',(.048,.092,.03),'grass',195,2.1)
    r=Random(554)
    phases=[r.random()*tau for _ in range(24)]
    v=[]
    f=[]
    from mathutils import noise as terrain
    n=512
    for j in range(175):
        t=(j+.001)/174.001
        for i in range(n):
            a=tau*i/n
            d=4550*t*(1+.056*sin(3*a)+.06*sin(7*a))
            ridges=sum(sin((k*3+3)*a+phases[k]+sin(8*t+k)+t*5)/(k+1)**.91 for k in range(24))
            z=1150*(1-t**1.03)**2.5+64*ridges*sin(pi*t)**.72+6*sin(87*t+a*5)*sin(pi*t)
            px,py=d*cos(a),d*sin(a)
            ripple=terrain.fractal((px/380,py/380,3.713),.89,2.1,6)
            z+=min(1,t*21)*min(1,(1-t)*5)*(86*ripple+11*sin(23*a+7*t))
            v.append((-400+px,7000+py,z))
            if j:
                p=j*n+i
                q=j*n+(i+1)%n
                f.append((p-n,p,q,q-n))
    s.mesh('vineyard',v,f,smooth=True)

def build_street(scene,variant):
    assert variant in ('sunny','ashfall')
    s=Set(scene,'Street',7902)
    s.palette()
    paving(s)
    for side in (-1,1):
        y=-10
        lengths=[9.6,8.4,6.2,5.1] if side<0 else [9.6,5.97,3.43,6.22]
        while y<70:
            length=lengths.pop(0) if lengths else s.u(4.7,8)
            shopfront=side<0 and -.41<y<0
            door=4.97 if shopfront else y+length*s.u(.36,.67)
            if side==1 and -.41<y<0: door=4.08
            if side==1 and 5<y<6: door=8.21
            height=5.1 if shopfront else (5.62 if side==1 and 8<y<10 else s.u(3.55,5.78))
            shop(s,side,y,y+length,height,door,2.52 if shopfront else s.u(1.09,1.62),
                 'white' if shopfront or y<0 else s.pick(['white','gold','white']),
                 'red' if y<1 else s.pick(['red','black','gold']),shopfront)
            y+=length
    slope(s,1,1.35,9,3.17,2,6,.68)
    for y in [9.2,11.91,14.8]:
        s.box('oak0',1.72,y,1.87,.154,.159,3.1,.014)
        s.tube('oak1',[(1.72,y,2.44),(2.87,y,3.46)],.075,6,False)
    fountain(s)
    for x,y in [(-2.87,3.07),(-2.56,3.39),(-2.19,3.13),(-2.51,6.16),(2.95,5.18),(2.51,5.36),(2.96,9.3),(-2.72,10.72)]:
        s.jar(x,y,.345,s.u(.61,.96),s.u(.152,.195),s.pick(['pot0','pot2','pot4']),s.u(0,pi))
    dressing(s,variant=='sunny')
    mountain(s)
    return s.result('Street '+variant)




def leaves(s):
    for i,c in enumerate([(.054,.103,.015),(.121,.174,.022),(.208,.248,.041),(.025,.056,.009),(.094,.144,.012)]):
        s.mat('leaf'+str(i),c,rough=.585)
    s.mat('trunk',(.145,.083,.045),'bark',1.22,.007)

def spray(s,x,y,z,r,amount=50):
    from mathutils import Vector
    for _ in range(amount):
        p=Vector((x+s.u(-r,r),y+s.u(-r,r),z+s.u(-r*.76,r*.76)))
        a=s.u(0,tau)
        d=s.u(.096,.227)
        v=d*Vector((sin(a),cos(a),s.u(-.84,.77)))
        b=d*Vector((cos(a),-sin(a),s.u(-.5,.5)))
        mid=p+v*.54
        tip=p+v-Vector((0,0,.033))
        s.mesh('leaf'+str(s.r.randrange(5)),[p,mid+b*.35,mid+Vector((0,0,.027)),mid-b*.35,tip,mid+v*.26+b*.36,mid+v*.26-b*.36],[(0,1,2),(0,2,3),(1,5,2),(5,4,2),(2,4,6),(2,6,3)])

def fig(s,x,y,z,h,side):
    base=(x,y,z)
    a=(x+.1,y-.06,z+h*.28)
    b=(x-.19*side,y+.05,z+h*.49)
    s.tube('trunk',[base,a,b],[.159,.103,.092])
    for i in range(8):
        t=tau*i/8
        c=(b[0]+sin(t)*.67-side*.27,y+cos(t)*.81,z+h*s.u(.56,.74))
        s.tube('trunk',[b,c],[.06,.046])
        for j in range(4):
            d=(c[0]+s.u(-.56,.55),c[1]+s.u(-.56,.56),c[2]+s.u(.27,.82))
            e=(d[0]+s.u(-.4,.4),d[1]+s.u(-.43,.44),d[2]+s.u(.22,.6))
            s.tube('trunk',[c,d,e],[.038,.021,.005],7)
            spray(s,*d,.281,46)
            spray(s,*e,.363,86)

def basket(s,x,y,z,r):
    h=r*1.12
    s.turn('oak1',x,y,z,[(.71*r,0),(r,.91*h),(.98*r,h),(.92*r,h),(.68*r,.1*h)])
    for i in range(22):
        a=tau*i/22
        s.tube('straw',[(x+cos(a)*r*t,y+sin(a)*r*t,z+h*k) for k,t in [(0,.72),(.91,1),(1,.99)]],.006,5)
    for j in range(15):
        t=(j+.55)/15
        s.tube('straw',[(x+cos(a)*r*(.73+.29*t+.025*sin(11*a+j*pi)),y+sin(a)*r*(.73+.29*t+.025*sin(11*a+j*pi)),z+h*t) for a in [tau*i/66 for i in range(67)]],.007 if j<14 else .012,6)
    for i in range(35):
        a=s.u(0,tau)
        d=s.u(0,.82)
        s.ball(s.pick(['apple','fruit','fruit']),x+r*d*cos(a),y+r*d*sin(a),z+h*(1.17-.23*d+s.u(-.13,.052)),.038,.036,.034,8,.1)

def canvas(s,x1,x2,y,d,z,fall):
    for j in range(33):
        a=j/32
        if j<32:
            v=[]
            for k in range(2):
                t=a+k/32
                for i in range(21):
                    b=i/20
                    v.append((x1+b*(x2-x1),y+t*d,z-fall*b-.115*sin(pi*b)-.102*b*sin(t*pi)+.027*sin(t*34+2*b)))
            s.mesh('linen' if j%8 not in (0,1) else 'band',v,[(i,i+1,i+22,i+21) for i in range(20)],smooth=True)
            p,q=v[20],v[-1]
            s.mesh('linen' if j%8 not in (0,1) else 'band',[p,q,(q[0],q[1],q[2]-.145),(p[0],p[1],p[2]-.145)],[(0,1,2,3)])
    s.tube('oak1',[(x2,y-.12,z-fall-.078),(x2,y+d+.12,z-fall-.078)],.037)
    for yy in (y,y+d):
        s.tube('oak1',[(x1,yy,z-.059),(x2,yy,z-fall-.084)],.033)
        s.tube('straw',[(x1,yy,z+.59),(x2,yy,z-fall-.067)],.011)

def dressing(s,sunny):
    leaves(s)
    s.mat('straw',(.362,.19,.065),'wood',1,.001)
    s.mat('apple',(.327,.041,.013))
    s.mat('fruit',(.58,.305,.037))
    s.mat('linen',(.691,.519,.297),'lime',2,.001)
    s.mat('band',(.401,.085,.026),'lime',2,.001)
    fig(s,-2.61,12.12,.34,4.6,-1)
    fig(s,2.95,19.5,.34,4.44,1)
    for side,y,z,span in [(1,2.63,3.54,2.93),(-1,8.2,4.44,2.4),(1,9.3,3.86,5.08)]:
        path=[]
        for i in range(29):
            t=i/28
            p=(side*(3.04+.069*cos(t*18)),y+t*span,z+.12*sin(7*t))
            path.append(p)
            spray(s,*p,.24,27)
            if i%4==0:
                drop=s.u(.21,.98)
                path2=[p]
                for j in range(1,9):
                    q=(p[0]-side*.14*sin(j*.44),p[1]+.103*sin(j*.5),p[2]-drop*j/8)
                    path2.append(q)
                    spray(s,*q,.106,6)
                s.tube('trunk',path2,.009,5)
        s.tube('trunk',path,.024)
    for j in range(42):
        y=s.u(76,132)
        x=s.u(-16,16)
        h=s.u(2.8,8.6)
        cypress(s,x,y,h)
        s.box('mortar',x,y,.67,4,3,1.56)
    s.box('dust',0,113,-.165,140,88,.31)
    s.box('mortar',0,112,1.584,104,1,3.23)
    s.box('leaf0',0,1587,-2.16,5200,2900,4.27)
    for i in range(107):
        y=s.u(3.69,5.81)
        z=s.u(.48,1.036)
        w=s.u(.022,.086)
        s.mesh(s.pick(['chalk','stone','pot2','black']),[(-2.622,y+w*cos(a),z+w*sin(a)) for a in (0,1.73,3.53,4.78)],[(0,1,2,3)])
    s.box('black',-2.85,4.75,.41,.58,2.21,.179,.01)
    for x,y in [(2.18,13.47),(-2.64,8.52),(-2.31,8.34),(2.24,15.78)]:
        s.jar(x,y,.345,s.u(.5,.8),.182,'pot1',1.19)
    for i in range(42):
        y=s.u(1,20)
        sign=s.pick([-1,1])
        for j in range(12):
            x=s.u(1.47,1.6)*sign
            yy=y+s.u(-.14,.14)
            s.mesh('leaf0',[(x,yy,0),(x+.019,yy,0),(x+s.u(-.048,.05),yy+.059,s.u(.04,.152))],[(0,1,2)])
    # Recessed main roof behind the left wall plate, clear of the FX lean-to.
    slope(s,-1,-3.63,-.4,5.08,3.8,8.4,1.31)
    for side,y in ((1,4.08),(-1,4.97)):
        for i in range(84):
            yy=y+s.u(-2.41,2.4)
            x=side*s.u(1.86,3.26)
            r=s.u(.005,.023)
            s.ball(s.pick(['dust','stone','basalt3']),x,yy,.344,r,r*.79,r*.42,6,.22)
    for i in range(9):
        s.tube('straw',[(3.18+.049*cos(a),3.12+.128*sin(a),1.503+.207*cos(a)+i*.008) for a in [tau*j/30 for j in range(31)]],.007,6)
    s.tube('oak1',[(3.34,3.12,1.754),(3.139,3.12,1.754)],.022)
    if sunny:
        canvas(s,3.29,1.31,2.03,3.34,3.16,.52)
        canvas(s,-3.29,-1.13,15.1,3.88,3.48,.67)
        canvas(s,3.29,1.72,24.26,4.5,3.04,.5)
        for x,y,r in [(-2.22,5.42,.235),(-2.56,6.69,.258),(2.28,4.79,.221),(2.09,5.23,.177)]:
            basket(s,x,y,.345,r)
        basket(s,-2.95,3.96,1.186,.147)
        for i in range(3):
            s.turn('chalk',-2.91,5.56,1.187+.037*i,[(.072,0),(.137,.063),(.136,.071),(.118,.067),(.076,.023)])
        for k in range(3):
            s.box('oak0',-4.03,4.94,1.59+k*.37,.39,2.17,.052,.008)
            for i in range(6):
                s.jar(-3.98,4.14+i*.313,1.618+k*.37,s.u(.212,.314),.086,s.pick(['pot2','pot3','pot4']),1.56,16)
        # Hanging wool with uneven hem over the right rail.
        for j in range(21):
            v=[]
            for k in (j,j+1):
                for i in range(13):
                    v.append((1.276+.039*sin(k*1.41+i*.158),10.34+.064*k,3.2-i*.068-.051*sin(k*.48)))
            s.mesh('band' if j in (2,18) else 'linen',v,[(i,i+1,i+14,i+13) for i in range(12)],smooth=True)





def mound(s,x,y,z,w,d,h):
    rows=[]
    for i in range(19):
        t=1-i/18.05
        row=[]
        for j in range(55):
            a=tau*j/55
            r=t*(1+.07*sin(8*a)+.11*sin(3*a)+s.u(-.042,.042))
            row.append((x+w*r*cos(a)+.045*(1-t),y+d*r*sin(a),z+h*(1-t**1.25)**1.37+s.u(-.018,.011)*t))
        rows.append(row)
    s.rings('quicklime',rows,False)
    for i in range(226):
        a=s.u(0,tau)
        t=s.u(.13,1.31)
        k=s.u(.003,.026)
        s.ball('quicklime',x+w*t*cos(a),y+d*t*sin(a),z+h*max(0,1-t**1.25)**1.37,k,k*.87,k*.78,6,.22)

def plaster_work(s):
    s.box('mortar',.55,.725,.382,1.1,1.45,.764,.014)
    s.box('stone',.55,.725,.802,1.117,1.469,.096,.014)
    mound(s,.51,.92,.851,.416,.423,.297)
    mound(s,.594,1.455,.005,.435,.291,.294)
    s.turn('oak1',.305,.296,.85,[(.143,0),(.173,.238),(.161,.238),(.136,.07)])
    for z in (.89,1.046):
        s.turn('iron',.305,.296,z,[(.154+(z-.89)*.12,0),(.155+(z-.89)*.12,.019)])
    s.turn('quicklime',.305,.296,.986,[(.151,0),(.151,.003)])
    s.box('oak3',.957,1.103,.873,.146,.315,.038,.007,-.19)
    for i in (-1,1): s.box('oak1',.957+.015*i,1.103+.078*i,.922,.031,.034,.075,.005)
    s.box('oak1',.957,1.103,.966,.047,.205,.036,.007,-.19)
    for x,y,m in [(.797,.462,'ink'),(.865,.735,'gold')]:
        s.turn('pot2',x,y,.85,[(.051,0),(.091,.087),(.087,.132),(.094,.14),(.078,.145),(.069,.096)])
        s.turn(m,x,y,.964,[(.078,0),(.078,.003)])
        s.tube('oak1',[(x,y,.95),(x-.114,y+.063,1.238)],.008)

def survey(s):
    for i in range(10):
        s.tube('ink' if i%2 else 'quicklime',[(.693,4.92,.17*i),(.693,4.92,.17*(i+1))],.018,16)
    s.box('cut',.974,5.151,.438,1.94,.377,.876,.017)
    for i in range(3500):
        x=s.u(.014,1.94)
        z=s.u(.012,.894)
        r=s.u(.006,.026)
        s.ball(s.pick(['cut','chalk','stone','cut']),x,4.961+s.u(-.014,.016),z,r,r*.75,r*.79,6,.33)
    for i in range(2900):
        x=s.u(.023,1.94)
        y=s.u(1.47,5.05)
        if x>.56 and y<4.64 and s.r.random()<.78: continue
        r=s.u(.003,.023)
        s.ball(s.pick(['cut','chalk','dust','stone']),x,y,r*.33,r,r*.91,r*.71,6,.3)

def night_props(s):
    s.box('oak1',3.65,2.44,.423,.496,.328,.052,.016)
    for i in (-1,1):
        for j in (-1,1):
            s.tube('oak0',[(3.65+i*.211,2.44+j*.151,0),(3.65+i*.165,2.44+j*.107,.42)],[.024,.033],8)
    s.turn('pot1',3.612,2.45,.449,[(.05,0),(.081,.036),(.078,.056),(.059,.069),(.039,.071),(.024,.081),(.017,.077),(.016,.052)])
    s.tube('pot1',[(3.65,2.45,.486),(3.688,2.45,.509),(3.7,2.45,.53)],[.036,.029,.021],14)
    s.tube('void',[(3.699,2.45,.524),(3.7,2.45,.551)],.006)
    s.tube('pot2',[(3.555+.036*cos(a),2.45,.509+.033*sin(a)) for a in [tau*i/20 for i in range(21)]],.008)
    for r in (.028,.043,.058):
        s.tube('pot2',[(3.612+r*cos(a),2.45+r*sin(a),.521-r*.062) for a in [tau*i/32 for i in range(33)]],.0025)
    s.jar(3.24,2.18,0,.313,.098,'pot2',.62)
    s.turn('stone',3.45,2.29,0,[(.038,0),(.046,.089),(.04,.089),(.03,.018)])
    for i in range(3):
        s.tube('oak3',[(3.009,2.06+i*.125,.079),(3.55,2.08+i*.125,.091)],.075,14)

def build_room(scene,state):
    assert state in ('morning','buried','night','excavated')
    s=Set(scene,'Room',7916)
    s.palette()
    old=state=='excavated'
    night=state=='night'
    s.mat('quicklime',(.825,.799,.71),'lime',.66,.0021)
    s.mat('PW1',(.731,.635,.502),'lime',1.64,.0027)
    s.mat('washed',(.63,.553,.455),'decay',2.41,.0061)
    s.mat('cut',(.492,.414,.309),'grit',.73,.014)
    west='survey' if old else 'restoration'
    s.mat(west,(.678,.623,.53),'lime',2.04,.0028)
    s.mat('earth',(.209,.157,.109) if old else (.296,.198,.132),'soil',1.69,.0031)
    s.box('earth',2.56,2.625,-.081,5.15,5.29,.162)
    s.box(west,-.225,2.625,1.6,.45,5.25,3.2)
    s.box('washed',2.56,-.225,1.6,6.02,.45,3.2)
    for a,b in [(-.45,.25),(1.35,5.57)]:
        s.box('washed',(a+b)/2,5.475,1.6,b-a,.45,3.2,.005)
    s.box('washed',.8,5.475,2.7,1.10,.45,1,.005)
    s.box('stone',.8,5.463,.041,1.126,.578,.093,.011)
    s.box('oak0',.8,5.31,2.242,1.45,.28,.145,.013)
    for a,b in [(0,3.1),(3.9,5.25)]:
        s.box('washed',5.345,(a+b)/2,1.6,.45,b-a,3.2)
    s.box('washed',5.345,3.5,.85,.45,.8,1.7)
    s.box('washed',5.345,3.5,2.859,.45,.8,.682)
    s.box('stone',5.321,3.5,1.68,.555,.94,.068,.011)
    s.box('washed',3.71,1.75,1.6,2.82,.3,3.2,.006)
    for y,d,z,h in [(2.9,2.6,.325,.65),(1.75,.3,1.925,2.55),(5.125,.25,1.6,3.2),(4.6,.8,2.7,1)]:
        s.box('PW1',2.15,y,z,.30,d,h,.004,name='PW1_STATIC')
    if not night and not old:
        s.box('PW1',2.15,3.05,1.925,.30,2.30,2.55,.003,name='PW1_INTACT')
    if not old: s.box('oak0',2.15,4.6,2.21,.36,1.08,.157,.008)
    s.box('stone',.647,8.81,-.085,10,6.31,.154)
    s.box('washed' if old else 'red',.5,9.25,.618,9,.31,1.3)
    s.box('washed' if old else 'white',.5,9.25,2.18,9,.31,1.86)
    for x in (-.64,1.75,4.14):
        s.turn('chalk',x,7.36,0,[(.224,0),(.224,.17),(.165,.23),(.141,2.41),(.2,2.49),(.233,2.6)])
    for i,c in enumerate([(.411,.179,.088),(.515,.267,.148),(.341,.121,.055),(.467,.208,.114),(.378,.138,.074),(.547,.287,.167),(.433,.153,.062),(.418,.189,.109)]):
        m='jar'+str(i)+('old' if old else '')
        s.mat(m,c,'lime',.623,.00068,.81 if old else .655)
        y=1.8+i*2.95/7
        s.jar(.27,y,.0001,s.u(.707,.814),s.u(.18,.197),m,s.u(.94,2.52),64)
        for k in (-1,1):
            s.ball('mortar',.27+s.u(-.071,.071),y+k*.097,.019,.063,.048,.038,10,.23)
    for _ in range(530):
        x=s.u(.019,1.973)
        y=s.u(1.47,5.219)
        r=s.u(.001,.0065)
        s.ball(s.pick(['mortar','stone','earth','earth']),x,y,.001,r,r*.76,r*.45,6,.23)
    for i in range(17 if old else 6):
        y=s.u(.3,5.19)
        z=s.u(.86,2.5)
        path=[]
        for j in range(s.r.randrange(7,38)):
            path.append((.001,y,z))
            y+=s.u(-.034,.029)
            z-=s.u(.009,.051)
        s.tube('mortar',path,s.u(.0009,.0026),4)
    foundation(s,old)
    if old:
        survey(s)
    else:
        plaster_work(s)
        if night: night_props(s)
        s.collection('Ceiling')
        for i in range(10):
            s.box('oak2',2.56,.071+i*.565,3.137,5.32,.16,.181,.009)
        for i in range(24):
            s.box('oak1',.103+i*.215,2.625,3.251,.214,5.47,.062,.003)
    return s.result('Room A '+state+'. Night reserves PW1_BREAK for FX. A_Ceiling may be hidden.')





def foundation(s,old):
    # Irregular fieldstone behind the peeling coat.
    r=Random(87)
    for k,c in enumerate([(.234,.206,.164),(.263,.228,.193),(.252,.217,.199),(.25,.191,.144)]):
        s.mat('tufa'+str(k),c,'grit',.59,.005)
    for j in range(4 if old else 2):
        y=.02
        while y<5.24:
            d=r.uniform(.114,.34)
            z=.051+j*.119+r.uniform(-.017,.017)
            if z<(.59 if old else .29)+sin(y*4)*.078+sin(y*10)*.042:
                pts=[]
                for i in range(11):
                    a=tau*i/11
                    pts.append((y+.5*d+d*.486*cos(a)*r.uniform(.82,1.1),z+.066*sin(a)*r.uniform(.783,1.21)))
                rows=[[(x+r.uniform(-.005,.005),y+.5*d+(yy-y-.5*d)*scale,z+(zz-z)*scale) for yy,zz in pts] for x,scale in ((-.018,1.22),(.002,1.04),(.011,.82),(.014,.54),(.019,.22))]
                s.rings('tufa'+str(r.randrange(4)),rows,True,True)
            y+=d


def umbrella(s,x,y,h):
    from mathutils import Vector
    r=s.r
    trunk=[(x+.23,y,0),(x-.24,y+.19,h*.21),(x+.014,y-.23,h*.417),(x-.74,y+.05,h*.594),(x-.65,y+.09,h*.678)]
    s.tube('trunk',trunk,[.66,.47,.35,.29,.26],16)
    for k,c in enumerate([(.054,.082,.022),(.116,.155,.037),(.065,.111,.017),(.182,.203,.048),(.024,.055,.013)]):
        s.mat('needle'+str(k),c,'grass',1.8,.005)
    tufts=needle_clusters(s)
    foliage=Random(87)
    for x1,y1,h1 in [(-6.1,22.9,8.12),(2.93,31.54,8.78),(-14.76,31.65,7.53),(8.44,49.94,9.32),(-5.4,61,9.55),(21,52,10.6)]:
        s.tube('trunk',[(x1,y1,0),(x1-.086,y1+.104,h1*.44),(x1,y1,h1-.82)],[.255,.18,.114],8)
        for j in range(23):
            v=Vector((x1+foliage.uniform(-.88,.88),y1+foliage.uniform(-.75,.75),h1+foliage.uniform(-1.8,.56)))
            s.tube('trunk',[(x1,y1,h1*.62),v],[.065,.017],6)
            instance(s,foliage.choice(tufts),v,foliage.uniform(.63,1.12),foliage.random()*tau)
    for i,pt in enumerate(trunk[2:]):
        rad=[.352,.301,.274][i]
        s.ball('trunk',*pt,rad,rad,rad*1.25,14,.054)
    for i in range(13):
        a=tau*i/13+.16
        reach=r.uniform(2.84,4.52) if i<10 else r.uniform(.26,2.44)
        base=Vector(trunk[3 if i%4==0 else 4])
        vec=Vector((cos(a),sin(a),0))
        side=Vector((-sin(a),cos(a),0))
        top=Vector((x-.37,y,h-.051*reach**2))+vec*reach
        kink=base.lerp(top,.28)+vec*.35+side*r.uniform(-.61,.64)
        fork=base.lerp(top,.56)+vec*.66+side*r.uniform(-.451,.451)
        s.tube('trunk',[base,base.lerp(kink,.42)+side*.146,kink,kink.lerp(fork,.42)-side*.083,fork],[.184,.153,.127,.106,.088],10)
        s.ball('trunk',*fork,.119,.119,.169,10,.087)
        for j in range(5):
            p=top+vec*r.uniform(-1.26,.9)+side*r.uniform(-1.58,1.58)
            p.z+=r.uniform(-.76,.239)
            joint=fork.lerp(p,.47)+side*r.uniform(-.27,.28)
            s.tube('trunk',[fork,joint,p],[.078,.048,.011],8)
            for k in range(7):
                center=p+Vector((r.uniform(-.89,.89),r.uniform(-.86,.86),r.uniform(-.45,.38)))
                s.tube('trunk',[joint,center],[.024,.006],5)
                radius=r.uniform(.48,.97)
                instance(s,r.choice(tufts),center,radius,r.random()*tau)
                for _ in range(4):
                    b=r.random()*tau
                    d=radius*r.uniform(.39,1)
                    t=center+Vector((d*cos(b),d*sin(b),radius*r.uniform(-.32,.56)))
                    rad=r.uniform(.06,.172)
                    s.ball('needle'+str(r.choice([0,2,2,1,4]) if t.z<center.z else r.choice([0,1,2,3])),*t,rad,rad*.96,rad*.8,6,.37)


def gable(s,x,y,w,d,h,lift,ang=0,detail=False):
    m=s.pick(['pot0','pot1','pot3','pot2','pot3'])
    a,b=w/2+.24,d/2+.24
    pts=[(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0),(0,-b,lift),(0,b,lift)]
    s.mesh(m,[(x+i*cos(ang)-j*sin(ang),y+j*cos(ang)+i*sin(ang),h+k) for i,j,k in pts],[(0,1,4),(2,3,5),(0,4,5,3),(4,1,2,5),(3,2,1,0)])
    if detail:
        roof_detail(s,x,y,w,d,h,lift)
        for sign in (-1,1):
            slope(s,sign,x-sign*a,y-b,h+.029,a,2*b,lift,y<27)
        s.tube('pot2',[(x,y-b,h+lift+.073),(x,y+b,h+lift+.073)],.135,10)
    s.box(s.pick(['white','stone','gold','washed']),x,y,h/2,w,d,h,.013 if detail else 0,ang)
    if detail:
        for i in range(max(1,int(w/2))):
            xx=x-w/2+1.05+2*i
            s.box('void',xx,y-d/2-.022,h-1.42,.85,.047,1.07)
            s.box('stone',xx,y-d/2-.051,h-1.978,1.07,.263,.093,.017)
            for j in range(4): s.box('oak0',xx-.36+j*.24,y-d/2-.06,h-1.42,.057,.085,1.07)
        s.box('red',x,y-d/2-.03,1.03,w,.076,2.03)
        s.box('chalk',x,y-d/2-.068,h-.36,w,.11,.21)

def temple(s,x,y):
    for i in range(7):
        s.box('stone',x,y,i*.31+.158,16-i*.43,25-i*.43,.325,.035)
    s.box('chalk',x,y+3.46,6.1,8.69,13,8.13)
    for k in (-1,1):
        for j in range(9):
            xx=x+5.73*k
            yy=y-9.78+2.435*j
            s.turn('chalk',xx,yy,2.17,[(.674,0),(.68,.306),(.497,.49),(.432,7.23),(.647,7.66),(.706,7.898)],14)
        for j in range(1,5):
            s.turn('chalk',x-5.73+j*2.292,y+k*9.78,2.17,[(.674,0),(.68,.306),(.497,.49),(.432,7.23),(.647,7.66),(.706,7.898)],18)
    s.box('chalk',x,y,10.72,13.2,21.29,1.38,.064)
    s.box('ink',x,y,11.06,13.33,21.43,.186)
    s.box('chalk',x,y,11.481,14.01,21.92,.337,.043)
    s.mesh('stone',[(x-7,y-10.95,11.6),(x+7,y-10.95,11.6),(x,y-10.95,14.58)],[(0,1,2)])
    for k in (-1,1):
        slope(s,k,x-k*7.37,y-11.19,11.59,7.37,22.38,3.11,False)
        s.tube('chalk',[(x-k*7.39,y-11.19,11.57),(x,y-11.19,14.67)],.238,8)
        for i in range(22):
            s.turn('stone',x+k*17,y-39+2.52*i,.02,[(.45,0),(.38,.47),(.29,5.068),(.461,5.39)],9)
        s.box('chalk',x+k*17,y-12,5.78,1.22,55,.82)
        s.box('pot1',x+k*18,y-12,6.32,4.7,55,.3)

def countryside(s):
    s.box('dust',0,287,-.127,1190,599,.246)
    s.box('leaf1',0,2410,-2.62,9900,4870,5)
    for i,c in enumerate([(.188,.188,.053),(.21,.138,.047),(.115,.156,.036),(.295,.231,.086),(.063,.107,.027)]):
        s.mat('field'+str(i),c,'grass',105,.072)
    for j in range(23):
        y=600+118*j
        for i in range(-19,20):
            x=i*149+j*21
            m='field'+str(s.r.randrange(5))
            s.prism(m,[(x,y),(x+147,y),(x+168,y+116),(x+21,y+116)],-.25,s.u(.09,1.65))
            if j<8:
                for k in range(7):
                    s.ball('leaf3',x+k*19,y,4,s.u(1.7,4.9),3.3,s.u(4.5,10),6,.22)
                if i%3==0:
                    for k in range(13):
                        s.box('leaf0',x+15+10*k,y+51,1.63,3.3,96,2.14,0,-.17)
    s.box('stone',0,587,4,1220,4,8)
    for i in range(-16,17):
        s.box('stone',i*36,587,5.32,8.3,8.3,10.64)
        s.box('mortar',i*36,587,10.73,9.12,9.12,.54)
        for k in range(14): s.box('stone',i*36+k*2.57,587,8.49,1.223,3,.99)

def build_vista(scene):
    s=Set(scene,'Vista',7911)
    s.palette()
    leaves(s)
    s.mat('washed',(.482,.36,.226),'decay',3,.006)
    mountain(s)
    countryside(s)
    for j in range(32):
        y=24+j*17.64
        for i in range(-min(29,j+3),min(29,j+3)+1):
            x=i*15.3+sin(j*3.47)*2.6
            if -52<x< -3 and 29<y<106: continue
            if j==0 and i in (-1,0): continue
            if s.r.random()<.132:
                for k in range(5):
                    if y<190: cypress(s,x+s.u(-4,4),y+s.u(-4,4),s.u(8,14))
                    else: s.ball('leaf3',x+s.u(-4,4),y+s.u(-4,4),5,s.u(1,2),1.54,s.u(4,8),8,.183)
                continue
            w=s.u(8,13.72)
            d=s.u(9.16,15.2)
            h=s.u(3.98,9.27)
            near=y<60
            angle=0 if near else s.pick([0,0,.08,-.09,pi/2])
            if j==0 and i==1: d=7.6
            gable(s,x,y,w,d,h,s.u(1.29,2.59),angle,near)
            if j<9:
                for k in range(3):
                    if k==0 or j>2: cypress(s,x+w/2+.91,y+s.u(-6,6),s.u(6.7,12.58))
    temple(s,-26,79)
    gable(s,-13.6,15,12,16,8.45,2.91,detail=True)
    gable(s,13,12,9,15,8.11,2.53,detail=True)
    gable(s,-2,25,7,10,5.65,1.83,detail=True)
    for i in range(9): cypress(s,-9+i*.85,34+sin(i)*2,8+sin(i*4.4)*2.6)
    for x in (-5.85,3.8):
        s.box('white',x,10.94,4.1,3.47,11.38,8.2)
        slope(s,1 if x<0 else -1,x+(-2 if x<0 else 2),5.14,8.21,4,11.64,1.15)
    s.box('stone',0,2.06,5.09,16,6.04,10.18)
    s.box('red',0,4.89,10.39,16,.397,.72,.027)
    for j in range(17):
        s.box('stone',j-8,4.89,10.814,.993,.521,.187,.017)
    for x in (-5.25,-4.62):
        s.jar(x,4.14,10.18,1.05,.26,'pot0',1.33)
    umbrella(s,7.1,10.43,19.66)
    return s.result('Vesuvius at (-400,7000,1150). Atmospheric perspective left to the director.')



def instance(s,mesh,pos,k,a):
    import bpy
    ob=bpy.data.objects.new(mesh.name,mesh)
    ob.location=pos
    ob.scale=(k,k,k)
    ob.rotation_euler[2]=a
    s.col.objects.link(ob)
    s.objects.append(ob)

def needle_clusters(s):
    import bpy
    from mathutils import Vector
    r=Random(586)
    meshes=[]
    for i in range(7):
        v=[]
        f=[]
        mats=[]
        for j in range(65):
            a=r.random()*tau
            d=sqrt(r.random())*.97
            x,y=d*cos(a),d*sin(a)
            z=r.uniform(-.48,.61)*sqrt(1-d*d)
            center=Vector((x,y,z))
            axis=Vector((x,y,.78+z)).normalized()
            for k in range(32):
                b=r.random()*tau
                vec=Vector((cos(b),sin(b),r.uniform(-.456,1)))
                delta=Vector((-sin(b),cos(b),r.uniform(-.46,.46)))*r.uniform(.015,.048)
                p=center+axis*r.uniform(-.147,.14)
                tip=p+axis*.154+vec*r.uniform(.09,.247)
                j0=len(v)
                v.extend((p-delta,p+delta,tip))
                f.append((j0,j0+1,j0+2))
                mats.append(r.choice([0,2,4,0,1] if z<.1 else [0,1,1,2,3]))
        mesh=bpy.data.meshes.new('A_PineaSpray')
        mesh.from_pydata(v,[],f)
        for k in range(5): mesh.materials.append(s.m['needle'+str(k)])
        mesh.polygons.foreach_set('material_index',mats)
        mesh.update()
        meshes.append(mesh)
    return meshes


def cypress_meshes(s):
    import bpy
    r=Random(605)
    meshes=[]
    for i in range(5):
        me=bpy.data.meshes.new('A_Cupressus')
        verts=[]
        faces=[]
        colors=[]
        for j in range(460):
            z=r.uniform(.09,.997)
            a=r.random()*tau
            w=(sin(pi*z)**.61)*(1.26-.6*z)
            d=r.uniform(.62,1.04)*w
            x,y=d*cos(a)+.11*sin(z*7+i),d*sin(a)
            idx=len(verts)
            verts.extend([(x*.26,y*.26,z-.068),(x+.166*sin(a),y-.166*cos(a),z-.035),
                          (x-.166*sin(a),y+.166*cos(a),z-.035),(x*1.07,y*1.07,z+.036)])
            faces.extend([(idx,idx+1,idx+3),(idx+1,idx+2,idx+3),(idx,idx+3,idx+2)])
            colors.extend([r.choice([0,3,3,4])]*3)
        me.from_pydata(verts,[],faces)
        for k in range(5): me.materials.append(s.m['leaf'+str(k)])
        me.polygons.foreach_set('material_index',colors)
        me.update()
        meshes.append(me)
    return meshes

def cypress(s,x,y,h):
    if not hasattr(s,'cypresses'): s.cypresses=cypress_meshes(s)
    r=Random(int(100*x+19*y))
    instance(s,r.choice(s.cypresses),(x,y,.39),1,r.uniform(0,tau))
    w=h*r.uniform(.062,.132)
    s.objects[-1].scale=(w,w,h)

def roof_detail(s,x,y,w,d,h,lift):
    for k in (-1,1):
        a,b=w/2+.24,d/2+.24
        s.tube('pot2',[(x,y-b-.046,h+lift+.06),(x+k*a,y-b-.046,h+.06)],.089,8)
        s.tube('oak1',[(x,y-b+.043,h+lift-.137),(x+k*a,y-b+.043,h-.137)],.093,6)
        for j in range(int(w/1.26)):
            xx=x+k*(j+.55)*.63
            z=h+lift*(1-abs(xx-x)/a)
            s.box('oak2',xx,y-b-.057,z-.134,.136,.317,.143,.007)
        s.box('stone',x,y-b+.17,h-.19,w+.33,.24,.167,.012)
    for j in range(int(w/2)):
        xx=x-w/2+1.05+2*j
        s.box('oak1',xx,y-d/2-.06,h-.816,1.123,.205,.157,.006)
        s.box('oak0',xx+.639,y-d/2-.16,h-1.42,.451,.08,1.09,.009,-.323)







