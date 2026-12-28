// Everything after the smoothing, in plain WGSL: metering, motion blur, lens focus, glow, local exposure, the final picture.
// WGSL wants one "let" per value. many() allows "let a = 1., b = 2.;" and writes it out.
const many = code => { let out = '', i = 0; const re = /\b(let|var) /g; for (let m; (m = re.exec(code));) {
  let j = re.lastIndex, depth = 0, from = j; const parts = []; for (; j < code.length; j++) { const c = code[j]; if ('([{'.includes(c)) depth++; else if (')]}'.includes(c)) { if (!depth) break; depth--; } else if (!depth && c === ';') break; else if (!depth && c === ',' && /^\s*\w+\s*(:\s*[\w<>, ]+?)?=[^=]/.test(code.slice(j + 1, j + 60))) { parts.push(code.slice(from, j)); from = j + 1; } }
  if (parts.length) { parts.push(code.slice(from, j)); out += code.slice(i, m.index) + parts.map(p => m[1] + ' ' + p.trim()).join('; '); i = j; } re.lastIndex = from; } return out + code.slice(i); };
export const N_BINS = 64, GRID = [64, 36, 16];
export const FRAME_FLOATS = 64;
const FRAME = /* wgsl */`
struct Frame {
  size: vec2f, inv: vec2f,
  time: f32, dt: f32, count: f32, near: f32,
  far: f32, base: f32, adapt: f32, ref_: f32,
  lo: f32, hi: f32, up: f32, down: f32,
  snap: f32, hold: f32, shutter: f32, maxBlur: f32,
  bloom: f32, vignette: f32, fringe: f32, grain: f32,
  high: f32, low: f32, detail: f32, mid: f32,
  sun: vec2f, sunOn: f32, star: f32,
  focus: f32, lens: f32, maxFocus: f32, film: f32,
  lutLo: f32, lutRange: f32, fade: f32, veil: f32,
  tone: vec4f,
  sunColor: vec4f,
  spare: vec4f, spare2: vec4f, spare3: vec4f, spare4: vec4f,
};
struct Expo { ev: f32, want: f32, seen: f32, have: f32, mul: f32, sun: f32, a: f32, b: f32 };
fn luma(c: vec3f) -> f32 { return dot(c, vec3f(.2126, .7152, .0722)); }
fn ign(p: vec2f) -> f32 { return fract(52.9829189 * fract(dot(p, vec2f(.06711056, .00583715)))); }
fn hash(p: vec3u) -> vec3f { var v = p * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> vec3u(16u); v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return vec3f(v >> vec3u(8u)) / 16777216.; }
`;
const DIST = /* wgsl */`fn dist(d: f32) -> f32 { return F.near * F.far / (F.far - d * (F.far - F.near)); }\n`;

// 1. How much light falls on what we look at. Every 8th pixel, 64 steps of a quarter stop, the middle counts more. The darkest 30 % and brightest 5 % are left out.
export const meter = many(FRAME + /* wgsl */`
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var color: texture_2d<f32>;
@group(0) @binding(2) var depth: texture_depth_2d;
@group(0) @binding(3) var<storage, read_write> hist: array<atomic<u32>, 64>;
@group(0) @binding(4) var<storage, read_write> E: Expo;
@group(0) @binding(5) var one: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn gather(@builtin(global_invocation_id) id: vec3u) {
  let k = u32(F.count); let p = vec2i(id.xy * 8u + vec2u((k * 5u) & 7u, (k * 3u) & 7u)); let s = vec2i(textureDimensions(color)); if (p.x >= s.x || p.y >= s.y) { return; }
  if (textureLoad(depth, p, 0) >= 1.) { return; }
  let e = textureLoad(color, p, 0).a; if (!(e > -16.) || e > 12.) { return; }
  let d = (vec2f(p) + .5) / vec2f(s) - vec2f(.5, .55), w = 1. + 7. * exp(-dot(d, d) * 7.);
  atomicAdd(&hist[u32(clamp((e + 10.) * 4., 0., 63.))], u32(w * 4.));
}
@compute @workgroup_size(1) fn settle() {
  var h: array<f32, 64>; var sum = 0.; for (var i = 0; i < 64; i++) { h[i] = f32(atomicExchange(&hist[i], 0u)); sum += h[i]; }
  if (sum > 400.) {
    var a = sum * .30, b = sum * .95, at = 0., s = 0., n = 0.;
    for (var i = 0; i < 64; i++) { let x = max(0., min(at + h[i], b) - max(at, a)); s += x * ((f32(i) + .5) / 4. - 10.); n += x; at += h[i]; }
    E.seen = s / max(n, 1e-3); E.want = clamp(F.adapt * (F.ref_ - E.seen), F.lo, F.hi);
  } else if (E.have < .5) { E.want = 0.; }
  if (F.hold > .5) { E.want = F.tone.w; }
  if (F.snap > .5 || F.hold > .5 || E.have < .5) { E.ev = E.want; if (sum > 400.) { E.have = 1.; } }
  else { let d = E.want - E.ev, soft = d * (1. - exp(-F.dt * 5.)); E.ev += clamp(soft, -F.up * F.dt, F.down * F.dt); }   // up = towards bright places, the picture gets darker
  E.mul = F.base * exp2(E.ev); textureStore(one, vec2i(0), vec4f(E.mul, 0., 0., 1.));
}`);

