"""Lays out the canyon: which meshes exist, how finely, and where every rock sits."""
import numpy as np
import slangpy as spy

from vegetation import Tufts, shrub

RIM_Y = 23.50
HEAD_Z = 0.75
LEDGE_TOP = 24.0
LANDING = np.array([1.05, 0.30, 112.0])  # x is relative to the river centre line


def smooth(a, b, x):
    t = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# These two mirror canyon.slang.
def center_x(z):
    z = np.asarray(z, dtype=float)
    slot = 1.5 * np.sin(z * 0.145) * smooth(4, 12, z) * (1 - smooth(54, 74, z))
    river = 7.0 * np.sin(np.maximum(z - 70, 0) * 0.022) * smooth(70, 90, z)
    return slot + river


def half_width(z):
    z = np.asarray(z, dtype=float)
    w = 4.6 + (2.35 - 4.6) * smooth(1, 13, z)
    w = w + 0.45 * np.sin(z * 0.33 + 1) * smooth(8, 16, z) * (1 - smooth(46, 56, z))
    rw = 20 + 4 * np.sin(z * 0.037 + 2)
    w = w + (rw - w) * smooth(55, 76, z)
    w = w + (40 - w) * smooth(190, 300, z)
    w = w + (8 - w) * (1 - smooth(-14, 0, z))
    return w


def landing_point():
    return np.array([center_x(LANDING[2]) + LANDING[0], LANDING[1], LANDING[2]])


def lin(a, b, step):
    n = max(int(round((b - a) / step)) + 1, 2)
    return np.linspace(a, b, n)


def mat34(pos, yaw=0.0, pitch=0.0, roll=0.0, scale=(1, 1, 1)):
    cy, sy = np.cos(yaw), np.sin(yaw)
    cp, sp = np.cos(pitch), np.sin(pitch)
    cr, sr = np.cos(roll), np.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    M = np.zeros((3, 4))
    M[:, :3] = Ry @ Rx @ Rz @ np.diag(scale)
    M[:, 3] = pos
    return M


