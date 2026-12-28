// Plants on the towers as leaf sprays, few and large far away, so a hedge keeps its mass when it is only some pixels high, small and many near. Same points as the pieces of the kit.
import * as THREE from 'three/webgpu';
const dice = s => () => (s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0, ((s ^ (s >>> 13)) >>> 0) / 4294967296);
class Spray {
  constructor(seed, fine = false) { this.fine = fine; this.r = dice(seed); this.p = []; this.n = []; this.u = []; this.s = []; this.i = []; }
  // one spray of leaves at p that looks along n: a ragged star of three blades. young 0..1, open: how much sky it sees
  leaf(p, n, size, young, open) {
    const { r } = this, N = new THREE.Vector3(...n).normalize(), F = N.clone().add(new THREE.Vector3(r() - .5, r() * .7 - .2, r() - .5).multiplyScalar(1.1)).normalize(), U = new THREE.Vector3(r() - .5, r() - .8, r() - .5).cross(F).normalize(), V = F.clone().cross(U);
    N.lerp(F, .35).normalize(); const turn = r() * 6.28; for (let b = 0; b < 3; b++) {
      const a = turn + b * 2.1 + r() * .6, l = size * (.6 + r() * .55), w = l * (.26 + r() * .16), c = Math.cos(a), s = Math.sin(a), at = (x, y, z) => [p[0] + U.x * (c * x - s * y) + V.x * (s * x + c * y) + F.x * z, p[1] + U.y * (c * x - s * y) + V.y * (s * x + c * y) + F.y * z, p[2] + U.z * (c * x - s * y) + V.z * (s * x + c * y) + F.z * z], o = this.p.length / 3;
      if (this.fine) { const q = [[0, 0, 0, .5, 0], [l * .3, -w * .95, -l * .03, 0, .3], [l * .68, -w * .6, -l * .14, .2, .7], [l * 1.05, 0, -l * .3, .5, 1], [l * .66, w * .62, -l * .13, .8, .7], [l * .28, w * .95, -l * .02, 1, .3]], y = Math.min(30.9, Math.max(0, (young + (r() - .5) * .3) * 31)); for (const v of q) { this.p.push(...at(v[0], v[1], v[2])); this.n.push(N.x, N.y, N.z); this.u.push(v[3], v[4]); this.s.push(10, y, open, 1); } this.i.push(o, o + 1, o + 5, o + 1, o + 2, o + 4, o + 1, o + 4, o + 5, o + 2, o + 3, o + 4); continue; }
      this.p.push(...at(0, 0, 0), ...at(l * .5, -w, -l * .08), ...at(l, 0, -l * .22), ...at(l * .45, w, -l * .05)); for (const q of [[.5, 0], [0, .5], [.5, 1], [1, .5]]) { this.n.push(N.x, N.y, N.z); this.u.push(...q); this.s.push(10, Math.min(30.9, Math.max(0, (young + (r() - .5) * .3) * 31)), open, 1); } this.i.push(o, o + 1, o + 2, o, o + 2, o + 3);
    }
  }
  wood(a, b, w0, w1) { const d = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize(), x = new THREE.Vector3(.3, .1, 1).cross(d).normalize(), y = d.clone().cross(x), o = this.p.length / 3; for (const [q, w, v] of [[a, w0, 0], [b, w1, 1]]) for (let k = 0; k < 4; k++) { const c = Math.cos(k * 1.571), s = Math.sin(k * 1.571), n = [x.x * c + y.x * s, x.y * c + y.y * s, x.z * c + y.z * s]; this.p.push(q[0] + n[0] * w, q[1] + n[1] * w, q[2] + n[2] * w); this.n.push(...n); this.u.push(k * .3, v * 2); this.s.push(8, 1, .7, 1); } for (let k = 0; k < 4; k++) { const e = (k + 1) % 4; this.i.push(o + k, o + e, o + 4 + e, o + k, o + 4 + e, o + 4 + k); } }
  done() { const g = new THREE.BufferGeometry(), A = (n, a, k) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, k)); A('position', this.p, 3); A('normal', this.n, 3); A('uv', this.u, 2); A('uv1', this.u, 2); A('sp', this.s, 4); g.setIndex(this.i); g.computeBoundingSphere(); g.computeBoundingBox(); return g; }
}
// a hedge on a ledge, 3 m long, x along the wall, z out of it. Tongues hang over the edge, long says how far
function ledge(seed, long, n, size, fine) {
  const S = new Spray(seed, fine), { r } = S, f = [0, 1, 2, 3].map(() => r()), rag = x => (Math.sin(x * 2.1 + f[0] * 6) * .5 + Math.sin(x * 4.7 + f[1] * 6) * .35 + Math.sin(x * 9.3 + f[2] * 6) * .25) * .5 + .5;
  for (let i = 0; i < n; i++) { const x = -.15 + r() * 3.3, k = rag(x), t = r(); if (t < .42 || long < .3) { const a = r() * 3.1, h = (.25 + k * .75) * Math.sqrt(r()); S.leaf([x, Math.sin(a) * h + .05, .1 + Math.cos(a) * h * .55], [0, Math.sin(a) + .35, Math.cos(a) + .3], size * (.8 + r() * .5), .35 + h * .45, .55 + .45 * h); }
    else { const d = r() ** 1.35 * long * (.15 + k * k * 1.1); S.leaf([x, -d, .32 + .16 * Math.sin(d * 1.7 + x * 2) + r() * .16], [(r() - .5) * .8, .3, 1], size * (.75 + r() * .45) * (1 - .3 * d / (long + .01)), .5 - d / long * .28 + r() * .2, .85 - .25 * r()); } } return S.done();
}
function ball(S, c, R, n, size, young = .5) { for (let i = 0; i < n; i++) { const a = S.r() * 6.283, h = S.r() * 1.5 - .5, q = Math.sqrt(Math.max(0, 1 - h * h)), d = [Math.cos(a) * q, h, Math.sin(a) * q], k = .72 + S.r() * .36; S.leaf([c[0] + d[0] * R * k, c[1] + d[1] * R * .78 * k, c[2] + d[2] * R * k], [d[0], d[1] + .25, d[2]], size * (.75 + S.r() * .5), young + d[1] * .28, .45 + .5 * Math.max(0, d[1] + .3)); } }
function tree(seed, H, blobs, n, size, fine) { const S = new Spray(seed, fine), { r } = S, top = H * .42, lean = [(r() - .5) * .8, (r() - .5) * .8]; S.wood([0, -.3, 0], [lean[0], top, lean[1]], .13, .09); for (let i = 0; i < blobs; i++) { const a = i / blobs * 6.28 + r(), d = i ? H * (.12 + r() * .2) : 0, c = [lean[0] + Math.cos(a) * d, H * (i ? .5 + r() * .28 : .8), lean[1] + Math.sin(a) * d]; S.wood([lean[0], top, lean[1]], c, .08, .03); ball(S, c, H * (.17 + r() * .1), n, size, .42 + r() * .2); } return S.done(); }
let made = null;
export const NAMES = { hedge: ['g_hedge0', 'g_hedge1', 'g_hedge2'], fall: ['g_fall0', 'g_fall1', 'g_fall2'], long: ['g_long0', 'g_long1'], bush: ['g_bush0', 'g_bush1'], tree: ['g_tree0', 'g_tree1', 'g_tree2'] };
export function greens() {
  if (made) return made; const bush = (s, n, z, fine) => { const S = new Spray(s, fine); for (let i = 0; i < 4; i++) ball(S, [(S.r() - .5) * 1.8, .45 + S.r() * .5, (S.r() - .5) * 1.4], .7 + S.r() * .35, n, z, .45); return S.done(); };
  // levels, all with the same outline: many small leaves up to 38 m, half as many to 100 m, then few large ones, then a third of those. The fifth, an eighth, only while playing
  const four = f => { const l = [f(8, .31, true), f(2.3, .64), f(1, 1), f(.34, 1.55), f(.13, 2.4)]; l[2].levels = l; return l[2]; }, L = (s, long, n, z) => four((k, q, e) => ledge(s, long, Math.round(n * k), z * q, e)), B = s => four((k, q, e) => bush(s, Math.round(22 * k), .5 * q, e)), T = (s, H, b, n, z) => four((k, q, e) => tree(s, H, b, Math.round(n * k), z * q, e));
  return made = { g_hedge0: L(3, .5, 60, .42), g_hedge1: L(14, .9, 70, .42), g_hedge2: L(25, .35, 52, .46), g_fall0: L(36, 2.6, 110, .42), g_fall1: L(47, 3.4, 125, .42), g_fall2: L(58, 2.1, 100, .42), g_long0: L(69, 6.5, 190, .44), g_long1: L(80, 8.5, 230, .44), g_bush0: B(5), g_bush1: B(16), g_tree0: T(7, 5.2, 6, 34, .62), g_tree1: T(18, 6.6, 8, 34, .68), g_tree2: T(29, 4.0, 5, 32, .55),
    g_wood0: T(40, 12, 9, 105, .62), g_wood1: T(51, 15, 11, 110, .68), g_wood2: T(62, 9, 7, 95, .56) /* whole trees for a bank */ };
}
