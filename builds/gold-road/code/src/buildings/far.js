// The city on the horizon: one flat wall per side of a tower, with the pictures of all bays (public/buildings/tex/far_*.ktx2) laid out by the same kind of dice as the real ones. For towers nobody comes closer to than about 500 m.
//   const C = await city(kit, api.map.far.city, { dial }); group.add(C)        lists of { at, radius, count, height: [low, high], y, seed } as in the map file
import * as THREE from 'three/webgpu'; import { Fn, attribute, uv, vec2, vec3, vec4, float, uniformArray, int, floor, fract, texture, dFdx, dFdy, mix, max, select, smoothstep, step, normalize, cameraViewMatrix, normalWorldGeometry, mat4 } from 'three/tsl';
import { read } from 'three/addons/libs/ktx-parse.module.js'; import { ZSTDDecoder } from 'three/addons/libs/zstddec.module.js'; import { L } from '../shared/level.js'; import { get } from '../shared/files.js'; import { pictures } from '../shared/pictures.js'; import { hash4, sat } from '../concrete/nodes.js'; import { FRONTS, PLASTER, TRIM } from './material.js';
export async function loadBays(base = '/buildings/tex/') {
  const names = await get(base + 'far.json', { as: 'json', rank: 2 }), edge = { wrap: THREE.ClampToEdgeWrapping }, z = L.film || base !== '/buildings/tex/' ? new ZSTDDecoder() : null; await z?.init();      /* its 17 MB stay for ever, so not while playing */
  const T = !L.film && base === '/buildings/tex/' ? await pictures([{ name: 'buildings/far0', ...edge }, { name: 'buildings/far1', ...edge }, { name: 'buildings/far2', ...edge }]) : await Promise.all([0, 1, 2].map(async i => { const k = read(new Uint8Array(await get(`${base}far_${i}.ktx2`))), n = names.length, S = k.pixelWidth, t = new THREE.CompressedArrayTexture(k.levels.map((l, j) => ({ data: z.decode(l.levelData, l.uncompressedByteLength), width: Math.max(1, S >> j), height: Math.max(1, S >> j), depth: n })), S, S, n, THREE.RGBA_BPTC_Format, THREE.UnsignedByteType);
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.anisotropy = 8; t.generateMipmaps = false; t.needsUpdate = true; return t; }));
  // where each front starts among the pictures, how many are whole
  const from = {}; names.forEach(([f], i) => { from[f] ??= [i, 0]; from[f][1]++; }); return { T, from, names, dispose() { T.forEach(t => t.dispose()); } };
}
export function farMaterial(bays, noise) {
  const m = new THREE.MeshStandardNodeMaterial(), U = a => uniformArray(a), pl = U(PLASTER), tr = U(TRIM), start = U(FRONTS.map(f => new THREE.Vector3(...(bays.from[f] || [0, 1]), 0))), at = (a, i) => a.element(int(i)), [A, B, C] = bays.T;
  const R = Fn(() => {
    const F = attribute('aF', 'vec4'), p = uv().toVar(), px = dFdx(p).toVar(), py = dFdy(p).toVar(), c = floor(p).toVar(), f = fract(p).toVar(), h = hash4(vec3(c, F.y)).toVar(), h2 = hash4(vec3(c, F.y.add(71))).toVar(), s = at(start, F.x).toVar(), w = texture(noise, p.mul(vec2(.021, .034)).add(F.y.mul(.37))).toVar();
    const whole = max(2, floor(s.y.mul(.55))), hurt = smoothstep(.56, .62, w.w), k = s.x.add(select(h.y.lessThan(hurt.mul(.8)), floor(h.x.mul(s.y)), floor(h.x.mul(whole)))).toVar(), at3 = vec2(f.x, f.y.oneMinus());
    const g = (t) => texture(t, at3).depth(k).grad(px.mul(vec2(1, -1)), py.mul(vec2(1, -1))), a = g(A).toVar(), b = g(B).toVar(), d = g(C).toVar(), base = a.rgb.mul(a.rgb).toVar(), wall = at(pl, F.z).toVar(), trim = at(tr, F.z).toVar();
    const col = base.mul(mix(mix(vec3(1), wall.div(.4), d.g), trim.div(.4), d.b)).toVar(), pane = smoothstep(.8, .95, d.r).toVar(), coat = vec3(.34, .36, .37).mul(mix(.35, 1.9, h2.x.mul(h2.x))); col.assign(mix(col, coat, pane)); const me = pane.toVar(), ro = mix(b.b, .12, pane).toVar(), sky = mix(.35, 1, a.a).toVar();
    col.mulAssign(mix(1, .62, smoothstep(.45, .75, w.y).mul(pane.oneMinus())));
    // green in fields over several floors, hanging from the ledges
    const thick = w.w.mul(.75).add(texture(noise, p.mul(vec2(.13, .11)).add(F.y)).x.mul(.35)).add(p.y.div(F.w).mul(.06)).toVar(), leaf = smoothstep(.0, .10, thick.sub(mix(.70, .50, fract(F.y.mul(7.7)))).sub(abs01(f.y).mul(.16)).add(h2.y.sub(.5).mul(.10))).toVar(), top = smoothstep(1.2, .2, F.w.sub(p.y)).mul(step(.4, h2.z)); leaf.assign(sat(max(leaf, top)));
    col.assign(mix(col, mix(vec3(.030, .062, .014), vec3(.105, .165, .034), h2.w), leaf)); me.mulAssign(leaf.oneMinus()); ro.assign(mix(ro, .95, leaf));
    const N = normalWorldGeometry, T = vec3(N.z, 0, N.x.negate()), q = b.rg.mul(2).sub(1).mul(leaf.oneMinus()), n = normalize(N.mul(max(.3, float(1).sub(q.dot(q)).max(0).sqrt())).add(T.mul(q.x.add(h2.x.sub(.5).mul(pane).mul(.05)))).add(vec3(0, q.y.add(h2.y.sub(.5).mul(pane).mul(.04)).add(leaf.mul(.35)), 0)));
    return mat4(vec4(col, ro), vec4(cameraViewMatrix.mul(vec4(n, 0)).xyz, sky), vec4(me, 0, 0, 0), vec4(0));
  })().toVar('fS');
  m.colorNode = R.element(0).xyz; m.roughnessNode = R.element(0).w; m.normalNode = R.element(1).xyz; m.aoNode = R.element(1).w; m.metalnessNode = R.element(2).x; m.name = 'far towers'; return m;
}
const abs01 = v => v.sub(.15).abs();
const dice = s => () => (s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0, ((s ^ (s >>> 13)) >>> 0) / 4294967296);
// boxes with steps out of the map's lists
export function blocks(list, keep = () => true) {
  const out = []; for (const c of list) { const d = dice((c.seed ?? 1) * 7919 + 13); for (let i = 0; i < c.count; i++) { const a = d() * 6.283, r = Math.sqrt(d()) * c.radius, k = 1 - r / c.radius, [lo, hi] = c.height, h = lo + (hi - lo) * Math.pow(d(), 1.5) * (.4 + .6 * k), w = 20 + d() * 26, o = { x: c.at[0] + Math.cos(a) * r, z: c.at[1] + Math.sin(a) * r, y: c.y ?? 0, w, d: w * (.6 + d() * .5), h, turn: .35 + (d() - .5) * .5 + (d() < .3 ? .7 : 0), front: d() * 9 | 0, tint: d() * 16 | 0, seed: d() * 997 | 0, step: d() < .35 ? .45 + d() * .4 : 0 }; if (keep(o) && !out.some(q => Math.hypot(q.x - o.x, q.z - o.z) < (q.w + o.w) * .55)) out.push(o); } } return out;
}
export async function city(kit, list, { keep } = {}) {
  const bays = await loadBays(), B = blocks(list, keep), P = [], N = [], U = [], F = [], I = [], roof = []; for (const b of B) {
    const S = kit.fronts[FRONTS[b.front]], c = Math.cos(b.turn), s = Math.sin(b.turn), parts = b.step ? [[0, b.step, 1], [b.step, 1, .72]] : [[0, 1, 1]]; for (const [f0, f1, k] of parts) {
      const w = b.w * k / 2, d = b.d * k / 2, y0 = b.y + b.h * f0, y1 = b.y + b.h * f1, Q = [[-w, -d], [w, -d], [w, d], [-w, d]].map(([x, z]) => [b.x + x * c - z * s, b.z + x * s + z * c]), floors = Math.max(2, Math.round((y1 - y0) / S.h));
      Q.forEach((a, i) => { const e = Q[(i + 1) % 4], l = Math.hypot(e[0] - a[0], e[1] - a[1]), n = [(e[1] - a[1]) / l, -(e[0] - a[0]) / l], m = Math.max(2, Math.round(l / S.w)), o = P.length / 3; for (const [q, y, u, v] of [[a, y0, m, 0], [e, y0, 0, 0], [e, y1, 0, floors], [a, y1, m, floors]]) { P.push(q[0], y, q[1]); N.push(n[0], 0, n[1]); U.push(u + i * 31, v); F.push(b.front, b.seed, b.tint, floors); } I.push(o, o + 2, o + 1, o, o + 3, o + 2); });
      roof.push({ p: Q, y: y1 - .4, kind: b.front * 32 + b.tint, seed: b.seed }); } }
  const g = new THREE.BufferGeometry(), A = (n, a, k) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, k)); A('position', P, 3); A('normal', N, 3); A('uv', U, 2); A('aF', F, 4); g.setIndex(I); const m = new THREE.Mesh(g, farMaterial(bays, kit.tex.N)); m.name = 'far city'; m.castShadow = false; m.receiveShadow = true; m.matrixAutoUpdate = false; return { mesh: m, roof, blocks: B, bays };
}
