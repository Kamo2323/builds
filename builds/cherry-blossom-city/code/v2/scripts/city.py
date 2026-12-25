"""The city: instanced kit pieces laid out around the canals, plus the landmarks placed by hand."""
from __future__ import annotations

import math

import numpy as np

import config as C
import kit_arch as A
import kit_nature as N
import kit_roof as R
import lib
import world as W
from lib import MB, TAU

# (x, y, levels, width, roof) : pagodas whose upper floors arrive during the dive
PAGODAS = [
    (78.0, -398.0, 5, 12.0, 1), (-112.0, -262.0, 5, 17.0, 2), (86.0, -262.0, 5, 15.0, 0),
    (-62.0, -168.0, 3, 11.0, 1), (66.0, -108.0, 5, 14.0, 2), (-116.0, -46.0, 5, 16.0, 0), (108.0, 20.0, 5, 15.0, 1),
    (-72.0, 52.0, 5, 12.0, 2), (70.0, 146.0, 3, 10.0, 0), (-100.0, 152.0, 5, 14.0, 1), (124.0, -470.0, 5, 16.0, 2),
    (-206.0, -346.0, 5, 19.0, 1), (206.0, -122.0, 5, 19.0, 0),
]
# raised temple courts: (x, y, width, depth, height, roof)
TERRACES = [(-92.0, -212.0, 46.0, 40.0, 13.0, "tile_gold"), (190.0, -334.0, 44.0, 40.0, 11.0, "tile_teal"),
            (-84.0, -12.0, 44.0, 42.0, 15.0, "tile_copper"), (92.0, 98.0, 40.0, 30.0, 12.0, "tile_red"),
            (-318.0, -60.0, 70.0, 54.0, 18.0, "tile_indigo"), (228.0, 30.0, 66.0, 50.0, 16.0, "tile_gold"),
            (-292.0, 330.0, 74.0, 56.0, 24.0, "tile_teal"), (250.0, -420.0, 62.0, 50.0, 14.0, "tile_copper")]
SKY_PAGODAS = [(-300.0, 186.0, 11, 26.0, 0), (236.0, 250.0, 13, 24.0, 1), (-330.0, 520.0, 9, 30.0, 0), (330.0, -300.0, 9, 17.0, 1),
               (-300.0, -130.0, 9, 17.0, 1)]
HALLS = [(-108.0, -124.0, 30.0, 18.0, 1.5708), (112.0, -168.0, 28.0, 16.0, -1.5708), (-112.0, 224.0, 34.0, 20.0, 1.5708),
         (116.0, 236.0, 30.0, 18.0, -1.5708), (-84.0, -510.0, 30.0, 18.0, 0.3)]
RESERVED = [(-30.0, 30.0, 148.0, 196.0), (-92.0, 92.0, 190.0, 356.0), (92.0, 142.0, -48.0, 78.0)]

NEON_WORDS = [("花火", "neon_pink"), ("桜", "neon_pink"), ("夢", "neon_violet"), ("光", "neon_gold"), ("茶屋", "neon_cyan"),
              ("星空", "neon_cyan"), ("未来", "neon_green"), ("和心", "neon_gold"), ("花の都", "neon_pink"), ("天空", "neon_white")]


def landing_sites():
    """Ground kept clear for the tall pagodas beside the flight and the river bridge heads (x0, x1, y0, y1)."""
    out = []
    for st in C.PAGODA_HEROES:
        (x, y), h = st["pos"], st["w"] / 2 + 4.0
        out.append((x - h, x + h, y - h, y + h))
    for y in C.RIVER_BRIDGES:
        x = C.river_x(y)
        out.append((x - C.RIVER_W / 2 - 22, x + C.RIVER_W / 2 + 22, y - 8.0, y + 8.0))
    return out


class Kit:
    def __init__(self, name):
        self.coll = lib.library(name)
        self.names: list[str] = []

    def add(self, key, mb: MB):
        i = len(self.names)
        mb.to_object(f"{i:03d}_{key}", self.coll)
        self.names.append(key)
        return i


