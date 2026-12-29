// Gameplay (LEVEL.once, &everytime turns it off): the sun on every point of the picture, worked out once. Between the first pass (depth, directions) and the main pass one pass reads the sun's rings and the leaf shade for each point, with the text the materials have (wgsl.js), into one picture.
// Why: the triangles of leaves, towers and plants are about as small as a point there. A chip colours blocks of four points for every triangle it touches, so the main pass did these readings several times for one point. Here they take .9 ms, a whole picture gets 2.2 to 3.6 ms shorter (M, in Dia on his M2, docs/speed.md).
//   rgb    what is left of the sun, a: metres in front of the camera. A material takes it when its own point lies there, else it reads for itself as before (what the first pass leaves out: petals, small things far away, everything see-through)
//   lit    1 only while view.js draws the picture for the eye. Mirrors, cubes and tools always read for themselves
import * as THREE from 'three/webgpu'; import { textureLoad, ivec2, uniform, screenCoordinate } from 'three/tsl'; import { Gpu } from './gpu.js'; import { cam } from '../frame/motion.js'; import { share } from '../frame/lean.js'; import * as W from './wgsl.js';
const CODE = () => W.CONST + W.sunShade + W.leafTint + /* wgsl */`
struct U { projInv: mat4x4f, world: mat4x4f, m0: mat4x4f, m1: mat4x4f, ring: array<vec4f, 5>, box0: vec4f, box1: vec4f, leaf: array<vec4f, 3>, size: vec2f, count: f32, slack: f32, few: f32, fewLeaves: f32, a: f32, b: f32 };
@group(0) @binding(0) var<uniform> C: U; @group(0) @binding(1) var depth: texture_depth_2d; @group(0) @binding(2) var normal: texture_2d<f32>; @group(0) @binding(3) var rings: texture_depth_2d_array; @group(0) @binding(4) var tint: texture_2d_array<f32>; @group(0) @binding(5) var ends: texture_2d_array<f32>; @group(0) @binding(6) var out: texture_storage_2d<rgba16float, write>;
fn ign(q: vec2f) -> f32 { return fract(fract(dot(q, vec2f(.06711056, .00583715))) * 52.9829189); }
fn openOct(e: vec2f) -> vec3f { var n = vec3f(e, 1. - abs(e.x) - abs(e.y)); let t = max(-n.z, 0.); n.x += select(t, -t, n.x >= 0.); n.y += select(t, -t, n.y >= 0.); return normalize(n); }
@compute @workgroup_size(8, 8) fn sunOnce(@builtin(global_invocation_id) id: vec3u) {
  let px = vec2i(id.xy); let at = vec2f(px) + .5; if (any(at >= C.size)) { return; } let d = textureLoad(depth, px, 0); if (d >= 1.) { textureStore(out, px, vec4f(1., 1., 1., -1.)); return; }
  let h = C.projInv * vec4f(at.x / C.size.x * 2. - 1., 1. - at.y / C.size.y * 2., d, 1.); let v = h.xyz / h.w; let p = (C.world * vec4f(v, 1.)).xyz; let n = (C.world * vec4f(openOct(textureLoad(normal, px, 0).zw), 0.)).xyz;
  let noise = vec2f(fract(ign(at) + C.count * .61803399), fract(ign(at.yx + vec2f(37., 113.)) + C.count * .75487767)); var o = vec3f(sunShade(rings, p, n, C.ring[0], C.ring[1], C.ring[2], C.ring[3], C.ring[4], C.box0, C.box1, C.m0, C.m1, min(length(v) * C.slack, .15), C.few, noise));
  if (o.x > 0.) { o *= leafTint(tint, ends, p, C.leaf[0], C.leaf[1], C.leaf[2], C.fewLeaves, noise); } textureStore(out, px, vec4f(o, -v.z));
}`;
const FLOATS = 16 * 4 + 4 * 10 + 8, DESC = { label: 'sun once' };
export class Once {
  constructor(ctx, shadows, leaves) {
    Object.assign(this, { ctx, shadows, leaves }); this.lit = uniform(0); share([this.lit]); this.F = new Float32Array(FLOATS); this.ready = false;
    const t = this.tex = new THREE.StorageTexture(8, 8); t.name = 'sun once'; t.type = THREE.HalfFloatType; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.NearestFilter; t.colorSpace = THREE.NoColorSpace; this.node = textureLoad(t, ivec2(screenCoordinate.xy));
  }
  async init() { const d = this.ctx.renderer.backend.device, g = this.g = new Gpu(d); this.size(); await g.compute(CODE(), 'sun once', ['sunOnce']); this.buf = g.buffer('sun once', FLOATS); return this; }
  // as large as the inner picture can get, like the shade of contact.js, so nothing is bound again when it shrinks
  size() { const v = this.ctx.view, q = Math.max(1, this.ctx.renderer.getPixelRatio()), w = Math.max(v.rw, Math.ceil(v.w / q)), h = Math.max(v.rh, Math.ceil(v.h / q)); if (this.tex.image.width === w && this.tex.image.height === h) return; this.tex.setSize(w, h); this.ctx.renderer.initTexture(this.tex); this.g.forget(); }
  run(enc) {
    const { F, g, shadows: S, leaves: Y } = this, v = this.ctx.view; this.ready = !!(this.buf && v.first !== false && S.on.value && Y.on.value); if (!this.ready) return; this.size();
    cam.projInv.value.toArray(F, 0); cam.world.value.toArray(F, 16); S.movers[0].carry.value.toArray(F, 32); S.movers[1].carry.value.toArray(F, 48); let i = 64; for (const r of S.rings) { r.value.toArray(F, i); i += 4; } for (const m of S.movers) { m.box.value.toArray(F, i); i += 4; } for (const r of Y.rings) { r.value.toArray(F, i); i += 4; }
    F[104] = v.rw; F[105] = v.rh; F[106] = cam.count.value & 63; F[107] = S.slack.value; F[108] = S.few.value; F[109] = Y.few.value; g.d.queue.writeBuffer(this.buf, 0, F); const G = v.gpu, p = enc.beginComputePass(v.timing ? { label: 'sun once', timestampWrites: v.timing.next('sun once') } : DESC);
    g.run(p, 'sunOnce', [this.buf, G(v.depth), G(v.normal), G(S.map), G(Y.rt.textures[0]), G(Y.rt.textures[1]), G(this.tex)], v.rw / 8, v.rh / 8); p.end();
  }
}
