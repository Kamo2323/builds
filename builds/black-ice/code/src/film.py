import bpy,sys,os,time,json,random
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Euler
sys.path.insert(0,os.path.abspath('src'))
from motion import *
b=bpy
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.render.engine='CYCLES'
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX';p.get_devices()
for d in p.devices:
    d.use=d.type=='OPTIX'
    if d.use:print('GPU',d.name,flush=True)
assert any(d.use for d in p.devices)
cy=sc.cycles
cy.device='GPU';cy.use_denoising=True;cy.denoiser='OPTIX';cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
cy.max_bounces=7;cy.transmission_bounces=4;cy.glossy_bounces=3;cy.diffuse_bounces=1
cy.transparent_max_bounces=12;cy.sample_clamp_indirect=3.0;cy.sample_clamp_direct=38
cy.caustics_reflective=False;cy.caustics_refractive=False
cy.use_adaptive_sampling=True;cy.adaptive_threshold=.015
rr=sc.render
rr.fps=30;rr.resolution_percentage=100;rr.use_persistent_data=True
rr.image_settings.file_format='OPEN_EXR';rr.image_settings.color_mode='RGB';rr.image_settings.color_depth='16';rr.image_settings.exr_codec='DWAA'
rr.use_motion_blur=True;rr.motion_blur_shutter=.25
args=sys.argv[sys.argv.index('--')+1:]
W,cy.samples=map(int,args[:2]);cy.adaptive_min_samples=min(12,cy.samples)
rr.resolution_x=W;rr.resolution_y=W*9//16
random.seed(161);rng=np.random.default_rng(515)
U=random.uniform;choice=random.choice
def obj(name,data=None,parent=None):
    o=b.data.objects.new(name,data);sc.collection.objects.link(o);o.parent=parent
    return o
def mesh(name,vs,fs,mats,uv=None,ids=None,parent=None,smooth=False):
    me=b.data.meshes.new(name)
    me.from_pydata(vs,[],fs)
    for m in mats:me.materials.append(m)
    if ids is not None:me.polygons.foreach_set('material_index',np.asarray(ids,dtype='i'))
    if uv is not None:
        layer=me.uv_layers.new()
        layer.data.foreach_set('uv',np.asarray(uv,dtype='f').ravel())
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(fs),dtype=bool))
    me.update()
    return obj(name,me,parent)
def tube(name,paths,mat,r,parent=None,cyclic=False):
    cu=b.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=1
    cu.materials.append(mat)
    for path in paths:
        s=cu.splines.new('POLY');s.points.add(len(path)-1)
        s.points.foreach_set('co',np.column_stack([path,np.ones(len(path))]).astype('f').ravel());s.use_cyclic_u=cyclic
        if name in ('Lips','Lip fold'):
            for i,pt in enumerate(s.points):pt.radius=min(1,(len(path)-i)/17,(i+1)/6)
    return obj(name,cu,parent)
def mat(name):
    global nt
    m=b.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    m.cycles.emission_sampling='NONE'
    return m,node('OutputMaterial')
def node(k):
    return nt.nodes.new('ShaderNode'+k)
def plug(x,n,i):
    if hasattr(x,'node'):nt.links.new(x,n.inputs[i])
    else:n.inputs[i].default_value=x
def mathop(op,x,y):
    a=node('Math');a.operation=op;plug(x,a,0);plug(y,a,1);return a.outputs[0]
def tex(k,coords=None,scale=1,box=False):
    a=node('TexImage');a.image=b.data.images.load(os.path.abspath('tex/'+k+'.png'),check_existing=True)
    if coords is not None:
        v=node('VectorMath');v.operation='SCALE';plug(coords,v,0);plug(scale,v,'Scale')
        if k=='frost':
            offUV=node('VectorMath');offUV.operation='ADD';plug(v.outputs[0],offUV,0);plug((.44,.364,0),offUV,1)
            plug(offUV.outputs[0],a,0)
        else:plug(v.outputs[0],a,0)
    if k in ('frost','skin'):a.extension='MIRROR'
    if box:a.projection='BOX';a.projection_blend=.28
    return a.outputs[0]
