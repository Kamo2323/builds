"""Real terrain for the mountains: public domain USGS elevation of Kauai and West Maui, from the open Terrain Tiles bucket. Writes assets/dem/*.npy in metres."""
import numpy as np, math, io, urllib.request, concurrent.futures as cf
from PIL import Image
from pathlib import Path
O = Path('assets/dem'); O.mkdir(parents=True, exist_ok=True); Z = 12
xy = lambda la, lo: (int((lo + 180) / 360 * 2**Z), int((1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * 2**Z))
def tile(a):
    x, y = a; r = urllib.request.Request(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png', headers={'User-Agent': 'terrain-fetch'}); b = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(r, timeout=40).read())).convert('RGB'), np.float32)
    return a, b[..., 0] * 256 + b[..., 1] + b[..., 2] / 256 - 32768
for n, (la0, la1, lo0, lo1) in dict(kauai=(21.86, 22.25, -159.80, -159.28), maui=(20.74, 21.04, -156.72, -156.46)).items():
    x0, y0 = xy(la1, lo0); x1, y1 = xy(la0, lo1); T = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    with cf.ThreadPoolExecutor(8) as ex: R = dict(ex.map(tile, T))
    H = np.concatenate([np.concatenate([R[x, y] for x in range(x0, x1 + 1)], 1) for y in range(y0, y1 + 1)], 0); np.save(O / f'{n}.npy', H.astype(np.float32)); print(n, H.shape, H.min(), H.max(), 'm per pixel', round(156543 * math.cos(math.radians(la0)) / 2**Z, 1))
