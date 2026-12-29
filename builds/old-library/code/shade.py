"""Small node toolkit shared by every material in the film. Needs Blender's bpy."""
import bpy


class Shade:
    """One material. Values may be numbers, colours or sockets everywhere."""
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.tree = self.mat.node_tree
        self.tree.nodes.clear()
        self.out = self.node('OutputMaterial')

    def node(self, label, **settings):
        n = self.tree.nodes.new('ShaderNode'+label)
        for key, value in settings.items():
            setattr(n, key, value)
        return n

    def plug(self, n, socket, value):
        if hasattr(value, 'is_output'):
            self.tree.links.new(value, n.inputs[socket])
        else:
            n.inputs[socket].default_value = value

    def surface(self, shader):
        self.plug(self.out, 'Surface', shader)
        return self.mat

    def op(self, kind, a, b=0., clamp=False):
        n = self.node('Math', operation=kind, use_clamp=clamp)
        self.plug(n, 0, a)
        self.plug(n, 1, b)
        return n.outputs[0]

    def add(self, a, b):
        return self.op('ADD', a, b)

    def mul(self, a, b):
        return self.op('MULTIPLY', a, b)

    def line(self, x, k, b, clip=False):
        return self.op('ADD', self.mul(x, k), b, clip)

    def smooth(self, x, low, high, a=0., b=1.):
        n = self.node('MapRange', interpolation_type='SMOOTHSTEP')
        for i, value in enumerate((x, low, high, a, b)):
            self.plug(n, i, value)
        return n.outputs[0]

    def mix(self, a, b, t, blend='MIX'):
        n = self.node('Mix', data_type='RGBA', blend_type=blend)
        for i, value in ((0, t), (6, a), (7, b)):
            self.plug(n, i, value)
        return n.outputs[2]

    def tone(self, colour, factor):
        """Multiply a colour by a grey factor."""
        return self.mix(colour, factor, 1., 'MULTIPLY')

    def stretch(self, p, by):
        n = self.node('VectorMath', operation='MULTIPLY')
        self.plug(n, 0, p)
        self.plug(n, 1, by)
        return n.outputs[0]

    def shift(self, p, by):
        n = self.node('VectorMath', operation='ADD')
        self.plug(n, 0, p)
        self.plug(n, 1, by)
        return n.outputs[0]

    def noise(self, p, scale, detail=3., rough=.6, distort=0., colour=False):
        n = self.node('TexNoise', noise_dimensions='3D')
        for key, value in (('Vector', p), ('Scale', scale), ('Detail', detail),
                           ('Roughness', rough), ('Distortion', distort)):
            self.plug(n, key, value)
        return n.outputs['Color'] if colour else n.outputs[0]

    def cells(self, p, scale, edge=False):
        n = self.node('TexVoronoi', voronoi_dimensions='3D' if not edge else '2D',
                      feature='DISTANCE_TO_EDGE' if edge else 'F1')
        self.plug(n, 'Vector', p)
        self.plug(n, 'Scale', scale)
        return n.outputs['Distance']

    def bump(self, height, distance, strength=1., normal=None):
        n = self.node('Bump')
        self.plug(n, 'Height', height)
        self.plug(n, 'Strength', strength)
        self.plug(n, 'Distance', abs(distance))
        n.invert = distance < 0
        if normal is not None:
            self.plug(n, 'Normal', normal)
        return n.outputs[0]

    def photo(self, path, p, colour=False):
        image = bpy.data.images.load(str(path), check_existing=True)
        if not colour:
            image.colorspace_settings.name = 'Non-Color'
        n = self.node('TexImage', image=image)
        self.plug(n, 'Vector', p)
        return n.outputs[0]

    def principled(self, colour, rough, normal=None, **extra):
        n = self.node('BsdfPrincipled')
        self.plug(n, 'Base Color', colour)
        self.plug(n, 'Roughness', rough)
        if normal is not None:
            self.plug(n, 'Normal', normal)
        for key, value in extra.items():
            self.plug(n, key.replace('_', ' '), value)
        return n.outputs[0]
