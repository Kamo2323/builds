#!/usr/bin/env python3
"""
Upgraded 6-view TSDF 3D prop reconstruction pipeline for the exoplanet valley world.
Steps:

  1. Slice 3x2 canonical sheet (FRONT, RIGHT, BACK / LEFT, FL+30, BR+30) + smart
     alpha / uniform-border chroma matting + 6px border color dilation (zero fringe).
  2. Uniform bounding-extent normalization across all 6 views (handles tall humanoids,
     thin splayed tripods, AND wide crates with zero clipping) + iterative 2D visual-hull
     silhouette registration (dx_v, dy_v) to eliminate asymmetric profile shift!
  3. Decode C1-filleted Hilbert RGB depth (NEAREST + 3x3 median) & 9-anchor OpenGL normals;
     run opposing-silhouette visual-hull affine depth calibration (a_v, b_v) +
     orthographic Red-Black SOR Screened-Poisson normal-depth refinement.
  4. Volumetric reconstruction on 192^3-224^3 voxel grid:
     - 6-view orthographic visual hull intersection
     - Depth-surface weighted TSDF carving (cos(theta)^2 weight)
     - Keep largest connected component (strips floating debris)
     - Optional --articulated mode: front/back silhouette gap cut + 1.2-voxel exact-EDT
       morphological opening so EVA explorer arms and legs stay cleanly separated.
  5. Marching cubes (watertight zero-padded SDF) + 6-pass Taubin smoothing + watertight
     quadric decimation (fast_simplification + manifold hole repair) + smooth normals.
  6. xatlas UV unwrapping (with clean box-projection fallback) + confidence-weighted
     (pow(max(0, dot(viewDir, wn)), 2.5)) multi-view PBR baking:
     - Gently Retinex-delighted albedo (delightStrength = 0.30)
     - Tangent-space detail normal map
     - Packed glTF ORM (R=AO, G=Roughness, B=Metalness) with physical clamping
     - Hierarchical push-pull image-pyramid UV seam dilation.
  7. Scale to --height-m, ground bottom cleanly at y = 0, export watertight binary
     glTF 2.0 (.glb) via trimesh, and write world/build-log/07_prop_<name>_sheet.png.
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import trimesh
from PIL import Image
from scipy import ndimage, sparse
from skimage.measure import marching_cubes

try:
    import xatlas  # type: ignore

    HAS_XATLAS = True
except ImportError:
    HAS_XATLAS = False

try:
    import fast_simplification  # type: ignore

    HAS_FAST_SIMP = True
except ImportError:
    HAS_FAST_SIMP = False

SCRIPT_DIR = Path(__file__).resolve().parent
WORLD_DIR = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from make_build_log_strips import render_mesh_turntable, render_prop_diagnostic_sheet


# ---------------------------------------------------------------------------
# Canonical 6 Orthographic View Cameras (3x2 grid)
# ---------------------------------------------------------------------------
# Note: in camera_basis(az, el), F = [sin(az)cos(el), sin(el), cos(az)cos(el)]
# and R = cross([0,1,0], F) = [cos(az)cos(el), 0, -sin(az)cos(el)], so
# dot(+Z_front, R) = -sin(az). Therefore:
#   az = -90 deg -> dot(+Z, R) = +1 -> subject faces SCREEN-RIGHT (camera at -X)
#   az = +90 deg -> dot(+Z, R) = -1 -> subject faces SCREEN-LEFT  (camera at +X)
# Cardinal RIGHT/LEFT sign and elevated 3/4 poses are also auto-verified against
# the actual 3x2 sheet so generative turnaround flips can never swap views.
CANONICAL_VIEWS: List[Tuple[str, float, float, bool]] = [
    ("FRONT", 0.0, 0.0, True),
    ("RIGHT", -90.0, 0.0, True),
    ("BACK", 180.0, 0.0, True),
    ("LEFT", 90.0, 0.0, True),
    ("FRONT_34_ELEV", 35.0, 30.0, False),
    ("BACK_34_ELEV", 145.0, 30.0, False),
]

CAM_DIST_OBJ = 1.65  # Orthographic reference camera plane distance in normalized object units


def camera_basis(az_deg: float, el_deg: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Right-handed orthographic camera basis (R=right, U=up, F=toward camera) in object space (+Y up, +Z front).
    Matches OpenGL 9-anchor normal convention: N_world = nx*R + ny*U + nz*F.
    """
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    ca, sa = math.cos(az), math.sin(az)
    ce, se = math.cos(el), math.sin(el)
    F = np.array([sa * ce, se, ca * ce], dtype=np.float32)
    F /= np.linalg.norm(F)
    world_up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    R = np.cross(world_up, F)
    r_len = float(np.linalg.norm(R))
    if r_len < 1e-6:
        R = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    else:
        R /= r_len
    U = np.cross(F, R)
    U /= np.linalg.norm(U)
    return R, U, F


# ---------------------------------------------------------------------------
# C1-Filleted Hilbert RGB Depth Codec (matching Google NB3 / Potemkin 3D)
# ---------------------------------------------------------------------------
HILBERT_CTRL = np.array(
    [
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [1.0, 1.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 1.0, 1.0],
        [0.0, 0.0, 1.0],
        [1.0, 0.0, 1.0],
        [1.0, 1.0, 1.0],
    ],
    dtype=np.float32,
)
CORNER_R = 10.0 / 255.0


def encode_hilbert_barron_rgb(z_meters: np.ndarray, depth_scale: float = 1.0) -> np.ndarray:
    """Forward Barron Power Transform (scale=0.3, p=-3.0 -> factor=10) + 7-edge Hilbert RGB."""
    z = np.maximum(z_meters.astype(np.float32) / max(depth_scale, 1e-6), 0.0)
    w = 1.0 - np.power(1.0 + z / 10.0, -2.0)
    w7 = np.clip(w, 0.0, 1.0) * 7.0
    seg = np.clip(np.floor(w7).astype(np.int32), 0, 6)
    t = (w7 - seg)[..., None]
    a = HILBERT_CTRL[seg]
    d = HILBERT_CTRL[seg + 1] - a
    rgb = a + t * d
    return np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)


