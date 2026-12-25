"""Rain, splashes, the canopy cascade and drips: a particle simulation baked to point caches.

Per particle: gravity, quadratic air drag toward the local wind (including the gunship's
downwash), and collision with the street, the people and the moving canopy cloth. Every
impact is logged; the ripple solver and the sound mix both read that log.

Bake:  blender -b --factory-startup --python scripts/sim_rain.py     (after sim_cloth)
"""
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import pc2
import walk
import build_people
import build_ship
import sim_cloth

CACHE_START = C.F0 - 3
CACHE_END = C.F_END + 2
SIM_START = CACHE_START - 45
SUB = 3
DT = 1.0 / (C.FPS * SUB)
GRAV = np.array([0.0, 0.0, -9.81], np.float32)
POOLS = {"near": 5200, "far": 9500, "splash": 7000, "dump": 9000}
HIT_RAIN, HIT_PERSON, HIT_TARP, HIT_DUMP, HIT_DRIP = range(5)
N_BEADS = 3200                  # near drops that turn into glass beads while time is stopped

_g = (1 + 5 ** 0.5) / 2
ICO = np.array([(-1, _g, 0), (1, _g, 0), (-1, -_g, 0), (1, -_g, 0), (0, -1, _g), (0, 1, _g), (0, -1, -_g), (0, 1, -_g),
                (_g, 0, -1), (_g, 0, 1), (-_g, 0, -1), (-_g, 0, 1)], np.float32)
ICO /= np.linalg.norm(ICO, axis=1, keepdims=True)
ICO_FACES = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
             (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
             (8, 6, 7), (9, 8, 1)]


class Ground:
    """Height of whatever a falling drop would land on."""

    def __init__(self):
        self.x0, self.y0, self.cell = -8.0, -6.0, 0.05
        nx, ny = 320, 3200
        h = np.zeros((nx, ny), np.float32)
        r = int(0.30 / self.cell) + 1
        for x, y, _, size in build_people.layout():
            ci, cj = int((x - self.x0) / self.cell), int((y - self.y0) / self.cell)
            for i in range(max(0, ci - r), min(nx, ci + r + 1)):
                for j in range(max(0, cj - r), min(ny, cj + r + 1)):
                    d = math.hypot(self.x0 + (i + 0.5) * self.cell - x, self.y0 + (j + 0.5) * self.cell - y)
                    if d < 0.29:
                        top = (1.72 - 0.34 * (d / 0.29) ** 2) * size
                        h[i, j] = max(h[i, j], top)
        self.h, self.nx, self.ny = h, nx, ny
        tarp, start = pc2.read(C.CACHE / "cloth_canopy_tarp.pc2")
        self.tarp = tarp[:, : 47 * 29, 2].reshape(len(tarp), 47, 29)
        self.tarp_start = start

    def people(self, p):
        i = ((p[:, 0] - self.x0) / self.cell).astype(np.int32)
        j = ((p[:, 1] - self.y0) / self.cell).astype(np.int32)
        ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny)
        out = np.zeros(len(p), np.float32)
        out[ok] = self.h[i[ok], j[ok]]
        return out

    def canopy(self, p, frame):
        """(mask, height) for points over the canopy."""
        y0, y1 = C.CANOPY_Y
        xw, xf = C.WALL_X - 0.04, C.CANOPY_EDGE_X
        mask = (p[:, 0] > xf) & (p[:, 0] < xw) & (p[:, 1] > y0) & (p[:, 1] < y1)
        h = np.full(len(p), -1.0, np.float32)
        if mask.any():
            g = self.tarp[int(np.clip(frame - self.tarp_start, 0, len(self.tarp) - 1))]
            u = (xw - p[mask, 0]) / (xw - xf) * 46
            v = (p[mask, 1] - y0) / (y1 - y0) * 28
            i, j = np.minimum(u.astype(int), 45), np.minimum(v.astype(int), 27)
            fu, fv = u - i, v - j
            h[mask] = (g[i, j] * (1 - fu) * (1 - fv) + g[i + 1, j] * fu * (1 - fv)
                       + g[i, j + 1] * (1 - fu) * fv + g[i + 1, j + 1] * fu * fv)
        return mask, h


