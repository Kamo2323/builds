// Rings, legs, drops. A window of water that follows the action. Every wave length travels at its own true speed
// (gravity plus surface tension plus depth), solved exactly in frequency space, so any time step is stable.
struct U { ox: i32, oz: i32, n: u32, count: u32, cell: f32, dt: f32, depth: f32, calm: f32, bx: f32, bz: f32, bw: f32, bh: f32 };   // b*: basin rectangle, for the depth picture
struct Splat { a: vec4f, b: vec4f };   // a: x z radius height, b: push x, push z, speed, foam
override N: u32 = 512u;
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read_write> R: array<vec4f>;     // x height, y rise speed, zw slopes
@group(0) @binding(2) var<storage, read> S: array<Splat, 64>;
@group(0) @binding(3) var F: texture_2d<f32>;                        // flood picture A: w = water depth
@group(0) @binding(4) var samp: sampler;
@group(0) @binding(5) var O: texture_storage_2d<rgba16float, write>;
@group(0) @binding(6) var<storage, read_write> Fo: array<f32>;          // fresh bubbles of splashes
@group(0) @binding(7) var OF: texture_storage_2d<rgba16float, write>;
const PI = 3.14159265358979;
fn sane(v: vec4f) -> vec4f { return select(v, vec4f(0), (bitcast<vec4u>(v) & vec4u(0x7f800000u)) == vec4u(0x7f800000u)); }      // see ambient.wgsl
fn worldOf(g: vec2u) -> vec2f {
  let n = i32(N); let o = vec2i(u.ox, u.oz); let c = o + ((vec2i(g) - o) % n + n) % n; return (vec2f(c) + .5) * u.cell;
}
@compute @workgroup_size(8, 8) fn inject(@builtin(global_invocation_id) g: vec3u) {
  let i = g.y * N + g.x; var z = sane(R[i]).xy; var fo = Fo[i] * exp(-u.dt * mix(1.9, .45, smoothstep(.0, .5, Fo[i]))); let p = worldOf(g.xy);
  for (var k = 0u; k < u.count; k++) {
    let s = S[k]; let d = (p - s.a.xy) / s.a.z; let q = dot(d, d); if (q > 9.0) { continue; }
    let e = exp(-q); z.x += e * ((1.0 - q) * s.a.w + dot(d, s.b.xy)); z.y += e * (1.0 - q) * s.b.z; fo += e * s.b.w;
  }
  let mid = (vec2f(vec2i(u.ox, u.oz)) + f32(N) * .5) * u.cell; let e = abs(p - mid) / (f32(N) * .5 * u.cell);
  let edge = 1.0 - smoothstep(.8, .98, max(e.x, e.y)); z *= edge; Fo[i] = min(fo, 1.2) * edge;
  let q = (p - vec2f(u.bx, u.bz)) / vec2f(u.bw, u.bh);
  if (all(q > vec2f(0)) && all(q < vec2f(1))) { z *= mix(.6, 1.0, smoothstep(0.0, .03, textureSampleLevel(F, samp, q, 0.0).w)); }
  R[i] = vec4f(z, 0.0, 0.0);
}
fn cj(a: vec2f) -> vec2f { return vec2f(a.x, -a.y); }
fn cm(a: vec2f, b: vec2f) -> vec2f { return vec2f(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x); }
@compute @workgroup_size(8, 8) fn evolve(@builtin(global_invocation_id) g: vec3u) {
  let m = vec2u((N - g.x) % N, (N - g.y) % N); let i = g.y * N + g.x; let j = m.y * N + m.x; if (i > j) { return; }
  let n = vec2f(vec2i(g.xy) - select(vec2i(0), vec2i(i32(N)), g.xy >= vec2u(N / 2u))); let k = n * 2.0 * PI / (f32(N) * u.cell); let k2 = dot(k, k); let kl = sqrt(k2);
  if (i == 0u) { R[0] = vec4f(0); return; }
  let a = R[i].xy; let b = cj(R[j].xy); let H = .5 * (a + b); let D = .5 * (a - b); let V = vec2f(D.y, -D.x);
  let w = max(sqrt((9.81 * kl + 7.4e-5 * k2 * kl) * tanh(min(kl * u.depth, 15.0))), 1e-4); let c = cos(w * u.dt); let s = sin(w * u.dt);
  let damp = exp(-u.dt * (u.calm + 6e-5 * k2)) * (1.0 - smoothstep(.75, 1.0, kl * u.cell / PI));
  let h = (H * c + V * (s / w)) * damp; let v = (V * c - H * (w * s)) * damp;
  let q = vec2f(-k.y, k.x);
  R[i] = vec4f(h + vec2f(-v.y, v.x), cm(h, q));
  if (j != i) { let hj = cj(h); let vj = cj(v); R[j] = vec4f(hj + vec2f(-vj.y, vj.x), cm(hj, -q)); }
}
@compute @workgroup_size(8, 8) fn put(@builtin(global_invocation_id) g: vec3u) {
  let r = sane(R[g.y * N + g.x]); textureStore(O, g.xy, vec4f(r.z, r.w, dot(r.zw, r.zw), r.x)); textureStore(OF, g.xy, vec4f(Fo[g.y * N + g.x], 0.0, 0.0, 0.0));     // same order as the calm waves: slope x, slope z, squared slope, then height
  textureStore(OF, g.xy, vec4f(Fo[g.y * N + g.x], 0.0, 0.0, 0.0));
}
