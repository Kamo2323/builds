export { hypercar, TUNE } from './index.js'; export { Road, lapJoints } from './road.js'; export { view, VIEW } from './view.js';
import { ASK, BINDINGS } from '../core/index.js';
BINDINGS.car.radio = ['KeyT', 'Pad15'];                                              // R puts the car back on the road (TEAM.md), so the radio moves to T
// Back on the road, standing, in the direction of the lap: the car where it left it, and when she is on foot the car comes to her.
export function back(core, v, road) {
  const p = core.player, b = v.thing.b, foot = /^(foot|wade|swim|climb|down)$/.test(p.state); if (!road) { v.right(); return true; } if (!foot && p.state !== 'drive') return false;
  const m = p.mover, from = foot ? [m.x, m.y, m.z] : [b[0], b[1], b[2]], s0 = road.find(...from), o = {}, w = core.world;
  for (const ds of [0, 5, -5, 10, -10, 16, 24]) { const s = s0 + ds; road.at(s, o); const lx = o.tz, lz = -o.tx, g = w.ray(o.x, o.y + 1.2, o.z, 0, -3, 0, ASK.SOLID, v.thing); if (!g || g.ny < .8) continue; const y = g.y; let free = true; for (const z of [-1.4, 0, 1.6]) if (!w.fitsBall(.62, o.x + o.tx * z, y + .95 + o.ty * z, o.z + o.tz * z, ASK.SOLID, v.thing)) free = false; if (!free && ds !== 24) continue;
    const yaw = Math.atan2(o.tx, o.tz); v.put(o.x, y + .08, o.z, yaw); if (foot) { const a = core.vehicles.world(v, v.doors[0].at); p.place(a[0], a[1] + .05, a[2], yaw); } core.camera.turn(yaw); core.camera.cut(); return true; }
  return false;
}
// R (gamepad: View), for the core's 'tick'
export const keys = (core, v) => { let was = false; return () => { const on = core.input.keys.has('KeyR') || core.input.keys.has('Pad8'); if (on && !was) v.back(); was = on; }; };
