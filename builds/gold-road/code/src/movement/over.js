// Over walls: no recording fits every height, so she is posed here. Hands on the real edge, boots against the wall and then on top, the body between them. The core leads her place (src/core/climb.js), this only shapes her around it.
//   climb, mantle: jumps to the edge, pulls, presses up, one boot on top, stands.   vault: one hand on the wall, both legs past her other side.
// Everything is seen from her root (x her left, y up, z ahead).
import { B, PARENT, Pose } from './library.js'; import { clamp, axis, frame, mix, mul, rel, rot, smooth } from './math.js';
const V = new Float64Array(48), Q = new Float64Array(16), bump = (x, a, b, c, d) => smooth((x - a) / (b - a)) * (1 - smooth((x - c) / (d - c)));
export class Over {
  constructor(lib, stand) { this.lib = lib; this.wp = new Float64Array(75); this.wq = new Float64Array(100); this.base = new Pose(); lib.sample(stand, this.base); lib.fk(this.base, this.wp, this.wq); this.sole = [0, 1].map(s => this.wq.slice((B.leg[s] + 2) * 4, (B.leg[s] + 2) * 4 + 4)); this.ankle = this.wp[(B.leg[0] + 2) * 3 + 1]; this.hips = this.base.p[1]; this.T = new Float64Array(3); this.arms = [0, 1].map(s => { const a = B.arm[s]; return [this.#far(a + 1, a + 2), this.#far(a + 2, a + 3)]; }); this.legs = [0, 1].map(s => { const a = B.leg[s]; return [this.#far(a, a + 1), this.#far(a + 1, a + 2)]; }); }
  #far(a, b) { const p = this.wp; return Math.hypot(p[a * 3] - p[b * 3], p[a * 3 + 1] - p[b * 3 + 1], p[a * 3 + 2] - p[b * 3 + 2]); }
  // two bones from joint a to a place, the middle joint towards the pole. knee: bends the other way than an elbow
  #limb(a, [l1, l2], x, y, z, px, py, pz, knee) {
    const { wp, wq } = this, h = a * 3; let dx = x - wp[h], dy = y - wp[h + 1], dz = z - wp[h + 2]; const d = Math.hypot(dx, dy, dz) || 1e-6, D = clamp(d, Math.abs(l1 - l2) + .05, (l1 + l2) * .995); dx /= d; dy /= d; dz /= d; const q = px * dx + py * dy + pz * dz; px -= dx * q; py -= dy * q; pz -= dz * q; const n = 1 / (Math.hypot(px, py, pz) || 1); px *= n; py *= n; pz *= n;
    const c = clamp((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), -1, 1), s = Math.sqrt(1 - c * c), ux = dx * c + px * s, uy = dy * c + py * s, uz = dz * c + pz * s, kx = wp[h] + ux * l1, ky = wp[h + 1] + uy * l1, kz = wp[h + 2] + uz * l1, ex = wp[h] + dx * D, ey = wp[h + 1] + dy * D, ez = wp[h + 2] + dz * D, vx = (ex - kx) / l2, vy = (ey - ky) / l2, vz = (ez - kz) / l2;
    // the hinge: at right angles to both bones. z of a bone = hinge x bone
    let hx = uy * vz - uz * vy, hy = uz * vx - ux * vz, hz = ux * vy - uy * vx; if (knee) { hx = -hx; hy = -hy; hz = -hz; } const m = 1 / (Math.hypot(hx, hy, hz) || 1); hx *= m; hy *= m; hz *= m;
    frame(wq, a * 4, ux, uy, uz, hy * uz - hz * uy, hz * ux - hx * uz, hx * uy - hy * ux); frame(wq, a * 4 + 4, vx, vy, vz, hy * vz - hz * vy, hz * vx - hx * vz, hx * vy - hy * vx); wp[h + 3] = kx; wp[h + 4] = ky; wp[h + 5] = kz; wp[h + 6] = ex; wp[h + 7] = ey; wp[h + 8] = ez;
  }
  // hips at x, y, z, turned by pitch (ahead), roll (to her left) and yaw; the back carries `bend` more, the head looks up again
  #trunk(o, x, y, z, pitch, roll, yaw, bend, look) {
    const { wp, wq, base, lib } = this; o.copy(base); o.p[0] = x; o.p[1] = y; o.p[2] = z; const turn = (b, p, r, w) => { axis(Q, 0, 0, 1, 0, w); axis(Q, 4, 1, 0, 0, p); mul(Q, 8, Q, 0, Q, 4); axis(Q, 0, 0, 0, 1, -r); mul(Q, 4, Q, 8, Q, 0); mul(o.q, b * 4, Q, 4, o.q, b * 4); };
    turn(1, pitch, roll, yaw); for (const b of B.spine) turn(b, bend / 4, roll * .10, -yaw * .12); for (const b of [...B.neck, B.head]) turn(b, look / 3, -roll * .28, -yaw * .15); lib.fk(o, wp, wq);
  }
  #put(o, a, b) { const { wq } = this; for (let i = a; i < b; i++) rel(o.q, i * 4, wq, PARENT[i] * 4, wq, i * 4); }
  #foot(o, s, x, y, z, pitch, out, px, py, pz) { const { wq } = this, a = B.leg[s], q = (a + 2) * 4, k = s ? -1 : 1; this.#limb(a, this.legs[s], x, y, z, px, py, pz, true); axis(Q, 0, 0, 1, 0, out * k); axis(Q, 4, 1, 0, 0, pitch); mul(Q, 8, Q, 0, Q, 4); mul(wq, q, Q, 8, this.sole[s], 0); this.#put(o, a, a + 3); }
  // free: 1 = the hand hangs free (it goes on from the forearm)
  #hand(o, s, x, y, z, px, py, pz, fx, fy, fz, nx, ny, nz, free) { const { wq } = this, a = B.arm[s] + 1; this.#limb(a, this.arms[s], x, y, z, px, py, pz, false); if (free < 1) { const q = (a + 2) * 4; mul(Q, 0, wq, (a + 1) * 4, this.base.q, q); const l = 1 / Math.hypot(fx, fy, fz); frame(Q, 4, fx * l, fy * l, fz * l, nx, ny, nz); let d = 0; for (let i = 0; i < 4; i++) d += Q[i] * Q[4 + i]; for (let i = 0; i < 4; i++) wq[q + i] = Q[4 + i] * (1 - free) * (d < 0 ? -1 : 1) + Q[i] * free; const n = 1 / Math.hypot(wq[q], wq[q + 1], wq[q + 2], wq[q + 3]); for (let i = 0; i < 4; i++) wq[q + i] *= n; } else mul(wq, (a + 2) * 4, wq, (a + 1) * 4, this.base.q, (a + 2) * 4); this.#put(o, a, a + 3); }
  // c: the core's climb, P her place, yaw her root's turn. Fills o. side: the hand that plants (0 left, 1 right)
  pose(c, P, yaw, o) {
    const u = clamp(c.t / c.time, 0, 1), S = Math.sin(yaw), C = Math.cos(yaw), X = c.x - P.x, Z = c.z - P.z, ez = X * S + Z * C, h = c.y - P.y, H = this.hips, A = this.ankle; return c.kind === 'vault' || c.kind === 'hurdle' ? this.#vault(c, u, ez, h, H, A, o) : this.#climb(c, u, ez, h, H, A, P, o);
  }
  #climb(c, u, ez, h, H, A, P, o) {
    const go = smooth(u / .16), end = smooth((u - .80) / .20), over = smooth((.62 - h) / .5), press = bump(h, -.06, .22, .55, 1.05) * (1 - end), up = Math.max(0, c.rise - h); let y = Math.min(H, mix(H, h + .20 + .10 * over, smooth((1.0 - h) / .55))); y = mix(y, H, end); y -= .10 * bump(u, .0, .08, .10, .2);
    const crouch = (H - y) / H, pitch = .10 * go + .62 * smooth((.75 - h) / .5) * (1 - end), z = mix(0, -.05, go) + .04 * press - .16 * crouch * (1 - over); this.#trunk(o, .015 * Math.sin(u * 17), y, z, pitch, .07 * Math.sin(u * 13) * go * (1 - end), .06 * Math.sin(u * 11) * go * (1 - end), .25 * go * (1 - end) + .25 * press, -.55 * go * (1 - over) - .5 * press);
    // boots: up the wall in short steps, then the right one onto the edge, then the left one past it
    const step = .46, wall = ez - .085, F = s => { const f = up / step + (s ? .5 : 0), i = Math.floor(f); return (i + smooth((f - i - .45) / .5) - (s ? .5 : 0)) * step - up; };
    for (let s = 0; s < 2; s++) {
      const k = s ? -1 : 1, hang = go * (1 - smooth((.5 - h) / .4) * (s ? 1 : 0)); let fy = mix(A, clamp(F(s) + .30, y - .74, y - .36), go), fz = mix(s ? -.06 : .06, wall, go), pitch1 = -.95 * go, fx = .10 * k;
      if (s) { const w = smooth((.66 - h) / .52), top = h + A; fy = mix(fy, top, smooth(w * 1.5)) + .12 * Math.sin(Math.PI * w); fz = mix(fz, ez + .20, smooth((w - .25) / .75)); fx = mix(fx, -.15, w); pitch1 = mix(pitch1, 0, w); void hang; }
      else { const w = smooth((u - .66) / .28), top = h + A; fy = mix(fy, top, smooth(w * 1.7)) + .16 * Math.sin(Math.PI * w); fz = mix(fz, ez + .52, smooth((w - .18) / .82)); fx = mix(fx, .10, w); pitch1 = mix(pitch1, 0, smooth(w * 1.4)) + .5 * bump(w, .05, .3, .5, .9); }
      this.#foot(o, s, fx, fy, fz, pitch1, .16, k * (.34 + .3 * over), .1, 1);
    }
    for (let s = 0; s < 2; s++) { const k = s ? -1 : 1, off = smooth((u - (s ? .74 : .80)) / .16), on = smooth((u - (s ? .03 : 0)) / .14), hx = k * mix(.20, .17, press), hy = h + .012 + .05 * (1 - on), hz = ez + .005, sh = (B.arm[s] + 1) * 3, rx = k * .24, ry = this.wp[sh + 1] - .43, rz = this.wp[sh + 2] + .10; this.#hand(o, s, mix(hx, rx, off), mix(hy, ry, off), mix(hz, rz, off), k * mix(.55, .75, press), mix(-.9, .15, smooth((.9 - h) / .5)), -.55 - .5 * press, 0, mix(.35, -.02, smooth((1.3 - h) / .6)), 1, 0, -1, 0, off); }
  }
  #vault(c, u, ez, h, H, A, o) {
    const near = c.depth * .5, d = ez + near, L = Math.hypot(c.lx - c.sx, c.lz - c.sz) || 1, on = 1 - smooth((d - .10) / .62), past = smooth((-d - .02) / .62), w = on * (1 - past), y = mix(H, Math.min(H, h + .53), w) - .05 * bump(u, 0, .1, .12, .25), low = past * (1 - smooth((u - .9) / .1));
    this.#trunk(o, .10 * w, y, -.04 * w, .16 + .22 * w, .42 * w, -.30 * w, .16 * w + .08, -.30 * w - .1); void L; void low;
    // both legs pass her right side: the right one leads
    for (let s = 0; s < 2; s++) { const k = s ? -1 : 1, lead = s ? .44 : -.14, g = clamp(.5 - (d - lead) / (s ? 1.45 : 1.2), 0, 1), over = bump(g, .06, .36, .62, .97), z = mix(s ? -.30 : -.52, s ? .44 : -.06, smooth(g)), fy = mix(mix(A + .10, A + (s ? .06 : .34), smooth(g * 1.2)), Math.max(A + .1, h + (s ? .20 : .16)), over), fx = mix(.09 * k, s ? -.36 : -.16, over); this.#foot(o, s, fx, fy, z, mix(.75, s ? -.25 : .7, smooth(g)) + .25 * over, .1 + .1 * over, s ? -.55 : -.1, .55 * over + .1, 1); }
    const reach = smooth((1.15 - d) / .6), off = smooth((-d - .16) / .3), sl = (B.arm[0] + 1) * 3, sr = (B.arm[1] + 1) * 3, W = this.wp, a = reach * (1 - off);
    this.#hand(o, 0, mix(W[sl] + .10, .25, a), mix(W[sl + 1] - .34, h + .015, a), mix(W[sl + 2] + .12 - .30 * off, d + .02, a), .7, .1, -.7, -.25, -.05, 1, 0, -1, 0, 1 - a); this.#hand(o, 1, W[sr] - .28 - .12 * w, W[sr + 1] - .20 + .16 * w, W[sr + 2] + mix(-.18, .20, w), -.5, -.6, -.5, 0, 0, 1, 0, -1, 0, 1);
  }
}
