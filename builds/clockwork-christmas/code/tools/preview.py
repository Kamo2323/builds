"""Frames to film with sound.  python tools/preview.py DIR out.mp4 [names=1] [crf=18]   DIR holds NNNN.jpg or NNNN.png. A missing frame is an error unless hold=1."""
import sys, subprocess; from pathlib import Path; ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'src'))
import cv2, numpy as np, layout as L, post
from concurrent.futures import ThreadPoolExecutor
d, out = Path(sys.argv[1]), sys.argv[2]; A = dict(a.split('=') for a in sys.argv[3:]); names = A.get('names', '1') == '1'; hold = A.get('hold') == '1'
F = [next((p for p in (d / f'{f:04d}.jpg', d / f'{f:04d}.png') if p.exists()), None) for f in range(L.NF)]; miss = [i for i, p in enumerate(F) if p is None]; print('missing', len(miss), miss[:12])
if miss and not hold: sys.exit(1)
for i in miss: F[i] = F[i - 1] if i else next(p for p in F if p)
def load(i): x = cv2.imread(str(F[i])).astype(np.float32) / 255; x = post.name(x[..., ::-1], i)[..., ::-1] if names else x; return (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
h, w = load(0).shape[:2]; P = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', '24', '-i', '-', '-i', str(ROOT / 'out/score.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', A.get('crf', '18'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
with ThreadPoolExecutor(6) as ex:
    for i in range(0, L.NF, 48):
        for x in ex.map(load, range(i, min(i + 48, L.NF))): P.stdin.write(x.tobytes())
P.stdin.close(); print('ffmpeg', P.wait(), out, round(Path(out).stat().st_size / 1e6, 1), 'MB')
