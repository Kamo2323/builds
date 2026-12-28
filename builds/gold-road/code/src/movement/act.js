// What the walker has no recording for: in the air, swimming, sliding, keeping low, over a wall, out of the water, knocked down. Ready clips (tools/motion/moves.py, moves2.py, set.py; CC0 and CMU) chosen by the core's state, walls by edge.js. Faded in and out like every other change.
import { B, PARENT, Pose } from './library.js'; import { Edge } from './edge.js'; import { Over } from './over.js'; import { arc, axis, clamp, decay, exp, fade, lerp, log, mul, norm, off, rot, smooth } from './math.js';
const Q = new Float64Array(16), G = 9.81, RATE = 30;
const isLeap = n => n.startsWith('Leap') && !n.startsWith('Leap_Air');
export class Act {
  constructor(lib, core, stand) {
    this.lib = lib; this.core = core; this.at = Object.fromEntries(lib.clips.map(c => [c.name + (c.mirrored ? ' mirrored' : ''), c])); this.edge = this.at.Climb_Over?.marks ? new Edge(lib, this.at) : null; this.over = stand && !this.edge ? new Over(stand.lib, stand.f) : null;
    this.name = ''; this.t = 0; this.u = 0; this.f = 0; this.cur = new Pose(); this.pose = { x: 0, y: 0, z: 0, yaw: 0, p: new Float64Array(3), q: new Float64Array(100) }; this.qo = new Float64Array(75); this.qv = new Float64Array(75); this.po = new Float64Array(3); this.pv = new Float64Array(3); this.go = new Float64Array(3); this.gv = new Float64Array(3); this.half = .1; this.lay = 0; this.clock = 0; this.foot = 1; this.fingers = ['easy', 'easy']; this.end = -1; this.fell = 0; this.reach = false; this.turn = 0; this.dry = 9; this.sit = 0; this.was = new Float64Array(3);
    // the core asks how long a wall takes her and where she is on the way
    if (this.edge && core) { const p = core.player; p.climbTime = c => this.edge.plan(c, p, this.foot); p.climbPath = (c, r, out) => this.edge.path(c, r, out); }
  }
  // name of the clip for this moment, or ''
  pick(p) {
    const m = p.mover, v = p.speed, n = this.name, A = this.at;
    if (p.state === 'swim') {
      if (n === 'Plunge') { const k = A.Plunge.marks; if (this.f < k.free || v < .4 && this.f < k.end) return n; } else if (A.Plunge && !n.startsWith('Swim') && this.fell > 2.6) return 'Plunge';
      return v > (n === 'Swim_Fwd_Loop' ? .25 : .5) ? 'Swim_Fwd_Loop' : 'Swim_Idle_Loop';
    }
    if (p.state === 'down') return p.downFor > .95 || n !== 'LayToIdle' && p.downFor > .9 ? 'Death01' : 'LayToIdle';
    if (p.state === 'climb') { if (p.climb.ladder) return ''; const e = this.edge?.name(p.climb); return e || (this.over ? 'over' : p.climb.kind === 'hurdle' && A.Leap ? isLeap(n) ? n : 'Leap' + (this.foot ? '' : ' mirrored') : 'ClimbUp_1m'); }
    // on top: she straightens up, after a way out of the water she leans on her thighs and breathes. The first key ends it
    if (this.edge?.on(n) && (p.state === 'foot' || p.state === 'wade') && m.grounded && p.wish.speed < .05 && this.f < this.at[n].marks.end) return n;
    if (p.mode === 'slide') return n === 'Slide_Loop' || n === 'Slide_Start' && this.t > .8 ? 'Slide_Loop' : 'Slide_Start'; if (p.mode === 'crawl') return v > .25 ? 'Crouch_Fwd_Loop' : 'Crouch_Idle_Loop';
    if (p.mode === 'air' && p.state !== 'aim' && p.state !== 'fight' && this.dry > .3) {
      const side = this.foot ? '' : ' mirrored', L = A['Leap'], K = L?.marks;
      if (K) {      // a long flight: legs run on slowly and arms turn, for the last moment the legs reach for the ground
        const left = this.#left(p); if (isLeap(n)) return this.f >= K.air && !this.reach && left > .75 + (K.down - K.reach) / RATE ? 'Leap_Air' : n;
        if (n === 'Leap_Air') { if (left > .17) return n; this.reach = true; return 'Leap' + side; } if (m.vy < 1 && m.air > .12 && v > 1) return 'Leap_Air';
      }
      if (n.startsWith('Leap') || n === 'Jump_Start' && this.t < 1.2 || n === 'Jump_Loop') return n; if (m.vy > 1) { if (v > 1.2 && L) { this.reach = false; return 'Leap' + side; } return 'Jump_Start'; } return m.air > .2 ? 'Jump_Loop' : '';
    }
    // getting up out of the slide, straight into the run. Landing on the spot: the knees take it
    if (n === 'Slide_Exit') { if (this.t < .46) return n; } else if (n.startsWith('Slide')) return 'Slide_Exit';
    return '';
  }
  // seconds until her boots meet the ground, or the water that will carry her
  #left(p) {
    const m = p.mover, w = this.core?.world, time = y => Math.max(.02, (m.vy + Math.sqrt(Math.max(0, m.vy * m.vy + 2 * G * Math.max(0, m.y - y)))) / G); let floor = m.y - 3;
    // first under her, then where she would come down on that. What is higher than her boots will ever be is a wall, not a floor
    if (w) { const most = m.y + (m.vy > 0 ? m.vy * m.vy / 2 / G : 0) + .05, h = w.ray(m.x, m.y + .3, m.z, 0, -9, 0); if (h) floor = h.y; for (let i = 0; i < 2; i++) { const a = Math.min(time(floor), .8), g = w.ray(m.x + m.vx * a, m.y + .6, m.z + m.vz * a, 0, -9, 0); if (!g || g.y > most || Math.abs(g.y - floor) < .02) break; floor = g.y; } if (p.level > floor + .9) floor = p.level - .35; }
    return time(floor);
  }
  // before: the pose she is in now ({ x, y, z, yaw, p, q }). True while a clip leads her. Afterwards `end` says which boot comes down first (0 left, 1 right, -1 neither)
  update(dt, p, before, body) {
    // how far the core has carried her since the last picture: a part that takes over goes on from there, or she would stand still for one picture
    const W = this.was, M = this.moved ||= new Float64Array(3); M[0] = p.position.x - W[0]; M[1] = p.position.y - W[1]; M[2] = p.position.z - W[2]; if (Math.hypot(M[0], M[1], M[2]) > .5) M.fill(0); W[0] = p.position.x; W[1] = p.position.y; W[2] = p.position.z;
    this.dry = p.state === 'swim' ? 0 : this.dry + dt; if (p.state !== 'swim') this.fell = p.mode === 'air' ? Math.max(0, -p.mover.vy) : 0; const n = this.pick(p); if (n !== 'over' && !this.at[n]) { this.name = ''; return false; }
    const L = this.lib, c = this.at[n], K = c?.marks, long = c ? (c.frames - 1) / L.rate : 1, o = this.pose, cur = this.cur, P = p.position, fresh = n !== this.name, swim = n.startsWith('Swim'), edge = this.edge?.on(n); let y = P.y, half = .09, mine = false; this.clock += dt;
    if (fresh) { this.t = 0; this.u = 0; } else this.t += dt * (n === 'Swim_Fwd_Loop' ? clamp(.6 + p.speed * .45, .6, 1.7) : n === 'Crouch_Fwd_Loop' ? clamp(p.speed / .7, .5, 2) : n === 'Slide_Exit' ? 1.05 : 1);
    if (swim) { y = p.level - (n === 'Swim_Fwd_Loop' ? .03 : .10); half = this.name === 'Plunge' ? .22 : .16; } else if (n === 'Plunge') { y = p.level; half = .1; } else if (n === 'Death01' && !this.t) this.lay = Math.max(.35, p.downFor - 1); else if (n === 'Leap_Air') half = .13; else if (n.startsWith('Leap')) half = this.name === 'Leap_Air' ? .09 : .065; else if (n === 'over' || edge) half = .11; else if (n === 'LayToIdle') half = .16; else if (n === 'Slide_Exit') half = .05; else if (n[0] === 'C' && this.name.startsWith('Slide')) half = .19; /* from lying to crouching, not in one jerk */ else if (n === 'Slide_Start') half = .06; else if (n === 'Jump_Land') half = .045;
    let d; if (fresh) o.yaw = before.yaw; d = p.yaw - o.yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); o.yaw += d * fade(.05, dt);
    if (n === 'over') this.over.pose(p.climb, P, o.yaw, cur);
    else if (edge) { mine = true; this.f = p.state === 'climb' ? this.edge.frame(p.climb.t) : this.f + dt * RATE * (n === 'Out_Water' ? 1 + 1.5 * smooth((this.f - 86) / 8) * (1 - smooth((this.f - 126) / 14)) : 1) /* bent over her knees she gets her breath back, but not for a second and a half */; L.sample(c.start + Math.min(this.f, c.frames - 1.001), cur); this.edge.pose(p, this.f, cur); }
    else {
      let t = this.t % long;
      if (n === 'Leap_Air') { t = this.t % ((c.frames - 1) / RATE); this.f = t * RATE; }
      else if (n === 'Plunge') { this.f = fresh ? 0 : this.f + dt * RATE; t = Math.min(this.f, c.frames - 1.01) / RATE; }
      else if (isLeap(n) && K) {      // off to air and reach to down at the speed they were jumped, only the middle takes as long as the flight does
        if (fresh) this.f = this.reach ? K.reach : p.state === 'climb' ? K.air - 1 : K.off; const left = p.state === 'climb' ? Math.max(.02, p.climb.time - p.climb.t) : this.#left(p), last = (K.down - K.reach) / RATE; const step = dt * RATE;
        if (left <= last || this.f >= K.reach) this.f += (K.down - this.f) * Math.min(1, dt / left); else if (this.f < K.air) this.f += Math.max(step, (K.reach - this.f) * dt / Math.max(dt, left - last) * .9); else this.f += (K.reach - this.f) * Math.min(1, dt / Math.max(dt, left - last)); this.f = Math.min(this.f, K.down); t = this.f / RATE; this.u = clamp((this.f - K.off) / (K.down - K.off), 0, 1);
      } else if (n.startsWith('Leap')) { const left = this.#left(p); this.u += (1 - this.u) * Math.min(1, dt / left); t = Math.min(.985, this.u) * long; } else if (n === 'Jump_Start') { const left = this.#left(p); this.u += (1 - this.u) * Math.min(1, dt / left); t = .12 + .70 * this.u; } else if (n === 'Jump_Land') t = Math.min(long - .02, .04 + this.t); else if (n.startsWith('Slide_') && n !== 'Slide_Loop') t = Math.min(this.t, long - .001); else if (n === 'Death01') t = Math.min(1, this.t / this.lay) * long; else if (n === 'LayToIdle') t = smooth(this.t / .9) * long; else if (n === 'ClimbUp_1m') t = clamp(p.climb.t / p.climb.time, 0, 1) * long;
      L.sample(c.start + Math.min(t * L.rate, c.frames - 1.001), cur); if (!K && n !== 'Leap_Air') this.#alive(n, p, cur, dt); else if (K && n === 'Jump_Start') this.#hop(cur);
    }
    // the change: what differed in the first picture fades, and goes on with the speed it had
    if (fresh) {
      for (let i = 1; i < 25; i++) { off(Q, 0, before.q, i * 4, cur.q, i * 4); log(this.qo, i * 3, Q, 0); } for (let e = 0; e < 3; e++) this.po[e] = before.p[e] - cur.p[e]; const level = swim || n === 'Plunge'; this.go[0] = before.x - P.x + M[0]; this.go[1] = before.y - y + (level ? 0 : M[1]); this.go[2] = before.z - P.z + M[2]; this.qv.fill(0); this.pv.fill(0); this.gv.fill(0);
      if (body && dt > 0) { const s = body.moving(dt); this.qv.set(s.q); if (n !== 'over' && !edge) this.pv.set(s.p); this.gv[0] = clamp(s.x - M[0] / dt, -2, 2); this.gv[2] = clamp(s.z - M[2] / dt, -2, 2); this.gv[1] = level ? s.y : clamp(s.y - M[1] / dt, -4, 4); } this.half = half; this.name = n;
    }
    const H = this.half; for (let i = 1; i < 25; i++) { const v = i * 3; for (let e = 0; e < 3; e++) decay(this.qo, this.qv, v + e, H, dt); exp(Q, 0, this.qo, v); mul(o.q, i * 4, Q, 0, cur.q, i * 4); norm(o.q, i * 4); } for (let e = 0; e < 3; e++) { decay(this.po, this.pv, e, H, dt); o.p[e] = cur.p[e] + this.po[e]; decay(this.go, this.gv, e, H, dt); }
    o.x = P.x + this.go[0]; o.y = y + this.go[1]; o.z = P.z + this.go[2]; void mine;
    const g = this.fingers; g[0] = g[1] = 'open'; if (swim || n === 'Plunge') g[0] = g[1] = 'swim'; else if (n === 'over' || edge) { const a = edge ? this.edge.holds(this.f) : 1; g[0] = g[1] = a ? 'floor' : 'easy'; if (n.startsWith('Vault')) g[n.endsWith('d') ? 0 : 1] = 'open'; } else if (n.startsWith('Slide')) { g[0] = 'floor'; g[1] = 'open'; } else if (n[0] === 'C' || n === 'Jump_Land') g[0] = g[1] = 'easy';
    this.end = isLeap(n) ? (n.endsWith('mirrored') ? 1 : 0) : n === 'Slide_Exit' ? 0 : n.startsWith('Vault') ? (n.endsWith('mirrored') ? 0 : 1) : n === 'over' && p.climb.kind !== 'climb' && p.climb.kind !== 'mantle' ? 1 : -1; return true;
  }
  // points bone b towards x, y, z (her own axes: x her left, y up, z ahead), k: how far it goes there
  // a hop on the spot: the arms swing up ahead of her with the push and sink to her sides, elbows soft. In the clip they stood out like wings
  #hop(o) { const u = this.u, a = smooth((u - .12) / .4), b = smooth((u - .5) / .4), c = smooth(this.t / .26), k = .92 * (1 - .55 * smooth((u - .82) / .18)), m = (w, x, y, z) => { x = w + (x - w) * c; const q = x + (y - x) * a; return q + (z - q) * b; }; for (let s = 0; s < 2; s++) { const g = s ? -1 : 1, l = s ? .05 : 0; this.#point(o, B.arm[s] + 1, g * m(.20, .28, .40, .42), m(-.96, -.30, -.62, -.90) - l, m(-.16, .90, .60, .16), k); this.#point(o, B.arm[s] + 2, g * m(.06, .10, .22, .20), m(-.96, .25, -.05, -.45) + l, m(.26, .95, .95, .80), k); } }
  #point(o, b, x, y, z, k) { const G = this.chain ||= new Float64Array(16), D = this.dir ||= new Float64Array(6), up = []; G[0] = G[1] = G[2] = 0; G[3] = 1; for (let i = PARENT[b]; i > 0; i = PARENT[i]) up.unshift(i); for (const i of up) mul(G, 0, G, 0, o.q, i * 4); mul(G, 8, G, 0, o.q, b * 4); D[0] = D[2] = 0; D[1] = 1; rot(D, 3, G, 8, D, 0); const l = 1 / Math.hypot(x, y, z); arc(Q, 0, D[3], D[4], D[5], x * l, y * l, z * l); Q[4] = Q[5] = Q[6] = 0; Q[7] = 1; lerp(Q, 0, Q, 4, Q, 0, k); G[4] = -G[0]; G[5] = -G[1]; G[6] = -G[2]; G[7] = G[3]; mul(Q, 8, G, 4, Q, 0); mul(Q, 4, Q, 8, G, 0); mul(o.q, b * 4, Q, 4, o.q, b * 4); norm(o.q, b * 4); }
  // the clips stand still where a body never does: the ground shakes her in a slide, water rocks her, arms search for balance in the air
  #alive(n, p, o, dt) {
    const t = this.clock, v = p.speed, add = (b, x, y, z) => { axis(Q, 0, 0, 1, 0, y); axis(Q, 4, 1, 0, 0, x); mul(Q, 8, Q, 0, Q, 4); axis(Q, 0, 0, 0, 1, z); mul(Q, 4, Q, 8, Q, 0); mul(o.q, b * 4, Q, 4, o.q, b * 4); norm(o.q, b * 4); }, w = (f, a) => Math.sin(t * f + a) * .62 + Math.sin(t * f * 1.73 + a * 2.1) * .38; void dt;
    if (n === 'Slide_Loop' || n === 'Slide_Start') { const k = clamp(v / 5, 0, 1) * smooth(this.t * 4 + (n === 'Slide_Loop' ? 1 : 0)); add(1, w(23, 0) * .012 * k, w(9, 1) * .03 * k, w(17, 2) * .014 * k); add(B.spine[2], w(7.3, 1) * .05 * k, w(5.1, 3) * .05 * k, w(8.7, 0) * .03 * k); add(B.arm[1] + 1, w(6.1, 2) * .16 * k, w(4.7, 0) * .12 * k, w(5.3, 1) * .16 * k); add(B.arm[1] + 2, w(8.3, 2) * .12 * k, 0, 0); add(B.leg[1], w(11, 1) * .035 * k, 0, w(7.7, 3) * .03 * k); add(B.leg[1] + 1, w(13, 4) * .04 * k, 0, 0); add(B.leg[0] + 1, w(12, 2) * .03 * k, 0, 0); add(B.head, w(6.7, 5) * .035 * k, w(4.1, 2) * .05 * k, 0); o.p[1] += .004 * w(29, 1) * k;
      // the slower she gets the more she sits up, looks ahead and brings the free arm down for balance
      const s = this.sit += ((n === 'Slide_Loop' ? smooth((4.6 - v) / 3.4) : 0) - this.sit) * fade(.12, dt); add(B.spine[1], .20 * s, 0, .05 * s); add(B.spine[2], .16 * s, 0, .05 * s); add(B.neck[0], -.10 * s, 0, 0); add(B.head, -.08 * s, 0, 0); add(B.arm[1] + 1, .30 * s + Math.sin(t * 4.1) * .10 * k, Math.sin(t * 2.7) * .10, .22 * s); add(B.arm[1] + 2, .35 * s + Math.sin(t * 3.3) * .12, 0, 0); add(B.leg[1] + 1, .22 * s, 0, 0); add(B.leg[1], -.10 * s, 0, 0); }
    else if (n === 'Swim_Idle_Loop') { add(B.head, w(1.3, 1) * .05, w(.7, 2) * .16, 0); add(1, w(1.1, 0) * .03, w(.6, 4) * .06, w(.9, 1) * .03); }
    else if (n === 'Swim_Fwd_Loop') { add(1, w(1.4, 2) * .02, 0, w(1.1, 1) * .05); add(B.head, w(1.0, 0) * .04, w(.55, 3) * .12, 0); }
    // the leaper of the first recording (moves, not moves2) holds both arms out in front of her. Life does it crosswise: the arm on the side of the leg in front swings back and out
    else if (n.startsWith('Leap')) { const s = n === 'Leap' ? 0 : 1, m = s ? -1 : 1, u = this.u, k = smooth(Math.max(u / .26, this.t / .24)); add(B.spine[2], .05 * k, -m * .14 * k, 0); add(B.spine[3], 0, -m * .10 * k, 0); add(B.neck[0], 0, m * .12 * k, 0); add(B.head, .05 * k, m * .10 * k, 0); this.#point(o, B.arm[s] + 1, m * .55, -.72 + .45 * Math.sin(u * 3) - .4 * smooth((u - .7) / .3), -.62, .95 * k); this.#point(o, B.arm[1 - s] + 1, -m * .30, -.22 + .2 * Math.sin(u * 3) - .5 * smooth((u - .7) / .3), .92, .8 * k); for (const [e, x] of [[s, .85], [1 - s, .65]]) { axis(Q, 0, 1, 0, 0, x); const b = (B.arm[e] + 2) * 4; lerp(o.q, b, o.q, b, Q, 0, .8 * k); norm(o.q, b); } }
    else if (n === 'Jump_Loop' || n === 'Jump_Start') { const k = clamp(-p.mover.vy / 6, 0, 1); for (let s = 0; s < 2; s++) { add(B.arm[s] + 1, w(9, s * 2) * .16 * k, 0, (s ? -1 : 1) * (.35 * k + w(7, s) * .12 * k)); add(B.leg[s], w(6, s * 3) * .12 * k, 0, 0); } }
  }
}
