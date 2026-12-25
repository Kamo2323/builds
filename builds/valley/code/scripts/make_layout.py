#!/usr/bin/env python3
"""Generate the 1024x1024 flat-color layout map for the lush volcanic fjord valley.

Produces a strictly 8-color, zero-anti-aliasing, top-down north-up layout PNG at:
  - world/assets/raw/01_layout_paint.png
  - world/build-log/01_layout_paint.png (exact copy)

Composition (top-down north-up: u=0 West -> 1 East, v=0 North -> 1 South):
  - Camera stands near south-center on the dark mossy basalt outcrop (u=0.58, v=0.68)
    looking NNE up the dramatic basalt fjord canyon toward an open horizon vista
    (u=0.45..0.62, v=0.0..0.20).
  - Sweeping S-curve braided glacial river flows from NNE down through the center,
    widening around streamlined volcanic gravel bars in the lower-mid foreground
    (u=0.45..0.55, v=0.65..0.85) and exiting SSW.
  - Monumental dark columnar basalt cliffs with interlocking fjord buttresses flank
    both west (u=0.0..0.32) and east (u=0.68..1.0) sides, stepping up through mossy
    alpine terraces to high serrated rocky alpine ridges and arête spurs.
  - Twin sinuous waterfall gullies carve through recessed western (u~0.28, v~0.42)
    and eastern (u~0.76, v~0.36) cliff gorges straight into the main river valley.
  - Subtle organic geothermal mineral vent aprons hug the lower basalt cliff toes.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 1024

# Exact 8-color flat legend (class index -> (name, hex, RGB))
LEGEND: list[tuple[str, str, tuple[int, int, int]]] = [
    ("meadow", "#7FB24D", (0x7F, 0xB2, 0x4D)),     # 0: lush emerald valley floor meadows & wildflower banks
    ("terrace", "#A9B87A", (0xA9, 0xB8, 0x7A)),    # 1: upper grassy alpine terraces & mossy cliff ledges
    ("basalt", "#3B3338", (0x3B, 0x33, 0x38)),     # 2: towering dark columnar basalt fjord cliff walls
    ("ridge", "#8D8F94", (0x8D, 0x8F, 0x94)),      # 3: high serrated rocky alpine ridges behind basalt cliffs
    ("sand", "#E2C487", (0xE2, 0xC4, 0x87)),       # 4: wet dark volcanic sand, gravel bars & foreground shore
    ("vent", "#B5613C", (0xB5, 0x61, 0x3C)),       # 5: subtle mossy geothermal mineral vent pockets
    ("stream", "#57B4E6", (0x57, 0xB4, 0xE6)),     # 6: braided shallow side streams & twin waterfall gullies
    ("river", "#2F78C4", (0x2F, 0x78, 0xC4)),      # 7: deep river channel & main bend
]

CLS_MEADOW = 0
CLS_TERRACE = 1
CLS_BASALT = 2
CLS_RIDGE = 3
CLS_SAND = 4
CLS_VENT = 5
CLS_STREAM = 6
CLS_RIVER = 7


def _value_noise_2d(u: np.ndarray, v: np.ndarray, freq: float, seed: int) -> np.ndarray:
    """Smooth quintic-interpolated 2D value noise in [-1, 1], deterministic by seed."""
    rng = np.random.default_rng(seed)
    n = int(np.ceil(freq)) + 3
    grid = rng.uniform(-1.0, 1.0, size=(n, n)).astype(np.float32)

    x = u * freq
    y = v * freq
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    fx = x - x0
    fy = y - y0

    sx = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    sy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)

    x0c = np.clip(x0, 0, n - 2)
    y0c = np.clip(y0, 0, n - 2)

    v00 = grid[y0c, x0c]
    v10 = grid[y0c, x0c + 1]
    v01 = grid[y0c + 1, x0c]
    v11 = grid[y0c + 1, x0c + 1]

    nx0 = v00 + sx * (v10 - v00)
    nx1 = v01 + sx * (v11 - v01)
    return nx0 + sy * (nx1 - nx0)


def fbm2d(
    u: np.ndarray,
    v: np.ndarray,
    base_freq: float,
    octaves: int = 4,
    lacunarity: float = 2.05,
    gain: float = 0.5,
    seed: int = 101,
) -> np.ndarray:
    """Multi-octave fractional Brownian motion normalized approximately to [-1, 1]."""
    total = np.zeros_like(u, dtype=np.float32)
    amp = 1.0
    freq = base_freq
    norm = 0.0
    for i in range(octaves):
        total += amp * _value_noise_2d(u, v, freq, seed + i * 97)
        norm += amp
        amp *= gain
        freq *= lacunarity
    return total / norm


def ridged_fbm2d(
    u: np.ndarray,
    v: np.ndarray,
    base_freq: float,
    octaves: int = 4,
    seed: int = 503,
) -> np.ndarray:
    """Ridged multifractal noise in [0, 1] for sharp alpine arêtes and serrated crests."""
    total = np.zeros_like(u, dtype=np.float32)
    amp = 1.0
    freq = base_freq
    norm = 0.0
    for i in range(octaves):
        n = 1.0 - np.abs(_value_noise_2d(u, v, freq, seed + i * 113))
        total += amp * (n * n)
        norm += amp
        amp *= 0.52
        freq *= 2.1
    return total / norm


def _catmull_rom_chain(
    points: list[tuple[float, float]], samples_per_seg: int = 10
) -> np.ndarray:
    """Sample a smooth Catmull-Rom polyline through control points [(u, v), ...]."""
    pts = np.asarray(points, dtype=np.float32)
    padded = np.vstack([pts[0:1] * 2.0 - pts[1:2], pts, pts[-1:] * 2.0 - pts[-2:-1]])
    out: list[np.ndarray] = []
    t_vals = np.linspace(0.0, 1.0, samples_per_seg, endpoint=False, dtype=np.float32)[:, None]
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = padded[i], padded[i + 1], padded[i + 2], padded[i + 3]
        t = t_vals
        t2 = t * t
        t3 = t2 * t
        seg = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        out.append(seg)
    out.append(pts[-1:])
    return np.vstack(out)


def dist_to_polyline(
    u: np.ndarray,
    v: np.ndarray,
    poly: np.ndarray,
    widths: np.ndarray | None = None,
    max_band: float | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Fast Euclidean distance from grid (u, v) to polyline with optional band culling."""
    n_seg = len(poly) - 1
    min_d2 = np.full(u.shape, np.inf, dtype=np.float32)
    best_s = np.zeros(u.shape, dtype=np.float32)

    h, w = u.shape
    for i in range(n_seg):
        ax, ay = float(poly[i, 0]), float(poly[i, 1])
        bx, by = float(poly[i + 1, 0]), float(poly[i + 1, 1])

        if max_band is not None:
            x_lo = max(0, int(np.floor((min(ax, bx) - max_band) * w)))
            x_hi = min(w, int(np.ceil((max(ax, bx) + max_band) * w)) + 1)
            y_lo = max(0, int(np.floor((min(ay, by) - max_band) * h)))
            y_hi = min(h, int(np.ceil((max(ay, by) + max_band) * h)) + 1)
            if x_lo >= x_hi or y_lo >= y_hi:
                continue
            us = u[y_lo:y_hi, x_lo:x_hi]
            vs = v[y_lo:y_hi, x_lo:x_hi]
        else:
            y_lo, y_hi, x_lo, x_hi = 0, h, 0, w
            us, vs = u, v

        dx = bx - ax
        dy = by - ay
        len2 = dx * dx + dy * dy + 1e-12
        t = np.clip(((us - ax) * dx + (vs - ay) * dy) / len2, 0.0, 1.0)
        px = ax + t * dx
        py = ay + t * dy
        d2 = (us - px) ** 2 + (vs - py) ** 2

        sub_min = min_d2[y_lo:y_hi, x_lo:x_hi]
        mask = d2 < sub_min
        sub_min[mask] = d2[mask]
        best_s[y_lo:y_hi, x_lo:x_hi][mask] = (i + t[mask]) / n_seg

    dist = np.sqrt(min_d2)
    if widths is not None:
        s_idx = np.clip(best_s * (len(widths) - 1), 0.0, len(widths) - 1)
        w_interp = np.interp(s_idx, np.arange(len(widths), dtype=np.float32), widths).astype(np.float32)
        return dist, dist - w_interp
    return dist, best_s


