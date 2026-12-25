"""The film: one continuous grain simulation, one timeline, one camera.

usage:
  film.py stills 0.0,2.4,3.6 [--width 1920] [--samples 48]
  film.py render --width 3840 --samples 64 [--from 0 --to 29] [--fps 60]
  film.py proxy  (640x360, 30 fps, few samples: motion check)
"""
import argparse
import json
import subprocess
import time
from pathlib import Path

import moderngl
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy.signal import butter, find_peaks, sosfiltfilt

import forms as F
import gpu
import targets as T
import wren_form as W
from engine import Camera, Engine, Look

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "assets" / "audio"
FPS_SIM = 60
DURATION = 29.0

# ---------------------------------------------------------------- timing (seconds)
VO = {1: 0.10, 2: 4.75, 3: 8.90, 4: 12.30, 5: 24.00}
RELEASE = {1: 2.45, 2: 6.80, 3: 10.35, 4: 13.95, 5: 25.45}
PRESS = {2: 4.60, 3: 8.75, 4: 12.12}
KEYS_DOWN = [(-9.0, 2.41), (4.60, 6.76), (8.75, 10.31), (12.12, 13.91), (23.85, 25.41)]
T_BIRD, T_CRUMBLE, T_LOGO = 15.55, 22.00, 22.80
SONG_AT = 16.75          # wren_a.wav starts here; its loud phrase lands near 18.0
CHIRPS = (27.45, 27.80)  # the logo bird signs off
LOGO_CENTRE, LOGO_SIZE = (-7.4, -1.9), 7.4

LINES = {
    1: (["Some thoughts are", "faster than your fingers."], 1.95),
    2: (["Running ten minutes late.", "Save me a seat."], 1.95),
    3: (["Ship it on Friday."], 2.75),
    4: (["Happy birthday,", "Grandma!"], 2.6),
}
MODES = [(3, 5, -1), (2, 5, -1), (4, 7, 1), (1, 4, -1), (5, 6, -1), (3, 8, 1), (5, 2, -1), (6, 7, -1), (4, 5, 1)]
KEY_Z = 7.7
KEYS = [("fn", (-2.55, KEY_Z), (2.8, 2.8)), ("control", (1.35, KEY_Z), (4.3, 2.8))]


def smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def track(keys):
    """Monotone spline through (t, value...) keys."""
    ts = np.array([k[0] for k in keys], float)
    vs = np.array([np.hstack(k[1:]) for k in keys], float)
    f = PchipInterpolator(ts, vs, axis=0)
    return lambda t: f(np.clip(t, ts[0], ts[-1]))


# camera: t, eye, target, fov, aperture
CAMERA = track([
    (0.00, (-7.2, 6.4, 17.0), (-1.3, 0.7, 3.4), 36.0, 0.24),
    (0.80, (-5.8, 8.6, 18.6), (-0.8, 0.6, 2.6), 37.0, 0.22),
    (2.15, (-1.2, 25.0, 23.0), (0.0, 0.4, 0.6), 28.0, 0.17),
    (3.00, (0.0, 43.0, 15.5), (0.0, 0.0, 1.35), 23.6, 0.15),
    (4.55, (0.0, 41.0, 14.5), (0.0, 0.0, 1.25), 23.0, 0.15),
    (5.60, (-10.5, 10.0, 18.5), (-0.4, 4.4, 0.0), 37.0, 0.30),
    (6.65, (7.5, 9.0, 16.0), (0.3, 4.4, 0.0), 36.0, 0.30),
    (7.55, (0.0, 43.0, 15.5), (0.0, 0.0, 1.35), 23.5, 0.15),
    (8.65, (0.0, 41.0, 14.5), (0.0, 0.0, 1.25), 23.0, 0.15),
    (9.70, (14.5, 9.5, 16.5), (0.0, 4.5, 0.0), 35.0, 0.30),
    (10.30, (9.0, 16.0, 20.0), (0.0, 2.8, 0.4), 31.0, 0.22),
    (11.00, (0.0, 43.0, 15.5), (0.0, 0.0, 1.35), 23.5, 0.15),
    (12.05, (0.0, 41.0, 14.5), (0.0, 0.0, 1.25), 23.0, 0.15),
    (13.05, (-4.0, 11.0, 20.5), (0.0, 4.8, 0.2), 36.0, 0.28),
    (13.90, (5.0, 14.0, 20.0), (0.0, 3.4, 0.5), 34.0, 0.24),
    (14.60, (0.0, 43.0, 15.5), (0.0, 0.0, 1.35), 23.5, 0.15),
    (15.50, (0.0, 41.0, 14.5), (0.0, 0.0, 1.2), 23.1, 0.15),
    (16.45, (13.0, 13.0, 22.0), (0.3, 4.0, 0.0), 34.0, 0.28),
    (17.35, (13.5, 8.0, 21.5), (0.9, 5.1, 0.0), 31.0, 0.34),
    (18.35, (11.6, 8.2, 12.4), (3.9, 6.5, 0.0), 31.0, 0.40),
    (19.25, (9.8, 7.5, 13.8), (4.3, 6.5, 0.0), 31.0, 0.40),
    (20.55, (0.5, 6.6, 27.0), (4.2, 5.7, 0.0), 31.0, 0.30),
    (22.00, (-8.5, 8.0, 24.0), (2.2, 5.0, 0.0), 31.0, 0.30),
    (22.85, (-8.0, 16.0, 26.0), (0.0, 1.8, 0.0), 32.0, 0.26),
    (24.10, (0.0, 41.0, 16.0), (0.0, 0.0, 0.9), 24.0, 0.15),
    (29.00, (0.0, 37.5, 14.6), (0.0, 0.0, 0.8), 23.4, 0.13),
])


