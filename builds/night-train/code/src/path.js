// Shared timing and camera rules. Every world's camera must meet these exactly or the single take breaks.
import * as THREE from 'three';
import { V, lerp, clamp, ss } from './core/geo.js';
export const PITCH = 23.3, LEN = 22, MID = .65, FLOOR = 1.28; // carriage pitch, interior length, half a gangway, floor height above the rail
export const T = { window: 7.5, green: 15, sea: 22.5, lib: 30, obs: 37.5, out: 45, fade: 56, end: 57.5 };
export const SPEED = 3.1; // m/s through every door
export const DOOR = { y: 1.46, fov: 56, focus: 4, aperture: .004, near: .03, far: 160 };
/** Camera state while passing a door, forward facing. side 'in': local z=+.65 at time t0. side 'out': local z=-22.65 at time t1. */
export const doorIn = t0 => ({ t: t0, pos: [0, DOOR.y, MID], look: [0, DOOR.y - .03, MID - 6], v: [0, 0, -SPEED], lv: [0, 0, -SPEED], fov: DOOR.fov, roll: 0, focus: DOOR.focus, aperture: DOOR.aperture });
export const doorOut = t1 => ({ ...doorIn(t1), pos: [0, DOOR.y, -LEN - MID], look: [0, DOOR.y - .03, -LEN - MID - 6] });
/** Leaving the observatory backwards: at t=45 the lens faces +z and moves toward -z. */
export const backOut = { t: T.out, pos: [0, 1.6, -LEN - MID], look: [0, 1.75, -LEN - MID + 9], v: [0, 0, -2.6], lv: [0, 0, -2.6], fov: 58, roll: 0, focus: 6, aperture: .003 };
/** Inside the dining car just after the window, dining-local coordinates (floor at y=0). */
export const windowIn = { t: T.window, pos: [0, 1.42, -12.3], look: [0, 1.40, -18.3], v: [0, 0, -1.6], lv: [0, 0, -1.6], fov: 56, roll: 0, focus: 3, aperture: .004 };
export const EARLY = .04; // worlds swap this long before the lens reaches the doorway plane
/** The ember flies LEAD seconds ahead of the camera through every door: local z=-22.65 (leaving) = z=+.65 (arriving), at height 1.52, speed SPEED. Hide it outside these times. */
export const LEAD = .87; export const emberOut = t1 => ({ t: t1 - LEAD, pos: [0, 1.52, -LEN - MID], v: [0, 0, -SPEED] }); export const emberIn = t0 => ({ t: t0 - LEAD, pos: [0, 1.52, MID], v: [0, 0, -SPEED] });
/** Smooth position path for the ember through keys {t,pos,[v]}. */
export const emberFlight = K => { const f = flight(K.map(k => ({ ...k, look: k.pos, lv: k.v }))); return t => f(t).pos; };
/** Smooth path through keys {t,pos,look,fov,roll,focus,aperture,[v],[lv]}. v and lv fix the speed of pos and look at that key; otherwise the speed follows the neighbours. */
export function flight(K, extra = {}) {
  const n = K.length, F = ['fov', 'roll', 'focus', 'aperture']; let last = {}; for (const k of K) { for (const f of F) k[f] ??= last[f] ?? DOOR[f] ?? 0; last = k; }
  const H = (a, b, m0, m1, u) => { const u2 = u * u, u3 = u2 * u; return a * (2 * u3 - 3 * u2 + 1) + m0 * (u3 - 2 * u2 + u) + b * (3 * u2 - 2 * u3) + m1 * (u3 - u2); };
  const slope = (g, i, fix) => { if (fix) return fix; const a = K[Math.max(0, i - 1)], b = K[i], c = K[Math.min(n - 1, i + 1)]; const h0 = b.t - a.t, h1 = c.t - b.t; if (!h0) return (g(c) - g(b)) / h1; if (!h1) return (g(b) - g(a)) / h0; const s0 = (g(b) - g(a)) / h0, s1 = (g(c) - g(b)) / h1; return (s0 * h1 + s1 * h0) / (h0 + h1); };
  const flat = (g, i) => { if (i === 0 || i === n - 1) return 0; const s0 = (g(K[i]) - g(K[i - 1])) / (K[i].t - K[i - 1].t), s1 = (g(K[i + 1]) - g(K[i])) / (K[i + 1].t - K[i].t); return s0 * s1 <= 0 ? 0 : 2 * s0 * s1 / (s0 + s1); };
  return t => { let i = 0; while (i < n - 2 && t > K[i + 1].t) i++; const a = K[i], b = K[i + 1], dt = b.t - a.t, u = (t - a.t) / dt;
    const vec = (key, vk) => V(...[0, 1, 2].map(j => { const g = k => k[key][j]; const m0 = a[vk] ? a[vk][j] : slope(g, i), m1 = b[vk] ? b[vk][j] : slope(g, i + 1); if (u < 0) return g(a) + m0 * (t - a.t); if (u > 1) return g(b) + m1 * (t - b.t); return H(g(a), g(b), m0 * dt, m1 * dt, u); }));
    const o = { pos: vec('pos', 'v'), target: vec('look', 'lv'), near: DOOR.near, far: DOOR.far, ...extra }; const uc = clamp(u); for (const f of F) { const g = k => k[f]; o[f] = H(g(a), g(b), flat(g, i) * dt, flat(g, i + 1) * dt, uc); } return o; };
}
/** Same camera seen from another carriage's coordinates. */
export const shift = (c, dy, dz) => ({ ...c, pos: c.pos.clone().add(V(0, dy, dz)), target: c.target.clone().add(V(0, dy, dz)) });
