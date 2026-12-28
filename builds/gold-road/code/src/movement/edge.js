// Over an edge with the clips of moves2 that were made around one (root x along the edge, y from its top, z into the wall): out of the water, up a wall, a vault. Gives the core the time and the way of her place, so the camera goes with her hips, and act.js the pose that belongs to it.
import { Pose } from './library.js'; import { clamp, mix, smooth, wrap } from './math.js'; import { along } from '../core/climb.js';
const RATE = 30, STAND = .80, G = 9.81, S = new Pose(), T = { x: 0, y: 0, z: 0, yaw: 0 };
// something that fades to nothing within `half` and starts with speed v
const fades = (x, v, half, t) => { const y = 2 * Math.LN2 / half; return Math.exp(-y * t) * (x + (v + x * y) * t); };
export class Edge {
  constructor(lib, at) { this.lib = lib; this.at = at; this.id = ''; this.c = null; this.f0 = 0; this.rate = 1; this.off = new Float64Array(3); this.vel = new Float64Array(3); this.half = .11; this.near = this.far = 1; this.up = this.low = 0; this.wet = false; }
  on(n) { return n === 'Out_Water' || n === 'Climb_Over' || n.startsWith('Vault_Over'); }
  name(c) { return c === this.c && c.kind !== 'hurdle' ? this.id : ''; }
  frame(t) { return this.f0 + t * RATE * this.rate; }
  holds(f) { const k = this.at[this.id].marks; return this.id.startsWith('Vault') ? f < k.off : f > (k.grab - 3) && f < k.knee + 2; }
  // hips over the edge and the root's way into the wall at frame f of the clip, fitted to this wall
  #read(f) {
    const a = this.at[this.id]; this.lib.sample(a.start + clamp(f, 0, a.frames - 1.001), S); let z = S.z, h = S.p[1];
    if (this.id.startsWith('Vault')) { const k = a.marks; if (z < -.52) z = -.52 + (z + .52) * this.near; else if (z > .13) z = .13 + (z - .13) * this.far; h += this.up * (1 - smooth((f - 1) / (k.plant - 1))) + this.low * smooth((f - k.off) / (k.down - k.off)); }
    T.z = z; T.y = h; T.x = S.x; return T;
  }
  // called once when the core starts her over a wall. Returns the seconds, or 0: the core's own way
  // over something knee-high she jumps: up with the push of one leg, down as fast as everything falls, down again as far behind it as her speed takes her
  #jump(c, p) {
    const m = p.mover, v = clamp(Math.hypot(m.vx, m.vz), 2.2, 5.6), h = this.hop ||= {}, near = Math.max(.1, (c.sx - c.x) * c.nx + (c.sz - c.z) * c.nz), mid = near + c.depth / 2 + .1, high = Math.max(.18, c.y - c.sy + .02), up = clamp(mid / v, .2, Math.sqrt(2 * high / G) * 1.25), fall = Math.sqrt(2 * Math.max(.05, high + c.sy - c.ly) / G), least = near + c.depth + m.radius + .16;
    // slantwise over it: half of her speed along it stays, if there is room
    let far = mid + v * fall, side = clamp(m.vx * c.nz - m.vz * c.nx, -2, 2) * .5 * (up + fall); const free = (f, s) => m.fits(c.drop ? 'low' : 'stand', c.sx - c.nx * f + c.nz * s, c.ly + .03, c.sz - c.nz * f - c.nx * s); if (!free(least, side)) side = 0; while (far > least + .05 && !free(far, side)) far -= .12; far = Math.max(far, least);
    h.side = side; h.mid = mid; h.far = far; h.high = high; h.up = up; h.fall = fall; c.lx = c.sx - c.nx * far + c.nz * side; c.lz = c.sz - c.nz * far - c.nx * side; h.yaw = c.yaw + clamp(wrap(c.syaw - c.yaw), -.8, .8) * (side ? .6 : 0); this.c = c; return up + fall;
  }
  plan(c, p, foot) {
    this.c = null; const m = p.mover; if (c.ladder) return 0; if (c.kind === 'hurdle') return this.#jump(c, p); const wet = p.state === 'swim', at = this.at, speed = Math.hypot(m.vx, m.vz), rel = c.sy + STAND - c.y; this.c = c; this.wet = wet; this.near = this.far = 1; this.up = this.low = 0; this.half = .11;
    const into = (c.sx - c.x) * c.nx + (c.sz - c.z) * c.nz;      // how far she is from the wall
    if (c.kind === 'vault') {
      this.id = foot ? 'Vault_Over mirrored' : 'Vault_Over'; const k = at[this.id].marks, v = clamp(speed, 2.4, 5.6); this.rate = clamp(v / 2.7, .95, 1.42); this.near = clamp(v / 2.7 / this.rate, 1, 1.4); this.up = .9 - (c.y - c.sy); this.low = .9 - (c.y - c.ly);
      const least = c.depth + m.radius + .22; let end = Math.max(least, .13 + .87 * this.near + Math.max(0, c.depth - .35)); if (end > least + .05 && !m.fits(c.drop ? 'low' : 'stand', c.x - c.nx * end, c.ly + .03, c.z - c.nz * end)) end = least; this.far = (end - .13) / .87; this.f0 = 0; let f = 0; while (f < 5 && this.#read(f).z < -into) f += .25; this.f0 = f; c.time = (k.down - this.f0) / RATE / this.rate; c.lx = c.x - c.nx * end; c.lz = c.z - c.nz * end;
    } else {
      this.id = wet ? 'Out_Water' : 'Climb_Over'; const k = at[this.id].marks; if (wet) { this.f0 = 5; this.rate = 1.12; this.half = .15; } else { let f = 0; while (f < k.stand - 6 && this.#read(f + .5).y < rel + .06) f += .5; this.f0 = rel < -.84 ? 0 : f; this.half = rel < -.9 ? .15 : .11; const s = (k.stand - this.f0) / RATE; this.rate = Math.min(1.08, s / .55); }
      c.time = (k.stand - this.f0) / RATE / this.rate; const e = this.#read(k.stand); c.lx = c.x - c.nx * e.z; c.lz = c.z - c.nz * e.z; c.speed = wet ? 0 : p.wish.speed > .05 ? .9 : 0;
    }
    // from where and how fast she comes to the place the clip begins in. Never further than there: behind it is the wall
    const e = this.#read(this.f0), y = 2 * Math.LN2 / this.half, n = Math.hypot(c.nx, c.nz) || 1, x0 = c.sx - (c.x - c.nx * e.z), z0 = c.sz - (c.z - c.nz * e.z), o = this.off, v = this.vel, a = -(x0 * c.nx + z0 * c.nz) / n, q = this.#read(this.f0 + 1).z; let ahead = -(m.vx * c.nx + m.vz * c.nz) / n - (q - this.#read(this.f0).z) * RATE * this.rate; ahead = a < 0 ? Math.min(ahead, -a * y) : Math.min(ahead, 0);
    const side = m.vx * c.nz - m.vz * c.nx; o[0] = x0; o[2] = z0; v[0] = -c.nx * ahead + c.nz * side * .5; v[2] = -c.nz * ahead - c.nx * side * .5; o[1] = c.sy - (c.y + this.#read(this.f0).y - STAND); v[1] = clamp(m.vy, -3, 3); return c.time;
  }
  // her place t seconds after the start: under her hips, at the end on the ground
  path(c, r, out) {
    if (c !== this.c || c.ladder) return along(c, r, out);
    if (c.kind === 'hurdle') { const h = this.hop, t = c.t, a = clamp(t / h.up, 0, 1), b = clamp((t - h.up) / h.fall, 0, 1), d = b > 0 ? mix(h.mid, h.far, b) : h.mid * a; const s = h.side * t / (h.up + h.fall); out.x = c.sx - c.nx * d + c.nz * s; out.z = c.sz - c.nz * d - c.nx * s; out.y = b > 0 ? mix(c.sy + h.high, c.ly, b * b) : c.sy + h.high * (1 - (1 - a) ** 2.5); out.yaw = c.syaw + wrap(h.yaw - c.syaw) * smooth(t / .26); return out; }
    const f = this.frame(c.t), t = c.t, e = this.#read(f), o = this.off, v = this.vel, h = this.half, k = this.at[this.id].marks, end = this.id.startsWith('Vault') ? k.down : k.stand, from = this.id.startsWith('Vault') ? k.off + 3 : k.knee;
    out.x = c.x - c.nx * e.z + fades(o[0], v[0], h, t); out.z = c.z - c.nz * e.z + fades(o[2], v[2], h, t); out.y = mix(c.y + e.y - STAND + fades(o[1], v[1], h, t), c.ly, smooth((f - from) / (end - from))); out.yaw = c.syaw + wrap(c.yaw - c.syaw) * smooth(t / .26); return out;
  }
  // hips as high as the clip has them, wherever her place is
  pose(p, f, cur) {
    const c = this.c, e = this.#read(f), climb = p.state === 'climb', P = p.position; if (!c) return; let z = 0; if (!climb) { const k = this.at[this.id].marks; z = e.z - this.#read(k.stand ?? k.down).z; } const y = this.#read(f).y + c.y + (climb ? fades(this.off[1], this.vel[1], this.half, c.t) : 0); cur.p[1] = y - P.y; cur.p[2] += z;
  }
}