class Places:
    def __init__(self):
        self.pos, self.idx, self.rz, self.scl = [], [], [], []

    def add(self, idx, x, y, z=C.BANK_Z, rz=0.0, s=1.0):
        self.pos.append((x, y, z))
        self.idx.append(idx)
        self.rz.append(rz)
        self.scl.append((s, s, s) if np.isscalar(s) else s)

    def scatter(self, name, kit, coll):
        return lib.static_scatter(name, kit.coll, coll, np.array(self.pos), np.array(self.idx), np.array(self.rz), np.array(self.scl))


def path_distance():
    d = np.load(C.CACHE / "camera.npz")
    t, p = d["times"], d["pos"]
    low = p[(t > 2.6) & (t < 24.0)][::6]

    def f(x, y, z=0.0):
        return float(np.sqrt(((low - [x, y, z]) ** 2).sum(1)).min())
    return f


def build(coll, rng, log=print):
    dist = path_distance()
    kit = Kit("kit")
    P = Places()
    info = {"crowns": []}

    # ------------------------------------------------------------ kit
    m_hi, m_lo, split = [], [], []
    for i in range(10):
        w, d, fl = rng.uniform(7.4, 10.0), rng.uniform(8.4, 10.0), 2 if i < 7 else 3
        seed = int(rng.integers(1e9))
        m_hi.append(kit.add(f"mh{i}", A.machiya(np.random.default_rng(seed), w, d, 2, fl)))
        m_lo.append(kit.add(f"ml{i}", A.machiya(np.random.default_rng(seed), w, d, 1, fl)))
        body, roof, eave = A.machiya(np.random.default_rng(seed), w, d, 2, fl, split=True)
        bi = kit.add(f"mhb{i}", body)
        ri = kit.add(f"mhr{i}", roof)
        split.append((bi, f"{ri:03d}_mhr{i}", eave))
    log("  machiya")
    sak = [kit.add(f"sak{i}", N.sakura(rng, 9.0, mat="petal" if i != 2 else "petal_white")) for i in range(4)]
    sakf = [kit.add(f"sakf{i}", N.sakura(rng, 9.0, far=True, mat="petal" if i != 1 else "petal_white")) for i in range(3)]
    shi = [kit.add("shi0", N.shidare(rng, 9.5)), kit.add("shi1", N.shidare(rng, 8.0, mat="petal"))]
    shif = [kit.add("shif", N.shidare(rng, 9.0, far=True))]
    pine = [kit.add(f"pine{i}", N.pine(rng, 8.0)) for i in range(2)]
    pinef = [kit.add("pinef", N.pine(rng, 9.0, far=True))]
    maple = [kit.add("maple0", N.maple(rng, 7.0)), kit.add("maple1", N.maple(rng, 6.0, "leaf_gold"))]
    maplef = [kit.add("maplef0", N.maple(rng, 8.0, far=True)), kit.add("maplef1", N.maple(rng, 8.0, "leaf_gold", far=True)),
              kit.add("maplef2", N.maple(rng, 8.0, "leaf_green", far=True))]
    willow = [kit.add("willow", N.willow(rng, 9.5))]
    willowf = [kit.add("willowf", N.willow(rng, 9.5, far=True))]
    shrubs = [kit.add("shrub0", N.shrub(rng, 1.2)), kit.add("shrub1", N.shrub(rng, 1.0, "leaf_pine")),
              kit.add("shrub2", N.shrub(rng, 0.9, "petal_deep"))]
    bam = kit.add("bamboo", N.bamboo(rng, 9.0))
    log("  trees")

    pag_bodies = []
    crown_meshes = {}
    for k, (x, y, levels, w, roof) in enumerate(PAGODAS):
        key = (levels, round(w), roof)
        if key not in crown_meshes:
            tile = ("tile_teal", "tile_indigo", "tile_charcoal")[roof]
            post = "lacquer" if roof != 2 else "lacquer_deep"
            body, crown, cz, th = A.pagoda(levels, w, w * 0.38, detail=2 if dist(x, y, 20) < 150 else 1, tile=tile, post=post)
            crown_meshes[key] = (kit.add(f"pag{len(pag_bodies)}", body), crown, cz)
            pag_bodies.append(key)
        bi, crown, cz = crown_meshes[key]
        P.add(bi, x, y, C.BANK_Z, 0.0)
        info["crowns"].append({"key": f"pag_{key}", "mb": crown, "home": (x, y, C.BANK_Z + cz), "size": w * 2.0, "near": k})
    log("  pagodas")
    sky_cache = {}
    for k, (x, y, levels, w, style) in enumerate(SKY_PAGODAS):
        key = (levels, round(w), style)
        if key not in sky_cache:
            body, crown, cz, th = A.sky_pagoda(levels, w, w * 0.3, detail=1, tile="tile_indigo" if style == 0 else "tile_teal",
                                               glow="neon_cyan" if style == 0 else "neon_pink")
            sky_cache[key] = (kit.add(f"sky{len(sky_cache)}", body), crown, cz)
        bi, crown, cz = sky_cache[key]
        P.add(bi, x, y, C.BANK_Z)
        info["crowns"].append({"key": f"sky_{key}", "mb": crown, "home": (x, y, C.BANK_Z + cz), "size": w * 2.0, "near": 100 + k})
    for k, (x, y, w, d, rz) in enumerate(HALLS):
        P.add(kit.add(f"hall{k}", A.hall(w, d, 2 if dist(x, y, 5) < 130 else 1, ("tile_charcoal", "tile_teal")[k % 2] if k != 2 else "tile_teal")),
              x, y, C.BANK_Z, rz)
    log("  halls")

    towers = []
    specs = [(18, 9.0, "teal", "pagoda", "tile_teal"), (24, 8.0, "white", "dome", "tile_copper"), (14, 7.0, "red", "pagoda", "tile_charcoal"),
             (30, 9.5, "white", "pagoda", "tile_indigo"), (20, 7.5, "teal", "dome", "tile_gold"), (11, 6.5, "red", "dome", "tile_plum")]
    pine_green = N.shrub(rng, 1.6, far=True)
    pink_bush = N.shrub(rng, 1.4, "petal", far=True)
    for i, (fl, r, kind, crown_kind, tile) in enumerate(specs):
        mb, leaves = A.tower(fl, r, kind, crown_kind, tile)
        for j, q in enumerate(leaves):
            mb.merge(pine_green if j % 3 else pink_bush, loc=q)
        towers.append(kit.add(f"tower{i}", mb))
    log("  towers")

    toro = MB(); A.toro(toro, (0, 0, 0), 1.25); toro = kit.add("toro", toro)
    seat = MB(); A.parasol(seat, (0, 0, 0), 1.7); A.bench(seat, (0.2, -0.3, 0)); A.bench(seat, (1.9, 0.6, 0), 1.3); seat = kit.add("seat", seat)
    nobs = []
    for i, (txt, cl) in enumerate((("お茶", "fabric_red"), ("団子", "fabric_indigo"), ("桜祭り", "fabric_jade"), ("春風", "fabric_yellow"))):
        mb = MB(); A.nobori(mb, (0, 0, 0), txt, cloth=cl, ink="ink" if cl == "fabric_yellow" else "cap_white"); nobs.append(kit.add(f"nob{i}", mb))
    boat = MB(); A.boat(boat, (0, 0, 0)); boat = kit.add("boat", boat)
    st = MB(); A.torii_small(st, (0, 0, 0), 3.4, 4.0); storii = kit.add("storii", st)
    big_torii = MB(); A.torii_small(big_torii, (0, 0, 0), 9.0, 10.5); btorii = kit.add("btorii", big_torii)
    small_pag = []
    for i, (lv, w, tile) in enumerate(((3, 7.5, "tile_teal"), (3, 8.0, "tile_gold"), (5, 7.0, "tile_copper"), (3, 8.5, "tile_indigo"))):
        body, crown, cz, th = A.pagoda(lv, w, w * 0.38, detail=1, tile=tile)
        body.merge(crown, loc=(0, 0, cz))
        small_pag.append(kit.add(f"spag{i}", body))
    small_hall = [kit.add(f"shall{i}", A.hall(w, d, 1, tile)) for i, (w, d, tile) in
                  enumerate(((17.0, 11.0, "tile_teal"), (20.0, 12.0, "tile_gold"), (15.0, 10.0, "tile_copper"), (18.0, 11.0, "tile_charcoal")))]

    # ------------------------------------------------------------ hand placed
    def blocked(x, y, r):
        for x0, x1, y0, y1 in RESERVED:
            if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
                return True
        for px, py, *_ in PAGODAS:
            if abs(x - px) < 10 + r and abs(y - py) < 10 + r:
                return True
        for px, py, _, w, _ in SKY_PAGODAS:
            if (x - px) ** 2 + (y - py) ** 2 < (w * 1.1 + r) ** 2:
                return True
        for px, py, w, d, h, _ in TERRACES:
            if abs(x - px) < w / 2 + 3 + r and abs(y - py) < d / 2 + 3 + r:
                return True
        for x0, x1, y0, y1 in landing_sites():
            if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
                return True
        for px, py, w, d, rz in HALLS:
            ex, ey = (d, w) if abs(math.sin(rz)) > 0.7 else (w, d)
            if abs(x - px) < ex / 2 + 4 + r and abs(y - py) < ey / 2 + 4 + r:
                return True
        return False

    def dry(x, y, r):
        return not any(W.is_water(x + dx, y + dy) for dx in (-r, 0, r) for dy in (-r, 0, r))

    def tree(x, y, kind=None, z=C.BANK_Z, s=None):
        near = dist(x, y, 6) < 120
        kind = kind or rng.choice(["sak", "sak", "sak", "sak", "shi", "pine", "maple", "willow"])
        table = {"sak": (sak, sakf), "shi": (shi, shif), "pine": (pine, pinef), "maple": (maple, maplef), "willow": (willow, willowf)}
        hi, lo = table[kind]
        P.add(int(rng.choice(hi if near else lo)), x, y, z, rng.uniform(0, TAU), s or rng.uniform(0.8, 1.2))

    # main canal promenade: blossom, lanterns, tea seats, banners
    for side in (-1, 1):
        y = -515.0
        k = 0
        while y < 146:
            y += 8.6
            x = side * (19.3 + rng.uniform(-0.6, 0.9))
            torii_near = any(abs(y - ty) < 6 for ty, _ in C.GIANT_TORII)
            bridge_near = any(abs(y - by) < 7 for by in C.BRIDGES_Y)
            market_here = C.MARKET_Y[0] - 5 < y < C.MARKET_Y[1] + 5
            if torii_near or bridge_near or market_here or not dry(x, y, 1.5):
                continue
            k += 1
            tree(x + side * 1.2, y, "willow" if k % 7 == 3 else ("shi" if k % 3 == 0 else "sak"), s=rng.uniform(0.85, 1.1))
            P.add(toro, side * 16.9, y + 4.3, C.BANK_Z, 0.0, 1.0)
            if k % 4 == 1:
                P.add(seat, side * 24.2, y + 4.0, C.BANK_Z, rng.uniform(0, TAU))
            if k % 3 == 2:
                P.add(int(rng.choice(nobs)), side * 25.4, y - 2.0, C.BANK_Z, -side * math.pi / 2)
    for x, y, rz in ((-10.5, -390, 1.6), (10.8, -340, 1.55), (-10.8, -200, 1.62), (11.0, -15, 1.5), (-11.0, 100, 1.57), (10.6, 40, 1.6)):
        P.add(boat, x, y, C.WATER_Z, rz + rng.uniform(-0.05, 0.05), 1.0)
    # senbon torii corridor
    for k in range(52):
        u = k / 51
        x = 118 + 13 * math.sin(u * 5.2)
        y = -42 + 112 * u
        dx = 13 * 5.2 * math.cos(u * 5.2)
        heading = math.atan2(112, dx)
        P.add(storii, x, y, C.BANK_Z, heading - math.pi / 2)
    for side in (-1, 1):
        for y in np.arange(-38, 74, 7.0):
            tree(118 + side * 19 + rng.uniform(-2, 2), float(y), "maple" if side > 0 else "sak")
    # first rows of houses facing the canal
    near_y = []
    for side in (-1, 1):
        for row, xr in enumerate((31.5, 46.0)):
            y = -520.0
            while y < 150:
                y += rng.uniform(10.6, 12.2)
                x = side * (xr + rng.uniform(-0.6, 0.8))
                if blocked(x, y, 4) or not dry(x, y, 5.5):
                    continue
                if row == 1 and rng.random() < 0.18:
                    tree(x, y)
                    continue
                pool = m_hi if dist(x, y, 8) < 125 else m_lo
                pick = int(rng.choice(pool))
                scale = rng.uniform(0.94, 1.06)
                if row == 0 and any(y0 <= y <= y1 for y0, y1, _, _ in C.ROOF_WAVES):
                    bi, roof, eave = split[pool.index(pick)]
                    P.add(bi, x, y, C.BANK_Z, -side * math.pi / 2, scale)
                    info.setdefault("roofs", []).append({"mesh": roof, "x": x, "y": float(y), "z": C.BANK_Z + eave * scale,
                                                         "rz": -side * math.pi / 2, "s": float(scale)})
                else:
                    P.add(pick, x, y, C.BANK_Z, -side * math.pi / 2, scale)
    log("  canal rows")
    terraces(coll, rng, tree)

    # ------------------------------------------------------------ the rest of the city
    def fill(x0, x1, y0, y1, step_x, step_y, far):
        y = y0
        row = 0
        while y < y1:
            row += 1
            x = x0 + (row % 2) * step_x * 0.5
            while x < x1:
                x += step_x
                px, py = x + rng.uniform(-2, 2), y + rng.uniform(-2, 2)
                if abs(px) < 55 and -525 < py < 160:
                    continue
                if far and (-600 < px < 600 and -760 < py < 640):
                    continue
                if blocked(px, py, 5) or not dry(px, py, 6):
                    continue
                if math.hypot(px - 0, py + 0) > 1500:
                    continue
                u = rng.random()
                north = min(1.0, max(0.0, (py - 330) / 500))
                side = min(1.0, max(0.0, (abs(px) - 260) / 380))
                tower_p = 0.0015 + 0.024 * max(north, side)
                if abs(px - 0) < 230 and py > 200:
                    tower_p = 0.0          # keep the sight line to the peak open
                if py < -330:
                    tower_p = 0.0          # nothing tall under the dive
                if u < tower_p:
                    s = rng.uniform(0.6, 1.15)
                    P.add(int(rng.choice(towers)), px, py, C.BANK_Z, rng.uniform(0, TAU), (s, s, s * rng.uniform(0.75, 1.3)))
                elif u < tower_p + 0.018:
                    P.add(int(rng.choice(small_pag)), px, py, C.BANK_Z, 0.0, rng.uniform(0.85, 1.35))
                elif u < tower_p + 0.038:
                    P.add(int(rng.choice(small_hall)), px, py, C.BANK_Z, rng.choice([0.0, math.pi / 2, -math.pi / 2]), rng.uniform(0.85, 1.05))
                elif u < tower_p + 0.048:
                    P.add(btorii, px, py, C.BANK_Z, 0.0, rng.uniform(0.8, 1.2))
                    for dx in (-9, 9):
                        tree(px + dx, py + rng.uniform(2, 6), "maple" if rng.random() < 0.5 else "sak")
                elif u < tower_p + 0.28:
                    for _ in range(int(rng.integers(2, 5))):
                        tree(px + rng.uniform(-6, 6), py + rng.uniform(-6, 6),
                             rng.choice(["sak", "sak", "sak", "shi", "pine", "maple", "willow"]), s=rng.uniform(0.85, 1.35))
                    if rng.random() < 0.6:
                        P.add(int(rng.choice(shrubs)), px + rng.uniform(-6, 6), py + rng.uniform(-6, 6), C.BANK_Z, 0, rng.uniform(1, 2))
                    if rng.random() < 0.1:
                        P.add(bam, px, py, C.BANK_Z, rng.uniform(0, TAU))
                else:
                    pool = m_hi if (not far and dist(px, py, 8) < 95) else m_lo
                    rz = rng.choice([0.0, 0.0, math.pi / 2, -math.pi / 2, math.pi]) + rng.uniform(-0.05, 0.05)
                    P.add(int(rng.choice(pool)), px, py, C.BANK_Z, rz, rng.uniform(0.92, 1.18))
                    if rng.random() < 0.3:
                        tree(px + 6.5, py + rng.uniform(-3, 3), "sak", s=rng.uniform(0.6, 0.95))
            y += step_y

    fill(-600, 600, -760, 640, 12.6, 13.4, False)
    log("  inner blocks")
    fill(-1080, 1080, -980, 1120, 21.0, 22.0, True)
    # blossom lining the outer canals
    for cy in C.CROSS_CANALS:
        for x in np.arange(-560, 560, 9.5):
            for s in (-1, 1):
                px, py = float(x + rng.uniform(-2, 2)), cy + s * (C.SIDE_HALF + 3.2)
                if abs(px) > 28 and dry(px, py, 1.5) and not blocked(px, py, 1) and rng.random() < 0.7:
                    tree(px, py, "sak" if rng.random() < 0.85 else "willow", s=rng.uniform(0.7, 1.0))
    for cx in C.SIDE_CANALS:
        for y in np.arange(-700, 420, 9.5):
            for s in (-1, 1):
                px, py = cx + s * (C.SIDE_HALF + 3.2), float(y + rng.uniform(-2, 2))
                if dry(px, py, 1.5) and not blocked(px, py, 1) and rng.random() < 0.7:
                    tree(px, py, "sak" if rng.random() < 0.8 else "maple", s=rng.uniform(0.7, 1.0))
    for y in np.arange(-640.0, 700.0, 7.5):
        for s in (-1, 1):
            px = C.river_x(y) + s * (C.RIVER_W / 2 + 4.0 + rng.uniform(-1, 2))
            py = float(y + rng.uniform(-2.5, 2.5))
            if dry(px, py, 1.5) and not blocked(px, py, 1) and rng.random() < 0.85:
                tree(px, py, "sak" if rng.random() < 0.7 else ("willow" if rng.random() < 0.5 else "pine"), s=rng.uniform(0.9, 1.4))
    # tree island garden and tea house surroundings
    for k in range(120):
        x, y = rng.uniform(-48, 48), rng.uniform(226, 318)
        if (x ** 2 + (y - C.TREE_POS[1]) ** 2) < 30 ** 2:
            continue
        tree(x, y, rng.choice(["sak", "shi", "pine", "maple"]), s=rng.uniform(0.35, 0.7))
    for x, y, kd in ((-23, 164, "shi"), (23, 166, "sak"), (-27, 182, "pine"), (26, 184, "maple"), (-13, 193, "pine"), (13.5, 193, "maple"),
                     (-33, 156, "sak"), (33, 158, "shi")):
        tree(x, y, kd, s=0.85)
    log(f"  placements {len(P.idx)}")
    import future
    gardens_ = {"sakf": sakf, "pinef": pinef, "maplef": maplef}
    log(f"  cleared {future.make_room(P, gardens_)} placements for the spires and gardens")
    P.scatter("city_static", kit, coll)

    landmarks(coll, rng)
    info["kit"] = kit
    info["tree_idx"] = {"sak": sak, "sakf": sakf, "pine": pine, "maple": maple, "pinef": pinef, "maplef": maplef}
    return info


