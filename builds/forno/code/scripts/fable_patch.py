"""Replacement master frames for footage flaws. Writes assets/interp/patch/master_XXXX.jpg,
which fable_build.py reads in place of the original master frame of the same number.

  python scripts/fable_patch.py tomato    remove the ghost where the tomato clip meets the ladle clip
  python scripts/fable_patch.py drop      dough drops onto a clean counter; the flour only spreads at impact
"""
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "assets", "interp", "frames")
PATCH = os.path.join(ROOT, "assets", "interp", "patch")
CLIPS = os.path.join(ROOT, "flow_clips")
GX, GY = np.meshgrid(np.arange(1920, dtype=np.float32), np.arange(1080, dtype=np.float32))


def decode(name):
    cap = cv2.VideoCapture(os.path.join(CLIPS, name))
    out = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        out.append(f)
    return out


def dis():
    return cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)


def between(a, b, t, d):
    """Frame at time t (0..1) between a and b, both warped along their optical flow."""
    if t <= 0.02:
        return a
    if t >= 0.98:
        return b
    ga = cv2.cvtColor(cv2.resize(a, (960, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(cv2.resize(b, (960, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    fab = cv2.resize(d.calc(ga, gb, None), (1920, 1080), interpolation=cv2.INTER_LINEAR) * 2.0
    fba = cv2.resize(d.calc(gb, ga, None), (1920, 1080), interpolation=cv2.INTER_LINEAR) * 2.0
    wa = cv2.remap(a, GX - t * fab[..., 0], GY - t * fab[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    wb = cv2.remap(b, GX - (1 - t) * fba[..., 0], GY - (1 - t) * fba[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(wa, 1 - t, wb, t, 0)


def at(frames, pos, d):
    pos = float(np.clip(pos, 0, len(frames) - 1))
    i = int(np.floor(pos))
    return between(frames[i], frames[min(i + 1, len(frames) - 1)], pos - i, d)


def sharpen(bgr):
    """The light sharpening the original master frames received."""
    return cv2.addWeighted(bgr, 1.10, cv2.GaussianBlur(bgr, (0, 0), 0.85), -0.10, 0)


def save(idx, bgr, sharp=True):
    os.makedirs(PATCH, exist_ok=True)
    if sharp:
        bgr = sharpen(bgr)
    cv2.imwrite(os.path.join(PATCH, f"master_{idx:04d}.jpg"), bgr, [cv2.IMWRITE_JPEG_QUALITY, 97])


def tomato():
    """Master 287..292 were a crossfade of the hanging tomatoes with the already falling ones.
    Replace them with a two frame flow morph into the ladle clip's first frame, then that clip."""
    d = dis()
    b1 = decode("clip_02b1_tomato_burst.mp4")
    b2 = decode("clip_02b2_ladle_swirl.mp4")
    save(287, between(b1[98], b2[0], 1 / 3, d))
    save(288, between(b1[98], b2[0], 2 / 3, d))
    for idx, pos in ((289, 0.0), (290, 1.9), (291, 4.6), (292, 7.3)):
        save(idx, at(b2, pos, d))
    # The ladle clip itself jumps between raw frames 23 and 24: the tomato halves flatten in one
    # frame. Spread that change over three morphed frames and catch up with the clip afterwards.
    for idx, pos in ((296, 18.5), (297, 21.6), (298, 23.25), (299, 23.5), (300, 23.75), (301, 24.5), (302, 27.7),
                     (303, 30.95), (304, 34.2), (305, 37.4), (306, 40.6), (307, 43.85), (308, 47.1)):
        save(idx, at(b2, pos, d))
    print("tomato join patched: master 287..292, clip jump smoothed: master 296..308")


# Dough drop. In the Omni clip the flour starburst is on the counter before the dough lands.
# Master 190..197 are rebuilt from a flour-free counter plate (assets/drop/counter_clean.png, made
# from raw frame 62 of the clip with LaMa plus matched wood grain) and one dough cutout that follows
# the measured path of the real dough. From master 198, the frame of contact, the real footage
# returns inside an ellipse that grows outward from the impact point, so the flour spreads on impact.
DROP_CLIP = "clip_t1_bowl_to_counter.mp4"
DROP_SPRITE_RAW = 46
DROP_FIRST, DROP_CONTACT, DROP_LAST = 190, 198, 205
# measured dough centre y, width, height at raw clip positions (ISNet bounding boxes)
DROP_PATH = np.array([(44, 362, 498, 330), (46, 372, 498, 331), (48, 386, 497, 331), (50, 403, 497, 332),
                      (52, 424, 496, 332), (54, 448, 496, 334), (56, 478, 495, 338), (58, 508, 494, 337),
                      (60, 546, 494, 338), (62, 587, 491, 343), (64, 627, 490, 341)], np.float32)
DROP_CX, CONTACT_Y, HORIZON = 961.0, 806.0, 547
IMPACT = (961.0, 770.0)  # centre of the flour starburst on the counter
REVEAL_R = {198: 300, 199: 420, 200: 560, 201: 700, 202: 830, 203: 950, 204: 1070, 205: 1200}


def drop_pos(idx):
    """Raw clip position shown at master idx: a short hang, then an accelerating fall into contact."""
    u = max(idx - DROP_FIRST, 0.0) / float(DROP_CONTACT - 1 - DROP_FIRST)
    return 48.5 + (63.3 - 48.5) * u ** 1.6


def drop_renderer():
    """Returns (frame, shadowed, isnet). frame(idx, rate) draws the falling dough at any master
    position in [DROP_FIRST, DROP_CONTACT); rate is the playback speed, which scales the motion blur."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fable_build as fb
    import fable_matte as fm

    isnet, _ = fm.sessions()
    raw = decode(DROP_CLIP)
    plate = sharpen(cv2.imread(os.path.join(ROOT, "assets", "drop", "counter_clean.png"))).astype(np.float32)
    src = sharpen(raw[DROP_SPRITE_RAW])
    box = (560, 60, 1360, 640)
    alpha = np.zeros(src.shape[:2], np.float32)
    alpha[box[1]:box[3], box[0]:box[2]] = fm.isnet_alpha(isnet, src[box[1]:box[3], box[0]:box[2]])
    sp = fb.sprite(src, fm.largest_component(alpha))

    def shadowed(h):
        """Counter plate with the dough's shadow for a dough h pixels above the counter."""
        sh = np.zeros((1080, 1920), np.float32)
        cv2.ellipse(sh, (int(DROP_CX - 0.22 * h), 772), (int(250 + 0.25 * h), int(50 + 0.05 * h)), 0, 0, 360, 1, -1)
        sh = cv2.GaussianBlur(sh, (0, 0), sigmaX=22 + 0.18 * h, sigmaY=9 + 0.05 * h)
        sh[:HORIZON + 2] = 0
        sh = cv2.GaussianBlur(sh, (0, 0), 2)
        return plate * (1 - (0.22 + 0.24 * (1 - min(h, 300.0) / 300.0)) * sh)[..., None]

    def state(idx):
        pos = drop_pos(idx)
        cy, w, h = (np.interp(pos, DROP_PATH[:, 0], DROP_PATH[:, k]) for k in (1, 2, 3))
        return float(cy), float(w), float(h)

    def frame(idx, rate=1.0):
        cy, w, h = state(idx)
        speed = cy - state(idx - rate)[0]
        layer = fb.draw(sp, np.array([DROP_CX, cy]), (w / sp["size"][0], h / sp["size"][1]))
        k = int(speed * 0.45) | 1
        if k >= 3:
            layer = cv2.blur(layer, (1, k))
        bg = shadowed(max(CONTACT_Y - (cy + h / 2.0), 0.0))
        return np.clip(bg * (1 - layer[..., 3:4]) + layer[..., :3] + 0.5, 0, 255).astype(np.uint8)

    return frame, shadowed, isnet


def drop():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fable_build as fb
    import fable_matte as fm

    frame, shadowed, isnet = drop_renderer()
    yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)
    for idx in range(DROP_FIRST, DROP_CONTACT):
        save(idx, frame(float(idx)), sharp=False)

    # real footage returns inside a growing ellipse with a ragged edge, like flour thrown outward
    rng = np.random.default_rng(11)
    theta = np.arctan2((yy - IMPACT[1]) / 0.30, xx - IMPACT[0])
    rho = np.sqrt((xx - IMPACT[0]) ** 2 + ((yy - IMPACT[1]) / 0.30) ** 2)
    ragged = sum(a * np.sin(k * theta + rng.uniform(0, 6.28)) for k, a in ((5, 0.08), (9, 0.07), (14, 0.06), (23, 0.05)))
    clean = shadowed(0.0)
    for idx in range(DROP_CONTACT, DROP_LAST + 1):
        real = cv2.imread(os.path.join(MASTER, f"master_{idx:04d}.jpg")).astype(np.float32)
        b = (480, 300, 1440, 860)
        a = np.zeros(real.shape[:2], np.float32)
        a[b[1]:b[3], b[0]:b[2]] = fm.isnet_alpha(isnet, real[b[1]:b[3], b[0]:b[2]].astype(np.uint8))
        a = cv2.GaussianBlur(cv2.dilate(fm.largest_component(a), np.ones((25, 25), np.uint8)), (0, 0), 6)
        edge = REVEAL_R[idx] * (1 + ragged)
        m = np.maximum(a, 1 - fb.smooth(rho, edge - 120, edge))
        m[:HORIZON - 2] = 1.0
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
        save(idx, np.clip(real * m + clean * (1 - m) + 0.5, 0, 255).astype(np.uint8), sharp=False)
    print(f"dough drop patched: master {DROP_FIRST}..{DROP_LAST}")


if __name__ == "__main__":
    {"tomato": tomato, "drop": drop}[sys.argv[1]]()
