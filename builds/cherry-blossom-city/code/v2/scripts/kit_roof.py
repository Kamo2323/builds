"""Curved Japanese tiled roofs: hip / pyramid, gable and hip-and-gable, with real rows of round tiles."""
from __future__ import annotations

import math

import numpy as np

from lib import MB


def _face_fn(face, A, B, H, Lr, lift, p):
    """Return (hw(s), P(along, s)) for one roof face."""
    def z(along, hw, s):
        u = np.clip(np.abs(along) / np.maximum(hw, 1e-4), 0, 1)
        return H * (1 - s) ** p + lift * u ** 3.2 * s ** 2

    if face in ("S", "N"):
        hw = lambda s: Lr + (A - Lr) * s
        sgn = -1.0 if face == "S" else 1.0

        def P(along, s):
            along = np.asarray(along, float)
            s = np.asarray(s, float)
            x = along if face == "S" else -along
            return np.stack(np.broadcast_arrays(x, sgn * B * s, z(along, hw(s), s)), axis=-1)
    else:
        hw = lambda s: B * s
        sgn = 1.0 if face == "E" else -1.0

        def P(along, s):
            along = np.asarray(along, float)
            s = np.asarray(s, float)
            y = along if face == "E" else -along
            return np.stack(np.broadcast_arrays(sgn * (Lr + (A - Lr) * s), y, z(along, hw(s), s)), axis=-1)
    return hw, P


def _tile_row(mb, pts, r, mat, joints, k):
    if joints:
        # each tile is a short half-pipe whose lower end flares a little over the next one
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        L = np.concatenate([[0], np.cumsum(seg)])
        tl = 0.46
        n = max(1, int(round(L[-1] / tl)))
        edges = np.linspace(0, L[-1], n + 1)
        d, rad = [], []
        for i in range(n):
            d += [edges[i] + 0.004, edges[i + 1]]
            rad += [r * 0.94, r * 1.14]
        d = np.array(d)
        path = np.stack([np.interp(d, L, pts[:, j]) for j in range(3)], axis=1)
        mb.tube(path, np.array(rad), k, mat, cap=False, a0=0.0, a1=math.pi, smooth=False)
    else:
        mb.tube(pts, r, k, mat, cap=False, a0=0.0, a1=math.pi, smooth=True)


def face(mb: MB, kind, A, B, H, Lr, lift, p, s0, s1, *, sp, detail, tile, pan, cap, fascia,
         rafters=False, overhang=1.0, rafter="lacquer"):
    hw, P = _face_fn(kind, A, B, H, Lr, lift, p)
    ns = {2: 10, 1: 7, 0: 5}[detail]
    nu = {2: 20, 1: 12, 0: 8}[detail]
    u = np.linspace(-1, 1, nu + 1)
    u = np.sign(u) * np.abs(u) ** 0.85  # a few more columns near the hips
    s = np.linspace(s0, s1, ns + 1)
    grid = P(u[:, None] * hw(s)[None, :], np.broadcast_to(s, (nu + 1, ns + 1)))
    mb.grid(grid, pan, smooth=True)

    out = {"S": (0, -1, 0), "N": (0, 1, 0), "E": (1, 0, 0), "W": (-1, 0, 0)}[kind]
    w1 = float(hw(np.float64(s1)))
    if detail >= 1 and w1 > sp:
        n = max(1, int(2 * w1 / sp))
        xs = -w1 + (np.arange(n) + 0.5) * (2 * w1 / n)
        rt = sp * 0.27
        span = (A - Lr) if kind in ("S", "N") else B
        base = Lr if kind in ("S", "N") else 0.0
        for x in xs:
            a = max(s0, min(s1, (abs(x) - base) / max(span, 1e-4)))
            if s1 - a < 0.04:
                continue
            m = max(3, int((s1 - a) * (14 if detail == 2 else 7)) + 1)
            sv = np.linspace(a, s1, m)
            pts = P(np.full(m, x), sv)
            pts[:, 2] += rt * 0.28
            _tile_row(mb, pts, rt, tile, detail == 2, 5 if detail == 2 else 3)
            if detail == 2:
                c = pts[-1] + np.array(out) * 0.03
                mb.disc(c, out, rt * 1.18, 8, cap)
                mb.disc(c + np.array(out) * 0.012, out, rt * 0.55, 6, tile)
    # eave board under the tiles
    al = np.linspace(-w1, w1, nu + 1)
    top = P(al, np.full(nu + 1, s1))
    low = top - np.array([0, 0, 0.16 if detail else 0.3])
    mb.grid(np.stack([low, top + np.array([0, 0, 0.02])], axis=1) + np.array(out) * 0.015, fascia, smooth=False)
    if rafters and detail == 2:
        span = B if kind in ("S", "N") else (A - Lr)
        s_in = max(s0, 1 - (overhang + 0.3) / max(span, 0.1))
        n = max(1, int(2 * w1 / 0.52))
        xs = -w1 + (np.arange(n) + 0.5) * (2 * w1 / n)
        for x in xs:
            ws = float(hw(np.float64(s_in)))
            if abs(x) > ws + 0.05:
                continue
            a = P(x, s_in) + np.array([0, 0, -0.2])
            b = P(x, s1 - 0.01) + np.array([0, 0, -0.19])
            mb.beam(a, b, 0.11, 0.15, rafter)
            mb.box(b + np.array(out) * 0.025, (0.13, 0.13, 0.15), "cap_white")


