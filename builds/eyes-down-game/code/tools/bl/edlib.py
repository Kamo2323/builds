"""Mesh building, preview materials and FBX export for the EYES DOWN kit.

Design space is Blender's: metres, +Y forward, +X right, +Z up.
"""
import collections
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "common"))
from materials_def import MATERIALS, NO_NANITE  # noqa: E402

TEX = ROOT / "source_assets" / "textures"
FBX = ROOT / "source_assets" / "fbx"
V = Vector
I4 = Matrix.Identity(4)


def rng(seed):
    return random.Random(seed)


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def RZ(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def RX(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def RY(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def S(x, y=None, z=None):
    y = x if y is None else y
    z = x if z is None else z
    return Matrix.Diagonal((x, y, z, 1.0))


def smoothstep(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def catenary(p0, p1, sag, n=24):
    p0, p1 = V(p0), V(p1)
    return [p0.lerp(p1, i / n) + V((0, 0, -sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


# ------------------------------------------------------------------ mesh builder
class Mesh:
    """Accumulates geometry with per-face material keys and UVs, then makes one Blender mesh."""

    def __init__(self):
        self.v, self.f, self.uv, self.m, self.s, self.mats = [], [], [], [], [], []
        self._stack = [I4]

    # -- transform stack
    def push(self, mat):
        self._stack.append(self._stack[-1] @ mat)

    def pop(self):
        self._stack.pop()

    def _add(self, pts):
        m = self._stack[-1]
        base = len(self.v)
        if m is I4:
            self.v.extend(tuple(p) for p in pts)
        else:
            self.v.extend(tuple(m @ V(p)) for p in pts)
        return base

    def _mirrored(self):
        return self._stack[-1].determinant() < 0

    def slot(self, key):
        if key not in MATERIALS:
            raise KeyError(f"unknown material {key}")
        if key not in self.mats:
            self.mats.append(key)
        return self.mats.index(key)

    def _emit(self, idx, key, uvs, smooth):
        if self._mirrored():
            idx, uvs = idx[::-1], uvs[::-1]
        self.f.append(tuple(idx))
        self.uv.append(list(uvs))
        self.m.append(self.slot(key))
        self.s.append(smooth)

    # -- primitives
    def face(self, pts, key, uvs=None, smooth=False):
        base = self._add(pts)
        n = len(pts)
        if uvs is None:
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)][:n] if n <= 4 else [(0, 0)] * n
        self._emit(list(range(base, base + n)), key, uvs, smooth)

    def quad(self, a, b, c, d, key, uvs=None):
        a, b, c, d = V(a), V(b), V(c), V(d)
        if uvs is None:
            w, h = (b - a).length, (d - a).length
            uvs = [(0, 0), (w, 0), (w, h), (0, h)]
        self.face([a, b, c, d], key, uvs)

    def grid(self, rows, key, close_u=False, smooth=True, uv_scale=(1.0, 1.0), flip=False):
        nj, ni = len(rows), len(rows[0])
        base = self._add([p for row in rows for p in row])
        iu = ni if close_u else ni - 1
        for j in range(nj - 1):
            for i in range(iu):
                a = base + j * ni + i
                b = base + j * ni + (i + 1) % ni
                c = base + (j + 1) * ni + (i + 1) % ni
                d = base + (j + 1) * ni + i
                u0, u1 = i / iu * uv_scale[0], (i + 1) / iu * uv_scale[0]
                v0, v1 = j / (nj - 1) * uv_scale[1], (j + 1) / (nj - 1) * uv_scale[1]
                if flip:
                    self._emit([a, d, c, b], key, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth)
                else:
                    self._emit([a, b, c, d], key, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth)

    def box(self, c, size, key, bevel=0.0, rot=None, skip=(), smooth=False):
        """Box with optional chamfered edges. c = centre, size = full extents."""
        cx, cy, cz = c
        h = [size[0] / 2, size[1] / 2, size[2] / 2]
        b = min(bevel, min(h) * 0.45)
        rm = rot.to_4x4() if rot is not None and len(rot) == 3 else rot
        self.push(T(cx, cy, cz) @ (rm if rm is not None else I4))
        names = ("x", "y", "z")

        def pt(signs, axis):
            return V([signs[k] * (h[k] if k == axis else h[k] - b) for k in range(3)])

        def emit(poly, uvs):
            n = V((0, 0, 0))
            for i in range(len(poly)):
                p, q = poly[i], poly[(i + 1) % len(poly)]
                n += V(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
            centre = sum(poly, V((0, 0, 0))) / len(poly)
            if n.dot(centre) < 0:
                poly, uvs = poly[::-1], uvs[::-1]
            self.face(poly, key, uvs, smooth)

        def uv_of(poly, axis):
            u, v = [(1, 2), (0, 2), (0, 1)][axis]
            return [(p[u] + h[u], p[v] + h[v]) for p in poly]

        for axis in range(3):
            o = [k for k in range(3) if k != axis]
            for s in (-1, 1):
                if f"{'-' if s < 0 else '+'}{names[axis]}" in skip:
                    continue
                poly = []
                for a, bb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    signs = [0, 0, 0]
                    signs[axis], signs[o[0]], signs[o[1]] = s, a, bb
                    poly.append(pt(signs, axis))
                emit(poly, uv_of(poly, axis))
        if b > 0:
            for a0, a1 in ((0, 1), (0, 2), (1, 2)):
                third = 3 - a0 - a1
                for s0 in (-1, 1):
                    for s1 in (-1, 1):
                        lo, hi = [0, 0, 0], [0, 0, 0]
                        lo[a0], lo[a1], lo[third] = s0, s1, -1
                        hi[a0], hi[a1], hi[third] = s0, s1, 1
                        poly = [pt(lo, a0), pt(hi, a0), pt(hi, a1), pt(lo, a1)]
                        emit(poly, uv_of(poly, a0))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        signs = [sx, sy, sz]
                        poly = [pt(signs, 0), pt(signs, 1), pt(signs, 2)]
                        emit(poly, [(0, 0), (b, 0), (0, b)])
        self.pop()

    def beam(self, p0, p1, w, key, h=None, bevel=0.0):
        p0, p1 = V(p0), V(p1)
        d = p1 - p0
        if d.length < 1e-4:
            return
        rot = d.to_track_quat("X", "Z").to_matrix()
        self.box((p0 + p1) / 2, (d.length, w, h or w), key, bevel=bevel, rot=rot)

    def tube(self, pts, radius, key, seg=10, caps=True, uv_len=True):
        pts = [V(p) for p in pts]
        n = len(pts)
        rad = radius if callable(radius) else (lambda s: radius)
        rows = []
        prev = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            if prev is None:
                ref = V((0, 0, 1)) if abs(t.z) < 0.95 else V((1, 0, 0))
                side = t.cross(ref).normalized()
            else:                                   # parallel transport: no twisting at bends
                side = (prev - t * prev.dot(t)).normalized()
            prev = side
            up = side.cross(t).normalized()
            r = rad(i / max(1, n - 1))
            rows.append([p + (side * math.cos(a) + up * math.sin(a)) * r
                         for a in (2 * math.pi * k / seg for k in range(seg))])
        length = sum((pts[i + 1] - pts[i]).length for i in range(n - 1))
        r0 = rad(0.5)
        self.grid(rows, key, close_u=True, smooth=True, flip=True,
                  uv_scale=(2 * math.pi * r0, length) if uv_len else (1, 1))
        if caps:
            self.face(rows[0], key)
            self.face(rows[-1][::-1], key)

    def lathe(self, profile, key, seg=32, c=(0, 0, 0), caps=False, smooth=True, angle=(0.0, 360.0)):
        """Revolve (radius, z) pairs about the Z axis."""
        c = V(c)
        full = abs(angle[1] - angle[0] - 360.0) < 1e-6
        cnt = seg if full else seg + 1
        rows = []
        for r, z in profile:
            rows.append([c + V((r * math.cos(math.radians(angle[0] + (angle[1] - angle[0]) * i / seg)),
                                r * math.sin(math.radians(angle[0] + (angle[1] - angle[0]) * i / seg)), z))
                         for i in range(cnt)])
        length = sum(math.hypot(profile[i + 1][0] - profile[i][0], profile[i + 1][1] - profile[i][1])
                     for i in range(len(profile) - 1))
        rmax = max(p[0] for p in profile)
        self.grid(rows, key, close_u=full, smooth=smooth, uv_scale=(2 * math.pi * rmax, length))
        if caps and full:
            if profile[0][0] > 1e-5:
                self.face(rows[0][::-1], key)
            if profile[-1][0] > 1e-5:
                self.face(rows[-1], key)

    def sphere(self, c, r, key, nu=16, nv=10, scale=(1, 1, 1)):
        c = V(c)
        rows = []
        for j in range(nv + 1):
            el = -math.pi / 2 + math.pi * j / nv
            rows.append([c + V((r * scale[0] * math.cos(el) * math.cos(a),
                                r * scale[1] * math.cos(el) * math.sin(a),
                                r * scale[2] * math.sin(el)))
                         for a in (2 * math.pi * i / nu for i in range(nu))])
        self.grid(rows, key, close_u=True)

    def torus(self, c, R, r, key, axis="Y", nu=64, nv=10, arc=(0.0, 360.0)):
        c = V(c)
        a0, a1 = math.radians(arc[0]), math.radians(arc[1])
        full = abs(a1 - a0 - 2 * math.pi) < 1e-6
        count = nu if full else nu + 1
        rows = []
        for j in range(nv):
            b = 2 * math.pi * j / nv
            row = []
            for i in range(count):
                a = a0 + (a1 - a0) * i / nu
                rr = R + r * math.cos(b)
                if axis == "Y":
                    row.append(c + V((rr * math.cos(a), r * math.sin(b), rr * math.sin(a))))
                elif axis == "Z":
                    row.append(c + V((rr * math.cos(a), rr * math.sin(a), r * math.sin(b))))
                else:
                    row.append(c + V((r * math.sin(b), rr * math.cos(a), rr * math.sin(a))))
            rows.append(row)
        rows.append(rows[0])
        self.grid(rows, key, close_u=full, flip=(axis == "Z"), uv_scale=(2 * math.pi * R, 2 * math.pi * r))

    def prism(self, outline, depth, key, axis="X", at=0.0, smooth=False):
        """Extrude a 2D outline [(u, v), ...] (counter-clockwise) along an axis by `depth`."""
        def p(u, v, w):
            return {"X": V((w, u, v)), "Y": V((u, w, v)), "Z": V((u, v, w))}[axis]

        flip = axis == "Y"
        n = len(outline)
        front = [p(u, v, at + depth) for u, v in outline]
        back = [p(u, v, at) for u, v in outline]
        self.face(front[::-1] if flip else front, key, [outline[i] for i in range(n)])
        self.face(back if flip else back[::-1], key, [outline[i] for i in range(n)])
        for i in range(n):
            j = (i + 1) % n
            a, b = back[i], back[j]
            c, d = front[j], front[i]
            quad = [a, d, c, b] if flip else [a, b, c, d]
            ln = (b - a).length
            self.face(quad, key, [(0, 0), (ln, 0), (ln, depth), (0, depth)], smooth)

    def merge(self, other, mat=I4):
        self.push(mat)
        base = self._add(other.v)
        for idx, uvs, mi, sm in zip(other.f, other.uv, other.m, other.s):
            self._emit([base + i for i in idx], other.mats[mi], uvs, sm)
        self.pop()

    @property
    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def data(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for key in self.mats:
            me.materials.append(preview_material(key))
        uvl = me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", [c for face in self.uv for uv in face for c in uv])
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", self.s)
        me.update()
        return me


def weld(me, dist=0.0005):
    """Merge coincident vertices so smooth shading and tangents are continuous."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(me)
    bm.free()
    me.update()


# ------------------------------------------------------------------ preview materials
_MATS = {}
_IMG = {}


def image(name, data=False):
    key = (name, data)
    if key not in _IMG:
        path = TEX / f"{name}.png"
        if not path.exists():
            return None
        img = bpy.data.images.load(str(path), check_existing=False)
        if data:
            img.colorspace_settings.name = "Non-Color"
        _IMG[key] = img
    return _IMG[key]


def preview_material(key):
    """Close enough to the Unreal look to judge composition and detail in Blender renders."""
    if key in _MATS:
        return _MATS[key]
    d = MATERIALS[key]
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    kind = d["master"]

    def set_in(name, value):
        sock = bsdf.inputs[name]
        if isinstance(value, (tuple, list)):
            sock.default_value = (*value[:3], 1.0) if sock.type == "RGBA" else value
        else:
            sock.default_value = value

    def tex_node(name, vec=None, box=False, data=False):
        img = image(name, data)
        if img is None:
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        if box:
            n.projection = "BOX"
            n.projection_blend = 0.25
        if vec is not None:
            nt.links.new(vec, n.inputs["Vector"])
        return n

    def world_vec(tile):
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sc = nt.nodes.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        nt.links.new(geo.outputs["Position"], sc.inputs[0])
        sc.inputs["Scale"].default_value = 1.0 / tile
        return sc.outputs[0]

    def tinted(color_socket, tint):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        nt.links.new(color_socket, mix.inputs[6])
        mix.inputs[7].default_value = (*tint, 1.0)
        return mix.outputs[2]

    def bump(height_socket, strength, dist):
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = dist
        nt.links.new(height_socket, b.inputs["Height"])
        nt.links.new(b.outputs[0], bsdf.inputs["Normal"])

    if kind in ("surface", "street"):
        tint = d.get("tint", (0.45, 0.47, 0.50))
        vec = world_vec(d["tile"])
        c = tex_node(f"T_{d['tex']}_C", vec, box=True)
        nt.links.new(tinted(c.outputs[0], tint), bsdf.inputs["Base Color"])
        dd = tex_node(f"T_{d['tex']}_D", vec, box=True, data=True)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(dd.outputs[0], sep.inputs[0])
        wet, dry = d.get("rough", (0.04, 0.4))
        mr = nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(sep.outputs[0], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.2, 0.8
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = wet, dry
        nt.links.new(mr.outputs[0], bsdf.inputs["Roughness"])
        set_in("Metallic", d.get("metal", 0.0))
        bump(sep.outputs[1], 0.7 * d.get("normal", 1.0), 0.02)
        if kind == "street":
            noise_n = nt.nodes.new("ShaderNodeTexNoise")
            noise_n.inputs["Scale"].default_value = 0.34
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            nt.links.new(geo.outputs["Position"], noise_n.inputs["Vector"])
            pud = nt.nodes.new("ShaderNodeMapRange")
            nt.links.new(noise_n.outputs[0], pud.inputs["Value"])
            pud.inputs["From Min"].default_value, pud.inputs["From Max"].default_value = 0.46, 0.52
            pud.inputs["To Min"].default_value, pud.inputs["To Max"].default_value = 0.008, 0.22
            for link in list(bsdf.inputs["Roughness"].links):
                nt.links.remove(link)
            nt.links.new(pud.outputs[0], bsdf.inputs["Roughness"])
            bsdf.inputs["Specular IOR Level"].default_value = 1.0
            bsdf.inputs["Coat Weight"].default_value = 0.6
            bsdf.inputs["Coat Roughness"].default_value = 0.02
    elif kind == "flat":
        set_in("Base Color", d["color"])
        set_in("Roughness", d["rough"])
        set_in("Metallic", d.get("metal", 0.0))
        set_in("Specular IOR Level", d.get("spec", 0.5))
    elif kind == "emissive":
        set_in("Base Color", (0.01, 0.01, 0.01))
        set_in("Emission Color", d["color"])
        set_in("Emission Strength", d["strength"])
    elif kind in ("card", "led", "window"):
        set_in("Base Color", (0.01, 0.01, 0.012))
        set_in("Roughness", d.get("rough", 0.15))
        t = tex_node(f"T_{d['tex']}_C")
        if t:
            nt.links.new(t.outputs[0], bsdf.inputs["Emission Color"])
        set_in("Emission Strength", d.get("strength", 2.0))
    elif kind in ("banner", "leaflet", "canopy"):
        if "color" in d:
            set_in("Base Color", d["color"])
        else:
            t = tex_node(f"T_{d['tex']}_C")
            nt.links.new(t.outputs[0], bsdf.inputs["Base Color"])
        set_in("Roughness", 0.32)
    elif kind in ("glass", "eyewet", "poncho"):
        tint = d.get("tint", (0.8, 0.85, 0.9))
        set_in("Base Color", tint)
        set_in("Roughness", d.get("rough", 0.08))
        set_in("IOR", 1.45)
        set_in("Coat Weight", 1.0)
        set_in("Coat Roughness", 0.04)
        set_in("Alpha", d.get("opacity", 0.12))
        if kind == "poncho":
            lw = nt.nodes.new("ShaderNodeLayerWeight")
            lw.inputs["Blend"].default_value = 0.35
            mr = nt.nodes.new("ShaderNodeMapRange")
            nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = d["opacity"], 0.95
            nt.links.new(mr.outputs[0], bsdf.inputs["Alpha"])
            uv = nt.nodes.new("ShaderNodeTexCoord")
            sc = nt.nodes.new("ShaderNodeVectorMath")
            sc.operation = "SCALE"
            nt.links.new(uv.outputs["Object"], sc.inputs[0])
            sc.inputs["Scale"].default_value = 2.2
            n = tex_node("T_plastic_N", sc.outputs[0], box=True, data=True)
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(n.outputs[0], sep.inputs[0])
            bump(sep.outputs[0], 0.5, 0.02)
    elif kind == "eyeball":
        # same mapping as the Unreal shader: angle from the forward axis picks iris or sclera
        def math_node(op, a, b=None):
            n = nt.nodes.new("ShaderNodeMath")
            n.operation = op
            for i, x in enumerate((a, b)):
                if x is None:
                    continue
                if isinstance(x, (int, float)):
                    n.inputs[i].default_value = x
                else:
                    nt.links.new(x, n.inputs[i])
            return n.outputs[0]

        tc = nt.nodes.new("ShaderNodeTexCoord")
        norm = nt.nodes.new("ShaderNodeVectorMath")
        norm.operation = "NORMALIZE"
        nt.links.new(tc.outputs["Object"], norm.inputs[0])
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(norm.outputs[0], sep.inputs[0])
        dx, dy, dz = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
        iris_ang = math.radians(28.5)
        r = math_node("DIVIDE", math_node("ARCCOSINE", math_node("MULTIPLY", dy, -1.0)), iris_ang)
        plane = math_node("MAXIMUM", math_node("SQRT", math_node("ADD", math_node("POWER", dx, 2.0), math_node("POWER", dz, 2.0))), 1e-5)
        tex_r = math_node("MINIMUM", r, 0.995)
        uv = nt.nodes.new("ShaderNodeCombineXYZ")
        for sock, d in (("X", dx), ("Y", dz)):
            nt.links.new(math_node("ADD", math_node("MULTIPLY", math_node("MULTIPLY", math_node("DIVIDE", d, plane), tex_r), 0.5), 0.5), uv.inputs[sock])
        iris = tex_node("T_iris_C", uv.outputs[0])
        iris.extension = "EXTEND"
        suv = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(math_node("MULTIPLY", math_node("ARCTAN2", dx, math_node("MULTIPLY", dy, -1.0)), 0.62), suv.inputs["X"])
        nt.links.new(math_node("ADD", math_node("MULTIPLY", dz, 0.75), 0.13), suv.inputs["Y"])
        scl = tex_node("T_sclera_C", suv.outputs[0])
        white = tinted(scl.outputs[0], (0.40, 0.33, 0.30))
        mask = math_node("MINIMUM", math_node("MAXIMUM", math_node("MULTIPLY", math_node("SUBTRACT", 1.03, r), 12.0), 0.0), 1.0)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(mask, mix.inputs[0])
        nt.links.new(white, mix.inputs[6])
        nt.links.new(iris.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
        nt.links.new(math_node("ADD", math_node("MULTIPLY", mask, 0.8), 0.06), bsdf.inputs["Emission Strength"])
        set_in("Roughness", 0.22)
        set_in("Coat Weight", 1.0)
        set_in("Coat Roughness", 0.02)
    elif kind == "eyeskin":
        t = tex_node("T_skin_C", world_vec(9.0), box=True)
        nt.links.new(tinted(t.outputs[0], (0.62, 0.47, 0.43)), bsdf.inputs["Base Color"])
        set_in("Roughness", 0.3)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t.outputs[0], sep.inputs[0])
        bump(sep.outputs[0], 1.0, 0.25)
    elif kind == "porcelain":
        tc = nt.nodes.new("ShaderNodeTexCoord")
        t = tex_node("T_porcelain_C", tc.outputs["UV"])
        nt.links.new(t.outputs[0], bsdf.inputs["Base Color"])
        set_in("Roughness", 0.18)
        set_in("Coat Weight", 1.0)
        set_in("Coat Roughness", 0.05)
    elif kind == "skin":
        set_in("Base Color", d["color"])
        set_in("Roughness", 0.4)
    elif kind == "glint":
        set_in("Emission Color", d["color"])
        set_in("Emission Strength", 6.0)
    elif kind == "far_tower":
        set_in("Base Color", (0.012, 0.016, 0.019))
        set_in("Roughness", 0.55)
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sc = nt.nodes.new("ShaderNodeVectorMath")
        sc.operation = "MULTIPLY"
        nt.links.new(geo.outputs["Position"], sc.inputs[0])
        sc.inputs[1].default_value = (0.52, 0.52, 0.32)
        fl = nt.nodes.new("ShaderNodeVectorMath")
        fl.operation = "FLOOR"
        nt.links.new(sc.outputs[0], fl.inputs[0])
        wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
        nt.links.new(fl.outputs[0], wn.inputs["Vector"])
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        nt.links.new(wn.outputs["Value"], gt.inputs[0])
        gt.inputs[1].default_value = 0.93
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(gt.outputs[0], mul.inputs[0])
        mul.inputs[1].default_value = 0.45
        set_in("Emission Color", (0.6, 0.8, 0.9))
        nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    mat.use_backface_culling = False
    _MATS[key] = mat
    return mat


# ------------------------------------------------------------------ face orientation
def pieces(mesh):
    """Face groups that share edges after welding vertices by position."""
    key = [tuple(round(c, 4) for c in v.co) for v in mesh.vertices]
    weld = {}
    for k in key:
        weld.setdefault(k, len(weld))
    edges = collections.defaultdict(list)
    faces = [[weld[key[i]] for i in p.vertices] for p in mesh.polygons]
    for f, vs in enumerate(faces):
        for a, b in zip(vs, vs[1:] + vs[:1]):
            if a != b:
                edges[frozenset((a, b))].append(f)
    parent = list(range(len(faces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for fs in edges.values():
        for other in fs[1:]:
            parent[find(other)] = find(fs[0])
    closed = collections.defaultdict(lambda: True)
    for fs in edges.values():
        if len(fs) != 2:
            closed[find(fs[0])] = False
    groups = collections.defaultdict(list)
    for f in range(len(faces)):
        groups[find(f)].append(f)
    return [(fs, closed[root]) for root, fs in groups.items()]


def signed_volume(mesh, faces):
    origin = mesh.polygons[faces[0]].center
    total = 0.0
    for f in faces:
        vs = [mesh.vertices[i].co - origin for i in mesh.polygons[f].vertices]
        for a, b in zip(vs[1:], vs[2:]):
            total += vs[0].dot(a.cross(b)) / 6.0
    return total


def flip_inward(me):
    """Turn closed pieces the right way out. Unreal culls back faces, so an inward shell shows its far wall."""
    import bmesh
    inward = [f for faces, closed in pieces(me) if closed and signed_volume(me, faces) < -1e-7 for f in faces]
    if not inward:
        return 0
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in inward])
    bm.to_mesh(me)
    bm.free()
    me.update()
    return len(inward)


# ------------------------------------------------------------------ export
def export_fbx(me, name):
    """Write one mesh so that Blender (x, y, z) lands on Unreal (y, x, z) in centimetres.

    Unreal's FBX import negates Y, so the data is turned -90 degrees about Z first.
    """
    FBX.mkdir(parents=True, exist_ok=True)
    tmp = me.copy()
    tmp.transform(Matrix.Rotation(math.radians(-90), 4, "Z"))
    flip_inward(tmp)
    ob = bpy.data.objects.new(name, tmp)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=str(FBX / f"{name}.fbx"), use_selection=True, object_types={"MESH"},
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", bake_space_transform=False, mesh_smooth_type="FACE",
                             use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(tmp)


def needs_nanite(me):
    keys = {m.name.split(".")[0] for m in me.materials}
    return not (keys & NO_NANITE)