class Audio:
    """Per-frame loudness of each spoken line and the syllables of the song."""

    def __init__(self):
        self.env = np.zeros(int(DURATION * FPS_SIM) + 2)
        self.words = []
        for i, at in VO.items():
            x, sr = sf.read(AUDIO / f"vo{i}.wav")
            hop = sr // FPS_SIM
            rms = np.array([np.sqrt(np.mean(x[k:k + hop * 3] ** 2) + 1e-12) for k in range(0, len(x), hop)])
            rms = np.clip(rms / np.percentile(rms, 92), 0, 1.25) ** 0.8
            a = int(at * FPS_SIM)
            self.env[a:a + len(rms)] = rms[: len(self.env) - a]
            al = json.loads((AUDIO / f"vo{i}.json").read_text())
            prev = " "
            for c, s in zip(al["characters"], al["character_start_times_seconds"]):
                if prev == " " and c != " ":
                    self.words.append(at + s)
                prev = c
        x, sr = sf.read(AUDIO / "wren_a.wav")
        sos = butter(4, [2200, 9000], "bandpass", fs=sr, output="sos")
        y = sosfiltfilt(sos, x)
        hop = sr // 200
        e = np.array([np.sqrt(np.mean(y[k:k + hop * 2] ** 2)) for k in range(0, len(y), hop)])
        e = e / e.max()
        peaks, _ = find_peaks(e, height=0.20, distance=21, prominence=0.10)
        self.onsets = [SONG_AT + p / 200 for p in peaks if p / 200 > 0.6]
        self.song = np.interp(np.arange(len(self.env)) / FPS_SIM, SONG_AT + np.arange(len(e)) / 200, e, 0, 0)

    def loud(self, t):
        return float(self.env[min(max(int(t * FPS_SIM), 0), len(self.env) - 1)])

    def song_history(self, t, span, n):
        """Song loudness now and into the past, newest first: what is travelling through the air."""
        step = span / (n - 1)
        return [sum(self.sing(t - step * (k + j)) for j in (-3, -2, -1, 0, 1, 2, 3)) / 7 * 1.5 for k in range(n)]

    def sing(self, t):
        return float(self.song[min(max(int(t * FPS_SIM), 0), len(self.song) - 1)])

    def mode(self, t):
        n = sum(1 for w in self.words if w <= t)
        cur = MODES[n % len(MODES)]
        prev = MODES[(n - 1) % len(MODES)]
        last = max([w for w in self.words if w <= t], default=-9)
        return prev, cur, float(smooth(0.0, 0.18, t - last))


