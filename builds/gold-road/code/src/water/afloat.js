// Something heavy that stands in the street until the water is strong enough: first it pushes, then it slides, then it floats, turns and bumps along.
const clamp = (x, a, b) => x < a ? a : x > b ? b : x, G = 9.81, RHO = 1000, CORNERS = [[1, 1], [1, -1], [-1, 1], [-1, -1]];
export class Afloat {
  // hl hw: half length and half width, clear: bottom of the body above its wheels, high: height of the closed body, leak: 1 closed box, .5 a car that lets water in
  constructor(water, { x = 0, z = 0, yaw = 0, hl = 2.1, hw = .85, mass = 1250, clear = .17, high = .85, leak = .5, grip = .55 } = {}) { Object.assign(this, { water, x, z, yaw, hl, hw, mass, clear, high, leak, grip, y: 0, pitch: 0, roll: 0, vx: 0, vy: 0, vz: 0, wy: 0, wp: 0, wr: 0, lifted: 0, pr: {} }); this.body = { x, z, yaw, hl, hw, press: 0, drag: 0, vx: 0, vz: 0 }; this.y = this.ground(x, z); }
  ground(x, z) { const s = this.water.sim, o = this.water.o, i = clamp(Math.floor((x - o.x0) / o.cell), 0, s.nx - 1), j = clamp(Math.floor((z - o.z0) / o.cell), 0, s.nz - 1); return s.ground[(j * s.nx + i) * 2]; }
  solid(x, z) { const s = this.water.sim, o = this.water.o, i = Math.floor((x - o.x0) / o.cell), j = Math.floor((z - o.z0) / o.cell); return i < 0 || j < 0 || i >= s.nx || j >= s.nz || s.ground[(j * s.nx + i) * 2 + 1] === 1; }
  update(dt) { if (dt <= 0) return; const n = 4; for (let i = 0; i < n; i++) this.step(Math.min(dt, 1 / 30) / n); const b = this.body; b.x = this.x; b.z = this.z; b.yaw = this.yaw; b.vx = this.vx; b.vz = this.vz; const p = this.water.sim.probe(this.x, this.z, this.pr), draft = clamp(p.level - this.y - this.clear, 0, .6); b.press = p.depth > .02 ? draft * .8 : 0; b.drag = draft > .01 ? .55 : .12; }
  step(h) {
    const c = Math.cos(this.yaw), s = Math.sin(this.yaw), m = this.mass, sim = this.water.sim, p = this.pr, side = this.hw * this.hl; let fx = 0, fy = -m * G, fz = 0, ty = 0, tp = 0, tr = 0, lift = 0;
    for (const [a, b] of CORNERS) {
      const lx = a * this.hl * .72, lz = b * this.hw * .85, rx = lx * c - lz * s, rz = lx * s + lz * c, px = this.x + rx, pz = this.z + rz, y = this.y + this.pitch * lx + this.roll * lz, vy = this.vy + this.wp * lx + this.wr * lz, vx = this.vx - this.wy * rz, vz = this.vz + this.wy * rx; sim.probe(px, pz, p);
      const sub = p.depth > .01 ? clamp(p.level - y - this.clear, 0, this.high) : 0, up = RHO * G * side * sub * this.leak - vy * 2600 * Math.min(1, sub * 6), g = this.ground(px, pz), deep = g - y, N = deep > 0 ? Math.max(0, deep * 9e4 - vy * 5200) : 0; lift += up; let f = up + N; fy += f; tp += f * lx; tr += f * lz;
      // the stream takes it along: wheels and sills first, the whole side when it is deep
      const wet = p.depth > .01 ? clamp(p.level - y, 0, 1.1) : 0, ux = p.vx - vx, uz = p.vz - vz, u = Math.hypot(ux, uz), al = Math.abs(ux * c + uz * s) / (u + .01), area = (al * this.hw + (1 - al) * this.hl) * .5 * wet, k = .5 * RHO * 1.15 * area * u; let qx = k * ux, qz = k * uz;
      // wheels hold on to the ground as long as weight is on them
      const hold = N * this.grip, sp = Math.hypot(vx, vz), q = sp > .02 ? hold / Math.max(sp, .15) : 0; if (sp <= .02 && Math.hypot(qx, qz) < hold) qx = qz = 0; qx -= vx * q; qz -= vz * q; fx += qx; fz += qz; ty += rx * qz - rz * qx;
    }
    // walls and pillars
    for (let i = 0; i < 8; i++) { const a = [1, 1, 1, 0, 0, -1, -1, -1][i], b = [1, 0, -1, 1, -1, 1, 0, -1][i], rx = a * this.hl * c - b * this.hw * s, rz = a * this.hl * s + b * this.hw * c; if (this.solid(this.x + rx, this.z + rz)) { const l = Math.hypot(rx, rz), nx = -rx / l, nz = -rz / l, vx = this.vx - this.wy * rz, vz = this.vz + this.wy * rx, vn = vx * nx + vz * nz, f = 5.5e4 * (1 - .8 * clamp(vn, 0, 1)); fx += nx * f; fz += nz * f; ty += (rx * nz - rz * nx) * f - this.wy * 9e3; if (vn < -.4 && !(this.quiet > this.water.sim.time)) { this.quiet = this.water.sim.time + .4; this.water.movers.say('bump', this.x + rx, this.y + .4, this.z + rz, Math.min(1, -vn / 3), 'car'); } } }
    const Iy = m * (this.hl * this.hl + this.hw * this.hw) / 3, Ip = m * (this.hl * this.hl + .3) / 3.2, Ir = m * (this.hw * this.hw + .3) / 3;
    this.vx += fx / m * h; this.vy += fy / m * h; this.vz += fz / m * h; this.wy += ty / Iy * h; this.wp += tp / Ip * h; this.wr += tr / Ir * h; const d = Math.exp(-h * 1.6), e = Math.exp(-h * .35); this.wp *= d; this.wr *= d; this.wy *= e; this.vy *= Math.exp(-h * .5);
    this.x += this.vx * h; this.y += this.vy * h; this.z += this.vz * h; this.yaw += this.wy * h; this.pitch = clamp(this.pitch + this.wp * h, -.5, .5); this.roll = clamp(this.roll + this.wr * h, -.5, .5); this.lifted = clamp(lift / (m * G), 0, 1);
  }
}
