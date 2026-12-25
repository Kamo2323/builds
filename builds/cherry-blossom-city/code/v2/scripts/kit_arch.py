"""Buildings and street things: pagodas, townhouses, towers, temple halls, torii, bridges, lanterns, signs."""
from __future__ import annotations

import math

import bpy
import numpy as np

import config as C
import kit_roof as R
from lib import MB, TAU, rotz

FONTS = C.ASSETS / "fonts"
_font_cache: dict[str, bpy.types.VectorFont] = {}
_text_cache: dict[tuple, tuple] = {}


# ---------------------------------------------------------------- lettering
def text_mb(text, size, mat, font="ShipporiMincho-ExtraBold.ttf", extrude=0.02, vertical=False, spacing=1.08):
    """Japanese lettering as real geometry, centred, standing in the XZ plane, facing -Y."""
    key = (text, size, font, extrude, vertical, spacing)
    if key not in _text_cache:
        if font not in _font_cache:
            _font_cache[font] = bpy.data.fonts.load(str(FONTS / font))
        chars = list(text) if vertical else [text]
        verts, tris, off = [], [], 0
        for i, ch in enumerate(chars):
            cu = bpy.data.curves.new("t", "FONT")
            cu.body = ch
            cu.font = _font_cache[font]
            cu.size = size
            cu.align_x = "CENTER"
            cu.align_y = "CENTER"
            cu.extrude = extrude
            cu.resolution_u = 4
            ob = bpy.data.objects.new("t", cu)
            bpy.context.scene.collection.objects.link(ob)
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            me.calc_loop_triangles()
            v = np.zeros(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            v = v.reshape(-1, 3)
            t = np.zeros(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", t)
            dz = -(i - (len(chars) - 1) / 2) * size * spacing
            v = np.stack([v[:, 0], -v[:, 2], v[:, 1] + dz], axis=1)
            verts.append(v)
            tris.append(t.reshape(-1, 3) + off)
            off += len(v)
            bpy.data.objects.remove(ob)
            bpy.data.curves.remove(cu)
            bpy.data.meshes.remove(me)
        _text_cache[key] = (np.concatenate(verts), np.concatenate(tris))
    v, t = _text_cache[key]
    return MB().add(v, t, mat)


def signboard(mb, text, loc, rot=0.0, size=0.5, vertical=True, board="wood_dark", ink="gold", frame="gold_soft",
              font="ShipporiMincho-ExtraBold.ttf"):
    n = len(text)
    w, h = (size * 1.45, size * 1.1 * n + size * 0.5) if vertical else (size * 1.1 * n + size * 0.6, size * 1.5)
    sub = MB()
    sub.box((0, 0, 0), (w, 0.12, h), board)
    for sx in (-1, 1):
        sub.box((sx * w / 2, -0.01, 0), (size * 0.09, 0.15, h + size * 0.09), frame)
    for sz in (-1, 1):
        sub.box((0, -0.01, sz * h / 2), (w + size * 0.09, 0.15, size * 0.09), frame)
    sub.merge(text_mb(text, size, ink, font, 0.018, vertical), loc=(0, -0.075, 0))
    mb.merge(sub, loc=loc, rot=rot)
    return w, h


def neon_sign(mb, text, loc, rot=0.0, size=1.2, color="neon_pink", vertical=True, font="ZenMaruGothic-Bold.ttf"):
    n = len(text)
    w, h = (size * 1.5, size * 1.12 * n + size * 0.5) if vertical else (size * 1.12 * n + size * 0.6, size * 1.6)
    sub = MB()
    sub.box((0, 0.05, 0), (w, 0.14, h), "lacquer_black")
    for sx in (-1, 1):
        sub.box((sx * w / 2, -0.04, 0), (size * 0.06, 0.06, h), color)
    for sz in (-1, 1):
        sub.box((0, -0.04, sz * h / 2), (w, 0.06, size * 0.06), color)
    sub.merge(text_mb(text, size, color, font, 0.03, vertical), loc=(0, -0.05, 0))
    mb.merge(sub, loc=loc, rot=rot)


# ---------------------------------------------------------------- lanterns and small things
def chochin(mb, loc, r=0.35, h=0.8, mat="lantern_red", detail=True, text=None, ribs=False):
    x, y, z = loc
    seg = 28 if ribs else (14 if detail else 8)
    if ribs:
        for i in range(1, 9):
            u = i / 9
            mb.torus((x, y, z - h / 2 + h * u), r * (0.62 + 0.38 * math.sin(math.pi * u) ** 0.6), r * 0.016, seg, 4,
                     "lacquer" if mat == "lantern_red" else "wood_mid")
    prof = []
    for i in range(9):
        t = i / 8
        rr = r * (0.62 + 0.38 * math.sin(math.pi * t) ** 0.6)
        prof.append((rr, z - h / 2 + h * t))
    mb.lathe(prof, seg, mat, c=(x, y, 0))
    for zz in (z - h / 2 - h * 0.05, z + h / 2 + h * 0.05):
        mb.lathe([(r * 0.66, zz - h * 0.055), (r * 0.66, zz + h * 0.055)], seg, "lacquer_black", c=(x, y, 0))
        mb.disc((x, y, zz - h * 0.055), (0, 0, -1), r * 0.66, seg, "lacquer_black")
        mb.disc((x, y, zz + h * 0.055), (0, 0, 1), r * 0.66, seg, "gold_soft")
    if detail:
        mb.beam((x, y, z - h / 2 - h * 0.1), (x, y, z - h / 2 - h * 0.42), r * 0.1, r * 0.1, "gold_soft")
    if text:
        mb.merge(text_mb(text, r * (1.2 if ribs else 0.85), "ink", "ShipporiMincho-ExtraBold.ttf", 0.008, True),
                 loc=(x, y - r * 1.02, z))


def lantern_string(mb, p0, p1, n, sag=1.0, r=0.32, mats=("lantern_red",), detail=True):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = np.linspace(0, 1, 24)
    pts = p0[None] + (p1 - p0)[None] * t[:, None]
    pts[:, 2] -= sag * 4 * t * (1 - t)
    mb.tube(pts, 0.025, 4, "lacquer_black", cap=False)
    for i in range(n):
        u = (i + 0.5) / n
        q = p0 + (p1 - p0) * u
        q[2] -= sag * 4 * u * (1 - u) + r * 1.45
        chochin(mb, q, r, r * 2.2, mats[i % len(mats)], detail)
        mb.beam(q + [0, 0, r * 1.2], q + [0, 0, r * 1.46], 0.03, 0.03, "lacquer_black")


def toro(mb, loc, s=1.0):
    """Stone garden lantern."""
    x, y, z = loc
    sub = MB()
    sub.lathe([(0.55, 0), (0.55, 0.18), (0.36, 0.3), (0.19, 0.42), (0.17, 1.15), (0.3, 1.28)], 8, "stone_plain", smooth=False)
    sub.lathe([(0.45, 1.28), (0.45, 1.42)], 6, "stone_plain", smooth=False)
    sub.disc((0, 0, 1.42), (0, 0, 1), 0.45, 6, "stone_plain")
    for i in range(6):
        a = TAU * i / 6
        sub.box((0.3 * math.cos(a), 0.3 * math.sin(a), 1.64), (0.07, 0.07, 0.42), "stone_plain", rot=a)
    sub.lathe([(0.22, 1.45), (0.22, 1.83)], 6, "light_warm")
    sub.lathe([(0.4, 1.85), (0.66, 1.9), (0.62, 2.0), (0.22, 2.3), (0.1, 2.34), (0.14, 2.45), (0.02, 2.66)], 6, "stone_plain", smooth=False)
    mb.merge(sub, loc=loc, scale=s)


def parasol(mb, loc, r=1.5, mat="parasol_red"):
    x, y, z = loc
    n = 24
    mb.beam((x, y, z), (x, y, z + 2.45), 0.07, 0.07, "wood_dark")
    apex = np.array([x, y, z + 2.55])
    for i in range(n):
        a0, a1 = TAU * i / n, TAU * (i + 1) / n
        p0 = np.array([x + r * math.cos(a0), y + r * math.sin(a0), z + 2.05])
        p1 = np.array([x + r * math.cos(a1), y + r * math.sin(a1), z + 2.05])
        m0 = (apex + p0) / 2 + [0, 0, 0.09]
        m1 = (apex + p1) / 2 + [0, 0, 0.09]
        mb.poly([apex, m0, m1], mat)
        mb.poly([m0, p0, p1, m1], mat)
        mb.beam(apex - [0, 0, 0.04], p0 - [0, 0, 0.02], 0.018, 0.018, "wood_mid")
    mb.lathe([(0.09, z + 2.52), (0.05, z + 2.68), (0.01, z + 2.75)], 8, "lacquer_black", c=(x, y, 0))


def bench(mb, loc, rot=0.0):
    sub = MB()
    sub.box((0, 0, 0.45), (2.2, 0.7, 0.08), "fabric_red")
    sub.box((0, 0, 0.38), (2.26, 0.76, 0.07), "wood_dark")
    for sx in (-0.95, 0.95):
        sub.box((sx, 0, 0.19), (0.1, 0.6, 0.38), "wood_dark")
    mb.merge(sub, loc=loc, rot=rot)


def nobori(mb, loc, text, rot=0.0, cloth="fabric_red", ink="cap_white", h=4.2):
    sub = MB()
    sub.beam((-0.52, 0, 0), (-0.52, 0, h + 0.25), 0.07, 0.07, "lacquer_black")
    sub.beam((-0.52, 0, h + 0.12), (0.46, 0, h + 0.12), 0.05, 0.05, "lacquer_black")
    u = np.linspace(0, 1, 8)
    v = np.linspace(0, 1, 20)
    U, V = np.meshgrid(u, v, indexing="ij")
    P = np.stack([-0.48 + 0.92 * U, 0.05 * np.sin(V * 7 + U * 3) * (0.3 + U), 0.55 + (h - 0.5) * V], axis=-1)
    sub.grid(P, cloth)
    sz = min(0.62, (h - 1.0) / max(1, len(text)) / 1.12)
    sub.merge(text_mb(text, sz, ink, "ZenMaruGothic-Bold.ttf", 0.004, True), loc=(-0.02, -0.1, 0.55 + (h - 0.5) / 2))
    mb.merge(sub, loc=loc, rot=rot)


def boat(mb, loc, rot=0.0, s=1.0):
    """Low wooden pleasure boat with a tiled cabin and a row of red lanterns."""
    sub = MB()
    u = np.linspace(-1, 1, 24)
    w = 1.35 * np.clip(1 - np.abs(u) ** 3.0, 0.02, 1)
    sheer = 0.62 + 0.75 * np.abs(u) ** 4
    x = u * 5.2
    rows = [(1.0, 1.0), (0.93, 0.35), (0.62, 0.0)]
    for sgn in (-1, 1):
        P = np.stack([np.stack([x, sgn * w * wf, -0.12 + (sheer + 0.12) * zf], axis=1) for wf, zf in rows], axis=1)
        sub.grid(P, "wood_dark", flip=sgn < 0)
        sub.tube(P[:, 0], 0.07, 6, "lacquer")
    deck = np.stack([np.stack([x, -w * 0.92, sheer * 0.55], axis=1), np.stack([x, w * 0.92, sheer * 0.55], axis=1)], axis=1)
    sub.grid(deck, "wood_mid")
    for px in (-2.1, -0.7, 0.7, 2.1):
        for py in (-0.85, 0.85):
            sub.beam((px, py, 0.35), (px, py, 1.85), 0.08, 0.08, "lacquer")
    R.hip(sub, 2.9, 1.35, 0.55, loc=(0, 0, 1.85), sp=0.3, detail=1, tile="tile_charcoal", fascia="gold", rafters=False)
    for px in np.linspace(-2.45, 2.45, 8):
        for py in (-1.22, 1.22):
            chochin(sub, (px, py, 1.62), 0.14, 0.3, "lantern_red", False)
    mb.merge(sub, loc=loc, rot=rot, scale=s)


# ---------------------------------------------------------------- balconies, brackets, spires
def railing(mb, w, d, z, h=0.95, mat="lacquer", cap="gold", spacing=1.1, sides="SNEW"):
    hw, hd = w / 2, d / 2
    runs = {"S": ((-hw, -hd), (hw, -hd)), "E": ((hw, -hd), (hw, hd)), "N": ((hw, hd), (-hw, hd)), "W": ((-hw, hd), (-hw, -hd))}
    for k in sides:
        a, b = runs[k]
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        n = max(1, int(round(L / spacing)))
        for i in range(n + 1):
            p = a + (b - a) * i / n
            mb.box((p[0], p[1], z + h * 0.5), (0.11, 0.11, h), mat)
            if i in (0, n):
                mb.lathe([(0.1, z + h), (0.075, z + h + 0.07), (0.12, z + h + 0.17), (0.085, z + h + 0.27), (0.01, z + h + 0.36)],
                         8, cap, c=(p[0], p[1], 0))
        for zz, t in ((h, 0.09), (h * 0.62, 0.06), (0.1, 0.09)):
            mb.beam((a[0], a[1], z + zz), (b[0], b[1], z + zz), t, t, mat)


def brackets(mb, w, d, z, n=4, s=1.0, mat="lacquer"):
    """Stepped bracket clusters under the eaves."""
    hw, hd = w / 2, d / 2
    sides = [((0, -1), np.array([[-hw, -hd], [hw, -hd]])), ((1, 0), np.array([[hw, -hd], [hw, hd]])),
             ((0, 1), np.array([[hw, hd], [-hw, hd]])), ((-1, 0), np.array([[-hw, hd], [-hw, -hd]]))]
    for (ox, oy), (a, b) in sides:
        along = (b - a) / np.linalg.norm(b - a)
        for i in range(n):
            p = a + (b - a) * i / n
            for lvl in range(3):
                out = 0.16 * s * (lvl + 1)
                span = (0.34 + 0.22 * lvl) * s
                q = np.array([p[0] + ox * out * 0.6, p[1] + oy * out * 0.6, z + lvl * 0.19 * s])
                sx = span if abs(along[0]) > 0.5 else out + 0.16 * s
                sy = span if abs(along[1]) > 0.5 else out + 0.16 * s
                mb.box(q, (sx, sy, 0.11 * s), mat)
                for e in (-1, 1):
                    c = q + np.array([along[0] * e * span * 0.42, along[1] * e * span * 0.42, 0.095 * s])
                    mb.box(c, (0.14 * s, 0.14 * s, 0.09 * s), "cap_white")


def sorin(mb, z, s=1.0, loc=(0, 0)):
    """The gold spire: stepped base, bowl, nine rings, flame blades and jewel."""
    x, y = loc
    sub = MB()
    sub.box((0, 0, 0.3), (1.5, 1.5, 0.6), "gold_soft")
    sub.lathe([(0.75, 0.6), (0.72, 0.95), (0.45, 1.25), (0.16, 1.35), (0.55, 1.55), (0.14, 1.7)], 16, "gold")
    sub.beam((0, 0, 1.6), (0, 0, 9.6), 0.16, 0.16, "gold")
    for i in range(9):
        zz = 2.1 + i * 0.55
        r = 0.72 - i * 0.035
        sub.torus((0, 0, zz), r, 0.085, 20, 6, "gold")
        for k in range(4):
            a = TAU * k / 4
            sub.beam((0, 0, zz), (r * math.cos(a), r * math.sin(a), zz), 0.05, 0.05, "gold")
            sub.sphere((r * math.cos(a), r * math.sin(a), zz - 0.14), 0.07, 6, 4, "gold")
    for k in range(4):
        a = TAU * k / 4
        d = np.array([math.cos(a), math.sin(a), 0])
        pts = [d * 0.08 + [0, 0, 7.2], d * 0.75 + [0, 0, 7.55], d * 0.4 + [0, 0, 7.9], d * 0.85 + [0, 0, 8.3],
               d * 0.25 + [0, 0, 8.55], d * 0.5 + [0, 0, 9.0], d * 0.08 + [0, 0, 8.9]]
        sub.poly(pts, "gold")
    sub.sphere((0, 0, 9.6), 0.3, 12, 8, "gold")
    sub.lathe([(0.26, 9.95), (0.3, 10.15), (0.18, 10.45), (0.02, 10.85)], 12, "gold")
    mb.merge(sub, loc=(x, y, z), scale=s)
    return 10.85 * s


# ---------------------------------------------------------------- pagodas
def pagoda_tier(mb, z, w, h, detail=2, tile="tile_teal", post="lacquer", wall="plaster_white", top=False,
                overhang=None, sp=0.42, balcony=True):
    hw = w / 2
    over = w * 0.34 + 0.7 if overhang is None else overhang
    # core
    mb.box((0, 0, z + h / 2), (w - 0.2, w - 0.2, h), wall)
    n = 3
    for i in range(n + 1):
        t = -hw + w * i / n
        for x, y in ((t, -hw), (t, hw), (-hw, t), (hw, t)):
            mb.lathe([(0.17, z), (0.17, z + h)], 10 if detail == 2 else 6, post, c=(x, y, 0))
    for zz, th in ((z + 0.12, 0.24), (z + h * 0.72, 0.16), (z + h - 0.1, 0.22)):
        for x, y, sx, sy in ((0, -hw, w, th), (0, hw, w, th), (-hw, 0, th, w), (hw, 0, th, w)):
            mb.box((x, y, zz), (sx + 0.1, sy + 0.1, th), post)
    # doors and lattice windows with light behind
    for ang in range(4):
        sub = MB()
        ww = w / 3 - 0.45
        sub.box((0, -hw - 0.02, z + h * 0.4), (ww, 0.06, h * 0.6), "window_glow")
        if detail >= 1:
            for k in range(6):
                sub.box((-ww / 2 + ww * (k + 0.5) / 6, -hw - 0.07, z + h * 0.4), (0.055, 0.05, h * 0.6), "lacquer_deep")
            for zz in (0.22, 0.4, 0.58):
                sub.box((0, -hw - 0.075, z + h * zz), (ww, 0.05, 0.055), "lacquer_deep")
            sub.box((0, -hw - 0.1, z + h * 0.73), (ww + 0.22, 0.09, 0.09), "gold_soft")
        for side in (-1, 1):
            cx = side * w / 3
            sub.box((cx, -hw - 0.02, z + h * 0.45), (ww * 0.78, 0.05, h * 0.3), "window_glow")
            if detail >= 1:
                for k in range(5):
                    sub.box((cx - ww * 0.39 + ww * 0.78 * (k + 0.5) / 5, -hw - 0.06, z + h * 0.45), (0.05, 0.05, h * 0.3), "wood_dark")
                for e in (-1, 1):
                    sub.box((cx, -hw - 0.07, z + h * 0.45 + e * h * 0.155), (ww * 0.84, 0.07, 0.07), "lacquer")
        mb.merge(sub, rot=ang * math.pi / 2)
    if balcony and detail >= 1:
        bw = w + 1.5
        mb.box((0, 0, z - 0.09), (bw, bw, 0.16), "wood_dark")
        mb.box((0, 0, z - 0.2), (bw - 0.3, bw - 0.3, 0.1), post)
        railing(mb, bw - 0.14, bw - 0.14, z, h=0.8, mat=post, spacing=1.0 if detail == 2 else 1.6)
    if detail == 2:
        brackets(mb, w, w, z + h - 0.02, n=4, s=1.0, mat=post)
    else:
        mb.box((0, 0, z + h + 0.2), (w + 0.6, w + 0.6, 0.4), post)
    A = hw + over
    rise = A * (0.62 if top else 0.42)
    R.hip(mb, A, A, rise, loc=(0, 0, z + h + 0.42), detail=detail, tile=tile, sp=sp, overhang=over,
          rafters=detail == 2, lift=A * 0.13, p=1.7 if not top else 1.55)
    # wind bells at the four corners
    if detail == 2:
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = np.array([sx * (A + 0.12), sy * (A + 0.12), z + h + 0.42 + A * 0.13])
                mb.beam(q, q - [0, 0, 0.34], 0.025, 0.025, "bronze")
                mb.lathe([(0.15, -0.62), (0.13, -0.5), (0.1, -0.4), (0.02, -0.33)], 8, "gold", c=q)
    return rise


def pagoda(levels=5, w=9.0, h=3.4, detail=2, tile="tile_teal", post="lacquer", wall="plaster_white",
           top_levels=2, plinth=True):
    """Returns (body, crown, crown_z, total_height). The crown (upper floors and spire) can land separately."""
    body, crown = MB(), MB()
    z = 0.0
    if plinth:
        pw = w + 4.2
        body.box((0, 0, 0.6), (pw, pw, 1.2), "stone_wall")
        body.box((0, 0, 1.27), (pw + 0.3, pw + 0.3, 0.14), "stone_plain")
        railing(body, pw - 0.1, pw - 0.1, 1.34, h=0.9, spacing=1.2)
        for k in range(5):
            body.box((0, -pw / 2 - 0.2 - 0.36 * k, 1.2 - 0.26 * k - 0.13), (3.2, 0.42, 0.26), "stone_plain")
        z = 1.34
    cz = None
    wi = w
    for i in range(levels):
        is_top = i >= levels - top_levels
        if is_top and cz is None:
            cz = z
        tgt = crown if is_top else body
        zz = z - (cz if is_top else 0.0)
        over = wi * 0.34 + 0.8
        pagoda_tier(tgt, zz, wi, h, detail, tile, post, wall, top=i == levels - 1, overhang=over,
                    balcony=i > 0, sp=0.42 if detail == 2 else 0.6)
        A = wi / 2 + over
        rise = A * (0.62 if i == levels - 1 else 0.42)
        if i == levels - 1:
            z += h + 0.42 + rise
        else:
            z += h + 0.42 + rise * 0.56
        wi *= 0.89
    hs = sorin(crown, z - cz - 0.25, s=w / 9.0)
    return body, crown, cz, z + hs - 0.25


def pagoda_floors(w=12.0, h=3.4, levels=5, tile="tile_teal", post="lacquer", wall="plaster_white"):
    """The same pagoda as separate floors, so they can land one at a time. Returns ([(mb, base z)], plinth mb)."""
    plinth = MB()
    pw = w + 4.2
    plinth.box((0, 0, 0.6), (pw, pw, 1.2), "stone_wall")
    plinth.box((0, 0, 1.27), (pw + 0.3, pw + 0.3, 0.14), "stone_plain")
    railing(plinth, pw - 0.1, pw - 0.1, 1.34, h=0.9, spacing=1.2)
    for k in range(5):
        plinth.box((0, -pw / 2 - 0.2 - 0.36 * k, 1.2 - 0.26 * k - 0.13), (3.2, 0.42, 0.26), "stone_plain")
    floors, z, wi = [], 1.34, w
    for i in range(levels):
        mb = MB()
        over = wi * 0.34 + 0.8
        pagoda_tier(mb, 0.0, wi, h, 2, tile, post, wall, top=i == levels - 1, overhang=over, balcony=i > 0, sp=0.42)
        a = wi / 2 + over
        rise = a * (0.62 if i == levels - 1 else 0.42)
        if i == levels - 1:
            sorin(mb, h + 0.42 + rise - 0.25, s=w / 9.0)
        floors.append((mb, z, a))
        z += h + 0.42 + rise * 0.56
        wi *= 0.89
    return floors, plinth


def sky_pagoda(levels=11, w=15.0, h=4.6, detail=2, top_levels=3, tile="tile_indigo", glow="neon_cyan"):
    """A future pagoda: glass floors, gold ribs, lit bands, floating rings."""
    body, crown = MB(), MB()
    body.lathe([(w * 0.95, 0), (w * 0.95, 3.0), (w * 0.85, 3.4), (w * 0.62, 5.0)], 8, "stone_wall", smooth=False, rot=math.pi / 8)
    body.disc((0, 0, 5.0), (0, 0, 1), w * 0.62, 8, "stone_plain")
    z, cz, wi = 5.0, None, w
    for i in range(levels):
        is_top = i >= levels - top_levels
        if is_top and cz is None:
            cz = z
        tgt = crown if is_top else body
        zz = z - (cz if is_top else 0.0)
        r = wi * 0.5
        tgt.lathe([(r, zz), (r, zz + h)], 8, "tower_glass_white" if i % 2 == 0 else "tower_glass_teal", smooth=False, rot=math.pi / 8)
        for k in range(8):
            a = TAU * k / 8 + math.pi / 8
            tgt.beam((r * math.cos(a), r * math.sin(a), zz), (r * math.cos(a), r * math.sin(a), zz + h), 0.36, 0.36, "gold")
        tgt.lathe([(r + 0.25, zz + 0.05), (r + 0.25, zz + 0.3)], 8, "gold_soft", smooth=False, rot=math.pi / 8)
        tgt.lathe([(r + 0.12, zz + h - 0.55), (r + 0.12, zz + h - 0.3)], 8, glow, smooth=False, rot=math.pi / 8)
        over = wi * 0.2 + 1.2
        A = r + over
        rise = A * (0.6 if i == levels - 1 else 0.3)
        R.hip(tgt, A, A, rise, loc=(0, 0, zz + h), detail=min(detail, 2 if wi > 9 else 1), tile=tile,
              sp=0.62, lift=A * 0.14, rafters=False, fascia="gold")
        z += h + (rise if i == levels - 1 else rise * 0.34)
        wi *= 0.935
    hs = sorin(crown, z - cz - 0.4, s=w / 8.0)
    return body, crown, cz, z + hs - 0.4


def tower(floors=14, r=7.0, kind="teal", crown="pagoda", tile="tile_teal", seg=16, fh=3.2, band_every=5):
    """A mid-rise garden tower: glass drum, roof skirts, planted balconies."""
    mb = MB()
    mat = f"tower_glass_{kind}"
    z = 0.0
    mb.lathe([(r * 1.5, 0), (r * 1.5, 4.0)], 8, "stone_wall", smooth=False)
    R.hip(mb, r * 1.85, r * 1.85, r * 0.55, loc=(0, 0, 4.0), detail=1, tile=tile, sp=0.7, rafters=False, fascia="gold")
    z = 4.6
    rr = r
    leaves = []
    for i in range(floors):
        mb.lathe([(rr, z), (rr, z + fh)], seg, mat, smooth=False)
        mb.lathe([(rr + 0.55, z), (rr + 0.55, z + 0.22)], seg, "cap_white", smooth=False)
        mb.disc((0, 0, z + 0.22), (0, 0, 1), rr + 0.55, seg, "wood_mid")
        if i % 3 == 1:
            a = i * 2.4
            leaves.append((rr * math.cos(a) * 1.05, rr * math.sin(a) * 1.05, z + 0.3))
        z += fh
        if band_every and (i + 1) % band_every == 0 and i < floors - 1:
            A = rr + 1.9
            R.hip(mb, A, A, A * 0.34, loc=(0, 0, z), detail=1, tile=tile, sp=0.65, rafters=False, fascia="gold")
            z += A * 0.12
            rr *= 0.9
    if crown == "pagoda":
        A = rr + 2.2
        R.hip(mb, A, A, A * 0.7, loc=(0, 0, z), detail=1, tile=tile, sp=0.6, rafters=False, fascia="gold")
        z += A * 0.7
        z += sorin(mb, z - 0.4, s=r / 9.0)
    else:
        prof = [(rr * math.cos(t), z + rr * 0.85 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)]
        mb.lathe(prof, seg, tile)
        for k in range(seg):
            a = TAU * k / seg
            mb.tube([(pr * math.cos(a), pr * math.sin(a), pz) for pr, pz in prof], 0.16, 4, "gold", cap=False)
        z += rr * 0.85
        mb.lathe([(0.7, z), (0.9, z + 0.8), (0.25, z + 1.6), (0.08, z + 7.0), (0.01, z + 8.0)], 10, "gold")
    return mb, leaves


def hall(w=26.0, d=16.0, detail=2, tile="tile_charcoal", tiers=1):
    """Temple hall: stone base, red colonnade, great hip-and-gable roof."""
    mb = MB()
    mb.box((0, 0, 0.9), (w + 5, d + 5, 1.8), "stone_wall")
    mb.box((0, 0, 1.86), (w + 5.4, d + 5.4, 0.14), "stone_plain")
    railing(mb, w + 4.8, d + 4.8, 1.93, spacing=1.4)
    z = 1.93
    hw, hd = w / 2, d / 2
    mb.box((0, 0, z + 2.6), (w - 2.4, d - 2.4, 5.2), "plaster_white")
    nx, ny = max(3, int(w / 3.6)), max(2, int(d / 3.6))
    cols = [(-hw + w * i / nx, s * hd) for i in range(nx + 1) for s in (-1, 1)]
    cols += [(s * hw, -hd + d * j / ny) for j in range(1, ny) for s in (-1, 1)]
    for x, y in cols:
        mb.lathe([(0.34, z), (0.3, z + 5.2)], 14, "lacquer", c=(x, y, 0))
        mb.lathe([(0.42, z), (0.42, z + 0.25)], 14, "bronze", c=(x, y, 0))
    for sy in (-1, 1):
        for i in range(nx):
            cx = -hw + w * (i + 0.5) / nx
            yy = sy * (d / 2 - 1.18)
            mb.box((cx, yy, z + 2.2), (w / nx * 0.62, 0.1, 4.0), "window_glow")
            for k in range(7):
                mb.box((cx - w / nx * 0.31 + w / nx * 0.62 * (k + 0.5) / 7, yy + sy * 0.07, z + 2.2), (0.07, 0.07, 4.0), "wood_dark")
            for zz in (0.6, 2.2, 3.4):
                mb.box((cx, yy + sy * 0.08, z + zz), (w / nx * 0.62, 0.07, 0.07), "wood_dark")
    for zz in (4.7, 5.15):
        mb.box((0, -hd, z + zz), (w + 0.6, 0.28, 0.28), "lacquer")
        mb.box((0, hd, z + zz), (w + 0.6, 0.28, 0.28), "lacquer")
        mb.box((-hw, 0, z + zz), (0.28, d + 0.6, 0.28), "lacquer")
        mb.box((hw, 0, z + zz), (0.28, d + 0.6, 0.28), "lacquer")
    if detail == 2:
        brackets(mb, w, d, z + 5.3, n=8, s=1.3)
    R.irimoya(mb, hw + 3.4, hd + 3.4, d * 0.52, loc=(0, 0, z + 5.85), detail=detail, tile=tile, sp=0.55, overhang=3.4)
    for i in range(nx):
        chochin(mb, (-hw + w * (i + 0.5) / nx, -hd - 0.3, z + 3.7), 0.45, 1.0, "lantern_red" if i % 2 else "lantern_white", detail == 2)
    return mb


# ---------------------------------------------------------------- townhouses
SHOPS = ["茶屋", "桜餅", "花屋", "和菓子", "硝子", "提灯", "書房", "甘味処", "団子", "香", "折紙", "風鈴", "抹茶", "陶器"]
NOREN_TEXT = ["茶", "桜", "花", "和", "福", "夢", "光", "風", "月", "雅"]


def machiya(rng, w=8.0, d=9.0, detail=2, floors=2, split=False):
    """Two or three storey wooden townhouse. Front faces -Y, base at z=0. split returns (house, its roof, eave height)."""
    mb = MB()
    wall = rng.choice(["plaster_white", "plaster_white", "plaster_ochre", "plaster_indigo", "plaster_rose", "plaster_jade"])
    tile = rng.choice(["tile_charcoal", "tile_indigo", "tile_teal", "tile_teal", "tile_copper", "tile_copper", "tile_plum", "tile_red", "tile_indigo"])
    noren = rng.choice(["fabric_red", "fabric_indigo", "fabric_jade", "fabric_yellow", "fabric_white"])
    hw, hd = w / 2, d / 2
    g = 3.1
    mb.box((0, 0, 0.14), (w + 0.5, d + 0.5, 0.28), "stone_plain")
    mb.box((0, 0.25, g / 2 + 0.2), (w - 0.1, d - 0.55, g), "wood_dark")
    for x in (-hw, -hw * 0.28, hw * 0.28, hw):
        mb.box((x, -hd + 0.1, g / 2 + 0.25), (0.18, 0.18, g), "wood_mid")
    # lattice bays each side of a lit doorway
    for cx in (-hw * 0.64, hw * 0.64):
        bw = hw * 0.72 - 0.2
        mb.box((cx, -hd + 0.24, 1.75), (bw, 0.04, 2.3), "shoji")
        n = int(bw / (0.14 if detail == 2 else 0.3))
        xs = cx - bw / 2 + (np.arange(n) + 0.5) * bw / n
        mb.boxes(np.stack([xs, np.full(n, -hd + 0.12), np.full(n, 1.75)], axis=1), (0.05, 0.06, 2.3), "wood_mid")
        for zz in (0.6, 1.75, 2.9):
            mb.box((cx, -hd + 0.09, zz), (bw + 0.1, 0.07, 0.09), "wood_mid")
    dw = hw * 0.56 - 0.2
    mb.box((0, -hd + 0.26, 1.5), (dw, 0.05, 2.5), "shoji")
    # noren curtain: three or four panels with a character
    npan = 3
    for i in range(npan):
        x0 = -dw / 2 + dw * i / npan + 0.025
        x1 = -dw / 2 + dw * (i + 1) / npan - 0.025
        u = np.linspace(x0, x1, 5)
        v = np.linspace(0, 1, 7)
        U, V = np.meshgrid(u, v, indexing="ij")
        P = np.stack([U, -hd - 0.02 - 0.09 * V * np.sin(i * 2.1 + U * 5), 2.95 - 1.0 * V], axis=-1)
        mb.grid(P, noren)
    mb.box((0, -hd - 0.02, 2.99), (dw + 0.2, 0.1, 0.1), "wood_dark")
    ink = "ink" if noren in ("fabric_white", "fabric_yellow") else "cap_white"
    mb.merge(text_mb(rng.choice(NOREN_TEXT), min(0.7, dw / 3.4), ink, extrude=0.005), loc=(0, -hd - 0.16, 2.45))
    for sx in (-1, 1):
        chochin(mb, (sx * (dw / 2 + 0.36), -hd - 0.3, 2.45), 0.24, 0.56,
                rng.choice(["lantern_red", "lantern_white"]), detail == 2)
    # pent roof over the shop front
    R.gable(mb, hw + 0.25, 1.15, 0.55, loc=(0, -hd + 0.05, g + 0.25), detail=1 if detail < 2 else 2, tile=tile, sp=0.34, lift=0.08)
    z = g + 0.55
    for f in range(floors - 1):
        uh = 2.6
        mb.box((0, 0.1, z + uh / 2), (w - 0.2, d - 0.5, uh), wall)
        for x in (-hw + 0.1, hw - 0.1):
            mb.box((x, -hd + 0.34, z + uh / 2), (0.2, 0.2, uh), "wood_dark")
        mb.box((0, -hd + 0.34, z + uh - 0.08), (w - 0.1, 0.22, 0.18), "wood_dark")
        nwin = 2 if w < 9 else 3
        for i in range(nwin):
            cx = -hw + w * (i + 0.5) / nwin
            ww = w / nwin * 0.6
            mb.box((cx, -hd + 0.33, z + 1.35), (ww, 0.06, 1.4), "shoji")
            for k in range(5):
                mb.box((cx - ww / 2 + ww * k / 4, -hd + 0.28, z + 1.35), (0.05, 0.05, 1.45), "wood_dark")
            for zz in (0.65, 1.35, 2.05):
                mb.box((cx, -hd + 0.27, z + zz), (ww + 0.06, 0.05, 0.05), "wood_dark")
        if rng.random() < 0.75 and f == 0:
            mb.box((0, -hd + 0.02, z + 0.04), (w - 0.1, 0.8, 0.1), "wood_mid")
            sub = MB()
            railing(sub, w - 0.2, 0.7, 0, h=0.75, mat=rng.choice(["wood_dark", "lacquer"]), spacing=0.7, sides="SEW")
            mb.merge(sub, loc=(0, -hd + 0.02, z + 0.08))
        # side windows
        for sx in (-1, 1):
            for yy in (-d * 0.18, d * 0.22):
                mb.box((sx * (hw - 0.09), yy, z + 1.4), (0.06, 1.1, 1.1), "window_glow")
                for k in range(4):
                    mb.box((sx * (hw - 0.04), yy - 0.55 + 1.1 * k / 3, z + 1.4), (0.05, 0.05, 1.15), "wood_dark")
        z += uh
    roof = MB() if split else mb
    R.gable(roof, hw + 0.45, hd + 0.55, d * 0.27, loc=(0, 0, 0 if split else z), detail=1 if detail < 2 else 2, tile=tile,
            sp=0.4, wall=wall, inset=0.55, lift=0.14)
    if split:                                   # a ceiling, so an open house never shows its inside
        mb.box((0, 0.1, z - 0.04), (w - 0.25, d - 0.55, 0.08), "wood_dark")
    if rng.random() < 0.8:
        txt = rng.choice(SHOPS)
        side = rng.choice([-1, 1])
        signboard(mb, txt, (side * (hw - 0.45), -hd - 0.62, 4.9), size=min(0.5, 1.7 / len(txt)), vertical=True,
                  board=rng.choice(["wood_dark", "lacquer_black", "wood_hinoki", "lacquer_deep"]),
                  ink="gold" if True else "ink")
    return (mb, roof, z) if split else mb


# ---------------------------------------------------------------- torii
def torii_parts(span=36.0, height=46.0, plaque="花の都", detail=2):
    """Myojin torii as a list of (name, MB, centre) so it can fly together. Origin at ground centre."""
    r = height * 0.043
    parts = []

    def part(name, mb, c):
        parts.append((name, mb, np.array(c, float)))

    hw = span / 2
    nseg = 5
    top = height * 0.86
    for side in (-1, 1):
        for i in range(nseg):
            z0, z1 = top * i / nseg, top * (i + 1) / nseg
            x0 = side * (hw - (z0 / top) * span * 0.03)
            x1 = side * (hw - (z1 / top) * span * 0.03)
            c = ((x0 + x1) / 2, 0, (z0 + z1) / 2)
            m = MB()
            m.tube([(x0 - c[0], 0, z0 - c[2] + 0.02), (x1 - c[0], 0, z1 - c[2] - 0.02)], r * (1 - 0.04 * i), 28, "lacquer")
            m.torus((x1 - c[0], 0, z1 - c[2] - 0.12), r * (1 - 0.04 * i) * 1.02, r * 0.07, 28, 6, "gold")
            if i == 0:
                m.lathe([(r * 1.75, -c[2]), (r * 1.75, -c[2] + r * 0.5), (r * 1.45, -c[2] + r * 0.7)], 24, "stone_plain", c=(x0 - c[0], 0, 0))
                m.lathe([(r * 1.13, -c[2] + r * 0.5), (r * 1.11, -c[2] + r * 1.25)], 28, "lacquer_black", c=(x0 - c[0], 0, 0))
                m.torus((x0 - c[0], 0, -c[2] + r * 1.27), r * 1.12, r * 0.08, 28, 6, "gold")
            part(f"col{side}{i}", m, c)
    # nuki: the through tie beam, in two halves, with wedges
    zn = height * 0.69
    for side in (-1, 1):
        c = (side * span * 0.3, 0, zn)
        m = MB()
        m.box((0, 0, 0), (span * 0.6, r * 1.1, r * 1.5), "lacquer")
        m.box((side * span * 0.3, 0, 0), (r * 0.35, r * 1.25, r * 1.65), "gold")
        for wx in (hw - 1.4 * r, hw + 1.4 * r):
            m.box((side * wx - c[0], 0, r * 0.95), (r * 0.55, r * 1.3, r * 0.45), "lacquer_black")
        part(f"nuki{side}", m, c)

    def curve(x0, x1, z, sag, n=14):
        x = np.linspace(x0, x1, n)
        return x, z + sag * (np.abs(x) / (hw * 1.36)) ** 3.2

    zs, zk = height * 0.87, height * 0.93
    for side in (-1, 1):
        x, z = curve(0, side * hw * 1.26, zs, height * 0.035)
        c = (side * hw * 0.63, 0, zs + 1)
        m = MB()
        for i in range(len(x) - 1):
            m.beam((x[i] - c[0], 0, z[i] - c[2]), (x[i + 1] - c[0] + side * 0.05, 0, z[i + 1] - c[2]), r * 1.45, r * 1.15, "lacquer")
        part(f"shimaki{side}", m, c)
        x, z = curve(0, side * hw * 1.38, zk, height * 0.058)
        c2 = (side * hw * 0.69, 0, zk + 1)
        m = MB()
        for i in range(len(x) - 1):
            a = (x[i] - c2[0], 0, z[i] - c2[2])
            b = (x[i + 1] - c2[0] + side * 0.05, 0, z[i + 1] - c2[2])
            m.beam(a, b, r * 1.9, r * 1.25, "lacquer_black")
            m.beam((a[0], 0, a[2] + r * 0.78), (b[0], 0, b[2] + r * 0.78), r * 2.25, r * 0.34, "tile_charcoal")
        m.box((x[-1] - c2[0], 0, z[-1] - c2[2]), (r * 0.3, r * 2.0, r * 1.35), "gold")
        part(f"kasagi{side}", m, c2)
    # plaque between nuki and shimaki
    c = (0, 0, (zn + zs) / 2)
    m = MB()
    ph = (zs - zn) * 0.92
    pw = span * 0.16
    m.box((0, 0, 0), (pw, r * 0.55, ph), "lacquer_black")
    for sx in (-1, 1):
        m.box((sx * pw / 2, 0, 0), (r * 0.22, r * 0.8, ph + r * 0.2), "gold")
    for sz in (-1, 1):
        m.box((0, 0, sz * ph / 2), (pw + r * 0.2, r * 0.8, r * 0.22), "gold")
    size = min(pw * 0.62, ph * 0.86 / (len(plaque) * 1.08))
    for side in (-1, 1):
        m.merge(text_mb(plaque, size, "gold", "YujiSyuku-Regular.ttf", 0.06, True),
                loc=(0, side * r * 0.3, 0), rot=0.0 if side < 0 else math.pi)
    part("plaque", m, c)
    return parts


def torii_small(mb, loc, span=3.0, height=3.6, rot=0.0):
    sub = MB()
    hw = span / 2
    r = height * 0.05
    for s in (-1, 1):
        sub.tube([(s * hw, 0, 0), (s * hw * 0.96, 0, height * 0.9)], r, 10, "lacquer")
        sub.tube([(s * hw, 0, 0), (s * hw * 0.995, 0, height * 0.1)], r * 1.2, 10, "lacquer_black")
    sub.box((0, 0, height * 0.72), (span * 1.16, r * 1.2, r * 1.7), "lacquer")
    x = np.linspace(-hw * 1.34, hw * 1.34, 9)
    z = height * 0.91 + height * 0.06 * (np.abs(x) / (hw * 1.34)) ** 3
    for i in range(8):
        sub.beam((x[i], 0, z[i]), (x[i + 1], 0, z[i + 1]), r * 2.0, r * 1.3, "lacquer")
        sub.beam((x[i], 0, z[i] + r), (x[i + 1], 0, z[i + 1] + r), r * 2.3, r * 0.7, "lacquer_black")
    sub.box((0, 0, height * 0.81), (r * 1.8, r * 1.4, height * 0.14), "lacquer_black")
    mb.merge(sub, loc=loc, rot=rot)


# ---------------------------------------------------------------- bridges
def bridge_parts(span=36.0, width=7.5, rise=6.6, nseg=10, z_base=C.BANK_Z):
    """Vermilion arched bridge crossing the canal along X, as segments that can snap together."""
    hs = span / 2

    def zf(x):
        return z_base + rise * np.cos(np.clip(x / hs, -1, 1) * math.pi / 2) ** 1.0

    parts = []
    xs = np.linspace(-hs, hs, nseg + 1)
    for i in range(nseg):
        x0, x1 = xs[i], xs[i + 1]
        cx = (x0 + x1) / 2
        c = np.array([cx, 0, zf(cx)])
        m = MB()
        sub_x = np.linspace(x0, x1, 5)
        z = zf(sub_x)
        for k in range(4):
            a = np.array([sub_x[k], 0, z[k]]) - c
            b = np.array([sub_x[k + 1], 0, z[k + 1]]) - c
            m.beam(a, b, width, 0.28, "wood_mid", up=(0, 0, 1))
            for y in (-width / 2 + 0.3, 0.0, width / 2 - 0.3):
                m.beam(a + [0, y, -0.42], b + [0, y, -0.42], 0.42, 0.55, "lacquer")
            for y in (-width / 2, width / 2):
                m.beam(a + [0, y, -0.05], b + [0, y, -0.05], 0.22, 0.42, "lacquer_deep")
                for zz, th in ((1.25, 0.17), (0.72, 0.1)):
                    m.beam(a + [0, y, zz], b + [0, y, zz], th, th, "lacquer")
        # the underside is what the flight sees: gold ribs, painted panels and a row of hanging lanterns
        for k in (1, 3):
            q = np.array([sub_x[k], 0, z[k]]) - c
            m.box(q + [0, 0, -0.62], (0.16, width - 0.3, 0.16), "gold")
            for y in (-width / 2 + 0.75, -1.3, 1.3, width / 2 - 0.75):
                drop = q + [0, y, -1.45]
                m.beam(q + [0, y, -0.65], drop + [0, 0, 0.36], 0.025, 0.025, "lacquer_black")
                chochin(m, drop, 0.27, 0.6, "lantern_red" if (i + k) % 3 else "lantern_white", True)
        mid = np.array([sub_x[2], 0, z[2]]) - c
        for y in (-width / 4, width / 4):
            m.box(mid + [0, y, -0.17], ((x1 - x0) * 0.62, width / 2 - 1.1, 0.04), "tile_gold" if i % 2 else "plaster_jade")
        for y in (-width / 2, width / 2):
            for k in (0, 2):
                p = np.array([sub_x[k], y, z[k]]) - c
                m.box(p + [0, 0, 0.68], (0.2, 0.2, 1.36), "lacquer")
                m.lathe([(0.17, 1.36), (0.12, 1.46), (0.2, 1.6), (0.14, 1.74), (0.01, 1.9)], 10, "gold", c=p)
            chochin(m, (sub_x[2], y * 1.06, z[2] - cx * 0 - c[2] - 0.35), 0.2, 0.46, "lantern_white", False)
        # white gusset blocks and crossbeams under the deck
        m.box(np.array([cx, 0, zf(cx) - 0.75]) - c, (0.3, width - 0.4, 0.26), "lacquer_deep")
        for y in (-width / 2 - 0.02, width / 2 + 0.02):
            m.box(np.array([cx, y, zf(cx) - 0.05]) - c, (0.26, 0.06, 0.26), "gold")
        parts.append((f"deck{i}", m, c))
    for sx in (-1, 1):
        m = MB()
        base = np.array([sx * (hs + 0.3), 0, z_base])
        m.box((0, 0, -1.3), (1.6, width + 0.8, 3.0), "stone_wall")
        for y in (-width / 2, width / 2):
            m.box((0, y, 1.0), (0.55, 0.55, 1.7), "lacquer")
            m.lathe([(0.36, 1.85), (0.3, 2.0), (0.45, 2.3), (0.3, 2.55), (0.01, 2.8)], 14, "gold", c=(0, y, 0))
        parts.append((f"abut{sx}", m, base))
    return parts
