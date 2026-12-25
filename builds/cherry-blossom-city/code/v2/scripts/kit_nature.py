"""Trees, blossom, leaves, rocks. Flowers are real five-petal shapes."""
from __future__ import annotations

import math

import numpy as np

from lib import MB, TAU

# outline of one sakura petal in the flower plane (x across, y out from the centre), with the notched tip
PETAL = np.array([(0.0, 0.02), (-0.3, 0.38), (-0.43, 0.74), (-0.21, 1.0), (0.0, 0.85), (0.21, 1.0), (0.43, 0.74), (0.3, 0.38)])
PETAL_ROUND = np.array([(0.0, 0.02), (-0.13, 0.11), (-0.27, 0.30), (-0.39, 0.52), (-0.44, 0.73), (-0.38, 0.90), (-0.25, 0.99),
                        (-0.11, 0.96), (0.0, 0.86), (0.11, 0.96), (0.25, 0.99), (0.38, 0.90), (0.44, 0.73), (0.39, 0.52),
                        (0.27, 0.30), (0.13, 0.11)])
PETAL_FAR = np.array([(0.0, 0.0), (-0.45, 0.62), (0.0, 1.0), (0.45, 0.62)])
MAPLE = np.array([(0, -0.15), (-0.55, -0.05), (-0.4, 0.2), (-1.0, 0.42), (-0.45, 0.5), (-0.55, 0.95), (-0.15, 0.66),
                  (0.0, 1.15), (0.15, 0.66), (0.55, 0.95), (0.45, 0.5), (1.0, 0.42), (0.4, 0.2), (0.55, -0.05)])
LEAF = np.array([(0.0, 0.0), (-0.28, 0.35), (-0.22, 0.75), (0.0, 1.1), (0.22, 0.75), (0.28, 0.35)])


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def frames_from_normals(n, rng):
    """(m,3) normals -> two in-plane axes with random spin."""
    r = rng.normal(size=n.shape)
    a = unit(np.cross(n, r))
    b = np.cross(n, a)
    return a, b


def add_flowers(mb, centers, normals, radius, mat, rng, cup=0.28, shape=PETAL, heart=True, petals=5):
    """Place many flowers at once: `petals` copies of the petal outline around each centre."""
    centers = np.asarray(centers, float)
    n = unit(normals)
    m = len(centers)
    if not m:
        return
    a, b = frames_from_normals(n, rng)
    radius = np.broadcast_to(np.asarray(radius, float), (m,))
    k = len(shape)
    V = np.zeros((m, petals, k, 3))
    for p in range(petals):
        th = TAU * p / petals
        u = a * math.cos(th) + b * math.sin(th)          # out along the petal
        w = -a * math.sin(th) + b * math.cos(th)         # across
        for j, (x, y) in enumerate(shape):
            lift = cup * (y * y) + 0.06 * abs(x)
            V[:, p, j] = centers + radius[:, None] * (w * x * 0.95 + u * y + n * lift)
    V = V.reshape(-1, 3)
    F = np.arange(len(V)).reshape(-1, k)
    mb.add(V, F, mat)
    if heart:
        ang = TAU * np.arange(6) / 6
        H = centers[:, None, :] + radius[:, None, None] * 0.2 * (
            np.cos(ang)[None, :, None] * a[:, None, :] + np.sin(ang)[None, :, None] * b[:, None, :]) + radius[:, None, None] * 0.12 * n[:, None, :]
        H = H.reshape(-1, 3)
        mb.add(H, np.arange(len(H)).reshape(-1, 6), "flower_heart")


def sphere_points(rng, m, radius, fill=0.55):
    d = unit(rng.normal(size=(m, 3)))
    r = radius * (fill + (1 - fill) * rng.random(m) ** 0.5)
    return d * r[:, None], d


