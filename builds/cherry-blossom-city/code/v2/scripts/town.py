"""The finished city's hero structures beside the flight. Each is its own object so version B can assemble it:
tall pagodas by the dive, the vermilion canal bridges, the torii, market signs and goods, canal boats."""
from __future__ import annotations

import math

import bpy
import numpy as np

import config as C
import kit_arch as A
import kit_nature as N
import lib
import mats
import world as W
from lib import MB, TAU


def pagodas(coll):
    for k, st in enumerate(C.PAGODA_HEROES):
        x, y = st["pos"]
        floors, plinth = A.pagoda_floors(st["w"], levels=st["floors"], tile=st["tile"])
        plinth.to_object(f"pag{k}_base", coll, loc=(x, y, C.BANK_Z))
        for i, (mb, z, a) in enumerate(floors):
            mb.to_object(f"pag{k}_floor{i}", coll, loc=(x, y, C.BANK_Z + z))


def bridges(coll):
    parts = A.bridge_parts()
    for i, y in enumerate(C.BRIDGES_Y):
        for side, key in ((-1, "w"), (1, "e")):
            half = MB()
            for name, m, c in parts:
                if (c[0] < 0) == (side < 0):
                    half.merge(m, loc=(c[0] - 18.0 * side, c[1], c[2] - C.BANK_Z))
            # the origin sits on the bank, so a half can swing down like a hinge
            half.to_object(f"bridge{i}_{key}", coll, loc=(18.0 * side, y, C.BANK_Z))


def _shimenawa(mb, x0, x1, z, y, r, sag):
    """Twisted rice-straw rope with paper streamers, slung under a torii beam."""
    u = np.linspace(0, 1, 60)
    for strand in range(3):
        a = u * TAU * 9 + TAU * strand / 3
        thick = 0.45 + 0.55 * np.sin(np.pi * u)
        pts = np.stack([x0 + (x1 - x0) * u,
                        y + np.cos(a) * r * 0.55 * thick,
                        z - sag * np.sin(np.pi * u) + np.sin(a) * r * 0.55 * thick], axis=1)
        mb.tube(pts, r * 0.62 * thick, 8, "straw")
    for uu in (0.2, 0.4, 0.6, 0.8):
        x = x0 + (x1 - x0) * uu
        top = z - sag * math.sin(math.pi * uu) - r
        h, w = r * 1.5, r * 0.95
        for k in range(4):                       # zigzag paper
            off = (k % 2) * w * 0.55
            mb.box((x + off - w * 0.25, y, top - h * (k + 0.5)), (w, 0.03, h), "washi_day")


def torii(coll):
    for ti, (ty, ts) in enumerate(C.GIANT_TORII):
        parts = A.torii_parts(36.0, 46.0, "花の都")
        for name, m, c in parts:
            m.to_object(f"torii{ti}_{name}", coll, loc=(c[0] * ts, ty, C.BANK_Z - 1.6 + c[2] * ts), scale=(ts, ts, ts))
        mb = MB()
        _shimenawa(mb, -15.5 * ts, 15.5 * ts, C.BANK_Z + 29.0 * ts, ty, 0.95 * ts, 2.4 * ts)
        mb.to_object(f"torii{ti}_rope", coll)
    words = ("花見", "千客万来", "春爛漫", "福")
    for k, y in enumerate(C.SMALL_TORII):
        parts = A.torii_parts(24.0, 17.5, words[k % len(words)], 2)
        mb = MB()
        for name, m, c in parts:
            mb.merge(m, loc=tuple(c))
        _shimenawa(mb, -9.8, 9.8, 10.6, 0.0, 0.42, 0.7)
        for x in (-7.6, -4.6, 4.6, 7.6):
            mb.beam((x, 0, 10.3), (x, 0, 9.6), 0.04, 0.04, "lacquer_black")
            A.chochin(mb, (x, 0, 8.9), 0.42, 0.95, "lantern_red" if abs(x) > 5 else "lantern_white", True)
        mb.to_object(f"gate{k}", coll, loc=(0.0, y, C.BANK_Z - 0.6))


def kanban(mb, text, loc, rot, size, board, ink, frame="gold_soft"):
    """A vertical painted shop sign with real lettering and a small roof."""
    n = len(text)
    w, h = size * 1.45, size * 1.12 * n + size * 0.55
    sub = MB()
    sub.box((0, 0.05, 0), (w, 0.14, h), board)
    for sx in (-1, 1):
        sub.box((sx * w / 2, -0.01, 0), (size * 0.09, 0.2, h + size * 0.09), frame)
    for sz in (-1, 1):
        sub.box((0, -0.01, sz * h / 2), (w, 0.2, size * 0.09), frame)
    sub.box((0, 0.02, h / 2 + size * 0.22), (w * 1.35, 0.55 * size, size * 0.12), "tile_indigo")
    sub.box((0, 0.02, h / 2 + size * 0.34), (w * 1.05, 0.36 * size, size * 0.14), "tile_teal")
    sub.merge(A.text_mb(text, size, ink, "ShipporiMincho-ExtraBold.ttf", 0.03, True), loc=(0, -0.05, 0))
    mb.merge(sub, loc=loc, rot=rot)


