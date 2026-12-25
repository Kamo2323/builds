"""Pompeii effects. Offline Bullet transforms are replayed as ordinary animation."""
import os, json, math, random
import bpy, bmesh, numpy as np
from mathutils import Vector, Euler
from blender.common import ROOF_CRACK,ROOF_FAIL,WALL_FAIL,FPS,SUMMIT

HERE=os.path.dirname(os.path.abspath(__file__))
def group(s,name,events=(),notes=''):
    c=bpy.data.collections.new('B_'+name)
    s.collection.children.link(c)
    return dict(objects=[],collections=[c],lights=[],events=list(events),notes=notes)

def merge(d,other):
    for k in ('objects','collections','lights','events'): d[k].extend(other[k])
    d['events'].sort()
    return d

def obj(d,name,data,p=(0,0,0)):
    o=bpy.data.objects.new('B_'+name,data)
    d['collections'][0].objects.link(o)
    d['objects'].append(o)
    o.location=p
    return o

def geo(name,v,f,m,bevel=0):
    mesh=bpy.data.meshes.new('B_'+name)
    mesh.from_pydata(v,[],f)
    if bevel:
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=2,profile=.5,affect='EDGES',clamp_overlap=True)
        bm.to_mesh(mesh)
        bm.free()
    mesh.materials.append(m)
    mesh.update()
    return mesh

def sweep(name,sections,m,b=.002):
    n=len(sections[0])
    faces=[list(reversed(range(n))),list(range(n*(len(sections)-1),len(sections)*n))]
    for j in range(len(sections)-1):
        for i in range(n):
            a,c=j*n+i,j*n+(i+1)%n
            faces.append((a,c,c+n,a+n))
    return geo(name,sum(sections,[]),faces,m,b)

def box(name,sz,m,b=.002):
    x,y,z=[i/2 for i in sz]
    return sweep(name,[[(a,-y,-z),(a,y,-z),(a,y,z),(a,-y,z)] for a in (-x,x)],m,b)

def key(o,path,f,value):
    setattr(o,path,value)
    o.keyframe_insert(path,frame=f)

def scale(o,f,v):
    key(o,'scale',f,(v,)*3 if isinstance(v,(int,float)) else v)

def node(tree,kind,**args):
    n=tree.nodes.new('ShaderNode'+kind)
    for k,v in args.items():
        if isinstance(v,bpy.types.NodeSocket): tree.links.new(v,n.inputs[k])
        else: n.inputs[k].default_value=v
    return n

