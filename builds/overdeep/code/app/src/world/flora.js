// Plants, trees, corals and rocks: loading, materials, scattering and chunked instancing.
import * as THREE from 'three/webgpu';
import { Fn, bool, vec2, vec3, vec4, float, uv, attribute, storage, select, positionPrevious, normalGeometry, positionGeometry, positionLocal, positionWorld, normalLocal, texture, mix, smoothstep, sin, cos, normalView, positionViewDirection, faceDirection, uniform, max, min, clamp, instanceIndex, varying, normalMap, cameraPosition, screenCoordinate, interleavedGradientNoise, fract, step, abs, hash, modelWorldMatrix, vertexColor, normalWorldGeometry, normalWorld, cameraViewMatrix, normalize, dot, exp } from 'three/tsl';
import { W, U, T, A, SUN, ground, uvw } from '../core/env.js';
import { lay, L, mossTint } from './terrain.js';
import { extra } from '../core/ambient.js';
import { view, shade } from '../core/many.js'; import { hills } from '../core/hills.js'; import { fine, open } from '../core/fewer.js'; import { share, fresh } from '../core/lean.js'; import { L as level } from '../core/level.js';
import { file } from '../core/pictures.js'; import { json, bytes, drop } from '../core/net.js';
const F = 'assets/flora/';
export const wind = uniform(1), push = Array.from({ length: 4 }, () => uniform(new THREE.Vector4(0, -999, 0, 0))); // push: walkers bend the plants, xyz radius
// leaves let the sun through: extra light when it comes from behind
class LeafModel extends THREE.PhysicalLightingModel {
  constructor(t) { super(); this.t = t; }
  direct(d, b) { const { lightDirection: l, lightColor: c, reflectedLight: r } = d; const back = normalView.dot(l).negate().saturate(), eye = positionViewDirection.dot(l.negate()).saturate(); r.directDiffuse.addAssign(c.mul(this.t).mul(back.mul(.42).add(eye.pow(5).mul(.55)).add(.05))); super.direct(d, b); }
  // light that has already bounced around inside the crown, and sky light coming through from the far side
  indirectDiffuse(b) { super.indirectDiffuse(b); const { ambientOcclusion: o, reflectedLight: r } = b.context, up = normalWorld.y.mul(-.5).add(.5); r.indirectDiffuse.addAssign(this.t.mul(U.sun.mul(U.sunI).mul(.030).mul(U.scatter).add(U.ambTop.mul(up.mul(.30).add(.05)))).mul(o.mul(.75).add(.25))); }
}
export class LeafMaterial extends THREE.MeshStandardNodeMaterial { static get type() { return 'LeafMaterial'; } constructor(p) { super(p); this.through = null; } setupLightingModel() { return new LeafModel(this.through); } }
const RAW = /rock_face|rock_moss_set_02|boulder|cliff|bark|trunk|root|maze|iceplant/; // their surface data loses too much when shrunk
const tex = (u, srgb) => file(u, { srgb, rank: /bark_[ab]/.test(u) && !/pachira/.test(u) ? 1 : 2, kind: !srgb && RAW.test(u) ? 'raw' : 'bc7' });
const cache = new Map(); export const pair = n => { if (!cache.has(n)) cache.set(n, Promise.all([tex(F + n + '_a.png', true), tex(F + n + '_b.png', false)])); return cache.get(n); };
// ---------- instances live in one storage buffer: [x y z scale] [quaternion] [tint rgb, random] [range, height scale, 1 for a large plant, -]
export const STRIDE = 4; let instBuf = null; const slot = () => { if (!instBuf) { instBuf = new THREE.StorageInstancedBufferAttribute(new Float32Array(MAX * STRIDE * 4), 4); } return instBuf; };
const MAX = 90000, rows = () => storage(slot(), 'vec4', MAX * STRIDE).toReadOnly();
export const clock = { prev: uniform(0) }, reach = uniform(1); share([wind, clock.prev, reach, ...push]); // prev: last frame's time, so swaying leaves get true motion vectors. reach: 1, or less on a slow computer, then small plants end sooner. Large ones would be missed
const rot = (q, v) => { const t = q.xyz.cross(v).mul(2); return v.add(t.mul(q.w)).add(q.xyz.cross(t)); };
const bend = (p, w, amp, f, t) => { // wind in metres for a world position
  const q = p.x.mul(.13).add(p.z.mul(.17)).add(p.y.mul(.05)), g = sin(t.mul(.7).add(q.mul(.6))).mul(.5).add(.8), F = k => typeof f === 'number' ? f * k : f.mul(k);
  return vec3(sin(t.mul(f).add(q.mul(3))).mul(.6).add(sin(t.mul(F(2.7)).add(q.mul(9))).mul(.22)), sin(t.mul(F(1.9)).add(q.mul(7))).mul(.18), cos(t.mul(F(.83)).add(q.mul(4))).mul(.55)).mul(g).mul(w).mul(amp).mul(wind);
};
export const vTint = varying(vec4(1), 'vTint'), vFade = varying(float(0), 'vFade').setInterpolation('flat');
// places one instance: scale, turn, stand, sway, bend away from walkers, shrink to nothing at the end of its range
export const stand = (w = float(0), amp = 0, f = 1) => Fn((_, builder) => {
  const id = attribute('iid', 'uint'), k = id.bitAnd(0xffffff).mul(STRIDE).toVar(), B = rows(), a = B.element(k).toVar(), q = B.element(k.add(1)).toVar(), c = B.element(k.add(2)), e = B.element(k.add(3)).toVar();
  const s = a.w.mul(smoothstep(e.x, e.x.mul(.84), a.xz.sub(U.eye.xz).length().div(max(reach, e.z)))).toVar(); // U.eye is the player, also in the shadow passes
  const base = rot(q, positionGeometry.mul(vec3(s, s.mul(e.y), s))).add(a.xyz).toVar(), o = vec3(0).toVar();
  if (amp) { o.assign(bend(base, w, amp, f, T)); for (const h of push) { const d = base.xz.sub(h.xz), l = d.length().max(.05), g = smoothstep(h.w, h.w.mul(.25), l).mul(smoothstep(h.y.add(3.2), h.y.add(.6), base.y)); o.addAssign(vec3(d.x, l.mul(-.45), d.y).div(l).mul(g).mul(w.min(.8)).mul(h.w.mul(.55))); } }
  normalLocal.assign(rot(q, normalGeometry)); vTint.assign(c); vFade.assign(float(id.shiftRight(24)));
  if (builder.needsPreviousData()) positionPrevious.assign(amp ? base.add(o).sub(bend(base, w, amp, f, T)).add(bend(base, w, amp, f, clock.prev)) : base);
  return base.add(o);
})();
// levels of detail swap through a dither that the temporal upscaler blends away
export const dither = () => { const n = interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mul(5.588238))), f = vFade; return f.equal(0).or(select(f.lessThan(128), n.lessThan(f.div(127)), n.greaterThanEqual(f.sub(128).div(127)))); };
const twoSided = (n, s = 1) => normalMap(vec3(n.xy, n.x.mul(2).sub(1).pow(2).add(n.y.mul(2).sub(1).pow(2)).oneMinus().max(.02).sqrt().mul(.5).add(.5)), vec2(s, s));
const vary = (c, t) => c.mul(t.xyz);
// Materials that only differ in pictures and numbers use one shader: the first of a family builds it, the others hand in their own values for every draw.
// _own: these values, _twin: the first of the family, its shadow shader serves all of them
const family = new Map(), join = (key, m, own, make) => { m._own = own; const twin = family.get(key); if (twin) { m._twin = twin; for (const k of twin._shared) m[k] = twin[k]; return m; }
  const v = {}; for (const k in own) v[k] = own[k].isTexture ? null : uniform(own[k]).onObjectUpdate(({ object }) => object.material._own[k]); const pic = (k, at) => texture(own[k], at).onObjectUpdate(({ object }) => object.material._own[k]);
  const nodes = make(v, pic); Object.assign(m, nodes); m._shared = Object.keys(nodes); family.set(key, m); return m; };
