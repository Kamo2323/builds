// Where a sound comes from, and what the world around it sounds like. The synth does the rest.
import { Synth } from './synth.js';
import { T } from '../core/env.js';
import { FALLS } from '../world/water.js';
import { guard } from '../core/guard.js';
const NAMES = ['step', 'jump', 'slide', 'land', 'shot', 'charge', 'anchor', 'reload', 'impact', 'hit', 'hurt', 'fan', 'seaHit', 'slam', 'lock', 'lockBreak', 'door', 'finale', 'levi', 'stilt', 'voice', 'bed', 'drip', 'music', 'start'];
export class Sound {
  constructor(G) { this.G = G; this.e = null; this.log = null; this.nd = 0; this.mt = 0; this.z = 'The Ledge'; this.f = 0; this.vol = 1; this.bus = Object.fromEntries(NAMES.map(n => [n, (...a) => { this.log?.push([+T.value.toFixed(4), n, a]); try { this.e?.[n](...a); } catch (e) { guard.tell('sound ' + n, e); } }])); for (const n of ['step', 'jump', 'slide', 'land', 'charge', 'anchor', 'reload', 'hurt', 'door', 'finale', 'voice']) this[n] = this.bus[n]; }
  // made while the game loads, because the two echo rooms take a moment. 30 ms of buffer instead of 10: the game keeps the processor busy, and a late sound thread is heard as crackle
  // A browser that gives no sound at all leaves a silent game, never a broken one
  make() { try { this.build(); } catch (e) { guard.tell('no sound', e); this.e = this.ctx = this.end = null; } }
  build() {
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return; try { this.ctx?.close?.()?.catch?.(() => {}); } catch {} try { this.ctx = new C({ latencyHint: .03, sampleRate: 48000 }); } catch { this.ctx = new C(); }
    const c = this.ctx; this.end = c.createGain(); this.end.gain.value = this.vol; this.end.connect(c.destination); this.ear = c.createAnalyser(); this.ear.fftSize = 256; this.end.connect(this.ear); this.e = new Synth(c, this.end); this.e.start(); this.was = c.currentTime; this.ct = 0;
    if (!this.keys) { this.keys = true; for (const k of ['pointerdown', 'keydown']) addEventListener(k, () => { if (this.G.game?.play && !this.G.paused) this.wake(); }); }
  }
  unlock() { if (!this.ctx || this.ctx.state === 'closed') this.make(); this.wake(); } wake() { try { if (this.ctx && this.ctx.state !== 'running') this.ctx.resume()?.catch?.(() => {}); } catch {} } rest() { try { if (this.ctx?.state === 'running') this.ctx.suspend()?.catch?.(() => {}); } catch {} } // Safari has one more state, interrupted, for a phone call or a lost headset. It ends with resume like the others
  volume(v) { this.vol = v; if (this.end) this.end.gain.setTargetAtTime(v, this.ctx.currentTime, .02); }
  // once a second: is the sound still alive? One broken number in a filter would silence everything for good, and a headset that is unplugged can stop the clock
  check(dt) { if (!this.ctx || (this.ct += dt) < 1) return; this.ct = 0; const c = this.ctx, a = this.buf ||= new Float32Array(256); if (c.state !== 'running') return this.wake(); this.ear.getFloatTimeDomainData(a); if (a.some(v => !Number.isFinite(v)) || c.currentTime === this.was) { this.again = (this.again || 0) + 1; if (this.again < 6) { this.make(); this.wake(); } return; } this.was = c.currentTime; }
  at(p, ref = 7) { const c = this.G.cam.matrixWorld.elements, dx = p.x - c[12], dy = p.y - c[13], dz = p.z - c[14], d = Math.hypot(dx, dy, dz) || 1, r = (dx * c[0] + dy * c[1] + dz * c[2]) / d; return { pan: +(r * .85).toFixed(3), g: +Math.min(1.2, ref / (ref + Math.max(0, d - 2))).toFixed(3), lp: Math.round(18000 / (1 + d / 42)), wet: +Math.min(1, .12 + d / 70).toFixed(3) }; }
  start() { this.bus.start(); } shot() { this.bus.shot(+(this.G.gun.ammo / 24).toFixed(3)); } impact(p, w) { this.bus.impact(this.at(p), w); } hit(p, h) { this.bus.hit(this.at(p), !!h); } fan(k, p, run, id) { this.bus.fan(this.at(p, k === 'step' ? 5 : 11), k, 1 + ((id * 37) % 7 - 3) * .05, run || 0); } seaHit(s) { this.bus.seaHit(this.at({ x: s.x, y: s.y1, z: s.z }, 60)); } slam(p) { this.bus.slam(this.at(p, 22)); } lock(p, h) { this.bus.lock(this.at(p, 20), h); } lockBreak(p) { this.bus.lockBreak(this.at(p, 40)); } levi(p, k) { this.bus.levi(this.at(p, 120), k); } stilt(p) { this.bus.stilt(this.at(p, 40)); }
  zone(z) { this.z = z; }
  update(dt, G) {
    if (!this.e && !this.log) return; this.check(dt); const z = G.cam.position.z, x = G.cam.position.x; const alive = G.mobs?.alive || 0; this.f += ((alive ? 1 : 0) - this.f) * Math.min(1, dt * (alive ? 2.2 : .5)); this.nd -= dt; if (this.nd < 0) { this.nd = .05 + G.rand() * .34; const wet = z < -60 && z > -245 ? .16 : z < -400 && z > -508 ? .10 : .04; this.bus.drip(+(G.rand() * 1.6 - .8).toFixed(2), +(wet * (.3 + G.rand())).toFixed(3)); }
    this.mt -= dt; if (this.mt > 0) return; this.mt = .12; let river = 0; for (const [fx, fz, , r] of FALLS) river = Math.max(river, 1 / (1 + (Math.hypot(x - fx, z - fz) / (r * 4.5)) ** 2)); const k = (a, b, c, d) => Math.min(1, Math.max(0, (a - z) / (a - b || 1))) * Math.min(1, Math.max(0, (z - d) / (c - d || 1))), o = { sea: z > -60 ? .55 : z > -510 ? .34 : .18, wind: .05 + .10 * k(60, 20, -30, -70) + .06 * k(-250, -290, -320, -380), leaves: .055 * k(-50, -80, -220, -250) + .03 * k(-325, -345, -390, -410), river: river * .42 + (G.game?.fin > 1 ? .25 : 0), deep: .50 * k(-395, -430, -500, -512), still: .30 * (z < -556 ? 1 : 0), hall: z < -511 && z > -553 ? .9 : z < -553 ? .35 : z < -250 && z > -330 ? .25 : 0 }; for (const n in o) o[n] = +o[n].toFixed(3); this.bus.bed(o); this.bus.music({ zone: this.z, fight: +this.f.toFixed(2), fin: +Math.max(0, G.game?.fin ?? 0).toFixed(2) });
  }
}