def mathnode(t,op,a,b):
    n=node(t,'Math')
    n.operation=op
    for i,v in enumerate((a,b)):
        if isinstance(v,bpy.types.NodeSocket): t.links.new(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    return n.outputs[0]

def surface(name,col,grain=(1,1,1)):
    m=bpy.data.materials.new('B_'+name)
    m.use_nodes=True
    t=m.node_tree
    bs=t.nodes.get('Principled BSDF')
    co=node(t,'TexCoord').outputs['Generated']
    vec=node(t,'VectorMath',Vector=co)
    vec.operation='MULTIPLY'
    vec.inputs[1].default_value=grain
    large=node(t,'TexNoise',Vector=vec.outputs[0],Scale=5.,Detail=6.,Roughness=.7,Distortion=.35)
    small=node(t,'TexNoise',Vector=vec.outputs[0],Scale=53.,Detail=3.,Roughness=.72)
    mix=mathnode(t,'ADD',mathnode(t,'MULTIPLY',large.outputs[0],.73),mathnode(t,'MULTIPLY',node(t,'ObjectInfo').outputs['Random'],.27))
    ramp=node(t,'ValToRGB',Fac=mix)
    for el,a,f in zip(ramp.color_ramp.elements,(.25,.78),(.34,1.56)):
        el.position=a
        el.color=tuple(i*f for i in col)+(1,)
    t.links.new(ramp.outputs[0],bs.inputs['Base Color'])
    t.links.new(mathnode(t,'ADD',small.outputs[0],.27),bs.inputs['Roughness'])
    t.links.new(node(t,'Bump',Height=small.outputs[0],Distance=.003,Strength=.48).outputs[0],bs.inputs['Normal'])
    return m

def stones(m,r,count=6,cluster=False):
    meshes=[]
    for i in range(count):
        bm=bmesh.new()
        for j in range(10 if cluster else 1):
            vs=bmesh.ops.create_icosphere(bm,subdivisions=1 if cluster or i%3 else 2,radius=r.uniform(.26,.55) if cluster else 1)['verts']
            p=Vector([r.uniform(-.72,.72) for _ in range(3)]) if cluster else Vector()
            for v in vs:
                v.co*=r.uniform(.7,1.16)
                v.co.z*=.81
                v.co+=p
        me=bpy.data.meshes.new('B_lapilli')
        bm.to_mesh(me);bm.free()
        me.materials.append(m)
        meshes.append(me)
    return meshes

def roof_mesh(k,size,m,r):
    x,y,z=[i*.5 for i in size]
    if k=='imbrex':
        arc=[(math.cos(i*math.pi/10)*a,math.sin(i*math.pi/10)*a-.033) for a,seq in ((.064,range(11)),(.046,range(10,-1,-1))) for i in seq]
        return sweep(k,[[(a,b*f,c*f) for b,c in arc] for a,f in ((-x,.95),(x,1.03))],m)
    if k in ('tegula','shard'):
        profile=[(-y,-z),(y,-z),(y,.044),(y-.018,.044),(y-.026,.006),(-y+.026,.006),(-y+.018,.044),(-y,.044)]
        return sweep(k,[[(a+(r.uniform(-.028,.028) if k=='shard' else 0),b,c) for b,c in profile] for a in (-x,x)],m)
    axis={'girder':1,'post':2,'rafter':0}[k]
    x,y,z=[size[(i+axis)%3]*.5 for i in range(3)]
    def point(a,b,c):
        p=(a,b,c)
        return p[-axis:]+p[:-axis]
    profile=[(-y,-z),(.88*y,-z),(y,-.85*z),(y,.9*z),(.78*y,z),(-.86*y,z),(-y,.69*z)]
    return sweep(k,[[point(a+r.uniform(-.07,.06),b,c) for b,c in profile] for a in (-x,x)],m,.006)

def replay(d,kind,offset,r,mats):
    with np.load(os.path.join(HERE,'cache',kind+'.npz')) as file:
        records=json.loads(str(file['spec']))
        start=int(file['start'])
        data=file['data']
    clusters=stones(mats['load'],r,12,True)
    cache={}
    for i,(k,p,sz,t,poly) in enumerate(records):
        if k=='load' and offset>2000: continue
        if k=='load':
            mesh=r.choice(clusters)
        elif poly:
            edge=[]
            for (y,z),(yy,zz) in zip(poly,poly[1:]+poly[:1]):
                n=max(1,round(math.hypot(y-yy,z-zz)/.042))
                for j in range(n):
                    Y=y+(yy-y)*j/n
                    Z=z+(zz-z)*j/n
                    a,b=Y+p[1],Z+p[2]
                    if 1.902<a<4.198 and .652<b<3.198:
                        Y+=.011*math.sin(48*b+19*a)+.006*math.cos(70*b)
                        Z+=.012*math.sin(41*a-23*b)+.005*math.sin(75*a)
                    edge.append((Y,Z))
            mesh=sweep(k,[[(a,b,c) for b,c in edge] for a in (-.15,.15)],mats[k],.0012)
        else:
            token=(k,tuple(sz),r.randrange(7))
            if token not in cache: cache[token]=roof_mesh(k,sz,mats[k],r)
            mesh=cache[token]
        o=obj(d,k,mesh)
        if k=='load': o.scale=(.091,.089,.108)
        o.rotation_mode='QUATERNION'
        track=data[:,i]
        if offset>2000:
            o.location=track[0,:3]
            o.rotation_quaternion=track[0,3:]
            continue
        track[1:,3:]*=np.cumprod(np.where((track[1:,3:]*track[:-1,3:]).sum(axis=1)<0,-1.,1.))[:,None]
        first=(ROOF_CRACK if k=='girder' else t)-start-1
        moving=np.where(np.max(abs(np.diff(track,axis=0)),axis=1)>.0005)[0]
        last=min(len(track)-1,int(moving[-1])+2) if len(moving) else first
        for j in sorted(set([first,first+1,last]+list(range(first+2,last,2)))):
            key(o,'location',start+j+offset,track[j,:3])
            key(o,'rotation_quaternion',start+j+offset,track[j,3:])

def build_roof_collapse(scene,t0_frame=1):
    a=t0_frame-1
    d=group(scene,'roof',[(a+f,n,v) for f,n,v in [(ROOF_CRACK,'timber_creak',.65),(29,'pumice_spill',.37),(ROOF_FAIL,'timber_snap',1.),(55,'rafter_split',.85),(66,'beam_impact',1.),(70,'tile_shatter',.95),(76,'tile_shatter',.72),(82,'debris_roll',.55)]])
    r=random.Random(310)
    clay=surface('clay',(.39,.118,.053))
    pumice=surface('white',(.62,.54,.43))
    wood=(.14,.067,.027)
    mats=dict(tegula=clay,shard=clay,imbrex=clay,load=pumice,post=surface('post',wood,(5,5,.9)),rafter=surface('oak',wood,(.85,5,5)),girder=surface('lintel',wood,(6,1,6)))
    for y in (1.6,4.6,7.6):
        obj(d,'stump',box('stump',(.20,.20,.46),mats['post'],.007),(-1.75,y,.58))
    replay(d,'roof',a,r,mats)
    if a>2000: return d
    splinters(d,mats['rafter'],r,a)
    spray(d,pumice,clay,a,r)
    merge(d,add_dust(scene,((-1.65,.8,.58),(-.25,7.3,1.05)),a+64,a+143,.34))
    return d

def smoke(name,color,density,steps,detail=5.,turbulence=4.,bias=.32):
    m=bpy.data.materials.new('B_'+name)
    m.use_nodes=True
    t=m.node_tree
    t.nodes.clear()
    out=node(t,'OutputMaterial')
    v=node(t,'TexCoord').outputs['Generated']
    dist=node(t,'VectorMath')
    dist.operation='DISTANCE'
    t.links.new(v,dist.inputs[0])
    dist.inputs[1].default_value=(.5,.5,.5)
    noise=node(t,'TexNoise',Vector=v,Scale=turbulence,Detail=detail,Roughness=.67,Distortion=.28)
    field=mathnode(t,'SUBTRACT',mathnode(t,'MULTIPLY',noise.outputs[0],.74),dist.outputs['Value'])
    edge=mathnode(t,'MAXIMUM',mathnode(t,'SUBTRACT',field,.37-bias),0.)
    fade=mathnode(t,'MAXIMUM',mathnode(t,'SUBTRACT',.498,dist.outputs['Value']),0.)
    dens=mathnode(t,'MULTIPLY',mathnode(t,'MINIMUM',edge,fade),density*6)
    vol=node(t,'VolumeScatter',Density=dens,Color=(*color,1),Anisotropy=.16)
    t.links.new(vol.outputs[0],out.inputs['Volume'])
    if hasattr(m,'cycles'):
        m.cycles.volume_step_rate=steps
    return box(name,(2,2,2),m,0)

def light(d,name,p,w,radius,color):
    l=bpy.data.lights.new('B_'+name,'POINT')
    l.energy=w
    l.shadow_soft_size=radius
    l.color=color
    o=obj(d,name,l,p)
    d['lights'].append(o)
    return o

def add_eruption_column(scene,summit,frame_start,frame_end,stage_frames):
    a,b=frame_start,frame_end
    first,rise,cap=stage_frames or (a-2000,a-1400,a-800)
    fast=os.getenv('B_FAST')=='1'
    cheap=fast or a==1
    hybrid=not fast and not os.getenv('B_FULL_VOLUME')
    d=group(scene,'plinian_VOL',notes='B_FAST=1 reduces billows and procedural octaves.')
    r=random.Random(236)
    base=Vector(summit)
    mature=cap<a
    if not mature: d['events'].append((first,'eruption',1.))
    if os.getenv('B_FULL_VOLUME'):
        meshes=[smoke('tephra'+str(i),c,.008 if i else .014,110 if cheap else 55,3 if cheap else 5,6 if i else 4.8,.325) for i,c in enumerate(((.39,.355,.34),(.78,.765,.75),(.66,.62,.56)))]
    else:
        meshes=[billow_mesh("tuff",c,i,cheap) for i,c in enumerate(((.18,.16,.15),(.66,.65,.63),(.41,.385,.36)))]
    def billow(p,size,birth,end,index):
        if hybrid:
            p=(p[0]-.21*p[2],p[1],p[2]*.765)
            size=[v*.64 for v in size]
        o=obj(d,'billow',meshes[index])
        rot=[r.uniform(-.24,.24),r.uniform(-.22,.22),r.uniform(-3,3)]
        if not mature:
            scale(o,birth,.002)
            key(o,'location',birth,base+Vector((p[0]*.35,p[1]*.35,max(0,p[2]-size[2]*.94))))
        key(o,'rotation_euler',a if mature else birth,rot)
        scale(o,a if mature else end,size)
        key(o,'location',a if mature else end,base+Vector(p))
        k=(b-(a if mature else end))/144
        if k>0:
            key(o,'location',b,base+Vector(p)+Vector((220*k,0,180*k if index else 24*k)))
            scale(o,b,[x*(1+.11*k) for x in size])
            key(o,'rotation_euler',b,(rot[0]+k*.28,rot[1]+k*.18,rot[2]+k*.23))
    for j in range(8):
        h=j/7
        w=480+h*850
        billow((h*h*390,0,h*2640+170),(w,w,930+h*380),first+(rise-first)*h-3,first+18+(rise-first)*h,0 if j<5 else 2)
    for i in range(11 if cheap else 24):
        h=r.random()
        theta=r.random()*6.28
        w=280+520*h
        z=h*2360+350
        start=first+(rise-first)*h+4
        billow((h*h*400+math.cos(theta)*w*.78,math.sin(theta)*w*.85,z),(w,w,w*1.35),start,start+26,0 if h<.62 else 2)
    for i in range(17 if cheap else 39):
        h=math.sqrt(r.random())
        theta=i*2.4
        x,y=math.cos(theta)*h*3650,math.sin(theta)*h*1250
        w=r.uniform(690,1420)*(1.32 if cheap else 1)
        z=2940+r.uniform(-140,140)-h*80+y*.43
        start=rise-11+h*(cap-rise)*.64
        billow((x+420,y,z),(w*1.34,w*.68,w*r.uniform(.47,.73)),start,start+28,1 if i%4 else 2)
    if hybrid:
        envelope(d,base,a,b,first,rise,cap)
    flashes=(6,58,112) if a==1 else ((a+17,) if mature else (rise+9,cap+3))
    for j,f in enumerate(flashes):
        if f>b: continue
        p=base+Vector(((-1)**j*380-220,-730,1570+j*230))
        filaments(d,p,f,516+j)
        if a==1: p.y-=435
        l=light(d,'in_cloud',p,0,260,(.62,.73,1.)).data
        for off,w in [(-1,0),(0,1),(1,.19),(2,.62),(4,0)]:
            key(l,'energy',f+off,w*(7.0e8 if a==1 else 1.3e9))
        if a!=1: d['events'].append((f,'volcanic_lightning',.62))
    return d

def billow_mesh(name,col,seed,cheap=False):
    """Fractal isosurface proxy for optically thick ash."""
    from mathutils import noise
    m=bpy.data.materials.new('B_'+name)
    m.use_nodes=True
    t=m.node_tree
    bs=t.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*col,1)
    bs.inputs['Roughness'].default_value=1
    bs.inputs['Specular IOR Level'].default_value=.04
    bs.inputs['Emission Color'].default_value=(*col,1)
    bs.inputs['Emission Strength'].default_value=.072
    v=node(t,'TexCoord').outputs['Generated']
    tex=node(t,'TexNoise',Vector=v,Scale=11.,Detail=5.,Roughness=.63)
    bump=node(t,'Bump',Height=tex.outputs[0],Distance=.09,Strength=.43)
    t.links.new(bump.outputs[0],bs.inputs['Normal'])
    bm=bmesh.new()
    vs=bmesh.ops.create_icosphere(bm,subdivisions=5 if cheap else 6,radius=1.)['verts']
    shift=Vector((seed*2.35,seed*.56,seed*1.41))
    for vert in vs:
        p=vert.co.copy()
        q=p*2.5+shift
        f=noise.fractal(q,.78,2.1,5,noise_basis='PERLIN_NEW')
        vert.co*=.77+.134*f-.084*noise.noise(q*2.0,noise_basis="VORONOI_F1")
    mesh=bpy.data.meshes.new('B_'+name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(m)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    return mesh


def bounds3(bounds):
    if len(bounds)==2: return bounds
    return bounds[::2],bounds[1::2]

def ground(x):
    return .35 if abs(x)>=1.6 else 0.

def field(d,name,x0,x1,y0,y1,height,m,r,spacing=.145):
    nx=max(2,math.ceil((x1-x0)/spacing))
    ny=max(2,math.ceil((y1-y0)/spacing))
    verts=[]
    faces=[]
    for j in range(ny+1):
        for i in range(nx+1):
            x=x0+(x1-x0)*i/nx
            y=y0+(y1-y0)*j/ny
            verts.append((x,y,height(x,y)+r.uniform(-.012,.012)))
            if i*j:
                a=len(verts)-1
                faces.append((a-nx-2,a-nx-1,a,a-1))
    return obj(d,name,geo(name,verts,faces,m))

def gravel(d,name,samples,m,r):
    # Batch fine clasts into a single mesh. Large and moving fragments are linked instances.
    pts=np.asarray(samples,dtype=np.float32)
    if not len(pts): return
    n=len(pts)
    rng=np.random.default_rng(r.randrange(2**30))
    base=np.array([(1,0,0),(.3,.9,0),(-.83,.56,0),(-.77,-.63,0),(.42,-.8,0),(0,0,.8),(0,0,-.8)])
    faces=np.array([(j,(j+1)%5,5) for j in range(5)]+[((j+1)%5,j,6) for j in range(5)])
    vs=(base[None,:,:]+rng.uniform(-.265,.265,(n,7,3)))*pts[:,None,3:4]+pts[:,None,:3]
    fs=faces[None,:,:]+7*np.arange(n)[:,None,None]
    mesh=bpy.data.meshes.new('B_'+name)
    mesh.vertices.add(n*7)
    mesh.vertices.foreach_set('co',vs.ravel().astype('f'))
    mesh.loops.add(n*30)
    mesh.loops.foreach_set('vertex_index',fs.ravel().astype('i'))
    mesh.polygons.add(n*10)
    mesh.polygons.foreach_set('loop_start',np.arange(0,n*30,3,dtype='i'))
    mesh.update()
    mesh.materials.append(m)
    return obj(d,name,mesh)

def add_pumice_blanket(scene,bounds,depth_m,seed=2):
    d=group(scene,'blanket')
    r=random.Random(seed)
    u=r.uniform
    (x0,y0,z0),(x1,y1,_)=bounds3(bounds)
    deep=depth_m>1.3
    c=(.32,.292,.27) if deep else (.63,.555,.46)
    m=surface('bank',c,(12,65,6))
    def h(x,y):
        bank=.35*min(1,max(0,(abs(x)-1.48)/.25))
        return z0+bank+depth_m+.026*math.sin(4*x+y)+.018*math.cos(3*y-x)+(.12 if deep else .04)*math.sin(y*.82+x*2)
    field(d,'drift',x0,x1,y0,y1,h,m,r,.11)
    for i,factor in enumerate((.58,1.,1.24)):
        samples=[]
        for j in range(int(min(18000,(x1-x0)*(y1-y0)*58))):
            x=u(x0,x1)
            y=y0+(y1-y0)*r.random()**2
            samples.append((x,y,h(x,y)+u(-.009,.008),u(.012,.049)))
        gravel(d,'scoria',samples,surface('stone',tuple(v*factor for v in c),(12,64,5)),r)
    return d

def add_pumice_fall(scene,bounds,density,frame_start,frame_end,seed=1):
    r=random.Random(seed)
    u=r.uniform
    d=group(scene,'fall',[(frame_start,'pumice_rain',.45)])
    (x0,y0,z0),(x1,y1,z1)=bounds3(bounds)
    meshes=stones(surface('lapilli',(.65,.56,.45)),r,11)
    count=int(min(3200,density*(x1-x0)*(y1-y0)*(frame_end-frame_start+32)*.085))
    for j in range(count):
        x,y=u(x0,x1),u(y0,y1)
        if abs(x)<.49 and y<.1: continue
        z=z0+ground(x)+.46
        f=r.randint(frame_start,frame_end+31)
        size=.011+.043*r.random()**2.25
        o=obj(d,'lapillus',r.choice(meshes))
        wind=u(.23,1.55)
        a=f-round((z1-z)*FPS/u(6,11))
        scale(o,a-1,.00001)
        scale(o,a,size)
        key(o,'location',a,(x-wind,y+.47,z1))
        key(o,'rotation_euler',a,(u(-2,2),0,u(-2,2)))
        key(o,'location',f-3,(x-.09,y+.055,z+1.06))
        key(o,'location',f,(x,y,z))
        key(o,'location',f+2,(x+.07,y-.03,z+u(.04,.18)))
        key(o,'location',f+5,(x+.14,y-.06,z-.015))
        key(o,'rotation_euler',f+5,(u(-7,7),u(-6,6),u(-3,4)))
        scale(o,f+5,size)
        scale(o,f+7,.00001)
    return d

def add_dust(scene,bounds,frame_start,frame_end,strength,seed=3):
    d=group(scene,'impact_VOL')
    high=bounds3(bounds)[0][2]>1.5
    if high:
        d["events"].append((frame_start,"tremor",.42))
        grit(scene,d,frame_start,bounds,seed)
        strength*=.56
    r=random.Random(seed)
    u=r.uniform
    lo,hi=bounds3(bounds)
    mesh=smoke('dust',(.74,.62,.49),strength*.73,2.,3.,4.7,.34)
    for i in range(3 if high else 6):
        x,y,z=[u(a,b) for a,b in zip(lo,hi)]
        a=frame_start+r.randint(0,8)
        b=max(a+3,frame_end)
        radius=u(.55,1.45)
        o=obj(d,'dust',mesh)
        key(o,'location',a,(x,y,z))
        key(o,'location',b,(x+u(.4,1.3),y-u(.2,1.2),z+(.97 if lo[2]<1.5 else -1.65)))
        scale(o,a,.001)
        scale(o,a+(b-a)*.49,(radius*1.52,radius,radius*.84))
        scale(o,b,(radius*2.35,radius*1.68,radius*1.25))
        key(o,'rotation_euler',a,(0,0,r.random()*6))
        key(o,'rotation_euler',b,(1.,-.7,o.rotation_euler.z+.4))
    return d


def add_room_pumice(scene,frame_start,frame_end):
    return _door(scene,frame_start,frame_end,frame_end<scene.frame_start)

def _door(scene,frame_start,frame_end,static):
    d=group(scene,'door',[(frame_start,'pumice_pour',.68),(frame_end-32,'pumice_slide',.45)])
    r=random.Random(44)
    u=r.uniform
    m=surface('chalk',(.7,.615,.51),(7,14,2))
    a,b=frame_start,frame_end
    def h(x,y):
        return max(.015,.749-.059*(5.2-y)-.16*abs(x-.64)+.33*math.exp(-((x-.94)**2+(y-5.31)**2)*2.6)-.52*max(0,1.94-y)+.029*math.sin(9*x+5*y))
    bed=field(d,'heap',.005,1.998,1.02,5.55,h,m,r,.047)
    layers=[bed]
    for f in (.61,.93,1.24):
        samples=[]
        for i in range(6000):
            x,y=u(.01,1.99),u(1.05,5.48)
            samples.append((x,y,h(x,y)+u(-.009,.012),u(.009,.036)))
        layers.append(gravel(d,'ash',samples,surface('ash',tuple(v*f for v in (.64,.57,.49)),(4,8,2)),r))
    # Spill at the open end of PW1. Continue the bed down to the north floor.
    def spill(x,y):
        q=max(0.,x-1.955)
        dy=abs(y-4.61-.066*math.sin(5*q))
        fan=math.hypot(q*1.04,dy*.87)-.15
        z=h(1.955,min(5.,max(4.2,y)))-.78*max(0.,fan,dy-.32)+.035*math.sin(16*y+7*x)-.04
        if q<.16 and 4.18<=y<=5.02: z=max(z,h(1.99,y)+.036-q*.86)
        return z
    layers.append(field(d,"spill",1.958,3.04,3.45,5.25,spill,m,r,.044))
    samples=[]
    for i in range(2200):
        x,y=u(1.966,3.02),u(3.46,5.242)
        z=spill(x,y)
        if z>-.015: samples.append((x,y,z+u(-.011,.012),u(.009,.034)))
    layers.append(gravel(d,"spill",samples,m,r))
    if static:
        d["events"].clear()
        return d
    for o in layers:
        for t,z in ((0,-1.2),(.18,-.71),(.68,-.25),(1,0)):
            key(o,'location',a+(b-a)*t,(0,0,z))
    meshes=stones(surface('lapilli',(.65,.59,.51)),r)
    for i in range(1650):
        birth=r.randint(a-1,b-12)
        age=(birth-a)/(b-a)
        x=u(.35,1.27)
        y=u(max(1.48,3.55-age*2.35),5.18)
        tx=u(.14,1.9)
        z=max(.022,h(tx,y)-.86*(1-age)+.12)
        o=obj(d,'pour',r.choice(meshes))
        size=u(.011,.043)
        scale(o,birth-1,.00001)
        scale(o,birth,size)
        key(o,'location',birth,(x,5.43,u(1.05,2.1)))
        key(o,'rotation_euler',birth,(0,0,u(-3,3)))
        key(o,'location',birth+4,(x,4.96,z+.39))
        key(o,'location',birth+8,(tx,y,z))
        key(o,'location',birth+10,(tx,y-.12,z+.075))
        key(o,'location',birth+13,(tx,y-.19,z-.07))
        key(o,'rotation_euler',birth+13,(u(-7,7),u(-7,7),0))
        scale(o,birth+11,size)
        scale(o,birth+14,.00001)
    return d

def add_room_window_pumice(scene):
    d=group(scene,'grey')
    r=random.Random(109)
    u=r.uniform
    m=surface('grey',(.27,.247,.23),(6,9,3))
    def h(x,y):
        return max(-.07,1.36-.93*math.hypot(x-5.22,y-3.54)+.028*math.sin(13*y+7*x))
    field(d,'cone',3.51,5.14,1.98,5.22,h,m,r,.044)
    samples=[]
    for i in range(6300):
        x,y=u(3.55,5.13),u(2,5.15)
        samples.append((x,y,h(x,y)+u(-.011,.013),u(.013,.046)))
    gravel(d,'grey',samples,m,r)
    return d

def build_wall_failure(scene,t0_frame):
    f=t0_frame
    d=group(scene,'PW1_BREAK',[(f,'partition_shear',1.),(f+11,'plaster_crack',.78),(f+20,'masonry_impact',1.),(f+26,'rubble',.8)])
    r=random.Random(103)
    core=surface('mortar',(.32,.23,.15))
    m=bpy.data.materials.get('A_PW1')
    if m:
        m=m.copy()
        t=m.node_tree
        attr=node(t,'Attribute')
        attr.attribute_name='rest_position_B'
        for n in list(t.nodes):
            if n.type=='NEW_GEOMETRY':
                for link in list(n.outputs['Position'].links):
                    t.links.new(attr.outputs['Vector'],link.to_socket)
    else: m=surface('plaster',(.71,.63,.54))
    with np.load(os.path.join(HERE,"cache","wall.npz")) as wall:
        offset=f-int(wall["start"])-4
    replay(d,'wall',offset,r,dict(load=core,plaster=m))
    with np.load(os.path.join(HERE,'cache','wall.npz')) as file:
        records=json.loads(str(file['spec']))
    for o,rec in zip(d['objects'],records):
        mesh=o.data
        mesh.materials.append(core)
        rest=mesh.attributes.new('rest_position_B','FLOAT_VECTOR','POINT')
        for v in mesh.vertices: rest.data[v.index].vector=v.co+Vector(rec[1])
        for p in mesh.polygons:
            if abs(p.normal.x)<.85: p.material_index=1
    grit(scene,d,f+3,((2.32,1.97,.78),(2.47,4.12,2.95)),43,True)
    if not any(c.name.startswith("B_door") for c in scene.collection.children):
        merge(d,_door(scene,0,0,True))
    merge(d,add_dust(scene,((2.32,2.24,.24),(3.8,4.28,.97)),f+10,f+54,.25,47))
    return d

def add_oil_lamp_flame(scene,pos,frame_start,frame_end,out_frame):
    d=group(scene,'wick',[(out_frame,'flame_out',.29)])
    m=bpy.data.materials.new('B_flame')
    m.use_nodes=True
    t=m.node_tree
    bs=t.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(1,.34,.038,1)
    bs.inputs['Emission Strength'].default_value=25
    rings=[]
    for z,rad in ((0,.001),(.008,.006),(.016,.0047),(.026,.0028),(.039,.00008)):
        rings.append([(rad*math.cos(j*.52)+z*z*4,rad*math.sin(j*.52),z) for j in range(12)])
    flame=obj(d,'flame',sweep('wick',rings,m,0),pos)
    lamp=light(d,'lamp',Vector(pos)+Vector((0,0,.042)),7,.039,(1,.385,.088)).data
    r=random.Random(98)
    for f in range(frame_start,out_frame,3):
        value=r.uniform(.76,1.23)
        scale(flame,f,(1.,1.,value))
        key(flame,'rotation_euler',f,(r.uniform(-.13,.14),r.uniform(-.26,.19),0))
        key(lamp,'energy',f,value*6.4)
    scale(flame,out_frame-1,(.82,.81,.39))
    scale(flame,out_frame,0.)
    key(lamp,'energy',out_frame,0.)
    return d

def add_pyroclastic_current(scene,path_points,frame_start,frame_end):
    from blender.common import PDC_HIT
    a,b=frame_start,frame_end
    vista=path_points[0][1]>500
    d=group(scene,'surge_VOL',[(a,'ash_avalanche',.68)] if vista else [(a,'surge_roar',.84),(PDC_HIT,'surge_hit',1.)])
    r=random.Random(67)
    u=r.uniform
    pts=[Vector(p) for p in path_points]
    meshes=[billow_mesh('ash_front',c,i+8,True) for i,c in enumerate(((.13,.115,.105),(.22,.193,.166),(.325,.298,.264),(.40,.37,.325)))]
    def path(t):
        k=max(0,min(1,t))*(len(pts)-1)
        n=min(int(k),len(pts)-2)
        return pts[n].lerp(pts[n+1],k-n)
    if vista:

        # The dilute, fast-moving head outruns the denser collapsing banks.
        skin=smoke("running_ash",(.62,.54,.475),.004,55.,5.,8.7,.345)
        front=obj(d,"surge_skin",skin)
        # Keep optical depth as the head narrows on its approach.
        shader=next(n for n in skin.materials[0].node_tree.nodes if n.type=="VOLUME_SCATTER")
        factor=shader.inputs["Density"].links[0].from_node.inputs[1]
        for k in range(25):
            t=k/24
            p=path(t)
            width=(165+min(1,t*3)*275)*min(1,.031+p.y/2500)
            z=min(p.z,1150*max(0.,1.-math.hypot(p.x-SUMMIT[0],p.y-SUMMIT[1])/4550)**2.5+14)
            f=a+(b-a)*t
            key(factor,"default_value",f,.024*min(8.,380/max(1.,width)))
            key(front,"location",f,(p.x,p.y-.85*width,z+.29*width))
            scale(front,f,tuple(max(.001,min(1,t*8))*width*v for v in (6.2,1.44,1.24)))
            key(front,"rotation_euler",f,(-t*3.2,0,0))
        # Successive banks keep the wake attached to the vent.
        for j in range(10):
            lag=j*.074
            for i in range(-6,7):
                scale0=u(.78,1.2)
                lag0=lag+abs(i)*.013+u(-.018,.018)
                o=obj(d,'roller',r.choice(meshes))
                angle=u(0,6)
                for k in range(13):
                    t=k/12
                    p=path(t-lag0)
                    w=(165+min(1,t*3)*275)*min(1,.031+p.y/2500)
                    p.x+=i*w*.72
                    slope=max(0.,1.-math.hypot(p.x-SUMMIT[0],p.y-SUMMIT[1])/4550)
                    p.z=min(p.z,1150*slope**2.5+14)+w*.21+j*w*.033
                    f=a+(b-a)*t
                    key(o,'location',f,p)
                    scale(o,f,tuple(max(.001,min(1,(t-lag0)*10))*w*scale0*v for v in (1.32,1.52,.62)))
                    key(o,'rotation_euler',f,(angle-t*6.28,.12*i,.3))
    else:
        hit=PDC_HIT if a<PDC_HIT<b else a+(b-a)*.7
        for j in range(64):
            flank=j%9-4
            height=u(.8,2.1)+.102*j
            rad=u(1.7,3.8)+j*.06
            x=flank*(.8+height*.48)
            y=j*.41+abs(flank)*.42+u(-.62,.67)
            o=obj(d,'breaker',r.choice(meshes[:2] if j<17 else meshes))
            angle=u(0,6.28)
            for f,t in ((a,0),(a+(hit-a)*.35,.33),(hit-4,.667),(hit,.83),(b,1)):
                pos=path(t)+Vector((x,y,height-.72))
                key(o,'location',f,pos)
                key(o,'rotation_euler',f,(angle-4.1*t,.25*flank,.21))
                scale(o,f,(rad*1.25,rad*1.24,rad*(1+t*.31)))
        haze=smoke("crest",(.52,.46,.39),.28,5.,4.,6.,.376)
        crest=obj(d,"rolling_veil",haze)
        crest.scale=(19.,6.4,8.8)
        for f,t in ((a,0),(a+(hit-a)*.35,.33),(hit-4,.667),(hit,.83),(b,1)):
            key(crest,"location",f,path(t)+Vector((0,1.2,4.95)))
            key(crest,"rotation_euler",f,(-t*1.5,0,0))
        veil=smoke('surge',(.39,.345,.317),1.31,4.,4.,5.8,.4)
        for i in range(3):
            o=obj(d,'leading_edge',veil)
            o.scale=(5.,4.7,5.6)
            for f,t in ((a,0),(hit-4,.64),(hit,.83),(b,1)):
                key(o,'location',f,path(t)+Vector((i*3-3,i*.62-.9,1.2)))
                key(o,'rotation_euler',f,(i-t*3.1,0,0))
    return d

def splinters(d,m,r,offset):
    u=r.uniform
    for o in list(d['objects']):
        if not o.name.startswith(('B_post','B_rafter','B_girder')): continue
        axis=2 if o.name.startswith('B_post') else 1 if o.name.startswith('B_girder') else 0
        length=max(v.co[axis] for v in o.data.vertices)
        for side in (-1,1):
            verts,faces=[],[]
            for j in range(13):
                x,y=u(-.047,.047),u(-.05,.05)
                z=side*(length-.13)
                w=u(.003,.012)
                i=len(verts)
                for v in [(x-w,y,z),(x+w,y,z),(x,y+w,z),(x+u(-.016,.016),y+u(-.018,.018),z+side*u(.10,.23))]:
                    verts.append(v[2-axis:]+v[:2-axis])
                faces.extend([(i,i+1,i+3),(i+1,i+2,i+3),(i+2,i,i+3)])
            fibre=obj(d,'fibres',geo('splinter',verts,faces,m))
            fibre.parent=o
            scale(fibre,offset+ROOF_FAIL-1,.001)
            scale(fibre,offset+ROOF_FAIL+1,1.)

def spray(d,pumice,clay,offset,r):
    u=r.uniform
    white=stones(pumice,r,9)
    red=stones(clay,r,4)
    for i in range(610):
        early=i<85
        shard=i%5==1 and not early
        y=u(2.4,5.9) if early else u(.17,7.88)
        a=offset+(ROOF_CRACK+r.randint(0,9) if early else ROOF_FAIL+round(abs(y-4.45)*2.65)+r.randint(2,10))
        x=-1.05 if early else u(-1.59,-1.03)
        z=3.45 if early else u(3.21,3.83)
        size=u(.009,.034) if not shard else u(.014,.059)
        o=obj(d,'chip',r.choice(red if shard else white))
        dims=(size,size*u(.57,1.04),size*(.26 if shard else .82))
        vx,vy=u(.52,3.82),u(-2.87,.94)
        scale(o,a-1,.00001)
        scale(o,a,dims)
        for j in (0,5,10,14,18):
            t=j/FPS
            key(o,'location',a+j,(x+vx*t,y+vy*t,max(.48,z-4.905*t*t)))
        for j,h in ((19,0),(21,u(.04,.31)),(25,0),(27,.042),(29,0)):
            xx=x+vx*(.76+(j-18)*.013)
            key(o,'location',a+j,(xx,y+vy*(.76+(j-18)*.013),ground(xx)+.46+h))
        key(o,'rotation_euler',a,(0,0,r.random()*6))
        key(o,'rotation_euler',a+28,(u(-11,11),u(-7,7),r.random()*6))
        scale(o,a+28,dims)
        scale(o,a+32,.00001)


def envelope(d,base,a,b,first,rise,cap):
    """Single bounded turbulent ash volume. Grow the trunk before spreading the cap."""
    m=bpy.data.materials.new('B_turbulent_ash')
    m.use_nodes=True
    m.cycles.volume_step_rate=45
    t=m.node_tree
    t.nodes.clear()
    out=node(t,'OutputMaterial')
    v=node(t,'TexCoord').outputs['Generated']
    def op(name,x,y): return mathnode(t,name,x,y)
    def mul(x,y): return op('MULTIPLY',x,y)
    def sub(x,y): return op('SUBTRACT',x,y)
    def add(x,y): return op('ADD',x,y)
    def var(seq):
        socket=node(t,'Value').outputs[0]
        for f,val in seq: key(socket,'default_value',f,val)
        return socket
    def vec(x,y,z): return node(t,'CombineXYZ',X=x,Y=y,Z=z).outputs[0]
    x,y,z=node(t,'SeparateXYZ',Vector=v).outputs
    X=mul(sub(x,.5),2)
    Y=mul(sub(y,.5),1.01)
    Z=sub(z,mul(Y,.22))
    time=var([(a,0),(b,(b-a)*.00132)])
    co=vec(X,Y,sub(Z,time))
    n=node(t,'TexNoise',Vector=co,Scale=11.8,Detail=6.,Roughness=.725,Distortion=.24)
    wobble=mul(sub(n.outputs[0],.49),.48)
    r=node(t,'VectorMath',Vector=vec(add(X,mul(Z,.156)),Y,0))
    r.operation='LENGTH'
    radius=r.outputs['Value']
    # Coordinates are normalized to 4800 m laterally and 4200 m vertically.
    top=var([(first-1,-.05),(first+6,.14),(rise,.764),(cap,.84)])
    width=var([(rise-8,-.25),(rise+4,.22),(cap,.785),(cap+50,.84)])
    taper=add(.116,mul(mul(Z,Z),.235))
    trunk=op('MINIMUM',sub(taper,radius),sub(top,Z))
    crown=op('MINIMUM',sub(width,radius),sub(.122,mul(op('ABSOLUTE',sub(Z,.727),0),.91)))
    shape=op('MAXIMUM',trunk,crown)
    field=op('MAXIMUM',add(shape,wobble),0.)
    field=op('MINIMUM',field,op('MAXIMUM',sub(top,sub(Z,.057)),0.))
    density=mul(field,.092)
    ramp=node(t,'ValToRGB',Fac=Z)
    for el,pos,c in zip(ramp.color_ramp.elements,(.3,.77),((.36,.33,.31,1),(.93,.91,.86,1))):
        el.position=pos;el.color=c
    vol=node(t,'VolumeScatter',Density=density,Color=ramp.outputs[0],Anisotropy=.16)
    t.links.new(vol.outputs[0],out.inputs['Volume'])
    if a==1:
        # Light scattered inside the ash near the channel.
        energy=var([(f+dt,g) for f in (6,58,112) for dt,g in ((-1,0.),(0,1.),(1,.22),(2,.68),(4,0.))])
        distance=node(t,"VectorMath",Vector=vec(mul(add(X,.075),5.2),mul(add(Y,.18),2.65),mul(sub(Z,.545),4.3)))
        distance.operation="LENGTH"
        glow=op("MAXIMUM",sub(1.,distance.outputs["Value"]),0.)
        gain=mul(mul(glow,glow),mul(energy,11.))
        source=node(t,"Emission",Color=(.54,.66,1.,1.),Strength=mul(density,gain))
        combined=node(t,"AddShader")
        t.links.new(vol.outputs[0],combined.inputs[0])
        t.links.new(source.outputs[0],combined.inputs[1])
        t.links.new(combined.outputs[0],out.inputs["Volume"])
    o=obj(d,'envelope',box('domain',(2,2,2),m,0),base+Vector((0,0,1370)))
    o.scale=(4800,2424,1640)
    return o








def filaments(d,p,f,seed):
    r=random.Random(seed)
    mat=bpy.data.materials.new('B_ionized')
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(.51,.64,1.,1.)
    for delay,k in ((-1,0),(0,14),(1,3),(2,8),(3,0)):
        key(bs.inputs['Emission Strength'],'default_value',f+delay,k)
    cu=bpy.data.curves.new('B_discharge','CURVE')
    cu.dimensions='3D'
    cu.bevel_depth=6.
    cu.bevel_resolution=1
    cu.materials.append(mat)
    def channel(start,direction,n,thickness):
        sp=cu.splines.new('POLY')
        sp.points.add(n)
        pos=start.copy()
        path=[]
        for i,pt in enumerate(sp.points):
            pt.co=(*pos,1)
            pt.radius=thickness*(1-i/(n+1))**.61
            path.append(pos.copy())
            pos+=direction+Vector((r.uniform(-23,23),r.uniform(-11,11),r.uniform(-12,10)))
        return path
    main=channel(Vector((0,0,180)),Vector((-6,1,-17)),32,1.)
    for i in (4,8,11,18,24):
        channel(main[i],Vector((r.choice([-14,12]),2,-11)),r.randint(5,14),.48)
    o=obj(d,'flash',cu,p)
    for delay,v in [(-1,0),(0,1),(2,1),(3,0)]: scale(o,f+delay,v)




def grit(scene,d,frame,bounds,seed,wall=False):
    """Fines fall after the tremor or spall off the splitting plaster."""
    r=random.Random(seed)
    u=r.uniform
    debris=group(scene,'spall' if wall else 'ceiling_dust')
    pieces=stones(surface('spall',(.74,.665,.55)),r)
    lo,hi=bounds3(bounds)
    for i in range(225 if wall else 165):
        a=frame+r.randint(0,11)
        x,y,z=[u(l,h) for l,h in zip(lo,hi)]
        size=(u(.004,.024) if wall else u(.0015,.0085))
        o=obj(debris,'lime_fleck',r.choice(pieces))
        scale(o,a-1,.00001)
        dims=(size,size*.65,size*.49)
        scale(o,a,dims)
        vx=u(.18,2.4) if wall else u(-.16,.19)
        vy=u(-.52,.52)
        life=round(math.sqrt(2*z/9.81)*FPS)
        if not wall and i%3: life*=2
        for frac in (0.,.34,.72,1.):
            key(o,'location',a+life*frac,(x+vx*frac*life/FPS,y+vy*frac*life/FPS,z*(1-frac**2)+size))
        key(o,'rotation_euler',a,(0.,0.,u(-3,3)))
        key(o,'rotation_euler',a+life,(u(-6,6),u(-6,6),u(-6,6)))
        scale(o,a+life,dims)
        scale(o,a+life+3,.00001)
    merge(d,debris)





