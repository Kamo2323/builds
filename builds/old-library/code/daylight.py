"""Natural daylight and practical desk bulbs. No interior fill."""
from math import atan, cos, pi, radians, sin
import bpy
from mathutils import Vector
import layout as L
from forms import put,box,mat

# The hall's sun. Up to TURN it lights the sill of the opening as before. In the hall it was 10 to 26 times as strong as
# the skylight, and oak, leather and paper all turned the same peach. It changes while the eye adapts. After that it drifts
# slowly, as behind thin cloud, and is strongest while the walker's shadow lies on the floor. Film frame, strength.
TURN = {'a':(80,116),'b':(74,106)}[L.WALK]         # film frames of the change. Version B brings the hall into view earlier. grade.py has the same.
HALL_SUN = ((TURN[0],5.5),(TURN[1],2.6),(230,2.5),(262,3.2),(284,5.2),(316,5.2),(384,2.2),(720,2.2))
SUN_COLOUR = ((1.,.83,.585),(1.,.87,.67))          # before and after the change

# A patch of the same low sun on the floating book alone: time on the clock of layout.py, strength in its middle.
# The bookcase in row 2 ends half a metre too high for the real sun, so this light doesn't see that case.
BEAM = ((17.1,0.),(18.,.13),(18.6,.17),(19.4,.30),(21.,.40),(23.2,.50))
BEAM_COLOUR = (1.,.85,.64)
BEAM_TURN = 28.         # degrees towards the camera. The true direction leaves the inner third of the plant page in shade.
BEAM_RADIUS = .24       # metres. The soft edge of the patch falls across the text page.
BEAM_FAR = 5.           # metres from the book to the light, so the rays are nearly parallel

def sky(scene,grey,test,bulbs):
    world=bpy.data.worlds.new('Late afternoon')
    scene.world=world
    world.use_nodes=True
    nodes=world.node_tree.nodes
    wire=world.node_tree.links.new
    bg=nodes.get('Background')
    bg.inputs['Strength'].default_value=2.05 if test else 2.35
    coord=nodes.new('ShaderNodeTexCoord')
    xyz=nodes.new('ShaderNodeSeparateXYZ')
    wire(coord.outputs['Normal'],xyz.inputs[0])
    remap=nodes.new('ShaderNodeMapRange')
    remap.inputs['From Min'].default_value=-1.
    wire(xyz.outputs['Z'],remap.inputs[0])
    ramp=nodes.new('ShaderNodeValToRGB')
    colors=ramp.color_ramp
    colors.interpolation='EASE'
    # World normals point back along the viewing ray.
    colors.elements[0].color=(.42,.62,.94,1)
    colors.elements[1].color=(.115,.118,.106,1)
    colors.elements.new(.485).color=(1.34,1.43,1.55,1) if test else (1.15,1.02,.84,1)
    colors.elements.new(.535).color=(.31,.32,.30,1)
    if not test:
        colors.elements.new(.36).color=(.50,.66,.98,1)
        colors.elements.new(.44).color=(.80,.86,.98,1)
    if grey:
        for pt in colors.elements:
            pt.color=(pt.color[1],)*3+(1,)
    wire(remap.outputs[0],ramp.inputs[0])
    sky_colour=ramp.outputs[0]
    if not grey and not test:
        # The air glows around a low sun, and thin cloud drifts across the blue.
        # World normals point back along the ray, so the sun direction is negated.
        toward=Vector(L.SUN).normalized()
        dot=nodes.new('ShaderNodeVectorMath')
        dot.operation='DOT_PRODUCT'
        wire(coord.outputs['Normal'],dot.inputs[0])
        dot.inputs[1].default_value=(-toward.x,-toward.y,-toward.z)
        def maths(kind,a,b):
            n=nodes.new('ShaderNodeMath')
            n.operation=kind
            for i,v in enumerate((a,b)):
                if hasattr(v,'is_output'): wire(v,n.inputs[i])
                else: n.inputs[i].default_value=v
            return n.outputs[0]
        def blend(a,b,t,kind='MIX'):
            n=nodes.new('ShaderNodeMix')
            n.data_type='RGBA'
            n.blend_type=kind
            for i,v in ((0,t),(6,a),(7,b)):
                if hasattr(v,'is_output'): wire(v,n.inputs[i])
                else: n.inputs[i].default_value=v
            return n.outputs[2]
        near=maths('MAXIMUM',dot.outputs['Value'],0.)
        wide=nodes.new('ShaderNodeVectorMath')
        wide.operation='MULTIPLY'
        wire(coord.outputs['Normal'],wide.inputs[0])
        wide.inputs[1].default_value=(2.1,2.1,7.5)
        puff=nodes.new('ShaderNodeTexNoise')
        wire(wide.outputs[0],puff.inputs['Vector'])
        for k,v in (('Scale',1.3),('Detail',6.),('Roughness',.6),('Distortion',.5)): puff.inputs[k].default_value=v
        cloud=nodes.new('ShaderNodeMapRange')
        cloud.interpolation_type='SMOOTHSTEP'
        wire(puff.outputs[0],cloud.inputs[0])
        for i,v in ((1,.46),(2,.70),(3,0.),(4,.72)): cloud.inputs[i].default_value=v
        sky_colour=blend(sky_colour,(1.18,1.08,.95,1),cloud.outputs[0])
        glow=maths('ADD',maths('MULTIPLY',maths('POWER',near,5.),.85),maths('MULTIPLY',maths('POWER',near,60.),2.4))
        sky_colour=blend(sky_colour,(1.35,.93,.55,1),glow,'ADD')
        # Shade is lit by the blue part of the sky. Without this, sun and shade have the same brown tone.
        sky_colour=blend(sky_colour,(.92,1.,1.14,1),1.,'MULTIPLY')
    wire(sky_colour,bg.inputs['Color'])
    d=bpy.data.lights.new('Sun at 0.533 degrees','SUN')
    d.angle=radians(.95)          # the sun is .533 degrees wide, and uneven old glass spreads it further
    d.energy=8.2 if test else 5.5
    d.color=(1.,1.,1.) if grey else (1.,.817,.615) if test else (1.,.83,.585)     # 16 degrees high, seen by a camera set for daylight
    sun=put('Low sun',d)
    sun.rotation_euler=Vector(L.TEST_SUN if test else L.SUN).to_track_quat('Z','Y').to_euler()
    if not test and not grey: over_time(d)
    if not test:
        # Old leaded glass and its dirt cost the hall most of the sun. Outdoors it is at full strength.
        yard=bpy.data.collections.new('Courtyard under the sun')
        for o in bpy.data.objects:
            if o.name.startswith('Hall | Courtyard'): yard.objects.link(o)
        if not len(yard.objects): raise RuntimeError('No courtyard objects for the outdoor sun')
        extra=bpy.data.lights.new('Sun outdoors','SUN')
        extra.angle=radians(.533)
        extra.energy=25.
        extra.color=(1.,.79,.53)
        open_air=put('Low sun outdoors',extra)
        open_air.rotation_euler=sun.rotation_euler
        open_air.light_linking.receiver_collection=yard
        if not grey: beam()
    if not test and not grey:
        portals()
        import air
        air.build(scene)
    for pos in bulbs:
        d=bpy.data.lights.new('Reading lamp','POINT')
        d.energy=1.     # a 40 watt bulb is weak beside daylight
        d.color=(1.,1.,1.) if grey else (1.,.70,.42)
        d.shadow_soft_size=.035
        put('Reading lamp',d).location=pos

