"""Build the soundtrack and the caption files from one timeline (run with Blender's python).

Writes audio/mix.wav (narration + effects + score), audio/stems/*.wav, out/pompeii-ad79.srt and
audio/captions.ass (burned-in captions and on-screen labels), audio/labels.ass (labels only).
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import common  # noqa: E402

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
SR = 48000
DUR = common.FRAMES / common.FPS
N = int(round(DUR * SR))


def t_of(frame):
    return (frame - 1) / common.FPS


VO_START = {"n1": 0.40, "n2": 6.30, "n3": 12.85, "n4": 18.10, "n5": 24.85, "n6": 30.35, "n7": 37.50, "n8": 43.20}


def decode(path, chain=None):
    cmd = [FFMPEG, "-v", "error", "-i", path]
    if chain:
        cmd += ["-af", chain]
    cmd += ["-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def env(n, points):
    """Piecewise-linear gain envelope; points are (seconds, linear gain)."""
    t = np.arange(n) / SR
    return np.interp(t, [p[0] for p in points], [p[1] for p in points]).astype(np.float32)


def db(x):
    return 10.0 ** (x / 20.0)


class Bus:
    def __init__(self):
        self.x = np.zeros((N, 2), np.float32)

    def put(self, clip, at, gain_db=0.0, fade_in=0.01, fade_out=0.3, skip=0.0, length=None, pan=0.0):
        c = clip[int(skip * SR):]
        if length:
            c = c[: int(length * SR)]
        if not len(c):
            return
        c = c.copy()
        fi, fo = min(int(fade_in * SR), len(c)), min(int(fade_out * SR), len(c))
        if fi:
            c[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
        if fo:
            c[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        c *= db(gain_db) * np.array([min(1.0, 1.0 - pan), min(1.0, 1.0 + pan)], np.float32)
        i = int(round(at * SR))
        if i < 0:
            c, i = c[-i:], 0
        n = min(len(c), N - i)
        if n > 0:
            self.x[i:i + n] += c[:n]


def pad_note(freq, seconds, detune=0.0022):
    """A soft bowed-string-like tone built from a few detuned partials."""
    t = np.arange(int(seconds * SR)) / SR
    out = np.zeros((len(t), 2), np.float32)
    rng = np.random.default_rng(int(freq * 100))
    for ch, sign in ((0, -1), (1, 1)):
        y = np.zeros(len(t))
        for h, a in ((1, 1.0), (2, 0.42), (3, 0.22), (4, 0.10), (5, 0.05)):
            for d in (-detune, 0.0, detune):
                vib = 0.0015 * np.sin(2 * np.pi * (4.6 + rng.random()) * t + rng.random() * 6.28)
                f = freq * h * (1 + d + sign * 0.0006)
                y += a * np.sin(2 * np.pi * f * t + f * vib + rng.random() * 6.28)
        out[:, ch] = y / 6.0
    return out


def score():
    b = Bus()
    d2, a2, d3, f3, a3, fs3 = 73.42, 110.0, 146.83, 174.61, 220.0, 185.0

    def chord(notes, at, length, gain, attack, release):
        for f in notes:
            b.put(pad_note(f, length), at, gain, fade_in=attack, fade_out=release)

    chord((d2, a2), 0.0, 6.1, -22, 0.05, 0.1)
    chord((d2, a2, d3), 17.4, 13.0, -27, 3.0, 3.0)
    chord((d2, a2, f3), 28.5, 8.3, -28, 2.5, 0.6)
    chord((d2, d3, f3, a3), 37.0, 4.45, -22, 2.5, 0.08)
    chord((d2, a2, fs3, a3), 43.0, 6.5, -27, 2.8, 2.5)
    return b.x


def effects():
    s = {n: decode(os.path.join(ROOT, "audio", "sfx", n + ".mp3")) for n in
         ("rumble", "pumice_rain", "roof_crack", "roof_collapse", "thunder", "morning_street", "tremor", "blast",
          "pumice_pour", "wall_break", "surge", "excavation")}
    muffled = lambda n, hz: decode(os.path.join(ROOT, "audio", "sfx", n + ".mp3"), f"lowpass=f={hz}")
    b = Bus()
    fail, tremor, wall = t_of(common.ROOF_FAIL), t_of(common.TREMOR_ROOM), t_of(common.WALL_FAIL)
    # S01 street collapse
    b.put(s["rumble"], 0.0, -9, skip=3.0, length=6.0, fade_in=0.02, fade_out=0.03)
    b.put(s["pumice_rain"], 0.0, 4, skip=2.6, length=6.0, fade_out=0.03)
    b.put(s["thunder"], 0.02, -9, skip=0.3, length=2.0, pan=-0.3)
    b.put(s["roof_crack"], fail - 2.45, -4, fade_out=0.2, pan=-0.35)
    b.put(s["roof_collapse"], fail - 0.20, 1, length=4.15, fade_out=0.05, pan=-0.15)
    b.put(s["thunder"], t_of(112), -7, length=1.35, fade_out=0.03, pan=0.3)
    # S02 morning
    b.put(s["morning_street"], 6.0, 11, length=6.0, fade_in=0.05, fade_out=0.25)
    b.put(muffled("tremor", 220), 9.6, -12, length=2.4, fade_in=0.6, fade_out=0.8)
    # S03 room
    b.put(muffled("morning_street", 1400), 12.0, 6, skip=1.6, length=5.5, fade_in=0.2, fade_out=0.3)
    b.put(s["tremor"], tremor - 0.15, -6, fade_out=0.8)
    # S04 eruption
    b.put(s["blast"], 17.52, -5, length=7.0, fade_in=0.01, fade_out=1.5)
    b.put(s["rumble"], 19.0, -15, length=5.5, fade_in=1.5, fade_out=0.6)
    b.put(s["thunder"], 21.6, -13, fade_out=1.0, pan=-0.25)
    # S05 pumice indoors
    b.put(s["pumice_pour"], 24.3, 4, length=5.9, fade_in=0.1, fade_out=0.5, pan=0.2)
    b.put(muffled("pumice_rain", 2600), 24.5, -2, length=5.5, fade_in=0.2, fade_out=0.6)
    b.put(muffled("rumble", 320), 24.5, -13, length=12.0, fade_in=0.5, fade_out=1.0)
    # S06 night and the wall
    b.put(muffled("pumice_rain", 900), 30.0, -9, skip=3.0, length=2.6, fade_out=1.2)
    b.put(muffled("tremor", 900), wall - 1.15, -7, length=2.4, fade_in=0.5, fade_out=0.5)
    b.put(s["wall_break"], wall - 0.80, 5, fade_out=0.6, pan=0.25)
    b.put(s["roof_collapse"], wall, -9, skip=1.2, length=1.1, fade_out=0.4)
    # S07 pyroclastic current
    b.put(s["surge"], 36.95, 5, length=4.55, fade_in=0.4, fade_out=0.02)
    b.put(s["blast"], 37.0, -12, length=4.45, fade_in=0.3, fade_out=0.02)
    b.put(s["rumble"], 37.0, -10, skip=3.0, length=4.48, fade_in=0.6, fade_out=0.02)
    b.put(muffled("blast", 600), t_of(common.PDC_HIT) - 0.06, -2, length=0.6, fade_in=0.01, fade_out=0.04)
    # S08 today
    b.put(s["excavation"], 42.0, 12, skip=0.6, length=7.4, fade_in=1.2, fade_out=1.5)
    return b.x


def narration():
    b = Bus()
    spans = []
    for key, at in VO_START.items():
        x = decode(os.path.join(ROOT, "audio", "vo", key + ".mp3"),
                   "highpass=f=70,equalizer=f=3000:t=q:w=1:g=1.5,acompressor=threshold=-20dB:ratio=2.2:attack=8:release=160:makeup=2")
        rms = math.sqrt(float(np.mean(x[np.abs(x).max(axis=1) > 0.02] ** 2)))
        b.put(x, at, 20 * math.log10(0.125 / rms), fade_in=0.01, fade_out=0.05)
        spans.append((at, at + len(x) / SR))
    return b.x, spans


def duck_curve(spans, depth_db):
    pts = [(0.0, 1.0)]
    for a, z in spans:
        pts += [(a - 0.18, 1.0), (a + 0.02, db(depth_db)), (z - 0.15, db(depth_db)), (z + 0.35, 1.0)]
    clean = []
    for p in pts:
        if clean and p[0] <= clean[-1][0]:
            p = (clean[-1][0] + 0.01, min(p[1], clean[-1][1]))
        clean.append(p)
    return env(N, clean + [(DUR, clean[-1][1])])


def write_wav(path, x):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    y = np.clip(x, -1.0, 1.0)
    data = (y * 8388607).astype(np.int32)
    b = data.reshape(-1).astype("<i4").tobytes()
    b24 = np.frombuffer(b, np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(b24)


# ---------------------------------------------------------------- captions and labels

def chunks():
    """Caption chunks timed from the voice's own character alignment."""
    lines = {ln["id"]: ln["text"] for ln in
             json.load(open(os.path.join(ROOT, "audio", "narration.json"), encoding="utf-8"))["lines"]}
    out = []
    for key, text in lines.items():
        al = json.load(open(os.path.join(ROOT, "audio", "vo", key + ".json")))
        starts, ends = al["character_start_times_seconds"], al["character_end_times_seconds"]
        words, pos = [], 0
        for w in text.split(" "):
            words.append((w, starts[pos], ends[min(pos + len(w) - 1, len(ends) - 1)]))
            pos += len(w) + 1
        # phrases end at punctuation; long ones split near the middle, short ones share a caption
        size = lambda ws: len(" ".join(c[0] for c in ws))
        phrases, cur = [], []
        for w in words:
            cur.append(w)
            if w[0].endswith((".", "?", "!", ",")):
                phrases.append(cur)
                cur = []
        if cur:
            phrases.append(cur)

        def split(ws):
            if size(ws) <= 42:
                return [ws]
            weak = ("of", "the", "a", "an", "and", "to", "in", "with", "were")  # don't end a caption on these
            cut = min(range(2, len(ws) - 1), key=lambda i: abs(size(ws[:i]) - size(ws[i:]))
                      + (12 if ws[i - 1][0].lower() in weak else 0))
            return split(ws[:cut]) + split(ws[cut:])

        pieces = []
        for ph in (p for phrase in phrases for p in split(phrase)):
            if pieces and size(pieces[-1] + ph) <= 30 and not pieces[-1][-1][0].endswith("."):
                pieces[-1] = pieces[-1] + ph
            else:
                pieces.append(ph)
        for p in pieces:
            out.append([VO_START[key] + p[0][1], VO_START[key] + p[-1][2], " ".join(c[0] for c in p)])
    for i, c in enumerate(out):
        nxt = out[i + 1][0] if i + 1 < len(out) else DUR
        c[1] = min(max(c[1] + 0.30, c[0] + 1.0), nxt - 0.04)
    return out