// 2. Motion blur after McGuire and Guertin: the strongest motion of each tile spreads over its neighbours, so moving edges go soft on both sides.
export const TILE = 40;
export const blur = many(FRAME + DIST0() + /* wgsl */`
@group(0) @binding(1) var color: texture_2d<f32>;
@group(0) @binding(2) var depth: texture_depth_2d;
@group(0) @binding(3) var motion: texture_2d<f32>;
@group(0) @binding(4) var tileIn: texture_2d<f32>;
@group(0) @binding(5) var tileOut: texture_storage_2d<rgba16float, write>;
@group(0) @binding(6) var smp: sampler;
// While playing the picture inside is smaller than the screen (pace.js): motion and depth have the inner size, colour the size of the screen. Read at the same numbers, the blur came from the wrong place and ended in a hard edge
fn inner(p: vec2i) -> vec2i { return vec2i((vec2f(p) + .5) * vec2f(textureDimensions(motion)) * F.inv); }
fn vel(p: vec2i) -> vec2f { let v = textureLoad(motion, inner(p), 0).xy * vec2f(.25, -.25) * F.size * F.shutter; let l = length(v); return v * min(1., F.maxBlur / max(l, 1e-4)); }   // half the smear in pixels
@compute @workgroup_size(4, 4) fn tiles(@builtin(global_invocation_id) id: vec3u) {
  let s = vec2i(textureDimensions(color)), o = vec2i(id.xy) * ${TILE}; var best = vec2f(0.), m = -1., low = 1e9;
  for (var y = 1; y < ${TILE}; y += 4) { for (var x = 1; x < ${TILE}; x += 4) { let p = min(o + vec2i(x, y), s - 1), v = vel(p), l = dot(v, v); if (l > m) { m = l; best = v; } low = min(low, l); } }
  textureStore(tileOut, vec2i(id.xy), vec4f(best, sqrt(low), 0.));
}
@compute @workgroup_size(4, 4) fn spread(@builtin(global_invocation_id) id: vec3u) {
  let s = vec2i(textureDimensions(tileIn)), c = vec2i(id.xy); var best = vec2f(0.), m = -1., low = 1e9;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let q = c + vec2i(x, y); if (q.x < 0 || q.y < 0 || q.x >= s.x || q.y >= s.y) { continue; }
    let t = textureLoad(tileIn, q, 0), l = dot(t.xy, t.xy); low = min(low, t.z);
    if (x != 0 && y != 0 && dot(t.xy, vec2f(vec2i(-x, -y))) == 0.) { continue; }
    if (l > m) { m = l; best = t.xy; } } }
  textureStore(tileOut, c, vec4f(best, low, 0.));
}
fn covers(d: f32, v: f32) -> f32 { return 1. - smoothstep(v - .5, v + .5, d); }                              // an open shutter counts every moment the same, so no soft falloff
@compute @workgroup_size(8, 8) fn smear(@builtin(global_invocation_id) id: vec3u) {
  let s = vec2i(textureDimensions(color)), p = vec2i(id.xy); if (p.x >= s.x || p.y >= s.y) { return; }
  let c = textureLoad(color, p, 0), shift = 5.588238 * f32(u32(F.count) & 63u), n = ign(vec2f(p) + shift), n2 = ign(vec2f(p.yx) + 47. + shift);
  let tp = clamp((p + vec2i((vec2f(n, n2) - .5) * ${TILE / 2}.)) / ${TILE}, vec2i(0), vec2i(textureDimensions(tileIn)) - 1), t = textureLoad(tileIn, tp, 0), len = length(t.xy);
  if (len < .6) { textureStore(tileOut, p, c); return; }
  let vc = vel(p), lc = length(vc), z = dist(textureLoad(depth, inner(p), 0)), dn = t.xy / len, dc = select(dn, vc / max(lc, 1e-4), lc > .3), P = vec2f(p) + .5;
  let N = i32(clamp(ceil(len * .4), 4., 11.)), one_ = 1. / f32(N);
  // Two layers: what flies past in front of this pixel, and the pixel's own surface with what it uncovers.
  var own = c.rgb * .6, ow = .6, front = vec3f(0.), fw = 0.;
  for (var i = 0; i < N; i++) {
    let k = (f32(i) + n) * one_ * 2. - 1.;
    { let T = abs(k) * len, at = P + dn * k * len, q = clamp(vec2i(floor(at)), vec2i(0), s - 1), vs = vel(q), ls = length(vs), zs = dist(textureLoad(depth, inner(q), 0));
      let ahead = smoothstep(.01, .05, (z - zs) / min(z, zs)), a = ahead * covers(T, ls) * abs(dot(vs, dn)) / max(ls, 1e-4) * min(len / max(ls, .5), 4.), o = (1. - ahead) * covers(T, lc) * abs(dot(dc, dn)); let col = textureSampleLevel(color, smp, clamp(at, vec2f(.5), F.size - .5) * F.inv, 0.).rgb;
      front += col * a; fw += a; own += col * o; ow += o; }
    if (lc > .6) { let j = (f32(i) + n2) * one_ * 2. - 1., at = P + vc * j, q = clamp(vec2i(floor(at)), vec2i(0), s - 1), zs = dist(textureLoad(depth, inner(q), 0));
      let o = 1. - smoothstep(.01, .05, (z - zs) / min(z, zs)); own += textureSampleLevel(color, smp, clamp(at, vec2f(.5), F.size - .5) * F.inv, 0.).rgb * o * .999; ow += o; }
  }
  let alpha = min(fw * one_, 1.); textureStore(tileOut, p, vec4f(mix(own / ow, front / max(fw, 1e-4), alpha), 1.));
}`);
function DIST0() { return `@group(0) @binding(0) var<uniform> F: Frame;\n` + DIST; }