def wind(p, t):
    w = np.zeros_like(p)
    w[:, 0] = 0.45 + 0.35 * math.sin(t * 1.9) + 0.25 * np.sin(p[:, 1] * 0.6 + t * 2.7)
    w[:, 1] = -0.85 + 0.30 * math.sin(t * 1.3 + 1.0)
    if C.SHIP_ENTER - 0.3 < t < C.SHIP_GONE + 0.6:
        s = np.array(build_ship.path(t), np.float32)
        dx, dy = p[:, 0] - s[0], p[:, 1] - s[1]
        r = np.hypot(dx, dy) + 1e-3
        k = np.exp(-(r / 8.5) ** 2) * (p[:, 2] < s[2])
        w[:, 0] += dx / r * 15.0 * k * np.minimum(1.0, r / 4.0)
        w[:, 1] += dy / r * 15.0 * k * np.minimum(1.0, r / 4.0)
        w[:, 2] -= 12.0 * k
    return w


class Pool:
    def __init__(self, n, vt, rng):
        self.n, self.rng = n, rng
        self.p = np.full((n, 3), -50.0, np.float32)
        self.v = np.zeros((n, 3), np.float32)
        self.size = np.ones(n, np.float32)
        self.age = np.full(n, 99.0, np.float32)
        self.floor = np.zeros(n, np.float32)
        self.alive = np.zeros(n, bool)
        self.k = 9.81 / vt ** 2
        self.next = 0

    def step(self, t):
        dt = DT * C.time_rate(t)
        a = self.alive
        if not a.any():
            return
        p, v = self.p[a], self.v[a]
        rel = wind(p, t) - v
        sp = np.linalg.norm(rel, axis=1, keepdims=True)
        v = v + (GRAV + self.k * sp * rel) * dt
        self.v[a] = v
        self.p[a] = p + v * dt
        self.age[a] += dt

    def emit(self, p, v, size, floor=None):
        n = len(p)
        if n == 0:
            return
        idx = (self.next + np.arange(n)) % self.n
        self.next = (self.next + n) % self.n
        self.p[idx], self.v[idx], self.size[idx] = p, v, size
        self.age[idx] = 0.0
        self.floor[idx] = 0.0 if floor is None else floor
        self.alive[idx] = True


def beads(pool, cam, still, radii):
    """Round, slightly drawn-out drops for the first N_BEADS particles."""
    n = N_BEADS
    out = np.zeros((n, 12, 3), np.float32)
    out[:, :, 2] = -50.0
    grow = min(1.0, still * 1.4) if still > 0.08 else 0.0
    if grow > 0:
        p, v = pool.p[:n], pool.v[:n]
        dist = np.linalg.norm(p - cam, axis=1)
        a = pool.alive[:n] & (dist > 0.24) & (dist < 14.0) & (p[:, 2] > 0.02)
        d = v[a] / (np.linalg.norm(v[a], axis=1, keepdims=True) + 1e-6)
        r = (radii[a] * grow * np.clip((dist[a] - 0.24) / 0.35, 0.35, 1.0))[:, None, None]
        offs = ICO[None, :, :] * r                                   # (k, 12, 3)
        along = np.sum(offs * d[:, None, :], axis=2, keepdims=True)
        # drawn out into a teardrop: a long tail behind, a round nose ahead
        out[a] = p[a][:, None, :] + offs * 0.82 + d[:, None, :] * np.where(along < 0, along * 2.9, along * 0.35)
    return out.reshape(n * 12, 3)


def ropes(pool, cam, rate):
    """The cascade is real volume: each particle a drop of water stretched along its fall."""
    n = pool.n
    out = np.zeros((n, 12, 3), np.float32)
    out[:, :, 2] = -50.0
    dist = np.linalg.norm(pool.p - cam, axis=1)
    a = pool.alive & (dist > 0.4) & (pool.p[:, 2] > -1)
    if a.any():
        p, v, s = pool.p[a], pool.v[a], pool.size[a]
        speed = np.linalg.norm(v, axis=1, keepdims=True) + 1e-5
        d = v / speed
        r = (0.0034 * s)[:, None, None]
        # drawn out by their own speed, the way a camera sees falling water
        half = np.clip(speed[:, 0] * (1 / 46) * min(1.0, rate + 0.07), 0.004, 0.15)[:, None, None]
        offs = np.broadcast_to(ICO[None, :, :], (len(p), 12, 3))
        along = np.sum(offs * d[:, None, :], axis=2, keepdims=True)
        radial = offs - d[:, None, :] * along
        out[a] = p[:, None, :] + radial * r + d[:, None, :] * along * np.maximum(half, r)
    return out.reshape(n * 12, 3)