def cluster(rng, radius=1.0, count=40, flower=0.16, mat="petal", state="open", leaves=0, far=False):
    """A puff of blossom around the origin. state: open | half | bud."""
    mb = MB()
    p, d = sphere_points(rng, count, radius)
    nrm = unit(d + rng.normal(size=(count, 3)) * 0.45)
    fr = flower * (0.8 + 0.4 * rng.random(count))
    if state == "open":
        add_flowers(mb, p, nrm, fr, mat, rng, cup=0.3, shape=PETAL_FAR if far else PETAL, heart=not far)
        extra = max(2, count // 8)
        p2, d2 = sphere_points(rng, extra, radius * 0.9)
        add_flowers(mb, p2, d2, flower * 0.7, "petal_deep", rng, cup=0.55, shape=PETAL_FAR if far else PETAL, heart=False)
    elif state == "half":
        add_flowers(mb, p * 0.85, nrm, fr * 0.66, "petal", rng, cup=1.15, shape=PETAL_FAR if far else PETAL, heart=False)
    else:
        add_flowers(mb, p * 0.66, nrm, fr * 0.34, "petal_deep", rng, cup=1.9, shape=PETAL_FAR, heart=False, petals=4)
    if leaves:
        pl, dl = sphere_points(rng, leaves, radius * 0.95)
        add_flowers(mb, pl, unit(dl + [0, 0, 0.5]), flower * 1.1, "leaf_young", rng, cup=0.2, shape=LEAF, heart=False, petals=2)
    return mb


def leaf_puff(rng, radius=1.0, count=120, size=0.22, mat="leaf_green", shape=LEAF, petals=3):
    mb = MB()
    p, d = sphere_points(rng, count, radius, 0.35)
    add_flowers(mb, p, unit(d * 0.6 + [0, 0, 1] + rng.normal(size=(count, 3)) * 0.4), size * (0.8 + 0.4 * rng.random(count)),
                mat, rng, cup=0.15, shape=shape, heart=False, petals=petals)
    return mb


def limb(mb, rng, start, direction, length, r0, r1, mat, sides=8, segs=7, wobble=0.28, trop=0.12):
    pts = [np.asarray(start, float)]
    d = unit(direction)
    for _ in range(segs):
        d = unit(d + rng.normal(size=3) * wobble + np.array([0, 0, trop]))
        pts.append(pts[-1] + d * length / segs)
    pts = np.array(pts)
    mb.tube(pts, np.linspace(r0, r1, len(pts)), sides, mat, cap=False)
    return pts, d


def rotate_about(v, axis, ang):
    axis = unit(axis)
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)


def skeleton(mb, rng, start, direction, length, radius, depth, anchors, mat="bark_small", sides=8, trop=0.14,
             spread=(0.55, 1.05), wobble=0.22):
    pts, d = limb(mb, rng, start, direction, length, radius, radius * 0.62, mat, sides=max(4, sides), wobble=wobble, trop=trop)
    if depth <= 0:
        for k in (3, 5, len(pts) - 1):
            anchors.append(pts[k] + rng.normal(size=3) * length * 0.08)
        return
    nch = 3 if depth >= 2 else 2
    for c in range(nch):
        k = len(pts) - 1 if c == 0 else int(rng.integers(3, len(pts)))
        base = pts[k]
        dirv = unit(pts[k] - pts[k - 1])
        axis = unit(np.cross(dirv, rng.normal(size=3)))
        nd = rotate_about(dirv, axis, rng.uniform(*spread) * (0.55 if c == 0 else 1.0))
        skeleton(mb, rng, base, nd, length * rng.uniform(0.66, 0.82), radius * (0.62 if c == 0 else 0.5), depth - 1,
                 anchors, mat, sides - 2, trop, spread, wobble)
    anchors.append(pts[-2])


