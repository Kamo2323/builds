// Keeps her boots out of the wall she goes over: the clips were made for one wall, one height and one speed. What would be inside goes back in front of it or up over its edge, whichever is nearer, and the knee follows.
import { B } from './library.js'; import { Spring, arc, clamp, mul, norm, rel, rot } from './math.js';
const Q = new Float64Array(16), V = new Float64Array(24), SKIN = .012;
const HIT = {}, X = [1, 0, 0];
export class Clear {
  constructor(lib) { this.lib = lib; this.f = [0, 1].map(() => ({ back: new Spring(), up: new Spring() })); }
  reset() { for (const f of this.f) { f.back.set(0); f.up.set(0); } }
  // wp, wq: her bones in the world, q: turns seen from the parent, c: the core's climb, on: she is at the wall now, ground: the look at the floor, when a move plays on it (a slide starts on either foot, its recording only on one: the other boot went 12 cm into the road)
  step(dt, wp, wq, q, c, on, ground = null) {
    const [l1, l2] = this.lib.leg;
    for (let s = 0; s < 2; s++) {
      const f = this.f[s], S = this.lib.sole[s], h = B.leg[s], a = (h + 2) * 3, b = a + 3; let back = 0, up = 0;
      if (on) { for (const [v, j] of [[S.heel, 0], [S.tread_b, 1], [S.toe, 1]]) { rot(V, 0, wq, (h + 2 + j) * 4, v, 0); const o = j ? b : a, x = wp[o] + V[0] - c.x, y = wp[o + 1] + V[1] - c.y, z = wp[o + 2] + V[2] - c.z, into = -(x * c.nx + z * c.nz) + SKIN; if (y < 0 && into > 0 && into < c.depth + SKIN) { back = Math.max(back, into); up = Math.max(up, -y); } } if (up < back) back = 0; else up = 0; }
      else if (ground) for (const [v, j] of [[S.heel, 0], [S.tread_b, 1], [S.toe, 1]]) { rot(V, 0, wq, (h + 2 + j) * 4, v, 0); const o = j ? b : a, x = wp[o] + V[0], y = wp[o + 1] + V[1], z = wp[o + 2] + V[2]; if (ground(x, y + .45, z, .5, HIT)) up = Math.max(up, HIT.y + .004 - y); }
      const e = f.back.to(back, back > f.back.x ? .012 : .05, dt), g = f.up.to(up, up > f.up.x ? .012 : .05, dt); if (e < .001 && g < .001) continue;
      const i = h * 3, k = i + 3, hx = wp[i], hy = wp[i + 1], hz = wp[i + 2]; let x = wp[a] + (e ? c.nx * e : 0) - hx, y = wp[a + 1] + g - hy, z = wp[a + 2] + (e ? c.nz * e : 0) - hz; const d = Math.hypot(x, y, z), D = clamp(d, Math.abs(l1 - l2) + .08, (l1 + l2) * .999); x /= d; y /= d; z /= d;
      // the knee stays in the plane it is in, on the same side
      let px = wp[k] - hx, py = wp[k + 1] - hy, pz = wp[k + 2] - hz; if (ground) { rot(V, 0, wq, h * 4, X, 0); px = V[1] * z - V[2] * y; py = V[2] * x - V[0] * z; pz = V[0] * y - V[1] * x; } /* a leg that is nearly straight says nothing about where its knee points, its hinge does */ const m = px * x + py * y + pz * z; px -= x * m; py -= y * m; pz -= z * m; const n = Math.hypot(px, py, pz) || 1, ca = clamp((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), -1, 1), sa = Math.sqrt(1 - ca * ca), kx = (x * ca + px / n * sa) * l1, ky = (y * ca + py / n * sa) * l1, kz = (z * ca + pz / n * sa) * l1;
      const turn = (bone, ox, oy, oz, nx, ny, nz) => { const u = 1 / Math.hypot(ox, oy, oz), w = 1 / Math.hypot(nx, ny, nz); arc(Q, 0, ox * u, oy * u, oz * u, nx * w, ny * w, nz * w); mul(Q, 4, Q, 0, wq, bone * 4); for (let j = 0; j < 4; j++) wq[bone * 4 + j] = Q[4 + j]; norm(wq, bone * 4); };
      const ax = wp[a], ay = wp[a + 1], az = wp[a + 2], nx = hx + x * D, ny = hy + y * D, nz = hz + z * D; turn(h, wp[k] - hx, wp[k + 1] - hy, wp[k + 2] - hz, kx, ky, kz); turn(h + 1, ax - wp[k], ay - wp[k + 1], az - wp[k + 2], nx - hx - kx, ny - hy - ky, nz - hz - kz);
      wp[k] = hx + kx; wp[k + 1] = hy + ky; wp[k + 2] = hz + kz; wp[b] += nx - ax; wp[b + 1] += ny - ay; wp[b + 2] += nz - az; wp[a] = nx; wp[a + 1] = ny; wp[a + 2] = nz;
      // the boot keeps its turn in the world
      rel(q, h * 4, wq, 4, wq, h * 4); rel(q, h * 4 + 4, wq, h * 4, wq, h * 4 + 4); rel(q, h * 4 + 8, wq, h * 4 + 4, wq, h * 4 + 8); for (let j = 0; j < 3; j++) norm(q, (h + j) * 4);
    }
  }
}