def quads(pool, cam, shutter, base_w, grow, min_len, max_len, rate=1.0, bead=0.007, beaded=0):
    n = pool.n
    out = np.zeros((n, 4, 3), np.float32)
    out[:, :, 2] = -50.0
    a = pool.alive.copy()
    to_cam = cam - pool.p
    dist = np.linalg.norm(to_cam, axis=1)
    a &= (dist > 0.34) & (pool.p[:, 2] > -1)
    if a.any():
        p, v, s = pool.p[a], pool.v[a], pool.size[a]
        speed = np.linalg.norm(v, axis=1, keepdims=True) + 1e-5
        d = v / speed
        length = np.clip(speed[:, 0] * shutter, min_len, max_len)[:, None] * (0.7 + 0.3 * s[:, None])
        still = 1.0 - min(1.0, rate)
        side = np.cross(d, to_cam[a])
        side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-6
        w = np.maximum(base_w, dist[a] * grow)[:, None] * s[:, None]
        # a stopped drop is a bead, not a streak
        bead_w = np.maximum(bead, dist[a] * 0.00085)[:, None] * s[:, None]
        w = w + (bead_w - w) * still
        length = length + (bead_w * 1.5 - length) * (1.0 - (1.0 - still) ** 3)
        near_fade = np.clip((dist[a] - 0.34) / 0.5, 0.25, 1.0)[:, None]
        if beaded:
            near_fade = near_fade * np.where(np.nonzero(a)[0] < beaded, max(0.0, 1.0 - still * 1.2), 1.0)[:, None]
        w, length = w * near_fade, length * near_fade
        mid = p - d * length * 0.42
        out[a, 0] = p - d * length
        out[a, 1] = mid + side * w * 0.5
        out[a, 2] = p
        out[a, 3] = mid - side * w * 0.5
    return out.reshape(n * 4, 3)


