"""A strict stand-in for the parts of bpy and mathutils this film uses.
It knows node names, socket names and enum values, and raises on anything else.
It proves that the scripts run through. It does not prove how a frame looks."""
import sys, types
from math import sqrt
from collections import Counter

IO = {  # node: (inputs, outputs, settable properties)
 'OutputMaterial':('Surface Volume Displacement Thickness','',''),
 'Attribute':('','Color|Vector|Fac|Alpha','attribute_name attribute_type'),
 'TexCoord':('','Generated|Normal|UV|Object|Camera|Window|Reflection',''),
 'NewGeometry':('','Position|Normal|Tangent|True Normal|Incoming|Parametric|Backfacing|Pointiness|Random Per Island',''),
 'ObjectInfo':('','Location|Color|Alpha|Object Index|Material Index|Random',''),
 'UVMap':('','UV','uv_map from_instancer'),
 'LightPath':('','Is Camera Ray|Is Shadow Ray|Is Diffuse Ray|Is Glossy Ray|Is Singular Ray|Is Reflection Ray|Is Transmission Ray|Ray Length|Ray Depth|Diffuse Depth|Glossy Depth|Transparent Depth|Transmission Depth',''),
 'Math':('Value|Value|Value','Value','operation use_clamp'),
 'VectorMath':('Vector|Vector|Vector|Scale','Vector|Value','operation'),
 'MapRange':('Value|From Min|From Max|To Min|To Max|Steps|Vector|From Min|From Max|To Min|To Max|Steps','Result|Vector','interpolation_type clamp data_type'),
 'Mix':('Factor|Factor|A|B|A|B|A|B','Result|Result|Result','data_type blend_type clamp_factor'),
 'TexNoise':('Vector|W|Scale|Detail|Roughness|Lacunarity|Offset|Gain|Distortion','Fac|Color','noise_dimensions noise_type normalize'),
 'TexVoronoi':('Vector|W|Scale|Detail|Roughness|Lacunarity|Smoothness|Exponent|Randomness','Distance|Color|Position|W|Radius','voronoi_dimensions feature distance'),
 'TexBrick':('Vector|Color1|Color2|Mortar|Scale|Mortar Size|Mortar Smooth|Bias|Brick Width|Row Height','Color|Fac','offset offset_frequency squash squash_frequency'),
 'TexImage':('Vector','Color|Alpha','image extension interpolation'),
 'Bump':('Strength|Distance|Filter Width|Height|Normal','Normal','invert'),
 'NormalMap':('Strength|Color','Normal','space uv_map'),
 'RGBToBW':('Color','Val',''), 'SeparateXYZ':('Vector','X|Y|Z',''), 'CombineXYZ':('X|Y|Z','Vector',''),
 'ValToRGB':('Fac','Color|Alpha',''), 'HueSaturation':('Hue|Saturation|Value|Fac|Color','Color',''),
 'Fresnel':('IOR|Normal','Fac',''), 'Emission':('Color|Strength','Emission',''),
 'BsdfTransparent':('Color','BSDF',''), 'BsdfTranslucent':('Color|Normal','BSDF',''),
 'BsdfGlass':('Color|Roughness|IOR|Normal|Thin Film Thickness|Thin Film IOR','BSDF','distribution'),
 'MixShader':('Fac|Shader|Shader','Shader',''),
 'BsdfPrincipled':('Base Color|Metallic|Roughness|IOR|Alpha|Normal|Diffuse Roughness|Subsurface Weight|Subsurface Radius|Subsurface Scale|Subsurface IOR|Subsurface Anisotropy|Specular IOR Level|Specular Tint|Anisotropic|Anisotropic Rotation|Tangent|Transmission Weight|Coat Weight|Coat Roughness|Coat IOR|Coat Tint|Coat Normal|Sheen Weight|Sheen Roughness|Sheen Tint|Emission Color|Emission Strength|Thin Film Thickness|Thin Film IOR','BSDF','distribution'),
 'Bevel':('Radius|Normal','Normal','samples'), 'AmbientOcclusion':('Color|Distance|Normal','Color|AO','samples inside only_local'),
 'Background':('Color|Strength','Background',''),
}
ENUM = {'operation':'ADD SUBTRACT MULTIPLY DIVIDE MAXIMUM MINIMUM SCALE DOT_PRODUCT POWER DISTANCE FRACT SINE ABSOLUTE'.split(),'interpolation_type':'LINEAR STEPPED SMOOTHSTEP SMOOTHERSTEP'.split(),
        'blend_type':'MIX MULTIPLY ADD'.split(),'feature':'F1 F2 SMOOTH_F1 DISTANCE_TO_EDGE N_SPHERE_RADIUS'.split(),
        'noise_dimensions':'1D 2D 3D 4D'.split(),'voronoi_dimensions':'1D 2D 3D 4D'.split(),'data_type':'FLOAT VECTOR RGBA'.split(),
        'space':'TANGENT OBJECT WORLD'.split(),'extension':'REPEAT EXTEND CLIP'.split()}