def _hips(mb, A, B, H, Lr, lift, p, s0, sp, detail, ridge, gold="gold"):
    r = sp * 0.42
    for sx in (-1, 1):
        for sy in (-1, 1):
            s = np.linspace(max(s0, 0.001), 1.0, 14 if detail == 2 else 8)
            x = sx * (Lr + (A - Lr) * s)
            y = sy * B * s
            z = H * (1 - s) ** p + lift * s ** 2 + r * 0.55
            pts = np.stack([x, y, z], axis=1)
            tip = pts[-1] + np.array([sx * r * 1.1, sy * r * 1.1, r * 1.5])
            path = np.vstack([pts, (pts[-1] + tip) / 2 + [0, 0, -r * 0.35], tip])
            rad = np.r_[np.full(len(pts), r), r * 0.85, r * 0.45]
            mb.tube(path, rad, 7 if detail == 2 else 4, ridge)
            if detail == 2:
                mb.tube(pts + [0, 0, r * 1.05], r * 0.45, 6, ridge)
                e = pts[-1]
                mb.sphere(e + [sx * 0.05, sy * 0.05, r * 0.1], r * 1.25, 8, 5, gold)
                mb.sphere(tip, r * 0.55, 6, 4, gold)


def _ridge(mb, Lr, H, sp, detail, ridge, gold="gold", ornaments=True):
    r = sp * 0.55
    if Lr <= 0.05:
        return
    x = np.linspace(-Lr - r, Lr + r, 9)
    z = H + r * 0.7 + 0.22 * (np.abs(x) / (Lr + r)) ** 3
    path = np.stack([x, np.zeros_like(x), z], axis=1)
    mb.tube(path, r, 8 if detail == 2 else 5, ridge)
    mb.tube(path + [0, 0, r * 1.35], r * 0.6, 6 if detail == 2 else 4, ridge)
    if detail:
        mb.tube(path + [0, 0, r * 0.72], r * 0.3, 5, gold)
    if ornaments and detail:
        hh = max(0.55, sp * 2.3)
        for sx in (-1, 1):
            e = np.array([sx * (Lr + r * 0.6), 0, H + r * 1.6])
            curve = [e, e + [sx * hh * 0.12, 0, hh * 0.5], e + [-sx * hh * 0.05, 0, hh * 0.95],
                     e + [-sx * hh * 0.45, 0, hh * 1.12]]
            mb.tube(curve, [r * 1.2, r * 0.85, r * 0.5, r * 0.12], 7, gold)


def hip(mb: MB, A, B, H, *, loc=(0, 0, 0), rot=0.0, lift=None, p=1.75, sp=0.42, detail=2,
        tile="tile_teal", pan=None, cap="gold", fascia="cap_white", ridge=None, ridge_len=None,
        rafters=True, overhang=1.2, rafter="lacquer", finial=False, s0=0.0):
    """Hip roof over a 2A x 2B eave outline; A==B gives a pyramid."""
    sub = MB()
    Lr = max(0.0, A - B) if ridge_len is None else ridge_len
    lift = 0.13 * min(A, B) if lift is None else lift
    pan = pan or tile
    ridge = ridge or tile
    for k in "SNEW":
        face(sub, k, A, B, H, Lr, lift, p, s0, 1.0, sp=sp, detail=detail, tile=tile, pan=pan, cap=cap,
             fascia=fascia, rafters=rafters, overhang=overhang, rafter=rafter)
    _hips(sub, A, B, H, Lr, lift, p, s0, sp, detail, ridge)
    if s0 == 0.0:
        _ridge(sub, Lr, H, sp, detail, ridge)
    if finial and Lr <= 0.05:
        r = sp
        sub.lathe([(r * 1.4, H), (r * 1.4, H + r), (r * 0.6, H + r * 1.4), (r * 1.0, H + r * 2.1),
                   (r * 0.75, H + r * 2.8), (r * 0.12, H + r * 3.6), (0.01, H + r * 4.4)], 10, "gold")
    mb.merge(sub, loc=loc, rot=rot)
    return Lr, lift


