# Makes the small copies of the game's files for the hosted build: pictures to AVIF, data to gzip.
# python -I tools/web_files.py <out folder> <list.json>. Finished files are kept by content, so a second run takes a second.
import sys, os, io, json, struct, gzip, hashlib, site
sys.path.append(site.getusersitepackages()); import numpy as np  # -I leaves this folder out
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
here = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(here, '..', 'public', 'assets'); out, listing = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
V = '4'  # change this when the settings change
def avif(data, q):
    im = Image.open(io.BytesIO(data)); im = im if im.mode in ('RGB', 'RGBA') else im.convert('RGBA' if 'A' in im.mode or im.mode == 'P' else 'RGB'); b = io.BytesIO()
    im.info.pop('icc_profile', None); im.save(b, 'AVIF', quality=q, subsampling='4:4:4', speed=6, max_threads=2, icc_profile=b'', exif=b''); return b.getvalue()
# bytes of numbers that lie side by side pack better when every first byte comes first, then every second byte, and when only the change to the one before is kept. core/net.js undoes it
PLANES = {'world/mask.bin': (4, 0)}
def planes(d, s, delta):
    n = len(d) // s; out = []
    for c in range(s):
        p = d[c:n * s:s]; out.append(bytes([p[0]] + [(y - x) & 255 for x, y in zip(p, p[1:])]) if delta else p)
    return b''.join(out) + d[n * s:]
