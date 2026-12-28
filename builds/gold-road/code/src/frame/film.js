// Film: one picture out of many real ones. Each sub-picture has its own moment while the shutter is open, its own place inside the pixel, on the lens and on the sun.
// No old pictures, no blur tricks, no sharpening. Also the truth the live picture is measured against (shutter 0).
import * as THREE from 'three/webgpu';
import { aim } from './motion.js'; import { Lens } from './lens.js'; import { before } from './hooks.js'; import { dress } from './set/index.js'; before.push(dress);
const halton = (i, b) => { let f = 1, r = 0; for (i++; i > 0; i = Math.floor(i / b)) { f /= b; r += f * (i % b); } return r; };
const CODE = /* wgsl */`
struct U { w: u32, h: u32, n: f32, cap: f32, focus: f32, wide: f32, near: f32, far: f32, weight: f32, part: f32, dx: f32, dy: f32, seed: f32, calm: f32, r0: f32, r1: f32 };
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read_write> sum: array<vec4f>;
@group(0) @binding(2) var src: texture_2d<f32>;
@group(0) @binding(3) var dst: texture_storage_2d<rgba16float, write>;
@group(0) @binding(4) var dep: texture_depth_2d;
@group(0) @binding(5) var mot: texture_2d<f32>;
@group(0) @binding(6) var lin: sampler;
fn away(p: vec2i) -> f32 { let d = textureLoad(dep, clamp(p, vec2i(0), vec2i(i32(u.w), i32(u.h)) - 1), 0); return u.near * u.far / (u.far - d * (u.far - u.near)); }
// how far this point moves until the next sub-picture, in pixels. What the lens itself shifts from one to the next is taken out again.
fn path(p: vec2i) -> vec2f { let z = away(p); let m = (textureLoad(mot, p, 0).xy + vec2f(u.dx, u.dy) / z) * u.part; return select(vec2f(0.), m * vec2f(.5, -.5) * vec2f(f32(u.w), f32(u.h)), all(m == m)); }
fn soft(p: vec2i) -> f32 { let d = textureLoad(dep, clamp(p, vec2i(0), vec2i(i32(u.w), i32(u.h)) - 1), 0); let z = u.near * u.far / (u.far - d * (u.far - u.near)); return u.wide * abs(z - u.focus) / z; }      // how wide a point of light is here, in pixels
fn chance(p: vec2u) -> f32 { var v = p.x * 1664525u + p.y * 1013904223u + 1376312589u; v = (v ^ (v >> 16u)) * 2246822519u; v = (v ^ (v >> 13u)) * 3266489917u; return f32((v ^ (v >> 16u)) & 0xffffffu) / 16777216.; }
// Between two sub-pictures a fast thing leaves a gap, and few sub-pictures break its streak into a comb. So every pixel looks a random part of that way along its own motion: the combs become an even streak.
// Only where the same motion is found there, else the car would bleed into the road.
@compute @workgroup_size(8, 8) fn add(@builtin(global_invocation_id) id: vec3u) { if (id.x >= u.w || id.y >= u.h) { return; } let p = vec2i(id.xy); var c = textureLoad(src, p, 0).rgb;
  let m = path(p); let l = length(m); if (l > .7) { let r0 = fract(chance(id.xy) + u.seed * .61803399); let own = c; c = vec3f(0.);
    for (var k = 0; k < 3; k++) { let r = (f32(k) + r0) / 3. - .5; let q = vec2f(p) + .5 + m * r * min(1., 90. / l); let t = vec2i(floor(q)); var s = own;
      if (t.x >= 0 && t.y >= 0 && t.x < i32(u.w) && t.y < i32(u.h)) { let e = path(t) - m; if (dot(e, e) < l * l * .16) { s = textureSampleLevel(src, lin, q / vec2f(f32(u.w), f32(u.h)), 0.).rgb; } } c += min(s, vec3f(u.cap)) / 3.; } }
  let ok = all(c == c); let i = id.y * u.w + id.x; if (ok) { sum[i] += vec4f(clamp(c, vec3f(0.), vec3f(u.cap)), 1.) * u.weight; } }
fn need(p: vec2i) -> f32 { let a = min(soft(p) * .8 / sqrt(u.n), 2.); let b = u.calm * smoothstep(22., 100., away(p)); return sqrt(a * a + b * b); }      // how much blur that takes
@compute @workgroup_size(8, 8) fn done(@builtin(global_invocation_id) id: vec3u) { if (id.x >= u.w || id.y >= u.h) { return; } let s = sum[id.y * u.w + id.x]; var c = s.rgb / max(s.a, 1e-4);
  // Out of focus every bright leaf becomes n dots on a disc. A tiny blur as wide as the gap between those dots closes them. Nothing is lost, there is no detail that fine. Near sharp things it stays off.
  // Far leaves and blossoms melt into clumps by less than a pixel more (calm): what is finer X turns into mush anyway.
  if (u.wide > 0. || u.calm > 0.) { let p = vec2i(id.xy); var g = need(p); for (var k = 0; k < 8; k++) { let a = f32(k) * .7853982; g = min(g, need(p + vec2i(round(vec2f(cos(a), sin(a)) * 3.)))); }
    if (g > .3) { let R = i32(ceil(g * 2.)); var t = vec4f(0.); for (var y = -R; y <= R; y++) { for (var x = -R; x <= R; x++) { let q = p + vec2i(x, y); if (q.x < 0 || q.y < 0 || q.x >= i32(u.w) || q.y >= i32(u.h)) { continue; } if (need(q) < g * .6) { continue; } let v = sum[u32(q.y) * u.w + u32(q.x)]; let e = exp(-f32(x * x + y * y) / (2. * g * g)); t += vec4f(v.rgb / max(v.a, 1e-4), 1.) * e; } } if (t.a > 0.) { c = t.rgb / t.a; } } }
  textureStore(dst, id.xy, vec4f(c, 1.)); }`;
