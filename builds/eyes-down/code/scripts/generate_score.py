"""Ask Lyria for score takes written to the film's beats, then measure each with earshot.

    python scripts/generate_score.py --key-file <path to AI Studio key file>
"""
import argparse
import base64
import concurrent.futures
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "takes"
EARSHOT_PY = os.environ.get("EARSHOT_PY", sys.executable)  # Python that has earshot installed

STORY = (
    "Score for a 15 second first-person horror film: you walk through a dystopian city in the rain under a gigantic living eye "
    "that hangs over the street while rows of hooded people stand with bowed heads. The images are the five key moments in order. "
)
TIMING = (
    "EXACT TIMING: 0 to 4 seconds: immense low drone and a slow deep pulse like a giant heartbeat, it must already be gripping in the very first second, no fade in. "
    "4 to 8 seconds: pressure climbs fast as a war machine passes overhead, low strings grinding upward. "
    "At 8.5 seconds everything cuts out suddenly to near silence, only one thin fragile high tone. "
    "10 to 11.4 seconds: a reverse swell and wordless voices rise out of the silence. "
    "At 11.4 seconds ONE colossal hit, the loudest moment of the piece, with huge sustained choir. "
    "13 to 14.4 seconds: a tense accelerating pulse. "
    "At 14.5 seconds one final enormous crash, then silence. "
)

TAKES = [
    ("lyria-3-clip-preview", "take1_choir_clip", STORY + TIMING +
     "Style: terrifying sacred dystopia. Sub-bass drone in C minor, bowed metal, massive wordless male choir, huge low brass. Instrumental, no lyrics. Cinematic, wide, enormous scale."),
    ("lyria-3-clip-preview", "take2_analog_clip", STORY + TIMING +
     "Style: dark analog synthesizer score, monstrous detuned synth brass, deep saturated sub bass, mechanical clanks, cold shimmering pads. No lyrics. Sparse, heavy, expensive sounding."),
    ("lyria-3-pro-preview", "take3_orchestral_pro", STORY + TIMING +
     "Style: avant-garde horror orchestra, contrabass clusters, taiko and anvil, screeching string harmonics, thunderous wordless choir. No lyrics."),
    ("lyria-3.5", "take4_minimal_35", STORY + TIMING +
     "Style: minimal and oppressive. A single enormous sub drone, a ticking pulse, breath-like textures, then an overwhelming wall of voices and brass at the hit. No lyrics."),
    ("lyria-3.5", "take5_ritual_35", STORY + TIMING +
     "Style: ritual and industrial. Throat singing drone, deep frame drums, groaning iron, a childlike music box note in the silence, then a titanic choral impact. No lyrics."),
    ("lyria-3-clip-preview", "take6_trailer_clip", STORY + TIMING +
     "Style: modern prestige thriller trailer score, braam hits, pulsing low ostinato, risers, dead stop silence, gigantic impact with choir. No lyrics, no pop elements."),
]


def call(key, img_b64, model, name, prompt):
    t0 = time.time()
    payload = {
        "contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/png", "data": img_b64}}]}],
        "generationConfig": {"responseModalities": ["AUDIO", "TEXT"]},
    }
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        resp = json.loads(urllib.request.urlopen(req, timeout=300).read().decode())
    except Exception as e:                                    # report and carry on with the other takes
        detail = getattr(e, "read", lambda: b"")()[:300]
        print(f"[{name}] error: {e} {detail!r}", flush=True)
        return None
    for cand in resp.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inl = part.get("inlineData") or part.get("inline_data")
            if inl and inl.get("data"):
                mime = inl.get("mimeType") or inl.get("mime_type") or "audio/mpeg"
                path = OUT / (name + (".wav" if "wav" in mime else ".mp3"))
                path.write_bytes(base64.b64decode(inl["data"]))
                print(f"[{name}] saved {path.name} ({path.stat().st_size} bytes, {time.time() - t0:.0f}s, {model})", flush=True)
                return path
    print(f"[{name}] no audio in reply: {json.dumps(resp)[:300]}", flush=True)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key-file", required=True)
    ap.add_argument("--only")
    args = ap.parse_args()
    key = Path(args.key_file).read_text(encoding="utf-8").strip()
    img_b64 = base64.b64encode((OUT / "lyria_strip.png").read_bytes()).decode()
    takes = [t for t in TAKES if not args.only or t[1] in args.only.split(",")]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        saved = [p for p in ex.map(lambda t: call(key, img_b64, *t), takes) if p]
    (OUT / "prompts.json").write_text(json.dumps([{"model": m, "name": n, "prompt": p} for m, n, p in TAKES], indent=1), encoding="utf-8")
    for path in sorted(saved):
        res = subprocess.run([EARSHOT_PY, "-m", "earshot", "measure", str(path), "--music"], capture_output=True, text=True)
        print(res.stdout.strip() or res.stderr.strip(), flush=True)


if __name__ == "__main__":
    main()
