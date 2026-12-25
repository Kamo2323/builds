"""How much do neighbouring frames shimmer? python tools/flicker.py new_dir old_dir 150-154,215-219
Every frame is moved onto the next one with optical flow. What still differs is shimmer, noise or something that really changed (water, traffic). Both films are measured at the same size."""
import sys, cv2, numpy as np; from pathlib import Path; sys.path.insert(0, 'src'); import post
new, old, spec = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]; W = 1280; cv2.setNumThreads(4)
def get(d, f):
    p = d / f'f{f:04d}.exr'
    if not p.exists(): return None
    x = post.load(p); x = cv2.resize(x, (W, W * 9 // 16), interpolation=cv2.INTER_AREA) if x.shape[1] != W else x; return post.grade(x, f, post.EV)
def res(a, b):
    ga, gb = (cv2.cvtColor(q, cv2.COLOR_RGB2GRAY) for q in (a, b)); fl = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(gb, ga, None); h, w = ga.shape; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); m = cv2.remap(a, X + fl[..., 0], Y + fl[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    d = np.abs(cv2.GaussianBlur(m, (0, 0), .8).astype(np.float32) - cv2.GaussianBlur(b, (0, 0), .8)).mean(2); return d
for r in spec.split(','):
    a, b = map(int, r.split('-')); out = []
    for n, d in (('new', new), ('old', old)):
        F = [get(d, f) for f in range(a, b + 1)]
        if any(x is None for x in F): out.append(f'{n} missing'); continue
        D = np.mean([res(x, y) for x, y in zip(F, F[1:])], 0)[20:-20, 20:-20]; out.append(f'{n} mean {D.mean():.2f} p95 {np.percentile(D, 95):.1f} p99 {np.percentile(D, 99):.1f}'); cv2.imwrite(f'work/up/fl_{a}_{n}.jpg', np.clip(D * 8, 0, 255).astype(np.uint8))
        if n == 'new': cv2.imwrite(f'work/up/fl_{a}_pic.jpg', F[2][20:-20, 20:-20, ::-1])
    print(r, ' | '.join(out), flush=True)