def bake():
    rng = np.random.default_rng(1212)
    ground = Ground()
    pools = {"near": Pool(POOLS["near"], 9.0, rng), "far": Pool(POOLS["far"], 9.0, rng),
             "splash": Pool(POOLS["splash"], 4.5, rng), "dump": Pool(POOLS["dump"], 8.0, rng)}
    boxes = {"near": (6.8, -1.0, 12.0, 9.5), "far": (9.0, 12.0, 52.0, 22.0)}   # half width, y near, y far, height

    cam_y = walk.pose(C.time_of(SIM_START))[0][1]
    for name, (hw, ya, yb, top) in boxes.items():
        pl = pools[name]
        n = pl.n
        pl.p[:, 0] = rng.uniform(-hw, hw, n)
        pl.p[:, 1] = cam_y + rng.uniform(ya, yb, n)
        pl.p[:, 2] = rng.uniform(0, top, n)
        pl.v[:] = np.array([0.45, -0.85, -8.6]) + rng.normal(0, 0.25, (n, 3))
        pl.size[:] = rng.uniform(0.7, 1.25, n)
        pl.alive[:] = True

    writers = {k: pc2.Writer(C.CACHE / f"rain_{k}.pc2", POOLS[k] * (12 if k == "dump" else 4), CACHE_END - CACHE_START + 1, CACHE_START)
               for k in POOLS}
    writers["beads"] = pc2.Writer(C.CACHE / "rain_beads.pc2", N_BEADS * 12, CACHE_END - CACHE_START + 1, CACHE_START)
    bead_r = (0.0032 + 0.0068 * rng.random(N_BEADS) ** 2.6).astype(np.float32)
    hits = []   # (t, x, y, z, kind, size)

    def log(t, pts, kind, size):
        if len(pts):
            rec = np.empty((len(pts), 6), np.float32)
            rec[:, 0] = t
            rec[:, 1:4] = pts
            rec[:, 4] = kind
            rec[:, 5] = size
            hits.append(rec)

    def splash(pts, floor, count, vh, vz, size):
        if not len(pts):
            return
        base = np.repeat(pts, count, axis=0)
        fl = np.repeat(floor, count)
        n = len(base)
        ang = rng.uniform(0, 2 * math.pi, n)
        h = rng.uniform(vh[0], vh[1], n)
        vel = np.stack([np.cos(ang) * h, np.sin(ang) * h, rng.uniform(vz[0], vz[1], n)], axis=1)
        base = base + np.array([0, 0, 0.012], np.float32)
        pools["splash"].emit(base.astype(np.float32), vel.astype(np.float32), rng.uniform(size[0], size[1], n), fl)

    released = False
    footfalls = sorted(walk.footfalls())
    foot_i = 0
    streams = rng.random(17) ** 2.1          # positions along the canopy edge, bunched at the low corner
    stream_v = rng.uniform(0.55, 1.75, 17)
    t_start = time.time()
    for frame in range(SIM_START, CACHE_END + 1):
        for sub in range(SUB):
            t = C.time_of(frame + sub / SUB)
            cam_y = walk.pose(t)[0][1]
            # ---- ambient rain
            for name, (hw, ya, yb, top) in boxes.items():
                pl = pools[name]
                old_z = pl.p[:, 2].copy()
                pl.step(t)
                p = pl.p
                depth = yb - ya
                p[:, 1] = cam_y + ya + np.mod(p[:, 1] - cam_y - ya, depth)
                p[:, 0] = -hw + np.mod(p[:, 0] + hw, 2 * hw)
                person = ground.people(p)
                over, canopy = ground.canopy(p, frame)
                on_tarp = over & (old_z >= canopy - 0.02) & (p[:, 2] <= canopy)
                on_person = (person > 0) & (old_z >= person - 0.05) & (p[:, 2] <= person)
                on_floor = (p[:, 2] <= 0.0) & ~on_tarp & ~on_person
                dead = on_tarp | on_person | on_floor | (p[:, 2] > top + 2.0)
                if t >= -1.4:
                    close = (p[:, 1] - cam_y < 17.0)
                    for mask, kind, surf in ((on_floor, HIT_RAIN, None), (on_person, HIT_PERSON, person), (on_tarp, HIT_TARP, canopy)):
                        m = mask & close
                        if not m.any():
                            continue
                        pts = p[m].copy()
                        pts[:, 2] = 0.0 if surf is None else surf[m]
                        log(t, pts, kind, pl.size[m])
                        if name == "near" or kind != HIT_RAIN:
                            splash(pts, pts[:, 2] - 0.02, 2 if kind == HIT_RAIN else 3, (0.2, 0.85), (0.55, 1.7), (0.45, 1.0))
                        else:
                            keep = rng.random(len(pts)) < 0.35
                            splash(pts[keep], pts[keep, 2] - 0.02, 2, (0.2, 0.8), (0.6, 1.6), (0.6, 1.1))
                nd = int(dead.sum())
                if nd:
                    p[dead, 0] = rng.uniform(-hw, hw, nd)
                    p[dead, 1] = cam_y + rng.uniform(ya, yb, nd)
                    p[dead, 2] = top + rng.uniform(-0.6, 0.4, nd)
                    pl.v[dead] = np.array([0.45, -0.85, -8.6]) + rng.normal(0, 0.25, (nd, 3))
            # ---- canopy cascade and drips
            g = sim_cloth.give_amount(t)
            since = t - C.DUMP_START
            rate, heavy = 22.0, False
            if 0.03 <= since:
                if since < 0.22:
                    rate, heavy = 9500.0 * (since - 0.03) / 0.19, True
                elif since < 0.75:
                    rate, heavy = 9500.0, True
                elif since < C.DUMP_END - C.DUMP_START:
                    rate, heavy = 9500.0 * math.exp(-(since - 0.75) / 0.55), True
                else:
                    rate = 140.0 * math.exp(-(since - 2.15) / 2.5) + 25.0
            n = rng.poisson(rate * DT * C.time_rate(t))
            if n and t > -1.0:
                y0, y1 = C.CANOPY_Y
                k = rng.integers(0, len(streams), n)
                loose = rng.random(n) < (0.30 if heavy else 1.0)
                v = np.where(loose, rng.random(n) ** (1.8 if heavy else 1.0), np.clip(streams[k] + rng.normal(0, 0.006, n), 0, 1))
                pos = np.empty((n, 3), np.float32)
                pos[:, 0] = C.CANOPY_EDGE_X - 0.03 + rng.normal(0, 0.012, n)
                pos[:, 1] = y0 + v * (y1 - y0)
                pos[:, 2] = C.CANOPY_Z - sim_cloth.DROP * g * (1 - v) - 0.30 * min(1.0, 0.2 + (not heavy)) - rng.uniform(0, 0.05, n)
                vel = np.empty((n, 3), np.float32)
                if heavy:
                    out = np.where(loose, rng.uniform(0.2, 2.4, n), stream_v[k] + rng.normal(0, 0.07, n))
                    vel[:, 0] = -out * (1 - 0.35 * v)
                    vel[:, 1] = -0.55 * (1 - v) + rng.normal(0, 0.09, n) + np.where(loose, rng.normal(0, 0.35, n), 0)
                    vel[:, 2] = -rng.uniform(0.2, 1.0, n) - np.where(loose, rng.uniform(-0.7, 0.6, n), 0)
                    size = np.where(loose, rng.uniform(0.35, 0.8, n), rng.uniform(0.9, 1.7, n))
                    pos += vel * rng.uniform(0, DT, n)[:, None]
                else:
                    vel[:] = (0.0, 0.0, -0.15)
                    size = rng.uniform(0.5, 0.9, n)
                pools["dump"].emit(pos, vel, size.astype(np.float32))
            pl = pools["dump"]
            pl.step(t)
            down = pl.alive & (pl.p[:, 2] <= 0.0)
            if down.any():
                pts = pl.p[down].copy()
                pts[:, 2] = 0.0
                kind = HIT_DUMP if since > 0.03 and since < 2.4 else HIT_DRIP
                log(t, pts, kind, pl.size[down])
                keep = rng.random(len(pts)) < (0.45 if kind == HIT_DUMP else 1.0)
                if kind == HIT_DUMP:
                    splash(pts[keep], pts[keep, 2] - 0.02, 2, (0.4, 2.3), (0.7, 2.7), (0.8, 1.7))
                else:
                    splash(pts[keep], pts[keep, 2] - 0.02, 5, (0.2, 0.9), (0.8, 2.1), (0.6, 1.1))
                pl.alive[down] = False
                pl.p[down, 2] = -50.0
            # ---- gravity returns: the whole street erupts
            if not released and t >= C.RELEASE + 0.05:
                n = 1700
                pts = np.stack([rng.uniform(-5.5, 5.5, n), cam_y + 0.6 + rng.uniform(0, 1, n) ** 1.4 * 13.0, np.zeros(n)], axis=1)
                splash(pts.astype(np.float32), np.full(n, -0.02, np.float32), 2, (0.2, 1.3), (1.0, 3.6), (0.7, 1.6))
                log(t, pts[::2].astype(np.float32), HIT_RAIN, np.full(len(pts[::2]), 1.6, np.float32))
                released = True
            # ---- the walker's own splashes
            while foot_i < len(footfalls) and footfalls[foot_i][0] <= t:
                _, fx, fy, strength, _ = footfalls[foot_i]
                n = int(90 * strength)
                pts = np.stack([fx + rng.normal(0, 0.06, n), fy + rng.normal(0, 0.10, n), np.zeros(n)], axis=1)
                splash(pts.astype(np.float32), np.full(n, -0.02, np.float32), 1, (0.3, 1.7), (0.4, 1.9), (0.5, 1.2))
                foot_i += 1
            # ---- splash droplets
            s = pools["splash"]
            s.step(t)
            gone = s.alive & (((s.p[:, 2] < s.floor) & (s.v[:, 2] < 0)) | (s.age > 0.55))
            s.alive[gone] = False
            s.p[gone, 2] = -50.0
        if frame >= CACHE_START:
            t = C.time_of(frame)
            cam = np.array(walk.pose(t)[0], np.float32)
            rt = C.time_rate(t)
            # falling water smears into long lines for the instant it is let go
            crash = 1.0 + 1.9 * math.exp(-(t - C.RELEASE) / 0.22) if t >= C.RELEASE + 0.02 else 1.0
            writers["near"].add(quads(pools["near"], cam, crash / 52, 0.0022 * crash ** 0.5, 0.00030, 0.06, 0.24 * crash, rt, 0.0080, N_BEADS))
            writers["beads"].add(beads(pools["near"], cam, C.stillness(t), bead_r))
            writers["far"].add(quads(pools["far"], cam, crash / 48, 0.0030 * crash ** 0.5, 0.00036, 0.08, 0.30 * crash, rt, 0.0095))
            writers["splash"].add(quads(pools["splash"], cam, 1 / 80, 0.0070, 0.00055, 0.008, 0.05, rt, 0.0075))
            writers["dump"].add(ropes(pools["dump"], cam, rt))
        if frame % 60 == 0:
            print(f"[rain] frame {frame} t={C.time_of(frame):+.1f} splash={int(pools['splash'].alive.sum())} "
                  f"dump={int(pools['dump'].alive.sum())} {time.time() - t_start:.0f}s", flush=True)
    for w in writers.values():
        w.close()
    all_hits = np.concatenate(hits)
    np.savez_compressed(C.CACHE / "rain_hits.npz", hits=all_hits)
    kinds = np.bincount(all_hits[:, 4].astype(int), minlength=5)
    print(f"[rain] impacts logged: rain={kinds[0]} people={kinds[1]} tarp={kinds[2]} cascade={kinds[3]} drips={kinds[4]}", flush=True)


