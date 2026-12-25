"""Offline renderer. Fixed timestep: frame i is time i/60, independent of wall clock.

  python src/render.py --stills 2,6,11,16,19 --ss 1 --spp 16 --dir out/preview
  python src/render.py --frames 0:1200 --ss 2 --spp 32 --dir out/frames
"""
import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import slangpy as spy
from PIL import Image

from gpu import GPU, f3
from world import World
from plane import PaperPlane
from particles import Particles
import anim

OUT_W, OUT_H, FPS = 960, 1080, 60
SKY_W, SKY_H = 2048, 1024


class Renderer:
    def __init__(self, ss, spp, batch=4):
        self.gpu = g = GPU()
        t0 = time.time()
        self.world = World(g)
        print(f"world: {self.world.tri_total / 1e6:.1f}M triangles, {len(self.world.instances)} instances, {time.time() - t0:.1f}s", flush=True)
        self.plane = PaperPlane()
        self.particles = Particles(self.world)
        self.W, self.H = int(round(OUT_W * ss)), int(round(OUT_H * ss))
        self.spp, self.batch = spp, batch
        n = self.W * self.H
        mk = lambda count, stride: g.buffer(size=count * stride, stride=stride)
        self.acc_direct = mk(n, 16)
        self.acc_indirect = mk(n, 16)
        self.acc_nd = mk(n, 16)
        self.acc_albedo = mk(n, 16)
        self.work_a = mk(n, 16)
        self.work_b = mk(n, 16)
        self.hdr = mk(n, 16)
        self.splat = mk(n * 3, 4)
        self.out = mk(OUT_W * OUT_H, 4)
        self.levels = []
        w, h, off = (self.W + 1) // 2, (self.H + 1) // 2, 0
        for _ in range(7):
            self.levels.append((off, w, h))
            off += w * h
            w, h = max((w + 1) // 2, 1), max((h + 1) // 2, 1)
        self.pyramid = mk(off, 16)
        self.sky = mk(SKY_W * SKY_H, 16)
        self.sky_key = None
        self.plane_idx = g.buffer(self.plane.indices)
        self.plane_rest = g.buffer(self.plane.attr.reshape(-1))

    # ------------------------------------------------------------------
    def update_sky(self, s):
        key = tuple(np.round(s["sun"], 5)) + (round(float(s["clouds"]), 3), round(float(s["turbidity"]), 3))
        if key == self.sky_key:
            return
        self.sky_key = key
        params = {"sunDir": f3(s["sun"]), "intensity": 22.0, "cloudAmount": float(s["clouds"]),
                  "cloudTime": 0.0, "turbidity": float(s["turbidity"]), "pad": 0.0}
        self.gpu.run("sky.slang", "buildSky", [SKY_W, SKY_H, 1], {"sp": params, "skyOut": self.sky})
        self.gpu.dev.wait()

    def update_plane(self, s):
        g = self.gpu
        v = self.plane.deform(s["t"], s["flutter"])
        n = self.plane.normals(v)
        self.plane_pos = g.buffer(v.astype(np.float32).reshape(-1))
        self.plane_nrm = g.buffer(n.astype(np.float32).reshape(-1))
        blas = g.blas(self.plane_pos, len(v), self.plane_idx, len(self.plane.indices))
        self.plane_blas = blas
        self.plane_tlas = g.tlas([(blas, np.eye(3, 4))])

    def render(self, t, frame):
        g = self.gpu
        s = anim.state(t)
        self.update_sky(s)
        self.update_plane(s)
        if t < 3.8:
            self.world.animate_grass(t)
        W, H, spp = self.W, self.H, self.spp
        tan_half = float(np.tan(np.radians(s["fov"]) / 2))
        aspect = OUT_W / OUT_H
        R0, R1 = s["plane_R0"], s["plane_R1"]
        base = {
            "camPos0": f3(s["cam_p0"]), "tanHalf": tan_half, "camPos1": f3(s["cam_p1"]), "aspect": aspect,
            "camR0": f3(s["cam_r0"]), "focus0": float(s["focus0"]), "camU0": f3(s["cam_u0"]), "focus1": float(s["focus1"]),
            "camF0": f3(s["cam_f0"]), "aperture": float(s["aperture"]), "camR1": f3(s["cam_r1"]), "time": float(t),
            "camU1": f3(s["cam_u1"]), "frame": int(frame), "camF1": f3(s["cam_f1"]), "spp": spp,
            "planeP0": f3(s["plane_p0"]), "width": W, "planeP1": f3(s["plane_p1"]), "height": H,
            "planeX0": f3(R0[:, 0]), "planeY0": f3(R0[:, 1]), "planeZ0": f3(R0[:, 2]),
            "planeX1": f3(R1[:, 0]), "planeY1": f3(R1[:, 1]), "planeZ1": f3(R1[:, 2]),
            "fogDensity": float(s["fog"]), "fogHeight": 30.0, "slotDust": float(s["dust"]),
            "numFoamRocks": self.world.foam_count, "sunDir": f3(s["sun"]), "shutter": s["shutter"],
            "sunColor": f3(s["sun_color"]), "skyBoost": float(s["sky"]),
            "hazeTint": f3((1.04, 0.95, 0.90)), "fillLight": float(s["fill"]),
            "paperFill": float(s["paper_fill"]), "shaftBoost": float(s["shaft_boost"]), "pad": spy.float2(0.0, 0.0),
        }
        w = self.world
        scene = {
            "sceneAS": w.tlas, "planeAS": self.plane_tlas, "positions": w.positions, "normals": w.normals,
            "indices": w.indices, "instanceData": w.instance_data, "planePos": self.plane_pos,
            "planeNrm": self.plane_nrm, "planeRest": self.plane_rest, "planeIdx": self.plane_idx,
            "foamRocks": w.foam_buf, "sky": self.sky, "accDirect": self.acc_direct,
            "accIndirect": self.acc_indirect, "accNormalDepth": self.acc_nd, "accAlbedo": self.acc_albedo,
        }
        done = 0
        while done < spp:
            count = min(self.batch, spp - done)
            params = dict(base, sampleStart=done, sampleCount=count)
            g.run("pathtrace.slang", "main", [W, H, 1], dict(scene, f=params))
            g.dev.wait()
            done += count

        # particles
        parts = self.particles.frame(s)
        enc = g.dev.create_command_encoder()
        enc.clear_buffer(self.splat)
        g.dev.submit_command_buffer(enc.finish())
        pbuf = g.buffer(parts.reshape(-1, 4), stride=16)
        mid = lambda k: 0.5 * (s[k + "0"] + s[k + "1"])
        pf = {"camPos": f3(mid("cam_p")), "tanHalf": tan_half, "camR": f3(mid("cam_r")), "aspect": aspect,
              "camU": f3(mid("cam_u")), "focus": float(mid("focus")), "camF": f3(mid("cam_f")),
              "aperture": float(s["aperture"]), "sunDir": f3(s["sun"]), "count": len(parts),
              "sunColor": f3(s["sun_color"]), "width": W, "ambient": f3(np.array([0.10, 0.09, 0.09]) * s["sky"]),
              "height": H, "spp": float(spp), "pad": f3((0, 0, 0))}
        g.run("particles.slang", "main", [len(parts), 1, 1],
              {"f": pf, "sceneAS": w.tlas, "parts": pbuf, "accNormalDepth": self.acc_nd, "splat": self.splat})

        # post
        rel = s["sun"]
        cam_f, cam_r, cam_u = mid("cam_f"), mid("cam_r"), mid("cam_u")
        depth = float(np.dot(rel, cam_f))
        sx = sy = -10.0
        if depth > 0.2:
            sx = 0.5 + 0.5 * np.dot(rel, cam_r) / (depth * tan_half * aspect)
            sy = 0.5 - 0.5 * np.dot(rel, cam_u) / (depth * tan_half)
        on = 1.0 if (-0.15 < sx < 1.15 and -0.15 < sy < 1.15) else 0.0
        post = dict(width=W, height=H, outWidth=OUT_W, outHeight=OUT_H, spp=float(spp), step=1,
                    exposure=float(s["exposure"]), bloom=float(s["bloom"]), sunPx=spy.float2(float(sx), float(sy)),
                    sunOnScreen=on, flare=float(s["flare"]), frame=int(frame), saturation=1.20, contrast=1.24,
                    warmth=0.72, srcOffset=0, srcW=1, srcH=1, dstOffset=0, dstW=1, dstH=1, fade=1.0, vignette=0.30)
        acc = {"accDirect": self.acc_direct, "accIndirect": self.acc_indirect,
               "accNormalDepth": self.acc_nd, "accAlbedo": self.acc_albedo}

        def run(entry, threads, extra, **over):
            g.run("post.slang", entry, threads, dict(extra, p=dict(post, **over)))

        run("prepare", [W, H, 1], {"accIndirect": self.acc_indirect, "dst": self.work_a})
        src, dst = self.work_a, self.work_b
        for step in (1, 2, 4, 8):
            run("atrous", [W, H, 1], {"accNormalDepth": self.acc_nd, "src": src, "dst": dst}, step=step)
            src, dst = dst, src
        run("composite", [W, H, 1], {"accDirect": self.acc_direct, "accAlbedo": self.acc_albedo,
                                     "src": src, "splat": self.splat, "hdr": self.hdr})
        off, lw, lh = self.levels[0]
        run("bloomFirst", [lw, lh, 1], {"hdr": self.hdr, "pyramid": self.pyramid}, dstOffset=off, dstW=lw, dstH=lh)
        for i in range(1, len(self.levels)):
            so, sw, sh = self.levels[i - 1]
            do, dw, dh = self.levels[i]
            run("bloomDown", [dw, dh, 1], {"pyramid": self.pyramid}, srcOffset=so, srcW=sw, srcH=sh, dstOffset=do, dstW=dw, dstH=dh)
        for i in range(len(self.levels) - 2, -1, -1):
            so, sw, sh = self.levels[i + 1]
            do, dw, dh = self.levels[i]
            run("bloomUp", [dw, dh, 1], {"pyramid": self.pyramid}, srcOffset=so, srcW=sw, srcH=sh, dstOffset=do, dstW=dw, dstH=dh)
        run("finish", [OUT_W, OUT_H, 1], {"hdr": self.hdr, "pyramid": self.pyramid,
                                          "accNormalDepth": self.acc_nd, "outImage": self.out})
        g.dev.wait()
        img = self.out.to_numpy().view(np.uint8).reshape(OUT_H, OUT_W, 4)[:, :, :3].copy()
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", help="comma separated times in seconds")
    ap.add_argument("--frames", help="start:end[:step] frame numbers")
    ap.add_argument("--ss", type=float, default=2.0, help="supersampling factor per axis")
    ap.add_argument("--spp", type=int, default=32)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--dir", default="out/frames")
    ap.add_argument("--skip-existing", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.dir, exist_ok=True)
    r = Renderer(a.ss, a.spp, a.batch)
    if a.stills:
        jobs = [(float(x), int(round(float(x) * FPS)), f"t{float(x):05.2f}.png") for x in a.stills.split(",")]
    else:
        parts = [int(x) for x in (a.frames or "0:1200").split(":")]
        jobs = [(i / FPS, i, f"f{i:04d}.png") for i in range(*parts)]
    pool = ThreadPoolExecutor(3)
    pending = []
    start = time.time()
    done = 0
    for t, frame, name in jobs:
        path = os.path.join(a.dir, name)
        if a.skip_existing and os.path.exists(path):
            continue
        t0 = time.time()
        img = r.render(t, frame)

        def save(im=img, p=path):
            Image.fromarray(im).save(p + ".tmp", format="PNG", compress_level=2)
            os.replace(p + ".tmp", p)

        pending.append(pool.submit(save))
        while len(pending) > 4:
            pending.pop(0).result()
        done += 1
        if a.stills or done % 20 == 0 or done <= 3:
            avg = (time.time() - start) / done
            print(f"{name}  {time.time() - t0:.2f}s  avg {avg:.2f}s  left {(len(jobs) - done) * avg / 60:.1f} min", flush=True)
    for p in pending:
        p.result()
    print(f"rendered {done} frames in {(time.time() - start) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    if os.name == "nt":
        # keep the machine awake while this process runs (released when it exits)
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    main()