def solid(name,col,metal=0,rough=.35,em=0):
    m,out=mat(name);a=node('BsdfPrincipled')
    plug((*col,1),a,0);plug(metal,a,'Metallic');plug(rough,a,'Roughness')
    if em:plug((*col,1),a,'Emission Color');plug(em,a,'Emission Strength')
    plug(a.outputs[0],out,0);return m
def glow(name,color,power):
    m,out=mat(name);a=node('Emission');plug((*color,1),a,0);plug(power,a,1);plug(a.outputs[0],out,0);return m,a.inputs[1]
def blend(x,y,f):
    a=node('MixShader');plug(f,a,0);plug(x,a,1);plug(y,a,2);return a.outputs[0]
def bump(height,strength,dist):
    a=node('Bump');plug(height,a,'Height');plug(strength,a,'Strength');plug(dist,a,'Distance');return a.outputs[0]
def light(name,kind,loc,power,col,size,target=(0,12,0)):
    l=b.data.lights.new(name,kind);l.energy=power;l.color=col
    o=obj(name,l);o.location=loc
    if kind=='AREA':o.visible_glossy=False;o.visible_transmission=False;l.shape='DISK';l.size=size
    if kind=='POINT':l.shadow_soft_size=size
    if kind=='SUN':l.angle=size
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
world=b.data.worlds.new('Polar blue');sc.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.102,.21,.38,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.48
cam=obj('Walker',b.data.cameras.new('Wide'));sc.camera=cam;cam.data.lens=16.8;cam.data.clip_start=.025;cam.data.clip_end=1600
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=4.8;cam.data.dof.aperture_blades=9
sc.frame_start=0;sc.frame_end=N-1
whale=obj('The sleeper')
for f in range(-1,N+2):
    t=f/30
    pt,(yaw,tilt,roll)=camera(t)
    cam.location=pt
    cam.rotation_euler=(Matrix.Rotation(radians(-yaw),3,'Z')@Matrix.Rotation(radians(90+tilt),3,'X')@Matrix.Rotation(radians(roll),3,'Z')).to_euler()
    cam.data.lens=16.8-2.7*ease((t-9.46)/1.9)+11.4*ease((t-11.85)/3.15)
    cam.data.keyframe_insert('lens',frame=f)
    cam.data.dof.focus_distance=max(1.0,curve(t,[(0,6),(8.8,4),(10.2,6),(11.9,8),(13.1,4.7),(14,2.38),(14.97,1.42)]))
    cam.data.dof.keyframe_insert('focus_distance',frame=f)
    whale.location=cetacean(t);whale.rotation_euler=(0,stance(t),radians(4*sin(t*.71)))
    for o in (cam,whale):
        for attr in ('location','rotation_euler'):o.keyframe_insert(attr,frame=f)
key=light('Sun','SUN',(16,90,8.52),2.9,(1,.46,.21),.019)
light('Sky','AREA',(-9,6,16),7500,(.62,.82,1),14,(0,19,1))
light('Fire','AREA',(8,52,5),22000,(1,.31,.095),10,(0,20,1))
light('Ledge','AREA',(13,10,5),2650,(.32,.73,1),7,(0,18,1))
def plane(name,x1,x2,y1,y2,z,m,reps=1):
    return mesh(name,[(x1,y1,z),(x2,y1,z),(x2,y2,z),(x1,y2,z)],[(0,1,2,3)],[m],[(0,0),(reps,0),(reps,reps),(0,reps)])
def sky():
    m,out=mat('Upper atmosphere');a=node('Emission');c=tex('sky');plug(c,a,0)
    plug(mathop('ADD',1.05,mathop('MULTIPLY',mathop('POWER',c,6),4)),a,1);plug(a.outputs[0],out,0)
    v=[];uv=[];fs=[]
    for i in range(361):
        t=radians(i-180)
        for j in range(92):
            el=radians(j-5)
            v.append((620*sin(t)*cos(el),620*cos(t)*cos(el),620*sin(el)))
            if i*j:
                k=len(v)-1;fs.append((k-93,k-1,k,k-92))
                uv.extend([(u/360,z/92.5) for u,z in [(i-1,j-1),(i,j-1),(i,j),(i-1,j)]])
    dome=mesh('Eclipse',v,fs,[m],uv);dome.visible_shadow=False