def drop_material(name, color, opacity, emit, glossy=0.0):
    import lib as L
    mat, N, finish = L.material(name, haze=False)
    tr = N.add("ShaderNodeBsdfTransparent")
    lum = N.add("ShaderNodeBsdfTranslucent")
    lum.inputs["Color"].default_value = (*color, 1)
    em = N.add("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    boost = N.value("boost", 1.0)
    N.link(N.math("MULTIPLY", boost, emit), em.inputs["Strength"])
    body = N.add("ShaderNodeAddShader")
    N.link(lum.outputs[0], body.inputs[0])
    N.link(em.outputs[0], body.inputs[1])
    top = body.outputs[0]
    if glossy:
        gl = N.add("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = 0.12
        mx = N.add("ShaderNodeMixShader")
        mx.inputs[0].default_value = glossy
        N.link(top, mx.inputs[1])
        N.link(gl.outputs[0], mx.inputs[2])
        top = mx.outputs[0]
    mix = N.add("ShaderNodeMixShader")
    mix.inputs[0].default_value = opacity
    N.link(tr.outputs[0], mix.inputs[1])
    N.link(top, mix.inputs[2])
    mat.cycles.emission_sampling = "NONE"
    return finish(mix.outputs[0])


MATS = {}


def build_beads(col):
    import lib as L
    mat, N, finish = L.material("rain_bead", haze=False)
    glass = N.add("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (0.92, 0.96, 1.0, 1)
    glass.inputs["Roughness"].default_value = 0.03
    glass.inputs["IOR"].default_value = 1.33
    rim = N.add("ShaderNodeLayerWeight")
    rim.inputs["Blend"].default_value = 0.35
    em = N.add("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.72, 0.86, 1.0, 1)
    boost = N.value("boost", 1.0)
    N.link(N.math("MULTIPLY", boost, N.math("ADD", 0.006, N.math("MULTIPLY", N.math("POWER", rim.outputs["Facing"], 4.0), 0.50))),
           em.inputs["Strength"])
    add = N.add("ShaderNodeAddShader")
    N.link(glass.outputs[0], add.inputs[0])
    N.link(em.outputs[0], add.inputs[1])
    mat.cycles.emission_sampling = "NONE"
    finish(add.outputs[0])
    MATS["beads"] = mat

    drops_mesh("rain_beads", N_BEADS, mat, C.CACHE / "rain_beads.pc2", col)


def drops_mesh(name, count, mat, cache, col):
    """`count` little icosahedra whose vertices are driven by a point cache."""
    import lib as L
    verts = np.zeros((count * 12, 3), np.float32)
    verts[:, 2] = -50
    faces = [tuple(i * 12 + k for k in f) for i in range(count) for f in ICO_FACES]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces)
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    me.materials.append(mat)
    ob = L.new_obj(name, me, col)
    pc2.attach(ob, cache, CACHE_START, interpolation="NONE")
    ob.cycles.use_motion_blur = False
    ob.visible_shadow = False
    ob.visible_diffuse = False


def water_material():
    """Clear in the middle, bright at the rim: reads as water without refraction bounces."""
    import lib as L
    mat, N, finish = L.material("rain_dump", haze=False)
    lw = N.add("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    edge = N.math("POWER", lw.outputs["Facing"], 2.2)
    tr = N.add("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.93, 0.97, 1.0, 1)
    gl = N.add("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.85, 0.92, 1.0, 1)
    gl.inputs["Roughness"].default_value = 0.06
    em = N.add("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.66, 0.80, 0.90, 1)
    boost = N.value("boost", 1.0)
    N.link(N.math("MULTIPLY", boost, N.math("ADD", 0.15, N.math("MULTIPLY", edge, 0.20))), em.inputs["Strength"])
    body = N.add("ShaderNodeAddShader")
    N.link(gl.outputs[0], body.inputs[0])
    N.link(em.outputs[0], body.inputs[1])
    mix = N.add("ShaderNodeMixShader")
    N.link(N.math("ADD", 0.17, N.math("MULTIPLY", edge, 0.38)), mix.inputs[0])
    N.link(tr.outputs[0], mix.inputs[1])
    N.link(body.outputs[0], mix.inputs[2])
    mat.cycles.emission_sampling = "NONE"
    return finish(mix.outputs[0])


def animate(frames):
    import lib as L
    for f in frames:
        t = C.time_of(f)
        still = C.stillness(t)
        slam = math.exp(-max(0.0, t - C.SLAM) / 0.5) if t >= C.SLAM else 0.0
        for name, mat in MATS.items():
            L.key_value(L.mat_value(mat, "boost"), f, 1.0 + still * (0.9 + 2.2 * slam))


def build():
    import lib as L
    col = L.collection("rain")
    mats = {
        "near": drop_material("rain_near", (0.70, 0.80, 0.90), 0.26, 0.34),
        "far": drop_material("rain_far", (0.66, 0.76, 0.86), 0.30, 0.30),
        "splash": drop_material("rain_splash", (0.76, 0.84, 0.92), 0.42, 0.30),
        "dump": water_material(),
    }
    MATS.update(mats)
    build_beads(col)
    drops_mesh("rain_dump", POOLS["dump"], mats["dump"], C.CACHE / "rain_dump.pc2", col)
    for name, count in POOLS.items():
        if name == "dump":
            continue
        cache = C.CACHE / f"rain_{name}.pc2"
        if not cache.exists():
            raise FileNotFoundError(f"{cache} missing: bake with blender -b --factory-startup --python scripts/sim_rain.py")
        me = bpy.data.meshes.new(f"rain_{name}")
        verts = np.zeros((count * 4, 3), np.float32)
        verts[:, 2] = -50
        faces = np.arange(count * 4).reshape(count, 4)
        me.from_pydata(verts.tolist(), [], faces.tolist())
        me.materials.append(mats[name])
        ob = L.new_obj(f"rain_{name}", me, col)
        pc2.attach(ob, cache, CACHE_START, interpolation="NONE")
        ob.cycles.use_motion_blur = False
        ob.visible_shadow = False
        ob.visible_diffuse = False
    attach_ripples()


def attach_ripples():
    import build_city as city
    import lib as L
    first = C.CACHE / "ripples" / f"r_{C.F0:04d}.png"
    if not first.exists():
        raise FileNotFoundError(f"{first} missing: run python scripts/ripples.py")
    water = city.M["water"]
    img = bpy.data.images.load(str(first))
    img.source = "SEQUENCE"
    img.colorspace_settings.name = "Non-Color"
    node = water.node_tree.nodes["ripples"]
    node.image = img
    user = node.image_user
    user.frame_duration = C.N_FRAMES
    user.frame_start = C.F0
    user.frame_offset = C.F0 - 1
    user.use_auto_refresh = True
    L.mat_value(water, "ripple_amp").default_value = 1.15


if __name__ == "__main__":
    bake()
