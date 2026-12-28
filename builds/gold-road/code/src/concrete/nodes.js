// Building blocks shared by the concrete, road and steel materials. All pictures are read with gradients taken once, so every read may sit inside a branch.
import { Fn, If, attribute, uv, vec2, vec3, vec4, float, uint, int, mat3, mat4, texture, dFdx, dFdy, floor, fract, abs, max, min, mix, clamp, smoothstep, step, select, dot, cross, sign, normalize, inverseSqrt, sin, cos, exp, length, positionView, normalViewGeometry, normalWorldGeometry, cameraViewMatrix, positionWorld, varying, uniform } from 'three/tsl';
import { DECAL } from './tex.js';
const M = 0xffffffff;
export const hash4 = Fn(([p]) => {                                        // three whole numbers in, four values 0..1 out (pcg3d, Jarzynski and Olano)
  const v = vec3(p).add(32768).toUint().toVar(); v.assign(v.mul(uint(1664525)).add(uint(1013904223))); v.x.addAssign(v.y.mul(v.z)); v.y.addAssign(v.z.mul(v.x)); v.z.addAssign(v.x.mul(v.y)); v.assign(v.bitXor(v.shiftRight(uint(16)))); v.x.addAssign(v.y.mul(v.z)); v.y.addAssign(v.z.mul(v.x)); v.z.addAssign(v.x.mul(v.y));
  return vec4(vec3(v.bitAnd(uint(0xffffff))).div(16777215), float(v.x.bitXor(v.y).shiftRight(uint(8))).div(16777215));
});
export const sat = x => clamp(x, 0, 1);
export const unpackN = t => t.mul(2).sub(1);
export const luma = c => dot(c, vec3(.2126, .7152, .0722));
// Places in the building, not in the world: s metres along the road, v metres up, w metres across. Curved pieces keep straight numbers.
export function places() {
  const iA = attribute('iA', 'vec4'), sp = attribute('sp', 'vec4'), g = uv(); // iA: shift along, shift up, seed, kind    sp: across, metres below the edge above, metres above the ground, depth of the break
  const P = vec3(g.x.add(iA.x), g.y.add(iA.y), sp.x).toVar('cP'), dx = dFdx(P).toVar('cPx'), dy = dFdy(P).toVar('cPy');
  const n = cross(dx, dy).toVar('cPn'), a = abs(n).toVar('cPa'), top = a.y.greaterThan(max(a.x, a.z)), end = a.x.greaterThan(max(a.y, a.z));
  const pick = q => select(top, q.xz, select(end, q.zy, q.xy));
  return { P, U: pick(P).toVar('cU'), dx: pick(dx).toVar('cUx'), dy: pick(dy).toVar('cUy'), top: float(top), end: float(end), run: sp.y, foot: sp.z, brk: sp.w, seed: iA.z, kind: iA.w };
}
export const frame = (p) => {                                              // tangent frame out of the same places, so normal pictures sit right on every curve
  const N = normalViewGeometry, dp1 = dFdx(positionView), dp2 = dFdy(positionView), a = cross(dp2, N), b = cross(N, dp1), T = a.mul(p.dx.x).add(b.mul(p.dy.x)), B = a.mul(p.dx.y).add(b.mul(p.dy.y)), k = inverseSqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); return { T: T.mul(k).toVar('cT'), B: B.mul(k).toVar('cB'), N };
};
export function readers(tex) {
  const A = (l, u, x, y) => texture(tex.A, u).depth(l).grad(x, y), B = (l, u, x, y) => texture(tex.B, u).depth(l).grad(x, y), D = (l, u, x, y) => texture(tex.D, u).depth(l).grad(x, y);
  const noise = (u, x, y) => texture(tex.N, u).grad(x, y);
  // One scan without a visible repeat: the ground is divided into soft clouds, each cloud reads another place of the scan, tuned or mirrored. Two reads only where clouds meet.
  const untile = Fn(([l, u, x, y, k, seed]) => {                           // returns colour + height, and packs normal xy, roughness, small shade into the second row
    const c = k.mul(9).add(seed.mul(5)).toVar(), i = floor(c).toVar(), f = smoothstep(.3, .7, c.sub(i)).toVar(), h0 = hash4(vec3(i, 7, 3)).toVar(), h1 = hash4(vec3(i.add(1), 7, 3)).toVar();
    const a = vec4(0).toVar(), b = vec4(0).toVar();
    If(f.lessThan(.999), () => { a.assign(A(l, u.add(h0.xy), x, y)); b.assign(B(l, u.add(h0.xy), x, y)); });
    If(f.greaterThan(.001), () => { const a1 = A(l, u.add(h1.xy), x, y).toVar(), b1 = B(l, u.add(h1.xy), x, y).toVar(), w = sat(f.add(a1.w.sub(a.w).mul(.9).mul(f.mul(f.oneMinus()).mul(4)))).toVar(); a.assign(mix(a, a1, w)); b.assign(mix(b, b1, w)); });
    return mat4x2(a, b);
  });
  return { A, B, D, noise, untile };
}
const mat4x2 = (a, b) => mat4(a, b, vec4(0), vec4(0));
export const row = (m, i) => m.element(i);
// Puts layer b over layer a where m says so. Heights decide the border, so dirt fills the pits first and moss climbs from them.
export const over = (a, b, m, soft = .22) => { const w = sat(b.h.sub(a.h).add(m.mul(2)).sub(1).div(soft).add(.5)).mul(step(.001, m)).toVar(); return { w, c: mix(a.c, b.c, w), h: mix(a.h, b.h, w), n: mix(a.n, b.n, w), r: mix(a.r, b.r, w), ao: mix(a.ao, b.ao, w) }; };
export { DECAL };
