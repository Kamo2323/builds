// Playing: from the small inner picture to every point of a Retina screen, in two passes of our own. It stands in the place of @pmndrs/upscaler (view.up), the film goes on using that one and smooth.js.
//   1. gather   smoothing over time and first enlargement in one: inner size (page / L.c.ratio) to middle size (page x L.fine). Every inner picture has its sample places shifted by parts of a point, so ten of them hold more than one. All soft things after it (motion blur, glow, local light, colours) are made at the middle size.
//   2. show     middle size to the canvas: looks at 12 points, finds the direction of the edge and stretches along it, so that fences, leaves and the car's outline get no steps and no fur. With a little sharpening in the same look and the grain at the end.
// Pass 2 follows EASU of AMD FidelityFX Super Resolution 1.0, (c) 2021 Advanced Micro Devices, Inc., MIT licence (https://github.com/GPUOpen-Effects/FidelityFX-FSR, ffx_fsr1.h), written anew in WGSL.
// The gathered picture is as large as the page, not as the inner picture, so a change of step keeps it.
import { Matrix4 } from 'three/webgpu'; import * as W from './wgsl.js'; import { L } from '../shared/level.js';
// blocks (Mac, L.one): 64 points of the middle picture stand on about 6 x 6 inner ones, and each of them read, bent and turned into brightness and colour its nine by itself, 576 readings. Now the block does it once into its own memory, 100 readings, the arithmetic after it is the same (docs/speed.md)
export const makeGather = blocks => /* wgsl */`
struct U { size: vec2f, inv: vec2f, jitter: vec2f, inner: vec2f, scale: f32, fresh: f32, keep: f32, tight: f32, filt: f32, a: f32, b: f32, c: f32, near: f32, far: f32, step: f32, e: f32 };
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
@group(0) @binding(9) var oldMove: texture_2d<f32>;
@group(0) @binding(10) var outMove: texture_storage_2d<rgba16float, write>;
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(.25, .5, .25)); }
fn small(c: vec3f, m: f32) -> vec3f { return c / (1. + lum(c) * m); }
fn big(c: vec3f, m: f32) -> vec3f { return c / max(1. - lum(c) * m, .004); }
fn toY(c: vec3f) -> vec3f { return vec3f(dot(c, vec3f(.25, .5, .25)), dot(c, vec3f(.5, 0., -.5)), dot(c, vec3f(-.25, .5, -.25))); }
fn toC(y: vec3f) -> vec3f { let t = y.x - y.z; return vec3f(t + y.y, y.x + y.z, t - y.y); }
fn old5(u: vec2f) -> vec4f {
  let p = u * U_.size; let c = floor(p - .5) + .5; let f = p - c;
  let w0 = f * (-.5 + f * (1. - .5 * f)); let w1 = 1. + f * f * (-2.5 + 1.5 * f); let w2 = f * (.5 + f * (2. - 1.5 * f)); let w3 = f * f * (-.5 + .5 * f); let w12 = w1 + w2;
  let a = (c - 1.) * U_.inv; let b = (c + w2 / w12) * U_.inv; let d = (c + 2.) * U_.inv;
  var s = textureSampleLevel(old_, smp, vec2f(b.x, a.y), 0.) * (w12.x * w0.y); var w = w12.x * w0.y;
  s += textureSampleLevel(old_, smp, vec2f(a.x, b.y), 0.) * (w0.x * w12.y); w += w0.x * w12.y;
  s += textureSampleLevel(old_, smp, b, 0.) * (w12.x * w12.y); w += w12.x * w12.y;
  s += textureSampleLevel(old_, smp, vec2f(d.x, b.y), 0.) * (w3.x * w12.y); w += w3.x * w12.y;
  s += textureSampleLevel(old_, smp, vec2f(b.x, d.y), 0.) * (w12.x * w3.y); w += w12.x * w3.y; return max(s / w, vec4f(0.));
}
${blocks ? `var<workgroup> W_: array<vec4f, 100>;                                                       // brightness and colour, distance of the 10 x 10 inner points this block needs
fn inner_(k: vec2i) -> vec4f { let q = clamp(k, vec2i(0), vec2i(U_.inner) - 1); return vec4f(toY(small(min(textureLoad(now_, q, 0).rgb, vec3f(6e4)), E.mul)), textureLoad(depth, q, 0)); }
` : ''}@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u${blocks ? ', @builtin(workgroup_id) block: vec3u, @builtin(local_invocation_index) nr: u32' : ''}) {
${blocks ? `  let W0 = vec2i(floor((vec2f(block.xy * 8u) + .5) * U_.inv * U_.inner - U_.jitter)) - 1; { let i = i32(nr); W_[i] = inner_(W0 + vec2i(i % 10, i / 10)); if (i < 36) { let k = i + 64; W_[k] = inner_(W0 + vec2i(k % 10, k / 10)); } } workgroupBarrier();
` : ''}  let p = vec2i(id.xy); if (f32(p.x) >= U_.size.x || f32(p.y) >= U_.size.y) { return; }
  let mul = E.mul; let s = vec2i(U_.inner) - 1;
  let at = (vec2f(p) + .5) * U_.inv * U_.inner; let base = floor(at - U_.jitter);      // the inner point whose sample lies nearest to this one
  let b0 = vec2i(base);
  var m1 = vec3f(0.); var m2 = vec3f(0.); var lo = vec3f(1e9); var hi = vec3f(-1e9); var sum = vec3f(0.); var ws = 0.; var soft = vec3f(0.); var wt = 0.; var near = 2.; var own = 2.; var np = b0; var wm = 0.;
${blocks ? `  let d0 = base + .5 + U_.jitter - at; let dx = vec3f(d0.x - 1., d0.x, d0.x + 1.) * U_.scale; let dy = vec3f(d0.y - 1., d0.y, d0.y + 1.) * U_.scale;
  let k2 = 2.2 / (U_.scale * U_.scale); let wx = exp(-(dx * dx) * U_.filt); let wy = exp(-(dy * dy) * U_.filt); let wx2 = exp(-(dx * dx) * k2); let wy2 = exp(-(dy * dy) * k2);
  for (var y = -1; y <= 1; y++) { let wyy = wy[y + 1]; let wy2y = wy2[y + 1]; for (var x = -1; x <= 1; x++) { let q = clamp(b0 + vec2i(x, y), vec2i(0), s);
    let w0 = b0 + vec2i(x, y) - W0; let g = W_[w0.y * 10 + w0.x]; let c = g.xyz; let d = g.w; if (d < near) { near = d; np = q; } if (x == 0 && y == 0) { own = d; }
    m1 += c; m2 += c * c; lo = min(lo, c); hi = max(hi, c); let w = wx[x + 1] * wyy; sum += c * w; ws += w; wm = max(wm, w); let w2 = wx2[x + 1] * wy2y; soft += c * w2; wt += w2; } }` : `  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let o = vec2f(f32(x), f32(y)); let q = clamp(b0 + vec2i(x, y), vec2i(0), s);
    let c = toY(small(min(textureLoad(now_, q, 0).rgb, vec3f(6e4)), mul)); let d = textureLoad(depth, q, 0); if (d < near) { near = d; np = q; } if (x == 0 && y == 0) { own = d; }
    m1 += c; m2 += c * c; lo = min(lo, c); hi = max(hi, c); let e = (base + o + .5 + U_.jitter - at) * U_.scale; let w = exp(-dot(e, e) * U_.filt); sum += c * w; ws += w; wm = max(wm, w); let w2 = exp(-dot(e, e) * 2.2 / (U_.scale * U_.scale)); soft += c * w2; wt += w2; } }`}
  soft /= wt; let rx = textureLoad(react, clamp(vec2i(base), vec2i(0), s), 0).r; let v = textureLoad(motion, np, 0).xy * vec2f(.5, -.5); let mine = textureLoad(motion, clamp(vec2i(base), vec2i(0), s), 0).xy * vec2f(.5, -.5); let u = (vec2f(p) + .5) * U_.inv - v;
  let away = U_.near * U_.far / (U_.far - near * (U_.far - U_.near)); textureStore(outMove, p, vec4f(mine * U_.size, U_.near * U_.far / (U_.far - own * (U_.far - U_.near)), away));
  if (U_.fresh > .5 || any(u < vec2f(0.)) || any(u > vec2f(1.))) { textureStore(out_, p, vec4f(min(big(toC(soft), mul), vec3f(6e4)), 1. / 64.)); return; }
  let h = old5(u); var o = toY(small(h.rgb, mul)); let o0 = o; m1 /= 9.; let sd = sqrt(max(m2 / 9. - m1 * m1, vec3f(0.)));
  // Is what stood there in the last picture the same thing? It is when it was as far away and moved the same way then. Then the memory may differ from what the nine points show now, thin lines (seams, rods, fences, window bars) are hit only by every third picture. Where another thing stood (behind the car, behind a petal) it may not
  let go = v * U_.size; let was = textureLoad(oldMove, vec2i(u * U_.size), 0);
  let same = (1. - clamp((max(length(was.xy - go), length(mine * U_.size - go)) - U_.b * (1. + 2. * U_.step)) / (.1 * length(go) + U_.b * (.5 + U_.step)), 0., 1.)) * (1. - clamp((abs(was.z - away) - .5 - .03 * away) / (.03 * away + .05), 0., 1.)) * (1. - clamp((abs(was.w - away) - .15 - .03 * away) / (.03 * away + .05), 0., 1.)); /* was.w: the nearest thing round it then. A petal that has flown on leaves no ring of its colour */
  let room = (hi - lo) * same * U_.c; let wide = U_.tight * (1. + same * (U_.a - 1.)); let a = max(lo - room, m1 - sd * wide); let b = min(hi + room, m1 + sd * wide); let c0 = (a + b) * .5; let ex = max((b - a) * .5, vec3f(.015 * c0.x + .0005)); let r = o - c0; let k = max(max(abs(r.x) / ex.x, abs(r.y) / ex.y), abs(r.z) / ex.z); if (k > 1.) { o = c0 + r / k; }
  // how many pictures are in it. Being pulled back and "reactive" shorten the memory. wm: how near a sample of this picture came to this very point, far ones count little
  // ch: the thing is the same but its light has changed (a reflection runs over the paint): let the new light in quicker and everywhere alike. With the weights below alone the places far from a sample stayed behind, that drew a fine grid
  let ta = max(lo, m1 - sd * U_.tight); let tb = min(hi, m1 + sd * U_.tight); let tc = (ta + tb) * .5; let tr = abs(o0 - tc) / max((tb - ta) * .5, vec3f(.015 * tc.x + .0005)); let ch = clamp(max(max(tr.x, tr.y), tr.z) - 1., 0., 1.);
  var n = min(h.a * 64., U_.keep) * (1. - .4 * ch); n *= mix(1., mix(clamp(2. - k, .05, 1.), 1., same), step(1., k)); n *= 1. - rx;
  let cur = mix(soft, sum / max(ws, 1e-4), smoothstep(.3, 2., n) * (1. - .7 * ch)); /* nothing remembered yet: a softer look at this one picture, else it shows its squares */ let wNow = max(wm, mix(.05, .4, ch)); let al = clamp(wNow / (wNow + n), .02, 1.); let res = mix(o, cur, al);
  textureStore(out_, p, vec4f(min(big(toC(res), mul), vec3f(6e4)), (n + wNow) / 64.));
}`;
// Motion blur (the one of wgsl.js is for the film). The same two layers, what flies past in front and the own surface with what it uncovers. New: where a sharp thing stands before a smeared road (the car, its wheels), the edge keeps the soft outline that the smoothing gave it, else the car had stair steps from 100 km/h on.
const SMEAR = () => W.blur.slice(0, W.blur.indexOf('@compute @workgroup_size(8, 8) fn smear')) + /* wgsl */`
@group(0) @binding(7) var moved: texture_2d<f32>;                                                       // how each point moved (points of this size) and how far away it is
fn way(q: vec2i) -> vec3f { let m = textureLoad(moved, q, 0).xyz; let v = m.xy * .5 * F.shutter; let l = length(v); return vec3f(v * min(1., F.maxBlur / max(l, 1e-4)), m.z); }
@compute @workgroup_size(8, 8) fn smear(@builtin(global_invocation_id) id: vec3u) {
  let s = vec2i(textureDimensions(color)); let p = vec2i(id.xy); if (p.x >= s.x || p.y >= s.y) { return; }
  let c = textureLoad(color, p, 0); let shift = 5.588238 * f32(u32(F.count) & 63u); let n = ign(vec2f(p) + shift); let n2 = ign(vec2f(p.yx) + 47. + shift);
  let tp = clamp((p + vec2i((vec2f(n, n2) - .5) * ${W.TILE / 2}.)) / ${W.TILE}, vec2i(0), vec2i(textureDimensions(tileIn)) - 1); let t = textureLoad(tileIn, tp, 0); let len = length(t.xy);
  if (len < .6) { textureStore(tileOut, p, vec4f(c.rgb, 0.)); return; }
  let P = vec2f(p) + .5; let last = s - 1; let me = way(p); var vc = me.xy; var z = me.z;
  // this point and the four around it: does a slow thing end here in front of something fast?
  var M: array<vec3f, 5>; M[0] = me; M[1] = way(max(p - vec2i(1, 0), vec2i(0))); M[2] = way(min(p + vec2i(1, 0), last)); M[3] = way(max(p - vec2i(0, 1), vec2i(0))); M[4] = way(min(p + vec2i(0, 1), last));
  let zn = min(min(min(M[0].z, M[1].z), min(M[2].z, M[3].z)), M[4].z); let zf = max(max(max(M[0].z, M[1].z), max(M[2].z, M[3].z)), M[4].z); var edge = false; var cover = 0.;
  if (zf > zn * 1.06) { var vf = vec2f(0.); var vb = vec2f(0.); var zb = 0.;
    for (var i = 0; i < 5; i++) { if (M[i].z < zn * 1.03) { vf = M[i].xy; cover += select(.16, .36, i == 0); } else if (M[i].z > zb) { zb = M[i].z; vb = M[i].xy; } }
    if (length(vf) < min(1.5, length(vb) * .5)) { edge = true; z = zb; vc = vb; } }
  let lc = length(vc); let dn = t.xy / len; let dc = select(dn, vc / max(lc, 1e-4), lc > .3);
  let N = i32(clamp(ceil(len * .4), 4., 12.)); let one_ = 1. / f32(N); var first = select(.6, 0., edge);
  for (var i = 1; i < 5; i++) { if (M[i].z < z * .97 && length(M[i].xy) > lc + 1.5) { first = .06; } }                 // something fast ends here: this point has some of its colour, that drew a thin line round every petal
  var own = c.rgb * first; var ow = first; var front = vec3f(0.); var fw = 0.;
  for (var i = 0; i < N; i++) {
    let k = (f32(i) + n) * one_ * 2. - 1.;
    { let T = abs(k) * len; let at = clamp(P + dn * k * len, vec2f(.5), F.size - .5); let w = way(vec2i(at)); let ls = length(w.xy);
      let ahead = smoothstep(.01, .05, (z - w.z) / min(z, w.z)); let a = ahead * covers(T, ls) * abs(dot(w.xy, dn)) / max(ls, 1e-4) * min(len / max(ls, .5), 4.); let o = (1. - ahead) * covers(T, lc) * abs(dot(dc, dn)); if (a + o > .001) { let col = textureSampleLevel(color, smp, at * F.inv, 0.).rgb;
      front += col * a; fw += a; own += col * o; ow += o; } }
    if (lc > .6) { let j = (f32(i) + n2) * one_ * 2. - 1.; let at = clamp(P + vc * j, vec2f(.5), F.size - .5); let zs = textureLoad(moved, vec2i(at), 0).z;
      let o = 1. - smoothstep(.01, .05, (z - zs) / min(z, zs)); own += textureSampleLevel(color, smp, at * F.inv, 0.).rgb * o * .999; ow += o; }
  }
  let alpha = min(fw * one_, 1.); var res = mix(own / max(ow, 1e-3), front / max(fw, 1e-4), alpha);
  if (edge && ow > .01) { res = mix(res, c.rgb, smoothstep(.1, .8, cover)); } else if (edge) { res = c.rgb; }
  textureStore(tileOut, p, vec4f(res, max(smoothstep(1., 6., select(lc, lc * (1. - cover), edge)), min(1., alpha * 8.)))); // how much was smeared: show() takes the softer look there. Already from a pixel or two on and wherever something fast lends a little colour, else edges get a rim of single dots
}`;
const SHOW = /* wgsl */`
struct S { have: vec2f, want: vec2f, count: f32, grain: f32, sharp: f32, same: f32, blur: f32, a: f32, b: f32, c: f32 };
@group(0) @binding(0) var<uniform> S_: S;
@group(0) @binding(1) var src: texture_2d<f32>;
@group(0) @binding(2) var smeared: texture_2d<f32>;
@group(0) @binding(3) var clampSmp: sampler;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
fn hash(p: vec3u) -> vec3f { var v = p * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> vec3u(16u); v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return vec3f(v >> vec3u(8u)) / 16777216.; }
fn at(p: vec2i) -> vec3f { return textureLoad(src, clamp(p, vec2i(0), vec2i(S_.have) - 1), 0).rgb; }
fn lu(c: vec3f) -> f32 { return c.g + .5 * (c.r + c.b); }
struct Edge { dir: vec2f, len: f32 };
fn edge(e: ptr<function, Edge>, w: f32, a: f32, b: f32, c: f32, d: f32, f: f32) {                    // a above, b left, c middle, d right, f below
  let dx = d - b; let lx = clamp(abs(dx) / max(max(abs(d - c), abs(c - b)), 1e-5), 0., 1.); let dy = f - a; let ly = clamp(abs(dy) / max(max(abs(f - c), abs(c - a)), 1e-5), 0., 1.);
  (*e).dir += vec2f(dx, dy) * w; (*e).len += (lx * lx + ly * ly) * w;
}
fn tap(off: vec2f, col: vec3f, dir: vec2f, len2: vec2f, lob: f32, clp: f32, sum: ptr<function, vec3f>, ws: ptr<function, f32>) {
  let v = vec2f(dot(off, dir), dot(off, vec2f(-dir.y, dir.x))) * len2; let d2 = min(dot(v, v), clp); var wB = .4 * d2 - 1.; var wA = lob * d2 - 1.; wB = 1.5625 * wB * wB - .5625; wA *= wA; let w = wB * wA; *sum += col * w; *ws += w;
}
fn picture(pos: vec2f) -> vec3f {
  let x = pos * S_.have / S_.want - .5; let fp = floor(x); let f = x - fp; let i = vec2i(fp);
  if (S_.same > .5) { let p = vec2i(pos); let c = at(p); let n = at(p + vec2i(0, -1)); let s = at(p + vec2i(0, 1)); let w = at(p + vec2i(-1, 0)); let e = at(p + vec2i(1, 0)); let lo = min(c, min(min(n, s), min(w, e))); let hi = max(c, max(max(n, s), max(w, e))); var soft = 0.; if (S_.blur > .5) { soft = textureLoad(smeared, p, 0).a; } return mix(clamp(c + (c - (n + s + w + e) * .25) * S_.sharp, lo, hi), c * .3334 + (n + s + w + e) * .16665, soft); }
  let ff = at(i); let g = at(i + vec2i(1, 0)); let j = at(i + vec2i(0, 1)); let k = at(i + vec2i(1, 1)); let lo = min(min(ff, g), min(j, k)); let hi = max(max(ff, g), max(j, k));
  if (all(hi - lo < vec3f(.02))) { return mix(mix(ff, g, f.x), mix(j, k, f.x), f.y); }                     // alike (road, sky, what is smeared): nothing to find here
  let b = at(i + vec2i(0, -1)); let c = at(i + vec2i(1, -1)); let e = at(i + vec2i(-1, 0)); let h = at(i + vec2i(2, 0)); let ii = at(i + vec2i(-1, 1)); let l = at(i + vec2i(2, 1)); let n = at(i + vec2i(0, 2)); let o = at(i + vec2i(1, 2));
  let bl = lu(b); let cl = lu(c); let el = lu(e); let fl = lu(ff); let gl = lu(g); let hl = lu(h); let il = lu(ii); let jl = lu(j); let kl = lu(k); let ll = lu(l); let nl = lu(n); let ol = lu(o);
  var E: Edge; edge(&E, (1. - f.x) * (1. - f.y), bl, el, fl, gl, jl); edge(&E, f.x * (1. - f.y), cl, fl, gl, hl, kl); edge(&E, (1. - f.x) * f.y, fl, il, jl, kl, nl); edge(&E, f.x * f.y, gl, jl, kl, ll, ol);
  let r = dot(E.dir, E.dir); var dir = vec2f(1., 0.); if (r > 1. / 32768.) { dir = E.dir * inverseSqrt(r); } var len = E.len * .5; len *= len;
  let stretch = 1. / max(abs(dir.x), abs(dir.y)); let len2 = vec2f(1. + (stretch - 1.) * len, 1. - .5 * len); let lob = .5 + (.21 - .5) * len; let clp = 1. / lob;
  var sum = vec3f(0.); var ws = 0.;
  tap(vec2f(0., -1.) - f, b, dir, len2, lob, clp, &sum, &ws); tap(vec2f(1., -1.) - f, c, dir, len2, lob, clp, &sum, &ws);
  tap(vec2f(-1., 0.) - f, e, dir, len2, lob, clp, &sum, &ws); tap(vec2f(0., 0.) - f, ff, dir, len2, lob, clp, &sum, &ws);
  tap(vec2f(1., 0.) - f, g, dir, len2, lob, clp, &sum, &ws); tap(vec2f(2., 0.) - f, h, dir, len2, lob, clp, &sum, &ws);
  tap(vec2f(-1., 1.) - f, ii, dir, len2, lob, clp, &sum, &ws); tap(vec2f(0., 1.) - f, j, dir, len2, lob, clp, &sum, &ws);
  tap(vec2f(1., 1.) - f, k, dir, len2, lob, clp, &sum, &ws); tap(vec2f(2., 1.) - f, l, dir, len2, lob, clp, &sum, &ws);
  tap(vec2f(0., 2.) - f, n, dir, len2, lob, clp, &sum, &ws); tap(vec2f(1., 2.) - f, o, dir, len2, lob, clp, &sum, &ws);
  let res = clamp(sum / ws, lo, hi); let wide = (b + c + e + h + ii + l + n + o) * .0625 + (ff + g + j + k) * .125;
  var soft = 0.; if (S_.blur > .5) { let ga = textureGather(3, smeared, clampSmp, (fp + 1.) / S_.have); soft = max(max(ga.x, ga.y), max(ga.z, ga.w)); }    // motion blur comes from 12 looks along the way, that leaves a pattern of points. Smeared places are drawn softer, not sharper
  return mix(clamp(res + (res - wide) * S_.sharp, lo - (hi - lo) * .08, hi + (hi - lo) * .08), wide, soft);                // sharpening only inside what the four nearest points show, so no bright rims
}
@fragment fn fs(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  var c = picture(pos.xy); let s = u32(S_.count) & 1023u; let a = hash(vec3u(vec2u(pos.xy), s)); let b = hash(vec3u(vec2u(pos.xy) + 7919u, s + 1u)); let y = dot(c, vec3f(.2126, .7152, .0722));
  c += (a.x + b.x - 1.) * S_.grain * (.35 + 2.6 * y * (1. - y)) + (a - b) * S_.grain * .12; return vec4f(c + (vec3f(a.y, a.z, b.y) + vec3f(b.z, b.x, a.x) - 1.) / 255., 1.);
}
@fragment fn plain(@builtin(position) pos: vec4f) -> @location(0) vec4f { return vec4f(picture(pos.xy), 1.); }
`;
const halton = (i, b) => { let f = 1, r = 0; for (; i > 0; i = Math.floor(i / b)) { f /= b; r += f * (i % b); } return r; }, FLAT = 'rgb10a2unorm', MOST = 2560 * 1440;
export class Grow {
  // view: src/frame/view.js, middle(): points of the middle picture for each point of the page
  constructor(view, middle) { this.view = view; this.middle = middle; this.settings = {}; this.unjitteredProjectionMatrix = new Matrix4(); this.set = { keep: 6, tight: 1.25, filt: 3.5, sharp: .5, a: 3, b: 1, c: .8 }; this.F = new Float32Array(20); this.S = new Float32Array(12); this.at = 0; this.i = 0; this.jx = this.jy = 0; this.renderWidth = this.renderHeight = 1; }
  async init() {
    const d = this.d = this.view.device, B = GPUBufferUsage, P = this.view.post, m = d.createShaderModule({ label: 'gather', code: makeGather(!!L.one && L.fine >= 1) }), s = d.createShaderModule({ label: 'show', code: SHOW }), f = d.createShaderModule({ label: 'flat', code: W.final }), b = d.createShaderModule({ label: 'smear', code: SMEAR() });
    this.u = d.createBuffer({ label: 'gather', size: 80, usage: B.UNIFORM | B.COPY_DST }); this.v = d.createBuffer({ label: 'show', size: 48, usage: B.UNIFORM | B.COPY_DST }); this.smp = d.createSampler({ magFilter: 'linear', minFilter: 'linear' }); this.clampSmp = d.createSampler({ magFilter: 'nearest', minFilter: 'nearest', addressModeU: 'clamp-to-edge', addressModeV: 'clamp-to-edge' });
    const lay = this.lay = d.createBindGroupLayout({ entries: [{ binding: 0, visibility: GPUShaderStage.FRAGMENT, buffer: {} }, { binding: 1, visibility: GPUShaderStage.FRAGMENT, texture: {} }, { binding: 2, visibility: GPUShaderStage.FRAGMENT, texture: {} }, { binding: 3, visibility: GPUShaderStage.FRAGMENT, sampler: {} }] }), draw = (label, module, layouts, format, entryPoint) => d.createRenderPipelineAsync({ label, layout: d.createPipelineLayout({ bindGroupLayouts: layouts }), vertex: { module, entryPoint: 'vs' }, fragment: { module, entryPoint, targets: [{ format }] } });
    [this.smear, this.p, this.flat, this.show8, this.read8] = await Promise.all([d.createComputePipelineAsync({ label: 'smear', layout: 'auto', compute: { module: b, entryPoint: 'smear' } }), d.createComputePipelineAsync({ label: 'gather', layout: 'auto', compute: { module: m, entryPoint: 'main' } }), draw('flat', f, [P.finalLayout], FLAT, 'plain'), draw('show', s, [lay], P.format, 'fs'), draw('show plain', s, [lay], 'rgba8unorm', 'plain')]); P.P.smear = this.smear; P.P.flat = this.flat;
  }
  // displayWidth: points of the canvas. customUpscaleRatio: how many times smaller per side the inner picture is
  configure({ displayWidth: w, displayHeight: h, customUpscaleRatio: q }) {
    this.w = w; this.h = h; const pr = Math.max(1, this.view.renderer.getPixelRatio()), full = Math.sqrt(MOST / (w * h)), Q = q * Math.max(1, 1 / (full * pr)); /* a page of more points than MOST (a 4K screen) is drawn smaller */ this.renderWidth = Math.max(1, Math.round(w / Q)); this.renderHeight = Math.max(1, Math.round(h / Q)); const k = Math.min(1, full, this.middle() / pr), mw = Math.max(1, Math.round(w * k)), mh = Math.max(1, Math.round(h * k)); this.phases = Math.max(8, Math.ceil(8 * (mw / this.renderWidth) ** 2));
    if (mw === this.mw && mh === this.mh) return true; this.mw = mw; this.mh = mh; const d = this.d || this.view.device, T = GPUTextureUsage, tex = (label, format, usage) => d.createTexture({ label, size: [mw, mh], format, usage }); for (const t of this.t || []) t.destroy(); this.one?.destroy();
    for (const t of this.moves || []) t.destroy(); this.moves = [0, 1].map(i => tex('moved ' + i, 'rgba16float', T.STORAGE_BINDING | T.TEXTURE_BINDING)); this.t = [0, 1].map(i => tex('gathered ' + i, 'rgba16float', T.STORAGE_BINDING | T.TEXTURE_BINDING | T.COPY_SRC)); this.one = tex('developed', FLAT, T.RENDER_ATTACHMENT | T.TEXTURE_BINDING); this.oneView = this.one.createView(); this.binds = [null, null]; this.last = null; return false;
  }
  resetHistory() {} get gpuTimings() { return null; } set gpuTiming(v) {}
  beginFrame(c) { const n = this.at = (this.at + 1) % this.phases; this.jx = halton(n + 1, 2) - .5; this.jy = halton(n + 1, 3) - .5; c.clearViewOffset(); c.updateProjectionMatrix(); this.unjitteredProjectionMatrix.copy(c.projectionMatrix); c.setViewOffset(this.renderWidth, this.renderHeight, this.jx, this.jy, this.renderWidth, this.renderHeight); }
  endFrame(c) { c.clearViewOffset(); }
  // pass 1. now, depth, motion, react: what the main pass drew, expo: the exposure
  gather(pass, now, depth, motion, react, expo, fresh) {
    const F = this.F, s = this.set, i = this.i ^= 1, k = this.mw / this.renderWidth; F[0] = this.mw; F[1] = this.mh; F[2] = 1 / this.mw; F[3] = 1 / this.mh; F[4] = this.jx; F[5] = this.jy; F[6] = this.renderWidth; F[7] = this.renderHeight; F[8] = k; F[9] = fresh ? 1 : 0; F[10] = s.keep * Math.max(1, k * k); F[11] = s.tight; F[12] = fresh ? s.filt / (k * k) : s.filt; F[13] = s.a; F[14] = s.b; F[15] = s.c; F[16] = this.view.camera.near; F[17] = this.view.camera.far; const m = this.view.camera.matrixWorld.elements, e = this.eye ||= [m[12], m[13], m[14]]; F[18] = Math.min(3, Math.hypot(m[12] - e[0], m[13] - e[1], m[14] - e[2])); e[0] = m[12]; e[1] = m[13]; e[2] = m[14]; this.d.queue.writeBuffer(this.u, 0, F);
    if (this.from !== now) { this.from = now; this.binds[0] = this.binds[1] = null; } this.binds[i] ||= this.d.createBindGroup({ layout: this.p.getBindGroupLayout(0), entries: [{ buffer: this.u }, now.createView(), depth.createView(), motion.createView(), react.createView(), this.t[i ^ 1].createView(), this.t[i].createView(), this.smp, { buffer: expo }, this.moves[i ^ 1].createView(), this.moves[i].createView()].map((resource, binding) => ({ binding, resource })) });
    pass.setPipeline(this.p); pass.setBindGroup(0, this.binds[i]); pass.dispatchWorkgroups(Math.ceil(this.mw / 8), Math.ceil(this.mh / 8)); this.moved = this.moves[i]; return this.t[i];
  }
  // pass 2, onto the canvas (plain: into an rgba8unorm picture without grain, for tests). post: src/frame/post.js, full: the picture after glow and motion blur
  show(enc, target, timing, plain) {
    const S = this.S, V = this.view, F = V.post.F; S[0] = this.mw; S[1] = this.mh; S[2] = this.w; S[3] = this.h; S[4] = F[6]; S[5] = F[23]; S[6] = this.set.sharp; S[7] = this.mw === this.w && this.mh === this.h ? 1 : 0; S[8] = V.full === V.post.smeared ? 1 : 0; this.d.queue.writeBuffer(this.v, 0, S); if (this.last !== this.one || this.lastBlur !== V.post.smeared) { this.last = this.one; this.lastBlur = V.post.smeared; this.bind = this.d.createBindGroup({ layout: this.lay, entries: [{ binding: 0, resource: { buffer: this.v } }, { binding: 1, resource: this.oneView }, { binding: 2, resource: V.post.smeared.createView() }, { binding: 3, resource: this.clampSmp }] }); }
    const p = enc.beginRenderPass({ label: 'show', colorAttachments: [{ view: target, loadOp: 'clear', storeOp: 'store' }], ...(timing ? { timestampWrites: timing.next('show') } : {}) }); p.setPipeline(plain ? this.read8 : this.show8); p.setBindGroup(0, this.bind); p.draw(3); p.end();
  }
}
