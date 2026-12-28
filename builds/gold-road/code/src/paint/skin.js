// How every surface of the car answers light. One model for all: a base (coloured lacquer over metal flakes, plain matt, bare metal, woven carbon) and over it a clear coat that shows the surroundings sharply.
import * as THREE from 'three/webgpu';
import { Fn, If, float, vec2, vec3, vec4, ivec2, uniform, texture, textureLoad, attribute, screenCoordinate, positionWorld, positionGeometry, normalWorldGeometry, normalGeometry, normalWorld, normalView, cameraWorldMatrix, cameraViewMatrix, cameraPosition, modelWorldMatrix, dot, mix, max, min, pow, exp, sqrt, clamp, smoothstep, normalize, reflect, fwidth, length, log2, select, wgslFn, wgsl, cross, abs, step, float as f1 } from 'three/tsl';
import { softLevel, ROUGH } from './cube.js'; import { lampLight } from './glow.js';
const PI = Math.PI, sat = x => clamp(x, 0, 1), toWorld = v => normalize(cameraWorldMatrix.mul(vec4(v, 0)).xyz);
const D = (nh, a) => { const a2 = a.mul(a), q = nh.mul(nh).mul(a2.sub(1)).add(1); return a2.div(q.mul(q).mul(PI)); }, V = (nl, nv, a) => float(.5).div(mix(nl.mul(nv).mul(2), nl.add(nv), a).max(1e-4)), F = (f0, c) => f0.add(float(1).sub(f0).mul(pow(float(1).sub(c).max(0), 5)));
export const levelOf = r => { let o = float(4); for (let i = 3; i >= 0; i--) o = select(r.lessThan(ROUGH[i + 1]), r.sub(ROUGH[i]).div(ROUGH[i + 1] - ROUGH[i]).add(i).max(0), o); return o; };
// A small picture of noise that repeats: slope of soft bumps in r and g, slow noise in b, fast noise in a
export function grainTexture(n = 256) {
  // written for speed (was .7 s of the start, now a few hundredths, the same numbers): weights and wrapped places in lists
  let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, soft = r => { const a = new Float32Array(n * n), b = new Float32Array(n * n), m0 = 2 * 3 * r + 1, W = new Float64Array(m0), at = new Int32Array(n + m0); for (let i = 0; i < n * n; i++) a[i] = rnd() - .5; let s = 0; for (let i = 0; i < m0; i++) { const d = i - 3 * r; s += W[i] = Math.exp(-d * d / (2 * r * r)); } for (let i = 0; i < n + m0; i++) at[i] = (i - 3 * r + 4 * n) % n;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { let v = 0; for (let i = 0; i < m0; i++) v += a[y * n + at[x + i]] * W[i]; b[y * n + x] = v / s; } for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { let v = 0; for (let i = 0; i < m0; i++) v += b[at[y + i] * n + x] * W[i]; a[y * n + x] = v / s; } let m = 0; for (let i = 0; i < n * n; i++) m = Math.max(m, Math.abs(a[i])); for (let i = 0; i < n * n; i++) a[i] /= m; return a; };
  const h = soft(4), slow = soft(16), px = new Uint8Array(n * n * 4), at = (x, y) => h[((y + n) % n) * n + (x + n) % n]; let m = 0; const gx = new Float32Array(n * n), gy = new Float32Array(n * n); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = y * n + x; gx[i] = at(x + 1, y) - at(x - 1, y); gy[i] = at(x, y + 1) - at(x, y - 1); m = Math.max(m, Math.abs(gx[i]), Math.abs(gy[i])); }
  for (let i = 0; i < n * n; i++) { px[i * 4] = (gx[i] / m * .5 + .5) * 255; px[i * 4 + 1] = (gy[i] / m * .5 + .5) * 255; px[i * 4 + 2] = (slow[i] * .5 + .5) * 255; px[i * 4 + 3] = rnd() * 255; }
  const t = new THREE.DataTexture(px, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; t.name = 'grain'; return t;
}
// Single flakes that catch the sun. Each cell holds a number of tiny mirrors, a cell is always a bit bigger than a pixel, so nothing crawls. Mean value 1.
const glint = wgslFn(/* wgsl */`
fn glint(q: vec2f, tilt: vec2f, px: f32, sheet: f32, chance: f32) -> f32 {
  let l = max(log2(max(px * 1.4, .00035) / .00035), 0.); var sum = 0.; let f = fract(l);
  for (var i = 0; i < 2; i++) {
    let lev = floor(l) + f32(i); let size = .00035 * exp2(lev); let id = floor(q / size); let many = exp2(2. * lev) * .55; let w = select(1. - f, f, i == 1);
    var h = vec3u(vec3i(vec3f(id, lev * 7. + sheet))) * vec3u(1664525u, 1013904223u, 73856093u) + 12345u; h.x += h.y * h.z; h.y += h.z * h.x; h.z += h.x * h.y; h ^= h >> vec3u(16u); h.x += h.y * h.z; h.y += h.z * h.x; h.z += h.x * h.y; let r = vec3f(h >> vec3u(8u)) / 16777216.;
    let t = floor(tilt / .035 + r.xy); var g = vec2u(vec2i(t) + 4096) * vec2u(1597334677u, 3812015801u) + h.xy; g.x ^= g.y >> 15u; g.x *= 2246822519u; g.x ^= g.x >> 13u; g.x *= 3266489917u; g.x ^= g.x >> 16u; let z = f32(g.x >> 8u) / 16777216.;
    let mean = many * chance; let few = select(0., 1. / max(mean, 1e-4), z < mean); let lots = max(1. + (z - .5) * 3.4 / sqrt(max(mean, 1e-3)), 0.); sum += w * mix(few, lots, smoothstep(.6, 2.5, mean));
  }
  return min(sum, 60.);
}`);
export class SkinModel extends THREE.LightingModel {
  constructor(paint, o) { super(); this.P = paint; this.o = o; }
  start(b) {
    const { P, o } = this, u = P.u, v = this.v = {}; v.W = normalize(cameraPosition.sub(positionWorld)).toVar(); v.G = normalWorldGeometry.toVar(); v.N = (o.normal ? o.normal : normalWorld).toVar(); v.C = (o.coatNormal || v.N).toVar();
    v.nv = max(dot(v.N, v.W), .02).toVar(); v.cv = max(dot(v.C, v.W), .001).toVar(); v.free = (b.geometry.hasAttribute('open') ? attribute('open', 'vec4') : vec4(normalGeometry, 1)).toVar(); v.bent = (P.part ? P.part.turn(v.free.xyz) : normalize(modelWorldMatrix.mul(vec4(v.free.xyz, 0)).xyz)).toVar(); v.ao = sat(o.lacquer || o.glass ? v.free.w : pow(sat(v.free.w), o.deep ?? .5)).toVar();      // dark hollows between bright parts: light that bounced more than once
    v.rough = float(o.rough ?? .5).toVar(); v.a = v.rough.mul(v.rough).toVar(); v.coat = float(o.coat ?? 0).toVar(); v.base = vec3(o.base ?? vec3(0)).toVar(); v.spec = vec3(o.spec ?? vec3(.04)).toVar(); v.dust = float(0).toVar(); v.tone = vec3(1).toVar();
    if (o.dusty !== false) v.dust.assign(P.dustAt(v)); if (o.beads) { v.drop = o.beads.w; v.dust.mulAssign(float(1).sub(v.drop).mul(u.wet.mul(.6).oneMinus())); } if (o.lacquer) { const m = c => sqrt(float(1).sub(float(1).sub(c.mul(c)).div(2.25))); v.mu = m(v.nv).toVar(); v.path = m; v.shift = smoothstep(.0, 1, pow(v.nv.oneMinus(), 1.6)).toVar(); v.sigma = mix(u.sigma, u.sigmaEdge, v.shift.mul(u.flop)).toVar(); }
    v.f0 = float(o.f0 ?? u.coatF0); v.fc = F(v.f0, v.cv).mul(v.coat).mul(v.dust.mul(.85).oneMinus()).toVar(); if (o.flakes) { const q = positionGeometry, n = normalGeometry.abs(); v.q = select(n.x.greaterThan(n.y).and(n.x.greaterThan(n.z)), q.zy, select(n.y.greaterThan(n.z), q.xz, q.xy)).toVar(); v.px = max(length(fwidth(positionWorld)).mul(.7), 1e-5).toVar(); }
    super.start(b);
  }
  tint(c) { const v = this.v, lens = v.drop ? mix(float(1), dot(this.o.beads.xyz, vec3(-.35, -.9, .2)).mul(.9).add(.82).clamp(.25, 1.7), v.drop) : float(1); return lens.mul( this.o.lacquer ? exp(v.sigma.negate().mul(float(1).div(v.mu).add(float(1).div(v.path(c))).mul(.5))) : vec3(1)); }
  direct({ lightDirection, lightColor, reflectedLight: r }) {
    const { v, o, P } = this, u = P.u, L = toWorld(lightDirection).toVar(), H = normalize(L.add(v.W)).toVar(), nl = sat(dot(v.N, L)).toVar(), nh = sat(dot(v.N, H)).toVar(), vh = sat(dot(v.W, H)).toVar(), fc = F(v.f0, vh).mul(v.coat).mul(v.dust.oneMinus()).toVar(), through = float(1).sub(fc).mul(v.dust.oneMinus()).toVar(), light = lightColor.toVar();
    if (o.lacquer) {
      const t = this.tint(nl).mul(through), g = o.flakes ? mix(float(1), glint(v.q, vec2(dot(H, normalize(vec3(v.N.y, v.N.z, v.N.x))), dot(H, normalize(vec3(v.N.z, v.N.x, v.N.y)))), v.px, 3, float(.0035).mul(D(nh, v.a)).min(1)), u.flake) : float(1);
      r.directSpecular.addAssign(light.mul(nl).mul(t).mul(u.metal).mul(D(nh, v.a).mul(V(nl, v.nv, v.a)).mul(g).mul(u.glow).add(D(nh, float(.42)).mul(V(nl, v.nv, float(.42))).mul(u.wide))));
    } else if (!o.glass) { r.directDiffuse.addAssign(light.mul(nl).mul(through).mul(v.base).mul(1 / PI)); const a = max(v.a, .012), f = mix(v.spec, vec3(1), pow(vh.oneMinus(), 5).mul(o.metal ? 1 : .6)), aniso = o.aniso ? o.aniso(H, L, v) : D(nh, a).mul(V(nl, v.nv, a)); r.directSpecular.addAssign(light.mul(nl).mul(through).mul(f).mul(aniso)); }
    if (o.coat !== undefined) { const cl = sat(dot(v.C, L)), a = u.coatA; r.directSpecular.addAssign(light.mul(cl).mul(fc).mul(D(sat(dot(v.C, H)), a)).mul(V(cl, v.cv, a))); }
    if (o.dusty !== false) r.directDiffuse.addAssign(light.mul(nl).mul(v.dust).mul(u.dustColour).mul(1 / PI)); if (o.glow) r.directDiffuse.addAssign(light.mul(sat(dot(v.N, L).negate())).mul(o.glow).mul(1 / PI));
  }
  indirect(b) {
    const { v, o, P } = this, u = P.u, C = P.cube, r = b.context.reflectedLight, ssao = b.context.ambientOcclusion ? float(b.context.ambientOcclusion) : float(1), ao = v.ao.mul(ssao).toVar(), R = reflect(v.W.negate(), v.N).toVar(), bent = normalize(mix(v.N, v.bent, .6));
    // shut: playing without mirror rays the cube does not know that body and bay stand in the way, so arms and diffuser would shine like chrome under the open sky
    const cone = sqrt(sat(v.ao).oneMinus()), hard = P.part && sqrt(sat(v.free.w).oneMinus()).toVar(), shut = P.part ? o.alone ? o.alone : (d, soft) => max(smoothstep(hard.sub(soft), hard.add(soft), dot(v.bent, d)), o.metal ? .22 : .06) : undefined, openTo = (d, soft) => smoothstep(cone.sub(soft), cone.add(soft), dot(v.bent, d)), soft5 = C.farSoft(positionWorld, bent, 5).mul(ao), matt = (P.traced ? P.traced(soft5, b.material) : soft5).toVar(), self = v.base.mul(0).add(u.selfColour);
    // Under a deck the light from above is gone. How much of it is left says how far the paint is opened, as eye and camera do there. shade 0 = open sky, everything as it was, 1 = deep under a deck (docs/paint.md)
    const lifted = !P.noLift, wide = d => dot(C.farSoft(positionWorld, d, 5).rgb, vec3(.2126, .7152, .0722)), shade = lifted ? smoothstep(u.dimLo, u.dimHi, wide(vec3(0, 1, 0))).oneMinus().toVar() : null; if (lifted) v.wide = wide(normalize(bent.add(vec3(0, .12, 0)))).max(wide(normalize(bent.add(vec3(0, -.9, 0)))).mul(.8)).toVar();
    const way = o.metal || o.lacquer ? max(sat(openTo(R, v.rough.mul(.5).add(.12))).mul(ssao), float(o.lift ?? 0)).toVar() : ao, under = v.dust.oneMinus().mul(float(1).sub(v.fc)).toVar();
    if (o.lacquer) { const s1 = C.farSoft(positionWorld, R, levelOf(v.rough)), s2 = C.farSoft(positionWorld, normalize(R.add(v.N)), 4), light = s1.mul(.72).add(s2.mul(.38)).mul(way).mul(lifted ? mix(u.fill, u.dimFill, shade) : u.fill).add(matt.mul(u.selfColour).mul(way.oneMinus())); r.indirectSpecular.addAssign(light.mul(this.tint(v.nv)).mul(u.metal).mul(under)); }
    else if (!o.glass) { r.indirectDiffuse.addAssign(matt.mul(v.base).mul(under)); const f = o.metal ? mix(v.spec, vec3(1), pow(v.nv.oneMinus(), 5).mul(v.rough.oneMinus())) : mix(v.spec, vec3(max(v.rough.oneMinus(), .04)), pow(v.nv.oneMinus(), 5)); if (o.mirror === 'half') r.indirectSpecular.addAssign(P.mirrorAt(v.N, v.W, shut).mul(.72).add(C.farSoft(positionWorld, R, levelOf(v.rough)).mul(way).mul(.28)).mul(f).mul(under)); else if (!o.mirror) r.indirectSpecular.addAssign(C.farSoft(positionWorld, R, levelOf(v.rough)).mul(f).mul(way).mul(under)); else r.indirectSpecular.addAssign(P.mirrorAt(v.C, v.W, shut).mul(f).mul(under)); }
    // The camera mostly sees the shaded back, and the lit road and the openings between columns throw light into the paint, from the direction it really comes from. Without it the car is a black blob. Film and playing alike (docs/paint.md)
    if (o.lacquer && lifted) { const sunlit = dot(r.directSpecular, vec3(.3, .3, .4)).mul(u.liftSun).add(1); r.indirectDiffuse.addAssign(u.lift.mul(v.wide.mul(u.dimRoad).max(u.dimLeast)).mul(mix(u.dimOpen, u.dimLift, shade)).mul(pow(v.nv, .5)).mul(mix(float(.35), float(1), ao)).mul(under).div(sunlit)); }
    if (lifted && !o.lacquer && !o.glass && o.mirror !== true) r.indirectDiffuse.addAssign(v.wide.mul(mix(float(.45), float(1), ao)).mul(max(o.metal ? v.spec.mul(.5) : v.base, vec3(.012))).mul(mix(u.dimOpen, float(1), shade)).mul(u.dimParts));      // tyres, arms, bay: black on black was a hole in the picture
    if (o.coat !== undefined) { const m = P.mirrorAt(v.C, v.W, o.lacquer || o.glass ? openTo : shut || openTo).toVar(); if (o.lacquer || o.glass) { const l = dot(m, vec3(.2126, .7152, .0722)).max(1e-5).toVar(), up = reflect(v.W.negate(), v.C).y.toVar(), sky = smoothstep(-.06, .05, up), hi = max(m.x, max(m.y, m.z)).max(1e-5), lo = min(m.x, min(m.y, m.z)), grey = smoothstep(.22, .6, hi.sub(lo).div(hi)).oneMinus().toVar(), cap = o.glass ? u.cap.mul(.5) : u.cap;
      const toe = lifted ? mix(u.toe, u.dimToe, shade) : u.toe, k = l.mul(l.div(l.add(toe))).toVar(), held = cap.mul(exp(k.div(cap).negate()).oneMinus()); m.assign(max(l.add(m.sub(l).mul(u.rich)), 0).mul(held).div(l)); m.mulAssign(mix(vec3(1), mix(o.glass ? vec3(u.road) : u.cool.mul(u.road), u.haze, sky), grey)); }      // like a polarising filter on the lens: dark things turn black (toe), white clouds are held back (cap) and take the blue of the sky (haze), the grey road goes dark and cobalt (road, cool), flowers and leaves stay
      r.indirectSpecular.addAssign(m.mul(v.fc)); this.mirrored = m; }
    if (!o.lacquer && !o.glass && !o.lamp) {      // the open bay under the tail: the sunlit road behind and below throws light in, past everything that hides the sky from it
      const c = u.carInv.mul(vec4(positionWorld, 1)).xyz.toVar(), n = u.carInv.mul(vec4(v.N, 0)).xyz, in_ = smoothstep(-1.10, -1.50, c.z).mul(smoothstep(.74, .66, abs(c.x))).mul(smoothstep(.62, .52, c.y)).mul(max(dot(n, vec3(0, -.60, -.80)), 0).add(.22)).mul(u.bay).toVar(), road = C.farSoft(positionWorld, P.u.behind, 5).toVar(); r.indirectDiffuse.addAssign(road.mul(in_).mul(o.metal ? v.spec.mul(1.1) : v.base)); }
    if (o.dusty !== false) r.indirectDiffuse.addAssign(matt.mul(v.dust).mul(u.dustColour));
    if (o.lampLit !== false) r.indirectDiffuse.addAssign(lampLight(u.carInv.mul(vec4(positionWorld, 1)).xyz, normalize(u.carInv.mul(vec4(v.N, 0)).xyz), u.red.mul(u.redLight), u.white).mul(max(v.base, vec3(.035))).mul(o.lampLit ?? 1));      // the car's own lamps on what stands beside them
  }
}
let serial = 0;
export class SkinMaterial extends THREE.MeshStandardNodeMaterial {
  static get type() { return 'GRSkinMaterial'; }
  constructor(paint, name, skin = {}) { super(); this.name = name; this.paint = paint; this.skin = skin; this.serial = ++serial; this.noPoints = true; this.isCarSkin = true; this.mirrorNode = null; this.mirrorNormal = skin.mirror || skin.coat !== undefined ? (skin.coatNormal || skin.normal || normalWorld) : null; this.colorNode = vec4(vec3(skin.base ?? vec3(0)), 1); this.roughness = .5; this.metalness = 0; if (skin.reactive !== false) paint.react(this, skin.reactive); }
  setupLightingModel() { return new SkinModel(this.paint, this.skin); }
  customProgramCacheKey() { return super.customProgramCacheKey() + ':' + this.serial; }
}
