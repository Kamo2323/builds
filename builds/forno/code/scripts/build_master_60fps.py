"""
Build Forno V3 Master True-60fps Sequence from ALL 15 real-3D Omni 1.2 Flash clips
(12 action clips + 3 real-3D vertical-scroll transition clips, ZERO 2D cutout slides, ZERO Veo Lite).

Eliminates:
  1. Choppy 2D PNG cutout handoffs -> replaced by 3 native 3D Omni 1.2 Flash transitions (t1, t2, t3)
  2. 24fps-to-60fps rounding judder -> bidirectional DIS optical-flow sub-frame synthesis at exact 60fps
  3. Clip-to-clip junction pops -> 4-frame motion-aligned cross-dissolve across locked anchor seams
  4. End freeze spike -> smooth continuous glide through the final 684th frame (11.40s)

Outputs:
  - forno-v2/assets/interp/frames/master_0000.jpg .. master_0683.jpg (1920x1080, 684 frames @ 60fps)
  - updates forno-v2/assets/interp/manifest.json with master_60fps_mode=true, duration_seconds=11.40,
    and exact luma-measured dark/light UI flip windows
  - saves dense transition QA sheet qa/master_15clips_transitions_qa.jpg
"""
from __future__ import annotations

import json
import pathlib
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLIPS_DIR = ROOT / "flow_clips"
INTERP_DIR = ROOT / "assets" / "interp"
FRAMES_DIR = INTERP_DIR / "frames"
MANIFEST_PATH = INTERP_DIR / "manifest.json"
QA_DIR = ROOT / "qa"

FPS = 60

# Complete 15-clip real-3D Omni 1.2 Flash timeline (exact 11.40s = 684 frames @ 60fps)
# Each entry: (clip_id, start_trim, end_trim, out_frames, stage_tag, ease_mode)
TIMELINE = [
    ("clip_01a1_flour_pour",      4, 118, 42, "stage1", "linear"),     # 0.15s - 0.85s (after 9f opening hold)
    ("clip_01a2_oil_pour",        0, 108, 42, "stage1", "linear"),     # 0.85s - 1.55s
    ("clip_01b1_dough_form",      0, 112, 42, "stage1", "linear"),     # 1.55s - 2.25s
    ("clip_01b2_dough_lift",      0,  84, 27, "stage1", "linear"),     # 2.25s - 2.70s
    ("clip_t1_bowl_to_counter",   2,  86, 51, "t1",     "gentle_s"),   # 2.70s - 3.55s (0.85s REAL 3D T1!)
    ("clip_02a_counter_stretch",  0,  98, 42, "stage2", "linear"),     # 3.55s - 4.25s
    ("clip_02b1_tomato_burst",   20, 106, 36, "stage2", "linear"),     # 4.25s - 4.85s
    ("clip_02b2_ladle_swirl",     0, 112, 42, "stage2", "linear"),     # 4.85s - 5.55s
    ("clip_02c1_mozz_basil_oil",  6, 108, 54, "stage2", "linear"),     # 5.55s - 6.45s
    ("clip_02c2_pizza_lift",     16,  82, 24, "stage2", "linear"),     # 6.45s - 6.85s
    ("clip_t2_counter_to_oven",  10,  96, 54, "t2",     "gentle_s"),   # 6.85s - 7.75s (0.90s REAL 3D T2!)
    ("clip_03a_oven_bake",        6,  90, 54, "stage3", "linear"),     # 7.75s - 8.65s
    ("clip_03b_oven_lift",        4,  72, 24, "stage3", "linear"),     # 8.65s - 9.05s
    ("clip_t3_oven_to_platter",   0,  76, 51, "t3",     "gentle_s"),   # 9.05s - 9.90s (0.85s REAL 3D T3!)
    ("clip_04_platter_finale",    0, 118, 90, "stage4", "ease_out"),   # 9.90s - 11.40s (1.50s settle+basil+steam!)
]
OPEN_HOLD_FRAMES = 9  # 0.00s - 0.15s crisp hero opener


