// Shadows of floating leaves inside the light net: dark spot, bright rim where the water skin bends down to the leaf.
struct Net { mid: vec2f, size: f32, res: f32, sun: vec3f, up: f32, high: f32, gain: f32, lod0: f32, lod1: f32, ripple: f32, flood: f32, depth: f32, cells: f32 };
@group(0) @binding(0) var<uniform> n: Net;
@group(0) @binding(1) var S: texture_2d<f32>;
struct V { @builtin(position) p: vec4f, @location(0) q: vec2f };
@vertex fn vs(@builtin(vertex_index) i: u32, @builtin(instance_index) k: u32) -> V {
  let s = textureLoad(S, vec2u(k % 64u, k / 64u), 0); let c = vec2f(f32(i & 1u), f32((i >> 1u) & 1u)) * 2. - 1.; let r = .055; let d = (s.xy + c * r * 1.6 - n.mid) / (n.size * .5); return V(vec4f(select(vec2f(9.), d * vec2f(1., -1.), s.w > .5), 0., 1.), c * 1.6);
}
@fragment fn fs(v: V) -> @location(0) vec4f { let d = length(v.q * vec2f(1., 1.35)); return vec4f(mix(.22, 1., smoothstep(.35, .75, d)) + .45 * exp(-pow((d - 1.) * 5., 2.)), 0., 0., 1.); }