def stamp(t, sep=",", cs=False):
    h, rem = divmod(max(0.0, t), 3600)
    m, s = divmod(rem, 60)
    if cs:
        return f"{int(h)}:{int(m):02d}:{s:05.2f}"
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}{sep}{int(round((s % 1) * 1000)) % 1000:03d}"


ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Segoe UI Semibold,62,&H00FFFFFF,&H00FFFFFF,&H5A000000,&H8C000000,0,0,0,0,100,100,0,0,1,3,2,2,200,200,72,1
Style: Title,Constantia,92,&H00F2F6FA,&H00FFFFFF,&H64000000,&H96000000,0,0,0,0,100,100,6,0,1,2,3,7,90,90,70,1
Style: Time,Segoe UI Semibold,46,&H00E8F1FA,&H00FFFFFF,&H64000000,&H96000000,0,0,0,0,100,100,3,0,1,2,2,7,92,90,74,1
Style: Note,Segoe UI,34,&H30FFFFFF,&H00FFFFFF,&H78000000,&HA0000000,0,0,0,0,100,100,1,0,1,1.4,1,9,40,40,30,1
Style: Source,Segoe UI,36,&H18FFFFFF,&H00FFFFFF,&H6A000000,&H6A000000,0,0,0,0,100,100,0,0,3,9,0,8,120,120,36,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def labels():
    ev = [
        (0.0, 5.6, "Title", r"{\fad(0,300)}POMPEII · AD 79"),
        (6.05, 9.2, "Time", r"{\fad(120,250)}THAT MORNING"),
        (17.6, 21.0, "Time", r"{\fad(200,250)}ABOUT 1 P.M."),
        (24.6, 27.2, "Time", r"{\fad(200,250)}HOUR AFTER HOUR"),
        (30.1, 33.0, "Time", r"{\fad(200,250)}THAT NIGHT"),
        (37.1, 40.0, "Time", r"{\fad(200,250)}THE NEXT MORNING"),
        (41.8, 45.0, "Time", r"{\fad(500,400)}TODAY"),
        (0.0, 41.4, "Note", "Reconstruction"),
        (44.6, DUR, "Source", r"{\fad(600,0)}Reconstruction. Room A, Insula dei Casti Amanti, after Sparice et al. 2024"),
    ]
    return [f"Dialogue: 1,{stamp(a, cs=True)},{stamp(z, cs=True)},{style},,0,0,0,,{text}" for a, z, style, text in ev]


