// Living turf: one draw of soft blades that always surrounds the player. Every tuft has a fixed place in the world;
// the box of tufts wraps around the walker, so nothing is stored per tuft. The processor only picks the squares of tufts the camera sees, nearest first.
import * as THREE from 'three/webgpu';
import { Fn, vec2, vec3, vec4, float, texture, attribute, positionGeometry, normalGeometry, normalLocal, positionPrevious, positionWorld, instanceIndex, hash, floor, sin, cos, mix, smoothstep, varying, uniform, max, min, bool, step } from 'three/tsl';
import { view } from '../core/many.js'; import { L } from '../core/level.js';
import { W, U, T, uvw, ground } from '../core/env.js';
import { LeafMaterial, push, clock, wind } from './flora.js'; import { share } from '../core/lean.js';
let dist = null; const DR = [-90, 90, 60, -540];
function pathMap() { // metres to the middle of the path, one number per metre
  const w = DR[1] - DR[0], h = DR[2] - DR[3], d = new Float32Array(w * h).fill(40); for (const [px, pz] of W.path) for (let j = Math.max(0, Math.floor(DR[2] - pz) - 26); j < Math.min(h, DR[2] - pz + 26); j++) for (let i = Math.max(0, Math.floor(px - DR[0]) - 26); i < Math.min(w, px - DR[0] + 26); i++) { const q = Math.hypot(i + .5 + DR[0] - px, DR[2] - j - .5 - pz); if (q < d[j * w + i]) d[j * w + i] = q; }
  const f = new Uint16Array(d.length); for (let i = 0; i < d.length; i++) f[i] = THREE.DataUtils.toHalfFloat(d[i]); const t = new THREE.DataTexture(f, w, h, THREE.RedFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
function tuft(blades, segs) { // x sideways, y 0..1 up the blade; uv.x across, uv.y up; nor.xz = lean
  const p = [], n = [], u = [], ix = []; for (let b = 0; b < blades; b++) { const a = b * 2.39996 + .4, r = .035 + .06 * ((b * .618) % 1), tall = .62 + .38 * ((b * .381 + .2) % 1), lean = .22 + .34 * ((b * .73) % 1), w = .011 + .007 * ((b * .47) % 1), ca = Math.cos(a), sa = Math.sin(a), k = p.length / 3; for (let s = 0; s <= segs; s++) { const t = s / segs, y = tall * (t - .10 * t * t), o = r + lean * t * t, ww = w * (1 - t ** 1.8 * .86); for (const sd of [-1, 1]) { p.push(ca * o - sa * ww * sd, y, sa * o + ca * ww * sd); n.push(ca * .55 - sa * sd * .5, .75, sa * .55 + ca * sd * .5); u.push(sd * .5 + .5, t); } } for (let s = 0; s < segs; s++) ix.push(k + s * 2, k + s * 2 + 1, k + s * 2 + 2, k + s * 2 + 1, k + s * 2 + 3, k + s * 2 + 2); }
  const g = new THREE.InstancedBufferGeometry(); if (segs === 4) { g.few = []; for (let i = 0; i < ix.length; i += 12) { const k = ix[i]; g.few.push(k, k + 1, k + 4, k + 1, k + 5, k + 4); } } /* every second row of the blade, for tufts further off */ g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(ix); return g;
}
export const turfK = uniform(1), thin = uniform(1); share([turfK, thin]);
// by step of the card: share of the tufts that stay (the others sink into the ground, those that stay get wider), and from where on blades have half the rows
const KEEP = [1, 1, .85, .75, .65, .55, .45, .38], FEW = [1e9, 1e9, 6.5, 5.5, 4.5, 4, 3.5, 3], FIN = .15;
const rnd = s => { s = Math.imul(s, 747796405) + 2891336453 >>> 0; const w = Math.imul(s >>> (s >>> 28) + 4 ^ s, 277803737); return ((w >>> 22 ^ w) >>> 0) / 4294967296; }; // same numbers as hash() in the shader
const keep = d => { const t = Math.min(1, Math.max(0, (d - 2) / 7)); return 1 + (thin.value - 1) * t * t * (3 - 2 * t); };
class Squares { // the tufts of one ring, sorted by square and inside a square by who leaves last
  constructor(N, box, inner, n, wide, list) {
    Object.assign(this, { N, box, inner, n, s: box * 2 / n, wide, list }); const cell = new Uint16Array(N), rank = new Float32Array(N), ids = Array.from({ length: N }, (_, i) => { const h = k => rnd(i * 9 + k + inner * 100), q = v => Math.min(n - 1, v * n | 0); cell[i] = q(h(2)) * n + q(h(1)); rank[i] = h(8); return i; });
    ids.sort((a, b) => cell[a] - cell[b] || rank[a] - rank[b]); this.ids = new Uint32Array(ids); this.rank = Float32Array.from(ids, i => rank[i]); this.at = new Uint32Array(n * n + 1); for (const i of ids) this.at[cell[i] + 1]++; for (let i = 0; i < n * n; i++) this.at[i + 1] += this.at[i];
    this.order = new Float64Array(n * n); this.key = new Int32Array(n * n); this.last = new Int32Array(n * n * 2); this.hold = 0; this.ky = new Int32Array(n * n * 2).fill(1e9); this.y = new Float32Array(n * n * 2);
  }
  range(x, z) { const s = this.s; let a = 1e9, b = -1e9; for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) { const h = ground(x + s * i / 2, z + s * j / 2); if (h < a) a = h; if (h > b) b = h; } this.lo = a - .6; this.hi = b + 2.1; }
  sees(q, x, z) { const e = this.s / 2, m = e + .5 * this.wide + .5, h = (this.hi - this.lo) / 2, cx = x + e, cy = this.lo + h, cz = z + e; for (let p = 0; p < 24; p += 4) if (q[p] * cx + q[p + 1] * cy + q[p + 2] * cz + q[p + 3] < -(Math.abs(q[p]) + Math.abs(q[p + 2])) * m - Math.abs(q[p + 1]) * h) return false; return true; }
  look(x, z) { // nearest distance of a square that shows, or -1
    const s = this.s, X = view.x, Z = view.z, dx = Math.max(x - X, X - x - s, 0), dz = Math.max(z - Z, Z - z - s, 0), d = Math.hypot(dx, dz); if (d > this.box || z > 60 || z + s < -515) return -1; if (this.inner && Math.hypot(Math.max(X - x, x + s - X), Math.max(Z - z, z + s - Z)) < this.inner - 1.6) return -1;
    return this.sees(view.pl, x, z) || view.mir && this.sees(view.ml, x, z) ? d : -1;
  }
  cull() {
    const { n, s, box, at, order, last, list } = this, B = box * 2, ax = view.x - box, az = view.z - box; let m = 0;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const c = j * n + i, kx = Math.ceil((ax - i * s) / B), kz = Math.ceil((az - j * s) / B), x = i * s + kx * B, z = j * s + kz * B; if (this.ky[c * 2] !== kx || this.ky[c * 2 + 1] !== kz) { this.range(x, z); this.ky[c * 2] = kx; this.ky[c * 2 + 1] = kz; this.y[c * 2] = this.lo; this.y[c * 2 + 1] = this.hi; } this.lo = this.y[c * 2]; this.hi = this.y[c * 2 + 1];
      let d = this.look(x, z); const ox = x + s > ax + B, oz = z + s > az + B; for (let k = 1; k < 4; k++) if ((!(k & 1) || ox) && (!(k & 2) || oz)) { const a = k & 1 ? x - B : x, b = k & 2 ? z - B : z; this.range(a, b); const e = this.look(a, b); if (e >= 0 && (d < 0 || e < d)) d = e; } // the seam of the box runs through this square: it stands on both sides
      if (d >= 0) order[m++] = Math.floor(d * 64) * 4096 + c; }
    const o = order.subarray(0, m).sort(), few = FEW[L.card] ?? 3; let same = m === this.hold; for (let i = 0; i < m; i++) { const c = o[i] % 4096, d = Math.floor(o[i] / 4096) / 64, lim = keep(d) * (1 + FIN), q = list.length > 1 && d > few ? 1 : 0; let a = at[c], b = at[c + 1]; if (lim < 1) while (a < b) { const h = a + b >> 1; if (this.rank[h] < lim) a = h + 1; else b = h; } const v = (b - at[c]) * 2 + q; if (last[i * 2] !== c || last[i * 2 + 1] !== v) { same = false; last[i * 2] = c; last[i * 2 + 1] = v; } }
    if (same) return; this.hold = m; for (const l of list) l.k = 0; for (let i = 0; i < m; i++) { const c = last[i * 2], v = last[i * 2 + 1], l = list[v & 1], k = v >> 1; l.a.array.set(this.ids.subarray(at[c], at[c] + k), l.k); l.k += k; }
    for (const l of list) { l.g.instanceCount = l.k; if (l.k) { l.a.clearUpdateRanges(); l.a.addUpdateRange(0, l.k); l.a.needsUpdate = true; } }
  }
}
export function makeTurf(q = 1) {
  dist = pathMap(); const G = new THREE.Group(); G.name = 'turf'; const rings = []; const Z = (a, b, z) => smoothstep(a, b, z);
  // near ring dense, far ring sparse and wider
  for (const [N, box, blades, segs, wide, inner] of [[Math.round(15000 * q), 13, 7, 4, 1, 0], [Math.round(17000 * q), 34, 5, 2, 2.1, 11]]) {
    const g = tuft(blades, segs), i = attribute('tid', 'uint'), h = k => hash(i.mul(9).add(k + inner * 100)), vC = varying(vec4(0), 'vTurf' + inner), vT = varying(vec3(0), 'vTurfT' + inner);
    const place = Fn((_, builder) => {
      const c = U.eye.xz, a = c.sub(box), w = vec2(h(1), h(2)).mul(box * 2), xz = a.add(w.sub(a).sub(floor(w.sub(a).div(box * 2)).mul(box * 2))).toVar(), uvg = uvw(xz), mk = texture(W.maskTex, uvg).level(0).toVar(), gy = texture(W.hTex, uvg).level(0).r, nt = texture(W.normTex, uvg).level(0).xy.mul(2).sub(1).toVar();
      const z = xz.y, pd = texture(dist, vec2(xz.x.sub(DR[0]).div(DR[1] - DR[0]), z.sub(DR[2]).div(DR[3] - DR[2]))).level(0).r.toVar(), n1 = texture(W.caus, xz.div(37)).level(0).b.toVar(), n2 = texture(W.caus, xz.div(9.5).add(.3)).level(0).b.toVar();
      const ledge = Z(-52, -30, z), wood = Z(-44, -70, z).mul(Z(-262, -240, z)), climb = Z(-240, -262, z).mul(Z(-330, -318, z)), mead = Z(-312, -334, z).mul(Z(-412, -396, z)), shade = Z(-398, -416, z).mul(Z(-514, -506, z));
      // how tall, by place: height * patchiness * distance from the walked line
      const pw = smoothstep(.38, .60, n2.mul(.55).add(n1.mul(.45))), H = ledge.mul(.20).mul(pw.mul(.8).add(.2)).add(wood.mul(.24).mul(pw).mul(smoothstep(.9, 3.4, pd))).add(climb.mul(.42).mul(pw.mul(.75).add(.25)).mul(smoothstep(1.4, 2.8, pd))).add(mead.mul(mix(.34, .92, n1.sub(.3).mul(2.2).clamp(0, 1))).mul(smoothstep(.5, 2.3, pd.add(n2.sub(.5).mul(2.4))).mul(.88).add(.12))).add(shade.mul(.44).mul(pw.mul(.7).add(.3)).mul(smoothstep(.8, 2.6, pd))).toVar();
      H.mulAssign(max(smoothstep(.55, .25, mk.r), climb.mul(smoothstep(1, .8, mk.r).mul(.6).add(.4)))); H.mulAssign(smoothstep(mix(.62, .85, climb), mix(.35, .55, climb), nt.length())); H.mulAssign(h(3).mul(.6).add(.6)); const e = xz.sub(c).length().toVar(); H.mulAssign(smoothstep(box, box * .82, e)); if (inner) H.mulAssign(smoothstep(inner - 1.5, inner + 1, e)); const kp = mix(1, thin, smoothstep(2, 9, e)).toVar(), lim = kp.mul(1 + FIN); H.mulAssign(smoothstep(lim, lim.sub(FIN), h(8))); H.mulAssign(turfK); H.assign(H.mul(step(.035, H)));
      const an = h(4).mul(6.283), ca = cos(an), sa = sin(an), pg = positionGeometry, sc = H.mul(.55).add(.28).mul(wide).mul(kp.oneMinus().mul(.7).add(1)).mul(step(.001, H)), l = vec3(pg.x.mul(ca).sub(pg.z.mul(sa)).mul(sc), pg.y.mul(H), pg.x.mul(sa).add(pg.z.mul(ca)).mul(sc)), t = pg.y, base = vec3(xz.x, gy.sub(.02), xz.y).add(l).sub(vec3(0, l.x.mul(nt.x).add(l.z.mul(nt.y)), 0)).toVar();
      const sway = tm => { const ph = xz.x.mul(.23).add(xz.y.mul(.19)), g1 = sin(tm.mul(.9).add(ph)).mul(.5).add(.7), r = sin(tm.mul(2.1).add(ph.mul(3)).add(h(5).mul(2))); return vec3(g1.mul(.32).add(r.mul(.11)), 0, sin(tm.mul(1.3).add(ph.mul(2))).mul(.22)).mul(t.mul(t)).mul(H).mul(wind); };
      const o = vec3(0).toVar(); for (const p of push) { const d = xz.sub(p.xz), L = d.length().max(.05), k = smoothstep(p.w.mul(1.1), p.w.mul(.2), L).mul(smoothstep(2.4, .4, p.y.sub(gy).abs())); o.addAssign(vec3(d.x.div(L).mul(.55), -.62, d.y.div(L).mul(.55)).mul(k).mul(t).mul(H)); }
      const ng = normalGeometry; normalLocal.assign(vec3(ng.x.mul(ca).sub(ng.z.mul(sa)).sub(nt.x.mul(.5)), ng.y, ng.x.mul(sa).add(ng.z.mul(ca)).sub(nt.y.mul(.5))).normalize());
      // colour: root, tip and glow
      const r = h(6), warm = smoothstep(.42, .60, n1), tip = vec3(.62, .07, .11).mul(ledge).add(mix(vec3(.05, .34, .30), vec3(.52, .05, .14), warm).mul(wood)).add(mix(vec3(.06, .40, .34), vec3(.80, .26, .16), warm.mul(.8)).mul(climb)).add(mix(vec3(.80, .56, .34), mix(vec3(.16, .52, .48), vec3(.86, .36, .34), step(.86, r)), warm).mul(mead)).add(mix(vec3(.02, .14, .22), vec3(.10, .04, .24), warm).mul(shade)).mul(r.mul(.5).add(.75));
      vC.assign(vec4(tip, shade.mul(step(.55, h(7))).mul(t.pow(5)))); vT.assign(vec3(t, warm, r)); const sw = sway(T).toVar(); if (builder.needsPreviousData()) positionPrevious.assign(base.add(o).add(sway(clock.prev))); return base.add(o).add(sw);
    })();
    const m = new LeafMaterial({ side: THREE.DoubleSide }); m.name = 'turf'; m.positionNode = place; const t = vT.x, col = vC.rgb.mul(mix(.22, 1.12, t.pow(.8))); m.colorNode = vec4(col, 1); m.through = col.mul(vec3(1.7, 1.35, 1.2)).mul(t.mul(.8).add(.2)); m.roughnessNode = float(.46); m.aoNode = t.mul(.75).add(.25); m.emissiveNode = mix(vec3(.02, .85, 1), vec3(.85, .18, 1), step(.5, vT.y)).mul(vC.w).mul(U.glow).mul(2.6);
    const list = (g.few ? [0, 1] : [0]).map(k => { let q = g; if (k) { q = new THREE.InstancedBufferGeometry(); for (const n of ['position', 'normal', 'uv']) q.setAttribute(n, g.attributes[n]); q.setIndex(g.few); } const a = new THREE.InstancedBufferAttribute(new Uint32Array(N), 1); q.setAttribute('tid', a); q.instanceCount = 0; const o = new THREE.Mesh(q, m); o.frustumCulled = false; o.castShadow = false; o.receiveShadow = true; o.matrixAutoUpdate = false; o.still = [a]; G.add(o); return { g: q, a, k: 0 }; });
    rings.push(new Squares(N, box, inner, inner ? 16 : 10, wide, list));
  }
  G.cull = dt => { thin.value += Math.max(-dt / 4, Math.min(dt / 4, KEEP[L.card] - thin.value)); for (const r of rings) r.cull(); }; // tufts come and go over a few seconds, never at once
  return G;
}
