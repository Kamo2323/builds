"""What makes the great trunk a place to live and not a brown wall: a red stair winding up it, ring walkways, rope
bridges to the houses, lit windows and doors let into the bark, moss, vines and sprays of blossom.
All in the tree's model coordinates (before it is grown by TREE_K)."""
from __future__ import annotations

import math

import numpy as np

import kit_arch as A
import kit_nature as N
import kit_roof as R
import mats
from lib import MB, TAU


def materials():
    mats.solid("leaf_moss", (0.085, 0.165, 0.008), rough=0.75, island=0.35)
    mats.solid("leaf_moss_lit", (0.22, 0.34, 0.015), rough=0.7, island=0.3)
    mats.solid("tree_window", (1.0, 0.72, 0.36), rough=0.6, emit=(1.0, 0.62, 0.22), day=3.2, night=4.0)
    mats.solid("rope_tan", (0.45, 0.30, 0.11), rough=0.8)


def _dir(a):
    return np.array([math.cos(a), math.sin(a), 0.0])


def _tan(a):
    return np.array([-math.sin(a), math.cos(a), 0.0])


def build(mb, rng, base, H, radius, clear, houses, samples):
    """radius(z) is the trunk's outer radius; clear(points) the distance to the flight; samples (points, outward)."""
    def ok(p, d=2.6):
        return clear(np.atleast_2d(p)).min() > d

    def at(a, z, off):
        return base + _dir(a) * (radius(z) + off) + [0, 0, z]

    # ---- the stair: treads, a red rail and a lantern now and then
    a0, turns, z0, z1 = math.radians(-165), 2.35, 2.6, 47.0
    n = int((z1 - z0) / 0.27)
    prev = None
    for i in range(n):
        q = i / (n - 1)
        z = z0 + (z1 - z0) * q
        a = a0 + turns * TAU * q
        mid = at(a, z, 0.95)
        if not ok(mid):
            prev = None
            continue
        inner, outer = at(a, z, 0.0), at(a, z, 1.75)
        mb.beam(inner, outer, 0.62, 0.11, "wood_mid" if i % 2 else "wood_cherry")
        post_top = outer + [0, 0, 1.05]
        if i % 3 == 0:
            mb.beam(outer, post_top, 0.11, 0.11, "lacquer")
            mb.sphere(post_top + [0, 0, 0.08], 0.11, 6, 4, "gold")
        if prev is not None:
            mb.tube([prev[0], post_top], 0.075, 6, "lacquer", cap=False)
            mb.tube([prev[1], outer - [0, 0, 0.14]], 0.12, 6, "wood_dark", cap=False)
        prev = (post_top, outer - [0, 0, 0.14])
        if i % 11 == 5:
            A.chochin(mb, post_top + [0, 0, -0.1] + _dir(a) * 0.45, 0.30, 0.66, "lantern_red" if i % 22 == 5 else "lantern_white",
                      True)
            mb.beam(post_top, post_top + _dir(a) * 0.45 + [0, 0, 0.45], 0.05, 0.05, "lacquer_black")

    # ---- ring walkways right round the trunk, braced from below
    for zr, width in ((17.5, 2.3), (34.0, 2.0)):
        seg = 64
        angs = np.linspace(0, TAU, seg + 1)
        for k in range(seg):
            a, b = angs[k], angs[k + 1]
            p, q = at(a, zr, 0.0), at(b, zr, 0.0)
            po, qo = at(a, zr, width), at(b, zr, width)
            if not ok((po + qo) / 2):
                continue
            mb.poly([p, q, qo, po], "wood_mid" if k % 2 else "wood_cherry")
            mb.poly([p - [0, 0, 0.14], po - [0, 0, 0.14], qo - [0, 0, 0.14], q - [0, 0, 0.14]], "wood_dark")
            mb.beam(po - [0, 0, 0.08], qo - [0, 0, 0.08], 0.2, 0.22, "gold_soft")
            mb.beam(po, po + [0, 0, 1.1], 0.12, 0.12, "lacquer")
            mb.sphere(po + [0, 0, 1.2], 0.13, 6, 4, "gold")
            for h in (1.08, 0.62):
                mb.beam(po + [0, 0, h], qo + [0, 0, h], 0.1, 0.1, "lacquer")
            if k % 3 == 0:
                mb.beam(po - [0, 0, 0.15], at(a, zr - 2.4, -0.1), 0.2, 0.2, "wood_dark")
                if k % 2 == 0:
                    c = po + _dir(a) * 0.1 - [0, 0, 0.75]
                    A.chochin(mb, c, 0.34, 0.74, "lantern_red" if k % 4 else "lantern_white", True)

    # ---- windows with little roofs, and doors off the walkways, facing the climbing lens
    def window(a, z, r):
        d, s = _dir(a), _tan(a)
        c = at(a, z, 0.42)
        if not ok(c, 3.0):
            return
        ring = np.linspace(0, TAU, 37)
        circle = c + np.outer(np.cos(ring) * r, s) + np.outer(np.sin(ring) * r, [0, 0, 1])
        back = circle - d * 1.1
        mb.grid(np.stack([back, circle], axis=1), "wood_dark", smooth=True)
        mb.poly(circle[:-1] - d * 0.06, "tree_window")
        mb.tube(circle + d * 0.05, r * 0.13, 10, "gold", cap=False, up=tuple(d))
        mb.tube(circle - d * 0.1, r * 0.24, 8, "lacquer", cap=False, up=tuple(d))
        for k in (-0.38, 0.0, 0.38):
            half = math.sqrt(max(0.0, 1 - k * k)) * r
            mb.beam(c + s * k * r - [0, 0, half] + d * 0.02, c + s * k * r + [0, 0, half] + d * 0.02, 0.06, 0.06, "wood_dark")
            mb.beam(c - s * half + [0, 0, k * r] + d * 0.02, c + s * half + [0, 0, k * r] + d * 0.02, 0.06, 0.06, "wood_dark")
        hood = MB()
        R.hip(hood, r + 0.55, 0.75, 0.55, loc=(0, 0, 0), sp=0.26, detail=1, tile="tile_teal" if rng.random() < 0.6 else "tile_indigo",
              overhang=0.45, lift=0.3, fascia="gold")
        mb.merge(hood, loc=tuple(c + [0, 0, r + 0.28] + d * 0.05), rot=a + math.pi / 2)
        mb.box(tuple(c - [0, 0, r + 0.16] + d * 0.1), (r * 2.3, 0.5, 0.14), "wood_mid", rot=a + math.pi / 2)
        for k in range(7):
            p = c + s * (k - 3) * r * 0.3 - [0, 0, r + 0.02] + d * 0.22
            mb.sphere(p, 0.15, 7, 5, ("petal_deep", "petal", "leaf_willow")[k % 3])

    def door(a, z):
        d, s = _dir(a), _tan(a)
        c = at(a, z, 0.45)
        if not ok(c + [0, 0, 1.2], 3.0):
            return
        arch = np.linspace(math.pi, 0, 17)
        outline = np.concatenate([[c - s * 0.8], c + np.outer(np.cos(arch) * 0.8, s) + np.outer(1.55 + np.sin(arch) * 0.8, [0, 0, 1]),
                                  [c + s * 0.8]])
        mb.poly(outline, "tree_window")
        mb.grid(np.stack([outline - d * 1.2, outline + d * 0.12], axis=1), "wood_dark", smooth=False)
        mb.tube(outline + d * 0.14, 0.13, 8, "lacquer", cap=False, up=tuple(d))
        for k in (-0.27, 0.27):
            mb.beam(c + s * k + d * 0.02, c + s * k + [0, 0, 2.2] + d * 0.02, 0.07, 0.07, "wood_dark")
        for k in (-1, 1):
            A.chochin(mb, c + s * k * 1.25 + [0, 0, 1.7] + d * 0.3, 0.28, 0.62, "lantern_red", True)

    for k, (deg, z, r) in enumerate((
            (-62, 8.5, 0.95), (-28, 11.0, 0.7), (-96, 12.5, 0.8), (8, 13.5, 0.85), (-48, 23.5, 0.85), (-12, 26.5, 1.0),
            (-80, 28.0, 0.7), (26, 22.5, 0.75), (-30, 30.5, 0.65), (-66, 40.0, 0.9), (-4, 41.5, 0.75), (-100, 43.5, 0.7),
            (-38, 46.0, 0.8), (-120, 24.0, 0.8), (38, 38.0, 0.8))):
        window(math.radians(deg), z, r)
    for deg, z in ((-52, 17.6), (-4, 17.6), (-100, 17.6), (-44, 34.1), (10, 34.1), (-92, 34.1)):
        door(math.radians(deg), z)

    # ---- rope bridges from each house back to the trunk
    for hp in houses:
        rel = hp - base
        a = math.atan2(rel[1], rel[0])
        z = float(rel[2])
        if not 6.0 < z < 52.0:
            continue
        p0 = at(a, z - 0.2, 0.2)
        p1 = hp - _dir(a) * 4.6 * 1.2 / 1.7 + np.array([0, 0, -0.2])
        span = np.linalg.norm(p1 - p0)
        if span < 1.5 or span > 30:
            continue
        m = max(4, int(span / 0.5))
        u = np.linspace(0, 1, m + 1)
        line = p0 + (p1 - p0) * u[:, None] - np.outer(np.sin(math.pi * u) * min(1.4, span * 0.09), [0, 0, 1])
        if not ok(line, 2.6):
            continue
        s = _tan(a)
        for i in range(m):
            c = (line[i] + line[i + 1]) / 2
            mb.beam(c - s * 0.75, c + s * 0.75, 0.42, 0.09, "wood_mid")
        for sd in (-1, 1):
            rail = line + s * sd * 0.78 + [0, 0, 1.0]
            mb.tube(rail, 0.07, 6, "rope_tan", cap=False)
            mb.tube(line + s * sd * 0.78, 0.09, 6, "rope_tan", cap=False)
            for i in range(0, m + 1, 2):
                mb.tube([line[i] + s * sd * 0.78, rail[i]], 0.035, 4, "rope_tan", cap=False)

    # ---- moss in the hollows and on every ledge, vines down the bark
    pts, out = samples
    patch = N.fbm(pts * 0.34, 3, 77) + 0.35 * out[:, 2]
    keep = np.nonzero((patch > 0.17) & (clear(pts) > 2.4))[0]
    if len(keep):
        pick = rng.choice(keep, size=min(7000, len(keep)), replace=False)
        for j, i in enumerate(pick):
            q = pts[i] + out[i] * 0.06
            k = 7
            cts = q + rng.normal(size=(k, 3)) * 0.22
            N.add_flowers(mb, cts, out[i] * 2 + rng.normal(size=(k, 3)), rng.uniform(0.10, 0.22, k),
                          "leaf_moss_lit" if j % 3 == 0 else "leaf_moss", rng, heart=False, shape=N.LEAF, petals=3)
    for i in range(46):
        a = math.radians(rng.uniform(-150, 70))
        z_hi = rng.uniform(14, 50)
        ln = rng.uniform(6, 20)
        u = np.linspace(0, 1, 30)
        zz = z_hi - ln * u
        zz = np.maximum(zz, 1.5)
        aa = a + 0.20 * np.sin(u * 5 + i) + u * rng.uniform(-0.35, 0.35)
        line = np.array([at(a_, z_, 0.42 + 0.25 * math.sin(k * 0.7 + i)) for k, (a_, z_) in enumerate(zip(aa, zz))])
        if not ok(line, 2.4):
            continue
        mb.tube(line, np.linspace(0.09, 0.025, len(line)), 5, "leaf_willow", cap=False)
        cts = np.repeat(line[1:], 6, axis=0) + rng.normal(size=((len(line) - 1) * 6, 3)) * 0.26
        N.add_flowers(mb, cts, np.tile(_dir(a), (len(cts), 1)) + rng.normal(size=cts.shape), rng.uniform(0.13, 0.26, len(cts)),
                      "leaf_willow", rng, heart=False, shape=N.LEAF, petals=3)
        if i % 4 == 0:
            drop = line[8] + _dir(a) * 0.5
            c2 = drop + rng.normal(size=(110, 3)) * [0.22, 0.22, 0.14] - np.outer(rng.random(110) ** 1.4 * 3.2, [0, 0, 1])
            N.add_flowers(mb, c2, rng.normal(size=c2.shape), rng.uniform(0.12, 0.2, 110), "wisteria", rng, heart=False)

    # ---- where the little sprays of blossom should break out of the bark
    spray = []
    while len(spray) < 120:
        a = math.radians(rng.uniform(-140, 55))
        z = rng.uniform(7, 50)
        p = at(a, z, rng.uniform(0.6, 1.9))
        if ok(p, 3.4):
            for _ in range(3):
                spray.append(p + rng.normal(size=3) * 0.7)
                mb.tube([at(a, z - 0.5, -0.4), (at(a, z, 0.2) + spray[-1]) / 2, spray[-1]], [0.13, 0.07, 0.02], 5, "bark_small",
                        cap=False)
    return np.array(spray)
