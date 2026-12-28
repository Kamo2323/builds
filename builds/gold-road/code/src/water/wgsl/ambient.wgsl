// Calm water: two tiles of real wave spectrum, evaluated for every moment, never repeating. Result: slopes in two mipmapped textures.
struct U { time: f32, depth: f32, l0: f32, l1: f32 };
const N = 256u;
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read> H0: array<vec4f>;            // tile 0 then tile 1: h0(k), conj(h0(-k))
@group(0) @binding(2) var<storage, read_write> A: array<vec4f>;       // xy: tile 0 (slope x + i slope z), zw: tile 1
@group(0) @binding(3) var T0: texture_storage_2d<rgba16float, write>;
@group(0) @binding(4) var T1: texture_storage_2d<rgba16float, write>;
const PI = 3.14159265358979;
fn cm(a: vec2f, b: vec2f) -> vec2f { return vec2f(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x); }
// Apple's chips give back "not a number" for a large tanh (it is 1 from 9 on), and one such wave takes the whole transform with it: on his MacBook there was no water at all until 25 December. sane() is the second lock: what is not a number becomes flat water
fn sane(v: vec4f) -> vec4f { return select(v, vec4f(0), (bitcast<vec4u>(v) & vec4u(0x7f800000u)) == vec4u(0x7f800000u)); }
fn tile(i: u32, k: vec2f) -> vec2f {
  let kl = max(length(k), 1e-4); let w = sqrt((9.81 * kl + 7.4e-5 * kl * kl * kl) * tanh(min(kl * u.depth, 15.0))); let p = w * u.time; let e = vec2f(cos(p), sin(p));
  let h = H0[i]; let H = cm(h.xy, e) + cm(h.zw, vec2f(e.x, -e.y));
  return cm(H, vec2f(-k.y, k.x));
}
@compute @workgroup_size(8, 8) fn spectrum(@builtin(global_invocation_id) g: vec3u) {
  let i = g.y * N + g.x; let n = vec2f(vec2i(g.xy) - select(vec2i(0), vec2i(i32(N)), g.xy >= vec2u(N / 2u)));
  A[i] = vec4f(tile(i, n * 2.0 * PI / u.l0), tile(i + N * N, n * 2.0 * PI / u.l1));
}
@compute @workgroup_size(8, 8) fn put(@builtin(global_invocation_id) g: vec3u) {
  let a = sane(A[g.y * N + g.x]);
  textureStore(T0, g.xy, vec4f(a.xy, dot(a.xy, a.xy), 0.0)); textureStore(T1, g.xy, vec4f(a.zw, dot(a.zw, a.zw), 0.0));
}
