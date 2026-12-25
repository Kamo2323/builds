import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

WORLD_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.environ.get('AUDIO_GEN_DIR') or os.path.join(WORLD_DIR, 'build-log', 'audio-gen')
REF_IMG = os.path.join(WORLD_DIR, 'build-log', '10_v3_final_cut_4up.png')
PY_EXE = sys.executable

# The API key comes only from the environment; it is never printed.
API_KEY = os.environ.get('GEMINI_API_KEY', '').strip()
if not API_KEY:
    sys.exit('Set GEMINI_API_KEY in the environment first.')
os.makedirs(OUT_DIR, exist_ok=True)
IMG_B64 = base64.b64encode(open(REF_IMG, 'rb').read()).decode('ascii')


def save_audio_from_resp(resp, fname, dt):
    saved_paths = []
    for idx, out in enumerate(resp.get('outputs', [])):
        if out.get('type') == 'audio' and out.get('data'):
            mime = out.get('mime_type', 'audio/mpeg')
            ext = '.wav' if 'wav' in mime else '.mp3'
            fp = os.path.join(OUT_DIR, f'{fname}{ext}')
            with open(fp, 'wb') as f:
                f.write(base64.b64decode(out['data']))
            print(f'[{fname}] SAVED {fp} ({os.path.getsize(fp)} bytes, {mime}, {dt:.1f}s)', flush=True)
            saved_paths.append(fp)
        elif out.get('type') == 'text' and out.get('text'):
            print(f'[{fname}] text: {out["text"][:220]}', flush=True)

    if not saved_paths:
        for cand in resp.get('candidates', []):
            for part in cand.get('content', {}).get('parts', []):
                inl = part.get('inlineData') or part.get('inline_data')
                if inl and inl.get('data'):
                    mime = inl.get('mimeType') or inl.get('mime_type') or 'audio/mpeg'
                    ext = '.wav' if 'wav' in mime else '.mp3'
                    fp = os.path.join(OUT_DIR, f'{fname}{ext}')
                    with open(fp, 'wb') as f:
                        f.write(base64.b64decode(inl['data']))
                    print(f'[{fname}] SAVED {fp} ({os.path.getsize(fp)} bytes, {mime}, {dt:.1f}s)', flush=True)
                    saved_paths.append(fp)
                elif part.get('text'):
                    print(f'[{fname}] text: {part["text"][:220]}', flush=True)

    if not saved_paths:
        print(f'[{fname}] NO AUDIO FOUND. keys={list(resp.keys())} snippet={str(resp)[:350]}', flush=True)
    return saved_paths


def call_lyria(model, fname, prompt, use_image=True):
    print(f'\n--- Generating {fname} via {model} ---', flush=True)
    t0 = time.time()

    # 1. Try v1beta/models/{model}:generateContent with responseModalities=['AUDIO']
    parts = [{'text': prompt}]
    if use_image:
        parts.append({'inline_data': {'mime_type': 'image/png', 'data': IMG_B64}})
    payload_gc = {
        'contents': [{'parts': parts}],
        'generationConfig': {
            'responseModalities': ['AUDIO', 'TEXT'],
        },
    }
    url_gc = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    req = urllib.request.Request(
        url_gc,
        data=json.dumps(payload_gc).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': API_KEY},
    )
    try:
        resp = json.loads(urllib.request.urlopen(req, timeout=240).read().decode('utf-8'))
        paths = save_audio_from_resp(resp, fname, time.time() - t0)
        if paths:
            return paths
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', errors='replace')
        print(f'[{fname}] generateContent HTTP {e.code}: {body[:400]}', flush=True)

    # 2. Fallback: v1beta/interactions
    payload_inter = {
        'model': model,
        'input': (
            [
                {'type': 'text', 'text': prompt},
                {'type': 'image', 'data': IMG_B64, 'mime_type': 'image/png'},
            ]
            if use_image
            else prompt
        ),
    }
    url_inter = 'https://generativelanguage.googleapis.com/v1beta/interactions'
    req2 = urllib.request.Request(
        url_inter,
        data=json.dumps(payload_inter).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': API_KEY},
    )
    try:
        resp2 = json.loads(urllib.request.urlopen(req2, timeout=240).read().decode('utf-8'))
        return save_audio_from_resp(resp2, fname, time.time() - t0)
    except urllib.error.HTTPError as e2:
        body2 = e2.read().decode('utf-8', errors='replace')
        print(f'[{fname}] interactions HTTP {e2.code}: {body2[:400]}', flush=True)
        return []


