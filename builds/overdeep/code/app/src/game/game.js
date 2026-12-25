// The walk itself: what happens where, the voice of the city, the finale, the title.
import * as THREE from 'three/webgpu';
import { T, U, W, seaAt, mood } from '../core/env.js';
import { Player, input, bindInput, floorAt, pushOut, rayWorld } from './player.js';
import { Gun } from './weapon.js';
import { FX } from './fx.js';
import { FanbackKit, Fanback, Mobs } from './fanback.js';
import { Hud } from './hud.js';
import { locks, anchor, door, LAKE } from '../world/city.js';
import { rain, beadsK } from '../world/water.js';
import { Title } from './title.js';
import { Sound } from './sound.js';
import { guard } from '../core/guard.js';
const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export const seeded = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
// point on the path by z, pushed sideways
export function onPath(z, off = 0) { let i = 0; while (i < W.path.length - 2 && W.path[i + 1][1] > z) i++; const a = W.path[i], b = W.path[i + 1], k = Math.min(1, Math.max(0, (a[1] - z) / (a[1] - b[1] || 1))), dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1; return { x: a[0] + dx * k - dz / l * off, z: a[1] + dz * k + dx / l * off, yaw: Math.atan2(-dx, -dz), w: a[3] }; }
const LINES = { lull: ['Good morning. You are the first visitor in nine hundred years.', 'The Anchor is working perfectly. Something alive is caught in it.'], lock: ['That was a lock. Please do not do that.', 'I must ask you to stop.', 'Oh.'] };
// groups of Fanbacks: z on the path, then [ahead, sideways] for each animal
const PACKS = [
  // the glade: [ahead, sideways, seconds after the first one stands up]
  { z: -131, at: [[4.6, -2.0, 0, 1.22, .3, 6.3], [-6.5, 5.2, 1.9, 1.12, .4], [-11, -2, 3.2, 1.2, .5], [5, 8.2, 5, 1.15, .4], [-13, 4, 6.8, 1.22, .5]], max: 2, trig: 7, say: 'The red plants are harmless. Most of them.' },
  { z: -135, at: [[0, .4, 0, 1.2], [2.2, -4.4, .2, 1.1], [1.4, 4.2, .35, 1.15], [-3, 2.2, .5, 1.25]], max: 3, trig: 2.5, after: 0, wait: 2.5 },
  { z: -163, at: [[0, -5.5], [-4, 5], [-9, -3], [-12, 6]], max: 2 },
  { z: -222, at: [[0, 7], [-5, -7], [-8, 5], [-12, -4]], max: 2 },
  // the meadow: five between the legs, then a big pack that only the sea can stop
  { z: -350, at: [[0, 1.8, 0, 1.25, .05], [-1.6, -3.4, .25, 1.2, .3], [-5, 3.4, 1.0, 1.2, .1], [-6.5, -2.4, 1.9, 1.25, .1], [-15.5, .6, 4.1, 1.28, .1]], max: 3, trig: 10.5 },
  { z: -374, at: [[0, 3.4, 0, 1.2, .9], [-2.4, -3, .15, 1.15, 1.2], [-4, 6.4, .3, 1.2, 1.0], [-5, .6, .4, 1.25, .8], [-6.5, -5.8, .5, 1.15, 1.3], [-8, 3.6, .6, 1.2, 1.1]], max: 3, trig: 16 },
  { z: -432, at: [[0, 6], [-5, -6.5], [-9, 5]], max: 2 },
  { z: -482, at: [[0, -3.0, 0, 1.25, .1], [-3, 3.2, .35, 1.2, .3], [-7.5, -2.4, 1.1, 1.2, .2], [-25, .8, 3.0, 1.28, .05]], max: 3, trig: 11 }];
