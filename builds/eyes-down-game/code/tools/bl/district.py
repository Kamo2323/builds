"""The playable district as data: meshes, instances, lights, gameplay actors, collision and rain cover.

Design space: metres, +Y is up the street toward the eye, +X right, +Z up.
Street walls at x = +/-7.4. Walkable street y -6..84. Alley and roof to the west, metro to the east.
"""
import json
import math

import bpy
from mathutils import Matrix, Vector

import edlib
from edlib import Mesh, V, T, RZ, RX, RY, S, rng, catenary
import kit_arch as A
import kit_props as P
import kit_eye as E
import kit_people as C
import kit_player as K
import kit_air
import kit_dress as DR

WALL_X = 7.4
EYE = (0.0, 90.0, 33.0)
STREET_Y = (-30.0, 150.0)

ALLEY_Y = (25.3, 28.7)
METRO_Y = (31.3, 34.7)


class District:
    def __init__(self):
        self.meshes, self.inst, self.lights, self.actors, self.blockers, self.covers = {}, [], [], [], [], []

    # -- meshes
    def mesh(self, name, factory):
        if name not in self.meshes:
            got = factory()
            self.meshes[name] = got.data(name) if isinstance(got, Mesh) else got
            self.meshes[name].name = name
        return self.meshes[name]

    def place(self, name, factory, mat, group="misc", shadow=True):
        self.mesh(name, factory)
        self.inst.append(dict(mesh=name, m=mat.copy(), group=group, shadow=shadow))

    def box(self, key, centre, size, group="fill", bevel=False):
        """A plain block of one material, instanced from a unit cube (textures are world-aligned)."""
        name = f"SM_box_{key}"
        def make():
            m = Mesh()
            m.box((0, 0, 0), (1, 1, 1), key)
            return m
        self.place(name, make, T(*centre) @ S(*size), group)

    # -- collision, cover, lights, actors
    def blocker(self, centre, size, yaw=0.0, pitch=0.0, roll=0.0, surface="stone"):
        self.blockers.append(dict(m=T(*centre) @ RZ(yaw) @ RX(pitch) @ RY(roll), size=list(size), surface=surface))

    def floor(self, x0, x1, y0, y1, z, surface="stone", thick=0.4):
        self.blocker(((x0 + x1) / 2, (y0 + y1) / 2, z - thick / 2), (x1 - x0, y1 - y0, thick), surface=surface)

    def wall_block(self, x0, x1, y0, y1, z0, z1):
        self.blocker(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))

    def cover(self, x0, x1, y0, y1, z, kind="solid"):
        self.covers.append(dict(x0=x0, x1=x1, y0=y0, y1=y1, z=z, kind=kind))

    def light(self, kind, pos, color, lm, radius, aim=None, cone=60.0, inner=20.0, size=None, shadows=False,
              vol=1.0, flicker=0.0, tag=""):
        d = None
        if aim is not None:
            v = V(aim) - V(pos)
            d = list(v.normalized())
        self.lights.append(dict(type=kind, p=list(pos), color=list(color), lm=lm, radius=radius, dir=d, cone=cone,
                                inner=inner, size=list(size) if size else None, shadows=shadows, vol=vol,
                                flicker=flicker, tag=tag))

    def actor(self, kind, mat, **kw):
        self.actors.append(dict(type=kind, m=mat.copy(), **kw))


D = District()

COLD = (0.66, 0.82, 1.0)
RED = (1.0, 0.10, 0.05)
SODIUM = (1.0, 0.52, 0.18)
WARM = (1.0, 0.68, 0.36)


# ================================================================== helpers for wall runs
def west_wall(name, factory, y, x=-WALL_X, group="street"):
    """Module facing +X, covering y..y+6."""
    D.place(name, factory, T(x, y, 0), group)


def east_wall(name, factory, y, x=WALL_X, group="street"):
    """Module facing -X, covering y..y+6."""
    D.place(name, factory, T(x, y + 6, 0) @ RZ(180), group)


def south_facing(name, factory, x0, y, z=0.0, sx=1.0, group="alley"):
    """Module facing -Y, covering x0..x0+6*sx."""
    D.place(name, factory, T(x0, y, z) @ RZ(-90) @ S(1, sx, 1), group)


def north_facing(name, factory, x1, y, z=0.0, sx=1.0, group="alley"):
    """Module facing +Y, covering x1-6*sx..x1."""
    D.place(name, factory, T(x1, y, z) @ RZ(90) @ S(1, sx, 1), group)


def facade_factory(v):
    return lambda: A.facade(v)


def pod_factory(v):
    return lambda: A.podium(v)


def portal_module(open_y0, open_y1, height):
    """Upper storey and deck with a passage underneath, 6 m wide."""
    def make():
        r = rng(91)
        m = Mesh()
        A.wall(m, [(open_y0, open_y1, 0.0, height)], 0.0, 4.6, "concrete")
        A.reveals(m, (open_y0, open_y1, 0.0, height), 0.6, "concrete_dark")
        for y in (open_y0 - 0.16, open_y1 + 0.16):
            m.box((0.14, y, height / 2), (0.34, 0.32, height), "concrete_pale", bevel=0.04)
            for z in (0.5, 1.3, 2.1, 2.9):
                m.box((0.315, y, z), (0.02, 0.2, 0.06), "paint_ochre", bevel=0.006)
        m.box((0.16, (open_y0 + open_y1) / 2, height + 0.2), (0.4, open_y1 - open_y0 + 0.9, 0.42), "iron", bevel=0.05)
        for k in range(8):
            m.sphere((0.37, open_y0 + (open_y1 - open_y0) * k / 7, height + 0.2), 0.025, "rust", 8, 5)
        A.junction(m, 0.0, 0.45, 1.7, 0.4, 0.7, 0.16, r)
        A.pipe_run(m, 0.12, 5.6, 0.0, 4.6, 0.08)
        A._deck(m, r, 0)
        return m
    return make


