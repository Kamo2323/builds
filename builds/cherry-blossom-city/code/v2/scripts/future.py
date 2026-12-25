"""A layer of the future over the old city: glass spires with teal light, gold-ribbed glass domes, gardens that break
up the house grid, sky trams on raised lines and a few aircraft. Everything that moves comes round in DUR seconds."""
from __future__ import annotations

import math

import bpy
import numpy as np

import config as C
import kit_nature as N
import lib
import mats
from lib import MB

TAU = math.tau

# wanted places; each is nudged to the nearest ground that is dry, free and clear of the flight
SPIRES = [  # x, y, height, radius
    (-360, 150, 170, 13), (-430, 300, 235, 16), (-320, 470, 165, 12), (-520, 560, 260, 17), (-390, 720, 190, 13),
    (320, 150, 165, 12), (400, 320, 235, 16), (300, 520, 150, 11), (500, 520, 265, 17), (430, 760, 200, 13),
    (265, -250, 112, 9), (-310, -280, 120, 9), (-470, -40, 185, 13), (470, -60, 180, 12), (310, 15, 125, 10),
    (-640, 260, 150, 12), (660, 260, 160, 12), (-230, 860, 140, 11), (240, 900, 150, 11),
]
DOMES = [(-340, 240, 32), (255, 370, 28), (-330, -170, 28), (305, -80, 30), (-420, 420, 34), (385, -330, 30), (215, 640, 30),
         (-250, 620, 26), (430, 120, 26)]
LINES = [  # control points (x, y) and deck height: along both flanks and behind the tree, never across the middle
    ([(980, -560), (520, -320), (275, -40), (245, 240), (285, 520), (500, 730), (900, 880)], 44.0),
    ([(-980, -560), (-560, -340), (-335, -60), (-300, 240), (-350, 520), (-600, 730), (-960, 900)], 48.0),
    ([(-960, 640), (-430, 500), (-160, 585), (140, 570), (430, 470), (960, 430)], 30.0),
]
AIRSHIPS = [((-430.0, 420.0, 318.0), 42.0, 0.10), ((520.0, 560.0, 292.0), 40.0, 0.55)]     # centre, orbit, phase
YACHTS = [((160.0, 190.0, 205.0), 115.0, 0.62), ((-235.0, -5.0, 186.0), 90.0, 0.20), ((-100.0, 520.0, 305.0), 130.0, 0.80),
          ((245.0, 620.0, 282.0), 150.0, 0.05), ((-150.0, 250.0, 335.0), 240.0, 0.40)]

STATE: dict = {}
_SITES: list | None = None


# ---------------------------------------------------------------- where things stand
def _flight():
    d = np.load(C.CACHE / "camera.npz")
    return d["pos"][::8]


def _free(x, y, r, path, top, taken):
    import city
    import world as W
    for a in range(12):
        th = TAU * a / 12
        if W.is_water(x + r * math.cos(th), y + r * math.sin(th)) or W.is_water(x + r * 0.5 * math.cos(th), y + r * 0.5 * math.sin(th)):
            return False
    for x0, x1, y0, y1 in city.RESERVED + city.landing_sites():
        if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
            return False
    for px, py, *_ in city.PAGODAS:
        if math.hypot(x - px, y - py) < 14 + r:
            return False
    for px, py, _, w, _ in city.SKY_PAGODAS:
        if math.hypot(x - px, y - py) < w * 1.1 + r:
            return False
    for px, py, w, d, _, _ in city.TERRACES:
        if abs(x - px) < w / 2 + r and abs(y - py) < d / 2 + r:
            return False
    for px, py, w, d, _ in city.HALLS:
        if math.hypot(x - px, y - py) < max(w, d) / 2 + r:
            return False
    for pts in _routes():                                       # nothing stands through a tram line
        if np.hypot(pts[:, 0] - x, pts[:, 1] - y).min() < r * 0.6 + 4:
            return False
    near = path[path[:, 2] < top * 1.15 + 6]
    if len(near) and np.hypot(near[:, 0] - x, near[:, 1] - y).min() < r + 16:
        return False
    return all(math.hypot(x - ox, y - oy) > r + other + 4 for ox, oy, other, *_ in taken)


def _routes():
    if "routes" not in STATE:
        STATE["routes"] = [_spline(xy) for xy, _ in LINES]
    return STATE["routes"]


def sites():
    """(x, y, clear radius, kind, size data) for every spire, dome and garden."""
    global _SITES
    if _SITES is not None:
        return _SITES
    path = _flight()
    out: list = []

    def place(x, y, r, top, kind, data):
        for ring in range(0, 14):
            for a in range(max(1, ring * 6)):
                th = TAU * a / max(1, ring * 6) + ring
                px, py = x + ring * 9 * math.cos(th), y + ring * 9 * math.sin(th)
                if _free(px, py, r, path, top, out):
                    out.append((px, py, r, kind, data))
                    return

    for i, (x, y, h, rad) in enumerate(SPIRES):
        place(x, y, rad * 2.3, h, "spire", (h, rad, i))
    for x, y, rad in DOMES:
        place(x, y, rad * 1.45, rad, "dome", rad)
    rng = np.random.default_rng(77)
    tries = 0
    while sum(1 for s in out if s[3] == "park") < 34 and tries < 900:
        tries += 1
        x, y = float(rng.uniform(-640, 640)), float(rng.uniform(-720, 700))
        r = float(rng.uniform(16, 34))
        if abs(x) < 70 + r:
            continue
        if _free(x, y, r, path, 30.0, out):
            out.append((x, y, r, "park", r))
    _SITES = out
    return out


