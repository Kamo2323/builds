"""Offline Bullet solve. Proxy dimensions are in local metres."""
import bpy, math, random, os, sys, json
from mathutils import Vector, Euler
import numpy as np
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,root)
from blender.common import ROOF_FAIL,ROOF_CRACK,WALL_FAIL
wall='wall' in sys.argv
s=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=24
s.frame_start,s.frame_end=(20,80) if wall else (20,144)
s.frame_set(s.frame_start)
rng=random.Random(137)
u=rng.uniform
spec=[]
bodies=[]
active=[]
def part(kind,p,size,t=None,rot=(0,0,0),kick=(0,0,0),spin=(0,0,0),poly=None):
    if t:
        spec.append((kind,list(p),size,t,poly))
    import bmesh
    me=bpy.data.meshes.new(kind)
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    bm.to_mesh(me)
    bm.free()
    o=bpy.data.objects.new(kind,me)
    s.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o
    o.location=p
    o.rotation_euler=rot
    o.scale=size
    bodies.append((o,kind,size,t,kick,spin))
    if t: active.append(o)

if not wall:
    part('floor',(0,3,.19),(15,30,.5))
    for sign in (-1,1):
        part('walk',(sign*2.45,3,.54),(1.70,25,.5))
        part('wall',(sign*3.55,3,3),(.50,26,8))
    # A scarf tears near the central support. Post feet stay in the sockets.
    for i,y in enumerate((1.6,4.6,7.6)):
        part('stump',(-1.75,y,.58),(.20,.20,.46))
        part('post',(-1.75,y,1.96),(.19,.19,2.30),[53,48,62][i],kick=(.057,-.033,-.015),spin=(.027,.058,0))
    for a,b,t in [(-.4,1.57,55),(1.57,3.8,50),(3.8,5.25,48),(5.25,8,59)]:
        part('girder',(-1.75,(a+b)/2,3.233),(.22,b-a-.01,.24),t,kick=(.079,-.04,-.05),spin=(.036,0,-.02))
    ang=math.atan(.85/2.25)
    R=Euler((0,ang,0)).to_matrix()
    def roof(x,y,z):
        return Vector((-2.175,y,3.725))+R@Vector((x,0,z))
    def release(y): return 48+round(abs(y-4.45)*2.65)
    for i in range(13):
        y=-.34+i*.69
        for a,b in [(-1.16,.06),(.06,1.21)]:
            part('rafter',roof((a+b)/2,y,-.09),(b-a-.008,.119,.178),release(y)+(3 if a<0 else 0),(0,ang,0),(.044,-.022,-.024),(u(-.02,.02),.044,0))
    for i in range(5):
        x=-.94+i*.48
        for j in range(24):
            y=-.225+j*.35
            t=release(y)+4-i+rng.randrange(3)
            cut=rng.random()<.54
            for k in range(1+cut):
                part('shard' if cut else 'tegula',roof(x+(.24*k-.12 if cut else 0),y,.026),(.234 if cut else .472,.344,.046),t,(0,ang,0),(.025+i*.009,u(-.04,.01),-.018),(u(-.026,.03),u(.005,.046),u(-.022,.022)))
            part('imbrex',roof(x,y+.175,.094),(.472,.123,.082),t+1,(0,ang,0),(.052,u(-.052,.014),-.018),(u(-.06,.06),.024,.018))
    for i in range(15):
        for j in range(54):
            x=-1.09+i*.158
            y=-.316+j*.154
            t=release(y)+rng.randrange(1,8)
            if i==14 and 2.8<y<5.4: t=ROOF_CRACK+rng.randrange(0,10)
            part('load',roof(x,y,.23),(.145,.141,.161),t,(0,ang,0),(u(.015,.092),u(-.078,.027),u(-.022,.01)),(u(-.08,.08),.035,.04))
