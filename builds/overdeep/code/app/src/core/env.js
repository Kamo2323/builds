// The planet's light: sun direction, sea height and thickness, caustics, and the mood of each place.
import * as THREE from 'three/webgpu';
import { If, Fn, vec2, vec3, vec4, float, texture, uniform, exp, mix, smoothstep, time, max, min, pow, clamp, sin, dot } from 'three/tsl';
import { bytes, json, drop } from './net.js'; import { file, data } from './pictures.js';
export const SUN = new THREE.Vector3(.42, .80, -.50).normalize();
export const A = 'assets/world/';
export const W = {}; // world data, filled by load()
export const T = uniform(0); // game clock in seconds. Everything animates from this, so a recording is repeatable.
export const U = {
  sun: uniform(new THREE.Color(1, .86, .64)), sunI: uniform(7.2), ambTop: uniform(new THREE.Color()), ambSide: uniform(new THREE.Color()), ambLow: uniform(new THREE.Color()),
  fogCol: uniform(new THREE.Color()), fogDen: uniform(.006), fogLow: uniform(.02), exposure: uniform(1), glow: uniform(0), eye: uniform(new THREE.Vector3()), frame: uniform(0), tear: uniform(0), // tear: 0..1, the sky opening in the finale
  tearC: uniform(new THREE.Vector3(0, 0, -640)), bulge: uniform(new THREE.Vector4(0, 0, 0, 1)), // anchor round: x z depth radius
  sat: uniform(1), warm: uniform(0), vign: uniform(.32), scatter: uniform(1), shaftK: uniform(1), con: uniform(0), seaLift: uniform(1),
};
const img = async (u, f, exact, small) => { const t = await file(u, { kind: 'raw', flipY: true, rank: 0, exact, small }); t.anisotropy = f || 8; return t; }; // file() makes an ImageBitmap, never an <img>: Safari and Firefox can't copy one to the card, and three.js would leave the sea black without a word
const bin = async (u, C) => new C(await bytes(u));
export async function load() {
  const [j, ground, sea, mask, waves, caus, ocean, fall] = await Promise.all([json(A + 'world.json'), bin(A + 'ground.bin', Uint16Array), bin(A + 'sea.bin', Float32Array), bin(A + 'mask.bin', Uint8Array), img(A + 'waves.png', 16, true), img(A + 'caustics.png'), img(A + 'ocean.png', 16, true, 256), img(A + 'fall.png', 8)]);
  Object.assign(W, j, { sea, waves, caus, ocean, fall }); const half = new Uint16Array(sea.length); for (let i = 0; i < sea.length; i++) half[i] = THREE.DataUtils.toHalfFloat(sea[i]);
  for (const p of W.path) if (p[1] < -285.4 && p[1] > -307.2) { const k = Math.min(1, Math.max(0, (-286.5 - p[1]) / 20.7)); p[0] = -6.5 + 39.5 * k; p[3] = 2; } // the bridge is straight
  const t = new THREE.DataTexture(half, j.fw, j.fh, THREE.RGFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; W.seaTex = t;
  W.maskTex = await data(mask, j.w, j.h, 'mask'); drop(mask.buffer);
  const hh = new Float32Array(ground.length), k = (j.ymax - j.ymin) / 65535; for (let i = 0; i < hh.length; i++) hh[i] = ground[i] * k + j.ymin; W.H = hh; drop(ground.buffer);
}
export const uvw = p => { const [x0, x1, z0, z1] = W.rect; return vec2(p.x.sub(x0).div(x1 - x0), p.y.sub(z0).div(z1 - z0)); };
// CPU ground height, bilinear
export function ground(x, z) { const { rect: [x0, , z0], res, H } = W, u = Math.min(Math.max((x - x0) / res - .5, 0), W.w - 1.01), v = Math.min(Math.max((z0 - z) / res - .5, 0), H.length / W.w - 1.01), i = u | 0, j = v | 0, a = u - i, b = v - j, q = j * W.w + i; return (H[q] * (1 - a) + H[q + 1] * a) * (1 - b) + (H[q + W.w] * (1 - a) + H[q + W.w + 1] * a) * b; }
export function seaAt(x, z) { const [x0, x1, z0, z1] = W.rect, i = Math.min(Math.max(Math.round((x - x0) / (x1 - x0) * W.fw - .5), 0), W.fw - 1), j = Math.min(Math.max(Math.round((z - z0) / (z1 - z0) * W.fh - .5), 0), W.fh - 1); return W.sea[(j * W.fw + i) * 2]; }
export const seaField = xz => texture(W.seaTex, uvw(xz)).level(0).xy; // x: height of the underside, y: thickness
// light ripples: two caustic layers drifting against each other, minimum keeps the thin bright net
const rippleAt = (p, q) => {
  const a = texture(W.caus, q.mul(1 / 23).add(vec2(T.mul(.021), T.mul(.013)))).r, b = texture(W.caus, q.mul(1 / 31).add(vec2(T.mul(-.016), T.mul(.019)))).g;
  const c = a.mul(a).mul(b).mul(b).mul(81).sqrt().toVar();
  const big = texture(W.caus, q.mul(1 / 170).add(vec2(T.mul(.004), 0))).b;
  const near = smoothstep(210, 45, p.sub(U.eye).length()); // the net is finer than a pixel far away, there it averages out
  return mix(float(.86), c.pow(1.15).mul(.62).add(.34).min(3.2), near).mul(smoothstep(.28, .62, big).mul(1.15).add(.35));
}, along = (p, h) => p.xz.add(vec2(SUN.x / SUN.y, SUN.z / SUN.y).mul(h.sub(p.y)));
export const ripple = Fn(([p, h]) => rippleAt(p, along(p, h).toVar()));
// the same net for the light shafts, kept sharp so single beams stay visible
export const shaft = Fn(([p, h]) => {
  const q = p.xz.add(vec2(SUN.x / SUN.y, SUN.z / SUN.y).mul(h.sub(p.y))).toVar(), a = texture(W.caus, q.mul(1 / 46).add(vec2(T.mul(.012), T.mul(.008)))).level(2).r, b = texture(W.caus, q.mul(1 / 71).add(vec2(T.mul(-.009), T.mul(.011)))).level(2).g, big = texture(W.caus, q.mul(1 / 170).add(vec2(T.mul(.004), 0))).level(0).b;
  return a.mul(b).mul(9).pow(1.7).mul(.95).add(.13).min(5).mul(smoothstep(.28, .62, big).mul(1.25).add(.25));
});
// the hole in the sky: its radius grows while it opens, and the sun falls through it as one golden beam
export const holeR = () => mix(float(12), float(74), smoothstep(.06, 1, U.tear)), holeSize = t => { const k = Math.min(1, Math.max(0, (t - .06) / .94)); return 12 + 62 * k * k * (3 - 2 * k); };
export const gap = p => { const d = p.xz.add(vec2(SUN.x / SUN.y, SUN.z / SUN.y).mul(float(200).sub(p.y))).sub(U.tearC.xz).length(), r = holeR(); return smoothstep(r.add(5), r.sub(9), d).mul(smoothstep(.08, .45, U.tear)); };
export const absorb = Fn(([t]) => exp(vec3(3.3, 1.15, 1.05).mul(t).negate()));
// colour and strength of direct sun at a world point
export const sunAt = Fn(([p]) => { const f = seaField(p.xz.add(vec2(SUN.x / SUN.y, SUN.z / SUN.y).mul(40))).toVar(); return mix(absorb(f.y.sub(.2).max(0)).mul(ripple(p, f.x)), vec3(1.50, 1.14, .74), gap(p)).mul(U.sun).mul(U.sunI).mul(mix(1, 1.25, U.tear)); });
// the same light times s, how much of it gets past everything that throws a shadow. In the shade nothing is worked out
export const sunLit = (p, s) => { const f = seaField(p.xz.add(vec2(SUN.x / SUN.y, SUN.z / SUN.y).mul(40))).toVar(), q = along(p, f.x).toVar(), c = vec3(0).toVar(); If(s.greaterThan(0), () => { c.assign(mix(absorb(f.y.sub(.2).max(0)).mul(rippleAt(p, q)), vec3(1.50, 1.14, .74), gap(p)).mul(U.sun).mul(U.sunI).mul(mix(1, 1.25, U.tear)).mul(s)); }); return c; };
// moods along the walk, keyed by z
const C = (r, g, b) => new THREE.Color(r, g, b);
const M = [ // z, ambient from the sea, horizon, ground bounce, fog colour, far density, low mist, exposure, glow, saturation, shafts, contrast, sun
  [40, C(.10, .46, .52), C(.66, .60, .44), C(.28, .07, .055), C(.12, .52, .58), .0007, .003, .95, .15, 1.16, .30, .55, 7.2],
  [-60, C(.30, .56, .57), C(.80, .66, .52), C(.55, .21, .17), C(.15, .55, .56), .0038, .012, 1.05, .25, 1.12, .66, .45, 8.6],
  [-104, C(.42, .58, .59), C(.84, .66, .52), C(.64, .29, .23), C(.12, .52, .55), .0056, .015, 1.06, .35, 1.16, .85, .34, 10],
  [-119, C(.38, .62, .66), C(.86, .66, .52), C(.66, .30, .24), C(.10, .50, .56), .0036, .010, 1.0, .35, 1.2, .85, .46, 11.5],
  [-146, C(.38, .62, .66), C(.86, .66, .52), C(.66, .30, .24), C(.10, .50, .56), .0036, .010, 1.0, .35, 1.2, .85, .46, 11.5],
  [-166, C(.49, .61, .61), C(.86, .67, .53), C(.70, .34, .26), C(.14, .53, .53), .0048, .013, 1.08, .4, 1.13, .62, .32, 10.6],
  [-230, C(.48, .62, .63), C(.86, .70, .56), C(.68, .34, .27), C(.16, .54, .54), .0036, .009, 1.03, .35, 1.12, .52, .38, 9.5],
  [-300, C(.22, .56, .62), C(.62, .66, .60), C(.34, .26, .24), C(.22, .68, .76), .0020, .008, .95, .15, 1.10, .42, .36, 7.4],
  [-365, C(.10, .54, .58), C(.62, .60, .40), C(.22, .11, .06), C(.22, .70, .66), .0017, .007, .9, .2, 1.13, .40, .48, 7.2],
  [-415, C(.02, .15, .24), C(.05, .09, .16), C(.05, .025, .055), C(.03, .17, .26), .007, .018, 1.3, .8, 1.14, 1, .05, 7.2],
  [-460, C(.008, .045, .10), C(.010, .028, .07), C(.02, .010, .035), C(.012, .055, .12), .011, .026, 1.8, 1, 1.16, 1, 0, 7.2],
  [-505, C(.05, .14, .22), C(.06, .10, .16), C(.05, .04, .08), C(.03, .10, .18), .008, .014, 1.55, 1, 1.12, 1, .05, 7.2],
  [-522, C(.55, .80, 1.0), C(.62, .74, .86), C(.40, .46, .52), C(.10, .22, .32), .006, .006, 1.05, .7, 1.08, .8, .3, 7.2],
  [-548, C(.22, .50, .64), C(.60, .66, .68), C(.38, .37, .34), C(.36, .70, .84), .0009, .003, .68, .1, 1.22, .16, .66, 7.2],
  [-640, C(.24, .53, .68), C(.64, .70, .72), C(.40, .39, .36), C(.36, .72, .86), .0008, .003, .66, .1, 1.22, .15, .66, 7.2]];
export const mood = { z: null }, moods = M;
export function setMood(z, dt) {
  mood.z = mood.z === null || dt === 0 ? z : mood.z + (z - mood.z) * Math.min(1, dt * 1.6); z = mood.z; let i = 0; while (i < M.length - 2 && z < M[i + 1][0]) i++;
  const a = M[i], b = M[i + 1], k = Math.min(1, Math.max(0, (z - a[0]) / (b[0] - a[0]))), c = (u, n) => u.value.copy(a[n]).lerp(b[n], k), f = (u, n) => { u.value = a[n] + (b[n] - a[n]) * k; };
  c(U.ambTop, 1); c(U.ambSide, 2); c(U.ambLow, 3); c(U.fogCol, 4); f(U.fogDen, 5); f(U.fogLow, 6); f(U.exposure, 7); f(U.glow, 8); f(U.sat, 9); f(U.shaftK, 10); f(U.con, 11); f(U.sunI, 12);
}