def make_room(P, kit_trees):
    """Take the houses off every site and plant a garden round it. Uses its own dice, so the city stays as it was."""
    import world as W
    S = sites()
    cx = np.array([s[0] for s in S])
    cy = np.array([s[1] for s in S])
    cr = np.array([s[2] for s in S])
    xy = np.array([p[:2] for p in P.pos])
    hit = (np.hypot(xy[:, 0][:, None] - cx, xy[:, 1][:, None] - cy) < cr + 4.0).any(axis=1)
    P.pos, P.idx, P.rz, P.scl = ([v for v, h in zip(a, hit) if not h] for a in (P.pos, P.idx, P.rz, P.scl))
    rng = np.random.default_rng(78)
    far = {"sak": kit_trees["sakf"], "pine": kit_trees["pinef"], "maple": kit_trees["maplef"]}
    for x, y, r, kind, _ in S:
        rings = ((0.94, 1.0),) if kind != "park" else ((0.92, 1.0), (0.62, 0.8))
        for frac, size in rings:
            n = int(TAU * r * frac / 8.0)
            for i in range(n):
                th = TAU * i / max(n, 1) + rng.uniform(-0.08, 0.08)
                px, py = x + r * frac * math.cos(th), y + r * frac * math.sin(th)
                if W.is_water(px, py):
                    continue
                sort = "sak" if frac > 0.8 else str(rng.choice(["sak", "sak", "maple", "pine"]))
                P.add(int(rng.choice(far[sort])), px, py, C.BANK_Z, rng.uniform(0, TAU), size * rng.uniform(0.7, 1.05))
    return int(hit.sum())


# ---------------------------------------------------------------- materials
def materials():
    mats.solid("spire_glass", (0.035, 0.27, 0.36), rough=0.09, metal=0.55, coat=0.8, island=0.0, noise=0.10, noise_scale=0.09)
    mats.solid("pearl", (0.82, 0.85, 0.90), rough=0.2, metal=0.3, coat=0.5)
    mats.emitter("teal_light", (0.03, 0.80, 0.68), 1.25, 1.25)
    mats.emitter("tram_glow", (1.0, 0.70, 0.26), 2.6, 2.6)
    mats.emitter("amber_light", (1.0, 0.50, 0.08), 1.5, 1.5)
    mats.emitter("rose_light", (1.0, 0.16, 0.36), 1.5, 1.5)
    mats.emitter("ice_light", (0.42, 0.72, 1.0), 1.6, 1.6)
    for name, base in (("glass_azure", (0.030, 0.13, 0.46)), ("glass_aqua", (0.16, 0.46, 0.42)),
                       ("glass_rose", (0.50, 0.22, 0.24)), ("glass_pale", (0.52, 0.66, 0.76))):
        mats.solid(name, base, rough=0.08, metal=0.6, coat=0.8, island=0.0, noise=0.08, noise_scale=0.09)
    for name, base, rough in (("dome_glass", (0.55, 0.92, 0.95), 0.03),):
        m, nt, out = mats._new(name)
        fres = nt.nodes.new("ShaderNodeFresnel")
        fres.inputs["IOR"].default_value = 1.45
        fac = mats._math(nt, "ADD", fres.outputs[0], 0.14, clamp=True)
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (0.80, 0.96, 0.98, 1)
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        gl.inputs["Color"].default_value = (*base, 1)
        gl.inputs["Roughness"].default_value = rough
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mix.inputs["Fac"])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(gl.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])


# ---------------------------------------------------------------- still things
def _ring(mb, z, radius_at, rot, r, mat, lobes=0.16, seg=48, sides=5):
    th = np.linspace(0, TAU, seg + 1)
    rr = radius_at * (1 + lobes * np.cos(3 * th))
    mb.tube(np.stack([rr * np.cos(th + rot), rr * np.sin(th + rot), np.full(seg + 1, z)], axis=1), r, sides, mat, cap=False)


def _plinth(mb, R, light):
    mb.lathe([(R * 2.0, -1.0), (R * 2.0, 2.2), (R * 1.7, 3.0), (R * 1.25, 3.4), (R * 1.1, 7.0), (R * 0.98, 7.4)], 48, "pearl")
    mb.torus((0, 0, 2.5), R * 1.9, 0.35, 72, 6, light)


def _shrubs(mb, rng, bush, r, z):
    for k in range(int(r * TAU / 3.2)):
        a = k * 3.2 / r + rng.uniform(-0.1, 0.1)
        mb.merge(bush, loc=(math.cos(a) * r, math.sin(a) * r, z), scale=float(rng.uniform(0.7, 1.15)))


