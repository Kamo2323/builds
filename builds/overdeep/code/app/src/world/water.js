// Water that falls up: climbing rivers, beads lifting off the moss, rising rain, and the droplet bursts used by shots and kills.
import * as THREE from 'three/webgpu';
import { Many } from '../core/many.js';
import { Fn, vec2, vec3, vec4, float, uniform, attribute, texture, mix, smoothstep, positionGeometry, positionWorld, positionLocal, normalLocal, cameraPosition, cameraViewMatrix, cameraProjectionMatrix, sin, cos, fract, hash, instanceIndex, uv, varying, exp, max, min, floor, normalize, dot, refract, interleavedGradientNoise, screenCoordinate, positionPrevious, bool, normalView, positionViewDirection } from 'three/tsl';
import { W, U, T, SUN, seaField, uvw, absorb, ripple } from '../core/env.js';
import { skyRad } from '../core/ambient.js';
import { LeafMaterial, clock } from './flora.js';
import { spouts } from './sea.js';
const sunV = vec3(SUN.x, SUN.y, SUN.z);
export const noiseCut = a => a.greaterThan(interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mul(5.588238)))); // soft edges through the temporal upscaler
// Haze for things drawn after the light shafts pass
export const haze = (rgb, P) => { const d = P.sub(cameraPosition).length(), k = exp(d.mul(U.fogDen.mul(1.2)).negate()); return rgb.mul(k).add(U.fogCol.mul(.30).mul(k.oneMinus())); };

// torn water moving up: x metres around the column, y metres along it, all wrapped by whole turns so there is no seam. Returns foam, coverage, sideways slope
export const torn = (cx, y, girth, speed = 1, o = 0) => {
  const t = (w, h, v, k) => texture(W.fall, vec2(cx.mul(Math.max(1, Math.round(girth / w))).add(o + k), y.sub(T.mul(v * speed)).div(h).add(o * 3 + k))).rgb, a = t(13, 50, 15, 0).toVar(), b = t(6, 23, 20, .37).toVar(), c = t(2.4, 9.5, 25, .71).toVar();
  return vec3(a.r.mul(.42).add(b.r.mul(.36)).add(c.r.mul(.30)), a.g.mul(.62).add(b.g.mul(.40)).add(c.g.mul(.10)), a.b.add(b.b.mul(1.1)).add(c.b.mul(.8)).sub(1.45)).toVar();
};
export const camAxes = () => [camR(), camU()];
export const waterCol = foam => mix(vec3(.012, .15, .19), vec3(.62, .76, .78), foam), waterThrough = foam => mix(vec3(.03, .42, .47), vec3(.30, .52, .55), foam);
const tangent = () => normalize(normalView.cross(cameraViewMatrix.mul(vec4(0, 1, 0, 0)).xyz));
export const tornNormal = (dx, k = 1.1) => normalize(normalView.add(tangent().mul(dx.mul(k))));
// ---------- climbing rivers. Three nested shells of torn water, drawn solid with a dithered edge so they get shadows and haze
export const FALLS = [ // x, z, bottom, radius, strength, lean x, lean z
  [18.5, -330, -5, 6.2, 1, -4, 9], [-86, -118, 3, 5.5, .8, 6, 0], [-31.4, -184.7, 94, 1.9, .4, -2, -2], [-1.3, -189.8, 94, 1.9, .4, 2, -3], [-58, -372, 11, 5, .8, 4, 0], [96, -60, 2, 5, .8, 0, 0], [-120, -250, 10, 6, .8, 0, 0]];
