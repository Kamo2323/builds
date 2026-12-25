"""Minimal ElevenLabs client. The key is read from a key file into memory only.

It is never printed, logged, copied into the project or passed on a command line.
usage:
  eleven.py voices
  eleven.py tts <voice_id> <out.mp3> <text>      (writes <out>.json with character timings)
  eleven.py sfx <out.mp3> <seconds> <prompt>
  eleven.py left
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

KEY_PATH = Path(os.environ.get("ELEVENLABS_KEY_FILE", "elevenlabs.key"))
API = "https://api.elevenlabs.io"
LEDGER = Path(__file__).resolve().parents[1] / "notes" / "eleven_ledger.jsonl"


def _call(path, body=None, timeout=180):
    key = KEY_PATH.read_text(encoding="utf-8-sig").strip()
    req = urllib.request.Request(
        API + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "User-Agent": "film-tool"},
        method="GET" if body is None else "POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")[:400].replace(key, "[key]")
        raise SystemExit(f"ElevenLabs HTTP {err.code}: {detail}")


def left():
    d = json.loads(_call("/v1/user/subscription"))
    return d["character_limit"] - d["character_count"]


def log(entry):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")


def main():
    cmd = sys.argv[1]
    if cmd == "voices":
        for v in json.loads(_call("/v1/voices"))["voices"]:
            lab = v.get("labels") or {}
            print(v["voice_id"], "|", v["name"], "|", v.get("category"), "|",
                  ", ".join(f"{k}={lab[k]}" for k in ("gender", "age", "accent", "descriptive", "use_case") if k in lab))
    elif cmd == "left":
        print("left:", left())
    elif cmd == "tts":
        voice, out, text = sys.argv[2], Path(sys.argv[3]), sys.argv[4]
        model = sys.argv[5] if len(sys.argv) > 5 else "eleven_multilingual_v2"
        body = {"text": text, "model_id": model,
                "voice_settings": {"stability": 0.38, "similarity_boost": 0.8, "style": 0.35,
                                   "use_speaker_boost": True, "speed": 1.04}}
        res = json.loads(_call(f"/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128", body))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(base64.b64decode(res["audio_base64"]))
        out.with_suffix(".json").write_text(json.dumps(res.get("alignment")), encoding="utf-8")
        log({"kind": "tts", "voice": voice, "model": model, "chars": len(text), "out": out.name, "text": text})
        print("saved", out.name, len(text), "chars")
    elif cmd == "sfx":
        out, seconds, prompt = Path(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
        audio = _call("/v1/sound-generation?output_format=mp3_44100_128",
                      {"text": prompt, "duration_seconds": seconds, "prompt_influence": 0.55})
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(audio)
        log({"kind": "sfx", "seconds": seconds, "out": out.name, "prompt": prompt})
        print("saved", out.name)
    else:
        raise SystemExit("unknown command")


if __name__ == "__main__":
    main()