export class Game {
  static async load(G, later) { const [gun, kit] = await Promise.all([Gun.load().catch(async () => (await import('./stub.js')).rifleStub()), later ? null : FanbackKit.load().catch(e => (console.warn('no fanback', e), null))]); return new Game(G, gun, kit); }
  constructor(G, gunGltf, kit) {
    this.G = G; G.rand = seeded(7); G.player = new Player(G); G.fx = new FX(G); G.gun = new Gun(G, gunGltf); G.mobs = new Mobs(G, kit, kit ? 14 : 0); G.hud = new Hud(document.getElementById('hud')); G.sound = new Sound(G); window.I0 = input; G.test = { locks, rayWorld }; /* for the bot in tools/walk.mjs, which can't import from the hosted build */ G.game = this; this.seen = new Set(); this.play = false; G.play = false; this.t = 0; this.fin = -1; this.kills = 0;
    G.slam = (x, z) => { if (z < -330 && z > -402 && G.levi?.mode === 'idle' && !this.seen.has('dive')) { this.seen.add('dive'); this.diveT = T.value + 2.6; } G.fx.slam(x, z, p => { const n = G.mobs.blast(p, 10.5, 200); if (n) this.once('slam', () => G.hud.say('The sea thanks you for the visit.')); }); }; G.onKill = () => { this.kills++; this.once('kill', () => G.hud.say('Thank you for tidying.')); };
    G.mobs.extra.push((o, d, far) => this.lockRay(o, d, far)); G.tick = dt => this.tick(dt);
    const off = () => {}; for (const [o, k, n, f] of [[G.player, 'step', 'player'], [G.gun, 'step', 'rifle'], [G.mobs, 'step', 'Fanbacks', () => G.mobs.clear()], [G.mobs, 'press', 'bent plants', off], [G.fx, 'update', 'effects', off], [G.hud, 'step', 'signs', off], [G.sound, 'update', 'sound', off], [this, 'direct', 'events'], [this, 'show', 'show', off]]) guard.wrap(o, k, n, f); for (const m of G.mobs.l) alone(m);
    this.back = guard.back; this.reset();
  }
  once(k, f) { if (this.seen.has(k)) return false; this.seen.add(k); f(); return true; }
  reset() {
    const G = this.G; this.seen.clear(); mood.z = null; this.diveT = this.passed = 0; this.guard = null; G.mobs.clear(); G.mobs.always(false); if (G.levi) G.levi.spray.warm = false; if (G.well) G.well.userData.warm = false; G.hud.clear(); this.fin = -1; this.broken = this.kills = 0; G.fx.col.G.visible = false; G.fx.slams.length = 0; U.bulge.value.z = 0; this.play = G.play = false; this.waveT = 0; for (const l of locks) { l.hp.value = 1; l.life = 100; l.fall = 0; if (l.cage) l.cage.visible = true; if (l.core) l.core.visible = true; } anchor.open.value = 0; anchor.pulse.value = 1; door.open = 0; U.tear.value = 0; if (G.city?.lake.up) { G.city.lake.up.value = 0; if (G.city.lake.lift) G.city.lake.lift.visible = false; }
    this.packs = PACKS.map(p => ({ ...p, live: false, m: [] })); G.player.put(2.6, -14.4, -.10, .02); G.player.hp = 100; G.gun.ammo = 24; G.levi?.reset?.(); G.stilts?.reset?.(); if (this.back) this.restore(this.back);
  }
  // Where the player is, for guard.js: it keeps this once a second. Groups that have stood up are left out later, so nobody comes back into the middle of a fight
  place() { const { G, packs } = this, P = G.player, r = v => +v.toFixed(3); if (G.over || this.fin > 23 || P.p.z > -25 || ![P.p.x, P.p.z, P.yaw, P.pitch].every(Number.isFinite)) return null; return { x: r(P.p.x), z: r(P.p.z), yaw: r(P.yaw), pitch: r(P.pitch), hp: Math.round(P.hp), ammo: G.gun.ammo, locks: locks.map(l => Math.max(0, r(l.life))), packs: packs.map(p => p.up ? 1 : 0), seen: [...this.seen], kills: this.kills, set: [input.gain, G.sound?.vol ?? 1] }; }
  restore(b) {
    const G = this.G, P = G.player; P.put(b.x, b.z, b.yaw, b.pitch); P.hp = Math.max(50, b.hp); G.gun.ammo = b.ammo; this.kills = b.kills; for (const k of b.seen) this.seen.add(k); this.packs.forEach((p, i) => { if (b.packs[i]) { p.live = true; p.up = .001; } });
    locks.forEach((l, i) => { l.life = b.locks[i]; l.hp.value = l.life / 100; if (l.life <= 0) { l.fall = 1; this.broken++; if (l.core) l.core.visible = false; } }); if (b.z < -507) door.open = 1; this.waveT = T.value + 7; if (this.broken === 3) this.fin = 0; // the end plays from its first second
  }
  // puts one of everything in front of the camera, so its shader exists before play starts
  plain() { const G = this.G; G.mobs.always(false); if (G.well) G.well.userData.warm = false; if (G.levi) { G.levi.spray.warm = false; G.levi.spray.g.visible = false; } } // only what a player would see, for the picture that measures the card
  show(i) { const G = this.G, P = G.player; G.mobs.always(true); if (G.levi) G.levi.spray.warm = true; if (i === 0) for (let k = 0; k < 2; k++) G.mobs.spawn(P.p.x - 1 + k * 2, P.p.z - 4 - k * 14, 0, 'show'); G.drops.burst({ x: P.p.x, y: P.p.y + 1, z: P.p.z - 4 }, 6, 1, {}, null, G.rand); G.fx.bolts.add(P.p.clone().add(new THREE.Vector3(0, 1, -2)), new THREE.Vector3(0, 0, -1), 30); G.fx.rings.add(P.p.clone().add(new THREE.Vector3(0, 0, -3)), 2, 1, 0); G.fx.col.G.visible = i < 6; G.fx.col.k.value = 1; G.gun.fl.visible = true; G.gun.fire.value = 1; if (G.city?.lake.lift) G.city.lake.lift.visible = i === 7; if (G.well) G.well.userData.warm = i === 7; if (i === 0 || i === 7) G.levi?.play(i ? 'free' : 'ledge'); }
  start() { const G = this.G, b = this.back; this.play = G.play = true; this.t0 = T.value; G.sound?.start(); this.zone = ''; this.back = null; guard.started(); this.waveT = T.value + 7; if (b) { document.getElementById('anew')?.remove(); G.hud.say('Welcome back, engineer.'); return; } G.levi?.play('ledge'); G.hud.say('Good morning, engineer. The Anchor needs you.'); G.hud.say('Follow the white posts to the city of Lull.'); }
  zoneAt(z) { return z > -40 ? 'The Ledge' : z > -238 ? 'The Red Forest' : z > -322 ? 'The Climb' : z > -400 ? 'The Stilt Meadow' : z > -508 ? 'The Deep Shade' : z > -552 ? '' : 'Lull'; }
  tick(dt) {
    const G = this.G, P = G.player; this.t += dt; if (input.script) input.script(this, dt); if (this.play) { const ok = P.whole(); P.step(dt); if (!P.whole() || !ok) guard.tell('player', 'a number broke, back to the last good place'); } G.gun.step(dt); G.mobs.step(dt); G.fx.update(dt); G.stilts?.update(dt); G.mobs.press(); G.levi?.update(dt); if (this.play) this.direct(dt); G.hud.step(dt, G); G.sound?.update(dt, G);
  }
  direct(dt) {
    const G = this.G, P = G.player, z = P.p.z, H = G.hud; const zn = this.zoneAt(z); if (zn && zn !== this.zone) { this.zone = zn; const sub = { 'The Ledge': 'The sea is the sky here. Water falls up.', 'The Red Forest': 'Rain rises out of the moss', 'The Climb': 'The river runs up to the sea', 'The Stilt Meadow': 'They will not hurt you', 'The Deep Shade': 'Ninety metres of water overhead', Lull: 'Population 0' }[zn]; this.once('z' + zn, () => H.place(zn, sub)); G.sound?.zone(zn); }
    // the first one you ever see only leaps across the path in front of you
    if (z < -96.2 && z > -108 && G.mobs.l.length && !this.seen.has('glimpse')) { this.seen.add('glimpse'); const a = onPath(-106.4, 9), b = onPath(-105.2, -9), m = G.mobs.spawn(a.x, a.z, 0, 'cross', { size: 1.25 }); if (m) { m.go = new THREE.Vector3(b.x - a.x, 0, b.z - a.z).normalize(); m.goT = 2.7; m.goJ = .52; m.yaw = Math.atan2(m.go.x, m.go.z); m.v.copy(m.go).multiplyScalar(9); m.sfx('hiss'); } }
    // packs wake when you come close, and call each other
    for (const [i, p] of this.packs.entries()) {
      if (!p.live && G.mobs.l.length && z < p.z + 62 && z > p.z - 40) { p.live = true; G.mobs.max = p.max; p.m = p.at.map(([a, s, , size, wait = p.wait, trig = p.trig || 9.5]) => { const q = onPath(p.z + a, s), v = new THREE.Vector3(q.x, 0, q.z); pushOut(v, .9, floorAt(G, q.x, q.z)); return G.mobs.spawn(v.x, v.z, q.yaw + (G.rand() - .5), 'plant', { trig, size, wait, deaf: p.after !== undefined }); }).filter(Boolean); if (p.say) this.once('say' + i, () => H.say(p.say)); }
      if (p.live && !p.up && p.m.some(m => m.st !== 'plant')) { p.up = T.value; this.once('fight', () => H.hint(input.free ? 'Left mouse to shoot, F to aim, R to reload' : 'Left mouse to shoot, right mouse to aim, R to reload')); } if (!p.up && p.after !== undefined && this.packs[p.after].up && this.packs[p.after].m.every(m => !m.alive)) { p.calm ||= T.value; for (const m of p.m) m.alert = 1; if (T.value - p.calm > 1.05) { p.up = T.value; G.mobs.max = p.max; } } if (p.up) p.m.forEach((m, k) => { if (m.active && m.st === 'plant' && T.value - p.up > (p.at[k][2] ?? .35 + k * .42)) m.rise(); });
      if (p.live && z < p.z - 60) { for (const m of p.m) if (m.active && m.st === 'plant') { m.active = false; m.o.visible = false; } }
    }
    if (z < -338) this.once('sky', () => { H.say('Stilts drink from the sea. Please walk between the legs.'); H.hint('Press Q while you look at the sky', 9); }); if (z < -418) this.once('shade', () => H.say('This is the deepest water on the planet. There is no daylight here.'));
    if (z < -503) this.once('hall', () => { H.say('Welcome to Lull. The door will open for you.'); }); if (z < -507) { if (door.open < 1) { if (door.open === 0) G.sound?.door(); door.open = Math.min(1, door.open + dt * .42); } if (door.open > .34 && z > -556) this.once('guard', () => { G.mobs.max = 2; this.guard = [[-1.3, -563, 0], [1.5, -566, .5], [-.4, -574, 1.1]].map(([x, z, w], i) => { const m = G.mobs.spawn(x, z, 0, 'stalk', { size: 1.22 + i * .03, wait: w }); if (m) { m.wait = w; m.sink = 0; m.warn = m.burst = 1; m.v.set(0, 0, 8); if (i < 2) m.sfx('hiss'); } return m; }).filter(Boolean); }); } // three of them run in from the city as the door opens
    if (z < -553) this.once('lull', () => { LINES.lull.forEach(l => H.say(l)); H.hint('Break the three locks around the Anchor', 12); this.waveT = T.value + 7; });
    if (z < -556 && this.fin < 0 && this.broken) { if (T.value > this.waveT && G.mobs.alive < 3) { this.waveT = T.value + 6; this.wave(); } }
    if (this.diveT && T.value > this.diveT) { if (z > -330 || z < -412) this.diveT = 0; else if (G.levi?.dive(P.p, G.stilts?.list, null, 5.7)) { this.diveT = 0; this.diveAt = T.value; for (const m of G.mobs.l) if (m.active && m.alive && m.st !== 'plant') { m.st = 'flee'; m.t = -.25 * G.rand(); m.wait = 9; G.mobs.free(m); } this.once('heard', () => H.say('It heard you.')); } else this.diveT = T.value + .4; } if (G.levi?.mode === 'dive' && G.levi.t > 1.35 && !this.passed) { this.passed = 1; G.sound?.levi(G.levi.F[8].p, 'pass'); } if (G.levi?.mode === 'dive') P.shake = Math.max(P.shake, .75 * Math.exp(-(((G.levi.t - 2.7) / 1.1) ** 2)));
    for (const l of locks) if (l.life <= 0) l.fall = Math.min(1, l.fall + dt * .7); if (this.fin >= 0) { this.fin += dt; this.finale(this.fin, dt); }
    if (P.hp <= 0) { P.hp = 100; H.say('Please stand up. You are still under contract.'); P.hurtT = 0; P.shake = 1.5; G.mobs.tk.clear(); for (const m of G.mobs.l) if (m.active && m.alive && m.st !== 'plant') { m.st = 'back'; m.t = 0; m.wait = 2.5; } }
  }
  wave() { const G = this.G, P = G.player.p, R = G.rand, n = 2; G.mobs.max = 2; for (let i = 0; i < n; i++) { let a = Math.atan2(P.x - LAKE.x, P.z - LAKE.z) + (i ? 1 : -1) * (.28 + R() * .14); G.mobs.spawn(LAKE.x + Math.sin(a) * 74, LAKE.z + Math.cos(a) * 74, a + Math.PI, 'rise'); } }
  lockRay(o, d, far) { if (this.fin >= 0) return null; let b = null; locks.forEach((l, i) => { if (l.life <= 0) return; const c = new THREE.Vector3().copy(l.p).sub(o), k = c.dot(d), q = c.lengthSq() - k * k, r = 2.9; if (k > 0 && q < r * r) { const t = k - Math.sqrt(r * r - q); if (t < far && (!b || t < b.t)) b = { t, hit: (dm, dir, at) => this.hitLock(l, dm, dir, at) }; } }); return b; }
  hitLock(l, dm, dir, at) {
    if (l.life <= 0) return; const G = this.G; l.life -= dm * .42; l.hp.value = Math.max(0, l.life / 100); G.hud.hit(false, l.life <= 0); G.drops.burst(at, 12, 4, { life: 1.4, size: .05, hue: 0, lift: 5, glow: 1, spread: .2 }, [-dir.x, .3, -dir.z], G.rand); G.fx.flash(at, 16); G.sound?.lock(at, l.life / 100);
    if (l.life <= 0) { l.fall = .001; this.broken++; if (l.core) l.core.visible = false; G.fx.boom(l.p.clone(), 700); G.drops.burst(l.p, 420, 15, { life: 5, size: .10, lift: 5, glow: .9, spread: 2.4, hue: 0 }, null, G.rand); G.player.shake += 1.1; anchor.pulse.value = 3; G.sound?.lockBreak(l.p); G.hud.say(LINES.lock[this.broken - 1]); this.waveT = T.value + 1.2; if (this.broken === 3) { this.fin = 0; G.hud.kt = 0; } }
  }
  finale(t, dt) { // the lake lifts, the sky opens, the Leviathan leaves
    const G = this.G, R = G.rand; anchor.open.value = ss(.3, 5.5, t); anchor.pulse.value = 1 + 5 * ss(0, 1.2, t) * (1 - ss(5, 8, t)); if (G.city.lake.up) { const u = Math.min(1, Math.max(0, (t - 1) / 6.6)) ** 1.7; G.city.lake.up.value = u; G.city.lake.lift.visible = u > .0005 && u < 1; } U.tear.value = ss(3.5, 8.0, t); G.player.shake = Math.max(G.player.shake, .35 * ss(.2, 1, t) * (1 - ss(9, 12, t)));
    if (t < 9) { const n = Math.floor(260 * dt * 60 / 10); for (let i = 0; i < n; i++) { const a = R() * 6.283, q = Math.sqrt(R()) * LAKE.r; G.drops.add(LAKE.x + Math.cos(a) * q, LAKE.top - .2, LAKE.z + Math.sin(a) * q, 0, 2 + R() * 5, 0, { life: 4 + R() * 3, size: .05 + R() * R() * .22, lift: 3 + R() * 5, glow: .12, hue: 0 }); } }
    this.at(1.0, t, dt, () => { G.sound?.finale(); G.fx.boom(new THREE.Vector3(LAKE.x, 24, LAKE.z), 1600); for (const m of G.mobs.l) if (m.active && m.alive) { m.hp = 0; m.die(new THREE.Vector3(0, .2, 0)); } }); this.at(3.2, t, dt, () => G.hud.say('The water is leaving.')); this.at(6.4, t, dt, () => G.levi?.play('free')); this.at(19, t, dt, () => { G.hud.say('Good morning.'); }); this.at(24, t, dt, () => { this.title?.end(this); });
  }
  at(t, now, dt, f) { if (now >= t && now - dt < t) f(); }
}
const big = async (f, n) => { try { return await f(); } catch (e) { console.warn('no ' + n, e); return null; } };
// later: the title and the first steps need no animals, so they arrive while the title is already up. See animals()
export async function makeGame(G, later) {
  const g = await Game.load(G, later); if (!later) [G.stilts, G.levi] = await Promise.all([big(async () => (await import('../creatures/stilts.js')).makeStilts(G), 'stilts'), big(async () => (await import('../creatures/leviathan.js')).makeLeviathan(G), 'leviathan')]); g.reset(); g.title = new Title(G, g); if (g.back || WHY[guard.why]) offer(G, g); for (const [k, n] of [['stilts', 'Stilts'], ['levi', 'Leviathan']]) if (G[k]) kept(G, k, n); return g; }
