// The ocean overhead, seen from below.
import * as THREE from 'three/webgpu';
import { Fn, If, atan, hash, floor, fract, step, luminance, vec2, vec3, vec4, float, texture, uniform, mix, smoothstep, positionLocal, positionGeometry, positionPrevious, positionWorld, normalize, max, min, pow, exp, abs, attribute, varying, refract, reflect, cameraPosition, length, dot, sin, mod, cross } from 'three/tsl';
import { view } from '../core/many.js';
import { U, T, W, SUN, seaField, absorb, holeR } from '../core/env.js';
import { noiseCut } from './water.js';
import { clock } from './flora.js';
const sunV = vec3(SUN.x, SUN.y, SUN.z);
const none = new THREE.DataTexture(new Uint8Array(4), 1, 1); none.magFilter = THREE.LinearFilter; none.minFilter = THREE.LinearMipmapLinearFilter; // read like the real one: three keeps the way of reading of the first picture
export const beasts = { tex: texture(none), m: uniform(new THREE.Vector4(0, 0, 1, 1)), on: uniform(0), depth: uniform(30) }; // creature seen through the water: rendered from below into a texture
export const ring = Array.from({ length: 6 }, () => uniform(new THREE.Vector4(0, 0, -1, 0))); // splash rings on the underside: x z age strength
export const shock = uniform(new THREE.Vector4(0, 0, 0, 0)); // the anchor round's wave: x z radius strength
export const spouts = []; // rising rivers that hit the sea: vec4 x z radius strength (constants)
const wave = (p, s, a, b) => texture(W.waves, p.div(s).add(vec2(T.mul(a), T.mul(b))));
// wave layers from one choppy sea texture: [tile metres, turn, drift x, drift y, height in metres]
const LAY = [[210, 0, -.0052, .0031, 6.5], [83, .7, -.0125, .0068, 2.2], [27, -.5, -.028, .017, .55]];
const layer = (p, i) => { const [s, r, a, b] = LAY[i], c = Math.cos(r), d = Math.sin(r), q = vec2(p.x.mul(c).sub(p.y.mul(d)), p.x.mul(d).add(p.y.mul(c))); return texture(W.ocean, q.div(s).add(vec2(T.mul(a), T.mul(b)))); };
const unturn = (n, i) => { const c = Math.cos(LAY[i][1]), d = Math.sin(LAY[i][1]); return vec2(n.x.mul(c).add(n.y.mul(d)), n.y.mul(c).sub(n.x.mul(d))); };
const calm = p => smoothstep(760, 330, p.sub(U.eye.xz).length()), waves = p => layer(p, 0).level(1.5).a.sub(.45).mul(LAY[0][4]).add(layer(p, 1).level(1).a.sub(.45).mul(LAY[1][4]));
export const swell = Fn(([p]) => { // height of the underside. Crests hang toward the ground
  const f = seaField(p).x.toVar(), h = waves(p).mul(calm(p)).toVar(); h.addAssign(pulls(p)); return f.sub(h); // far waves are smaller than the grid, so they stay flat there
});
// what drags the sea down in single places: the anchor round, the hole of the finale, the rivers. The first two cost nothing while they are not there
const pulls = Fn(([p]) => {
  const h = float(0).toVar(); If(U.bulge.z.notEqual(0), () => { const d = p.sub(U.bulge.xy).length(); h.addAssign(U.bulge.z.mul(exp(d.div(U.bulge.w).pow(2).negate()))); });
  If(U.tear.greaterThan(0), () => { const td = p.sub(U.tearC.xz).length().toVar(); const R = holeR().toVar(); h.addAssign(U.tear.mul(smoothstep(R.add(52), R.add(22), td).mul(smoothstep(R.add(6), R.add(22), td)).mul(15).sub(smoothstep(R.add(20), R, td).mul(96)))); }); // the lip hangs down, the inside is a well up to open air
  for (const s of spouts) h.addAssign(float(s.w * 5).mul(exp(p.sub(vec2(s.x, s.y)).length().div(s.z * 1.5).pow(2).negate())));
  return h;
});
// what lies above the sea: thin violet air, stars, and the banded planet this moon turns around
const PD = new THREE.Vector3(-.075, .955, -.27).normalize(), RN = new THREE.Vector3(.42, .80, .42).normalize(), PL = new THREE.Vector3(.85, -.45, .25).normalize(), PR = .118;
// the real sky nobody in Lull has seen: dawn, thin clouds, a ringed planet
export const openSky = Fn(([V]) => {
  const v3 = v => vec3(v.x, v.y, v.z), pd = v3(PD), rn = v3(RN), pl = v3(PL), g = V.dot(sunV).max(0).toVar(), warm = smoothstep(.84, .998, g).toVar(), cu = V.xz.div(V.y.max(.1)).toVar(), q = cu.mul(95), id = floor(q), h = hash(id.x.mul(57.3).add(id.y.mul(113.7)).add(9000)), st = smoothstep(.30, .02, fract(q).sub(.5).length()).mul(step(.966, h)).mul(fract(h.mul(911)).mul(2.6).add(.3));
  const col = mix(vec3(.045, .110, .34), vec3(1.05, .52, .42), warm).toVar(); col.addAssign(vec3(1.5, .86, .42).mul(g.pow(60)).mul(1.1)); col.addAssign(vec3(.85, .92, 1).mul(st).mul(warm.mul(-.85).add(1)));
  // planet: soft bands with eddies, bright limb, thin air around it
  const b = V.dot(pd), c = b.mul(b).sub(1 - PR * PR).toVar(), n = V.mul(b.sub(c.max(0).sqrt())).sub(pd).div(PR).toVar(), on = smoothstep(0, .004, c).toVar(), lat = n.dot(rn).toVar(), lon = n.dot(normalize(cross(rn, pd))).toVar();
  const ed = texture(W.waves, vec2(lat.mul(1.3), lon.mul(.42))).level(3.2).a.sub(.5).add(texture(W.waves, vec2(lat.mul(3.7), lon.mul(1.3))).level(2.4).a.sub(.5).mul(.35)).toVar(), band = sin(lat.mul(11).add(ed.mul(3.4))).mul(.5).add(sin(lat.mul(27).add(ed.mul(6.5)).add(1.3)).mul(.32)).add(sin(lat.mul(61).add(ed.mul(9)).add(.4)).mul(.18)).toVar(), lit = n.dot(pl).mul(.95).add(.06).clamp(0, 1).toVar(), air = n.dot(V).negate().max(0).oneMinus();
  const pc = mix(mix(vec3(.60, .23, .17), vec3(1.05, .78, .56), smoothstep(-.55, .45, band)), vec3(.50, .24, .40), smoothstep(.45, 1.0, band).mul(.75)).mul(lit.pow(1.15).mul(2.0).add(.012)).add(vec3(.50, .62, 1).mul(air.pow(3)).mul(lit).mul(1.3)); col.assign(mix(col, pc, on)); col.addAssign(vec3(.70, .62, .85).mul(exp(c.negate().max(0).mul(-60))).mul(on.oneMinus()).mul(.42));
  // rings, many thin ones, behind and in front
  const s = pd.dot(rn).div(V.dot(rn)), rp = V.mul(s).sub(pd), rr = rp.length().div(PR).toVar(), front = step(s, b.sub(c.max(0).sqrt())).max(on.oneMinus()), rb = texture(W.caus, vec2(rr.mul(.55), .61)).level(1).b.mul(.65).add(texture(W.caus, vec2(rr.mul(2.3), .23)).level(1).b.mul(.35)), ra = smoothstep(1.30, 1.36, rr).mul(smoothstep(2.35, 2.20, rr)).mul(smoothstep(.30, .56, rb).mul(.72).add(.08)).mul(front).mul(step(0, s)); col.assign(mix(col, mix(vec3(.85, .62, .60), vec3(1.25, .98, .78), rb).mul(1.25), ra.mul(.85)));
  const cl = smoothstep(.36, .86, texture(W.waves, vec2(cu.x.mul(.55).add(cu.y.mul(.35)), cu.y.mul(1.5)).add(vec2(T.mul(.0012), 0))).level(2).a.mul(.7).add(texture(W.waves, vec2(cu.x.mul(1.9), cu.y.mul(4.4))).level(1.5).a.mul(.3))).mul(smoothstep(.40, .75, texture(W.waves, cu.mul(.21).add(.3)).level(3).a)); col.assign(mix(col, mix(vec3(.75, .42, .52), vec3(1.9, 1.20, .78), smoothstep(.75, .95, g)), cl.mul(.55)));
  col.addAssign(U.sun.mul(U.sunI).mul(g.pow(900).mul(40).add(g.pow(50).mul(.5)))); return col;
});
// ---------- the well: water shoots up the wall of the hole, out into the open
const WELL = 34, LH = new THREE.Vector2(SUN.x, SUN.z).normalize(), TAN = SUN.y / Math.hypot(SUN.x, SUN.z); // metres a second; where the sun stands
// foam, cover, sideways slope. cx in turns round the hole, y in metres along the flow
const wellTex = (cx, y, o) => { const t = (n, h, k) => texture(W.fall, vec2(cx.mul(n).add(o + k), y.div(h).add(o * 3 + k))).rgb, a = t(7, 460, 0).toVar(), b = t(17, 210, .37).toVar(), c = t(43, 92, .71).toVar(); return vec3(a.r.mul(.46).add(b.r.mul(.40)).add(c.r.mul(.26)), a.g.mul(.56).add(b.g.mul(.42)).add(c.g.mul(.16)), a.b.add(b.b.mul(1.1)).add(c.b.mul(.8)).sub(1.45)); };
// the sun reaches down one side of the well as far as the other rim lets it, sky light fades with depth, thin water near the top glows
const wellLight = (o, up, foam, R, slope = float(0)) => {
  const c = o.dot(vec2(LH.x, LH.y)).negate().add(slope.mul(.22)).toVar(), deep = up.oneMinus().mul(96), lit = smoothstep(-14, 22, R.mul(2 * TAN).mul(c.max(0)).sub(deep)).mul(c.max(0).pow(.7)).mul(smoothstep(-.02, .20, up)).toVar(), sky = mix(vec3(.030, .125, .165), vec3(.46, .56, .72), up.pow(1.6));
  const glow = vec3(.10, .95, .86).mul(exp(deep.div(-34))).mul(smoothstep(.6, -1, c)).mul(.85), white = vec3(1.95, 1.30, .74).mul(lit.mul(.92)).add(sky).add(glow.mul(.45)), teal = vec3(.004, .085, .115).mul(up.mul(1.4).add(.8)).add(vec3(.42, .52, .34).mul(lit).mul(.45)).add(glow.mul(.75)).add(sky.mul(.16)); return mix(teal, white, foam);
};
// three torn curtains in front of the wall. They follow the underside of the sea: along it, round the lip, up the well
export function makeWell() {
  const G = new THREE.Group(); G.name = 'well'; G.visible = false; const S = 224, N = 64, pos = [], nor = [], idx = []; for (let i = 0; i <= N; i++) for (let j = 0; j <= S; j++) { const a = j / S * Math.PI * 2; pos.push(j / S, i / N, 0); nor.push(-Math.cos(a), 0, -Math.sin(a)); } for (let i = 0; i < N; i++) for (let j = 0; j < S; j++) { const p = i * (S + 1) + j; idx.push(p, p + S + 1, p + 1, p + 1, p + S + 1, p + S + 2); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(idx);
  for (const [k, off] of [2.5, 6, 11].entries()) {
    const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); m.name = 'well'; const K = varying(vec4(0), 'vWellK'), O = varying(vec2(0), 'vWellO'), P = positionWorld, v = WELL * [1, .9, .78][k];
    m.positionNode = Fn(builder => {
      const R = holeR(), a = positionGeometry.x.mul(6.28318).sub(3.14159), o = vec2(a.cos(), a.sin()).toVar(), s = positionGeometry.y, td = R.add(mix(float(44), float(21), s.mul(3.2).min(1))).sub(s.sub(.3125).max(0).mul(20 / .6875)).toVar(), up = smoothstep(R.add(20), R, td).toVar(), run = R.add(44).sub(td).add(up.mul(96)).toVar();
      const fold = texture(W.caus, vec2(positionGeometry.x.mul(3), run.sub(T.mul(v)).div(260).add(k * .3))).level(5.6).b.sub(.5).mul(k * 9 + 9).toVar(), away = float(off).add(fold).mul(smoothstep(0, .28, s)).max(.4).toVar(), w = smoothstep(R.add(30), R.add(17), td).toVar();
      const y = swell(U.tearC.xz.add(o.mul(td))), q = vec3(U.tearC.x.add(o.x.mul(td.sub(away.mul(w)))), y.sub(away.mul(w.oneMinus()).mul(.55)), U.tearC.z.add(o.y.mul(td.sub(away.mul(w))))).toVar(); K.assign(vec4(positionGeometry.x, run, up, s)); O.assign(o);
      if (builder.needsPreviousData()) positionPrevious.assign(q.sub(vec3(o.x.mul(w.oneMinus()).negate(), w, o.y.mul(w.oneMinus()).negate()).mul(T.sub(clock.prev).mul(v)))); return q; })();
    const f = wellTex(K.x, K.y.sub(T.mul(v)), k * .23 + .11).toVar(), th = [.36, .50, .62][k]; m.maskNode = noiseCut(smoothstep(th, float(th + [.14, .16, .18][k]).add(smoothstep(.34, .0, K.w).mul(.35)), f.y.sub(smoothstep(.16, 0, K.w).mul(.5)).sub(smoothstep(.90, 1, K.w).mul(.3))).mul(smoothstep(.05, .25, U.tear)));
    m.outputNode = Fn(() => vec4(wellLight(O, K.z, smoothstep(.36, 1.02, f.x.add(k * .05)), holeR(), f.z).mul(1.05), 1))();
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.castShadow = o.receiveShadow = false; o.name = 'well' + k; G.add(o);
  }
  return G;
}
const _f = new THREE.Vector3();
export function makeSea() {
  // polar grid around the player, finer near the centre
  const R = 190, S = 288, pos = [], idx = []; for (let i = 0; i <= R; i++) { const r = i / R, d = 260 * r + 7200 * r ** 6; for (let j = 0; j < S; j++) { const a = j / S * Math.PI * 2 + (i & 1) * Math.PI / S; pos.push(Math.cos(a) * d, 0, Math.sin(a) * d); } }
  // the first draw is the disc overhead, then come 32 slices of the rest, so the slices behind the camera can stay away
  const IN = 45, SL = 32, rows = [], cut = (i0, i1, j0, j1) => { const at = idx.length; for (let i = i0; i < i1; i++) for (let j = j0; j < j1; j++) { const a = i * S + j, b = i * S + (j + 1) % S, c = a + S, d = b + S; idx.push(a, b, c, b, d, c); } rows.push(idx.length - at, 1, at, 0, 0); }; cut(0, IN, 0, S); for (let k = 0; k < SL; k++) cut(IN, R, k * S / SL, (k + 1) * S / SL);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array(pos.length).map((_, i) => i % 3 === 1 ? -1 : 0), 3)); g.setIndex(idx);
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); m.name = 'sea'; const off = uniform(new THREE.Vector2());
  const wp = positionLocal.xz.add(off); m.positionNode = vec3(wp.x, swell(wp), wp.y);
  m.outputNode = Fn(() => {
    const P = positionWorld.toVar(), V0 = P.sub(cameraPosition), D = V0.length().toVar(), V = V0.div(D).toVar(), p = P.xz.toVar();
    const f = seaField(p).toVar(), k1 = smoothstep(1400, 150, D), k2 = smoothstep(330, 40, D);
    const e = 6, form = q => { const h = seaField(q).x.sub(pulls(q)).toVar(), k = calm(q).oneMinus().toVar(); If(k.greaterThan(0), () => { h.addAssign(waves(q).mul(k)); }); return h; }, sl = vec2(form(p.add(vec2(e, 0))).sub(form(p.sub(vec2(e, 0)))), form(p.add(vec2(0, e))).sub(form(p.sub(vec2(0, e))))).div(e * 2).toVar(); // the slope without the waves, their own slope is in the picture of the waves
    const w0 = layer(p, 0).toVar(), w1 = layer(p, 1).toVar(), w2 = layer(p, 2).toVar();
    const n2 = unturn(w0.xy.sub(.5), 0).mul(.62).add(unturn(w1.xy.sub(.5), 1).mul(k1.mul(.55).add(.12))).add(unturn(w2.xy.sub(.5), 2).mul(k2.mul(.42))).toVar();
    const N = normalize(vec3(n2.x.mul(.9).add(sl.x), -1, n2.y.mul(.9).add(sl.y))).toVar();
    const ci = V.dot(N).negate().max(.02), F = ci.oneMinus().pow(4.8).mul(.93).add(.025).toVar();
    const thin = absorb(f.y.sub(.1).max(0).mul(1.25)).toVar();
    // looking into the water
    const I = refract(V, N, float(1 / 1.33)).toVar(), g = I.dot(sunV).max(0).toVar();
    const h = w0.a.mul(.60).add(w1.a.mul(.28)).add(mix(float(.45), w2.a, k2).mul(.12)).toVar(), crest = smoothstep(.40, .74, h).toVar(); // crests are thin blades of water and let the light through
    const body = mix(vec3(.002, .042, .074), vec3(.008, .25, .30), thin.g.mul(crest.mul(.65).add(.35))).toVar();
    body.addAssign(vec3(.10, .92, .80).mul(crest.pow(3)).mul(thin.g).mul(.42)); body.mulAssign(U.seaLift);
    const sun = U.sun.mul(U.sunI); body.addAssign(sun.mul(thin).mul(g.pow(7).mul(.045).add(g.pow(40).mul(.13)).add(g.pow(300).mul(1.3))).mul(smoothstep(-526, -556, U.eye.z).mul(-.5).add(1)));
    // the sea opens in the finale: raw sky light around the tear
    const td = p.sub(U.tearC.xz).length().toVar(), R = holeR().toVar(); body.addAssign(vec3(.62, .95, .84).mul(U.tear).mul(smoothstep(R.add(75), R.add(18), td)).mul(.42));
    // creatures behind the surface, refracted
    const bk = float(0).toVar(); If(beasts.on.greaterThan(0), () => { const vs = V.xz.div(1.33).toVar(), bu = p.add(mix(vs.div(vs.dot(vs).oneMinus().sqrt()), I.xz.div(I.y.max(.2)), .16).mul(beasts.depth)).add(unturn(w0.xy.sub(.5), 0).mul(4).add(unturn(w1.xy.sub(.5), 1).mul(1.1)).mul(smoothstep(230, 90, D).mul(.45).add(.25))).sub(beasts.m.xy).div(beasts.m.zw).add(.5), be = beasts.tex.sample(bu.clamp(0, 1)), bin = smoothstep(.5, .47, max(abs(bu.x.sub(.5)), abs(bu.y.sub(.5))));
    bk.assign(smoothstep(.30, .66, beasts.tex.sample(bu.clamp(.02, .98)).level(2.6).a).mul(bin).mul(beasts.on)); const halo = beasts.tex.sample(bu.clamp(.02, .98)).level(5.2).a.mul(bin).mul(beasts.on).toVar(); body.addAssign(body.mul(1.1).add(vec3(.002, .055, .06)).mul(halo.mul(3).min(1)).mul(bk.oneMinus())); body.assign(mix(body, be.rgb.div(be.a.max(.4)).add(body.mul(.16)), bk.mul(.95))); }); // light bends around the body, so the shape stands out
    // reflection of the land below
    const r = reflect(V, N).toVar(), ry = r.y.negate().max(0), land = mix(vec3(.30, .075, .07), vec3(.10, .15, .12), smoothstep(.35, .75, wave(p, 640, 0, 0).level(3).a)).mul(thin.mul(1.2).add(.06));
    const refl = mix(mix(U.fogCol, U.ambSide, .45).mul(1.1), land, smoothstep(.02, .34, ry)).toVar();
    const col = mix(body, refl, F.mul(bk.mul(-.55).add(1))).toVar();
    // foam where rivers and splashes meet the sea
    const fo = texture(W.caus, p.div(19).add(vec2(T.mul(.02), 0))).b.toVar(), fm = float(0).toVar();
    for (const s of spouts) { const q = p.sub(vec2(s.x, s.y)).length().div(s.z), rp = sin(q.mul(9).sub(T.mul(3.2))).mul(.5).add(.5); fm.addAssign(smoothstep(3.4, .3, q).mul(rp.mul(.35).add(.65)).mul(s.w)); }
    for (const s of ring) If(s.w.greaterThan(0), () => { const q = p.sub(s.xy).length(), w = s.z.mul(s.w.mul(9).add(8)).add(.5); fm.addAssign(exp(q.sub(w).div(s.w.mul(2.2).add(1)).pow(2).negate()).add(smoothstep(w, 0, q).mul(.45).mul(s.w)).mul(s.w)); }); // hard hits throw wide rings and leave foam inside
    // where the anchor round struck: a wave of foam runs out, the water inside darkens and is drawn into the hanging tip
    If(shock.w.greaterThan(0).or(U.bulge.z.greaterThan(0)), () => { const sq = p.sub(shock.xy).toVar(), sr0 = sq.length().toVar(), sa = atan(sq.y, sq.x).div(6.28318), pull = U.bulge.z.div(17).clamp(0, 1).toVar(), arm = texture(W.caus, vec2(sa.mul(4), sr0.max(.5).log().mul(.42).add(T.mul(.7)))).level(2.4).b.toVar(), tear = texture(W.fall, vec2(sa.mul(5), sr0.sub(shock.z).div(34))).level(1.5).toVar();
    const sr = sr0.add(w0.a.sub(.45).mul(shock.z.mul(.34).add(3))).add(w1.a.sub(.45).mul(shock.z.mul(.22).add(2))).add(w2.a.sub(.45).mul(2.6)).toVar(); // the wave runs faster in the troughs, so its edge is torn
    col.mulAssign(smoothstep(U.bulge.w.mul(2.8), U.bulge.w.mul(.7), p.sub(U.bulge.xy).length()).mul(pull).mul(.6).oneMinus());
    const wav = exp(sr.sub(shock.z).div(shock.z.mul(.05).add(1.2)).pow(2).negate()).mul(tear.r.mul(1.1).add(.35)).add(smoothstep(shock.z, shock.z.mul(.30), sr).mul(smoothstep(.34, .74, tear.r.mul(.6).add(fo.mul(.5)))).mul(.62)).mul(shock.w).toVar();
    const tip = exp(sr0.add(w2.a.sub(.45).mul(5)).div(U.bulge.w.mul(.40)).pow(2).negate()).mul(arm.mul(.9).add(.55)).add(exp(sr0.div(U.bulge.w.mul(1.35)).pow(2).negate()).mul(smoothstep(.38, .70, arm)).mul(.9)).mul(pull).toVar();
    col.assign(mix(col, vec3(.72, .96, .95).mul(thin.mul(1.4).add(.12)), smoothstep(.14, .85, wav).add(tip).min(1).mul(.94))); });
    fm.addAssign(smoothstep(.66, .82, w0.a.mul(.62).add(w1.a.mul(.38))).mul(.8));
    col.assign(mix(col, vec3(.85, .97, .96).mul(thin.mul(1.5).add(.05)), smoothstep(.18, .75, fo.mul(fm).mul(1.55)).mul(.92)));
    // the well through the sea: roaring walls, then open sky
    If(U.tear.greaterThan(0), () => { const wo = p.sub(U.tearC.xz).normalize(), cx = atan(wo.y, wo.x).div(6.28318).add(.5).toVar(), up = smoothstep(R.add(20), R, td).toVar(), run = R.add(44).sub(td).add(up.mul(96)).toVar(), wf = wellTex(cx, run.sub(T.mul(WELL * .8)), 0).toVar(), rag = wf.y.sub(.5).mul(3);
    const wall = smoothstep(R.add(46), R.add(16), td.add(rag)).mul(smoothstep(.03, .22, U.tear)).toVar(), lipF = exp(td.sub(R.add(25)).div(7).pow(2).negate()).mul(.30);
    col.assign(mix(col, wellLight(wo, up, smoothstep(.34, .92, wf.x.add(lipF)).mul(.75), R), wall.mul(up.mul(4).min(1).mul(.45).add(.55)))); col.assign(mix(col, openSky(V), smoothstep(R.add(4.0), R.add(1.8), td.add(rag.mul(.5))).mul(smoothstep(.04, .20, U.tear)))); });
    const gz = max(0, V.dot(sunV)); col.assign(mix(col, U.fogCol.mul(.62).add(U.ambSide.mul(.30)).add(U.sun.mul(gz.pow(3).mul(.9))), smoothstep(420, 2300, D).mul(U.tear.mul(-.5).add(1)))); // the far sea melts into bright haze
    return vec4(col.mul(1.12), 1);
  })();
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.castShadow = false; o.onBeforeRender = () => {}; o.name = 'sea'; o.renderOrder = 6; // last of the solid things: whatever stands in front saves its many texture reads
  const table = new THREE.IndirectStorageBufferAttribute(new Uint32Array(rows), 5), show = []; g.setIndirect(table, show); const all = () => { show.length = 0; for (let k = 0; k <= SL; k++) show.push(k * 20); }; all();
  o.userData.update = e => { off.value.set(Math.round(e.x / 8) * 8, Math.round(e.z / 8) * 8); all(); };
  const q = new THREE.Vector3(); o.userData.cull = cam => { // slices between the left and the right edge of the picture. Straight up or down in view: all of them
    const up = s => { for (let p = 0; p < 24; p += 4) if (Math.abs(view.pl[p] * _f.x + view.pl[p + 1] * _f.y + view.pl[p + 2] * _f.z) < .99 && s * view.pl[p + 1] < -.05) return false; return true; }; _f.set(0, 0, -1).transformDirection(cam.matrixWorld); if (up(1) || up(-1)) return;
    const a0 = Math.atan2(_f.z, _f.x), e = cam.matrixWorld.elements; let l = 0, h = 0; for (const x of [-1, 1]) for (const y of [-1, 1]) { q.set(x, y, .5).applyMatrix4(cam.projectionMatrixInverse).applyMatrix4(cam.matrixWorld); let d = Math.atan2(q.z - e[14], q.x - e[12]) - a0; d -= Math.round(d / 6.28318) * 6.28318; if (d < l) l = d; if (d > h) h = d; }
    show.length = 1; const w = Math.PI * 2 / SL, from = Math.floor((a0 + l - .14) / w), to = Math.floor((a0 + h + .14) / w); if (to - from >= SL - 1) return all(); for (let k = from; k <= to; k++) show.push(((k % SL + SL) % SL + 1) * 20); }; // .14: the middle of the disc is up to 6 m beside the eye
  return o;
}
