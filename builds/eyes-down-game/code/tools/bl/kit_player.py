"""The player's wet gloves, sleeves, coat, legs, boots and the pulse gun.

View-model space: +Y forward, +X right, +Z up. The right glove and the gun share the grip as origin.
"""
import math

import bpy
from mathutils import Matrix, noise

from edlib import Mesh, V, T, RZ, RX, RY, S, rng, smoothstep, preview_material, catenary


# ------------------------------------------------------------------ organic glove via voxel remesh
def _remesh(blobs, voxel=0.0017, smooth=4, name="glove", key="glove"):
    """blobs: Mesh made of overlapping tubes and spheres. Returns a Blender mesh fused into one skin."""
    me = blobs.data(name + "_src")
    ob = bpy.data.objects.new(name + "_src", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("remesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    sm = ob.modifiers.new("smooth", "SMOOTH")
    sm.factor = 0.6
    sm.iterations = smooth
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    out.name = name
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    out.materials.clear()
    out.materials.append(preview_material(key))
    out.polygons.foreach_set("use_smooth", [True] * len(out.polygons))
    out.update()
    return out


def _to_mesh(me):
    """Pull a Blender mesh back into the builder so details can be merged onto it."""
    m = Mesh()
    base = len(m.v)
    m.v.extend(tuple(v.co) for v in me.vertices)
    keys = [mt.name.split(".")[0] for mt in me.materials]
    for p in me.polygons:
        m._emit([base + i for i in p.vertices], keys[p.material_index], [(0, 0)] * len(p.vertices), True)
    return m


def _finger(b, pts, radius):
    pts = [V(p) for p in pts]
    for i in range(len(pts) - 1):
        r0 = radius * (1.0 - 0.10 * i)
        r1 = radius * (1.0 - 0.10 * (i + 1))
        b.tube([pts[i], pts[i + 1]], lambda s, r0=r0, r1=r1: r0 + (r1 - r0) * s, "glove", seg=14, caps=True)
        b.sphere(pts[i], r0 * 1.04, "glove", 14, 10)
    b.sphere(pts[-1], radius * (1.0 - 0.10 * (len(pts) - 1)) * 0.98, "glove", 14, 10)


def _details(m, fingers, radius):
    """Knuckle pads, stitched seams and grip rubber on top of the fused glove."""
    for pts in fingers:
        pts = [V(p) for p in pts]
        for i in (0, 1):
            d = (pts[i + 1] - pts[i]).normalized()
            out = (pts[i] - (pts[0] + pts[-1]) / 2)
            out -= d * out.dot(d)
            if out.length < 1e-4:
                continue
            out.normalize()
            p = pts[i] + out * (radius * (0.92 - 0.1 * i))
            rot = out.to_track_quat("Z", "Y").to_matrix()
            m.box(p, (radius * 1.05, radius * 1.15, radius * 0.30), "glove_pad", rot=rot, bevel=radius * 0.14)


def right_hand():
    """Gloved right hand wrapped round the pistol grip."""
    b = Mesh()
    r = 0.0106
    fingers = []
    for k, z in enumerate((-0.010, -0.032, -0.053)):
        pts = [(0.027, 0.010, z + 0.006), (0.020, 0.035, z + 0.002), (-0.006, 0.040, z), (-0.020, 0.022, z - 0.003)]
        _finger(b, pts, r * (1.0 - 0.07 * k))
        fingers.append(pts)
    index = [(0.027, 0.012, 0.020), (0.020, 0.047, 0.022), (0.007, 0.066, 0.016), (-0.006, 0.062, 0.008)]
    _finger(b, index, r)
    fingers.append(index)
    thumb = [(0.026, -0.030, 0.002), (0.004, -0.032, 0.028), (-0.022, -0.012, 0.030), (-0.024, 0.022, 0.032)]
    _finger(b, thumb, 0.0125)
    b.sphere((0.030, -0.004, -0.012), 0.033, "glove", 24, 16, scale=(0.55, 1.05, 1.42))
    b.sphere((0.026, -0.030, -0.030), 0.028, "glove", 24, 16, scale=(0.78, 1.0, 1.2))
    b.tube([(0.030, -0.022, -0.022), (0.038, -0.056, -0.044), (0.046, -0.082, -0.058)], lambda s: 0.030 - 0.002 * s, "glove", seg=20)
    b.sphere((0.012, -0.030, 0.008), 0.018, "glove", 18, 12)
    m = _to_mesh(_remesh(b, name="glove_r"))
    _details(m, fingers, r)
    d = (V((0.046, -0.082, -0.058)) - V((0.030, -0.022, -0.022))).normalized()
    w = V((0.042, -0.070, -0.052))
    rot = d.to_track_quat("Z", "Y").to_matrix()
    m.push(Matrix.Translation(w) @ rot.to_4x4())
    m.lathe([(0.0315, -0.014), (0.0345, -0.010), (0.0345, 0.014), (0.0318, 0.018)], "glove_pad", seg=36)
    m.box((0.0342, 0.0, 0.002), (0.006, 0.026, 0.02), "gun_metal", bevel=0.002)
    m.pop()
    for dz in (-0.010, -0.032):
        m.tube([(0.047, -0.030, dz - 0.012), (0.047, 0.012, dz), (0.036, 0.030, dz + 0.004)], 0.0011, "glove_pad", seg=6, caps=False)
    return m


def left_hand():
    """Relaxed left glove. Origin at the wrist, fingers toward +Y, palm down."""
    b = Mesh()
    r = 0.0105
    fingers = []
    for k, (x, ln) in enumerate(((0.028, 0.080), (0.009, 0.088), (-0.011, 0.082), (-0.029, 0.066))):
        k0 = V((x, 0.080 - abs(x) * 0.25, 0.004))
        k1 = k0 + V((x * 0.12, ln * 0.45, -0.010))
        k2 = k1 + V((x * 0.06, ln * 0.33, -0.017))
        k3 = k2 + V((0, ln * 0.18, -0.015))
        pts = [k0, k1, k2, k3]
        _finger(b, pts, r * (1 - 0.05 * k))
        fingers.append(pts)
        b.tube([(x * 0.6, 0.012, 0.0), k0], 0.0135, "glove", seg=14)
    thumb = [(0.032, 0.018, -0.004), (0.055, 0.048, -0.016), (0.060, 0.074, -0.030)]
    _finger(b, thumb, 0.0128)
    b.sphere((0.002, 0.040, 0.0), 0.040, "glove", 28, 18, scale=(1.02, 1.12, 0.40))
    b.sphere((0.026, 0.028, -0.006), 0.024, "glove", 20, 14, scale=(0.9, 1.3, 0.75))
    b.tube([(0, 0.022, 0), (0, -0.026, 0.0)], lambda s: 0.031, "glove", seg=22)
    m = _to_mesh(_remesh(b, name="glove_l"))
    _details(m, fingers, r)
    m.push(Matrix.Translation((0, -0.012, 0)) @ RX(-90))
    m.lathe([(0.0325, -0.016), (0.036, -0.012), (0.036, 0.013), (0.033, 0.017)], "glove_pad", seg=36)
    m.pop()
    m.box((0.0, -0.012, 0.0365), (0.036, 0.026, 0.008), "gun_metal", bevel=0.003)
    m.box((0.0, -0.012, 0.041), (0.022, 0.013, 0.002), "gun_core", bevel=0.0007)
    for x in (-0.019, 0.0, 0.019):
        m.tube([(x * 0.7, 0.012, 0.017), (x, 0.062, 0.019)], 0.0011, "glove_pad", seg=6, caps=False)
    return m


def forearm(length=0.30):
    """Wet coat sleeve. Origin at the elbow, runs along +Y to the wrist."""
    m = Mesh()
    nu, nv = 56, 48
    rows = []
    for j in range(nv + 1):
        q = j / nv
        rad = 0.056 - 0.019 * q ** 0.8
        row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            fold = 0.0045 * math.sin(q * 34 + 2.2 * math.sin(a + q * 3)) * (1 - smoothstep(0.55, 0.9, q))
            wr = 0.0035 * noise.noise(V((math.cos(a) * 2.6, math.sin(a) * 2.6, q * 9.0))) + 0.0016 * noise.noise(V((a * 7, q * 31, 2)))
            rr = rad + fold + wr
            row.append((rr * math.cos(a), q * length, rr * math.sin(a)))
        rows.append(row)
    m.grid(rows, "coat_sleeve", close_u=True, uv_scale=(1.0, 1.0))
    for y, rad in ((length - 0.012, 0.0405), (length - 0.040, 0.0425)):
        m.torus((0, y, 0), rad, 0.0032, "coat_sleeve", axis="Y", nu=56, nv=8)
    m.box((0.0, length - 0.026, 0.0425), (0.030, 0.022, 0.006), "gun_dark", bevel=0.002)
    seam = [(0.0, q * length, (0.0568 - 0.019 * q ** 0.8)) for q in [i / 24 for i in range(25)]]
    m.tube(seam, 0.0015, "glove_pad", seg=6, caps=False)
    return m


# ------------------------------------------------------------------ pulse gun
def gun_body():
    m = Mesh()
    # grip, raked
    outline = [(-0.030, -0.068), (-0.001, -0.066), (0.022, 0.030), (0.028, 0.046), (-0.020, 0.046), (-0.024, 0.020), (-0.038, -0.060)]
    m.prism(outline, 0.028, "gun_dark", axis="X", at=-0.014)
    for k in range(7):
        z = -0.050 + k * 0.011
        m.box((0.0, -0.020 + z * 0.22, z), (0.031, 0.036, 0.0042), "rubber", bevel=0.0016)
    m.box((0.0, -0.022, -0.072), (0.034, 0.046, 0.012), "gun_metal", bevel=0.003)
    # trigger and guard
    m.tube([(0.0, 0.020, 0.040), (0.0, 0.026, 0.020), (0.0, 0.022, 0.006)], 0.0036, "chrome", seg=8)
    m.tube([(0.0, 0.006, -0.010), (0.0, 0.044, -0.008), (0.0, 0.058, 0.012), (0.0, 0.056, 0.042)], 0.0038, "gun_metal", seg=8)
    # frame and receiver
    m.box((0.0, 0.040, 0.056), (0.034, 0.150, 0.028), "gun_metal", bevel=0.006)
    m.box((0.0, 0.030, 0.082), (0.042, 0.160, 0.030), "gun_dark", bevel=0.008)
    for s in (-1, 1):
        m.box((s * 0.022, 0.018, 0.078), (0.006, 0.096, 0.030), "gun_metal", bevel=0.002)
        for y, z in ((-0.022, 0.068), (-0.022, 0.088), (0.058, 0.068), (0.058, 0.088)):
            m.sphere((s * 0.0255, y, z), 0.0032, "chrome", 8, 5)
        m.box((s * 0.0256, 0.018, 0.078), (0.0012, 0.060, 0.0045), "gun_core")
        m.box((s * 0.0253, 0.000, 0.091), (0.0014, 0.026, 0.0035), "gun_accent")
    for k in range(8):
        m.box((0.0, -0.040 + k * 0.011, 0.099), (0.026, 0.0045, 0.007), "gun_metal", bevel=0.0012)
    # rear housing and sights
    m.box((0.0, -0.062, 0.076), (0.046, 0.034, 0.042), "gun_metal", bevel=0.01)
    m.box((0.0, -0.080, 0.076), (0.022, 0.004, 0.018), "gun_core", bevel=0.001)
    for s in (-1, 1):
        m.box((s * 0.010, -0.062, 0.103), (0.005, 0.012, 0.012), "gun_dark", bevel=0.0012)
    m.box((0.0, 0.104, 0.104), (0.004, 0.012, 0.014), "gun_dark", bevel=0.001)
    m.sphere((0.0, 0.098, 0.108), 0.0017, "lamp_red", 6, 4)
    # coil chamber: a glowing core behind slats
    m.tube([(0.0, 0.112, 0.074), (0.0, 0.190, 0.074)], 0.0105, "gun_core", seg=20)
    m.lathe_y = None
    for y in (0.112, 0.190):
        m.push(T(0.0, y, 0.074) @ RX(-90))
        m.lathe([(0.012, -0.007), (0.027, -0.006), (0.029, 0.0), (0.027, 0.006), (0.012, 0.007)], "gun_metal", seg=28)
        m.pop()
    for k in range(6):
        a = math.pi * 2 * k / 6 + math.pi / 6
        m.box((0.022 * math.cos(a), 0.151, 0.074 + 0.022 * math.sin(a)), (0.008, 0.078, 0.008), "gun_dark", bevel=0.002)
    for k in range(4):
        m.torus((0.0, 0.127 + k * 0.018, 0.074), 0.0165, 0.0028, "chrome", axis="Y", nu=36, nv=8)
    # emitter prongs
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3
        ca, sa = math.cos(a), math.sin(a)
        pts = [(0.020 * ca, 0.190, 0.074 + 0.020 * sa), (0.026 * ca, 0.222, 0.074 + 0.026 * sa), (0.015 * ca, 0.246, 0.074 + 0.015 * sa)]
        m.tube(pts, lambda s: 0.0052 - 0.0022 * s, "gun_metal", seg=10)
        m.sphere(pts[-1], 0.0032, "gun_core", 8, 5)
    m.push(T(0.0, 0.196, 0.074) @ RX(-90))
    m.lathe([(0.0, 0.0), (0.013, 0.0), (0.013, 0.006), (0.0085, 0.006), (0.0085, 0.001)], "gun_dark", seg=24)
    m.pop()
    # cable from grip base to the rear housing
    m.tube([(0.012, -0.032, -0.070), (0.028, -0.066, -0.040), (0.028, -0.074, 0.030), (0.016, -0.076, 0.064)], 0.0045, "cable", seg=8)
    return m


def gun_ring():
    """Three spinning vanes around the emitter, separate so the game can rotate them."""
    m = Mesh()
    m.torus((0, 0, 0), 0.031, 0.0026, "gun_metal", axis="Y", nu=48, nv=8)
    for k in range(3):
        a = k * 2 * math.pi / 3
        m.box((0.035 * math.cos(a), 0, 0.035 * math.sin(a)), (0.008, 0.012, 0.008), "gun_accent", bevel=0.002)
        m.sphere((0.040 * math.cos(a), 0, 0.040 * math.sin(a)), 0.0022, "gun_core", 6, 4)
    return m


# ------------------------------------------------------------------ body
def coat():
    """Coat seen when looking down. Origin at the hips; rises to the chest, open hem over the thighs."""
    m = Mesh()
    nu, nv = 64, 44
    rows = []
    for j in range(nv + 1):
        q = j / nv
        z = -0.30 + 0.70 * q
        if q < 0.40:
            rx, ry = 0.215 - 0.05 * q, 0.150 - 0.04 * q
        else:
            u = (q - 0.40) / 0.60
            rx, ry = 0.195 + 0.02 * math.sin(u * 2.8), 0.134 + 0.012 * math.sin(u * 3.0)
            if u > 0.82:
                rx *= 1 - (u - 0.82) * 1.8
                ry *= 1 - (u - 0.82) * 1.8
        row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            fold = 0.012 * math.sin(a * 7 + z * 9) * (1 - q) ** 1.4 + 0.007 * noise.noise(V((a * 3.0, z * 11.0, 4.0)))
            front = max(0.0, math.sin(a))
            gap = 0.018 * math.exp(-((a - math.pi / 2) / 0.05) ** 2) * (1.0 - smoothstep(0.55, 0.80, q))
            row.append(((rx + fold) * math.cos(a), (ry + fold - gap) * math.sin(a) - 0.015, z + 0.01 * front * math.sin(a * 3)))
        rows.append(row)
    m.grid(rows, "coat_sleeve", close_u=True, uv_scale=(2.0, 1.0))
    top = rows[-1]
    neck = [(p[0] * 0.45, p[1] * 0.45 - 0.008, p[2] + 0.028) for p in top]
    m.grid([top, neck], "coat_sleeve", close_u=True)
    m.face(neck, "jacket")                                      # closed, so looking down never shows the inside
    m.tube(neck + [neck[0]], 0.013, "glove_pad", seg=10, caps=False)
    front = [(0.0, 0.119 - 0.0, -0.27), (0.0, 0.112, -0.10), (0.0, 0.112, 0.06), (0.0, 0.118, 0.18), (0.0, 0.112, 0.26)]
    m.tube(front, 0.0035, "gun_metal", seg=8)
    for z in (0.03, 0.22):
        for s in (-1, 1):
            m.box((s * 0.085, 0.112 + (0.008 if z > 0.1 else 0.0), z), (0.085, 0.012, 0.055), "coat_sleeve", bevel=0.005)
            m.box((s * 0.085, 0.120 + (0.008 if z > 0.1 else 0.0), z + 0.012), (0.082, 0.006, 0.018), "glove_pad", bevel=0.002)
    belt = []
    for i in range(65):
        a = 2 * math.pi * i / 64
        belt.append((0.198 * math.cos(a), 0.130 * math.sin(a) - 0.015, -0.035))
    m.tube(belt, 0.016, "glove_pad", seg=10, caps=False)
    m.box((0.0, 0.128, -0.035), (0.06, 0.018, 0.042), "gun_metal", bevel=0.004)
    m.box((-0.13, 0.100, -0.09), (0.07, 0.05, 0.09), "gun_dark", bevel=0.012)
    return m


def _leg_segment(length, r0, r1, seed):
    """Origin at the top joint, extends down -Z."""
    m = Mesh()
    nu, nv = 40, 30
    rows = []
    for j in range(nv + 1):
        q = j / nv
        rad = r0 + (r1 - r0) * q
        row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            wr = 0.0065 * noise.noise(V((math.cos(a) * 2.2, math.sin(a) * 2.2, q * 8 + seed)))
            fold = 0.004 * math.sin(q * 40 + 3 * math.sin(a)) * smoothstep(0.65, 0.95, q)
            # soft diagonal creases where the cloth bunches below the hip
            fold += 0.0055 * math.sin(q * 27 + 2.2 * math.cos(a * 2 + seed)) * (1.0 - smoothstep(0.30, 0.55, q)) * smoothstep(0.04, 0.14, q)
            rr = rad + wr + fold
            row.append((rr * math.cos(a), rr * math.sin(a), 0.02 - (length + 0.04) * q))
        rows.append(row)
    m.grid(rows, "trousers", close_u=True, flip=True)
    m.sphere((0, 0, 0), r0 * 0.99, "trousers", 24, 14)
    return m


def thigh():
    m = _leg_segment(0.44, 0.088, 0.064, 1)
    m.box((0.078, 0.0, -0.22), (0.022, 0.09, 0.13), "gun_dark", bevel=0.008)
    m.box((0.090, 0.0, -0.165), (0.010, 0.096, 0.030), "glove_pad", bevel=0.003)
    # one flat strap, and the raised seam down the front of the trouser leg
    m.torus((0, 0, -0.27), 0.0765, 0.0045, "glove_pad", axis="Z", nu=40, nv=8)
    seam = [(0.004, 0.0885 - 0.024 * k / 12, -0.02 - 0.40 * k / 12) for k in range(13)]
    m.tube(seam, 0.0014, "trousers", seg=6, caps=False)
    return m


def shin():
    m = _leg_segment(0.43, 0.062, 0.050, 5)
    m.sphere((0, 0.028, -0.008), 0.055, "glove_pad", 24, 14, scale=(1.05, 0.75, 1.15))
    return m


def boot():
    """Origin at the ankle joint, toe toward +Y; sole 0.1 m below."""
    m = Mesh()
    base = -0.10
    m.push(T(0, 0, base))
    m.lathe([(0.066, 0.30), (0.070, 0.29), (0.062, 0.20), (0.056, 0.13), (0.064, 0.08), (0.058, 0.06)], "boot", seg=32)
    m.torus((0, 0, 0.30), 0.068, 0.006, "glove_pad", axis="Z", nu=32, nv=8)
    m.sphere((0, 0.062, 0.062), 0.066, "boot", 32, 20, scale=(0.96, 1.66, 0.78))
    m.sphere((0, -0.008, 0.080), 0.066, "boot", 28, 18, scale=(0.95, 1.08, 1.0))
    outline = []
    for k in range(36):
        a = 2 * math.pi * k / 36
        x, y = 0.069 * math.cos(a), 0.142 * math.sin(a)
        y += 0.045
        if y > 0.11:
            x *= 0.93
        outline.append((x, y))
    m.prism(outline, 0.028, "rubber", axis="Z", at=0.0)
    for k in range(7):
        m.box((0, -0.072 + k * 0.040, 0.005), (0.118, 0.016, 0.010), "rubber")
    welt = [(x * 1.01, y, 0.030) for x, y in outline] + [(outline[0][0] * 1.01, outline[0][1], 0.030)]
    m.tube(welt, 0.0035, "glove_pad", seg=6, caps=False)
    for k in range(5):
        y = 0.052 + k * 0.014
        z = 0.147 - k * 0.0125 - (k ** 2) * 0.0006
        m.tube([(-0.030, y, z - 0.006), (0.0, y + 0.004, z + 0.004), (0.030, y, z - 0.006)], 0.0030, "cable", seg=8, caps=False)
    m.torus((0, 0, 0.135), 0.061, 0.0062, "glove_pad", axis="Z", nu=32, nv=8)
    m.box((0.066, 0, 0.135), (0.012, 0.030, 0.022), "gun_metal", bevel=0.003)
    m.pop()
    return m


# ------------------------------------------------------------------ previews
GRIP = (0.165, 0.43, -0.205)
ELBOW_R = (0.34, 0.11, -0.40)
WRIST_L = (-0.20, 0.40, -0.235)
ELBOW_L = (-0.36, 0.14, -0.42)


def _aim_y(origin, target):
    return (V(target) - V(origin)).to_track_quat("Y", "Z").to_euler()


def preview_viewmodel(add):
    add(gun_body(), "gun", loc=GRIP)
    add(gun_ring(), "ring", loc=(GRIP[0], GRIP[1] + 0.215, GRIP[2] + 0.074))
    add(right_hand(), "rh", loc=GRIP)
    wr = V(GRIP) + V((0.046, -0.082, -0.058))
    add(forearm((wr - V(ELBOW_R)).length), "fa_r", loc=ELBOW_R, rot=_aim_y(ELBOW_R, wr))
    rot = _aim_y(ELBOW_L, WRIST_L)
    add(left_hand(), "lh", loc=WRIST_L, rot=rot)
    add(forearm((V(WRIST_L) - V(ELBOW_L)).length), "fa_l", loc=ELBOW_L, rot=rot)


def preview_legs(add):
    hip = -0.74
    add(coat(), "coat", loc=(0, -0.11, hip))
    for s in (-1, 1):
        x = s * 0.10
        add(thigh(), f"th{s}", loc=(x, -0.02, hip))
        add(shin(), f"sh{s}", loc=(x, -0.02, hip - 0.44))
        add(boot(), f"bt{s}", loc=(x, -0.02 + s * 0.08, hip - 0.87))
