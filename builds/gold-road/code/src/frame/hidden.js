// Playing: what stands behind something else is not drawn. The depth of the last picture (solid things only) is shrunk into a small pyramid: of every 8 x 8, 16 x 16 ... 256 x 256 points the farthest and the nearest place. The lists that the card makes for itself
// (towers and roads: src/buildings/crowd.js, leaves: src/plants/choose.js) ask it for every copy: hid(middle, radius) in world metres.
// Never too much: a ball counts as hidden only when everything drawn over it AND over a rim round it lies nearer than its nearest point. The rim is as wide as the eye's way since that picture can shift the nearest thing there against the ball (the farther the ball, the nearer the thing, the wider),
// so nothing is missing where a corner opens while he drives. What reaches over the edge of the last picture, what is near and everything after a cut is drawn. The ball's own points never hide it, so nothing flickers on and off.
//   &nohid turns it off. G.view.hidden.on = false does the same while playing. Measured: docs/speed.md
import { IndirectStorageBufferAttribute } from 'three/webgpu'; import { cam } from './motion.js';
const LEVELS = 6, FLOATS = 32;
const BUILD = /* wgsl */`
@group(0) @binding(0) var depth: texture_depth_2d; @group(0) @binding(1) var<uniform> size: vec4u; @group(0) @binding(2) var out: texture_storage_2d<rg32float, write>; @group(0) @binding(3) var from_: texture_2d<f32>;
@compute @workgroup_size(8, 8) fn first(@builtin(global_invocation_id) id: vec3u) {
  let p = id.xy * 8u; if (any(p >= size.xy)) { return; } var a = 0.; var b = 1.; let e = min(p + 8u, size.xy);
  for (var y = p.y; y < e.y; y++) { for (var x = p.x; x < e.x; x++) { let d = textureLoad(depth, vec2u(x, y), 0); a = max(a, d); b = min(b, d); } } textureStore(out, id.xy, vec4f(a, b, 0., 0.));
}
@compute @workgroup_size(8, 8) fn next(@builtin(global_invocation_id) id: vec3u) {
  let had = (size.xy + (8u << size.z) - 1u) >> vec2u(3u + size.z); let p = id.xy * 2u; if (any(p >= had)) { return; } var a = 0.; var b = 1.;
  for (var i = 0u; i < 4u; i++) { let q = min(p + vec2u(i & 1u, i >> 1u), had - 1u); let d = textureLoad(from_, q, 0).xy; a = max(a, d.x); b = min(b, d.y); } textureStore(out, id.xy, vec4f(a, b, 0., 0.));
}`;
// group: which bind group the user's shader has free for it
// The Mac tower pass checks smaller depth tiles. For a sphere displacement
// (dx,dz), |dx - t.x * dz| <= r * sqrt(1 + t.x^2), likewise for y.
// The nearest depth n bounds the denominator. Keep the whole motion rim.
export const HIDDEN = (group, fine = false) => /* wgsl */`
struct Hid { clip: mat4x4f, way: vec4f, size: vec4f, lens: vec4f, more: vec4f };
@group(${group}) @binding(0) var<uniform> hidU: Hid; @group(${group}) @binding(1) var hidT: texture_2d<f32>;
fn hidLook(mid: vec2f, r: f32) -> vec2f {      // farthest and nearest depth in the square round mid
  let a = mid - r; let b = mid + r; let l = clamp(u32(ceil(log2(max(2. * r / ${fine ? 64 : 24}., 1.)))), 0u, ${LEVELS - 1}u); let s = f32(8u << l); let p = vec2i(floor(a / s)); let q = vec2i(floor(b / s)); if (any(q - p > vec2i(${fine ? 9 : 4}))) { return vec2f(1., 0.); }
  var far = 0.; var near = 1.; for (var y = p.y; y <= q.y; y++) { for (var x = p.x; x <= q.x; x++) { let d = textureLoad(hidT, vec2i(x, y), i32(l)).xy; far = max(far, d.x); near = min(near, d.y); } } return vec2f(far, near);
}
fn hidRim(d: f32, t: vec2f, z: f32) -> f32 {      // how far on the picture the thing at depth d may have moved against one at z metres
  let near = hidU.lens.x; let far = hidU.lens.y; let z1 = near * far / (far - d * (far - near)); let w = abs(t * hidU.way.z - hidU.way.xy) * (1. / max(z1 - max(hidU.way.z, 0.), .5) - 1. / z); return max(w.x, w.y) * hidU.size.z * 1.15 + hidU.more.x;
}
fn hid(p: vec3f, r: f32) -> bool {
  if (hidU.way.w < .5) { return false; } let c = hidU.clip * vec4f(p, 1.); let z = c.w; let n = z - r; if (n < 6.) { return false; }
  let m = c.xy / z; let mid = vec2f(m.x * .5 + .5, .5 - m.y * .5) * hidU.size.xy; let t = m * hidU.lens.zw; let R = r * hidU.size.z / n * ${fine ? 'sqrt(1. + dot(t, t))' : '(1. + dot(t, t))'} + 2.; if (R > 384. || any(mid - R < vec2f(0.)) || any(mid + R > hidU.size.xy)) { return false; }
  let near = hidU.lens.x; let far = hidU.lens.y; let mine = far * (n - near) / (n * (far - near)); let a = hidLook(mid, R); if (a.x >= mine) { return false; }
  var g = hidRim(a.y, t, z); for (var i = 0; i < 3; i++) {      // what stands in the rim may be nearer still: then the rim gets wider and is looked at again
    if (g > 160. || any(mid - R - g < vec2f(0.)) || any(mid + R + g > hidU.size.xy)) { return false; } let b = hidLook(mid, R + g); if (b.x >= mine) { return false; } let h = hidRim(b.y, t, z); if (h <= g * 1.05 + .5) { return true; } g = h;
  }
  return false;
}`;
// pieces of one object (src/shared/batch.js: stems, mantle, wall pictures). The processor names the ones in view, the card strikes out the hidden ones: a table of draws of its own for the eye, none instead of one copy
const PIECES = /* wgsl */`
@group(0) @binding(0) var<storage, read> balls: array<vec4f>; @group(0) @binding(1) var<storage, read_write> rows: array<u32>;
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) id: vec3u) { if (id.x >= arrayLength(&balls)) { return; } let b = balls[id.x]; rows[id.x * 5u + 1u] = select(1u, 0u, hid(b.xyz, b.w)); }`;
export class Hidden {
  constructor(ctx) {
    this.ctx = ctx; this.on = !ctx.query.has('nohid'); this.F = new Float32Array(FLOATS); this.N = new Float32Array(FLOATS); this.ready = false; const d = this.d = ctx.renderer.backend.device, U = GPUBufferUsage, u = label => d.createBuffer({ label, size: FLOATS * 4, usage: U.UNIFORM | U.COPY_DST });
    this.u = u('hidden things'); this.zero = u('hidden things, off'); const m = d.createShaderModule({ label: 'hidden things', code: BUILD }), pipe = entryPoint => d.createComputePipeline({ label: 'hidden things ' + entryPoint, layout: 'auto', compute: { module: m, entryPoint } }); this.first = pipe('first'); this.next = pipe('next');
    this.sizes = d.createBuffer({ label: 'hidden things, sizes', size: 256 * LEVELS, usage: U.UNIFORM | U.COPY_DST }); this.users = new Map(); this.W = 0; this.margin = 6; this.batches = []; this.pieces = null;
  }
  // as large as the inner picture can get, kept when it shrinks
  room() {
    const v = this.ctx.view, w = Math.max(v.rw, v.w), h = Math.max(v.rh, v.h); if (w <= this.W && h <= this.H) return; this.W = w; this.H = h; this.tex?.destroy(); const s = 8 << LEVELS - 1, T = GPUTextureUsage;
    this.tex = this.d.createTexture({ label: 'hidden things', size: [Math.ceil(w / s) * s / 8, Math.ceil(h / s) * s / 8], mipLevelCount: LEVELS, format: 'rg32float', usage: T.TEXTURE_BINDING | T.STORAGE_BINDING }); this.views = Array.from({ length: LEVELS }, (_, l) => this.tex.createView({ baseMipLevel: l, mipLevelCount: 1 })); this.whole = this.tex.createView(); this.users.clear(); this.old = null; this.ready = false;
  }
  // after all solid things of a picture (view.air)
  build() {
    if (!this.on) { this.ready = false; return; } const { d, ctx } = this, v = ctx.view, D = v.gpu(v.depth); this.room(); const w = v.rw, h = v.rh, at = (p, entries) => d.createBindGroup({ layout: p.getBindGroupLayout(0), entries });
    if (this.old !== D || this.ow !== w || this.oh !== h) { this.old = D; this.ow = w; this.oh = h; const A = new Uint32Array(64 * LEVELS); for (let l = 0; l < LEVELS; l++) { A[l * 64] = w; A[l * 64 + 1] = h; A[l * 64 + 2] = l - 1; } d.queue.writeBuffer(this.sizes, 0, A); const size = l => ({ binding: 1, resource: { buffer: this.sizes, offset: l * 256, size: 16 } });
      this.binds = this.views.map((x, l) => l ? at(this.next, [size(l), { binding: 2, resource: x }, { binding: 3, resource: this.views[l - 1] }]) : at(this.first, [{ binding: 0, resource: D.createView() }, size(0), { binding: 2, resource: x }])); }
    const e = d.createCommandEncoder(), p = v.post.pass(e, 'hidden things'); for (let l = 0; l < LEVELS; l++) { const s = 64 << l; p.setPipeline(l ? this.next : this.first); p.setBindGroup(0, this.binds[l]); p.dispatchWorkgroups(Math.ceil(w / s), Math.ceil(h / s)); } p.end(); d.queue.submit([e.finish()]);
    const F = this.N, c = ctx.camera; cam.clip.value.toArray(F, 0); this.eye = cam.pos.value.clone(); this.turn = cam.view.value.clone(); F[20] = w; F[21] = h; F[22] = c.projectionMatrix.elements[5] * h / 2; F[24] = c.near; F[25] = c.far; F[26] = 1 / c.projectionMatrix.elements[0]; F[27] = 1 / c.projectionMatrix.elements[5]; this.ready = true;
  }
  // before the lists of a picture are made, from where the eye is now. Asked twice in a picture it does nothing
  aim(camera) {
    const { ctx, F } = this; if (this.asked === ctx.frame) return; this.asked = ctx.frame; let on = this.on && this.ready && !ctx.view.fresh; if (!this.eye) return; F.set(this.N); const e = camera.matrixWorld.elements, x = e[12] - this.eye.x, y = e[13] - this.eye.y, z = e[14] - this.eye.z, T = this.turn.elements; if (x * x + y * y + z * z > 9) on = false;
    F[16] = T[0] * x + T[4] * y + T[8] * z; F[17] = T[1] * x + T[5] * y + T[9] * z; F[18] = -(T[2] * x + T[6] * y + T[10] * z); F[19] = on ? 1 : 0; F[28] = this.margin; this.d.queue.writeBuffer(this.u, 0, F);
  }
  // where a batch finds its rows in the eye's table, undefined until they are there
  seat(b) { if (this.pieces) return this.pieces.at.get(b); if (!this.batches.includes(b)) this.batches.push(b); }
  // in the pass that chooses the leaves
  strike(pass) {
    if (!this.batches.length) return; if (!this.pieces) { const { d, ctx } = this, at = new Map(); let n = 0; for (const b of this.batches) { at.set(b, n * 20); n += b.table.length / 5; } const B = new Float32Array(n * 4), T = new Uint32Array(n * 5), U = GPUBufferUsage; for (const b of this.batches) { const o = at.get(b) / 20; T.set(b.table, o * 5); for (const it of b.items) for (const a of it.at) if (a >= 0) B.set([it.c.x, it.c.y, it.c.z, it.r], (o + a / 20) * 4); }
      const make = (label, data, usage) => { const g = d.createBuffer({ label, size: data.byteLength, usage: usage | U.COPY_DST | U.COPY_SRC }); d.queue.writeBuffer(g, 0, data); return g; }, balls = make('hidden pieces, balls', B, U.STORAGE), rows = make('hidden pieces, draws', T, U.STORAGE | U.INDIRECT), table = new IndirectStorageBufferAttribute(new Uint32Array(5), 5); ctx.renderer.backend.get(table).buffer = rows; table.count = n;
      const pipe = d.createComputePipeline({ label: 'hidden pieces', layout: 'auto', compute: { module: d.createShaderModule({ label: 'hidden pieces', code: HIDDEN(1) + PIECES }), entryPoint: 'main' } }); this.pieces = { at, table, n, pipe, group: d.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [balls, rows].map((buffer, binding) => ({ binding, resource: { buffer } })) }) }; }
    const P = this.pieces; pass.setPipeline(P.pipe); pass.setBindGroup(0, P.group); pass.setBindGroup(1, this.group(P.pipe, 1)); pass.dispatchWorkgroups(Math.ceil(P.n / 64));
  }
  // the bind group for a pipeline that carries HIDDEN(group). on: false for views that are not the eye's
  group(pipe, index, on = true) { this.room(); let g = this.users.get(pipe); if (!g) this.users.set(pipe, g = {}); return g[on] ||= this.d.createBindGroup({ label: 'hidden things', layout: pipe.getBindGroupLayout(index), entries: [{ binding: 0, resource: { buffer: on ? this.u : this.zero } }, { binding: 1, resource: this.whole }] }); }
}
export const hidden = ctx => ctx.film || !ctx.view ? null : ctx.hidden ||= (() => { const h = new Hidden(ctx); ctx.view.hidden = h; ctx.view.air.push(() => h.build()); return h; })();