export function leafMat(a, b, { through = [1.5, 1.05, .9], amp = .35, f = 1.3, cut = .42, gloss = 1, cast = 1 } = {}) {
  const m = new LeafMaterial({ side: THREE.DoubleSide }); m.name = 'leaf'; m.alphaTest = cut;
  return join('leaf', m, { a, b, through: new THREE.Vector3(...through), amp, f, cut, gloss, cast }, (v, pic) => { const c = pic('a', uv()), n = pic('b', uv()), vc = attribute('vc', 'vec4'), col = vary(c.rgb, vTint).mul(mix(.82, 1.18, vc.z));
    return { maskShadowNode: c.a.greaterThan(v.cut).and(vc.z.lessThan(v.cast)), colorNode: vec4(col.mul(vc.x.mul(.55).add(.45)), 1), opacityNode: c.a, through: col.mul(v.through).mul(vc.x.mul(.7).add(.3)), roughnessNode: n.z.mul(v.gloss).clamp(.22, 1), aoNode: vc.x.mul(n.w), normalNode: twoSided(n, .9), positionNode: stand(vc.y, v.amp, v.f), maskNode: dither() }; });
}
export function solidMat(a, b, { moss = 0, scale = 1, rough = 1, glow = null, two = false } = {}) {
  const m = new THREE.MeshStandardNodeMaterial({ side: two ? THREE.DoubleSide : THREE.FrontSide }); m.name = 'solid';
  return join(glow || (moss ? 'moss' : 'solid'), m, { a, b, moss, scale, rough }, (v, pic) => { const at = moss ? uv() : uv().mul(v.scale), c = pic('a', at), n = pic('b', at), vc = attribute('vc', 'vec4'), t = vTint; let col = vary(c.rgb, t), r = n.z.mul(v.rough).clamp(.12, 1);
    if (moss) { const P = positionWorld, l1 = lay(L.moss, P.xz.add(P.y.mul(.3)), 1.9), k = smoothstep(v.moss.mul(-.35).add(.62), .92, normalWorldGeometry.y.add(texture(W.waves, P.xz.div(3.1).add(P.y.mul(.21))).a.sub(.5).mul(.9))).toVar(); col = mix(col, l1.a.rgb.mul(vec3(.80, 1.05, .92)), k.mul(.92)); r = mix(n.z.mul(v.rough), float(.92), k); }
    return { colorNode: vec4(col, 1), roughnessNode: r, aoNode: vc.x.mul(n.w), normalNode: twoSided(n, 1), positionNode: stand(), maskNode: dither(), maskShadowNode: bool(true), ...glow && { emissiveNode: glow(c, vc, t) } }; });
}
const barkMat = (a, b) => { // bark in two scales, moss and lichen climbing from the ground, wet at the foot
  const m = new THREE.MeshStandardNodeMaterial(), vc = attribute('vc', 'vec4'), t = vTint, P = positionWorld, c = texture(a, uv()), c2 = texture(a, uv().mul(.23)), n = texture(b, uv()), h = P.y.sub(texture(W.hTex, uvw(P.xz)).level(0).r); m.name = 'bark';
  const l = c.rgb.dot(vec3(.33)).mul(c2.rgb.dot(vec3(.33)).mul(1.6).add(.35)), base = mix(vec3(.10, .052, .060), vec3(.66, .43, .39), smoothstep(.02, .36, l)).mul(t.xyz.mul(.4).add(.6)), w = texture(W.waves, vec2(P.x.add(P.z), P.y).div(5.3)).a, fine = texture(W.waves, vec2(P.x.add(P.z).mul(.8), P.y.add(P.x.mul(.3))).div(.83)).a.sub(.5), k0 = smoothstep(14, -1, h).mul(.75).add(w.sub(.5).mul(1.1)).add(normalWorldGeometry.y.mul(.55)).add(float(.42).sub(l).mul(.62)).add(fine.mul(.75)).toVar(), k = smoothstep(.50, .74, k0).toVar(), mossA = mix(lay(L.moss, vec2(P.x.add(P.z).mul(.7), P.y), 1.7).a.rgb, lay(L.moss, P.xz, 1.9).a.rgb, smoothstep(.35, .7, normalWorldGeometry.y.abs())), mossT = mossA.mul(mix(vec3(.62, 1.02, .98), vec3(1.42, 1.12, .58), smoothstep(.32, .68, texture(W.waves, P.xz.div(7.3)).a.add(fine.mul(.5))))).mul(fine.mul(1.3).add(1.25)), mossL = mossT.dot(vec3(.3, .55, .15)), fuzz = float(1).sub(normalView.dot(positionViewDirection).abs()).pow(2.2), mossB = mix(vec3(mossL), mossT, .80).mul(fuzz.mul(.9).add(smoothstep(.95, .62, k0).mul(.45)).add(.92)); // two greens, brighter on thin edges and against the light, like real cushions
  const li = smoothstep(.60, .74, texture(W.waves, vec2(P.x.sub(P.z), P.y).div(2.1)).a.add(l.mul(.12))).mul(.75); m.colorNode = vec4(mix(mix(base, vec3(.20, .46, .44).mul(l.mul(1.6).add(.45)), li.mul(k.oneMinus())), mossB, k), 1); m.roughnessNode = mix(n.z.mul(.9), .95, k).sub(smoothstep(1.6, 0, h).mul(.25)); m.normalNode = twoSided(n, 1.5); m.aoNode = vc.x.mul(.6).add(.4).mul(mix(n.w, fine.mul(1.1).add(.85).clamp(.35, 1), k)); m.positionNode = stand(vc.y, .5, .5); m.maskNode = dither(); m.maskShadowNode = bool(true); return m;
};
const bins = new Map(), loadBin = n => { if (!bins.has(n)) bins.set(n, readBin(n)); const p = bins.get(n); return p; };
const LEAF = ['anthurium_botany_01', 'calathea_orbifolia_01', 'fern_02', 'nettle_plant', 'shrub_02', 'shrub_03', 'shrub_04', 'weed_plant_02', 'shrub_sorrel_01', 'pachira_aquatica_01_leaves', 'pachira_aquatica_01_bark', 'periwinkle_plant', 'crystalline_iceplant', 'cheiridopsis_succulent'], ROCK = ['boulder_01', 'namaqualand_boulder_02', 'namaqualand_boulder_05', 'rock_moss_set_01', 'rock_moss_set_02', 'namaqualand_cliff_01', 'namaqualand_cliff_02', 'rock_face_01', 'rock_face_02', 'root_cluster_01', 'root_cluster_02', 'single_root', 'dead_tree_trunk_02'];
let easy = null; const simple = () => easy ||= bytes(F + 'simple.bin').then(open); // see core/fewer.js
export const prime = () => { for (const p of [loadBin('plants'), loadBin('reef'), simple(), ...['bark', 'canopy', 'kelp', 'fan', 'maze', ...ROCK, ...LEAF, 'lambis_shell'].map(pair)]) p.catch(() => {}); };
async function readBin(n) { const [j, b] = await Promise.all([json(F + n + '.json'), bytes(F + n + '.bin')]); return { j, b }; }
const geoFrom = (b, l, packed, size) => {
  const g = new THREE.BufferGeometry(), n = l.nv, P = new Float32Array(n * 3), N = new Float32Array(n * 3), V = new Float32Array(n * 2), C = new Uint8Array(n * 4), st = packed ? 9 : 8, f = new Float32Array(b, l.v, n * st), u = packed ? new Uint8Array(b, l.v, n * 36) : null;
  for (let i = 0; i < n; i++) { P.set(f.subarray(i * st, i * st + 3), i * 3); N.set(f.subarray(i * st + 3, i * st + 6), i * 3); V.set(f.subarray(i * st + 6, i * st + 8), i * 2); if (u) C.set(u.subarray(i * 36 + 32, i * 36 + 36), i * 4); else { const y = P[i * 3 + 1] / Math.max(.2, size[1]), d = Math.hypot(P[i * 3], P[i * 3 + 2]) / Math.max(.2, size[0]) * 1.6; C[i * 4] = 255 * Math.min(1, .42 + .5 * y + .25 * d); C[i * 4 + 1] = 255 * Math.min(1, y * .8 + d * .25); C[i * 4 + 2] = 128; C[i * 4 + 3] = 255; } }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.BufferAttribute(V, 2)); g.setAttribute('vc', new THREE.BufferAttribute(C, 4, true)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(b, l.i, l.ni), 1)); return g;
};
const pending = []; export const pictured = () => Promise.all(pending); // done when every plant has its own pictures
export const kinds = {}; // name -> { variants: [{ parts: [{ geo:[lod0,lod1..], mat }], size }] }
export async function loadFlora() {
  const [pl, rf, low] = await Promise.all([loadBin('plants'), loadBin('reef'), simple()]);
  // the world is placed and its shaders are made while most pictures are still on their way: until its own pair arrives, a material holds the bark pictures
  const first = await pair('bark'), soon = (m, n) => { pending.push(pair(n).then(([a, b]) => { Object.assign(m._own, { a, b }); fresh(); })); return m; }, leaf = (n, o) => soon(leafMat(...first, o), n), solid = (n, o) => soon(solidMat(...first, o), n); const rock = { moss: .75, rough: 1 }, M = {};
  const jobs = { anthurium_botany_01: () => leaf('anthurium_botany_01', { through: [1.7, .5, .35], gloss: .75 }), calathea_orbifolia_01: () => leaf('calathea_orbifolia_01', { through: [1.5, .5, 1.1], gloss: .7 }), fern_02: () => leaf('fern_02', { through: [.5, 1.6, 1.2], amp: .5 }), nettle_plant: () => leaf('nettle_plant', { through: [1.6, .8, .4] }), shrub_02: () => leaf('shrub_02', { through: [1.6, 1.1, .3] }), shrub_03: () => leaf('shrub_03', { through: [1.6, .4, .8] }), shrub_04: () => leaf('shrub_04', { through: [.8, .9, 1.4] }), weed_plant_02: () => leaf('weed_plant_02', { through: [.9, 1.5, .6] }), shrub_sorrel_01: () => leaf('shrub_sorrel_01', { through: [1.3, 1.5, .4], amp: .15 }), pachira_aquatica_01_leaves: () => leaf('pachira_aquatica_01_leaves', { through: [1.8, .45, .4], amp: .6 }), pachira_aquatica_01_bark: () => solid('pachira_aquatica_01_bark', { moss: .3 }), periwinkle_plant: () => leaf('periwinkle_plant', { through: [.5, 1.3, 1.4], amp: .2 }), crystalline_iceplant: () => leaf('crystalline_iceplant', { through: [1.5, .5, 1.2], amp: .1, gloss: .5 }), cheiridopsis_succulent: () => leaf('cheiridopsis_succulent', { through: [.6, 1.3, 1.2], amp: .05, gloss: .5 }) };
  // cliff scans are open at the back, so both sides are drawn
  for (const n of ROCK) jobs[n] = () => solid(n, /cliff|face/.test(n) ? { ...rock, two: true } : rock); jobs.lambis_shell = () => solid('lambis_shell', { rough: .6 });
  const glowK = U.glow, pulse = t => sin(T.mul(.9).add(t.w.mul(40))).mul(.3).add(.7);
  M.canopy = leaf('canopy', { through: [1.9, .75, .55], amp: .55, f: .8, cut: .4, cast: .46 }); M.bark = barkMat(...first); M.kelp = leaf('kelp', { through: [1.15, .72, .16], amp: 1.5, f: .6, gloss: .8 }); M.stem = solid('kelp', { rough: 1.2, scale: .5 });
  M.fan = leaf('fan', { through: [1.7, .7, .45], amp: .3, gloss: .8, cut: .45 });
  M.maze = solid('maze', { rough: .7, glow: (c, v, t) => vec3(.05, .85, 1.0).mul(c.a.oneMinus().pow(3)).mul(glowK.pow(2)).mul(1.1).mul(pulse(t)) });
  M.tube = solid('maze', { rough: .55, scale: 1.3, glow: (c, v, t) => mix(vec3(.75, .16, 1.0), vec3(1.1, .48, .12), step(.5, t.w)).mul(v.w.pow(1.4)).mul(glowK.mul(1.1).add(.10)).mul(pulse(t)) });
  const bulb = new LeafMaterial(); { const vc = attribute('vc', 'vec4'), t = vTint, hue = mix(vec3(.10, .95, 1.0), vec3(.95, .28, 1.0), step(.62, t.w)); const fc = normalView.dot(positionViewDirection).saturate(), vein = smoothstep(.44, .60, texture(W.caus, vec2(uv().x.mul(3), uv().y.mul(1.4)).add(t.w)).b), core = fc.pow(5); bulb.colorNode = hue.mul(.22).add(.05); bulb.roughnessNode = float(.18); bulb.through = hue; bulb.emissiveNode = mix(hue.mul(hue), hue.add(.35), core).mul(core.mul(3.2).add(fc.pow(1.6).mul(.55)).add(.10)).mul(vein.mul(-.5).add(1)).mul(pulse(t)).mul(glowK.mul(2.4).add(.10)); bulb.positionNode = stand(vc.y, .3, 1.1); bulb.maskNode = dither(); bulb.maskShadowNode = bool(true); bulb.name = 'bulb'; } M.bulb = bulb;
  for (const n in jobs) M[n] = jobs[n]();
  for (const [src, packed] of [[pl, false], [rf, true]]) for (const [id, d] of Object.entries(src.j)) kinds[id] = { variants: d.v.map(v => ({ size: v.size, R: v.R, parts: v.parts.map(p => ({ geo: p.lods.map(l => Object.assign(geoFrom(src.b, l, packed, v.size), { short: low[(packed ? 'reef' : 'plants') + l.v] })), mat: M[p.m] || M[id] })) })) };
  kinds.M = M; return kinds;
}
// ---------- placing
export const solids = []; // x z radius top : for collision and bullets
const inst = [], qq = new THREE.Quaternion(), q2 = new THREE.Quaternion(), vv = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
// light pools of the glowing plants: every lantern adds a soft coloured spot to one small map that all surfaces near the ground read
export const glows = []; const GR = [-76, 76, -54, -528];
export function bakeGlow() {
  const S = 2, w = (GR[1] - GR[0]) * S, h = (GR[2] - GR[3]) * S, d = new Float32Array(w * h * 4); for (const [x, z, s, v] of glows) { const cx = (x - GR[0]) * S, cy = (GR[2] - z) * S, R = (2.6 + s * 1.9) * S, c = v ? [.95, .22, 1.0] : [.06, .85, 1.0], a = .26 * s; for (let j = Math.max(0, Math.floor(cy - R * 2)); j < Math.min(h, cy + R * 2); j++) for (let i = Math.max(0, Math.floor(cx - R * 2)); i < Math.min(w, cx + R * 2); i++) { const q = ((i - cx) ** 2 + (j - cy) ** 2) / (R * R), k = a / (1 + q * 3.2) ** 2 * Math.max(0, 1 - q / 4); for (let e = 0; e < 3; e++) d[(j * w + i) * 4 + e] += c[e] * k; } }
  const f = new Uint16Array(d.length); for (let i = 0; i < d.length; i++) f[i] = THREE.DataUtils.toHalfFloat(d[i]); const t = new THREE.DataTexture(f, w, h, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
  const P = positionWorld, q = vec2(P.x.sub(GR[0]).div(GR[1] - GR[0]), P.z.sub(GR[2]).div(GR[3] - GR[2])), up = P.y.sub(texture(W.hTex, uvw(P.xz)).level(0).r).max(0), ins = smoothstep(0, .04, q.x).mul(smoothstep(1, .96, q.x)).mul(smoothstep(0, .06, q.y)).mul(smoothstep(1, .97, q.y));
  extra.irradiance = (irr, n) => irr.add(texture(t, q).level(0).rgb.mul(exp(up.mul(-.26))).mul(ins).mul(sin(T.mul(.9).add(P.x.mul(.21))).mul(.18).add(1)).mul(U.glow).mul(11).mul(n.y.mul(-.25).add(1)));
}
export function put(kind, vi, x, y, z, yaw, s, { tilt = null, tint = [1, 1, 1], rnd = Math.random(), range = [30, 90], shadow = 2, solid = 0, sy = 1 } = {}) {
  const v = kinds[kind].variants[vi]; qq.setFromAxisAngle(Y, yaw); if (tilt) { q2.setFromUnitVectors(Y, vv.set(...tilt).normalize()); qq.premultiply(q2); }
  const h = v.size[1] * s * sy, r = .5 * Math.hypot(v.size[0] * s, h, v.size[2] * s) * 1.12 + .2, up = vv.set(0, h * .5, 0).applyQuaternion(qq);
  if (kind === 'lantern') glows.push([x, z, s, rnd > .62 ? 1 : 0]); inst.push({ v, x, y, z, s, q: qq.toArray(), tint, rnd, range, shadow, sy, cx: x + up.x, cy: y + up.y, cz: z + up.z, r, top: tilt ? y + up.y + r : y + h + .5, wide: tilt ? r : .56 * Math.hypot(v.size[0], v.size[2]) * s + .2 }); if (solid) solids.push([x, z, solid * s, y + h]);
}
const CELL = 24, WORTH = [2000, 3000, 6000, 12000]; // WORTH: triangles that cost as much as one draw, by level.cpu
// How far small plants reach, by level.cpu and level.card, and which small plants no longer throw a shadow (radius in metres) in the middle and in the near ring. Both change slowly, so plants shrink away one by one far from the player
const REACH = [1, .92, .8, .66], REACHC = [1, 1, 1, 1, .95, .9, .8, .7], TINY = [0, 0, .55, 1], TINYC = [0, 0, 0, 0, .4, .6, .8, 1], TINY0 = [0, 0, 0, .3], tiny = [0, 0, 0, 0]; let last = -1;
const ease = t => { const dt = last < 0 || Math.abs(t - last) > 1 ? 1e3 : Math.max(0, t - last), go = (a, b, k) => a + Math.max(-k * dt, Math.min(k * dt, b - a)); last = t; reach.value = go(reach.value, Math.min(REACH[level.cpu], REACHC[level.card]), .05); tiny[2] = go(tiny[2], Math.max(TINY[level.cpu], TINYC[level.card]), .1); tiny[1] = go(tiny[1], TINY0[level.cpu], .04); };
// One object per material and view. The processor only writes lists of visible instance numbers and how many of each shape to draw.
export function commit(parent, shadow) {
  if (location.search.includes('list')) globalThis.INST = inst.map(o => [Object.entries(kinds).find(([k, q]) => q.variants?.includes(o.v))?.[0], o.x, o.y, o.z, o.s, o.r]); // for tools: what stands where
  inst.sort((a, b) => Math.floor(a.cx / CELL) - Math.floor(b.cx / CELL) || Math.floor(a.cz / CELL) - Math.floor(b.cz / CELL)); const N = inst.length; if (N > MAX) throw new Error('too many instances ' + N);
  const D = slot().array, C = new Float32Array(N * 4), r0 = new Float32Array(N), r1 = new Float32Array(N), r2 = new Float32Array(N), V = new Uint16Array(N), S = new Uint8Array(N), top = new Float32Array(N), wide = new Float32Array(N), inv = new Float32Array(N), big = new Uint8Array(N), vars = [], idx = new Map(), cells = []; let cur = null, ck = '';
  inst.forEach((o, i) => {
    let v = idx.get(o.v); if (v === undefined) { idx.set(o.v, v = vars.length); vars.push({ v: o.v, n: 0, sh: 0, levels: o.v.parts[0].geo.length }); } vars[v].n++; vars[v].sh = Math.max(vars[v].sh, o.shadow); V[i] = v; S[i] = o.shadow;
    r0[i] = o.range[0]; r1[i] = o.range[1]; r2[i] = o.range[2] || (o.shadow > 1 ? 1e5 : o.range[1]); D.set([o.x, o.y, o.z, o.s, ...o.q, ...o.tint, o.rnd, o.shadow > 1 ? 1e6 : r2[i], o.sy, big[i] = o.r > .8 ? 1 : 0, 0], i * 16); C.set([o.cx, o.cy, o.cz, o.r], i * 4); top[i] = o.top; wide[i] = o.wide; inv[i] = 1 / (o.s * Math.max(1, o.sy));
    const k = Math.floor(o.cx / CELL) + '|' + Math.floor(o.cz / CELL); if (k !== ck) { ck = k; cells.push(cur = { a: i, b: i, box: new THREE.Box3(), top: -99 }); } cur.b = i + 1; cur.top = Math.max(cur.top, o.top); cur.box.expandByPoint(vv.set(o.cx - o.r, o.cy - o.r, o.cz - o.r)); cur.box.expandByPoint(vv.set(o.cx + o.r, o.cy + o.r, o.cz + o.r));
  });
  for (const c of cells) { c.s = c.box.getBoundingSphere(new THREE.Sphere()); c.wide = .5 * Math.hypot(c.box.max.x - c.box.min.x, c.box.max.z - c.box.min.z); c.far = 0; for (let i = c.a; i < c.b; i++) c.far = Math.max(c.far, r2[i] + C[i * 4 + 3] + Math.hypot(C[i * 4] - c.s.center.x, C[i * 4 + 2] - c.s.center.z)); }
  slot().needsUpdate = true;
  // every shape of every plant lives in one vertex buffer, so one material is one object per view that carries many draws
  const pool = new Map(); let nv = 0, ni = 0; for (const q of vars) for (const p of q.v.parts) for (const g of p.geo) if (!pool.has(g)) { const l = []; for (const [a, e] of [[g.index.array, 0], ...g.short || []]) { l.push({ a, e, base: nv, first: ni, count: a.length }); ni += a.length; } pool.set(g, l); nv += g.attributes.position.count; if (g.attributes.position.count > 65535) throw new Error('too many corners'); }
  const bP = new Float32Array(nv * 3), bN = new Float32Array(nv * 3), bU = new Float32Array(nv * 2), bC = new Uint8Array(nv * 4), bI = new Uint16Array(ni + (ni & 1)); for (const [g, l] of pool) { const t = g.attributes, o = l[0]; for (const s of l) { bI.set(s.a, s.first); s.a = null; } bP.set(t.position.array, o.base * 3); bN.set(t.normal.array, o.base * 3); bU.set(t.uv.array, o.base * 2); bC.set(t.vc.array, o.base * 4); g.dispose(); }
  // every level of a plant comes in a few versions that look the same from further away. e: how far the surface is off in metres, g: one shape per part, n: triangles
  for (const q of vars) q.looks = Array.from({ length: q.levels }, (_, l) => { const ps = q.v.parts.map(p => pool.get(p.geo[Math.min(l, p.geo.length - 1)])), out = []; for (const e of [...new Set(ps.flatMap(p => p.map(s => s.e)))].sort((a, b) => a - b)) { const g = ps.map(p => p.findLast(s => s.e <= e)), n = g.reduce((a, s) => a + s.count / 3, 0); if (!out.length || n < out.at(-1).n * .75) out.push({ e, g, n }); } return out; });
  const at = { position: new THREE.BufferAttribute(bP, 3), normal: new THREE.BufferAttribute(bN, 3), uv: new THREE.BufferAttribute(bU, 2), vc: new THREE.BufferAttribute(bC, 4, true) }, index = new THREE.BufferAttribute(bI, 1), ball = new THREE.Sphere(new THREE.Vector3(), 1e5);
  // views: 0 the camera, 1..3 the shadow rings. Each has its own list of instance numbers and its own table of draws
  const views = [0, 1, 2, 3].map(w => {
    const byMat = new Map(), draws = [], lists = vars.map(q => { if (w && !q.sh || w === 3 && q.sh < 2) return null; const lv = [], first = w === 3 ? q.levels - 1 : 0;
      for (let l = 0; l < q.levels; l++) { if (l < first) { lv.push(null); continue; } lv.push(q.looks[l].map((s, u) => { const L = { a: new Uint32Array(q.n * (w ? 1 : 2)), n: 0, d: [], e: s.e, t: s.n }; s.g.forEach((g, i) => { const m = q.v.parts[i].mat, k = draws.length; draws.push(g); L.d.push(k); if (!byMat.has(m)) byMat.set(m, []); byMat.get(m).push([l + u / 9, k]); }); return L; })); } return lv; });
    const table = new THREE.IndirectStorageBufferAttribute(new Uint32Array(draws.length * 5), 5), iid = new THREE.InstancedBufferAttribute(new Uint32Array(N * (w ? 1 : 2)), 1); iid.gpuType = THREE.IntType; draws.forEach((g, k) => { table.array[k * 5] = g.count; table.array[k * 5 + 2] = g.first; table.array[k * 5 + 3] = g.base; });
    const objs = [...byMat].map(([mat, ks]) => { const g = new THREE.InstancedBufferGeometry(); g.userData.solo = true; for (const a in at) g.setAttribute(a, at[a]); g.setIndex(index); g.setAttribute('iid', iid); g.instanceCount = 1; g.boundingSphere = ball; g.setIndirect(table, []); const o = new THREE.Mesh(g, mat); o.name = 'plants ' + mat.name; o.frustumCulled = false; o.matrixAutoUpdate = false; o.layers.set(w); o.castShadow = w > 0; o.receiveShadow = true; o.visible = false; o.still = [iid, table]; parent.add(o); ks.sort((a, b) => a[0] - b[0]); return { o, g, ks: ks.map(k => k[1]) }; });
    return { lists, table, iid, objs };
  });
  const flush = w => { const { lists, table, iid, objs } = views[w], t = table.array; let total = 0;
    for (let a = 0; a < lists.length; a++) { const lv = lists[a]; if (lv) for (let b = 0; b < lv.length; b++) { const ls = lv[b]; if (!ls) continue; let c = null; for (let u = ls.length - 1; u >= 0; u--) { const f = ls[u]; if (!f.n) continue; if (c && c.n * (f.t - c.t) < WORTH[level.cpu]) { for (let q = 0; q < c.n; q++) f.a[f.n + q] = c.a[q]; f.n += c.n; c.n = 0; } c = f; } // a draw for a handful of triangles is not worth it, they go with the next better version
      for (let u = 0; u < ls.length; u++) { const l = ls[u], n = l.n, d = l.d; for (let q = 0; q < d.length; q++) { t[d[q] * 5 + 1] = n; t[d[q] * 5 + 4] = total; } if (n) { const a = l.a, to = iid.array; for (let q = 0; q < n; q++) to[total + q] = a[q]; total += n; l.n = 0; } } } } // plain loops: they leave no garbage behind
    if (total > iid.array.length) throw new Error('plant list overflow'); iid.clearUpdateRanges(); iid.addUpdateRange(0, Math.max(1, total)); iid.needsUpdate = true; table.needsUpdate = true;
    for (const m of objs) { const off = m.g.indirectOffset, ks = m.ks; off.length = 0; for (let q = 0; q < ks.length; q++) if (t[ks[q] * 5 + 1]) off.push(ks[q] * 20); m.o.visible = off.length > 0; } return total; };
  const stats = { main: 0, near: 1 }; let pix = 0; const look = (ls, i, a) => { a *= inv[i]; let u = ls.length - 1; while (u && ls[u].e > a) u--; return ls[u]; };
  // choose what the camera sees and at which level, k stretches the ranges
  // no functions or arrays are made inside the loop: with some ten thousand plants a picture that would be 100 MB a second to clean up, and the cleaning shows as a stutter
  // On a slow processor a choice is kept for KEEP pictures (by level.cpu). It is made for a view that is wider all round, and made again at once when the camera has turned by 1.5 degrees or moved by .25 metres, so nothing is ever missing at the edge
  const KEEP = [1, 2, 2, 3], WIDE = .055, kept = { cam: null, n: 0, fov: 0, m: new Float64Array(16) }, turned = e => { const m = kept.m; return e[0] * m[0] + e[1] * m[1] + e[2] * m[2] < .99966 || e[8] * m[8] + e[9] * m[9] + e[10] * m[10] < .99966 || (e[12] - m[12]) ** 2 + (e[13] - m[13]) ** 2 + (e[14] - m[14]) ** 2 > .0625; };
  const seen = (q, x, y, z, r) => { for (let p = 0; p < 24; p += 4) if (q[p] * x + q[p + 1] * y + q[p + 2] * z + q[p + 3] < -r) return false; return true; };
  const cull = (cam, k = 1) => { const every = KEEP[level.cpu], ang = every > 1 ? WIDE : 0, more = ang * 4.6, eye = cam.matrixWorld.elements; if (kept.cam === cam && ++kept.n < every && kept.fov === cam.fov && !turned(eye)) return stats.main; kept.cam = cam; kept.n = 0; kept.fov = cam.fov; kept.m.set(eye); ease(T.value);
    const { pl, ml, mir } = view, ex = cam.matrixWorld.elements[12], ey = cam.matrixWorld.elements[13], ez = cam.matrixWorld.elements[14], list = views[0].lists, zoom = Math.tan(37 * Math.PI / 180) / Math.tan(cam.fov * Math.PI / 360) * stats.near, far = reach.value; pix = fine.per(cam.fov); // near below 1: simpler shapes start closer to the player, for slow computers
    for (let n = 0; n < cells.length; n++) { const c = cells[n], o = c.s.center, hx = o.x - ex, hz = o.z - ez, cf = c.far * k, cr = c.s.radius + more + ang * (Math.sqrt(hx * hx + hz * hz) + Math.abs(o.y - ey)); if (hx * hx + hz * hz > cf * cf || !(seen(pl, o.x, o.y, o.z, cr) && !hills.hide(o.x, c.top, o.z, c.wide)) && !(mir && seen(ml, o.x, o.y, o.z, cr))) continue;
      for (let i = c.a; i < c.b; i++) { const j = i * 4, x = C[j], z = C[j + 2], dx = x - ex, dz = z - ez, d = Math.sqrt(dx * dx + dz * dz) / k; if (d > (big[i] ? r2[i] : r2[i] * far)) continue; const y = C[j + 1], r = C[j + 3], ro = r + more + ang * (d + Math.abs(y - ey)); if (!(seen(pl, x, y, z, ro) && !hills.hide(x, top[i], z, wide[i])) && !(mir && seen(ml, x, y, z, ro))) continue;
        const lv = list[V[i]], last = lv.length - 1, e = d / zoom, l = e < r0[i] * 1.14 ? 0 : e < r1[i] * 1.14 ? 1 : 2, end = l ? r1[i] : r0[i], t = l < 2 && l < last ? (e - end) / (end * .14) : 0, dy = y - ey, near = Math.max(.4, Math.sqrt(dx * dx + dz * dz + dy * dy) - r, d * k - wide[i]) * pix, /* the nearest point of it: outside the ball around it and outside its footprint */ q = look(lv[l < last ? l : last], i, near);
        if (t > 0) { const f = Math.max(1, Math.min(127, Math.round(t * 127))), q1 = look(lv[l + 1], i, near); q1.a[q1.n++] = i | f << 24; q.a[q.n++] = i | 128 + f << 24; } else q.a[q.n++] = i; } }
    return stats.main = flush(0);
  };
  // the same for a shadow ring: a square in light space
  const cullRing = (w, R, U, half, p, ex, ez) => { const list = views[w].lists, small = tiny[w], px = p.dot(R), py = p.dot(U), far = reach.value, off = fine.ring(w), { x: rx, y: ry, z: rz } = R, { x: ux, y: uy, z: uz } = U;
    for (const c of cells) { const s = c.s; if (Math.abs(s.center.dot(R) - px) > half + s.radius || Math.abs(s.center.dot(U) - py) > half + s.radius || shade.misses(s.center.x, s.center.y, s.center.z, s.radius)) continue;
      for (let i = c.a; i < c.b; i++) { const lv = list[V[i]]; if (!lv || !S[i] || (w === 3 && S[i] < 2)) continue; const x = C[i * 4], y = C[i * 4 + 1], z = C[i * 4 + 2], r = C[i * 4 + 3]; if (r < small && S[i] < 2 || Math.abs(x * rx + y * ry + z * rz - px) > half + r || Math.abs(x * ux + y * uy + z * uz - py) > half + r || shade.misses(x, y, z, r)) continue; const d = Math.sqrt((x - ex) * (x - ex) + (z - ez) * (z - ez)); if (w < 3 && d > (big[i] ? r2[i] : r2[i] * far)) continue; const l = Math.min(lv.length - 1, w === 1 ? (d < r0[i] * (S[i] > 1 ? 1 : .45) ? 0 : 1) : w === 2 ? (d < r0[i] * .3 ? 1 : 2) : 9), q = look(lv[l], i, off); q.a[q.n++] = i; } }
    return flush(w); };
  inst.length = 0; bins.clear(); easy = null; for (const g of pool.keys()) { g.short = null; for (const a of [...Object.values(g.attributes), g.index]) drop(a.array.buffer); g.attributes = {}; g.index = null; } /* the shapes are in the one buffer now */ return { cull, cullRing, count: N, stats, vars: vars.length };
}