# ================================================================== street
def street():
    order = [2, 0, 1, 5, 3, 4, 0, 2, 1, 3, 5, 4]
    for i in range(-5, 23):
        y = i * 6.0
        v = order[(i + 24) % len(order)]
        if i == 4:        # y 24..30 west: the alley mouth
            west_wall("SM_portal_alley", portal_module(ALLEY_Y[0] - 24, ALLEY_Y[1] - 24, 4.0), y)
        else:
            west_wall(f"SM_pod{v}", pod_factory(v), y)
        v2 = order[(i + 24 + 5) % len(order)]
        if i == 5:        # y 30..36 east: metro entrance
            east_wall("SM_portal_metro", portal_module(36 - METRO_Y[1], 36 - METRO_Y[0], 3.4), y)
        else:
            east_wall(f"SM_pod{v2}", pod_factory(v2), y)
        # lights that belong to the modules
        for side, var in ((-1, v), (1, v2)):
            if (side < 0 and i == 4) or (side > 0 and i == 5) or not -14 < y < 96:
                continue
            yc = y + 3.0
            x = side * (WALL_X - 0.35)
            if var == 0:
                D.light("point", (side * (WALL_X - 0.45), yc, 3.38), COLD, 420, 7.0, vol=0.6)
            elif var == 2:
                D.light("rect", (side * (WALL_X + 0.5), yc + side * 0.15, 2.7), WARM, 420, 9.0, aim=(0, yc, 0.4), size=(3.6, 0.5), vol=1.4)
                D.light("point", (side * (WALL_X + 1.1), yc, 1.9), WARM, 380, 4.0, vol=0.2)
            elif var == 5:
                for k in range(3):
                    D.light("point", (side * (WALL_X - 0.4), y + 1.4 + k * 1.6, 3.18), COLD, 130, 4.5, vol=0.4)

    # collision: walls with gaps at the two passages
    for side in (-1, 1):
        gap = ALLEY_Y if side < 0 else METRO_Y
        x0, x1 = (-WALL_X - 1.0, -WALL_X + 0.05) if side < 0 else (WALL_X - 0.05, WALL_X + 1.0)
        D.wall_block(x0, x1, -36, gap[0], 0, 12)
        D.wall_block(x0, x1, gap[1], 140, 0, 12)
        for i in range(-5, 23):                       # buttresses
            y = i * 6.0
            if (side < 0 and i == 4) or (side > 0 and i == 5):
                continue
            yb = y + 0.28 if side < 0 else y + 5.72
            D.blocker((side * (WALL_X - 0.45), yb, 1.2), (0.95, 0.72, 2.4))
        D.cover(min(side * 6.1, side * 7.4), max(side * 6.1, side * 7.4), -30, 140, 5.1)
    D.cover(-48, -7.4, -40, ALLEY_Y[0], 40)
    D.cover(-48, -25.4, ALLEY_Y[0], 110, 40)
    D.cover(-17.4, -7.4, ALLEY_Y[1], 46, 10.1)
    D.cover(-25.4, -7.4, 46, 110, 40)
    D.cover(-25.4, -17.4, 40, 46, 40)
    D.cover(7.4, 48, -40, 110, 40)

    # ground
    D.place("SM_ground_street", lambda: P.ground_quad(-WALL_X, WALL_X, STREET_Y[0], STREET_Y[1], "street", 0.0, 6.0), Matrix.Identity(4), "ground")
    D.floor(-WALL_X - 0.2, WALL_X + 0.2, STREET_Y[0], STREET_Y[1], 0.0, surface="water")
    r = rng(5150)
    for side in (-1, 1):
        for i in range(-5, 22):
            y = i * 6.0
            if (side < 0 and i == 4) or (side > 0 and i == 5):
                continue
            if side < 0:
                D.place("SM_curb", P.curb, T(-WALL_X, y, 0), "ground")
            else:
                D.place("SM_curb", P.curb, T(WALL_X, y + 6, 0) @ RZ(180), "ground")
    for k in range(120):                               # broken slabs, mostly near the walls
        side = r.choice((-1, 1))
        x = side * (WALL_X - 0.45 - abs(r.gauss(0, 1.1)))
        y = r.uniform(-8, 92)
        if abs(x) < 0.8:
            continue
        v = r.randrange(5)
        D.place(f"SM_slab{v}", lambda v=v: P.slab(v), T(x, y, r.uniform(-0.012, 0.0)) @ RZ(r.uniform(0, 360)) @ S(r.uniform(0.7, 1.5)), "ground")
    for y in (-1.0, 9.0, 18.6, 29.0, 39.5, 52.0, 66.0, 80.0):
        for side in (-1, 1):
            D.place("SM_grate", P.grate, T(side * 2.25, y + (1.4 if side > 0 else 0), 0.0) @ RZ(90), "ground")
    for x, y in ((0.7, 4.2), (-1.1, 22.0), (1.5, 44.0), (-0.4, 61.0)):
        D.place("SM_manhole", P.manhole, T(x, y, -0.006), "ground")
    for k in range(95):
        side = r.choice((-1, 1))
        x = side * (WALL_X - 0.35 - abs(r.gauss(0, 0.9)))
        y = r.uniform(-8, 86)
        v = r.randrange(4)
        D.place(f"SM_debris{v}", lambda v=v: P.debris(v), T(x, y, 0.004) @ RZ(r.uniform(0, 360)), "ground", shadow=False)

    # overhead service mains, then risers
    for side in (-1, 1):
        for xo, z, rad, yb in ((0.9, 11.4, 0.52, 19.0), (0.55, 12.7, 0.34, 25.0)):
            x = side * (WALL_X - xo + 0.7)
            y = -26.0
            name = f"SM_main{int(rad * 100)}"
            while y < yb - 0.1:
                D.place(name, lambda rad=rad: A.big_pipe(rad), T(x, y, z), "overhead")
                D.box("iron", (side * (WALL_X + 0.35), y + 3.0, z - rad - 0.3), (1.4, 0.14, 0.14), "overhead")
                y += 6.0
            def elbow(rad=rad, side=side):
                m = Mesh()
                m.tube([(0, 0, 0), (side * 0.25, 0.9, 0.25), (side * 0.9, 1.35, 1.1), (side * 1.3, 1.4, 2.4), (side * 1.4, 1.4, 14.0)], rad, "rust", seg=24, caps=False)
                for zz in (3.0, 8.0, 13.0):
                    m.torus((side * 1.4, 1.4, zz), rad + 0.02, 0.07, "iron", axis="Z", nu=28, nv=8)
                return m
            D.place(f"SM_elbow{int(rad * 100)}{'w' if side < 0 else 'e'}", elbow, T(x, y, z), "overhead")

    # street lamps
    for i, y in enumerate((-4.0, 8.0, 20.5, 33.0, 47.0, 63.0, 82.0)):
        side = -1 if i % 2 == 0 else 1
        x = side * WALL_X
        yy = y if not (side > 0 and METRO_Y[0] - 0.6 < y < METRO_Y[1] + 0.6) else y + 3.4
        D.place("SM_street_lamp", A.street_lamp, T(x, yy, 7.4) @ RZ(0 if side < 0 else 180), "lamps")
        D.light("spot", (x - side * 2.78, yy, 7.82), COLD, 2400, 17.0, aim=(x - side * 3.6, yy, 0), cone=66, inner=24, shadows=i < 4, vol=2.2)
        D.light("point", (x - side * 2.78, yy, 7.66), COLD, 110, 3.0, vol=0.3)


# ================================================================== towers
def tower(side, xf, y0, y1, z0, z1, depth, seed, south=True, north=True):
    r = rng(seed)
    ncol = max(1, int(round((y1 - y0) / 6.0)))
    sy = (y1 - y0) / (ncol * 6.0)
    nfl = max(1, int((z1 - z0) / 3.2))
    nvar = 8
    column = [r.randrange(nvar) for _ in range(ncol)]
    for c in range(ncol):
        for f in range(nfl):
            v = column[c] if r.random() > 0.14 else r.randrange(nvar)
            z = z0 + f * 3.2
            if side < 0:
                D.place(f"SM_facade{v}", facade_factory(v), T(-xf, y0 + c * 6 * sy, z) @ S(1, sy, 1), "towers")
            else:
                D.place(f"SM_facade{v}", facade_factory(v), T(xf, y0 + (c + 1) * 6 * sy, z) @ RZ(180) @ S(1, sy, 1), "towers")
    nd = max(1, int(round(depth / 6.0)))
    sx = depth / (nd * 6.0)
    for face, on in (("s", south), ("n", north)):
        if not on:
            continue
        style = [r.randrange(nvar) for _ in range(nd)]
        for c in range(nd):
            for f in range(nfl):
                v = style[c] if r.random() > 0.15 else r.randrange(nvar)
                x0 = (-(xf + depth) + c * 6 * sx) if side < 0 else (xf + c * 6 * sx)
                if face == "s":
                    south_facing(f"SM_facade{v}", facade_factory(v), x0, y0, z0 + f * 3.2, sx, "towers")
                else:
                    north_facing(f"SM_facade{v}", facade_factory(v), x0 + 6 * sx, y1, z0 + f * 3.2, sx, "towers")
    cx = side * (xf + depth / 2 + 0.3)
    D.box("black", (cx, (y0 + y1) / 2, (z0 + z1) / 2), (depth - 0.65, (y1 - y0) - 0.6, z1 - z0), "towers")
    D.box("concrete_dark", (side * (xf + depth / 2), (y0 + y1) / 2, z0 + nfl * 3.2 + 0.4), (depth + 1.2, (y1 - y0) + 1.2, 0.8), "towers")
    for _ in range(r.randint(1, 2)):                    # cantilevered slab stacks
        wy = r.uniform(4.0, max(4.5, (y1 - y0) * 0.6))
        yy = r.uniform(y0, max(y0 + 0.1, y1 - wy))
        base = r.uniform(z0 + 6, max(z0 + 7, z1 * 0.5))
        for k in range(r.randint(5, 11)):
            z = base + k * 3.2
            if z > z1 - 2:
                break
            proj = 1.5 if k % 2 == 0 else 1.15
            D.box("concrete_pale", (side * (xf - proj / 2), yy + wy / 2, z + 0.25), (proj, wy, 0.42), "towers")
            D.box("concrete", (side * (xf - proj + 0.06), yy + wy / 2, z + 0.9), (0.12, wy, 0.86), "towers")
    for _ in range(r.randint(2, 4)):                    # risers
        yy = r.uniform(y0 + 0.5, y1 - 0.5)
        rad = r.uniform(0.18, 0.42)
        top = r.uniform(z1 * 0.5, z1)
        h = top - z0
        def riser():
            m = Mesh()
            m.tube([(0, 0, 0), (0, 0, 10)], 1.0, "rust", seg=14, caps=False)
            return m
        D.place("SM_riser", riser, T(side * (xf - rad - 0.12), yy, z0) @ S(rad, rad, h / 10), "towers")
        for k in range(int(h / 6)):
            def collar():
                m = Mesh()
                m.torus((0, 0, 0), 1.1, 0.2, "iron", axis="Z", nu=20, nv=6)
                return m
            D.place("SM_collar", collar, T(side * (xf - rad - 0.12), yy, z0 + 2 + k * 6) @ S(rad), "towers")
    for _ in range(2):                                  # roof masts
        px, py = side * (xf + r.uniform(1, depth - 1)), r.uniform(y0 + 1, y1 - 1)
        h = r.uniform(4, 12)
        def mast():
            m = Mesh()
            m.box((0, 0, 0.5), (0.02, 0.02, 1.0), "iron")
            return m
        D.place("SM_mast", mast, T(px, py, z1) @ S(9, 9, h), "towers", shadow=False)
        D.place("SM_beacon", lambda: _beacon(), T(px, py, z1 + h), "towers", shadow=False)


def _beacon():
    m = Mesh()
    m.sphere((0, 0, 0), 0.22, "lamp_red", 10, 7)
    return m


def towers():
    r = rng(5)
    near = [(-26, -8, 10.8, 74), (-8, 7, 12.4, 54), (7, 19, 12.8, 88), (19, 31, 15.6, 66)]
    for i, (a, b, xf, h) in enumerate(near):
        for side in (-1, 1):
            x = xf + (0.5 if side > 0 else 0.0)
            if side < 0 and i == 3:
                x = 26.5                                  # open sky over the courtyard and roof
            tower(side, x, a + (1.5 if side > 0 else 0), b + (1.5 if side > 0 else 0), 10.0, h + r.uniform(-8, 12),
                  12.0, 100 + i * 2 + (side > 0))
    wide = [(33, 45, 19.0, 64), (47, 62, 22.0, 84), (64, 80, 24.0, 60), (82, 100, 27.0, 96),
            (104, 120, 31.0, 78), (124, 142, 22.0, 92), (146, 165, 17.0, 72), (170, 192, 25.0, 104),
            (200, 225, 20.0, 84)]
    for i, (a, b, xf, h) in enumerate(wide):
        for side in (-1, 1):
            off = 1.8 if side > 0 else 0.0
            x = xf + r.uniform(-0.8, 1.2)
            if side < 0 and i == 0:
                x = 26.5
            tower(side, x, a + off, b + off, 0.0 if x > 9 else 10.0, h + r.uniform(-8, 18), 14.0, 300 + i * 2 + (side > 0),
                  south=True, north=i < 4)
    for i, (a, b) in enumerate(((-14, 4), (10, 28), (30, 46), (56, 76))):
        for side in (-1, 1):
            tower(side, 40.0 + r.uniform(0, 6), a, b, 0.0, r.uniform(92, 125), 12.0, 600 + i * 2 + (side > 0), south=i == 0, north=False)
    # behind the start: the street closes into a lit wall of city, not a void
    for side in (-1, 1):
        tower(side, 9.5, -52, -34, 10.0, 62 + side * 9, 12.0, 800 + (side > 0), south=False)