class Film:
    N = 1_400_000
    DUST = 45_000
    WAVE = 130_000

    def __init__(self, width, height, shadow=3072):
        self.audio = Audio()
        self.eng = e = Engine(width, height, count=self.N, shadow=shadow)
        self.rng = rng = np.random.default_rng(21)
        self.A = self.N - self.DUST - self.WAVE      # grains that make words and forms
        e.init_scatter(radius=0.022, half=(18.5, 10.8))
        self.pos = e.read("pos")
        self.attr = e.read("attr")
        self.base_r = self.pos[:, 3].copy()
        self.attr[:, 1] *= 0.55
        a, w = self.A, self.WAVE
        self.attr[a:a + w, 3] = 9 * 16 + W.MID
        self.pos[a:a + w, 3] = 0.0
        d = slice(a + w, self.N)
        self.pos[d, 3] *= rng.uniform(0.5, 1.5, self.DUST)
        self.pos[d, 0] = rng.uniform(-24, 24, self.DUST)
        self.pos[d, 2] = rng.uniform(-15, 13, self.DUST)
        self.pos[d, 1] = self.pos[d, 3]
        self.base_r = self.pos[:, 3].copy()
        e.upload(pos=self.pos, prv=self.pos, attr=self.attr, tgt=self.pos)
        self.mode, self.t0, self.params = 1, 0.0, {}
        self.cache = {}
        self._make_keys()
        self._overlay = self._make_overlay(width, height)
        self.events = sorted(
            [(PRESS[2], "cloud", "lace"), (PRESS[3], "cloud", "knot"), (PRESS[4], "cloud", "bloom"),
             (RELEASE[1], "words", 1), (RELEASE[2], "words", 2), (RELEASE[3], "words", 3), (RELEASE[4], "words", 4),
             (T_BIRD, "bird", None), (T_CRUMBLE, "crumble", None), (T_LOGO, "logo", None), (RELEASE[5], "tagline", None)],
            key=lambda x: x[0])
        self.fired = 0
        self.axis = np.array((0.0, 1.0, 0.0))
        self.t = -2.0
        while self.t < -1e-6:                       # pre-roll: figures already formed at frame 0
            self.t += 1 / FPS_SIM
            md = (3, 5, -1, 0.085) if self.t < -0.20 else (2, 7, 1, 0.085)
            self.eng.step(1, 1 / FPS_SIM, self.t, loud=0.85 if self.t < -0.20 else 0.85, lift=8.6,
                          jitter=1.0, modeA=md, modeB=md)
        self.t = 0.0

    # ------------------------------------------------------ props
    def _make_keys(self):
        e, ctx = self.eng, self.eng.ctx
        for name, (x, z), (sx, sz) in KEYS:
            data = F.rounded_box((sx / 2, 0.55, sz / 2), 0.34, dish=0.09)
            vbo = ctx.buffer(data.tobytes())
            vao = ctx.vertex_array(e.p_mesh, [(vbo, "3f 3f 2f", "in_pos", "in_nrm", "in_uv")])
            svao = ctx.vertex_array(e.p_mshadow, [(vbo, "3f 20x", "in_pos")])
            img = F.legend(name, (sx, sz))
            tex = ctx.texture(img.size, 1, img.tobytes())
            tex.build_mipmaps()
            tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            tex.anisotropy = 8.0
            tex.repeat_x = tex.repeat_y = False
            e.meshes.append(dict(vao=vao, shadow_vao=svao, legend=tex, model=np.identity(4), press=0.0, x=x, z=z))

    def _make_overlay(self, w, h):
        y = np.linspace(0, 1, h)[:, None]
        shade = (np.clip((y - 0.74) / 0.20, 0, 1) ** 1.3 * 215).astype(np.uint8)
        base = np.zeros((h, w, 4), np.uint8)
        base[..., :3] = (5, 4, 9)
        base[..., 3] = np.repeat(shade, w, 1)
        img = Image.fromarray(base, "RGBA")
        d = ImageDraw.Draw(img)
        f = T.font(int(h * 0.037), 560)
        text = "Free and open source. Runs on your own computer."
        d.text(((w - d.textlength(text, font=f)) / 2, h * 0.845), text, font=f, fill=(214, 206, 250, 255))
        f2 = T.font(int(h * 0.030), 520)
        url = "github.com/Kamo2323/wren"
        d.text(((w - d.textlength(url, font=f2)) / 2, h * 0.906), url, font=f2, fill=(160, 150, 205, 255))
        self.eng.overlay.write(np.asarray(img).tobytes())
        return img

    # ------------------------------------------------------ events
    def _current(self):
        return self.eng.read("pos")[:, :3]

    def _order_match(self, cur, tgt, cell=1.1):
        """Pair grains and targets by sorting both across the plate, so flight paths rarely cross."""
        def key(p):
            return np.floor(p[:, 0] / cell) * 1000.0 + p[:, 2]
        gi = np.argsort(key(cur), kind="stable")
        ti = np.argsort(key(tgt), kind="stable")
        out = np.empty_like(tgt)
        out[gi] = tgt[ti]
        perm = np.empty(len(tgt), np.int64)
        perm[gi] = ti
        return out, perm

    def _away(self, n, cur):
        """Spare grains are blown off the edge of the frame."""
        ang = np.arctan2(cur[:, 2] + 1e-3, cur[:, 0] + 1e-3) + self.rng.normal(0, 0.25, n)
        r = self.rng.uniform(34, 52, n)
        return np.stack([r * np.cos(ang), np.full(n, 0.02), r * np.sin(ang)], 1).astype("f4")

    def _fly(self, t, idx, tgt, code, delay, dur, radius=1.0, tint=None):
        """Send grains idx to tgt on timed arcs."""
        cur = self._current()
        start = self.eng.read("start")
        T_ = self.eng.read("tgt")
        attr = self.eng.read("attr")
        pos = self.eng.read("pos")
        start[:, :3] = cur
        start[:, 3] = 1e6
        start[idx, 3] = delay
        T_[:, :3] = np.where(np.arange(self.N)[:, None] < 0, T_[:, :3], cur)
        T_[:, 1] = self.base_r
        T_[idx, :3] = tgt
        T_[idx, 3] = dur
        attr[idx, 3] = code
        if tint is not None:
            attr[idx, 1] = tint
        a = slice(0, self.A)
        pos[a, 3] = self.base_r[a] * radius
        self.eng.upload(start=start, tgt=T_, attr=attr, pos=pos)
        self.mode, self.t0 = 2, t

    def _words_targets(self, lines, cap, n, centre=(0, 0), ycap=0.42):
        mask, ppu = T.text_mask(lines, cap, weight=760)
        pts, xn = T.sample_mask(mask, ppu, n, self.rng, slope=0.62, cap_h=ycap)
        line = np.clip(((pts[:, 2] / (mask.shape[0] / ppu) + 0.5) * len(lines)).astype(int), 0, len(lines) - 1)
        pts[:, 0] += centre[0]
        pts[:, 2] += centre[1]
        order = (line + xn) / len(lines)
        return pts, order

    def ev_words(self, t, i):
        lines, cap = LINES[i]
        n = 920_000
        pts, order = self._words_targets(lines, cap, n)
        cur = self._current()[: self.A]
        # the grains nearest the plate's middle write the sentence, the rest are thrown clear
        near = np.argsort(np.abs(cur[:, 0]) * 0.55 + np.abs(cur[:, 2]) + 0.35 * np.abs(cur[:, 1]))
        use, spare = near[:n], near[n:]
        tg, perm = self._order_match(cur[use], pts)
        idx = np.concatenate([use, spare])
        tgt = np.concatenate([tg, self._away(len(spare), cur[spare])])
        delay = np.concatenate([0.02 + 0.44 * order[perm] + self.rng.random(n) * 0.04,
                                self.rng.random(len(spare)) * 0.12])
        dur = np.concatenate([0.16 + 0.14 * self.rng.random(n), 0.6 + 0.5 * self.rng.random(len(spare))])
        attr = self.eng.read("attr")
        self._fly(t, idx, tgt, W.SAND, delay, dur, radius=1.0, tint=attr[idx, 1] * 0 + self.rng.random(len(idx)) ** 2.4 * 0.55)

    FORM = 520_000

    def ev_cloud(self, t, kind):
        cur = self._current()[: self.A]
        n = self.FORM
        maker, axis = {"lace": (F.lace_sphere, (0, 1, 0)), "knot": (F.rope_knot, (0, 1, 0)),
                       "bloom": (F.bloom, F.BLOOM_AXIS)}[kind]
        pts = maker(n, self.rng)
        # grains under the figure rise into it, the rest keep dancing on the plate
        near = np.argsort(np.hypot(cur[:, 0], cur[:, 2] - 0.5) + self.rng.random(self.A) * 5.0)
        use, rest = near[:n], near[n:]
        tg, _ = self._order_match(cur[use], pts, cell=1.6)
        start = self.eng.read("start")
        T_ = self.eng.read("tgt")
        attr = self.eng.read("attr")
        pos = self.eng.read("pos")
        # the lift sweeps outward from the keys
        dist = np.hypot(cur[use, 0], cur[use, 2] - KEY_Z)
        start[use, 3] = dist / 34.0 + self.rng.random(n) * 0.10
        T_[use, :3] = tg
        attr[use, 3] = 6 * 16 + W.SAND
        attr[rest, 3] = 7 * 16 + W.SAND
        attr[self.A + self.WAVE:, 3] = W.SAND
        start[self.A + self.WAVE:, 3] = 1e6
        attr[use, 1] = self.rng.random(n) ** 2.4 * 0.6
        start[use, :3] = cur[use]
        T_[use, 3] = 0.42 + 0.26 * self.rng.random(n)
        pos[use, 3] = self.base_r[use] * 1.05
        pos[rest, 3] = self.base_r[rest] * 0.92
        self.eng.upload(start=start, tgt=T_, attr=attr, pos=pos)
        self.mode, self.t0 = 3, t
        self.axis = np.array(axis, float)

    def _by_angle(self, cur, tgt, sectors=40):
        """Pair grains and targets sector by sector round the axis, so the gathering stays ordered."""
        def key(p, second):
            return np.floor((np.arctan2(p[:, 2], p[:, 0]) + np.pi) / (2 * np.pi) * sectors) * 1000.0 + second
        gi = np.argsort(key(cur, np.hypot(cur[:, 0], cur[:, 2])), kind="stable")
        ti = np.argsort(key(tgt, tgt[:, 1]), kind="stable")
        perm = np.empty(len(tgt), np.int64)
        perm[gi] = ti
        return tgt[perm], perm

    def ev_bird(self, t, _):
        nb = 1_000_000
        if "bird" not in self.cache:
            self.cache["bird"] = W.build(nb)
        pts, grp, col, tint = self.cache["bird"]
        cur = self._current()[: self.A]
        tg, perm = self._by_angle(cur[:nb], pts)
        start = self.eng.read("start")
        T_ = self.eng.read("tgt")
        attr = self.eng.read("attr")
        pos = self.eng.read("pos")
        start[:, :3] = self._current()
        start[:, 3] = 1e6
        # it builds from the feet up
        start[:nb, 3] = 0.03 + tg[:, 1] / 11.0 * 0.80 + self.rng.random(nb) * 0.14
        T_[:nb, :3] = tg
        T_[:nb, 3] = 0.62 + 0.30 * self.rng.random(nb)
        attr[:nb, 3] = grp[perm] * 16 + col[perm]
        attr[:nb, 1] = tint[perm]
        # the remainder settles into nodal rings around its feet
        m = self.A - nb
        ring = self.rng.choice([7.4, 10.2, 13.4], m, p=[0.42, 0.33, 0.25])
        ang = np.arctan2(cur[nb:, 2], cur[nb:, 0]) + self.rng.normal(0, 0.35, m)
        rr = ring + self.rng.normal(0, 0.09, m) + (self.rng.random(m) < 0.05) * self.rng.normal(0, 1.4, m)
        T_[nb:self.A, 0] = rr * np.cos(ang)
        T_[nb:self.A, 1] = self.base_r[nb:self.A] + np.abs(self.rng.normal(0, 0.05, m))
        T_[nb:self.A, 2] = rr * np.sin(ang)
        T_[nb:self.A, 3] = 0.8 + 0.6 * self.rng.random(m)
        start[nb:self.A, 3] = self.rng.random(m) * 0.4
        attr[nb:self.A, 3] = W.SAND
        pos[:nb, 3] = self.base_r[:nb] * 1.34
        pos[nb:self.A, 3] = self.base_r[nb:self.A] * 0.9
        self.eng.upload(start=start, tgt=T_, attr=attr, pos=pos)
        self.mode, self.t0 = 5, t

    def ev_crumble(self, t, _):
        cur = self._current()
        start = self.eng.read("start")
        start[:, :3] = cur
        start[:, 3] = 1e6
        a = slice(0, 1_000_000)
        # the crown goes first and the pour travels down to the feet
        start[a, 3] = (1.0 - np.clip(cur[a, 1] / 11.0, 0, 1)) * 0.55 + self.rng.random(1_000_000) * 0.07
        self.eng.upload(start=start)
        self.mode, self.t0 = 6, t

    def ev_logo(self, t, _):
        n_mark, n_name, n_tag = 560_000, 300_000, self.A - 860_000
        mark, code = F.logo_points(n_mark, self.rng, centre=LOGO_CENTRE, size=LOGO_SIZE)
        name, order = self._words_targets(["Wren"], 3.5, n_name, centre=(3.9, -1.9))
        cur = self._current()[: self.A]
        sel = np.argsort(cur[:, 1] + self.rng.random(self.A) * 3.0)
        a, b, c = sel[:n_mark], sel[n_mark:n_mark + n_name], sel[n_mark + n_name:]
        mt, mp = self._order_match(cur[a], mark, cell=0.8)
        nt, np_ = self._order_match(cur[b], name, cell=0.8)
        # tagline grains wait in a loose band, hopping to the voice
        wait = np.stack([self.rng.uniform(-14.5, 14.5, n_tag), np.full(n_tag, 0.02),
                         3.9 + self.rng.normal(0, 0.075, n_tag)], 1).astype("f4")
        wt, _ = self._order_match(cur[c], wait)
        idx = np.concatenate([a, b, c])
        tgt = np.concatenate([mt, nt, wt])
        codes = np.concatenate([code[mp], np.full(n_name, W.SAND), np.full(n_tag, 8 * 16 + W.SAND)])
        delay = np.concatenate([0.02 + self.rng.random(n_mark) * 0.22, 0.10 + order[np_] * 0.34 + self.rng.random(n_name) * 0.06,
                                self.rng.random(n_tag) * 0.25])
        dur = np.concatenate([0.55 + 0.30 * self.rng.random(n_mark), 0.45 + 0.25 * self.rng.random(n_name),
                              0.55 + 0.35 * self.rng.random(n_tag)])
        attr = self.eng.read("attr")
        tint = self.rng.random(len(idx)) ** 2.4 * 0.5
        self._fly(t, idx, tgt, codes, delay, dur, radius=0.95, tint=tint)
        self.mode = 5
        self.cache["tag"] = c

    def ev_tagline(self, t, _):
        c = self.cache["tag"]
        pts, order = self._words_targets(["You talk. Wren types."], 1.55, len(c), centre=(0, 3.9), ycap=0.34)
        cur = self._current()[c]
        tg, perm = self._order_match(cur, pts, cell=0.7)
        start = self.eng.read("start")
        T_ = self.eng.read("tgt")
        all_cur = self._current()
        # everything already landed stays exactly where it is
        start[:, :3] = all_cur
        start[:, 3] = 1e6
        keep = np.ones(self.N, bool)
        keep[c] = False
        T_[keep, :3] = all_cur[keep]
        T_[c, :3] = tg
        T_[c, 3] = 0.22 + 0.2 * self.rng.random(len(c))
        start[c, 3] = 0.02 + 0.3 * order[perm] + self.rng.random(len(c)) * 0.05
        attr = self.eng.read("attr")
        attr[c, 3] = W.SAND
        self.eng.upload(start=start, tgt=T_, attr=attr)
        self.mode, self.t0 = 2, t

    # ------------------------------------------------------ per frame
    def keys_state(self, t):
        press = 0.0
        since_press = since_release = 9.0
        for a, b in KEYS_DOWN:
            press = max(press, float(smooth(a, a + 0.07, t) * (1 - smooth(b, b + 0.09, t))))
            if t >= a:
                since_press = min(since_press, t - a)
            if t >= b:
                since_release = min(since_release, t - b)
        # keys sink away while the bird is on stage
        sink = float(smooth(15.3, 16.0, t) * (1 - smooth(23.1, 23.8, t))) + float(smooth(26.1, 26.8, t))
        return press, since_press, since_release, min(sink, 1.0)

    def advance(self, t):
        """Run the simulation up to the frame at time t."""
        while self.t < t - 1e-6:
            self.t = min(self.t + 1 / FPS_SIM, t)
            self._step(self.t)

    def _step(self, now):
        while self.fired < len(self.events) and self.events[self.fired][0] <= now + 1e-6:
            when, kind, arg = self.events[self.fired]
            getattr(self, "ev_" + kind)(when, arg)
            self.fired += 1
        a = self.audio
        loud = a.loud(now)
        prev, cur, blend = a.mode(now)
        kw = dict(t0=self.t0, loud=loud)
        if self.mode == 1:
            kw.update(loud=0.14 + 0.95 * loud, lift=9.0, jitter=1.0, blend=blend,
                      modeA=(*prev, 0.085), modeB=(*cur, 0.085))
        elif self.mode == 2:
            kw.update(arc=0.9 if self.t0 == T_LOGO else 1.9, swirl=0.5 if self.t0 == T_LOGO else 0.8, glowDecay=4.5)
            if self.t0 == T_LOGO:
                kw.update(loud=loud)
        elif self.mode == 3:
            age = now - self.t0
            kw.update(spring=46.0, damp=11.0, jitter=1.2 + 2.5 * loud, glowDecay=3.5,
                      blend=blend, modeA=(*prev, 0.085), modeB=(*cur, 0.085), lift=6.0,
                      formCenter=(0.0, 5.0, 0.0), formAxis=tuple(self.axis), formSpin=0.55 * age, formPulse=0.13 * loud,
                      asmCenter=(0.0, 0.0, 0.0), asmBias=0.9, asmLift=1.6)
        elif self.mode in (5, 6):
            if self.t0 == T_LOGO:
                kw.update(asmCenter=(0.0, 0.0, 0.0), asmBias=0.55, asmLift=0.9, asmGlow=0.40, glowDecay=4.0, loud=loud)
            else:
                kw.update(asmCenter=(0.4, 0.0, 0.0), asmBias=1.15, asmLift=2.6, asmGlow=0.38, glowDecay=3.0)
        sing = a.sing(now)
        onsets = [(k, o) for k, o in enumerate(a.onsets) if o <= now]
        slots = [-100.0] * 16
        for k, o in onsets[-16:]:
            slots[k % 16] = o
        s0 = SONG_AT + 0.55
        flick = hop = 0.0
        for o in [o for o in a.onsets if 0 <= now - o < 0.5] + [o for o in (SONG_AT - 0.05, SONG_AT + 0.2) if 0 <= now - o < 0.5]:
            d = now - o
            flick = max(flick, np.exp(-d * 9.0))
            hop = max(hop, np.sin(np.pi * min(d / 0.20, 1.0)))
        head = 0.30 * float(smooth(s0, s0 + 0.4, now) * (1 - smooth(SONG_AT + 4.2, SONG_AT + 4.7, now)))
        head += 0.07 * sing * float(smooth(s0, s0 + 0.4, now))
        beak = 0.04 + 0.34 * min(sing * 1.4, 1.0) if now > s0 else 0.0
        beak_w = W.HEAD_PIVOT + _rot(W.BEAK_TIP - W.HEAD_PIVOT, head)
        cam = self.camera(now)
        fwd = np.subtract(cam.target, cam.eye)
        fwd = fwd / np.linalg.norm(fwd)
        ahead = _rot(np.array((1.0, 0.0, 0.0)), head)
        nrm = 0.85 * ahead - 0.55 * fwd
        nrm /= np.linalg.norm(nrm)
        wr = np.cross(nrm, [0, 1, 0])
        wr /= np.linalg.norm(wr)
        wu = np.cross(wr, nrm)
        env = self.audio.song_history(now, 1.25, 64)
        kw.update(headPivot=tuple(W.HEAD_PIVOT), beakPivot=tuple(W.BEAK_PIVOT), headAng=head, beakAng=beak,
                  waveT=slots, waveOrigin=tuple(beak_w + np.array([0.75, 0.1, 0.0])), waveRight=tuple(wr),
                  waveUp=tuple(wu), waveSpeed=11.0, waveLife=1.25, waveSize=0.030, waveStyle=1, waveAhead=tuple(ahead), waveEnv=env,
                  tailPivot=tuple(W.TAIL_PIVOT), shoulder=tuple(W.SHOULDER), tailAng=-0.24 * flick + 0.025 * np.sin(now * 5.0),
                  wingAng=0.14 * sing + 0.06 * hop, bounce=0.24 * hop)
        if now > CHIRPS[0] - 0.01:
            # the logo bird calls twice: rings spread flat across the plate from its beak
            k = LOGO_SIZE / 1024.0
            tip = (LOGO_CENTRE[0] + (862 - 512) * k, 0.75, LOGO_CENTRE[1] + (457 - 512) * k)
            slots = [-100.0] * 16
            for j, c in enumerate(CHIRPS):
                slots[j] = c if c <= now else -100.0
            kw.update(waveT=slots, waveOrigin=tip, waveRight=(1.0, 0.0, 0.0), waveUp=(0.0, 0.0, 1.0),
                      waveStyle=0, waveSpeed=9.0, waveLife=1.1, waveSize=0.030, waveDrift=(0.0, 0.0, 0.0))
        self.eng.step(self.mode, 1 / FPS_SIM, now, substeps=3, **kw)

    def camera(self, t):
        v = CAMERA(t)
        eye, tgt = v[0:3].copy(), v[3:6]
        # a hand-held breath and a small kick on every landing
        kick = sum(np.exp(-(t - r - 0.34) * 9) * np.sin((t - r - 0.34) * 46) for r in RELEASE.values() if t > r + 0.34)
        eye[1] += 0.20 * kick
        eye[0] += 0.04 * np.sin(t * 1.7)
        aperture = float(v[7])
        # while the bird sings, focus is pulled onto its eye and not the empty air it sings into
        pin = float(smooth(17.2, 18.1, t) * (1 - smooth(22.4, 23.0, t)))
        focus = 0.0
        if pin > 0:
            d = np.asarray(tgt, float) - eye
            flat = np.linalg.norm(d)
            on_eye = np.dot(np.array((2.75, 8.0, 2.1)) - eye, d / flat)
            focus = float(flat + pin * (on_eye - flat))
            aperture *= 1 - 0.20 * pin
        return Camera(eye=tuple(eye), target=tuple(tgt), fov=float(v[6]), aperture=aperture, focus=focus)

    def look(self, t):
        L = Look()
        bird = float(smooth(T_BIRD + 0.25, T_BIRD + 1.4, t) * (1 - smooth(T_CRUMBLE + 0.3, T_CRUMBLE + 1.5, t)))
        key = np.array(L.key_dir) * (1 - bird) + np.array((-0.62, 0.60, 0.50)) * bird
        L.key_dir = tuple(key)
        L.rim_col = tuple(np.array(L.rim_col) * (1 - bird) + np.array((1.7, 1.05, 4.6)) * bird)
        L.glow_gain = 1.9
        press, sp, sr, sink = self.keys_state(t)
        L.lamps = []
        for m, (name, (x, z), (sx, sz)) in zip(self.eng.meshes, KEYS):
            y = 0.62 - 0.36 * press - 2.6 * sink
            model = np.identity(4)
            model[:3, 3] = (x, y, z)
            m["model"] = model
            m["press"] = press * (1 - sink)
            if press > 0.01 and sink < 0.5:
                L.lamps.append(((x, 0.25, z + sz / 2 + 0.25), 2.4 * press, tuple(np.array(L.violet) * 1.6)))
        # light rings on the plate: out from the keys on press, and under each syllable of song
        L.ring_center, L.ring_radius, L.ring_gain = (0, 0, KEY_Z), 0.0, 0.0
        if sp < 0.9 and sink < 0.5:
            L.ring_radius, L.ring_gain = 1.5 + 34 * sp, 2.4 * np.exp(-sp * 3.6)
        for r in RELEASE.values():
            d = t - r - 0.36
            if 0 <= d < 0.8:
                L.ring_center, L.ring_radius, L.ring_gain = (0, 0, 0.5), 2.0 + 30 * d, 1.6 * np.exp(-d * 5)
        on = [o for o in self.audio.onsets if 0 <= t - o < 0.6]
        if on:
            d = t - on[-1]
            L.ring_center, L.ring_radius, L.ring_gain = (W.HEAD_PIVOT[0], 0, 0), 2.0 + 22 * d, 1.5 * np.exp(-d * 4)
        # flash as words strike the plate
        L.flash = sum(0.010 * np.exp(-max(t - r - 0.34, 0) * 11) * (t > r + 0.30) for r in RELEASE.values())
        L.fade = float(smooth(-0.3, 0.0, t))
        return L

    def frame(self, t, samples, shutter=0.55):
        self.advance(t)
        look = self.look(t)
        cam = self.camera(t)
        self.eng.overlay_gain = float(smooth(26.5, 27.2, t))
        return self.eng.render(cam, look, samples=samples, shutter=shutter, frame_seed=int(round(t * 60)) + 1)