def sakura(rng, h=8.0, far=False, mat="petal"):
    """Broad, open crown: flat-spreading limbs with separate tufts of blossom."""
    mb = MB()
    anchors = []
    trunk, d = limb(mb, rng, (0, 0, -0.2), (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1), h * 0.28, h * 0.055,
                    h * 0.04, "bark_small", sides=10, wobble=0.14, trop=0.3)
    top = trunk[-1]
    nl = 6
    for i in range(nl):
        a = TAU * i / nl + rng.uniform(-0.3, 0.3)
        el = rng.uniform(0.12, 0.65) if i else 1.2
        skeleton(mb, rng, top, (math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)),
                 h * 0.38, h * 0.028, 1 if far else 2, anchors, sides=7, trop=0.05)
    anchors = np.array(anchors)
    anchors[:, :2] *= 1.08
    if far:
        clusters = [cluster(rng, h * 0.11, 22, h * 0.04, mat, far=True) for _ in range(3)]
        pick = anchors[rng.permutation(len(anchors))[:60]]
    else:
        clusters = [cluster(rng, h * 0.078, 34, h * 0.02, mat) for _ in range(4)]
        pick = anchors[rng.permutation(len(anchors))[:170]]
    for i, a in enumerate(pick):
        jit = rng.normal(size=3) * h * 0.028
        mb.merge(clusters[i % len(clusters)], loc=a + jit, rot=rng.uniform(0, TAU),
                 scale=(rng.uniform(0.9, 1.35),) * 2 + (rng.uniform(0.55, 0.85),))
    return mb


def shidare(rng, h=9.0, far=False, mat="petal_deep"):
    """Weeping cherry: arching limbs that drop long strings of blossom."""
    mb = MB()
    anchors = []
    trunk, d = limb(mb, rng, (0, 0, -0.2), (rng.uniform(-0.2, 0.2), 0.0, 1), h * 0.45, h * 0.05, h * 0.035, "bark_small",
                    sides=10, wobble=0.13, trop=0.3)
    for i in range(7):
        a = TAU * i / 7 + rng.uniform(-0.3, 0.3)
        skeleton(mb, rng, trunk[-1], (math.cos(a), math.sin(a), 0.85), h * 0.3, h * 0.022, 1, anchors, sides=6, trop=-0.07)
    anchors = np.array(anchors)
    strands = 70 if far else 190
    for s in range(strands):
        a = anchors[s % len(anchors)] + rng.normal(size=3) * h * 0.07
        L = min(rng.uniform(0.22, 0.6) * h, max(0.4, a[2] - 0.7))
        sway = rng.normal(size=2) * 0.45
        t = np.linspace(0, 1, 7)
        path = a[None] + np.stack([sway[0] * t ** 1.4, sway[1] * t ** 1.4, -L * t], axis=1)
        mb.tube(path, 0.014, 3, "bark_small", cap=False)
        m = 9 if far else 30
        tt = rng.random(m)
        c = np.stack([np.interp(tt, t, path[:, j]) for j in range(3)], axis=1) + rng.normal(size=(m, 3)) * h * 0.012
        add_flowers(mb, c, rng.normal(size=(m, 3)), h * (0.036 if far else 0.019), mat if s % 3 else "petal", rng,
                    cup=0.3, shape=PETAL_FAR if far else PETAL, heart=False)
    return mb


def maple(rng, h=7.0, mat="leaf_maple", far=False):
    mb = MB()
    anchors = []
    trunk, d = limb(mb, rng, (0, 0, -0.2), (0.1, 0.05, 1), h * 0.3, h * 0.045, h * 0.035, "bark_small", sides=9, wobble=0.15, trop=0.3)
    for i in range(4):
        a = TAU * i / 4 + rng.uniform(-0.4, 0.4)
        el = rng.uniform(0.3, 1.0)
        skeleton(mb, rng, trunk[-1], (math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)),
                 h * 0.3, h * 0.024, 1 if far else 2, anchors, sides=6, trop=0.06)
    anchors = np.array(anchors)
    if far:
        puffs = [leaf_puff(rng, h * 0.13, 45, h * 0.045, mat, PETAL_FAR, 2) for _ in range(3)]
        pick = anchors[rng.permutation(len(anchors))[:32]]
    else:
        puffs = [leaf_puff(rng, h * 0.11, 80, h * 0.022, mat, MAPLE, 1) for _ in range(3)]
        pick = anchors[rng.permutation(len(anchors))[:80]]
    for i, a in enumerate(pick):
        mb.merge(puffs[i % len(puffs)], loc=a, rot=rng.uniform(0, TAU), scale=(1.0, 1.0, 0.7))
    return mb