sky()
slate=solid('Slate',(.024,.043,.066),.57,.29)
gold=solid('Bronze',(.34,.162,.055),.78,.26)
steel=solid('Pewter',(.11,.18,.21),.72,.24)
beacon,beaconPower=glow('Beacon',(1,.023,.002),9)
for frame,value in [(0,6),(237,6),(249,1),(253,5),(260,0)]:
    beaconPower.default_value=value;beaconPower.keyframe_insert('default_value',frame=frame)
fades=[]
class City:
    def __init__(self,id):
        self.v=[];self.f=[];self.ids=[];self.uv=[]
        m,out=mat('Rooms');c=tex('windows')
        a=node('BsdfPrincipled');plug(c,a,0);plug(.31,a,'Roughness');plug(c,a,'Emission Color');plug(a.outputs[0],out,0)
        trim,power=glow('Filament',(1,.433,.11),4)
        ice,watts=glow('Arc',(.18,.84,1),3)
        self.mats=[m,slate,gold,steel,trim,ice,beacon]
        fades.append((id,a.inputs['Emission Strength'],power,watts))
    def block(self,x,y,z,w,l,h,m,roof=1,scale=1):
        k=len(self.v)
        self.v.extend([(x+u*w*.5,y+v*l*.5,Z) for Z in (z-h,z) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        for i in range(4):
            j=(i+1)%4;self.f.append((k+i,k+j,k+j+4,k+i+4));self.ids.append(m)
            X=U(0,1);Y=U(0,1);a=(l if i%2 else w)/(3.35*scale);b=h/(4.7*scale)
            self.uv.extend([(X,Y),(X+a,Y),(X+a,Y+b),(X,Y+b)])
        self.f.append(tuple(range(k+4,k+8)));self.uv.extend([(0,0)]*4);self.ids.append(roof)
    def tower(self,x,y,z,w,l,base,detail,scale):
        B=self.block
        h=z-base
        n=choice([1,2,3,4]) if detail else 1
        roof=choice([1,2,3]);light=choice([4,4,4,4,5])
        for i in range(n):
            hh=h if i==n-1 else U(.23,.6)*w
            B(x,y,z,w,l,hh,0,roof,scale)
            B(x,y,z+.012,w*1.04,l*1.04,.053,roof)
            if detail:
                if random.random()<.44:B(x,y,z-.055,w*1.02,l*1.02,.019,light)
                for a in [-1,1]:
                    for b in [-1,1]:B(x+a*w*.49,y+b*l*.49,z,.037,.037,hh,roof)
            z-=hh;h-=hh;w*=1.22;l*=1.22
    def make(self,parent):
        if self.f:return mesh('Island',self.v,self.f,self.mats,self.uv,self.ids,parent)
def build():
    districts=[City(i) for i in range(18)]
    for j in range(-3,19):
        for i in range(-10,11):
            x=(i+.5)*2.65+copysign(.65,i+.5)+U(-.19,.19);y=j*2.52+U(-.42,.42)
            if abs(x)<12 and 15.6<y<27:continue
            z=-U(2,13)
            if abs(i+.5)<2 and j in [1,3,5]:z=-U(.95,4)
            if abs(i+.5)<1 and j in [2,4]:z=-U(6,10)
            detail=abs(x)<14 and -2<y<25
            C=districts[min(17,int((off(x,y)-7.8)*11))]
            w=U(.58,1.06);l=U(.62,1.02)
            C.tower(x,y,z,w,l,-22,detail,1)
            B=C.block
            for k in range(3 if detail else 1):
                B(x+U(-.24,.24)*w,y+U(-.24,.24)*l,z+U(.05,.21),w*.28,l*.29,.22,3,3)
            if detail and random.random()<.54:
                h=min(-z-.24,U(.46,2.1));B(x,y,z+h,.022,.022,h,2);B(x,y,z+h,.048,.048,.034,6,6)
            if random.random()<.72:
                B(x+1.35,y,-12.1,2.8,.26,.23,0)
                B(x+1.35,y,-12.08,2.8,.026,.015,4,4)
    for c in districts:c.make(None)
    C=City(-1)
    for i in range(165):
        x=U(-5,12);y=U(-2.51,2.51)
        base=3.9*sqrt(max(.1,1-(x/16)**2-(y/4)**2))-.43
        z=base+U(.32,1.65)+3.36*exp(-((x-2)/2.81)**2)*U(.3,1.16)
        w=U(.13,.41)
        C.tower(x,y,z,w,w*.81,base-1.6,True,.54)
        h=U(.13,1.2)
        C.block(x,y,z+h,.02,.02,h,2)
        C.block(x,y,z+h,.03,.03,.04,4,4)
    C.make(whale)
    m,out=mat('Streets');a=node('Emission');plug(tex('floor'),a,0);plug(a.outputs[0],out,0)
    fades.append((9,a.inputs[1],None,None))
    plane('Streets',-80,80,-80,80,-21.5,m,5)
build()
def depths():
    m,out=mat('Abyss')
    v=node('VolumeAbsorption');plug((.14,.51,.66,1),v,0);plug(.165,v,1)
    e=node('Emission');plug((.00045,.0022,.0038,1),e,0)
    add=node('AddShader');plug(v.outputs[0],add,0);plug(e.outputs[0],add,1);plug(add.outputs[0],out,'Volume')
    mesh('Deep',[ (x,y,z) for z in (-27,-.23) for x,y in [(-120,-120),(120,-120),(120,120),(-120,120)]],[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],[m])
depths()
def ice_material():
    m,out=mat('Black ice');coord=node('NewGeometry').outputs['Position']
    pat=tex('frost',coord,.099)
    a=node('TexNoise');plug(coord,a,0);plug(1.89,a,'Scale');plug(6,a,'Detail')
    n=bump(mathop('ADD',mathop('MULTIPLY',pat,.05),a.outputs[0]),.32,.009)
    frost=node('BsdfPrincipled');plug((.49,.77,.94,1),frost,0);plug(n,frost,'Normal')
    plug((.22,.42,.55,1),frost,'Emission Color');plug(.56,frost,'Emission Strength')
    g=node('BsdfGlass');plug(1.31,g,'IOR');plug(.013,g,'Roughness');plug(n,g,'Normal')
    tr=node('BsdfTransparent');plug((.74,.845,.92,1),tr,0)
    fres=node('Fresnel');plug(1.31,fres,0)
    spec=node('BsdfAnisotropic');plug(mathop('ADD',.016,mathop('MULTIPLY',pat,.24)),spec,'Roughness');plug(n,spec,'Normal')
    surface=blend(tr.outputs[0],spec.outputs[0],mathop('MULTIPLY',fres.outputs[0],.93))
    surface=blend(surface,g.outputs[0],.0)
    surface=blend(surface,frost.outputs[0],mathop('MULTIPLY',pat,2.7))
    plug(blend(surface,tr.outputs[0],node('LightPath').outputs['Is Shadow Ray']),out,0)
    return m
ice=ice_material()
edge,out=mat('Fracture');a=node('BsdfGlass');plug((.55,.91,1,1),a,0);plug(1.31,a,'IOR');plug(.073,a,'Roughness')
q=node('BsdfPrincipled');plug((.11,.22,.29,1),q,0);plug(.16,q,'Roughness')
plug((.075,.108,.141,1),q,'Emission Color');plug(.52,q,'Emission Strength')
tc=node('NewGeometry').outputs['Position']
Nedge=node('TexNoise');plug(tc,Nedge,0);plug(37,Nedge,'Scale');plug(5,Nedge,'Detail')
rough=bump(Nedge.outputs[0],.63,.042)
plug(rough,a,'Normal');plug(rough,q,'Normal')
plug(blend(a.outputs[0],q.outputs[0],mathop('MULTIPLY',mathop('POWER',Nedge.outputs[0],3.7),3.7)),out,0)
water,out=mat('Water');g=node('BsdfGlass');plug(1.333,g,'IOR');plug((.66,.86,.92,1),g,0);plug(.042,g,'Roughness')
noise=node('TexNoise');plug(node('NewGeometry').outputs['Position'],noise,0);plug(6,noise,'Scale');plug(4,noise,'Detail')
plug(bump(noise.outputs[0],.27,.032),g,'Normal');plug(g.outputs[0],out,0)
P=[np.asarray(p) for p in json.load(open('work/cells.json'))]
event=np.load('work/events.npz');release=event['release'];centers=event['c']
def teeth(p):
    pts=[]
    for a,z in zip(p,np.roll(p,-1,axis=0)):
        v=z-a
        mid=(a+z)*.5
        # The adjoining cell traverses the same edge in reverse.
        direction=1 if tuple(a)<tuple(z) else -1
        length=np.linalg.norm(v)
        div=1 if length<.16 else 5
        for k in range(div):
            u=k/div
            Q=a+u*v
            jiggle=sin(317*Q[0]+142*Q[1])*cos(37*Q[0]-63*Q[1])
            pts.append(Q+np.array([-v[1],v[0]])*direction*jiggle*.096*sin(pi*u))
    return np.array(pts)
faceCell=[]
def plates():
    v=[];ids=[];fs=[];mi=[]
    for j,(poly,c) in enumerate(zip(P,centers)):
        poly=teeth(poly)
        k=len(v);n=len(poly);faceCell.extend([j]*(n+2))
        v.extend([(a,b,z) for z in [0,-.075-.043*(.5+.5*sin(j*167))] for a,b in poly-c])
        ids.extend([j]*(2*n))
        fs.extend([tuple(range(k,k+n)),tuple(reversed(range(k+n,k+n*2)))]);mi.extend([0,2])
        for i in range(n):
            l=(i+1)%n;fs.append((k+i,k+n+i,k+n+l,k+l));mi.append(1)
    transparent,out=mat('Sole');plug(node('BsdfTransparent').outputs[0],out,0)
    return mesh('Lattice',v,fs,[broken,edge,broken,ice,transparent],ids=mi),np.array(v),np.array(ids)
broken,out=mat('Clear rind')
g=node('BsdfGlass');plug(1.31,g,'IOR');plug(.013,g,'Roughness');plug((.85,.96,1,1),g,0)
T=node('NewGeometry').outputs['Position']
n=node('TexNoise');plug(T,n,0);plug(6.7,n,'Scale');plug(5,n,'Detail')
plug(bump(n.outputs[0],.29,.012),g,'Normal')
q=node('BsdfPrincipled');plug((.4,.61,.72,1),q,0);plug(.22,q,'Roughness')
plug(blend(g.outputs[0],q.outputs[0],mathop('ADD',.025,tex('frost',T,.099))),out,0)
lattice,V,ind=plates()
faceCell=np.asarray(faceCell);matIds=np.empty(len(faceCell),dtype='i');lattice.data.polygons.foreach_get('material_index',matIds)
bevel=lattice.modifiers.new('Rime','BEVEL');bevel.width=.002;bevel.segments=1;bevel.limit_method='ANGLE'
flat=plane('Winter',-24,24,-6,42,0,ice)
for x,X,y,Y in [(-200,-24,-200,200),(24,200,-200,200),(-24,24,-200,-6),(-24,24,42,200)]:plane('Shelf',x,X,y,Y,0,ice)
def lake():
    G=385
    yy,xx=np.mgrid[3:35:complex(G),-16:16:complex(G)]
    v=np.stack([xx,yy,xx*0],axis=2).reshape(-1,3)
    fs=[(j,j+1,j+1+G,j+G) for j in range(G*(G-1)) if j%G<G-1]
    return mesh('Swell',v,fs,[water],smooth=True),v
swells,LV=lake()
def particles(name,xyz,r,material,vel=None,parent=None):
    v=np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1],[0,0,-1]])
    vs=xyz[:,None,:]+v[None,:,:]*np.asarray(r).reshape(-1,1,1)
    if vel is not None:
        vs[:,4,:]+=vel*.006;vs[:,5,:]-=vel*.006
    F=np.array([(k,(k+1)%4,4) for k in range(4)]+[((k+1)%4,k,5) for k in range(4)])
    fs=F[None,:,:]+np.arange(len(xyz))[:,None,None]*6
    return mesh(name,vs.reshape(-1,3),fs.reshape(-1,3),[material],parent=parent,smooth=True)
