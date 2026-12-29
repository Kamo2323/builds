"""Small scene primitives shared by the test room, body and hero."""
from math import cos,sin,tau
import bpy
from mathutils import Vector

def put(name,data,parent=None):
    obj=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent=parent
    return obj

def mat(name,rgb,rough=.6,metal=0.):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*rgb,1.)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    return m

def mesh(name,v,f,m,parent=None,smooth=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata(v,[],f)
    data.update()
    obj=put(name,data,parent)
    data.materials.append(m)
    if smooth:
        for poly in data.polygons: poly.use_smooth=True
    return obj

def box(name,p,size,m,parent=None,bev=0.):
    dx,dy,dz=(a*.5 for a in size)
    v=[(a*dx,b*dy,c*dz) for c in (-1,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=mesh(name,v,f,m,parent)
    o.location=p
    if bev:
        b=o.modifiers.new('Eased edges','BEVEL')
        b.width=bev
        b.segments=3
        b.harden_normals=True
    return o

def lathe(name,rings,m,parent=None,n=18):
    """Elliptical rings (z, radius x, radius y, centre x, centre y)."""
    v=[(x+rx*cos(tau*i/n),y+ry*sin(tau*i/n),z) for z,rx,ry,x,y in rings for i in range(n)]
    f=[(j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i) for j in range(0,len(v)-n,n) for i in range(n)]
    f.extend((tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))))
    return mesh(name,v,f,m,parent,True)

def aim(o,start,end):
    delta=Vector(end)-Vector(start)
    o.location=start
    o.rotation_mode='QUATERNION'
    o.rotation_quaternion=delta.to_track_quat('Z','Y')
    o.scale.z=delta.length

def stamp(o,frame,*props):
    if not props: props=('location','rotation_euler')
    for prop in props: o.keyframe_insert(data_path=prop,frame=frame)
