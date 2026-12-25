"""ElevenLabs helper. Reads the existing key in-process; never prints, logs or copies it.

  python scripts/eleven.py status          plan, allowance, stock voices
  python scripts/eleven.py say VOICE_ID    narrate audio/narration.json (skips lines already made)
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = os.environ.get("ELEVENLABS_KEY_FILE", "elevenlabs.key")  # a text file that holds only the key
API = "https://api.elevenlabs.io/v1"


def call(path, body=None):
    key = open(KEY_FILE, encoding="utf-8-sig").read().strip()
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None)
    req.add_header("xi-api-key", key)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400].replace(key, "<key>")
        raise SystemExit(f"HTTP {e.code} on {path.split('?')[0]}: {detail}")


def status():
    s = call("/user/subscription")
    keep = ("tier", "status", "character_count", "character_limit", "can_extend_character_limit",
            "max_credit_limit_extension", "allowed_to_extend_character_limit", "next_character_count_reset_unix",
            "current_overage", "billing_period")
    print(json.dumps({k: s.get(k) for k in keep}, indent=1))
    print("remaining included:", s["character_limit"] - s["character_count"])
    for v in call("/voices")["voices"]:
        if v.get("category") == "premade":
            lab = v.get("labels") or {}
            print(f"{v['voice_id']}  {v['name'][:44]:44}  {lab.get('accent','')},{lab.get('age','')},{lab.get('use_case','')}")


def say(voice_id):
    spec = json.load(open(os.path.join(ROOT, "audio", "narration.json"), encoding="utf-8"))
    out = os.path.join(ROOT, "audio", "vo")
    os.makedirs(out, exist_ok=True)
    s = call("/user/subscription")
    remaining = s["character_limit"] - s["character_count"]
    todo = [ln for ln in spec["lines"] if not os.path.exists(os.path.join(out, ln["id"] + ".mp3"))]
    need = sum(len(ln["text"]) for ln in todo)
    print(f"lines to make: {len(todo)}, characters: {need}, included allowance left: {remaining}")
    if need > remaining:
        raise SystemExit("Not enough included allowance. Nothing generated, to avoid overage charges.")
    for ln in todo:
        r = call(f"/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128", {
            "text": ln["text"], "model_id": spec["model_id"], "voice_settings": spec["voice_settings"],
        })
        open(os.path.join(out, ln["id"] + ".mp3"), "wb").write(base64.b64decode(r["audio_base64"]))
        json.dump(r.get("alignment"), open(os.path.join(out, ln["id"] + ".json"), "w"))
        print("made", ln["id"], len(ln["text"]))
    s = call("/user/subscription")
    print("characters used this period:", s["character_count"], "of", s["character_limit"])


def sfx():
    """Make the effects listed in audio/sfx.json that are not on disk yet, inside the included allowance."""
    spec = json.load(open(os.path.join(ROOT, "audio", "sfx.json"), encoding="utf-8"))
    out = os.path.join(ROOT, "audio", "sfx")
    os.makedirs(out, exist_ok=True)
    todo = [x for x in spec if not os.path.exists(os.path.join(out, x["id"] + ".mp3"))]
    s = call("/user/subscription")
    remaining = s["character_limit"] - s["character_count"]
    need = int(sum(x["seconds"] for x in todo) * 40)
    print(f"effects to make: {len(todo)}, estimated credits: {need}, included allowance left: {remaining}")
    if need > remaining - 2000:
        raise SystemExit("Too close to the included allowance. Nothing generated.")
    for x in todo:
        key = open(KEY_FILE, encoding="utf-8-sig").read().strip()
        body = {"text": x["text"], "duration_seconds": x["seconds"], "prompt_influence": x.get("influence", 0.45),
                "model_id": "eleven_text_to_sound_v2"}
        req = urllib.request.Request(API + "/sound-generation?output_format=mp3_44100_128", data=json.dumps(body).encode())
        req.add_header("xi-api-key", key)
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                open(os.path.join(out, x["id"] + ".mp3"), "wb").write(r.read())
        except urllib.error.HTTPError as e:
            raise SystemExit(f"HTTP {e.code} on {x['id']}: " + e.read().decode('utf-8', 'replace')[:300].replace(key, "<key>"))
        print("made", x["id"])
    s = call("/user/subscription")
    print("credits used this period:", s["character_count"], "of", s["character_limit"])


if __name__ == "__main__":
    if sys.argv[1] == "status":
        status()
    elif sys.argv[1] == "sfx":
        sfx()
    else:
        say(sys.argv[2])
