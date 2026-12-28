// Petals and leaves: carried by the flood, pushed by a slow breath of wind, turned by swirls, left lying where the water leaves them.
struct U { dt: f32, time: f32, count: u32, kick: f32, basin: vec4f };
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read_write> S: array<vec4f>;      // x z turn seed
@group(0) @binding(2) var<storage, read_write> M: array<vec4f>;      // speed x z, spin, afloat
@group(0) @binding(3) var FA: texture_2d<f32>;
@group(0) @binding(4) var RI: texture_2d<f32>;
@group(0) @binding(5) var clp: sampler;
@group(0) @binding(6) var rep: sampler;
@group(0) @binding(7) var O: texture_storage_2d<rgba32float, write>;
fn swirl(p: vec2f, t: f32) -> vec2f { return vec2f(sin(p.y * .31 + t * .05) + .6 * sin(p.y * .83 - p.x * .4 + t * .08), .8 * sin(p.x * .27 - t * .06) + .5 * sin(p.x * .71 + p.y * .5 + 1.7)) * .5; }
@compute @workgroup_size(64) fn drift(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u.count) { return; }
  var s = S[g.x]; var m = M[g.x]; let q = (s.xy - u.basin.xy) / u.basin.zw; let f = textureSampleLevel(FA, clp, q, 0.); let r = textureSampleLevel(RI, rep, s.xy / u.kick, 0.);
  let e = 1.5 / 256.; let cx = textureSampleLevel(FA, clp, q + vec2f(e, 0.), 0.); let cz = textureSampleLevel(FA, clp, q + vec2f(0., e * 2.), 0.); let curl = clamp((cx.z - f.z) - (cz.y - f.y), -2., 2.);
  if (f.w > .012) {
    let want = f.yz * .94 + (swirl(s.xy, u.time) + vec2f(-.35, .2)) * .028 * (.6 + .8 * fract(s.w * 7.3)); m = vec4f(mix(m.xy, want, 1. - exp(-u.dt * 5.)) - r.xy * u.dt * 1.6, mix(m.z, curl * 2.5 + (fract(s.w * 13.7) - .5) * .12, 1. - exp(-u.dt * 2.)), 1.);
    let n = s.xy + m.xy * u.dt; let d = textureSampleLevel(FA, clp, (n - u.basin.xy) / u.basin.zw, 0.).w;
    if (d > .008) { s = vec4f(n, s.zw); } else { let a = textureSampleLevel(FA, clp, (vec2f(n.x, s.y) - u.basin.xy) / u.basin.zw, 0.).w; let b = textureSampleLevel(FA, clp, (vec2f(s.x, n.y) - u.basin.xy) / u.basin.zw, 0.).w; if (a > .008) { s.x = n.x; m.y *= .3; } else if (b > .008) { s.y = n.y; m.x *= .3; } else { m = vec4f(m.xy * -.2, m.zw); } }
    s.z += m.z * u.dt;
  } else { m = vec4f(m.xyz * exp(-u.dt * 9.), 0.); }
  S[g.x] = s; M[g.x] = m; textureStore(O, vec2u(g.x % 64u, g.x / 64u), vec4f(s.xy, s.z, m.w));
}
