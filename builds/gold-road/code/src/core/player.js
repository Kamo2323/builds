// The one state machine for her. What the states are and who may follow whom: states.js. Who moves her bones reads `state`, `mode`, `blend`, `mover` and `future()`.
import { STATES, blendFor } from './states.js'; import { BIT } from './input.js'; import { Mover } from './mover.js'; import { H, ASK, LAYER } from './world.js'; import { clamp, mix, wrap, turnTo, near } from './springs.js'; import { feel, along, newClimb } from './climb.js';
export const WIND = .15;       // a hop on the spot: so long her knees bend before she is off (src/movement/body.js)
export const SPEED = { walk: 1.35, jog: 3, sprint: 5.35, aim: 1.5, fight: 3, crawl: 1.1, squeeze: .7, swim: 1.05, swimFast: 1.7 };
export const DEEP = { wade: .25, dry: .2, slow: 1.1, swim: 1.2, stand: 1.05, float: 1.22 };       // metres of water, from research/water.md and her-movement.md
// How a person of 52 kg gets going, turns and stops. go, stop: seconds until half of the way to the wished speed is done, `back` times that when she turns right round. Her boots pull at most `pull` + `more` x (change of speed that is still asked for) m/s2.
// face: how soon she looks where she wants to go, standing and at a sprint. slack: so far (m) her body may stand from the capsule before that comes after her, `rope` x the rest m/s, at most `turn` with a key held, `creep` without
export const FEEL = { go: .23, stop: .17, pull: 9, more: 1, back: 1.25, face: [.11, .16], slack: .06, rope: 10, creep: .7, turn: 2 };
const JUMP = 3.1, T = 1 / 60;                                                                       // 0.49 m high
// fastest she gets in water of that depth (metres, m/s), jog and with Shift: ankles nothing, knees a trot, from the hips on she wades
const WET = [[.1, 3, 5.4], [.3, 2.6, 3.9], [.45, 2.05, 2.75], [.62, 1.25, 1.6], [.8, 1.1, 1.4], [1.2, .95, 1.2]];
const wet = (d, i) => { let a = WET[0]; if (d <= a[0]) return 99; for (const b of WET) { if (d < b[0]) return mix(a[i], b[i], (d - a[0]) / (b[0] - a[0])); a = b; } return a[i]; };
const out = { x: 0, y: 0, z: 0, yaw: 0 };

export class Player {
  constructor(core, { at = [0, 0, 0], yaw = 0 } = {}) {
    this.core = core; this.mover = new Mover(core.world, { name: 'her', at, yaw, layer: LAYER.HER }); this.position = this.mover.position; this.velocity = this.mover.velocity;
    this.state = 'foot'; this.before = 'foot'; this.since = 0; this.blend = { from: 'foot', half: 0, time: 0 }; this.mode = 'ground'; this.data = null;
    this.gait = 'stand'; this.speed = 0; this.depth = 0; this.level = -Infinity; this.effort = 0; this.wish = { x: 0, z: 0, speed: 0 }; this.v = { x: 0, z: 0, ax: 0, az: 0 }; this.half = FEEL.go; this.trail = { x: 0, z: 0, at: 0 };       /* her body minus the capsule, written by src/movement/body.js */
    this.walking = false; this.flow = { x: 0, z: 0 }; this.has = { pistol: false, weapon: '' }; this.target = null; this.climb = newClimb(); this.canJump = 0; this.jumpAsked = 0; this.wind = 0; this.stuck = 0; this.against = 0; this.runup = 0; this.slideT = 0; this.downFor = 0; this.lead = null; this.stun = 0;
    this.ownSteps = false; this.step = { phase: 0, side: 'left', up: true, length: .6 };                 // stand-in for real foot contacts, off when part 13 sets ownSteps = true
    this.climbPath = null; this.onDodge = null; this.vehicle = null; this.ladder = null; this.start = { at: [...at], yaw }; this.safe = Array.from({ length: 4 }, () => [at[0], at[1], at[2], yaw]); this.safeN = 0; this.safeT = 0; this.floorLimit = -40; this.c = null;
  }
  get yaw() { return this.mover.drawYaw; }
  get x() { return this.mover.x; } get y() { return this.mover.y; } get z() { return this.mover.z; }

