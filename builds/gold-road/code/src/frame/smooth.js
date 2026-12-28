// Our own smoothing over time, for full size only. One pass: the new picture is filtered with its real sample places, the old one is read sharply (Catmull-Rom) and held inside what the new picture allows.
// The library (@pmndrs/upscaler) stays for the lighter version that enlarges.
const CODE = keep => /* wgsl */`
struct U { size: vec2f, inv: vec2f, jitter: vec2f, fresh: f32, keep: f32, tight: f32, sharp: f32, filt: f32, pad: f32 };
struct Expo { ev: f32, want: f32, seen: f32, have: f32, mul: f32, sun: f32, a: f32, b: f32 };
@group(0) @binding(0) var<uniform> U_: U;
@group(0) @binding(1) var now_: texture_2d<f32>;
@group(0) @binding(2) var depth: texture_depth_2d;
@group(0) @binding(3) var motion: texture_2d<f32>;
@group(0) @binding(4) var react: texture_2d<f32>;
@group(0) @binding(5) var old_: texture_2d<f32>;
@group(0) @binding(6) var out_: texture_storage_2d<rgba16float, write>;
@group(0) @binding(7) var smp: sampler;
@group(0) @binding(8) var<storage, read> E: Expo;
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(.25, .5, .25)); }
fn small(c: vec3f) -> vec3f { return c / (1. + lum(c) * E.mul); }                                     // brightness squeezed, so one white pixel does not win
fn big(c: vec3f) -> vec3f { return c / max(1. - lum(c) * E.mul, .004); }
fn toY(c: vec3f) -> vec3f { return vec3f(dot(c, vec3f(.25, .5, .25)), dot(c, vec3f(.5, 0., -.5)), dot(c, vec3f(-.25, .5, -.25))); }
fn toC(y: vec3f) -> vec3f { let t = y.x - y.z; return vec3f(t + y.y, y.x + y.z, t - y.y); }
fn old5(u: vec2f) -> vec4f {                                                                          // Catmull-Rom with five reads
  let p = u * U_.size; let c = floor(p - .5) + .5; let f = p - c;
  let w0 = f * (-.5 + f * (1. - .5 * f)); let w1 = 1. + f * f * (-2.5 + 1.5 * f); let w2 = f * (.5 + f * (2. - 1.5 * f)); let w3 = f * f * (-.5 + .5 * f); let w12 = w1 + w2;
  let a = (c - 1.) * U_.inv; let b = (c + w2 / w12) * U_.inv; let d = (c + 2.) * U_.inv;
  var s = textureSampleLevel(old_, smp, vec2f(b.x, a.y), 0.) * (w12.x * w0.y); var w = w12.x * w0.y;
  s += textureSampleLevel(old_, smp, vec2f(a.x, b.y), 0.) * (w0.x * w12.y); w += w0.x * w12.y;
  s += textureSampleLevel(old_, smp, b, 0.) * (w12.x * w12.y); w += w12.x * w12.y;
  s += textureSampleLevel(old_, smp, vec2f(d.x, b.y), 0.) * (w3.x * w12.y); w += w3.x * w12.y;
  s += textureSampleLevel(old_, smp, vec2f(b.x, d.y), 0.) * (w12.x * w3.y); w += w12.x * w3.y; return max(s / w, vec4f(0.));
}
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let p = vec2i(id.xy); let s = vec2i(U_.size); if (p.x >= s.x || p.y >= s.y) { return; }
  var m1 = vec3f(0.); var m2 = vec3f(0.); var lo = vec3f(1e9); var hi = vec3f(-1e9); var sum = vec3f(0.); var ws = 0.; var near = 2.; var np = p; var rx = 0.; var mid = vec3f(0.); var wm = 0.;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let o = vec2i(x, y); let q = clamp(p + o, vec2i(0), s - 1);
    let c = toY(small(min(textureLoad(now_, q, 0).rgb, vec3f(6e4)))); let d = textureLoad(depth, q, 0); if (d < near) { near = d; np = q; }
    m1 += c; m2 += c * c; lo = min(lo, c); hi = max(hi, c); let e = vec2f(o) + U_.jitter; let w = exp(-dot(e, e) * U_.filt); sum += c * w; ws += w; if (x == 0 && y == 0) { mid = c; wm = w; } } }
  let cur = sum / ws; rx = textureLoad(react, p, 0).r; let v = textureLoad(motion, np, 0).xy * vec2f(.5, -.5); let u = (vec2f(p) + .5) * U_.inv - v;
  if (U_.fresh > .5 || any(u < vec2f(0.)) || any(u > vec2f(1.))) { textureStore(out_, p, vec4f(big(toC(cur)), 1. / 64.)); return; }
  let h = old5(u); var o = toY(small(h.rgb)); m1 /= 9.; let sd = sqrt(max(m2 / 9. - m1 * m1, vec3f(0.)));
  let a = max(lo, m1 - sd * U_.tight); let b = min(hi, m1 + sd * U_.tight); let c0 = (a + b) * .5; let ex = (b - a) * .5 + 1e-5; let r = o - c0; let k = max(max(abs(r.x) / ex.x, abs(r.y) / ex.y), abs(r.z) / ex.z); if (k > 1.) { o = c0 + r / k; }
  // how many pictures are in it. Being pulled back, moving by parts of a pixel and "reactive" all shorten the memory
  var n = min(h.a * 64., U_.keep); n *= mix(1., clamp(1.6 - .6 * k, .25, 1.), step(1., k)); n *= 1. - rx;
  let wNow = max(wm, .05) ; let al = clamp(wNow / (wNow + n), .02, 1.); let res = mix(o, cur, al);
  textureStore(out_, p, vec4f(big(toC(res)), (n + wNow) / 64.));
}`;
export class Smooth {
  constructor(device) { this.d = device; this.set = { keep: 5, tight: 1.25, filt: 2.2 }; this.F = new Float32Array(12); this.u = device.createBuffer({ size: 48, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST }); this.smp = device.createSampler({ magFilter: 'linear', minFilter: 'linear' }); this.i = 0; this.binds = [null, null]; }
  async build() { const m = this.d.createShaderModule({ label: 'smooth', code: CODE() }); this.p = await this.d.createComputePipelineAsync({ label: 'smooth', layout: 'auto', compute: { module: m, entryPoint: 'main' } }); }
  size(w, h) { for (const t of this.t || []) t.destroy(); this.w = w; this.h = h; this.t = [0, 1].map(i => this.d.createTexture({ label: 'smooth ' + i, size: [w, h], format: 'rgba16float', usage: GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_SRC })); this.binds = [null, null]; }
  run(pass, now, depth, motion, react, expo, jx, jy, fresh) {
    const F = this.F, s = this.set, i = this.i ^= 1; F[0] = this.w; F[1] = this.h; F[2] = 1 / this.w; F[3] = 1 / this.h; F[4] = jx; F[5] = jy; F[6] = fresh ? 1 : 0; F[7] = s.keep; F[8] = s.tight; F[10] = s.filt; this.d.queue.writeBuffer(this.u, 0, F);
    if (!this.binds[i] || this.from !== now) { if (this.from !== now) this.binds[0] = this.binds[1] = null; this.from = now; this.binds[i] = this.d.createBindGroup({ layout: this.p.getBindGroupLayout(0), entries: [{ buffer: this.u }, now.createView(), depth.createView(), motion.createView(), react.createView(), this.t[i ^ 1].createView(), this.t[i].createView(), this.smp, { buffer: expo }].map((resource, binding) => ({ binding, resource })) }); }
    pass.setPipeline(this.p); pass.setBindGroup(0, this.binds[i]); pass.dispatchWorkgroups(Math.ceil(this.w / 8), Math.ceil(this.h / 8)); return this.t[i];
  }
}