// 3. Glow of a real lens: no threshold, a few percent of the light spread wide. 13 samples down, 9 up.
export const glow = many(FRAME + /* wgsl */`
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var src: texture_2d<f32>;
@group(0) @binding(2) var wide: texture_2d<f32>;
@group(0) @binding(3) var dst: texture_storage_2d<rgba16float, write>;
@group(0) @binding(4) var smp: sampler;
@group(0) @binding(5) var<storage, read> E: Expo;
fn s(u: vec2f, o: vec2f, t: vec2f) -> vec3f { return min(textureSampleLevel(src, smp, u + o * t, 0.).rgb, vec3f(6e4)); }
fn w1(c: vec3f) -> vec4f { let w = 1. / (1. + luma(c) * E.mul * .35); return vec4f(c * w, w); }
@compute @workgroup_size(8, 8) fn first(@builtin(global_invocation_id) id: vec3u) {
  let d = vec2f(textureDimensions(dst)); if (any(vec2f(id.xy) >= d)) { return; } let u = (vec2f(id.xy) + .5) / d, t = 1. / vec2f(textureDimensions(src));
  let a = w1(s(u, vec2f(-1., -1.), t)) + w1(s(u, vec2f(1., -1.), t)) + w1(s(u, vec2f(-1., 1.), t)) + w1(s(u, vec2f(1., 1.), t));          // sparkles of one pixel must not blink
  let b = w1(s(u, vec2f(0.), t)) * .5 + (w1(s(u, vec2f(-2., 0.), t)) + w1(s(u, vec2f(2., 0.), t)) + w1(s(u, vec2f(0., -2.), t)) + w1(s(u, vec2f(0., 2.), t))) * .25 + (w1(s(u, vec2f(-2., -2.), t)) + w1(s(u, vec2f(2., -2.), t)) + w1(s(u, vec2f(-2., 2.), t)) + w1(s(u, vec2f(2., 2.), t))) * .125;
  let c = a * .5 + b; textureStore(dst, id.xy, vec4f(c.rgb / c.w, 1.));
}
@compute @workgroup_size(8, 8) fn down(@builtin(global_invocation_id) id: vec3u) {
  let d = vec2f(textureDimensions(dst)); if (any(vec2f(id.xy) >= d)) { return; } let u = (vec2f(id.xy) + .5) / d, t = 1. / vec2f(textureDimensions(src));
  let a = s(u, vec2f(-1., -1.), t) + s(u, vec2f(1., -1.), t) + s(u, vec2f(-1., 1.), t) + s(u, vec2f(1., 1.), t);
  let b = s(u, vec2f(-2., 0.), t) + s(u, vec2f(2., 0.), t) + s(u, vec2f(0., -2.), t) + s(u, vec2f(0., 2.), t), c = s(u, vec2f(-2., -2.), t) + s(u, vec2f(2., -2.), t) + s(u, vec2f(-2., 2.), t) + s(u, vec2f(2., 2.), t);
  textureStore(dst, id.xy, vec4f(s(u, vec2f(0.), t) * .125 + a * .125 + b * .0625 + c * .03125, 1.));
}
override KEEP: f32 = .4;
@compute @workgroup_size(8, 8) fn up(@builtin(global_invocation_id) id: vec3u) {
  let d = vec2f(textureDimensions(dst)); if (any(vec2f(id.xy) >= d)) { return; } let u = (vec2f(id.xy) + .5) / d, t = 1. / vec2f(textureDimensions(wide)); var c = vec3f(0.);
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { c += textureSampleLevel(wide, smp, u + vec2f(f32(x), f32(y)) * t, 0.).rgb * f32((2 - abs(x)) * (2 - abs(y))) / 16.; } }
  textureStore(dst, id.xy, vec4f(mix(c, textureLoad(src, id.xy, 0).rgb, KEEP), 1.));
}`);

