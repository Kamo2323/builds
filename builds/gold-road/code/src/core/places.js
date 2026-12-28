// What E can reach, and boxes in space that tell when she walks in or out.
import { wrap } from './springs.js';
const ORDER = { car: 0, door: 1, gate: 2, weapon: 3 };
export class Places {
  constructor(core) { this.core = core; this.list = []; this.current = null; }
  // const p = core.use.add({ kind: 'gate', text: 'Open the gate', at: [x, y, z] or () => [x, y, z], reach: 1.3, behind: false, when: () => true, use(player) { ... } });  p.remove()
  add(o) { const p = { kind: 'other', text: '', reach: 1.3, behind: false, when: null, ...o, remove: () => { const i = this.list.indexOf(p); if (i >= 0) this.list.splice(i, 1); if (this.current === p) this.current = null; } }; this.list.push(p); return p; }
  // Car, door, gate, weapon, in that order, then the nearest. She has to face it, unless `behind` is true.
  find(player) { let best = null, score = 1e9; const m = player.mover; for (const p of this.list) { if (p.when && !p.when(player)) continue; const a = typeof p.at === 'function' ? p.at() : p.at, x = a[0] - m.x, y = a[1] - m.y, z = a[2] - m.z, d = Math.hypot(x, z); if (d > p.reach || y > 2.4 || y < -1.2) continue; if (!p.behind && d > .5 && Math.abs(wrap(Math.atan2(x, z) - m.yaw)) > 1.25) continue; const s = (ORDER[p.kind] ?? 4) * 100 + d; if (s < score) { score = s; best = p; } } return best; }
  think(player) { this.current = player.state === 'foot' || player.state === 'wade' || player.state === 'fight' ? this.find(player) : null; }
  press(player) { const p = this.find(player); if (!p) return false; return p.use(player) !== false; }
}
export class Zones {
  constructor() { this.list = []; }
  // core.zones.add({ x0, x1, z0, z1, y0: -5, y1: 50, enter(player) {}, leave(player) {} })
  add(o) { const z = { y0: -1e9, y1: 1e9, inside: false, ...o, remove: () => { const i = this.list.indexOf(z); if (i >= 0) this.list.splice(i, 1); } }; this.list.push(z); return z; }
  think(player) { const m = player.mover; for (let i = 0; i < this.list.length; i++) { const z = this.list[i], on = m.x >= z.x0 && m.x <= z.x1 && m.z >= z.z0 && m.z <= z.z1 && m.y >= z.y0 && m.y <= z.y1; if (on !== z.inside) { z.inside = on; on ? z.enter?.(player) : z.leave?.(player); } } }
}