def needle(mb, rng, H, R, bush, glass, light):
    """A slim shaft carrying stacked sky gardens on wide thin discs, with a long mast and a halo."""
    r0 = R * 0.46
    mb.lathe([(r0 * 1.25, 0.0), (r0, H * 0.3), (r0 * 0.72, H * 0.8), (r0 * 0.5, H)], 24, glass)
    for z in np.arange(8.0, H - 6.0, 4.6):
        r = float(np.interp(z, [0, H * 0.3, H * 0.8, H], [r0 * 1.25, r0, r0 * 0.72, r0 * 0.5]))
        mb.torus((0, 0, z), r * 1.02, 0.18, 32, 4, "pearl")
    n = int(rng.integers(4, 7))
    for i, u in enumerate(np.linspace(0.22, 0.93, n) + rng.uniform(-0.02, 0.02, n)):
        z, r = u * H, R * (1.75 - 0.85 * u) * (1.0 if i % 2 else 0.78)
        mb.lathe([(r0 * 0.5, z - 4.0), (r * 0.9, z - 1.2), (r, z), (r * 0.97, z + 0.6), (r0 * 0.5, z + 0.7)], 48, "pearl")
        mb.torus((0, 0, z - 0.5), r * 0.97, 0.30, 64, 6, light)
        _shrubs(mb, rng, bush, r * 0.78, z + 0.7)
    mb.lathe([(r0 * 0.55, H), (0.55, H * 1.1), (0.16, H * 1.3)], 12, "gold")
    mb.torus((0, 0, H * 1.08), R * 0.9, 0.55, 64, 8, "gold")
    mb.torus((0, 0, H * 1.08 - 0.9), R * 0.9, 0.24, 64, 6, light)
    for k in range(3):
        a = k * TAU / 3
        mb.tube([(0, 0, H * 1.02), (math.cos(a) * R * 0.9, math.sin(a) * R * 0.9, H * 1.08)], 0.22, 5, "gold")
    _plinth(mb, R, light)


def crystal(mb, rng, H, R, bush, glass, light):
    """A faceted tower in three set-back blocks, each turned against the one below, under a pointed glass crown."""
    sides = int(rng.choice([4, 6]))
    z0, r, turn = 0.0, R * 1.25, float(rng.uniform(0, TAU))
    for i, frac in enumerate((0.44, 0.32, 0.20)):
        z1 = z0 + H * frac
        a = turn + np.arange(sides) * TAU / sides
        lo = np.stack([np.cos(a) * r, np.sin(a) * r, np.full(sides, z0)], axis=1)
        hi = np.stack([np.cos(a) * r * 0.86, np.sin(a) * r * 0.86, np.full(sides, z1)], axis=1)
        for k in range(sides):
            j = (k + 1) % sides
            mb.poly([lo[k], lo[j], hi[j], hi[k]], glass)
            mb.tube([lo[k], hi[k]], 0.55, 5, "pearl", cap=False)
            mid_lo, mid_hi = (lo[k] + lo[j]) / 2 * 1.012, (hi[k] + hi[j]) / 2 * 1.012
            mid_lo[2], mid_hi[2] = z0 + 1.0, z1 - 1.0
            mb.tube([mid_lo, mid_hi], 0.26 if k % 2 == i % 2 else 0.14, 4, light if k % 2 == i % 2 else "pearl", cap=False)
        for z in np.arange(z0 + 4.0, z1 - 1.0, 4.4):
            f = (z - z0) / (z1 - z0)
            ring = lo * (1 - f) + hi * f
            mb.tube(np.concatenate([ring, ring[:1]]) * [1.004, 1.004, 1.0], 0.13, 4, "pearl", cap=False)
        mb.poly(hi, "pearl")
        mb.lathe([(r * 0.98, z1 - 1.0), (r * 1.08, z1), (r * 0.98, z1 + 0.6)], 48, "pearl")
        _shrubs(mb, rng, bush, r * 0.90, z1 + 0.6)
        z0, r, turn = z1, r * 0.72, turn + math.pi / sides
    a = turn + np.arange(sides) * TAU / sides
    base_ = np.stack([np.cos(a) * r * 1.1, np.sin(a) * r * 1.1, np.full(sides, z0 + 0.6)], axis=1)
    tip = np.array([0.0, 0.0, z0 + H * 0.17])
    for k in range(sides):
        mb.poly([base_[k], base_[(k + 1) % sides], tip], glass)
        mb.tube([base_[k], tip], 0.30, 5, "gold", cap=False)
    mb.sphere(tip, 1.3, 14, 8, light)
    _plinth(mb, R, light)