# Shapes: numbers with a fraction are kept as 16 bit steps between the smallest and the largest, the error is at most half a step (under 1 mm for the largest animal). Every number is stored as the change to the one before.
# A packed file is: length of the list, the list as JSON, then the parts. core/net.js puts the original layout back.
BITS = {'POSITION': 16, 'NORMAL': 12, 'TANGENT': 12}
def zig(d, size): b = size * 8; d = d.astype(np.int64); d = ((d + (1 << (b - 1))) & ((1 << b) - 1)) - (1 << (b - 1)); return (d << 1) ^ (d >> 63)
def split(z, size): return b''.join(((z >> (8 * k)) & 255).astype(np.uint8).tobytes() for k in range(size))
def floats(B, at, n, c, stride, bits):
    x = np.lib.stride_tricks.as_strided(np.frombuffer(B, np.float32, ((n - 1) * stride + c * 4) // 4, at), (n, c), (stride, 4)).astype(np.float64); lo = x.min(0); st = (x.max(0) - lo) / ((1 << bits) - 1); q = np.round((x - lo) / np.where(st > 0, st, 1)).astype(np.int64)
    return ['f', at, n, c, stride, lo.tolist(), st.tolist()], b''.join(split(zig(np.diff(q[:, i], prepend=0), 2), 2) for i in range(c))
def index(B, at, n, size): return ['i', at, n, size], split(zig(np.diff(np.frombuffer(B, {2: np.uint16, 4: np.uint32}[size], n, at).astype(np.int64), prepend=0), size), size)
def small(B, at, n, c, stride): x = np.lib.stride_tricks.as_strided(np.frombuffer(B, np.uint8, (n - 1) * stride + c, at), (n, c), (stride, 1)); return ['b', at, n, c, stride], np.diff(x, axis=0, prepend=np.zeros((1, c), np.uint8)).T.tobytes()
def box(B, parts):  # everything that no part covers is stored as it is
    used = np.zeros(len(B), np.uint8)
    for h, _ in parts:
        k, at, n = h[:3]
        if k == 'i': used[at:at + n * h[3]] += 1
        else:
            w = h[3] * (4 if k == 'f' else 1); sd = h[4]
            if sd == w: used[at:at + n * w] += 1
            else: v = np.lib.stride_tricks.as_strided(used[at:], (n, w), (sd, 1)); v += 1
    assert used.max(initial=0) <= 1, 'parts overlap'; e = np.flatnonzero(np.diff(used, prepend=1, append=1)); e = e.tolist(); raw = [(a, b) for a, b in zip(e[::2], e[1::2])] if len(B) else []
    raw = [(['r', a, b - a], B[a:b]) for a, b in raw]; H = json.dumps([len(B), [h for h, _ in raw + parts]], separators=(',', ':')).encode(); H += b' ' * (-len(H) % 4); return struct.pack('<I', len(H)) + H + b''.join(d for _, d in raw + parts)
def shapes(B, j, base):  # a model: every accessor of a mesh
    use = {}; [use.setdefault(i, k) for m in j['meshes'] for p in m['primitives'] for k, i in list(p['attributes'].items()) + [('INDEX', p.get('indices'))] + [x for t in p.get('targets', []) for x in t.items()] if i is not None]; parts = []
    for i, k in use.items():
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; at = base + v.get('byteOffset', 0) + a.get('byteOffset', 0); n = a['count']; t = a['componentType']
        if k == 'INDEX' and t in (5123, 5125): parts.append(index(B, at, n, 2 if t == 5123 else 4))
        elif t == 5126: parts.append(floats(B, at, n, c, v.get('byteStride') or c * 4, BITS.get(k, 16)))
        elif t == 5121: parts.append(small(B, at, n, c, v.get('byteStride') or c))
    return box(B, parts)
def plants(B, j, stride):
    parts = {}
    for d in j.values():
        for v in d['v']:
            for p in v['parts']:
                for l in p['lods']:
                    if l['v'] in parts: continue
                    a, n = l['v'], l['nv']; parts[a] = [floats(B, a, n, 3, stride, 16), floats(B, a + 12, n, 3, stride, 11), floats(B, a + 24, n, 2, stride, 15), index(B, l['i'], l['ni'], 4)] + ([small(B, a + 32, n, 4, stride)] if stride == 36 else [])
    return box(B, [x for l in parts.values() for x in l])
def heights(B):  # every height as the difference to what its three neighbours suggest
    w = json.load(open(os.path.join(SRC, 'world/world.json')))['w']; g = np.pad(np.frombuffer(B, np.uint16).astype(np.int64).reshape(-1, w), ((1, 0), (1, 0))); z = zig(g[1:, 1:] - g[:-1, 1:] - g[1:, :-1] + g[:-1, :-1], 2); return struct.pack('<I', 40) + json.dumps([len(B), [['h', 0, len(B) // 2, w]]], separators=(',', ':')).encode().ljust(40) + split(z.ravel(), 2)
def third(B): return struct.pack('<I', 40) + json.dumps([len(B), [['b', 2, len(B) // 4, 1, 4]]], separators=(',', ':')).encode().ljust(40) + small(B, 2, len(B) // 4, 1, 4)[1]  # the first two are worked out from the heights in terrain.js, the last is always 255
# A computer with little memory leaves the largest level of the animals and the rifle out, see pictures.js. It gets files without that level: half the download, and no 64 MB for one opened picture.
# Colours are averaged as light, the way the graphics card makes its smaller levels
def halve(data, colour):
    im = Image.open(io.BytesIO(data)); im = im.convert('RGBA' if 'A' in im.mode or im.mode == 'P' else 'RGB')
    if max(im.size) <= 2048: return data, 0
    a = np.asarray(im).astype(np.float32) / 255; c = a[..., :3]; a = np.dstack([np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) if colour else c, a[..., 3:]]); a = (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4; c = a[..., :3]
    a = np.dstack([np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) if colour else c, a[..., 3:]]); b = io.BytesIO(); Image.fromarray(np.round(a * 255).clip(0, 255).astype(np.uint8)).save(b, 'PNG', compress_level=1); return b.getvalue(), 1
def half(data, q, colour): d, cut = halve(data, colour); return avif(d, q + 6 * cut)
def quality(name): return 82 if any(k in name for k in ('_b.', 'normal', 'nrm', 'orm', 'ocean', 'waves')) else 78
def put(data, ext, tag):
    n = hashlib.sha256(data).hexdigest()[:12] + ext; p = os.path.join(out, n)
    if not os.path.exists(p): open(p + '.part', 'wb').write(data); os.replace(p + '.part', p)
    return n, len(data)
cache_dir = out + '.cache'; os.makedirs(cache_dir, exist_ok=True)
def cached(data, tag, make):
    p = os.path.join(cache_dir, hashlib.sha256(V.encode() + tag.encode() + data).hexdigest()[:24])
    if os.path.exists(p): return open(p, 'rb').read()
    r = make(); open(p + '.part', 'wb').write(r); os.replace(p + '.part', p); return r
def glb(data, pool, small=False):
    L = struct.unpack('<I', data[12:16])[0]; j = json.loads(data[20:20 + L]); at = 20 + L; B = data[at + 8:at + 8 + struct.unpack('<I', data[at:at + 4])[0]]
    views = [B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in j['bufferViews']]; jobs = {}
    light = {j['textures'][t['index']].get('source', j['textures'][t['index']].get('extensions', {}).get('EXT_texture_webp', {}).get('source')) for m in j.get('materials', []) for t in (m.get('pbrMetallicRoughness', {}).get('baseColorTexture'), m.get('emissiveTexture')) if t}
    for n, im in enumerate(j.get('images', [])): i = im['bufferView']; q = 74; d = views[i]; c = n in light; jobs[i] = pool.submit(cached, d, f'half{q}{c}', lambda d=d, q=q, c=c: half(d, q, c)) if small else pool.submit(cached, d, f'avif{q}', lambda d=d, q=q: avif(d, q)); im['mimeType'] = 'image/avif'
    for i, f in jobs.items(): views[i] = f.result()
    o = bytearray()
    for v, d in zip(j['bufferViews'], views): o += b'\0' * (-len(o) % 4); v['byteOffset'] = len(o); v['byteLength'] = len(d); v['buffer'] = 0; o += d
    o += b'\0' * (-len(o) % 4); j['buffers'] = [{'byteLength': len(o)}]; J = json.dumps(j, separators=(',', ':')).encode(); J += b' ' * (-len(J) % 4)
    B = b'glTF' + struct.pack('<II', 2, 28 + len(J) + len(o)) + struct.pack('<I', len(J)) + b'JSON' + J + struct.pack('<I', len(o)) + b'BIN\0' + bytes(o); return shapes(B, j, 28 + len(J))
files = sorted(os.path.relpath(os.path.join(d, f), SRC).replace('\\', '/') for d, _, fs in os.walk(SRC) for f in fs if not d.endswith('ui')); files += ['half/' + f for f in files if f.endswith('.glb')]; res = {}
with ThreadPoolExecutor(4) as pics, ThreadPoolExecutor(3) as run:
    def one(f):
        data = open(os.path.join(SRC, f.removeprefix('half/')), 'rb').read()
        if f.endswith('.png'): q = quality(f); r = pics.submit(cached, data, f'avif{q}', lambda: avif(data, q)).result(); n, s = put(r, '.avif', f); return f, [n, s, 0], len(data)
        packed = 1
        if f.endswith('.glb'): data2 = glb(data, pics, f.startswith('half/')); packed = 2
        elif f in ('flora/plants.bin', 'flora/reef.bin'): data2 = plants(data, json.load(open(os.path.join(SRC, f[:-3] + 'json'))), 36 if 'reef' in f else 32); packed = 2
        elif f == 'world/ground.bin': data2 = heights(data); packed = 2
        elif f == 'world/norm.bin': data2 = third(data); packed = 2
        else: s, dl = PLANES.get(f, (0, 0)); data2 = planes(data, s, dl) if s else data
        z = cached(data2, 'gz', lambda: gzip.compress(data2, 9, mtime=0)); n, s = put(z, '.z', f); return f, [n, s, packed, *PLANES.get(f, ())], len(data)
    for f, e, was in run.map(one, files): res[f] = e; print(f'{was / 1e6:7.2f} > {e[1] / 1e6:6.2f} MB  {f}', flush=True)
json.dump(res, open(listing, 'w')); keep = {e[0] for e in res.values()}
for f in os.listdir(out):
    if f not in keep: os.remove(os.path.join(out, f))
print('files', len(res), 'MB', round(sum(e[1] for e in res.values()) / 1e6, 1), 'largest', round(max(e[1] for e in res.values()) / 1e6, 1))