def far_city():
    r = rng(99)
    for variant in range(5):
        D.mesh(f"SM_far{variant}", lambda v=variant: P.far_block(v))
    for _ in range(300):
        y = r.uniform(150, 470)
        x = r.uniform(-190, 190)
        if abs(x) < 15 + (y - 150) * 0.03:
            continue
        h = r.uniform(22, 120) * (1.0 if abs(x) > 40 else 0.75)
        if r.random() < 0.07:
            h *= 1.9
        D.place(f"SM_far{r.randrange(5)}", None, T(x, y, -1) @ RZ(r.uniform(-12, 12)) @ S(r.uniform(9, 24), r.uniform(9, 24), h), "far", shadow=False)
    for x, y, w, h in ((-9, 360, 16, 130), (14, 410, 22, 175), (-30, 300, 18, 150), (36, 330, 20, 118), (0, 465, 30, 96)):
        D.place("SM_far3", None, T(x, y, -1) @ S(w, w, h), "far", shadow=False)
    for _ in range(170):                                   # sides and rear
        a = r.uniform(math.radians(100), math.radians(260))
        rad = r.uniform(80, 280)
        x, y = rad * math.sin(a), rad * math.cos(a) - 20
        D.place(f"SM_far{r.randrange(5)}", None, T(x, y, -1) @ S(r.uniform(10, 26), r.uniform(10, 26), r.uniform(28, 110)), "far", shadow=False)
    for _ in range(90):
        side = r.choice((-1, 1))
        D.place(f"SM_far{r.randrange(5)}", None, T(side * r.uniform(75, 220), r.uniform(-40, 190), -1) @ S(r.uniform(12, 28), r.uniform(12, 28), r.uniform(45, 140)), "far", shadow=False)


# ================================================================== the things overhead and ahead
def gantries_and_cables():
    def tr(length, h, w, bay):
        return lambda: A.truss(length, h, w, bay)
    D.place("SM_truss52", tr(52, 2.6, 3.0, 3.2), T(0, 138, 9.5), "overhead")
    D.place("SM_truss60", tr(60, 3.0, 3.0, 3.6), T(0, 178, 20), "overhead")
    D.place("SM_truss80", tr(80, 3.2, 3.4, 4.0), T(0, 232, 12), "far", shadow=False)
    D.place("SM_truss100", tr(100, 4.0, 4.0, 5.0), T(0, 300, 34), "far", shadow=False)
    D.place("SM_truss72a", tr(72, 3.4, 3.2, 3.6), T(0, EYE[1] + 9, EYE[2] + 11.5), "overhead")
    D.place("SM_truss72b", tr(72, 2.8, 3.2, 3.6), T(0, EYE[1] + 16, EYE[2] - 14.0), "overhead")
    D.place("SM_truss44", tr(44, 2.4, 2.6, 2.8), T(0, -30, 13.0), "overhead")
    for side in (-1, 1):
        for k in range(5):
            x = side * (17 + k * 3.5)
            name = f"SM_hanger_{k}_{'w' if side < 0 else 'e'}"
            def hanger(x=x, side=side):
                m = Mesh()
                m.tube(catenary((0, 0, 0), (x * 0.25, 3, 37), -1.0, 12), 0.16, "cable", seg=8, caps=False)
                return m
            D.place(name, hanger, T(x, EYE[1] + 9, EYE[2] + 14.9), "overhead")
    r = rng(31)
    spans = [(18.0, 0.9, 0.016, 11), (18.0, 1.6, 0.022, 12), (18.0, 2.4, 0.032, 13), (30.0, 2.0, 0.025, 14), (30.0, 3.2, 0.036, 15)]
    for k, (w, sag, rad, seed) in enumerate(spans):
        D.mesh(f"SM_span{k}", lambda w=w, sag=sag, rad=rad, seed=seed: A.cable_span(w, sag, rad, seed))
    for _ in range(34):
        y = r.uniform(-20, 72)
        k = r.randrange(3) if y < 30 else r.randrange(2, 5)
        D.place(f"SM_span{k}", None, T(0, y, r.uniform(13.5, 29)) @ RZ(r.uniform(-9, 9)) @ RY(r.uniform(-6, 6)), "overhead")


def eye():
    D.mesh("SM_eyeball", E.eyeball)
    D.mesh("SM_lid_upper", lambda: E.lid(True))
    D.mesh("SM_lid_lower", lambda: E.lid(False))
    D.mesh("SM_eye_socket", E.socket)
    D.actor("eye", T(*EYE) @ RX(13.0), radius=E.R, parts=dict(ball="SM_eyeball", lid_upper="SM_lid_upper", lid_lower="SM_lid_lower",
                                                        socket="SM_eye_socket", ring="SM_greatring"))
    D.place("SM_cradle", E.cradle, T(*EYE) @ RX(13.0), "eye")
    D.mesh("SM_greatring", E.great_ring)
    D.place("SM_eye_boom", lambda: E.boom(13.0), T(0, EYE[1] + 13.5, EYE[2] + 3.0), "eye")
    D.light("point", (0, EYE[1] - 16, EYE[2] - 1), (1.0, 0.30, 0.12), 1800, 46.0, vol=1.0, tag="eye_spill")
    D.light("spot", (-24, EYE[1] - 34, EYE[2] + 16), COLD, 3500, 90.0, aim=EYE, cone=24, inner=10, vol=0.25, tag="eye_key")
    D.light("spot", (26, EYE[1] - 20, EYE[2] - 18), (1.0, 0.45, 0.26), 2200, 70.0, aim=EYE, cone=30, inner=12, vol=0.2, tag="eye_rim")
    D.light("spot", (6, EYE[1] - 44, EYE[2] - 8), (1.0, 0.84, 0.70), 1200, 70.0, aim=(0, EYE[1], EYE[2] + 2), cone=19, inner=10, vol=0.1, tag="eye_face")


def screens_banners_canopy():
    D.mesh("SM_screen", lambda: A.screen(2.7, 1.02))
    for y in (-2.0, 14.5, 27.0, 41.0, 57.0, 76.0):
        for side in (-1, 1):
            yy = y + (0.6 if side > 0 else 0)
            if side < 0 and ALLEY_Y[0] - 1.8 < yy < ALLEY_Y[1] + 1.8:
                yy = 21.6
            if side > 0 and METRO_Y[0] - 1.8 < yy < METRO_Y[1] + 1.8:
                yy = 38.2
            m = T(side * (WALL_X - 0.85), yy, 3.55) @ RZ(-24 if side < 0 else 204)
            D.actor("screen", m, mesh="SM_screen", w=2.7, h=1.02, idle="still" if y in (41.0, 76.0) else "eyesdown", light=True)
    D.actor("screen", T(-(WALL_X - 0.6), 19.0, 2.45) @ RZ(-30) @ S(0.62), mesh="SM_screen", w=1.7, h=0.64, idle="still", light=True)
    # huge boards on the towers
    for key, x, y, z, w, h, yaw in (("poster_watch", -18.2, 53.0, 17.0, 6.4, 8.5, -34), ("poster_curfew", 13.8, 58.0, 13.5, 9.0, 5.1, 214),
                                     ("poster_watch", 21.0, 96.0, 18.0, 7.0, 9.3, 215), ("poster_curfew", -21.0, 81.0, 21.0, 11.0, 6.2, -30),
                                     ("poster_watch", -6.0, -36.0, 16.0, 7.4, 9.8, 82), ("poster_curfew", 8.0, -44.0, 25.0, 11.0, 6.2, 100)):
        name = f"SM_board_{key}_{int(w * 10)}"
        D.place(name, lambda w=w, h=h, key=key: A.screen(w, h, key), T(x, y, z) @ RZ(yaw), "boards")
        D.light("rect", (x + 0.8 * math.cos(math.radians(yaw)), y + 0.8 * math.sin(math.radians(yaw)), z), (1.0, 0.45, 0.35),
                2600, 20.0, aim=(x + 9 * math.cos(math.radians(yaw)), y + 9 * math.sin(math.radians(yaw)), z - 5), size=(w, h), vol=1.0)

    D.mesh("SM_banner", P.banner_cloth)
    D.place  # (banner hardware is static)
    for y in (13.0, 24.0, 38.0, 54.0, 71.0):
        for side in (-1, 1):
            yy = y + (1.3 if side > 0 else 0)
            x = side * 5.25
            D.actor("banner", T(x, yy, 9.3), mesh="SM_banner", phase=(yy * 0.37 + side) % 6.28)
            D.place("SM_banner_hw", P.banner_hardware, T(x, yy, 9.3), "banners")
            D.box("iron", (side * (WALL_X - 0.55), yy, 10.15), (abs(WALL_X - 0.55 - 5.25) * 2 + 0.3, 0.09, 0.09), "banners")
    for y, side in ((-14.0, -1), (-14.0, 1), (-24.0, 1)):
        x = side * 5.25
        D.actor("banner", T(x, y, 9.3), mesh="SM_banner", phase=y % 6.28)
        D.place("SM_banner_hw", P.banner_hardware, T(x, y, 9.3), "banners")

    D.mesh("SM_canopy", P.canopy_cloth)
    D.actor("canopy", T(WALL_X, 10.6, 3.15), mesh="SM_canopy", phase=0.0)
    D.place("SM_canopy_frame", P.canopy_frame, T(WALL_X, 10.6, 3.15), "canopy")
    D.cover(1.35, 7.4, 10.6, 13.9, 3.35, "cloth")
    D.actor("runoff", T(1.28, 10.65, 3.08), length=3.2, drop=3.08, count=260)
    D.light("point", (4.6, 12.2, 3.0), WARM, 90, 5.0, vol=1.2)