  // Change of state. Returns false if that step is not in the table, so ask before you play a clip.
  can(to) { return to === this.state || STATES[this.state].to.includes(to); }
  go(to, data = null) {
    if (!STATES[to]) throw new Error(`player: "${to}" is not a state. States: ${Object.keys(STATES).join(', ')}`); if (to === this.state) { this.data = data ?? this.data; return true; } if (!this.can(to)) return false;
    const from = this.state, m = this.mover; Object.assign(this.blend, blendFor(from, to)); this.blend.from = from; this.before = from; this.state = to; this.since = this.core.time; this.data = data; this.lead = null; this.wind = 0;
    const led = to === 'scene' || to === 'climb'; if (to !== 'drive' && to !== 'enter' && to !== 'exit') m.hold(led); m.swim = to === 'swim'; if (to !== 'foot' && to !== 'wade' && to !== 'down' && (this.mode === 'slide' || this.mode === 'crawl')) m.setShape('stand', .4);
    if (to === 'swim') { if (m.vy < -1.5) this.core.events.emit('splash', m.x, this.level, m.z, -m.vy / 8, 'water', 'her', '', -m.vy, this.depth); this.mode = 'swim'; m.setShape('swim', .3); } else if (from === 'swim' && !led) { m.vy = 0; m.setShape('stand', .3); this.mode = 'ground'; } else if (led) this.mode = to === 'scene' ? 'led' : 'path'; else if (to === 'down') { m.setShape('low', .1); this.mode = 'down'; } else if (this.mode === 'path' || this.mode === 'led' || this.mode === 'down') { this.mode = 'ground'; if (!m.setShape('stand', .1)) this.mode = 'crawl'; }
    this.core.tell('state', this); return true;
  }
  // Where she belongs when nothing special is on: foot, wade or swim.
  home() { return this.depth > DEEP.swim ? 'swim' : this.depth >= DEEP.wade ? 'wade' : 'foot'; }
  goHome() { return this.go(this.home()); }
  place(x, y, z, yaw = this.mover.yaw) { const m = this.mover; if (this.vehicle) this.core.vehicles.drop(this); m.setShape('stand', 9); m.hold(false); m.swim = false; m.place(x, y, z, yaw); this.state = 'foot'; this.mode = 'ground'; Object.assign(this.v, { x: 0, z: 0, ax: 0, az: 0 }); this.lead = null; this.core.camera?.cut(); }
  rescue() { if (this.vehicle) return this.core.vehicles.rescue(this.vehicle); const s = this.safe[(this.safeN + 1) & 3]; this.place(s[0], s[1] + .05, s[2], s[3]); }
  // A broken number in her place or speed: everything that could carry it on is set anew
  #mend() { for (const o of [this.v, this.wish, this.mover, this]) for (const k in o) if (Number.isNaN(o[k])) o[k] = 0; if (this.vehicle) { this.core.vehicles.rescue(this.vehicle); return; } this.rescue(); this.effort = this.depth = this.stun = 0; this.core.camera?.mend?.(); }
  // Knocked over. dx, dz: which way she flies (metres a second), seconds: how long she stays down unless part 14b says go('foot') itself.
  knock(dx, dz, seconds = 1.7) { if (this.state === 'drive' || !this.can('down')) return false; this.go('down'); this.downFor = seconds; this.v.x = dx; this.v.z = dz; this.v.ax = this.v.az = 0; const m = this.mover; this.core.events.emit('body_fall', m.x, m.y + .3, m.z, Math.hypot(dx, dz) / 6 + .3, this.wet(), 'her', '', 0, this.depth); return true; }
  // Fight helper: slides her to a spot in `time` seconds, walls still count, never faster than her sprint. Returns the time it will really take.
  glide(x, z, yaw = null, time = .2) { const m = this.mover, d = Math.hypot(x - m.x, z - m.z); time = Math.max(time, d / SPEED.sprint, H * 2); this.lead = { x, z, yaw, left: time }; return time; }
  wet() { return this.depth > .06 ? 'water' : this.mover.surface; }

