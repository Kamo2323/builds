"""Director's pyroclastic current: one roiling volume whose density is computed from the advancing front.

Replaces the mesh-billow version for S07a (seen from the town) and S07b (in the street).
Everything is in world metres, so the sizes below mean what they say.
"""
import bpy

import common


class _G:
    """Tiny shader-graph builder."""

    def __init__(self, tree):
        self.t = tree

    def node(self, kind, inputs=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.put(n.inputs[k], v)
        return n

    def put(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.t.links.new(value, socket)
        else:
            socket.default_value = value

    def m(self, op, a, b=None):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation = op
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        return n.outputs[0]

    def add(self, a, b):
        return self.m("ADD", a, b)

    def sub(self, a, b):
        return self.m("SUBTRACT", a, b)

    def mul(self, a, b):
        return self.m("MULTIPLY", a, b)

    def smooth(self, value, lo, hi, a=0.0, b=1.0):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.put(n.inputs["Value"], value)
        self.put(n.inputs["From Min"], lo)
        self.put(n.inputs["From Max"], hi)
        self.put(n.inputs["To Min"], a)
        self.put(n.inputs["To Max"], b)
        return n.outputs["Result"]

    def vec(self, x, y, z):
        return self.node("ShaderNodeCombineXYZ", {"X": x, "Y": y, "Z": z}).outputs[0]

    def noise(self, vector, size, detail=4.0, rough=0.62, distortion=0.0):
        n = self.node("ShaderNodeTexNoise", {"Vector": vector, "Scale": 1.0 / size, "Detail": detail,
                                             "Roughness": rough, "Distortion": distortion})
        return n.outputs["Fac"]

    def cells(self, vector, size, w=None):
        """Rounded bumps: distance to the nearest feature point. With w, the cells boil over time."""
        n = self.node("ShaderNodeTexVoronoi", feature="F1", voronoi_dimensions="4D" if w is not None else "3D")
        self.put(n.inputs["Vector"], vector)
        self.put(n.inputs["Scale"], 1.0 / size)
        if w is not None:
            self.put(n.inputs["W"], self.mul(w, size))
        return n.outputs["Distance"]

    def animated(self, name, keys):
        n = self.t.nodes.new("ShaderNodeValue")
        n.name = n.label = name
        for frame, value in keys:
            n.outputs[0].default_value = value
            n.outputs[0].keyframe_insert("default_value", frame=frame)
        return n.outputs[0]


def _material(cfg, frames):
    mat = bpy.data.materials.new("D_current_" + cfg["name"])
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    g = _G(tree)
    out = g.node("ShaderNodeOutputMaterial")
    pos = g.node("ShaderNodeNewGeometry").outputs["Position"]
    sep = g.node("ShaderNodeSeparateXYZ", {"Vector": pos})
    x, y, z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    a, b = frames

    front = g.animated("front", cfg["front"])
    churn = g.animated("churn", [(f, (f - a) / common.FPS) for f in range(a, b + 1)])

    # Domain warp so no edge is ever straight, carried with the front so lobes travel.
    carried = g.vec(x, g.sub(y, front), g.sub(z, g.mul(churn, cfg["rise"])))
    size1, size2, size3 = cfg["sizes"]
    amp1, amp2, amp3 = cfg["amps"]
    wx = g.mul(g.sub(g.noise(carried, size1 * 1.7, 2.0), 0.5), size1 * 0.9)
    wz = g.mul(g.sub(g.noise(g.node("ShaderNodeVectorMath", {0: carried, 1: (311.0, 57.0, 91.0)},
                                    operation="ADD").outputs[0], size1 * 1.3, 2.0), 0.5), size1 * 0.7)
    warped = g.node("ShaderNodeVectorMath", {0: carried, 1: g.vec(wx, wz, wz)}, operation="ADD").outputs[0]

    big = g.mul(g.sub(0.62, g.cells(warped, size1)), amp1)
    mid = g.mul(g.sub(0.62, g.cells(warped, size2)), amp2)
    fine = g.mul(g.sub(g.noise(warped, size3, 5.0, 0.66), 0.5), amp3)
    small = g.mul(g.sub(0.62, g.cells(warped, size2 * 0.38)), amp2 * 0.42)
    billow = g.add(g.add(big, mid), g.add(fine, small))

    # Ground under the current: the mountain profile for the vista, flat in the street.
    if cfg.get("mountain"):
        sx, sy, sz = common.SUMMIT
        dx, dy = g.sub(x, sx), g.sub(y, sy)
        dist = g.m("SQRT", g.add(g.mul(dx, dx), g.mul(dy, dy)))
        t = g.m("MINIMUM", g.m("DIVIDE", dist, 4550.0), 1.0)
        z0 = g.mul(g.m("POWER", g.sub(1.0, g.m("POWER", t, 1.03)), 2.5), sz)
    else:
        z0 = cfg["ground"]
    height = g.sub(z, z0)

    # Lobed front: some fingers run ahead of others. Higher parts lag, leaving an overhanging head.
    fingers = g.mul(g.sub(g.noise(g.vec(x, 0.0, g.mul(churn, cfg["rise"] * 0.6)), size1 * 1.5, 3.0), 0.5),
                    size1 * 2.0)
    behind = g.sub(g.sub(y, front), fingers)
    lag = g.mul(g.m("MAXIMUM", g.sub(height, cfg["head"] * 0.35), 0.0), 0.75)
    behind = g.add(g.sub(behind, lag), g.mul(billow, 0.8))

    head, body, run = cfg["head"], cfg["body"], cfg["run"]
    top = g.sub(g.smooth(behind, 0.0, run, head * 0.25, head),
                g.smooth(behind, run * 2.0, run * 7.0, 0.0, head - body))
    surface = g.add(g.sub(top, height), billow)
    soft = cfg["soft"]
    mask = g.mul(g.smooth(surface, -soft, soft), g.smooth(behind, -soft * 2.0, soft * 2.0))
    density = g.mul(mask, cfg["density"])

    # A thin skirt of grit running just ahead of the dense head.
    skirt = g.mul(g.smooth(g.add(behind, g.mul(fine, 3.0)), -run * 1.6, 0.0),
                  g.smooth(g.sub(g.mul(head, 0.22), height), 0.0, head * 0.2))
    density = g.add(density, g.mul(g.mul(skirt, g.noise(warped, size2, 3.0)), cfg["density"] * 0.10))

    # Darker, denser underside; paler ash up in the lit crowns.
    lift = g.smooth(g.add(height, g.mul(billow, 0.5)), 0.0, head)
    # crevice shading: compare the lumps here with those a step toward the sun
    kx, ky, kz = cfg["sun"]
    step = size2 * 0.55
    toward = g.node("ShaderNodeVectorMath", {0: warped, 1: (kx * step, ky * step, kz * step)},
                    operation="ADD").outputs[0]
    there = g.add(g.mul(g.sub(0.62, g.cells(toward, size2)), amp2), g.mul(g.sub(0.62, g.cells(toward, size1)), amp1))
    crown = g.smooth(g.sub(there, g.add(mid, big)), -amp2 * 0.55, amp2 * 0.45, 1.0, 0.0)
    lift = g.mul(g.add(g.mul(lift, 0.55), 0.45), g.add(g.mul(crown, 0.85), 0.15))
    col = g.node("ShaderNodeMix", data_type="RGBA")
    g.put(col.inputs["Factor"], lift)
    g.put(col.inputs["A"], cfg["low"] + (1.0,))
    g.put(col.inputs["B"], cfg["high"] + (1.0,))
    scatter = g.node("ShaderNodeVolumeScatter", {"Density": density, "Anisotropy": 0.25,
                                                 "Color": col.outputs["Result"]})
    g.put(out.inputs["Volume"], scatter.outputs[0])
    mat.cycles.volume_step_rate = cfg["step_rate"]
    return mat


def _domain(scene, name, lo, hi, mat):
    verts = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    return ob


def _path(a, b, knots):
    """Frame-by-frame front position, smooth through (frame, y) knots (Catmull-Rom)."""
    xs = [k[0] for k in knots]
    ys = [k[1] for k in knots]

    def slope(i):
        lo, hi = max(i - 1, 0), min(i + 1, len(xs) - 1)
        return (ys[hi] - ys[lo]) / (xs[hi] - xs[lo])

    out = []
    for f in range(a, b + 1):
        i = 0
        while i < len(xs) - 2 and f > xs[i + 1]:
            i += 1
        h = xs[i + 1] - xs[i]
        t = max(0.0, min(1.0, (f - xs[i]) / h))
        t2, t3 = t * t, t * t * t
        v = ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h * slope(i)
             + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h * slope(i + 1))
        out.append((f, v))
    return out


def build(scene, mode, frames):
    a, b = frames
    if mode == "vista":
        cfg = {
            "name": "vista", "mountain": True,
            "front": _path(a, b, [(a, 2900.0), (a + 24, 1750.0), (a + 48, 950.0), (b, 390.0)]),
            "head": 330.0, "body": 210.0, "run": 190.0, "soft": 14.0, "density": 0.040, "rise": 55.0,
            "sizes": (250.0, 100.0, 62.0), "amps": (210.0, 95.0, 120.0),
            "low": (0.085, 0.068, 0.056), "high": (0.82, 0.70, 0.57), "step_rate": 0.25,
            "sun": (-0.80, 0.30, 0.52),
        }
        _domain(scene, "D_current", (-2600.0, 230.0, -2.0), (2200.0, 5600.0, 1500.0), _material(cfg, frames))
        return {"events": [(a, "ash_avalanche", 0.68)]}
    cfg = {
        "name": "street", "ground": 2.4,
        "front": _path(a, b, [(a, 62.0), (a + 10, 36.0), (common.PDC_HIT - 6, 15.0), (common.PDC_HIT, -2.0),
                              (b, -26.0)]),
        "head": 15.0, "body": 11.0, "run": 8.0, "soft": 0.55, "density": 0.95, "rise": 3.5,
        "sizes": (9.0, 3.6, 2.2), "amps": (8.0, 3.4, 4.0),
        "low": (0.075, 0.060, 0.050), "high": (0.80, 0.68, 0.56), "step_rate": 0.4,
        "sun": (-0.78, 0.40, 0.48),
    }
    _domain(scene, "D_current", (-28.0, -30.0, 2.0), (28.0, 88.0, 34.0), _material(cfg, frames))
    return {"events": [(a, "surge_roar", 0.84), (common.PDC_HIT, "surge_hit", 1.0)]}


def column(scene, frames, cfg):
    """A churning eruption column over the summit: trunk, spreading head, self-lit internal lightning."""
    a, b = frames
    mat = bpy.data.materials.new("D_column")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    g = _G(tree)
    out = g.node("ShaderNodeOutputMaterial")
    pos = g.node("ShaderNodeNewGeometry").outputs["Position"]
    sep = g.node("ShaderNodeSeparateXYZ", {"Vector": pos})
    sx, sy, sz = common.SUMMIT
    px, py, pz = g.sub(sep.outputs["X"], sx), g.sub(sep.outputs["Y"], sy), g.sub(sep.outputs["Z"], sz)
    t = g.animated("time", [(f, (f - a) / common.FPS) for f in range(a, b + 1)])
    w = g.mul(t, cfg["boil"])
    carried = g.vec(px, py, g.sub(pz, g.mul(t, cfg["rise"])))
    wx = g.mul(g.sub(g.noise(carried, 900.0, 2.0), 0.5), 620.0)
    wz = g.mul(g.sub(g.noise(g.node("ShaderNodeVectorMath", {0: carried, 1: (1311.0, 557.0, 291.0)},
                                    operation="ADD").outputs[0], 800.0, 2.0), 0.5), 480.0)
    q = g.node("ShaderNodeVectorMath", {0: carried, 1: g.vec(wx, wz, wz)}, operation="ADD").outputs[0]
    big = g.mul(g.sub(0.62, g.cells(q, 620.0, w)), 470.0)
    mid = g.mul(g.sub(0.62, g.cells(q, 260.0, w)), 260.0)
    small = g.mul(g.sub(0.62, g.cells(q, 115.0)), 120.0)
    fine = g.mul(g.sub(g.noise(q, 95.0, 4.0, 0.65), 0.5), 190.0)
    billow = g.add(g.add(big, mid), g.add(small, fine))

    # trunk: narrow at the vent, widening upward, leaning a little downwind
    cx = g.mul(pz, cfg["lean"])
    dx = g.sub(px, cx)
    radial = g.m("SQRT", g.add(g.mul(dx, dx), g.mul(py, py)))
    radius = g.add(cfg["vent"], g.mul(g.m("MAXIMUM", pz, 0.0), cfg["flare"]))
    top = g.animated("top", cfg["top"])
    trunk = g.m("MINIMUM", g.sub(radius, radial), g.sub(top, pz))
    # head: a flattened, spreading mass that keeps widening
    cap_r = g.animated("cap", cfg["cap"])
    hx = g.sub(px, g.add(cfg["cap_h"] * cfg["lean"], 0.0))
    cap_radial = g.m("SQRT", g.add(g.mul(hx, hx), g.mul(g.mul(py, 0.85), g.mul(py, 0.85))))
    thick = g.mul(g.sub(1.0, g.m("DIVIDE", g.m("ABSOLUTE", g.sub(pz, cfg["cap_h"])), cfg["cap_t"])), cfg["cap_t"])
    cap = g.m("MINIMUM", g.sub(cap_r, cap_radial), thick)
    body = g.m("MAXIMUM", trunk, cap)
    sd = g.add(body, billow)
    base = g.smooth(pz, -260.0, 40.0)
    density = g.mul(g.mul(g.smooth(sd, -12.0, 18.0), base), cfg["density"])

    # self-shadow from one look toward the key light: how deep is the ash in that direction
    lx, ly, lz = cfg["key"]
    near = g.sub(sd, g.mul(billow, 0.0))
    qs = g.node("ShaderNodeVectorMath", {0: q, 1: (lx * 230.0, ly * 230.0, lz * 230.0)}, operation="ADD").outputs[0]
    big2 = g.mul(g.sub(0.62, g.cells(qs, 620.0, w)), 470.0)
    mid2 = g.mul(g.sub(0.62, g.cells(qs, 260.0, w)), 260.0)
    small2 = g.mul(g.sub(0.62, g.cells(qs, 115.0)), 120.0)
    ahead = g.add(g.add(big2, mid2), small2)
    here = g.add(g.add(big, mid), small)
    open_side = g.smooth(g.sub(ahead, here), -150.0, 110.0, 1.0, 0.0)
    # crevices dark, crowns bright; the whole column also shades from the warm base to the pale head
    facing = g.smooth(g.add(g.add(g.mul(dx, lx), g.mul(py, ly)), g.mul(here, 1.6)), -700.0, 750.0, 0.08, 1.0)
    lit = g.mul(open_side, facing)
    high = g.smooth(pz, 200.0, 2600.0)
    base_col = g.node("ShaderNodeMix", data_type="RGBA")
    g.put(base_col.inputs["Factor"], high)
    g.put(base_col.inputs["A"], cfg["low"] + (1.0,))
    g.put(base_col.inputs["B"], cfg["high"] + (1.0,))
    glow_col = g.node("ShaderNodeMix", data_type="RGBA")
    g.put(glow_col.inputs["Factor"], lit)
    g.put(glow_col.inputs["A"], cfg["shade"] + (1.0,))
    g.put(glow_col.inputs["B"], cfg["sun"] + (1.0,))

    scatter = g.node("ShaderNodeVolumeScatter", {"Density": g.mul(density, 0.12), "Anisotropy": 0.3,
                                                 "Color": base_col.outputs["Result"]})
    absorb = g.node("ShaderNodeVolumeAbsorption", {"Density": g.mul(density, 0.88),
                                                   "Color": (0.0, 0.0, 0.0, 1.0)})
    # the lower trunk sits in the shadow of the head and its own fallout
    rising = g.smooth(g.add(pz, g.mul(mid, 2.0)), 150.0, 2500.0, 0.42, 1.08)
    emit = g.node("ShaderNodeEmission", {"Color": glow_col.outputs["Result"],
                                         "Strength": g.mul(density, g.mul(rising, cfg["emit"]))})
    first = g.node("ShaderNodeAddShader")
    g.put(first.inputs[0], scatter.outputs[0])
    g.put(first.inputs[1], absorb.outputs[0])
    total = g.node("ShaderNodeAddShader")
    g.put(total.inputs[0], first.outputs[0])
    g.put(total.inputs[1], emit.outputs[0])
    shader = total.outputs[0]

    if cfg.get("flashes"):
        keys = []
        for f, *_ in cfg["flashes"]:
            keys += [(f - 1, 0.0), (f, 1.0), (f + 1, 0.22), (f + 2, 0.68), (f + 4, 0.0)]
        flash = []
        for i, (f, fx_, fz) in enumerate(cfg["flashes"]):
            power = g.animated(f"flash{i}", [(f - 1, 0.0), (f, 1.0), (f + 1, 0.22), (f + 2, 0.68), (f + 4, 0.0)])
            d = g.node("ShaderNodeVectorMath", {0: g.vec(px, pz, 0.0), 1: (fx_, fz, 0.0)}, operation="DISTANCE")
            fall = g.m("MAXIMUM", g.sub(1.0, g.m("DIVIDE", d.outputs["Value"], 1100.0)), 0.0)
            flash.append(g.mul(g.mul(fall, fall), power))
        inside = flash[0]
        for f in flash[1:]:
            inside = g.add(inside, f)
        veins = g.add(0.25, g.mul(g.smooth(g.cells(q, 210.0, w), 0.3, 0.9), 1.5))
        bolt = g.node("ShaderNodeEmission", {"Color": (0.55, 0.66, 1.0, 1.0),
                                             "Strength": g.mul(g.mul(g.mul(density, inside), veins), cfg["flash_gain"])})
        more = g.node("ShaderNodeAddShader")
        g.put(more.inputs[0], shader)
        g.put(more.inputs[1], bolt.outputs[0])
        shader = more.outputs[0]

    g.put(out.inputs["Volume"], shader)
    mat.cycles.volume_step_rate = cfg.get("step_rate", 0.2)
    reach = cfg["reach"]
    ob = _domain(scene, "D_column", (sx - reach, sy - reach * 0.8, sz - 280.0),
                 (sx + reach, sy + reach * 0.6, sz + cfg["cap_h"] + cfg["cap_t"] + 700.0), mat)
    ob.visible_shadow = False  # its gaps would dapple the mountain like snow
    return ob


def column_config(shot, frames):
    a, b = frames
    cfg = {
        "boil": 0.16, "rise": 120.0, "lean": 0.07, "vent": 430.0, "flare": 0.19,
        "cap_h": 3000.0, "cap_t": 750.0, "reach": 4600.0,
        "top": [(a, 3200.0), (b, 3350.0)], "cap": [(a, 2400.0), (b, 3000.0)],
        "density": 0.034, "emit": 1.0, "key": (-0.74, -0.52, 0.42),
        "low": (0.30, 0.25, 0.22), "high": (0.62, 0.58, 0.54),
        "shade": (0.020, 0.015, 0.020), "sun": (0.52, 0.36, 0.26),
        "flash_gain": 4.0,
    }
    if shot == "S01":
        cfg["flashes"] = [(6, -250.0, 1900.0), (58, 300.0, 2300.0), (112, -500.0, 2700.0)]
    elif shot == "S07a":
        cfg["sun"] = (0.42, 0.24, 0.16)
        cfg["shade"] = (0.022, 0.018, 0.022)
        cfg["flashes"] = [(a + 17, 250.0, 2200.0), (a + 49, -350.0, 1700.0)]
    return cfg
