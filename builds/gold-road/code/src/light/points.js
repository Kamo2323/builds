// Light for everything without a baked picture: people, cars, balls, leaves. A grid of points holds the light from six sides. Every material gets it by itself through one light in the scene.
import * as THREE from 'three/webgpu'; import { Fn, vec3, float, uniform, texture3D, sampler, positionWorld, normalWorld, dot, max, mix, smoothstep, log2, clamp } from 'three/tsl';
import { loadKTX } from './ktx.js'; import { pointLight, pointMean } from './nodes.js';
const LUM = vec3(.2126, .7152, .0722);
export class PointsLight extends THREE.Light { constructor(points, sky) { super(0xffffff, 1); this.type = 'PointsLight'; this.isPointsLight = true; this.points = points; this.sky = sky; this.updateMatrixWorld(true); } }
class PointsLightNode extends THREE.AnalyticLightNode {
  static get type() { return 'PointsLightNode'; }
  setup(b) {
    const { points: P, sky } = this.light, m = b.material, own = !m.lightMapNode && m.noPoints !== true, shade = P.shade && own ? P.shade.at(m.skyAt || positionWorld, normalWorld, !!m.sunBaked).toVar() : null; if (own) { const fill = shade ? shade.xyz : P.room ? P.at(positionWorld, normalWorld).mul(P.room(positionWorld, normalWorld)) : P.at(positionWorld, normalWorld); b.context.irradiance.addAssign((!shade && m.sunBaked ? fill.mul(P.leaf) : fill).mul(P.gain)); }
    if (m.mirrorNode !== undefined) return;                                                                // a part that brings its own reflections says so
    b.context.lightingModel.indirectRadiance((dir, rough) => { const was = mirrorAt(P, sky, positionWorld, dir, rough).mul(P.gain).mul(shade ? shade.w : P.seen); return P.glance ? P.glance(was, m) : was; }, b);      // P.glance: src/trace, film
  }
}
// What a surface mirrors: the photographed sky where the way there is open, else the light of the place. Nothing under a deck may shine with sky.
export const mirrorAt = (P, sky, p, dir, rough) => Fn(() => {
  const d = dir.toVar(), here = P.at(p, d).toVar(), open = mix(P.below, P.open, d.y.mul(.5).add(.5)), a = rough.mul(rough), lod = clamp(log2(a.mul(1950).add(1)), 0, 9.5);
  const free = smoothstep(.45, .92, dot(here, LUM).div(dot(open, LUM))).mul(smoothstep(-.06, .04, d.y)); return mix(here.mul(1 / Math.PI), sky.at(d, lod, true), free);
})();
export async function makePoints(url, info, sky) {
  const [T0, W0, T1, W1] = await Promise.all([loadKTX(url + '-points0.ktx2'), loadKTX(url + '-walls0.ktx2', { nearest: true }), loadKTX(url + '-points1.ktx2'), loadKTX(url + '-walls1.ktx2', { nearest: true })]), [g0, g1] = info.grids, t0 = texture3D(T0), w0 = texture3D(W0), t1 = texture3D(T1), w1 = texture3D(W1), smp = sampler(t0);
  const lo = g => uniform(new THREE.Vector4(...g.min, g.step)), dim = g => uniform(new THREE.Vector3(...g.n)), P = { tex: [T0, W0, T1, W1], info, gain: uniform(1), leaf: uniform(1) /* playing: how much of the fill light leaves and petals take, so a wall of flowers stays dark inside */, seen: uniform(1), lo0: lo(g0), dim0: dim(g0), lo1: lo(g1), dim1: dim(g1), open: uniform(new THREE.Vector3(...sky.info.light)), below: uniform(new THREE.Vector3(1.5, 1.42, 1.22)) };
  P.at = (p, n) => pointLight(t0, w0, t1, w1, smp, p.add(n.mul(.05)), n, P.lo0, P.dim0, P.lo1, P.dim1, P.open, P.below);
  P.mean = p => pointMean(t0, w0, t1, w1, smp, p, P.lo0, P.dim0, P.lo1, P.dim1, P.open.add(P.below).mul(.5));
  // The same on the processor, for game code: light.at(x, y, z) gives six sides and the mean
  const data = [T0, T1].map((t, k) => ({ d: t.image.data, w: t.image.width, h: t.image.height, n: info.grids[k].n, min: info.grids[k].min, step: info.grids[k].step })), un = (v, c) => ((v >>> (9 * c)) & 511) * 2 ** ((v >>> 27) - 24);
  P.read = (x, y, z, out = new Float32Array(21)) => {
    let g = null; for (const q of data) { const a = (x - q.min[0]) / q.step, b = (y - q.min[1]) / q.step, c = (z - q.min[2]) / q.step; if (a >= .5 && b >= 0 && c >= .5 && a < q.n[0] - .5 && b < q.n[1] && c < q.n[2] - .5) { g = q; x = a - .5; y = Math.max(0, b - .5); z = c - .5; break; } } if (!g) { for (let s = 0; s < 7; s++) for (let c = 0; c < 3; c++) out[s * 3 + c] = (s === 3 ? P.below : P.open).value.getComponent(c) * (s === 2 || s === 3 ? 1 : .8); return out; }
    const X = Math.min(g.n[0] - 2, Math.floor(x)), Y = Math.min(g.n[1] - 2, Math.floor(y)), Z = Math.min(g.n[2] - 2, Math.floor(z)); out.fill(0);
    for (let i = 0; i < 8; i++) { const w = (i & 1 ? x - X : 1 - x + X) * (i & 2 ? Math.min(1, y - Y) : 1 - Math.min(1, y - Y)) * (i & 4 ? z - Z : 1 - z + Z); if (w <= 0) continue; for (let s = 0; s < 7; s++) { const v = g.d[X + (i & 1) + g.w * (Y + (i >> 1 & 1) + g.h * (s * (g.n[2] + 2) + 1 + Z + (i >> 2)))]; for (let c = 0; c < 3; c++) out[s * 3 + c] += un(v, c) * w; } } return out;
  };
  P.light = new PointsLight(P, sky); P.dispose = () => P.tex.forEach(t => t.dispose()); return P;
}
PointsLight.registerNode(PointsLightNode);