COLOURS = {'Color','Base Color','Color1','Color2','Mortar'}
tally = Counter()

class Socket:
    def __init__(s,node,name,output): s.node,s.name,s.links,s.linked=node,name,[],False; s._v=None; (setattr(s,'is_output',True) if output else None)
    @property
    def default_value(s): return s._v
    @default_value.setter
    def default_value(s,v):
        n = 1 if isinstance(v,(int,float)) else len(v)
        if s.node.kind=='Mix':     # sockets 6 and 7 are the colours, 4 and 5 the vectors, the rest are numbers
            k=next(k for k,q in enumerate(s.node.inputs) if q is s); want=4 if k>5 else 3 if k in (4,5) else 1
            assert n==want,('Mix input',k,'wants',want,'values',v)
        else:
            if s.name in COLOURS: assert n==4,(s.node.kind,s.name,v)
            elif s.name in ('Vector','Normal'): assert n==3,(s.node.kind,s.name,v)
            else: assert n==1,(s.node.kind,s.name,v)
        s._v = v
class Sockets(list):
    def __getitem__(s,k):
        if isinstance(k,str):
            for q in s:
                if q.name==k: return q
            raise KeyError((s.owner,k,[q.name for q in s]))
        return list.__getitem__(s,k)
class Ramp:
    def __init__(s): s.interpolation='LINEAR'; s.elements=Elements([Stop(0.),Stop(1.)])
class Stop:
    def __init__(s,p): s.position,s.color=p,(0,0,0,1)
class Elements(list):
    def new(s,p): q=Stop(p); s.append(q); s.sort(key=lambda e:e.position); return q
class Node:
    def __init__(s,kind):
        if kind not in IO: raise KeyError('unknown node '+kind)
        i,o,p = IO[kind]; d=s.__dict__; d['kind']=kind; d['allowed']=set(p.split())|{'location','name','label'}
        cut=lambda q:[k for k in (q.split('|') if '|' in q or kind!='OutputMaterial' else q.split()) if k]
        d['inputs']=Sockets(Socket(s,n,False) for n in cut(i)); d['outputs']=Sockets(Socket(s,n,True) for n in cut(o))
        s.inputs.owner=s.outputs.owner=kind
        if kind=='ValToRGB': d['color_ramp']=Ramp()
        tally[kind]+=1
    def __setattr__(s,k,v):
        assert k in s.allowed,(s.kind,k)
        if k in ENUM: assert v in ENUM[k],(s.kind,k,v)
        s.__dict__[k]=v
class Nodes(list):
    def new(s,t): assert t.startswith('ShaderNode'),t; n=Node(t[10:]); s.append(n); return n
    def get(s,name):
        want={'Principled BSDF':'BsdfPrincipled','Material Output':'OutputMaterial','Background':'Background'}[name]
        return next(n for n in s if n.kind==want)