def market_signs(coll, rng):
    """Signs, banners, umbrellas and goods: the busy part of the street."""
    mb = MB()
    signs = [("茶屋", "lacquer", "cap_white"), ("団子", "cap_white", "ink"), ("抹茶", "fabric_jade", "cap_white"),
             ("甘味処", "lacquer_black", "gold"), ("和菓子", "fabric_indigo", "cap_white"), ("蕎麦", "wood_mid", "ink"),
             ("花見酒", "lacquer", "gold"), ("土産", "fabric_yellow", "ink"), ("提灯屋", "cap_white", "lacquer"),
             ("扇子", "fabric_indigo", "gold"), ("桜餅", "cap_white", "lacquer"), ("風鈴", "fabric_jade", "cap_white")]
    k = 0
    for side in (-1, 1):
        for y in np.arange(C.MARKET_Y[0] - 14.0, C.MARKET_Y[1] + 34.0, 6.3):
            word, board, ink = signs[k % len(signs)]
            k += 1
            x = side * (18.0 + rng.uniform(-0.3, 0.5))
            size = rng.uniform(0.95, 1.3)
            zc = C.BANK_Z + rng.uniform(4.6, 6.4)
            mb.beam((x, y + 0.3, C.BANK_Z), (x, y + 0.3, zc + 2.6), 0.16, 0.16, "wood_dark")
            kanban(mb, word, (x, y, zc), side * -0.45, size, board, ink)
    for side in (-1, 1):
        for y in np.arange(C.MARKET_Y[0] - 10.0, C.MARKET_Y[1] + 30.0, 8.4):
            x = side * (23.4 + rng.uniform(-0.4, 0.4))
            A.parasol(mb, (x, y + 2.6, C.BANK_Z), rng.uniform(1.6, 2.1),
                      "parasol_red" if rng.random() < 0.6 else "fabric_white")
            A.bench(mb, (x - side * 0.3, y + 2.2, C.BANK_Z), rng.uniform(0, 1))
            for _ in range(int(rng.integers(3, 7))):      # barrels and crates
                px, py = side * rng.uniform(17.4, 19.4), y + rng.uniform(-3, 3)
                if rng.random() < 0.5:
                    mb.lathe([(0.34, 0.0), (0.44, 0.4), (0.34, 0.82)], 12, "wood_mid", c=(px, py, C.BANK_Z))
                    mb.torus((px, py, C.BANK_Z + 0.42), 0.43, 0.035, 16, 5, "straw")
                    mb.disc((px, py, C.BANK_Z + 0.82), (0, 0, 1), 0.33, 12, "cap_white")
                else:
                    mb.box((px, py, C.BANK_Z + 0.3), (0.7, 0.7, 0.6), "wood_mid", rot=rng.uniform(0, 1.5))
                    for j in range(7):
                        mb.sphere((px + rng.uniform(-0.22, 0.22), py + rng.uniform(-0.22, 0.22), C.BANK_Z + 0.68), 0.12, 8, 6,
                                  ("leaf_gold", "petal_deep", "leaf_maple")[int(rng.integers(3))])
    words = (("お団子", "fabric_red", "cap_white"), ("氷", "fabric_white", "lacquer"), ("抹茶", "fabric_jade", "cap_white"),
             ("春の市", "fabric_indigo", "cap_white"))
    k = 0
    for side in (-1, 1):
        for y in np.arange(-132.0, 150.0, 11.0):
            word, cloth, ink = words[k % len(words)]
            k += 1
            A.nobori(mb, (side * 17.6, float(y) + side * 2.0, C.BANK_Z), word, rot=side * -0.3, cloth=cloth, ink=ink, h=4.8)
    mb.to_object("market_signs", coll)


def lamp_posts(coll):
    """Iron lamp posts with little roofs along the water, close to the skim."""
    mb = MB()
    for side in (-1, 1):
        for y in np.arange(-180.0, 140.0, 14.0):
            x, y = side * 15.9, float(y) + side * 4.0
            mb.lathe([(0.22, C.BANK_Z), (0.11, C.BANK_Z + 0.5), (0.085, C.BANK_Z + 3.4)], 8, "iron", c=(x, y, 0))
            mb.beam((x, y, C.BANK_Z + 3.35), (x - side * 1.1, y, C.BANK_Z + 3.35), 0.09, 0.09, "iron")
            mb.beam((x - side * 1.05, y, C.BANK_Z + 3.35), (x - side * 1.05, y, C.BANK_Z + 3.05), 0.04, 0.04, "lacquer_black")
            A.chochin(mb, (x - side * 1.05, y, C.BANK_Z + 2.55), 0.36, 0.85, "lantern_red" if int(abs(y)) % 3 else "lantern_white", True)
            mb.sphere((x, y, C.BANK_Z + 3.52), 0.14, 8, 6, "gold")
    mb.to_object("lamp_posts", coll)


