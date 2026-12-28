// The boot she pushes off with. A leap, a vault or a climb starts in any phase of her step, the clip always in the same one: her standing boot would be dragged over the road to the clip's place.
// It stays where it stands until the leg is straight, like a real push, and only then swings into the clip.
import { B } from './library.js'; import { arc, clamp, decay, mul, norm, rel, rot } from './math.js';
const Q = new Float64Array(8), V = new Float64Array(9), LONG = .32, SWING = .24, HIGH = .11;
export class Push {
  constructor(lib) { this.lib = lib; this.s = -1; this.on = false; this.x = this.y = this.z = 0; this.t = this.gone = 0; this.o = new Float64Array(3); this.v = new Float64Array(3); }
  // W: the walker, its bones still those of the last picture on her own feet
  take(W, side) { const f = W.feet.f, s = side ?? (f[0].locked && f[1].locked ? (f[0].left <= f[1].left && f[0].hold <= f[1].hold ? 0 : 1) : f[0].locked ? 0 : f[1].locked ? 1 : -1); this.s = s; this.on = s >= 0; this.t = this.gone = 0; this.o.fill(0); this.v.fill(0); if (s < 0) return; this.#tread(W, s); this.x = V[0]; this.y = Math.min(V[1], f[s].land + .02); this.z = V[2]; }
  #tread(W, s) { const b = B.leg[s] + 3; rot(V, 0, W.wq, b * 4, this.lib.sole[s].tread_b, 0); for (let e = 0; e < 3; e++) V[e] += W.wp[b * 3 + e]; }
  // after the clip's pose is in W: moves the leg, there and in q (the turns seen from the parent)
  hold(W, q, dt) {
    const s = this.s; if (s < 0) return; const { wp, wq } = W, [L1, L2] = this.lib.leg, a = B.leg[s], h = a * 3, o = this.o, v = this.v, top = (L1 + L2) * .996; this.t += dt; this.#tread(W, s);
    if (this.on) {
      const n0 = this.x - V[0], n1 = this.y - V[1], n2 = this.z - V[2]; if (this.t > LONG || Math.hypot(wp[h + 6] + n0 - wp[h], wp[h + 7] + n1 - wp[h + 1], wp[h + 8] + n2 - wp[h + 2]) > top) this.on = false;
      else { if (this.t > dt * 1.5) { v[0] = clamp((n0 - o[0]) / dt, -3, 3); v[1] = clamp((n1 - o[1]) / dt, -3, 3); v[2] = clamp((n2 - o[2]) / dt, -3, 3); } o[0] = n0; o[1] = n1; o[2] = n2; }
    }
    let lift = 0; if (!this.on) { this.gone += dt; for (let e = 0; e < 3; e++) decay(o, v, e, .07, dt); if (this.gone > SWING && Math.abs(o[0]) + Math.abs(o[1]) + Math.abs(o[2]) < .002) { this.s = -1; return; } lift = Math.max(0, HIGH * Math.sin(Math.PI * Math.min(1, this.gone / SWING)) - Math.max(0, V[1] + o[1] - this.y)); }      // the clip may still stand on it: the boot goes up behind her all the same, not along the road
    // two bones to the new ankle, the knee stays on the side it was on
    let x = wp[h + 6] + o[0] - wp[h], y = wp[h + 7] + o[1] + lift - wp[h + 1], z = wp[h + 8] + o[2] - wp[h + 2]; const d = Math.hypot(x, y, z), D = clamp(d, Math.abs(L1 - L2) + .06, top); x /= d; y /= d; z /= d;
    let kx = wp[h + 3] - wp[h], ky = wp[h + 4] - wp[h + 1], kz = wp[h + 5] - wp[h + 2]; const cx = wp[h + 6] - wp[h + 3], cy = wp[h + 7] - wp[h + 4], cz = wp[h + 8] - wp[h + 5], l1 = Math.hypot(kx, ky, kz), l2 = Math.hypot(cx, cy, cz), e = kx * x + ky * y + kz * z; let nx = kx - x * e, ny = ky - y * e, nz = kz - z * e; const n = Math.hypot(nx, ny, nz); if (n < 1e-4) return; nx /= n; ny /= n; nz /= n;
    const ca = clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1), sa = Math.sqrt(1 - ca * ca), ax = x * ca + nx * sa, ay = y * ca + ny * sa, az = z * ca + nz * sa, bx = (x * D - ax * L1) / L2, by = (y * D - ay * L1) / L2, bz = (z * D - az * L1) / L2;
    arc(Q, 0, kx / l1, ky / l1, kz / l1, ax, ay, az); mul(Q, 4, Q, 0, wq, a * 4); for (let i = 0; i < 4; i++) wq[a * 4 + i] = Q[4 + i]; arc(Q, 0, cx / l2, cy / l2, cz / l2, bx, by, bz); mul(Q, 4, Q, 0, wq, a * 4 + 4); for (let i = 0; i < 4; i++) wq[a * 4 + 4 + i] = Q[4 + i];
    wp[h + 3] = wp[h] + ax * L1; wp[h + 4] = wp[h + 1] + ay * L1; wp[h + 5] = wp[h + 2] + az * L1; const mx = wp[h] + x * D - wp[h + 6], my = wp[h + 1] + y * D - wp[h + 7], mz = wp[h + 2] + z * D - wp[h + 8]; for (const i of [6, 9]) { wp[h + i] += mx; wp[h + i + 1] += my; wp[h + i + 2] += mz; }
    let up = 4; for (let i = 0; i < 3; i++) { const b = (a + i) * 4; rel(q.q, b, wq, up, wq, b); norm(q.q, b); up = b; }
  }
}