export class Film {
  constructor(view) {
    this.view = view; this.Lens = Lens; this.grain = .006; this.fill = true; this.calm = .55; const d = this.d = view.device, m = d.createShaderModule({ label: 'film', code: CODE }); this.add = d.createComputePipeline({ label: 'film add', layout: 'auto', compute: { module: m, entryPoint: 'add' } }); this.end = d.createComputePipeline({ label: 'film done', layout: 'auto', compute: { module: m, entryPoint: 'done' } });
    this.lin = d.createSampler({ magFilter: 'linear', minFilter: 'linear' }); this.u = d.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  }
  size() { const v = this.view; if (this.w === v.rw && this.h === v.rh) return; this.sum?.destroy(); this.out?.destroy(); this.w = v.rw; this.h = v.rh; this.sum = this.d.createBuffer({ size: this.w * this.h * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST }); this.out = this.d.createTexture({ label: 'film', size: [this.w, this.h], format: 'rgba16float', usage: GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_SRC }); }
  // n sub-pictures, dt seconds until the next picture, shutter = open share of dt, ramp = share of that in which the shutter opens, and again closes (a real one does not snap: streaks fade out instead of ending like cut paper), soft = width of the pixel filter (1 = exactly one pixel, 1.4 = like a fine film scan), lens = { stop, focus } in f-numbers and metres
  async picture({ n = 64, dt = 1 / 60, shutter = .56, ramp = .28, soft = 1, lens = null, onSub = null, index = null } = {}) {
    const v = this.view, { ctx, camera: c, renderer: r, post, device: d } = v; this.size(); const w = this.w, h = this.h, G = v.gpu, sub = v.sub = { i: 0, n, dt, sunX: 0, sunY: 0, seed: 0, fade: 0 }, p0 = new THREE.Vector3(), X = new THREE.Vector3(), Y = new THREE.Vector3();
    d.queue.writeBuffer(this.u, 0, new Uint32Array([w, h])); d.queue.writeBuffer(this.u, 8, new Float32Array([n, 64 / Math.max(.05, r.toneMappingExposure), lens ? lens.focus : 1, lens ? (c.getFocalLength() / 1000) ** 2 / (lens.stop * lens.focus) / (c.getFilmHeight() / 1000) * h : 0, c.near, c.far])); if (v.fresh === undefined) v.fresh = true;
    let ox = 0, oy = 0; const E = new Float32Array(8); for (let i = 0; i < n; i++) {
      const gap = dt * shutter / n, part = i ? 1 : gap / (gap + (this.rest || 0)); let lx = 0, ly = 0;
      const k = (i * 37 + 11) % n; sub.i = i; sub.seed = i; sub.fade = ((i * 29 + 7) % n + .5) / n - .5; const sr = Math.sqrt((k + .5) / n) * .00465, sa = i * 2.399963; sub.sunX = sr * Math.cos(sa); sub.sunY = sr * Math.sin(sa);        // radius of the sun's disc in radians
      ctx.move(i ? dt * shutter / n : dt * shutter / n + (this.rest || 0)); await onSub?.(i);
      const jx = halton(i, 2) - .5, jy = halton(i, 3) - .5, f = soft === 1 ? 1 : soft; v._moved(); v.count++; v._frame(dt / n); v.up.unjitteredProjectionMatrix.copy(c.projectionMatrix);
      c.setViewOffset(w, h, jx * f, jy * f, w, h);
      if (lens) { const R = c.getFocalLength() / 1000 / lens.stop / 2, a = Math.sqrt((((i * 23 + 5) % n) + .5) / n) * R, q = i * 2.399963 + 1.1, x = a * Math.cos(q), y = a * Math.sin(q), P = c.projectionMatrix.elements; lx = x; ly = y; p0.copy(c.position); X.setFromMatrixColumn(c.matrixWorld, 0); Y.setFromMatrixColumn(c.matrixWorld, 1); c.position.addScaledVector(X, x).addScaledVector(Y, y); c.updateMatrixWorld(); P[8] -= P[0] * x / lens.focus; P[9] -= P[5] * y / lens.focus; c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); }
      aim(c, v.up.unjitteredProjectionMatrix, v.fresh, _size.set(w, h), v.count, v.count); v._shoot(dt / n); if (lens) { c.position.copy(p0); } c.clearViewOffset(); c.updateMatrixWorld();
      const t = (i + .5) / n; E[0] = ramp ? Math.min(1, t / ramp, (1 - t) / ramp) : 1; E[1] = v.fresh || !this.fill ? 0 : part; E[2] = (lx - ox) * c.projectionMatrix.elements[0]; E[3] = (ly - oy) * c.projectionMatrix.elements[5]; E[4] = i; E[5] = this.calm * h / 1080; ox = lx; oy = ly; d.queue.writeBuffer(this.u, 32, E);
      const e = d.createCommandEncoder(), p = e.beginComputePass(); p.setPipeline(this.add); p.setBindGroup(0, d.createBindGroup({ layout: this.add.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: this.u } }, { binding: 1, resource: { buffer: this.sum } }, { binding: 2, resource: G(v.color).createView() }, { binding: 4, resource: G(v.depth).createView() }, { binding: 5, resource: G(v.motion).createView() }, { binding: 6, resource: this.lin }] })); p.dispatchWorkgroups(Math.ceil(w / 8), Math.ceil(h / 8)); p.end(); d.queue.submit([e.finish()]); v.fresh = false;
      if (i % 4 === 3) await d.queue.onSubmittedWorkDone();
    }
    this.rest = dt * (1 - shutter); const e = d.createCommandEncoder(), p = e.beginComputePass(); p.setPipeline(this.end); p.setBindGroup(0, d.createBindGroup({ layout: this.end.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: this.u } }, { binding: 1, resource: { buffer: this.sum } }, { binding: 3, resource: this.out.createView() }, { binding: 4, resource: G(v.depth).createView() }] })); p.dispatchWorkgroups(Math.ceil(w / 8), Math.ceil(h / 8)); p.end(); e.clearBuffer(this.sum);
    const L = v.look, g = L.grain, m = v.count; L.grain = this.grain; if (index !== null) v.count = index; v._frame(0); v._develop(e, this.out); L.grain = g; v.count = m; d.queue.submit([e.finish()]); await d.queue.onSubmittedWorkDone(); v.sub = null;
  }
}
const _size = new THREE.Vector2();