def needle_tuft(rng, n=26, length=0.34):
    mb = MB()
    d = unit(rng.normal(size=(n, 3)) * [1, 1, 0.45] + [0, 0, 0.75])
    a, b = frames_from_normals(d, rng)
    V = np.zeros((n, 3, 3))
    V[:, 0] = a * 0.014
    V[:, 1] = -a * 0.014
    V[:, 2] = d * length * (0.7 + 0.5 * rng.random(n))[:, None]
    mb.add(V.reshape(-1, 3), np.arange(n * 3).reshape(n, 3), "leaf_pine")
    return mb


def pine(rng, h=9.0, far=False):
    """Cloud-pruned black pine: a bent trunk carrying flat pads of needles."""
    mb = MB()
    pts = [np.array([0, 0, -0.2])]
    bend = rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5)
    for i in range(1, 11):
        t = i / 10
        pts.append(np.array([bend[0] * h * 0.3 * math.sin(t * 3.2), bend[1] * h * 0.25 * math.sin(t * 2.2 + 1), h * 0.92 * t]))
    pts = np.array(pts)
    mb.tube(pts, np.linspace(h * 0.05, h * 0.016, len(pts)), 9, "bark_small")
    tufts = [needle_tuft(rng, 14 if far else 30, h * (0.055 if far else 0.04)) for _ in range(3)]
    pads = 6
    for i in range(pads):
        k = 3 + int(i * 7 / pads)
        base = pts[min(k, 10)]
        a = i * 2.4 + rng.uniform(-0.3, 0.3)
        reach = h * 0.34 * (1 - i / (pads + 2))
        c = base + [math.cos(a) * reach, math.sin(a) * reach, h * 0.04]
        if i == pads - 1:
            c = pts[-1] + [0, 0, 0.3]
        mb.tube([base, (base + c) / 2 + [0, 0, h * 0.04], c], [h * 0.016, h * 0.011, h * 0.006], 6, "bark_small")
        rx = h * 0.2 * (1.05 - 0.5 * i / pads)
        nt = int((45 if far else 210) * (rx / (h * 0.2)) ** 2)
        d = rng.normal(size=(nt, 2))
        d = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9) * (rng.random(nt) ** 0.5)[:, None] * rx
        z = (1 - (np.linalg.norm(d, axis=1) / rx) ** 2) * rx * 0.3 + rng.uniform(-0.1, 0.1, nt)
        for j in range(nt):
            mb.merge(tufts[j % 3], loc=c + [d[j, 0], d[j, 1], z[j]], rot=rng.uniform(0, TAU), scale=rng.uniform(0.85, 1.3))
    return mb


def willow(rng, h=10.0, far=False):
    mb = MB()
    anchors = []
    trunk, d = limb(mb, rng, (0, 0, -0.2), (0.15, 0, 1), h * 0.45, h * 0.05, h * 0.036, "bark_small", sides=10, wobble=0.15, trop=0.3)
    for i in range(6):
        a = TAU * i / 6
        skeleton(mb, rng, trunk[-1], (math.cos(a), math.sin(a), 1.1), h * 0.28, h * 0.022, 1, anchors, sides=6, trop=-0.02)
    strands = 90 if far else 260
    anchors = np.array(anchors)
    for s in range(strands):
        a = anchors[s % len(anchors)] + rng.normal(size=3) * h * 0.07
        L = rng.uniform(0.25, 0.55) * h
        L = min(L, max(0.5, a[2] - 0.8))
        sway = rng.normal(size=2) * 0.4
        t = np.linspace(0, 1, 9)
        path = a[None] + np.stack([sway[0] * t ** 1.5, sway[1] * t ** 1.5, -L * t], axis=1)
        mb.tube(path, 0.012, 3, "leaf_willow", cap=False)
        m = 10 if far else 26
        tt = rng.random(m)
        c = np.stack([np.interp(tt, t, path[:, j]) for j in range(3)], axis=1)
        add_flowers(mb, c, rng.normal(size=(m, 3)) * [1, 1, 0.2], h * (0.035 if far else 0.02), "leaf_willow", rng,
                    cup=0.1, shape=LEAF, heart=False, petals=2)
    return mb


