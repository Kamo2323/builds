// Her in and around the car: getting out, sitting, getting in. Runs instead of the walker while the core says enter (she is at the door), drive or exit.
// The clip is public/movement/exit.* (tools/motion/exit.py), in the car's own axes. Getting in is the same clip backwards. The door follows the clip, so it follows her hand.
import * as THREE from 'three/webgpu'; import { B, PARENT, SWAP } from './library.js'; import { Spring, arc, axis, clamp, exp, fade, lerp, log, mix, mul, norm, off, rel, rot, smooth, wrap } from './math.js'; import { MAIN } from './names.js';
const V = new Float64Array(24), Q = new Float64Array(16), HIT = { y: 0, nx: 0, ny: 1, nz: 0 }, W = new THREE.Vector3(), W2 = new THREE.Vector3();
export class CarClip {
  constructor(json, buffer) { Object.assign(this, json); const n = this.frames; let o = 0; const f = k => { const a = new Float32Array(buffer, o, n * k); o += n * k * 4; return a; }; this.hips = f(3); this.swing = f(1); this.head = f(2); this.rot = new Int16Array(buffer, o, n * 96); o += n * 192; this.fin = new Int16Array(buffer, o, n * 120); this.seconds = (n - 1) / this.rate; this.lift = [[1.5, .34], [2.74, .48]]; }
  // the same clip for the right door: left and right swapped. half: how far the mirrored half of the walk library is away
  mirror(half) {
    const o = Object.create(CarClip.prototype), n = this.frames, flip = (a, w, to) => { const b = new Int16Array(a.length); for (let i = 0; i < n; i++) for (let k = 0; k < w; k++) { const x = (i * w + k) * 4, y = (i * w + to(k)) * 4; b[y] = a[x]; b[y + 1] = -a[x + 1]; b[y + 2] = -a[x + 2]; b[y + 3] = a[x + 3]; } return b; };
    Object.assign(o, this, { hips: this.hips.map((v, i) => i % 3 ? v : -v), head: this.head.map((v, i) => i % 2 ? v : -v), rot: flip(this.rot, 24, k => SWAP[k + 1] - 1), fin: flip(this.fin, 30, k => (k + 15) % 30), end: [-this.end[0], this.end[1], -this.end[2]], down: { l: this.down.r, r: this.down.l }, lift: [this.lift[1], this.lift[0]], stand: this.stand + half }); return o;
  }
  static async load(url) { const [j, b] = await Promise.all([fetch(url + '.json').then(r => r.json()), fetch(url + '.bin').then(r => r.arrayBuffer())]); return new CarClip(j, b); }
  sample(t, p, q, g) { const x = clamp(t * this.rate, 0, this.frames - 1), i = Math.min(this.frames - 2, Math.floor(x)), f = x - i, j = i + 1; for (let a = 0; a < 3; a++) p[a] = this.hips[i * 3 + a] * (1 - f) + this.hips[j * 3 + a] * f; for (let b = 0; b < 24; b++) lerp(q, b * 4 + 4, this.rot, i * 96 + b * 4, this.rot, j * 96 + b * 4, f); for (let b = 0; b < 30; b++) lerp(g, b * 4, this.fin, i * 120 + b * 4, this.fin, j * 120 + b * 4, f); }
  at(a, k, t, e = 0) { const x = clamp(t * this.rate, 0, this.frames - 1), i = Math.min(this.frames - 2, Math.floor(x)), f = x - i; return a[i * k + e] * (1 - f) + a[(i + 1) * k + e] * f; }
}
// getting in, the clip backwards: how fast it runs at each second of the clip. Quick while she only sits and turns, slow while a leg comes in. The whole takes as long as at an even pace
const PACE = [[0, 1.75], [.7, 1.7], [1, .74], [1.95, .74], [2.25, 1.5], [2.5, 1.15], [2.75, .85], [3.4, .85], [3.9, 1.5]];
const back = free => { const N = 240, r = t => { let i = 1; while (i < PACE.length - 1 && PACE[i][0] < t) i++; const [a, x] = PACE[i - 1], [b, y] = PACE[i]; return x + (y - x) * smooth((t - a) / (b - a)); }, S = [0]; for (let i = 0; i < N; i++) S.push(S[i] + 1 / r(free * (1 - (i + .5) / N))); return u => { const x = clamp(u, 0, 1) * S[N]; let a = 0, b = N; while (b - a > 1) { const m = a + b >> 1; if (S[m] <= x) a = m; else b = m; } return free * (1 - (a + (x - S[a]) / (S[b] - S[a])) / N); }; };
const SOLE = [['heel', 0, 0], ['tread_b', 1, 1], ['toe', 1, 1]], STANDS = 3.22, PULL = [1.47, 0, -.74], ASIDE = 1.36;      // where the core's capsule waits beside the car: clear of its side also on a banked road. Her body stands 24 cm nearer and drifts out softly (walker.slack)
export class Seat {
  constructor(core, her, clip, body, film) {
    this.core = core; this.her = her; this.clip = this.leftClip = clip; this.rightClip = clip.mirror(body.lib.half); this.side = 1; this.right = 0; this.body = body; this.bones = MAIN.map(n => her.bone[n]); this.fingers = clip.fingers.map(n => her.bone[n]); this.restF = clip.fingers.map(n => her.rig.rest[n].clone()); this.p = new Float64Array(3); this.q = new Float64Array(100); this.g = new Float64Array(120); this.wp = new Float64Array(75); this.wq = new Float64Array(100); this.at = new THREE.Vector3(); this.turn = new THREE.Quaternion(); this.held = false; this.t = 0; this.mode = ''; this.down = [false, false]; this.off = [0, 0]; this.away = null; this.relax = 0; this.go = -1; this.swing = 0; this.speed = 0; this.shake = 0; this.grip = null; this.sway = { side: new Spring(), long: new Spring(), look: new Spring() };
    // seconds of the core, made to fit the clip. out: real speed in the film, quicker by hand
    this.pace(film);
  }
  // a ride played by hand and filmed later keeps the quicker times (src/game/ride.js calls pace(false))
  pace(film) { this.film = film;
    const T = this.core.vehicles.times, c = this.clip, r = this.rate = film ? 1 : 1.7, i = this.rateIn = film ? 1.25 : 1.75; Object.assign(T.out, { handle: c.door.hand / r, open: c.door.open / r, stand: 3.3 / r, shut: 1e9, free: (film ? c.seconds : c.free) / r }); const room = this.room = .6, at = t => room + (c.free - t) / i; Object.assign(T.in, { handle: -1, open: at(3.3), seated: at(1.1), live: at(.55), shut: -1, belt: at(.12) });       // -1: hand, door_open and door_shut come from tell(), when the door really moves
    this.inEnd = at(0); this.warp = back(c.free); let a = 0, b = 1; for (let k = 0; k < 24; k++) { const m = (a + b) / 2; if (this.warp(m) > STANDS) a = m; else b = m; } this.skip = a * c.free / i;      // the clip stands still at its end, she does not wait for that: she sits down as soon as she is turned round
  }
  // the car's own door place and door, once per car
  own(v) { this.car = v; if (v.ownDoor) return; v.ownDoor = true; const d = v.doors[0]; d.at = [ASIDE, 0, -.27]; this.mine = d; }
  // 1 her own door, -1 the other one (a wall on her side): she slides over and gets out there. right = how far that door is open, the page moves it
  take(side) { this.side = side; this.clip = side < 0 ? this.rightClip : this.leftClip; }
  door(v, x) { if (this.side < 0) { this.right = x; v.door = 0; } else v.door = x; }
  open(v) { return this.side < 0 ? this.right : v.door || 0; }
  active() { const p = this.core.player, S = p.seat; if (p.state === 'exit' && S && this.handed === S) return false; if (S?.v) this.own(S.v); return !!S && (p.state === 'drive' || p.state === 'exit' || p.state === 'enter' && S.t > 0); }
  fits(p, S) { if (p.state !== 'exit') { this.take(S.door.across ? -1 : 1); return S.door === this.mine || !!S.door.across; } const w = this.core.vehicles; for (const k of [1, -1]) { const a = w.world(S.v, [k * ASIDE, 0, -.27]); if (Math.hypot(a[0] - S.to[0], a[2] - S.to[2]) < .14) { this.take(k); return true; } } this.take(1); return false; }
  // false: she still turns round on her feet, the walker goes on
  update(dt) {
    const p = this.core.player, S = p.seat, v = S.v, st = p.state, A = this.body.act; let c = this.clip; if (A?.name) { A.name = ''; for (const k of ['qo', 'qv', 'po', 'pv', 'go', 'gv']) A[k].fill(0); this.body.fall = this.body.hard = 0; } /* put into the car out of a jump (R): the jump ends here, or she would come back to its place for a moment when she gets out */ let t = 0, mode = st === 'exit' ? 'out' : S.t < this.inEnd && (st === 'enter' || this.mode === 'in') /* driving already and never seen getting in: the start of the film setting, sit() */ ? 'in' : 'drive';
    if (mode !== this.mode) { this.mode = mode; this.held = false; this.down[0] = this.down[1] = mode === 'in'; this.plain = mode !== 'drive' && !this.fits(p, S); if (mode === 'drive') { this.take(1); this.right = 0; } c = this.clip; this.go = -1; }
    if (mode === 'in' && !this.plain && this.go < 0) { const y = this.yaw(v), W = this.body.walker, N = this.spot(v, 1); if (S.t > this.room || Math.abs(wrap(W.yaw - y)) < .42 && Math.hypot(p.x + N.x - W.x, p.z + N.z - W.z) < .17) { this.go = this.room; S.t = this.room + this.skip; this.from = S.t - dt; this.#start(v, dt); } else { this.body.aim = y; this.body.near = N; this.door(v, Math.min(1, Math.max(this.open(v), this.swing || 0) + dt / .7)); return false; } } this.body.aim = null; this.body.near = null; this.look = null;
    t = mode === 'out' ? Math.min(c.seconds, S.t * this.rate) : mode === 'in' ? this.warp((S.t - Math.max(0, this.go)) * this.rateIn / c.free) : 0; if (this.plain) t = mode === 'out' ? (S.t > this.core.vehicles.times.out.stand * .7 ? c.seconds : 0) : S.t > this.core.vehicles.times.in.seated * .6 ? 0 : c.seconds; this.t = t; if (mode === 'out' && !this.plain && t >= STANDS + .3) return false;      // both boots are down: from here on she stands by herself, breathes and looks round, although the core still holds her
    c.sample(t, this.p, this.q, this.g); this.door(v, this.plain ? 0 : Math.max(c.at(c.swing, 1, t), mode === 'in' && t > c.door.open ? this.swing || 0 : 0)); if (this.side < 0 && !this.plain) this.p[0] += .73 * (1 - smooth(mode === 'out' ? S.t / .45 : t / .9));
    const G = this.her.group; if (mode === 'out' && t > Math.min(c.down.l, c.down.r) - .05) { if (!this.held) { this.held = true; this.at.copy(v.thing.position); this.turn.copy(v.thing.quaternion); } } else { this.at.copy(v.thing.position); this.turn.copy(v.thing.quaternion); }
    G.position.copy(this.at); G.quaternion.copy(this.turn);
    if (this.plain && t > 0) { G.position.copy(p.position); const y = p.yaw - c.end[2] * Math.PI / 180, s = Math.sin(y), k = Math.cos(y); G.position.x -= c.end[0] * k + c.end[1] * s; G.position.z -= c.end[1] * k - c.end[0] * s; G.quaternion.set(0, Math.sin(y / 2), 0, Math.cos(y / 2)); }
    if (mode === 'in' && !this.plain) { const k = 1 - smooth((S.t - this.from) / .36); START.on = k > 0; if (k > 0) { this.#bones(); for (let s = 0; s < 2; s++) { const b = B.leg[s] + 2; for (let a = 0; a < 3; a++) START.c[s * 3 + a] = this.wp[b * 3 + a]; for (let a = 0; a < 4; a++) START.u[s * 4 + a] = this.wq[b * 4 + a]; } const on = .12 * (1 - Math.exp((this.from - S.t) / .12)); for (let a = 0; a < 3; a++) this.p[a] += (START.p[a] + START.v[a] * on) * k; for (let b = 1; b < 25; b++) { for (let a = 0; a < 3; a++) V[a] = START.w[b * 3 + a] * on; exp(Q, 0, V, 0); mul(Q, 4, Q, 0, START.q, b * 4); lerp(this.q, b * 4, this.q, b * 4, Q, 4, k); } } }
    if (!this.plain && mode !== 'drive') this.p[1] += (this.off[0] + this.off[1]) / 2 * smooth((t - 2) / 1.2);       // the car rides a little lower or higher than its own floor line
    const hold = this.plain ? 0 : mode === 'drive' ? 1 : mode === 'out' ? 1 - smooth(t / .3) : 1 - smooth((t - .05) / .4); this.#ride(dt, v, mode === 'drive' ? 1 : hold); this.#feet(t, v); if (hold > 0) { const late = mode === 'out' && this.side > 0 ? 1 - smooth((t - .6) / .35) : hold; this.#wheel(v, hold, late); } const { bones, q } = this; bones[1].position.set(this.p[0], this.p[1], this.p[2]); for (let i = 1; i < 25; i++) { const k = i * 4; bones[i].quaternion.set(q[k], q[k + 1], q[k + 2], q[k + 3]); } const g = this.g; for (let i = 0; i < 30; i++) this.fingers[i].quaternion.set(g[i * 4], g[i * 4 + 1], g[i * 4 + 2], g[i * 4 + 3]); this.relax = 1; this.her.solve();
    { const T = this.clip, a = Math.min(T.seconds, t + (mode === 'in' ? -.12 : .12)); this.gaze = [clamp((T.at(T.head, 2, a) - T.at(T.head, 2, t)) * 1.4, -28, 28), clamp((T.at(T.head, 2, a, 1) - T.at(T.head, 2, t, 1)) * 1.4, -18, 18)]; } return true;
  }
  // sitting: her back gives way in bends and when braking, her head looks into the bend and stays level
  #ride(dt, v, k) {
    const R = this.sway, acc = clamp((v.speed - this.speed) / dt, -14, 14); this.speed = v.speed; const side = clamp(v.speed * (v.pose?.turn || 0), -12, 12), steer = v.wheels?.[0]?.steer || 0; R.side.to(side, .09, dt); R.long.to(acc, .11, dt); R.look.to(clamp(steer * .55 + (v.pose?.turn || 0) * .22, -.42, .42), .13, dt); this.shake += dt * (3 + Math.abs(v.speed) * .5); if (k <= 0) return;
    const n = Math.min(1, Math.abs(v.speed) / 30) * .0035, a = this.shake, roll = R.side.x * .0085 * k, nod = (-R.long.x * .0075 + n * (Math.sin(a * 5.1) + Math.sin(a * 8.3 + 1))) * k, look = R.look.x * k, q = this.q, add = (b, x, y, z) => { axis(Q, 0, 0, 1, 0, y); axis(Q, 4, 1, 0, 0, x); mul(Q, 8, Q, 0, Q, 4); axis(Q, 0, 0, 0, 1, z); mul(Q, 4, Q, 0, Q, 8); mul(q, b * 4, Q, 4, q, b * 4); norm(q, b * 4); };
    add(B.spine[1], nod * .5, look * .05, roll * .5); add(B.spine[2], nod * .5, look * .08, roll * .5); add(B.neck[0], -nod * .3, look * .25, -roll * .35); add(B.neck[1], -nod * .3, look * .3, -roll * .35); add(B.head, -nod * .3, look * .35, -roll * .25);
  }
  // hands go round with the wheel (src/car/cabin.js turns it 5 times the front wheels). kl, kr: how firmly each still holds
  #wheel(v, kl, kr) {
    const c = this.leftClip, L = this.body.lib, { wp, wq, q } = this, f = clamp((v.wheels?.[0]?.steer || 0) * 5, -1.15, 1.15); if (!this.grip) { const p = new Float64Array(3), h = new Float64Array(100), g = new Float64Array(120), P = this.p, K = this.q; c.sample(0, p, h, g); this.p = p; this.q = h; this.#bones(); this.p = P; this.q = K; this.grip = [0, 1].map(s => { const b = B.arm[s] + 3; return [...wp.slice(b * 3, b * 3 + 3), ...wq.slice(b * 4, b * 4 + 4)]; }); }
    this.#bones(); axis(Q, 0, 0, .3907, -.9205, f); const C = [.365, .652, .28];
    for (let s = 0; s < 2; s++) {
      const k = s ? kr : kl; if (k <= 0) continue; const G = this.grip[s], a = B.arm[s], H = (a + 1) * 3, K = H + 3, A = H + 6; for (let i = 0; i < 3; i++) V[i] = G[i] - C[i]; rot(V, 0, Q, 0, V, 0); const X = mix(wp[A], V[0] + C[0], k) - wp[H], Y = mix(wp[A + 1], V[1] + C[1], k) - wp[H + 1], Z = mix(wp[A + 2], V[2] + C[2], k) - wp[H + 2]; mul(Q, 4, Q, 0, G, 3); lerp(wq, (a + 3) * 4, wq, (a + 3) * 4, Q, 4, k); this.#limb(H, X, Y, Z, L.arm[0], L.arm[1], (a + 1) * 4, a * 4, q);
    }
  }
  // which way she stands beside the open door
  yaw(v) { return this.core.vehicles.yawOf(v) + this.clip.end[2] * Math.PI / 180; }
  // from the walker's pose into the clip: hips, back and arms slide over, a boot stays where it stands until it lifts
  #start(v, dt) {
    const W0 = this.body.walker, c = this.clip, h = v.thing.position, q = v.thing.quaternion, L = this.body.lib; Q[12] = -q.x; Q[13] = -q.y; Q[14] = -q.z; Q[15] = q.w; const local = (b, o) => { V[0] = W0.wp[b * 3] - h.x; V[1] = W0.wp[b * 3 + 1] - h.y; V[2] = W0.wp[b * 3 + 2] - h.z; rot(o, 0, Q, 12, V, 0); return o; };
    c.sample(STANDS, this.p, this.q, this.g); local(1, V); for (let a = 0; a < 3; a++) START.p[a] = V[a] - this.p[a]; START.q.set(W0.out.q); mul(START.q, 4, Q, 12, W0.wq, 4); this.#bones(); for (let s = 0; s < 2; s++) { const b = B.leg[s] + 2; local(b, V); for (let a = 0; a < 3; a++) START.f[s * 3 + a] = V[a]; mul(START.t, s * 4, Q, 12, W0.wq, b * 4); } void L;
    // how she was moving in the last picture, seen from the car: without it she stood dead still for one picture
    const now = this.body.pose, old = this.body.last[1], turn = (o, i, p) => { Q[0] = 0; Q[1] = Math.sin(p.yaw / 2); Q[2] = 0; Q[3] = Math.cos(p.yaw / 2); mul(o, i, Q, 0, p.q, 4); return o; }, n = 1 / Math.max(dt, 1e-3); START.w.fill(0); START.v.fill(0); if (!now.q || Math.hypot(now.x - old.x, now.z - old.z) > .3) return;
    for (let b = 1; b < 25; b++) { if (b > 1) off(Q, 0, now.q, b * 4, old.q, b * 4); else { turn(Q, 4, now); turn(Q, 8, old); off(Q, 0, Q, 4, Q, 8); } log(V, 0, Q, 0); if (b === 1) rot(V, 0, Q, 12, V, 0); for (let a = 0; a < 3; a++) START.w[b * 3 + a] = clamp(V[a] * n, -6, 6); }
    const hip = (p, o) => { Q[0] = 0; Q[1] = Math.sin(p.yaw / 2); Q[2] = 0; Q[3] = Math.cos(p.yaw / 2); rot(V, o, Q, 0, p.p, 0); V[o] += p.x; V[o + 1] += p.y; V[o + 2] += p.z; }; hip(now, 0); hip(old, 3); for (let a = 0; a < 3; a++) V[a] = clamp((V[a] - V[3 + a]) * n, -1.5, 1.5); rot(START.v, 0, Q, 12, V, 0);
  }
  #bones() { const L = this.body.lib, { wp, wq, q } = this; wp[0] = wp[1] = wp[2] = 0; wq[0] = wq[1] = wq[2] = 0; wq[3] = 1; for (let b = 1; b < 25; b++) { const p = PARENT[b], i = b * 3; if (b === 1) { wp[3] = this.p[0]; wp[4] = this.p[1]; wp[5] = this.p[2]; for (let a = 4; a < 8; a++) wq[a] = q[a]; continue; } rot(wp, i, wq, p * 4, L.lp, i); for (let a = 0; a < 3; a++) wp[i + a] += wp[p * 3 + a]; mul(wq, b * 4, wq, p * 4, q, b * 4); } }
  // boots outside the car stand on the real ground, not on the car's floor line
  #feet(t, v) {
    const L = this.body.lib, { wp, wq } = this, c = this.clip, G = this.her.group; this.#bones();
    for (let s = 0; s < 2; s++) {
      const on = s ? c.down.r : c.down.l, k = smooth((t - on + .22) / .22), h = B.leg[s], a = (h + 2) * 3, e = this.mode === 'in' && !this.plain ? smooth((t - c.lift[s][0]) / c.lift[s][1]) : 0; const own = this.mode === 'in' && !this.plain && START.on, C = START.c, i = s * 3; if (this.mode === 'drive' || k <= 0 && e <= 0 && !own) { this.off[s] = 0; this.down[s] &&= this.mode === 'in'; continue; }
      rot(V, 0, wq, (h + 3) * 4, L.sole[s].tread_b, 0); W.set(wp[a + 3] + V[0], 0, wp[a + 5] + V[2]).applyQuaternion(G.quaternion).add(G.position); if (!this.body.ground(W.x, W.y + .5, W.z, 1.3, HIT)) continue; const d = clamp(HIT.y - W.y, -.12, .12) * k; this.off[s] = d;
      if (this.mode === 'out' && t >= on && !this.down[s]) { this.down[s] = true; const e = this.core, w = e.world.waterAt?.(W.x, HIT.y + .4, W.z), deep = w > HIT.y ? w - HIT.y : 0; e.events.emit('foot_down', W.x, HIT.y, W.z, s ? .35 : .5, deep > .01 ? 'water' : e.player.wet(), 'her', s ? 'right' : 'left', .8, deep); }
      if (own) for (let n = 0; n < 4; n++) wq[(h + 2) * 4 + n] = START.u[s * 4 + n]; if (e > 0) lerp(wq, (h + 2) * 4, wq, (h + 2) * 4, START.t, s * 4, e); if (Math.abs(d) > 5e-4 || e > 0 || own) { const at = n => (own ? C[i + n] : wp[a + n]) + (n === 1 ? d : 0); this.#leg(h, mix(at(0), START.f[i], e) - wp[a], mix(at(1), START.f[i + 1], e) - wp[a + 1], mix(at(2), START.f[i + 2], e) - wp[a + 2], L); }
      // no part of the sole under the ground while it lifts
      if (e > 0) { this.#bones(); const S = L.sole[s]; let low = 1; rot(V, 3, wq, (h + 2) * 4, L.lp, a + 3); for (const [n, o, x] of SOLE) { rot(V, 6, wq, (h + 2 + o) * 4, S[n], 0); low = Math.min(low, wp[a + 1] + V[7] + x * V[4]); } low -= HIT.y - W.y; if (low < 0) this.#leg(h, 0, -low, 0, L); }
    }
  }
  // ankle moved by dx, d, dz, the knee bends in its own plane, the boot keeps its turn
  #leg(h, dx, d, dz, L) { const { wp } = this, H = h * 3, A = H + 6; this.#limb(H, wp[A] + dx - wp[H], wp[A + 1] + d - wp[H + 1], wp[A + 2] + dz - wp[H + 2], L.leg[0], L.leg[1], h * 4, 4, this.q); }
  // two bones from joint H to a place X, Y, Z away from it. They bend in the plane they are in. o: place of the upper bone's turn, up: its parent's, the third bone keeps the turn it has in wq
  #limb(H, X, Y, Z, l1, l2, o, up, q) {
    const { wp, wq } = this, K = H + 3, A = H + 6, u = (i, j, o) => { const x = wp[j] - wp[i], y = wp[j + 1] - wp[i + 1], z = wp[j + 2] - wp[i + 2], n = 1 / Math.hypot(x, y, z); V[o] = x * n; V[o + 1] = y * n; V[o + 2] = z * n; }; u(H, K, 0); u(K, A, 3); u(H, A, 6);
    const D = Math.min(Math.hypot(X, Y, Z), (l1 + l2) * .999), n = 1 / Math.hypot(X, Y, Z), x = X * n, y = Y * n, z = Z * n; arc(Q, 12, V[6], V[7], V[8], x, y, z); rot(V, 0, Q, 12, V, 0); rot(V, 3, Q, 12, V, 3); let e = V[0] * x + V[1] * y + V[2] * z, bx = V[0] - x * e, by = V[1] - y * e, bz = V[2] - z * e; const m = 1 / (Math.hypot(bx, by, bz) || 1); bx *= m; by *= m; bz *= m;
    const ca = clamp((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), -1, 1), sa = Math.sqrt(1 - ca * ca), kx = (x * ca + bx * sa) * l1, ky = (y * ca + by * sa) * l1, kz = (z * ca + bz * sa) * l1; const ex = x * D - kx, ey = y * D - ky, ez = z * D - kz, l = 1 / Math.hypot(ex, ey, ez);
    for (const [k, a, tx, ty, tz] of [[o, 0, kx / l1, ky / l1, kz / l1], [o + 4, 3, ex * l, ey * l, ez * l]]) { mul(Q, 8, Q, 12, wq, k); arc(Q, 4, V[a], V[a + 1], V[a + 2], tx, ty, tz); mul(R, 0, Q, 4, Q, 8); for (let i = 0; i < 4; i++) wq[k + i] = R[i]; }
    for (let i = 0; i < 3; i++) { const b = o + i * 4; rel(q, b, wq, up, wq, b); norm(q, b); up = b; }
  }
  // out of the car: the walker goes on from this very pose, the capsule stands where she stands
  leave() {
    const p = this.core.player, c = this.clip, G = this.her.group, a = c.end[2] * Math.PI / 180, plain = this.plain; this.mode = ''; W.set(c.end[0], 0, c.end[1]).applyQuaternion(G.quaternion).add(G.position); const yaw = 2 * Math.atan2(G.quaternion.y, G.quaternion.w) + a, m = p.mover, w = this.core.vehicles; const early = p.state === 'exit' && p.seat; this.handed = early || null; const v = early ? early.v : w.leaving?.v; this.away = v && !plain ? { v, t: 0, side: this.side } : null; if (plain && v) this.core.events.emit('door_shut', ...w.world(v, [.95, .7, -.2]), .8, 'metal', v.name);
    if (early && !plain) { this.hx = W.x - p.position.x; this.hz = W.z - p.position.z; this.hyaw = yaw; this.#stay(p); } else if (!plain && Math.hypot(W.x - m.x, W.z - m.z) < .6) { if (m.fits('stand', W.x, m.y, W.z)) m.place(W.x, m.y - .015, W.z, yaw); else m.place(m.x, m.y, m.z, yaw); } else return false;
    // her hips stay where they are in the world, the car's tilt too: on a banked road her head used to jump 14 cm aside. She rights herself while the pose of standing comes
    const floor = W.y + (this.off[0] + this.off[1]) / 2, q = this.q, P = this.p, g = G.quaternion; Q[8] = g.x; Q[9] = g.y; Q[10] = g.z; Q[11] = g.w; Q[0] = 0; Q[1] = Math.sin(-yaw / 2); Q[2] = 0; Q[3] = Math.cos(-yaw / 2); rot(V, 0, Q, 8, P, 0); V[0] += G.position.x - W.x; V[1] += G.position.y - floor; V[2] += G.position.z - W.z; rot(V, 0, Q, 0, V, 0); mul(Q, 12, Q, 0, Q, 8); mul(Q, 4, Q, 12, q, 4); for (let i = 0; i < 4; i++) q[4 + i] = Q[4 + i]; const F = this.body.walker.feet; F.reset(floor); this.body.quiet = 8; this.body.walker.from(q, V, W.x, floor, W.z, yaw, this.body.walker.like(q), .25, this.#turning()); this.body.walker.slack = early ? .1 : Math.hypot(W.x - m.x, W.z - m.z) + .02; return true;
  }
  #stay(p) { this.body.aim = this.hyaw; const N = this.near ||= { x: 0, z: 0 }; N.x = this.hx; N.z = this.hz; this.body.near = N; void p; }
  // how fast the clip was turning her when she left it
  #turning() { const c = this.clip, t = this.t, a = TWO.q, s = TWO.s, h = 1 / 30; c.sample(t - h, TWO.p, a, TWO.g); c.sample(t, TWO.p2, TWO.b, TWO.g); for (let i = 1; i < 25; i++) { if (i === 1) { s.q[3] = s.q[4] = s.q[5] = 0; continue; } off(Q, 0, TWO.b, i * 4, a, i * 4); log(s.q, i * 3, Q, 0); for (let e = 0; e < 3; e++) s.q[i * 3 + e] *= this.rate / h; } s.p.fill(0); return s; }
  // every picture, also on foot: the door she left open, the door that opens while she comes, soft fingers
  always(dt) {
    const p = this.core.player, S = p.seat;
    // she already stands by herself, the core lets go of her now: her capsule comes to where she stands
    if (this.handed) { const W0 = this.body.walker, m = p.mover; if (p.state === 'exit' && S === this.handed) this.#stay(p); else { this.handed = null; if (p.state === 'foot' || p.state === 'wade') { const d = Math.hypot(W0.x - m.x, W0.z - m.z); if (d < .6 && m.fits('stand', W0.x, m.y, W0.z)) m.place(W0.x, m.y - .015, W0.z, W0.yaw); else { m.place(m.x, m.y, m.z, W0.yaw); W0.slack = d + .02; } } } }
    if (p.state === 'enter' && S && !S.t && (S.door === this.mine || S.door.across)) {
      const v = S.v, D = S.door.at, sd = Math.sign(D[0]), cv = this.core.vehicles; if (this.away) { if (this.away.side !== sd) this.shut(this.away, 0); this.away = null; } this.take(sd);
      if (!S.clear) { S.clear = true; const q = p.mover, [x, z] = cv.local(v, q.x + q.vx * .2, q.z + q.vz * .2) /* where she is once she has turned round: she may still be running away */; if (S.way.length === 1 && Math.abs(z - D[2]) > .7 && x * sd < 1.5) S.way = [[sd * 1.62, 0, z], [sd * 1.5, 0, D[2] + Math.sign(z - D[2]) * .35], D]; const W = S.way, one = W.length === 1 || W.length === 3 && W[2] === D && Math.abs(z - D[2]) > .7 && x * sd < 1.5 && x * sd > .9, e = (one ? z > D[2] + .3 && (x * sd < 3 || z > .6) : W[W.length - 2][2] > D[2] + .3) ? cv.edge(v, sd) : null; if (e) { S.way = [...(one ? [] : W.slice(0, -1)), [e[0], 0, e[2] + .25], [e[0] - .1 * sd, 0, e[2] - .4], D]; S.wait -= 1; } }     // wide of the corner of the car, from the front round the edge of the door that opens for her
      if (S.wait > 3.3 && S.i < S.way.length - 1) S.i = S.way.length - 1;                             // something is in her way: the core lets her in after 4 s
      // behind the door's edge first: there she is out of its way while it swings open, from there two steps back to the seat. She comes round the open door from the front? Then straight in
      if (!S.pull) { S.pull = true; const W = S.way, [x, z] = cv.local(v, p.mover.x, p.mover.z), open = this.open(v) > .8; if (W[W.length - 1] === D && !(open && Math.hypot(x - D[0], z - D[2]) < 1.1) && (W.length < 2 || W[W.length - 2][2] < D[2] + .2 && W[W.length - 2][0] * sd < 1.9) && z < 1.2) S.way = [...W.slice(0, -1).filter(w => w[2] < -.9 || W.length > 2), PULL.map((n, i) => i ? n : n * sd), D]; S.fast = this.film ? 1.25 : 1.6; }
      const w = cv.world(v, D), d = Math.hypot(w[0] - p.x, w[2] - p.z), last = S.i === S.way.length - 1; let left = Math.hypot(cv.world(v, S.way[S.i])[0] - p.x, cv.world(v, S.way[S.i])[2] - p.z); for (let i = S.i + 1; i < S.way.length; i++) left += Math.hypot(S.way[i][0] - S.way[i - 1][0], S.way[i][2] - S.way[i - 1][2]);
      const now = this.open(v), wait = !last && now < .7 && S.i === S.way.length - 2 && S.wait < 3; S.most = wait ? Math.max(0, (Math.hypot(cv.world(v, S.way[S.i])[0] - p.x, cv.world(v, S.way[S.i])[2] - p.z) - .34) * 3) : S.fast + Math.max(0, left - 1.7) * 1.4;      // from a run down to a walk two metres before the door
      if (d < 4.2 && (now > .8 || !this.inWay(v, sd, p))) this.door(v, Math.min(1, now + dt / .7)); this.swing = this.open(v); S.last = last; if (last && d < .85 || d < .3) this.body.aim = this.yaw(v); const k = last ? smooth((.75 - d) / .6) : 0; this.body.near = k > 0 ? this.spot(v, k) : null; this.lookAt(v, sd, d); this.body.look = d < 4 ? this.look : null;
    } else { this.look = this.body.look = null; if (!S || p.state === 'drive') { this.body.aim = null; this.body.near = null; } }
    // she walked out of its way: the door falls shut behind her, and has speed when it meets the frame
    const A = this.away; if (A) { if (this.clear(A, p)) A.t += dt; const u = clamp((A.t - .12) / 1.05, 0, 1); this.shut(A, 1 - u ** 1.8); if (u >= 1 || A.v.driver && !this.handed) this.away = null; }
    const W = this.handed ? null : this.away; this.core.vehicles.firm(W?.v, W?.side, W ? W.side < 0 ? this.right : W.v.door : 0);      // until then it stands there, for her and for the camera. Not before the core has let go of her: the camera's turning point still lies in the door, it would jump into her for one picture
    this.tell(p);
  }
  // the place her body goes to while the capsule waits beside the car: right in front of the seat
  spot(v, k) { const a = this.core.vehicles.world(v, [this.clip.end[0], 0, this.clip.end[1]]), p = this.core.player, N = this.near ||= { x: 0, z: 0 }; N.x = (a[0] - p.x) * k; N.z = (a[2] - p.z) * k; return N; }
  // she stands where the door still has to swing through: it waits
  inWay(v, sd, p) { const [x, z] = this.core.vehicles.local(v, p.mover.x, p.mover.z), X = x * sd - .835, Z = z - .7, r = Math.hypot(X, Z), a = Math.atan2(X, -Z) * 57.3, now = this.open(v) * 66; return r < 1.46 && a > now - 14 && a < 66 + 16; }
  // eyes on the handle while she comes, on the seat when she turns her back to it
  lookAt(v, sd, d) { const a = this.core.vehicles.world(v, d > .6 ? [.95 * sd, .72, -.42] : [.35 * sd, .55, -.35]), L = this.look ||= new Float64Array(3); L[0] = a[0]; L[1] = a[1]; L[2] = a[2]; }
  // out of the way of the closing door: it reaches 1.26 m from its hinge (.86, .7) and swings backwards
  clear(A, p) { const [x, z] = this.core.vehicles.local(A.v, p.mover.x, p.mover.z), X = x * A.side - .86, Z = z - .7; return Math.hypot(X, Z) > 1.52 || Z > .3 - X * .6 || X < -.1; }
  // door_open when a door starts to move, door_shut in the picture in which it meets the frame. Getting out: the core sends door_open with her hand
  tell(p) {
    const v = this.car; if (!v) return; const D = this.was ||= [0, 0]; for (let s = 0; s < 2; s++) { const x = (s ? this.right : v.door) || 0, a = D[s]; D[s] = x; if (x > 0 === a > 0) continue; const w = this.core.vehicles.world(v, [s ? -.95 : .95, .7, -.2]), e = this.core.events;
      if (x > 0) { if (p.state !== 'exit') { e.emit('hand_on', w[0], w[1], w[2], .3, 'paint', v.name); e.emit('door_open', w[0], w[1], w[2], .5, 'metal', v.name); } } else e.emit('door_shut', w[0], w[1], w[2], .8, 'metal', v.name); }
  }
  shut(A, x) { if (A.side < 0) this.right = x; else A.v.door = x; }
  // on foot her fingers keep the easy shape the clip ends with
  soft() { if (this.relax === 2) return; this.relax = 2; const c = this.clip, i = (c.frames - 1) * 120, g = this.g; for (let b = 0; b < 30; b++) this.fingers[b].quaternion.set(c.fin[i + b * 4], c.fin[i + b * 4 + 1], c.fin[i + b * 4 + 2], c.fin[i + b * 4 + 3]).normalize(); }
}
const TWO = { p: new Float64Array(3), p2: new Float64Array(3), q: new Float64Array(100), b: new Float64Array(100), g: new Float64Array(120), s: { q: new Float64Array(75), p: new Float64Array(3) } };
const R = new Float64Array(4), START = { p: new Float64Array(3), q: new Float64Array(100), f: new Float64Array(6), t: new Float64Array(8), w: new Float64Array(75), v: new Float64Array(3), on: false, c: new Float64Array(6), u: new Float64Array(8) };