class Links:
    def new(s,a,b):
        assert hasattr(a,'is_output') and not hasattr(b,'is_output'),(a.name,b.name)
        sh=lambda q:q.name in ('BSDF','Shader','Surface','Emission')
        assert sh(a)==sh(b),(a.node.kind,a.name,b.node.kind,b.name)
        b.links=[types.SimpleNamespace(from_node=a.node)]; b.source=a
class Tree:
    def __init__(s): s.nodes=Nodes(); s.links=Links()
class Material:
    def __init__(s,name): s.name=name; s.node_tree=None; s.diffuse_color=(1,)*4; s._u=False
    use_nodes=property(lambda s:s._u,lambda s,v:s.start())
    def start(s):
        s._u=True; s.node_tree=Tree(); s.node_tree.nodes.new('ShaderNodeBsdfPrincipled'); s.node_tree.nodes.new('ShaderNodeOutputMaterial')
        n=s.node_tree.nodes; s.node_tree.links.new(n[0].outputs[0],n[1].inputs[0])
class Bag(list):
    def __init__(s,make): s.make=make
    def new(s,*a,**k): q=s.make(*a,**k); s.append(q); return q
    def load(s,path,check_existing=False): return types.SimpleNamespace(path=path,colorspace_settings=types.SimpleNamespace(name='sRGB'))
WIDE={'co':3,'uv':2,'vector':3,'color':4}
class Many(list):
    strict=False
    def add(s,n): s.extend([None]*int(n)); s.strict=True
    def foreach_set(s,name,vals):
        if s.strict: assert len(vals)==len(s)*WIDE.get(name,1),(name,len(vals),len(s))
        s.last=(name,len(vals))
def filled(n): m=Many(); m.add(n); return m
class Mesh:
    def __init__(s,name):
        s.name=name; s.materials=[]; s.shape_keys=None; s.polygons=Many(); s.loops=Many(); s.vertices=Many()
        s.uv_layers=Bag(lambda name:types.SimpleNamespace(data=Many(types.SimpleNamespace(uv=None) for _ in s.loops)))
        s.attributes=Bag(lambda name,kind,domain:types.SimpleNamespace(data=filled(len({'POINT':s.vertices,'FACE':s.polygons,'CORNER':s.loops}[domain]))))
    def from_pydata(s,v,e,f):
        s.vertices=[tuple(p) for p in v]; n=len(s.vertices)
        for q in f:
            assert 0<=min(q) and max(q)<n and len(set(q))==len(q),(s.name,q,n)
            s.polygons.append(types.SimpleNamespace(vertices=q,use_smooth=False)); base=len(s.loops); s.loops.extend([types.SimpleNamespace(vertex_index=i,index=base+k) for k,i in enumerate(q)])
        tally['mesh faces']+=len(s.polygons)
    def update(s,calc_edges=False): pass
class Key:
    def __init__(s,o,name): s.o,s.name,s.value,s.frames=o,name,0.,[]; s.data=Many()
    def keyframe_insert(s,data_path,frame): assert data_path=='value'; s.frames.append((round(frame,4),s.value))
class Object:
    def __init__(s,name,data):
        s.name,s.data,s.parent,s.visible_camera,s.rotation_mode=name,data,None,True,'XYZ'
        s.location,s.rotation_euler,s.scale,s.rotation_quaternion=Vec((0,0,0)),Vec((0,0,0)),Vec((1,1,1)),Quat((1,0,0,0)); s.modifiers=Bag(lambda n,t:types.SimpleNamespace())
        s.keys=[]; s.light_linking=types.SimpleNamespace(receiver_collection=None,blocker_collection=None)
    def __setattr__(s,k,v):
        if k in ('location','rotation_euler','scale'): v=Vec(v)
        s.__dict__[k]=v
    def __setitem__(s,k,v): s.__dict__.setdefault('_props',{})[k]=v
    def get(s,k,default=None): return s.__dict__.get('_props',{}).get(k,default)
    def shape_key_add(s,name,from_mix=True):
        k=Key(s,name); s.keys.append(k)
        curves=types.SimpleNamespace(fcurves=[])
        s.data.shape_keys=types.SimpleNamespace(key_blocks=s.keys,animation_data=types.SimpleNamespace(action=types.SimpleNamespace(layers=[types.SimpleNamespace(strips=[types.SimpleNamespace(channelbags=[curves])])])))
        return k
    def keyframe_insert(s,data_path,frame): assert hasattr(s,data_path),data_path; tally['object keys']+=1