# ================================================================== ends of the street
def ends():
    D.place("SM_gate", lambda: P.gate(14.9, 4.2), T(0, -7.2, 0), "ends")
    D.wall_block(-WALL_X, WALL_X, -7.4, -7.0, 0, 8)
    D.place("SM_gate", None, T(0, 85.5, 0) @ RZ(180), "ends")
    D.wall_block(-WALL_X, WALL_X, 85.3, 85.7, 0, 8)
    for x, y, yaw in ((-2.4, -5.6, 4), (0.2, -5.4, -3), (2.8, -5.7, 6), (-3.0, 79.5, -5), (0.0, 80.0, 2), (3.1, 79.4, 7)):
        D.place("SM_barrier", P.barrier, T(x, y, 0) @ RZ(yaw), "ends")
        D.blocker((x, y, 0.58), (2.45, 0.42, 1.16), yaw=yaw, surface="metal")
    D.light("point", (-2.4, -6.6, 4.4), RED, 260, 8.0, vol=1.5)
    D.light("point", (2.6, -6.6, 4.4), RED, 260, 8.0, vol=1.5)
    D.light("spot", (0, -10, 14), COLD, 3500, 34.0, aim=(0, -2, 0), cone=40, inner=12, vol=3.0)
    D.light("spot", (-5, 70, 18), COLD, 4000, 45.0, aim=(1, 80, 0), cone=36, inner=10, vol=3.0)


