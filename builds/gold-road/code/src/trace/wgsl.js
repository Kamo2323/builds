// The rays in WGSL. Three floors: a small tree over everything placed in the world (tops), below it either a tree of triangles (road, walls, car, a bone of her) or a tree of sprigs, and below each sprig the triangles of its own shape.
import { CONST, sunTap, leafTap, skyAt } from '../light/wgsl.js'; import { LOOK } from '../paint/cube.js'; import { KIND } from '../paint/trace.js';
export const PLACE = 20, SHARED = 16 * 4 + 4 * 40;                       // numbers per placed thing, numbers in the shared uniform
export const RAYS = /* wgsl */`
struct Node { a: vec3f, l: u32, b: vec3f, nl: u32, c: vec3f, r: u32, d: vec3f, nr: u32 };
struct Tri { v: vec3f, c: u32, e: vec3f, f: u32, g: vec3f, id: u32 };
struct Place { x: vec4f, y: vec4f, z: vec4f, root: u32, base: u32, kind: u32, off: u32, tint: vec4f };       // rows of world to thing. kind 0 solid, 1 the car, 2 sprigs, 4 her. root: first node, off: added to node numbers, base: added to triangle or sprig numbers
struct Sprig { p: vec3f, s: f32, q0: u32, q1: u32, id: u32, colour: u32, bend: u32, seed: u32, num: u32, pad: u32 };
struct S_ { inv: mat4x4f, clip: mat4x4f, world: mat4x4f, view: mat4x4f, eye: vec4f, size: vec4f, sun: vec4f, sky: vec4f, low: vec4f, cfg: vec4f, lod: vec4f, gain: vec4f, rings: array<vec4f, 4>, leafs: array<vec4f, 2>, faces: array<vec4f, 6>, more: vec4f, carA: vec4f, carB: vec4f, carC: vec4f, under: vec4f, lamp: vec4f };
@group(0) @binding(0) var<storage, read> nodes: array<Node>;
@group(0) @binding(1) var<storage, read> tris: array<Tri>;
@group(0) @binding(2) var<storage, read> places: array<Place>;
@group(0) @binding(3) var<storage, read> tops: array<Node>;
@group(0) @binding(4) var<storage, read> sprigs: array<Sprig>;
@group(0) @binding(5) var<uniform> kit: array<vec4u, 128>;
@group(0) @binding(6) var<uniform> S: S_;
const NONE = 0xffffffffu;
struct Hit { t: f32, tri: u32, place: u32, sprig: u32, back: bool };
var<private> H: Hit; var<private> O: vec3f; var<private> D: vec3f; var<private> WO: vec3f; var<private> WD: vec3f; var<private> N0: vec3f; var<private> OWN: bool; var<private> P0: u32; var<private> G0: u32; var<private> LEAST: f32; var<private> LV: u32; var<private> BODY: bool;
var<private> s1: array<u32, 32>; var<private> s2: array<u32, 32>; var<private> s3: array<u32, 20>;
fn safe(d: vec3f) -> vec3f { return 1. / select(d, vec3f(1e-9), abs(d) < vec3f(1e-9)); }
fn turnBack(q: vec4f, v: vec3f) -> vec3f { let t = 2. * cross(-q.xyz, v); return v + q.w * t + cross(-q.xyz, t); }
fn turn(q: vec4f, v: vec3f) -> vec3f { let t = 2. * cross(q.xyz, v); return v + q.w * t + cross(q.xyz, t); }
fn leaf(first: u32, n: u32) {
  for (var i = first; i < first + n; i++) {
    let T = tris[i]; let p = cross(D, T.g); let det = dot(T.e, p); if (abs(det) < 1e-16) { continue; } let k = 1. / det; let s = O - T.v; let u = dot(s, p) * k; if (u < 0. || u > 1.) { continue; }
    let q = cross(s, T.e); let v = dot(D, q) * k; if (v < 0. || u + v > 1.) { continue; } let t = dot(T.g, q) * k; if (t <= LEAST || t >= H.t) { continue; }
    if (BODY && det < 0.) { continue; }                                               // her pieces overlap at the joints: inside them there is nothing to meet
    if (OWN && t < .06 && (det < 0. || dot(normalize(cross(T.e, T.g)), N0) > .3)) { continue; }                // the very same panel, seen from its own flat triangle
    H.t = t; H.tri = i; H.place = P0; H.sprig = G0; H.back = det < 0.;
  }
}
fn walkTris(root: u32, off: u32, base: u32) {
  let inv = safe(D); var top = 0; var at = root;
  for (var step = 0; step < 300; step++) {
    let n = nodes[at]; let a0 = (n.a - O) * inv; let a1 = (n.b - O) * inv; let b0 = (n.c - O) * inv; let b1 = (n.d - O) * inv; let an = min(a0, a1); let af = max(a0, a1); let bn = min(b0, b1); let bf = max(b0, b1);
    let ta = max(max(an.x, an.y), max(an.z, 0.)); let tb = max(max(bn.x, bn.y), max(bn.z, 0.)); var L = ta <= min(min(af.x, af.y), min(af.z, H.t)); var R = tb <= min(min(bf.x, bf.y), min(bf.z, H.t));
    if (L && n.nl > 0u) { leaf(base + n.l, n.nl); L = false; } if (R && n.nr > 0u) { if (tb < H.t) { leaf(base + n.r, n.nr); } R = false; }
    if (L && R) { let near = ta <= tb; if (top < 32) { s1[top] = select(n.l, n.r, near) + off; top++; } at = select(n.r, n.l, near) + off; }
    else if (L) { at = n.l + off; } else if (R) { at = n.r + off; } else { if (top == 0) { return; } top--; at = s1[top]; }
  }
}
fn quat(I: Sprig) -> vec4f { return normalize(vec4f(unpack2x16snorm(I.q0), unpack2x16snorm(I.q1))); }
fn oneSprig(i: u32) {
  let I = sprigs[i]; let q = quat(I); O = turnBack(q, WO - I.p) / I.s; D = turnBack(q, WD) / I.s; G0 = i;
  let k = kit[I.id & 255u]; let far = distance(I.p, S.eye.xyz); let lv = max(LV, select(select(2u, 1u, far < S.lod.y), 0u, far < S.lod.x)); walkTris(k[lv], 0u, 0u);
}
fn walkSprigs(root: u32, base: u32) {
  let inv = safe(WD); let o = WO; var top = 0; var at = root;
  for (var step = 0; step < 400; step++) {
    let n = nodes[at]; let a0 = (n.a - o) * inv; let a1 = (n.b - o) * inv; let b0 = (n.c - o) * inv; let b1 = (n.d - o) * inv; let an = min(a0, a1); let af = max(a0, a1); let bn = min(b0, b1); let bf = max(b0, b1);
    let ta = max(max(an.x, an.y), max(an.z, 0.)); let tb = max(max(bn.x, bn.y), max(bn.z, 0.)); var L = ta <= min(min(af.x, af.y), min(af.z, H.t)); var R = tb <= min(min(bf.x, bf.y), min(bf.z, H.t));
    if (L && R && n.nl > 0u && n.nr > 0u && tb < ta) { oneSprig(base + n.r); R = false; L = ta < H.t; }
    if (L && n.nl > 0u) { oneSprig(base + n.l); L = false; } if (R && n.nr > 0u) { if (tb < H.t) { oneSprig(base + n.r); } R = false; }
    if (L && R) { let near = ta <= tb; if (top < 32) { s2[top] = select(n.l, n.r, near) + root; top++; } at = select(n.r, n.l, near) + root; }
    else if (L) { at = n.l + root; } else if (R) { at = n.r + root; } else { if (top == 0) { return; } top--; at = s2[top]; }
  }
}
var<private> SKIP: u32; var<private> NW: vec3f; var<private> LEAFMIN: f32; var<private> BODYMIN: f32 = .015;       // BODYMIN: her pieces are stiff, her skin is not: from her own skin the closest few centimetres do not count
fn onePlace(i: u32) {
  let p = places[i]; if ((p.kind & SKIP) != 0u) { return; } P0 = i; OWN = false; BODY = p.kind == 4u; G0 = NONE;
  if (p.kind == 2u) { LEAST = LEAFMIN; walkSprigs(p.root, p.base); return; }
  OWN = p.kind == 1u; LEAST = select(1e-4, BODYMIN, BODY); O = vec3f(dot(p.x, vec4f(WO, 1.)), dot(p.y, vec4f(WO, 1.)), dot(p.z, vec4f(WO, 1.))); D = vec3f(dot(p.x.xyz, WD), dot(p.y.xyz, WD), dot(p.z.xyz, WD)); if (OWN) { N0 = vec3f(dot(p.x.xyz, NW), dot(p.y.xyz, NW), dot(p.z.xyz, NW)); }
  walkTris(p.root, p.off, p.base);
}
// Nearest thing on the way. n0: direction of the surface the ray leaves. leafMin: closer leaves do not count (a leaf must not meet its own simpler copy). skip: kinds to leave out. level: coarsest allowed shape of the sprigs, 0 fine to 2 coarse
fn nearest(o: vec3f, d: vec3f, far: f32, n0: vec3f, leafMin: f32, skip: u32, level: u32) -> bool {
  H = Hit(far, NONE, NONE, NONE, false); WO = o; WD = d; NW = n0; LEAFMIN = leafMin; SKIP = skip; LV = level; let inv = safe(d); var top = 0; var at = 0u;
  for (var step = 0; step < 200; step++) {
    let n = tops[at]; let a0 = (n.a - o) * inv; let a1 = (n.b - o) * inv; let b0 = (n.c - o) * inv; let b1 = (n.d - o) * inv; let an = min(a0, a1); let af = max(a0, a1); let bn = min(b0, b1); let bf = max(b0, b1);
    let ta = max(max(an.x, an.y), max(an.z, 0.)); let tb = max(max(bn.x, bn.y), max(bn.z, 0.)); var L = ta <= min(min(af.x, af.y), min(af.z, H.t)); var R = tb <= min(min(bf.x, bf.y), min(bf.z, H.t));
    if (L && R && n.nl > 0u && n.nr > 0u && tb < ta) { onePlace(n.r); R = false; L = ta < H.t; }
    if (L && n.nl > 0u) { onePlace(n.l); L = false; } if (R && n.nr > 0u) { if (tb < H.t) { onePlace(n.r); } R = false; }
    if (L && R) { let near = ta <= tb; if (top < 20) { s3[top] = select(n.l, n.r, near); top++; } at = select(n.r, n.l, near); }
    else if (L) { at = n.l; } else if (R) { at = n.r; } else { if (top == 0) { break; } top--; at = s3[top]; }
  }
  return H.tri != NONE;
}
fn hitNormal() -> vec3f {                                                             // turned towards the ray
  let T = tris[H.tri]; let n = normalize(cross(T.e, T.g)); var w: vec3f; if (H.sprig != NONE) { w = turn(quat(sprigs[H.sprig]), n); } else { let p = places[H.place]; w = normalize(n.x * p.x.xyz + n.y * p.y.xyz + n.z * p.z.xyz); } return select(w, -w, H.back);
}
fn unpackC(c: u32) -> vec3f { let v = unpack4x8unorm(c).rgb; return v * v; }
`;
// What a leaf or petal sends back (R) and lets through (T). A shorter copy of paint() in src/plants/field.js
export const LEAFCOLOUR = /* wgsl */`
struct Leaf { R: vec3f, T: vec3f, ao: f32 };
fn leafColour() -> Leaf {
  let I = sprigs[H.sprig]; let c = tris[H.tri].c; let kind = c & 255u; let rnd = f32((c >> 8u) & 255u) / 255.; let seed = f32(I.seed & 0xffffu) / 65535.; let root = unpack4x8unorm(I.colour); let C = root.rgb * root.rgb; let sp = kit[I.id & 255u].w; let boug = sp == 0u;
  let h1 = fract(rnd * 17.31 + seed * 7.7); let h2 = fract(rnd * 43.7 + seed * 3.1); let h3 = fract(rnd * 91.7 + seed * 13.3); let tip = smoothstep(.25, 1., f32(c >> 24u) / 255.) * .75 + .25; let old = root.a;
  let tr = array<vec3f, 5>(vec3f(.80, .70, 1.0), vec3f(.95, 1.45, .28), vec3f(.84, .66, .20), vec3f(.40, .28, .20), vec3f(.62, 1.05, .30))[min(sp, 4u)]; var o: Leaf; o.ao = f32((c >> 16u) & 255u) / 255. * f32((I.id >> 8u) & 255u) / 255.;
  if (kind == 1u) { var g = mix(vec3f(.040, .062, .015), vec3f(.120, .145, .028), h1 * h1); g = mix(g, vec3f(.30, .235, .030), smoothstep(.76, .97, h2 + old * .30) * tip * .85); g = mix(g, vec3f(.36, .105, .022), smoothstep(.90, .985, h3 + old * .16) * tip * .9); o.R = g; o.T = g * vec3f(1.9, 2.5, .40); return o; }
  if (kind == 2u) { o.R = vec3f(.80, .72, .50); o.T = o.R * .3; return o; } if (kind == 3u) { o.R = mix(vec3f(.105, .085, .055), vec3f(.13, .105, .080), h1); o.T = vec3f(0.); return o; }
  if (kind == 4u) { o.R = select(vec3f(.40, .08, .10), vec3f(.42, .36, .07), sp == 2u); o.T = o.R * .25; return o; } if (kind == 5u) { o.R = mix(vec3f(.36, .20, .10), vec3f(.50, .33, .20), h1); o.T = o.R * .4; return o; }
  var own = C * ((h1 - .5) * .42 + 1.); own += select(C * vec3f((h2 - .5) * .5, (h2 - .5) * .16, 0.), C.r * vec3f(.02, .012, (h2 - .42) * .20), boug); let fade = clamp(smoothstep(.93, .97, h3) * .6 + old * h2 * .8, 0., .85) * select(.25, 1., boug || sp == 1u); own = mix(own, mix(select(vec3f(.42, .34, .05), vec3f(.62, .22, .33), boug), C, .35), fade); o.R = max(own, vec3f(0.)); o.T = o.R * tr; return o;
}`;
// Light on what a ray meets. Bindings of group 1
export const LIGHT = /* wgsl */`${CONST}${sunTap}${leafTap}${skyAt}${LOOK}
@group(1) @binding(0) var smp: sampler; @group(1) @binding(1) var sunMap: texture_depth_2d_array; @group(1) @binding(2) var tintMap: texture_2d_array<f32>; @group(1) @binding(3) var endsMap: texture_2d_array<f32>; @group(1) @binding(4) var skyMap: texture_2d<f32>;
@group(1) @binding(5) var depth: texture_depth_2d; @group(1) @binding(6) var normals: texture_2d<f32>; @group(1) @binding(7) var before: texture_2d<f32>; @group(1) @binding(8) var raw: texture_cube<f32>; @group(1) @binding(9) var soft: texture_cube<f32>;
${LEAFCOLOUR}
fn metres(d: f32) -> f32 { return S.size.z * S.size.w / (S.size.w - d * (S.size.w - S.size.z)); }
fn openOct(e: vec2f) -> vec3f { var n = vec3f(e, 1. - abs(e.x) - abs(e.y)); let k = max(-n.z, 0.); return normalize(vec3f(n.xy + select(vec2f(k), vec2f(-k), n.xy >= vec2f(0.)), n.z)); }
fn placeAt(p: vec2i, d: f32) -> vec3f { let q = S.inv * vec4f((vec2f(p) + .5) / S.size.xy * vec2f(2., -2.) + vec2f(-1., 1.), d, 1.); return q.xyz / q.w; }
fn sunAt(q: vec3f) -> vec3f { let s = sunTap(sunMap, q, S.rings[0], S.rings[1], S.rings[2], S.rings[3]); if (s <= 0.) { return vec3f(0.); } return s * leafTap(tintMap, endsMap, q, S.leafs[0], S.leafs[1]); }
fn cube(d: vec3f, lod: f32) -> vec4f { return textureSampleLevel(raw, smp, vec3f(-d.x, d.yz), lod); }
fn blur(d: vec3f, level: f32) -> vec3f { return textureSampleLevel(soft, smp, vec3f(-d.x, d.yz), level).rgb; }
fn skyLight(n: vec3f) -> vec3f { return mix(S.low.rgb, S.sky.rgb, smoothstep(-.7, 1., n.y)); }                  // rough guess for places nothing else knows, radiance
// the light of the last sub-picture, when the camera sees this very spot
fn seen(q: vec3f, slack: f32) -> vec4f {
  if (S.cfg.x < .5) { return vec4f(0.); } let c = S.clip * vec4f(q, 1.); if (c.w < .12 || max(abs(c.x), abs(c.y)) > c.w * .996) { return vec4f(0.); } let p = vec2i(vec2f(c.x / c.w * .5 + .5, .5 - c.y / c.w * .5) * S.size.xy); let z = metres(textureLoad(depth, p, 0)); if (abs(z - c.w) > slack + .008 * c.w) { return vec4f(0.); }
  let l = textureLoad(before, p, 0).rgb; if (any(l != l)) { return vec4f(0.); } return vec4f(l, 1.);
}
// own reckoning: what the thing sends towards the ray. q: place, n: its side that looks at the ray
fn ownLight(q: vec3f, n: vec3f) -> vec3f {
  let nl = dot(n, sunL);
  if (H.sprig != NONE) { let l = leafColour(); let sun = S.sun.rgb * sunAt(q + sunL * .02); return (sun * (l.R * max(nl, 0.) + l.T * (max(-nl, 0.) * .92 + .05)) / 3.14159265) + (l.R + .8 * l.T) * skyLight(n) * S.gain.z * (.25 + .75 * l.ao); }
  let P = places[H.place]; let a = unpackC(tris[H.tri].c) * P.tint.rgb; var l = a * skyLight(n) * S.gain.w; if (nl > 0.) { l += a * S.sun.rgb * sunAt(q + n * .03) * nl / 3.14159265; } return l;
}
fn skyIn(d: vec3f, lod: f32) -> vec3f { return skyAt(skyMap, smp, d, lod); }
`;
// ---- light that falls on every surface
export const GATHER = RAYS + LIGHT + /* wgsl */`
struct Tile { at: vec2u, size: vec2u };
@group(2) @binding(0) var<uniform> tile: Tile; @group(2) @binding(1) var out_: texture_storage_2d<rgba16float, write>; @group(2) @binding(2) var glance_: texture_storage_2d<rgba16float, write>;
// two numbers per ray. Neighbours lie on a winding line (Hilbert) and take their numbers one after the other from the same even row (R2), so the rays of a pixel, of its neighbours and of all sub-pictures fill the half dome without clumps
fn winding(q: vec2u) -> u32 { var x = q.x & 63u; var y = q.y & 63u; var d = 0u; for (var s = 32u; s > 0u; s >>= 1u) { let rx = select(0u, 1u, (x & s) > 0u); let ry = select(0u, 1u, (y & s) > 0u); d += s * s * ((3u * rx) ^ ry); if (ry == 0u) { if (rx == 1u) { x = 63u - x; y = 63u - y; } let t = x; x = y; y = t; } } return d; }
fn two(p: vec2u, i: u32) -> vec2f { let k = winding(p) * 8u + (i & 7u) + (i >> 3u) * 32768u; return vec2f(vec2u(k * 3242174889u, k * 2447445414u)) / 4294967296.; }
// only pixels that send a ray are visited: of every 2, 4 or 8 (1 << b) pixels one for dull light (tile.at.x 0) and one for the dull mirror (1), spread like a net that moves with every sub-picture. 2 x 16 of them are a square on the screen when b is 3
@compute @workgroup_size(2, 16) fn main(@builtin(global_invocation_id) id: vec3u) {
  let count = u32(S.eye.w); let b = u32(S.cfg.w); let m_ = (1u << b) - 1u; let shiny = tile.at.x == 1u; if (id.y >= tile.size.y) { return; } let row = id.y + tile.at.y; let p = vec2i(vec2u((id.x << b) + ((select(0u, (m_ + 1u) >> 1u, shiny) - b * row - count) & m_), row)); if (any(vec2f(p) >= S.size.xy)) { return; }
  let dz = textureLoad(depth, p, 0); let z = metres(dz); if (dz >= 1. || z > S.lod.w) { return; }
  let q = placeAt(p, dz); let n = normalize((S.world * vec4f(openOct(textureLoad(normals, p, 0).xy), 0.)).xyz); let u = min(two(vec2u(p), count >> b), vec2f(.999999));
  let a = select(vec3f(0., 1., 0.), vec3f(1., 0., 0.), abs(n.y) > .9); let x = normalize(cross(a, n)); let y = cross(n, x); let r = sqrt(u.x); let f = u.y * 6.2831853; var d = normalize(x * (cos(f) * r) + y * (sin(f) * r) + n * sqrt(max(1. - u.x, 1e-4)));
  if (shiny) { let v = normalize(q - S.eye.xyz); let a2 = S.more.w * S.more.w; let ch = sqrt((1. - u.x) / (1. + (a2 - 1.) * u.x)); let sh = sqrt(max(1. - ch * ch, 0.)); d = reflect(v, x * (cos(f) * sh) + y * (sin(f) * sh) + n * ch); let up = dot(d, n); if (up < .02) { d = normalize(d + n * (.04 - 2. * min(up, 0.))); } }
  let ground = n.y > .93; var L: vec3f; var free = 0.; let from_ = q + n * (.002 + .0007 * z); if (!ground) { BODYMIN = S.under.z; }
  if (nearest(from_, d, S.lod.z, n, select(.03 + .001 * z, .004, ground), 0u, 2u)) {
    let at = from_ + d * H.t; let m = hitNormal(); let sprig = H.sprig != NONE; var s = vec4f(0.); if (!sprig || shiny) { s = seen(at, .05); }      // leaves are reckoned, not looked up: their light is raised for the eye (leaf in index.js) and would grow without end
    if (s.w > 0.) { L = s.rgb; } else if (places[H.place].kind == 1u) { L = carLight(at, m); } else { L = ownLight(at, m); }
    if (sprig && ground) { L *= mix(.2, 1., smoothstep(.02, .35, H.t)); }              // a single petal on the road must not look like a lamp
    L = min(L, vec3f(S.more.x)) * S.gain.y; let grey = dot(L, vec3f(.2126, .7152, .0722)); L = mix(L, vec3f(grey), S.more.y);
  } else { free = 1.; L = select(S.sky.rgb * S.gain.x, skyIn(d, 5.), shiny); if (S.cfg.y > .5) { let c = cube(from_ + d * 90. - S.faces[0].xyz, 5.); if (c.a > 60. && c.a < 4e3) { L = min(c.rgb, vec3f(S.more.x)); } } if (d.y < -.02) { L = S.low.rgb; free = 0.; } }
  if (shiny) { textureStore(glance_, p, vec4f(L, free)); } else { textureStore(out_, p, vec4f(L * 3.14159265, free)); }
}
// the car as others see it: base colour from its triangles (fill: how open the spot is)
fn carLight(q: vec3f, n: vec3f) -> vec3f { let T = tris[H.tri]; let k = T.c >> 24u; let a = unpackC(T.c); if (k == ${KIND.red}u) { return a * S.lamp.x; } if (k == ${KIND.white}u) { return a * S.lamp.y; } let nl = dot(n, sunL); var l = (a + .03) * skyLight(n) * f32(T.f >> 24u) / 255.; if (nl > 0.) { l += a * S.sun.rgb * sunAt(q + n * .02) * nl / 3.14159265; } return l; }
`;
// ---- the pixels between the rays: light of the neighbours on the same surface. Only pixels that had a ray are read. alpha -2: sky or too far, -1: nothing found
export const CALM = /* wgsl */`
struct C { size: vec4f, k: vec4f, proj: vec4f, net: vec4u };                          // k: tight, soft, farthest metre, 0. net: b as in GATHER, count, turn of the wanted ray, radius
@group(0) @binding(0) var<uniform> U: C; @group(0) @binding(1) var from_: texture_2d<f32>; @group(0) @binding(2) var depth: texture_depth_2d; @group(0) @binding(3) var normals: texture_2d<f32>; @group(0) @binding(4) var to_: texture_storage_2d<rgba16float, write>;
fn metres(d: f32) -> f32 { return U.size.z * U.size.w / (U.size.w - d * (U.size.w - U.size.z)); }
fn openOct(e: vec2f) -> vec3f { var n = vec3f(e, 1. - abs(e.x) - abs(e.y)); let k = max(-n.z, 0.); return normalize(vec3f(n.xy + select(vec2f(k), vec2f(-k), n.xy >= vec2f(0.)), n.z)); }
fn place(p: vec2i, z: f32) -> vec3f { let c = (vec2f(p) + .5) / U.size.xy * vec2f(2., -2.) + vec2f(-1., 1.); return vec3f((c + U.proj.zw) / U.proj.xy * z, -z); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let p = vec2i(id.xy); let top = vec2i(U.size.xy) - 1; if (any(p > top)) { return; } let dz = textureLoad(depth, p, 0); let z = metres(dz); if (dz >= 1. || z > U.k.z) { textureStore(to_, p, vec4f(0., 0., 0., -2.)); return; }
  let n = openOct(textureLoad(normals, p, 0).xy); let P = place(p, z); let R = i32(U.net.w); var sum = vec4f(0.); var w = 0.; let tight = 1. / (.003 + U.k.x * z); let m_ = (1 << U.net.x) - 1;
  for (var y = -R; y <= R; y++) { for (var x = -R + ((i32(U.net.z) - (p.x - R + i32(U.net.x) * (p.y + y) + i32(U.net.y))) & m_); x <= R; x += m_ + 1) {
    let q = p + vec2i(x, y); if (any(q < vec2i(0)) || any(q > top)) { continue; } let dq = textureLoad(depth, q, 0); let zq = metres(dq); if (dq >= 1. || zq > U.k.z) { continue; } let s = textureLoad(from_, q, 0); let m = openOct(textureLoad(normals, q, 0).xy); let k = exp(-f32(x * x + y * y) * U.k.y - abs(dot(place(q, zq) - P, n)) * tight) * pow(max(dot(n, m), 0.), 12.) + 1e-6; sum += s * k; w += k;
  } }
  textureStore(to_, p, select(vec4f(0., 0., 0., -1.), max(sum / max(w, 1e-9), vec4f(0.)), w > 0.));
}`;
// ---- the mirror in paint, glass and polished metal of the car. Pixels, directions and the picture it writes into belong to src/paint/rays.js
export const MIRROR = RAYS + LIGHT + /* wgsl */`
struct Rect { at: vec2i, to: vec2i };
@group(2) @binding(0) var<uniform> rect: Rect; @group(2) @binding(1) var gloss: texture_2d<f32>; @group(2) @binding(2) var out_: texture_storage_2d<rgba16float, write>; @group(2) @binding(3) var shade: texture_2d<f32>;
const TEXEL = 2. / 2048.;
fn away(p: vec3f, d: vec3f, lod: f32) -> vec4f {                                     // nothing on the way: the far world from the cube, else the sky
  let w = p + d * 200. - S.faces[0].xyz; let c = cube(w, lod); if (c.a > 1e4) { return vec4f(cube(d, lod).rgb, 1e4); } if (c.a > 45.) { return vec4f(c.rgb, c.a); }
  let e = cube(d, lod); if (e.a > 45.) { return vec4f(e.rgb, e.a); } if (d.y > 0.) { return vec4f(skyIn(d, max(lod - 1., 0.)), 1e4); } return vec4f(S.low.rgb, 100.);
}
fn march(p: vec3f, d: vec3f, lod: f32) -> vec3f {                                     // the second bounce looks only into the cube
  let c = S.faces[0].xyz; var a = .06; var b = .06; var hit = false; for (var i = 0; i < 24; i++) { b = a * 1.36 + .03; let w = p + d * b - c; let r = length(w); let s = cube(w, 1.6).a; if (s < r && r - s < .5 + (b - a) * 1.6) { hit = true; break; } a = b; if (b > 200.) { break; } } return cube(p + d * b - c, lod).rgb;
}
fn underCar(q: vec3f) -> f32 { let c = vec3f(dot(S.carA, vec4f(q, 1.)), dot(S.carB, vec4f(q, 1.)), dot(S.carC, vec4f(q, 1.))); let uv = c.xz * S.under.xy + .5; if (any(uv <= vec2f(0.)) || any(uv >= vec2f(1.))) { return 1.; } let e = min(uv, 1. - uv); return mix(1., textureSampleLevel(shade, smp, uv, 0.).r, smoothstep(0., .08, min(e.x, e.y)) * (1. - smoothstep(.1, .5, abs(c.y)))); }
fn met(p: vec3f, d: vec3f, spread: f32) -> vec3f {
  let T = tris[H.tri]; let q = p + d * H.t; let n = hitNormal(); let own = places[H.place].kind == 1u; let nl = dot(n, sunL);
  if (!own) {
    let sprig = H.sprig != NONE; var c = S.faces[cubeFace(q - S.faces[0].xyz)].xyz; let v = q - c; let r = length(v); let lod = clamp(log2(max(spread * H.t / r, 1e-6) / TEXEL) - .6, 0., 8.); let s = cube(v, lod); let near = abs(s.a - r); let wide = .05 + .012 * r + exp2(lod) * TEXEL * r;
    let same = (1. - smoothstep(wide, wide * 2., near)) * S.cfg.y * S.lamp.w; if (same > .99) { return s.rgb; }
    let e = seen(q, .06); var l = e.rgb; if (e.w <= 0.) { l = ownLight(q, n) * underCar(q); } return mix(l, s.rgb, same);
  }
  let kind = T.c >> 24u; if (kind == ${KIND.red}u) { return unpackC(T.c) * S.lamp.x; } if (kind == ${KIND.white}u) { return unpackC(T.c) * S.lamp.y; }
  let a = unpackC(T.c); let free = f32(T.f >> 24u) / 255.; let r = reflect(d, n); let f0 = .045 + .955 * pow(1. - abs(dot(d, n)), 5.); let sun = select(vec3f(0.), sunAt(q + n * .02), nl > 0.) * max(nl, 0.);
  if (kind == ${KIND.paint}u) { return a * (blur(r, 2.3) * free + S.sun.rgb * sun * .32) + march(q, r, 2.) * (f0 * .92 + .08) * free; }
  if (kind == ${KIND.glass}u) { return march(q, r, 2.) * f0 + vec3f(.004); } if (kind == ${KIND.chrome}u) { return a * blur(r, 1.) * free; }
  return a * (blur(n, 5.) * free + S.sun.rgb * sun / 3.14159) + blur(r, 2.) * f0 * free * .4;
}
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let p = vec2i(id.xy) + rect.at; if (any(p >= rect.to)) { return; } let g = textureLoad(gloss, p, 0); if (g.w <= 0.) { textureStore(out_, p, vec4f(0.)); return; }
  let e = S.inv * vec4f((vec2f(p) + .5) / S.size.xy * vec2f(2., -2.) + vec2f(-1., 1.), .5, 1.); let d = normalize(e.xyz / e.w - S.eye.xyz); let q = S.eye.xyz + d * g.w; let n = openOct(g.xy); let r = reflect(d, n); let spread = g.z; var c: vec4f;
  if (nearest(q + n * .0015, r, S.more.z, n, .004, 0u, 0u)) { c = vec4f(met(q, r, spread), H.t); } else { c = away(q, r, clamp(log2(spread / TEXEL) - .6, 0., 8.)); }
  textureStore(out_, p, vec4f(min(c.rgb, vec3f(6e3)), max(c.a, .001)));
}`;