TAKES = [
    (
        'lyria-3-clip-preview',
        'take1_sc_discovery_clip',
        (
            'Purely instrumental orchestral sci-fi planet-exploration film score, zero lyrics, zero words, '
            '68 BPM half-time pulse in E minor rising into triumphant C major 7 and G major. '
            'Lush warm atmospheric synth pads, soft rippling cello ostinato, noble sweeping French horns, '
            'soaring legato violins, delicate harp arpeggios, and ethereal wordless distant choir. '
            'Begins hushed and awe-filled over a golden sunlit alien valley, swells heroically in the middle '
            'with noble brass and cascading strings, then builds into a breathtaking transcendent orchestral sunset crescendo '
            'resolving gracefully onto a warm sustained chord tail. Warm concert hall reverb, rich deep orchestral low end, '
            'zero pop drums, zero harsh treble.'
        ),
        True,
    ),
    (
        'lyria-3-clip-preview',
        'take2_sc_ethereal_horn_clip',
        (
            'Purely instrumental majestic space-exploration orchestral cue in A minor resolving to radiant F major 7 and C major, '
            '62 BPM slow noble pulse, zero lyrics. Inspired by symphonic planetary-discovery game soundtracks. '
            'Starts with warm solo cello, gentle echoing piano notes, and a soft ethereal wordless soprano vocal line floating '
            'above lush shimmering string pads. Sweeping French horns and soaring high violins enter with wonder and colossal scale, '
            'rising through a luminous arpeggiated cello bridge into an emotional symphonic climax with full warm brass, '
            'ethereal choir, and deep resonant sub-bass orchestral drums, tapering warmly to a glowing chord at the end. '
            'Studio symphony orchestra, ultra-clean film trailer mix.'
        ),
        True,
    ),
    (
        'lyria-3-pro-preview',
        'take3_sc_symphony_pro',
        (
            'A purely instrumental 35-second cinematic orchestral sci-fi discovery cue in E minor to triumphant C major 7, '
            '68 BPM, strictly no lyrics and no pop beats. Structure: opens warm and breathless with shimmering golden-hour synth pad, '
            'soft solo cello, and pulsing low strings; builds smoothly into noble sweeping French horns and soaring unison violins '
            'evoking towering cliffs and waterfalls; swells into a monumental starstruck symphonic crescendo with full symphony orchestra, '
            'heroic warm brass chords, ethereal wordless choir, and deep resonant concert bass drums, then resolves peacefully '
            'onto a lush sustained chord with natural hall decay.'
        ),
        True,
    ),
    (
        'lyria-3.5',
        'take4_sc_lyria35',
        (
            'Purely instrumental orchestral sci-fi planet-discovery film score, strictly 30 seconds long, zero lyrics, zero spoken words, '
            '66 BPM slow noble pulse in A minor resolving to F major 7 and G major. '
            'Lush warm atmospheric pads, gentle cello ostinato, delicate high piano sparkles, sweeping noble French horns, '
            'soaring legato symphony strings, ethereal wordless soprano choir, and deep soft cinematic bass swells. '
            'Opens intimate and awe-struck at golden hour, grows steadily across 25 seconds into a breathtaking emotional orchestral climax, '
            'and settles gently onto a warm glowing final chord.'
        ),
        True,
    ),
]

all_saved = []
for model, fname, prompt, use_img in TAKES:
    all_saved.extend(call_lyria(model, fname, prompt, use_img))

print('\n=== EARSHOT MEASURE SUMMARY ===', flush=True)
for fp in all_saved:
    res = subprocess.run([PY_EXE, '-m', 'earshot', 'measure', fp, '--music'], capture_output=True, text=True)
    print(res.stdout.strip() or res.stderr.strip(), flush=True)