spray=None
def update(f):
    global spray,sheet
    if f<277 and sheet:
        me=sheet.data;b.data.objects.remove(sheet,do_unlink=True);b.data.meshes.remove(me);sheet=None
    t=f/30
    sc.frame_set(f)
    details(t)
    if f>260:awake(t)
    for i,a,h,l in fades:
        power=(1-ease((t-7.82-i*.091)/.14)) if i>=0 else (1-ease((t-7.88)/.17)+ease((t-10.86)/1.41))
        a.default_value=power*(4.25 if i>=0 else 5)
        if h:h.default_value=power*1.6;l.default_value=power*1.6
    cracked=f>=277
    lattice.hide_render=not cracked;flat.hide_render=cracked;swells.hide_render=not cracked
    if spray:
        me=spray.data;b.data.objects.remove(spray,do_unlink=True);b.data.meshes.remove(me);spray=None
    if cracked:
        with np.load('work/%04d.npz'%f) as sim:
            lattice.data.polygons.foreach_set('material_index',np.where(t>=release[faceCell],matIds,np.where(matIds==0,3,4)).astype('i'))
            v=V*(1-.012*np.clip((t-release[ind])/.06,0,1)[:,None])
            v=sim['pos'][ind]+np.einsum('ijk,ik->ij',sim['R'][ind],v)
            lattice.data.vertices.foreach_set('co',v.ravel().astype('f'));lattice.data.update()
            bp,bv,br=flow(f,sim)
            sp,rad,sv=sim['sp'],sim['rad'],sim['sv']
            if f>=288:
                with np.load('work/r%04d.npz'%f) as runoff:
                    sp=np.vstack((sp,runoff['p'][::2]));rad=np.hstack((rad,.49*runoff['r'][::2]));sv=np.vstack((sv,runoff['v'][::2]*1.7))
            sp=np.vstack((sp,bp));rad=np.hstack((rad,br));sv=np.vstack((sv,bv))
            if len(sp):spray=particles('Plume',sp,rad,splash,sv)
if Path('src/hero.py').exists():exec(Path('src/hero.py').read_text())
exec(Path('src/reflection.py').read_text())
exec(Path('src/detail.py').read_text())
liquidFrames=[f for f in range(285,429) if Path('work/l%04d.npz'%f).exists()]
exec(Path('src/sea.py').read_text())
exec(Path('src/spires.py').read_text())
exec(Path('src/orrery.py').read_text())
exec(Path('src/atmosphere.py').read_text())
if args[2]=='pack':
    exec(Path('src/pack.py').read_text())
    args=args[:2]
print('Ready',flush=True)
for f in (range(N) if args[2:]==['all'] else map(int,args[2:])):
    output=Path(('frames/' if args[2]=='all' else 'work/test')+'%04d.exr'%f)
    if args[2]=='all' and output.exists():continue
    start=time.time()
    update(f)
    rr.filepath=str(output.absolute())+'.part.exr'
    b.ops.render.render(write_still=True)
    os.replace(rr.filepath,output)
    seconds=time.time()-start
    print('FINISHED',f,round(seconds,3),flush=True)
    with open('work/times.csv','a') as log:print(time.time(),W,cy.samples,output,seconds,sep=',',file=log)