def _rot(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]])


def encoder(path, w, h, fps, lossless=True):
    if lossless:
        codec = ["-c:v", "hevc_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "constqp", "-qp", "13",
                 "-pix_fmt", "p010le", "-profile:v", "main10"]
    else:
        codec = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
    return subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                             *codec, "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                             str(path)], stdin=subprocess.PIPE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["stills", "render", "proxy"])
    ap.add_argument("times", nargs="?", default="")
    ap.add_argument("--width", type=int, default=0)
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--fps", type=int, default=0)
    ap.add_argument("--from", dest="a", type=float, default=0.0)
    ap.add_argument("--to", dest="b", type=float, default=DURATION)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    if args.cmd == "proxy":
        width, samples, fps = args.width or 640, args.samples or 4, args.fps or 30
    elif args.cmd == "stills":
        width, samples, fps = args.width or 1280, args.samples or 32, 60
    else:
        width, samples, fps = args.width or 3840, args.samples or 64, args.fps or 60
    height = width * 9 // 16
    gpu.wait_for_room(1800 if width > 2000 else 1100)
    film = Film(width, height, shadow=3072 if width > 1000 else 2048)
    started = time.time()
    if args.cmd == "stills":
        out = ROOT / "work" / "stills"
        out.mkdir(parents=True, exist_ok=True)
        for t in sorted(float(x) for x in args.times.split(",")):
            img = film.frame(t, samples)
            Image.fromarray(img).save(out / f"t{t:05.2f}.png")
            print(f"t={t:.2f} saved ({time.time() - started:.1f}s)", flush=True)
        return
    out = Path(args.out) if args.out else ROOT / "work" / ("proxy.mp4" if args.cmd == "proxy" else "picture.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    enc = encoder(out, width, height, fps, lossless=args.cmd == "render")
    first, last = int(round(args.a * fps)), int(round(args.b * fps))
    waited = 0
    for n in range(first, last):
        t = n / fps
        if n % 60 == 0:
            waited += gpu.wait_for_room(500, label=f"frame {n}")
        enc.stdin.write(film.frame(t, samples).tobytes())
        if n % (fps * 2) == 0:
            done = n - first + 1
            per = (time.time() - started) / done
            print(f"frame {n}/{last} {per:.2f}s/frame eta {(last - n) * per / 60:.1f} min", flush=True)
    enc.stdin.close()
    enc.wait()
    print(f"wrote {out} frames={last - first} seconds={time.time() - started:.0f} gpu_wait={waited}s")


if __name__ == "__main__":
    main()