// 4. Local exposure: a coarse grid of screen place and brightness holds the light of the surroundings. Bright areas are held back, black stays black.
export const grid = many(FRAME + /* wgsl */`
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var src: texture_2d<f32>;
@group(0) @binding(2) var cell: texture_3d<f32>;
@group(0) @binding(3) var cellOut: texture_storage_3d<rgba16float, write>;
@group(0) @binding(4) var flat_: texture_2d<f32>;
@group(0) @binding(5) var flatOut: texture_storage_2d<rgba16float, write>;
@group(0) @binding(6) var<storage, read> E: Expo;
@compute @workgroup_size(8, 4) fn splat(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= ${GRID[0]}u || id.y >= ${GRID[1]}u) { return; }
  let s = vec2f(textureDimensions(src)), t = s / vec2f(${GRID[0]}., ${GRID[1]}.), mid = (vec2f(id.xy) + .5) * t; var b: array<vec2f, ${GRID[2]}>; var all = vec2f(0.);
  let lo = vec2i(max(floor(mid - t), vec2f(0.))), hi = vec2i(min(ceil(mid + t), s - 1.));
  for (var y = lo.y; y <= hi.y; y += 2) { for (var x = lo.x + ((y >> 1u) & 1); x <= hi.x; x += 2) {
    let k = max(vec2f(0.), 1. - abs(vec2f(f32(x), f32(y)) + .5 - mid) / t), w = k.x * k.y; if (w <= 0.) { continue; }
    let l = clamp(log2(max(luma(textureLoad(src, vec2i(x, y), 0).rgb) * E.mul, 1e-5)), -11., 5.), z = clamp((l + 11.) / 16. * ${GRID[2]}. - .5, 0., ${GRID[2] - 1}.), i = u32(z), f = z - f32(i);
    b[i] += vec2f(l, 1.) * w * (1. - f); if (i + 1u < ${GRID[2]}u) { b[i + 1u] += vec2f(l, 1.) * w * f; } all += vec2f(l, 1.) * w; } }
  for (var i = 0u; i < ${GRID[2]}u; i++) { textureStore(cellOut, vec3u(id.xy, i), vec4f(b[i], 0., 0.)); }
  textureStore(flatOut, id.xy, vec4f(all.x / max(all.y, 1e-3), 0., 0., 0.));
}
@compute @workgroup_size(4, 4, 4) fn soften(@builtin(global_invocation_id) id: vec3u) {
  let s = vec3i(${GRID.join(', ')}), c = vec3i(id); if (any(c >= s)) { return; } var a = vec2f(0.);
  for (var z = -1; z <= 1; z++) { for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { a += textureLoad(cell, clamp(c + vec3i(x, y, z), vec3i(0), s - 1), 0).xy * f32((2 - abs(x)) * (2 - abs(y)) * (2 - abs(z))); } } }
  textureStore(cellOut, c, vec4f(a / 64., 0., 0.));
}
fn wideBlur(c: vec2i, d: vec2i) -> f32 { let s = vec2i(${GRID[0]}, ${GRID[1]}); var a = 0., n = 0.; for (var i = -9; i <= 9; i++) { let w = exp(-f32(i * i) / 40.); a += textureLoad(flat_, clamp(c + d * i, vec2i(0), s - 1), 0).x * w; n += w; } return a / n; }
@compute @workgroup_size(8, 4) fn across(@builtin(global_invocation_id) id: vec3u) { textureStore(flatOut, id.xy, vec4f(wideBlur(vec2i(id.xy), vec2i(1, 0)), 0., 0., 0.)); }
@compute @workgroup_size(8, 4) fn along(@builtin(global_invocation_id) id: vec3u) { textureStore(flatOut, id.xy, vec4f(wideBlur(vec2i(id.xy), vec2i(0, 1)), 0., 0., 0.)); }
`);

