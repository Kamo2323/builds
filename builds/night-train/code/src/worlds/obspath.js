// The observatory flight: half a circle round the solar system, then backwards out of the rear door.
import { V, lerp, clamp, ss, TAU } from '../core/geo.js';
import { T, SPEED, backOut } from '../path.js';
import { path3, spline } from './fly.js';
export const CZ = -11, SUNY = 2.42, IGN = 38.6, LEAVE = 43.45;
const Vz = [0, 0, -SPEED];
// polar part: angle from the front door (negative = left side), distance from the centre, height
const pol = (t, a, r, y) => [t, Math.sin(a) * r, y, CZ + Math.cos(a) * r];
export const camPos = path3([[37.5, 0, 1.46, .65], [38.1, .0, 1.47, -1.27], [38.8, .02, 1.60, -3.75], [39.35, -.10, 1.84, -5.75], pol(39.8, -.23, 4.36, 2.05), pol(40.3, -.70, 4.12, 2.26), pol(40.8, -1.17, 4.10, 2.44), pol(41.3, -1.64, 4.12, 2.78), pol(41.8, -2.10, 4.16, 2.98), pol(42.3, -2.56, 4.26, 2.74), pol(42.75, -2.92, 4.50, 2.30), [43.2, -.20, 1.93, -16.35], [43.7, .0, 1.72, -18.35], [44.3, 0, 1.62, -20.60], [45, 0, 1.6, -22.65]], Vz, [0, 0, -2.6]);
const look = path3([[37.5, 0, 1.43, -5.35], [38.2, 0, 1.62, -7.9], [38.9, .05, 1.98, -10.0], [39.6, .12, 2.22, -10.9], [40.4, .10, 2.30, -11.0], [41.2, .02, 2.16, -11.05], [41.9, -.05, 1.94, -11.05], [42.6, -.05, 2.06, -11.0], [43.3, .0, 2.12, -11.02], [44.0, 0, 1.96, -11.6], [45, 0, 1.75, -13.65]], Vz, [0, 0, -2.6]);
const S = (...K) => spline(K.map(k => k[0]), K.map(k => k[1]));
const fov = S([37.5, 56], [38.4, 58], [39.6, 63], [41.5, 63], [43.2, 60], [45, 58]), roll = S([37.5, 0], [39.0, 0], [39.8, .05], [40.8, .035], [41.9, .06], [42.8, .03], [43.6, 0], [45, 0]), focus = S([37.5, 4], [38.6, 5.2], [39.3, 4.4], [40.4, 3.2], [41.2, 3.3], [42.2, 3.6], [43.4, 4.6], [45, 6]), ap = S([37.5, .004], [39.4, .005], [40.6, .008], [42.2, .007], [43.6, .004], [45, .003]);
export const cam = t => ({ pos: camPos(t), target: look(t), fov: fov(t), roll: roll(t), focus: focus(t), aperture: ap(t), near: .03, far: 400 });
/** Galaxy centre and tilt: it waits across the way in, the lens goes through one arm, then it drifts up into the dome. */
const gp = path3([[37, .62, 2.20, -6.35], [39.2, .50, 2.12, -6.55], [40.0, .86, 2.55, -6.9], [41.2, 1.50, 3.42, -8.3], [43, 1.55, 3.72, -8.9], [45.5, 1.35, 3.80, -9.1], [49, 1.0, 3.85, -9.2]]);
const gr = path3([[37, 1.02, .30, .20], [39.2, .98, .22, .10], [41.2, 1.12, .25, -.25], [45, 1.0, .15, -.34], [49, .9, .1, -.4]]);
export const galaxy = t => ({ p: gp(clamp(t, 37, 49)), r: gr(clamp(t, 37, 49)) });
/** Ember: through the galaxy into the sun, then out again to lead the camera backwards through the door. */
const inn = path3([[36.63, 0, 1.52, .65], [37.3, .03, 1.60, -1.60], [37.9, .26, 1.98, -4.9], [38.3, .16, 2.36, -8.0], [IGN, 0, SUNY, CZ + .1]], Vz, [0, 0, -9]);
const sunp = [0, SUNY, CZ];
export const emberAt = t => { if (t <= IGN) return inn(t); if (t < LEAVE) return V(...sunp); const c = cam(t), f = c.target.clone().sub(c.pos).normalize(); const u = ss(LEAVE, 44.35, t), k = ss(0, .55, t - LEAVE); const d = 2.5; const e = c.pos.clone().addScaledVector(f, d); e.y += .02 - .10 * ss(44, 45, t) * 0; const p = V(...sunp).lerp(e, u); const s = Math.sin(Math.PI * u); p.x += .62 * s * k; p.y += .30 * s * k; return p; };
export const emberOn = t => (t >= T.obs - .87 && t < IGN) || (t >= LEAVE && emberAt(t).z > -22.65);
/** Clockwork phase in seconds: stands still, then the sun starts it. */
export const clock = t => { const a = IGN + .05, r = 1.1; const x = t - a; return x <= 0 ? 0 : x < r ? x * x / (2 * r) : x - r / 2; };
export { V, lerp, clamp, ss, TAU, backOut };