  // ---- 60 times a second: what the keys mean right now ----
  think(c) {
    this.c = c; const m = this.mover, d = c.down, core = this.core, s = Math.sin(c.yaw), k = Math.cos(c.yaw), l = Math.min(1, Math.hypot(c.mx, c.my)), w = this.wish; w.x = s * c.my - k * c.mx; w.z = k * c.my + s * c.mx; w.speed = l; if (l > .05 && (this.state === 'foot' || this.state === 'wade')) core.vehicles.round(m, w);
    if (d & BIT.jump) this.jumpAsked = .15; else this.jumpAsked -= T; if (d & BIT.walk) this.walking = !this.walking; this.#water(); this.canJump = m.grounded ? .1 : this.canJump - T; if (this.stun > 0) this.stun -= T;
    const st = this.state, run = this.gait === 'sprint' ? 1 : this.gait === 'jog' ? .45 : 0; this.effort = near(this.effort, run, run > this.effort ? 11 : 16, T);
    if (st === 'foot' || st === 'wade') {
      const home = this.home(); if (home !== st && (m.grounded || home === 'swim')) { if (st === 'wade' && home === 'foot' && this.depth > DEEP.dry) { /* stay, so it never flickers */ } else this.go(home); }
      if (d & BIT.use && this.mode !== 'slide' && core.use.press(this)) return;
      if (c.held & BIT.aim && this.has.pistol && this.mode === 'ground' && this.go('aim')) return;
      this.#ladders(); this.#leap(false); this.#crouch(c);
    } else if (st === 'swim') { if (this.depth < DEEP.stand && this.floorHeight > -1e8) { m.put(m.x, this.floorHeight + .01, m.z); m.ease -= this.floorHeight + .01 - m.b[1]; this.go(this.home()); } else this.#leap(true); this.#ladders(); }
    else if (st === 'fight') { if (this.depth > DEEP.swim) this.go('swim'); else if (d & BIT.jump && !this.lead) { this.jumpAsked = 0; const x = l > .1 ? w.x / l : -Math.sin(m.yaw), z = l > .1 ? w.z / l : -Math.cos(m.yaw); if (!this.onDodge?.(x, z)) this.glide(m.x + x * 1.6, m.z + z * 1.6, null, .34); } else if (c.held & BIT.aim && this.has.pistol) this.go('aim'); else if (d & BIT.use) core.use.press(this); }
    else if (st === 'aim') { if (this.depth > DEEP.swim) this.go('swim'); else if (!(c.held & BIT.aim)) this.before === 'fight' ? this.go('fight') : this.goHome(); }
    else if (st === 'down') { this.downFor -= T; if (this.downFor <= 0 && m.grounded || this.depth > DEEP.swim) this.before === 'fight' && this.depth < DEEP.swim ? this.go('fight') : this.goHome(); }
    else if (st === 'climb' && this.climb.ladder) { if (d & BIT.jump) { const n = this.climb; this.go('foot'); this.v.x = n.nx * 1.8; this.v.z = n.nz * 1.8; this.jumpAsked = 0; this.mode = 'air'; } }
    if (m.grounded && !m.floor && (st === 'foot' || st === 'wade') && this.depth < .6 && (this.safeT += T) > .5) { this.safeT = 0; const q = this.safe[this.safeN = this.safeN + 1 & 3]; q[0] = m.x; q[1] = m.y; q[2] = m.z; q[3] = m.yaw; }
    if (!Number.isFinite(m.x + m.y + m.z + m.vx + m.vy + m.vz + m.yaw + this.v.x + this.v.z)) this.#mend(); else if (m.y < this.floorLimit && !this.vehicle) this.rescue();
  }
  #water() { const m = this.mover, w = this.core.world, y = w.waterAt(m.x, m.y + .4, m.z); this.level = y; this.flow.x = w.flow.x; this.flow.z = w.flow.z; if (y === -Infinity || y < m.y) { this.depth = 0; return; } if (m.grounded) { this.depth = y - m.y; this.floorHeight = m.y; } else { const h = w.ray(m.x, Math.max(y, m.y + .5), m.z, 0, -8, 0, ASK.GROUND); this.floorHeight = h ? h.y : -1e9; const floor = h ? y - h.y : 9; this.depth = this.state === 'swim' || y - m.y > .9 ? floor : Math.min(floor, y - m.y); } }
  // Space: over what is in front of her, else a jump.
  #leap(water) {
    if (this.wind > 0) { const m = this.mover; if ((this.wind -= T) > 0) return; this.wind = 0; if (m.grounded && this.mode === 'ground') this.#off(Math.sin(m.yaw), Math.cos(m.yaw)); return; }
    if (this.jumpAsked <= 0) { if (!water && this.mode === 'air' && this.wish.speed > .5) this.#grab(); return; } const m = this.mover, w = this.wish; if (this.mode === 'slide' || this.mode === 'crawl' || this.mode === 'squeeze' || this.stun > 0) return;
    const x = w.speed > .2 ? w.x / w.speed : Math.sin(m.yaw), z = w.speed > .2 ? w.z / w.speed : Math.cos(m.yaw), v = Math.hypot(m.vx, m.vz);
    if ((m.grounded || water) && feel(this, x, z, this.#near(x, z), this.climb, water ? this.level - 1.05 : m.y)) { const c = this.climb, d = Math.hypot(c.x - m.x, c.z - m.z), off = m.radius + .42 + v * .1; if (d > off && !water && (this.runup += T) < .7) { this.jumpAsked = .1; return; } this.runup = 0; this.jumpAsked = 0; this.#begin(); return; } this.runup = 0;
    if (water || this.canJump <= 0) return; this.jumpAsked = 0; if (m.grounded && w.speed <= .2 && v < .6 && this.depth < .5) { this.wind = WIND; return; } this.#off(x, z);
  }
  #off(X, Z) { const m = this.mover, w = this.wish, v = Math.hypot(m.vx, m.vz), x = w.speed > .2 ? w.x / w.speed : X, z = w.speed > .2 ? w.z / w.speed : Z;
    this.canJump = 0; const deep = clamp(this.depth / 1.1, 0, 1); m.jump(JUMP * (1 - .55 * deep)); this.mode = 'air'; if (w.speed > .2) { const s = Math.max(v, 1.6); if (v < 1.6) { this.v.x = x * s; this.v.z = z * s; } } this.core.events.emit('jump', m.x, m.y, m.z, .4 + v * .08, this.wet(), 'her', '', v, this.depth);
  }
  // As far ahead as her legs take her within .36 s, however she runs now: from a short run-up she finds the wall as soon as at full speed.
  #near(x, z) { const m = this.mover; this.future(SOON, AHEAD); return Math.max(.6, .5 + (AHEAD[0] - m.x) * x + (AHEAD[1] - m.z) * z); }
  #grab() { const m = this.mover; if (m.vy > 1 || m.vy < -5) return; const w = this.wish; if (feel(this, w.x / w.speed, w.z / w.speed, .22, this.climb) && this.climb.rise > .5 && this.climb.kind !== 'hurdle') this.#begin(); }
  #begin() { const c = this.climb; if (this.climbTime) c.time = this.climbTime(c) || c.time; this.go('climb', c); }
  #ladders() { const m = this.mover, w = this.wish; if (this.mode === 'air' && m.vy > .5) return; for (const L of this.core.ladders) { if (m.y < L.bottom - .6 || m.y > L.top + .3) continue; const X = L.x - m.x, Z = L.z - m.z, s = Math.sin(L.yaw), k = Math.cos(L.yaw), ahead = X * s + Z * k, side = Math.abs(X * k - Z * s); if (side > .35) continue; const top = m.y > L.top - .4; if (!top && ahead > -.1 && ahead < m.radius + .28 && w.x * s + w.z * k > .5 || top && ahead < 0 && ahead > -.75 && w.x * s + w.z * k < -.5) { const c = this.climb; Object.assign(c, { kind: 'ladder', ladder: L, nx: -s, nz: -k, yaw: L.yaw, surface: L.surface || 'metal', t: 0, sx: m.x, sy: m.y, sz: m.z, syaw: m.yaw, y: clamp(m.y, L.bottom, L.top - .9), rung: 0 }); this.go('climb', c); return; } } }
  // C: slide from a run, else keep low while held. Under something low she stays down until there is room.
  #crouch(c) {
    const m = this.mover, v = Math.hypot(m.vx, m.vz); if (this.mode === 'ground' && c.down & BIT.slide && m.grounded && this.depth < .3) { if (v > 4) { if (m.setShape('low')) { this.mode = 'slide'; this.slideT = 0; const k = Math.min(1.12, 6.4 / v); this.v.x *= k; this.v.z *= k; this.v.ax = this.v.az = 0; this.core.events.emit('slide', m.x, m.y, m.z, v / 6, this.wet(), 'her', '', v, this.depth); } } else if (m.setShape('low')) this.mode = 'crawl'; }
    else if (this.mode === 'slide') { this.slideT += T; if (v < 1.7 || this.slideT > 1.6 || !m.grounded && m.air > .12 || this.slideT > .35 && c.down & (BIT.jump | BIT.slide)) this.mode = m.setShape('stand') ? 'ground' : 'crawl'; }
    else if (this.mode === 'crawl' && !(c.held & BIT.slide) && m.setShape('stand')) this.mode = 'ground';
    // A narrow gap: pushing into it for a moment turns her sideways.
    else if (this.mode === 'ground' && this.wish.speed > .5 && m.grounded) { this.stuck = m.blocked > .8 ? this.stuck + T : 0; if (this.stuck > .1) { this.stuck = 0; const x = this.wish.x / this.wish.speed, z = this.wish.z / this.wish.speed, y = m.y + .02; for (const s of [0, .1, -.1]) { const X = m.x - z * s, Z = m.z + x * s; if (!m.fits('stand', X + x * .4, y, Z + z * .4) && m.fits('slim', X + x * .25, y, Z + z * .25) && m.fits('slim', X + x * .5, y, Z + z * .5) && m.setShape('slim')) { this.mode = 'squeeze'; this.gap = { x, z }; break; } } } }
    else if (this.mode === 'squeeze' && m.setShape('stand', .005)) this.mode = 'ground';
  }

  // For parts that lead her on foot (to the car door, to a gate): speed over the ground, call it every step. Same springs, same walls.
  walk(gx, gz, h, yaw = null) { const v = this.v, m = this.mover, s = Math.hypot(gx, gz); this.#chase(v, gx, gz, .14, h, 17); m.wx = v.x; m.wz = v.z; this.gait = s < .1 ? 'stand' : s < 1.8 ? 'walk' : 'jog'; if (yaw !== null) m.yaw = turnTo(m.yaw, yaw, .1, h); else if (s > .2) m.yaw = turnTo(m.yaw, Math.atan2(gx, gz), .1, h); }
  // ---- 120 times a second: move ----
  drive(h) {
    const st = this.state, m = this.mover, w = this.wish, v = this.v; if (st === 'enter' || st === 'drive' || st === 'exit') { this.core.vehicles.step(this, h); if (this.vehicle) { this.speed = Math.abs(this.vehicle.speed || 0); this.gait = 'stand'; } return; } if (st === 'climb') { this.#climbing(h); return; } if (st === 'scene') { this.speed = 0; this.gait = 'stand'; return; }
    let gx = 0, gz = 0; const sprint = this.c && this.c.held & BIT.sprint; this.gait = w.speed <= .05 ? 'stand' : this.mode === 'squeeze' || this.mode === 'crawl' ? 'walk' : sprint && w.speed > .5 && st !== 'aim' ? 'sprint' : this.walking || w.speed < .55 || st === 'aim' ? 'walk' : 'jog';
    const top = this.#pace(), half = this.half; if (w.speed > .05) { gx = w.x / w.speed * top; gz = w.z / w.speed * top; } if (this.stun > 0) { gx *= .15; gz *= .15; }
    if (this.mode === 'slide') { const s = Math.hypot(v.x, v.z), wet = this.depth > .02 ? 2.2 : 3; let ax = 0, az = 0; if (m.grounded) { ax = m.nx * 9.8; az = m.nz * 9.8; } v.ax = v.az = 0; const n = Math.max(0, s - wet * h); if (s > .01) { const side = w.speed > .1 ? (w.x * -v.z + w.z * v.x) / s : 0, turn = side * .9 * h, cs = Math.cos(turn), sn = Math.sin(turn), X = v.x / s, Z = v.z / s; v.x = (X * cs - Z * sn) * n; v.z = (Z * cs + X * sn) * n; } v.x += ax * h; v.z += az * h; }
    else if (st === 'down') { const s = Math.hypot(v.x, v.z), n = Math.max(0, s - (m.grounded ? 7 : 0) * h); if (s > 0) { v.x *= n / s; v.z *= n / s; } v.ax = v.az = 0; }
    else if (this.lead) { const L = this.lead; if (L.left > H * .5) { v.x = (L.x - m.x) / L.left; v.z = (L.z - m.z) / L.left; const s = Math.hypot(v.x, v.z); if (s > SPEED.sprint * 1.15) { v.x *= SPEED.sprint * 1.15 / s; v.z *= SPEED.sprint * 1.15 / s; } v.ax = v.az = 0; if (L.yaw !== null) m.yaw += wrap(L.yaw - m.yaw) * Math.min(1, h / L.left); L.left -= h; } else this.lead = null; }
    else if (!m.grounded && st !== 'swim' && m.air > .05) { const s = Math.hypot(v.x, v.z), lim = Math.max(s, 1.8); if (w.speed > .1) { v.x += w.x * 3.2 * h; v.z += w.z * 3.2 * h; const n = Math.hypot(v.x, v.z); if (n > lim) { v.x *= lim / n; v.z *= lim / n; } } v.ax = v.az = 0; }
    else this.#chase(v, gx, gz, half, h);
    m.wx = v.x; m.wz = v.z;
    // Her body cannot be dragged: where it stands further off than a little slack (a start, a stop, a turn, stairs), the capsule comes to it. At rest it creeps under her, so her boots stay where they are.
    if ((st === 'foot' || st === 'wade') && this.mode === 'ground' && m.grounded && !this.lead) { const t = this.trail, d = Math.hypot(t.x, t.z), far = d - FEEL.slack; if (far > 0 && this.core.time - t.at < .15 /* no pictures, no body: a ride that is played through quickly */) { const s = Math.min(FEEL.rope * far, Math.max(.5 * Math.hypot(v.x, v.z), w.speed > .05 ? FEEL.turn : FEEL.creep)) / d; m.wx += t.x * s; m.wz += t.z * s; } }
    // Facing: where she goes. In a fight at the target, aiming where the camera looks.
    if (this.mode === 'squeeze') m.yaw = turnTo(m.yaw, Math.atan2(this.gap.x, this.gap.z) + Math.PI / 2, .09, h); else if (st === 'aim') m.yaw = turnTo(m.yaw, this.c.yaw, .06, h); else if (st === 'fight' && this.target && !this.lead) m.yaw = turnTo(m.yaw, Math.atan2(this.target.x - m.x, this.target.z - m.z), .07, h); else if (!this.lead && st !== 'down' && w.speed > .1 && (this.mode === 'ground' || this.mode === 'crawl' || st === 'swim')) m.yaw = turnTo(m.yaw, Math.atan2(w.x, w.z), st === 'swim' ? .22 : mix(FEEL.face[0], FEEL.face[1], clamp(Math.hypot(v.x, v.z) / SPEED.sprint, 0, 1)), h); else if (this.mode === 'air' && Math.hypot(v.x, v.z) > 1) m.yaw = turnTo(m.yaw, Math.atan2(v.x, v.z), .3, h);
    if (st === 'swim') { const f = this.flow, bob = Math.sin(this.core.time * 1.9) * .018, up = (this.level - DEEP.float + bob - m.y) * 26 - m.vy * (4.5 + Math.abs(m.vy) * 1.6); m.vy += clamp(up, -30, 30) * h; m.wx += f.x; m.wz += f.z; if ((this.step.phase += (.35 + Math.hypot(v.x, v.z) * .45) * h) > 1) { this.step.phase -= 1; if (w.speed > .1) this.core.events.emit('stroke', m.x, this.level, m.z, .3 + .3 * (this.gait === 'sprint'), 'water', 'her', '', 0, this.depth); } }
    else if (this.depth > .3) { const f = this.flow, q = clamp(this.depth / 1.6, 0, .7); m.wx += f.x * q; m.wz += f.z * q; }
  }
  // How fast the legs carry her as she goes now, and in this.half how soon she gets there.
  #pace() {
    const w = this.wish, st = this.state, m = this.mover, g = this.gait; this.half = w.speed > .05 ? FEEL.go : FEEL.stop; if (st === 'swim') this.half = .4; if (w.speed <= .05) { if (this.depth > .1 && st !== 'swim') this.half = mix(FEEL.stop, .3, clamp(this.depth - .1, 0, 1)); return 0; }
    if (st === 'swim') return g === 'sprint' ? SPEED.swimFast : SPEED.swim * w.speed; let top = st === 'aim' ? SPEED.aim : g === 'sprint' ? SPEED.sprint : g === 'jog' ? (st === 'fight' ? SPEED.fight : SPEED.jog) * w.speed : SPEED.walk * Math.min(1, w.speed / .5);
    if (this.mode === 'crawl') top = Math.min(top, SPEED.crawl); if (this.mode === 'squeeze') top = Math.min(top, SPEED.squeeze); if (this.depth > .1) { top = Math.min(top * (g === 'walk' ? mix(1, .7, clamp((this.depth - .1) / .7, 0, 1)) : 1), wet(this.depth, g === 'sprint' ? 2 : 1)); this.half = mix(FEEL.go, .34, clamp(this.depth - .1, 0, 1)); }
    // Uphill costs speed. Down a slope she brakes a little.
    if (m.grounded && (m.ny < .985 || Math.abs(m.climb) > .1)) { const up = m.ny < .985 ? -(m.nx * w.x + m.nz * w.z) / w.speed / m.ny : clamp(m.climb, -1, 1); /* stairs */ top *= up > 0 ? 1 / (1 + up * .8) : 1 / (1 - up * .25); } return top;
  }
  // Speed follows the wish on a critical spring, but never pulls harder than her boots can.
  #chase(v, gx, gz, half, h, grip = FEEL.pull + FEEL.more * Math.hypot(v.x - gx, v.z - gz)) { { const a = Math.hypot(v.x, v.z), b = Math.hypot(gx, gz); if (a > .5 && b > .5) half *= 1 + (FEEL.back - 1) * clamp(.5 - .5 * (v.x * gx + v.z * gz) / a / b, 0, 1) * clamp(a / 2, 0, 1); }
    const y = 2 * Math.LN2 / half, e = Math.exp(-y * h), j0 = v.x - gx, j1 = v.ax + j0 * y, k0 = v.z - gz, k1 = v.az + k0 * y; let nx = e * (j0 + j1 * h) + gx, nz = e * (k0 + k1 * h) + gz, ax = e * (v.ax - j1 * y * h), az = e * (v.az - k1 * y * h); const dx = nx - v.x, dz = nz - v.z, d = Math.hypot(dx, dz), lim = grip * h; if (d > lim) { nx = v.x + dx / d * lim; nz = v.z + dz / d * lim; const a = Math.hypot(ax, az), q = a > grip ? grip / a : 1; ax *= q; az *= q; } v.x = nx; v.z = nz; v.ax = ax; v.az = az; }
  // Right after the physics: walls take speed away, landings, steps, water.
  settle(h) {
    const m = this.mover, v = this.v, st = this.state, ev = this.core.events; this.speed = Math.hypot(m.vx, m.vz); if (m.held) return;
    // Held up by something that is not a step: after a blink the push into it fades, so she does not run on the spot. A little push stays, for steps, gaps and boxes.
    this.against = m.wall.on && m.blocked > .55 && !(m.wall.thing && !m.wall.thing.body.IsKinematic()) ? this.against + h : Math.min(0, this.against + h); if (m.y - (this.lastY ?? m.y) > .004) this.against = -.3; this.lastY = m.y; if (this.against > .05) { const into = v.x * m.wall.nx + v.z * m.wall.nz + .8; if (into < 0) { v.x -= m.wall.nx * into; v.z -= m.wall.nz * into; const a = v.ax * m.wall.nx + v.az * m.wall.nz; if (a < 0) { v.ax -= m.wall.nx * a; v.az -= m.wall.nz * a; } } }
    if (m.struck.speed > 2.6 && m.struck.thing.layer === LAYER.CAR && st !== 'down') this.knock(m.struck.nx * m.struck.speed * .9, m.struck.nz * m.struck.speed * .9);
    if (this.mode === 'ground' && !m.grounded && m.air > .1) this.mode = 'air';
    if (m.landed > 0) { const f = m.landed; if (this.mode === 'air' || f > 1.5) { if (f > 1.2 && this.mode !== 'down') { ev.emit('land', m.x, m.y, m.z, f / 9, this.wet(), 'her', '', f, this.depth); if (this.depth > .05) ev.emit('splash', m.x, this.level, m.z, f / 9, 'water', 'her', '', f, this.depth); this.stun = f > 5.6 ? .34 : f > 4 ? .12 : 0; if (f > 8.6 && this.depth < .5 && st !== 'down') this.knock(m.vx * .6, m.vz * .6, 1.5); } if (this.mode === 'air') this.mode = 'ground'; } }
    if (!m.grounded && st !== 'swim' && this.level - m.y > .95 && this.level > -1e8 && this.depth > DEEP.swim && st !== 'scene') { const f = -m.vy; if (this.go('swim')) m.vy = -f * .75; }
    if (!this.ownSteps) this.#steps(h);
  }
  #steps(h) {
    const m = this.mover, s = this.step, v = this.speed; if (this.state === 'swim') return; if (!m.grounded || this.mode === 'slide' || this.mode === 'down') { s.up = true; return; } const ev = this.core.events, put = (type, k) => { const a = m.yaw, q = (s.side === 'left' ? .09 : -.09), f = .16 * s.length; ev.emit(type, m.x + Math.cos(a) * q + Math.sin(a) * f, m.y, m.z - Math.sin(a) * q + Math.cos(a) * f, k, this.wet(), 'her', s.side, v, this.depth); };
    if (v < .15) { if (!s.up || s.phase > 0) { if (s.up && s.phase > .3) { put('foot_down', .15); } s.up = false; s.phase = 0; } return; }
    s.length = .36 + .22 * v; const on = v < 2 ? .8 : mix(.7, .42, clamp((v - 2) / 3.6, 0, 1)); s.phase += v * h / s.length; if (!s.up && s.phase > on) { s.up = true; put('foot_up', .2 + v * .06); } if (s.phase >= 1) { s.phase -= 1; s.side = s.side === 'left' ? 'right' : 'left'; s.up = false; put('foot_down', clamp(.16 + v * .12, 0, .85)); }
  }
  #climbing(h) {
    const c = this.climb, m = this.mover, ev = this.core.events; if (c.ladder) { this.#rungs(c, h); return; } c.t += h; if (!c.handed && c.t > c.time * (c.kind === 'vault' ? .3 : .2) && c.kind !== 'hurdle') { c.handed = true; ev.emit('hand_on', c.x, c.y, c.z, .5, c.surface, 'her', 'right'); }
    (this.climbPath || along)(c, m.radius, out); const vx = (out.x - m.x) / h, vz = (out.z - m.z) / h; m.vx = vx; m.vz = vz; m.vy = (out.y - m.y) / h; m.put(out.x, out.y, out.z, out.yaw); this.speed = Math.hypot(vx, vz); if (c.t < c.time) return;
    const f = Math.hypot(c.lx - c.sx, c.lz - c.sz) || 1, s = c.kind === 'hurdle' || c.kind === 'vault' ? f / c.time : c.speed; const X = c.kind === 'hurdle' || c.kind === 'vault' ? (c.lx - c.sx) / f : -c.nx, Z = c.kind === 'hurdle' || c.kind === 'vault' ? (c.lz - c.sz) / f : -c.nz; this.go('foot'); this.v.x = X * s; this.v.z = Z * s; this.v.ax = this.v.az = 0; m.vy = c.drop ? -1.2 : 0; m.grounded = !c.drop; this.mode = m.setShape('stand', .05) ? c.drop ? 'air' : 'ground' : 'crawl'; if (!c.drop) ev.emit('land', m.x, m.y, m.z, .3, this.wet(), 'her', '', 2, this.depth);
  }
  #rungs(c, h) {
    const L = c.ladder, m = this.mover, s = Math.sin(L.yaw), k = Math.cos(L.yaw), d = m.radius + .1, up = this.c ? this.c.my : 0; c.t += h; const u = clamp(c.t / .3, 0, 1); if (u >= 1) { c.y += up * (this.c.held & BIT.sprint ? 1.5 : .95) * h; c.rung += Math.abs(up) * h * .95; if (c.rung > .3) { c.rung -= .3; c.side = c.side === 'left' ? 'right' : 'left'; this.core.events.emit('hand_on', L.x, c.y + 1.4, L.z, .3, c.surface, 'her', c.side); this.core.events.emit('foot_down', L.x, c.y, L.z, .3, c.surface, 'her', c.side); } }
    const e = u * u * (3 - 2 * u); m.put(mix(c.sx, L.x - s * d, e), mix(c.sy, c.y, e), mix(c.sz, L.z - k * d, e), c.syaw + wrap(L.yaw - c.syaw) * e); m.vx = m.vz = 0; m.vy = up; this.speed = 0;
    if (u >= 1 && c.y > L.top - .85 && up > 0) { Object.assign(c, { kind: 'mantle', ladder: null, x: L.x, y: L.top, z: L.z, t: .2, time: .95, handed: true, sx: m.x, sy: m.y, sz: m.z, syaw: m.yaw, lx: L.x + s * (m.radius + .15), ly: L.top, lz: L.z + k * (m.radius + .15), rise: .85, drop: false, speed: .8 }); this.core.tell('state', this); }
    else if (u >= 1 && c.y <= L.bottom && up < 0) { m.put(m.x, L.bottom, m.z); this.go(this.home()); }
  }

