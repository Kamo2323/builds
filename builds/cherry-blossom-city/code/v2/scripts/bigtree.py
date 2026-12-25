"""The giant sakura: braided trunk, limbs that keep clear of the flight path, houses in the branches and
thousands of blossom clusters that open from the roots upward."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Vector

import config as C
import kit_arch as A
import kit_nature as N
import kit_roof as R
import lib
import treedetail
from lib import MB, TAU

STATE = {}


def cam_path(t0, t1, step=4):
    d = np.load(C.CACHE / "camera.npz")
    t, p, f = d["times"], d["pos"], d["fwd"]
    m = (t >= t0) & (t <= t1)
    return t[m][::step], p[m][::step], f[m][::step]


def clearance(path, pts):
    """Distance from each point to the flight path."""
    pts = np.atleast_2d(pts)
    out = np.full(len(pts), 1e9)
    for i in range(0, len(pts), 2000):
        d = np.sqrt(((pts[i:i + 2000, None, :] - path[None]) ** 2).sum(-1))
        out[i:i + 2000] = d.min(1)
    return out


def gap_cone():
    """Eye and ray of the window through the crown, in world metres."""
    g = C.BLOSSOM_GAP
    d = np.load(C.CACHE / "camera.npz")
    i = int(np.argmin(np.abs(d["times"] - g["t"])))
    f, u = d["fwd"][i], d["up"][i]
    k = 18.0 / float(d["lens"][i])
    ray = f + np.cross(f, u) * g["sx"] * k + u * g["sy"] * k * 9 / 16
    return d["pos"][i], ray / np.linalg.norm(ray)


def in_gap(world, grow=0.0):
    g = C.BLOSSOM_GAP
    eye, ray = gap_cone()
    rel = np.atleast_2d(world) - eye
    along = rel @ ray
    off = np.linalg.norm(rel - ray * along[:, None], axis=1)
    return (along > 0) & (off < g["rad"] + grow + g["slope"] * along)


def wall22(world, side=0.04, deep=36.0):
    """World points that would stand as a near wall on the right of the frame at 22 s. Only a few sprays stay there,
    so the branches behind them and the sky between can be read."""
    d = np.load(C.CACHE / "camera.npz")
    i = int(np.argmin(np.abs(d["times"] - C.BLOSSOM_GAP["t"])))
    rel = np.atleast_2d(world) - d["pos"][i]
    f, u = d["fwd"][i], d["up"][i]
    z = rel @ f
    k = float(d["lens"][i]) / 18.0
    x = rel @ np.cross(f, u) / np.maximum(z, 0.1) * k
    y = rel @ u / np.maximum(z, 0.1) * k * 16 / 9
    return (z > 1.0) & (z < deep) & (x > side) & (x < 1.45) & (np.abs(y) < 1.4)


def nearest(P, Q):
    """For each point of P, the distance to and position of the closest point of Q."""
    d, q = np.full(len(P), np.inf), np.zeros((len(P), 3))
    for i in range(0, len(Q), 1500):
        part = Q[i:i + 1500]
        for j in range(0, len(P), 800):
            dd = ((P[j:j + 800, None] - part[None]) ** 2).sum(-1)
            k = dd.argmin(1)
            m = np.sqrt(dd[np.arange(len(k)), k])
            better = m < d[j:j + 800]
            d[j:j + 800] = np.where(better, m, d[j:j + 800])
            q[j:j + 800][better] = part[k[better]]
    return d, q


def bough(rng, a, b):
    """The points of a thin, slightly bowed twig from a to b."""
    ln = float(np.linalg.norm(b - a))
    side = N.unit(np.cross(b - a, rng.normal(size=3)))
    mid = (a + b) / 2 + side * ln * rng.uniform(0.05, 0.14) + [0, 0, ln * 0.07]
    u = np.linspace(0, 1, max(5, int(ln / 0.7)))[:, None]
    pts = (1 - u) ** 2 * a + 2 * u * (1 - u) * mid + u ** 2 * b
    pts[1:-1] += rng.normal(size=(len(pts) - 2, 3)) * 0.07
    return pts


def draw_bough(mb, pts):
    ln = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
    mb.tube(pts, np.linspace(0.05 + 0.012 * ln, 0.03, len(pts)), 5, "bark_small", cap=False)


def connect(mb, rng, P, R, wood, ok, reach=14.0):
    """Join every blossom clump to the tree. Clusters that overlap are one clump; a clump that touches no wood gets a twig
    from the nearest limb or joined clump. Returns (joined mask, [(twig points, cluster it reaches)])."""
    n = len(P)
    parent = np.arange(n)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(0, n, 500):
        dd = np.linalg.norm(P[i:i + 500, None] - P[None], axis=-1)
        for x, y in zip(*np.nonzero(dd < 0.62 * (R[i:i + 500, None] + R[None]))):
            fx, fy = find(x + i), find(y)
            if fx != fy:
                parent[fx] = fy
    comp = np.array([find(i) for i in range(n)])
    best, source = nearest(P, wood)
    done = np.isin(comp, comp[best < 0.7 * R + 0.3])
    if done.any():
        d, q = nearest(P, P[done])
        better = d < best
        best, source = np.where(better, d, best), np.where(better[:, None], q, source)
    twigs = []
    while True:
        free = np.flatnonzero(~done & (best <= reach))
        if not len(free):
            break
        j = free[best[free].argmin()]
        pts = bough(rng, source[j], P[j])
        if not ok(pts):
            best[j] = np.inf
            continue
        draw_bough(mb, pts)
        members = comp == comp[j]
        done |= members
        twigs.append((pts, j))
        d, q = nearest(P, np.concatenate([P[members], pts]))
        better = (d < best) & np.isfinite(best)
        best, source = np.where(better, d, best), np.where(better[:, None], q, source)
    return done, twigs


def tree_house(mb, rng, pos, heading, s=1.0):
    sub = MB()
    sub.lathe([(0.2, -2.4), (3.6, -0.55), (4.4, -0.45), (4.4, -0.15)], 10, "wood_dark", smooth=False)
    sub.disc((0, 0, -0.15), (0, 0, 1), 4.4, 10, "wood_mid")
    for k in range(18):
        a = TAU * k / 18
        if abs(a - 1.5 * math.pi) < 0.35:
            continue
        p = (4.2 * math.cos(a), 4.2 * math.sin(a))
        sub.box((p[0], p[1], 0.35), (0.12, 0.12, 1.0), "lacquer")
        q = (4.2 * math.cos(a + TAU / 18), 4.2 * math.sin(a + TAU / 18))
        for zz in (0.8, 0.45):
            sub.beam((p[0], p[1], zz), (q[0], q[1], zz), 0.08, 0.08, "lacquer")
    w, d, h = 4.2, 3.4, 2.5
    sub.box((0, 0.5, h / 2 - 0.1), (w - 0.2, d - 0.2, h), str(rng.choice(["plaster_white", "plaster_ochre", "plaster_rose", "plaster_jade"])))
    for x in (-w / 2, -w / 6, w / 6, w / 2):
        sub.box((x, 0.5 - d / 2, h / 2 - 0.1), (0.14, 0.14, h), "lacquer")
    for x in (-w / 3, 0, w / 3):
        sub.box((x, 0.5 - d / 2 - 0.02, 1.15), (w / 3 - 0.3, 0.05, 1.7), "shoji_lit")
        for k in range(1, 3):
            sub.box((x - (w / 3 - 0.3) / 2 + (w / 3 - 0.3) * k / 3, 0.5 - d / 2 - 0.07, 1.15), (0.05, 0.05, 1.7), "wood_dark")
        sub.box((x, 0.5 - d / 2 - 0.07, 1.4), (w / 3 - 0.3, 0.05, 0.05), "wood_dark")
    R.hip(sub, w / 2 + 1.0, d / 2 + 0.9, 1.5, loc=(0, 0.5, h - 0.1), sp=0.34, detail=2,
          tile=str(rng.choice(["tile_teal", "tile_indigo", "tile_copper", "tile_red"])), overhang=1.0, lift=0.45, fascia="gold")
    for x in (-w / 2 - 0.5, w / 2 + 0.5):
        A.chochin(sub, (x, 0.5 - d / 2 - 0.4, h - 0.9), 0.32, 0.7, "lantern_red" if x < 0 else "lantern_white", True)
    # lanterns under the deck, so the house glows when seen from below
    for k in range(10):
        a = TAU * k / 10 + 0.2
        p = (4.0 * math.cos(a), 4.0 * math.sin(a), -1.35 - 0.35 * (k % 2))
        sub.beam(p, (p[0], p[1], -0.4), 0.03, 0.03, "lacquer_black")
        A.chochin(sub, p, 0.34, 0.75, "lantern_red" if k % 3 else "lantern_white", True)
    sub.torus((0, 0, -0.3), 4.45, 0.12, 40, 6, "gold")
    mb.merge(sub, loc=pos, rot=heading, scale=s)


def trunk_radius(z_rel):
    t = np.clip(z_rel / (C.TREE_H * 0.42), 0, 1)
    return float((8.2 - 4.6 * math.sin(min(t * 1.15, 1) * math.pi * 0.75)) + (5.2 - 2.6 * t))


def gnarl(mb, pts, rad, k, res=4, amp=0.22, furrow=0.0):
    """A limb with ridged, knotted bark instead of a smooth tube."""
    pts = np.asarray(pts, float)
    n = len(pts)
    u = np.linspace(0, n - 1, (n - 1) * res + 1)
    i = np.minimum(u.astype(int), n - 2)
    f = (u - i)[:, None]
    P = pts[i] * (1 - f) + pts[i + 1] * f
    r = np.interp(u, np.arange(n), np.broadcast_to(np.asarray(rad, float), (n,)))
    mb.tube(P, r, k, "bark", cap=False)
    V = mb.vchunks[-1].astype(float)
    centre = np.repeat(P, k, axis=0)
    d = N.fbm(V * [0.85, 0.85, 0.2], 4, 5, ridged=True) + 0.55 * N.fbm(V * [0.22, 0.22, 0.16], 2, 9)
    if furrow:
        # long wavy clefts between ridges of bark, following the grain
        q = V * [0.95, 0.95, 0.17] + 0.9 * np.stack([N.fbm(V * 0.22, 2, 31), N.fbm(V * 0.22, 2, 32), np.zeros(len(V))], axis=1)
        cleft = np.clip(1 - np.abs(N.fbm(q, 3, 13)) * 4.2, 0, 1) ** 1.6
        crack = np.clip(1 - np.abs(N.fbm(V * [0.5, 0.5, 1.5], 2, 57)) * 6.0, 0, 1)
        d = d * 0.7 - furrow * cleft - furrow * 0.35 * crack
    mb.vchunks[-1] = (centre + (V - centre) * (1 + amp * d)[:, None]).astype(np.float32)
    off = mb.vchunks[-1].astype(float) - centre
    off /= np.linalg.norm(off, axis=1)[:, None] + 1e-9
    STATE.setdefault("bark", []).append((mb.vchunks[-1].astype(float), off, cleft if furrow else None))


def sacred_rope(mb, rng, base):
    """Shimenawa: a great twisted straw rope with white paper streamers, round the trunk."""
    for z_rel in (15.0, 38.0):
        R0 = trunk_radius(z_rel) + 0.7
        a = np.linspace(0, TAU, 721)
        for k in range(3):
            tw = a * 22 + TAU * k / 3
            rr = R0 + 0.52 * np.cos(tw)
            pts = np.stack([base[0] + rr * np.cos(a), base[1] + rr * np.sin(a),
                            base[2] + z_rel + 0.52 * np.sin(tw) - 0.5 * np.sin(a * 6) ** 2], axis=1)
            mb.tube(pts, 0.50, 10, "straw", cap=False)
            core = np.array([base[0], base[1], 0.0])
            for j in range(9):          # separate strands of straw lying along each cord
                fine = a * 22 + TAU * k / 3
                wind = a * 52 + TAU * j / 9
                rad_dir = pts - core
                rad_dir[:, 2] = 0
                rad_dir /= np.linalg.norm(rad_dir, axis=1, keepdims=True)
                off = 0.50 * (np.cos(wind)[:, None] * rad_dir + np.sin(wind)[:, None] * np.array([0.0, 0.0, 1.0]))
                mb.tube(pts + off, 0.085, 4, "straw_dark" if j % 3 == 0 else "straw", cap=False)
        for i in range(12):
            ang = TAU * i / 12 + 0.13
            radial = np.array([math.cos(ang), math.sin(ang), 0])
            tang = np.array([-math.sin(ang), math.cos(ang), 0])
            top = base + radial * (R0 + 0.75) + [0, 0, z_rel - 0.9]
            x = 0.0
            for j in range(4):
                c = top + tang * x + [0, 0, -0.75 - j * 1.1]
                w = 0.55
                q = [c + tang * w + [0, 0, 0.62], c - tang * w * 0.2 + [0, 0, 0.62], c - tang * w - [0, 0, 0.62], c + tang * w * 0.2 - [0, 0, 0.62]]
                mb.poly(np.array(q) + radial * 0.02 * j, "cap_white")
                x += -0.62 if j % 2 == 0 else 0.62
            if i % 2:
                tassel = base + radial * (R0 + 0.8) + [0, 0, z_rel - 1.0]
                mb.lathe([(0.5, -3.2), (0.32, -1.2), (0.12, 0.0)], 10, "straw", c=tassel + tang * 1.4)


def spiral_lanterns(mb, rng, base, path):
    """A garland of lanterns winding up the trunk."""
    n = 150
    u = np.linspace(0, 1, n)
    z = 6.0 + u * 46.0
    a = u * TAU * 4.2
    pts = np.array([[base[0] + (trunk_radius(zz) + 2.0) * math.cos(aa), base[1] + (trunk_radius(zz) + 2.0) * math.sin(aa),
                     base[2] + zz] for zz, aa in zip(z, a)])
    far = clearance(path, pts) > 4.0
    for i in range(n - 1):
        if far[i] and far[i + 1]:
            mb.beam(pts[i], pts[i + 1], 0.07, 0.07, "lacquer_black")
    for i in range(0, n, 2):
        if far[i]:
            A.chochin(mb, pts[i] - [0, 0, 0.85], 0.48, 1.1, "lantern_red" if i % 6 else "lantern_white", True)


def build(coll, rng, info, log=print):
    treedetail.materials()
    fill = bpy.data.lights.new("trunk_fill", "AREA")
    fill.shape = "DISK"
    fill.size = 22.0
    fill.energy = 11000.0
    fill.color = (1.0, 0.90, 0.78)
    fo = bpy.data.objects.new("trunk_fill", fill)
    coll.objects.link(fo)
    fo.location = (38.0, 236.0, 36.0)
    fo.rotation_euler = (Vector((0.0, 268.0, 48.0)) - fo.location).to_track_quat("-Z", "Y").to_euler()
    fo.visible_camera = False
    fo.visible_glossy = False
    STATE.pop("bark", None)
    base = np.array(C.TREE_POS, float)
    H = C.TREE_H
    K = C.TREE_K
    tt, path, pf = cam_path(16.6, 24.6)
    path = base + (path - base) / K          # model at the small size, then grow tree and flight together
    mb = MB()

    # island mound, roots, rocks
    u = np.linspace(0, TAU, 73)
    rr = np.linspace(0, 1, 14)
    U, Rr = np.meshgrid(u, rr, indexing="ij")
    rad = Rr * 36.0
    X, Y = np.cos(U) * rad, np.sin(U) * rad
    p = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], axis=1)
    Z = 6.0 * np.clip(1 - Rr.ravel() ** 2, 0, 1) ** 1.3 + N.fbm(p / 9.0, 3, 5) * 0.8 * (1 - Rr.ravel())
    mound = np.stack([X.ravel() + base[0], Y.ravel() + base[1], Z + base[2] + 0.02], axis=1).reshape(73, 14, 3)
    mb.grid(mound, "moss", flip=True)

    # braided trunk
    strands = 7
    trunk_top = base + [0, 0, H * 0.40]
    for i in range(strands):
        a0 = TAU * i / strands
        t = np.linspace(0, 1, 28)
        ang = a0 + t * 1.9 + 0.25 * np.sin(t * 6 + i)
        rr_ = 8.2 - 4.6 * np.sin(np.clip(t * 1.15, 0, 1) * math.pi * 0.75) + 5.0 * np.clip(0.16 - t, 0, 1) / 0.16
        pts = np.stack([base[0] + rr_ * np.cos(ang), base[1] + rr_ * np.sin(ang), base[2] + 1.0 + t * H * 0.42], axis=1)
        rad = 5.2 - 2.6 * t + 1.6 * np.clip(0.12 - t, 0, 1) / 0.12
        rad = rad * (1 + 0.12 * np.sin(t * 23 + i * 2.1))
        gnarl(mb, pts, rad, 120, res=11, amp=0.24, furrow=0.75)
        # roots
        for j in range(2):
            a = a0 + j * 0.42 + rng.uniform(-0.1, 0.1)
            s = np.linspace(0, 1, 16)
            rrr = 9 + s * rng.uniform(22, 38)
            aa = a + 0.35 * np.sin(s * 4 + i + j) * s
            zz = base[2] + 9.5 * (1 - s) ** 2.2 + 6.0 * np.clip(1 - (rrr / 50) ** 2, 0, 1) ** 1.3 * s - 0.8 * s
            root = np.stack([base[0] + rrr * np.cos(aa), base[1] + rrr * np.sin(aa), zz], axis=1)
            gnarl(mb, root, 3.0 * (1 - s) ** 1.2 + 0.35, 48, res=6, furrow=0.55)
    gnarl(mb, [base + [0, 0, 0], base + [0, 0, H * 0.45]], [8.0, 4.0], 180, res=200, amp=0.2, furrow=0.8)
    n_trunk = len(STATE["bark"])

    sacred_rope(mb, rng, base)
    spiral_lanterns(mb, rng, base, path)

    anchors: list[np.ndarray] = []
    stems: list[np.ndarray] = []
    twig_ends: list[np.ndarray] = []
    drawn: list[np.ndarray] = []

    high = path[(tt > 20.2) & (tt < 23.4)][::5]      # the flight clears blossom here, so thin wood must go with it

    def branch(start, direction, length, r0, depth, up=0.05):
        pts = [np.asarray(start, float)]
        d = N.unit(direction)
        segs = 9
        for k in range(segs):
            d = N.unit(d + rng.normal(size=3) * 0.2 + np.array([0, 0, up]))
            pts.append(pts[-1] + d * length / segs)
        pts = np.array(pts)
        out = np.hypot(pts[:, 0] - base[0], pts[:, 1] - base[1]) > 56.0      # keep the crown one readable shape
        if out.any():
            pts = pts[:max(int(np.argmax(out)), 2)]
        hole = in_gap(base + (pts - base) * K, r0 * K)
        if hole[1:].any():
            cut_at = int(np.argmax(hole[1:])) + 1
            if cut_at < 3:
                return
            pts = pts[:cut_at]
        dc = clearance(path, pts)
        if (dc[1:] < r0 + 5.0).any():
            bad = int(np.argmax(dc < r0 + 5.0))
            if bad < 4:
                return
            pts = pts[:bad]
            if len(pts) < 3:
                return
        u_ = np.linspace(0, 1, len(pts))
        gnarl(mb, pts, r0 * (1 - 0.45 * u_) * (1 - 0.92 * u_ ** 4), max(8, int(8 + r0 * 9)), res=3, furrow=0.5 if r0 > 1.2 else 0.0)
        heading_ = N.unit(pts[-1] - pts[-2])
        for _ in range(3):
            tw = [pts[-1]]
            dv = N.unit(heading_ + rng.normal(size=3) * 0.7 + [0, 0, 0.15])
            for _s in range(4):
                dv = N.unit(dv + rng.normal(size=3) * 0.35)
                tw.append(tw[-1] + dv * rng.uniform(0.6, 1.1))
            if clearance(path, np.array(tw)).min() > 2.6 and not in_gap(base + (np.array(tw) - base) * K, 1.0).any():
                if clearance(high, np.array(tw)).min() > 10.5:      # a bare twig in the open reads as a stick
                    mb.tube(np.array(tw), np.linspace(r0 * 0.045 + 0.04, 0.015, 5), 5, "bark_small", cap=False)
                    drawn.extend(tw)
                twig_ends.extend(tw[1:])
        twig_ends.append(pts[-1])
        stems.extend(pts[2:])
        stems.extend((pts[2:] + pts[1:-1]) * 0.5)      # closer points, so blossom can cover the whole limb
        for k in range(len(pts) // 2, len(pts)):
            if depth <= 1:
                anchors.append(pts[k] + rng.normal(size=3) * 1.6)
        if depth <= 0:
            for k in range(3):
                anchors.append(pts[-1] + rng.normal(size=3) * 2.6)
            return
        for c in range(4 if depth > 1 else 3):
            k = len(pts) - 1 if c == 0 else int(rng.integers(len(pts) // 3, len(pts)))
            dirv = N.unit(pts[k] - pts[k - 1])
            axis = N.unit(np.cross(dirv, rng.normal(size=3)))
            nd = N.rotate_about(dirv, axis, rng.uniform(0.5, 1.15) * (0.5 if c == 0 else 1.0))
            branch(pts[k], nd, length * rng.uniform(0.56, 0.72), r0 * (0.58 if c == 0 else 0.45), depth - 1, up)

    n_limbs = 11
    for i in range(n_limbs):
        a = TAU * i / n_limbs + rng.uniform(-0.2, 0.2)
        level = (i % 4) / 3
        z0 = H * (0.27 + 0.2 * level)
        start = base + [math.cos(a) * 3.0, math.sin(a) * 3.0, z0]
        el = 0.18 + 0.55 * level + rng.uniform(-0.1, 0.1)
        branch(start, (math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)), H * rng.uniform(0.27, 0.34),
               3.3 - level * 0.8, 2, up=0.07)
    for i in range(4):
        a = TAU * i / 4 + 0.5
        branch(trunk_top, (math.cos(a) * 0.5, math.sin(a) * 0.5, 1.0), H * 0.3, 3.0, 2, up=0.06)
    log(f"    limbs done, {len(anchors)} tips")

    # houses up the trunk, in world metres; each faces the lens at the moment it sees the house best
    def place_house(wp, s):
        pos = base + (np.array(wp, float) - base) / K
        v = pos - path
        dist = np.linalg.norm(v, axis=1)
        facing = np.where((tt > 17.4) & (tt < 23.0), (v * pf).sum(1) / dist, -2.0)
        i = int(np.argmax(facing - dist * 0.004))
        p0, th = path[i], float(tt[i])
        heading = math.atan2(p0[0] - pos[0], -(p0[1] - pos[1]))
        tree_house(mb, rng, pos, heading, s)
        away = N.unit(np.r_[pos[:2] - base[:2], 0.0])[:2]
        root = np.r_[base[:2] + away * 3.0, pos[2] - 12]
        mid = (root + pos) / 2 + [0, 0, -4]
        limb_pts = np.array([root, (root + mid) / 2, mid, (mid + pos) / 2 + [0, 0, -2.0], pos + [0, 0, -1.6]])
        if clearance(path, limb_pts).min() > 7.0:
            gnarl(mb, limb_pts, [1.9, 1.5, 1.2, 1.0, 0.85], 28, res=5)
        STATE.setdefault("houses", []).append(pos)
        STATE.setdefault("house_times", []).append(th)

    for wp in ((15.9, 292.9, 60.3), (2.5, 244.1, 102.8), (-19.0, 253.9, 51.9), (3.2, 295.3, 97.3), (17.6, 275.8, 43.1),
               (18.0, 270.2, 106.5), (6.8, 251.2, 30.9), (16.0, 252.5, 70.3), (-10.1, 249.1, 83.0)):
        place_house(wp, 1.2)

    bk = STATE["bark"][:n_trunk]
    step = 3
    samples = (np.concatenate([b[0][::step] for b in bk]), np.concatenate([b[1][::step] for b in bk]))
    sprays = treedetail.build(mb, rng, base, H, trunk_radius, lambda p: clearance(path, p), STATE.get("houses", []), samples)

    # lanterns hung inside the blossom, so the eye always has a warm point to travel to
    lant = []
    d_cam = np.load(C.CACHE / "camera.npz")
    wt, wp_, wf = d_cam["times"], d_cam["pos"], d_cam["fwd"]
    wpath = wp_[(wt > 20.0) & (wt < 24.6)][::4]
    for k, th in enumerate(np.arange(20.5, 23.8, 0.36)):
        i = int(np.argmin(np.abs(wt - th)))
        f = wf[i]
        right = N.unit(np.cross(f, [0.0, 0.0, 1.0]))
        up = np.cross(right, f)
        side = 1.0 if k % 2 else -1.0
        q = wp_[i] + f * rng.uniform(13.0, 19.0) + right * side * rng.uniform(3.5, 8.0) + up * rng.uniform(-3.0, 4.0)
        if np.linalg.norm(wpath - q, axis=1).min() < 3.5:
            continue
        yaw = math.atan2(wp_[i][0] - q[0], -(wp_[i][1] - q[1]))
        lant.append((q - [0, 0, 2.2], float(th), q, yaw, k))

    # stone lanterns and rocks round the roots
    for k in range(16):
        a = TAU * k / 16
        r = 30.0
        z = base[2] + 6.0 * (1 - (r / 50) ** 2) ** 1.3 - 0.3
        A.toro(mb, (base[0] + r * math.cos(a), base[1] + r * math.sin(a), z), 1.5)
    for k in range(40):
        a, r = rng.uniform(0, TAU), rng.uniform(14, 34)
        z = base[2] + 6.0 * max(0, 1 - (r / 50) ** 2) ** 1.3
        mb.merge(N.rock(rng, rng.uniform(0.7, 2.6), "moss"), loc=(base[0] + r * math.cos(a), base[1] + r * math.sin(a), z))
    ob = mb.to_object("giant_tree", coll, loc=tuple(base * (1 - K)), scale=(K, K, K))
    # little vermilion bridge from the tea house
    mb = MB()
    xs = np.linspace(0, 1, 15)
    ys = 186 + 38 * xs
    zs = C.BANK_Z + 2.6 * np.sin(xs * math.pi)
    for i in range(14):
        mb.beam((0 - 6.0, ys[i], zs[i]), (0 - 6.0, ys[i + 1], zs[i + 1]), 4.2, 0.3, "wood_mid")
        for sx in (-8.0, -4.0):
            mb.beam((sx, ys[i], zs[i] + 1.0), (sx, ys[i + 1], zs[i + 1] + 1.0), 0.14, 0.14, "lacquer")
            mb.box((sx, ys[i], zs[i] + 0.5), (0.18, 0.18, 1.1), "lacquer")
    mb.to_object("garden_bridge", coll)

    # lantern strings in the boughs
    ln = MB()
    pts = np.array(anchors)
    low = pts[(pts[:, 2] < base[2] + H * 0.6)]
    low = low[clearance(path, low) > 8.0]
    for k in range(min(170, len(low))):
        p = low[int(rng.integers(len(low)))]
        drop = rng.uniform(2.0, 6.0)
        if clearance(path, p - [0, 0, drop])[0] < 4.0:
            continue
        ln.beam(p, p - [0, 0, drop], 0.05, 0.05, "lacquer_black")
        A.chochin(ln, p - [0, 0, drop + 0.55], 0.45, 1.05, "lantern_red" if k % 3 else "lantern_white", False)
    ln.to_object("tree_lanterns", coll, loc=tuple(base * (1 - K)), scale=(K, K, K))

    # warm light beside the lens so the crown never reads as a dark cave from inside
    for k, th in enumerate((20.6, 21.3, 22.0, 22.7, 23.3)):
        i = int(np.argmin(np.abs(tt - th)))
        p0, f = path[i], pf[i]
        right = N.unit(np.cross(f, [0.0, 0.0, 1.0]))
        side = 1.0 if k % 2 else -1.0
        lamp = bpy.data.lights.new(f"tree_fill{k}", "POINT")
        lamp.color = (1.0, 0.80, 0.70)
        lamp.energy = 4600.0
        lamp.shadow_soft_size = 4.0
        ob = bpy.data.objects.new(f"tree_fill{k}", lamp)
        coll.objects.link(ob)
        ob.location = base + (p0 + (right * 9.0 * side + np.array([0.0, 0.0, 6.0]) - f * 2.0) / K - base) * K
        ob.visible_camera = False

    # warm fill on the camera side of the climb, because the sun is behind the houses there
    for k, (th, side) in enumerate(((17.8, -1.0), (18.6, 1.0), (19.4, -1.0), (20.1, 1.0))):
        i = int(np.argmin(np.abs(tt - th)))
        p0, f = path[i], pf[i]
        right = N.unit(np.cross(f, [0.0, 0.0, 1.0]))
        lamp = bpy.data.lights.new(f"climb_fill{k}", "POINT")
        lamp.color = (1.0, 0.74, 0.52)
        lamp.energy = 17000.0
        lamp.shadow_soft_size = 6.0
        ob = bpy.data.objects.new(f"climb_fill{k}", lamp)
        coll.objects.link(ob)
        ob.location = base + (p0 + (right * 15.0 * side + np.array([0.0, 0.0, -3.0]) + f * 6.0) / K - base) * K
        ob.visible_camera = False

    # blossom: fill out the crown around the limbs
    pts = np.array(anchors)
    extra = []
    centre = base + [0, 0, H * 0.67]
    while len(extra) < 3300:
        d = N.unit(rng.normal(size=3))
        rr_ = 0.62 + 0.38 * rng.random() ** 0.6
        p = centre + d * [H * 0.45 * rr_, H * 0.45 * rr_, H * 0.31 * rr_]
        if p[2] > base[2] + H * 0.34:
            extra.append(p)
    near_tip = pts[rng.integers(0, len(pts), 6800)] + rng.normal(size=(6800, 3)) * 2.0
    pos = np.concatenate([pts, near_tip, np.array(extra)])
    pos = pos[(clearance(path, pos) > 9.0) & (np.hypot(pos[:, 0] - base[0], pos[:, 1] - base[1]) < 61.0)]
    # gaps: ragged holes through the whole crown, and a clear throat along the upper flight
    holes = N.fbm(pos * (1.0 / 11.0), 3, 41)
    pos = pos[(holes > -0.10) | (rng.random(len(pos)) < 0.06)]
    upper = path[(tt > 20.2) & (tt < 23.4)][::5]
    pos = pos[clearance(upper, pos) > 12.0]
    way_out = path[(tt >= 23.4) & (tt < 24.6)][::3]           # tighter where we leave, so the top stays full
    pos = pos[clearance(way_out, pos) > 4.5]
    st = np.array(stems)
    st = st[st[:, 2] > base[2] + H * 0.6]
    cover = st[rng.integers(0, len(st), 1500)] + rng.normal(size=(1500, 3)) * 1.5 + [0, 0, 0.8]
    cover = cover[(clearance(path, cover) > 4.0) & (clearance(upper, cover) > 9.0)]
    cover = cover[np.hypot(cover[:, 0] - base[0], cover[:, 1] - base[1]) < 61.0]
    pos = np.concatenate([pos, cover])
    cam_all = np.load(C.CACHE / "camera.npz")
    for th, sx, sy, rad in ((21.7, 0.55, 0.45, 1.5), (22.0, 0.45, 0.30, 1.3), (22.0, 0.80, -0.30, 1.1), (22.0, 0.20, -0.45, 0.9),
                            (22.0, -0.55, 0.62, 1.2), (22.6, 0.50, 0.00, 1.3), (21.2, -0.35, 0.40, 1.2),
                            (22.0, 0.42, 0.12, 2.2), (22.0, 0.74, 0.42, 1.8), (22.0, 0.66, -0.34, 1.6), (22.0, 0.30, 0.66, 1.4),
                            (22.0, 0.95, 0.02, 2.0), (22.0, 0.12, 0.05, 1.4), (22.0, 0.54, 0.86, 1.2)):
        i = int(np.argmin(np.abs(cam_all["times"] - th)))
        eye, f, u = cam_all["pos"][i], cam_all["fwd"][i], cam_all["up"][i]
        k_ = 18.0 / float(cam_all["lens"][i])
        ray = N.unit(f + np.cross(f, u) * sx * k_ + u * sy * k_ * 9 / 16)
        rel = base + (pos - base) * K - eye                    # measure in world metres
        along = rel @ ray
        off = np.linalg.norm(rel - ray * along[:, None], axis=1)
        pos = pos[(along < 0) | (off > rad + 0.085 * along)]
    for q, th, *_ in lant:                                     # keep each lantern string in view
        hp = base + (q - base) / K
        for back in (0.2, 0.7):
            c0 = path[int(np.argmin(np.abs(tt - (th - back))))]
            ab = hp - c0
            u = np.clip((pos - c0) @ ab / (ab @ ab), 0, 1)
            pos = pos[np.linalg.norm(pos - c0 - ab * u[:, None], axis=1) > 1.6 + 0.8 * u]
    for hp in STATE.get("houses", []):
        pos = pos[np.sqrt((((pos - hp - [0, 0, 1.2]) / [1.3, 1.3, 1.0]) ** 2).sum(1)) > 4.0]
    # open sight lines from the flight to every house
    for hp, th in zip(STATE.get("houses", []), STATE.get("house_times", [])):
        for back in (0.0, 0.35, 0.7):
            c0 = path[int(np.argmin(np.abs(tt - (th - back))))]
            ab = hp + [0, 0, 1.0] - c0
            u = np.clip((pos - c0) @ ab / (ab @ ab), 0, 1)
            pos = pos[np.linalg.norm(pos - c0 - ab * u[:, None], axis=1) > 3.5 + 2.0 * u]
    ends = np.array(twig_ends)
    ends = ends[ends[:, 2] > base[2] + H * 0.45]
    ends = np.repeat(ends, 2, axis=0) + rng.normal(size=(len(ends) * 2, 3)) * 0.55
    ends = ends[(clearance(path, ends) > 3.6) & (clearance(upper, ends) > 10.0)]
    bare = np.array(stems)
    bare = bare[bare[:, 2] > base[2] + H * 0.5]
    bare = np.repeat(bare, 2, axis=0) + rng.normal(size=(len(bare) * 2, 3)) * 0.7
    bare = bare[(clearance(path, bare) > 2.3) & (clearance(upper, bare) > 3.6)]
    bare = bare[~in_gap(base + (bare - base) * K, 1.5)]
    tips_small = np.concatenate([ends, sprays])
    n_full = len(pos)
    pos = np.concatenate([pos, tips_small])
    hole = in_gap(base + (pos - base) * K, 2.6)
    n_full -= int(hole[:n_full].sum())
    pos = pos[~hole]
    eye, ray = gap_cone()
    d22 = np.load(C.CACHE / "camera.npz")
    f22 = d22["fwd"][int(np.argmin(np.abs(d22["times"] - C.BLOSSOM_GAP["t"])))]
    rel = base + (pos - base) * K - eye
    dist = np.linalg.norm(rel, axis=1)
    seen = rel @ f22 > dist * math.cos(math.radians(52))
    patch = N.fbm(pos * (1.0 / 5.5), 3, 91)
    keep = np.where(dist < 28, 0.06, np.where(dist < 50, 0.30, np.where(dist < 76, 0.62, 1.0)))
    live = ~seen | (patch > np.quantile(patch, 0.5) + (0.5 - keep) * 0.55) | (keep >= 1.0)
    n_full = int(live[:n_full].sum())
    pos = pos[live]
    dress = bare[~in_gap(base + (bare - base) * K, 2.6)]        # blossom on the limbs themselves is never thinned away
    w22 = base + (pos - base) * K
    front = wall22(w22)
    mid = wall22(w22, 0.0, 110.0) & ~front
    fine, broad = N.fbm(pos * (1.0 / 3.5), 2, 77), N.fbm(pos * (1.0 / 5.0), 2, 53)
    keep = (~front & ~mid) | (front & (fine > np.quantile(fine, 0.55))) | (mid & (broad > np.quantile(broad, 0.66)))
    n_full = int(keep[:n_full].sum())
    near_d = wall22(base + (dress - base) * K)
    dress = dress[~near_d | (rng.random(len(dress)) < 0.6)]
    pos = np.concatenate([pos[keep], dress])      # the dressing on the limbs stays, so no wood ends bare
    world_pos = base + (pos - base) * K
    hang = MB()
    hung = 0
    for _, th, q, yaw, k in lant:
        rel = world_pos - q
        above = world_pos[(np.hypot(rel[:, 0], rel[:, 1]) < 7.0) & (rel[:, 2] > 0.5) & (rel[:, 2] < 34.0)]
        if not len(above):                                     # nothing to hang from: leave it out
            continue
        top = above[np.argmin(np.linalg.norm(above - q, axis=1))]
        hung += 1
        hang.beam(top, q, 0.05, 0.05, "lacquer_black")
        for j, word in enumerate(("\u685c", "\u82b1", "\u6625")):          # sakura, flower, spring
            one = MB()
            A.chochin(one, (0, 0, 0), 0.55, 1.2, "lantern_white" if (j + k) % 3 == 0 else "lantern_red", True, word, True)
            hang.merge(one, loc=tuple(q - np.array([0, 0, 0.75 + j * 1.45])), rot=yaw)
    hang.to_object("bloom_lanterns", coll)
    log(f"    {hung} of {len(lant)} lantern strings hung")
    n = len(pos)

    lib_c = lib.library("blossom")
    k = 0
    for state in ("bud", "half", "open"):
        for v, mat in enumerate(("petal_deep", "petal", "petal_white")):
            mb_ = N.cluster(rng, 2.5, 62 if state == "open" else (48 if state == "half" else 34),
                            0.52, mat, state, leaves=5 if v == 1 else 0)
            mb_.to_object(f"{k:02d}_{state}{v}", lib_c)
            k += 1
    # deep pink in the heart of the crown, near white on the outside, so it has volume
    q = np.linalg.norm((pos - centre) / [H * 0.45, H * 0.45, H * 0.31], axis=1) + rng.normal(0, 0.09, n)
    variant = np.where(q < 0.44, 0, np.where(q < 0.74, 1, 2))
    rot = rng.uniform(0, TAU, (n, 3)) * [0.12, 0.12, 1.0]
    size = rng.uniform(0.72, 1.25, n) * K * 0.86
    # thin the outer crown in patches so it has lumps with shade between them, not one smooth ball
    lump = N.fbm(pos * (1.0 / 9.0), 3, 17)
    cut = (variant > 0) & (lump < -0.12)
    size = np.where(cut, 0.0, np.where(lump > 0.18, size * 1.22, size))
    size[n_full:] = rng.uniform(0.40, 0.72, len(size) - n_full) * K * 0.86      # sprays and twig ends: small and never cut
    variant[n_full:] = rng.integers(1, 3, len(size) - n_full)
    pos = base + (pos - base) * K
    zmin, zmax = pos[:, 2].min(), pos[:, 2].max()
    bloom = 12.35 + (pos[:, 2] - zmin) / (zmax - zmin) * 4.0 + rng.uniform(-0.22, 0.22, n)

    # no clump hangs in the air: everything the lens can see from inside the crown is joined to a limb
    dice = np.random.default_rng(5)
    wood = np.concatenate([b[0][::2] for b in STATE["bark"]] + ([np.array(drawn)] if drawn else []))
    wood = base + (wood - base) * K
    cam = np.load(C.CACHE / "camera.npz")
    near = np.zeros(n, bool)
    for th in (20.8, 21.4, 22.0, 22.6, 23.2):
        i = int(np.argmin(np.abs(cam["times"] - th)))
        rel = pos - cam["pos"][i]
        dist = np.linalg.norm(rel, axis=1)
        near |= (dist < 100.0) & (rel @ cam["fwd"][i] > dist * 0.5)
    flight = cam["pos"][(cam["times"] > 16.0) & (cam["times"] < 25.0)][::6]
    near_wood = wood[nearest(wood, flight[::4])[0] < 135.0]
    twig_mb = MB()
    ids = np.flatnonzero(near & (size > 0.05))
    joined, twigs = connect(twig_mb, dice, pos[ids], 2.5 * size[ids], near_wood,
                            lambda q: clearance(flight, q).min() > 2.4 and not in_gap(q, 0.3).any())
    size[ids[~joined]] = 0.0
    extra = []
    for pts, j in twigs:                                        # a little blossom along each twig, so none is bare
        steps = int(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() / 1.7)
        for i in range(1, steps):
            extra.append((pts[int(i / steps * (len(pts) - 1))] + dice.normal(size=3) * 0.3, ids[j]))
    if extra:
        src = np.array([e[1] for e in extra])
        m = len(extra)
        pos = np.concatenate([pos, np.array([e[0] for e in extra])])
        variant = np.concatenate([variant, dice.integers(1, 3, m)])
        rot = np.concatenate([rot, dice.uniform(0, TAU, (m, 3)) * [0.12, 0.12, 1.0]])
        size = np.concatenate([size, dice.uniform(0.24, 0.40, m) * K * 0.86])
        bloom = np.concatenate([bloom, bloom[src]])
        n += m
    twig_mb.to_object("crown_twigs", coll)
    STATE["wood"] = np.concatenate([near_wood] + [t[0] for t in twigs] + [pos[ids[joined]]])
    log(f"    {len(twigs)} twigs join {int(joined.sum())} of {len(ids)} clusters, {int((~joined).sum())} loose ones removed")
    sc = lib.Scatter("canopy", lib_c, n, coll)
    STATE.update(scatter=sc, pos=pos, variant=variant, rot=rot, size=size, bloom=bloom)
    sc.set(pos=pos, idx=6 + variant, rot=rot, scl=size)
    log(f"    {n} blossom clusters")
    np.savez(C.CACHE / "tree.npz", pos=pos, variant=variant, rot=rot, size=size, bloom=bloom)


def pose(t):
    """Per-cluster state at film time t: (idx, scale)."""
    d = STATE.get("data")
    if d is None:
        d = STATE["data"] = dict(np.load(C.CACHE / "tree.npz"))
    n = len(d["pos"])
    if t < 10.55 or t >= C.T_CUT_NIGHT:
        return 6 + d["variant"], d["size"]
    bt = d["bloom"]
    state = np.where(t < bt - 0.28, 0, np.where(t < bt, 1, 2))
    age = t - bt
    pop = np.where(state == 2, 1.0 + 0.28 * np.exp(-np.maximum(age, 0) * 5.0) * np.sin(np.maximum(age, 0) * 14.0), 1.0)
    pop = np.where(state == 2, pop * np.clip(0.72 + age * 2.0, 0.72, 1.0), pop)
    return state * 3 + d["variant"], d["size"] * pop