else:
    part('floor',(2.55,2.625,-.25),(6,6,.5))
    part('base',(2.15,3,.325),(.3,2.7,.65))
    part('pw2',(3.7,1.75,1.6),(2.8,.30,3.2))
    part('back',(3,5.45,1.6),(6,.4,3.2))
    part('side',(5.32,3,1.6),(.4,6,3.2))
    points=[(u(1.9,4.2),u(.65,3.2)) for _ in range(52)]
    for y,z in points:
        P=[(1.9,.65),(4.2,.65),(4.2,3.2),(1.9,3.2)]
        for Y,Z in points:
            if (Y,Z)==(y,z): continue
            def side(p): return (p[0]-(y+Y)/2)*(Y-y)+(p[1]-(z+Z)/2)*(Z-z)
            Q=[]
            for a,b in zip(P,P[1:]+P[:1]):
                d,e=side(a),side(b)
                if d<=0: Q.append(a)
                if (d<=0)!=(e<=0): Q.append(tuple(i+(j-i)*d/(d-e) for i,j in zip(a,b)))
            P=Q
        cy,cz=np.mean(P,axis=0).tolist()
        size=[.3]+[max(v)-min(v) for v in zip(*P)]
        part('plaster',(2.15,cy,cz),size,WALL_FAIL+round((3.2-cz)*2),kick=(.022+.026*cz,u(-.005,.005),-.006),spin=(u(-.008,.008),.024,u(-.006,.006)),poly=[(a-cy,b-cz) for a,b in P])
        o=bpy.context.object
        import bmesh
        bm=bmesh.new()
        vs=[bm.verts.new((x,(a-cy)*.995/size[1],(b-cz)*.995/size[2])) for x in (-.5,.5) for a,b in P]
        n=len(P)
        bm.faces.new(vs[:n][::-1]);bm.faces.new(vs[n:])
        for i in range(n):
            j=(i+1)%n
            bm.faces.new([vs[i],vs[j],vs[j+n],vs[i+n]])
        bm.to_mesh(o.data);bm.free()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.rigidbody.objects_add(type='ACTIVE')
world=s.rigidbody_world
world.point_cache.frame_end=s.frame_end
world.point_cache.frame_start=s.frame_start
world.point_cache.frame_end=s.frame_end
world.substeps_per_frame=8
world.solver_iterations=15
for o,k,size,t,kick,spin in bodies:
    rb=o.rigid_body
    rb.collision_shape='CONVEX_HULL' if wall and t else 'BOX'
    rb.use_margin=True
    rb.collision_margin=.001
    rb.friction=.74
    rb.restitution=.12
    if not t:
        rb.type='PASSIVE'
        continue
    if wall: t-=(WALL_FAIL-24)
    rb.mass=math.prod(size)*(500 if k in ('post','girder','rafter','load') else 1650)
    rb.angular_damping=.4
    rb.use_deactivation=True
    rb.kinematic=True
    rb.keyframe_insert('kinematic',frame=t)
    rb.kinematic=False
    rb.keyframe_insert('kinematic',frame=t+1)
    if k=='girder':
        o.keyframe_insert('location',frame=ROOF_CRACK-1)
        o.location.z-=.035
        o.keyframe_insert('location',frame=ROOF_CRACK+2)
    for prop in ['location','rotation_euler']:
        o.keyframe_insert(prop,frame=t-1)
    o.location+=Vector(kick)
    o.rotation_euler=tuple(a+b for a,b in zip(o.rotation_euler,spin))
    for prop in ['location','rotation_euler']: o.keyframe_insert(prop,frame=t)
print(s.frame_start,s.frame_end,world.point_cache.frame_start,world.point_cache.frame_end)
tracks=[]
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f)
    tracks.append([(*o.matrix_world.translation,*o.matrix_world.to_quaternion()) for o in active])
    if f%20==0: print('solve',f,tracks[-1][0][:3],flush=True)
os.makedirs(os.path.join(root,'fx','cache'),exist_ok=True)
data=np.array(tracks,dtype=np.float32)
print('range',data[-1,:,:3].min(0),data[-1,:,:3].max(0),data.shape)
np.savez_compressed(os.path.join(root,'fx','cache','wall' if wall else 'roof'),spec=json.dumps(spec),start=s.frame_start+((WALL_FAIL-24) if wall else 0),data=data)




