// Stilts: gentle giants that graze on the sea. Everything moves by code: feet stay planted in the world, long legs are solved
// to reach them, the body is carried by the feet that bear weight, and the neck is a chain of slow springs with a flower at the end.
import * as THREE from 'three/webgpu';
import { model, bump } from '../core/pictures.js';
import { Fn, vec2, vec3, vec4, float, uniform, texture, uv, normalMap, attribute, positionGeometry, positionLocal, positionPrevious, positionViewDirection, normalLocal, normalGeometry, tangentGeometry, normalView, mix, smoothstep, sin, cos, exp, cross, varying, interleavedGradientNoise, screenCoordinate } from 'three/tsl';
import { T, U, W, ground, seaAt } from '../core/env.js';
import { LeafMaterial, push, solids, clock } from '../world/flora.js';
import { ring, spouts } from '../world/sea.js';
import { choose, lists, off, fine } from '../core/fewer.js'; import { hills } from '../core/hills.js'; import { calm } from '../core/lean.js'; import { L as level } from '../core/level.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), PI = Math.PI;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, k) => a + (b - a) * k, ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); }, wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
const rng = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const _v = V(), _w = V(), _a = V(), _q = Q(), _q2 = Q(), _e = new THREE.Euler(), X = V(1, 0, 0), Y = V(0, 1, 0);
const rot = (x, y, z, o) => o.setFromEuler(_e.set(x, y, z, 'YXZ'));
const LEGS = ['LB', 'LF', 'RB', 'RF'], OFF = { LB: 0, LF: .25, RB: .5, RF: .75 }, NN = 10, ANKLE = 1.62, PIVOT = 1.75;   // ankle height, distance from the ankle to the front of the toes
// ---------- the sea underside on the processor: the same two slow wave layers the sea mesh uses
let waves = null;
function readWaves() { const im = W.ocean.image, n = 256, c = new OffscreenCanvas(n, n), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, n, n); const d = g.getImageData(0, 0, n, n).data; waves = { n, a: new Float32Array(n * n) }; for (let i = 0; i < n * n; i++) waves.a[i] = d[i * 4 + 3] / 255; }
const wav = (u, v) => { const { n, a } = waves; v = 1 - v; u = (u - Math.floor(u)) * n - .5; v = (v - Math.floor(v)) * n - .5; const i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, k = (x, y) => a[((y + n) % n) * n + (x + n) % n]; return (k(i, j) * (1 - f) + k(i + 1, j) * f) * (1 - g) + (k(i, j + 1) * (1 - f) + k(i + 1, j + 1) * f) * g; };
export function seaUnder(x, z, ahead = 0) { // `ahead`: seconds from now, the swell is a fixed function of time
  if (!waves) readWaves(); const t = T.value + ahead, c = Math.cos(.7), s = Math.sin(.7); let h = (wav(x / 210 - .0052 * t, z / 210 + .0031 * t) - .45) * 6.5 + (wav((x * c - z * s) / 83 - .0125 * t, (x * s + z * c) / 83 + .0068 * t) - .45) * 2.2;
  const b = U.bulge.value; h += b.z * Math.exp(-(((x - b.x) ** 2 + (z - b.y) ** 2) / (b.w * b.w))); for (const p of spouts) h += p.w * 5 * Math.exp(-(((x - p.x) ** 2 + (z - p.y) ** 2) / (p.z * 1.5) ** 2)); return seaAt(x, z) - h;
}
// ---------- materials
const perObj = (k, d) => uniform(d).onObjectUpdate(({ object }) => object.userData.s?.[k] ?? d);
function materials(src, detail) {
  const M = {}, tint = perObj('tint', new THREE.Color(1, 1, 1)), pulse = perObj('pulse', new THREE.Vector4(-1, -1, -1, -1)), lag = perObj('lag', new THREE.Vector3()), lag0 = perObj('lag0', new THREE.Vector3()), wake = perObj('wake', 0), vc = attribute('color', 'vec4');
  const gauss = (x, w) => exp(x.div(w).pow(2).negate()), beat = t => gauss(t.sub(pulse.x), .030).add(gauss(t.sub(pulse.y), .030)).add(gauss(t.sub(pulse.z), .030)).add(gauss(t.sub(pulse.w), .030));
  for (const [n, s] of Object.entries(src)) {
    const sheet = n === 'stilt_sheet' || n === 'stilt_plant', m = sheet ? new LeafMaterial({ side: THREE.DoubleSide }) : new THREE.MeshStandardNodeMaterial(); m.name = n; for (const k of ['map', 'normalMap', 'roughnessMap']) s[k].anisotropy = 8;
    const c = texture(s.map), o = texture(s.roughnessMap), nm = bump(s.normalMap);
    m.metalnessNode = float(0); m.colorNode = vec4(c.rgb.mul(tint), 1);
    if (!sheet) {
      m.wet = .16; m.roughnessNode = o.g.clamp(.08, 1); m.aoNode = o.r; const cy = vec3(.10, .92, 1.0);
      if (n === 'stilt_low') { // fine skin grain near the eye, laid on from three sides in the resting pose
        const P = positionGeometry.div(.42), N = varying(normalGeometry), t4 = varying(tangentGeometry), B = cross(N, t4.xyz), w = N.abs().pow(4).toVar(), k = w.div(w.x.add(w.y).add(w.z)), d = a => texture(detail, a).xy.sub(.5), dx = d(P.zy), dy = d(P.xz), dz = d(P.xy);
        const g = vec3(0, dx.y, dx.x).mul(k.x).add(vec3(dy.x, 0, dy.y).mul(k.y)).add(vec3(dz.x, dz.y, 0).mul(k.z)).toVar(), near = smoothstep(22, 5, positionViewDirection.length().mul(0).add(positionLocal.sub(U.eye).length())); const off = vec2(g.dot(t4.xyz), g.dot(B)).mul(near).mul(1.5);
        m.normalNode = normalMap(vec3(nm.xy.add(off), nm.z)); m.emissiveNode = cy.mul(o.b.pow(2)).mul(U.glow.mul(.55)); m.roughnessNode = o.g.add(g.x.add(g.y).add(g.z).mul(near).mul(.35)).clamp(.08, 1);
      } else {
        const bt = varying(beat(vc.r).mul(smoothstep(.02, .10, vc.r))); m.normalNode = normalMap(nm); m.emissiveNode = cy.mul(bt).mul(o.b.mul(1.5).add(.10)).mul(wake.mul(3.2)).add(cy.mul(o.b.mul(o.b)).mul(U.glow.mul(.10)));
        m.positionNode = Fn((_, b) => { const f = normalLocal.mul(beat(vc.r).mul(smoothstep(.04, .14, vc.r)).mul(smoothstep(.99, .90, vc.r)).mul(.30).mul(wake)).toVar(); if (b.needsPreviousData()) positionPrevious.addAssign(f); return positionLocal.add(f); })();
      }
    } else {
      const thin = o.b, veil = n === 'stilt_sheet'; m.normalNode = normalMap(nm, vec2(.8)); m.roughnessNode = o.g; m.maskShadowNode = c.a.greaterThan(.5);
      if (veil) { // veils are pale in the shade, burn gold and crimson with the sun behind, and let the world show through where they are thin
        const edge = normalView.dot(positionViewDirection).abs(), op = thin.mul(edge).mul(smoothstep(.30, .95, vc.r)).mul(.42).oneMinus(); m.maskNode = c.a.greaterThan(.5).and(interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mul(5.588238))).lessThan(op.clamp(.4, 1)));
        m.colorNode = vec4(mix(c.rgb, vec3(.84, .62, .58), .34), 1); m.through = c.rgb.pow(1.45).mul(vec3(2.35, 1.8, 1.4)).mul(thin.mul(.8).add(.25));
      } else { m.maskNode = c.a.greaterThan(.5); m.through = c.rgb.pow(1.3).mul(vec3(1.5, 1.2, .8)).mul(thin.mul(.85).add(.15)); }
      // slow cloth: waves that run down the sheet, and a swing that trails behind the body
      const sway = (t, l, q) => { const h = vc.g, r = vc.r, ph = vc.b.mul(43), a = t.mul(.85).add(ph).sub(r.mul(5.2)), b = t.mul(1.9).add(ph.mul(1.7)).sub(r.mul(11)).add(q.y.mul(.5)); return vec3(sin(a).mul(.62).add(sin(b).mul(.20)), sin(a.mul(1.3).add(1)).mul(.12), cos(a.mul(.87).add(ph)).mul(.55).add(cos(b.mul(1.1)).mul(.18))).mul(h).mul(n === 'stilt_sheet' ? 1 : .25).add(l.mul(h.mul(r.mul(.6).add(.4)))); };
      m.positionNode = Fn((_, b) => { const q = positionLocal.toVar(); if (b.needsPreviousData()) positionPrevious.addAssign(sway(clock.prev, lag0, q)); return q.add(sway(T, lag, q)); })();
    }
    M[n] = m;
  }
  return M;
}
// ---------- shared model
class Kit {
  static async load() {
    const [g, low] = await Promise.all([model('assets/stilt.glb'), lists('stilt')]), tex = g.parser.json.textures.findIndex(t => t.name === 'detail_nrm'), detail = await g.parser.getDependency('texture', tex); detail.wrapS = detail.wrapT = THREE.RepeatWrapping; detail.colorSpace = THREE.NoColorSpace; detail.anisotropy = 8; return new Kit(g, detail, low);
  }
  constructor(g, detail, low) { this.low = low;
    this.parts = []; const src = {}; g.scene.updateMatrixWorld(true); let sk = null; g.scene.traverse(o => { if (o.isSkinnedMesh) { sk = sk || o.skeleton; src[o.material.name] = o.material; this.parts.push({ name: o.name, geo: o.geometry, mat: o.material.name, lod: /lod1/.test(o.name) ? 1 : 0 }); } });
    this.mat = materials(src, detail); this.names = sk.bones.map(b => b.name); this.ix = Object.fromEntries(this.names.map((n, i) => [n, i])); this.inv = sk.boneInverses; this.h = sk.bones.map(b => V().setFromMatrixPosition(b.matrixWorld)); this.par = sk.bones.map(b => b.parent?.isBone ? this.ix[b.parent.name] : -1);
    // which part of the resting animal every bone carries, one box per bone and shape: tells how near the skin comes to the eye
    for (const p of this.parts) { const { position: v, skinIndex: b, skinWeight: w } = p.geo.attributes, m = new Map(); for (let i = 0; i < v.count; i += p.lod ? 1 : 3) for (let e = 0; e < 4; e++) if (w.getComponent(i, e) > .15) { const k = b.getComponent(i, e); if (!m.has(k)) m.set(k, new THREE.Box3()); m.get(k).expandByPoint(_v.fromBufferAttribute(v, i)); } p.boxes = [...m]; }
    // necks: direction and length of every link, legs: the three long bones and how far they fold
    const H = n => this.h[this.ix[n]]; this.nk = []; for (let i = 0; i < NN; i++) { const d = V().subVectors(H(i < NN - 1 ? 'neck_' + (i + 1) : 'head'), H('neck_' + i)); this.nk.push({ i: this.ix['neck_' + i], l: d.length(), th: Math.atan2(d.y, d.z), d: d.clone().normalize() }); } this.hd = V().subVectors(H('lip'), H('head')); this.hdTh = Math.atan2(this.hd.y, this.hd.z); this.mouth = 4.35;
    this.leg = {}; for (const L of LEGS) { const an = H(L + '_foot'); this.leg[L] = { da: V().subVectors(H(L + '_knee'), H(L + '_hip')).normalize(), db: V().subVectors(H(L + '_hock'), H(L + '_knee')).normalize(), dc: V().subVectors(an, H(L + '_hock')).normalize(), a: V().subVectors(H(L + '_knee'), H(L + '_hip')), b: V().subVectors(H(L + '_hock'), H(L + '_knee')), c: V().subVectors(an, H(L + '_hock')), home: V(an.x, 0, an.z), sg: L[1] === 'F' ? 1 : -1, id: Object.fromEntries(['hip', 'knee', 'mid', 'hock', 'low', 'ankle', 'foot', 'toe0', 'toe1', 'toe2', 'toe3', 'toe4'].map(k => [k, this.ix[L + '_' + k]])), toes: [0, 1, 2, 3, 4].map(i => { const t = H(L + '_toe' + i); return Math.atan2(t.x - an.x, t.z - an.z - .2); }) }; }
  }
}
// closed loops through the meadow. Each crosses the path. centre x z, half length, half width, direction of the long side
const LOOPS = [{ x: 21, z: -364, a: 23, b: 13.5, r: -.86 }, { x: -17, z: -371, a: 19, b: 12.5, r: -1.10 }];
for (const L of LOOPS) { L.p = []; let s = 0, px, pz; for (let i = 0; i <= 256; i++) { const t = i / 256 * PI * 2, u = Math.cos(t) * L.a, v = Math.sin(t) * L.b * (1 + .16 * Math.cos(t * 2 + 1)), x = L.x + u * Math.cos(L.r) - v * Math.sin(L.r), z = L.z + u * Math.sin(L.r) + v * Math.cos(L.r); if (i) s += Math.hypot(x - px, z - pz); L.p.push([x, z, s]); px = x; pz = z; } L.len = s; }
const onLoop = (L, s, o) => { s = ((s % L.len) + L.len) % L.len; let i = Math.min(255, Math.floor(s / L.len * 256)); while (i > 0 && L.p[i][2] > s) i--; while (i < 255 && L.p[i + 1][2] < s) i++; const a = L.p[i], b = L.p[i + 1], c = L.p[(i + 2) % 256 || 1], z = L.p[i ? i - 1 : 255], k = (s - a[2]) / (b[2] - a[2]); o.x = lerp(a[0], b[0], k); o.z = lerp(a[1], b[1], k); const y0 = Math.atan2(b[0] - z[0], b[1] - z[1]), y1 = Math.atan2(c[0] - a[0], c[1] - a[1]); o.yaw = y0 + wrap(y1 - y0) * k; return o; };
// neck poses: slope of every link in degrees, 0 is level ahead, 90 is straight up. The last one is the head
const POSE = { walk: [50, 72, 88, 95, 90, 76, 56, 34, 14, -2, -12], up: [66, 80, 90, 92, 90, 86, 80, 70, 58, 44, 24], drink: [74, 84, 92, 94, 92, 90, 89, 89, 90, 90, 90], low: [34, 46, 50, 44, 30, 10, -12, -32, -48, -54, -50], call: [62, 80, 94, 100, 98, 92, 84, 76, 70, 66, 62] }; for (const k in POSE) POSE[k] = POSE[k].map(d => d * PI / 180);
class Stilt {
  constructor(G, kit, id, o) {
    this.G = G; this.kit = kit; this.id = id; this.o = o; this.bones = kit.names.map(n => { const b = new THREE.Bone(); b.name = n; b.matrixAutoUpdate = b.matrixWorldAutoUpdate = false; return b; }); this.sk = new THREE.Skeleton(this.bones, kit.inv); this.posed = 0; this.owe = 0; this.turn = id; calm(this.sk, this); this.g = new THREE.Group(); this.g.name = 'stilt' + id; this.g.matrixAutoUpdate = false;
    this.u = { tint: new THREE.Color(...(o.tint || [1, 1, 1])), pulse: new THREE.Vector4(-1, -1, -1, -1), lag: V(), lag0: V(), wake: 0 }; this.meshes = []; const add = (p, cast) => { const m = new THREE.SkinnedMesh(choose(p.geo, kit.low), kit.mat[p.mat]); m.name = p.name; m.bindMode = 'detached'; m.bind(this.sk, new THREE.Matrix4()); m.frustumCulled = false; m.matrixAutoUpdate = false; m.userData = { s: this.u, lod: p.lod, cast, boxes: p.boxes, small: /barn|plant/.test(p.name), sway: p.mat === 'stilt_sheet' ? 2 : .3 }; m.castShadow = cast; m.receiveShadow = p.mat !== 'stilt_sheet'; if (cast) m.layers.mask = 6; this.g.add(m); this.meshes.push(m); };
    for (const p of kit.parts) { if (o.calf && /barn|plant/.test(p.name)) continue; add(p, false); if (p.lod === 1) add(p, true); }   // shadows come from the light version, on the layers of the near and middle ring only
    this.eyes = kit.names.map(() => V()); this.D = kit.names.map(Q); this.P = kit.names.map(() => V()); this.S = kit.names.map(() => null); this.feet = {}; for (const L of LEGS) this.feet[L] = { p: V(), from: V(), to: V(), yaw: 0, y0: 0, sw: false, q: 0, load: 1, nx: 0, nz: 0, pitch: 0, lift: 0, hold: 0 }; this.pos = V(); this.root = { x: 0, z: 0, yaw: 0 }; this.th = new Float32Array(NN + 1); this.thv = new Float32Array(NN + 1); this.ps = new Float32Array(NN + 1); this.psv = new Float32Array(NN + 1); this.mouthP = V(); this.headP = V(); this.eyeP = V(); this.centre = V(); G.s.add(this.g); this.reset();
  }
  reset() {
    const o = this.o; this.R = rng(9001 + this.id * 131); const R = this.R; this.s = o.scale; this.lk = o.calf ? .62 : 1; this.nkS = o.calf ? .66 : 1; this.t = 0; this.d = o.at * LOOPS[o.loop].len; this.v = o.v0 ?? 1.3; this.max = 1.3 * (o.calf ? 1 : lerp(.94, 1.06, R())); this.ph = o.ph ?? R(); this.st = 'walk'; this.tm = 0; this.next = o.next ?? (14 + R() * 22); this.alert = 0; this.ax = V(); this.look = { yaw: 0, pitch: 0, k: 0, t: 2 + R() * 4 }; this.str = 1; this.wake = 0; this.pl = [-1, -1, -1, -1]; this.sip = 0; this.cx = this.cz = 0; this.cvx = this.cvz = 0; this.bodyY = null; this.lagV = V(); this.lagP = V(); this.old = null; this.roll = this.pit = 0; this.breath = R() * 6; this.lip = 1; this.gl = 0; this.idle = 0; this.stretchY = 0; this.lod = -1; this.vis = true;
    this.place(this.d, this.root); for (let i = 0; i <= NN; i++) { this.th[i] = POSE.walk[i]; this.thv[i] = this.ps[i] = this.psv[i] = 0; }
    for (const L of LEGS) { const f = this.feet[L]; f.sw = false; f.q = 0; f.load = 1; f.lift = 0; f.pitch = 0; f.hold = 0; const u = ((this.ph + OFF[L]) % 1) / .74, lead = (.5 - u) * .74 * this.stride(); this.home(L, f.p, lead); this.settle(f); f.yaw = this.root.yaw; }
    this.alertAt = -99; this.habit = [.10, -.16, .02, .20, -.10][this.id] || 0; this.u.lag.set(0, 0, 0); this.u.lag0.set(0, 0, 0);
  }
  // for a director: stand at a place on the loop (metres along it), start a drink, or call
  put(d) { this.d = d; this.place(d, this.root); this.old = null; this.bodyY = null; this.cx = this.cz = this.cvx = this.cvz = 0; for (const L of LEGS) { const f = this.feet[L]; f.sw = false; f.load = 1; f.lift = f.pitch = 0; this.home(L, f.p, 0); this.settle(f); f.yaw = this.root.yaw; } }
  drink() { this.st = 'stop'; this.tm = 0; this.alert = 0; }
  gap(d = this.d) { const r = this.place(d, { x: 0, z: 0, yaw: 0 }), k = 4 * this.s; let m = -1e9; for (let t = 4; t < 22; t += 4) m = Math.max(m, seaUnder(r.x + Math.sin(r.yaw) * k, r.z + Math.cos(r.yaw) * k, t)); return m - ground(r.x, r.z); }   // highest water over the next drink
  stride() { return 10.8 * (this.o.calf ? .40 : this.s); }   // metres between two prints of the same foot
  place(d, o) { onLoop(LOOPS[this.o.loop], d, o); if (this.o.side) { const c = Math.cos(o.yaw), s = Math.sin(o.yaw); o.x += c * this.o.side; o.z -= s * this.o.side; } return o; }
  // where a foot wants to stand when the body has gone `lead` metres further
  home(L, out, lead = 0) { const r = this.place(this.d + lead, _root), h = this.kit.leg[L].home, k = this.s, sx = this.o.calf ? .80 : 1, x = h.x * k * sx, z = h.z * k * (this.o.calf ? .78 : 1), s = Math.sin(r.yaw), c = Math.cos(r.yaw); out.set(r.x + x * c + z * s, 0, r.z - x * s + z * c); return out; }
  // keep clear of the player, trunks, rocks and other feet
  clear(p, f) {
    const P = this.G.player?.p, own = 1.75 * this.s, hx = p.x, hz = p.z; for (const s of near(p.x, p.z)) { const r = s[2] * .8 + own * .8, dx = p.x - s[0], dz = p.z - s[1], d = Math.hypot(dx, dz) || 1e-3; if (d < r) { p.x += dx / d * (r - d); p.z += dz / d * (r - d); } }
    if (P) { const v = this.G.player.v, tx = P.x + (v?.x || 0) * .5, tz = P.z + (v?.z || 0) * .5, r = 2.9 + own, dx = p.x - tx, dz = p.z - tz, d = Math.hypot(dx, dz) || 1e-3; if (d < r) { p.x += dx / d * (r - d); p.z += dz / d * (r - d); } }
    const dx = p.x - hx, dz = p.z - hz, d = Math.hypot(dx, dz), m = this.o.calf ? 1.5 : 4.4; if (d > m) { p.x = hx + dx * m / d; p.z = hz + dz * m / d; } return p;   // never further than the leg can reach
  }
  settle(f) { const e = 1.1 * this.s, x = f.p.x, z = f.p.z; f.nx = Math.atan2(ground(x, z - e) - ground(x, z + e), 2 * e); f.nz = Math.atan2(ground(x + e, z) - ground(x - e, z), 2 * e); f.p.y = Math.max(ground(x, z), (ground(x - e, z) + ground(x + e, z) + ground(x, z - e) + ground(x, z + e)) / 4) - .05 * this.s; }
  startle(p, k = 1) { if (T.value - this.alertAt < 1) return; this.alertAt = T.value; this.alert = 4.5 + this.R() * 3; this.ax.copy(p); this.al = .15 + this.R() * .5 * k; if (this.st === 'drink' && this.tm > 3) { this.st = 'leave'; this.tm = 0; } }
  think(dt) {
    const o = this.o, G = this.G; this.tm += dt; this.alert = Math.max(0, this.alert - dt); let want = this.max, pose = POSE.walk, tail = 0;
    if (o.mother) { const m = o.mother, L = LOOPS[o.loop].len, gap = ((m.d - this.d) % L + L * 1.5) % L - L * .5; want = clamp(m.v + (gap - 12.5) * .35, 0, 1.75); if (Math.abs(gap - 12.5) < 1.2 && m.v < .1) want = 0; }
    else { for (const q of this.herd) if (q !== this && !q.o.calf) { const dx = q.pos.x - this.pos.x, dz = q.pos.z - this.pos.z, d = Math.hypot(dx, dz), f = (dx * Math.sin(this.root.yaw) + dz * Math.cos(this.root.yaw)) / (d || 1); if (d < 19 && f > .25 && (q.id < this.id || q.o.loop === o.loop)) want *= ss(13, 19, d); } }
    if (this.alert > 0) { want *= .0; pose = POSE.up; }
    switch (this.st) {
      case 'walk': this.next -= dt; if (o.calf) { if (this.next < 0) { this.next = 12 + this.R() * 14; this.st = 'peer'; this.tm = 0; } break; } if (this.next < 0 && this.alert <= 0) { if (this.gap(this.d + 1.5) < 63.2 * this.s) { this.st = 'stop'; this.tm = 0; } else if (this.next < -70) { this.st = 'peer'; this.tm = 0; this.next = 10; } } break;
      case 'stop': want = 0; pose = POSE.up; if (this.tm > 3.4 && this.v < .05 && !LEGS.some(l => this.feet[l].sw)) { this.st = 'drink'; this.tm = 0; this.sip = 0; this.wet = 0; } break;
      case 'drink': want = 0; pose = POSE.drink; if (this.tm > 17) { this.st = 'leave'; this.tm = 0; } break;
      case 'leave': want = 0; pose = this.tm > 2.2 ? POSE.call : POSE.up; if (this.tm > 3.0 && !this.said) { this.said = 1; G.sound?.stilt(this.headP); } if (this.tm > 7) { this.st = 'walk'; this.said = 0; this.next = 26 + this.R() * 22; } break;
      case 'peer': want *= .0; pose = POSE.low; if (this.tm > 9) { this.st = 'walk'; this.next = 18 + this.R() * 20; } break;
    }
    if (this.alert > 0 && this.st !== 'drink') pose = POSE.up; return { want, pose };
  }
  step(dt) {
    const G = this.G, k = this.kit, R = this.R, s = this.s, tt = T.value + this.id * 7.3; const { want, pose } = this.think(dt); this.t += dt;
    // --- where the body goes
    this.v += clamp(want - this.v, -.55 * dt, .42 * dt); if (this.v < .02 && want === 0) this.v = 0; this.d += this.v * dt; const r = this.place(this.d, this.root), st = this.stride(), per = clamp(st / Math.max(.05, this.v), 1, 14 * Math.sqrt(s)), Tsw = Math.min((this.o.calf ? .95 : 2.3) * Math.sqrt(Math.max(s, .5)), .32 * per), moving = this.v > .12; if (moving) this.ph = (this.ph + this.v * dt / st) % 1;
    // --- feet. One lifts at a time, the others carry
    let sw = 0, busy = false; for (const L of LEGS) if (this.feet[L].sw) { sw++; busy = true; }
    for (const L of LEGS) {
      const f = this.feet[L], u = (this.ph + OFF[L]) % 1;
      if (!f.sw) {
        f.load = Math.min(1, f.load + dt / .75); let go = false; if (moving) { this.home(L, _v); const lag = (f.p.x - _v.x) * Math.sin(r.yaw) + (f.p.z - _v.z) * Math.cos(r.yaw); go = sw < 2 && (u > .74 && u < .98 || lag < -.52 * st); } else if (!busy) { this.home(L, _v); if (Math.hypot(_v.x - f.p.x, _v.z - f.p.z) > 1.5 * s && this.idle > .6) go = true; }
        f.pitch = moving ? .34 * ss(.62, .76, u) : damp(f.pitch, 0, 3, dt);
        if (go) { f.sw = true; f.q = 0; f.from.copy(f.p); f.y0 = f.yaw; f.p0 = f.pitch; f.hold = 0; sw++; busy = true; this.home(L, f.to, 0); if (!this.far) { G.drops?.burst(_w.copy(f.p).setY(f.p.y + .2), 10, 1.4, { life: 2.2, size: .035, lift: 2.4, spread: 2.2 * s }, [0, .8, 0], R); } }
      }
      if (f.sw) {
        const rem = (1 - f.q) * Tsw; this.home(L, _v, moving || this.v > .02 ? this.v * rem + this.v * st / Math.max(this.v, .3) * .37 : 0); this.clear(_v, f); if (f.q === 0) { f.to.x = _v.x; f.to.z = _v.z; } else { const ex = _v.x - f.to.x, ez = _v.z - f.to.z, el = Math.hypot(ex, ez), m = Math.min(1 - Math.exp(-dt * 6), 6.5 * dt / Math.max(el, 1e-4)); f.to.x += ex * m; f.to.z += ez * m; }
        // somebody stands where the foot comes down: it waits in the air
        const P = G.player?.p; let wait = false; if (P && f.q > .5) { const v = G.player.v, h = Math.min(rem, 1.1), lim = 2.7 + 1.75 * s; for (const k of [0, .5, 1]) if (Math.hypot(P.x + (v?.x || 0) * h * k - f.to.x, P.z + (v?.z || 0) * h * k - f.to.z) < lim) wait = true; } f.hold = damp(f.hold, wait ? 1 : 0, wait ? 14 : 4, dt); f.q = Math.min(1, f.q + dt / Tsw * (1 - f.hold)); f.load = Math.max(0, f.load - dt / .30);
        const q = f.q, e = q * q * q * (q * (6 * q - 15) + 10), h = Math.sin(PI * Math.pow(q, .82)) * (2.7 * s) * (1 - .25 * q); f.p.x = lerp(f.from.x, f.to.x, e); f.p.z = lerp(f.from.z, f.to.z, e); const gy = ground(f.p.x, f.p.z); f.lift = h; f.p.y = lerp(f.from.y, gy, ss(0, .25, q)) + h; f.yaw = f.y0 + wrap(r.yaw + (this.v > .1 ? this.v * .02 : 0) - f.y0) * ss(.1, .9, q); f.pitch = q < .32 ? lerp(f.p0, .62, ss(0, .32, q)) : lerp(.62, -.07, ss(.32, .93, q)); f.nx *= 1 - ss(0, .3, q); f.nz *= 1 - ss(0, .3, q);
        if (q >= 1) { f.sw = false; f.lift = 0; f.pitch = 0; this.settle(f); this.land(f); }
      }
    }
    this.idle = moving || busy ? 0 : this.idle + dt;
    // --- the body hangs over the feet that carry it
    let wx = 0, wz = 0, ws = 0, gy = 0; for (const L of LEGS) { const f = this.feet[L], h = this.home(L, _v), w = f.load * f.load; wx += (f.p.x - h.x) * w; wz += (f.p.z - h.z) * w; ws += w; } wx /= ws; wz /= ws; let lx = 0, lz = 0; for (const L of LEGS) { const f = this.feet[L], h = this.home(L, _v), w = 1 - f.load; lx -= (h.x - r.x) * w; lz -= (h.z - r.z) * w; }
    const idleSway = moving ? 0 : Math.sin(tt * .55) * .30 * s, cs = Math.cos(r.yaw), sn = Math.sin(r.yaw), tx = wx * .30 + lx * .27 + idleSway * cs, tz = wz * .30 + lz * .27 - idleSway * sn, K = this.o.calf ? 7 : 2.6, C = this.o.calf ? 4.6 : 2.7; this.cvx += ((tx - this.cx) * K - this.cvx * C) * dt; this.cvz += ((tz - this.cz) * K - this.cvz * C) * dt; this.cx += this.cvx * dt; this.cz += this.cvz * dt; this.pos.set(r.x + this.cx, 0, r.z + this.cz);
    // height: as tall as the most stretched leg allows
    const e = 5 * s, gA = (ground(r.x + sn * e, r.z + cs * e) + ground(r.x - sn * e, r.z - cs * e) + ground(r.x + cs * e, r.z - sn * e) + ground(r.x - cs * e, r.z + sn * e)) / 4; const tip = this.st === 'drink' ? ss(.5, 4, this.tm) : 0, drop = moving ? .55 : .25, bob = moving ? Math.sin(this.ph * 8 * PI + .7) * .16 : Math.sin(tt * .9) * .03; let top = gA + this.hipH() + (-drop + bob + tip * .75) * s;
    for (const L of LEGS) { const f = this.feet[L]; if (f.load < .5) continue; const h = this.kit.leg[L], hx = this.pos.x + (h.home.x > 0 ? 1.75 : -1.75) * s * cs + (h.home.z > 0 ? 2.75 : -2.75) * s * sn, hz = this.pos.z - (h.home.x > 0 ? 1.75 : -1.75) * s * sn + (h.home.z > 0 ? 2.75 : -2.75) * s * cs, d = Math.hypot(hx - f.p.x, hz - f.p.z), ml = this.maxLeg(L) * 1.02, up = Math.sin(f.pitch) * PIVOT * s; top = Math.min(top, f.p.y + up + ANKLE * s + Math.sqrt(Math.max(1, ml * ml - d * d)) - this.kit.h[this.kit.leg[L].id.hip].y * s + (1 - this.lk) * 0); }
    this.bodyY = this.bodyY === null ? top : damp(this.bodyY, top, 3.2, dt); this.pos.y = this.bodyY;
    // --- lean: the hip on the lifted side sinks, shoulders and hips turn against each other
    const F = this.feet, sr = ((1 - F.LF.load) + (1 - F.LB.load) - (1 - F.RF.load) - (1 - F.RB.load)), sp = ((1 - F.LF.load) + (1 - F.RF.load) - (1 - F.LB.load) - (1 - F.RB.load)); this.roll = damp(this.roll, sr * .058 + (moving ? 0 : Math.sin(tt * .55) * .012), 2.2, dt); this.pit = damp(this.pit, sp * .032 - tip * .05, 2.0, dt);
    const D = this.D, P = this.P, ix = k.ix, S = this.S, set = (i, p, q, sc = null) => { const a = k.par[i]; P[i].subVectors(k.h[i], k.h[a]).applyQuaternion(D[a]).add(P[a]); if (p) P[i].add(p); D[i].copy(D[a]).multiply(q); S[i] = sc; };
    D[0].identity(); P[0].set(0, 0, 0); S[0] = null; const B = ix.body; P[B].copy(k.h[B]); rot(this.pit, 0, this.roll, D[B]); const twist = Math.sin(this.ph * PI * 2 + .4) * .045 * clamp(this.v), br = Math.sin(tt * 2 * PI / 7.5); set(ix.rump, null, rot(-.012, -twist, this.roll * .25, _q)); set(ix.chest, null, rot(.012, twist, -this.roll * .25, _q)); set(ix.belly, null, _q.identity(), [1 + .030 * br, 1 + .055 * br, 1 + .02 * br]);
    this.neck(dt, pose, tt, moving); for (const L of LEGS) this.limb(L);
    // --- curtains trail behind the body like a slow pendulum
    const nx = this.pos.x, ny = this.pos.y, nz = this.pos.z; if (this.old && dt > 0) { const ax = (nx - this.old.x) / dt, az = (nz - this.old.z) / dt, l = this.lagP, lv = this.lagV, w2 = 1.35 / Math.sqrt(s); const gx = -ax * .95 * s - this.roll * 9 * cs * s, gz = -az * .95 * s + this.roll * 9 * sn * s; lv.x += ((gx - l.x) * w2 - lv.x * .62) * dt; lv.z += ((gz - l.z) * w2 - lv.z * .62) * dt; l.x += lv.x * dt; l.z += lv.z * dt; l.y = Math.hypot(l.x, l.z) * .22; } this.old = this.old || V(); this.old.set(nx, ny, nz); this.u.lag0.copy(this.u.lag); this.u.lag.copy(this.lagP); if (this.o.calf) this.u.lag.y += 2.5; this.write(dt);
  }
  hipH() { return this.lk === 1 ? 0 : -(33.6 * (1 - this.lk)) * this.s; }
  maxLeg(L) { const g = this.kit.leg[L]; return (g.a.length() + g.b.length() + g.c.length()) * this.lk * this.s; }
  neck(dt, pose, tt, moving) {
    const k = this.kit, G = this.G, s = this.s, D = this.D, P = this.P, S = this.S, ch = k.ix.chest, r = this.root, st = this.st, drink = st === 'drink' ? ss(.2, 5.2, this.tm) : 0;
    // where to look: now and then around, to the player when curious or startled
    const L = this.look; L.t -= dt; if (L.t < 0) { L.t = 3.5 + this.R() * 6; L.yw = (this.R() * 2 - 1) * (moving ? .55 : 1.0); L.pt = (this.R() - .6) * .35; } let yw = L.yw || 0, pt = L.pt || 0, foc = 0; const p = G.player?.p; let tgt = null; if (this.alert > 0 && this.al <= 0) tgt = this.ax; else if (st === 'peer' && p) tgt = p; if (this.al > 0) this.al -= dt; if (this.alert > 0 && p && tgt) tgt = p;
    if (tgt) { const dx = tgt.x - this.headP.x, dz = tgt.z - this.headP.z, bx = tgt.x - r.x, bz = tgt.z - r.z; yw = clamp(wrap(Math.atan2(bx, bz) - r.yaw), -1.9, 1.9); pt = -Math.atan2(this.headP.y - tgt.y - 1.6, Math.max(4, Math.hypot(dx, dz))); foc = 1; }
    if (st === 'drink') { yw = 0; foc = 0; pt = 0; } const calm = 1 - drink;
    const kk = this.o.calf ? 9 : 2.3; // springs: the base leads, the head arrives late
    for (let i = 0; i <= NN; i++) { const f = i / NN, wv = Math.sin(tt * .8 - i * .42) * .020 * calm + (moving ? Math.sin(this.ph * 4 * PI - i * .32) * (.020 + .022 * f) : 0); let a = pose[i] + wv + this.habit * Math.sin(PI * Math.min(1, f * 1.25)) * calm; if (i === NN) a = foc ? lerp(a, pt + .10, .92) : a + pt; else if (foc && i > 5) a = lerp(a, pt * .5 + a * .5, (f - .5) * 1.2); const y = i === NN ? yw * (foc ? 1 : .9) + foc * .62 * (this.id % 2 ? 1 : -1) : yw * Math.pow(f, 1.4) * .85 + Math.sin(tt * .47 - i * .35) * .045 * calm + (moving ? Math.sin(this.ph * 2 * PI - i * .28) * .045 * f : 0); const kf = kk * (1.25 - .45 * f), cf = 2 * Math.sqrt(kf) * .82; this.thv[i] += ((a - this.th[i]) * kf - this.thv[i] * cf) * dt; this.th[i] += this.thv[i] * dt; this.psv[i] += ((y - this.ps[i]) * kf - this.psv[i] * cf) * dt; this.ps[i] += this.psv[i] * dt; }
    // drinking: stretch until the bell sits in the water
    let base = 0, len = 0; for (let i = 0; i < NN; i++) len += k.nk[i].l * Math.sin(this.th[i]); const at = _w.copy(k.h[k.nk[0].i]); const want = st === 'drink' ? seaUnder(this.mouthP.x, this.mouthP.z) + .02 * s : 0; let str = 1; if (st === 'drink') { base = this.pos.y + (at.y - k.h[k.ix.chest].y + k.h[k.ix.chest].y) * s; const g = (want - base - k.mouth * s * Math.sin(this.th[NN])) / (len * s * this.nkS); str = lerp(1, clamp(g, .9, 1.5), ss(1.2, 5.6, this.tm)); } this.str = damp(this.str, str, st === 'drink' ? 4 : 1.1, dt); const sx = this.str * this.nkS, thn = Math.pow(this.str, -.55);
    let q0 = D[ch], first = true; for (let i = 0; i < NN; i++) { const n = k.nk[i], q = D[n.i]; if (first) { P[n.i].subVectors(k.h[n.i], k.h[ch]).applyQuaternion(D[ch]).add(P[ch]); first = false; } else { const m = k.nk[i - 1]; P[n.i].copy(m.d).multiplyScalar(m.l * sx).applyQuaternion(D[m.i]).add(P[m.i]); } _q.setFromAxisAngle(Y, this.ps[i]); _q2.setFromAxisAngle(X, n.th - this.th[i]); q.copy(D[k.ix.body]).slerp(_id, .5).multiply(_q).multiply(_q2); S[n.i] = [n.d, sx, thn]; }
    const h = k.ix.head, m = k.nk[NN - 1]; P[h].copy(m.d).multiplyScalar(m.l * sx).applyQuaternion(D[m.i]).add(P[m.i]); _q.setFromAxisAngle(Y, this.ps[NN]); _q2.setFromAxisAngle(X, k.hdTh - this.th[NN]); D[h].copy(_q).multiply(_q2); const hs = this.o.calf ? 1.55 : 1; S[h] = [hs, hs, hs];
    // the bell opens in the water and works with every gulp
    const inSea = st === 'drink' && this.tm > 5.4; if (st === 'drink' && this.tm > 5.0 && !this.wet) { this.wet = 1; this.splash(1.1); } if (this.wet && st !== 'drink') { this.wet = 0; this.splash(.8); this.G.drops?.burst(this.mouthP, 90, 2.6, { life: 3.2, size: .10, lift: 5, spread: 2.4 * s, glow: .15 }, [0, -.7, 0], this.R); }
    if (inSea && this.tm < 15) { this.sip -= dt; if (this.sip < 0) { this.sip = 2.15; const j = this.pl.indexOf(-1); if (j >= 0) this.pl[j] = 1.04; this.splash(.75); this.gl = 1; } } if (inSea) ring[this.id % 6].value.set(this.mouthP.x, this.mouthP.z, .10 + .05 * this.gl + .02 * Math.sin(tt * 3), .42 + .40 * this.gl); this.gl = damp(this.gl, 0, 2.2, dt); for (let j = 0; j < 4; j++) if (this.pl[j] >= 0) { this.pl[j] -= dt * lerp(.16, .27, 1 - this.pl[j]); if (this.pl[j] < 0) this.pl[j] = -1; } this.u.pulse.fromArray(this.pl); this.wake = damp(this.wake, this.pl.some(x => x >= 0) ? 1 : 0, 3, dt); this.u.wake = this.wake;
    this.lip = damp(this.lip, inSea ? 1.10 - .16 * this.gl : st === 'leave' && this.tm > 3 && this.tm < 5.5 ? 1.18 : .90 + .03 * Math.sin(tt * 1.3), 5, dt); const lp = k.ix.lip; P[lp].copy(k.hd).multiplyScalar(hs).applyQuaternion(D[h]).add(P[h]); D[lp].copy(D[h]); S[lp] = [hs * this.lip, hs * this.lip, hs]; const fl = clamp(this.alert > 0 ? .55 : st === 'leave' ? .4 : 0) ; this.gf = damp(this.gf || 0, fl, 3, dt); for (const [n, m2] of [['gill_L', 1], ['gill_R', -1]]) { const i = k.ix[n]; P[i].subVectors(k.h[i], k.h[h]).multiplyScalar(hs).applyQuaternion(D[h]).add(P[h]); rot(Math.sin(tt * 1.1 + m2) * .07 - this.gf * .2, m2 * (Math.sin(tt * .9 + m2) * .10 + this.gf * .75), 0, _q); D[i].copy(D[h]).multiply(_q); S[i] = [hs, hs, hs]; }
  }
  splash(w) { const G = this.G, m = this.mouthP, y = seaUnder(m.x, m.z); if (G.fx?.hitSea) G.fx.hitSea(m.x, m.z, w); else { const r = ring[_ri = (_ri + 1) % 6]; r.value.set(m.x, m.z, 0, w); } G.drops?.burst(_v.set(m.x, y - .4, m.z), Math.round(46 * w), 3.2 * this.s, { life: 2.6, size: .11, lift: 3.5, spread: 2.6 * this.s, glow: .25 }, [0, -.5, 0], this.R); }
  land(f) {
    const G = this.G, s = this.s, P = G.player?.p; if (!this.far) { G.drops?.burst(_w.copy(f.p).setY(f.p.y + .25), Math.round(34 * s), 2.4 * Math.sqrt(s), { life: 2.4, size: .04, lift: 2.6, spread: 3.2 * s, glow: .05 }, [0, .9, 0], this.R); G.fx?.rings.add(f.p, 4.2 * s, .9, this.R()); }
    if (P) { const d = Math.hypot(P.x - f.p.x, P.z - f.p.z), q = ss(46, 3, d) * s; if (q > .01) { G.player.shake = Math.min(1.1, (G.player.shake || 0) + q * .55); G.player.land?.kick(0, -q * .35, 0); } } G.sound?.giant?.(f.p, s);
  }
  // solve one leg: fold knee and hock until the chain has the right length, then swing it onto the foot
  limb(L) {
    const k = this.kit, g = k.leg[L], id = g.id, f = this.feet[L], D = this.D, P = this.P, S = this.S, s = this.s, lk = this.lk, a = k.par[id.hip]; P[id.hip].subVectors(k.h[id.hip], k.h[a]).applyQuaternion(D[a]).add(P[a]);
    // foot in the body's own space
    const r = this.root, c = Math.cos(r.yaw), sn = Math.sin(r.yaw), wx = f.p.x - this.pos.x, wy = f.p.y - this.pos.y, wz = f.p.z - this.pos.z, F = _foot.set((wx * c - wz * sn) / s, wy / s, (wx * sn + wz * c) / s); rot(0, f.yaw - r.yaw, 0, _qf); _q.setFromAxisAngle(_v.set(Math.cos(r.yaw), 0, Math.sin(r.yaw)), f.nx); _q2.setFromAxisAngle(_v.set(-Math.sin(r.yaw), 0, Math.cos(r.yaw)), f.nz); _qf.premultiply(_q).premultiply(_q2); _qp.setFromAxisAngle(X, f.pitch);
    const an = P[id.foot]; if (f.lift > 0) an.set(0, ANKLE, 0).applyQuaternion(_q.copy(_qf).multiply(_qp)).add(F); else an.set(0, ANKLE, -PIVOT).applyQuaternion(_qp).add(_v.set(0, 0, PIVOT)).applyQuaternion(_qf).add(F); if (f.lift > 0) { const b = ss(0, .8 * s, f.lift); _v.set(0, ANKLE, -PIVOT).applyQuaternion(_qp).add(_w.set(0, 0, PIVOT)).applyQuaternion(_qf).add(F); an.lerp(_v, 1 - b); }
    const tg = _tg.subVectors(an, P[id.hip]); this.chain(g, .07 * g.sg, -.08 * g.sg, _ch); const rt = clamp(tg.length() / lk / _ch.length(), .95, 1.045), lk2 = lk * rt, want = tg.length() / lk2; // fold angle by bisection, from the angle where the chain is longest: only beyond that does it shrink as it folds
    const sg = g.sg, fold = f.sw ? Math.sin(PI * clamp(f.q * 1.05)) * .55 : 0, ka = 1, kb = 1.12 + fold; let lo = -.16, hi = 1.5; { let p = -.16, q = .5; for (let i = 0; i < 10; i++) { const u = p + (q - p) * .382, v = p + (q - p) * .618; this.chain(g, u * ka * sg, -u * kb * sg, _ch); const lu = _ch.lengthSq(); this.chain(g, v * ka * sg, -v * kb * sg, _ch); if (lu < _ch.lengthSq()) p = u; else q = v; } lo = (p + q) / 2; } for (let i = 0; i < 13; i++) { const m = (lo + hi) / 2; this.chain(g, m * ka * sg, -m * kb * sg, _ch); if (_ch.length() > want) lo = m; else hi = m; } const m = (lo + hi) / 2, t1 = m * ka * sg, t2 = -m * kb * sg; this.chain(g, t1, t2, _ch);
    const base = _qb.copy(D[a]).slerp(_id, .35), aim = _q.setFromUnitVectors(_v.copy(_ch).applyQuaternion(base).normalize(), _w.copy(tg).normalize()); D[id.hip].copy(aim).multiply(base); D[id.mid].copy(D[id.hip]).multiply(_q2.setFromAxisAngle(X, t1)); D[id.low].copy(D[id.hip]).multiply(_q2.setFromAxisAngle(X, t2));
    P[id.knee].copy(g.a).multiplyScalar(lk2).applyQuaternion(D[id.hip]).add(P[id.hip]); P[id.mid].copy(P[id.knee]); D[id.knee].copy(D[id.hip]).slerp(D[id.mid], .5); P[id.hock].copy(g.b).multiplyScalar(lk2).applyQuaternion(D[id.mid]).add(P[id.mid]); P[id.low].copy(P[id.hock]); D[id.hock].copy(D[id.mid]).slerp(D[id.low], .5);
    D[id.foot].copy(_qf).multiply(_qp); P[id.ankle].set(0, .55, 0).applyQuaternion(D[id.low]).add(an); D[id.ankle].copy(D[id.low]).slerp(D[id.foot], .45); { const w = lk === 1 ? 1 : 1.28; S[id.hip] = [g.da, lk2, w]; S[id.mid] = [g.db, lk2, w]; S[id.low] = [g.dc, lk2, w]; S[id.knee] = S[id.hock] = lk === 1 ? null : [1.30, .85, 1.30]; }
    // toes: spread flat under load, hang and curl in the air
    const w = f.load, sp = 1 + .075 * ss(.2, 1, w) - .03, air = 1 - ss(0, .35, w), dr = f.sw ? .24 * ss(0, .25, f.q) * (1 - ss(.74, .98, f.q)) : 0; S[id.foot] = [sp, 1.03 - .07 * ss(.2, 1, w), sp]; S[id.ankle] = null; for (let i = 0; i < 5; i++) { const t = id['toe' + i], an2 = g.toes[i]; P[t].subVectors(k.h[t], k.h[id.foot]); P[t].x *= sp; P[t].z *= sp; P[t].applyQuaternion(D[id.foot]).add(an); _v.set(Math.cos(an2), 0, -Math.sin(an2)); _q.setFromAxisAngle(_v, dr * (1 + .12 * Math.sin(i * 2.4)) - f.pitch * (f.sw ? 0 : Math.max(0, Math.cos(an2))) * 1.0); _q2.setFromAxisAngle(Y, -an2 * .10 * air * (i ? 1 : 0)); D[t].copy(D[id.foot]).multiply(_q2).multiply(_q); S[t] = [sp, 1.03 - .07 * w, sp]; }
  }
  chain(g, t1, t2, o) { const b = g.b, c = g.c, c1 = Math.cos(t1), s1 = Math.sin(t1), c2 = Math.cos(t2), s2 = Math.sin(t2); return o.set(g.a.x + b.x + c.x, g.a.y + b.y * c1 - b.z * s1 + c.y * c2 - c.z * s2, g.a.z + b.y * s1 + b.z * c1 + c.y * s2 + c.z * c2); }
  // hand every bone its place in the world
  write() {
    const s = this.s, c = Math.cos(this.root.yaw) * s, n = Math.sin(this.root.yaw) * s, ox = this.pos.x, oy = this.pos.y, oz = this.pos.z, k = this.kit; for (let i = 0; i < this.bones.length; i++) {
      const q = this.D[i], p = this.P[i], S = this.S[i], x = q.x, y = q.y, z = q.z, w = q.w; let m00 = 1 - 2 * (y * y + z * z), m01 = 2 * (x * y - z * w), m02 = 2 * (x * z + y * w), m10 = 2 * (x * y + z * w), m11 = 1 - 2 * (x * x + z * z), m12 = 2 * (y * z - x * w), m20 = 2 * (x * z - y * w), m21 = 2 * (y * z + x * w), m22 = 1 - 2 * (x * x + y * y);
      if (S) { if (S[0].isVector3) { const d = S[0], a = S[1] - S[2], b = S[2], d0 = m00 * d.x + m01 * d.y + m02 * d.z, d1 = m10 * d.x + m11 * d.y + m12 * d.z, d2 = m20 * d.x + m21 * d.y + m22 * d.z; m00 = m00 * b + d0 * d.x * a; m01 = m01 * b + d0 * d.y * a; m02 = m02 * b + d0 * d.z * a; m10 = m10 * b + d1 * d.x * a; m11 = m11 * b + d1 * d.y * a; m12 = m12 * b + d1 * d.z * a; m20 = m20 * b + d2 * d.x * a; m21 = m21 * b + d2 * d.y * a; m22 = m22 * b + d2 * d.z * a; } else { m00 *= S[0]; m10 *= S[0]; m20 *= S[0]; m01 *= S[1]; m11 *= S[1]; m21 *= S[1]; m02 *= S[2]; m12 *= S[2]; m22 *= S[2]; } }
      const e = this.bones[i].matrixWorld.elements; e[0] = c * m00 + n * m20; e[1] = s * m10; e[2] = -n * m00 + c * m20; e[4] = c * m01 + n * m21; e[5] = s * m11; e[6] = -n * m01 + c * m21; e[8] = c * m02 + n * m22; e[9] = s * m12; e[10] = -n * m02 + c * m22; e[12] = c * p.x + n * p.z + ox; e[13] = s * p.y + oy; e[14] = -n * p.x + c * p.z + oz;
    }
    this.posed++; const h = this.bones[k.ix.head].matrixWorld; this.headP.setFromMatrixPosition(h); const hs = this.o.calf ? 1.55 : 1; this.mouthP.copy(k.hd).normalize().multiplyScalar(k.mouth); this.mouthP.applyMatrix4(h); this.centre.set(ox, oy + 26 * s, oz);
  }
  // level of detail and what the shadow rings see
  show(cam, fr) {
    const c = cam.position, s = this.s, d = Math.max(0, Math.hypot(c.x - this.pos.x, c.z - this.pos.z) - 6 * s), y = this.pos.y; _sph.center.set(this.pos.x, y + 27 * s, this.pos.z); _sph.radius = 36 * s; const front = fr.intersectsSphere(_sph), hid = front && c.z >= -515 && hills.hide(this.pos.x, y + 66 * s, this.pos.z, 17 * s), seen = front && !hid, z = d * cam.fov / 74 * Math.sqrt(fine.easy), l = this.lod < 1 ? (z > 44 ? 1 : 0) : (z < 39 ? 0 : 1); this.lod = l; this.seen = seen; this.dist = d; this.far = d > 90;
    for (const m of this.meshes) { const u = m.userData; if (u.cast) { m.layers.mask = (d < 60 ? 2 : 0) | (d < 150 ? 4 : 0); m.visible = d < 150 && !(u.small && level.cpu > 1); } else { m.visible = front && u.lod === l && !(u.small && z > SMALL[level.cpu]); m.layers.mask = hid ? 16 : 1; } } // behind a hill: only the puddles' picture from above draws it, it has no hills
    // the shortest triangle list that still looks the same from here. The eye is moved into the resting animal, bone by bone, so the distance is right for a raised foot and a lowered head too
    const per = fine.per(cam.fov), eye = this.eyes; if (front) for (let i = 0; i < this.bones.length; i++) eye[i].copy(c).applyMatrix4(_im.multiplyMatrices(this.bones[i].matrixWorld, this.kit.inv[i]).invert());
    for (const m of this.meshes) if (m.visible) { const u = m.userData; if (u.cast) { off(m.geometry, fine.ring(d < 60 ? 1 : 2) / s); continue; } let near = 1e9; const bx = u.boxes; for (let i = 0; i < bx.length; i++) near = Math.min(near, bx[i][1].distanceToPoint(eye[bx[i][0]])); off(m.geometry, per * Math.max(.3, near * .9 - u.sway)); } return seen || d < 200;
  }
}
const _root = { x: 0, z: 0, yaw: 0 }, _id = Q(), _foot = V(), _qf = Q(), _qp = Q(), _qb = Q(), _tg = V(), _ch = V(), _sph = new THREE.Sphere(), _fr = new THREE.Frustum(), _pm = new THREE.Matrix4(), _im = new THREE.Matrix4(); let _ri = 0;
const CELL = 10, grid = new Map(); let built = -1; const none = [];
function near(x, z) { if (built !== solids.length) { grid.clear(); for (const s of solids) if (s[2] > .75 && s[1] < -325 && s[1] > -405) { const r = s[2] + 2; for (let i = Math.floor((s[0] - r) / CELL); i <= Math.floor((s[0] + r) / CELL); i++) for (let j = Math.floor((s[1] - r) / CELL); j <= Math.floor((s[1] + r) / CELL); j++) { const k = i * 4096 + j; if (!grid.has(k)) grid.set(k, []); grid.get(k).push(s); } } built = solids.length; } return grid.get(Math.floor(x / CELL) * 4096 + Math.floor(z / CELL)) || none; }
const SMALL = [1e9, 140, 90, 60]; // no plants and barnacles on their backs from here on, by level.cpu
const HALF = [1e9, 90, 45, 30]; // further away than this many metres a Stilt moves every second picture only, by level.cpu. They are slow, their feet take two seconds for a step
export async function makeStilts(G) {
  await W.ocean.image.decode?.().catch(() => {}); /* off the main thread */ readWaves(); const kit = await Kit.load(), herd = [], mk = o => { const s = new Stilt(G, kit, herd.length, o); herd.push(s); return s; };
  const mum = mk({ loop: 0, at: .90, scale: 1.02, next: 60 }); mk({ loop: 1, at: .30, scale: 1.0, tint: [1.0, .93, .90], next: 20 }); mk({ loop: 0, at: .40, scale: 1.05, tint: [.94, .97, 1.02], next: 34 }); mk({ loop: 1, at: .80, scale: .96, tint: [1.02, .95, .97], next: 3 }); mk({ loop: 0, at: 0, scale: .42, calf: true, mother: mum, side: -3, tint: [1.10, .93, .92], next: 16 });
  for (const s of herd) s.herd = herd; let ammo = null, acc = 0;
  const reset = () => { for (const s of herd) s.reset(); mum.put(mum.d); herd[4].put(mum.d - 12.5); ammo = null; for (const s of herd) s.step(1 / 60); };
  const update = dt => {
    const cam = G.cam, P = G.player?.p; _pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); _fr.setFromProjectionMatrix(_pm, cam.coordinateSystem); hills.from(cam.position.x, cam.position.y, cam.position.z); if (!G.fx?.hitSea) for (const r of ring) { r.value.z += dt; r.value.w *= Math.exp(-dt * .9); }
    const a = G.gun?.ammo; if (a !== undefined) { if (ammo !== null && a < ammo && P) startle(P); ammo = a; }
    for (const s of herd) if (s.show(cam, _fr)) { const l = level.cpu; if (s.dist > HALF[l] && ++s.turn % (s.seen ? 2 : 3)) { s.owe += dt; s.u.lag0.copy(s.u.lag); continue; } s.step(dt + s.owe); s.owe = 0; }
    // the three nearest feet press the plants down, and nobody walks through a leg
    const F = []; for (const s of herd) for (const L of LEGS) { const f = s.feet[L]; F.push([Math.hypot(f.p.x - cam.position.x, f.p.z - cam.position.z), f, s.s]); } F.sort((x, y) => x[0] - y[0]); for (let i = 0; i < 3; i++) { const [, f, s] = F[i]; push[i + 1].value.set(f.p.x, f.p.y, f.p.z, 2.7 * s * (1 - ss(.3, 1.6, f.lift / s))); }
    if (P) for (const [d, f, s] of F) { if (d > 6) break; const r = .95 * s + .3, dx = P.x - f.p.x, dz = P.z - f.p.z, q = Math.hypot(dx, dz); if (q < r && q > 1e-3 && f.lift < 1.2 * s && P.y < f.p.y + 3) { P.x += dx / q * (r - q); P.z += dz / q * (r - q); } }
  };
  const startle = p => { for (const s of herd) if (Math.hypot(p.x - s.pos.x, p.z - s.pos.z) < 75) s.startle(p); };
  reset(); return { update, reset, list: herd, startle };
}