def decode_hilbert_depth_meters(
    rgb_u8: np.ndarray,
    depth_scale: float = 1.0,
    clip_max_m: float = 40.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    LUT-cached C1-filleted Hilbert RGB depth decoder with inverse Barron Power Transform.
    Returns (z_meters, curve_error) both float32 of shape (H, W).
    """
    h, w_img, _ = rgb_u8.shape
    flat = rgb_u8.reshape(-1, 3)
    keys = (
        (flat[:, 0].astype(np.uint32) << 16)
        | (flat[:, 1].astype(np.uint32) << 8)
        | flat[:, 2].astype(np.uint32)
    )
    uniq, inv = np.unique(keys, return_inverse=True)
    u_rgb = np.stack(
        [
            ((uniq >> 16) & 255).astype(np.float32) / 255.0,
            ((uniq >> 8) & 255).astype(np.float32) / 255.0,
            (uniq & 255).astype(np.float32) / 255.0,
        ],
        axis=1,
    )

    best_d2 = np.full(len(uniq), np.inf, dtype=np.float32)
    best_s = np.zeros(len(uniq), dtype=np.float32)

    for i in range(7):
        a = HILBERT_CTRL[i]
        d = HILBERT_CTRL[i + 1] - a
        t0 = CORNER_R if i > 0 else 0.0
        t1 = 1.0 - CORNER_R if i < 6 else 1.0
        proj_t = np.clip(np.sum((u_rgb - a) * d, axis=1), t0, t1)
        p = a + proj_t[:, None] * d
        d2 = np.sum((u_rgb - p) ** 2, axis=1)
        better = d2 < best_d2
        best_d2 = np.where(better, d2, best_d2)
        best_s = np.where(better, float(i) + proj_t, best_s)

    for i in range(6):
        c_corner = HILBERT_CTRL[i + 1]
        d_in = HILBERT_CTRL[i + 1] - HILBERT_CTRL[i]
        d_out = HILBERT_CTRL[i + 2] - HILBERT_CTRL[i + 1]
        center = c_corner - CORNER_R * d_in + CORNER_R * d_out
        u_vec = -d_out
        v_vec = d_in
        rel = u_rgb - center
        theta = np.clip(np.arctan2(np.sum(rel * v_vec, axis=1), np.sum(rel * u_vec, axis=1)), 0.0, 0.5 * math.pi)
        p = center + CORNER_R * (np.cos(theta)[:, None] * u_vec + np.sin(theta)[:, None] * v_vec)
        d2 = np.sum((u_rgb - p) ** 2, axis=1)
        s_arc = (float(i + 1) - CORNER_R) + CORNER_R * (1.0 + np.sin(theta) - np.cos(theta))
        better = d2 < best_d2
        best_d2 = np.where(better, d2, best_d2)
        best_s = np.where(better, s_arc, best_s)

    w_u = np.clip(best_s / 7.0, 0.0, 0.99999988)
    z_u = np.clip(10.0 * (np.power(1.0 - w_u, -0.5) - 1.0) * depth_scale, 0.0, clip_max_m).astype(np.float32)
    err_u = np.sqrt(np.maximum(best_d2, 0.0)).astype(np.float32)
    return z_u[inv].reshape(h, w_img), err_u[inv].reshape(h, w_img)


def decode_9anchor_normals(rgb_u8: np.ndarray, mask: np.ndarray) -> Tuple[np.ndarray, float]:
    """Decode 9-anchor OpenGL camera-space normals: nx = 1 - 2R/255, ny = 2G/255 - 1, nz = 2B/255 - 1."""
    f = rgb_u8.astype(np.float32) / 255.0
    nx = 1.0 - 2.0 * f[..., 0]
    ny = 2.0 * f[..., 1] - 1.0
    nz = 2.0 * f[..., 2] - 1.0
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    unit_frac = float(np.mean(np.abs(length[mask] - 1.0) < 0.22)) if np.any(mask) else float(np.mean(np.abs(length - 1.0) < 0.22))
    safe = np.where(length > 1e-6, length, 1.0)
    nx /= safe
    ny /= safe
    nz /= safe
    bad_z = nz < -0.15
    if np.any(bad_z):
        nz = np.where(bad_z, 0.05, nz)
        l2 = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
        nx /= l2
        ny /= l2
        nz /= l2
    return np.stack([nx, ny, nz], axis=-1).astype(np.float32), unit_frac


# ---------------------------------------------------------------------------
# Stage 1 & 2: Slicing, Smart Matting, Magenta De-Spill, Cardinal Normalization
# ---------------------------------------------------------------------------
def _detect_magenta_bg(rgb: np.ndarray) -> Tuple[bool, np.ndarray, float]:
    border = np.concatenate(
        [
            rgb[:4, :, :].reshape(-1, 3),
            rgb[-4:, :, :].reshape(-1, 3),
            rgb[:, :4, :].reshape(-1, 3),
            rgb[:, -4:, :].reshape(-1, 3),
        ],
        axis=0,
    ).astype(np.float32)
    bg_med = np.median(border, axis=0)
    bg_mad = float(np.median(np.linalg.norm(border - bg_med, axis=1)))
    is_magenta = bool(bg_med[0] > 160.0 and bg_med[2] > 160.0 and bg_med[1] < 100.0)
    return is_magenta, bg_med, bg_mad


def extract_tile_mask(tile_rgba: np.ndarray) -> Tuple[np.ndarray, bool]:
    """
    Smart background matting: native alpha OR border + enclosed-hole chroma matting.
    Returns (binary_mask, is_magenta_bg).
    """
    c = tile_rgba.shape[2]
    rgb = tile_rgba[..., :3]
    is_magenta = False
    if c == 4:
        alpha = tile_rgba[..., 3]
        if int(alpha.min()) < 200 and float(np.mean(alpha < 128)) > 0.08:
            mask = alpha > 127
        else:
            mask, is_magenta = _chroma_or_border_mask(rgb)
    else:
        mask, is_magenta = _chroma_or_border_mask(rgb)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    m_u8 = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, kernel)
    labeled, num = ndimage.label(m_u8 > 0)
    if num > 1:
        sizes = np.bincount(labeled.ravel())
        sizes[0] = 0
        max_sz = int(sizes.max())
        keep = sizes >= max(24, int(max_sz * 0.02))
        keep[0] = False
        mask = keep[labeled]
    else:
        mask = m_u8 > 0
    return mask, is_magenta


def _chroma_or_border_mask(rgb: np.ndarray) -> Tuple[np.ndarray, bool]:
    is_magenta, bg_med, bg_mad = _detect_magenta_bg(rgb)
    tol = max(24.0, min(58.0, bg_mad * 3.5 + 22.0))

    dist = np.linalg.norm(rgb.astype(np.float32) - bg_med[None, None, :], axis=2)
    bg_cand = dist < tol

    if is_magenta:
        r = rgb[..., 0].astype(np.int16)
        g = rgb[..., 1].astype(np.int16)
        b = rgb[..., 2].astype(np.int16)
        mag_strong = (r > 155) & (b > 155) & (g < np.minimum(r, b) - 35)
        mag_soft = (r - g > 48) & (b - g > 48) & (np.maximum(r, b) > 130)
        bg_cand |= mag_soft

        labeled, _ = ndimage.label(bg_cand)
        edge_labels = np.unique(
            np.concatenate([labeled[0, :], labeled[-1, :], labeled[:, 0], labeled[:, -1]])
        )
        edge_labels = edge_labels[edge_labels > 0]
        # Also remove enclosed interior magenta holes (e.g. gaps inside tripod brackets/legs!)
        interior_mag_labels = np.unique(labeled[mag_strong])
        interior_mag_labels = interior_mag_labels[interior_mag_labels > 0]
        rm_labels = np.union1d(edge_labels, interior_mag_labels)
        mask = (~np.isin(labeled, rm_labels)) & (~mag_strong)

        # Erode binary mask by 1px on chroma boundaries to strip outer anti-aliased pink rim
        ker1 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.erode(mask.astype(np.uint8), ker1) > 0
        return mask, True

    labeled, _ = ndimage.label(bg_cand)
    edge_labels = np.unique(
        np.concatenate([labeled[0, :], labeled[-1, :], labeled[:, 0], labeled[:, -1]])
    )
    edge_labels = edge_labels[edge_labels > 0]
    return ~np.isin(labeled, edge_labels), False


def despill_magenta_rgb(rgb_u8: np.ndarray, mask: np.ndarray, is_magenta_bg: bool) -> np.ndarray:
    """
    Remove chroma-key magenta bounce & fringe before border dilation and UV baking.
    Clamps R and B toward G on magenta-cast pixels (R > G + thresh and B > G + thresh),
    preserving warm gold/amber/olive/grey/blue surface colors completely untouched.
    """
    if not is_magenta_bg or not np.any(mask):
        return rgb_u8.copy()

    out = rgb_u8.copy()
    r = out[..., 0].astype(np.int16)
    g = out[..., 1].astype(np.int16)
    b = out[..., 2].astype(np.int16)

    dist_in = ndimage.distance_transform_edt(mask)
    near_edge = mask & (dist_in <= 6.5)

    # Strong boundary de-spill within 6px of any chroma edge (outer contour + interior holes)
    edge_spill = near_edge & (r > g + 18) & (b > g + 18)
    # Interior crevice / bounce-light de-spill anywhere inside mask
    global_spill = mask & (r > g + 25) & (b > g + 25)

    if np.any(global_spill):
        cap_g = np.clip(g + 15, 0, 255)
        r = np.where(global_spill, np.minimum(r, cap_g), r)
        b = np.where(global_spill, np.minimum(b, cap_g), b)

    if np.any(edge_spill):
        cap_e = np.clip(g + 10, 0, 255)
        r = np.where(edge_spill, np.minimum(r, cap_e), r)
        b = np.where(edge_spill, np.minimum(b, cap_e), b)

    out[..., 0] = np.clip(r, 0, 255).astype(np.uint8)
    out[..., 2] = np.clip(b, 0, 255).astype(np.uint8)
    return out


def dilate_border_colors(img: np.ndarray, mask: np.ndarray, pad_px: int = 8, erode_px: int = 1) -> np.ndarray:
    """Strip 1px anti-aliased fringe and dilate clean interior pixels outward by pad_px."""
    if not np.any(mask):
        return img.copy()
    if erode_px > 0:
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * erode_px + 1, 2 * erode_px + 1))
        core = cv2.erode(mask.astype(np.uint8), ker) > 0
        if not np.any(core):
            core = mask
    else:
        core = mask

    dist, indices = ndimage.distance_transform_edt(~core, return_distances=True, return_indices=True)
    out = img.copy()
    fill = (~core) & (dist <= float(pad_px))
    out[fill] = img[indices[0][fill], indices[1][fill]]
    return out


def retinex_delight_albedo(albedo_u8: np.ndarray, mask: np.ndarray, strength: float = 0.30) -> np.ndarray:
    """Gentle Retinex luminance normalization so baked ambient shadows don't double-darken."""
    if not np.any(mask) or strength <= 0.0:
        return albedo_u8.copy()
    f = albedo_u8.astype(np.float32) / 255.0
    lum = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
    lum_dil = dilate_border_colors(lum, mask, pad_px=24, erode_px=1)
    env = cv2.GaussianBlur(lum_dil, (0, 0), sigmaX=12.0, sigmaY=12.0, borderType=cv2.BORDER_REPLICATE)
    mean_env = float(np.median(env[mask]))
    gain = np.clip(np.power(mean_env / np.maximum(env, 0.12), strength), 0.78, 1.45)
    out = np.clip(f * gain[..., None], 0.0, 1.0)
    return np.clip(np.round(out * 255.0), 0, 255).astype(np.uint8)


@dataclass
class ViewBundle:
    idx: int
    name: str
    az_deg: float
    el_deg: float
    is_cardinal: bool
    R: np.ndarray
    U: np.ndarray
    F: np.ndarray
    albedo: np.ndarray
    albedo_raw: np.ndarray
    mask: np.ndarray
    sd_px: np.ndarray
    depth_raw_m: np.ndarray
    depth_cal: np.ndarray
    curve_err: np.ndarray
    normals_cam: np.ndarray
    orm: np.ndarray
    unit_norm_frac: float
    scale_px: float
    cx: float
    cy: float
    raw_scale_hint: float = 368.0
    reg_iou: float = 1.0
    reg_iou_tol: float = 1.0
    use_for_silhouette_carve: bool = True
    is_magenta_bg: bool = False


def slice_and_normalize_views(
    turnaround_rgba: np.ndarray,
    depth_rgb: np.ndarray,
    normals_rgb: np.ndarray,
    orm_rgb: Optional[np.ndarray],
    tile_res: int = 512,
) -> Tuple[List[ViewBundle], Dict[str, Any]]:
    """
    Slice 3x2 sheets into 6 ViewBundles:
      - Normalize ONLY the 4 cardinal horizontal views (el = 0) to a shared orthographic
        vertical height & maximum cardinal span inside [-0.5, +0.5]^3.
      - Keep elevated 3/4 views (Tiles 4 & 5) centered at full sharpness WITHOUT shrinking
        them to cardinal height; record raw_scale_hint so Stage 3 solves their exact
        (az, el, scale_px, cx, cy) directly against the 4-cardinal hull!
      - Auto-detect 9-anchor normal X/Y sign convention from boundary outward gradients.
    """
    H, W = turnaround_rgba.shape[:2]
    if depth_rgb.shape[:2] != (H, W):
        depth_rgb = cv2.resize(depth_rgb, (W, H), interpolation=cv2.INTER_NEAREST)
    if normals_rgb.shape[:2] != (H, W):
        normals_rgb = cv2.resize(normals_rgb, (W, H), interpolation=cv2.INTER_LINEAR)
    if orm_rgb is not None and orm_rgb.shape[:2] != (H, W):
        orm_rgb = cv2.resize(orm_rgb, (W, H), interpolation=cv2.INTER_LINEAR)

    th = H // 2
    tw = W // 3
    raw_tiles = []
    cardinal_heights = []
    cardinal_widths = []
    any_magenta_bg = False

    for i, (vname, az, el, is_card) in enumerate(CANONICAL_VIEWS):
        r_idx, c_idx = i // 3, i % 3
        y0, y1 = r_idx * th, (r_idx + 1) * th
        x0, x1 = c_idx * tw, (c_idx + 1) * tw

        t_alb = turnaround_rgba[y0:y1, x0:x1]
        t_dep = depth_rgb[y0:y1, x0:x1]
        t_nrm = normals_rgb[y0:y1, x0:x1]
        t_orm = orm_rgb[y0:y1, x0:x1] if orm_rgb is not None else None
        mask, is_mag = extract_tile_mask(t_alb)
        any_magenta_bg = any_magenta_bg or is_mag
        ys, xs = np.nonzero(mask)
        if len(ys) < 64:
            raise RuntimeError(f"View {vname} tile #{i} has empty or tiny foreground mask ({len(ys)} px).")
        by0, by1 = int(ys.min()), int(ys.max())
        bx0, bx1 = int(xs.min()), int(xs.max())
        bh = max(by1 - by0 + 1, 1)
        bw = max(bx1 - bx0 + 1, 1)
        if is_card:
            cardinal_heights.append(bh)
            cardinal_widths.append(bw)
        raw_tiles.append((t_alb, t_dep, t_nrm, t_orm, mask, is_mag, (bx0, by0, bx1, by1)))

    ch_arr = np.array(cardinal_heights, dtype=np.float32)
    cw_arr = np.array(cardinal_widths, dtype=np.float32)
    med_card_h = float(np.median(ch_arr))
    max_card_span = float(max(med_card_h, float(cw_arr.max())))
    height_spread_pct = float((ch_arr.max() - ch_arr.min()) / max(med_card_h, 1.0) * 100.0)

    # Fit maximum cardinal dimension into 72% of tile_res ([-0.5, +0.5]^3 fits cleanly inside grid)
    target_obj_px = tile_res * 0.72
    cx_out = tile_res * 0.5
    cy_out = tile_res * 0.5

    # Check if the 4 cardinal tiles sit consistently around the turntable spin axis (tile midpoint)
    card_cx_drifts = [abs(0.5 * (raw_tiles[i][6][0] + raw_tiles[i][6][2]) - 0.5 * tw) / float(tw) for i in range(4)]
    card_cy_drifts = [abs(0.5 * (raw_tiles[i][6][1] + raw_tiles[i][6][3]) - 0.5 * th) / float(th) for i in range(4)]
    use_turntable_axis = max(card_cx_drifts) < 0.14 and max(card_cy_drifts) < 0.14

    views: List[ViewBundle] = []
    hilbert_errs = []

    for i, (vname, az, el, is_card) in enumerate(CANONICAL_VIEWS):
        t_alb, t_dep, t_nrm, t_orm, mask, is_mag, (bx0, by0, bx1, by1) = raw_tiles[i]
        bw = float(bx1 - bx0 + 1)
        bh = float(by1 - by0 + 1)

        if is_card:
            # Normalize all 4 horizontal cardinal views to identical vertical height in world space
            zoom = (target_obj_px / max(max_card_span, 1.0)) * (med_card_h / max(bh, 1.0))
            anchor_x = 0.5 * tw if use_turntable_axis else 0.5 * (bx0 + bx1)
            anchor_y = 0.5 * (by0 + by1)
            view_scale_px = target_obj_px
            raw_scale_hint = target_obj_px
        else:
            # Elevated 3/4 views: preserve true aspect & maximize resolution without shrinking to cardinal height
            zoom = (tile_res * 0.76) / max(bw, bh, 1.0)
            anchor_x = 0.5 * (bx0 + bx1)
            anchor_y = 0.5 * (by0 + by1)
            raw_scale_hint = zoom * max_card_span
            view_scale_px = raw_scale_hint

        M = np.array(
            [
                [zoom, 0.0, cx_out - zoom * anchor_x],
                [0.0, zoom, cy_out - zoom * anchor_y],
            ],
            dtype=np.float32,
        )

        # De-spill magenta chroma bounce BEFORE color dilation and warping!
        alb_clean = despill_magenta_rgb(t_alb[..., :3], mask, is_mag)
        alb_dil = dilate_border_colors(alb_clean, mask, pad_px=10, erode_px=1)
        nrm_dil = dilate_border_colors(t_nrm, mask, pad_px=10, erode_px=1)
        orm_dil = (
            dilate_border_colors(t_orm, mask, pad_px=10, erode_px=1)
            if t_orm is not None
            else np.full_like(alb_dil, (230, 190, 12), dtype=np.uint8)
        )

        w_mask = cv2.warpAffine(mask.astype(np.uint8) * 255, M, (tile_res, tile_res), flags=cv2.INTER_NEAREST, borderValue=0) > 127
        w_alb_raw = cv2.warpAffine(alb_dil, M, (tile_res, tile_res), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        w_dep_rgb = cv2.warpAffine(t_dep, M, (tile_res, tile_res), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        w_nrm_rgb = cv2.warpAffine(nrm_dil, M, (tile_res, tile_res), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        w_orm_rgb = cv2.warpAffine(orm_dil, M, (tile_res, tile_res), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

        w_alb_raw = despill_magenta_rgb(w_alb_raw, w_mask, is_mag)
        w_alb_raw = dilate_border_colors(w_alb_raw, w_mask, pad_px=10, erode_px=0)
        w_alb = retinex_delight_albedo(w_alb_raw, w_mask, strength=0.30)
        w_alb = despill_magenta_rgb(w_alb, w_mask, is_mag)
        w_alb = dilate_border_colors(w_alb, w_mask, pad_px=10, erode_px=0)
        w_orm_rgb = dilate_border_colors(w_orm_rgb, w_mask, pad_px=10, erode_px=0)

        sd_px = (ndimage.distance_transform_edt(~w_mask) - ndimage.distance_transform_edt(w_mask)).astype(np.float32)

        z_m, c_err = decode_hilbert_depth_meters(w_dep_rgb)
        if np.any(w_mask):
            hilbert_errs.append(float(np.percentile(c_err[w_mask], 95)))
        z_med = ndimage.median_filter(z_m, size=3).astype(np.float32)

        nrm_cam, unit_frac = decode_9anchor_normals(w_nrm_rgb, w_mask)
        nrm_cam = dilate_border_colors(nrm_cam, w_mask, pad_px=10, erode_px=0)

        R, U, F = camera_basis(az, el)
        views.append(
            ViewBundle(
                idx=i,
                name=vname,
                az_deg=az,
                el_deg=el,
                is_cardinal=is_card,
                R=R,
                U=U,
                F=F,
                albedo=w_alb,
                albedo_raw=w_alb_raw,
                mask=w_mask,
                sd_px=sd_px,
                depth_raw_m=z_med,
                depth_cal=np.full((tile_res, tile_res), CAM_DIST_OBJ, dtype=np.float32),
                curve_err=c_err,
                normals_cam=nrm_cam,
                orm=w_orm_rgb,
                unit_norm_frac=unit_frac,
                scale_px=view_scale_px,
                cx=cx_out,
                cy=cy_out,
                raw_scale_hint=raw_scale_hint,
                use_for_silhouette_carve=is_card,
                is_magenta_bg=is_mag,
            )
        )

    # Auto-detect 9-anchor normal X/Y sign convention from silhouette boundary outward gradients!
    # Outward normal along +u (+R) must correlate positively with d(sd_px)/du; along +U with -d(sd_px)/dv.
    cx_corrs, cy_corrs = [], []
    for vb in views:
        gy, gx = np.gradient(vb.sd_px)
        band = (vb.sd_px < -1.5) & (vb.sd_px > -11.0)
        if int(np.sum(band)) >= 32:
            cx_corrs.append(float(np.mean(vb.normals_cam[..., 0][band] * gx[band])))
            cy_corrs.append(float(np.mean(vb.normals_cam[..., 1][band] * (-gy[band]))))
    flip_nx = bool(cx_corrs and float(np.mean(cx_corrs)) < -0.05)
    flip_ny = bool(cy_corrs and float(np.mean(cy_corrs)) < -0.05)
    if flip_nx or flip_ny:
        for vb in views:
            if flip_nx:
                vb.normals_cam[..., 0] = -vb.normals_cam[..., 0]
            if flip_ny:
                vb.normals_cam[..., 1] = -vb.normals_cam[..., 1]

    diag = {
        "cardinal_height_spread_pct": round(height_spread_pct, 2),
        "hilbert_p95_err": round(float(np.mean(hilbert_errs)) if hilbert_errs else 0.0, 4),
        "normal_unit_frac": round(float(np.mean([v.unit_norm_frac for v in views])), 4),
        "turntable_axis_lock": use_turntable_axis,
        "normal_x_flipped": flip_nx,
        "normal_y_flipped": flip_ny,
        "magenta_bg_detected": any_magenta_bg,
    }
    return views, diag


# ---------------------------------------------------------------------------
# Stage 3: 2D Silhouette Registration, Opposing-Silhouette Calibration, Screened-Poisson
# ---------------------------------------------------------------------------
def _sample_2d_bilinear(field: np.ndarray, u: np.ndarray, v: np.ndarray, fill: float = 0.0) -> np.ndarray:
    h, w = field.shape[:2]
    inside = (u >= 0.0) & (u <= w - 1.001) & (v >= 0.0) & (v <= h - 1.001)
    uc = np.clip(u, 0.0, w - 1.001)
    vc = np.clip(v, 0.0, h - 1.001)
    x0 = uc.astype(np.int32)
    y0 = vc.astype(np.int32)
    tx = uc - x0
    ty = vc - y0
    if field.ndim == 2:
        val = (
            field[y0, x0] * (1 - tx) * (1 - ty)
            + field[y0, x0 + 1] * tx * (1 - ty)
            + field[y0 + 1, x0] * (1 - tx) * ty
            + field[y0 + 1, x0 + 1] * tx * ty
        )
        return np.where(inside, val, fill).astype(np.float32)
    val = (
        field[y0, x0] * ((1 - tx) * (1 - ty))[..., None]
        + field[y0, x0 + 1] * (tx * (1 - ty))[..., None]
        + field[y0 + 1, x0] * ((1 - tx) * ty)[..., None]
        + field[y0 + 1, x0 + 1] * (tx * ty)[..., None]
    )
    return np.where(inside[..., None], val, fill).astype(np.float32)


def _compute_side_orientation_scores(views: List[ViewBundle]) -> Tuple[float, float, float]:
    """
    Automatic RIGHT/LEFT cardinal orientation self-check using:
      1. Front/Back depth protrusion vs side-view silhouette horizontal shift (r_z):
         Under Hyp A (Tile 1 = -90 deg facing screen-RIGHT, Tile 3 = +90 deg facing screen-LEFT),
         +u in Tile 1 is +Z (front) and -u in Tile 3 is +Z (front), so (c1 - c3) correlates
         positively with (z2_min - z0_min).
      2. Front/Back X-centroid asymmetry vs side-view depth difference (r_x):
         Under Hyp A (Tile 1 cam at -X, Tile 3 cam at +X), +X is farther in Tile 1 and closer
         in Tile 3, so (z1_med - z3_med) correlates positively with 0.5 * (x0_mean - x2_mean).
    Returns (r_z, r_x, z_asym_amp). Positive favors Hyp A (-90, +90); negative favors Hyp B (+90, -90).
    """
    N = 128
    T = views[0].mask.shape[0]

    def _row_stats(vb: ViewBundle) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        ys, xs = np.nonzero(vb.mask)
        y0, y1 = int(ys.min()), int(ys.max())
        span_y = max(y1 - y0, 1)
        ucen = np.full(N, np.nan, dtype=np.float64)
        xmean = np.full(N, np.nan, dtype=np.float64)
        zmin = np.full(N, np.nan, dtype=np.float64)
        zmed = np.full(N, np.nan, dtype=np.float64)
        for k in range(N):
            ry = int(round(y0 + k * (y1 - y0) / (N - 1)))
            cols = np.nonzero(vb.mask[ry])[0]
            if len(cols) >= 3:
                ucen[k] = (0.5 * (cols.min() + cols.max()) - vb.cx) / float(span_y)
                xmean[k] = (float(cols.mean()) - vb.cx) / float(span_y)
                zv = vb.depth_raw_m[ry, cols]
                zmin[k] = float(np.percentile(zv, 10))
                zmed[k] = float(np.median(zv))
        return ucen, xmean, zmin, zmed

    c0, x0, z0, _ = _row_stats(views[0])
    c1, _, _, zm1 = _row_stats(views[1])
    c2, x2, z2, _ = _row_stats(views[2])
    c3, _, _, zm3 = _row_stats(views[3])

    valid = np.isfinite(c0) & np.isfinite(c1) & np.isfinite(c2) & np.isfinite(c3)
    if int(np.sum(valid)) < 16:
        return 0.0, 0.0, 0.0

    def _corr(a: np.ndarray, b: np.ndarray) -> float:
        av = a[valid] - np.mean(a[valid])
        bv = b[valid] - np.mean(b[valid])
        denom = float(np.linalg.norm(av) * np.linalg.norm(bv))
        return float(np.dot(av, bv) / denom) if denom > 1e-8 else 0.0

    fb_depth = (z2 - np.median(z2[valid])) - (z0 - np.median(z0[valid]))
    side_shift_a = c1 - c3
    r_z = _corr(fb_depth, side_shift_a)
    z_asym_amp = float(np.std(side_shift_a[valid]))

    x_asym = 0.5 * (x0 - x2)
    dz_13 = (zm1 - np.median(zm1[valid])) - (zm3 - np.median(zm3[valid]))
    r_x = _corr(x_asym, dz_13)
    return r_z, r_x, z_asym_amp


def _refine_cardinal_centers(views: List[ViewBundle]) -> None:
    """
    Sub-pixel 2D alignment of opposite cardinal pairs:
      - Align BACK (idx 2) horizontally against horizontally-flipped FRONT (idx 0)
      - Align LEFT (idx 3) horizontally against horizontally-flipped RIGHT (idx 1)
      - Keep vertical bboxes aligned across all 4 cardinals.
    """
    T = views[0].mask.shape[0]
    ds = 128
    sc = ds / float(T)
    for ref_i, opp_i in ((0, 2), (1, 3)):
        m_ref = cv2.resize(views[ref_i].mask.astype(np.uint8), (ds, ds), interpolation=cv2.INTER_NEAREST) > 0
        m_opp = cv2.resize(views[opp_i].mask.astype(np.uint8), (ds, ds), interpolation=cv2.INTER_NEAREST) > 0
        m_ref_flip = m_ref[:, ::-1]
        best_iou = float(np.sum(m_ref_flip & m_opp)) / max(int(np.sum(m_ref_flip | m_opp)), 1)
        best_dx, best_dy = 0, 0
        for dy in range(-4, 5):
            for dx in range(-6, 7):
                if dx == 0 and dy == 0:
                    continue
                sh = np.roll(np.roll(m_opp, dy, axis=0), dx, axis=1)
                iou = float(np.sum(m_ref_flip & sh)) / max(int(np.sum(m_ref_flip | sh)), 1)
                if iou > best_iou + 0.005:
                    best_iou = iou
                    best_dx, best_dy = dx, dy
        if best_dx != 0 or best_dy != 0:
            # Shifting mask by (+dx, +dy) means the object center sits at (cx - dx/sc, cy - dy/sc)
            views[opp_i].cx -= best_dx / sc
            views[opp_i].cy -= best_dy / sc


def _build_cardinal_hull_context(
    card_views: List[ViewBundle],
    G: int = 96,
    ds: int = 96,
) -> Dict[str, Any]:
    """Build 96^3 4-cardinal visual hull + Z-buffered surface colors/normals for elevated pose search."""
    T = card_views[0].mask.shape[0]
    sc = ds / float(T)
    half = 0.56
    g1 = np.linspace(-half, half, G, dtype=np.float32)
    gx, gy, gz = np.meshgrid(g1, g1, g1, indexing="ij")
    pts_all = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)

    occ = np.ones(len(pts_all), dtype=bool)
    card_masks_d = []
    for vb in card_views:
        u = vb.cx + (pts_all @ vb.R) * vb.scale_px
        v = vb.cy - (pts_all @ vb.U) * vb.scale_px
        sd = _sample_2d_bilinear(vb.sd_px, u, v, fill=50.0)
        occ &= sd <= 1.25
        card_masks_d.append(cv2.resize(vb.mask.astype(np.uint8), (ds, ds), interpolation=cv2.INTER_NEAREST) > 0)

    hp = pts_all[occ]
    if len(hp) < 64:
        raise RuntimeError("4-cardinal visual hull is empty — check cardinal masks/alignment.")

    card_uv = []
    card_base_ious = []
    for vb, md in zip(card_views, card_masks_d):
        ui = np.clip(np.round((vb.cx + (hp @ vb.R) * vb.scale_px) * sc).astype(np.int32), 0, ds - 1)
        vi = np.clip(np.round((vb.cy - (hp @ vb.U) * vb.scale_px) * sc).astype(np.int32), 0, ds - 1)
        pm_base = np.zeros((ds, ds), dtype=bool)
        pm_base[vi, ui] = True
        card_base_ious.append(float(np.sum(md & pm_base)) / max(int(np.sum(md | pm_base)), 1))
        card_uv.append((vi, ui, md))

    vol = occ.reshape(G, G, G)
    surf_mask = (vol & (~ndimage.binary_erosion(vol))).ravel()[occ]
    sp = hp[surf_mask]
    edt = (ndimage.distance_transform_edt(~vol) - ndimage.distance_transform_edt(vol)).astype(np.float32)
    gx_e, gy_e, gz_e = np.gradient(edt)
    sn = np.stack([gx_e, gy_e, gz_e], axis=-1).reshape(-1, 3)[occ][surf_mask].astype(np.float32)
    sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-6)

    # Z-buffered cardinal albedo color projection onto 4-cardinal surface voxels
    scol = np.zeros((len(sp), 3), dtype=np.float32)
    sw = np.zeros(len(sp), dtype=np.float32)
    for vb in card_views:
        u_f = vb.cx + (sp @ vb.R) * vb.scale_px
        v_f = vb.cy - (sp @ vb.U) * vb.scale_px
        u_i = np.clip(np.round(u_f * sc).astype(np.int32), 0, ds - 1)
        v_i = np.clip(np.round(v_f * sc).astype(np.int32), 0, ds - 1)
        z_s = -(sp @ vb.F)
        zmin = np.full((ds, ds), np.inf, dtype=np.float32)
        np.minimum.at(zmin, (v_i, u_i), z_s)
        vis = z_s <= zmin[v_i, u_i] + 0.04
        w_s = np.where(vis, np.maximum(0.0, sn @ vb.F) ** 2, 0.0).astype(np.float32)
        alb_f = vb.albedo_raw.astype(np.float32) / 255.0
        scol += _sample_2d_bilinear(alb_f, u_f, v_f, fill=0.5) * w_s[:, None]
        sw += w_s
    scol = np.where(sw[:, None] > 1e-4, scol / np.maximum(sw[:, None], 1e-4), 0.5)

    return {
        "hp": hp,
        "sp": sp,
        "sn": sn,
        "scol": scol,
        "surf_mask": surf_mask,
        "card_uv": card_uv,
        "card_base_iou": float(np.mean(card_base_ious)) if card_base_ious else 1.0,
        "ds": ds,
        "T": T,
        "sc": sc,
    }


def _register_single_elevated_view(
    vb: ViewBundle,
    ctx: Dict[str, Any],
    articulated: bool,
) -> Dict[str, Any]:
    """
    Coarse-to-fine pose + true orthographic scale registration for an elevated 3/4 view
    (Tile 4 = front 3/4, Tile 5 = back 3/4) against the 96^3 4-cardinal hull.
    Maximizes carved-hull 5-view silhouette IoU + Z-buffered albedo NCC to determine
    exact (az, el, scale_px, cx, cy) without ever distorting aspect ratio or height!
    """
    hp = ctx["hp"]
    sp = ctx["sp"]
    sn = ctx["sn"]
    scol = ctx["scol"]
    surf_mask = ctx["surf_mask"]
    card_uv = ctx["card_uv"]
    ds = ctx["ds"]
    T = ctx["T"]
    sc = ctx["sc"]

    md_e = cv2.resize(vb.mask.astype(np.uint8), (ds, ds), interpolation=cv2.INTER_NEAREST) > 0
    sdd_e = cv2.resize(vb.sd_px, (ds, ds), interpolation=cv2.INTER_LINEAR) * sc
    ad_e = cv2.resize(vb.albedo_raw.astype(np.float32) / 255.0, (ds, ds), interpolation=cv2.INTER_AREA)
    ys_d, xs_d = np.nonzero(md_e)
    hm_d = float(ys_d.max() - ys_d.min() + 1)
    wm_d = float(xs_d.max() - xs_d.min() + 1)
    cum_d = 0.5 * (xs_d.min() + xs_d.max())
    cvm_d = 0.5 * (ys_d.min() + ys_d.max())
    s_raw_d = vb.raw_scale_hint * sc

    def _eval(az: float, el: float, s_d: float, dx_d: float, dy_d: float) -> Tuple[float, float, float, float, float]:
        R, U, F = camera_basis(az, el)
        pr = hp @ R
        pu = hp @ U
        cx_d = cum_d + dx_d
        cy_d = cvm_d + dy_d
        u_i = np.round(cx_d + pr * s_d).astype(np.int32)
        v_i = np.round(cy_d - pu * s_d).astype(np.int32)
        ok = (u_i >= 0) & (u_i < ds) & (v_i >= 0) & (v_i < ds)
        in_e = np.zeros(len(hp), dtype=bool)
        in_e[ok] = sdd_e[v_i[ok], u_i[ok]] <= 1.2
        if int(np.sum(in_e)) < 80:
            return -1e9, -1e9, 0.0, 0.0, 0.0

        pm_e = np.zeros((ds, ds), dtype=bool)
        pm_e[v_i[in_e], u_i[in_e]] = True
        iou_e = float(np.sum(md_e & pm_e)) / max(int(np.sum(md_e | pm_e)), 1)

        c_ious = []
        for vi_c, ui_c, md_c in card_uv:
            pm_c = np.zeros((ds, ds), dtype=bool)
            pm_c[vi_c[in_e], ui_c[in_e]] = True
            c_ious.append(float(np.sum(md_c & pm_c)) / max(int(np.sum(md_c | pm_c)), 1))
        iou_c = float(np.mean(c_ious))

        # Z-buffered albedo NCC on overlapping non-top surfaces to resolve symmetric front/back/left/right flips
        sp_in = in_e[surf_mask]
        ncc = 0.0
        if int(np.sum(sp_in)) > 30:
            us = np.clip(np.round(cx_d + (sp[sp_in] @ R) * s_d).astype(np.int32), 0, ds - 1)
            vs = np.clip(np.round(cy_d - (sp[sp_in] @ U) * s_d).astype(np.int32), 0, ds - 1)
            ord_s = np.argsort(sp[sp_in] @ F)  # back-to-front
            pc = np.zeros((ds, ds, 3), dtype=np.float32)
            pv = np.zeros((ds, ds), dtype=bool)
            pny = np.zeros((ds, ds), dtype=np.float32)
            pc[vs[ord_s], us[ord_s]] = scol[sp_in][ord_s]
            pv[vs[ord_s], us[ord_s]] = True
            pny[vs[ord_s], us[ord_s]] = sn[sp_in, 1][ord_s]
            ov = pv & md_e & (pny < 0.65)
            if int(np.sum(ov)) > 30:
                a = pc[ov].reshape(-1)
                b = ad_e[ov].reshape(-1)
                a = a - a.mean()
                b = b - b.mean()
                denom = float(np.linalg.norm(a) * np.linalg.norm(b))
                if denom > 1e-6:
                    ncc = float(np.dot(a, b) / denom)

        score_quad = 0.42 * iou_c + 0.43 * iou_e + 0.50 * ncc
        score_geom = 0.45 * iou_c + 0.50 * iou_e + 0.15 * ncc
        return score_quad, score_geom, iou_c, iou_e, ncc

    # Tile 4 is front 3/4 (+/- 30..48 deg), Tile 5 is back 3/4 (+/- 132..150 deg)
    az_neg = [-45.0, -35.0] if vb.idx == 4 else [-145.0, -135.0]
    az_pos = [35.0, 45.0] if vb.idx == 4 else [135.0, 145.0]
    el_grid = [20.0, 26.0, 32.0, 38.0]

    # Search BOTH left-facing and right-facing branches independently; pick each branch's peak
    branch_bests = []
    for branch_azs in (az_neg, az_pos):
        b_best = (-1e9, None)
        for az in branch_azs:
            for el in el_grid:
                R, U, _ = camera_basis(az, el)
                pr = hp @ R
                pu = hp @ U
                rmin, rmax = float(pr.min()), float(pr.max())
                umin, umax = float(pu.min()), float(pu.max())
                sy = hm_d / max(umax - umin, 1e-4)
                sx = wm_d / max(rmax - rmin, 1e-4)
                s_cands = [s_raw_d * 0.88, s_raw_d * 0.96, s_raw_d * 1.03, 0.5 * (sx + sy)]
                for s_d in s_cands:
                    dx0 = -0.5 * (rmin + rmax) * s_d
                    for dy_d in (-7.5, -5.0, -2.5, 0.0, 2.5):
                        sq, sg, ic, ie, ncc = _eval(az, el, s_d, dx0, dy_d)
                        if sq > b_best[0]:
                            b_best = (sq, (az, el, s_d, dx0, dy_d, sg, ic, ie, ncc))
        if b_best[1] is not None:
            branch_bests.append(b_best)

    # Phase 1: Refine each branch under photometric+geometric score_quad to pick the exact quadrant!
    final_best = (-1e9, None)
    for init_sq, init_p in branch_bests:
        az, el, s_d, dx, dy, _sg, ic, ie, ncc = init_p
        cur_sq = init_sq
        for step_az, step_el, step_s, step_d in [(5.0, 4.0, 0.04, 2.0), (2.0, 2.0, 0.018, 0.8)]:
            for _iter in range(5):
                improved = False
                for daz in (-step_az, step_az):
                    new_az = az + daz
                    if vb.idx == 4 and not (12.0 <= abs(new_az) <= 72.0):
                        continue
                    if vb.idx == 5 and not (108.0 <= abs(new_az) <= 168.0):
                        continue
                    sq2, _sg2, ic2, ie2, ncc2 = _eval(new_az, el, s_d, dx, dy)
                    if sq2 > cur_sq + 2e-4:
                        cur_sq, az, ic, ie, ncc = sq2, new_az, ic2, ie2, ncc2
                        improved = True
                for del_ in (-step_el, step_el):
                    new_el = el + del_
                    if not (16.0 <= new_el <= 44.0):
                        continue
                    sq2, _sg2, ic2, ie2, ncc2 = _eval(az, new_el, s_d, dx, dy)
                    if sq2 > cur_sq + 2e-4:
                        cur_sq, el, ic, ie, ncc = sq2, new_el, ic2, ie2, ncc2
                        improved = True
                for ds_f in (1.0 - step_s, 1.0 + step_s):
                    sq2, _sg2, ic2, ie2, ncc2 = _eval(az, el, s_d * ds_f, dx, dy)
                    if sq2 > cur_sq + 2e-4:
                        cur_sq, s_d, ic, ie, ncc = sq2, s_d * ds_f, ic2, ie2, ncc2
                        improved = True
                for ddx, ddy in ((-step_d, 0.0), (step_d, 0.0), (0.0, -step_d), (0.0, step_d)):
                    sq2, _sg2, ic2, ie2, ncc2 = _eval(az, el, s_d, dx + ddx, dy + ddy)
                    if sq2 > cur_sq + 2e-4:
                        cur_sq, dx, dy, ic, ie, ncc = sq2, dx + ddx, dy + ddy, ic2, ie2, ncc2
                        improved = True
                if not improved:
                    break
        if cur_sq > final_best[0]:
            final_best = (cur_sq, (az, el, s_d, dx, dy, ic, ie, ncc))

    quad_score = float(final_best[0])
    az, el, s_d, dx, dy, ic, ie, ncc = final_best[1]

    # Phase 2: Geometric silhouette polish inside the locked quadrant (keeps az within +/-8 deg,
    # optimizes silhouette-dominant score_geom so elevation & scale lock cleanly onto feet/corners!)
    az_lock = az
    _sq0, cur_sg, ic, ie, ncc = _eval(az, el, s_d, dx, dy)
    for step_az, step_el, step_s, step_d in [(3.0, 4.0, 0.03, 1.8), (1.5, 2.0, 0.015, 0.7)]:
        for _iter in range(4):
            improved = False
            for daz in (-step_az, step_az):
                new_az = az + daz
                if abs(new_az - az_lock) > 8.0:
                    continue
                _sq2, sg2, ic2, ie2, ncc2 = _eval(new_az, el, s_d, dx, dy)
                if sg2 > cur_sg + 2e-4:
                    cur_sg, az, ic, ie, ncc = sg2, new_az, ic2, ie2, ncc2
                    improved = True
            for del_ in (-step_el, step_el):
                new_el = el + del_
                if not (18.0 <= new_el <= 42.0):
                    continue
                _sq2, sg2, ic2, ie2, ncc2 = _eval(az, new_el, s_d, dx, dy)
                if sg2 > cur_sg + 2e-4:
                    cur_sg, el, ic, ie, ncc = sg2, new_el, ic2, ie2, ncc2
                    improved = True
            for ds_f in (1.0 - step_s, 1.0 + step_s):
                _sq2, sg2, ic2, ie2, ncc2 = _eval(az, el, s_d * ds_f, dx, dy)
                if sg2 > cur_sg + 2e-4:
                    cur_sg, s_d, ic, ie, ncc = sg2, s_d * ds_f, ic2, ie2, ncc2
                    improved = True
            for ddx, ddy in ((-step_d, 0.0), (step_d, 0.0), (0.0, -step_d), (0.0, step_d)):
                _sq2, sg2, ic2, ie2, ncc2 = _eval(az, el, s_d, dx + ddx, dy + ddy)
                if sg2 > cur_sg + 2e-4:
                    cur_sg, dx, dy, ic, ie, ncc = sg2, dx + ddx, dy + ddy, ic2, ie2, ncc2
                    improved = True
            if not improved:
                break

    R, U, F = camera_basis(az, el)
    scale_px = float(s_d / sc)
    cx = float((cum_d + dx) / sc)
    cy = float((cvm_d + dy) / sc)

    # Evaluate 3.5px-tolerance carved-hull coverage & cardinal preservation for carving safety gate
    u_i = np.round((cx + (hp @ R) * scale_px) * sc).astype(np.int32)
    v_i = np.round((cy - (hp @ U) * scale_px) * sc).astype(np.int32)
    ok = (u_i >= 0) & (u_i < ds) & (v_i >= 0) & (v_i < ds)
    tol_d = 3.5 * sc
    in_tol = np.zeros(len(hp), dtype=bool)
    in_tol[ok] = sdd_e[v_i[ok], u_i[ok]] <= tol_d

    pm_tol = np.zeros((ds, ds), dtype=bool)
    pm_tol[v_i[in_tol], u_i[in_tol]] = True
    # Tolerance-aware IoU: mask pixels within 3.5px of projected hull & projected hull inside mask + 3.5px
    sd_pm = ndimage.distance_transform_edt(~pm_tol)
    rec_e = float(np.mean(sd_pm[md_e] <= max(1.1, tol_d))) if np.any(md_e) else 0.0
    prec_e = float(np.mean(sdd_e[pm_tol] <= max(1.1, tol_d))) if np.any(pm_tol) else 0.0
    iou_tol = (rec_e * prec_e) / max(rec_e + prec_e - rec_e * prec_e, 1e-6) if (rec_e > 0 and prec_e > 0) else 0.0

    c_preserve = []
    for vi_c, ui_c, md_c in card_uv:
        pm_c = np.zeros((ds, ds), dtype=bool)
        pm_c[vi_c[in_tol], ui_c[in_tol]] = True
        c_preserve.append(float(np.sum(md_c & pm_c)) / max(int(np.sum(md_c | pm_c)), 1))
    card_pres_iou = float(np.mean(c_preserve))
    card_pres_ratio = card_pres_iou / max(float(ctx.get("card_base_iou", 1.0)), 1e-4)

    # Gate silhouette carving: strict IoU >= 0.88 OR (non-articulated thin-strut prop like tripod where
    # 3.5px-tolerance IoU >= 0.92 AND carving preserves >= 96% of the 4-cardinal baseline silhouettes!)
    use_carve = bool((ie >= 0.88) or ((not articulated) and (iou_tol >= 0.92) and (card_pres_ratio >= 0.96)))

    return {
        "score": float(final_best[0]),
        "az_deg": round(float(az), 2),
        "el_deg": round(float(el), 2),
        "scale_px": round(scale_px, 2),
        "cx": round(cx, 2),
        "cy": round(cy, 2),
        "iou_card": round(float(ic), 3),
        "iou_self": round(float(ie), 3),
        "iou_tol": round(float(iou_tol), 3),
        "card_preserve_iou": round(float(card_pres_iou), 3),
        "card_preserve_ratio": round(float(card_pres_ratio), 3),
        "ncc": round(float(ncc), 3),
        "use_for_silhouette_carve": use_carve,
    }


def _register_all_views(views: List[ViewBundle], articulated: bool) -> Dict[str, Any]:
    """
    1. Align opposite cardinal pairs in 2D.
    2. Self-check cardinal RIGHT/LEFT azimuth sign (-90/+90 vs +90/-90) using both
       depth-silhouette asymmetry AND joint elevated-view 3D consistency when needed.
    3. Register elevated 3/4 views (Tiles 4 & 5) against the 96^3 4-cardinal hull to
       recover exact (az, el, true orthographic scale_px, cx, cy).
    """
    _refine_cardinal_centers(views)
    r_z, r_x, z_asym_amp = _compute_side_orientation_scores(views)

    def _set_card_hyp(t1_az: float, t3_az: float) -> None:
        views[1].az_deg = t1_az
        views[1].R, views[1].U, views[1].F = camera_basis(t1_az, 0.0)
        views[3].az_deg = t3_az
        views[3].R, views[3].U, views[3].F = camera_basis(t3_az, 0.0)

    # Strong unambiguous front/back asymmetry (e.g. astronaut helmet/backpack: r_z ~ +0.92)
    if abs(r_z) >= 0.45 and z_asym_amp >= 0.025:
        hyps = [(-90.0, 90.0)] if r_z > 0.0 else [(90.0, -90.0)]
    else:
        # Nearly front/back symmetric prop (e.g. tripod or crate): evaluate BOTH side orientations
        # jointly against Tiles 4 & 5 so turrets, lenses, and latches lock the exact orientation!
        hyps = [(-90.0, 90.0), (90.0, -90.0)]

    best_joint = (-1e9, None)
    for t1_az, t3_az in hyps:
        _set_card_hyp(t1_az, t3_az)
        ctx = _build_cardinal_hull_context(views[:4], G=96, ds=96)
        r4 = _register_single_elevated_view(views[4], ctx, articulated=articulated)
        r5 = _register_single_elevated_view(views[5], ctx, articulated=articulated)
        sgn = 1.0 if t1_az < 0.0 else -1.0
        joint = (r4["score"] + r5["score"]) + 0.25 * sgn * r_z + 0.15 * sgn * r_x
        if joint > best_joint[0]:
            best_joint = (joint, (t1_az, t3_az, r4, r5))

    t1_az, t3_az, r4, r5 = best_joint[1]
    _set_card_hyp(t1_az, t3_az)

    for vb, reg in ((views[4], r4), (views[5], r5)):
        vb.az_deg = reg["az_deg"]
        vb.el_deg = reg["el_deg"]
        vb.R, vb.U, vb.F = camera_basis(vb.az_deg, vb.el_deg)
        vb.scale_px = reg["scale_px"]
        vb.cx = reg["cx"]
        vb.cy = reg["cy"]
        vb.reg_iou = reg["iou_self"]
        vb.reg_iou_tol = reg["iou_tol"]
        vb.use_for_silhouette_carve = reg["use_for_silhouette_carve"]

    return {
        "side_orientation_az": [t1_az, t3_az],
        "side_asym_rz": round(r_z, 3),
        "side_asym_rx": round(r_x, 3),
        "elev4_reg": r4,
        "elev5_reg": r5,
    }


def calibrate_and_refine_depths(
    views: List[ViewBundle],
    coarse_res: int = 112,
    articulated: bool = False,
) -> Dict[str, Any]:
    """
    1. Run cardinal RIGHT/LEFT orientation self-check & coarse-to-fine elevated 3/4 pose/scale registration.
    2. Compute active visual-hull silhouette IoU per view & project front-envelope hull depth.
    3. Fit robust positive-slope Cauchy/Huber affine calibration (a_v >= 0, b_v) locking all 6 Hilbert depths,
       with hull-envelope outlier clamping so hallucinated single-view depth spikes cannot delete real struts.
    4. Run orthographic Red-Black SOR Screened-Poisson normal-depth refinement.
    """
    reg_diag = _register_all_views(views, articulated=articulated)

    half = 0.58
    grid = np.linspace(-half, half, coarse_res, dtype=np.float32)
    gx, gy, gz = np.meshgrid(grid, grid, grid, indexing="ij")
    pts = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)

    in_view = []
    for vb in views:
        u = vb.cx + (pts @ vb.R) * vb.scale_px
        v = vb.cy - (pts @ vb.U) * vb.scale_px
        sd = _sample_2d_bilinear(vb.sd_px, u, v, fill=50.0)
        tol = 1.4 if vb.is_cardinal else 3.5
        in_view.append(sd <= tol)

    occ_all = np.ones(len(pts), dtype=bool)
    for vb, iv in zip(views, in_view):
        if vb.use_for_silhouette_carve:
            occ_all &= iv

    ious: List[float] = []
    T = views[0].mask.shape[0]
    ds = 128
    sc = ds / float(T)

    for i, vb in enumerate(views):
        hull_pts_all = pts[occ_all]
        occ_other = np.ones(len(pts), dtype=bool)
        for j, (vb_j, iv) in enumerate(zip(views, in_view)):
            if j != i and vb_j.use_for_silhouette_carve:
                occ_other &= iv
        hull_pts_cal = pts[occ_other] if np.any(occ_other) else hull_pts_all
        if len(hull_pts_all) == 0:
            ious.append(0.0)
            continue

        # Silhouette IoU of active carved hull projected into view i
        u_a = np.round((vb.cx + (hull_pts_all @ vb.R) * vb.scale_px) * sc).astype(np.int32)
        v_a = np.round((vb.cy - (hull_pts_all @ vb.U) * vb.scale_px) * sc).astype(np.int32)
        ok_a = (u_a >= 0) & (u_a < ds) & (v_a >= 0) & (v_a < ds)
        hull_mask_d = np.zeros((ds, ds), dtype=bool)
        hull_mask_d[v_a[ok_a], u_a[ok_a]] = True
        hull_mask_d = ndimage.binary_closing(hull_mask_d, iterations=1)
        mask_d = cv2.resize(vb.mask.astype(np.uint8), (ds, ds), interpolation=cv2.INTER_NEAREST) > 0
        ious.append(int(np.sum(mask_d & hull_mask_d)) / max(int(np.sum(mask_d | hull_mask_d)), 1))

        # Front-envelope depth from active visual hull (using hull_pts_all for elevated views & opposing views)
        pts_env = hull_pts_all if (not vb.is_cardinal) else hull_pts_cal
        u_c = np.round((vb.cx + (pts_env @ vb.R) * vb.scale_px) * sc).astype(np.int32)
        v_c = np.round((vb.cy - (pts_env @ vb.U) * vb.scale_px) * sc).astype(np.int32)
        z_vox = CAM_DIST_OBJ - (pts_env @ vb.F)
        ok_c = (u_c >= 0) & (u_c < ds) & (v_c >= 0) & (v_c < ds)
        z_front_d = np.full((ds, ds), np.inf, dtype=np.float32)
        np.minimum.at(z_front_d, (v_c[ok_c], u_c[ok_c]), z_vox[ok_c])

        z_raw_d = cv2.resize(vb.depth_raw_m, (ds, ds), interpolation=cv2.INTER_NEAREST)
        sd_d = cv2.resize(vb.sd_px, (ds, ds), interpolation=cv2.INTER_LINEAR)
        nrm_d = cv2.resize(vb.normals_cam, (ds, ds), interpolation=cv2.INTER_LINEAR)
        err_d = cv2.resize(vb.curve_err, (ds, ds), interpolation=cv2.INTER_LINEAR)

        fit_mask = mask_d & np.isfinite(z_front_d) & (sd_d < -2.5) & (nrm_d[..., 2] > 0.30) & (err_d < 0.14)
        if int(np.sum(fit_mask)) < 32:
            fit_mask = mask_d & np.isfinite(z_front_d)

        x_obs = z_raw_d[fit_mask].astype(np.float64)
        y_tgt = z_front_d[fit_mask].astype(np.float64)
        if len(x_obs) >= 16 and float(np.std(x_obs)) > 1e-6:
            w_fit = np.ones_like(x_obs)
            A_mat = np.column_stack([x_obs, np.ones_like(x_obs)])
            a_v, b_v = 1.0, 0.0
            for _ in range(6):
                sol, *_ = np.linalg.lstsq(A_mat * w_fit[:, None], y_tgt * w_fit, rcond=None)
                a_v, b_v = float(sol[0]), float(sol[1])
                resid = (a_v * x_obs + b_v) - y_tgt
                scale_r = max(float(np.median(np.abs(resid))) * 1.4826, 0.015)
                w_fit = 1.0 / (1.0 + (resid / scale_r) ** 2)
            z_span_obs = max(float(np.percentile(x_obs, 95) - np.percentile(x_obs, 5)), 1e-4)
            z_span_tgt = max(float(np.percentile(y_tgt, 95) - np.percentile(y_tgt, 5)), 0.05)
            max_a = 2.2 * (z_span_tgt / z_span_obs)
            # Enforce non-negative depth slope (Hilbert depth always increases away from camera)
            a_v = float(np.clip(a_v, 0.0, max_a))
            if a_v < 1e-4:
                b_v = float(np.median(y_tgt))
            else:
                b_v = float(np.median(y_tgt - a_v * x_obs))
            z_init = (a_v * vb.depth_raw_m + b_v).astype(np.float32)
        else:
            med_z = float(np.median(y_tgt)) if len(y_tgt) > 0 else CAM_DIST_OBJ
            z_init = np.full((T, T), med_z, dtype=np.float32)

        # Clamp depth outliers against visual-hull front envelope so hallucinated single-view depth
        # spikes (e.g. a center leg predicted 2m behind) cannot carve straight through solid struts!
        fin_d = np.isfinite(z_front_d)
        if np.any(fin_d):
            _, idx_nn = ndimage.distance_transform_edt(~fin_d, return_distances=True, return_indices=True)
            zf_fill = z_front_d[idx_nn[0], idx_nn[1]]
            zf_T = cv2.resize(zf_fill, (T, T), interpolation=cv2.INTER_LINEAR).astype(np.float32)
            z_init = np.clip(z_init, zf_T - 0.05, zf_T + 0.18)

        z_init = np.clip(z_init, CAM_DIST_OBJ - 0.85, CAM_DIST_OBJ + 0.85)
        vb.depth_cal = screened_poisson_ortho(
            z_init=z_init,
            normals_cam=vb.normals_cam,
            mask=vb.mask,
            scale_px=vb.scale_px,
            work_res=256,
            iters=44,
            lambda_depth=0.22,
            omega=1.62,
        )

    return {
        "view_ious": [round(float(x), 3) for x in ious],
        "mean_silhouette_iou": round(float(np.mean(ious)) if ious else 0.0, 3),
        **reg_diag,
    }


def screened_poisson_ortho(
    z_init: np.ndarray,
    normals_cam: np.ndarray,
    mask: np.ndarray,
    scale_px: float,
    work_res: int = 256,
    iters: int = 44,
    lambda_depth: float = 0.22,
    omega: float = 1.62,
) -> np.ndarray:
    """Orthographic Red-Black SOR Screened-Poisson normal-depth solver with bilateral edge gating."""
    T = z_init.shape[0]
    z0 = cv2.resize(z_init, (work_res, work_res), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    nrm = cv2.resize(normals_cam, (work_res, work_res), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    m = cv2.resize(mask.astype(np.uint8), (work_res, work_res), interpolation=cv2.INTER_NEAREST) > 0

    px_size = (T / float(work_res)) / max(scale_px, 1.0)
    nz = np.maximum(0.24, nrm[..., 2])
    gx = np.clip(nrm[..., 0] / nz, -2.8, 2.8) * px_size
    gy = np.clip(-nrm[..., 1] / nz, -2.8, 2.8) * px_size

    sigma_z = 0.045
    inv_2sig2 = 1.0 / (2.0 * sigma_z * sigma_z)

    dz_x = z0[:, 1:] - z0[:, :-1]
    nd_x = np.maximum(0.0, np.sum(nrm[:, :-1] * nrm[:, 1:], axis=-1))
    wx = np.exp(-(dz_x * dz_x) * inv_2sig2) * (0.25 + 0.75 * nd_x) * (m[:, :-1] & m[:, 1:]).astype(np.float32)
    dx_t = 0.5 * (gx[:, :-1] + gx[:, 1:])

    dz_y = z0[1:, :] - z0[:-1, :]
    nd_y = np.maximum(0.0, np.sum(nrm[:-1, :] * nrm[1:, :], axis=-1))
    wy = np.exp(-(dz_y * dz_y) * inv_2sig2) * (0.25 + 0.75 * nd_y) * (m[:-1, :] & m[1:, :]).astype(np.float32)
    dy_t = 0.5 * (gy[:-1, :] + gy[1:, :])

    wL, wR = wx[1:-1, :-1], wx[1:-1, 1:]
    wU, wD = wy[:-1, 1:-1], wy[1:, 1:-1]
    dL, dR = dx_t[1:-1, :-1], dx_t[1:-1, 1:]
    dU, dD = dy_t[:-1, 1:-1], dy_t[1:, 1:-1]

    lam = np.float32(lambda_depth)
    denom = wL + wR + wU + wD + lam
    rhs_const = lam * z0[1:-1, 1:-1] + wL * dL - wR * dR + wU * dU - wD * dD
    m_in = m[1:-1, 1:-1]

    yy, xx = np.indices((work_res - 2, work_res - 2))
    red_m = (((yy + xx) & 1) == 0) & m_in
    blk_m = (((yy + xx) & 1) == 1) & m_in

    z = z0.copy()
    for _ in range(iters):
        nb_sum = wL * z[1:-1, :-2] + wR * z[1:-1, 2:] + wU * z[:-2, 1:-1] + wD * z[2:, 1:-1]
        z_gs = (nb_sum + rhs_const) / denom
        z_in = z[1:-1, 1:-1]
        z_in[red_m] = z_in[red_m] + omega * (z_gs[red_m] - z_in[red_m])

        nb_sum = wL * z[1:-1, :-2] + wR * z[1:-1, 2:] + wU * z[:-2, 1:-1] + wD * z[2:, 1:-1]
        z_gs = (nb_sum + rhs_const) / denom
        z_in[blk_m] = z_in[blk_m] + omega * (z_gs[blk_m] - z_in[blk_m])

    return cv2.resize(z, (T, T), interpolation=cv2.INTER_LINEAR).astype(np.float32)


# ---------------------------------------------------------------------------
# Stage 4: Volumetric 192^3-224^3 Visual-Hull + Weighted TSDF + Articulated Cut
# ---------------------------------------------------------------------------
def build_tsdf_volume(
    views: List[ViewBundle],
    voxel_res: int = 192,
    articulated: bool = False,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Slab-vectorized 6-view visual-hull + depth-surface weighted TSDF volumetric carving.
    Convention: sdf < 0 INSIDE object, sdf > 0 OUTSIDE object.
    """
    V = int(voxel_res)
    extent = 1.18
    vox = extent / float(V)
    origin = np.array([-0.5 * extent, -0.5 * extent, -0.5 * extent], dtype=np.float32)

    xs = origin[0] + (np.arange(V, dtype=np.float32) + 0.5) * vox
    ys = origin[1] + (np.arange(V, dtype=np.float32) + 0.5) * vox
    zs = origin[2] + (np.arange(V, dtype=np.float32) + 0.5) * vox

    hull_sdf = np.full((V, V, V), -1e3, dtype=np.float32)
    front_carved = np.zeros((V, V, V), dtype=bool)
    tsdf_num = np.zeros((V, V, V), dtype=np.float32)
    tsdf_den = np.zeros((V, V, V), dtype=np.float32)
    fb_cut_outside = np.zeros((V, V, V), dtype=bool)
    fb_solid_core = np.ones((V, V, V), dtype=bool)

    trunc = 4.0 * vox
    depth_tol = 2.4 * vox
    slab = 24

    for z0 in range(0, V, slab):
        z1 = min(V, z0 + slab)
        gx, gy, gz = np.meshgrid(xs, ys, zs[z0:z1], indexing="ij")
        h_s = np.full(gx.shape, -1e3, dtype=np.float32)
        c_s = np.zeros(gx.shape, dtype=bool)
        tn_s = np.zeros(gx.shape, dtype=np.float32)
        td_s = np.zeros(gx.shape, dtype=np.float32)
        fb_s = np.zeros(gx.shape, dtype=bool)
        fbs_s = np.ones(gx.shape, dtype=bool)

        for vb in views:
            px_size = 1.0 / vb.scale_px
            u = vb.cx + (gx * vb.R[0] + gy * vb.R[1] + gz * vb.R[2]) * vb.scale_px
            v = vb.cy - (gx * vb.U[0] + gy * vb.U[1] + gz * vb.U[2]) * vb.scale_px
            z_vox = CAM_DIST_OBJ - (gx * vb.F[0] + gy * vb.F[1] + gz * vb.F[2])

            sd = _sample_2d_bilinear(vb.sd_px, u, v, fill=40.0)
            if vb.use_for_silhouette_carve:
                # Tight 1.1px margin on cardinals; generous 3.5-4.5px margin on elevated 3/4 views
                # so minor generative pose/perspective variance never pinches thin struts or box corners!
                if vb.is_cardinal:
                    tol_px = 1.1
                else:
                    tol_px = 3.5 if vb.reg_iou >= 0.88 else 4.5
                sd_obj = (sd - tol_px) * px_size
                h_s = np.maximum(h_s, sd_obj)

            if articulated and vb.name in ("FRONT", "BACK"):
                fb_s |= sd > -0.35
                fbs_s &= sd < -1.5

            # Safe interior margin for depth carving so thin rods never erode; elevated views always
            # contribute depth carving on interior & upward-facing top surfaces (crate lid, helmet crown).
            carve_margin = -2.5 if vb.is_cardinal else -3.5
            inside_carve = sd < carve_margin
            inside_band = sd < (-1.2 if vb.is_cardinal else -2.2)
            if np.any(inside_band):
                z_obs = _sample_2d_bilinear(vb.depth_cal, u, v, fill=CAM_DIST_OBJ + 2.0)
                nz = _sample_2d_bilinear(vb.normals_cam[..., 2], u, v, fill=0.0)
                diff = z_obs - z_vox  # > 0 in front of surface (empty space)
                if vb.is_cardinal or vb.use_for_silhouette_carve:
                    c_s |= inside_carve & (nz > 0.35) & (diff > depth_tol)
                else:
                    # For non-silhouette-carving elevated views (e.g. explorer with arm pose variance),
                    # restrict depth carving to upward-facing top surfaces (helmet crown, shoulders, backpack top)
                    ny_cam = _sample_2d_bilinear(vb.normals_cam[..., 1], u, v, fill=0.0)
                    c_s |= inside_carve & (nz > 0.35) & (ny_cam > 0.25) & (diff > depth_tol)

                in_band = inside_band & (nz > 0.25) & (np.abs(diff) <= trunc)
                if np.any(in_band):
                    edge_w = np.clip(-sd / 6.0, 0.15, 1.0)
                    w = (np.maximum(0.0, nz) ** 2) * edge_w * (1.2 if vb.is_cardinal else 0.85)
                    w = np.where(in_band, w, 0.0)
                    tn_s += w * np.clip(diff, -trunc, trunc)
                    td_s += w

        hull_sdf[:, :, z0:z1] = h_s
        front_carved[:, :, z0:z1] = c_s
        tsdf_num[:, :, z0:z1] = tn_s
        tsdf_den[:, :, z0:z1] = td_s
        fb_cut_outside[:, :, z0:z1] = fb_s
        fb_solid_core[:, :, z0:z1] = fbs_s

    occ_hull = hull_sdf <= 0.0
    occ = occ_hull & (~front_carved)

    has_tsdf = tsdf_den > 0.40
    tsdf_avg = np.zeros_like(tsdf_num)
    tsdf_avg[has_tsdf] = tsdf_num[has_tsdf] / tsdf_den[has_tsdf]
    occ &= ~(has_tsdf & (tsdf_avg > 0.75 * vox))

    # Silhouette-preserving depth-carving restoration:
    # Real surface concavities always have solid backing along cardinal rays; if a single-view
    # hallucinated depth spike wipes out an entire cardinal silhouette ray (e.g. tripod front leg
    # or explorer wrist), restore those hull voxels immediately!
    lost_xy = occ_hull.any(axis=2) & (~occ.any(axis=2))
    lost_yz = occ_hull.any(axis=0) & (~occ.any(axis=0))
    if np.any(lost_xy) or np.any(lost_yz):
        occ |= occ_hull & (lost_xy[:, :, None] | lost_yz[None, :, :])

    if articulated:
        occ &= ~fb_cut_outside
        occ = _keep_largest_component(occ)
        occ_pre_open = occ.copy()
        # Use gentle 0.8-voxel opening to separate arm/torso & leg/leg gaps cleanly without severing
        # thin wrists or gloved fingers, and protect solid extremities confirmed by FRONT & BACK!
        d_vox = (ndimage.distance_transform_edt(~occ) - ndimage.distance_transform_edt(occ)).astype(np.float32)
        occ_eroded = _keep_largest_component(d_vox < -0.8)
        if np.any(occ_eroded):
            d_er = (ndimage.distance_transform_edt(~occ_eroded) - ndimage.distance_transform_edt(occ_eroded)).astype(np.float32)
            occ_opened = (d_er < 0.8) & occ_pre_open
            # Preserve thin wrists/hands solidly inside both FRONT & BACK silhouettes
            occ = _keep_largest_component(occ_opened | (occ_pre_open & fb_solid_core))

    occ = _keep_largest_component(occ)
    if not np.any(occ):
        raise RuntimeError("Volumetric carving produced an empty volume — check input alignment/masks.")

    d_exact = (ndimage.distance_transform_edt(~occ) - ndimage.distance_transform_edt(occ)).astype(np.float32) * vox
    band = has_tsdf & (np.abs(d_exact) < 2.0 * vox)
    sdf = d_exact.copy()
    sdf[band] = 0.78 * d_exact[band] + 0.22 * tsdf_avg[band]
    sdf = ndimage.gaussian_filter(sdf, sigma=0.68).astype(np.float32)
    return sdf, origin, vox


def _keep_largest_component(occ: np.ndarray) -> np.ndarray:
    labeled, num = ndimage.label(occ)
    if num <= 1:
        return occ
    counts = np.bincount(labeled.ravel())
    counts[0] = 0
    return labeled == int(np.argmax(counts))


# ---------------------------------------------------------------------------
# Stage 5: Guaranteed-Watertight Marching Cubes, Taubin Smoothing, Decimation, UV
# ---------------------------------------------------------------------------
def taubin_smooth(vertices: np.ndarray, faces: np.ndarray, iters: int = 6, lam: float = 0.50, mu: float = -0.52) -> np.ndarray:
    """Volume-preserving Taubin smoothing via sparse graph Laplacian."""
    n_v = len(vertices)
    i0, i1, i2 = faces[:, 0], faces[:, 1], faces[:, 2]
    rows = np.concatenate([i0, i1, i1, i2, i2, i0])
    cols = np.concatenate([i1, i0, i2, i1, i0, i2])
    adj = sparse.csr_matrix((np.ones(len(rows), dtype=np.float32), (rows, cols)), shape=(n_v, n_v))
    adj.data[:] = 1.0
    deg = np.maximum(np.asarray(adj.sum(axis=1)).ravel(), 1.0).astype(np.float32)
    W = sparse.diags(1.0 / deg) @ adj

    v = vertices.astype(np.float32, copy=True)
    for _ in range(iters):
        v = v + lam * (W @ v - v)
        v = v + mu * (W @ v - v)
    return v


def _repair_watertight_manifold(cand: trimesh.Trimesh) -> trimesh.Trimesh:
    """Repair small non-manifold edges and cap boundary edge loops so decimated meshes stay watertight."""
    comps = cand.split(only_watertight=False)
    if len(comps) > 1:
        cand = max(comps, key=lambda c: len(c.faces))

    # Strip faces attached to any non-manifold edge (>2 incident faces) -> turns them into clean boundary loops
    for _ in range(3):
        if cand.is_watertight:
            break
        edges = cand.edges_sorted
        uniq, inv, cnt = np.unique(edges, axis=0, return_inverse=True, return_counts=True)
        nm_edge_ids = np.nonzero(cnt > 2)[0]
        if len(nm_edge_ids) == 0:
            break
        edge_is_nm = np.isin(inv, nm_edge_ids)
        face_is_nm = edge_is_nm.reshape(-1, 3).any(axis=1)
        keep_f = ~face_is_nm
        if int(np.sum(keep_f)) < 32:
            break
        cand = trimesh.Trimesh(vertices=cand.vertices, faces=cand.faces[keep_f], process=True)
        comps = cand.split(only_watertight=False)
        if len(comps) > 1:
            cand = max(comps, key=lambda c: len(c.faces))

    if not cand.is_watertight:
        trimesh.repair.fill_holes(cand)

    # Fan-cap any remaining simple boundary loops to their centroids with consistent outward winding
    if not cand.is_watertight:
        edges_sorted = cand.edges_sorted
        uniq, inv, cnt = np.unique(edges_sorted, axis=0, return_inverse=True, return_counts=True)
        b_mask = cnt[inv] == 1
        b_dir_edges = cand.edges[b_mask]  # directed (a -> b) from existing faces; cap needs (b -> a)
        if len(b_dir_edges) >= 3:
            adj: Dict[int, List[int]] = {}
            for a, b in b_dir_edges:
                adj.setdefault(int(b), []).append(int(a))
            used = set()
            new_verts = list(cand.vertices)
            new_faces = list(cand.faces)
            for start_v in list(adj.keys()):
                for nxt_v in adj[start_v]:
                    if (start_v, nxt_v) in used:
                        continue
                    loop = [start_v]
                    cur_u, cur_w = start_v, nxt_v
                    ok_loop = False
                    for _step in range(256):
                        used.add((cur_u, cur_w))
                        if cur_w == start_v:
                            ok_loop = True
                            break
                        loop.append(cur_w)
                        cands = [x for x in adj.get(cur_w, []) if (cur_w, x) not in used]
                        if not cands:
                            break
                        cur_u, cur_w = cur_w, cands[0]
                    if ok_loop and len(loop) >= 3:
                        if len(loop) == 3:
                            new_faces.append([loop[0], loop[1], loop[2]])
                        else:
                            c_idx = len(new_verts)
                            c_pos = np.mean(cand.vertices[loop], axis=0)
                            new_verts.append(c_pos)
                            k = len(loop)
                            for li in range(k):
                                new_faces.append([loop[li], loop[(li + 1) % k], c_idx])
            cand = trimesh.Trimesh(
                vertices=np.asarray(new_verts, dtype=np.float32),
                faces=np.asarray(new_faces, dtype=np.int32),
                process=True,
            )

    if cand.volume < 0.0:
        cand.invert()
    trimesh.repair.fix_winding(cand)
    trimesh.repair.fix_normals(cand)
    return cand


def extract_and_decimate_mesh(
    sdf: np.ndarray,
    origin: np.ndarray,
    vox: float,
    target_tris: int,
) -> trimesh.Trimesh:
    """Extract guaranteed-watertight closed manifold via padded Marching Cubes, Taubin smooth, and decimate."""
    pad = 2
    sdf_pad = np.pad(sdf, pad_width=pad, mode="constant", constant_values=float(vox * 4.0))
    verts_grid, faces, _, _ = marching_cubes(sdf_pad, level=0.0, allow_degenerate=False)
    verts = origin + (verts_grid - float(pad) + 0.5) * vox

    tm_mc = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    if tm_mc.volume < 0.0:
        tm_mc.invert()
    comps = tm_mc.split(only_watertight=False)
    if len(comps) > 1:
        tm_mc = max(comps, key=lambda c: len(c.faces))

    # 6-pass volume-preserving Taubin smoothing on the dense mesh gives glass-smooth organic curvature
    v_sm = taubin_smooth(tm_mc.vertices, tm_mc.faces, iters=6, lam=0.50, mu=-0.52)
    tm_smooth = trimesh.Trimesh(vertices=v_sm, faces=tm_mc.faces, process=True)
    if tm_smooth.volume < 0.0:
        tm_smooth.invert()

    # Quadric edge collapse decimation with watertight manifold preservation
    tm_out = tm_smooth
    if HAS_FAST_SIMP and len(tm_smooth.faces) > target_tris:
        decimated_ok = False
        # Stage A: single-pass simplification with manifold & loop-cap repair
        for tgt in (int(target_tris), int(target_tris * 1.15), int(target_tris * 1.30)):
            for agg in (5, 7, 9, 4):
                v_dec, f_dec = fast_simplification.simplify(
                    tm_smooth.vertices.astype(np.float32),
                    tm_smooth.faces.astype(np.int32),
                    target_count=tgt,
                    agg=agg,
                )
                cand = _repair_watertight_manifold(trimesh.Trimesh(vertices=v_dec, faces=f_dec, process=True))
                if cand.is_watertight and len(cand.faces) <= int(target_tris * 1.45):
                    tm_out = cand
                    decimated_ok = True
                    break
            if decimated_ok:
                break

        # Stage B: gradual 2-step decimation (prevents collapsing thin struts/brackets in one huge leap)
        if not decimated_ok:
            mid_tgt = int(max(target_tris * 1.8, len(tm_smooth.faces) * 0.45))
            v_m, f_m = fast_simplification.simplify(
                tm_smooth.vertices.astype(np.float32),
                tm_smooth.faces.astype(np.int32),
                target_count=mid_tgt,
                agg=5,
            )
            tm_mid = _repair_watertight_manifold(trimesh.Trimesh(vertices=v_m, faces=f_m, process=True))
            if tm_mid.is_watertight:
                for tgt in (int(target_tris), int(target_tris * 1.20), int(target_tris * 1.35)):
                    v_d2, f_d2 = fast_simplification.simplify(
                        tm_mid.vertices.astype(np.float32),
                        tm_mid.faces.astype(np.int32),
                        target_count=tgt,
                        agg=5,
                    )
                    cand = _repair_watertight_manifold(trimesh.Trimesh(vertices=v_d2, faces=f_d2, process=True))
                    if cand.is_watertight:
                        tm_out = cand
                        decimated_ok = True
                        break

        # Stage C: guaranteed-watertight SDF-resample Marching Cubes fallback if quadric collapse still tore
        if not decimated_ok:
            ratio = math.sqrt(float(target_tris) / max(float(len(tm_smooth.faces)), 1.0))
            zoom_f = float(np.clip(ratio, 0.35, 0.85))
            sdf_lo = ndimage.zoom(sdf, zoom_f, order=1).astype(np.float32)
            vox_lo = vox * (float(sdf.shape[0]) / float(sdf_lo.shape[0]))
            sdf_lo_pad = np.pad(sdf_lo, pad_width=pad, mode="constant", constant_values=float(vox_lo * 4.0))
            vg_lo, f_lo, _, _ = marching_cubes(sdf_lo_pad, level=0.0, allow_degenerate=False)
            v_lo = origin + (vg_lo - float(pad) + 0.5) * vox_lo
            tm_lo = trimesh.Trimesh(vertices=v_lo, faces=f_lo, process=True)
            comps_lo = tm_lo.split(only_watertight=False)
            if len(comps_lo) > 1:
                tm_lo = max(comps_lo, key=lambda c: len(c.faces))
            v_lo_sm = taubin_smooth(tm_lo.vertices, tm_lo.faces, iters=4, lam=0.50, mu=-0.52)
            tm_lo = trimesh.Trimesh(vertices=v_lo_sm, faces=tm_lo.faces, process=True)
            if tm_lo.is_watertight:
                tm_out = tm_lo

    if tm_out.volume < 0.0:
        tm_out.invert()
    trimesh.repair.fix_winding(tm_out)
    trimesh.repair.fix_normals(tm_out)
    return tm_out


def unwrap_uv_atlas(vertices: np.ndarray, faces: np.ndarray, atlas_res: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray, str]:
    """Generate non-overlapping UV atlas via xatlas (8px padding) with 6-face box fallback."""
    v32 = np.ascontiguousarray(vertices, dtype=np.float32)
    f32 = np.ascontiguousarray(faces, dtype=np.uint32)

    if HAS_XATLAS:
        try:
            atlas = xatlas.Atlas()
            atlas.add_mesh(v32, f32)
            c_opt = xatlas.ChartOptions()
            p_opt = xatlas.PackOptions()
            p_opt.padding = 8
            p_opt.resolution = int(atlas_res)
            p_opt.bilinear = True
            p_opt.blockAlign = True
            atlas.generate(chart_options=c_opt, pack_options=p_opt)
            vmapping, indices, uvs = atlas[0]
            if len(indices) == len(f32) and np.all(np.isfinite(uvs)):
                uvs = np.clip(uvs.astype(np.float32), 0.0005, 0.9995)
                return v32[vmapping], indices.astype(np.int32), uvs, "xatlas"
        except Exception as exc:
            print(f"[reconstruct_prop] xatlas fallback triggered: {exc}")

    # Clean 6-face box-projected 3x2 UV atlas fallback
    bmin = v32.min(axis=0)
    span = np.maximum(v32.max(axis=0) - bmin, 1e-5)
    vn = (v32 - bmin) / span

    p0, p1, p2 = v32[f32[:, 0]], v32[f32[:, 1]], v32[f32[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    dom = np.argmax(np.abs(fn), axis=1)
    sgn = (fn[np.arange(len(fn)), dom] >= 0).astype(np.int32)
    cell = dom * 2 + sgn

    new_v = v32[f32.ravel()]
    new_f = np.arange(len(new_v), dtype=np.int32).reshape(-1, 3)
    vn_exp = vn[f32.ravel()]
    cell_exp = np.repeat(cell, 3)
    dom_exp = np.repeat(dom, 3)

    u_loc = np.where(dom_exp == 0, vn_exp[:, 2], np.where(dom_exp == 1, vn_exp[:, 0], vn_exp[:, 0]))
    v_loc = np.where(dom_exp == 0, vn_exp[:, 1], np.where(dom_exp == 1, vn_exp[:, 2], vn_exp[:, 1]))
    pad = 0.04
    u_out = ((cell_exp % 3) + pad + u_loc * (1.0 - 2 * pad)) / 3.0
    v_out = ((cell_exp // 3) + pad + v_loc * (1.0 - 2 * pad)) / 2.0
    return new_v, new_f, np.stack([u_out, v_out], axis=-1).astype(np.float32), "box6_atlas"


# ---------------------------------------------------------------------------
# Stage 6: Multi-View Confidence-Weighted PBR Baking + Push-Pull Seam Dilation
# ---------------------------------------------------------------------------
def _rasterize_view_zbuffer(vertices: np.ndarray, faces: np.ndarray, vb: ViewBundle) -> np.ndarray:
    """Fast orthographic Z-buffer for occlusion visibility gating during multi-view projection."""
    T = vb.mask.shape[0]
    u = vb.cx + (vertices @ vb.R) * vb.scale_px
    v = vb.cy - (vertices @ vb.U) * vb.scale_px
    z = CAM_DIST_OBJ - (vertices @ vb.F)

    zf = (z[faces[:, 0]] + z[faces[:, 1]] + z[faces[:, 2]]) / 3.0
    order = np.argsort(-zf)
    f_ord = faces[order]
    z_tri = zf[order]

    zbuf_f = np.full((T, T), 10.0, dtype=np.float32)
    pts = np.stack(
        [
            np.stack([np.round(u[f_ord[:, 0]]), np.round(v[f_ord[:, 0]])], axis=-1),
            np.stack([np.round(u[f_ord[:, 1]]), np.round(v[f_ord[:, 1]])], axis=-1),
            np.stack([np.round(u[f_ord[:, 2]]), np.round(v[f_ord[:, 2]])], axis=-1),
        ],
        axis=1,
    ).astype(np.int32)
    for poly, zv in zip(pts, z_tri):
        cv2.fillConvexPoly(zbuf_f, poly, float(zv))
    return zbuf_f


def push_pull_seam_dilation(img_f: np.ndarray, valid_mask: np.ndarray) -> np.ndarray:
    """Hierarchical push-pull image pyramid gutter dilation (zero mipmap dark UV seams)."""
    levels_col = [np.where(valid_mask[..., None], img_f, 0.0).astype(np.float32)]
    levels_w = [valid_mask.astype(np.float32)]

    cur_c, cur_w = levels_col[0], levels_w[0]
    while min(cur_c.shape[0], cur_c.shape[1]) > 4:
        nh = max(2, cur_c.shape[0] // 2)
        nw = max(2, cur_c.shape[1] // 2)
        c_down = cv2.resize(cur_c, (nw, nh), interpolation=cv2.INTER_AREA)
        w_down = cv2.resize(cur_w, (nw, nh), interpolation=cv2.INTER_AREA)
        norm_c = np.where(w_down[..., None] > 1e-6, c_down / np.maximum(w_down[..., None], 1e-6), 0.0)
        new_w = (w_down > 1e-6).astype(np.float32)
        levels_col.append(norm_c.astype(np.float32))
        levels_w.append(new_w)
        cur_c, cur_w = norm_c, new_w

    filled = levels_col[-1].copy()
    if np.any(levels_w[-1] < 0.5):
        mean_c = levels_col[-1][levels_w[-1] > 0.5].mean(axis=0) if np.any(levels_w[-1] > 0.5) else np.zeros(img_f.shape[2], dtype=np.float32)
        filled[levels_w[-1] < 0.5] = mean_c

    for lvl in range(len(levels_col) - 2, -1, -1):
        th, tw = levels_col[lvl].shape[:2]
        up = cv2.resize(filled, (tw, th), interpolation=cv2.INTER_LINEAR)
        w_m = levels_w[lvl][..., None]
        filled = levels_col[lvl] * w_m + up * (1.0 - w_m)
    return filled


def compute_smooth_vertex_normals(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    p0, p1, p2 = vertices[faces[:, 0]], vertices[faces[:, 1]], vertices[faces[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0).astype(np.float32)
    vn = np.zeros_like(vertices, dtype=np.float32)
    np.add.at(vn, faces[:, 0], fn)
    np.add.at(vn, faces[:, 1], fn)
    np.add.at(vn, faces[:, 2], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-8)


def _sample_sdf_ao(sdf: np.ndarray, origin: np.ndarray, vox: float, P: np.ndarray, N: np.ndarray) -> np.ndarray:
    V = sdf.shape[0]
    radii = [1.8 * vox, 3.8 * vox, 6.8 * vox, 10.5 * vox]
    weights = [1.0, 0.80, 0.60, 0.42]
    ao_acc = np.zeros(len(P), dtype=np.float32)
    for r, w in zip(radii, weights):
        gc = (P + N * r - origin[None, :]) / vox - 0.5
        ix = np.clip(np.round(gc[:, 0]).astype(np.int32), 0, V - 1)
        iy = np.clip(np.round(gc[:, 1]).astype(np.int32), 0, V - 1)
        iz = np.clip(np.round(gc[:, 2]).astype(np.int32), 0, V - 1)
        ao_acc += w * np.clip(1.0 - sdf[ix, iy, iz] / max(r, 1e-5), 0.0, 1.0)
    return np.clip(1.0 - (ao_acc / sum(weights)) * 0.72, 0.20, 1.0).astype(np.float32)


def bake_pbr_atlases(
    verts: np.ndarray,
    faces: np.ndarray,
    uvs: np.ndarray,
    views: List[ViewBundle],
    sdf: np.ndarray,
    origin: np.ndarray,
    vox: float,
    atlas_res: int,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Confidence-weighted (pow(max(0, dot(viewDir, wn)), 2.5)) multi-view PBR atlas baking + push-pull dilation."""
    A = int(atlas_res)
    v_nrm = compute_smooth_vertex_normals(verts, faces)

    p0, p1, p2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    uv0, uv1, uv2 = uvs[faces[:, 0]], uvs[faces[:, 1]], uvs[faces[:, 2]]
    e1, e2 = p1 - p0, p2 - p0
    du1, dv1 = uv1[:, 0] - uv0[:, 0], uv1[:, 1] - uv0[:, 1]
    du2, dv2 = uv2[:, 0] - uv0[:, 0], uv2[:, 1] - uv0[:, 1]
    det = du1 * dv2 - du2 * dv1
    inv_det = np.where(np.abs(det) > 1e-9, 1.0 / np.where(np.abs(det) > 1e-9, det, 1.0), 0.0)
    tri_T = (e1 * dv2[:, None] - e2 * dv1[:, None]) * inv_det[:, None]
    tri_B = (-e1 * du2[:, None] + e2 * du1[:, None]) * inv_det[:, None]

    tri_id_map = np.full((A, A), -1, dtype=np.int32)
    uv_px = np.stack([uvs[:, 0] * (A - 1), uvs[:, 1] * (A - 1)], axis=-1)
    polys = np.round(uv_px[faces]).astype(np.int32)
    for tid, poly in enumerate(polys):
        cv2.fillConvexPoly(tri_id_map, poly, int(tid))

    ys, xs = np.nonzero(tri_id_map >= 0)
    tids = tri_id_map[ys, xs]
    n_tex = len(tids)

    a0, a1, a2 = uv_px[faces[tids, 0]], uv_px[faces[tids, 1]], uv_px[faces[tids, 2]]
    px_f = np.stack([xs.astype(np.float32), ys.astype(np.float32)], axis=-1)
    v0p, v1p, v2p = a1 - a0, a2 - a0, px_f - a0
    d00 = np.sum(v0p * v0p, axis=1)
    d01 = np.sum(v0p * v1p, axis=1)
    d11 = np.sum(v1p * v1p, axis=1)
    d20 = np.sum(v2p * v0p, axis=1)
    d21 = np.sum(v2p * v1p, axis=1)
    denom = d00 * d11 - d01 * d01
    safe_d = np.where(np.abs(denom) > 1e-8, denom, 1.0)
    b1 = np.clip(np.where(np.abs(denom) > 1e-8, (d11 * d20 - d01 * d21) / safe_d, 1.0 / 3.0), 0.0, 1.0)
    b2 = np.clip(np.where(np.abs(denom) > 1e-8, (d00 * d21 - d01 * d20) / safe_d, 1.0 / 3.0), 0.0, 1.0)
    b0 = np.clip(1.0 - b1 - b2, 0.0, 1.0)
    bsum = np.maximum(b0 + b1 + b2, 1e-6)
    b0 /= bsum
    b1 /= bsum
    b2 /= bsum

    f_t = faces[tids]
    P_tex = (verts[f_t[:, 0]] * b0[:, None] + verts[f_t[:, 1]] * b1[:, None] + verts[f_t[:, 2]] * b2[:, None]).astype(np.float32)
    N_tex = (v_nrm[f_t[:, 0]] * b0[:, None] + v_nrm[f_t[:, 1]] * b1[:, None] + v_nrm[f_t[:, 2]] * b2[:, None]).astype(np.float32)
    N_tex /= np.maximum(np.linalg.norm(N_tex, axis=1, keepdims=True), 1e-8)

    T_tex = tri_T[tids] - np.sum(tri_T[tids] * N_tex, axis=1, keepdims=True) * N_tex
    t_len = np.linalg.norm(T_tex, axis=1, keepdims=True)
    alt = np.where(np.abs(N_tex[:, 1:2]) < 0.9, np.array([[0.0, 1.0, 0.0]], dtype=np.float32), np.array([[1.0, 0.0, 0.0]], dtype=np.float32))
    alt_T = np.cross(alt, N_tex)
    alt_T /= np.maximum(np.linalg.norm(alt_T, axis=1, keepdims=True), 1e-8)
    T_tex = np.where(t_len > 1e-6, T_tex / np.maximum(t_len, 1e-6), alt_T)
    B_cross = np.cross(N_tex, T_tex)
    B_tex = B_cross * np.where(np.sum(B_cross * tri_B[tids], axis=1, keepdims=True) < 0.0, -1.0, 1.0)

    zbufs = [_rasterize_view_zbuffer(verts, faces, vb) for vb in views]

    acc_alb = np.zeros((n_tex, 3), dtype=np.float32)
    acc_nrm_w = np.zeros((n_tex, 3), dtype=np.float32)
    acc_orm = np.zeros((n_tex, 3), dtype=np.float32)
    acc_w = np.zeros(n_tex, dtype=np.float32)
    fb_alb = np.zeros((n_tex, 3), dtype=np.float32)
    fb_orm = np.zeros((n_tex, 3), dtype=np.float32)
    fb_w = np.zeros(n_tex, dtype=np.float32)

    for vb, zbuf in zip(views, zbufs):
        u = vb.cx + (P_tex @ vb.R) * vb.scale_px
        v = vb.cy - (P_tex @ vb.U) * vb.scale_px
        z_vox = CAM_DIST_OBJ - (P_tex @ vb.F)

        ndot = N_tex @ vb.F
        sd = _sample_2d_bilinear(vb.sd_px, u, v, fill=50.0)
        z_b = _sample_2d_bilinear(zbuf, u, v, fill=0.0)

        sd_vis_lim = 3.0 if (vb.is_cardinal or vb.use_for_silhouette_carve) else -0.5
        vis = (z_vox <= z_b + 0.028) & (sd <= sd_vis_lim) & (ndot > 0.02)
        edge_feather = np.clip((-sd + 3.0) / 8.0, 0.15, 1.0)
        if vb.is_cardinal:
            view_boost = np.full(n_tex, 1.35, dtype=np.float32)
        else:
            # Elevated views dominate upward-facing top surfaces (crate lid, helmet crown, tripod top)
            # while letting pixel-locked cardinals dominate vertical walls and articulated limbs!
            top_w = np.clip((N_tex[:, 1] - 0.15) / 0.45, 0.0, 1.0)
            base_el = 1.0 if vb.use_for_silhouette_carve else 0.55
            view_boost = (base_el + 0.95 * top_w).astype(np.float32)
        w_v = np.where(vis, np.power(np.maximum(0.0, ndot), 2.5) * edge_feather * view_boost, 0.0).astype(np.float32)

        alb_s = _sample_2d_bilinear(vb.albedo.astype(np.float32) / 255.0, u, v, fill=0.5)
        orm_s = _sample_2d_bilinear(vb.orm.astype(np.float32) / 255.0, u, v, fill=0.5)
        ncam_s = _sample_2d_bilinear(vb.normals_cam, u, v, fill=0.0)
        nw_s = ncam_s[:, 0:1] * vb.R[None, :] + ncam_s[:, 1:2] * vb.U[None, :] + ncam_s[:, 2:3] * vb.F[None, :]
        nw_s /= np.maximum(np.linalg.norm(nw_s, axis=1, keepdims=True), 1e-8)

        acc_alb += alb_s * w_v[:, None]
        acc_orm += orm_s * w_v[:, None]
        acc_nrm_w += nw_s * w_v[:, None]
        acc_w += w_v

        w_fb = np.where(sd <= 6.0, np.power(np.maximum(0.05, ndot + 0.2), 1.5) * view_boost, 0.01).astype(np.float32)
        fb_alb += alb_s * w_fb[:, None]
        fb_orm += orm_s * w_fb[:, None]
        fb_w += w_fb

    has_vis = acc_w > 1e-5
    tex_alb = np.where(has_vis[:, None], acc_alb / np.maximum(acc_w[:, None], 1e-5), fb_alb / np.maximum(fb_w[:, None], 1e-5))
    tex_orm = np.where(has_vis[:, None], acc_orm / np.maximum(acc_w[:, None], 1e-5), fb_orm / np.maximum(fb_w[:, None], 1e-5))

    nw_blend = np.where(has_vis[:, None], acc_nrm_w / np.maximum(acc_w[:, None], 1e-5), N_tex)
    nw_blend /= np.maximum(np.linalg.norm(nw_blend, axis=1, keepdims=True), 1e-8)
    nw_final = 0.55 * nw_blend + 0.45 * N_tex
    nw_final /= np.maximum(np.linalg.norm(nw_final, axis=1, keepdims=True), 1e-8)
    tn_vec = np.stack(
        [
            np.sum(nw_final * T_tex, axis=1),
            np.sum(nw_final * B_tex, axis=1),
            np.maximum(0.1, np.sum(nw_final * N_tex, axis=1)),
        ],
        axis=-1,
    )
    tn_vec /= np.maximum(np.linalg.norm(tn_vec, axis=1, keepdims=True), 1e-8)
    tex_tnrm = np.clip(tn_vec * 0.5 + 0.5, 0.0, 1.0)

    sdf_ao = _sample_sdf_ao(sdf, origin, vox, P_tex, N_tex)
    ao_final = np.clip(sdf_ao * (0.65 + 0.35 * tex_orm[:, 0]), 0.18, 1.0)
    metal_raw = np.clip(tex_orm[:, 2], 0.0, 1.0)
    rough_raw = np.clip(tex_orm[:, 1], 0.04, 0.96)
    is_metal = metal_raw > 0.55
    is_dielectric = metal_raw < 0.20
    metal_final = np.where(is_dielectric, 0.0, np.where(is_metal, np.clip(metal_raw, 0.80, 0.98), metal_raw))
    rough_final = np.where(is_metal, np.clip(rough_raw, 0.05, 0.40), np.where(is_dielectric, np.clip(rough_raw, 0.52, 0.92), rough_raw))
    is_visor = (metal_final > 0.85) & (rough_final < 0.14)
    tex_tnrm[is_visor] = np.array([0.5, 0.5, 1.0], dtype=np.float32)

    tex_orm_final = np.stack([ao_final, rough_final, metal_final], axis=-1).astype(np.float32)

    valid_uv = tri_id_map >= 0
    alb_atlas = np.zeros((A, A, 3), dtype=np.float32)
    nrm_atlas = np.zeros((A, A, 3), dtype=np.float32)
    orm_atlas = np.zeros((A, A, 3), dtype=np.float32)
    alb_atlas[ys, xs] = tex_alb
    nrm_atlas[ys, xs] = tex_tnrm
    orm_atlas[ys, xs] = tex_orm_final

    alb_u8 = np.clip(np.round(push_pull_seam_dilation(alb_atlas, valid_uv) * 255.0), 0, 255).astype(np.uint8)
    nrm_u8 = np.clip(np.round(push_pull_seam_dilation(nrm_atlas, valid_uv) * 255.0), 0, 255).astype(np.uint8)
    orm_u8 = np.clip(np.round(push_pull_seam_dilation(orm_atlas, valid_uv) * 255.0), 0, 255).astype(np.uint8)

    vx = np.clip(np.round(uvs[:, 0] * (A - 1)).astype(np.int32), 0, A - 1)
    vy = np.clip(np.round(uvs[:, 1] * (A - 1)).astype(np.int32), 0, A - 1)
    return alb_u8, nrm_u8, orm_u8, alb_u8[vy, vx]


# ---------------------------------------------------------------------------
# Full End-to-End 6-View Sheet -> Watertight .glb Reconstructor
# ---------------------------------------------------------------------------
def reconstruct_from_sheets(
    name: str,
    turnaround_img: Image.Image,
    depth_img: Image.Image,
    normals_img: Image.Image,
    orm_img: Optional[Image.Image],
    out_glb: Path,
    build_log_dir: Path,
    height_m: float,
    articulated: bool = False,
    voxel_res: int = 192,
    target_tris: Optional[int] = None,
    atlas_res: Optional[int] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    if target_tris is None:
        target_tris = 18000 if (articulated or name == "explorer") else 8000
    if atlas_res is None:
        atlas_res = 2048 if (articulated or name == "explorer") else 1024

    print(f"[reconstruct_prop:{name}] Slicing 3x2 views & smart matting (articulated={articulated})...")
    t_rgba = np.asarray(turnaround_img.convert("RGBA"), dtype=np.uint8)
    d_rgb = np.asarray(depth_img.convert("RGB"), dtype=np.uint8)
    n_rgb = np.asarray(normals_img.convert("RGB"), dtype=np.uint8)
    o_rgb = np.asarray(orm_img.convert("RGB"), dtype=np.uint8) if orm_img is not None else None

    views, slice_diag = slice_and_normalize_views(t_rgba, d_rgb, n_rgb, o_rgb, tile_res=512)
    print(
        f"  heightSpread={slice_diag['cardinal_height_spread_pct']}%  "
        f"hilbertP95Err={slice_diag['hilbert_p95_err']}  normUnitFrac={slice_diag['normal_unit_frac']}  "
        f"axisLock={slice_diag['turntable_axis_lock']}  nrmFlip=({slice_diag['normal_x_flipped']},{slice_diag['normal_y_flipped']})"
    )

    print(f"[reconstruct_prop:{name}] Cardinal self-check, elevated pose/scale registration & Screened-Poisson...")
    cal_diag = calibrate_and_refine_depths(views, coarse_res=112, articulated=articulated)
    e4, e5 = cal_diag["elev4_reg"], cal_diag["elev5_reg"]
    print(
        f"  sideAz={cal_diag['side_orientation_az']} (rz={cal_diag['side_asym_rz']}, rx={cal_diag['side_asym_rx']})\n"
        f"  elev4=(az={e4['az_deg']:+.1f}, el={e4['el_deg']:.1f}, s={e4['scale_px']:.1f}px, iou={e4['iou_self']}, tol={e4['iou_tol']}, ncc={e4['ncc']}, carve={e4['use_for_silhouette_carve']})\n"
        f"  elev5=(az={e5['az_deg']:+.1f}, el={e5['el_deg']:.1f}, s={e5['scale_px']:.1f}px, iou={e5['iou_self']}, tol={e5['iou_tol']}, ncc={e5['ncc']}, carve={e5['use_for_silhouette_carve']})\n"
        f"  viewIoUs={cal_diag['view_ious']}  meanIoU={cal_diag['mean_silhouette_iou']}"
    )

    print(f"[reconstruct_prop:{name}] Volumetric {voxel_res}^3 visual-hull + weighted TSDF carving...")
    sdf, origin, vox = build_tsdf_volume(views, voxel_res=voxel_res, articulated=articulated)

    print(f"[reconstruct_prop:{name}] Marching Cubes + 6-pass Taubin + watertight decimate (target={target_tris:,} tris)...")
    tm_raw = extract_and_decimate_mesh(sdf, origin, vox, target_tris=target_tris)
    is_watertight = bool(tm_raw.is_watertight)

    print(f"[reconstruct_prop:{name}] UV unwrapping @ {atlas_res}x{atlas_res} & 6-view PBR baking...")
    v_uv, f_uv, uvs_atlas, uv_method = unwrap_uv_atlas(tm_raw.vertices, tm_raw.faces, atlas_res=atlas_res)
    alb_u8, nrm_u8, orm_u8, v_cols = bake_pbr_atlases(
        verts=v_uv,
        faces=f_uv,
        uvs=uvs_atlas,
        views=views,
        sdf=sdf,
        origin=origin,
        vox=vox,
        atlas_res=atlas_res,
    )
    ar_i, ag_i, ab_i = alb_u8[..., 0].astype(np.int16), alb_u8[..., 1].astype(np.int16), alb_u8[..., 2].astype(np.int16)
    magenta_texels = int(np.sum((ar_i > ag_i + 25) & (ab_i > ag_i + 25)))
    if slice_diag.get("magenta_bg_detected") and magenta_texels > 0:
        alb_u8 = despill_magenta_rgb(alb_u8, np.ones(alb_u8.shape[:2], dtype=bool), True)
        vx = np.clip(np.round(uvs_atlas[:, 0] * (atlas_res - 1)).astype(np.int32), 0, atlas_res - 1)
        vy = np.clip(np.round(uvs_atlas[:, 1] * (atlas_res - 1)).astype(np.int32), 0, atlas_res - 1)
        v_cols = alb_u8[vy, vx]
        ar_i, ag_i, ab_i = alb_u8[..., 0].astype(np.int16), alb_u8[..., 1].astype(np.int16), alb_u8[..., 2].astype(np.int16)
        magenta_texels = int(np.sum((ar_i > ag_i + 25) & (ab_i > ag_i + 25)))
    print(f"  baked atlas magenta_texels={magenta_texels}")

    # Scale uniformly to --height-m, center XZ at 0, place feet/bottom cleanly at y = 0.000
    bmin = v_uv.min(axis=0)
    bmax = v_uv.max(axis=0)
    scale_m = float(height_m) / max(float(bmax[1] - bmin[1]), 1e-6)
    v_final = v_uv.copy()
    v_final[:, 0] = (v_final[:, 0] - 0.5 * (bmin[0] + bmax[0])) * scale_m
    v_final[:, 1] = (v_final[:, 1] - bmin[1]) * scale_m
    v_final[:, 2] = (v_final[:, 2] - 0.5 * (bmin[2] + bmax[2])) * scale_m

    signed_vol = float(tm_raw.volume * (scale_m ** 3))

    # trimesh flips V on glTF export (v_gltf = 1 - v_trimesh); atlas uses glTF top-down V
    uv_trimesh = np.column_stack([uvs_atlas[:, 0], 1.0 - uvs_atlas[:, 1]]).astype(np.float32)

    alb_pil = Image.fromarray(alb_u8, mode="RGB")
    nrm_pil = Image.fromarray(nrm_u8, mode="RGB")
    orm_pil = Image.fromarray(orm_u8, mode="RGB")

    pbr_mat = trimesh.visual.material.PBRMaterial(
        name=f"{name}_pbr",
        baseColorTexture=alb_pil,
        normalTexture=nrm_pil,
        metallicRoughnessTexture=orm_pil,
        occlusionTexture=orm_pil,
        metallicFactor=1.0,
        roughnessFactor=1.0,
    )
    export_mesh = trimesh.Trimesh(
        vertices=v_final,
        faces=f_uv,
        vertex_normals=compute_smooth_vertex_normals(v_final, f_uv),
        process=False,
    )
    export_mesh.visual = trimesh.visual.TextureVisuals(uv=uv_trimesh, material=pbr_mat)

    out_glb.parent.mkdir(parents=True, exist_ok=True)
    glb_bytes = export_mesh.export(file_type="glb")
    out_glb.write_bytes(glb_bytes)

    elapsed_s = round(time.perf_counter() - t0, 2)
    stats = {
        "name": name,
        "out_glb": str(out_glb),
        "glb_kb": round(len(glb_bytes) / 1024.0, 1),
        "triangles": int(len(f_uv)),
        "vertices": int(len(v_final)),
        "is_watertight": is_watertight,
        "signed_volume_m3": round(signed_vol, 5),
        "height_m": round(float(v_final[:, 1].max() - v_final[:, 1].min()), 4),
        "min_y_m": round(float(v_final[:, 1].min()), 5),
        "voxel_res": int(voxel_res),
        "articulated": bool(articulated),
        "uv_method": uv_method,
        "atlas_res": int(atlas_res),
        "elapsed_seconds": elapsed_s,
        **slice_diag,
        **cal_diag,
    }

    turntable = render_mesh_turntable(v_final, f_uv, vertex_colors=v_cols, tile_size=320)
    sheet_path = build_log_dir / f"07_prop_{name}_sheet.png"
    render_prop_diagnostic_sheet(
        name=name,
        turnaround_img=turnaround_img,
        depth_img=depth_img,
        normals_img=normals_img,
        mesh_turntable_img=turntable,
        stats=stats,
        out_path=sheet_path,
        orm_img=orm_img,
    )
    stats["diagnostic_sheet"] = str(sheet_path)
    print(
        f"[reconstruct_prop:{name}] DONE in {elapsed_s:.2f}s -> {out_glb.name} "
        f"({stats['triangles']:,} tris, watertight={is_watertight}, vol={stats['signed_volume_m3']:.4f}m^3, "
        f"h={stats['height_m']:.3f}m, {stats['glb_kb']:.1f} KB)"
    )
    return stats


# ---------------------------------------------------------------------------
# Synthetic Procedural Prop Stand-Ins & Exact Per-Pixel Z-Buffer 3x2 Renderer
# ---------------------------------------------------------------------------
def _make_part(
    mesh: trimesh.Trimesh,
    albedo: Tuple[int, int, int],
    orm: Tuple[int, int, int],
    transform: Optional[np.ndarray] = None,
) -> Tuple[trimesh.Trimesh, Tuple[int, int, int], Tuple[int, int, int]]:
    m = mesh.copy()
    if transform is not None:
        m.apply_transform(transform)
    return m, albedo, orm


def _t_mat(tx: float = 0.0, ty: float = 0.0, tz: float = 0.0, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> np.ndarray:
    M = trimesh.transformations.euler_matrix(math.radians(rx), math.radians(ry), math.radians(rz))
    M[:3, 3] = [tx, ty, tz]
    return M


def build_synthetic_explorer_parts() -> List[Tuple[trimesh.Trimesh, Tuple[int, int, int], Tuple[int, int, int]]]:
    """Articulated A-pose EVA explorer (clear arm-torso & leg-leg gaps, gold visor, PLSS backpack)."""
    suit = (224, 222, 214)
    trim = (214, 96, 44)
    dark = (54, 58, 66)
    alloy = (148, 156, 166)
    visor = (218, 166, 56)

    orm_suit = (235, 212, 0)
    orm_dark = (220, 226, 0)
    orm_alloy = (235, 76, 232)
    orm_visor = (250, 18, 245)

    parts = []
    parts.append(_make_part(trimesh.creation.icosphere(subdivisions=3, radius=0.145), suit, orm_suit, _t_mat(0.0, 0.85, 0.01)))
    parts.append(_make_part(trimesh.creation.icosphere(subdivisions=3, radius=0.125), visor, orm_visor, _t_mat(0.0, 0.855, 0.058)))
    parts.append(_make_part(trimesh.creation.cylinder(radius=0.112, height=0.06, sections=24), alloy, orm_alloy, _t_mat(0.0, 0.715, 0.0, rx=90)))
    parts.append(_make_part(trimesh.creation.capsule(height=0.28, radius=0.165, count=[16, 20]), suit, orm_suit, _t_mat(0.0, 0.44, 0.0, rx=90)))
    parts.append(_make_part(trimesh.creation.box(extents=[0.22, 0.16, 0.10]), alloy, orm_alloy, _t_mat(0.0, 0.50, 0.135)))
    parts.append(_make_part(trimesh.creation.box(extents=[0.18, 0.06, 0.04]), trim, orm_suit, _t_mat(0.0, 0.53, 0.185)))
    parts.append(_make_part(trimesh.creation.icosphere(subdivisions=2, radius=0.155), suit, orm_suit, _t_mat(0.0, 0.18, 0.0)))
    parts.append(_make_part(trimesh.creation.box(extents=[0.27, 0.40, 0.16]), suit, orm_suit, _t_mat(0.0, 0.48, -0.18)))
    parts.append(_make_part(trimesh.creation.box(extents=[0.285, 0.06, 0.175]), trim, orm_suit, _t_mat(0.0, 0.62, -0.18)))
    for sx in (-0.078, 0.078):
        parts.append(_make_part(trimesh.creation.cylinder(radius=0.052, height=0.33, sections=16), alloy, orm_alloy, _t_mat(sx, 0.47, -0.24, rx=90)))

    for side in (-1.0, 1.0):
        parts.append(_make_part(trimesh.creation.icosphere(subdivisions=2, radius=0.090), trim, orm_suit, _t_mat(side * 0.215, 0.60, 0.0)))
        parts.append(_make_part(trimesh.creation.capsule(height=0.22, radius=0.064, count=[12, 16]), suit, orm_suit, _t_mat(side * 0.28, 0.47, 0.0, rx=90, rz=side * 24)))
        parts.append(_make_part(trimesh.creation.capsule(height=0.22, radius=0.058, count=[12, 16]), suit, orm_suit, _t_mat(side * 0.365, 0.27, 0.03, rx=82, rz=side * 18)))
        parts.append(_make_part(trimesh.creation.icosphere(subdivisions=2, radius=0.060), dark, orm_dark, _t_mat(side * 0.405, 0.12, 0.06)))

    for side in (-1.0, 1.0):
        parts.append(_make_part(trimesh.creation.capsule(height=0.28, radius=0.084, count=[14, 18]), suit, orm_suit, _t_mat(side * 0.125, -0.02, 0.0, rx=90, rz=side * 7)))
        parts.append(_make_part(trimesh.creation.icosphere(subdivisions=2, radius=0.078), trim, orm_suit, _t_mat(side * 0.145, -0.18, 0.02)))
        parts.append(_make_part(trimesh.creation.capsule(height=0.28, radius=0.074, count=[14, 18]), suit, orm_suit, _t_mat(side * 0.16, -0.35, 0.0, rx=90, rz=side * 4)))
        parts.append(_make_part(trimesh.creation.box(extents=[0.135, 0.10, 0.23]), dark, orm_dark, _t_mat(side * 0.165, -0.52, 0.04)))

    return parts


def build_synthetic_tripod_parts() -> List[Tuple[trimesh.Trimesh, Tuple[int, int, int], Tuple[int, int, int]]]:
    """Exoplanet survey tripod with sturdy splayed alloy legs, leveling hub, and spectrometer head."""
    alloy = (142, 150, 158)
    dark = (46, 50, 56)
    amber = (224, 152, 38)
    lens = (38, 72, 118)

    orm_alloy = (235, 74, 228)
    orm_dark = (225, 175, 40)
    orm_amber = (240, 128, 30)
    orm_lens = (250, 18, 238)

    parts = []
    for k in range(3):
        ang = math.radians(k * 120.0 + 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        top = np.array([ca * 0.085, 0.36, sa * 0.085], dtype=np.float64)
        bot = np.array([ca * 0.40, -0.52, sa * 0.40], dtype=np.float64)
        vec = bot - top
        length = float(np.linalg.norm(vec))
        mid = 0.5 * (top + bot)
        z_axis = np.array([0.0, 0.0, 1.0])
        dir_u = vec / length
        axis = np.cross(z_axis, dir_u)
        angle = math.acos(float(np.clip(np.dot(z_axis, dir_u), -1.0, 1.0)))
        R_mat = trimesh.transformations.rotation_matrix(angle, axis) if np.linalg.norm(axis) > 1e-6 else np.eye(4)
        R_mat[:3, 3] = mid
        parts.append(_make_part(trimesh.creation.cylinder(radius=0.042, height=length, sections=16), alloy, orm_alloy, R_mat))
        parts.append(_make_part(trimesh.creation.cylinder(radius=0.062, height=0.045, sections=16), dark, orm_dark, _t_mat(bot[0], bot[1] + 0.02, bot[2], rx=90)))

    parts.append(_make_part(trimesh.creation.cylinder(radius=0.125, height=0.11, sections=20), dark, orm_dark, _t_mat(0.0, 0.36, 0.0, rx=90)))
    parts.append(_make_part(trimesh.creation.cylinder(radius=0.052, height=0.22, sections=18), alloy, orm_alloy, _t_mat(0.0, 0.49, 0.0, rx=90)))
    parts.append(_make_part(trimesh.creation.cylinder(radius=0.065, height=0.065, sections=18), amber, orm_amber, _t_mat(0.0, 0.46, 0.0, rx=90)))
    parts.append(_make_part(trimesh.creation.box(extents=[0.25, 0.19, 0.29]), dark, orm_dark, _t_mat(0.0, 0.65, 0.0)))
    parts.append(_make_part(trimesh.creation.box(extents=[0.27, 0.055, 0.23]), amber, orm_amber, _t_mat(0.0, 0.725, -0.01)))
    parts.append(_make_part(trimesh.creation.cylinder(radius=0.075, height=0.16, sections=20), alloy, orm_alloy, _t_mat(0.0, 0.65, 0.18)))
    parts.append(_make_part(trimesh.creation.icosphere(subdivisions=2, radius=0.062), lens, orm_lens, _t_mat(0.0, 0.65, 0.248)))
    return parts


def build_synthetic_crate_parts() -> List[Tuple[trimesh.Trimesh, Tuple[int, int, int], Tuple[int, int, int]]]:
    """Rugged orbital expedition equipment crate with latches, handles & corner bumpers."""
    body = (92, 104, 96)
    bumper = (46, 50, 54)
    amber = (218, 138, 42)
    latch = (164, 172, 180)

    orm_body = (232, 198, 15)
    orm_bumper = (220, 224, 0)
    orm_amber = (240, 145, 20)
    orm_latch = (240, 68, 236)

    parts = []
    parts.append(_make_part(trimesh.creation.box(extents=[0.84, 0.50, 0.56]), body, orm_body, _t_mat(0.0, 0.0, 0.0)))
    parts.append(_make_part(trimesh.creation.box(extents=[0.88, 0.11, 0.60]), bumper, orm_bumper, _t_mat(0.0, 0.22, 0.0)))
    parts.append(_make_part(trimesh.creation.box(extents=[0.86, 0.08, 0.58]), amber, orm_amber, _t_mat(0.0, 0.06, 0.0)))
    for sx in (-0.41, 0.41):
        for sz in (-0.27, 0.27):
            parts.append(_make_part(trimesh.creation.box(extents=[0.11, 0.56, 0.11]), bumper, orm_bumper, _t_mat(sx, 0.0, sz)))
    for sz in (-0.30, 0.30):
        for sx in (-0.22, 0.22):
            parts.append(_make_part(trimesh.creation.box(extents=[0.08, 0.15, 0.05]), latch, orm_latch, _t_mat(sx, 0.14, sz)))
    for sx in (-0.24, 0.24):
        parts.append(_make_part(trimesh.creation.box(extents=[0.18, 0.05, 0.07]), latch, orm_latch, _t_mat(sx, 0.295, 0.0)))
    return parts


def _rasterize_ortho_exact_zbuf(
    verts: np.ndarray,
    faces: np.ndarray,
    f_alb: np.ndarray,
    f_orm: np.ndarray,
    fn: np.ndarray,
    R: np.ndarray,
    U: np.ndarray,
    F: np.ndarray,
    tile_px: int,
    scale_px: float,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Exact per-pixel barycentric Z-buffer orthographic renderer for synthetic 3x2 sheets.
    Produces zero depth-sort slivers and exact Hilbert depth + 9-anchor normals even on
    intersecting boxes, cylinders, and capsules.
    """
    cx = tile_px * 0.5
    cy = tile_px * 0.5
    u = cx + (verts @ R) * scale_px
    v = cy - (verts @ U) * scale_px
    z_cam = CAM_DIST_OBJ - (verts @ F)

    nx = fn @ R
    ny = fn @ U
    nz = fn @ F
    keep = nz > 0.01
    fk = faces[keep]
    nxk, nyk, nzk = nx[keep], ny[keep], nz[keep]
    albk = f_alb[keep]
    ormk = f_orm[keep]

    t_alb = np.zeros((tile_px, tile_px, 4), dtype=np.uint8)
    t_z = np.full((tile_px, tile_px), 8.0, dtype=np.float32)
    t_nrm = np.full((tile_px, tile_px, 3), (128, 128, 255), dtype=np.uint8)
    t_orm = np.full((tile_px, tile_px, 3), (235, 195, 0), dtype=np.uint8)

    n_rgb = np.stack(
        [
            np.clip(np.round((1.0 - nxk) * 0.5 * 255.0), 0, 255),
            np.clip(np.round((1.0 + nyk) * 0.5 * 255.0), 0, 255),
            np.clip(np.round((1.0 + np.clip(nzk, 0.0, 1.0)) * 0.5 * 255.0), 0, 255),
        ],
        axis=-1,
    ).astype(np.uint8)
    shade = 0.88 + 0.14 * np.clip(nzk, 0.0, 1.0)
    alb_lit = np.clip(albk.astype(np.float32) * shade[:, None], 0, 255).astype(np.uint8)

    # Exact per-pixel Z-buffered triangle rasterization inside each triangle's tight 2D bbox
    u0, u1, u2 = u[fk[:, 0]], u[fk[:, 1]], u[fk[:, 2]]
    v0, v1, v2 = v[fk[:, 0]], v[fk[:, 1]], v[fk[:, 2]]
    z0, z1, z2 = z_cam[fk[:, 0]], z_cam[fk[:, 1]], z_cam[fk[:, 2]]

    for i in range(len(fk)):
        x0, x1, x2 = float(u0[i]), float(u1[i]), float(u2[i])
        y0, y1, y2 = float(v0[i]), float(v1[i]), float(v2[i])
        area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        if abs(area) < 1e-4:
            continue
        bx0 = max(0, int(math.floor(min(x0, x1, x2))))
        bx1 = min(tile_px - 1, int(math.ceil(max(x0, x1, x2))))
        by0 = max(0, int(math.floor(min(y0, y1, y2))))
        by1 = min(tile_px - 1, int(math.ceil(max(y0, y1, y2))))
        if bx0 > bx1 or by0 > by1:
            continue

        xs = np.arange(bx0, bx1 + 1, dtype=np.float32)[None, :] + 0.5
        ys = np.arange(by0, by1 + 1, dtype=np.float32)[:, None] + 0.5
        inv_a = 1.0 / area
        w0 = ((x1 - xs) * (y2 - ys) - (y1 - ys) * (x2 - xs)) * inv_a
        w1 = ((x2 - xs) * (y0 - ys) - (y2 - ys) * (x0 - xs)) * inv_a
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            continue

        zp = w0 * z0[i] + w1 * z1[i] + w2 * z2[i]
        sub_z = t_z[by0 : by1 + 1, bx0 : bx1 + 1]
        upd = inside & (zp < sub_z)
        if not np.any(upd):
            continue

        sub_z[upd] = zp[upd]
        sub_a = t_alb[by0 : by1 + 1, bx0 : bx1 + 1]
        sub_a[upd] = (alb_lit[i, 0], alb_lit[i, 1], alb_lit[i, 2], 255)
        sub_n = t_nrm[by0 : by1 + 1, bx0 : bx1 + 1]
        sub_n[upd] = n_rgb[i]
        sub_o = t_orm[by0 : by1 + 1, bx0 : bx1 + 1]
        sub_o[upd] = ormk[i]

    return t_alb, t_z, t_nrm, t_orm


def render_synthetic_3x2_sheets(
    parts: List[Tuple[trimesh.Trimesh, Tuple[int, int, int], Tuple[int, int, int]]],
    tile_px: int = 448,
) -> Tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
    """Render procedural 3D stand-in with exact per-pixel Z-buffer into 3x2 perception sheets."""
    all_v, all_f, all_alb, all_orm = [], [], [], []
    v_off = 0
    for mesh, alb, orm in parts:
        v = mesh.vertices.astype(np.float32)
        f = mesh.faces.astype(np.int32)
        all_v.append(v)
        all_f.append(f + v_off)
        all_alb.append(np.tile(np.array(alb, dtype=np.uint8), (len(f), 1)))
        all_orm.append(np.tile(np.array(orm, dtype=np.uint8), (len(f), 1)))
        v_off += len(v)

    verts = np.concatenate(all_v, axis=0)
    faces = np.concatenate(all_f, axis=0)
    f_alb = np.concatenate(all_alb, axis=0)
    f_orm = np.concatenate(all_orm, axis=0)

    bmin, bmax = verts.min(axis=0), verts.max(axis=0)
    center = 0.5 * (bmin + bmax)
    max_ext = float(np.max(bmax - bmin))
    verts = (verts - center) / max(max_ext, 1e-5)

    p0, p1, p2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-8)

    sheet_alb = np.zeros((tile_px * 2, tile_px * 3, 4), dtype=np.uint8)
    sheet_dep = np.full((tile_px * 2, tile_px * 3, 3), 255, dtype=np.uint8)
    sheet_nrm = np.full((tile_px * 2, tile_px * 3, 3), (128, 128, 255), dtype=np.uint8)
    sheet_orm = np.full((tile_px * 2, tile_px * 3, 3), (235, 195, 0), dtype=np.uint8)

    scale_px = tile_px * 0.72
    for idx, (_, az, el, _) in enumerate(CANONICAL_VIEWS):
        R, U, F = camera_basis(az, el)
        t_alb, t_z, t_nrm, t_orm = _rasterize_ortho_exact_zbuf(
            verts, faces, f_alb, f_orm, fn, R, U, F, tile_px=tile_px, scale_px=scale_px
        )
        # Simulate unaligned NB3 metric depth scale (1.6x + 0.30m) so affine calibration is truly exercised
        t_dep_rgb = encode_hilbert_barron_rgb(t_z * 1.6 + 0.30, depth_scale=1.0)

        r_i, c_i = idx // 3, idx % 3
        y0, y1 = r_i * tile_px, (r_i + 1) * tile_px
        x0, x1 = c_i * tile_px, (c_i + 1) * tile_px
        sheet_alb[y0:y1, x0:x1] = t_alb
        sheet_dep[y0:y1, x0:x1] = t_dep_rgb
        sheet_nrm[y0:y1, x0:x1] = t_nrm
        sheet_orm[y0:y1, x0:x1] = t_orm

    return (
        Image.fromarray(sheet_alb, mode="RGBA"),
        Image.fromarray(sheet_dep, mode="RGB"),
        Image.fromarray(sheet_nrm, mode="RGB"),
        Image.fromarray(sheet_orm, mode="RGB"),
    )


def run_synthetic_suite(args: argparse.Namespace) -> List[Dict[str, Any]]:
    props_dir = Path(args.out).parent if args.out else (WORLD_DIR / "public" / "props")
    build_log_dir = Path(args.build_log_dir)
    props_dir.mkdir(parents=True, exist_ok=True)
    build_log_dir.mkdir(parents=True, exist_ok=True)

    specs = [
        ("explorer", build_synthetic_explorer_parts, 1.82, True, 192, 18000, 1024),
        ("tripod", build_synthetic_tripod_parts, 1.35, False, 192, 8000, 1024),
        ("crate", build_synthetic_crate_parts, 0.45, False, 160, 6000, 1024),
    ]
    if args.name and args.name != "all":
        specs = [s for s in specs if s[0] == args.name]
        if not specs:
            specs = [("explorer", build_synthetic_explorer_parts, 1.82, True, 192, 18000, 1024)]

    results = []
    for pname, builder, h_m, is_art, vres, t_tris, a_res in specs:
        print(f"\n=== Synthetic 6-view TSDF verification: {pname} ({h_m}m, articulated={is_art}) ===")
        parts = builder()
        turn_img, dep_img, nrm_img, orm_img = render_synthetic_3x2_sheets(parts, tile_px=448)
        out_path = props_dir / f"{pname}.glb"
        stats = reconstruct_from_sheets(
            name=pname,
            turnaround_img=turn_img,
            depth_img=dep_img,
            normals_img=nrm_img,
            orm_img=orm_img,
            out_glb=out_path,
            build_log_dir=build_log_dir,
            height_m=args.height_m if (args.name != "all" and args.height_m is not None) else h_m,
            articulated=True if args.articulated else is_art,
            voxel_res=args.voxel_res or vres,
            target_tris=args.target_tris or t_tris,
            atlas_res=args.atlas_res or a_res,
        )
        results.append(stats)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="6-view TSDF 3D prop reconstructor -> watertight PBR .glb")
    parser.add_argument("--name", type=str, default="all", help="Prop name (explorer|tripod|crate|all for --synthetic)")
    parser.add_argument("--turnaround", type=str, default=None, help="Path to 3x2 turnaround PNG")
    parser.add_argument("--depth", type=str, default=None, help="Path to 3x2 Hilbert RGB depth PNG")
    parser.add_argument("--normals", type=str, default=None, help="Path to 3x2 9-anchor OpenGL normals PNG")
    parser.add_argument("--orm", type=str, default=None, help="Optional path to 3x2 PBR ORM PNG")
    parser.add_argument("--out", type=str, default=None, help="Output .glb path")
    parser.add_argument("--build-log-dir", type=str, default=str(WORLD_DIR / "build-log"))
    parser.add_argument("--height-m", type=float, default=None, help="Target physical height in meters")
    parser.add_argument("--articulated", action="store_true", help="Enable front/back silhouette gap cut + 1.2-vox opening")
    parser.add_argument("--voxel-res", type=int, default=None, help="Voxel grid resolution (default 192; up to 224)")
    parser.add_argument("--target-tris", type=int, default=None, help="Target decimated triangle count")
    parser.add_argument("--atlas-res", type=int, default=None, help="UV atlas resolution (2048 explorer, 1024 relics)")
    parser.add_argument("--synthetic", action="store_true", help="Run full end-to-end synthetic 6-view TSDF test & export stand-in GLBs")
    args = parser.parse_args()

    if args.synthetic:
        run_synthetic_suite(args)
        return

    if not (args.turnaround and args.depth and args.normals):
        raise SystemExit("Provide --turnaround, --depth, and --normals (or pass --synthetic).")

    pname = args.name if args.name != "all" else Path(args.turnaround).stem
    out_glb = Path(args.out) if args.out else (WORLD_DIR / "public" / "props" / f"{pname}.glb")
    default_h = {"explorer": 1.82, "tripod": 1.35, "crate": 0.45}.get(pname, 1.0)
    height_m = args.height_m if args.height_m is not None else default_h

    turn_img = Image.open(args.turnaround)
    dep_img = Image.open(args.depth)
    nrm_img = Image.open(args.normals)
    orm_img = Image.open(args.orm) if args.orm and Path(args.orm).exists() else None

    reconstruct_from_sheets(
        name=pname,
        turnaround_img=turn_img,
        depth_img=dep_img,
        normals_img=nrm_img,
        orm_img=orm_img,
        out_glb=out_glb,
        build_log_dir=Path(args.build_log_dir),
        height_m=height_m,
        articulated=args.articulated or (pname == "explorer"),
        voxel_res=args.voxel_res or 192,
        target_tris=args.target_tris,
        atlas_res=args.atlas_res,
    )


if __name__ == "__main__":
    main()
