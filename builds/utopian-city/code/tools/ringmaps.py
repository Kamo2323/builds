"""Smaller pictures for the rocks and the beach on the ring, made from the downloads: python tools/ringmaps.py
Run it after get_assets.py. Writes ring_nor_*.png and *_1k_diff.jpg / *_diff_1k.jpg in assets/ph_ring. src/shore.py reads them."""
import OpenEXR, cv2, numpy as np
from pathlib import Path
A = Path(__file__).resolve().parent.parent / 'assets'; R = A / 'ph_ring'
def small(a, b, q): cv2.imwrite(str(b), cv2.resize(cv2.imread(str(a)), (1024, 1024), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, q]); print(b.name)
for n, r in (('rock_moss_set_01', '2k'), ('rock_moss_set_02', '2k'), ('dead_tree_trunk_02', '1k')):
    c = OpenEXR.File(str(R / n / 'textures' / f'{n}_nor_gl_{r}.exr')).channels(); k = list(c); a = np.asarray(c[k[0]].pixels if len(k) == 1 else np.stack([c[q].pixels for q in 'RGB'], -1), np.float32)[..., :3]
    s = 1024 if r == '2k' else 512; v = cv2.resize(a, (s, s), interpolation=cv2.INTER_AREA) * 2 - 1; v /= np.linalg.norm(v, axis=2, keepdims=True) + 1e-9
    cv2.imwrite(str(R / n / f'ring_nor_{s}.png'), ((v * .5 + .5)[:, :, ::-1] * 255 + .5).astype(np.uint8)); print(n, s)
    if r == '2k': small(R / n / 'textures' / f'{n}_diff_2k.jpg', R / n / 'textures' / f'{n}_diff_1k.jpg', 93)
for n in ('leafy_grass', 'coast_sand_01'): small(A / 'tex' / f'{n}_4k_diff.jpg', R / f'{n}_1k_diff.jpg', 94)
