// Her hair: every wisp is a ribbon of real curve points that turns to the eye in the vertex shader. Shaded as fibres: a shine off the surface, light through the fibre, a coloured inner shine.
import * as THREE from 'three/webgpu';
import { Fn, storage, uniform, vertexIndex, attribute, varying, vec2, vec3, vec4, float, uint, int, normalLocal, positionPrevious, positionLocal, cameraPosition, cameraViewMatrix, normalView, positionView, positionWorld, positionViewDirection, dot, cross, exp, pow, max, min, sqrt, saturate, mix, smoothstep, clamp, abs, screenCoordinate, fract, select, If, Discard, cameraWorldMatrix, cameraProjectionMatrix, modelWorldMatrix } from 'three/tsl';
import { Points, store, unread } from './bones.js'; import { setReactive } from '../shared/material.js'; import { cam } from '../frame/motion.js'; import { SIZE } from '../light/wgsl.js';
export const pixel = uniform(.0008);                                    // width of one picture point at one metre
const dither = Fn(() => { const p = screenCoordinate.xy, c = float(cam.count.bitAnd(63)); return fract(fract(dot(p.add(c.mul(5.588238)), vec2(.06711056, .00583715))).mul(52.9829189)); });
const gauss = (b, x) => exp(x.mul(x).mul(-.5).div(b.mul(b))).div(b.mul(2.5066));
class HairLight extends THREE.LightingModel {
  constructor(o) { super(); this.o = o; }
  // surface shine (R), through (TT), inner shine (TRT) after Marschner 2003 with the fits of Karis 2016
  fibre(L, V, T, colour, rough, back) {
    const sL = dot(T, L).toVar(), sV = dot(T, V).toVar(), VoL = dot(V, L).toVar(), cL = sqrt(max(sL.mul(sL).oneMinus(), 1e-4)), cV = sqrt(max(sV.mul(sV).oneMinus(), 1e-4)), Lp = L.sub(T.mul(sL)), Vp = V.sub(T.mul(sV)), cosPhi = clamp(dot(Lp, Vp).div(max(cL.mul(cV), 1e-3)), -1, 1).toVar(), half = sqrt(saturate(cosPhi.mul(.5).add(.5))).toVar(), cosD = max(sqrt(saturate(sL.mul(sV).add(cL.mul(cV)).mul(.5).add(.5))), .15).toVar();
    const F = x => pow(saturate(float(1).sub(x)), 5).mul(.9535).add(.0465), tilt = float(.035), B = rough.mul(rough).toVar(), S = vec3(0).toVar();
    const Mr = gauss(B, sL.add(sV).add(tilt.mul(2))), Nr = half.mul(.25); S.addAssign(Mr.mul(Nr).mul(F(sqrt(saturate(VoL.mul(.5).add(.5))))).mul(mix(1, back, saturate(VoL.negate()))));
    const n1 = float(1.19).div(cosD).add(cosD.mul(.36)), a = float(1).div(n1), h = half.mul(a.mul(float(.6).sub(cosPhi.mul(.8))).add(1)), f = F(cosD.mul(sqrt(saturate(h.mul(h).oneMinus())))), Tt = pow(colour, sqrt(saturate(h.mul(a).mul(h.mul(a)).oneMinus())).mul(.5).div(cosD)), Mt = gauss(B.mul(.5).add(.02), sL.add(sV).sub(tilt)), Nt = exp(cosPhi.mul(-3.65).sub(3.98)); S.addAssign(Tt.mul(Mt.mul(Nt).mul(f.oneMinus().mul(f.oneMinus()))).mul(back));
    const f2 = F(cosD.mul(.5)), Ts = pow(colour, float(.8).div(cosD)), Ms = gauss(B.mul(2), sL.add(sV).sub(tilt.mul(4))), Ns = exp(cosPhi.mul(17).sub(16.78)); S.addAssign(Ts.mul(Ms.mul(Ns).mul(f2.oneMinus().mul(f2.oneMinus())).mul(f2))); return S;
  }
  direct({ lightDirection: L, lightColor, reflectedLight }) {
    const { colour, rough, tangent: T, out, gate, gloss } = this.o, V = positionViewDirection, Lw = cameraWorldMatrix.mul(vec4(L, 0)).xyz, open = gate(Lw).toVar(), S = this.fibre(L, V, T, colour, rough, open.mul(.8));
    const k = saturate(dot(out, L).mul(.55).add(.45)), sL = dot(T, L), dif = sqrt(max(sL.mul(sL).oneMinus(), 0)).mul(k).mul(1 / Math.PI), scat = colour.sqrt().mul(colour.mul(.6).add(.4)).mul(dif).mul(.55).mul(open.mul(.75).add(.25)); reflectedLight.directSpecular.addAssign(lightColor.mul(S).mul(gloss)); reflectedLight.directDiffuse.addAssign(lightColor.mul(scat));
  }
  indirect(b) { const { irradiance, reflectedLight, ambientOcclusion } = b.context, { colour, open } = this.o; reflectedLight.indirectDiffuse.addAssign(irradiance.mul(colour.sqrt().mul(colour.mul(.6).add(.4))).mul(open.mul(.9).add(.05)).mul(this.o.shade / Math.PI)); }
  indirectRadiance(at, b) {                                              // the sky mirrored along the fibre: a broad streak
    const { tangent: T, out, open, rough, colour } = this.o, V = positionViewDirection, N = T.cross(V).cross(T).negate().normalize(), n = mix(N.mul(dot(N, V).sign()), out, .45).normalize(), r = V.negate().reflect(n), d = cameraWorldMatrix.mul(vec4(r, 0)).xyz.normalize(), l = at(d, float(.55)), f = pow(saturate(dot(n, V)).oneMinus(), 4).mul(.35).add(.05); b.context.reflectedLight.indirectSpecular.addAssign(l.mul(f).mul(open.mul(open)).mul(.8));
  }
}
class HairMaterial extends THREE.MeshStandardNodeMaterial { static get type() { return 'HerHairMaterial'; } constructor(o) { super(); this.o = o; this.side = THREE.DoubleSide; this.metalness = 0; this.sunBehind = true; } setupLightingModel() { return new HairLight(this.o); } }
export function makeHair(ctx, bones, D, swing = null, look = {}) {
  const n = D.position.length / 3, head = bones.ix.head, joints = new Uint8Array(n * 4).fill(0), weights = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { joints[i * 4] = head; weights[i * 4] = 255; }
  const pts = new Points(bones, { position: D.position, normal: D.tangent, joints, weights, count: n }, swing), data = new Float32Array(n * 8); for (let i = 0; i < n; i++) { data.set([D.block[i * 4], D.block[i * 4 + 1], D.block[i * 4 + 2], D.block[i * 4 + 3], D.width[i] / 1000, D.u[i] / 255, D.seed[i] / 255, D.kind[i] + D.open[i] / 256], i * 8); }
  const info = store(data, 'vec4', 4).toReadOnly(), segs = D.count.reduce((a, c) => a + c - 1, 0), index = new Uint32Array(segs * 6), cut = []; let k = 0; const W = D.first.length, all = D.whole || W;          // all: wisps of the full head, W: how many of them are here (half with little memory)
  for (let w = 0; w < W; w++) { const f = D.first[w]; for (let i = 0; i < D.count[w] - 1; i++) { const a = (f + i) * 2; index[k++] = a; index[k++] = a + 1; index[k++] = a + 2; index[k++] = a + 1; index[k++] = a + 3; index[k++] = a + 2; } cut.push(k); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', unread(n * 2)); g.setIndex(new THREE.BufferAttribute(index, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .8, 0), 2.2);
  const point = vertexIndex.shiftRight(1), side = float(vertexIndex.bitAnd(1)).mul(2).sub(1), i0 = info.element(point.mul(2)), i1 = info.element(point.mul(2).add(1)), fat = uniform(look.fat || 1);
  const vBlock = varying(i0, 'vBlock'), vInfo = varying(i1, 'vInfo'), vSide = varying(side, 'vSide'), vTan = varying(pts.turn.element(point).xyz, 'vTan'), headRow = [0, 1, 2].map(r => bones.rows.element(int(head * 3 + r))), vL = varying(float(0), 'vCover');
  // the sun and the ways of the sky look at her side by side from hundreds of metres away (the fourth number of their projection is 1): there a hair is as wide as one point of their picture, at most 1 cm. Measured by the distance it was 35 cm wide and her head threw a dark oval of a metre
  const flat = ctx.film ? cameraProjectionMatrix.element(3).w.greaterThan(.5) : null, thin = float(2 / SIZE).div(cameraProjectionMatrix.element(0).x).clamp(.001, .010), eye = cameraWorldMatrix.element(2).xyz;
  const place = (P, T) => { const w = modelWorldMatrix.mul(vec4(P, 1)).xyz, v = cameraPosition.sub(w), far = v.length(), s = cross(T, flat ? select(flat, eye, v.div(far)) : v.div(far)), real = i1.x.mul(fat), drawn = max(real, flat ? select(flat, thin, far.mul(pixel).mul(.95)) : far.mul(pixel).mul(.95)); return { p: P.add(s.div(max(s.length(), 1e-4)).mul(side).mul(drawn).mul(.5)), cover: real.div(drawn) }; };
  const o = {}; const m = new HairMaterial(o);
  m.positionNode = Fn(b => { const T = pts.turn.element(point).xyz; if (b.needsPreviousData()) positionPrevious.assign(place(pts.last.element(point).xyz, T).p); const q = place(pts.now.element(point).xyz, T); vL.assign(q.cover); normalLocal.assign(modelWorldMatrix.mul(vec4(0, 0, 0, 1)).xyz.sub(cameraPosition).negate().normalize()); return q.p; })();
  const C = new THREE.Vector3(...D.centre), hc = uniform(C), bun = uniform(new THREE.Vector3(...D.bun)), hw = p => vec3(...headRow.map(r => dot(r, vec4(p, 1)))), back = d => vec3(headRow[0].x.mul(d.x).add(headRow[1].x.mul(d.y)).add(headRow[2].x.mul(d.z)), headRow[0].y.mul(d.x).add(headRow[1].y.mul(d.y)).add(headRow[2].y.mul(d.z)), headRow[0].z.mul(d.x).add(headRow[1].z.mul(d.y)).add(headRow[2].z.mul(d.z)));
  const centre = varying(modelWorldMatrix.mul(vec4(hw(hc), 1)).xyz, 'vHeadC'), bunC = varying(modelWorldMatrix.mul(vec4(hw(bun), 1)).xyz, 'vBunC'), isBun = varying(select(i1.w.greaterThanEqual(1).and(i1.w.lessThan(2)), float(1), float(0)), 'vIsBun');
  const T = cameraViewMatrix.mul(vec4(vTan, 0)).xyz.normalize().toVar(), seed = vInfo.z, u = vInfo.y, open = fract(vInfo.w), outW = mix(positionWorld.sub(centre).normalize(), positionWorld.sub(bunC).normalize(), isBun.mul(.75)).normalize(), out = cameraViewMatrix.mul(vec4(outW, 0)).xyz.normalize();
  // a wisp is several hairs: uneven across its width
  const strands = fract(seed.mul(17.3).add(vSide.mul(.5).add(.5).mul(2.4))).sub(.5).abs().mul(2), across = out;
  const tone = mix(vec3(.066, .034, .0195), vec3(.265, .138, .070), saturate(seed.mul(seed).mul(.55).add(smoothstep(.25, 1, u).mul(.45)))), colour = tone.mul(look.tone ?? 1).mul(strands.mul(.5).add(.7)), gate = d => { const l = back(d); return exp(max(0, vBlock.x.add(dot(vBlock.yzw, l))).mul(-.30)); };
  Object.assign(o, { shade: ctx.film ? .95 : 1.35, colour: colour.toVar(), rough: float(.25).add(seed.mul(.13)), gloss: float(1.35).add(fract(seed.mul(43.7)).pow(3).mul(1.5)), tangent: T.add(out.mul(seed.sub(.5).mul(.16))).add(positionViewDirection.cross(T).mul(vSide).mul(.10)).normalize(), out: mix(out, positionViewDirection, .25).normalize(), open, gate });
  m.colorNode = colour; m.roughnessNode = float(.6); m.normalNode = mix(out, positionViewDirection, .35).normalize(); m.maskNode = vL.greaterThan(dither().add(vInfo.z.mul(61.7)).add(vInfo.y.mul(7.3)).fract());   // every hair its own threshold: thirty thin hairs in one pixel cover it
  if (ctx.film) m.maskShadowNode = vL.mul(3).greaterThan(fract(seed.mul(91.7).add(u.mul(3))));
  const mesh = new THREE.Mesh(g, m); mesh.name = 'her-hair'; mesh.castShadow = mesh.receiveShadow = true;
  // while playing a quarter of the hairs throws the shadow
  let shown = cut.length; if (!ctx.film) { mesh.onBeforeShadow = () => g.setDrawRange(0, cut[Math.min(Math.ceil(all * .22), shown) - 1]); mesh.onAfterShadow = () => g.setDrawRange(0, cut[shown - 1]); }
  return { mesh, step: pts.step, points: pts, fat, detail(q) { const i = Math.max(1, Math.min(W, Math.round(all * q))) - 1; shown = i + 1; g.setDrawRange(0, cut[i]); fat.value = 1 / Math.sqrt(Math.min(q, W / all)); }, dispose() { g.dispose(); m.dispose(); } };
}