def gable(mb: MB, A, B, H, *, loc=(0, 0, 0), rot=0.0, lift=0.25, p=1.35, sp=0.42, detail=2,
          tile="tile_charcoal", cap="gold_soft", fascia="wood_dark", ridge=None, wall=None, inset=0.55):
    """Gable roof with ridge along X, eaves 2A long, 2B deep. `wall` fills the two gable triangles."""
    sub = MB()
    ridge = ridge or tile
    for kind, sgn in (("S", -1), ("N", 1)):
        nu, ns = (16, 9) if detail == 2 else (10, 6)
        u = np.linspace(-1, 1, nu + 1)
        s = np.linspace(0, 1, ns + 1)
        U, S = np.meshgrid(u, s, indexing="ij")
        Z = H * (1 - S) ** p + lift * np.abs(U) ** 4 * (0.4 + 0.6 * S)
        P = np.stack([U * A, sgn * B * S, Z], axis=-1)
        sub.grid(P, tile, smooth=True)
        if detail >= 1:
            n = max(1, int(2 * A / sp))
            xs = -A + (np.arange(n) + 0.5) * (2 * A / n)
            rt = sp * 0.27
            for x in xs:
                m = 12 if detail == 2 else 6
                sv = np.linspace(0.02, 1, m)
                pts = np.stack([np.full(m, x), sgn * B * sv,
                                H * (1 - sv) ** p + lift * abs(x / A) ** 4 * (0.4 + 0.6 * sv) + rt * 0.3], axis=1)
                _tile_row(sub, pts, rt, tile, detail == 2, 5 if detail == 2 else 3)
                if detail == 2:
                    c = pts[-1] + np.array([0, sgn * 0.03, 0])
                    sub.disc(c, (0, sgn, 0), rt * 1.18, 8, cap)
        al = np.linspace(-A, A, nu + 1)
        top = np.stack([al, np.full(nu + 1, sgn * B), lift * np.abs(al / A) ** 4 + 0.02], axis=1)
        sub.grid(np.stack([top - [0, 0, 0.18], top], axis=1), fascia, smooth=False)
        # barge boards down both gable edges
        for sx in (-1, 1):
            sv = np.linspace(0, 1, 10)
            pts = np.stack([np.full(10, sx * A), sgn * B * sv,
                            H * (1 - sv) ** p + lift * (0.4 + 0.6 * sv) + 0.04], axis=1)
            sub.tube(pts, sp * 0.34, 6, ridge)
            sub.tube(pts - [0, 0, sp * 0.55], sp * 0.16, 4, fascia)
    _ridge(sub, A - 0.1, H, sp, detail, ridge)
    if wall:
        for sx in (-1, 1):
            x = sx * (A - inset)
            sv = np.linspace(0, 1, 8)
            z = H * (1 - sv) ** p
            pts = [(x, -B * s, zz - 0.05) for s, zz in zip(sv[::-1], z[::-1])]
            pts += [(x, B * s, zz - 0.05) for s, zz in zip(sv[1:], z[1:])]
            sub.poly(pts if sx > 0 else pts[::-1], wall)
            if detail == 2:
                sub.disc((x + sx * 0.04, 0, H * 0.55), (sx, 0, 0), min(B * 0.16, 0.45), 16, "gold")
                sub.disc((x + sx * 0.06, 0, H * 0.55), (sx, 0, 0), min(B * 0.1, 0.3), 5, "lacquer")
    mb.merge(sub, loc=loc, rot=rot)


def irimoya(mb: MB, A, B, H, *, loc=(0, 0, 0), rot=0.0, s_t=0.46, p=1.6, lift=None, sp=0.45, detail=2,
            tile="tile_charcoal", cap="gold", fascia="cap_white", wall="plaster_white", rafters=True,
            overhang=1.6, rafter="lacquer"):
    """Hip-and-gable temple roof."""
    sub = MB()
    Lr = max(0.0, A - B * 0.9)
    lift = 0.12 * B if lift is None else lift
    for k in "SNEW":
        face(sub, k, A, B, H, Lr, lift, p, s_t, 1.0, sp=sp, detail=detail, tile=tile, pan=tile, cap=cap,
             fascia=fascia, rafters=rafters, overhang=overhang, rafter=rafter)
    _hips(sub, A, B, H, Lr, lift, p, s_t, sp, detail, tile)
    # upper gable part
    hw = Lr + (A - Lr) * s_t
    z_t = H * (1 - s_t) ** p
    up = MB()
    gable(up, hw + 0.35, B * s_t, H - z_t, lift=0.05, p=1.25, sp=sp, detail=detail, tile=tile, cap=cap,
          fascia="gold", wall=wall, inset=0.7)
    sub.merge(up, loc=(0, 0, z_t + 0.12))
    for sy in (-1, 1):
        al = np.linspace(-hw, hw, 12)
        path = np.stack([al, np.full(12, sy * B * s_t), np.full(12, z_t + 0.2)], axis=1)
        sub.tube(path, sp * 0.4, 6, tile)
    mb.merge(sub, loc=loc, rot=rot)