def sail(mb, rng, H, R, bush, glass, light):
    """A thin curved blade that leans into a point, with a lit leading edge."""
    lean = float(rng.uniform(0, TAU))
    u = np.linspace(0, 1, 70)
    th = np.linspace(0, TAU, 41)
    wide = R * 1.55 * (1 - u ** 2.4) * (1 - 0.18 * np.sin(math.pi * u)) + 0.3
    deep = R * 0.46 * (1 - 0.8 * u) + 0.2
    bend = R * 1.6 * u ** 2.2
    X = np.cos(th)[None, :] * wide[:, None] + bend[:, None]
    Y = np.sin(th)[None, :] * deep[:, None]
    ca, sa = math.cos(lean), math.sin(lean)
    P = np.stack([X * ca - Y * sa, X * sa + Y * ca, np.repeat((u * H * 1.08)[:, None], len(th), 1)], axis=-1)
    mb.grid(P, glass, smooth=True)
    for k, mat, thick in ((0, light, 0.45), (20, "gold", 0.60), (10, "pearl", 0.30), (30, "pearl", 0.30)):
        mb.tube(P[:, k], thick, 6, mat, cap=False)
    for i in range(3, 68, 3):
        mb.tube(P[i] * [1.0, 1.0, 1.0], 0.15, 4, "pearl", cap=False)
    tip = P[-1].mean(0)
    mb.tube([tip, tip + [0, 0, H * 0.09]], [0.4, 0.05], 8, "gold")
    mb.torus(tuple(tip + [0, 0, 1.5]), R * 0.5, 0.3, 48, 6, light)
    _plinth(mb, R, light)


def cluster_towers(mb, rng, H, R, bush, glass, light):
    """Three slim round towers of different heights under domed caps, linked by ring bridges."""
    turn = float(rng.uniform(0, TAU))
    spots = [(math.cos(turn + k * TAU / 3) * R * 0.95, math.sin(turn + k * TAU / 3) * R * 0.95) for k in range(3)]
    tall = [H * f for f in (1.0, 0.74, 0.55)]
    r = R * 0.46
    for (x, y), h in zip(spots, tall):
        mb.lathe([(r, 0.0), (r, h * 0.55), (r * 0.82, h * 0.6), (r * 0.82, h)], 32, glass, c=(x, y, 0.0))
        for z in np.arange(6.0, h, 4.8):
            mb.torus((x, y, z), (r if z < h * 0.57 else r * 0.82) * 1.02, 0.16, 32, 4, "pearl")
        for k in range(6):
            a = k * TAU / 6 + turn
            mb.tube([(x + math.cos(a) * r * 0.86, y + math.sin(a) * r * 0.86, h * 0.6),
                     (x + math.cos(a) * r * 0.86, y + math.sin(a) * r * 0.86, h)], 0.14, 4, "gold", cap=False)
        mb.lathe([(r * 1.2, h), (r * 1.15, h + 1.0), (r * 0.8, h + r * 0.8), (r * 0.3, h + r * 1.2), (0.1, h + r * 2.3)],
                 32, "pearl", c=(x, y, 0.0))
        mb.torus((x, y, h + 0.4), r * 1.22, 0.30, 48, 6, light)
    for z in (tall[2] * 0.62, tall[2] * 0.94):
        for k in range(3):
            (x0, y0), (x1, y1) = spots[k], spots[(k + 1) % 3]
            mb.beam((x0, y0, z), (x1, y1, z), 3.4, 1.5, "pearl")
            mb.tube([(x0, y0, z - 0.9), (x1, y1, z - 0.9)], 0.20, 5, light, cap=False)
    _plinth(mb, R, light)


# style, glass, light, height and width factors: one entry per spire, so no two neighbours match
TOWERS = [("twist", "spire_glass", "teal_light", 1.0, 1.0), ("crystal", "glass_azure", "ice_light", 0.92, 1.0),
          ("sail", "glass_aqua", "teal_light", 1.12, 1.05), ("needle", "glass_pale", "amber_light", 1.05, 0.95),
          ("cluster", "glass_azure", "rose_light", 0.82, 1.1), ("sail", "glass_rose", "amber_light", 0.9, 0.95),
          ("needle", "spire_glass", "ice_light", 1.18, 1.05), ("twist", "glass_azure", "amber_light", 0.7, 1.25),
          ("crystal", "glass_aqua", "teal_light", 1.1, 0.9), ("cluster", "glass_pale", "ice_light", 0.95, 1.0),
          ("crystal", "glass_rose", "rose_light", 1.35, 0.95), ("needle", "glass_aqua", "teal_light", 1.3, 0.9),
          ("sail", "glass_azure", "ice_light", 0.82, 1.15), ("twist", "glass_pale", "rose_light", 1.2, 0.85),
          ("needle", "glass_azure", "amber_light", 0.8, 1.0), ("crystal", "spire_glass", "amber_light", 0.78, 1.15),
          ("cluster", "spire_glass", "amber_light", 1.25, 0.95), ("twist", "glass_rose", "rose_light", 0.9, 1.05),
          ("sail", "spire_glass", "rose_light", 1.0, 1.0)]


def tower(mb, rng, H, R, bush, i):
    style, glass, light, fh, fr = TOWERS[i % len(TOWERS)]
    H, R = H * fh, R * fr
    if style == "twist":
        spire(mb, rng, H, R, bush, glass, light)
    else:
        dict(needle=needle, crystal=crystal, sail=sail, cluster=cluster_towers)[style](mb, rng, H, R, bush, glass, light)


