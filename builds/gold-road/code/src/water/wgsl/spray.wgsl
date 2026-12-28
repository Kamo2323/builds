// Drops and mist thrown off by the flood: where it foams and tears, and where it runs against something and has to go up.
struct U { dt: f32, time: f32, count: u32, base: f32, basin: vec4f, win: vec4f };                    // win: middle x z, half size x z
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read_write> P: array<vec4f>;      // place, age (negative: resting)
@group(0) @binding(2) var<storage, read_write> V: array<vec4f>;      // speed, size (negative: mist)
@group(0) @binding(3) var FA: texture_2d<f32>;
@group(0) @binding(4) var FB: texture_2d<f32>;
@group(0) @binding(5) var FC: texture_2d<f32>;
@group(0) @binding(6) var clp: sampler;
@group(0) @binding(7) var OP: texture_storage_2d<rgba32float, write>;
@group(0) @binding(8) var OV: texture_storage_2d<rgba32float, write>;
var<private> seed: u32;
fn rnd() -> f32 { seed = seed * 747796405u + 2891336453u; let w = ((seed >> ((seed >> 28u) + 4u)) ^ seed) * 277803737u; return f32((w >> 22u) ^ w) / 4294967296.; }
@compute @workgroup_size(64) fn fly(@builtin(global_invocation_id) g: vec3u) {
  let k = g.x; if (k >= u.count) { return; } seed = k * 1973u + u32(u.time * 1000.) * 9277u + 26699u; var p = P[k]; var v = V[k];
  let mist = k % 4u == 0u;
  if (p.w < 0.) {
    for (var t = 0; t < 5; t++) {
      let x = u.win.xy + (vec2f(rnd(), rnd()) * 2. - 1.) * u.win.zw; let q = (x - u.basin.xy) / u.basin.zw; if (any(q < vec2f(.005)) || any(q > vec2f(.995))) { continue; }
      let a = textureSampleLevel(FA, clp, q, 0.); let b = textureSampleLevel(FB, clp, q, 0.); let c = textureSampleLevel(FC, clp, q, 0.); if (a.w < .02) { continue; }
      let sp = length(a.yz); let dir = a.yz / max(sp, .01); let hit = textureSampleLevel(FC, clp, q + dir * .22 / u.basin.zw, 0.).z * smoothstep(.8, 2.5, sp);
      let edge = 1. - smoothstep(.10, .5, textureSampleLevel(FA, clp, q + dir * .35 / u.basin.zw, 0.).w / max(a.w, .05));
      let want = smoothstep(.35, 1.2, b.z) * (smoothstep(1.2, 5., c.w) * .6 + edge * smoothstep(1., 3., sp)) + hit * 1.2;
      if (rnd() < want * select(.55, .28, mist)) {
        let r = rnd(); let up = mix(.35, .95, r) * min(sp, 5.) * mix(.55, 1.15, hit) * smoothstep(.0, .3, a.w + .12); let side = (vec2f(rnd(), rnd()) - .5) * (.5 + sp * .35);
        p = vec4f(x.x, u.base + a.x + .02 + .05 * rnd(), x.y, 0.0001); v = vec4f(dir.x * sp * mix(1.1, .15, hit) + side.x, up, dir.y * sp * mix(1.1, .15, hit) + side.y, mix(.0018, .011, pow(rnd(), 4.)));
        if (mist) { v = vec4f(v.x * .7, v.y * .55, v.z * .7, -(.10 + .22 * rnd())); } break;
      }
    }
  } else {
    p.w += u.dt; let drag = select(.35, 1.9, mist); v = vec4f(v.xyz * exp(-u.dt * drag), v.w); v.y -= u.dt * select(9.81, 1.6, mist); p = vec4f(p.xyz + v.xyz * u.dt, p.w);
    let q = (p.xz - u.basin.xy) / u.basin.zw; let a = textureSampleLevel(FA, clp, q, 0.); let c = textureSampleLevel(FC, clp, q, 0.); let floor = u.base + select(c.y, a.x, a.w > .01);
    if (c.z > .6 && p.y < u.base + 6.) { v = vec4f(-v.x * .25, v.y, -v.z * .25, v.w); p = vec4f(p.xyz + v.xyz * u.dt * 2., p.w); }
    if (p.y < floor - select(.0, .25, mist) || p.w > select(2.2, 1.7, mist)) { p.w = -1.; }
  }
  P[k] = p; V[k] = v; let o = vec2u(k % 64u, k / 64u); textureStore(OP, o, p); textureStore(OV, o, v);
}
