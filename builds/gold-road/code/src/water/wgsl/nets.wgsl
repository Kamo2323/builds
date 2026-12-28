// Light nets. A grid of light points falls on the water, each one is bent into the water or thrown back up, and lands somewhere else.
// Where they crowd it gets bright: brightness = old area / new area (idea: Evan Wallace, webgl-water, MIT).
// Pictures are stored by where the light WOULD land on flat water, so any wall, pillar or car can look itself up.
struct Net { mid: vec2f, size: f32, res: f32, sun: vec3f, up: f32, high: f32, gain: f32, lod0: f32, lod1: f32, ripple: f32, flood: f32, depth: f32, cells: f32 };
struct W { basin: vec4f, tiles: vec4f, turn: vec4f, ripple: vec4f };   // basin x z w h, tile sizes and strengths, rotation of tile 1 (zw: z = depth the nets are bent for at least, 0 = the true one), ripple window size and the window of moving shadows (middle x z, size)
@group(0) @binding(0) var<uniform> n: Net;
@group(1) @binding(0) var<uniform> w: W;
@group(1) @binding(1) var rep: sampler;
@group(1) @binding(2) var clp: sampler;
@group(1) @binding(3) var A0: texture_2d<f32>;
@group(1) @binding(4) var A1: texture_2d<f32>;
@group(1) @binding(5) var RI: texture_2d<f32>;
@group(1) @binding(6) var FA: texture_2d<f32>;
@group(1) @binding(7) var FB: texture_2d<f32>;
@group(1) @binding(8) var SL: texture_2d<f32>;
@group(1) @binding(9) var MV: texture_2d<f32>;
struct V { @builtin(position) p: vec4f, @location(0) old: vec2f, @location(1) vis: f32 };
// smooth reading of a coarse picture: light folds show every kink of a straight blend
fn soft(T: texture_2d<f32>, uv: vec2f, l: f32) -> vec2f {
  let size = vec2f(textureDimensions(T)) / exp2(floor(l)); let p = uv * size - .5; let i = floor(p); let f = p - i; let f2 = f * f; let f3 = f2 * f;
  let w0 = (1. - 3. * f + 3. * f2 - f3) / 6.; let w1 = (4. - 6. * f2 + 3. * f3) / 6.; let w2 = (1. + 3. * f + 3. * f2 - 3. * f3) / 6.; let w3 = f3 / 6.; let a = w0 + w1; let b = w2 + w3;
  let ua = (i - .5 + w1 / a) / size; let ub = (i + 1.5 + w3 / b) / size; let k = floor(l);
  return textureSampleLevel(T, rep, ua, k).xy * a.x * a.y + textureSampleLevel(T, rep, vec2f(ub.x, ua.y), k).xy * b.x * a.y + textureSampleLevel(T, rep, vec2f(ua.x, ub.y), k).xy * a.x * b.y + textureSampleLevel(T, rep, ub, k).xy * b.x * b.y;
}
@vertex fn vs(@builtin(vertex_index) vi: u32) -> V {
  let m = u32(n.cells);
  if (n.up > 1.5) {                          // a small piece that repeats, for everything far away: only the short waves, at one depth
    let q = (vec2f(f32(vi % m), f32(vi / m)) / f32(m - 1u) - .5) * n.size * 1.3; let t = mat2x2f(w.turn.x, -w.turn.y, w.turn.y, w.turn.x); let s = (textureSampleLevel(A1, rep, q / n.size, n.lod1).xy * t) * w.tiles.w * n.gain;
    let r = refract(-n.sun, normalize(vec3f(-s.x, 1., -s.y)), .75); let r0 = refract(-n.sun, vec3f(0., 1., 0.), .75); let o = (r.xz / max(-r.y, .2) - r0.xz / -r0.y) * n.high; return V(vec4f((q + t * o) / (n.size * .5) * vec2f(1., -1.), 0., 1.), q / n.size * n.res, 1.);
  }
  let q = (vec2f(f32(vi % m), f32(vi / m)) / f32(m - 1u) - .5) * n.size * 1.08; let P = n.mid + q;
  let t = mat2x2f(w.turn.x, -w.turn.y, w.turn.y, w.turn.x);
  var s = vec2f(0);
  if (n.up > .5) { s = soft(A0, P / w.tiles.x, n.lod0) * w.tiles.z + soft(RI, P / w.ripple.x, n.lod1) * n.ripple; }
  else { s = textureSampleLevel(A0, rep, P / w.tiles.x, n.lod0).xy * w.tiles.z + (textureSampleLevel(A1, rep, (t * P) / w.tiles.y, n.lod1).xy * t) * w.tiles.w + textureSampleLevel(RI, rep, P / w.ripple.x, 0.).xy * n.ripple; }
  let b = (P - w.basin.xy) / w.basin.zw; var d = n.depth; var vis = textureSampleLevel(SL, clp, b, 0.).x;
  if (all(b > vec2f(0)) && all(b < vec2f(1))) { let low = textureSampleLevel(FA, clp, b, 0.); vis = textureSampleLevel(SL, clp, b - low.x * n.sun.xz / n.sun.y / w.basin.zw, 0.).x; let fb = textureSampleLevel(FB, clp, b, 0.); s += fb.xy * n.flood; vis *= exp(-1.6 * fb.z); d = low.w; if (d < .004) { vis = 0.; } } else { vis = 1.; }
  let mq = (P - w.ripple.yz) / w.ripple.w + .5; if (n.up < .5 && all(mq > vec2f(0)) && all(mq < vec2f(1)) && w.ripple.w > 0.) { vis *= textureSampleLevel(MV, clp, mq, 0.).x; }
  d = max(d, w.turn.z * smoothstep(.02, .22, d));      // playing: light has no way to gather over a road that lies 30 cm under water, the net would be a grey blur there
  s *= n.gain; let N = normalize(vec3f(-s.x, 1., -s.y)); let L = -n.sun; var o = vec2f(0);
  if (n.up > .5) { let r = reflect(L, N); o = r.xz / max(r.y, .15) - L.xz / -L.y; o *= n.high; }
  else { let r = refract(L, N, .75); let r0 = refract(L, vec3f(0., 1., 0.), .75); o = (r.xz / max(-r.y, .2) - r0.xz / -r0.y) * clamp(d, 0., 3.) ; }
  return V(vec4f((q + o) / (n.size * .5) * vec2f(1., -1.), 0., 1.), q / n.size * n.res, vis);
}
@fragment fn fs(v: V) -> @location(0) vec4f { let a = dpdx(v.old); let b = dpdy(v.old); return vec4f(min(abs(a.x * b.y - a.y * b.x), 24.) * v.vis, 0., 0., 1.); }
