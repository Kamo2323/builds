"""Turns the downloaded CC0 files into the small set the film loads. python prep/small/prep.py"""
import json, os, shutil
import numpy as np, cv2
cv2.setNumThreads(1)
OUT = 'assets_small/'
CT = {5123: np.uint16, 5125: np.uint32, 5126: np.float32}
N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def load(name):
    b = f'downloads/small/{name}/'
    g = json.load(open(b+name+'.gltf'))
    buf = open(b+g['buffers'][0]['uri'], 'rb').read()
    def acc(i):
        c = g['accessors'][i]
        v = g['bufferViews'][c['bufferView']]
        n = N[c['type']]
        return np.frombuffer(buf, CT[c['componentType']], c['count']*n, v.get('byteOffset', 0)+c.get('byteOffset', 0)).reshape(-1, n)
    out = {}
    for m in g['meshes']:
        for p in m['primitives']:
            a = p['attributes']
            uv = acc(a['TEXCOORD_0']).copy()
            uv[:, 1] = 1-uv[:, 1]
            out[g['materials'][p['material']]['name']] = (acc(a['POSITION']), uv, acc(p['indices']).reshape(-1, 3).astype(np.int32))
    return out


# Frames: x to the right, y up, z out of the wall, lying in the plane z = 0. Inner opening in metres goes along.
f = load('fancy_picture_frame_01')['fancy_picture_frame_01']
P = np.stack((-f[0][:, 1], f[0][:, 0], f[0][:, 2]), 1)      # turned upright
np.savez_compressed(OUT+'frame1.npz', v=P.astype(np.float32), uv=f[1], f=f[2], half=np.float32((.200, .2697)))
f = load('fancy_picture_frame_02')['fancy_picture_frame_02']
P = f[0]-np.float32((0, -.0042, 0))
np.savez_compressed(OUT+'frame2.npz', v=P, uv=f[1], f=f[2], half=np.float32((.196, .2497)))
s = load('round_spectacles')
for k, v in s.items():
    # Lying on a table: z up. The arms point along +y.
    p = np.stack((v[0][:, 0], -v[0][:, 2], v[0][:, 1]), 1)
    np.savez_compressed(OUT+('glasses_lens.npz' if 'glass' in k[6:] and k.endswith('glass') else 'glasses.npz'), v=p, uv=v[1], f=v[2])
    print(k, p.min(0), p.max(0))
for src, dst, size in (('wicker_basket_01/textures/wicker_basket_01_diff_2k.jpg', 'wicker.jpg', 1024), ('wicker_basket_01/textures/wicker_basket_01_arm_2k.jpg', 'wicker_arm.jpg', 1024),
                       ('fancy_picture_frame_01/textures/fancy_picture_frame_01_diff_2k.jpg', 'frame1.jpg', 2048), ('fancy_picture_frame_01/textures/fancy_picture_frame_01_nor_gl_2k.jpg', 'frame1_n.jpg', 2048),
                       ('fancy_picture_frame_01/textures/fancy_picture_frame_01_rough_2k.jpg', 'frame1_r.jpg', 1024),
                       ('fancy_picture_frame_02/textures/fancy_picture_frame_02_diff_2k.jpg', 'frame2.jpg', 2048), ('fancy_picture_frame_02/textures/fancy_picture_frame_02_nor_gl_2k.jpg', 'frame2_n.jpg', 2048),
                       ('fancy_picture_frame_02/textures/fancy_picture_frame_02_rough_2k.jpg', 'frame2_r.jpg', 1024)):
    x = cv2.imread('downloads/small/'+src)
    if x.shape[0] != size:
        x = cv2.resize(x, (size, size), interpolation=cv2.INTER_AREA)
    cv2.imwrite(OUT+dst, x, [1, 93])
# The pictures. Museum photos show the edge of the canvas, so a little is cut off all round.
CUT = {145999: (.02, .02), 142311: (.02, .02)}
sizes = {}
for i in (121946, 99429, 137195, 136680, 145450, 307326, 143206, 99443, 152263, 302209, 160885, 136509, 142311, 124092, 145999, 127573):
    x = cv2.imread(f'downloads/small/paintings/{i}.jpg')
    h, w = x.shape[:2]
    cx, cy = CUT.get(i, (.018, .018))
    x = x[int(h*cy):int(h*(1-cy)), int(w*cx):int(w*(1-cx))]
    k = min(1., 960/x.shape[0])
    x = cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    cv2.imwrite(OUT+f'art_{i}.jpg', x, [1, 92])
    sizes[i] = round(x.shape[1]/x.shape[0], 4)
print(sizes)
shutil.rmtree(OUT+'src', ignore_errors=True)
print(sum(os.path.getsize(OUT+f) for f in os.listdir(OUT))/1e6, 'MB')
# Two facing pages of Curtis's Botanical Magazine, volume 24, and a blank back for the page under the standing leaf.
for src, dst in (('n103', 'leaf_left'), ('n104', 'leaf_right'), ('n102', 'leaf_next')):
    x = cv2.imread(f'downloads/small/curtis/{src}.jpg')[16:-16, 16:-16].astype(np.float32)/255
    # Seen from two metres thin print disappears. Ink gets a little broader and blacker, the paper less yellow. Stains stay.
    base = cv2.GaussianBlur(cv2.dilate(x, np.ones((9, 9))), (0, 0), 9)
    ink = np.clip(cv2.erode(x, np.ones((2, 2)))/np.maximum(base, .05), 0, 1)**1.7
    grey = base.mean(2, keepdims=True)
    x = (grey+(base-grey)*.62)*ink
    cv2.imwrite(OUT+dst+'.jpg', (x*255).clip(0, 255).astype(np.uint8), [1, 92])