def _interp_profile(v: np.ndarray, knots_v: list[float], knots_val: list[float]) -> np.ndarray:
    """Smooth cubic profile interpolation along v in [0, 1]."""
    poly = _catmull_rom_chain(list(zip(knots_v, knots_val)), samples_per_seg=16)
    order = np.argsort(poly[:, 0])
    return np.interp(v, poly[order, 0], poly[order, 1]).astype(np.float32)


def _oriented_ellipse_sdf(
    u: np.ndarray,
    v: np.ndarray,
    cu: float,
    cv: float,
    rx: float,
    ry: float,
    angle_deg: float,
) -> np.ndarray:
    """Normalized elliptical distance (<= 1.0 inside)."""
    rad = np.deg2rad(angle_deg)
    ca, sa = float(np.cos(rad)), float(np.sin(rad))
    du = u - cu
    dv = v - cv
    lu = ca * du + sa * dv
    lv = -sa * du + ca * dv
    return np.sqrt((lu / rx) ** 2 + (lv / ry) ** 2).astype(np.float32)


def build_layout() -> np.ndarray:
    """Compose the 1024x1024 class index map using sculptural geological fields."""
    lin = (np.arange(SIZE, dtype=np.float32) + 0.5) / SIZE
    u, v = np.meshgrid(lin, lin)

    # Multi-scale organic warp fields
    w_macro_u = fbm2d(u, v, base_freq=3.2, octaves=4, seed=19)
    w_macro_v = fbm2d(u, v, base_freq=3.2, octaves=4, seed=53)
    w_med_u = fbm2d(u, v, base_freq=8.0, octaves=4, seed=97)
    w_med_v = fbm2d(u, v, base_freq=8.0, octaves=4, seed=149)
    w_fine = fbm2d(u, v, base_freq=18.0, octaves=3, seed=223)
    r_alpine_w = ridged_fbm2d(u, v, base_freq=5.5, octaves=4, seed=317)
    r_alpine_e = ridged_fbm2d(u, v, base_freq=5.5, octaves=4, seed=419)

    # Strong organic domain warp for cliff faces, ledges & rock formations
    uw = u + 0.036 * w_macro_u + 0.014 * w_med_u + 0.005 * w_fine
    vw = v + 0.036 * w_macro_v + 0.014 * w_med_v + 0.005 * w_fine

    # Base: lush emerald valley floor meadows & wildflower banks
    cls = np.full((SIZE, SIZE), CLS_MEADOW, dtype=np.uint8)

    # -------------------------------------------------------------------------
    # 1. Sculpted Interlocking Basalt Fjord Walls, Mossy Terraces & High Ridges
    # -------------------------------------------------------------------------
    # Asymmetric interlocking fjord buttresses + recessed waterfall amphitheaters!
    # Keeps open NNE horizon vista completely clear across u=0.45..0.62, v=0.0..0.20.
    west_toe_base = _interp_profile(
        v,
        [0.00, 0.14, 0.27, 0.41, 0.58, 0.72, 0.86, 1.00],
        # Wide at north mouth -> NW buttress -> recessed W waterfall cove (0.29)
        # -> dramatic mid-west basalt headland (0.35) -> opens toward SSW exit
        [0.32, 0.36, 0.31, 0.28, 0.35, 0.31, 0.27, 0.23],
    )
    east_toe_base = _interp_profile(
        v,
        [0.00, 0.14, 0.25, 0.37, 0.50, 0.66, 0.80, 0.92, 1.00],
        # Wide open NE vista -> NE promontory -> recessed E waterfall gorge (0.74)
        # -> bold mid-east spur (0.67) -> opens behind explorer meadow (0.75) -> SE flank
        [0.72, 0.69, 0.66, 0.74, 0.67, 0.75, 0.74, 0.69, 0.67],
    )

    # Organic sculpted cliff toes with faceted basalt coves and projections
    west_toe = west_toe_base + 0.034 * w_macro_u + 0.015 * w_med_u + 0.005 * w_fine
    east_toe = east_toe_base + 0.034 * w_macro_v + 0.015 * w_med_v + 0.005 * w_fine

    west_wall = west_toe - u
    east_wall = u - east_toe

    # Soft rolling mossy alpine shoulder aprons where the far NNE canyon opens out
    nw_apron = (
        (west_wall <= 0.0)
        & (west_wall > -0.055 * np.clip(1.0 - v / 0.24, 0.0, 1.0) - 0.015 * np.maximum(0.0, w_med_u))
        & (v < 0.22 + 0.04 * w_macro_v)
    )
    ne_apron = (
        (east_wall <= 0.0)
        & (east_wall > -0.055 * np.clip(1.0 - v / 0.22, 0.0, 1.0) - 0.015 * np.maximum(0.0, w_med_v))
        & (v < 0.20 + 0.04 * w_macro_u)
    )
    cls[nw_apron | ne_apron] = CLS_TERRACE

    # Towering dark columnar basalt fjord cliff walls (#3B3338)
    cls[(west_wall > 0.0) | (east_wall > 0.0)] = CLS_BASALT

    # Sculpted upper alpine grassy terraces & mossy cliff shelves (#A9B87A)
    # Use strong organic modulation so terraces swell into hanging alpine bowls
    # and pinch into narrow ledges along steeper cliff faces (never straight bands!)
    w_terrace_lo = 0.088 + 0.042 * w_macro_v + 0.018 * w_med_u
    w_terrace_hi = 0.188 + 0.050 * w_macro_u + 0.024 * r_alpine_w
    e_terrace_lo = 0.088 + 0.042 * w_macro_u + 0.018 * w_med_v
    e_terrace_hi = 0.188 + 0.050 * w_macro_v + 0.024 * r_alpine_e

    cls[(west_wall > w_terrace_lo) & (west_wall <= w_terrace_hi)] = CLS_TERRACE
    cls[(east_wall > e_terrace_lo) & (east_wall <= e_terrace_hi)] = CLS_TERRACE

    # Irregular hanging mossy basalt cliff ledges along steep faces (warped strongly
    # so they look like fractured cliff benches, not ovals)
    hanging_ledges = [
        (0.275, 0.185, 0.036, 0.068, -22.0),
        (0.270, 0.590, 0.042, 0.082, 16.0),
        (0.215, 0.850, 0.038, 0.072, -14.0),
        (0.728, 0.215, 0.038, 0.072, 20.0),
        (0.735, 0.515, 0.040, 0.078, -18.0),
        (0.785, 0.790, 0.042, 0.084, 15.0),
    ]
    for cu, cv, rx, ry, ang in hanging_ledges:
        d = _oriented_ellipse_sdf(uw, vw, cu, cv, rx, ry, ang)
        ledge = (d < 1.0) & ((west_wall > 0.028) | (east_wall > 0.028))
        cls[ledge] = CLS_TERRACE

    # High serrated rocky alpine ridges (#8D8F94) behind the basalt cliffs & terraces:
    # Build jagged branching ridge massifs + radiating arête spurs so the silhouettes
    # look like true alpine mountains rather than uniform side borders!
    west_ridge_field = (
        west_wall
        + 0.095 * r_alpine_w
        + 0.045 * w_macro_v
        + 0.022 * w_med_u
        - 0.205
    )
    east_ridge_field = (
        east_wall
        + 0.095 * r_alpine_e
        + 0.045 * w_macro_u
        + 0.022 * w_med_v
        - 0.205
    )
    cls[(west_ridge_field > 0.0) | (u < 0.075 + 0.035 * r_alpine_w)] = CLS_RIDGE
    cls[(east_ridge_field > 0.0) | (u > 0.925 - 0.035 * r_alpine_e)] = CLS_RIDGE

    # Dramatic high rocky arête spurs jutting organically out across the upper terraces
    # (framing both waterfall cirques and towering behind the mid-valley walls!)
    ridge_spurs = [
        # West mountain spurs
        ([(0.00, 0.07), (0.10, 0.13), (0.19, 0.17), (0.24, 0.20)], [0.052, 0.040, 0.026, 0.014]),
        ([(0.00, 0.28), (0.09, 0.30), (0.17, 0.32)], [0.044, 0.030, 0.015]),
        ([(0.00, 0.50), (0.10, 0.53), (0.18, 0.58), (0.23, 0.62)], [0.056, 0.042, 0.026, 0.014]),
        ([(0.00, 0.80), (0.09, 0.77), (0.16, 0.81)], [0.050, 0.034, 0.016]),
        # East mountain spurs
        ([(1.00, 0.08), (0.90, 0.14), (0.81, 0.19), (0.76, 0.23)], [0.054, 0.040, 0.025, 0.014]),
        ([(1.00, 0.44), (0.89, 0.47), (0.81, 0.50), (0.76, 0.53)], [0.056, 0.040, 0.024, 0.014]),
        ([(1.00, 0.71), (0.91, 0.69), (0.84, 0.72)], [0.048, 0.032, 0.015]),
        ([(1.00, 0.92), (0.90, 0.89), (0.81, 0.92)], [0.050, 0.034, 0.016]),
    ]
    for spur_pts, spur_w in ridge_spurs:
        poly = _catmull_rom_chain(spur_pts, samples_per_seg=8)
        w_arr = np.asarray(spur_w, dtype=np.float32)
        _, sd = dist_to_polyline(uw, vw, poly, widths=w_arr, max_band=0.10)
        cls[sd < 0.0] = CLS_RIDGE

    # Carve organic alpine mossy cirque bowls (#A9B87A) feeding both waterfalls
    # seamlessly connected to the upper terrace shelf (no isolated floating circles)
    cirque_bowls = [
        (0.145, 0.345, 0.068, 0.052, 20.0),  # West upper waterfall cirque
        (0.860, 0.290, 0.068, 0.054, -22.0), # East upper waterfall cirque
    ]
    for cu, cv, rx, ry, ang in cirque_bowls:
        d = _oriented_ellipse_sdf(uw, vw, cu, cv, rx, ry, ang)
        cls[(d < 1.0) & (u > 0.05) & (u < 0.95)] = CLS_TERRACE

    # -------------------------------------------------------------------------
    # 2. Subtle Cliff-Hugging Geothermal Mineral Vent Pockets (#B5613C)
    # -------------------------------------------------------------------------
    # Irregular organic mineral seep aprons hugging the lower basalt cliff toes
    vent_anchors = [
        (0.342, 0.562, 0.028, 0.038, "west"),  # Mid-west basalt buttress toe
        (0.684, 0.512, 0.030, 0.036, "east"),  # Mid-east cliff spur toe
        (0.298, 0.785, 0.025, 0.032, "west"),  # Lower-west cliff cove
        (0.682, 0.236, 0.024, 0.030, "east"),  # Upper-east cliff base
    ]
    for cu, cv, rx, ry, side in vent_anchors:
        d = _oriented_ellipse_sdf(
            u + 0.018 * w_med_u + 0.008 * w_fine,
            v + 0.018 * w_med_v + 0.008 * w_fine,
            cu,
            cv,
            rx,
            ry,
            0.0,
        )
        wall = west_wall if side == "west" else east_wall
        # Organic warped cliff-toe band (no straight clipped edges)
        toe_lo = -0.020 + 0.009 * w_med_u + 0.004 * w_fine
        toe_hi = 0.016 + 0.009 * w_med_v + 0.004 * w_fine
        cls[(d < 1.0) & (wall > toe_lo) & (wall < toe_hi)] = CLS_VENT

    # -------------------------------------------------------------------------
    # 3. Sweeping S-Curve Braided Glacial River, Point Bars & Gravel Islands
    # -------------------------------------------------------------------------
    # Enters NNE (0.555, 0.0) in the open vista (0.45..0.62), bends west near
    # v=0.39, sweeps gracefully past the explorer's rocky headland at (0.58, 0.68),
    # widens around braided dark gravel bars in u=0.45..0.55, v=0.65..0.85, exits SSW.
    main_river_pts = [
        (0.558, -0.02),
        (0.546, 0.08),
        (0.512, 0.18),
        (0.458, 0.29),
        (0.428, 0.39),
        (0.458, 0.49),
        (0.504, 0.58),
        (0.492, 0.67),
        (0.455, 0.76),
        (0.436, 0.85),
        (0.412, 0.93),
        (0.382, 1.02),
    ]
    main_river_poly = _catmull_rom_chain(main_river_pts, samples_per_seg=10)
    main_widths = np.array(
        [0.018, 0.019, 0.021, 0.023, 0.025, 0.026, 0.028, 0.029, 0.026, 0.027, 0.029, 0.031],
        dtype=np.float32,
    )

    ur = u + 0.008 * w_med_u + 0.003 * w_fine
    vr = v + 0.008 * w_med_v + 0.003 * w_fine

    _, sd_main = dist_to_polyline(ur, vr, main_river_poly, widths=main_widths, max_band=0.09)

    # Continuous braided eastern foreground side stream (#57B4E6) splitting cleanly
    # from the main channel at v=0.58, skirting right past the explorer's outcrop
    # (0.58, 0.68) around the central gravel islands, and rejoining cleanly at v=0.90
    braid_east_pts = [
        (0.504, 0.58),
        (0.526, 0.635),
        (0.538, 0.695),
        (0.532, 0.760),
        (0.510, 0.822),
        (0.468, 0.878),
        (0.426, 0.912),
    ]
    braid_east_poly = _catmull_rom_chain(braid_east_pts, samples_per_seg=10)
    braid_east_w = np.array([0.010, 0.012, 0.013, 0.012, 0.011, 0.010, 0.010], dtype=np.float32)
    _, sd_braid_east = dist_to_polyline(ur, vr, braid_east_poly, widths=braid_east_w, max_band=0.06)

    # Clean continuous middle braid connecting main channel (0.468, 0.725) directly
    # into eastern braid (0.528, 0.765) — separates the two foreground gravel islands!
    braid_mid_pts = [
        (0.464, 0.730),
        (0.495, 0.746),
        (0.532, 0.762),
    ]
    braid_mid_poly = _catmull_rom_chain(braid_mid_pts, samples_per_seg=8)
    braid_mid_w = np.array([0.009, 0.009, 0.009], dtype=np.float32)
    _, sd_braid_mid = dist_to_polyline(ur, vr, braid_mid_poly, widths=braid_mid_w, max_band=0.04)

    # Upper NNE braided side thread (continuous loop around an upper gravel bar)
    braid_north_pts = [
        (0.550, 0.04),
        (0.576, 0.11),
        (0.560, 0.18),
        (0.512, 0.23),
    ]
    braid_north_poly = _catmull_rom_chain(braid_north_pts, samples_per_seg=8)
    braid_north_w = np.array([0.007, 0.009, 0.008, 0.007], dtype=np.float32)
    _, sd_braid_north = dist_to_polyline(ur, vr, braid_north_poly, widths=braid_north_w, max_band=0.04)

    # Asymmetric wet volcanic sand, point bars & foreground pebble shore (#E2C487):
    # Deposits naturally on inside curves + the wide foreground braided basin,
    # leaving steeper outside riverbanks meeting lush emerald wildflower meadow directly!
    point_bars = [
        # Broad lower-mid foreground braided gravel & pebble basin (u=0.45..0.56, v=0.65..0.88)
        (0.506, 0.770, 0.068, 0.125, 16.0),
        # Inside of western river bend (east bank point bar)
        (0.476, 0.395, 0.036, 0.068, -10.0),
        # Inside of mid-east bend (west bank point bar)
        (0.456, 0.595, 0.030, 0.056, 14.0),
        # Upper-north braided gravel bar reach
        (0.546, 0.135, 0.032, 0.058, -16.0),
        # Lower SSW west pebble shoal
        (0.402, 0.875, 0.032, 0.065, 18.0),
    ]
    sand_zone = np.zeros((SIZE, SIZE), dtype=bool)
    for cu, cv, rx, ry, ang in point_bars:
        d = _oriented_ellipse_sdf(
            u + 0.012 * w_med_u + 0.004 * w_fine,
            v + 0.012 * w_med_v + 0.004 * w_fine,
            cu,
            cv,
            rx,
            ry,
            ang,
        )
        sand_zone |= d < 1.0

    # Thin intermittent natural shingle margin only where noise favors deposition
    thin_shingle = (sd_main < (0.008 + 0.009 * w_med_u)) & (w_macro_v > -0.25)
    cls[(sand_zone | thin_shingle) & (cls == CLS_MEADOW)] = CLS_SAND

    # Paint shallow braided side streams (#57B4E6)
    cls[(sd_braid_east < 0.0) | (sd_braid_mid < 0.0) | (sd_braid_north < 0.0)] = CLS_STREAM

    # Paint deep glacial river channel (#2F78C4)
    cls[sd_main < 0.0] = CLS_RIVER

    # Sculpt streamlined lenticular dark volcanic gravel bar islands (#E2C487)
    # sitting cleanly BETWEEN the deep channel (#2F78C4) and braided streams (#57B4E6)
    # in the foreground braided reach (u=0.45..0.55, v=0.65..0.85)
    gravel_islands = [
        (0.506, 0.692, 0.017, 0.044, -14.0),  # Upper foreground gravel island
        (0.490, 0.800, 0.018, 0.046, 18.0),   # Lower foreground gravel island
        (0.548, 0.132, 0.013, 0.036, -15.0),  # Far NNE braided gravel island
    ]
    for cu, cv, rx, ry, ang in gravel_islands:
        d = _oriented_ellipse_sdf(
            u + 0.006 * w_fine, v + 0.006 * w_med_v, cu, cv, rx, ry, ang
        )
        cls[d < 1.0] = CLS_SAND

    # Keep the continuous cross-braid slicing cleanly between the two foreground islands
    # without overwriting the deep main river core
    cls[(sd_braid_mid < -0.001) & (cls != CLS_RIVER)] = CLS_STREAM

    # -------------------------------------------------------------------------
    # 4. Sinuous Twin Cliff Waterfall Gullies (#57B4E6) + Alluvial Plunge Fans
    # -------------------------------------------------------------------------
    # Western waterfall gully: winds down upper alpine bowl, plunges through the
    # recessed western basalt gorge at (u~0.28, v~0.42), splashes onto a wet pebble
    # plunge fan at the cliff toe, and meanders into the main river bend!
    west_wf_pts = [
        (0.068, 0.305),
        (0.118, 0.342),
        (0.180, 0.362),
        (0.232, 0.398),
        (0.280, 0.420),  # cliff waterfall plunge
        (0.326, 0.436),  # cliff-base plunge pool
        (0.378, 0.428),
        (0.426, 0.415),  # joins main river bend
    ]
    west_wf_poly = _catmull_rom_chain(west_wf_pts, samples_per_seg=10)
    west_wf_w = np.array([0.006, 0.007, 0.008, 0.010, 0.012, 0.011, 0.009, 0.009], dtype=np.float32)
    _, sd_west_wf = dist_to_polyline(ur, vr, west_wf_poly, widths=west_wf_w, max_band=0.04)

    # Eastern waterfall gully: winds down eastern alpine cirque, drops dramatically
    # down the carved eastern basalt gorge at (u~0.76, v~0.36), fans out onto wet
    # basalt cobbles at the cliff base, and snakes southwest into the main river!
    east_wf_pts = [
        (0.928, 0.252),
        (0.878, 0.288),
        (0.822, 0.312),
        (0.760, 0.360),  # cliff waterfall plunge
        (0.710, 0.395),  # cliff-base plunge pool
        (0.635, 0.415),
        (0.555, 0.455),
        (0.468, 0.482),  # joins main river bend
    ]
    east_wf_poly = _catmull_rom_chain(east_wf_pts, samples_per_seg=10)
    east_wf_w = np.array([0.006, 0.007, 0.008, 0.012, 0.011, 0.009, 0.009, 0.009], dtype=np.float32)
    _, sd_east_wf = dist_to_polyline(ur, vr, east_wf_poly, widths=east_wf_w, max_band=0.04)

    # Organic alluvial cobble/pebble plunge fans right at the toes of both waterfalls
    west_fan = (
        _oriented_ellipse_sdf(
            u + 0.010 * w_med_u, v + 0.010 * w_med_v, 0.332, 0.434, 0.026, 0.022, 10.0
        )
        < 1.0
    )
    east_fan = (
        _oriented_ellipse_sdf(
            u + 0.010 * w_med_u, v + 0.010 * w_med_v, 0.700, 0.396, 0.028, 0.024, -22.0
        )
        < 1.0
    )
    cls[(west_fan | east_fan) & (cls == CLS_MEADOW)] = CLS_SAND

    # Paint crisp waterfall gullies & feeder streams (preserve deep river core)
    cls[((sd_west_wf < 0.0) | (sd_east_wf < 0.0)) & (cls != CLS_RIVER)] = CLS_STREAM

    # -------------------------------------------------------------------------
    # 5. Prominent Sculpted Basalt Rocky Outcrop at (u=0.58, v=0.68)
    # -------------------------------------------------------------------------
    # Natural angular fractured basalt headland jutting WNW into the eastern edge
    # of the river bend, bordered by wet volcanic shingle along its water-facing
    # west/southwest shoreline and backed directly to the E/SE by lush emerald meadow!
    outcrop_poly = _catmull_rom_chain(
        [(0.548, 0.672), (0.576, 0.678), (0.604, 0.688), (0.620, 0.700)],
        samples_per_seg=8,
    )
    outcrop_w = np.array([0.016, 0.025, 0.024, 0.016], dtype=np.float32)
    _, sd_outcrop = dist_to_polyline(
        u + 0.011 * w_med_u + 0.005 * w_fine,
        v + 0.011 * w_med_v + 0.005 * w_fine,
        outcrop_poly,
        widths=outcrop_w,
        max_band=0.07,
    )
    # Wet pebble shoreline naturally wrapping the water-facing west/southwest flank
    outcrop_shore = _oriented_ellipse_sdf(
        u + 0.010 * w_med_u + 0.004 * w_fine,
        v + 0.010 * w_med_v + 0.004 * w_fine,
        0.562,
        0.684,
        0.032,
        0.030,
        -16.0,
    )
    cls[(outcrop_shore < 1.0) & (cls == CLS_MEADOW)] = CLS_SAND
    # Cohesive fractured dark mossy basalt headland body (#3B3338)
    outcrop_mask = sd_outcrop < 0.0
    cls[outcrop_mask] = CLS_BASALT

    # Organic mossy terrace shoulder (#A9B87A) blending SE off the basalt outcrop
    moss_shoulder = _oriented_ellipse_sdf(
        u + 0.012 * w_med_u + 0.005 * w_fine,
        v + 0.012 * w_med_v + 0.005 * w_fine,
        0.614,
        0.696,
        0.022,
        0.017,
        24.0,
    )
    cls[(moss_shoulder < 1.0) & (cls != CLS_STREAM) & (cls != CLS_RIVER)] = CLS_TERRACE

    return cls