  // Where she will be if the keys stay as they are, for motion matching. out: x, z, yaw, speed for each time (seconds). Same springs as the real thing, walls not counted.
  future(times, o) {
    const m = this.mover, q = FUT; q.x = this.v.x; q.z = this.v.z; q.ax = this.v.ax; q.az = this.v.az; let x = m.x, z = m.z, yaw = m.yaw, t = 0; const w = this.wish, h = 1 / 60, top = this.#pace(), half = this.half, gx = w.speed > .05 ? w.x / w.speed * top : 0, gz = w.speed > .05 ? w.z / w.speed * top : 0, face = this.state === 'aim' ? this.c.yaw : this.state === 'fight' && this.target ? Math.atan2(this.target.x - x, this.target.z - z) : w.speed > .1 ? Math.atan2(w.x, w.z) : yaw;
    for (let i = 0; i < times.length; i++) { while (t < times[i] - 1e-6) { this.#chase(q, gx, gz, half, h); x += q.x * h; z += q.z * h; yaw = turnTo(yaw, face, .135, h); t += h; } o[i * 4] = x; o[i * 4 + 1] = z; o[i * 4 + 2] = yaw; o[i * 4 + 3] = Math.hypot(q.x, q.z); } return o;
  }
}
const FUT = { x: 0, z: 0, ax: 0, az: 0 }, SOON = [.36], AHEAD = [0, 0, 0, 0];