def spire(mb, rng, H, R, bush, glass="spire_glass", light="teal_light"):
    twist = float(rng.uniform(1.0, 1.9)) * (1 if rng.random() < 0.5 else -1)
    phase = float(rng.uniform(0, TAU))

    def rad(u):
        return R * (1 - 0.60 * u ** 1.6) * (1 - 0.10 * np.sin(math.pi * u))

    u = np.linspace(0, 1, int(H / 3.0) + 1)
    th = np.linspace(0, TAU, 49)
    U, T = np.meshgrid(u, th, indexing="ij")
    rr = rad(U) * (1 + 0.16 * np.cos(3 * T))
    A = T + phase + twist * U
    mb.grid(np.stack([rr * np.cos(A), rr * np.sin(A), U * H], axis=-1), glass, smooth=True)
    for z in np.arange(6.0, H - 2.0, 5.2):
        uu = z / H
        _ring(mb, z, rad(uu) * 1.012, phase + twist * uu, 0.20, "pearl", sides=4)
    for z in np.arange(16.0, H - 14.0, 18.0):           # broad pale belts, so the shaft reads as floors and not as wire
        uu = z / H
        for dz in np.arange(0.0, 2.4, 0.6):
            _ring(mb, z + dz, rad((z + dz) / H) * 1.02, phase + twist * (z + dz) / H, 0.42, "pearl", sides=5)
        _ring(mb, z - 0.6, rad(uu) * 1.04, phase + twist * uu, 0.24, "gold", sides=4)
    uu = np.linspace(0, 1, 90)
    for k in range(3):
        for offset, out, thick, mat in ((0.0, 1.19, 0.34, light), (math.pi / 3, 0.95, 1.35, "pearl")):
            a = k * TAU / 3 + offset + phase + twist * uu
            r_ = rad(uu) * out
            mb.tube(np.stack([r_ * np.cos(a), r_ * np.sin(a), uu * H], axis=1), thick, 6, mat, cap=False)
    top = rad(1.0)
    mb.lathe([(top * 1.16, H), (top * 0.8, H + 1.6), (top * 0.3, H + 6.0), (0.5, H + H * 0.07), (0.05, H + H * 0.16)], 24, "gold")
    mb.torus((0, 0, H + 3.0), R * 0.95, 0.75, 64, 8, "pearl")
    mb.torus((0, 0, H + 2.2), R * 0.95, 0.30, 64, 6, light)
    for k in range(3):
        a = k * TAU / 3 + phase + twist
        mb.tube([(math.cos(a) * top, math.sin(a) * top, H - 2), (math.cos(a) * R * 0.95, math.sin(a) * R * 0.95, H + 3.0)],
                0.35, 6, "gold")
    for uu in (0.34 + rng.uniform(-0.04, 0.04), 0.66 + rng.uniform(-0.04, 0.04)):
        z, r = uu * H, rad(uu)
        mb.lathe([(r * 0.9, z - 3.2), (r * 1.5, z - 1.0), (r * 1.66, z), (r * 1.6, z + 0.5), (r * 0.9, z + 0.6)], 48, "pearl")
        mb.torus((0, 0, z - 0.6), r * 1.6, 0.28, 64, 6, light)
        for k in range(int(r * 1.45 * TAU / 3.2)):
            a = k * 3.2 / (r * 1.45) + rng.uniform(-0.1, 0.1)
            mb.merge(bush, loc=(math.cos(a) * r * 1.38, math.sin(a) * r * 1.38, z + 0.5), scale=float(rng.uniform(0.7, 1.15)))
    mb.lathe([(R * 2.0, -1.0), (R * 2.0, 2.2), (R * 1.7, 3.0), (R * 1.25, 3.4), (R * 1.1, 7.0), (R * 0.98, 7.4)], 48, "pearl")
    mb.torus((0, 0, 2.5), R * 1.9, 0.35, 72, 6, light)


def dome(mb, rng, R, trees):
    a = np.linspace(0, math.pi / 2, 20)
    mb.lathe(list(zip(np.maximum(R * np.cos(a), 0.05), 2.0 + R * 0.82 * np.sin(a))), 72, "dome_glass")
    for k in range(18):
        th = k * TAU / 18
        mb.tube(np.stack([R * np.cos(a) * math.cos(th), R * np.cos(a) * math.sin(th), 2.0 + R * 0.82 * np.sin(a)], axis=1),
                0.48, 6, "gold", cap=False)
    for f in (0.24, 0.52, 0.80):
        aa = f * math.pi / 2
        mb.torus((0, 0, 2.0 + R * 0.82 * math.sin(aa)), R * math.cos(aa), 0.40, 72, 5, "pearl")
    mb.lathe([(R * 1.12, -1.0), (R * 1.12, 1.6), (R * 1.04, 2.3), (R * 0.99, 2.3)], 72, "pearl")
    mb.torus((0, 0, 1.7), R * 1.10, 0.40, 96, 6, "teal_light")
    mb.lathe([(R * 0.14, 2.0 + R * 0.81), (R * 0.10, 2.0 + R * 0.92), (0.4, 2.0 + R), (0.05, 2.0 + R * 1.14)], 24, "gold")
    mb.disc((0, 0, 2.4), (0, 0, 1), R * 0.97, 72, "moss")
    for _ in range(int(R * 0.7)):
        r, th = R * 0.70 * math.sqrt(rng.random()), rng.uniform(0, TAU)
        mb.merge(trees[int(rng.integers(len(trees)))], loc=(r * math.cos(th), r * math.sin(th), 2.3),
                 scale=float(rng.uniform(0.55, 0.95) * min(1.0, R / 30)))