# ================================================================== alley, shop, courtyard, roof
def shop_front():
    """Alley-facing shop wall: built facing +X over y 0..6, then turned to face -Y."""
    m = Mesh()
    door = (0.8, 2.0, 0.16, 2.6)
    win = (2.8, 5.2, 1.0, 2.55)
    A.wall(m, [door, win], 0.0, 4.6, "tile_dark")
    A.reveals(m, door, 0.2, "wood")
    A.reveals(m, win, 0.2, "wood")
    for y in (door[0] - 0.05, door[1] + 0.05):
        m.box((0.03, y, 1.38), (0.09, 0.1, 2.44), "iron", bevel=0.012)
    m.box((0.03, 1.4, 2.65), (0.09, 1.4, 0.1), "iron", bevel=0.012)
    for y, z, sy, sz in (((win[0] + win[1]) / 2, win[2], 2.5, 0.07), ((win[0] + win[1]) / 2, win[3], 2.5, 0.07),
                         (win[0], 1.775, 0.07, 1.55), (win[1], 1.775, 0.07, 1.55)):
        m.box((0.02, y, z), (0.1, sy, sz), "wood", bevel=0.012)
    m.box((0.09, 4.0, 0.95), (0.2, 2.6, 0.06), "wood", bevel=0.012)
    m.face([(0.11, 1.9, 3.0), (0.11, 4.5, 3.0), (0.11, 4.5, 3.65), (0.11, 1.9, 3.65)], "plate_shop", [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box((0.05, 3.2, 3.325), (0.09, 2.72, 0.75), "iron", bevel=0.015)
    m.box((0.2, 3.2, 3.78), (0.14, 2.6, 0.05), "iron", bevel=0.01)
    m.box((0.2, 3.2, 3.745), (0.08, 2.4, 0.015), "tube_sodium")
    m.box((0.035, 1.4, 0.08), (0.3, 1.3, 0.16), "concrete_pale", bevel=0.02)
    A._deck(m, rng(7), 0)
    return m


def alley():
    y0, y1 = ALLEY_Y
    # south wall faces north, 3 modules westwards
    for k, v in enumerate((3, 4, 1)):
        north_facing(f"SM_pod{v}", pod_factory(v), -WALL_X - k * 6.0, y0)
    # north wall: a short solid run, the shop, then the courtyard opening
    south_facing("SM_pod3", pod_factory(3), -11.4, y1, sx=4.0 / 6.0)
    south_facing("SM_shopfront", shop_front, -17.4, y1)
    D.place("SM_ground_alley", lambda: P.ground_quad(-25.4, -WALL_X, y0, y1, "street", 0.0, 3.0), Matrix.Identity(4), "ground")
    D.floor(-25.4, -WALL_X, y0, y1, 0.0, surface="water")
    D.wall_block(-25.4, -WALL_X, y0 - 0.8, y0 + 0.02, 0, 12)
    D.wall_block(-11.4, -WALL_X, y1 - 0.02, y1 + 0.4, 0, 12)
    # west end of the alley
    D.place("SM_pod4", pod_factory(4), T(-25.4, y0 - 1.3, 0), "alley")
    D.wall_block(-26.2, -25.4, y0 - 1.3, 40.4, 0, 16)
    for x, y in ((-10.2, 25.72), (-18.6, 25.7), (-19.3, 25.75)):
        D.place("SM_bag0", lambda: P.trash_bag(0), T(x, y, 0) @ RZ(x * 37), "alley")
    for x, y in ((-10.9, 25.65), (-21.6, 25.8), (-12.0, 28.35)):
        D.place("SM_bag1", lambda: P.trash_bag(1), T(x, y, 0) @ RZ(y * 91) @ S(0.85), "alley")
    D.place("SM_vending", P.vending, T(-9.9, 28.2, 0) @ RZ(-90), "alley")
    D.blocker((-9.9, 28.2, 0.95), (1.2, 0.9, 1.9), surface="metal")
    D.light("rect", (-9.9, 27.65, 1.3), (0.55, 0.9, 1.0), 260, 4.0, aim=(-9.9, 25, 0.8), size=(0.8, 0.9), vol=1.0)
    # overhead clutter: cables, cross pipes, laundry, neon
    for k, x in enumerate((-9.0, -11.7, -14.9, -18.2, -21.5)):
        D.place(f"SM_alleycable{k % 2}", lambda k=k % 2: A.cable_span(3.6, 0.35 + 0.3 * k, 0.02, 60 + k),
                T(x, (y0 + y1) / 2, 6.3 + (k % 3) * 0.9) @ RZ(90 + (k * 7) % 13 - 6), "alley")
    for x, z in ((-13.1, 7.6), (-20.2, 5.9)):
        D.place("SM_alleypipe", lambda: A.big_pipe(0.16, 3.6), T(x, y0 - 0.1, z), "alley")
    def alley_sign():
        return A.screen(0.55, 1.1, "neon_noodle")
    D.place("SM_neon_noodle", alley_sign, T(-12.6, y0 + 0.75, 3.5) @ RZ(0), "alley")
    D.place("SM_neon_vesper", lambda: A.screen(0.55, 1.1, "neon_vesper"), T(-19.0, y0 + 0.75, 3.9) @ RZ(180), "alley")
    D.place("SM_plate_alley", lambda: _plate("plate_alley", 1.6, 0.4), T(-WALL_X + 0.03, y1 + 0.42, 2.5) @ RZ(0), "alley")
    D.light("point", (-12.2, y0 + 0.75, 3.5), (1.0, 0.42, 0.14), 520, 7.0, vol=2.0, flicker=0.25)
    D.light("point", (-19.4, y0 + 0.75, 3.9), (1.0, 0.55, 0.2), 340, 6.0, vol=2.0, flicker=0.1)
    for x in (-10.5, -22.5):
        D.light("point", (x, y1 - 0.45, 3.5), SODIUM, 300, 6.5, vol=1.2, flicker=0.08)
        D.place("SM_walltube", lambda: _walltube("tube_sodium"), T(x, y1 - 0.12, 3.6) @ RZ(-90), "alley")
    D.light("point", (-23.6, 27.0, 5.6), COLD, 500, 9.0, vol=1.6)
    D.actor("steam", T(-16.5, y0 + 0.5, 0.05), rate=1.0, size=1.0)

    # ---------------------------------------------- repair shop interior  x -17.4..-11.4, y 28.9..34.9
    sx0, sx1, sy0, sy1, fz = -17.4, -11.4, 28.9, 34.9, 0.16
    D.place("SM_ground_shop", lambda: P.ground_quad(sx0, sx1, 28.7, sy1, "wood", fz, 2.0), Matrix.Identity(4), "interior")
    D.floor(sx0, sx1, 28.7, sy1, fz, surface="wood", thick=0.2)
    D.box("plaster", (sx0 - 0.1, (sy0 + sy1) / 2, 2.3), (0.2, sy1 - sy0, 4.6), "interior")
    D.box("plaster", (sx1 + 0.1, (sy0 + sy1) / 2, 2.3), (0.2, sy1 - sy0, 4.6), "interior")
    D.box("plaster", ((sx0 + sx1) / 2, sy1 + 0.1, 2.3), (sx1 - sx0, 0.2, 4.6), "interior")
    D.box("wood", ((sx0 + sx1) / 2, (sy0 + sy1) / 2, 3.55), (sx1 - sx0, sy1 - sy0 + 0.3, 0.2), "interior")
    for k in range(4):
        D.box("wood", (sx0 + 0.75 + k * 1.5, (sy0 + sy1) / 2, 3.38), (0.16, sy1 - sy0, 0.18), "interior")
    # front wall collision around the door (x -16.6..-15.4) and window (x -14.6..-12.2)
    D.wall_block(sx0, -16.6, 28.66, 28.9, 0, 4.6)
    D.wall_block(-15.4, -14.6, 28.66, 28.9, 0, 4.6)
    D.wall_block(-14.6, -12.2, 28.66, 28.9, 0, 1.0)
    D.wall_block(-14.6, -12.2, 28.66, 28.9, 2.55, 4.6)
    D.wall_block(-12.2, sx1, 28.66, 28.9, 0, 4.6)
    D.wall_block(-16.6, -15.4, 28.66, 28.9, 2.6, 4.6)
    D.wall_block(sx0 - 0.3, sx0, 28.7, sy1, 0, 4.6)
    D.wall_block(sx1, sx1 + 0.3, 28.7, sy1, 0, 4.6)
    D.wall_block(sx0, sx1, sy1, sy1 + 0.3, 0, 4.6)
    D.actor("glass", T(-13.4, 28.76, 1.775) @ RZ(90), w=2.36, h=1.5)
    D.place("SM_counter", lambda: P.counter(3.0), T(-12.45, 32.0, fz) @ RZ(180), "interior")
    D.blocker((-12.45, 32.0, fz + 0.48), (0.75, 3.1, 0.96), surface="wood")
    for y in (30.9, 31.8, 32.7):
        D.actor("prop", T(-13.25, y, fz + 0.27), mesh="SM_stool", mass=6.0, sound="metal")
    D.mesh("SM_stool", P.stool)
    for k, (x, y, yaw, seed) in enumerate(((-16.2, 34.82, -90, 0), (-13.9, 34.82, -90, 1), (-11.48, 31.0, 180, 2), (-11.48, 33.4, 180, 3))):
        D.place(f"SM_shelf{seed}", lambda s=seed: P.shelf_unit(s), T(x, y, fz) @ RZ(yaw), "interior")
    D.place("SM_workbench", P.workbench, T(-16.9, 32.0, fz), "interior")
    D.blocker((-16.9, 32.0, fz + 0.45), (0.8, 1.75, 0.9), surface="wood")
    for x, y in ((-16.1, 32.1), (-13.6, 31.0), (-13.4, 33.3)):
        D.place("SM_hanglamp", P.hanging_lamp, T(x, y, 3.45), "interior")
        D.light("point", (x, y, 2.72), WARM, 950, 7.0, shadows=True, vol=0.8)
    D.actor("screen", T(sx0 + 0.12, 33.7, 2.0) @ RZ(0) @ S(0.7), mesh="SM_screen", w=1.9, h=0.71, idle="still", light=True)
    D.place("SM_plate_poster", lambda: _plate("billboard_eye", 0.9, 0.9), T(sx0 + 0.02, 30.3, 1.9), "interior")
    D.place("SM_door", _door_leaf, T(-16.6, 28.9, fz) @ RZ(108), "interior")
    D.light("rect", (-13.4, 29.2, 2.45), WARM, 300, 4.5, aim=(-13.4, 27.0, 0.3), size=(2.2, 0.3), vol=1.5)
    D.actor("audio", T(-14.4, 31.8, 2.0), sound="A_interior_loop", radius=5.0, volume=0.5)
    D.place("SM_shop_dressing", DR.shop, Matrix.Identity(4), "interior")
    D.place("SM_plate_shopneon", lambda: _plate("shop_repair", 2.4, 0.6), T(-14.6, sy1 - 0.02, 2.86) @ RZ(-90), "interior")
    D.place("SM_plate_shopposter", lambda: _plate("poster_watch", 0.5, 0.72), T(-17.35, 29.4, 2.05), "interior")
    D.light("point", (-14.6, 34.25, 2.85), (0.35, 0.85, 1.0), 260, 3.8, vol=0.8)
    D.light("point", (-15.1, 33.2, 2.55), RED, 30, 1.6, vol=0.4)

    # ---------------------------------------------- courtyard and fire escape  x -25.4..-17.4, y 28.7..40
    D.place("SM_ground_court", lambda: P.ground_quad(-25.4, -17.4, y1, 40.0, "street", 0.0, 3.0), Matrix.Identity(4), "ground")
    D.floor(-25.4, -17.4, y1, 40.0, 0.0, surface="water")
    west_wall("SM_pod4", pod_factory(4), 28.7, x=-25.4, group="alley")
    west_wall("SM_pod3", pod_factory(3), 34.7, x=-25.4, group="alley")
    east_wall("SM_pod1", pod_factory(1), 28.7, x=-17.4, group="alley")
    east_wall("SM_pod5", pod_factory(5), 34.0, x=-17.4, group="alley")
    south_facing("SM_pod0", pod_factory(0), -25.4, 40.0)
    south_facing("SM_pod3", pod_factory(3), -19.4, 40.0, sx=2.0 / 6.0)
    D.wall_block(-17.4, -16.9, 28.9, 40.4, 0, 9.9)
    D.wall_block(-25.4, -17.4, 40.0, 40.4, 0, 9.9)

    D.mesh("SM_flight", lambda: P.stair_flight(16, 0.21, 0.28, 1.1))
    run, rise = 16 * 0.28, 16 * 0.21
    slope = math.degrees(math.atan2(rise, run))
    length = math.hypot(run, rise)
    def flight(x, y_start, z, going_north):
        yaw = 0 if going_north else 180
        D.place("SM_flight", None, T(x, y_start, z) @ RZ(yaw), "fireescape")
        dy = run / 2 if going_north else -run / 2
        nz = 0.09
        D.blocker((x, y_start + dy, z + rise / 2 - nz), (1.1, length + 0.25, 0.16), pitch=slope if going_north else -slope, surface="metal")
        for s in (-1, 1):
            D.blocker((x + s * 0.60, y_start + dy, z + rise / 2 + 0.55), (0.06, length, 1.05), pitch=slope if going_north else -slope, surface="metal")
    flight(-24.75, 30.0, 0.0, True)
    flight(-23.45, 30.0 + run, rise, False)
    flight(-24.75, 30.0, 2 * rise, True)
    top = 3 * rise
    def deck(name, w, d, x, y, z):
        D.place(name, lambda w=w, d=d: P.landing(w, d), T(x, y, z), "fireescape")
        D.floor(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, surface="metal", thick=0.12)
    deck("SM_landing", 2.6, 1.5, -24.1, 30.0 + run + 0.75, rise)
    deck("SM_landing", 2.6, 1.5, -24.1, 29.25, 2 * rise)
    deck("SM_landing", 2.6, 1.5, -24.1, 30.0 + run + 0.75, top)
    deck("SM_catwalk", 5.4, 1.5, -20.1, 30.0 + run + 0.75, top)
    ly = 30.0 + run + 0.75
    def rail(x, y, z, length, yaw):
        D.place(f"SM_rail{int(length * 10)}", lambda length=length: P.rail_piece(length), T(x, y, z) @ RZ(yaw), "fireescape")
        a = math.radians(yaw)
        cx, cy = x - math.sin(a) * length / 2, y + math.cos(a) * length / 2
        D.blocker((cx, cy, z + 0.55), (0.08, length, 1.1), yaw=yaw, surface="metal")
    rail(-22.82, ly - 0.75, rise, 1.5, 0)
    rail(-22.8, ly + 0.73, rise, 2.6, 90)
    rail(-22.82, 28.5, 2 * rise, 1.5, 0)
    rail(-22.8, 28.53, 2 * rise, 2.6, 90)
    rail(-17.4, ly + 0.73, top, 8.0, 90)
    rail(-17.4, ly - 0.73, top, 5.4, 90)
    D.light("point", (-22.0, 33.0, 8.4), COLD, 1400, 14.0, shadows=True, vol=1.8)
    D.light("point", (-18.4, 30.0, 3.6), SODIUM, 340, 7.0, vol=1.5, flicker=0.15)
    D.place("SM_walltube", None, T(-17.52, 30.0, 3.7) @ RZ(180), "alley")
    # mantle practice: a crate stack and a plant ledge
    D.mesh("SM_crate", P.crate)
    D.mesh("SM_barrel", P.barrel)
    for k, (x, y, z) in enumerate(((-18.1, 37.6, 0.31), (-18.1, 38.3, 0.31), (-18.1, 38.3, 0.93), (-18.8, 39.2, 0.31), (-20.4, 39.4, 0.31))):
        D.actor("prop", T(x, y, z) @ RZ(k * 13), mesh="SM_crate", mass=22.0, sound="wood")
    D.actor("prop", T(-21.6, 39.3, 0.44), mesh="SM_barrel", mass=30.0, sound="metal")

    # ---------------------------------------------- roof  x -17.4..-7.2, y 28.7..46, z 10.1
    rz = top
    D.place("SM_ground_roof", lambda: P.ground_quad(-17.4, -7.2, 28.7, 46.0, "paving", 0.0, 3.0), T(0, 0, rz), "roof")
    D.box("concrete_dark", (-12.3, 37.35, rz - 0.2), (10.2, 17.3, 0.3), "roof")
    D.floor(-17.4, -7.2, 28.7, 46.0, rz, surface="stone")
    for y in (28.7, 34.7, 40.0):
        D.place("SM_parapet", P.parapet, T(-7.35, y, rz), "roof")
    D.wall_block(-7.55, -7.15, 28.7, 46.0, rz, rz + 0.98)
    D.place("SM_parapet", None, T(-13.4, 28.8, rz) @ RZ(-90), "roof")
    D.place("SM_parapet", None, T(-17.3, 28.8, rz) @ RZ(-90) @ S(1, 0.65, 1), "roof")
    D.wall_block(-17.4, -7.2, 28.6, 29.0, rz, rz + 0.98)
    D.place("SM_parapet", None, T(-17.3, 28.9, rz) @ S(1, (ly - 0.75 - 28.9) / 6.0, 1), "roof")
    D.wall_block(-17.5, -17.1, 28.7, ly - 0.73, rz, rz + 0.98)
    D.place("SM_parapet", None, T(-17.3, ly + 0.75, rz) @ S(1, (46.0 - ly - 0.75) / 6.0, 1), "roof")
    D.wall_block(-17.5, -17.1, ly + 0.73, 46.0, rz, rz + 0.98)
    D.place("SM_parapet", None, T(-13.4, 46.0, rz) @ RZ(-90), "roof")
    D.wall_block(-17.4, -7.2, 45.8, 46.2, rz, rz + 0.98)
    D.place("SM_watertank", P.water_tank, T(-9.3, 44.2, rz), "roof")
    D.blocker((-9.3, 44.2, rz + 2.0), (2.7, 2.7, 4.0), surface="metal")
    D.place("SM_rooffan", P.roof_fan, T(-15.4, 31.3, rz) @ RZ(8), "roof")
    D.blocker((-15.4, 31.3, rz + 0.46), (1.55, 1.55, 0.92), yaw=8, surface="metal")
    D.place("SM_rooffan", None, T(-15.8, 40.2, rz) @ S(0.8), "roof")
    D.blocker((-15.8, 40.2, rz + 0.37), (1.25, 1.25, 0.74), surface="metal")
    D.place("SM_antenna", P.antenna, T(-16.4, 45.2, rz), "roof")
    D.box("shutter", (-9.2, 39.4, rz + 0.8), (2.6, 3.0, 1.6), "roof")
    D.box("concrete_pale", (-9.2, 39.4, rz + 1.65), (2.8, 3.2, 0.12), "roof")
    D.blocker((-9.2, 39.4, rz + 0.85), (2.6, 3.0, 1.72), surface="metal")
    D.actor("prop", T(-11.0, 39.0, rz + 0.31), mesh="SM_crate", mass=22.0, sound="wood")
    for x, y in ((-8.2, 33.0), (-8.6, 33.6), (-13.0, 29.6)):
        D.actor("prop", T(x, y, rz + 0.06), mesh="SM_can", mass=0.3, sound="can")
    D.place("SM_plate_roof", lambda: _plate("plate_roof", 1.4, 0.36), T(-17.32, ly - 1.7, rz + 0.6), "roof")
    D.light("point", (-12.0, 37.0, rz + 3.2), COLD, 800, 12.0, vol=1.0)
    D.light("point", (-8.6, 39.4, rz + 2.3), RED, 180, 6.0, vol=2.0)
    D.actor("steam", T(-15.4, 31.3, rz + 0.95), rate=1.3, size=1.6)
    D.actor("audio", T(-12.0, 37.0, rz + 2.0), sound="A_wind_high_loop", radius=12.0, volume=0.5)


def _plate(key, w, h):
    m = Mesh()
    m.face([(0.02, -w / 2, -h / 2), (0.02, w / 2, -h / 2), (0.02, w / 2, h / 2), (0.02, -w / 2, h / 2)], key, [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box((0.005, 0, 0), (0.02, w + 0.04, h + 0.04), "iron", bevel=0.005)
    return m


def _walltube(key):
    m = Mesh()
    m.box((0.03, 0, 0), (0.06, 0.95, 0.12), "iron", bevel=0.015)
    m.tube([(0.085, -0.42, 0), (0.085, 0.42, 0)], 0.022, key, seg=10)
    for y in (-0.44, 0.0, 0.44):
        m.torus((0.085, y, 0), 0.045, 0.006, "iron", axis="Y", nu=20, nv=6)
    return m


def _door_leaf():
    m = Mesh()
    m.box((0.6, 0.0, 1.2), (1.18, 0.06, 2.4), "wood", bevel=0.012)
    for z in (0.5, 1.5):
        m.box((0.6, -0.036, z), (0.9, 0.012, 0.7), "wood", bevel=0.02)
    m.box((0.6, 0.0, 2.05), (0.72, 0.075, 0.42), "glass_dirty")
    m.sphere((1.08, -0.07, 1.15), 0.03, "chrome")
    return m


# ================================================================== metro
def metro():
    y0, y1 = METRO_Y
    yc = (y0 + y1) / 2
    w = y1 - y0
    D.place("SM_ground_metrotop", lambda: P.ground_quad(WALL_X, 8.6, y0, y1, "metro_floor", 0.0, 1.0), Matrix.Identity(4), "metro")
    D.floor(WALL_X - 0.1, 8.6, y0, y1, 0.0, surface="stone", thick=0.3)
    steps, rise, run = 22, 0.2, 0.3

    def stairs():
        m = Mesh()
        for k in range(steps):
            top = -(k + 1) * rise
            x = 8.6 + k * run
            m.box((x + run / 2, yc, (top - 4.6) / 2), (run, w, top + 4.6), "concrete_dark", bevel=0.012)
            m.box((x + run - 0.055, yc, top + 0.006), (0.09, w - 0.3, 0.014), "paint_ochre", bevel=0.003)
        for y in (y0 + 0.12, y1 - 0.12):
            m.tube([(8.3, y, 0.95), (8.6, y, 0.95), (8.6 + steps * run, y, 0.95 - steps * rise), (9.2 + steps * run, y, 0.95 - steps * rise)],
                   0.028, "chrome", seg=10)
        return m
    D.place("SM_metro_stairs", stairs, Matrix.Identity(4), "metro")
    slope = math.degrees(math.atan2(rise, run))
    length = math.hypot(steps * run, steps * rise)
    D.blocker((8.6 + steps * run / 2, yc, -steps * rise / 2 - 0.09), (length + 0.2, w, 0.16), roll=slope, surface="stone")
    bottom = 8.6 + steps * run          # 15.2
    # hall walls and ceiling
    for y, sgn in ((y0 - 0.15, -1), (y1 + 0.15, 1)):
        D.box("tile", ((WALL_X + 17.0) / 2, y, -0.5), (17.0 - WALL_X, 0.3, 7.9), "metro")
        D.wall_block(WALL_X, 17.0, y - 0.15, y + 0.15, -4.6, 3.6)
    D.box("concrete_dark", (8.0, yc, 3.55), (1.4, w + 0.6, 0.3), "metro")
    ceil_len = math.hypot(bottom - 8.6, 4.0)
    D.place("SM_box_concrete_dark", None, T((8.6 + bottom) / 2, yc, 1.55) @ RY(math.degrees(math.atan2(4.0, bottom - 8.6))) @ S(ceil_len + 0.2, w + 0.6, 0.3), "metro")
    D.box("concrete_dark", ((bottom + 17.0) / 2, yc, -0.45), (17.0 - bottom, w + 0.6, 0.3), "metro")
    D.place("SM_ground_landing", lambda: P.ground_quad(bottom, 17.0, y0, y1, "metro_floor", 0.0, 1.0), T(0, 0, -4.4), "metro")
    D.floor(bottom - 0.1, 17.0, y0, y1, -4.4, surface="stone")
    D.place("SM_plate_metro", lambda: _plate("plate_metro", 2.6, 0.65), T(WALL_X - 0.30, yc, 4.15) @ RZ(180), "metro")
    D.light("rect", (WALL_X - 0.6, yc, 3.95), COLD, 320, 5.0, aim=(5.0, yc, 0.0), size=(2.0, 0.2), vol=1.5)
    D.place("SM_walltube_metro", lambda: _walltube("tube_metro"), T(8.0, yc, 3.3) @ RY(90), "metro")
    D.light("point", (8.4, yc, 2.9), (0.8, 0.95, 0.9), 420, 7.0, vol=1.5, flicker=0.35)
    D.light("point", (12.4, yc, 0.4), (0.8, 0.95, 0.9), 360, 7.0, shadows=True, vol=1.5)
    D.light("point", (16.2, yc, -1.2), (0.8, 0.95, 0.9), 380, 6.0, vol=1.2, flicker=0.45)

    # platform hall x 17..25, y 20..50, floor -4.4, ceiling -0.6
    pz, cz = -4.4, -0.55
    D.place("SM_ground_platform", lambda: P.ground_quad(17.0, 22.0, 20.0, 50.0, "metro_floor", 0.0, 2.5), T(0, 0, pz), "metro")
    D.floor(17.0, 22.0, 20.0, 50.0, pz, surface="stone")
    for yy in (20.0, 26.0, 36.0, 42.0):
        if yy + 6 <= y0 or yy >= y1:
            D.place("SM_tilewall", P.tile_wall, T(17.0, yy, pz), "metro")
    D.place("SM_tilewall", None, T(17.0, y1, pz) @ S(1, (36.0 - y1) / 6.0, 1), "metro")
    D.place("SM_tilewall", None, T(17.0, 26.0 + 0.0, pz) @ S(1, (y0 - 26.0) / 6.0, 1), "metro")
    D.place("SM_tilewall", None, T(17.0, 48.0, pz) @ S(1, 2.0 / 6.0, 1), "metro")
    D.wall_block(16.5, 17.0, 20.0, y0, pz, cz)
    D.wall_block(16.5, 17.0, y1, 50.0, pz, cz)
    for yy in (20.0, 26.0, 32.0, 38.0, 44.0):
        D.place("SM_tilewall", None, T(25.0, yy + 6, -5.4) @ RZ(180), "metro")
    D.box("tile_dark", (25.2, 35.0, -3.0), (0.3, 30.0, 4.9), "metro")
    D.wall_block(24.8, 25.4, 20.0, 50.0, -5.4, cz)
    for y in (19.85, 50.15):
        D.box("tile", (21.0, y, -2.9), (8.6, 0.3, 5.2), "metro")
        D.wall_block(17.0, 25.0, y - 0.15, y + 0.15, -5.4, cz)
    D.box("concrete_dark", (21.0, 35.0, cz + 0.18), (8.6, 30.6, 0.36), "metro")
    for yy in (22.5, 28.5, 34.5, 40.5, 46.5):
        D.box("concrete_pale", (20.9, yy, cz - 0.14), (8.2, 0.4, 0.28), "metro")
        D.box("concrete", (20.9, yy, -2.6), (0.42, 0.42, 3.9), "metro") if yy in (28.5, 40.5) else None
    D.wall_block(20.65, 21.15, 28.25, 28.75, pz, cz)
    D.wall_block(20.65, 21.15, 40.25, 40.75, pz, cz)
    for yy in (20.0, 26.0, 32.0, 38.0, 44.0):
        D.place("SM_platedge", P.platform_edge, T(22.0, yy, pz), "metro")
        D.place("SM_track", P.track, T(23.4, yy, -5.4), "metro")
    D.floor(22.0, 25.0, 20.0, 50.0, -5.4, surface="metal")
    D.wall_block(21.85, 22.0, 20.0, 50.0, -5.4, pz - 0.05)
    D.place("SM_train", lambda: P.train_car(14.0), T(23.4, 29.0, -5.4 + 0.23), "metro")
    D.wall_block(22.15, 24.7, 29.0, 43.0, -5.2, -1.6)
    D.mesh("SM_turnstile", P.turnstile)
    for y in (31.65, 34.35):
        D.place("SM_turnstile", None, T(16.2, y, pz) @ RZ(90), "metro")
        D.blocker((16.2, y, pz + 0.55), (1.0, 0.4, 1.1), surface="metal")
    for y in (25.0, 45.0):
        D.place("SM_bench", P.bench, T(17.55, y, pz), "metro")
        D.blocker((17.45, y, pz + 0.4), (0.6, 1.85, 0.8), surface="wood")
    for y in (24.0, 31.0, 38.0, 45.0):
        D.place("SM_plate_station", lambda: _plate("plate_station", 2.2, 0.55), T(24.86, y, -2.2) @ RZ(180), "metro")
    for k, y in enumerate((23.0, 29.0, 33.0, 39.0, 45.0)):
        D.place("SM_walltube_metro", None, T(19.3, y, cz - 0.02) @ RZ(90) @ RY(90), "metro")
        D.light("rect", (19.3, y, cz - 0.16), (0.82, 0.96, 0.90), 650, 8.0, aim=(19.3, y, pz), size=(0.2, 1.1), shadows=k in (1, 3), vol=1.4, flicker=0.4 if k in (1, 4) else 0.0)
    D.light("point", (23.4, 36.0, -2.6), (1.0, 0.72, 0.4), 500, 9.0, vol=0.8)
    D.light("point", (23.4, 47.0, -3.4), RED, 160, 8.0, vol=2.5)
    D.actor("screen", T(17.12, 39.0, -2.3) @ S(0.75), mesh="SM_screen", w=2.0, h=0.77, idle="transit", light=True)
    for x, y in ((18.4, 36.2), (19.0, 36.6), (18.8, 29.5)):
        D.actor("prop", T(x, y, pz + 0.06), mesh="SM_can", mass=0.3, sound="can")
    D.actor("audio", T(20.0, 35.0, -2.0), sound="A_metro_loop", radius=14.0, volume=0.9)
    D.place("SM_platform_dressing", DR.platform, Matrix.Identity(4), "metro")
    D.mesh("SM_plate_hang", lambda: _plate("plate_station", 1.7, 0.43))
    for yaw, dy in ((-90, -0.035), (90, 0.035)):
        D.place("SM_plate_hang", None, T(19.4, 34.0 + dy, cz - 0.74) @ RZ(yaw), "metro")
    for k, (key, y) in enumerate((("poster_watch", 22.6), ("poster_curfew", 27.6), ("poster_watch", 38.2),
                                  ("poster_curfew", 42.6), ("poster_watch", 47.2))):
        D.place(f"SM_plate_{key}", lambda key=key: _plate(key, 1.1, 1.6), T(17.03, y, -2.55), "metro")
    D.mesh("SM_plate_endwall", lambda: _plate("billboard_eye", 2.6, 2.6))
    D.place("SM_plate_endwall", None, T(21.0, 49.96, -2.45) @ RZ(-90), "metro")
    D.place("SM_plate_endwall", None, T(21.0, 20.04, -2.45) @ RZ(90), "metro")
    # passengers who never got off the stalled train, all turned to the platform
    r = rng(4300)
    for y in (31.75, 32.65, 35.85, 36.8, 39.95, 40.85):
        D.actor("citizen", T(22.62, y, -4.22) @ RZ(-90 + r.uniform(-9, 9)) @ S(r.uniform(0.95, 1.03)),
                body=r.randrange(4), head=r.randrange(6), bow=30.0 + r.uniform(-5, 6), phase=r.uniform(0, 6.28))
    for y in (32.2, 36.3, 40.4):
        D.light("point", (23.3, y, -1.95), (0.72, 0.95, 0.9), 110, 2.4, vol=0.3)
    D.actor("drips", T(19.0, 33.0, cz - 0.1), extent=[5.0, 24.0], count=26, drop=3.8)
    D.actor("steam", T(23.0, 27.0, -5.2), rate=0.6, size=1.2)


# ================================================================== people, props, machines
def citizens():
    for i in range(4):
        D.mesh(f"SM_cit_body{i}", lambda i=i: C.body(i))
        D.mesh(f"SM_cit_poncho{i}", lambda i=i: C.poncho(i))
        D.mesh(f"SM_cit_poncho_far{i}", lambda i=i: C.poncho(i, far=True))
    for i in range(6):
        D.mesh(f"SM_cit_head{i}", lambda i=i: C.head(i))
        D.mesh(f"SM_cit_glint{i}", lambda i=i: C.glints(i))
        D.mesh(f"SM_cit_hood{i}", lambda i=i: C.hood(i))
        D.mesh(f"SM_cit_hood_far{i}", lambda i=i: C.hood(i, far=True))
    r = rng(2024)
    spots = []
    for side in (-1, 1):
        for row, (x, keep, y0) in enumerate(((3.55, 1.0, 3.4), (4.75, 0.9, 2.9), (6.0, 0.55, 4.0))):
            y = y0 + (0.4 if side > 0 else 0.0) + row * 0.37
            while y < 78.0:
                px = side * (x + r.uniform(-0.09, 0.09))
                py = y + r.uniform(-0.08, 0.08)
                ok = r.random() < keep and (row < 2 or y < 46)
                if side < 0 and ALLEY_Y[0] - 1.4 < py < ALLEY_Y[1] + 1.4:
                    ok = False
                if side > 0 and METRO_Y[0] - 1.4 < py < METRO_Y[1] + 1.4:
                    ok = False
                if side > 0 and 10.0 < py < 14.4 and row > 0:
                    ok = False
                if row == 2 and abs(px) > 5.6 and any(abs(py - yy) < 1.3 for yy in (0.28, 6.28, 12.28, 18.28, 24.28, 30.28, 36.28, 42.28)):
                    ok = False
                # keep the breakable glass screens clear, so nobody stands in one or shields it
                if any(abs(py - gy) < 1.15 and abs(px - gx) < 2.0 for gx, gy in ((-6.2, 15.6), (6.2, 22.4), (-6.2, 49.8))):
                    ok = False
                if ok:
                    spots.append((px, py, side, r.uniform(0.94, 1.06)))
                y += 1.22 if y < 46 else 1.6
    spots.append((-2.20, 16.4, -1, 1.04))
    spots.append((2.05, 17.9, 1, 0.98))
    for i, (x, y, side, size) in enumerate(spots):
        yaw = (64 if side < 0 else -64) + r.uniform(-6, 6)
        D.actor("citizen", T(x, y, 0.0) @ RZ(yaw) @ S(size), body=r.randrange(4), head=r.randrange(6),
                bow=30.0 + r.uniform(-5, 6), phase=r.uniform(0, 6.28))


def props():
    for name, fn in (("SM_crate", P.crate), ("SM_barrel", P.barrel), ("SM_bottle", P.bottle), ("SM_can", P.can),
                     ("SM_cardboard", P.cardboard), ("SM_bucket", P.bucket)):
        D.mesh(name, fn)
    r = rng(808)
    info = {"SM_crate": (0.31, 22.0, "wood"), "SM_barrel": (0.44, 30.0, "metal"), "SM_bottle": (0.14, 0.6, "glass"),
            "SM_can": (0.06, 0.3, "can"), "SM_cardboard": (0.16, 1.6, "wood"), "SM_bucket": (0.14, 1.4, "metal")}

    def put(name, x, y, z=0.0, yaw=None):
        h, mass, snd = info[name]
        D.actor("prop", T(x, y, z + h + 0.005) @ RZ(r.uniform(0, 360) if yaw is None else yaw), mesh=name, mass=mass, sound=snd)

    # a stall by the start, within reach of the first steps
    for name, x, y, z in (("SM_crate", -2.3, 6.4, 0), ("SM_crate", -2.32, 6.42, 0.63), ("SM_crate", -2.1, 7.2, 0),
                          ("SM_bottle", -2.3, 6.4, 1.26), ("SM_can", -2.05, 7.15, 0.63), ("SM_can", -2.2, 7.3, 0.63),
                          ("SM_bucket", -1.7, 6.6, 0), ("SM_cardboard", 2.3, 7.8, 0), ("SM_cardboard", 2.36, 7.82, 0.33),
                          ("SM_barrel", 2.5, 8.6, 0), ("SM_can", 1.2, 5.2, 0), ("SM_bottle", 1.5, 9.9, 0)):
        put(name, x, y, z)
    for _ in range(34):
        side = r.choice((-1, 1))
        y = r.uniform(-4, 70)
        if side < 0 and 23 < y < 30 or side > 0 and 30 < y < 36:
            continue
        x = side * r.uniform(6.6, 7.0)
        put(r.choice(("SM_can", "SM_bottle", "SM_can", "SM_cardboard", "SM_bucket")), x, y)
    for x, y in ((-6.5, 2.0), (6.5, 17.0), (-6.6, 45.0), (6.5, 49.0)):
        put("SM_barrel", x, y)
    for name, x, y in (("SM_cardboard", -13.0, 26.0), ("SM_crate", -14.0, 25.9), ("SM_can", -15.0, 27.2), ("SM_bottle", -17.0, 25.7),
                       ("SM_bucket", -20.5, 28.1), ("SM_can", -11.0, 27.0)):
        put(name, x, y)
    # public kiosks and vending on the street
    for x, y, yaw in ((-6.3, 10.2, 0), (6.35, 43.4, 180)):
        D.place("SM_kiosk_body", P.kiosk, T(x, y, 0) @ RZ(yaw), "kiosk")
        D.blocker((x, y, 1.0), (0.45, 0.98, 2.0), surface="metal")
        D.light("point", (x + (0.5 if x < 0 else -0.5), y, 1.66), RED, 90, 3.0, vol=0.6)
    D.place("SM_vending", None, T(6.75, 3.0, 0) @ RZ(180), "kiosk")
    D.blocker((6.75, 3.0, 0.95), (0.9, 1.2, 1.9), surface="metal")
    D.light("rect", (6.2, 3.0, 1.3), (0.55, 0.9, 1.0), 260, 4.0, aim=(3, 3, 0.6), size=(0.8, 0.9), vol=1.0)
    # standalone glass to break on the street: a shelter screen and two display cases
    for x, y, yaw in ((-6.2, 15.6, 0), (6.2, 22.4, 180), (-6.2, 49.8, 0)):
        D.actor("glass", T(x, y, 1.25) @ RZ(yaw), w=1.4, h=1.5)
        for dy in (-0.74, 0.74):
            D.box("iron", (x, y + dy, 1.05), (0.07, 0.07, 2.1), "glassframes")
        D.box("iron", (x, y, 2.05), (0.09, 1.55, 0.07), "glassframes")
        D.box("iron", (x, y, 0.47), (0.09, 1.55, 0.06), "glassframes")
    for side in (-1, 1):
        D.actor("steam", T(side * 2.25, 18.6 if side < 0 else 20.0, 0.03), rate=1.0, size=1.0)
    D.actor("steam", T(2.25, 40.9, 0.03), rate=0.8, size=1.1)
    D.actor("steam", T(-1.1, 22.0, 0.02), rate=0.5, size=0.8)


def machines():
    air = kit_air.load()
    for name, me in air.items():
        D.meshes[name] = me
    D.actor("drone", T(-3.0, 30.0, 12.0), radius=4.5, speed=0.23, phase=0.0, sweep=True)
    D.actor("drone", T(2.6, 55.0, 14.0), radius=6.0, speed=-0.17, phase=2.1, sweep=True)
    D.actor("drone", T(-1.0, 8.0, 16.5), radius=3.0, speed=0.31, phase=4.0, sweep=False)
    D.actor("aircraft", T(0, 0, 0), path=[[-120, 60, 66], [-40, 48, 46], [10, 40, 36], [80, 30, 52], [160, 10, 70]], speed=19.0, delay=12.0, period=48.0, mesh="SM_gunship")
    D.actor("aircraft", T(0, 0, 0), path=[[90, 240, 90], [10, 130, 72], [-60, 90, 80], [-200, 60, 95]], speed=14.0, delay=0.0, period=40.0, mesh="SM_gunship")
    D.actor("aircraft", T(0, 0, 0), path=[[-6, -140, 58], [3, -20, 34], [6, 60, 52], [-4, 260, 80]], speed=26.0, delay=34.0, period=75.0, mesh="SM_gunship")
    D.actor("paperfall", T(0, 24.0, 0), extent=[5.5, 34.0, 13.0], count=150)


def player_and_weapon():
    for name, fn in (("SM_glove_r", K.right_hand), ("SM_glove_l", K.left_hand), ("SM_gun", K.gun_body), ("SM_gun_ring", K.gun_ring),
                     ("SM_forearm", K.forearm), ("SM_coat", K.coat), ("SM_thigh", K.thigh), ("SM_shin", K.shin), ("SM_boot", K.boot),
                     ("SM_leaflet", P.leaflet)):
        D.mesh(name, fn)
    for i, (m, off) in enumerate(P.glass_shards(1.4, 1.5, 3)):
        D.mesh(f"SM_shard{i:02d}", lambda m=m: m)
        SHARDS.append(dict(mesh=f"SM_shard{i:02d}", offset=list(off)))
    D.mesh("SM_glasspane", lambda: P.glass_pane(1.4, 1.5))


SHARDS = []
SPAWN = dict(p=[0.0, 1.0, 0.0], yaw=0.0, pitch=10.0)


def build():
    street()
    towers()
    far_city()
    gantries_and_cables()
    eye()
    screens_banners_canopy()
    ends()
    alley()
    metro()
    citizens()
    props()
    machines()
    player_and_weapon()
    return D


# ================================================================== output
def cover_map(path, x0=-48.0, x1=48.0, y0=-40.0, y1=110.0, size=512, zmax=40.0):
    """Top-down height of whatever keeps the rain off each spot (R = height / zmax)."""
    import numpy as np
    a = np.zeros((size, size), np.float32)
    xs = x0 + (np.arange(size) + 0.5) / size * (x1 - x0)
    ys = y0 + (np.arange(size) + 0.5) / size * (y1 - y0)
    for c in D.covers:
        mx = (xs >= c["x0"]) & (xs < c["x1"])
        my = (ys >= c["y0"]) & (ys < c["y1"])
        if mx.any() and my.any():
            idx = np.ix_(my, mx)
            a[idx] = np.maximum(a[idx], min(1.0, c["z"] / zmax))
    img = bpy.data.images.new("T_cover_D", size, size)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((size, size, 4), np.float32)
    # v of the texture runs with +Y; row 0 of a Blender image is the bottom, so flip for Unreal's top-left origin
    px[..., 0] = a[::-1]
    px[..., 1] = a[::-1]
    px[..., 2] = a[::-1]
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    return dict(x0=x0, x1=x1, y0=y0, y1=y1, zmax=zmax)


def _xf(m):
    """Transform as translation plus the three scaled basis vectors, all in design space."""
    c = m.to_3x3()
    return dict(t=[round(v, 5) for v in m.translation], ax=[round(c[i][0], 6) for i in range(3)],
                ay=[round(c[i][1], 6) for i in range(3)], az=[round(c[i][2], 6) for i in range(3)])


def write_layout(out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    cov = cover_map(edlib.TEX / "T_cover_D.png")
    lay = dict(
        meshes={n: dict(nanite=edlib.needs_nanite(me), slots=[mt.name.split(".")[0] for mt in me.materials],
                        tris=sum(len(p.vertices) - 2 for p in me.polygons)) for n, me in D.meshes.items()},
        instances=[dict(mesh=i["mesh"], group=i["group"], shadow=i["shadow"], **_xf(i["m"])) for i in D.inst],
        lights=D.lights,
        actors=[{**{k: v for k, v in a.items() if k != "m"}, **_xf(a["m"])} for a in D.actors],
        blockers=[dict(size=b["size"], surface=b["surface"], **_xf(b["m"])) for b in D.blockers],
        covers=D.covers, cover_map=cov, shards=SHARDS, spawn=SPAWN, eye=dict(center=list(EYE), radius=E.R))
    (out_dir / "layout.json").write_text(json.dumps(lay), encoding="utf-8")
    return lay
