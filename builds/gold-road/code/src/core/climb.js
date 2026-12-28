// Getting over things: feels for an obstacle in front of her, names it, and leads the capsule over it. The movement part (13) may bring its own path and times.
import { ASK, H } from './world.js'; import { clamp, mix, smooth, wrap } from './springs.js';
const LEVELS = [.4, .65, 1, 1.45, 1.95, 2.3], TOP = 2.2;
export const newClimb = () => ({ kind: '', x: 0, y: 0, z: 0, nx: 0, nz: 0, rise: 0, depth: 0, floor: 0, surface: 'concrete', yaw: 0, sx: 0, sy: 0, sz: 0, lx: 0, ly: 0, lz: 0, time: 0, t: 0, speed: 0, drop: false, ladder: null, handed: false, syaw: 0 });

// Fills `c` and returns true if there is something to climb within `reach` metres along dx, dz (length 1).
//   hurdle to 0.55 m, vault to 1.05 (narrow things), mantle to 1.5, climb to 2.2.  x y z = middle of the edge her hands reach, n = away from the wall, l = where her feet end.
export function feel(p, dx, dz, reach, c, base = p.mover.y) {
  const w = p.core.world, m = p.mover, r = m.radius; let hx = 0, hz = 0, nx = 0, nz = 0, high = -1, near = 9, surface = 'concrete', thing = null;
  for (let i = 0; i < LEVELS.length; i++) { const h = w.ray(m.x, base + LEVELS[i], m.z, dx * (r + reach), 0, dz * (r + reach)); if (!h) continue; if (Math.abs(h.ny) > .5 || h.nx * dx + h.nz * dz > -.45) continue; const d = h.fraction * (r + reach); if (d > near + .35) continue; if (d < near) { near = d; hx = h.x; hz = h.z; const l = Math.hypot(h.nx, h.nz); nx = h.nx / l; nz = h.nz / l; surface = h.surface; thing = h.thing; } high = i; }
  if (high < 0 || (thing && !thing.body.IsKinematic() && 1 / thing.body.GetMotionProperties().GetInverseMass() < 90)) return false;
  // Down onto the top, a hand's width behind the front.
  const from = Math.min(TOP + .25, (LEVELS[high + 1] ?? TOP + .1) + .25), top = w.ray(hx - nx * .1, base + from, hz - nz * .1, 0, -from + .2, 0); if (!top || top.ny < .7) return false; const ty = top.y, rise = ty - base; if (rise < .37 || rise > TOP) return false; if (top.thing === null && top.surface) surface = top.surface;
  let depth = 3; for (let k = 1; k <= 9; k++) { const s = .1 + k * .15, h = w.ray(hx - nx * s, ty + .25, hz - nz * s, 0, -.45, 0); if (!h) { depth = s; break; } }
  Object.assign(c, { x: hx, y: ty, z: hz, nx, nz, rise, depth, surface, t: 0, handed: false, drop: false, ladder: null, sx: m.x, sy: m.y, sz: m.z, syaw: m.yaw, yaw: Math.atan2(-nx, -nz) }); const speed = Math.hypot(m.vx, m.vz), climber = m.fits('low', hx - nx * (r + .12), ty + .02, hz - nz * (r + .12));
  if (depth <= .95 && rise <= 1.05) { const s = depth + r + .22, X = hx - nx * s, Z = hz - nz * s, f = w.ray(X, ty + .3, Z, 0, -4.3, 0), fy = f ? f.y : ty - 9;
    if (fy < ty - .25) { c.drop = fy < base - .5; c.floor = fy; c.lx = X; c.lz = Z; c.ly = c.drop ? ty - .35 : fy; if (m.fits('low', hx - nx * depth * .5, ty + .05, hz - nz * depth * .5) && m.fits(c.drop ? 'low' : 'stand', X, c.ly + .02, Z) && !w.sweep(.18, m.x, Math.max(ty + .5, base + .5), m.z, X - m.x, 0, Z - m.z)) { c.kind = rise <= .55 ? 'hurdle' : 'vault'; c.speed = clamp(speed, 2.2, 5.6); c.time = clamp(Math.hypot(X - m.x, Z - m.z) / Math.max(speed, 2.7), rise <= .55 ? .38 : .5, .95); return true; } } }
  const ux = hx + nx * (r + .04), uz = hz + nz * (r + .04), from1 = Math.min(1.1, rise + .4); if (!climber || depth < .35 || w.sweep(.18, ux, base + from1, uz, 0, rise + .75 - from1, 0) || w.sweep(.18, ux, ty + .5, uz, hx - nx * (r + .12) - ux, 0, hz - nz * (r + .12) - uz)) return false; c.floor = ty; c.lx = hx - nx * (r + .12); c.lz = hz - nz * (r + .12); c.ly = ty; c.speed = 1.2; c.kind = rise <= 1.5 ? 'mantle' : 'climb'; c.time = c.kind === 'mantle' ? .55 + rise * .3 : .75 + rise * .38; return true;
}
// Her feet at c.t seconds. Continuous in place and nearly so in speed.
export function along(c, r, out) {
  const u = clamp(c.t / c.time, 0, 1);
  if (c.kind === 'hurdle' || c.kind === 'vault') { const X = c.lx - c.sx, Z = c.lz - c.sz, L = Math.hypot(X, Z) || 1, e = clamp((Math.hypot(c.x - c.sx, c.z - c.sz) - .12) / L, .15, .6), b = clamp(e + (c.depth + .24) / L, e + .1, .92), over = c.y + .07; out.x = c.sx + X * u; out.z = c.sz + Z * u; out.y = u < e ? mix(c.sy, over, Math.sin(u / e * Math.PI / 2)) : u < b ? over : mix(over, c.ly, ((u - b) / (1 - b)) ** 2); out.yaw = c.syaw + wrap(Math.atan2(X, Z) - c.syaw) * smooth(u * 2.5); return out; }
  const wx = c.x + c.nx * (r + .04), wz = c.z + c.nz * (r + .04), a = .2, b = .74, s = smooth(u / a), up = u < a ? 0 : smooth((u - a) / (b - a)), on = smooth((u - b + .1) / (1.1 - b)); out.x = mix(mix(c.sx, wx, s), c.lx, on); out.z = mix(mix(c.sz, wz, s), c.lz, on); out.y = mix(c.sy, c.y + .02, up); out.yaw = c.syaw + wrap(c.yaw - c.syaw) * s; return out;
}
