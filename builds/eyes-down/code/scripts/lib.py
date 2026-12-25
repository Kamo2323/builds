"""Mesh and material helpers used by every build script."""
import math
import random

import bpy
from mathutils import Matrix, Vector

import config as C

V = Vector


# ------------------------------------------------------------------ objects / collections
def collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def new_obj(name, data, col, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None):
    ob = bpy.data.objects.new(name, data)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    if parent is not None:
        ob.parent = parent
    return ob


def empty(name, col, loc=(0, 0, 0), parent=None):
    return new_obj(name, None, col, loc=loc, parent=parent)


# ------------------------------------------------------------------ mesh builder
class Mesh:
    """Accumulates geometry with per-face material slots and UVs, then makes one mesh."""

    def __init__(self):
        self.v = []
        self.f = []
        self.uv = []
        self.m = []
        self.s = []
        self.mats = []

    def slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def face(self, pts, mat, uvs=None, smooth=False):
        i0 = len(self.v)
        self.v.extend(tuple(p) for p in pts)
        n = len(pts)
        self.f.append(tuple(range(i0, i0 + n)))
        if uvs is None:
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)][:n] if n <= 4 else [(0, 0)] * n
        self.uv.append(uvs)
        self.m.append(self.slot(mat))
        self.s.append(smooth)

    def grid(self, rows, mat, close_u=False, smooth=True, uv_scale=(1.0, 1.0), flip=False):
        """rows[j][i] -> point. Shares vertices so smooth shading works."""
        nj, ni = len(rows), len(rows[0])
        base = len(self.v)
        for row in rows:
            self.v.extend(tuple(p) for p in row)
        slot = self.slot(mat)
        iu = ni if close_u else ni - 1
        for j in range(nj - 1):
            for i in range(iu):
                a = base + j * ni + i
                b = base + j * ni + (i + 1) % ni
                c = base + (j + 1) * ni + (i + 1) % ni
                d = base + (j + 1) * ni + i
                idx = (a, d, c, b) if flip else (a, b, c, d)
                u0, u1 = i / iu * uv_scale[0], (i + 1) / iu * uv_scale[0]
                v0, v1 = j / (nj - 1) * uv_scale[1], (j + 1) / (nj - 1) * uv_scale[1]
                uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)] if flip else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                self.f.append(idx)
                self.uv.append(uvs)
                self.m.append(slot)
                self.s.append(smooth)

    def box(self, cx, cy, cz, sx, sy, sz, mat, rot=None, skip=()):
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        p = [V((x, y, z)) for z in (-hz, hz) for y in (-hy, hy) for x in (-hx, hx)]
        if rot is not None:
            p = [rot @ q for q in p]
        c = V((cx, cy, cz))
        p = [q + c for q in p]
        faces = {"-z": (0, 2, 3, 1), "+z": (4, 5, 7, 6), "-y": (0, 1, 5, 4), "+y": (2, 6, 7, 3),
                 "-x": (0, 4, 6, 2), "+x": (1, 3, 7, 5)}
        dims = {"-z": (sx, sy), "+z": (sx, sy), "-y": (sx, sz), "+y": (sx, sz), "-x": (sy, sz), "+x": (sy, sz)}
        for k, idx in faces.items():
            if k in skip:
                continue
            du, dv = dims[k]
            self.face([p[i] for i in idx], mat, [(0, 0), (du, 0), (du, dv), (0, dv)])

    def beam(self, p0, p1, w, mat, h=None):
        """Square-section strut between two points."""
        p0, p1 = V(p0), V(p1)
        d = p1 - p0
        length = d.length
        if length < 1e-4:
            return
        rot = d.to_track_quat("X", "Z").to_matrix()
        mid = (p0 + p1) / 2
        self.box(mid.x, mid.y, mid.z, length, w, h or w, mat, rot=rot)

    def tube(self, pts, radius, mat, seg=10, caps=True):
        """Tube along a polyline; radius may be a number or a function of 0..1."""
        pts = [V(p) for p in pts]
        n = len(pts)
        rad = radius if callable(radius) else (lambda s: radius)
        rows = []
        prev_side = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            ref = V((0, 0, 1)) if abs(t.z) < 0.95 else V((1, 0, 0))
            side = t.cross(ref).normalized()
            if prev_side is not None and side.dot(prev_side) < 0:
                side = -side
            prev_side = side
            up = side.cross(t).normalized()
            r = rad(i / max(1, n - 1))
            rows.append([p + (side * math.cos(a) + up * math.sin(a)) * r
                         for a in (2 * math.pi * k / seg for k in range(seg))])
        self.grid(rows, mat, close_u=True, smooth=True, flip=True)
        if caps:
            self.face(rows[0], mat, smooth=False)
            self.face(rows[-1][::-1], mat, smooth=False)

    def sphere(self, c, r, mat, nu=16, nv=10, scale=(1, 1, 1)):
        c = V(c)
        rows = []
        for j in range(nv + 1):
            el = -math.pi / 2 + math.pi * j / nv
            rows.append([c + V((r * scale[0] * math.cos(el) * math.cos(a),
                                r * scale[1] * math.cos(el) * math.sin(a),
                                r * scale[2] * math.sin(el)))
                         for a in (2 * math.pi * i / nu for i in range(nu))])
        self.grid(rows, mat, close_u=True)

    def torus(self, c, R, r, mat, axis="Y", nu=96, nv=12, arc=(0.0, 2 * math.pi)):
        c = V(c)
        rows = []
        full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
        count = nu if full else nu + 1
        for j in range(nv):
            b = 2 * math.pi * j / nv
            row = []
            for i in range(count):
                a = arc[0] + (arc[1] - arc[0]) * i / nu
                rr = R + r * math.cos(b)
                if axis == "Y":
                    row.append(c + V((rr * math.cos(a), r * math.sin(b), rr * math.sin(a))))
                elif axis == "Z":
                    row.append(c + V((rr * math.cos(a), rr * math.sin(a), r * math.sin(b))))
                else:
                    row.append(c + V((r * math.sin(b), rr * math.cos(a), rr * math.sin(a))))
            rows.append(row)
        rows.append(rows[0])
        self.grid(rows, mat, close_u=full)

    def data(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for mat in self.mats:
            me.materials.append(mat)
        uvl = me.uv_layers.new(name="UVMap")
        flat = [c for face in self.uv for uv in face for c in uv]
        uvl.data.foreach_set("uv", flat)
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", self.s)
        me.update()
        return me

    def obj(self, name, col, **kw):
        return new_obj(name, self.data(name), col, **kw)


def catenary(p0, p1, sag, n=24):
    p0, p1 = V(p0), V(p1)
    return [p0.lerp(p1, i / n) + V((0, 0, -sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


# ------------------------------------------------------------------ images
_IMG = {}


def image(name, colorspace="sRGB"):
    key = (name, colorspace)
    if key not in _IMG:
        path = C.TEX / name
        img = bpy.data.images.load(str(path), check_existing=True)
        img.colorspace_settings.name = colorspace
        _IMG[key] = img
    return _IMG[key]


# ------------------------------------------------------------------ node helpers
class Nodes:
    def __init__(self, tree):
        self.t = tree

    def add(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def math(self, op, a, b=None, clamp=False):
        n = self.add("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                self.link(x, n.inputs[i])
        return n.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        n = self.add("ShaderNodeVectorMath", operation=op)
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (tuple, list)):
                n.inputs[i].default_value = x
            else:
                self.link(x, n.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)):
                n.inputs["Scale"].default_value = scale
            else:
                self.link(scale, n.inputs["Scale"])
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def mix_rgb(self, fac, a, b, blend="MIX"):
        n = self.add("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        sockets = [s for s in n.inputs if s.type == "RGBA"]
        facs = n.inputs[0]
        if isinstance(fac, (int, float)):
            facs.default_value = fac
        else:
            self.link(fac, facs)
        for s, x in zip(sockets, (a, b)):
            if isinstance(x, (tuple, list)):
                s.default_value = (*x[:3], 1.0)
            else:
                self.link(x, s)
        return [o for o in n.outputs if o.type == "RGBA"][0]

    def map_range(self, x, a, b, c, d, smooth=True):
        n = self.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if smooth else "LINEAR", clamp=True)
        self.link(x, n.inputs["Value"])
        for key, val in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            n.inputs[key].default_value = val
        return n.outputs["Result"]

    def value(self, name, v):
        n = self.add("ShaderNodeValue")
        n.name = name
        n.label = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def noise(self, vec, scale, detail=4.0, roughness=0.55, dims="3D"):
        n = self.add("ShaderNodeTexNoise", noise_dimensions=dims)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = roughness
        if vec is not None:
            self.link(vec, n.inputs["Vector"])
        return n.outputs[0]

    def tex(self, img, vec=None, projection="FLAT", blend=0.2, extension="REPEAT"):
        n = self.add("ShaderNodeTexImage", projection=projection, extension=extension)
        n.image = img
        if projection == "BOX":
            n.projection_blend = blend
        if vec is not None:
            self.link(vec, n.inputs["Vector"])
        return n


# ------------------------------------------------------------------ atmosphere
FOG_NEAR = (0.052, 0.080, 0.095)
FOG_HIGH = (0.300, 0.390, 0.430)
_FOG_GROUP = None


def fog_group():
    """Aerial perspective in the shader: noise-free haze that thickens with distance."""
    global _FOG_GROUP
    if _FOG_GROUP is not None:
        return _FOG_GROUP
    g = bpy.data.node_groups.new("Haze", "ShaderNodeTree")
    g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("Amount", in_out="INPUT", socket_type="NodeSocketFloat").default_value = 1.0
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    N = Nodes(g)
    gin = N.add("NodeGroupInput")
    gout = N.add("NodeGroupOutput")
    cam = N.add("ShaderNodeCameraData")
    geo = N.add("ShaderNodeNewGeometry")
    sep = N.add("ShaderNodeSeparateXYZ")
    N.link(geo.outputs["Position"], sep.inputs[0])
    d = N.math("MAXIMUM", N.math("SUBTRACT", cam.outputs["View Distance"], 9.0), 0.0)
    # patchy smog: density modulated by large soft noise
    puff = N.noise(N.vmath("MULTIPLY", geo.outputs["Position"], (1.0, 0.6, 1.6)), 0.028, 3.0)
    dens = N.math("MULTIPLY", N.map_range(puff, 0.35, 0.68, 0.45, 1.75), 0.0060)
    od = N.math("MULTIPLY", N.math("MULTIPLY", d, dens), gin.outputs["Amount"])
    fac = N.math("SUBTRACT", 1.0, N.math("EXPONENT", N.math("MULTIPLY", od, -1.0)), clamp=True)
    h = N.map_range(sep.outputs["Z"], 0.0, 75.0, 0.0, 1.0)
    col = N.mix_rgb(h, FOG_NEAR, FOG_HIGH)
    glow = N.value("fog_gain", 1.0)
    em = N.add("ShaderNodeEmission")
    N.link(col, em.inputs["Color"])
    N.link(glow, em.inputs["Strength"])
    mix = N.add("ShaderNodeMixShader")
    N.link(fac, mix.inputs[0])
    N.link(gin.outputs["Shader"], mix.inputs[1])
    N.link(em.outputs[0], mix.inputs[2])
    N.link(mix.outputs[0], gout.inputs["Shader"])
    _FOG_GROUP = g
    return g


def material(name, haze=True, haze_amount=1.0):
    """New empty material. Returns (mat, Nodes, finish) where finish(shader_socket) wires the output."""
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    tree.nodes.clear()
    N = Nodes(tree)

    def finish(shader, volume=None, displacement=None):
        out = N.add("ShaderNodeOutputMaterial")
        if shader is not None:
            if haze:
                grp = N.add("ShaderNodeGroup")
                grp.node_tree = fog_group()
                grp.inputs["Amount"].default_value = haze_amount
                N.link(shader, grp.inputs["Shader"])
                shader = grp.outputs["Shader"]
            N.link(shader, out.inputs["Surface"])
        if volume is not None:
            N.link(volume, out.inputs["Volume"])
        return mat

    if haze:
        mat.cycles.emission_sampling = "NONE"
    return mat, N, finish


def principled(N, **inputs):
    p = N.add("ShaderNodeBsdfPrincipled")
    for key, val in inputs.items():
        sock = p.inputs[key.replace("_", " ")]
        if isinstance(val, (int, float)):
            sock.default_value = val
        elif isinstance(val, (tuple, list)):
            sock.default_value = (*val[:3], 1.0) if sock.type == "RGBA" else val
        else:
            N.link(val, sock)
    return p


def simple(name, color, rough=0.5, metal=0.0, haze=True, coat=0.0, emit=None, emit_strength=0.0, spec=0.5):
    mat, N, finish = material(name, haze=haze)
    kw = dict(Base_Color=color, Roughness=rough, Metallic=metal, Coat_Weight=coat, Specular_IOR_Level=spec)
    p = principled(N, **kw)
    if emit is not None:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = emit_strength
    return finish(p.outputs[0])


def emitter(name, color, strength, haze=True, sample=False, haze_amount=0.6):
    mat, N, finish = material(name, haze=haze, haze_amount=haze_amount)
    em = N.add("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    s = N.value("strength", strength)
    N.link(s, em.inputs["Strength"])
    out = finish(em.outputs[0])
    out.cycles.emission_sampling = "AUTO" if sample else "NONE"
    return out


def surface_tex(name, file, scale, tint=(1, 1, 1), rough=(0.25, 0.6), metal=0.0, bump=0.35, bump_dist=0.03,
                streaks=True, spec=0.5):
    """Wet, world-space box-projected surface from one Nano Banana photo."""
    mat, N, finish = material(name)
    geo = N.add("ShaderNodeNewGeometry")
    vec = N.vmath("SCALE", geo.outputs["Position"], scale=scale)
    t = N.tex(image(file), vec, projection="BOX", blend=0.25)
    col = N.mix_rgb(1.0, t.outputs["Color"], tint, blend="MULTIPLY")
    bw = N.add("ShaderNodeRGBToBW")
    N.link(t.outputs["Color"], bw.inputs[0])
    # rain makes patches darker and glossier
    wet_vec = N.vmath("MULTIPLY", geo.outputs["Position"], (1.0, 1.0, 0.16 if streaks else 1.0))
    wet = N.map_range(N.noise(wet_vec, 0.9, 4.0), 0.42, 0.62, 0.0, 1.0)
    rough_s = N.map_range(wet, 0.0, 1.0, rough[1], rough[0])
    col = N.mix_rgb(wet, col, N.mix_rgb(1.0, col, (0.45, 0.47, 0.5), blend="MULTIPLY"))
    bmp = N.add("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = bump_dist
    N.link(bw.outputs[0], bmp.inputs["Height"])
    p = principled(N, Base_Color=col, Roughness=rough_s, Metallic=metal, Normal=bmp.outputs["Normal"],
                   Specular_IOR_Level=spec)
    return finish(p.outputs[0])


# ------------------------------------------------------------------ animation
def key(obj, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert("scale", frame=frame)


def key_value(socket, frame, v):
    socket.default_value = v
    socket.keyframe_insert("default_value", frame=frame)


def mat_value(mat, name):
    return mat.node_tree.nodes[name].outputs[0]


def smoothstep(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def rng(seed):
    return random.Random(seed)
