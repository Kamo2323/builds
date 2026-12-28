// The game core: one clock, one physics world, one input table, one player, one camera, one event list. How to use it: docs/core.md
//   import { create as gameCore } from '../core/index.js';   const core = await ctx.add(gameCore, { spawn: { at: [0, 0, 0], yaw: 0 } });
import { Events } from './events.js'; import { Input, BIT, ACTIONS, BINDINGS, newCommand } from './input.js'; import { createWorld, H, LAYER, ASK } from './world.js'; import { Player } from './player.js'; import { Camera } from './camera.js'; import { Places, Zones } from './places.js'; import { Vehicles } from './vehicles.js'; import { Recorder } from './record.js'; import { Mover } from './mover.js'; import { smooth } from './springs.js';
export { H, LAYER, ASK, BIT, ACTIONS, BINDINGS, Mover, Recorder }; export { STATES } from './states.js'; export { TYPES, SURFACES } from './events.js'; export { VIEWS } from './camera.js'; export { TIMES } from './vehicles.js'; export { boxCar } from './boxcar.js';
const WHEN = ['tick', 'step', 'after', 'frame', 'state', 'pause', 'reset'];

export class Core {
  constructor({ world, events, camera, spawn }) {
    this.name = 'core'; this.time = 0; this.steps = 0; this.alpha = 1; this.left = 0; this.paused = false; this.scale = 1; this.slowing = null; this.fresh = false; this.fns = Object.fromEntries(WHEN.map(w => [w, []])); this.stats = { ms: 0, physics: 0, player: 0, camera: 0, steps: 0 };
    this.events = events; events.clock = this; this.world = world; this.input = new Input(); this.command = newCommand(); this.use = new Places(this); this.zones = new Zones(); this.ladders = []; this.vehicles = new Vehicles(this); this.spawn = spawn || { at: [0, 0, 0], yaw: 0 }; this.player = new Player(this, this.spawn); this.camera = new Camera(this, camera); this.camera.turn(this.spawn.yaw); this.record = new Recorder(this);
    this.switches = {};
  }
  // core.on('tick', fn)   60 a second, before she moves. Decide things here.          fn(command)
  // core.on('step', fn)   120 a second, before the physics. Forces and moving floors.  fn(H)
  // core.on('after', fn)  120 a second, after the physics.                             fn(H)
  // core.on('frame', fn)  once per picture, everything is already between two steps.   fn(dt, alpha)
  // core.on('state', fn)  she changed what she is doing.                               fn(player)
  // core.on('pause', fn)  fn(true or false).   core.on('reset', fn)  back to the start.
  on(when, fn) { const l = this.fns[when]; if (!l) throw new Error(`core: "${when}" is not one of ${WHEN.join(', ')}`); l.push(fn); return () => { const i = l.indexOf(fn); if (i >= 0) l.splice(i, 1); }; }
  tell(when, a, b) { const l = this.fns[when]; for (let i = 0; i < l.length; i++) try { l[i](a, b); } catch (x) { if (!this.fault) throw x; this.fault('core ' + when, x); } }      // fault(what, error): set by the game, so that one part's mistake does not stop her, the car and the camera
  held(action) { return !!(this.command.held & BIT[action]); }
  pressed(action) { return !!(this.command.down & BIT[action]); }

  pause(on = true) { if (on === this.paused) return; this.paused = on; this.input.release(); this.input.enabled = !on; if (on) this.input.unlock(); this.tell('pause', on); }
  // Slow motion for everything: core.slow(.3, .8) runs at 30 % for 0.8 real seconds, then glides back.
  slow(scale, seconds, back = .25) { this.slowing = { scale, left: seconds, back, t: 0 }; }
  reset() { const s = this.spawn; this.player.place(s.at[0], s.at[1], s.at[2], s.yaw); this.left = 0; this.input.release(); this.input.setContext('foot'); this.player.wish.speed = 0; Object.assign(this.player, { effort: 0, walking: false, jumpAsked: 0, canJump: 0, stuck: 0, stun: 0, depth: 0 }); Object.assign(this.player.step, { phase: 0, side: 'left', up: true }); this.camera.turn(s.yaw); this.camera.cut(); this.tell('reset'); }