def garden(mb, rng, r):
    mb.disc((0, 0, 0.12), (0, 0, 1), r * 0.98, 56, "moss")
    mb.torus((0, 0, 0.3), r * 0.98, 0.45, 72, 6, "pearl")
    mb.torus((0, 0, 0.45), r * 0.44, 0.7, 56, 6, "stone_plain")
    mb.disc((0, 0, 0.6), (0, 0, 1), r * 0.43, 48, "spire_glass")
    mb.torus((0, 0, 0.8), r * 0.30, 0.16, 56, 5, "teal_light")
    for k in range(3):
        a = k * TAU / 3 + rng.uniform(0, 1)
        mb.beam((math.cos(a) * r * 0.45, math.sin(a) * r * 0.45, 0.5), (math.cos(a) * r * 0.96, math.sin(a) * r * 0.96, 0.5),
                2.2, 0.3, "stone_paving")


def _spline(points, step=5.0):
    P = np.array(points, float)
    P = np.concatenate([P[:1] * 2 - P[1:2], P, P[-1:] * 2 - P[-2:-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2:-1])
    return np.concatenate(out)


def line(mb, xy, z, path):
    n = len(xy)
    P = np.c_[xy, np.full(n, z) + 2.4 * np.sin(np.linspace(0, TAU * 3, n))]
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    side = np.stack([-T[:, 1], T[:, 0], np.zeros(n)], axis=1)
    mb.tube(P - [0, 0, 0.45], 0.36, 8, "pearl", cap=False)
    for s in (-1.0, 1.0):
        mb.tube(P + side * s * 0.85 + [0, 0, -0.05], 0.09, 5, "gold", cap=False)
    mb.tube(P - [0, 0, 0.92], 0.07, 4, "teal_light", cap=False)
    for i in range(6, n - 6, 13):
        x, y, zz = P[i]
        if np.hypot(path[:, 0] - x, path[:, 1] - y).min() < 14:
            continue
        mb.lathe([(1.2, -1.0), (0.65, 3.0), (0.4, zz * 0.62), (0.55, zz - 2.2)], 10, "pearl", c=(x, y, 0.0))
        for s in (-1.0, 1.0):
            mb.tube([(x, y, zz - 2.3), tuple(P[i] + side[i] * s * 0.85)], 0.16, 5, "pearl")
        mb.torus((x, y, zz - 2.4), 0.7, 0.14, 20, 4, "teal_light")
    return P


# ---------------------------------------------------------------- moving things
def _body(mb, L, w, h, mat, nose=0.55, tail=0.75, seg=32, n=36):
    """A streamlined hull along +X."""
    u = np.linspace(0, 1, n)
    x = (u - 0.5) * L
    prof = np.clip(np.sin(math.pi * u ** 0.85), 0, 1) ** np.where(u > 0.5, nose, tail)
    th = np.linspace(0, TAU, seg + 1)
    P = np.zeros((n, seg + 1, 3))
    P[..., 0] = x[:, None]
    P[..., 1] = np.cos(th)[None, :] * (w / 2 * prof)[:, None]
    P[..., 2] = np.sin(th)[None, :] * (h / 2 * prof)[:, None]
    mb.grid(P, mat, smooth=True, flip=True)


def _blade(mb, pts, thick, mat):
    """A flat fin through the 3D corner points, given a little thickness along its normal."""
    P = np.array(pts, float)
    nrm = np.cross(P[1] - P[0], P[2] - P[0])
    nrm /= np.linalg.norm(nrm)
    a, b = P + nrm * thick / 2, P - nrm * thick / 2
    mb.poly(a, mat)
    mb.poly(b[::-1], mat)
    for i in range(len(P)):
        j = (i + 1) % len(P)
        mb.poly([a[i], b[i], b[j], a[j]], mat)


def car_mesh(nose):
    """One lit tram car along +X. The nose car is rounded off at the front."""
    mb = MB()
    u = np.linspace(-1.0, 1.0, 40)
    th = np.linspace(0, TAU, 41)
    ky = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** 0.5
    kz = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** 0.5
    k = np.ones_like(u)
    if nose:
        front = np.clip((u - 0.15) / 0.85, 0, 1)
        k = np.sqrt(np.clip(1 - front ** 2.2, 0, 1)) * 0.92 + 0.08
    else:
        k = np.where(np.abs(u) > 0.93, 0.94, 1.0)
    P = np.zeros((len(u), len(th), 3))
    P[..., 0] = (u * 5.4)[:, None]
    P[..., 1] = ky[None, :] * (1.55 * k)[:, None]
    P[..., 2] = kz[None, :] * (1.65 * k)[:, None] - 0.35 * (1 - k)[:, None]
    mb.grid(P, "pearl", smooth=True, flip=True)
    for side in (-1.0, 1.0):
        for x in np.arange(-4.4, 4.5 if not nose else 1.9, 1.45):
            mb.box((x, side * 1.56, 0.42), (1.16, 0.08, 1.15), "tram_glow")
        end = 5.2 if not nose else 2.6
        mb.tube([(-5.2, side * 1.56, -0.50), (end, side * 1.56, -0.50)], 0.17, 6, "lacquer")
        mb.tube([(-5.2, side * 1.45, -1.05), (end, side * 1.45, -1.05)], 0.09, 5, "gold")
        mb.tube([(-5.0, side * 1.12, 1.45), (end, side * 1.12, 1.45)], 0.10, 5, "teal_light")
    if nose:
        for side in (-0.6, 0.6):
            mb.sphere((4.9, side, -0.45), 0.24, 10, 6, "amber_light")
        mb.tube([(2.4, -1.35, 0.55), (4.0, -1.0, 0.75), (4.6, 0.0, 0.8), (4.0, 1.0, 0.75), (2.4, 1.35, 0.55)],
                0.42, 8, "tram_glow")
    mb.box((0, 0, -1.75), (7.0, 1.4, 0.5), "lacquer_black")
    return mb


def yacht_mesh():
    mb = MB()
    _body(mb, 30.0, 5.4, 3.6, "pearl", nose=0.7, tail=0.6)
    _body_glass = [(3.0, 0, 1.55), (7.5, 0, 1.45), (11.0, 0, 0.9)]
    mb.tube(_body_glass, [0.95, 0.9, 0.35], 12, "spire_glass")
    for s in (-1.0, 1.0):
        _blade(mb, [(5.0, s * 2.2, 0.0), (-6.0, s * 18.0, 1.9), (-9.6, s * 18.4, 2.0), (-7.0, s * 2.2, 0.0)], 0.35, "pearl")
        mb.tube([(5.0, s * 2.2, 0.0), (-6.0, s * 18.0, 1.9)], 0.22, 6, "teal_light")
        mb.tube([(-7.0, s * 2.2, 0.05), (-9.6, s * 18.4, 2.05)], 0.14, 6, "gold")
        _blade(mb, [(-9.0, s * 1.2, 0.4), (-15.5, s * 5.8, 4.6), (-17.0, s * 5.9, 4.7), (-13.5, s * 1.0, 0.4)], 0.22, "gold")
        mb.sphere((-15.0, s * 1.15, 0.0), 0.75, 14, 8, "teal_light")
    mb.tube([(-11.0, 0, -1.35), (0, 0, -1.85), (9.0, 0, -1.2)], 0.14, 6, "teal_light")
    return mb


def airship_mesh():
    mb = MB()
    _body(mb, 96.0, 25.0, 23.0, "pearl", nose=0.52, tail=0.9, seg=48, n=60)
    u = np.linspace(0.04, 0.96, 60)
    prof = np.clip(np.sin(math.pi * u ** 0.85), 0, 1) ** np.where(u > 0.5, 0.52, 0.9)
    for k in range(8):
        a = k * TAU / 8 + TAU / 16
        mb.tube(np.stack([(u - 0.5) * 96, math.cos(a) * 12.55 * prof, math.sin(a) * 11.55 * prof], axis=1), 0.22, 5,
                "gold", cap=False)
    for k in range(4):
        a = k * TAU / 4 + TAU / 8
        c, s = math.cos(a), math.sin(a)
        _blade(mb, [(-28, c * 9, s * 8.5), (-47, c * 20, s * 19), (-52, c * 20, s * 19), (-44, c * 5, s * 4.6)], 0.6, "gold")
    for x in (-18.0, 2.0, 22.0):
        uu = x / 96 + 0.5
        p = math.sin(math.pi * uu ** 0.85) ** (0.52 if uu > 0.5 else 0.9)
        th = np.linspace(0, TAU, 49)
        mb.tube(np.stack([np.full(49, x), np.cos(th) * 12.7 * p, np.sin(th) * 11.7 * p], axis=1), 0.42, 6, "teal_light",
                cap=False)
    deck = MB()
    _body(deck, 34.0, 7.0, 4.6, "pearl", nose=0.45, tail=0.45)
    for s in (-1.0, 1.0):
        deck.tube([(-12, s * 3.2, 0.2), (0, s * 3.55, 0.25), (12, s * 3.2, 0.2)], 0.42, 8, "window_glow")
    deck.tube([(-14, 0, -2.2), (0, 0, -2.45), (14, 0, -2.2)], 0.2, 6, "teal_light")
    mb.merge(deck, loc=(4.0, 0, -13.6))
    for x in (-6.0, 4.0, 14.0):
        for s in (-1.0, 1.0):
            mb.tube([(x, s * 2.4, -12.2), (x, s * 4.5, -9.8)], 0.18, 5, "gold")
    return mb


CARS, GAP, BIG = 4, 15.4, 1.35          # cars in a train, metres between them


def _trains(length):
    total = length[-1]
    n = max(3, int(round(total / 170.0)))
    return n, max(1, int(round(28.0 * C.DUR * n / total)))      # each train moves a whole number of places per loop


def _pods(t):
    """Position, heading, size and mesh of every tram car. Trains move evenly and the film loops."""
    pos, yaw, size, idx = [], [], [], []
    for k, (P, length) in enumerate(zip(STATE["lines"], STATE["lengths"])):
        n, steps = _trains(length)
        way = 1 if k % 2 == 0 else -1
        total = length[-1]
        for i in range(n):
            head = ((i + 0.37 * k + way * steps * t / C.DUR) / n) % 1.0 * total
            for c in range(CARS):
                d = (head - way * c * GAP) % total
                p = np.array([np.interp(d, length, P[:, a]) for a in range(3)])
                q = np.array([np.interp(d + 3.0, length, P[:, a]) for a in range(3)])
                r = np.array([np.interp(d - 3.0, length, P[:, a]) for a in range(3)])
                v = (q - r) * way
                heading = math.atan2(v[1], v[0])
                pos.append(p + [0, 0, 1.55 * BIG])
                yaw.append(heading + (math.pi if c == CARS - 1 else 0.0))
                size.append(BIG * min(1.0, max(0.0, min(d, total - d) / 25.0)))
                idx.append(0 if c in (0, CARS - 1) else 1)
    return np.array(pos), np.array(yaw), np.array(size), np.array(idx)


def _air(t):
    out = []
    for kind, group in ((1, AIRSHIPS), (0, YACHTS)):
        for centre, radius, phase in group:
            way = 1 if phase < 0.5 else -1
            a = TAU * (phase + way * t / C.DUR)
            p = np.array(centre) + [radius * math.cos(a), radius * math.sin(a), 3.0 * math.sin(a * 2)]
            yaw = a + way * math.pi / 2
            out.append((p, yaw, kind, -way * (0.22 if kind == 0 else 0.0)))
    return out


def apply(t, bf):
    if "sc" not in STATE:
        STATE["sc"] = {k: lib.attach(bpy.data.objects[k]) for k in ("future_pods", "future_air")}
        STATE["lines"] = list(_routes())
        STATE["lines"] = [np.c_[P, np.full(len(P), z) + 2.4 * np.sin(np.linspace(0, TAU * 3, len(P)))]
                          for P, (_, z) in zip(STATE["lines"], LINES)]
        STATE["lengths"] = [np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] for P in STATE["lines"]]
    h = 0.25 / C.FPS
    pos, yaw, size, idx = _pods(t)
    vel = (_pods(t + h)[0] - _pods(t - h)[0]) / (2 * h * C.FPS)
    vel[np.linalg.norm(vel, axis=1) > 8.0] = 0
    rot = np.zeros((len(pos), 3))
    rot[:, 2] = yaw
    sc = STATE["sc"]["future_pods"]
    sc.set(pos=pos, idx=idx, rot=rot, scl=np.stack([size] * 3, axis=1), vel=vel, spin=np.zeros((len(pos), 3)))
    sc.set_f0(bf)
    air, a0, a1 = _air(t), _air(t - h), _air(t + h)
    n = len(air)
    sc = STATE["sc"]["future_air"]
    sc.set(pos=np.array([a[0] for a in air]), idx=np.array([a[2] for a in air]),
           rot=np.array([(a[3], 0.0, a[1]) for a in air]), scl=np.ones((n, 3)),
           vel=np.array([(q[0] - p[0]) / (2 * h * C.FPS) for p, q in zip(a0, a1)]), spin=np.zeros((n, 3)))
    sc.set_f0(bf)