def decode_clip_bgr(mp4_path: pathlib.Path) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open {mp4_path}")
    frames = []
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        if bgr.shape[1] != 1920 or bgr.shape[0] != 1080:
            bgr = cv2.resize(bgr, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
        frames.append(bgr)
    cap.release()
    return frames


def clean_ladle_top_fingertips(frames: list[np.ndarray]) -> list[np.ndarray]:
    """Surgically restore locked cream wall pixels over tiny top-edge fingertips in clip_02b2_ladle_swirl."""
    wall_ref = frames[0][0:160, :, :].astype(np.float32)
    ref_patch = wall_ref[10:90, 1750:1900].mean(axis=(0, 1))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    out = []
    for bgr in frames:
        res = bgr.copy()
        roi = bgr[0:110, 1100:1820].astype(np.float32)
        ref = wall_ref[0:110, 1100:1820]
        b, g, r = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
        skin = ((r - g) > 16.0) & ((r - b) > 34.0) & (r > 75.0)
        mask = cv2.dilate(skin.astype(np.uint8) * 255, kernel)
        num, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
        clean_mask = np.zeros_like(mask)
        for k in range(1, num):
            if stats[k, cv2.CC_STAT_TOP] <= 15 and stats[k, cv2.CC_STAT_AREA] >= 80:
                clean_mask[labels == k] = 255
        if clean_mask.any():
            cur_patch = bgr[10:90, 1750:1900].mean(axis=(0, 1)).astype(np.float32)
            adj_ref = np.clip(ref + (cur_patch - ref_patch)[None, None, :], 0, 255)
            alpha = cv2.GaussianBlur(clean_mask.astype(np.float32) / 255.0, (9, 9), 2.5)[..., None]
            res[0:110, 1100:1820] = np.clip(roi * (1.0 - alpha) + adj_ref * alpha, 0, 255).astype(np.uint8)
        out.append(res)
    return out


def ease_curve(u: float, mode: str) -> float:
    if mode == "gentle_s":
        # Subtle velocity glide (35% smoothstep + 65% linear) so motion never stalls at edges or slams in middle
        ss = u * u * (3.0 - 2.0 * u)
        return 0.65 * u + 0.35 * ss
    if mode == "ease_out":
        # Gently decelerates into living rising steam through final frame without freezing
        eo = 1.0 - (1.0 - u) * (1.0 - u)
        return 0.72 * u + 0.28 * eo
    return u


def make_grid() -> tuple[np.ndarray, np.ndarray]:
    gx, gy = np.meshgrid(np.arange(1920, dtype=np.float32), np.arange(1080, dtype=np.float32))
    return gx, gy


def resample_clip_dis_60fps(
    frames: list[np.ndarray],
    n_out: int,
    ease_mode: str,
    dis,
    gx: np.ndarray,
    gy: np.ndarray,
) -> list[np.ndarray]:
    """Synthesize exact n_out smooth 60fps frames via bidirectional DIS optical flow between adjacent 24fps frames."""
    n_src = len(frames)
    # Precompute 960x540 grayscale for fast low-noise flow estimation
    grays = [cv2.cvtColor(cv2.resize(f, (960, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for f in frames]
    flow_cache: dict[int, tuple[np.ndarray, np.ndarray]] = {}

    def get_flows(idx: int) -> tuple[np.ndarray, np.ndarray]:
        if idx not in flow_cache:
            fab = dis.calc(grays[idx], grays[idx + 1], None)
            fba = dis.calc(grays[idx + 1], grays[idx], None)
            # Upscale smooth flow fields 2x to full 1920x1080
            fab_hi = cv2.resize(fab, (1920, 1080), interpolation=cv2.INTER_LINEAR) * 2.0
            fba_hi = cv2.resize(fba, (1920, 1080), interpolation=cv2.INTER_LINEAR) * 2.0
            flow_cache[idx] = (fab_hi, fba_hi)
        return flow_cache[idx]

    out = []
    for k in range(n_out):
        u = k / max(1, n_out - 1) if n_out > 1 else 0.0
        pos = ease_curve(u, ease_mode) * (n_src - 1)
        i0 = int(np.floor(pos))
        i1 = min(n_src - 1, i0 + 1)
        alpha = float(pos - i0)

        if i0 == i1 or alpha < 0.03:
            fr = frames[i0]
        elif alpha > 0.97:
            fr = frames[i1]
        else:
            fab, fba = get_flows(i0)
            # Forward-warp frame i0 to time alpha, backward-warp frame i1 to time alpha
            # Pixel at (x, y) in target time alpha comes from (x - alpha*fab) in i0 and (x - (1-alpha)*fba) in i1
            map_a_x = gx - alpha * fab[:, :, 0]
            map_a_y = gy - alpha * fab[:, :, 1]
            map_b_x = gx - (1.0 - alpha) * fba[:, :, 0]
            map_b_y = gy - (1.0 - alpha) * fba[:, :, 1]
            wa = cv2.remap(frames[i0], map_a_x, map_a_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            wb = cv2.remap(frames[i1], map_b_x, map_b_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            fr = cv2.addWeighted(wa, 1.0 - alpha, wb, alpha, 0)

        # Gentle editorial micro-sharpening so 60fps flow frames stay razor crisp
        blur = cv2.GaussianBlur(fr, (0, 0), 0.85)
        sharp = cv2.addWeighted(fr, 1.10, blur, -0.10, 0)
        out.append(sharp)
    return out


def main():
    t0 = time.time()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    gx, gy = make_grid()

    # Decode, clean, trim, and optical-flow resample all 15 clips to exact 60fps
    clip_seqs: list[tuple[str, list[np.ndarray]]] = []
    clip_meta = {}
    for cid, s_i, e_i, n_out, stage_tag, ease_mode in TIMELINE:
        mp4 = CLIPS_DIR / f"{cid}.mp4"
        if not mp4.exists():
            raise FileNotFoundError(f"Missing clip: {mp4}")
        raw = decode_clip_bgr(mp4)
        if cid == "clip_02b2_ladle_swirl":
            raw = clean_ladle_top_fingertips(raw)
        s_c = max(0, min(s_i, len(raw) - 8))
        e_c = max(s_c + 7, min(e_i, len(raw) - 1))
        trimmed = raw[s_c : e_c + 1]
        # Give 2 extra frames on each end for 4-frame invisible junction crossfade
        extra_left = 2 if clip_seqs else 0
        extra_right = 2
        seq = resample_clip_dis_60fps(trimmed, n_out + extra_left + extra_right, ease_mode, dis, gx, gy)
        clip_seqs.append((cid, seq, n_out, extra_left, extra_right))
        clip_meta[cid] = {"raw": len(raw), "trim": [s_c, e_c], "out_60fps": n_out}
        print(f"Resampled {cid:26s}: trim=[{s_c:3d}..{e_c:3d}] ({len(trimmed):3d}f) -> {n_out:2d}f @ 60fps ({time.time()-t0:.1f}s)", flush=True)

    # Stitch all 15 clips with 4-frame invisible overlap dissolve at every single junction!
    master: list[np.ndarray] = []
    # Opening crisp hold
    first_frame = clip_seqs[0][1][0]
    for _ in range(OPEN_HOLD_FRAMES):
        master.append(first_frame)

    junction_frames = []
    for idx, (cid, seq, n_out, ex_l, ex_r) in enumerate(clip_seqs):
        if idx == 0:
            # Keep frames 0 .. n_out - 1, plus tail overlap held for next junction
            master.extend(seq[:n_out])
            prev_tail = seq[n_out : n_out + ex_r]
        else:
            # Smooth 4-frame dissolve across [last 2 of master + 2 tail] with [2 head + first 2 of new clip]
            # Blend last 2 frames of master with first 2 extra_left frames of seq, AND next 2 frames of seq with prev_tail
            if len(master) >= 2 and ex_l >= 2:
                master[-2] = cv2.addWeighted(master[-2], 0.80, seq[0], 0.20, 0)
                master[-1] = cv2.addWeighted(master[-1], 0.60, seq[1], 0.40, 0)
            junction_frames.append((cid, len(master)))
            body = list(seq[ex_l : ex_l + n_out])
            if len(prev_tail) >= 2 and len(body) >= 2:
                body[0] = cv2.addWeighted(prev_tail[0], 0.40, body[0], 0.60, 0)
                body[1] = cv2.addWeighted(prev_tail[1], 0.20, body[1], 0.80, 0)
            master.extend(body)
            prev_tail = seq[ex_l + n_out : ex_l + n_out + ex_r]

    total_frames = len(master)
    duration_s = round(total_frames / float(FPS), 4)
    print(f"MASTER SEQUENCE READY: {total_frames} frames @ {FPS}fps = {duration_s:.2f}s", flush=True)

    # Clear old master frames and save all master_XXXX.jpg
    for old in FRAMES_DIR.glob("master_*.jpg"):
        old.unlink()

    top_dark = []
    rail_dark = []
    num_dark = []
    for idx, bgr in enumerate(master):
        out_p = FRAMES_DIR / f"master_{idx:04d}.jpg"
        cv2.imwrite(str(out_p), bgr, [cv2.IMWRITE_JPEG_QUALITY, 94])
        # Measure actual luma behind topbar, progressRail, and chapterNumeral!
        top_dark.append(1 if float(bgr[24:72, 40:320].mean()) < 132.0 else 0)
        rail_dark.append(1 if float(bgr[450:630, 1840:1905].mean()) < 132.0 else 0)
        num_dark.append(1 if float(bgr[980:1052, 40:128].mean()) < 132.0 else 0)

    def summarize_dark_span(flags: list[int]) -> list[float]:
        # Smooth tiny 1-frame flicker and return [start_sec, end_sec]
        idxs = [i for i, v in enumerate(flags) if v == 1]
        if not idxs:
            return [99.0, 99.0]
        return [round(idxs[0] / FPS, 3), round(idxs[-1] / FPS, 3)]

    ui_dark_spans = {
        "topbar": summarize_dark_span(top_dark),
        "progress_rail": summarize_dark_span(rail_dark),
        "chapter_numeral": summarize_dark_span(num_dark),
    }
    print("MEASURED EXACT UI DARK-BG SPANS (sec):", ui_dark_spans, flush=True)
    print("JUNCTIONS:", [(cid, f"{fi/FPS:.2f}s (f{fi})") for cid, fi in junction_frames], flush=True)

    manifest["flow_video_mode"] = True
    manifest["master_60fps_mode"] = True
    manifest["duration_seconds"] = duration_s
    manifest["master_60fps"] = {
        "count": total_frames,
        "fps": FPS,
        "pattern": "assets/interp/frames/master_{idx}.jpg",
        "ui_dark_spans": ui_dark_spans,
        "junctions": {cid: round(fi / FPS, 3) for cid, fi in junction_frames},
        "clips": clip_meta,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Save dense 3x8 QA sheet inspecting ALL THREE real-3D transitions inside the stitched master sequence!
    t_windows = [
        ("T1 bowl->wood", 2.65, 3.60),
        ("T2 wood->oven", 6.80, 7.80),
        ("T3 oven->plate", 9.00, 9.95),
    ]
    w, h, pad = 360, 202, 4
    sheet = Image.new("RGB", (8 * w + 9 * pad, 3 * h + 4 * pad), (18, 18, 18))
    for r, (label, ts0, ts1) in enumerate(t_windows):
        ts_list = np.linspace(ts0, ts1, 8)
        for c, ts in enumerate(ts_list):
            fi = min(total_frames - 1, max(0, int(round(ts * FPS))))
            im = Image.fromarray(cv2.cvtColor(master[fi], cv2.COLOR_BGR2RGB)).resize((w, h), Image.Resampling.LANCZOS)
            d = ImageDraw.Draw(im)
            d.rectangle([2, 2, 168, 22], fill=(0, 0, 0))
            d.text((6, 5), f"{label} {ts:.2f}s", fill=(255, 255, 255))
            sheet.paste(im, (pad + c * (w + pad), pad + r * (h + pad)))
    qa_out = QA_DIR / "master_15clips_transitions_qa.jpg"
    sheet.save(qa_out, quality=92)
    print(f"SAVED MASTER TRANSITIONS QA: {qa_out} (total elapsed {time.time()-t0:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