def market(coll, rng):
    """The lit market street: a tunnel of lantern strings low over the canal, stalls with red awnings on both banks."""
    mb = MB()
    y0, y1 = C.MARKET_Y
    for i, y in enumerate(np.arange(y0, y1 + 0.1, 10.4)):
        if abs(y - 68.0) < 5:
            continue
        for side in (-1, 1):
            mb.lathe([(0.2, C.BANK_Z), (0.13, 11.6)], 10, "lacquer", c=(side * 16.2, y, 0))
            mb.sphere((side * 16.2, y, 11.8), 0.24, 10, 6, "gold")
        mats_ = (("lantern_red", "lantern_white"), ("lantern_white",), ("lantern_red",))[i % 3]
        A.lantern_string(mb, (-16.2, y, 11.4), (16.2, y, 11.4), 17, sag=0.9, r=0.28, mats=mats_, detail=True)
    for side in (-1, 1):
        for k, y in enumerate(np.arange(y0 - 1.0, y1 + 4.0, 6.2)):
            x = side * 20.6
            cloth = ("fabric_red", "fabric_white", "fabric_indigo")[(k + (side > 0)) % 3]
            mb.box((x, y, C.BANK_Z + 0.55), (1.6, 4.4, 1.1), "wood_dark")
            mb.box((x - side * 0.82, y, C.BANK_Z + 1.14), (0.14, 4.5, 0.1), "gold_soft")
            for dy in (-2.2, 2.2):
                mb.beam((x - side * 0.9, y + dy, C.BANK_Z), (x - side * 0.9, y + dy, C.BANK_Z + 3.4), 0.12, 0.12, "wood_dark")
            u = np.linspace(-2.4, 2.4, 25)
            front = np.stack([np.full(25, x - side * 1.5), y + u, C.BANK_Z + 3.05 - 0.16 * np.abs(np.sin(u * 3.3))], axis=1)
            back = np.stack([np.full(25, x + side * 0.7), y + u, np.full(25, C.BANK_Z + 3.9)], axis=1)
            mb.grid(np.stack([front, back], axis=1), cloth, smooth=False)
            mb.box((x + side * 0.85, y, C.BANK_Z + 2.0), (0.06, 4.4, 2.6), "shoji")
            for j in range(9):
                mb.sphere((x - side * 0.3 + rng.uniform(-0.4, 0.4), y - 1.8 + j * 0.45, C.BANK_Z + 1.3), 0.17, 8, 6,
                          ("leaf_gold", "petal_deep", "leaf_maple")[int(rng.integers(3))])
            for dy in (-1.5, 0.0, 1.5):
                A.chochin(mb, (x - side * 1.45, y + dy, C.BANK_Z + 2.55), 0.27, 0.6, "lantern_red" if dy else "lantern_white", True)
    mb.to_object("market", coll)


