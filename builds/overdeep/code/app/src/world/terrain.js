// Ground of the play area plus the far mountains that pierce the sea.
import * as THREE from 'three/webgpu';
import { Many } from '../core/many.js';
import { Fn, If, positionView, sin, vec2, vec3, vec4, float, int, texture, mix, smoothstep, positionWorld, normalize, max, min, abs, pow, normalWorldGeometry, cameraViewMatrix, transformNormalToView, dot, select, step, exp, cameraPosition, struct } from 'three/tsl';
import { W, U, T, A, uvw, seaField } from '../core/env.js';
import { file, data } from '../core/pictures.js'; import { bytes, drop } from '../core/net.js';
let skins = null; export const primeGround = () => skins ||= Promise.all([file(A + 'ground_a.png', { srgb: true, layers: 6, kind: 'raw', rank: 0 }), file(A + 'ground_b.png', { layers: 6, kind: 'raw', rank: 0 })]);
export async function loadGround() {
  const nb = new Uint8Array(await bytes(A + 'norm.bin')); slopes(nb, W.H, W.w, W.res); W.normTex = await data(nb, W.w, W.h, 'norm'); drop(nb.buffer);
  const s = 4, w = W.w / s, h = W.h / s, hf = new Uint16Array(w * h); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) hf[j * w + i] = THREE.DataUtils.toHalfFloat(W.H[(j * s + 2) * W.w + i * s + 2]); const t = new THREE.DataTexture(hf, w, h, THREE.RedFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; W.hTex = t;
  [W.ga, W.gb] = await primeGround();
}
const GS = struct({ col: 'vec3', nw: 'vec3', rough: 'float', ao: 'float', met: 'float' });
export const L = { leaf: 0, moss: 1, mud: 2, rock: 3, gravel: 4, pale: 5 };
// the first two numbers of every point are the slope of the ground there, so the file does not need to carry them
export function slopes(o, H, w, res) {
  const h = H.length / w, e = v => Math.min(255, Math.max(0, Math.round((v * .5 + .5) * 255))); for (let j = 0; j < h; j++) { const a = j ? j - 1 : 0, b = j < h - 1 ? j + 1 : j, dz = -1 / ((b - a) * res); for (let i = 0; i < w; i++) { const l = i ? i - 1 : 0, r = i < w - 1 ? i + 1 : i, gx = (H[j * w + r] - H[j * w + l]) / ((r - l) * res), gz = (H[b * w + i] - H[a * w + i]) * dz, k = 1 / Math.sqrt(gx * gx + 1 + gz * gz), q = (j * w + i) * 4; o[q] = e(-gx * k); o[q + 1] = e(-gz * k); o[q + 3] = 255; } }
}
// one scanned layer: albedo+height and normal+rough+ao, two scales to hide the repeat
export const lay = (i, p, s) => ({ a: texture(W.ga, p.div(s)).depth(int(i)), b: texture(W.gb, p.div(s)).depth(int(i)) });
export const mossTint = vec3(1.15, .66, 1.30);
export function groundMaterial() {
  const m = new THREE.MeshStandardNodeMaterial(); m.name = 'ground';
  // Only what a pixel shows is read: a layer whose weight cannot beat the others, the walls on flat ground, rivers and far forest elsewhere all cost nothing.
  // Every branch ends where its share has faded to zero, so its edge cannot be seen
  const calc = Fn((_, b) => {
    const P = positionWorld.toVar(), N = normalWorldGeometry.toVar(), col = vec3(0).toVar(), nw = N.toVar(), rough = float(1).toVar(), ao = float(1).toVar(), met = float(0).toVar();
    const body = () => {
    const uvg = uvw(P.xz), mk = texture(W.maskTex, uvg).toVar(), nt = texture(W.normTex, uvg).toVar(), nb = vec4(.5, .5, 1, 1).toVar(), zero = () => vec4(0).toVar();
    const big = texture(W.waves, P.xz.div(61)).a.toVar(), mid = texture(W.waves, P.xz.div(13.7)).a.toVar();
    const face = step(abs(N.x), abs(N.z)).toVar(), rp = mix(P.zy, P.xy, face).toVar();
    // blend weights sharpened by height so leaves lie between pebbles
    const lull = smoothstep(-530, -546, P.z).toVar(), rock = smoothstep(.25, .75, mk.r.add(mid.sub(.5).mul(.5))).toVar(), flat = rock.oneMinus().toVar(), path = mk.g.mul(smoothstep(.25, .6, mid.add(mk.g.mul(.35)))), ledge = smoothstep(-20, 4, P.z), cz = smoothstep(-236, -252, P.z).mul(smoothstep(-352, -330, P.z)).toVar(), wood = smoothstep(-60, -110, P.z).mul(smoothstep(-262, -236, P.z)).toVar();
    const deepS = smoothstep(-396, -430, P.z).mul(smoothstep(-512, -500, P.z)), pudK = mk.g.mul(1.4).min(1).mul(max(max(wood, deepS), cz)).mul(flat).toVar(), a0a = float(0).toVar(), g4a = float(0).toVar(), a3a = float(0).toVar();
    const moss = c => c.rgb.mul(mix(mossTint, mix(vec3(.55, .95, .72), vec3(1.5, .52, .60), smoothstep(.42, .60, mid.mul(.4).add(big.mul(.6)))), cz));
    If(flat.greaterThan(0), () => {
      const l0 = lay(L.leaf, P.xz, 3.1), l1 = lay(L.moss, P.xz, 2.3), l2 = lay(L.mud, P.xz, 2.9), l4 = lay(L.gravel, P.xz, 2.6), l4b = lay(L.gravel, vec2(P.z.mul(.8).add(P.x.mul(.6)), P.x.mul(.8).sub(P.z.mul(.6))), 6.7), sp = smoothstep(.38, .62, mid).toVar(), c0 = l0.a.toVar(), c1 = zero(), c2 = zero(), g4 = zero();
      const w0 = float(.62).add(c0.a.mul(.6)).toVar(), w1 = mk.b.mul(1.15).add(cz.mul(.62)).add(big.sub(.5).mul(1.6)).toVar(), w2 = mk.a.mul(1.25).toVar(), w4 = path.mul(1.35).sub(wood.mul(.95).mul(smoothstep(.40, .62, texture(W.caus, P.xz.div(11)).b))).add(ledge.mul(.35)).add(lull.mul(1.4)).toVar(), least = max(max(w0, w1), max(w2, w4)).sub(.28).toVar(); // least: a layer that stays under this has no weight
      If(w1.add(.6).greaterThan(least), () => { c1.assign(l1.a); w1.addAssign(c1.a.mul(.6)); }); If(w2.add(.5).greaterThan(least), () => { c2.assign(l2.a); w2.addAssign(c2.a.mul(.5)); });
      If(w4.add(.5).greaterThan(least).or(pudK.greaterThan(0)), () => { If(sp.lessThan(1), () => { g4.addAssign(l4.a.mul(sp.oneMinus())); }); If(sp.greaterThan(0), () => { g4.addAssign(l4b.a.mul(sp)); }); w4.addAssign(g4.a.mul(.5)); });
      const top = max(max(w0, w1), max(w2, w4)).sub(.28), k = v => v.sub(top).max(0); const a0 = k(w0).toVar(), a1 = k(w1).toVar(), a2 = k(w2).toVar(), a4 = k(w4).toVar(), s = a0.add(a1).add(a2).add(a4).toVar();
      const soil = mix(vec3(.92, .70, .82), vec3(1.05, .92, .84), big).toVar(), wild = smoothstep(-34, -70, P.z).mul(lull.oneMinus()); g4.assign(vec4(mix(g4.rgb, g4.rgb.mul(vec3(.94, .74, .86)).mul(.86), wild), g4.a)); soil.mulAssign(wood.mul(.75).add(1)); g4.rgb.mulAssign(wood.mul(.65).add(1)); g4.rgb.mulAssign(mix(vec3(1), vec3(.50, .56, .60), cz)); // the canyon floor is wet dark stone
      col.assign(c0.rgb.mul(soil).mul(a0).add(moss(c1).mul(a1)).add(c2.rgb.mul(a2)).add(g4.rgb.mul(a4)).div(s)); nb.assign(vec4(0)); a0a.assign(c0.a); g4a.assign(g4.a);
      If(a0.greaterThan(0), () => { nb.addAssign(l0.b.mul(a0)); }); If(a1.greaterThan(0), () => { nb.addAssign(l1.b.mul(a1)); }); If(a2.greaterThan(0), () => { nb.addAssign(l2.b.mul(a2)); }); If(a4.greaterThan(0), () => { If(sp.lessThan(1), () => { nb.addAssign(l4.b.mul(a4.mul(sp.oneMinus()))); }); If(sp.greaterThan(0), () => { nb.addAssign(l4b.b.mul(a4.mul(sp))); }); }); nb.divAssign(s);
    });
    // walls: old sea bed lifted up. Bands of cream, coral, plum and green mineral, cut by dark wet streaks
    If(rock.greaterThan(0), () => {
      const l3 = lay(L.rock, rp, 7.5), l5 = lay(L.pale, rp, 23), l3f = lay(L.rock, rp.yx.add(.37), 2.1), c3 = l3.a.toVar(), c3f = l3f.a.toVar(), n3 = l3.b.toVar(), n3f = l3f.b.toVar(), rc = c3.rgb.mul(l5.a.rgb.mul(1.5).add(.25)).toVar(), mossy = smoothstep(.55, .9, N.y.add(mid.sub(.5).mul(.7))).toVar(); a3a.assign(c3.a);
      const warp = texture(W.waves, P.xz.div(190)).a.mul(15).add(texture(W.waves, vec2(P.x.add(P.z), P.y.mul(1.6)).div(47)).a.mul(2.2)).add(c3.a.mul(1.6)), yb = P.y.add(P.x.mul(.10)).add(warp).toVar(), b1 = texture(W.caus, vec2(yb.div(64), .31)).level(1).b.toVar(), b2 = texture(W.caus, vec2(yb.div(21), .77)).level(1).b.toVar(), b3 = smoothstep(.40, .60, texture(W.caus, vec2(yb.div(7.3), .13)).level(1).b), lum = c3.rgb.dot(vec3(.3, .55, .15)).mul(c3f.rgb.dot(vec3(.3, .55, .15)).mul(3.4).add(.28)).toVar();
      const strata = mix(mix(vec3(.84, .68, .58), vec3(.72, .30, .25), smoothstep(.36, .62, b1)), mix(vec3(.34, .20, .30), vec3(.26, .42, .42), smoothstep(.42, .66, b1)), smoothstep(.42, .64, b2)).mul(b3.mul(.42).add(.70)), streak = smoothstep(.50, .72, texture(W.caus, vec2(P.x.add(P.z.mul(.8)).div(19), P.y.div(210))).b).mul(smoothstep(.85, .5, N.y));
      rc.assign(mix(rc, strata.mul(lum.mul(3.1).add(.05)), .9)); rc.mulAssign(streak.mul(-.62).add(1)); If(mossy.greaterThan(0), () => { rc.assign(mix(rc, moss(lay(L.moss, P.xz, 2.3).a).mul(vec3(1.25, .62, .70)), mossy.mul(.9))); });
      col.assign(mix(col, rc, rock)); nb.assign(mix(nb, vec4(n3.xy.add(n3f.xy.sub(.5).mul(.85)), n3.z, n3.w.mul(n3f.w)), rock));
    });
    // seen from afar the gentle slopes wear the same red forest as the valley
    const dc = P.sub(cameraPosition).length(), far = smoothstep(80, 150, dc).mul(lull.oneMinus()).mul(smoothstep(-300, -270, P.z).max(smoothstep(120, 175, abs(P.x)))).toVar();
    If(far.greaterThan(0), () => { const cn = texture(W.caus, P.xz.div(37)).b.toVar(), cf = texture(W.waves, P.xz.div(8.3)).toVar(), can = smoothstep(.46, .62, N.y.add(cn.sub(.5).mul(.55)).add(cf.a.sub(.5).mul(.18))).mul(far).toVar();
      const cc = mix(mix(vec3(.30, .012, .035), vec3(.52, .055, .05), smoothstep(.35, .6, cf.a)), vec3(.58, .19, .035), smoothstep(.58, .74, cn).mul(.8)).mul(cf.a.mul(1.25).add(.30)); col.assign(mix(col, cc, can)); nb.assign(mix(nb, vec4(cf.xy.sub(.5).mul(1.5).add(.5), .85, cf.a.mul(1.4).min(1)), can)); });
    // thin rivers run up the walls of the canyon
    const rv = float(0).toVar(), rs = float(0).toVar(), steep = rock.mul(smoothstep(.58, .36, N.y)).mul(cz).toVar();
    If(steep.greaterThan(0), () => { const along = rp.x, bend = sin(P.y.mul(.047).add(along.mul(.021))).mul(1.7).add(sin(P.y.mul(.14).add(along.mul(.06))).mul(.55)), rl = along.add(bend).toVar(), rm = texture(W.caus, vec2(rl.div(46), .43)).level(1).b.toVar(); rv.assign(smoothstep(.60, .66, rm).mul(steep));
      If(rv.greaterThan(0), () => { const rf = texture(W.fall, vec2(rl.div(4.3), P.y.sub(T.mul(8.5)).div(21))).rgb.mul(.6).add(texture(W.fall, vec2(rl.div(1.9).add(.3), P.y.sub(T.mul(9.5)).div(9))).rgb.mul(.4)).toVar(); rs.assign(smoothstep(.22, .75, rf.g.mul(.8).add(rm.sub(.63).mul(7)).add(a3a.sub(.5).mul(.5))).mul(rv));
        col.assign(mix(col.mul(rv.mul(-.30).add(1)), mix(vec3(.03, .15, .18), vec3(.62, .80, .82), smoothstep(.25, .85, rf.r.mul(1.15))), rs.mul(.85))); }); });
    const wet = mk.a.mul(flat).mul(smoothstep(.42, .6, mid.add(mk.a.mul(.25)).sub(a0a.mul(.25)))).toVar(), pud = float(0).toVar(), pudM = float(0).toVar(), pudD = float(1).toVar(); // damp hollows
    If(pudK.greaterThan(0), () => { const pudV = texture(W.caus, P.xz.div(31).add(.21)).level(2.2).b.add(g4a.mul(-.035)).add(a0a.mul(-.02)).add(mid.sub(.5).mul(.05)).toVar(); pud.assign(smoothstep(.556, .570, pudV).mul(pudK)); pudM.assign(smoothstep(.568, .580, pudV).mul(pudK)); pudD.assign(smoothstep(.515, .565, pudV).mul(pudK).mul(.55).oneMinus()); }); // smooth first, mirror second: a half rough mirror would catch the sun as a white line
    wet.assign(max(max(wet, pud), rv.mul(.8)));
    col.mulAssign(big.mul(.5).add(.72)); col.mulAssign(wet.mul(-.45).mul(rs.oneMinus()).add(1));
    col.mulAssign(pudD); col.assign(mix(col, vec3(.86, .88, .90), pudM.mul(pudM))); const dn = nb.xy.mul(2).sub(1).mul(mix(1.15, .15, wet)).mul(pud.mul(-.96).add(1)).toVar();
    nw.assign(normalize(mix(vec3(nt.x.mul(2).sub(1).add(dn.x), N.y.max(.25), nt.y.mul(2).sub(1).sub(dn.y)), mix(vec3(N.x, N.y.add(dn.y), N.z.add(dn.x)), vec3(N.x.add(dn.x), N.y.add(dn.y), N.z), face), rock)));
    rough.assign(mix(nb.z.mul(1.05).clamp(.3, 1), float(.07), wet)); ao.assign(nb.w.mul(nt.z)); met.assign(pudM.mul(2).min(1).mul(.92)); };
    if (b.renderer.getMRT()?.has('output')) If(positionView.z.greaterThan(-111), body); else body(); // the first pass only needs the normal, and only where the contact shadows reach (110 m, see pipeline.js)
    return GS(col, nw, rough, ao, met);
  });
  const r = calc().toVar(); m.colorNode = r.get('col'); m.roughnessNode = r.get('rough'); m.aoNode = r.get('ao'); m.normalNode = cameraViewMatrix.transformDirection(r.get('nw')); m.metalnessNode = r.get('met'); m.wet = float(1).sub(r.get('rough')).sub(.45).mul(1.9).clamp(0, 1); m.wetFar = true; return m;
}
export function makeTerrain() {
  const items = [], mat = groundMaterial(), [x0, x1, z0, z1] = W.rect, C = 64, mk = (cx, cz, st) => {
    const n = C / st, w = n + 3, pos = new Float32Array(w * w * 3), nor = new Float32Array(w * w * 3), id = []; const hs = (x, z) => { const i = Math.min(Math.max(Math.round((x - x0) / W.res), 0), W.w - 1), j = Math.min(Math.max(Math.round((z0 - z) / W.res), 0), W.h - 1); return W.H[j * W.w + i]; };
    for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) { const sk = i === 0 || j === 0 || i === w - 1 || j === w - 1, a = Math.min(Math.max(i - 1, 0), n) * st + cx, b = cz - Math.min(Math.max(j - 1, 0), n) * st, k = (j * w + i) * 3, y = hs(a, b); pos[k] = a; pos[k + 1] = y - (sk ? st * 3 : 0); pos[k + 2] = b; const dx = hs(a + st, b) - hs(a - st, b), dz = hs(a, b + st) - hs(a, b - st), l = Math.hypot(dx, 2 * st, dz); nor[k] = -dx / l; nor[k + 1] = 2 * st / l; nor[k + 2] = -dz / l; }
    for (let j = 0; j < w - 1; j++) for (let i = 0; i < w - 1; i++) { const a = j * w + i, b = a + 1, c = a + w, d = c + 1; id.push(a, b, c, b, d, c); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setIndex(id); g.computeBoundingSphere(); g.userData.solo = true; g.top = 0; for (let i = 1; i < pos.length; i += 3) g.top = Math.max(g.top, pos[i]); return g;
  };
  for (let cz = z0; cz > z1; cz -= C) for (let cx = x0; cx < x1; cx += C) {
    const near = Math.abs(cx + C / 2) < 140 && cz > -800; const geo = near ? [mk(cx, cz, 1), mk(cx, cz, 4)] : [mk(cx, cz, 4)]; items.push({ geo, range: [150], top: Math.max(...geo.map(g => g.top)) });
  }
  const G = new Many(items, mat, { name: 'terrain' }); G.userData.mat = mat; for (const o of G.children) o.renderOrder = 5; /* after everything that stands on it: hidden ground is not shaded */ return G;
}