class World:
    def __init__(self, gpu):
        self.gpu = gpu
        self.meshes = []
        self.instances = []   # (mesh index, 3x4, material, tint)
        self.foam = []        # x, z, radius
        self._define_meshes()
        self._define_vegetation()
        self._generate()
        self._place_rocks()
        self._place_vegetation()
        self._build_tlas()

    # ------------------------------------------------------------------ meshes
    def add(self, type_, u, v, side=0.0, seed=0.0, wrap=0, p0=(0, 0, 0, 0), p1=(0, 0, 0, 0)):
        self.meshes.append(dict(type=type_, u=np.asarray(u, np.float32), v=np.asarray(v, np.float32),
                                side=side, seed=seed, wrap=wrap, p0=p0, p1=p1))
        return len(self.meshes) - 1

    def static(self, mesh, material, tint=0.0):
        self.instances.append((mesh, mat34((0, 0, 0)), material, tint))

    def _define_meshes(self):
        # side walls: (z0, z1, dz, wall rows, plateau rows)
        sections = [(-40, -4, 0.35, 150, 60), (-4, 30, 0.036, 640, 130), (30, 72, 0.045, 600, 60),
                    (72, 136, 0.085, 520, 60), (136, 232, 0.24, 230, 50), (232, 560, 1.1, 90, 36)]
        for side in (-1.0, 1.0):
            for z0, z1, dz, nw, np_ in sections:
                v = np.concatenate([np.linspace(0, 0.8, nw), np.linspace(0.8, 1.0, np_)[1:]])
                self.static(self.add(0, lin(z0, z1, dz), v, side=side), 0)
        # floor: rim shelf behind the head wall, then slot, river and far river
        u = np.linspace(-1, 1, 620)
        u = np.sign(u) * np.abs(u) ** 1.9
        rim_v = np.concatenate([lin(-40, -5, 0.3), lin(-5, HEAD_Z - 0.001, 0.022)[1:]])
        self.static(self.add(1, u, rim_v), 1)
        self.static(self.add(1, np.linspace(-1, 1, 230), lin(HEAD_Z + 0.001, 72, 0.065)), 1)
        self.static(self.add(1, np.linspace(-1, 1, 420), lin(72, 136, 0.11)), 1)
        self.static(self.add(1, np.linspace(-1, 1, 130), lin(136, 560, 1.0)), 1)
        # head wall
        hv = np.concatenate([np.linspace(0, 0.8, 300), np.linspace(0.8, 1.0, 330)[1:]])
        hu = np.linspace(-1, 1, 760)
        self.static(self.add(2, hu, hv), 0)
        # the launch ledge
        lon = np.linspace(0, 2 * np.pi, 1100)
        t = np.linspace(-1, 1, 520)
        lat = (np.pi / 2) * np.sign(t) * (1 - (1 - np.abs(t)) ** 1.0)
        self.static(self.add(3, lon, lat, wrap=1, seed=1.0, p0=(0.0, 23.74, 0.50, 0), p1=(0.92, 0.26, 0.98, 0)), 3, 0.37)
        # the landing rock at the water's edge
        L = landing_point()
        self.static(self.add(3, lon, lat, wrap=1, seed=5.0, p0=(L[0], 0.10, L[2], 0), p1=(0.62, 0.22, 0.52, 0)), 3, 0.81)
        self.foam.append((L[0], L[2], 0.62))
        # reusable boulders and buttes
        blon = np.linspace(0, 2 * np.pi, 220)
        blat = np.linspace(-np.pi / 2, np.pi / 2, 130)
        self.boulders = [self.add(4, blon, blat, wrap=1, seed=float(s)) for s in range(2, 10)]
        sl = np.linspace(0, 2 * np.pi, 48)
        st = np.linspace(-np.pi / 2, np.pi / 2, 28)
        self.pebbles = [self.add(4, sl, st, wrap=1, seed=float(s)) for s in range(11, 15)]
        a = np.linspace(0, 2 * np.pi, 520)
        h = np.concatenate([np.linspace(0, 0.85, 200), np.linspace(0.85, 1, 24)[1:]])
        self.buttes = [self.add(5, a, h, wrap=1, seed=float(s)) for s in range(1, 5)]

    def add_cpu(self, verts, normals, idx):
        self.meshes.append(dict(type=-1, verts=verts, nrm=normals, idx=idx, side=0, seed=0, wrap=0,
                                p0=(0, 0, 0, 0), p1=(0, 0, 0, 0)))
        return len(self.meshes) - 1

    def _define_vegetation(self):
        rng = np.random.default_rng(311)
        y = LEDGE_TOP - 0.008
        self.ledge_grass = Tufts(rng, [
            (-0.50, y, 1.06, 0.035, 0.13, 90, 0.0022), (-0.60, y, 0.93, 0.025, 0.09, 55, 0.0020),
            (0.36, y, 1.20, 0.022, 0.085, 55, 0.0018), (-0.28, y, 1.30, 0.018, 0.065, 40, 0.0016),
            (-0.68, y, 0.38, 0.045, 0.17, 100, 0.0025), (0.60, y - 0.02, 0.72, 0.025, 0.07, 45, 0.0018),
            (-0.10, y, 1.36, 0.012, 0.045, 22, 0.0014)])
        v, n = self.ledge_grass.pose()
        self.m_ledge_grass = self.add_cpu(v, n, self.ledge_grass.indices)
        L = landing_point()
        reeds = Tufts(rng, [
            (L[0] - 0.74, -0.06, L[2] + 0.62, 0.075, 0.54, 120, 0.0060), (L[0] - 0.88, -0.08, L[2] + 0.92, 0.07, 0.42, 80, 0.0055),
            (L[0] + 0.30, -0.07, L[2] + 1.05, 0.055, 0.40, 70, 0.0050), (L[0] + 0.42, -0.08, L[2] + 0.80, 0.04, 0.29, 40, 0.0045),
            (L[0] - 1.35, -0.05, L[2] + 2.5, 0.18, 0.55, 150, 0.008), (L[0] + 2.4, -0.05, L[2] + 3.4, 0.22, 0.60, 170, 0.008),
            (L[0] + 0.66, -0.03, L[2] - 0.15, 0.05, 0.27, 60, 0.004), (L[0] - 0.60, -0.03, L[2] - 0.45, 0.05, 0.20, 50, 0.004)])
        v, n = reeds.pose(0.0, 0.06)
        self.m_reeds = self.add_cpu(v, n, reeds.indices)
        self.shrubs = [self.add_cpu(*shrub(rng)) for _ in range(3)]

    def _place_vegetation(self):
        rng = np.random.default_rng(99)
        self.static(self.m_ledge_grass, 6, 0.3)
        self.static(self.m_reeds, 6, 0.75)
        L = landing_point()
        pts, sizes = [], []
        for _ in range(520):
            z = rng.uniform(60, 240)
            side = rng.choice((-1, 1))
            off = side * half_width(z) * rng.uniform(0.76, 0.99)
            x = center_x(z) + off
            if np.hypot(x - L[0], z - L[2]) < 6:
                continue
            pts.append((x, z))
            sizes.append(rng.uniform(0.22, 0.75) * (1.7 if rng.random() < 0.08 else 1.0))
        # sagebrush on the rim
        for _ in range(150):
            z = rng.uniform(-12, -0.8)
            x = rng.uniform(-9, 9)
            if abs(x) < 1.6 and z > -3:
                continue
            pts.append((x, z))
            sizes.append(rng.uniform(0.08, 0.26))
        h = self.floor_heights(pts)
        for (x, z), y, s in zip(pts, h, sizes):
            if y < 0.03:
                continue
            M = mat34((x, y + s * 0.22, z), rng.uniform(0, 6.28), scale=(s, s * rng.uniform(0.75, 1.15), s))
            self.instances.append((int(rng.choice(self.shrubs)), M, 7, float(rng.uniform(0, 1))))

    def animate_grass(self, t):
        """Bend the ledge grass in the gust, then rebuild its acceleration structure."""
        g = self.gpu
        gust = 0.06 + 0.75 * float(smooth(0.55, 1.15, t)) * float(1 - 0.6 * smooth(1.8, 3.0, t))
        v, n = self.ledge_grass.pose(t, gust)
        m = self.meshes[self.m_ledge_grass]
        self._copy(m, v, n)
        g.dev.wait()
        self.blas[self.m_ledge_grass] = g.blas(self.positions, m["vcount"], self.indices, m["icount"], m["voff"], m["ioff"])
        g.dev.wait()
        self.tlas = g.tlas([(self.blas[mesh], M) for mesh, M, _, _ in self.instances])

    def _copy(self, m, verts, nrm, idx=None):
        g = self.gpu
        vars = {"gp": self._params(dict(m, nu=m["vcount"], nv=m["icount"])), "inVerts": g.buffer(verts.reshape(-1)),
                "inNormals": g.buffer(nrm.reshape(-1)), "positions": self.positions, "normals": self.normals}
        g.run("geometry.slang", "copyVerts", [m["vcount"], 1, 1], vars)
        if idx is not None:
            g.run("geometry.slang", "copyIndices", [m["icount"], 1, 1],
                  {"gp": vars["gp"], "inIndices": g.buffer(idx), "indices": self.indices})

    def _generate(self):
        g = self.gpu
        voff = ioff = 0
        for m in self.meshes:
            if m["type"] >= 0:
                nu, nv = len(m["u"]), len(m["v"])
                m["nu"], m["nv"] = nu, nv
                m["vcount"] = nu * nv
                m["icount"] = (nu - 1) * (nv - 1) * 6
            else:
                m["vcount"], m["icount"] = len(m["verts"]), len(m["idx"])
                m["nu"], m["nv"] = m["vcount"], m["icount"]
            m["voff"], m["ioff"] = voff, ioff
            voff += m["vcount"]
            ioff += m["icount"]
        self.vertex_total, self.tri_total = voff, ioff // 3
        self.positions = g.buffer(size=voff * 12)
        self.normals = g.buffer(size=voff * 12)
        self.indices = g.buffer(size=ioff * 4)
        for m in self.meshes:
            if m["type"] < 0:
                self._copy(m, m["verts"], m["nrm"], m["idx"])
                continue
            vars = {"gp": self._params(m), "uVals": g.buffer(m["u"]), "vVals": g.buffer(m["v"]),
                    "positions": self.positions, "normals": self.normals, "indices": self.indices}
            g.run("geometry.slang", "genVerts", [m["vcount"], 1, 1], vars)
            g.run("geometry.slang", "genNormals", [m["vcount"], 1, 1], vars)
            g.run("geometry.slang", "genIndices", [m["icount"] // 6, 1, 1], vars)
        g.dev.wait()
        self.blas = []
        for m in self.meshes:
            self.blas.append(g.blas(self.positions, m["vcount"], self.indices, m["icount"], m["voff"], m["ioff"]))
            g.dev.wait()

    def _params(self, m):
        return {"type": max(m["type"], 0), "nu": m["nu"], "nv": m["nv"], "vertOffset": m["voff"],
                "idxOffset": m["ioff"], "seed": float(m["seed"]), "side": float(m["side"]),
                "wrapU": m["wrap"], "p0": spy.float4(*map(float, m["p0"])), "p1": spy.float4(*map(float, m["p1"]))}

    def floor_heights(self, pts):
        g = self.gpu
        pts = np.asarray(pts, np.float32)
        inp = g.buffer(pts, stride=8)
        out = g.buffer(size=len(pts) * 4)
        m = dict(type=1, nu=len(pts), nv=1, voff=0, ioff=0, seed=0, side=0, wrap=0, p0=(0, 0, 0, 0), p1=(0, 0, 0, 0))
        g.run("geometry.slang", "probeFloor", [len(pts), 1, 1], {"gp": self._params(m), "probeIn": inp, "probeOut": out})
        g.dev.wait()
        return out.to_numpy().view(np.float32).copy()

    # ------------------------------------------------------------------ rocks
    def rock(self, rng, pos, size, pebble=False, material=None, squash=(0.6, 1.0), foam=False):
        mesh = int(rng.choice(self.pebbles if pebble else self.boulders))
        s = np.array([size * rng.uniform(0.8, 1.35), size * rng.uniform(*squash), size * rng.uniform(0.8, 1.35)])
        M = mat34(pos, rng.uniform(0, 6.28), rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), s)
        mat = material if material is not None else (5 if pebble else 2)
        self.instances.append((mesh, M, mat, float(rng.uniform(0, 1))))
        if foam and pos[1] + s[1] * 0.75 > 0.02 and pos[1] - s[1] * 0.75 < 0.0:
            self.foam.append((pos[0], pos[2], (s[0] + s[2]) * 0.44))

    def _scatter(self, rng, pts, sizes, sink=0.35, **kw):
        if not len(pts):
            return
        h = self.floor_heights(pts)
        for (x, z), y, s in zip(pts, h, sizes):
            self.rock(rng, (x, y + s * (0.6 - sink), z), s, **kw)

    def _place_rocks(self):
        rng = np.random.default_rng(20)
        L = landing_point()

        # boulders standing in the river, clear of the flight line
        pts, sizes = [], []
        while len(pts) < 55:
            z = rng.uniform(68, 150)
            off = rng.uniform(-0.75, 0.75) * half_width(z)
            if abs(off) < 2.6 and z < 118:
                continue
            x = center_x(z) + off
            if np.hypot(x - L[0], z - L[2]) < 3.0:
                continue
            pts.append((x, z))
            sizes.append(rng.uniform(0.25, 1.1) * (1.6 if rng.random() < 0.12 else 1.0))
        h = self.floor_heights(pts)
        for (x, z), y, s in zip(pts, h, sizes):
            self.rock(rng, (x, max(y + s * 0.3, -s * 0.35), z), s, foam=True)
        # a few smaller stones close to the skim line, placed by hand for parallax
        for z, off, s in [(74, 2.2, 0.34), (77.5, -1.9, 0.22), (82, 3.0, 0.45), (86.5, -2.6, 0.30),
                          (89, 1.9, 0.16), (93, -1.7, 0.20), (79.5, -1.35, 0.27), (80.4, -2.05, 0.19), (90.8, -1.45, 0.24), (75.5, -2.9, 0.5), (97, 3.3, 0.55), (101, -3.1, 0.42), (104.5, 2.6, 0.2),
                          (117, -1.4, 0.38), (122, 3.2, 0.7), (115.5, 3.6, 0.28)]:
            self.rock(rng, (center_x(z) + off, -s * 0.18, z), s, foam=True)
        # stones around the landing rock
        for dx, dz, s in [(-1.15, 0.35, 0.17), (0.95, 0.75, 0.24), (1.05, -0.35, 0.13), (-0.75, -0.7, 0.09),
                          (0.45, 1.35, 0.10), (-1.7, 1.5, 0.30), (2.1, 1.9, 0.42), (-0.4, 2.7, 0.15), (-2.6, 4.2, 0.55)]:
            self.rock(rng, (L[0] + dx, -s * 0.2, L[2] + dz), s, foam=True)
        for _ in range(260):
            a, r = rng.uniform(0, 6.28), rng.uniform(0.55, 2.3)
            s = rng.uniform(0.008, 0.05)
            x, z = L[0] + np.cos(a) * r, L[2] + np.sin(a) * r * 0.8
            if np.cos(a) < 0.1 and np.sin(a) < 0.3:
                self.rock(rng, (x, rng.uniform(-0.03, 0.012), z), s, pebble=True)

        for _ in range(95):
            x, z = rng.uniform(-0.55, 0.55), rng.uniform(-0.45, 0.45)
            if np.hypot((x + 0.02) / 0.19, (z - 0.02) / 0.15) < 1.0 or np.hypot(x / 0.55, z / 0.46) > 0.9:
                continue
            s = rng.uniform(0.0011, 0.0036) * (2.8 if rng.random() < 0.05 else 1.0)
            self.rock(rng, (L[0] + x, 0.3185 + s * 0.05, L[2] + z), s, pebble=True, squash=(0.35, 0.6))

        # talus along both banks
        pts, sizes = [], []
        for _ in range(700):
            z = rng.uniform(62, 230)
            side = rng.choice((-1, 1))
            off = side * half_width(z) * rng.uniform(0.74, 1.02)
            pts.append((center_x(z) + off, z))
            sizes.append(rng.uniform(0.15, 1.0) ** 1.5 * (3.2 if rng.random() < 0.06 else 1.3))
        self._scatter(rng, pts, sizes)

        # chockstones wedged high in the slot: they chop the sunlight into separate beams
        for z, y, thick, yaw in [(15.5, 25.0, 0.55, 0.25), (19.8, 23.6, 0.9, -0.3), (25.0, 22.4, 0.45, 0.15),
                                 (27.4, 21.0, 0.7, -0.2), (33.5, 20.2, 1.15, 0.35), (37.4, 18.0, 0.4, -0.1),
                                 (42.8, 17.0, 0.95, 0.2), (46.0, 18.6, 0.5, -0.35), (51.2, 16.4, 0.8, 0.1)]:
            width = float(half_width(z)) + 1.3
            self.instances.append((int(rng.choice(self.boulders)),
                                   mat34((center_x(z), y, z), yaw, rng.uniform(-0.2, 0.2), rng.uniform(-0.16, 0.16),
                                         (width, thick * 0.75, thick)), 2, float(rng.uniform(0, 1))))

        # slot floor
        pts, sizes = [], []
        for _ in range(420):
            z = rng.uniform(2.5, 62)
            side = rng.choice((-1, 1))
            off = side * half_width(z) * rng.uniform(0.2, 0.95)
            pts.append((center_x(z) + off, z))
            sizes.append(rng.uniform(0.05, 0.45))
        self._scatter(rng, pts, sizes)

        # rim plateau around the launch ledge
        pts, sizes = [], []
        for _ in range(520):
            z = rng.uniform(-9, 0.4)
            x = rng.uniform(-6.5, 6.5)
            if abs(x) < 1.0 and z > -0.6:
                continue
            pts.append((x, z))
            sizes.append(rng.uniform(0.02, 0.16) * (2.6 if rng.random() < 0.04 else 1.0))
        self._scatter(rng, pts, sizes, pebble=True)
        # grit and pebbles on the ledge itself
        for _ in range(330):
            x, z = rng.uniform(-0.72, 0.72), rng.uniform(-0.25, 1.22)
            if abs(x) < 0.13 and 0.52 < z < 0.92:
                continue
            s = rng.uniform(0.0022, 0.009) * (2.2 if rng.random() < 0.05 else 1.0)
            if np.hypot(x / 0.8, (z - 0.5) / 0.85) > 0.92:
                continue
            self.rock(rng, (x, LEDGE_TOP - 0.001 + s * 0.15, z), s, pebble=True, squash=(0.45, 0.8))
        for x, z, s in [(-0.30, 1.05, 0.042), (0.34, 0.98, 0.022), (-0.46, 0.55, 0.030), (0.22, 1.19, 0.016), (-0.62, 0.9, 0.06)]:
            self.rock(rng, (x, LEDGE_TOP + s * 0.25, z), s, pebble=False, squash=(0.5, 0.75))

        # buttes and mesas on the horizon: (x, base y, z, radius, height)
        fixed = [(-75, 8, 105, 17, 34), (-150, 5, 230, 30, 58), (-62, 10, 215, 12, 44), (85, 12, 150, 20, 30),
                 (-230, 0, 130, 40, 52), (140, 6, 300, 38, 62), (-55, 6, 420, 26, 50), (60, 4, 500, 34, 66),
                 (-190, 0, 470, 60, 74), (230, 0, 190, 45, 55), (15, -2, 720, 70, 70), (-330, 0, 330, 75, 85),
                 (330, 0, 520, 80, 90), (-120, 0, 780, 90, 110), (170, 0, 880, 110, 120), (-420, 0, 700, 120, 120),
                 (-30, 6, 55, 5, 21), (-58, 4, 30, 7, 22.5), (-100, 6, 78, 11, 28), (-44, 7, 90, 6, 26), (-86, 3, 52, 6, 24),
                 (110, 8, 70, 13, 26), (-105, 8, 40, 15, 27), (-160, 4, -40, 34, 36), (150, 4, -20, 30, 34)]
        for x, y, z, r, h in fixed:
            mesh = int(rng.choice(self.buttes))
            self.instances.append((mesh, mat34((x, y, z), rng.uniform(0, 6.28), scale=(r, h, r * rng.uniform(0.7, 1.2))), 4, float(rng.uniform(0, 1))))
        # a wall of far mesas closing the end of the river
        for _ in range(26):
            a = rng.uniform(-1.5, 1.5)
            d = rng.uniform(620, 1100)
            r = rng.uniform(35, 90)
            x, z = np.sin(a) * d, np.cos(a) * d
            if abs(x) < 90 and z < 700:
                continue
            self.instances.append((int(rng.choice(self.buttes)), mat34((x, -4, z), rng.uniform(0, 6.28), scale=(r, rng.uniform(28, 85), r)), 4, float(rng.uniform(0, 1))))

    def _build_tlas(self):
        g = self.gpu
        data = np.zeros((len(self.instances), 4), np.uint32)
        inst = []
        for i, (mesh, M, mat, tint) in enumerate(self.instances):
            m = self.meshes[mesh]
            data[i] = (m["voff"], m["ioff"], mat, np.float32(tint).view(np.uint32))
            inst.append((self.blas[mesh], M))
        self.instance_data = g.buffer(data, stride=16)
        self.tlas = g.tlas(inst)
        foam = np.array([(x, z, r, 0) for x, z, r in self.foam], np.float32)
        self.foam_count = len(foam)
        self.foam_buf = g.buffer(foam, stride=16)
        g.dev.wait()