def build(coll, rng, info, log=print):
    materials()
    path = _flight()
    bush = N.shrub(rng, 1.9, "petal", far=True)
    trees = [N.sakura(rng, 9.0, far=True), N.sakura(rng, 8.0, far=True, mat="petal_white"), N.maple(rng, 7.0, "leaf_green", far=True),
             N.pine(rng, 8.0, far=True)]
    count = {"spire": 0, "dome": 0, "park": 0}
    for x, y, r, kind, data in sites():
        mb = MB()
        if kind == "spire":
            tower(mb, rng, data[0], data[1], bush, data[2])
            garden_r = r
            garden(mb, rng, garden_r)
        elif kind == "dome":
            dome(mb, rng, data, trees)
        else:
            garden(mb, rng, r)
        count[kind] += 1
        mb.to_object(f"future_{kind}{count[kind]}", coll, loc=(x, y, C.BANK_Z))
    for k, (xy, z) in enumerate(LINES):
        mb = MB()
        line(mb, _spline(xy), z, path)
        mb.to_object(f"future_line{k}", coll)
    kit = lib.library("future_kit")
    car_mesh(True).to_object("00_head", kit)
    car_mesh(False).to_object("01_car", kit)
    cars = sum(_trains(np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])[0] * CARS for pts in _routes())
    lib.Scatter("future_pods", kit, cars, coll)
    air = lib.library("future_air_kit")
    yacht_mesh().to_object("00_yacht", air)
    airship_mesh().to_object("01_airship", air)
    lib.Scatter("future_air", air, len(AIRSHIPS) + len(YACHTS), coll)
    log(f"    {count['spire']} spires, {count['dome']} domes, {count['park']} gardens, {len(LINES)} sky lines")