// the title after a fall: the button leads back to the place, a second one to the beginning
const WHY = { card: 'The graphics card stopped for a moment, so the game loaded again.', memory: 'The graphics card ran out of memory, so the game loaded again with less detail.', killed: 'The page closed by itself last time.', part: 'Something in the game broke, so it loaded again.' };
function offer(G, g) {
  const { m, b } = g.title, a = document.createElement('button'); const p = m.querySelector('p'), was = p.textContent, back = () => { p.textContent = was; }; b.addEventListener('click', back, { once: true }); b.textContent = 'Go on'; p.textContent = [WHY[guard.why], g.back && 'You can go on where you were.'].filter(Boolean).join(' '); if (!g.back) { b.textContent = 'Start the walk'; return; } a.id = 'anew'; a.textContent = 'From the beginning'; b.after(a); a.onclick = () => { back(); g.back = null; g.reset(); a.remove(); b.onclick(); }; if (!localBox()) { [input.gain] = g.back.set; G.sound?.volume(g.back.set[1]); }
}
const localBox = () => { try { return !!localStorage; } catch { return false; } };
// one broken animal goes away and the others stay
const alone = m => guard.wrap(m, 'step', 'one Fanback', () => { const M = m.G.mobs; m.active = m.alive = false; m.o.visible = false; M.free(m); M.l = M.l.filter(o => o !== m); });
const kept = (G, k, n) => guard.wrap(G[k], 'update', n, () => { (G[k].o || G[k].root)?.removeFromParent?.(); G[k] = null; });
// The animals, one kind after the other. G.first: things that get their shaders during the next pictures, before anybody meets them.
export async function animals(G, g, { model, frame }) {
  const S = G.s, known = new Set(); S.traverse(o => known.add(o)); const fresh = above => { S.updateMatrixWorld(true); const l = []; S.traverse(o => { if (known.has(o)) return; known.add(o); if (o.isMesh || o.isPoints || o.isSprite) l.push(o); }); const was = l.map(o => o.visible); for (const o of l) o.visible = false; /* otherwise the first mesh of an animal brings the others along */ G.first.push(...l); if (above) G.above?.add(l); return (async () => { while (G.first.length) await frame(); l.forEach((o, i) => { o.visible = was[i]; }); })(); };
  const jobs = [
    async () => { const kit = await FanbackKit.load(), l = []; for (let i = 0; i < 14; i++) { l.push(new Fanback(G, kit, i)); await frame(); } const done = fresh(), one = []; l[0].o.traverse(o => o.isMesh && one.push(o)); G.above?.add(one); /* the finale lake shows them mirrored, with the same shaders */ G.mobs.kit = kit; await done; l.forEach(alone); G.mobs.l.push(...l); },
    async () => { const s = await (await import('../creatures/stilts.js')).makeStilts(G); await fresh(true); G.stilts = s; kept(G, 'stilts', 'Stilts'); },
    async () => { const l = await (await import('../creatures/leviathan.js')).makeLeviathan(G); await fresh(true); l.spray.warm = false; l.warm = 0; l.reset(); G.levi = l; kept(G, 'levi', 'Leviathan'); if (G.play && G.player.p.z > -34) l.play('ledge'); }];
  for (const [i, m] of ['fanback', 'stilt', 'leviathan'].entries()) { model(`assets/${m}.glb`); await big(jobs[i], m); } G.whole = true;
}
