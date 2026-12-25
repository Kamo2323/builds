"""Shared preview scene: world, lights, cameras."""
import bpy, math, os
from mathutils import Matrix, Vector, Euler
HIP = dict(loc=(.150, -.170, -.320), rot=(6.0, 7.5, -12.))   # pitch up, yaw left, roll: degrees, relative to the camera

def cam_from_pose(loc, rot):
    """Rifle pose in glTF camera space (x right, y up, -z forward) -> camera matrix in Blender rifle space."""
    G = Matrix.Translation(loc)@Matrix.Rotation(math.radians(rot[1]), 4, 'Y')@Matrix.Rotation(math.radians(rot[0]), 4, 'X')@Matrix.Rotation(math.radians(rot[2]), 4, 'Z')
    # glTF rifle -> Blender rifle : (x,y,z)gltf = (x, z, -y)blender
    C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    return (G@C).inverted()

def setup(w=960, h=540, spp=48, world=True):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    c = sc.cycles; c.device = 'GPU'; c.samples = spp; c.use_denoising = True; c.denoiser = 'OPTIX'; c.use_adaptive_sampling = True
    c.max_bounces = 10; c.transmission_bounces = 10; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 6; c.caustics_refractive = False; c.caustics_reflective = False
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'
    W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True; nt = W.node_tree; N = nt.nodes; N.clear()
    out = N.new('ShaderNodeOutputWorld'); L = nt.links.new; tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs[0])
    env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'temp', 'rifle', 'env.hdr')))
    mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(200)); L(tc.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], env.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1; L(sep.outputs[2], mr.inputs[0])
    def ramp(st):
        r = N.new('ShaderNodeValToRGB'); c = r.color_ramp; c.elements[0].position = st[0][0]; c.elements[0].color = (*st[0][1], 1); c.elements[1].position = st[-1][0]; c.elements[1].color = (*st[-1][1], 1)
        for p, q in st[1:-1]: e = c.elements.new(p); e.color = (*q, 1)
        L(mr.outputs[0], r.inputs[0]); return r
    tint = ramp([(.30, (1.0, .22, .26)), (.47, (1.0, .72, .62)), (.56, (.85, 1.0, .95)), (.72, (.38, .95, 1.0)), (1, (.32, .92, 1.0))])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1; L(env.outputs[0], mul.inputs[6]); L(tint.outputs[0], mul.inputs[7])
    base = ramp([(.2, (.05, .010, .014)), (.5, (.10, .075, .070)), (.6, (.05, .15, .16)), (1, (.06, .36, .40))])
    ad = N.new('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; ad.inputs[0].default_value = 1; L(mul.outputs[2], ad.inputs[6]); L(base.outputs[0], ad.inputs[7])
    b1 = N.new('ShaderNodeBackground'); b1.inputs[1].default_value = 1.0; L(ad.outputs[2], b1.inputs[0])
    bd = ramp([(.25, (.035, .012, .020)), (.46, (.10, .045, .055)), (.52, (.13, .13, .12)), (.62, (.07, .16, .165)), (1, (.05, .20, .22))]); b2 = N.new('ShaderNodeBackground'); L(bd.outputs[0], b2.inputs[0])
    lp = N.new('ShaderNodeLightPath'); ms = N.new('ShaderNodeMixShader'); L(lp.outputs['Is Camera Ray'], ms.inputs[0]); L(b1.outputs[0], ms.inputs[1]); L(b2.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs[0])
    def sun(name, d, e, col, ang):
        l = bpy.data.lights.new(name, 'SUN'); l.energy = e; l.color = col; l.angle = math.radians(ang); o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
        o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler()
    sun('key', (-.75, .15, .95), 4.2, (1, .90, .74), 2.5); sun('rim', (.7, .8, .5), 1.3, (.55, .92, 1), 8)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .01; cam.data.sensor_fit = 'VERTICAL'
    return cam

def shoot(cam, path, M=None, fov=55, eye=None, at=None, res=None):
    sc = bpy.context.scene
    if res: sc.render.resolution_x, sc.render.resolution_y = res
    cam.data.angle_y = math.radians(fov)
    if M is None:
        d = Vector(eye)-Vector(at); M = Matrix.Translation(eye)@d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    cam.matrix_world = M; sc.render.filepath = path; bpy.ops.render.render(write_still=True)

SIMPLE = {'ceramic': ((.80, .77, .70), 0, .16), 'brass': ((.80, .55, .24), 1, .27), 'gauge': ((.80, .55, .24), 1, .27), 'gunmetal': ((.10, .105, .115), 1, .38), 'gunsteel': ((.42, .42, .43), 1, .32), 'rubber': ((.022, .022, .024), 0, .62),
          'enamel': ((.0, .105, .12), 0, .12), 'dial': ((.8, .78, .7), 0, .1), 'bore': ((.012, .012, .014), 0, .7), 'prong_glow': ((.02, .2, .2), 0, .3)}
def simple_mats():
    for n, (c, m, r) in SIMPLE.items():
        mt = bpy.data.materials.get(n)
        if not mt: continue
        mt.use_nodes = True; b = mt.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = m; b.inputs['Roughness'].default_value = r
        if n == 'prong_glow': b.inputs['Emission Color'].default_value = (.05, .9, .85, 1); b.inputs['Emission Strength'].default_value = 3
    glassy()

def glassy():
    for n, c, r, ior in (('glass', (.97, 1, .99), .02, 1.45), ('water', (.55, .93, .92), .0, 1.33), ('optic_glass', (.9, 1, .97), .0, 1.1)):
        mt = bpy.data.materials.get(n)
        if not mt: continue
        mt.use_nodes = True; b = mt.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['IOR'].default_value = ior; b.inputs['Transmission Weight'].default_value = 1