for (const [x, z, , r, s, lx, lz] of FALLS) spouts.push(new THREE.Vector4(x + lx, z + lz, r, s));
const SPEED = 19; // metres a second, upward
export function makeFalls(top) {
  const G = new THREE.Group(); G.name = 'falls'; G.userData.many = [];
  // three nested layers: a dense core, torn ropes round it, loose shreds outside. All columns share the three materials, their size travels with the vertices
  for (const [k, [kr, sp]] of [[.70, 1], [1, .90], [1.36, .74]].entries()) {
    const items = FALLS.map(([x, z, y0, r, , lx, lz], i) => {
      const y1 = top(x + lx, z + lz) + 3, H = y1 - y0, near = i < 1, S = near ? 84 : 52, R = near ? 160 : 84, pos = [], nor = [], uvs = [], fp = [], idx = [];
      for (let b = 0; b <= R; b++) { const t = b / R, y = t * H, fl = 1 + 1.15 * Math.exp(-y / 4.5) + 1.7 * Math.exp(-(H - y) / 7) + .16 * Math.sin(y * .11 + i * 2) * Math.min(1, y / 12) * Math.min(1, (H - y) / 12); for (let a = 0; a <= S; a++) { const q = a / S * Math.PI * 2, el = 1 + .22 * Math.cos(2 * q + i); pos.push(x + Math.cos(q) * r * kr * fl * el + lx * t * t, y0 + y, z + Math.sin(q) * r * kr * fl * el + lz * t * t); nor.push(Math.cos(q), 0, Math.sin(q)); uvs.push(a / S, y); fp.push(r, H, i * .37, r * kr * 6.28); } }
      for (let b = 0; b < R; b++) for (let a = 0; a < S; a++) { const p = b * (S + 1) + a; idx.push(p, p + S + 1, p + 1, p + 1, p + S + 1, p + S + 2); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)); g.setAttribute('fp', new THREE.Float32BufferAttribute(fp, 4)); g.setIndex(idx); g.computeBoundingSphere(); g.boundingSphere.radius += r * 2; return { geo: [g] };
    });
    const m = new LeafMaterial({ side: THREE.DoubleSide }); m.name = 'fall' + k; const c = uv(), P = attribute('fp', 'vec4'), r = P.x, off = P.z, girth = P.w, rep = w => floor(girth.div(w).add(.5)).max(1), v = SPEED * sp, turns = rep(9), run = c.y.sub(T.mul(v));
    const slow = (su, sv, o, l) => texture(W.caus, vec2(c.x.mul(turns).mul(su).add(off).add(o), run.div(sv))).level(l).b, g1 = slow(.5, 74, .1, 6.6).toVar(), g2 = slow(1, 41, .4, 5.4).toVar(); // bulges that travel with the water
    const t = (w, h, o) => texture(W.fall, vec2(c.x.mul(rep(w)).add(off).add(o + k * .23), run.div(h).add(o * 3 + k * .41))).rgb, a = t(15, 84, 0).toVar(), b = t(7, 46, .37).toVar(), d = t(2.7, 20, .71).toVar();
    const foam0 = a.r.mul(.40).add(b.r.mul(.42)).add(d.r.mul(.34)).toVar(), cov = a.g.mul(.58).add(b.g.mul(.44)).add(d.g.mul(.14)).toVar(), sl = a.b.add(b.b.mul(1.2)).add(d.b.mul(1.0)).sub(1.6);
    const foot = exp(c.y.div(-6)).toVar(), head = exp(P.y.sub(c.y).div(-10)).toVar(), th = [.10, .40, .74][k];
    const cut = smoothstep(th, th + [.10, .16, .22][k], cov.sub(head.mul(k * .30)).add(foot.mul(.12)));
    const foam = smoothstep(.27, .90, foam0.mul(1.12).add(foot.mul(.45)).add(head.mul(.40)).add(k * .10)).toVar(), push = normalLocal.mul(r).mul(g1.sub(.5).mul(2.6).add(g2.sub(.5).mul(1.5)).add(b.r.sub(.4).mul(.10)));
    m.positionNode = Fn(builder => { const q = positionLocal.add(push).toVar(); if (builder.needsPreviousData()) positionPrevious.assign(q.sub(vec3(0, T.sub(clock.prev).mul(v), 0))); return q; })(); // the pattern itself moves: tell the upscaler where it was
    m.maskNode = noiseCut(cut.mul(1.02)); m.maskShadowNode = bool(k === 1); m.normalNode = tornNormal(sl, 1.5);
    const face = normalView.dot(positionViewDirection).abs().toVar(), thin = face.oneMinus().pow(1.6).toVar();
    m.colorNode = vec4(mix(vec3(.010, .13, .17), vec3(.80, .92, .94), foam), 1); m.roughnessNode = mix(.08, .65, foam); m.through = mix(vec3(.02, .40, .46), vec3(.62, .90, .92), foam.mul(.7).add(thin.mul(.5)).min(1)).mul(thin.mul(.9).add(.55)); m.aoNode = foam.mul(.6).add(.4); m.metalness = 0; m.wet = .5;
    const o = new Many(items, m, { name: 'fall' + k, cast: k === 1 }); G.add(o); G.userData.many.push(o);
  }
  G.add(makeMist(top), makeSpray(top)); return G;
}
// ---------- quads that face the camera
const quad = n => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = n; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); return g; };
const camR = () => vec3(cameraViewMatrix.element(0).x, cameraViewMatrix.element(1).x, cameraViewMatrix.element(2).x), camU = () => vec3(cameraViewMatrix.element(0).y, cameraViewMatrix.element(1).y, cameraViewMatrix.element(2).y);
const fx = (n, node, col) => { const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true }); m.vertexNode = node; m.outputNode = col; const o = new THREE.Mesh(quad(n), m); o.frustumCulled = false; o.castShadow = o.receiveShadow = false; o.matrixAutoUpdate = false; return o; };
// a tiny lens of water: the world upside down inside it, a hard sun glint, a dark rim
const lens = (q, P, glow) => Fn(() => {
  const r2 = q.dot(q).toVar(), z = r2.oneMinus().max(0).sqrt(), n = normalize(camR().mul(q.x).add(camU().mul(q.y)).add(P.sub(cameraPosition).normalize().mul(z.negate()))).toVar(), v = P.sub(cameraPosition).normalize();
  const t = refract(v, n, float(.75)), rf = v.reflect(n), F = v.dot(n).negate().max(0).oneMinus().pow(3), c = skyRad(t.mul(vec3(-1, -1, -1)), float(.3)).mul(.75).mul(z.mul(.7).add(.3)).add(skyRad(rf, float(.1)).mul(F)).toVar();
  c.addAssign(U.sun.mul(U.sunI).mul(rf.dot(sunV).max(0).pow(220).mul(5).add(t.dot(sunV).max(0).pow(14).mul(.5)))); const gs = glow.x.max(glow.y).max(glow.z).toVar(), hue = glow.div(gs.max(.001)); const red = smoothstep(.5, .9, hue.x.sub(hue.z)).toVar(); c.mulAssign(mix(vec3(1), hue.mul(mix(float(.34), float(.62), red)), gs.mul(mix(float(1), float(5), red)).min(1))); c.addAssign(glow.mul(r2.pow(2.5).mul(1.6).add(mix(float(.42), float(.10), red)))); return vec4(haze(c, P), smoothstep(1, .82, r2).mul(.92)); // coloured drops: light passes through dye, the rim shines
})();
export const rain = uniform(1), beadsK = uniform(1);
// beads: swell on the moss, let go, wobble upward
export function makeBeads(N = 1500, box = 17) {
  const i = instanceIndex, h = k => hash(i.mul(7).add(k)), life = h(3).mul(5).add(5), t = fract(T.div(life).add(h(4))).toVar(), cyc = floor(T.div(life).add(h(4)));
  const hx = hash(i.add(cyc.mul(977)).add(11)), hz = hash(i.add(cyc.mul(613)).add(29)), c = U.eye.xz, P = varying(vec3(0), 'vBeadP'), Q = varying(vec2(0), 'vBeadQ'), K = varying(float(0), 'vBeadK');
  const node = Fn(() => {
    const w = vec2(hx, hz).mul(box * 2).toVar(), a = c.sub(box), xz = a.add(w.sub(a).sub(floor(w.sub(a).div(box * 2)).mul(box * 2))).toVar(); // wraps around the player, fixed in the world
    const g = texture(W.hTex, uvw(xz)).level(0).r.toVar(), grow = smoothstep(0, .28, t), up = t.sub(.28).max(0).mul(life).toVar(), y = g.add(.03).add(up.mul(.22).add(up.mul(up).mul(.20)));
    const s = h(5).pow(2.5).mul(.030).add(.008).mul(grow).mul(smoothstep(1, .93, t)).toVar(), wob = sin(T.mul(5).add(h(6).mul(40))).mul(.12);
    const p = vec3(xz.x.add(sin(up.mul(1.7).add(h(7).mul(20))).mul(.07).mul(up)), y, xz.y.add(cos(up.mul(1.3).add(h(8).mul(20))).mul(.07).mul(up))).toVar(), e = xz.sub(c).length();
    s.mulAssign(smoothstep(box, box * .8, e)); s.mulAssign(beadsK.mul(smoothstep(.45, 1.7, p.sub(U.eye).length()))); P.assign(p); Q.assign(positionGeometry.xy.mul(1.02)); K.assign(h(9));
    return cameraProjectionMatrix.mul(cameraViewMatrix).mul(vec4(p.add(camR().mul(positionGeometry.x.mul(s).mul(wob.add(1)))).add(camU().mul(positionGeometry.y.mul(s).mul(float(1.12).sub(wob)))), 1));
  })();
  const o = fx(N, node, lens(Q, P, vec3(.05, .55, .6).mul(U.glow.pow(2)).mul(K.mul(.8)))); o.name = 'beads'; return o;
}
// rain that rises: thin streaks in a box around the camera
export function makeRain(N = 5200, B = [17, 11, 17]) {
  const i = instanceIndex, h = k => hash(i.mul(5).add(k + 100)), P = varying(vec3(0), 'vRainP'), Q = varying(vec2(0), 'vRainQ'), A = varying(float(0), 'vRainA'), V = h(4).mul(3.5).add(4.5);
  const node = Fn(() => {
    const b = vec3(...B), c = cameraPosition, w = vec3(h(1), h(2), h(3)).mul(b.mul(2)).add(vec3(T.mul(.35), T.mul(V), T.mul(-.2))), a = c.sub(b), p = a.add(w.sub(a).sub(floor(w.sub(a).div(b.mul(2))).mul(b.mul(2)))).toVar();
    const vel = vec3(.35, V, -.2).normalize(), to = c.sub(p), side = vel.cross(to).normalize(), d = to.length().toVar(), g = texture(W.hTex, uvw(p.xz)).level(0).r;
    A.assign(smoothstep(B[0], B[0] * .55, d).mul(smoothstep(.5, 1.6, d)).mul(smoothstep(.05, .8, p.y.sub(g))).mul(h(7).mul(.6).add(.4)).mul(step2(h(6), rain))); P.assign(p); Q.assign(positionGeometry.xy);
    return cameraProjectionMatrix.mul(cameraViewMatrix).mul(vec4(p.add(vel.mul(positionGeometry.y.mul(V.mul(.017)))).add(side.mul(positionGeometry.x.mul(d.mul(.0006).add(.0018)))), 1));
  })();
  const col = Fn(() => { const v = P.sub(cameraPosition).normalize(), g = v.dot(sunV).max(0), c = U.ambTop.mul(.9).add(U.ambSide.mul(.5)).add(U.sun.mul(U.sunI).mul(g.pow(8).mul(.5).add(.045))); return vec4(haze(c, P), A.mul(smoothstep(1, .1, Q.x.abs())).mul(smoothstep(1, .3, Q.y.abs())).mul(.55)); })();
  const o = fx(N, node, col); o.name = 'rain'; return o;
}
const step2 = (a, b) => smoothstep(b.add(.001), b.sub(.001), a);
// strings of drops torn off the sides of the rivers
function makeSpray(top, N = 520) {
  const L = []; FALLS.forEach(([x, z, y0, r, , lx, lz], j) => { const H = top(x + lx, z + lz) - y0; for (let i = 0; i < N * (j ? 1 : 2.4); i++) L.push(x, y0, z, H, r, lx, lz, i * .6180339 % 1); });
  const n = L.length / 8, B = new Float32Array(L), at = new THREE.InstancedInterleavedBuffer(B, 8), A = attribute('sA', 'vec4'), C = attribute('sB', 'vec4'), P = varying(vec3(0), 'vSprP'), Q = varying(vec2(0), 'vSprQ'), K = varying(float(0), 'vSprK'), h = k => hash(instanceIndex.mul(9).add(k + 400));
  const node = Fn(() => {
    const V = h(1).mul(9).add(9), y = fract(C.w.add(T.mul(V).div(A.w)).add(h(2))).mul(A.w).toVar(), t = y.div(A.w), q = h(3).mul(6.283).add(T.mul(h(4).sub(.5).mul(.3))), rr = C.x.mul(h(5).pow(2.2).mul(1.5).add(1.12)).mul(float(1).add(exp(y.div(-5)).mul(1.0)).add(exp(A.w.sub(y).div(-7)).mul(1.5)));
    const p = A.xyz.add(vec3(cos(q).mul(rr).add(C.y.mul(t).mul(t)), y, sin(q).mul(rr).add(C.z.mul(t).mul(t)))).toVar(), to = cameraPosition.sub(p), d = to.length(), side = vec3(0, 1, 0).cross(to).normalize(), w = h(6).pow(2).mul(.10).add(.02).max(d.mul(.0007)), len = V.mul(h(7).mul(.05).add(.03));
    P.assign(p); Q.assign(positionGeometry.xy); K.assign(h(8).mul(.7).add(.3).mul(smoothstep(3, 10, d))); return cameraProjectionMatrix.mul(cameraViewMatrix).mul(vec4(p.add(vec3(0, positionGeometry.y.mul(len), 0)).add(side.mul(positionGeometry.x.mul(w))), 1));
  })();
  const col = Fn(() => { const v = P.sub(cameraPosition).normalize(), g = v.dot(sunV).max(0), th = absorb(seaField(P.xz).y.sub(.2).max(0)), c = U.ambTop.mul(.8).add(U.ambSide.mul(.5)).add(U.sun.mul(U.sunI).mul(g.pow(5).mul(.4).add(.13)).mul(th)); return vec4(haze(c, P), K.mul(smoothstep(1, .1, Q.x.abs())).mul(smoothstep(1, .2, Q.y.abs())).mul(.62)); })();
  const o = fx(n, node, col); o.geometry.setAttribute('sA', new THREE.InterleavedBufferAttribute(at, 4, 0)); o.geometry.setAttribute('sB', new THREE.InterleavedBufferAttribute(at, 4, 4)); o.name = 'spray'; return o;
}
// soft clouds of spray where a river leaves the ground and where it meets the sea, and a thin veil along its length
function makeMist(top) {
  const L = []; FALLS.forEach(([x, z, y0, r, , lx, lz], j) => { const y1 = top(x + lx, z + lz), n = j ? 34 : 44; for (let i = 0; i < n; i++) { const a = i * 2.4, w = i % 4, t = w === 0 ? 1 : w === 1 ? .15 + .7 * ((i * .618) % 1) : 0, q = w === 1 ? .7 : 1 + (i % 5) * .30; L.push([x + Math.cos(a) * r * q + lx * t * t, w === 0 ? y1 - 5 - (i % 5) * 2.4 : w === 1 ? y0 + (y1 - y0) * t : y0 + 1 + (i % 5) * 2.4, z + Math.sin(a) * r * q + lz * t * t, r * (w === 1 ? 1.5 : 1.35 + (i % 4) * .45)]); } });
  const at = new THREE.InstancedBufferAttribute(new Float32Array(L.flat()), 4), d = attribute('dM', 'vec4'), P = varying(vec3(0), 'vMistP'), Q = varying(vec2(0), 'vMistQ'), K = varying(vec2(0), 'vMistK'), n = hash(instanceIndex);
  const node = Fn(() => { const t = fract(T.mul(n.mul(.05).add(.07)).add(n.mul(17))).toVar(), s = d.w.mul(t.mul(.9).add(.6)), p = d.xyz.add(vec3(0, t.mul(9).sub(2), 0)); P.assign(p); Q.assign(positionGeometry.xy); K.assign(vec2(smoothstep(0, .25, t).mul(smoothstep(1, .5, t)), n)); return cameraProjectionMatrix.mul(cameraViewMatrix).mul(vec4(p.add(camR().mul(positionGeometry.x.mul(s))).add(camU().mul(positionGeometry.y.mul(s))), 1)); })();
  const col = Fn(() => { const u = Q.mul(.085).add(vec2(K.y.mul(7), T.mul(-.016))), f = texture(W.caus, u).b.mul(.65).add(texture(W.caus, u.mul(2.7).add(.3)).b.mul(.35)), v = P.sub(cameraPosition), g = v.normalize().dot(sunV).max(0), near = smoothstep(2, 9, v.length()), a = smoothstep(1, .05, Q.length()).mul(smoothstep(.30, .66, f)).mul(K.x).mul(near).mul(.52), th = absorb(seaField(P.xz).y.sub(.2).max(0)), up = Q.y.mul(.25).add(.8); return vec4(haze(U.ambSide.mul(.55).add(U.ambTop.mul(.6)).add(U.sun.mul(U.sunI).mul(g.pow(5).mul(.22).add(.10))).mul(th.mul(.8).add(.2)).mul(up), P), a); })();
  const o = fx(L.length, node, col); o.geometry.setAttribute('dM', at); o.name = 'mist'; return o;
}
// ---------- bursts: every drop is written once and then flies by itself in the vertex shader
export class Drops {
  constructor(N = 9000) {
    this.N = N; this.i = 0; this.lo = N; this.hi = 0; const mk = () => { const a = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); a.setUsage(THREE.DynamicDrawUsage); return a; }; this.a = mk(); this.b = mk(); this.c = mk(); for (let i = 0; i < N; i++) this.a.array[i * 4 + 3] = -99;
    const a = attribute('dA', 'vec4'), b = attribute('dB', 'vec4'), c = attribute('dC', 'vec4'), P = varying(vec3(0), 'vDropP'), Q = varying(vec2(0), 'vDropQ'), G = varying(vec4(0), 'vDropG');
    // a: position, birth. b: velocity, life. c: hue, size, lift (upward pull), glow
    const node = Fn(() => {
      const age = T.sub(a.w).toVar(), k = age.div(b.w).toVar(), drag = float(1).sub(exp(age.mul(-1.9))).div(1.9), p = a.xyz.add(b.xyz.mul(drag)).add(vec3(0, c.z.mul(age.mul(age)).mul(.5), 0)).toVar(); const n = hash(instanceIndex);
      p.addAssign(vec3(sin(age.mul(3).add(n.mul(40))), 0, cos(age.mul(2.6).add(n.mul(70)))).mul(age.min(2)).mul(.10)); const sea = seaField(p.xz).x; p.y.assign(p.y.min(sea.sub(.3)));
      const on = smoothstep(0, .001, k).mul(smoothstep(1, .999, k)), s = c.y.mul(smoothstep(0, .06, k).mul(.5).add(.5)).mul(smoothstep(1, .55, k)).mul(on).toVar(), eye = p.sub(cameraPosition).length(); s.assign(s.min(eye.sub(.35).max(0).mul(.016))); const vy = b.y.mul(exp(age.mul(-1.9))).add(c.z.mul(age)), st = vy.abs().mul(.02).min(.7).add(1);
      P.assign(p); Q.assign(positionGeometry.xy.mul(1.02)); const hue = mix(vec3(.10, .85, 1.0), vec3(1.0, .11, .05), smoothstep(.3, .7, c.x)); G.assign(vec4(hue.mul(c.w).mul(smoothstep(1, .3, k)), 1));
      return cameraProjectionMatrix.mul(cameraViewMatrix).mul(vec4(p.add(camR().mul(positionGeometry.x.mul(s))).add(camU().mul(positionGeometry.y.mul(s).mul(st))), 1));
    })();
    this.o = fx(N, node, lens(Q, P, G.rgb)); this.o.name = 'drops'; const g = this.o.geometry; g.setAttribute('dA', this.a); g.setAttribute('dB', this.b); g.setAttribute('dC', this.c);
  }
  add(x, y, z, vx, vy, vz, { life = 2, size = .03, hue = 0, lift = 3, glow = 0 } = {}) { const i = this.i; this.a.array.set([x, y, z, T.value], i * 4); this.b.array.set([vx, vy, vz, life], i * 4); this.c.array.set([hue, size, lift, glow], i * 4); this.lo = Math.min(this.lo, i); this.hi = Math.max(this.hi, i + 1); this.i = (i + 1) % this.N; }
  burst(p, n, speed, o = {}, dir = null, R = Math.random) { for (let i = 0; i < n; i++) { const a = R() * 6.283, u = R() * 2 - 1, q = Math.sqrt(1 - u * u), s = speed * (.3 + R()), j = o.spread || .1; let v = [Math.cos(a) * q * s, u * s, Math.sin(a) * q * s]; if (dir) v = v.map((e, k) => e * .55 + dir[k] * s); this.add(p.x + (R() - .5) * j, p.y + (R() - .5) * j, p.z + (R() - .5) * j, ...v, { ...o, life: (o.life || 2) * (.5 + R()), size: (o.size || .03) * (.4 + R() * R() * 1.6) }); } }
  flush() { if (this.hi > this.lo) { for (const a of [this.a, this.b, this.c]) { a.clearUpdateRanges(); a.addUpdateRange(this.lo * 4, (this.hi - this.lo) * 4); a.needsUpdate = true; } this.lo = this.N; this.hi = 0; } }
}