  // dt: real seconds since the last picture. Any size: 1/60 in play, 1/3840 when filming 64 pictures into one.
  update(dt) {
    const t0 = performance.now(), cam = this.camera, inp = this.input, rec = this.record; inp.poll(dt); if (inp.wantPause) { inp.wantPause = false; if (!this.paused) this.pause(true); } this.world.work();
    if (this.paused) { inp.dx = inp.dy = 0; cam.draw(this.alpha); this.tell('frame', 0, this.alpha); return; }
    inp.fovScale = cam.camera.fov < 44 ? cam.camera.fov / 46 : 1; if (!rec.film) cam.look(inp.dx, inp.dy); inp.dx = inp.dy = 0; cam.yaw = cam.b[6] + cam.offYaw; cam.pitch = cam.b[7] + cam.offPitch;
    if (this.slowing) { const s = this.slowing; if (s.left > 0) { s.left -= dt; this.scale = s.scale; } else { s.t += dt; this.scale = s.scale + (1 - s.scale) * smooth(s.t / s.back); if (s.t >= s.back) { this.scale = 1; this.slowing = null; } } }
    this.left += Math.min(dt, .1) * this.scale; let n = 0; const s = this.stats; s.physics = s.player = s.camera = 0; while (this.left >= H - 1e-9) { this.left -= H; if (n < 12) this.step(); n++; if (rec.last && !(this.steps & 1)) { rec.last = false; rec.end(); } }
    const a = this.alpha = Math.min(1, Math.max(0, this.left / H)); if (rec.film) rec.angles(((this.steps & 1 ? 0 : 1) + a) / 2);
    this.world.draw(a); for (const m of this.world.movers) m.draw(a); for (const v of this.vehicles.list) v.draw?.(a); cam.draw(a); s.steps = n; s.ms = performance.now() - t0; this.tell('frame', dt * this.scale, a);
  }
  // Exactly 1/120 of a second. Order: hands, wishes, forces, physics, people, camera.
  step() {
    const w = this.world, p = this.player, c = this.command, r = this.record, s = this.stats; this.fresh = !(this.steps & 1); const t0 = performance.now();
    if (this.fresh) { if (r.film) r.next(c); else { this.input.sample(c, this.camera.yaw, this.camera.pitch); c.yaw = Math.fround(this.camera.steer(c)); c.pitch = Math.fround(c.pitch); c.mx = Math.fround(c.mx); c.my = Math.fround(c.my); c.throttle = Math.fround(c.throttle); c.brake = Math.fround(c.brake); c.steer = Math.fround(c.steer); if (r.on) r.put(c); } this.use.think(p); p.think(c); this.zones.think(p); this.tell('tick', c); }
    p.drive(H); this.vehicles.drive(H); this.tell('step', H); const t1 = performance.now();
    w.step(); const t2 = performance.now(); this.vehicles.follow(p); for (let i = 0; i < w.movers.length; i++) w.movers[i].step(); for (const v of this.vehicles.list) v.after?.(H); p.settle(H); this.time += H; this.steps++; this.tell('after', H); const t3 = performance.now(); if (r.film) r.angles(this.fresh ? .5 : 1); this.camera.step(H); const t4 = performance.now();
    s.physics += t2 - t1; s.player += t1 - t0 + t3 - t2; s.camera += t4 - t3;
  }
  dispose() { this.input.dispose(); this.world.dispose(); }
}
export async function createCore(o = {}) { const events = new Events({ time: 0 }), world = await createWorld({ events, wasm: o.wasm, maxBodies: o.maxBodies }); return new Core({ world, events, camera: o.camera, spawn: o.spawn }); }

// The game part. Adds itself to ctx as ctx.core, so every part that is added later can use it.
export async function create(ctx, o = {}) {
  const core = await createCore({ ...o, camera: ctx.camera }), look = ctx.look; ctx.core = core;
  ctx.look = (...v) => { core.camera.enabled = false; look(...v); };                     // tools/shot.mjs takes the camera away by hand
  if (o.input !== false) core.input.attach(ctx.renderer.domElement, () => core.pause(true)); return core;
}