def render_rgb(cls: np.ndarray) -> np.ndarray:
    """Map integer class grid strictly onto the 8 exact RGB palette colors."""
    lut = np.array([rgb for _, _, rgb in LEGEND], dtype=np.uint8)
    return lut[cls]


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    world_root = script_dir.parent
    raw_out = world_root / "assets" / "raw" / "01_layout_paint.png"
    log_out = world_root / "build-log" / "01_layout_paint.png"

    raw_out.parent.mkdir(parents=True, exist_ok=True)
    log_out.parent.mkdir(parents=True, exist_ok=True)

    cls = build_layout()
    rgb = render_rgb(cls)

    # Strict validation: exactly the 8 legend colors, zero blended/anti-aliased pixels
    unique_colors = {tuple(int(c) for c in row) for row in np.unique(rgb.reshape(-1, 3), axis=0)}
    expected_colors = {rgb_val for _, _, rgb_val in LEGEND}
    if unique_colors != expected_colors:
        missing = expected_colors - unique_colors
        extra = unique_colors - expected_colors
        raise RuntimeError(f"Palette mismatch! missing={missing}, extra={extra}")

    img = Image.fromarray(rgb, mode="RGB")
    img.save(raw_out, format="PNG", optimize=True)
    shutil.copy2(raw_out, log_out)

    total_px = SIZE * SIZE
    print(f"Saved layout map: {raw_out} ({img.size[0]}x{img.size[1]}, {raw_out.stat().st_size:,} bytes)")
    print(f"Copied to build-log: {log_out}")
    print(f"Verified exact flat palette: {len(unique_colors)} / {len(expected_colors)} colors (0 blended pixels)")
    print("Class coverage:")
    for idx, (name, hex_code, _) in enumerate(LEGEND):
        cnt = int(np.sum(cls == idx))
        pct = 100.0 * cnt / total_px
        print(f"  [{idx}] {name:<8s} {hex_code}  {pct:5.2f}%  ({cnt:,} px)")


if __name__ == "__main__":
    main()