def terraces(coll, rng, tree):
    """Stone courts above the roofline, each with a great hall, stairs, red rails and blossom."""
    mb = MB()
    for k, (x, y, w, d, h, tile) in enumerate(TERRACES):
        z = C.BANK_Z
        mb.box((x, y, z + h / 2), (w, d, h), "stone_wall")
        mb.box((x, y, z + h + 0.15), (w + 1.4, d + 1.4, 0.3), "stone_plain")
        mb.box((x, y, z + h * 0.55), (w + 0.5, d + 0.5, 0.45), "stone_plain")
        sub_ = MB()
        A.railing(sub_, w + 0.6, d + 0.6, 0, h=1.3, spacing=2.4)
        mb.merge(sub_, loc=(x, y, z + h + 0.3))
        face = 1 if x < 0 else -1
        steps = int(h / 0.45)
        for i in range(steps):
            mb.box((x + face * (w / 2 + 0.55 * (steps - i)), y, z + (i + 0.5) * h / steps), (0.6, 9.0, h / steps + 0.04), "stone_plain")
        for sy in (-4.8, 4.8):
            mb.beam((x + face * (w / 2 + 0.55 * steps), y + sy, z + 1.2), (x + face * w / 2, y + sy, z + h + 1.2), 0.4, 0.4, "lacquer")
        hall = A.hall(w * 0.6, d * 0.46, 2 if k < 4 else 1, tile)
        mb.merge(hall, loc=(x - face * w * 0.08, y, z + h + 0.3), rot=face * math.pi / 2 if d > w * 0.9 else 0.0)
        for i in range(12):
            tx = x + rng.choice([-1, 1]) * (w / 2 - 2.5) if i % 2 else x + rng.uniform(-w / 2 + 3, w / 2 - 3)
            ty = y + rng.uniform(-d / 2 + 3, d / 2 - 3) if i % 2 else y + rng.choice([-1, 1]) * (d / 2 - 2.5)
            tree(tx, ty, rng.choice(["sak", "shi", "pine", "maple"]), z=z + h + 0.3, s=rng.uniform(0.6, 1.0))
        for i in range(10):
            tree(x + rng.uniform(-w / 2 - 9, w / 2 + 9), y + rng.choice([-1, 1]) * (d / 2 + rng.uniform(3, 8)), "sak", s=rng.uniform(0.8, 1.2))
    mb.to_object("terraces", coll)