def over_time(d):
    if not hasattr(d,'keyframe_insert'): return     # the stand-in for Blender in checks/
    for f in range(TURN[0],385,4):
        d.energy=L.sample(HALL_SUN,f)[0]
        d.color=tuple(L.mix(p,q,L.ease(f,*TURN)) for p,q in zip(*SUN_COLOUR))
        d.keyframe_insert(data_path='energy',frame=f)
        d.keyframe_insert(data_path='color',frame=f)

def beam():
    """The sun on the floating book. Without the book it does nothing, because a light with an empty group may light everything."""
    def top(o):
        while o.parent is not None: o=o.parent
        return o
    book=[o for o in bpy.data.objects if o.parent is not None and top(o).name.startswith('The herbal')]
    if not book or any(o.name.startswith('Sun on the herbal') for o in bpy.data.objects): return
    group=bpy.data.collections.new('The herbal in the sun')
    for o in book: group.objects.link(o)
    d=bpy.data.lights.new('Sun on the herbal','SPOT')
    d.shadow_soft_size=BEAM_FAR*radians(1.5)          # leaves and old glass soften the sun, so the shadow in the fold has no hard edge
    d.spot_size=2*atan(BEAM_RADIUS/BEAM_FAR)
    d.spot_blend=1.
    d.energy=0.
    d.color=BEAM_COLOUR
    sun=Vector(L.SUN).normalized()
    a=radians(-BEAM_TURN)
    toward=Vector((sun.x*cos(a)-sun.y*sin(a),sun.x*sin(a)+sun.y*cos(a),sun.z))
    o=put('Sun on the herbal',d)
    o.rotation_euler=toward.to_track_quat('Z','Y').to_euler()
    o.light_linking.receiver_collection=group
    o.light_linking.blocker_collection=group          # only the book itself casts shadows in this light
    if not hasattr(d,'keyframe_insert'): return
    first,last=(round(L.film_frame(t)) for t in (BEAM[0][0],25.))
    for f in range(first,last+4,4):
        t=L.clock(f)
        d.energy=L.sample(BEAM,t)[0]*4*pi*BEAM_FAR**2          # watts that give this strength at the book
        d.keyframe_insert(data_path='energy',frame=f)
        # The middle of the patch: first on the cover, then on the outer half of the page with the plant.
        x,y,z,_,_,turn=L.book(t)
        out=L.mix(.085,.115,L.ease(t,*L.OPEN))
        o.location=Vector((x+cos(radians(turn))*out,y+sin(radians(turn))*out,z))+toward*BEAM_FAR
        o.keyframe_insert(data_path='location',frame=f)

def portals():
    """One portal per wall. It tells the renderer that skylight only comes in through the windows, so the shade
    in the hall has less noise and noise removal has no reason to invent patterns there. It adds no light."""
    for name,wall in L.walls().items():
        (ox,oy,_),along,inward=wall['frame']
        lo=min(x-w/2 for x,w,n,sill in wall['openings'])-.15
        hi=max(x+w/2 for x,w,n,sill in wall['openings'])+.15
        low=min(sill for x,w,n,sill in wall['openings'])-.10
        top=L.opening(1.,name=='Apse')[0]+.10
        d=bpy.data.lights.new('Portal','AREA')
        d.shape='RECTANGLE'
        d.size,d.size_y=hi-lo,top-low
        if not hasattr(d,'cycles'): return     # the stand-in for Blender in checks/ has no Cycles settings
        d.cycles.is_portal=True
        o=put('Portal | '+name,d)
        mid=(lo+hi)/2
        # Just outside the glass, facing into the hall.
        o.location=(ox+along[0]*mid-inward[0]*.14,oy+along[1]*mid-inward[1]*.14,(low+top)/2)
        o.rotation_euler=Vector((*inward,0)).to_track_quat('-Z','Y').to_euler()