def boats(coll, rng):
    """Pleasure boats with cargo; world.floating already scatters the lanterns around them."""
    for i, (x, y, rz) in enumerate(C.BOATS):
        mb = MB()
        A.boat(mb, (0, 0, 0))
        for k in range(int(rng.integers(3, 6))):
            px, py = rng.uniform(-4.2, -2.6) if k % 2 else rng.uniform(2.6, 4.2), rng.uniform(-0.5, 0.5)
            if k % 3 == 0:
                mb.lathe([(0.2, 0.0), (0.28, 0.24), (0.2, 0.5)], 10, "wood_mid", c=(px, py, 0.5))
            else:
                mb.box((px, py, 0.62), (0.5, 0.45, 0.3), "fabric_red" if k % 2 else "fabric_indigo")
        A.parasol(mb, (-3.6 if i % 2 else 3.6, 0.0, 0.45), 1.1, "parasol_red")
        mb.to_object(f"boat{i}", coll, loc=(x, y, C.WATER_Z + 0.02), rot=(0, 0, rz + math.pi / 2))


def build(coll, rng, info, log=print):
    pagodas(coll)
    bridges(coll)
    torii(coll)
    market_signs(coll, rng)
    lamp_posts(coll)
    boats(coll, rng)
    W.embankment(coll, rng)
    W.river_bridges(coll)
    glints(coll)


N_GLINT = 14000


def glints(coll):
    rng = np.random.default_rng(31)
    mats.emitter("glint", (1.0, 0.90, 0.68), day=16.0, night=0.0)
    kit = lib.library("glint_kit")
    MB().sphere((0, 0, 0), 1.0, 6, 4, "glint").to_object("00_glint", kit)
    n_river, n_main = N_GLINT * 6 // 10, N_GLINT * 25 // 100
    ry = rng.uniform(-600.0, 640.0, n_river)
    river = np.stack([np.array([C.river_x(v) for v in ry]), ry], axis=1)
    river[:, 0] += rng.uniform(-0.46, 0.46, n_river) * C.RIVER_W
    main = np.stack([rng.uniform(-C.CANAL_HALF + 1, C.CANAL_HALF - 1, n_main), rng.uniform(C.CANAL_Y0, C.CANAL_Y1 - 2, n_main)], axis=1)
    rest = N_GLINT - n_river - n_main
    ys = np.array(C.CROSS_CANALS, float)[rng.integers(0, len(C.CROSS_CANALS), rest)] + rng.uniform(-C.SIDE_HALF + 0.8, C.SIDE_HALF - 0.8, rest)
    cross = np.stack([rng.uniform(-420.0, 420.0, rest), ys], axis=1)
    xy = np.concatenate([river, main, cross])
    pos = np.c_[xy, np.full(len(xy), C.WATER_Z + 0.05)]
    sc = lib.Scatter("glints", kit, len(pos), coll)
    sc.set(pos=pos, idx=np.zeros(len(pos), int))
    for a in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission", "visible_volume_scatter"):
        setattr(sc.ob, a, False)


def _glints(t):
    import life
    ob = bpy.data.objects.get("glints")
    if ob is None:
        return
    sc = lib.attach(ob)
    pos = np.empty(sc.n * 3, np.float32)
    ob.data.vertices.foreach_get("co", pos)
    pos = pos.reshape(-1, 3).astype(float)
    rng = np.random.default_rng(32)
    u, phase, rate, size = rng.random(sc.n), rng.uniform(0, TAU, sc.n), rng.integers(30, 80, sc.n), rng.uniform(0.6, 1.6, sc.n)
    to_cam = life.cam_frame(t)[0] - pos
    dist = np.linalg.norm(to_cam, axis=1)
    h = to_cam / dist[:, None] + np.array(C.sun_dir())
    slope = np.hypot(h[:, 0], h[:, 1]) / np.maximum(h[:, 2], 1e-3)          # ripple tilt needed to mirror the sun
    p = np.exp(-0.5 * (slope / 0.17) ** 2) * 0.65 + 0.24
    on = np.clip((p - u) * 6.0, 0, 1)
    twinkle = np.maximum(0, np.sin(TAU * rate * t / C.DUR + phase)) ** 5
    r = np.minimum(dist * 0.00085, 0.42) * size * on * twinkle * (dist > 9.0)
    sc.set(scl=np.stack([r * 1.5, r * 1.5, r * 0.45], axis=1))


def apply(t, bf):
    """Boats ride gently and the water glitters; whole periods of 30 s keep the loop clean."""
    _glints(t)
    for i, (x, y, rz) in enumerate(C.BOATS):
        ob = bpy.data.objects[f"boat{i}"]

        def at(tt):
            a = TAU * tt / C.DUR
            return (x, y, C.WATER_Z + 0.02 + 0.05 * math.sin(a * 11 + i * 1.7))

        lib.key(ob, "location", at, bf, C.FPS, t)