def shrub(rng, r=1.0, mat="leaf_green", far=False):
    mb = MB()
    n = 120 if far else 480
    d = unit(rng.normal(size=(n, 3)))
    d[:, 2] = np.abs(d[:, 2])
    p = d * [r, r, r * 0.75] * (0.75 + 0.25 * rng.random((n, 1)))
    add_flowers(mb, p, unit(d + rng.normal(size=(n, 3)) * 0.5), r * (0.2 if far else 0.12), mat, rng, cup=0.2,
                shape=PETAL_FAR if far else LEAF, heart=False, petals=3)
    return mb


def bamboo(rng, h=9.0):
    mb = MB()
    puff = leaf_puff(rng, 0.7, 40, 0.34, "leaf_willow", LEAF, 2)
    for i in range(14):
        x, y = rng.uniform(-1.4, 1.4, 2)
        hh = h * rng.uniform(0.7, 1.1)
        lean = rng.normal(size=2) * 0.5
        t = np.linspace(0, 1, 9)
        path = np.stack([x + lean[0] * t ** 2, y + lean[1] * t ** 2, hh * t], axis=1)
        mb.tube(path, np.linspace(0.07, 0.035, 9), 7, "leaf_green", cap=False)
        for k in range(1, 9):
            mb.tube([path[k] - [0, 0, 0.025], path[k] + [0, 0, 0.025]], 0.082, 7, "leaf_young", cap=False)
        for k in (5, 6, 7, 8):
            mb.merge(puff, loc=path[k] + rng.normal(size=3) * 0.35, rot=rng.uniform(0, TAU), scale=rng.uniform(0.6, 1.0))
    return mb


# ---------------------------------------------------------------- rocks
def _icosphere(sub):
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    F = list(F)
    for _ in range(sub):
        cache = {}

        def mid(i, j):
            key = (min(i, j), max(i, j))
            if key not in cache:
                v = V[i] + V[j]
                cache[key] = len(V)
                V.append(v / np.linalg.norm(v))
            return cache[key]

        nf = []
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = nf
    return np.array(V), np.array(F)


def vnoise(p, seed=0):
    """Value noise on an (n,3) array, range about -1..1."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)

    def h(dx, dy, dz):
        v = ((i[:, 0] + dx) * 73856093) ^ ((i[:, 1] + dy) * 19349663) ^ ((i[:, 2] + dz) * 83492791) ^ (seed * 2654435761)
        v = (v ^ (v >> 13)) * 1274126177
        v = v ^ (v >> 16)
        return (v & 0xFFFF) / 32767.5 - 1.0

    x0 = h(0, 0, 0) * (1 - f[:, 0]) + h(1, 0, 0) * f[:, 0]
    x1 = h(0, 1, 0) * (1 - f[:, 0]) + h(1, 1, 0) * f[:, 0]
    x2 = h(0, 0, 1) * (1 - f[:, 0]) + h(1, 0, 1) * f[:, 0]
    x3 = h(0, 1, 1) * (1 - f[:, 0]) + h(1, 1, 1) * f[:, 0]
    return (x0 * (1 - f[:, 1]) + x1 * f[:, 1]) * (1 - f[:, 2]) + (x2 * (1 - f[:, 1]) + x3 * f[:, 1]) * f[:, 2]


def fbm(p, octaves=4, seed=0, ridged=False):
    out = np.zeros(len(p))
    amp, fr = 0.5, 1.0
    for o in range(octaves):
        n = vnoise(p * fr, seed + o)
        out += amp * ((1 - np.abs(n)) * 2 - 1 if ridged else n)
        amp *= 0.5
        fr *= 2.03
    return out


def rock(rng, r=1.0, mat="moss", sub=3, squash=0.65, rough=0.45):
    V, F = _icosphere(sub)
    n = fbm(V * 1.6 + rng.uniform(0, 50), 4, int(rng.integers(1000)), ridged=True)
    V = V * (1 + rough * n)[:, None] * [r, r, r * squash]
    mb = MB()
    mb.add(V, F, mat)
    return mb
