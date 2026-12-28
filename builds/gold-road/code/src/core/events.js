// One list of everything that sounds, splashes or shakes. Each entry has place, strength 0..1, surface and time in seconds (research/HANDOVER.md 6).
// Entries live in a ring and are reused, so copy what you want to keep.
export const TYPES = {
  // her and the men
  foot_down: 'foot takes weight, side left/right, depth = water over the ground', foot_up: 'foot leaves the ground', hand_on: 'hand touches wall, edge, door', breath: 'one breath, value 1 = out of breath', swing: 'weapon starts to move fast', hit_contact: 'weapon meets something', weapon_break: '', visor_clack: 'warning before an attack', body_fall: 'body meets the ground', splash: 'something enters or hits water, depth in metres',
  // pistol
  draw: '', shot: '', case_land: '', reload: '', put_away: '',
  // car
  door_open: '', door_shut: '', belt: '', engine_on: '', gear: 'value = new gear', road_joint: '', car_hit: 'car meets something, value = metres a second along the hit',
  // world
  gate_turn: '', gate_open: '', flood_front: '', car_fall: '',
  // added by the core
  jump: 'she leaves the ground on purpose', land: 'both feet after a jump or fall, value = falling speed', slide: 'low slide starts', stroke: 'one swimming stroke', engine_off: '', thing_hit: 'loose thing meets something, value = metres a second',
};
export const SURFACES = ['concrete', 'road', 'tile', 'metal', 'leaves', 'earth', 'wood', 'glass', 'paint', 'plastic', 'cloth', 'body', 'water', 'rubble', 'plant'];
const SIZE = 512;
export class Events {
  constructor(clock) { this.clock = clock; this.count = 0; this.ring = Array.from({ length: SIZE }, () => ({ type: '', time: 0, x: 0, y: 0, z: 0, strength: 0, surface: '', who: '', side: '', value: 0, depth: 0, dx: 0, dy: 0, dz: 0, n: 0 })); this.fns = new Map([['*', []]]); for (const t in TYPES) this.fns.set(t, []); }
  // Another part may add a name of its own: events.define('petal_burst', 'what it means')
  define(type, text = '') { TYPES[type] ??= text; if (!this.fns.has(type)) this.fns.set(type, []); }
  on(type, fn) { const l = this.fns.get(type); if (!l) throw new Error(`events: "${type}" is not a known event. Known: ${Object.keys(TYPES).join(', ')}`); l.push(fn); return () => { const i = l.indexOf(fn); if (i >= 0) l.splice(i, 1); }; }
  // emit('foot_down', x, y, z, .4, 'metal', 'her', 'left')   or   emit('shot', { x, y, z, strength: 1, surface: 'metal', who: 'her' })
  emit(type, x, y, z, strength = 1, surface = 'concrete', who = '', side = '', value = 0, depth = 0, dx = 0, dy = 0, dz = 0) {
    const l = this.fns.get(type); if (!l) throw new Error(`events: "${type}" is not a known event`);
    if (typeof x === 'object') ({ x, y, z, strength = 1, surface = 'concrete', who = '', side = '', value = 0, depth = 0, dx = 0, dy = 0, dz = 0 } = x);
    if (!SURFACES.includes(surface)) throw new Error(`events: "${surface}" is not a known surface. Known: ${SURFACES.join(', ')}`);
    const e = this.ring[this.count % SIZE]; e.type = type; e.time = this.clock.time; e.x = x; e.y = y; e.z = z; e.strength = strength < 0 ? 0 : strength > 1 ? 1 : strength; e.surface = surface; e.who = who; e.side = side; e.value = value; e.depth = depth; e.dx = dx; e.dy = dy; e.dz = dz; e.n = this.count++;
    for (let i = 0; i < l.length; i++) this.#say(l[i], e); const all = this.fns.get('*'); for (let i = 0; i < all.length; i++) this.#say(all[i], e); return e;
  }
  // A listener that throws (a sound that cannot start) must not stop the step it was called from. Without somebody who takes it (core.fault, set by the game) it throws as ever
  #say(f, e) { try { f(e); } catch (x) { if (!this.clock.fault) throw x; this.clock.fault('event ' + e.type, x); } }
  // For readers that look once per picture:  mine = events.since(mine, e => ...)
  since(n, fn) { for (let i = Math.max(n, this.count - SIZE); i < this.count; i++) fn(this.ring[i % SIZE]); return this.count; }
}
