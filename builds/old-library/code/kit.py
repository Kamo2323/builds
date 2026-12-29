"""Shared mesh writer and plain finishes. Every part imports it."""
from math import sin, cos, tau, hypot, atan2

PAINTED = ('bone', 'straw', 'sage', 'rose', 'mist')


class Geometry:
    """Flush moderately sized chunks into Blender so 10k books need few objects."""
    def __init__(self, grey, submit):
        self.grey = grey
        self.submit = submit
        self.label, self.part = 'Shell', None
        self.verts, self.faces, self.keys = [], [], []
        self.space()

    def space(self, origin=(0,0,0), u=(1,0), v=(0,1)):
        self.origin, self.u, self.v = origin,u,v
        self.flip = u[0]*v[1] < u[1]*v[0]

    def at(self,x,y,z):
        a,b,c = self.origin
        return (a+x*self.u[0]+y*self.v[0], b+x*self.u[1]+y*self.v[1], c+z)

    def chunk(self, name):
        if self.faces:
            self.submit(self.label,self.verts,self.faces,self.keys,self.part)
            self.verts, self.faces, self.keys = [], [], []
        self.label = name

    def use(self, part):
        """Start a part. Its material names are its own, so two parts may both have an 'oak'."""
        self.chunk(part.__name__)
        self.part = part
        self.space()

    def add(self, key, verts, faces):
        if len(self.faces) > 28000:
            self.chunk(self.label)
        start = len(self.verts)
        self.verts.extend(self.at(*v) for v in verts)
        for f in faces:
            if self.flip:
                f = f[::-1]
            self.faces.append(tuple(i+start for i in f))
            self.keys.append(key)

    def prism(self, key, bottom, top):
        n = len(bottom)
        self.add(key, bottom+top, [tuple(reversed(range(n))),tuple(range(n,2*n))]+
                 [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])

    def box(self,key,x,y,z,w,d,h,tilt=0,lean=0):
        b = [(x+dx,y+dy,z-h/2+tilt*dy)
             for dx,dy in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
        self.prism(key,b,[(px+lean,py,pz+h) for px,py,pz in b])

    def rod(self,key,p,q,r,r2=None,n=8):
        if r2 is None:
            r2 = r
        x,y,z = (b-a for a,b in zip(p,q))
        l = hypot(x,y,z)
        if l < 1e-7:
            return
        a = atan2(y,x)
        u = (-sin(a),cos(a),0)
        v = (-z*cos(a)/l,-z*sin(a)/l,hypot(x,y)/l)
        ring = [tuple(cos(t*tau/n)*i+sin(t*tau/n)*j for i,j in zip(u,v)) for t in range(n)]
        def profile(c,radius):
            return [tuple(o+radius*w for o,w in zip(c,s)) for s in ring]
        self.prism(key,profile(p,r),profile(q,r2))

    def face(self,key,xz,y,d):
        # A polygon ordered counterclockwise in the x,z plane faces -Y.
        self.prism(key, [(x,y+d/2,z) for x,z in xz],[(x,y-d/2,z) for x,z in xz])

    def bar(self,key,x,z,x2,z2,y,w,d):
        dx,dz = x2-x,z2-z
        f = w*.5 / hypot(dx,dz)
        a,b = -dz*f,dx*f
        self.face(key,[(x-a,z-b),(x2-a,z2-b),(x2+a,z2+b),(x+a,z+b)],y,d)


def blender_writer(grey):
    import bpy
    materials = {}
    def submit(name,verts,faces,keys,part):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        slots = {}
        for key in dict.fromkeys(keys):
            if (part,key) not in materials:
                materials[part,key] = part.finish(key,grey)
            slots[key] = len(slots)
            mesh.materials.append(materials[part,key])
        mesh.polygons.foreach_set('material_index',[slots[k] for k in keys])
        mesh.update()
        ob = bpy.data.objects.new('Hall | '+name,mesh)
        ob['part'] = part.__name__
        bpy.context.scene.collection.objects.link(ob)
    return submit


def timber(key, rgb, rough):
    """Photographed oak grain on every timber, laid along the longer way of the work."""
    from pathlib import Path
    from shade import Shade
    s = Shade('Hall | '+key)
    s.mat.diffuse_color = (*rgb,1)
    p = s.node('NewGeometry').outputs['Position']
    folder = Path(__file__).resolve().parent/'assets'/'oak'
    xyz = s.node('SeparateXYZ')
    s.plug(xyz,0,p)
    x,y,z = xyz.outputs
    flat = s.node('CombineXYZ')
    if key.startswith('floor'):
        n = int(key[5:])
        s.plug(flat,0,s.line(y,.55,.37*n))
        s.plug(flat,1,s.line(x,.55,.61*n))
    else:
        # Rails run level along both walls, so x+y follows them. Height crosses the grain.
        s.plug(flat,0,s.mul(s.add(x,y),.62))
        s.plug(flat,1,s.add(s.mul(z,.62),s.mul(s.op('SUBTRACT',x,y),.21)))
    uv = flat.outputs[0]
    luma = s.node('RGBToBW')
    s.plug(luma,0,s.photo(folder/'diff.jpg',uv,True))
    figure = s.op('MINIMUM',s.op('MAXIMUM',s.line(luma.outputs[0],2.6,-.72),.40),1.45)
    tint = s.tone((*rgb,1.),figure)
    broad = s.noise(p,1.7,5.,.62,.3)
    tint = s.tone(tint,s.smooth(broad,.28,.74,.70,1.24))
    dirt = s.smooth(s.noise(p,7.5,5.,.64,.5),.54,.74)
    tint = s.tone(tint,s.line(dirt,-.30,1.))
    wax = s.noise(p,3.4,4.,.6)
    # Fine streaks along the grain, dirt that no brush reaches, corners rubbed pale.
    threads = s.noise(s.stretch(uv,(5.,310.,1.)),1.,5.,.72,.3)
    tint = s.tone(tint,s.smooth(threads,.32,.68,.62,1.30))
    if not key.startswith('floor'):
        crease = s.node('AmbientOcclusion',samples=3,only_local=False)
        s.plug(crease,'Distance',.11)
        tint = s.tone(tint,s.smooth(crease.outputs['AO'],.25,.85,.42,1.))
        corner = s.node('AmbientOcclusion',samples=3,inside=True,only_local=True)
        s.plug(corner,'Distance',.014)
        worn = s.mul(s.smooth(corner.outputs['AO'],.52,.82,1.,0.),s.smooth(s.noise(p,14.,5.,.68),.40,.62))
        tint = s.mix(tint,(.46,.31,.17,1.),s.mul(worn,.55))
    if key.startswith('floor'):
        gloss = s.add(s.line(s.photo(folder/'rough.jpg',uv),.22,.20),s.mul(s.line(wax,1.,-.5),.34))
        scuffs = s.smooth(s.noise(s.stretch(p,(46.,5.,1.)),1.,4.,.6),.60,.70)
        tint = s.mix(tint,(.42,.31,.21,1),s.mul(scuffs,.20))
        gloss = s.add(gloss,s.mul(scuffs,.14))
    else:
        gloss = s.add(s.line(s.photo(folder/'rough.jpg',uv),.25,rough-.17),s.mul(s.line(wax,1.,-.5),.22))
    grain = s.bump(luma.outputs[0],.0005,.5)
    grain = s.bump(broad,.004,.25,grain)
    grain = s.bump(threads,.0006,.5,grain)
    if not key.startswith('floor'):
        soft = s.node('Bevel',samples=3)
        s.plug(soft,'Radius',.0035)
        s.plug(soft,'Normal',grain)
        grain = soft.outputs[0]
    return s.surface(s.principled(tint,gloss,grain,Specular_IOR_Level=.36))


def simple(key, spec, grey):
    """The plain fallback finish. spec is (linear rgb, grey value, roughness)."""
    import bpy
    rgb, value, rough = spec
    if grey:
        rgb = (value,)*3
    m = bpy.data.materials.new('Hall | '+key)
    m.diffuse_color = (*rgb,1)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    wire = m.node_tree.links.new
    def node(t):
        return nodes.new('ShaderNode'+t)
    bs = nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*rgb,1)
    bs.inputs['Roughness'].default_value = .68 if grey else rough
    if key in ('pane','amber','aqua','moss','bulb'):
        tr = node('BsdfTransparent')
        tr.inputs[0].default_value = (*rgb,1)
        mix = node('MixShader')
        wire(mix.outputs[0], nodes.get('Material Output').inputs['Surface'])
        wire(tr.outputs[0], mix.inputs[1])
        if key == 'bulb':
            em = node('Emission')
            em.inputs['Color'].default_value = (*rgb,1)
            em.inputs['Strength'].default_value = 1.8 if grey else 14.
            wire(em.outputs[0], mix.inputs[2])
            wire(node('LightPath').outputs['Is Camera Ray'], mix.inputs[0])
        else:
            # Thin transparent panes transmit unblurred sun. The rippled
            # inward reflection is separate, avoiding refractive caustics.
            bs.inputs['Metallic'].default_value = 1.
            bs.inputs['Base Color'].default_value = (.86,.91,.94,1)
            bs.inputs['Roughness'].default_value = rough
            fres = node('Fresnel')
            wire(bs.outputs[0], mix.inputs[2])
            wire(fres.outputs[0], mix.inputs[0])
            if not grey:
                noise = node('TexNoise')
                noise.inputs['Scale'].default_value = 13.
                noise.inputs['Detail'].default_value = 1.5
                wire(node('NewGeometry').outputs['Position'],noise.inputs['Vector'])
                bump = node('Bump')
                wire(noise.outputs[0],bump.inputs['Height'])
                bump.inputs['Distance'].default_value = .0032
                wire(bump.outputs[0],bs.inputs['Normal'])
                wire(bump.outputs[0],fres.inputs['Normal'])
    elif not grey:
        if key in ('lead','brass','iron','gilt','solder'):
            bs.inputs['Metallic'].default_value = .81
        if key.startswith('floor'):
            bs.inputs['Specular IOR Level'].default_value=.31
        if key.startswith(('floor','beam')) or key in PAINTED or key in ('plaster','stone','oak','edge','burl'):
            scale = node('VectorMath')
            scale.operation = 'MULTIPLY'
            scale.inputs[1].default_value = (378,6.9,8) if key.startswith('floor') else (
                (3,3,3) if key in ('stone','plaster') else (7,7,7) if key in PAINTED else (6,34,41))
            wire(node('NewGeometry').outputs['Position'],scale.inputs[0])
            noise = node('TexNoise')
            noise.inputs['Scale'].default_value = 1.
            noise.inputs['Detail'].default_value = 4.
            wire(scale.outputs[0],noise.inputs['Vector'])
            ramp = node('ValToRGB')
            for e,k in zip(ramp.color_ramp.elements,(.68,1.32)):
                e.color = (*(c*k for c in rgb),1.)
            wire(noise.outputs[0],ramp.inputs[0])
            wire(ramp.outputs[0],bs.inputs['Base Color'])
            bump = node('Bump')
            bump.inputs['Distance'].default_value = .00024 if key.startswith('floor') else .00062
            wire(noise.outputs[0],bump.inputs['Height'])
            wire(bump.outputs[0],bs.inputs['Normal'])
    return m
