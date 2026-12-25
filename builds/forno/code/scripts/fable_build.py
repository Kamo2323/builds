"""Build the final 60 fps picture sequence.

Steps (run from forno-v2):
  python scripts/fable_build.py grade      grade every source frame into assets/interp/graded/
  python scripts/fable_build.py assemble   mattes, scroll transitions, final frames + timeline.json
  python scripts/fable_build.py all

Source frames are the existing 60 fps master frames (assets/interp/frames/master_XXXX.jpg) plus
raw 24 fps frames of the oven bake clip, used 1:1 so the bake gets more screen time.

The three scene changes are synthesised natively at 60 fps: the scene scrolls behind the hero with
real motion blur while the hero cutout stays on screen. See transition().
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "assets", "interp", "frames")
PATCH = os.path.join(ROOT, "assets", "interp", "patch")  # replacement master frames from fable_patch.py
GRADED = os.path.join(ROOT, "assets", "interp", "graded")
FINAL = os.path.join(ROOT, "assets", "interp", "final")
FX = os.path.join(ROOT, "fx")
W, H = 1920, 1080

# Transition endpoints: (last frame before, first frame after, hero box before, hero box after)
T1 = dict(a=158, b=190, box_a=(600, 170, 1320, 610), box_b=(580, 120, 1340, 600), n=28, seam="soft")
T2 = dict(a=408, b=448, box_a=(400, 120, 1500, 560), box_b=(400, 240, 1520, 760), n=30, seam="none", hero_blur=46)
T3 = dict(a=540, b=592, box_a=(400, 300, 1520, 800), box_b=(450, 100, 1500, 640), n=30, seam="shadow")

# Oven bake: master 467..516 is raw clip frames 11..85 played 1.5x. Use the raw frames 1:1 instead.
BAKE_CLIP = os.path.join(ROOT, "flow_clips", "clip_03a_oven_bake.mp4")
BAKE_MASTER = (467, 516)
BAKE_RAW = (11, 85)

DARK = (411, 591)  # master frames inside the oven: no wall normalisation
TARGET_BGR = np.array([226, 239, 244], np.float32) / 255.0  # cream wall every light scene is matched to
TAIL_FROM = 640  # master frame where the final slow-down starts
COUNTER = (187, 410)  # master frames of the counter scene, whose wall is matched to the bowl scene
WALL_REF = 120  # bowl-scene frame the counter wall is matched to
# wall patches (x0, y0, x1, y1): upper left, upper right, mid left, mid right
PATCHES = [(60, 90, 360, 250), (1500, 90, 1800, 250), (60, 400, 360, 500), (1560, 400, 1860, 500)]


# ---------------------------------------------------------------- sources

def master_path(idx):
    """A patched master frame wins over the original 60 fps master frame."""
    p = os.path.join(PATCH, f"master_{idx:04d}.jpg")
    return p if os.path.exists(p) else os.path.join(MASTER, f"master_{idx:04d}.jpg")


def src_name(kind, idx):
    return f"{kind}_{idx:04d}.jpg"


def all_sources():
    return [("m", i) for i in range(684)] + [("r", i) for i in range(BAKE_RAW[0], BAKE_RAW[1] + 1)]


def read_raw_bake():
    cap = cv2.VideoCapture(BAKE_CLIP)
    frames = {}
    i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if BAKE_RAW[0] <= i <= BAKE_RAW[1]:
            frames[i] = f
        i += 1
    return frames


def is_light(kind, idx):
    return kind == "m" and not (DARK[0] <= idx <= DARK[1])


# ---------------------------------------------------------------- grade

def smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def wall_sample(bgr):
    return np.median(bgr[90:250, 1500:1800].reshape(-1, 3).astype(np.float32), axis=0) / 255.0


def patch_medians(bgr):
    return np.array([np.median(bgr[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32), axis=0) for x0, y0, x1, y1 in PATCHES])


def wall_field(g):
    """Bilinear per-channel gain from four wall patches, fading to 1 below the counter edge."""
    xw = np.clip((np.arange(W, dtype=np.float32) - 210) / 1500, 0, 1)[None, :, None]
    yw = np.clip((np.arange(H, dtype=np.float32) - 170) / 280, 0, 1)[:, None, None]
    top = g[0] * (1 - xw) + g[1] * xw
    mid = g[2] * (1 - xw) + g[3] * xw
    f = top * (1 - yw) + mid * yw
    below = smooth(np.arange(H, dtype=np.float32), 505, 575)[:, None, None]
    return f * (1 - below) + below


def grade(bgr, light, gain, field=None):
    x = bgr.astype(np.float32) / 255.0
    if light:
        x = np.clip(x * gain, 0, 1)
    if field is not None:
        x = np.clip(x * wall_field(field), 0, 1)
    lab = cv2.cvtColor(x, cv2.COLOR_BGR2Lab)
    L, a, b = cv2.split(lab)
    if light:
        # The cream wall carries faint pink blotches. Replace the chroma of wall-like pixels
        # with a wide, wall-only average so the wall reads as one clean colour.
        tl = cv2.cvtColor(TARGET_BGR.reshape(1, 1, 3), cv2.COLOR_BGR2Lab)[0, 0]
        d = np.sqrt((a - tl[1]) ** 2 + (b - tl[2]) ** 2)
        m = smooth(L, 84, 91) * (1 - smooth(d, 5, 9))
        sz = (W // 4, H // 4)
        ms = cv2.resize(m, sz, interpolation=cv2.INTER_AREA)
        den = cv2.GaussianBlur(ms, (0, 0), 12)
        conf = smooth(den, 0.35, 0.7)
        out = []
        for ch in (a, b):
            num = cv2.GaussianBlur(cv2.resize(ch * m, sz, interpolation=cv2.INTER_AREA), (0, 0), 12)
            avg = cv2.resize(num / np.maximum(den, 1e-3), (W, H), interpolation=cv2.INTER_LINEAR)
            mm = m * cv2.resize(conf, (W, H), interpolation=cv2.INTER_LINEAR)
            out.append(ch + (avg - ch) * mm)
        a, b = out
    sat = 1.08 if light else 1.12
    x = cv2.cvtColor(cv2.merge([L, a * sat, b * sat]), cv2.COLOR_Lab2BGR)
    x = np.clip(x, 0, 1)
    k = 0.12 if light else 0.24  # S-curve strength
    x = x - k * np.sin(2 * np.pi * x) / (2 * np.pi)
    blur = cv2.GaussianBlur(x, (0, 0), 1.4)
    x = np.clip(x + 0.35 * (x - blur), 0, 1)
    return (x * 255.0 + 0.5).astype(np.uint8)


def _grade_one(job):
    kind, idx, gain, field = job
    out = os.path.join(GRADED, src_name(kind, idx))
    if kind == "m":
        bgr = cv2.imread(master_path(idx))
    else:
        bgr = cv2.imread(os.path.join(GRADED, f"_raw_{idx:04d}.png"))
    cv2.imwrite(out, grade(bgr, is_light(kind, idx), gain, field), [cv2.IMWRITE_JPEG_QUALITY, 96])
    return out


def run_grade():
    os.makedirs(GRADED, exist_ok=True)
    for i, f in read_raw_bake().items():
        cv2.imwrite(os.path.join(GRADED, f"_raw_{i:04d}.png"), f)
    # per-frame wall gain for light frames, smoothed over time so it never flickers
    gains = {}
    light_idx = [i for i in range(684) if is_light("m", i)]
    raw_gain = np.array([TARGET_BGR / np.maximum(wall_sample(cv2.imread(master_path(i))), 1e-3)
                         for i in light_idx])
    raw_gain = np.clip(raw_gain, 0.96, 1.10)
    for run in np.split(np.arange(len(light_idx)), np.where(np.diff(light_idx) > 1)[0] + 1):
        g = raw_gain[run]
        pad = 15
        gp = np.pad(g, ((pad, pad), (0, 0)), mode="edge")
        med = np.array([np.median(gp[j:j + 2 * pad + 1], axis=0) for j in range(len(g))])
        med = cv2.GaussianBlur(med.astype(np.float32), (1, 0), sigmaX=0.01, sigmaY=6)
        for j, r in enumerate(run):
            gains[light_idx[r]] = med[j]
    # counter scene: match its wall to the bowl scene at four patches, smoothed over time
    def gained_patches(i):
        return patch_medians(cv2.imread(master_path(i))) * gains[i]

    ref = gained_patches(WALL_REF)
    idxs = list(range(COUNTER[0], COUNTER[1] + 1))
    fg = np.clip(np.array([ref / np.maximum(gained_patches(i), 1.0) for i in idxs]), 0.97, 1.16)  # (n, 4, 3)
    pad = 20
    fp = np.pad(fg, ((pad, pad), (0, 0), (0, 0)), mode="edge")
    fg = np.array([np.median(fp[j:j + 2 * pad + 1], axis=0) for j in range(len(idxs))])
    fields = {i: fg[j].astype(np.float32) for j, i in enumerate(idxs)}
    one = np.ones(3, np.float32)
    np.savez(os.path.join(GRADED, "gains.npz"), gains=np.array([gains.get(i, one) for i in range(684)], np.float32),
             field_idx=np.array(idxs), fields=fg.astype(np.float32))
    jobs = [(k, i, gains.get(i, one) if k == "m" else one, fields.get(i) if k == "m" else None) for k, i in all_sources()]
    with ProcessPoolExecutor(max_workers=6) as ex:
        for n, _ in enumerate(ex.map(_grade_one, jobs, chunksize=8)):
            if n % 150 == 0:
                print("graded", n, "/", len(jobs), flush=True)
    for i in range(BAKE_RAW[0], BAKE_RAW[1] + 1):
        os.remove(os.path.join(GRADED, f"_raw_{i:04d}.png"))
    print("grade done", len(jobs))


def gload(kind, idx):
    return cv2.imread(os.path.join(GRADED, src_name(kind, idx)))


# ---------------------------------------------------------------- transitions

def ease(t):
    return 4 * t ** 3 if t < 0.5 else 1 - 4 * (1 - t) ** 3


def ease_d(t):
    return 12 * t ** 2 if t < 0.5 else 12 * (1 - t) ** 2


def sprite(bgr, alpha):
    """Premultiplied hero cutout with background colour removed from its soft edge."""
    ys, xs = np.where(alpha > 0.02)
    x0, x1, y0, y1 = max(xs.min() - 8, 0), min(xs.max() + 8, W), max(ys.min() - 8, 0), min(ys.max() + 8, H)
    a = alpha[y0:y1, x0:x1]
    rgb = bgr[y0:y1, x0:x1].astype(np.float32)
    solid = (a > 0.95).astype(np.float32)
    num = cv2.GaussianBlur(rgb * solid[..., None], (0, 0), 5)
    den = cv2.GaussianBlur(solid, (0, 0), 5)[..., None]
    ext = num / np.maximum(den, 1e-3)
    mix = (np.clip((0.95 - a) / 0.5, 0, 1) * (den[..., 0] > 0.02))[..., None]
    rgb = rgb * (1 - mix) + ext * mix
    a2 = np.clip((a - 0.12) / 0.88, 0, 1)
    by, bx = np.where(a > 0.5)
    box = (bx.min(), by.min(), bx.max(), by.max())
    centre = np.array([x0 + (box[0] + box[2]) / 2.0, y0 + (box[1] + box[3]) / 2.0])
    size = np.array([box[2] - box[0], box[3] - box[1]], np.float32)
    local = np.array([(box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0])
    return dict(rgba=np.dstack([rgb * a2[..., None], a2]).astype(np.float32), centre=centre, size=size, local=local)


def draw(sp, centre, scale):
    sx, sy = scale
    M = np.array([[sx, 0, centre[0] - sx * sp["local"][0]], [0, sy, centre[1] - sy * sp["local"][1]]], np.float32)
    return cv2.warpAffine(sp["rgba"], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def transition(cfg, name, isnet, lama):
    """Frames strictly between graded master[a] and master[b]."""
    import fable_matte

    A, B = gload("m", cfg["a"]), gload("m", cfg["b"])
    alpha_a, plate_a = fable_matte.compute(A, cfg["box_a"], isnet, lama)
    alpha_b, plate_b = fable_matte.compute(B, cfg["box_b"], isnet, lama)
    for tag, al, pl in (("a", alpha_a, plate_a), ("b", alpha_b, plate_b)):
        cv2.imwrite(os.path.join(FX, f"{name}{tag}_alpha.png"), (al * 255).astype(np.uint8))
        cv2.imwrite(os.path.join(FX, f"{name}{tag}_plate.jpg"), pl, [cv2.IMWRITE_JPEG_QUALITY, 95])
    sp_a, sp_b = sprite(A, alpha_a), sprite(B, alpha_b)
    Af, Bf, Pa, Pb = (z.astype(np.float32) for z in (A, B, plate_a, plate_b))

    tone = None
    if cfg["seam"] == "soft":
        # The incoming wall is a touch greyer than the outgoing floor. Lift it to match while the
        # seam is on screen, then let the lift decay to zero before the hand-back to real footage.
        delta = (Pa[H - 90:H - 10].mean(0) - Pb[10:90].mean(0))[None]
        delta = cv2.blur(delta, (401, 1), borderType=cv2.BORDER_REPLICATE)
        fall = (1 - smooth(np.arange(H, dtype=np.float32), 150, 520))[:, None, None]
        tone = fall * delta

    def seam(tall):
        if cfg["seam"] == "soft":  # cream into cream: melt the line into a gradient
            y0, y1 = H - 170, H + 170
            band = tall[y0:y1]
            blurred = cv2.GaussianBlur(band, (1, 0), sigmaX=0.01, sigmaY=45)
            w = (np.cos(np.linspace(-np.pi / 2, np.pi / 2, y1 - y0)) ** 2)[:, None, None].astype(np.float32)
            tall[y0:y1] = band * (1 - w) + blurred * w
        elif cfg["seam"] == "shadow":  # the outgoing scene sits in front and shades the next one
            r = np.linspace(0, 1, 110)[:, None, None].astype(np.float32)
            tall[H:H + 110] *= 1 - 0.42 * (1 - r) ** 2
        return tall

    n, tau = cfg["n"], 0.14
    span = 1 - 2 * tau
    y0 = sp_a["centre"][1] - H * ease(tau)
    y1 = sp_b["centre"][1] + H * (1 - ease(1 - tau))
    m0 = -H * ease_d(tau) * span
    m1 = -H * ease_d(1 - tau) * span
    frames = []
    for i in range(1, n + 1):
        t = i / (n + 1)
        off = H * ease(t)
        ka, kb = smooth(t / tau, 0, 1), smooth((1 - t) / tau, 0, 1)  # 0 = original frame, 1 = clean plate
        bg_b = Bf + (Pb - Bf) * kb
        if tone is not None:
            bg_b = bg_b + tone * (1 - smooth(t, 0.55, 0.95))
        tall = seam(np.vstack([Af + (Pa - Af) * ka, bg_b]))
        blur = H * ease_d(t) / (n + 1) * 0.7
        if blur >= 2:
            # two box passes give a triangular shutter; the slight horizontal softening removes the
            # one pixel wide streaks a purely vertical blur leaves behind
            k = int(blur * 0.72) | 1
            tall = cv2.blur(cv2.blur(tall, (1, k)), (1, k))
            tall = cv2.GaussianBlur(tall, (0, 0), sigmaX=min(1.8, blur / 22.0) + 0.01, sigmaY=0.01)
        win = cv2.warpAffine(tall, np.array([[1, 0, 0], [0, 1, -off]], np.float32), (W, H), flags=cv2.INTER_LINEAR)
        if t <= tau:
            centre, s, w = sp_a["centre"] + (0, -off), 0.0, 0.0
        elif t >= 1 - tau:
            centre, s, w = sp_b["centre"] + (0, H - off), 1.0, 1.0
        else:
            s = (t - tau) / span
            hy = (2 * s**3 - 3 * s**2 + 1) * y0 + (s**3 - 2 * s**2 + s) * m0 + (-2 * s**3 + 3 * s**2) * y1 + (s**3 - s**2) * m1
            hx = sp_a["centre"][0] + (sp_b["centre"][0] - sp_a["centre"][0]) * smooth(s, 0, 1)
            centre, w = np.array([hx, hy]), float(smooth(s, 0.36, 0.64))
        size = sp_a["size"] + (sp_b["size"] - sp_a["size"]) * smooth(s, 0, 1)
        pulse = 1 + 0.03 * np.sin(np.pi * s) ** 2
        layer = np.zeros((H, W, 4), np.float32)
        if w < 1:
            layer += (1 - w) * draw(sp_a, centre, size / sp_a["size"] * pulse)
        if w > 0:
            layer += w * draw(sp_b, centre, size / sp_b["size"] * pulse)
        if cfg.get("hero_blur"):
            # the two pizzas differ, so smear the cutout vertically while one fades into the other
            k = int(cfg["hero_blur"] * np.sin(np.pi * s) ** 2) | 1
            if k >= 3:
                layer = cv2.blur(layer, (1, k))
        out = win * (1 - layer[..., 3:4]) + layer[..., :3]
        frames.append(np.clip(out + 0.5, 0, 255).astype(np.uint8))
    return frames


# ---------------------------------------------------------------- assemble

# Pace of the counter scene (master T1.b .. T2.a). "fast" plays every master frame once. "calm"
# (default) adds frames where little moves, so each result rests on screen, and plays the action at
# full speed, because in-between frames of fast objects (ladle, falling mozzarella) tear.
PACE = os.environ.get("FORNO_PACE", "calm")
DROP_ZONE = (190, 197)   # the synthetic dough fall, drawn natively at any position
DROP_SPEED = 0.6
# impact and flour burst, the tomato morph frames and their fall, lift into transition 2
FULL_SPEED = [(197, 207), (286, 302), (400, 408)]
HOLDS = [(273, 286, 0.55)]  # the crushed tomatoes hang in the air before they fall


def calm_positions(lo, hi):
    """Master positions (floats) for lo..hi with extra frames in the rests."""
    small = [cv2.resize(gload("m", i), (480, 270)).astype(np.float32) for i in range(lo, hi + 1)]
    d = np.array([np.abs(small[k + 1] - small[k]).mean() for k in range(hi - lo)])  # change lo+k -> lo+k+1
    sm = np.convolve(np.pad(d, (2, 2), mode="edge"), np.ones(5) / 5, mode="valid")
    idx = np.arange(lo, hi)
    speed = np.interp(sm, [1.5, 3.5], [0.0, 1.0])
    speed = np.where(idx < 256, 0.62, 0.5) + (1 - np.where(idx < 256, 0.62, 0.5)) * speed
    speed[(idx >= DROP_ZONE[0]) & (idx < DROP_ZONE[1] - 1)] = DROP_SPEED
    speed[idx == DROP_ZONE[1] - 1] = 0.8
    for a, b, v in HOLDS:
        speed[(idx >= a) & (idx < b)] = v
    for a, b in FULL_SPEED:
        speed[(idx >= a) & (idx < b)] = 1.0
    slow = speed < 0.97
    out, k, n = [], 0, len(idx)
    while k < n:
        if not slow[k]:
            out.append(float(idx[k]))
            k += 1
            continue
        e = k
        while e < n and slow[e]:
            e += 1
        if e - k < 5:  # too short to be worth a speed change
            out.extend(float(i) for i in idx[k:e])
            k = e
            continue
        t = np.concatenate([[0.0], np.cumsum(1.0 / speed[k:e])])
        m = max(int(round(t[-1])), e - k)
        out.extend(np.interp(np.arange(m) * t[-1] / m, t, np.arange(lo + k, lo + e + 1)).tolist())
        k = e
    out.append(float(hi))
    return out


def calm_run(lo, hi, emit):
    import fable_patch

    dis = fable_patch.dis()
    gz = np.load(os.path.join(GRADED, "gains.npz"))
    fidx = {int(i): k for k, i in enumerate(gz["field_idx"])}
    drop_frame = None
    positions = calm_positions(lo, hi)
    for j, p in enumerate(positions):
        i0 = int(np.floor(p + 1e-6))
        f = p - i0
        if f < 0.04 or i0 >= hi:
            img = gload("m", min(i0, hi))
        elif f > 0.96:
            img = gload("m", i0 + 1)
        elif DROP_ZONE[0] <= p < DROP_ZONE[1]:
            if drop_frame is None:
                drop_frame = fable_patch.drop_renderer()[0]
            rate = positions[j] - positions[j - 1] if j else DROP_SPEED
            gain = gz["gains"][i0] * (1 - f) + gz["gains"][i0 + 1] * f
            field = gz["fields"][fidx[i0]] * (1 - f) + gz["fields"][fidx[i0 + 1]] * f
            img = grade(drop_frame(p, rate), True, gain, field)
        else:
            a, b = gload("m", i0), gload("m", i0 + 1)
            img = fable_patch.between(a, b, f, dis)
            w = 4 * f * (1 - f) * 0.18  # a blend of two frames is slightly softer than either
            img = cv2.addWeighted(img, 1 + w, cv2.GaussianBlur(img, (0, 0), 1.0), -w, 0)
        emit(img, min(i0, hi))
    return len(positions)


def tail_positions(start, end):
    """Source positions for the closing shot: real speed easing down to a slow drift."""
    pos, out = float(start), []
    while pos < end - 1e-3:
        out.append(pos)
        pos += 1.0 - 0.68 * smooth(pos, start, end)
    return out


def run_assemble():
    import fable_matte

    os.makedirs(FINAL, exist_ok=True)
    os.makedirs(FX, exist_ok=True)
    for f in os.listdir(FINAL):
        os.remove(os.path.join(FINAL, f))
    isnet, lama = fable_matte.sessions()
    out_idx = 0
    first_out = {}  # source master frame -> first final frame showing it
    marks = {}

    def emit(img, src=None):
        nonlocal out_idx
        if src is not None and src not in first_out:
            first_out[src] = out_idx
        cv2.imwrite(os.path.join(FINAL, f"f_{out_idx:04d}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        out_idx += 1

    def run(lo, hi):
        for i in range(lo, hi + 1):
            emit(gload("m", i), i)

    run(0, T1["a"])
    marks["t1"] = [out_idx, out_idx + T1["n"]]
    for f in transition(T1, "t1", isnet, lama):
        emit(f)
    if PACE == "calm":
        print("counter scene:", T2["a"] - T1["b"] + 1, "master frames ->", calm_run(T1["b"], T2["a"], emit), "frames")
    else:
        run(T1["b"], T2["a"])
    marks["t2"] = [out_idx, out_idx + T2["n"]]
    for f in transition(T2, "t2", isnet, lama):
        emit(f)
    run(T2["b"], BAKE_MASTER[0] - 1)
    marks["bake"] = [out_idx]
    for i in range(BAKE_RAW[0], BAKE_RAW[1] + 1):
        emit(gload("r", i))
    marks["bake"].append(out_idx)
    run(BAKE_MASTER[1] + 1, T3["a"])
    marks["t3"] = [out_idx, out_idx + T3["n"]]
    for f in transition(T3, "t3", isnet, lama):
        emit(f)
    run(T3["b"], TAIL_FROM - 1)
    marks["tail"] = [out_idx]
    for p in tail_positions(TAIL_FROM, 683):
        lo = int(np.floor(p))
        fr = p - lo
        a = gload("m", lo).astype(np.float32)
        if fr > 1e-3:
            a = a * (1 - fr) + gload("m", min(lo + 1, 683)).astype(np.float32) * fr
        emit(np.clip(a + 0.5, 0, 255).astype(np.uint8), lo)
    emit(gload("m", 683), 683)
    timeline = dict(count=out_idx, fps=60, marks=marks, first_out={str(k): v for k, v in sorted(first_out.items())})
    with open(os.path.join(FINAL, "timeline.json"), "w") as fh:
        json.dump(timeline, fh)
    print("final frames", out_idx, "=", round(out_idx / 60, 3), "s", marks)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("grade", "all"):
        run_grade()
    if step in ("assemble", "all"):
        run_assemble()