// 5. The final picture.
export const final = many(FRAME + /* wgsl */`
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var color: texture_2d<f32>;
@group(0) @binding(2) var bloom: texture_2d<f32>;
@group(0) @binding(3) var cell: texture_3d<f32>;
@group(0) @binding(4) var flat_: texture_2d<f32>;
@group(0) @binding(5) var lut: texture_3d<f32>;
@group(0) @binding(6) var smp: sampler;
@group(0) @binding(7) var<storage, read> E: Expo;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
fn look(c: vec3f) -> vec3f { let n = f32(textureDimensions(lut).x), x = clamp((log2(max(c, vec3f(1e-6))) - F.lutLo) / F.lutRange, vec3f(0.), vec3f(1.)); return textureSampleLevel(lut, smp, x * (1. - 1. / n) + .5 / n, 0.).rgb; }
fn picture(pos: vec2f) -> vec3f {
  let u = pos * F.inv, m = u - .5, r2 = dot(m * vec2f(F.size.x / F.size.y, 1.), m * vec2f(F.size.x / F.size.y, 1.));
  var c = textureLoad(color, vec2i(pos), 0).rgb;
  let k = m * r2 * F.fringe * F.inv.x * 2.; if (F.fringe > 0.) { c = vec3f(textureSampleLevel(color, smp, u + k, 0.).r, c.g, textureSampleLevel(color, smp, u - k, 0.).b); }
  c = mix(c, textureSampleLevel(bloom, smp, u, 0.).rgb, F.bloom) * E.mul;
  let l = log2(max(luma(c), 1e-5)), g = textureSampleLevel(cell, smp, vec3f(u, (clamp(l, -11., 5.) + 11.) / 16.), 0.).xy, w = textureSampleLevel(flat_, smp, u, 0.).x;
  let near_ = select(w, g.x / max(g.y, 1e-4), g.y > 1e-4), b = mix(w, near_, .4), over = b - F.mid;
  c *= exp2(over * select(F.low, F.high, over > 0.) + F.mid + (l - b) * F.detail - l);
  c *= 1. - F.vignette * smoothstep(.12, 1.05, r2);
  c *= F.fade;
  return look(c);
}
@fragment fn fs(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  var c = picture(pos.xy); let s = u32(F.count) & 1023u;
  let a = hash(vec3u(vec2u(pos.xy), s)), b = hash(vec3u(vec2u(pos.xy) + 7919u, s + 1u)), y = luma(c);
  c += (a.x + b.x - 1.) * F.grain * (.35 + 2.6 * y * (1. - y)) * vec3f(1.) + (a - b) * F.grain * .12;       // film grain: strongest in the middle tones, hardly any colour
  return vec4f(c + (vec3f(a.y, a.z, b.y) + vec3f(b.z, b.x, a.x) - 1.) / 255., 1.);                          // and always a little noise against stripes in the sky
}
@fragment fn plain(@builtin(position) pos: vec4f) -> @location(0) vec4f { return vec4f(picture(pos.xy), 1.); }
`);
