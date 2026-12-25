"""Put partly rendered frames into finished raw frames: python tools/patch.py PART_DIR BASE_DIR OUT_DIR   The edge of the part fades over 40 pixels. BASE_DIR is not changed."""
import sys, json, numpy as np, OpenEXR, cv2; from pathlib import Path
a, b, o = map(Path, sys.argv[1:4]); J = json.loads((a / 'boat.json').read_text()) if (a / 'boat.json').exists() else {}; o.mkdir(parents=True, exist_ok=True)
for p in sorted(a.glob('f*.exr')):
    P, B = OpenEXR.File(str(p)), OpenEXR.File(str(b / p.name)); n = [k for k in B.channels() if 'RGB' in k][0]; x, y = P.channels()[n].pixels, B.channels()[n].pixels; m = (np.abs(x[..., :3]).sum(2) > 0); r, c = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0)); r0, r1, c0, c1 = r[0], r[-1] + 1, c[0], c[-1] + 1
    H, W = m.shape; yy, xx = np.mgrid[:H, :W]; e = np.minimum.reduce([(yy - r0) if r0 else yy + 999, (r1 - 1 - yy) if r1 < H else yy * 0 + 999, (xx - c0) if c0 else xx + 999, (c1 - 1 - xx) if c1 < W else xx * 0 + 999]).astype(np.float32); w = np.clip((e - 3) / 40, 0, 1); w = w * w * (3 - 2 * w)
    if J.get(str(int(p.stem[1:]))): h = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(h, cv2.convexHull(np.clip(np.array(J[str(int(p.stem[1:]))], np.float32), -9999, 9999)).astype(np.int32), 255); w = w * (1 - cv2.GaussianBlur(cv2.dilate(h, np.ones((9, 9), np.uint8)), (0, 0), 2.5).astype(np.float32) / 255)      # the boat stays as it was
    w = w[..., None]
    z = (y * (1 - w) + x * w).astype(y.dtype); d = np.abs(np.clip(x[r0:r1, c0:c1, :3], 0, 1)**.45 - np.clip(y[r0:r1, c0:c1, :3], 0, 1)**.45).max(2); edge = (w[r0:r1, c0:c1, 0] < .99) & (w[r0:r1, c0:c1, 0] > .01)
    OpenEXR.File(B.header(), {n: OpenEXR.Channel(z)} if len(B.channels()) == 1 else {k: (OpenEXR.Channel(z) if k == n else v) for k, v in B.channels().items()}).write(str(o / p.name)); print(p.name, 'part', (int(c0), int(r0), int(c1), int(r1)), 'difference at the fading edge %.2f of 255, inside %.2f' % (d[edge].mean() * 255 if edge.any() else 0, d.mean() * 255))