def landmarks(coll, rng):
    """One-off meshes: lantern strings, maglev guideway, neon signs, lamp masts."""
    mb = MB()
    for y in (-312.0, -229.0, -172.0, -118.0, -66.0, -10.0, 42.0, 96.0, 132.0):
        for side in (-1, 1):
            mb.lathe([(0.3, C.BANK_Z), (0.18, 17.2)], 10, "lacquer", c=(side * 16.3, y, 0))
            mb.sphere((side * 16.3, y, 17.45), 0.34, 12, 8, "gold")
        mats_ = (("lantern_red", "lantern_white"), ("lantern_red",), ("lantern_white", "lantern_red", "lantern_red"))
        A.lantern_string(mb, (-16.3, y, 16.8), (16.3, y, 16.8), 17, sag=2.4, r=0.48, mats=mats_[int(rng.integers(3))],
                         detail=True)
    mb.to_object("lantern_strings", coll)
    market(coll, rng)

    # elevated guideway beside the canal
    g = MB()
    x = 23.0
    ys = np.arange(-620.0, 660.1, 10.0)
    for y0, y1 in zip(ys[:-1], ys[1:]):
        x0, x1 = C.guide_x(y0), C.guide_x(y1)
        g.beam((x0, y0, 11.8), (x1, y1 + 0.02, 11.8), 2.4, 0.6, "white_metal")
        for sx in (-0.62, 0.62):                                # two dark running channels with a gold rail each
            g.beam((x0 + sx, y0, 12.11), (x1 + sx, y1, 12.11), 0.66, 0.03, "iron")
            g.beam((x0 + sx, y0, 12.15), (x1 + sx, y1, 12.15), 0.12, 0.06, "gold_soft")
        for k in range(4):                                      # joints, so it reads as a track from above
            yk = y0 + (y1 - y0) * (k + 0.5) / 4
            xk = x0 + (x1 - x0) * (k + 0.5) / 4
            g.beam((xk - 1.18, yk, 12.13), (xk + 1.18, yk, 12.13), 0.22, 0.03, "lacquer_black")
        for sx in (-1.22, 1.22):
            g.beam((x0 + sx, y0, 11.95), (x1 + sx, y1, 11.95), 0.14, 0.2, "gold_soft")
        g.beam((x0, y0, 11.46), (x1, y1, 11.46), 0.4, 0.08, "neon_cyan")
        if int(round((y0 + 620) / 10)) % 3 == 0:
            g.tube([(x0 + 0.6, y0, C.BANK_Z), (x0 + 0.6, y0, 7.0), (x0, y0, 11.4)], [0.75, 0.55, 0.9], 14, "white_metal")
    g.to_object("guideway", coll)

    n = MB()
    spots = [(-37.5, -296, 16, 1.5708), (37.5, -214, 19, -1.5708), (-38.5, -132, 15, 1.5708), (38.0, -54, 17, -1.5708),
             (-37.0, 26, 20, 1.5708), (38.5, 112, 16, -1.5708), (-52.0, -402, 22, 0.6), (56.0, -470, 20, -0.5),
             (-214.0, 132.5, 46, 0.0), (236.0, 225.0, 52, 0.0)]
    for i, (x, y, z, rz) in enumerate(spots):
        word, col = NEON_WORDS[i % len(NEON_WORDS)]
        A.neon_sign(n, word, (x, y, z), rz, size=2.1 if abs(x) < 60 else 4.2, color=col, vertical=True)
        if abs(x) < 60:
            n.beam((x, y, C.BANK_Z), (x, y, z - 2.2), 0.22, 0.22, "lacquer_black")
    n.to_object("neon_signs", coll)