def write_captions():
    c = chunks()
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    with open(os.path.join(ROOT, "out", "pompeii-ad79.srt"), "w", encoding="utf-8") as fh:
        for i, (a, z, s) in enumerate(c, 1):
            fh.write(f"{i}\n{stamp(a)} --> {stamp(z)}\n{s}\n\n")
    lab = labels()
    cap = [f"Dialogue: 0,{stamp(a, cs=True)},{stamp(z, cs=True)},Cap,,0,0,0,,{s}" for a, z, s in c]
    with open(os.path.join(ROOT, "audio", "captions.ass"), "w", encoding="utf-8-sig") as fh:
        fh.write(ASS_HEAD + "\n".join(lab + cap) + "\n")
    with open(os.path.join(ROOT, "audio", "labels.ass"), "w", encoding="utf-8-sig") as fh:
        fh.write(ASS_HEAD + "\n".join(lab) + "\n")
    for a, z, s in c:
        print(f"{a:6.2f} {z:6.2f}  {s}")


def main():
    vo, spans = narration()
    fx = effects()
    mu = score()
    fx_d = fx * duck_curve(spans, -7.5)[:, None]
    mu_d = mu * duck_curve(spans, -5.0)[:, None]
    gate = env(N, [(0, 1), (41.44, 1), (41.50, 0.0), (41.95, 0.0), (42.6, 1), (DUR - 0.05, 1), (DUR, 0.6)])[:, None]
    mix = vo + (fx_d * 0.85 + mu_d * 0.8) * gate
    mix = np.tanh(mix * 0.95) / 0.95
    stems = os.path.join(ROOT, "audio", "stems")
    write_wav(os.path.join(stems, "narration.wav"), vo)
    write_wav(os.path.join(stems, "effects.wav"), fx * gate)
    write_wav(os.path.join(stems, "score.wav"), mu * gate)
    raw = os.path.join(ROOT, "audio", "mix_raw.wav")
    write_wav(raw, mix)
    probe = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", raw, "-af",
                            "loudnorm=I=-15:TP=-1.5:LRA=14:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
    m = json.loads(probe[probe.rindex("{"):probe.rindex("}") + 1])
    second = (f"loudnorm=I=-15:TP=-1.5:LRA=14:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", raw, "-af", second, "-ar", str(SR), "-c:a", "pcm_s24le",
                    os.path.join(ROOT, "audio", "mix.wav")], check=True)
    print("measured before normalising:", m["input_i"], "LUFS", m["input_tp"], "dBTP")
    write_captions()


if __name__ == "__main__":
    main()
