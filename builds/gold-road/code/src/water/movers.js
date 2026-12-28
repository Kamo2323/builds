// Everything that touches water: feet, legs, hands, stones, tyres. You move a handle, the water works out what happens.
const G = 9.81, clamp = (x, a, b) => x < a ? a : x > b ? b : x, mix = (a, b, t) => a + (b - a) * t, step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export class Movers {
  constructor(o, sim, splashes, events) { this.o = o; this.sim = sim; this.S = splashes; this.events = events; this.list = []; this.t = 0; this.pr = {}; this.seed = 1; const n = 2048; this.landT = new Float64Array(n).fill(1e9); this.landX = new Float32Array(n); this.landZ = new Float32Array(n); this.landR = new Float32Array(n); this.drips = o.drips || []; this.rain = 1; this.crowns = true; }
  rnd() { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }
  // kind: 'foot' (a sole, len long and 2 r wide, y is the sole), 'leg' (a post through the surface), 'body' (big and slow)
  track({ kind = 'foot', r = .05, len = .28 } = {}) { const m = { kind, r, len, x: 0, y: 9, z: 0, yaw: 0, px: 0, py: 9, pz: 0, vx: 0, vy: 0, vz: 0, in: false, fresh: true, last: 0, wet: 0, set(x, y, z, yaw = 0) { this.x = x; this.y = y; this.z = z; this.yaw = yaw; }, jump() { this.fresh = true; } }; this.list.push(m); return m; }
  forget(m) { const i = this.list.indexOf(m); if (i >= 0) this.list.splice(i, 1); }
  drop(x, y, z, vx, vy, vz, size, level) { const i = this.S.drop(this.t, x, y, z, vx, vy, vz, size), h = y - level; this.landT[i] = level > -50 && h > 0 ? this.t + (vy + Math.sqrt(vy * vy + 2 * G * h)) / G : 1e9; const f = this.landT[i] - this.t; this.landX[i] = x + vx * f; this.landZ[i] = z + vz * f; this.landR[i] = size; }
  // Water thrown up at a place. speed: how fast the thing hit (m/s). depth: water there. dir: way it was going
  burst(x, z, level, speed, depth, { a = .14, b = .06, yaw = 0, dx = 0, dz = 0, thick, foam = 1 } = {}) {
    if (depth < .002 || !this.crowns) return; const shallow = step(.012, .10, depth), deep = step(.18, .45, depth), v = clamp(.35 + .72 * speed, .3, 5.2) * mix(1.05, 1, shallow) * mix(1, .8, deep), el = mix(.30, 1.08, shallow) + .12 * deep, l = Math.hypot(dx, dz) || 1, k = Math.min(1, l / 1.2);
    const T = clamp(.13 / Math.max(speed, .4), .035, .10) * mix(.7, 1.15, shallow), fly = 2 * v * Math.sin(el) / G + .12; this.S.crown(this.t, x, z, level, v, el, a, b, yaw, dx / l * k, dz / l * k, Math.min(speed, 3) * .22 * k, thick ?? clamp(.25 + .55 * shallow * clamp(speed / 2.5, .3, 1), .1, 1), T, Math.min(1.5, fly * 1.1));
    const h = clamp(speed * .012, .003, .045) * mix(.35, 1, shallow); this.sim.splat(x, z, Math.max(a, b) * 1.1 + .03, -h, 0, 0, 0, clamp(speed * .16, 0, .8) * mix(.5, 1, shallow) * foam); this.sim.splat(x + dx / l * .1, z + dz / l * .1, .05 + b, h * .7);
  }
  stone(x, z, r = .06, v = 6) { const p = this.sim.probe(x, z, this.pr); if (p.depth < .01) return; this.burst(x, z, p.level, v * .55, p.depth, { a: r, b: r * .9, yaw: this.rnd() * 6, thick: .8 }); this.sim.splat(x, z, r * 2.2, -.05 * Math.min(1, r / .06)); this.sim.splat(x, z, r * 5, -.012); this.say('splash', x, p.level, z, Math.min(1, r * v), 'water'); }
  say(type, x, y, z, strength, surface) { const e = new Event(type); Object.assign(e, { x, y, z, strength, surface, time: this.t }); this.events?.dispatchEvent(e); }
  update(t, dt) {
    this.t = t; if (dt <= 0) return; const sim = this.sim, S = this.S;
    for (const m of this.list) {
      if (m.fresh) { m.px = m.x; m.py = m.y; m.pz = m.z; m.fresh = false; } const k = .6, ux = (m.x - m.px) / dt, uy = (m.y - m.py) / dt, uz = (m.z - m.pz) / dt; m.vx += (ux - m.vx) * k; m.vy += (uy - m.vy) * k; m.vz += (uz - m.vz) * k; m.px = m.x; m.py = m.y; m.pz = m.z;
      const p = sim.probe(m.x, m.z, this.pr), sub = p.level - m.y, hs = Math.hypot(m.vx, m.vz), wet = sub > 0 && p.depth > .003; m.depth = p.depth; m.level = p.level;
      if (wet && !m.in) { const v = Math.hypot(hs * .55, Math.max(0, -m.vy)); if (v > .25) { const big = m.kind === 'body' ? 1.8 : 1; this.burst(m.x, m.z, p.level, Math.min(v * big, m.most ?? 9), p.depth, { a: m.len * .5, b: m.r * 1.15, yaw: m.yaw, dx: m.vx * .5, dz: m.vz * .5, foam: m.foam }); this.say('splash', m.x, p.level, m.z, Math.min(1, v / 4), p.depth < .16 ? 'ankle' : 'wade'); } m.last = t; }
      if (!wet && m.in && m.kind !== 'body') { const n = 5 + (this.rnd() * 7 | 0); for (let i = 0; i < n; i++) { const a = this.rnd() * 6.283, q = this.rnd(); this.drop(m.x + Math.cos(a) * m.len * .4, p.level + .012 + q * .03, m.z + Math.sin(a) * m.r, m.vx * (.3 + q * .6) + Math.cos(a) * .25, Math.max(.3, m.vy) * (.5 + q * .9), m.vz * (.3 + q * .6) + Math.sin(a) * .25, .0012 + .0022 * this.rnd(), p.level); } m.wet = t; sim.splat(m.x, m.z, .12, .008); }
      if (wet) {
        const vx = m.vx - p.vx, vz = m.vz - p.vz, w = Math.hypot(vx, vz), r = (m.kind === 'foot' ? .10 : m.r * 1.5 + .03), A = clamp(w, 0, 2.6) * dt * (m.kind === 'body' ? .30 : .17) * step(.0, .06, sub); if (w > .05) sim.splat(m.x, m.z, r, 0, vx / w * A, vz / w * A, 0, Math.max(0, w - .7) * dt * 1.6 * (m.foam ?? 1));
        if (w > 1.1 && t - m.last > .085 && sub < .35 && !m.calm) { m.last = t; this.burst(m.x + vx / w * m.len * .4, m.z + vz / w * m.len * .4, p.level, Math.min(w * .62, m.most ?? 9), p.depth, { a: m.r * 1.6, b: m.r * 1.1, yaw: Math.atan2(vz, vx), dx: vx, dz: vz, thick: .35, foam: m.foam }); }
      } else if (t - m.wet < 1.4 && this.rnd() < dt * 26 * (1 - (t - m.wet) / 1.4)) this.drop(m.x + (this.rnd() - .5) * m.len * .8, m.y, m.z + (this.rnd() - .5) * m.r, m.vx * .8, m.vy * .5, m.vz * .8, .0014 + this.rnd() * .001, p.level);
      m.in = wet;
    }
    // rain of drops from joints in the decks above
    for (const d of this.drips) { d.wait = (d.wait ?? this.rnd() * d.every) - dt * this.rain; if (d.wait < 0) { d.wait = d.every * (.35 + this.rnd() * 1.3); const q = this.rnd(), x = mix(d.x0, d.x1, q), z = mix(d.z0, d.z1, q); this.drop(x, d.y, z, 0, 0, 0, .0021 + this.rnd() * .0008, sim.probe(x, z, this.pr).level); } }
    for (let i = 0; i < 2048; i++) if (this.landT[i] <= t) { this.landT[i] = 1e9; const x = this.landX[i], z = this.landZ[i], r = this.landR[i]; sim.splat(x, z, .024 + r * 5, -Math.min(.02, r * 5)); if (r > .0021 && r < .01) this.crownlet(x, z, r); }
    S.now.value = t; S.flush();
  }
  crownlet(x, z, r) { const p = this.sim.probe(x, z, this.pr); if (p.depth > .002) this.S.crown(this.t, x, z, p.level, .9 + this.rnd() * .5, 1.15, .012, .012, 0, 0, 0, 0, .12, .03, .32); }
}
