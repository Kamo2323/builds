"""Mesh building, object creation and geometry-node scattering used by every build script."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

TAU = math.tau


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def rotx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def roty(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


class MB:
    """Collects vertex and face chunks, then makes one Blender mesh. Faces carry a material name."""

    def __init__(self):
        self.vchunks: list[np.ndarray] = []
        self.fchunks: list[tuple[np.ndarray, str, bool]] = []
        self.nv = 0

    # ------------------------------------------------------------ core
    def add(self, verts, faces, mat, smooth=False):
        verts = np.asarray(verts, np.float32).reshape(-1, 3)
        faces = np.asarray(faces, np.int64)
        if faces.ndim == 1:
            faces = faces[None, :]
        if len(faces) == 0:
            return self
        self.vchunks.append(verts)
        self.fchunks.append((faces + self.nv, mat, smooth))
        self.nv += len(verts)
        return self

    def verts(self):
        return np.concatenate(self.vchunks) if self.vchunks else np.zeros((0, 3), np.float32)

    def merge(self, other: "MB", loc=(0, 0, 0), rot=None, scale=1.0, mat_map=None):
        if not other.nv:
            return self
        V = other.verts().astype(float)
        S = np.asarray(scale, float) * np.ones(3)
        V = V * S
        if rot is not None:
            R = rotz(rot) if np.isscalar(rot) else np.asarray(rot, float)
            V = V @ R.T
        V = V + np.asarray(loc, float)
        flip = np.prod(S) < 0
        base = self.nv
        self.vchunks.append(V.astype(np.float32))
        for f, mat, sm in other.fchunks:
            if flip:
                f = f[:, ::-1]
            if mat_map:
                mat = mat_map.get(mat, mat)
            self.fchunks.append((f + base, mat, sm))
        self.nv += len(V)
        return self

    # ------------------------------------------------------------ primitives
    _BOX_V = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
                       [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], float) * 0.5
    _BOX_F = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])

    def box(self, c, s, mat, rot=None):
        V = self._BOX_V * np.asarray(s, float)
        if rot is not None:
            R = rotz(rot) if np.isscalar(rot) else np.asarray(rot, float)
            V = V @ R.T
        return self.add(V + np.asarray(c, float), self._BOX_F, mat)

    def boxes(self, centers, sizes, mat, R=None):
        """Many boxes at once. R is None, one 3x3, or (n,3,3)."""
        centers = np.asarray(centers, float).reshape(-1, 3)
        n = len(centers)
        if n == 0:
            return self
        sizes = np.broadcast_to(np.asarray(sizes, float), (n, 3))
        V = self._BOX_V[None] * sizes[:, None, :]
        if R is not None:
            R = np.asarray(R, float)
            if R.ndim == 2:
                V = V @ R.T
            else:
                V = np.einsum("nij,nkj->nki", R, V)
        V = V + centers[:, None, :]
        F = self._BOX_F[None] + (np.arange(n) * 8)[:, None, None]
        return self.add(V.reshape(-1, 3), F.reshape(-1, 4), mat)

    def beam(self, p0, p1, w, h, mat, up=(0, 0, 1)):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        d = p1 - p0
        L = np.linalg.norm(d)
        if L < 1e-6:
            return self
        x = d / L
        u = np.asarray(up, float)
        if abs(np.dot(x, u)) > 0.99:
            u = np.array([0.0, 1.0, 0.0])
        y = np.cross(u, x)
        y /= np.linalg.norm(y)
        z = np.cross(x, y)
        R = np.stack([x, y, z], axis=1)
        return self.box((p0 + p1) / 2, (L, w, h), mat, R)

    def tube(self, path, radius, k, mat, cap=True, smooth=True, up=(0, 0, 1), a0=0.0, a1=TAU, twist=0.0):
        """Sweep a circle (or an arc from a0 to a1) along a polyline. radius may vary per point."""
        P = np.asarray(path, float)
        n = len(P)
        if n < 2:
            return self
        r = np.broadcast_to(np.asarray(radius, float), (n,))
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        U = np.asarray(up, float)
        N = U - T * (T @ U)[:, None]
        nn = np.linalg.norm(N, axis=1)
        if (nn < 0.2).any():
            alt = np.array([1.0, 0.0, 0.0]) if abs(U[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
            N2 = alt - T * (T @ alt)[:, None]
            N = np.where((nn < 0.2)[:, None], N2, N)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        S = np.cross(T, N)
        closed = abs((a1 - a0) - TAU) < 1e-6
        m = k if closed else k + 1
        ang = a0 + (a1 - a0) * np.arange(m) / k
        ang = ang[None, :] + twist * np.arange(n)[:, None]
        ring = (np.cos(ang)[..., None] * S[:, None, :] + np.sin(ang)[..., None] * N[:, None, :])
        V = P[:, None, :] + ring * r[:, None, None]
        idx = np.arange(n * m).reshape(n, m)
        if closed:
            idx2 = np.concatenate([idx, idx[:, :1]], axis=1)
        else:
            idx2 = idx
        a = idx2[:-1, :-1]
        b = idx2[:-1, 1:]
        c = idx2[1:, 1:]
        d = idx2[1:, :-1]
        F = np.stack([a, b, c, d], axis=-1).reshape(-1, 4)
        base = self.nv
        self.add(V.reshape(-1, 3), F, mat, smooth)
        if cap and closed and k >= 3:
            self.fchunks.append((idx[0][::-1][None, :] + base, mat, False))
            self.fchunks.append((idx[-1][None, :] + base, mat, False))
        return self

    def lathe(self, profile, seg, mat, c=(0, 0, 0), smooth=True, rot=0.0, sx=1.0, sy=1.0):
        """Surface of revolution about Z. profile is [(radius, z), ...] from bottom to top."""
        pr = np.asarray(profile, float)
        n = len(pr)
        ang = rot + TAU * np.arange(seg) / seg
        V = np.zeros((n, seg, 3))
        V[..., 0] = pr[:, 0][:, None] * np.cos(ang)[None, :] * sx
        V[..., 1] = pr[:, 0][:, None] * np.sin(ang)[None, :] * sy
        V[..., 2] = pr[:, 1][:, None]
        V += np.asarray(c, float)
        idx = np.arange(n * seg).reshape(n, seg)
        i2 = np.concatenate([idx, idx[:, :1]], axis=1)
        F = np.stack([i2[:-1, :-1], i2[:-1, 1:], i2[1:, 1:], i2[1:, :-1]], axis=-1).reshape(-1, 4)
        return self.add(V.reshape(-1, 3), F, mat, smooth)

    def grid(self, P, mat, smooth=True, flip=False):
        P = np.asarray(P, float)
        nu, nv = P.shape[:2]
        idx = np.arange(nu * nv).reshape(nu, nv)
        F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], axis=-1).reshape(-1, 4)
        if flip:
            F = F[:, ::-1]
        return self.add(P.reshape(-1, 3), F, mat, smooth)

    def poly(self, pts, mat, smooth=False):
        pts = np.asarray(pts, float)
        return self.add(pts, np.arange(len(pts))[None, :], mat, smooth)

    def disc(self, c, normal, r, k, mat):
        n = Vector(normal).normalized()
        a = n.orthogonal().normalized()
        b = n.cross(a)
        ang = TAU * np.arange(k) / k
        pts = np.asarray(c, float) + r * (np.cos(ang)[:, None] * np.array(a) + np.sin(ang)[:, None] * np.array(b))
        return self.poly(pts, mat)

    def prism(self, poly2d, z0, z1, mat, bottom=True, top=True):
        p = np.asarray(poly2d, float)
        n = len(p)
        V = np.concatenate([np.c_[p, np.full(n, z0)], np.c_[p, np.full(n, z1)]])
        i = np.arange(n)
        j = (i + 1) % n
        F = np.stack([i, j, j + n, i + n], axis=1)
        base = self.nv
        self.add(V, F, mat)
        if top:
            self.fchunks.append((np.arange(n, 2 * n)[None, :] + base, mat, False))
        if bottom:
            self.fchunks.append((np.arange(n)[::-1][None, :] + base, mat, False))
        return self

    def torus(self, c, R, r, seg, k, mat, rot=None):
        ang = TAU * np.arange(seg + 1) / seg
        path = np.stack([np.cos(ang) * R, np.sin(ang) * R, np.zeros_like(ang)], axis=1)
        sub = MB()
        sub.tube(path, r, k, mat, cap=False)
        return self.merge(sub, loc=c, rot=rot)

    def sphere(self, c, r, seg, rings, mat, sz=1.0):
        th = np.linspace(-math.pi / 2, math.pi / 2, rings + 1)
        prof = np.stack([np.cos(th) * r, np.sin(th) * r * sz], axis=1)
        prof[0, 0] = prof[-1, 0] = r * 0.001
        return self.lathe(prof, seg, mat, c=c)

    # ------------------------------------------------------------ output
    def to_mesh(self, name):
        me = bpy.data.meshes.new(name)
        if not self.nv:
            return me
        V = self.verts()
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        names: list[str] = []
        li, ls, mi, sm = [], [], [], []
        off = 0
        for f, mat, smooth in self.fchunks:
            if mat not in names:
                names.append(mat)
            k = f.shape[1]
            li.append(f.ravel())
            ls.append(off + np.arange(len(f)) * k)
            mi.append(np.full(len(f), names.index(mat), np.int32))
            sm.append(np.full(len(f), smooth, bool))
            off += f.size
        li = np.concatenate(li).astype(np.int32)
        ls = np.concatenate(ls).astype(np.int32)
        me.loops.add(len(li))
        me.loops.foreach_set("vertex_index", li)
        me.polygons.add(len(ls))
        me.polygons.foreach_set("loop_start", ls)
        for n in names:
            me.materials.append(bpy.data.materials[n])
        me.polygons.foreach_set("material_index", np.concatenate(mi))
        me.polygons.foreach_set("use_smooth", np.concatenate(sm))
        me.update(calc_edges=True)
        return me

    def to_object(self, name, coll, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        ob = bpy.data.objects.new(name, self.to_mesh(name))
        coll.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = rot
        ob.scale = scale
        return ob


# ---------------------------------------------------------------- objects and collections
def collection(name, parent=None, hidden=False):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def library(name):
    """A collection that is not in the scene: source objects for instancing."""
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    return c


def instance(name, mesh, coll, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    ob = bpy.data.objects.new(name, mesh)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = (scale, scale, scale) if np.isscalar(scale) else scale
    return ob


# ---------------------------------------------------------------- scatter through geometry nodes
def _scatter_group():
    ng = bpy.data.node_groups.get("Scatter")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("Scatter", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Collection", in_out="INPUT", socket_type="NodeSocketCollection")
    ng.interface.new_socket("F0", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput")
    go = N.new("NodeGroupOutput")

    def named(attr, typ):
        nd = N.new("GeometryNodeInputNamedAttribute")
        nd.data_type = typ
        nd.inputs["Name"].default_value = attr
        return nd.outputs["Attribute"]

    st = N.new("GeometryNodeInputSceneTime")
    sub = N.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    L.new(st.outputs["Frame"], sub.inputs[0])
    L.new(gi.outputs["F0"], sub.inputs[1])

    def scaled(vec_socket):
        nd = N.new("ShaderNodeVectorMath")
        nd.operation = "SCALE"
        L.new(vec_socket, nd.inputs[0])
        L.new(sub.outputs[0], nd.inputs["Scale"])
        return nd.outputs[0]

    sp = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs["Geometry"], sp.inputs["Geometry"])
    L.new(scaled(named("vel", "FLOAT_VECTOR")), sp.inputs["Offset"])

    ci = N.new("GeometryNodeCollectionInfo")
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    L.new(gi.outputs["Collection"], ci.inputs["Collection"])

    add = N.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    L.new(named("rot", "FLOAT_VECTOR"), add.inputs[0])
    L.new(scaled(named("spin", "FLOAT_VECTOR")), add.inputs[1])
    e2r = N.new("FunctionNodeEulerToRotation")
    L.new(add.outputs[0], e2r.inputs["Euler"])

    iop = N.new("GeometryNodeInstanceOnPoints")
    iop.inputs["Pick Instance"].default_value = True
    L.new(sp.outputs["Geometry"], iop.inputs["Points"])
    L.new(ci.outputs["Instances"], iop.inputs["Instance"])
    L.new(named("idx", "INT"), iop.inputs["Instance Index"])
    L.new(e2r.outputs["Rotation"], iop.inputs["Rotation"])
    L.new(named("scl", "FLOAT_VECTOR"), iop.inputs["Scale"])
    L.new(iop.outputs["Instances"], go.inputs["Geometry"])
    return ng


class Scatter:
    """A point cloud whose points each place one child of `source`. Attributes can be rewritten per frame."""

    def __init__(self, name, source, n, coll):
        self.n = max(1, int(n))
        me = bpy.data.meshes.new(name)
        me.vertices.add(self.n)
        for attr, typ in (("idx", "INT"), ("rot", "FLOAT_VECTOR"), ("scl", "FLOAT_VECTOR"),
                          ("vel", "FLOAT_VECTOR"), ("spin", "FLOAT_VECTOR")):
            me.attributes.new(attr, typ, "POINT")
        self.ob = bpy.data.objects.new(name, me)
        coll.objects.link(self.ob)
        mod = self.ob.modifiers.new("scatter", "NODES")
        ng = _scatter_group()
        mod.node_group = ng
        ids = {it.name: it.identifier for it in ng.interface.items_tree if it.item_type == "SOCKET" and it.in_out == "INPUT"}
        self._ids = ids
        set_modifier_input(mod, ids["Collection"], source)
        set_modifier_input(mod, ids["F0"], 1.0)
        self.mod = mod
        self.set(pos=np.zeros((self.n, 3)), idx=np.zeros(self.n, int), rot=np.zeros((self.n, 3)),
                 scl=np.zeros((self.n, 3)), vel=np.zeros((self.n, 3)), spin=np.zeros((self.n, 3)))

    def set(self, pos=None, idx=None, rot=None, scl=None, vel=None, spin=None):
        me = self.ob.data
        n = self.n
        if pos is not None:
            me.vertices.foreach_set("co", np.asarray(pos, np.float32).reshape(n * 3))
        if idx is not None:
            me.attributes["idx"].data.foreach_set("value", np.asarray(idx, np.int32).reshape(n))
        for key, val in (("rot", rot), ("scl", scl), ("vel", vel), ("spin", spin)):
            if val is not None:
                val = np.asarray(val, np.float32)
                if val.ndim == 1 and len(val) == n and key == "scl":
                    val = np.repeat(val[:, None], 3, axis=1)
                me.attributes[key].data.foreach_set("vector", val.reshape(n * 3))
        me.update()

    def set_f0(self, f):
        set_modifier_input(self.mod, self._ids["F0"], float(f))
        self.ob.update_tag()


def set_modifier_input(mod, identifier, value):
    # Blender 5.x keeps node inputs under modifier.properties; older builds use dict access
    props = getattr(mod, "properties", None)
    if props is not None and hasattr(props, "inputs"):
        sock = getattr(props.inputs, identifier)
        sock.value = value
    else:
        mod[identifier] = value


def attach(ob):
    """Re-bind to a scatter object that was saved in the .blend."""
    s = Scatter.__new__(Scatter)
    s.ob = ob
    s.n = len(ob.data.vertices)
    s.mod = ob.modifiers["scatter"]
    s._ids = {it.name: it.identifier for it in s.mod.node_group.interface.items_tree
              if it.item_type == "SOCKET" and it.in_out == "INPUT"}
    return s


def key(owner, path, fn, bf, fps=30.0, t=0.0, offsets=(-0.3, 0.0, 0.3)):
    """Keyframe `path` at subframes around Blender frame bf so motion blur sees it. fn(time_s) gives the value."""
    for off in offsets:
        setattr(owner, path, fn(t + off / fps))
        owner.keyframe_insert(path, frame=bf + off)


def static_scatter(name, source, coll, pos, idx, rz, scl, rot=None):
    n = len(pos)
    s = Scatter(name, source, n, coll)
    R = np.zeros((n, 3))
    R[:, 2] = rz
    if rot is not None:
        R = rot
    scl = np.asarray(scl, float)
    if scl.ndim == 1:
        scl = np.repeat(scl[:, None], 3, axis=1)
    s.set(pos=pos, idx=idx, rot=R, scl=scl)
    return s