class Vec:
    def __init__(s,v): s.v=[float(q) for q in v]
    x=property(lambda s:s.v[0],lambda s,a:s.v.__setitem__(0,a)); y=property(lambda s:s.v[1],lambda s,a:s.v.__setitem__(1,a)); z=property(lambda s:s.v[2],lambda s,a:s.v.__setitem__(2,a))
    def __iter__(s): return iter(s.v)
    def __len__(s): return len(s.v)
    def __add__(s,o): return Vec(a+b for a,b in zip(s,o))
    def __sub__(s,o): return Vec(a-b for a,b in zip(s,o))
    def __mul__(s,k): return Vec(a*k for a in s)
    __rmul__=__mul__
    def dot(s,o): return sum(a*b for a,b in zip(s,o))
    length_squared=property(lambda s:s.dot(s)); length=property(lambda s:sqrt(s.dot(s)))
    def normalized(s): return s*(1/s.length)
    def to_track_quat(s,a,b): return Quat((1,0,0,0))
class Quat(Vec):
    def __init__(s,a,b=None): Vec.__init__(s,a if b is None else (1,0,0,0))
    def dot(s,o): return sum(a*b for a,b in zip(s,o))
    def negate(s): s.v=[-q for q in s.v]
    def copy(s): return Quat(s.v)
    def __matmul__(s,o): return s
    def to_euler(s): return Vec((0,0,0))

class Matrix:
    """Only what the scripts call. It checks the arguments and does no arithmetic."""
    @staticmethod
    def Translation(v): assert len(v)==3,v; return Matrix()
    @staticmethod
    def Rotation(a,n,axis): assert n in (2,3,4) and (axis in ('X','Y','Z') or len(axis)==3),(n,axis); float(a); return Matrix()
    @staticmethod
    def Scale(k,n): assert n in (2,3,4),n; float(k); return Matrix()
    def __matmul__(s,o): assert isinstance(o,(Matrix,Vec)),o; return o if isinstance(o,Vec) else Matrix()

bpy=types.ModuleType('bpy'); linked=types.SimpleNamespace(link=lambda o:tally.update(objects=1))
scene=types.SimpleNamespace(collection=types.SimpleNamespace(objects=linked,children=linked),world=None,objects=[])
def world(name): w=Material(name); w.start=lambda:None; w.node_tree=Tree(); w.node_tree.nodes.new('ShaderNodeBackground'); return w
class Group(list):
    def link(s,o): s.append(o); tally.update(objects=1)
def group(name): return types.SimpleNamespace(name=name,objects=Group())
bpy.data=types.SimpleNamespace(materials=Bag(Material),meshes=Bag(Mesh),objects=Bag(Object),images=Bag(None),worlds=Bag(world),
    lights=Bag(lambda n,t:types.SimpleNamespace(name=n,type=t)),collections=Bag(group))
bpy.context=types.SimpleNamespace(scene=scene)
mathutils=types.ModuleType('mathutils'); mathutils.Vector=Vec; mathutils.Quaternion=Quat; mathutils.Matrix=Matrix
sys.modules['bpy']=bpy; sys.modules['mathutils']=mathutils
def reached(material):
    """Nodes that feed the output. A finish with loose ends has a wiring mistake."""
    seen=set()
    def walk(n):
        if id(n) in seen: return
        seen.add(id(n))
        for i in n.inputs:
            for l in i.links: walk(l.from_node)
    walk(material.node_tree.nodes.get('Material Output')); return len(seen)
