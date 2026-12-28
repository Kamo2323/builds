// The light rules in WGSL. Materials (through wgslFn in nodes.js) and the passes for air and contact shade use the very same text, so both always agree.
import { SUN_DIR } from '../shared/world.js';
import { L as LEVEL } from '../shared/level.js';
const GC = Math.cos(2.3999632).toFixed(8), GS = Math.sin(2.3999632).toFixed(8), C17 = Math.cos(1.7).toFixed(8), S17 = Math.sin(1.7).toFixed(8), C13 = Math.cos(1.3).toFixed(8), S13 = Math.sin(1.3).toFixed(8);
// nodes.js passes W.sunShade and W.leafTint into wgslFn() at static import time, before decide() sets LEVEL.one; resolve lazily when WGSLNodeBuilder parses this.code
const lazy = get => new Proxy({}, { get(_, p) { if (p === Symbol.toPrimitive || p === 'toString' || p === 'valueOf' || p === 'toJSON') return () => get(); const s = get(), v = s[p]; return typeof v === 'function' ? v.bind(s) : v; }, has(_, p) { return p in Object(get()); } });
const len = Math.hypot(...SUN_DIR), L = SUN_DIR.map(v => v / len), norm = v => { const l = Math.hypot(...v); return v.map(x => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const AXIS = { L, R: norm(cross([0, 1, 0], L)) }; AXIS.U = norm(cross(AXIS.L, AXIS.R));      // the sun looks along -L, its picture has R to the right and U up
const v = a => `vec3f(${a.map(x => x.toFixed(8)).join(', ')})`;
const FILM = typeof location !== 'undefined' && new URLSearchParams(location.search).has('film');       // the film setting: four times the pixels in every sun picture
export let SIZE = FILM ? 4096 : 2048, LEAFSIZE = SIZE; export const sized = mem => { if (!FILM) SIZE = LEAFSIZE = [2048, 1536, 1024][mem] || 1024; };                  // pixels of each sun picture, by L.mem (src/light/index.js, before anything is made). Playing, the shaders ask the picture itself how large it is
const wide = map => FILM ? '4096.' : `f32(textureDimensions(${map}).x)`, mid = map => FILM ? '2048.' : `f32(textureDimensions(${map}).x) * .5`;
export const RINGS = [3.2, 9, 26, 78, 300], BACK = 460, SPAN = 760, TAN = .00465, HAZY = TAN * (FILM ? 2.4 : 1);             // half widths in metres, metres towards the sun, whole depth, half the sun's width as a slope. HAZY: the same for solid things, wider in the film, as the bright damp air around the sun softens edges too
export const LEAF = [9, 40, 180], REACH = 64;                                             // the same for the coloured picture of the leaves
export const CONST = /* wgsl */`
const sunL = ${v(L)}; const sunR = ${v(AXIS.R)}; const sunU = ${v(AXIS.U)};
fn through(k: f32) -> f32 { return k * mix(${FILM ? '3., 3.6' : '1., 1.'}, pow(k, 8.)); }
`;                                      // the film's leaves are twice as clear (src/plants/index.js, .5): lit petals glow at the edges, what lies deeper behind them falls dark, and so does the ground below
// Sun behind solid things. c: one ring each, centre along R, U, L and half width. Every reading of the sun picture is compared with the surface's own plane at exactly that texel, so nothing has to be pushed away from anything:
// contact stays closed and flat faces never shade themselves. Edges widen with the distance to what blocks the light, as with the real sun.
const FILMSHADE = /* wgsl */`
fn sunShade(map: texture_depth_2d_array, p: vec3f, n: vec3f, c0: vec4f, c1: vec4f, c2: vec4f, c3: vec4f, c4: vec4f, noise: vec2f) -> f32 {
  let q = vec3f(dot(p, sunR), dot(p, sunU), dot(p, sunL)); var nl = dot(n, sunL); nl = select(min(nl, -.03), max(nl, .03), nl >= 0.); let slope = clamp(-vec2f(dot(n, sunR), dot(n, sunU)) / nl, vec2f(-24.), vec2f(24.));
  let lim = .955 - .10 * noise.y; let C = array<vec4f, 5>(c0, c1, c2, c3, c4); var k = 0; loop { let c = C[k]; if (max(abs(q.x - c.x), abs(q.y - c.y)) < c.w * select(lim, .98, k == 4)) { break; } k++; if (k > 4) { return 1.; } } let c = C[k];
  let texel = c.w * 2. / 4096.; let at = vec2f((q.x - c.x), -(q.y - c.y)) / texel + 2048.; let eps = .0012 + .12 * texel; let reach = max(.21, 2.4 * texel); let turn = noise.x * 6.2831853;
  var found = 0.; var high = 0.; var open = 9.;                                                              // first the middle, then the four texels around it, then a spiral outwards
  for (var i = 0; i < 14; i++) {
    let r = select(select(mix(1.2 * texel, reach, pow((f32(i) - 5. + noise.y) / 9., 1.8)), .95 * texel, i < 5), 0., i == 0); let a = turn + select(f32(i) * 2.3999632, f32(i) * 1.5707963, i < 5); let t = floor(at + vec2f(cos(a), sin(a)) * r / texel); let w = (t + .5 - at) * texel;
    let d = ${BACK}. - textureLoad(map, vec2i(t), k, 0) * ${SPAN}. + c.z - q.z - dot(vec2f(w.x, -w.y), slope); if (d <= eps) { open = min(open, r); } else if (d * ${(HAZY * 1.25).toFixed(6)} + 1.1 * texel > r) { found += 1.; high += d; }
  }
  if (found < .5) { return 1.; } let soft = max(high / found * ${HAZY}, .95 * texel); if (open > soft * 1.6 + .5 * texel) { return 0.; }
  var lit = 0.;
  for (var i = 0; i < 16; i++) {
    let r = soft * sqrt((f32(i) + noise.y) / 16.); let a = turn + 1.7 + f32(i) * 2.3999632; let t = floor(at + vec2f(cos(a), sin(a)) * r / texel); let w = (t + .5 - at) * texel;
    let d = ${BACK}. - textureLoad(map, vec2i(t), k, 0) * ${SPAN}. + c.z - q.z - dot(vec2f(w.x, -w.y), slope); lit += select(0., 1., d <= eps);
  }
  return lit / 16.;
}`;
// Playing. What stands still is in the five rings, what moves has a picture of its own in the same stack: 5 the car (with her in it), 6 her on foot. So a ring that is redrawn seldom never leaves the car's shadow behind, and the moving pictures are far sharper than a ring.
// slack: metres by which the drawn shape and the one in the ring may differ. Towers and roads change their level of detail with distance and step (src/buildings/crowd.js), a ring keeps the level of the picture it was drawn in: flat roads shaded themselves for one to six pictures until the ring came round again (M, 25 December)
// few 1: about half the readings. Seven places first (the middle, two beside it, four wide ones), and only where they disagree all fourteen. Sun and full shade are most of a picture
// m0, m1: their middle along R, U, L and half width (0: not there). M0, M1 carry a point from where the thing is now to where it was when its picture was drawn, so its shadow sticks to it exactly.
const PLAYSHADE = /* wgsl */`
fn sunShade(map: texture_depth_2d_array, p: vec3f, n: vec3f, c0: vec4f, c1: vec4f, c2: vec4f, c3: vec4f, c4: vec4f, m0: vec4f, m1: vec4f, M0: mat4x4f, M1: mat4x4f, slack: f32, few: f32, noise: vec2f) -> f32 {
  var order = array<i32, 14>(0, 1, 3, 8, 10, 11, 12, 2, 4, 5, 6, 7, 9, 13); let taps = i32(mix(16., 10., few));
  let P = vec3f(dot(p, sunR), dot(p, sunU), dot(p, sunL)); var nl = dot(n, sunL); nl = select(min(nl, -.03), max(nl, .03), nl >= 0.); let slope = clamp(-vec2f(dot(n, sunR), dot(n, sunU)) / nl, vec2f(-24.), vec2f(24.)); let wide = ${wide('map')};
  let lim = .955 - .10 * noise.y; let C = array<vec4f, 5>(c0, c1, c2, c3, c4); var ring = 0; loop { let c = C[ring]; if (max(abs(P.x - c.x), abs(P.y - c.y)) < c.w * select(lim, .98, ring == 4)) { break; } ring++; if (ring > 4) { break; } }
  let turn = noise.x * 6.2831853; var sun = 1.;
  for (var part = 0; part < 3; part++) {
    var q = P; var k = ring; var c = vec4f(0.);
    if (part == 0) { if (ring > 4) { continue; } c = C[ring]; } else {
      c = select(m0, m1, part == 2); if (c.w <= 0.) { continue; } let s = select((M0 * vec4f(p, 1.)).xyz, (M1 * vec4f(p, 1.)).xyz, part == 2); q = vec3f(dot(s, sunR), dot(s, sunU), dot(s, sunL)); k = 4 + part;
      if (max(abs(q.x - c.x), abs(q.y - c.y)) >= c.w - .24 || q.z > c.z + c.w + .5) { continue; }      // .24: the search below looks 21 cm around, never past the edge of the picture
    }
    let texel = c.w * 2. / wide; let at = vec2f((q.x - c.x), -(q.y - c.y)) / texel + wide * .5; let eps = .0012 + .12 * texel + select(0., slack, part == 0); let reach = max(.21, 2.4 * texel);
    var found = 0.; var high = 0.; var open = 9.;                                                              // first the middle, then the four texels around it, then a spiral outwards
    for (var j = 0; j < 14; j++) { if (j == 7 && few > .5 && (found < .5 || open > max(high / found * ${HAZY}, .95 * texel) * 1.6 + .5 * texel)) { break; } let i = order[j];
      let r = select(select(mix(1.2 * texel, reach, pow((f32(i) - 5. + noise.y) / 9., 1.8)), .95 * texel, i < 5), 0., i == 0); let a = turn + select(f32(i) * 2.3999632, f32(i) * 1.5707963, i < 5); let t = floor(at + vec2f(cos(a), sin(a)) * r / texel); let w = (t + .5 - at) * texel;
      let d = ${BACK}. - textureLoad(map, vec2i(t), k, 0) * ${SPAN}. + c.z - q.z - dot(vec2f(w.x, -w.y), slope); if (d <= eps) { open = min(open, r); } else if (d * ${(HAZY * 1.25).toFixed(6)} + 1.1 * texel > r) { found += 1.; high += d; }
    }
    if (found < .5) { continue; } let soft = max(high / found * ${HAZY}, .95 * texel); if (open > soft * 1.6 + .5 * texel) { return 0.; }
    var lit = 0.;
    for (var i = 0; i < taps; i++) {
      let r = soft * sqrt((f32(i) + noise.y) / f32(taps)); let a = turn + 1.7 + f32(i) * 2.3999632; let t = floor(at + vec2f(cos(a), sin(a)) * r / texel); let w = (t + .5 - at) * texel;
      let d = ${BACK}. - textureLoad(map, vec2i(t), k, 0) * ${SPAN}. + c.z - q.z - dot(vec2f(w.x, -w.y), slope); lit += select(0., 1., d <= eps);
    }
    sun *= lit / f32(taps); if (sun <= 0.) { return 0.; }
  }
  return sun;
}`;
// Mac only (LEVEL.one): zero-array angle recurrence (2 FMAs per spiral step, quarter turns for i = 1..4) and pow() skipped for i < 5
const MACSHADE = /* wgsl */`
fn sunShade(map: texture_depth_2d_array, p: vec3f, n: vec3f, c0: vec4f, c1: vec4f, c2: vec4f, c3: vec4f, c4: vec4f, m0: vec4f, m1: vec4f, M0: mat4x4f, M1: mat4x4f, slack: f32, few: f32, noise: vec2f) -> f32 {
  var order = array<i32, 14>(0, 1, 3, 8, 10, 11, 12, 2, 4, 5, 6, 7, 9, 13); let taps = i32(mix(16., 10., few));
  let P = vec3f(dot(p, sunR), dot(p, sunU), dot(p, sunL)); var nl = dot(n, sunL); nl = select(min(nl, -.03), max(nl, .03), nl >= 0.); let slope = clamp(-vec2f(dot(n, sunR), dot(n, sunU)) / nl, vec2f(-24.), vec2f(24.)); let wide = ${wide('map')};
  let lim = .955 - .10 * noise.y; let C = array<vec4f, 5>(c0, c1, c2, c3, c4); var ring = 0; loop { let c = C[ring]; if (max(abs(P.x - c.x), abs(P.y - c.y)) < c.w * select(lim, .98, ring == 4)) { break; } ring++; if (ring > 4) { break; } }
  let turn = noise.x * 6.2831853; let ct = cos(turn); let st = sin(turn); var sun = 1.;
  for (var part = 0; part < 3; part++) {
    var q = P; var k = ring; var c = vec4f(0.);
    if (part == 0) { if (ring > 4) { continue; } c = C[ring]; } else {
      c = select(m0, m1, part == 2); if (c.w <= 0.) { continue; } let s = select((M0 * vec4f(p, 1.)).xyz, (M1 * vec4f(p, 1.)).xyz, part == 2); q = vec3f(dot(s, sunR), dot(s, sunU), dot(s, sunL)); k = 4 + part;
      if (max(abs(q.x - c.x), abs(q.y - c.y)) >= c.w - .24 || q.z > c.z + c.w + .5) { continue; }      // .24: the search below looks 21 cm around, never past the edge of the picture
    }
    let texel = c.w * 2. / wide; let at = vec2f((q.x - c.x), -(q.y - c.y)) / texel + wide * .5; let eps = .0012 + .12 * texel + select(0., slack, part == 0); let reach = max(.21, 2.4 * texel);
    var found = 0.; var high = 0.; var open = 9.;                                                              // first the middle, then the four texels around it, then a spiral outwards
    for (var j = 0; j < 14; j++) { if (j == 7 && few > .5 && (found < .5 || open > max(high / found * ${HAZY}, .95 * texel) * 1.6 + .5 * texel)) { break; } let i = order[j];
      var r = 0.; var dir = vec2f(0.);
      if (i >= 5) { r = mix(1.2 * texel, reach, pow((f32(i) - 5. + noise.y) / 9., 1.8)); let a = turn + f32(i) * 2.3999632; dir = vec2f(cos(a), sin(a)); }
      else if (i > 0) { r = .95 * texel; dir = select(select(vec2f(-st, ct), vec2f(-ct, -st), i == 2), select(vec2f(st, -ct), vec2f(ct, st), i == 4), i >= 3); }
      let t = floor(at + dir * r / texel); let w = (t + .5 - at) * texel;
      let d = ${BACK}. - textureLoad(map, vec2i(t), k, 0) * ${SPAN}. + c.z - q.z - dot(vec2f(w.x, -w.y), slope); if (d <= eps) { open = min(open, r); } else if (d * ${(HAZY * 1.25).toFixed(6)} + 1.1 * texel > r) { found += 1.; high += d; }
    }
    if (found < .5) { continue; } let soft = max(high / found * ${HAZY}, .95 * texel); if (open > soft * 1.6 + .5 * texel) { return 0.; }
    var d2 = vec2f(ct * ${C17} - st * ${S17}, st * ${C17} + ct * ${S17});
    var lit = 0.;
    for (var i = 0; i < taps; i++) {
      let r = soft * sqrt((f32(i) + noise.y) / f32(taps)); let t = floor(at + d2 * r / texel); let w = (t + .5 - at) * texel;
      let d = ${BACK}. - textureLoad(map, vec2i(t), k, 0) * ${SPAN}. + c.z - q.z - dot(vec2f(w.x, -w.y), slope); lit += select(0., 1., d <= eps);
      d2 = vec2f(d2.x * ${GC} - d2.y * ${GS}, d2.x * ${GS} + d2.y * ${GC});
    }
    sun *= lit / f32(taps); if (sun <= 0.) { return 0.; }
  }
  return sun;
}`;
export const sunShade = FILM ? FILMSHADE : lazy(() => LEVEL.one && !LEVEL.film ? MACSHADE : PLAYSHADE);
// One quick look for the air: is this point in the sun?
export const sunTap = /* wgsl */`
fn sunTap(map: texture_depth_2d_array, p: vec3f, c1: vec4f, c2: vec4f, c3: vec4f, c4: vec4f) -> f32 {
  let q = vec3f(dot(p, sunR), dot(p, sunU), dot(p, sunL)); var c = c4; var k = 4; let e = abs(q.xy - c1.xy); let f = abs(q.xy - c2.xy); let g = abs(q.xy - c3.xy); let h = abs(q.xy - c4.xy);
  if (max(e.x, e.y) < c1.w * .97) { c = c1; k = 1; } else if (max(f.x, f.y) < c2.w * .97) { c = c2; k = 2; } else if (max(g.x, g.y) < c3.w * .97) { c = c3; k = 3; } else if (max(h.x, h.y) >= c4.w * .98) { return 1.; }
  let t = vec2i(floor(vec2f(q.x - c.x, -(q.y - c.y)) / (c.w * 2. / ${wide('map')}) + ${mid('map')})); return select(0., 1., ${BACK}. - textureLoad(map, t, k, 0) * ${SPAN}. + c.z - q.z < .05);
}`;
// Light that came through petals and leaves. One picture multiplies the colours of all leaves on the way, the other keeps where the first and the last leaf sit, in metres from the ring's middle.
// A surface below all leaves gets the full colour, a petal inside the plant only its share.
const LOOKS = FILM ? '6' : 'looks', TAPS = FILM ? '10' : 'taps';
const PLAYTINT = /* wgsl */`
fn leafTint(tint: texture_2d_array<f32>, ends: texture_2d_array<f32>, p: vec3f, c0: vec4f, c1: vec4f, c2: vec4f, ${FILM ? '' : 'few: f32, '}noise: vec2f) -> vec3f {
  let q = vec3f(dot(p, sunR), dot(p, sunU), dot(p, sunL)); let lim = .955 - .10 * noise.y; var c = c2; var k = 2;
  if (max(abs(q.x - c0.x), abs(q.y - c0.y)) < c0.w * lim) { c = c0; k = 0; } else if (max(abs(q.x - c1.x), abs(q.y - c1.y)) < c1.w * lim) { c = c1; k = 1; } else if (max(abs(q.x - c2.x), abs(q.y - c2.y)) >= c2.w * .98) { return vec3f(1.); }
  let texel = c.w * 2. / ${wide('ends')}; let at = vec2f(q.x - c.x, -(q.y - c.y)) / texel + ${mid('ends')}; let h = q.z - c.z; let turn = noise.x * 6.2831853; let reach = max(.055, 1.3 * texel); var mid = 0.; var n = 0.;${FILM ? '' : ' let looks = i32(mix(6., 4., few)); let taps = i32(mix(10., 6., few));'}
  for (var i = 0; i < ${LOOKS}; i++) {
    let r = reach * sqrt((f32(i) + noise.y) / ${FILM ? '6.' : 'f32(looks)'}); let a = turn + f32(i) * 2.3999632; let e = textureLoad(ends, vec2i(floor(at + vec2f(cos(a), sin(a)) * r / texel)), k, 0).xy;
    if (e.x > -${REACH}. && e.y > h + .004) { mid += max((max(-e.x, h) + e.y) * .5 - h, 0.); n += 1.; }                                 // -e.x: the lowest leaf, e.y: the highest
  }
  if (n < .5) { return vec3f(1.); }
  let soft = max(mid / n * ${TAN}, .6 * texel); var sum = vec3f(0.);
  for (var i = 0; i < ${TAPS}; i++) {
    let r = soft * sqrt((f32(i) + noise.y) / ${FILM ? '10.' : 'f32(taps)'}); let a = turn + 1.3 + f32(i) * 2.3999632; let t = vec2i(floor(at + vec2f(cos(a), sin(a)) * r / texel)); let e = textureLoad(ends, t, k, 0).xy;
    if (e.x <= -${REACH}. || e.y <= h + .004) { sum += vec3f(1.); continue; }
    sum += pow(max(textureLoad(tint, t, k, 0).rgb, vec3f(.0005)), vec3f(through(clamp((e.y - h - .004) / max(e.y + e.x, .02), 0., 1.))));
  }
  return sum / ${FILM ? '10.' : 'f32(taps)'};
}`;
const MACTINT = /* wgsl */`
fn leafTint(tint: texture_2d_array<f32>, ends: texture_2d_array<f32>, p: vec3f, c0: vec4f, c1: vec4f, c2: vec4f, few: f32, noise: vec2f) -> vec3f {
  let q = vec3f(dot(p, sunR), dot(p, sunU), dot(p, sunL)); let lim = .955 - .10 * noise.y; var c = c2; var k = 2;
  if (max(abs(q.x - c0.x), abs(q.y - c0.y)) < c0.w * lim) { c = c0; k = 0; } else if (max(abs(q.x - c1.x), abs(q.y - c1.y)) < c1.w * lim) { c = c1; k = 1; } else if (max(abs(q.x - c2.x), abs(q.y - c2.y)) >= c2.w * .98) { return vec3f(1.); }
  let texel = c.w * 2. / ${wide('ends')}; let at = vec2f(q.x - c.x, -(q.y - c.y)) / texel + ${mid('ends')}; let h = q.z - c.z; let turn = noise.x * 6.2831853; let ct = cos(turn); let st = sin(turn); let reach = max(.055, 1.3 * texel); var mid = 0.; var n = 0.; let looks = i32(mix(6., 4., few)); let taps = i32(mix(10., 6., few));
  var d1 = vec2f(ct, st);
  for (var i = 0; i < looks; i++) {
    let r = reach * sqrt((f32(i) + noise.y) / f32(looks)); let e = textureLoad(ends, vec2i(floor(at + d1 * r / texel)), k, 0).xy;
    if (e.x > -${REACH}. && e.y > h + .004) { mid += max((max(-e.x, h) + e.y) * .5 - h, 0.); n += 1.; }                                 // -e.x: the lowest leaf, e.y: the highest
    d1 = vec2f(d1.x * ${GC} - d1.y * ${GS}, d1.x * ${GS} + d1.y * ${GC});
  }
  if (n < .5) { return vec3f(1.); }
  var d2 = vec2f(ct * ${C13} - st * ${S13}, st * ${C13} + ct * ${S13});
  let soft = max(mid / n * ${TAN}, .6 * texel); var sum = vec3f(0.);
  for (var i = 0; i < taps; i++) {
    let r = soft * sqrt((f32(i) + noise.y) / f32(taps)); let t = vec2i(floor(at + d2 * r / texel)); let e = textureLoad(ends, t, k, 0).xy;
    d2 = vec2f(d2.x * ${GC} - d2.y * ${GS}, d2.x * ${GS} + d2.y * ${GC});
    if (e.x <= -${REACH}. || e.y <= h + .004) { sum += vec3f(1.); continue; }
    sum += pow(max(textureLoad(tint, t, k, 0).rgb, vec3f(.0005)), vec3f(through(clamp((e.y - h - .004) / max(e.y + e.x, .02), 0., 1.))));
  }
  return sum / f32(taps);
}`;
export const leafTint = FILM ? PLAYTINT : lazy(() => LEVEL.one && !LEVEL.film ? MACTINT : PLAYTINT);
export const leafTap = /* wgsl */`
fn leafTap(tint: texture_2d_array<f32>, ends: texture_2d_array<f32>, p: vec3f, c1: vec4f, c2: vec4f) -> vec3f {
  let q = vec3f(dot(p, sunR), dot(p, sunU), dot(p, sunL)); var c = c2; var k = 2; if (max(abs(q.x - c1.x), abs(q.y - c1.y)) < c1.w * .97) { c = c1; k = 1; } else if (max(abs(q.x - c2.x), abs(q.y - c2.y)) >= c2.w * .98) { return vec3f(1.); }
  let t = vec2i(floor(vec2f(q.x - c.x, -(q.y - c.y)) / (c.w * 2. / ${wide('ends')}) + ${mid('ends')})); let e = textureLoad(ends, t, k, 0).xy; let h = q.z - c.z; if (e.x <= -${REACH}. || e.y <= h) { return vec3f(1.); }
  return pow(max(textureLoad(tint, t, k, 0).rgb, vec3f(.0005)), vec3f(through(clamp((e.y - h) / max(e.y + e.x, .02), 0., 1.))));
}`;
// How free is the way from p along d of tree crowns? Walks through the picture of the leaves (first and last leaf along the sun). Thick columns are petals on the road under a crown, they do not count. For mirrors that know no trees.
export const crownAlong = /* wgsl */`
fn crownAlong(ends: texture_2d_array<f32>, p: vec3f, d: vec3f, c1: vec4f, c2: vec4f) -> f32 {
  var full = 0.; for (var i = 0; i < 28; i++) {
    let t = 1.5 + 60. * pow((f32(i) + .5) / 28., 1.7); let s = p + d * t; let q = vec3f(dot(s, sunR), dot(s, sunU), dot(s, sunL)); var c = c2; var k = 2; if (max(abs(q.x - c1.x), abs(q.y - c1.y)) < c1.w * .97) { c = c1; k = 1; } else if (max(abs(q.x - c2.x), abs(q.y - c2.y)) >= c2.w * .98) { continue; }
    let e = textureLoad(ends, vec2i(floor(vec2f(q.x - c.x, -(q.y - c.y)) / (c.w * 2. / ${wide('ends')}) + ${mid('ends')})), k, 0).xy; let h = q.z - c.z; if (e.x > -${REACH}. && h < e.y && h > -e.x && e.x + e.y < 9.) { full += .10 * pow((f32(i) + .5) / 28., .7) * 15.; }
  } return exp(-full);
}`;
// Light points: eight blocks behind each other in one 3D picture, +x -x +y -y +z -z, mean, extra. walls says where a wall or floor stands between two points: then the point on the wrong side does not count.
export const gridAt = /* wgsl */`
fn gridAt(walls: texture_3d<f32>, p: vec3f, lo: vec4f, dim: vec3f) -> vec3f {
  let q = (p - lo.xyz) / lo.w - .5; let c = clamp(floor(q), vec3f(0.), dim - 2.); let f = clamp(q - c, vec3f(0.), vec3f(1.)); let w = textureLoad(walls, vec3i(c), 0).xyz; return c + select(f, step((w * 255. - 8.) / 247., f), w > vec3f(.01));
}`;
export const gridSide = /* wgsl */`
fn gridSide(T: texture_3d<f32>, S: sampler, g: vec3f, dim: vec3f, block: f32) -> vec3f { return textureSampleLevel(T, S, vec3f((g.xy + .5) / dim.xy, (block * (dim.z + 2.) + 1.5 + g.z) / (8. * (dim.z + 2.))), 0.).rgb; }`;
export const pointLight = /* wgsl */`
fn pointLight(T0: texture_3d<f32>, W0: texture_3d<f32>, T1: texture_3d<f32>, W1: texture_3d<f32>, S: sampler, p: vec3f, n: vec3f, lo0: vec4f, dim0: vec3f, lo1: vec4f, dim1: vec3f, open: vec3f, below: vec3f) -> vec3f {
  let e0 = (p - lo0.xyz) / lo0.w; let in0 = min(min(min(e0.x, dim0.x - e0.x), min(e0.y + .5, dim0.y - e0.y)), min(e0.z, dim0.z - e0.z)); let n2 = n * n; let s = select(vec3f(1., 3., 5.), vec3f(0., 2., 4.), n > vec3f(0.)); var a = vec3f(0.); var b = vec3f(0.); let k = clamp(in0, 0., 1.);
  if (k > 0.) { let g = gridAt(W0, p, lo0, dim0); a = n2.x * gridSide(T0, S, g, dim0, s.x) + n2.y * gridSide(T0, S, g, dim0, s.y) + n2.z * gridSide(T0, S, g, dim0, s.z); if (k >= 1.) { return a; } }
  let e1 = (p - lo1.xyz) / lo1.w; let in1 = min(min(min(e1.x, dim1.x - e1.x), min(e1.y + .5, dim1.y - e1.y)), min(e1.z, dim1.z - e1.z)); let m = clamp(in1, 0., 1.); let free = mix(below, open, n.y * .5 + .5);
  if (m > 0.) { let g = gridAt(W1, p, lo1, dim1); b = n2.x * gridSide(T1, S, g, dim1, s.x) + n2.y * gridSide(T1, S, g, dim1, s.y) + n2.z * gridSide(T1, S, g, dim1, s.z); }
  return mix(mix(free, b, m), a, k);
}`;
export const pointMean = /* wgsl */`
fn pointMean(T0: texture_3d<f32>, W0: texture_3d<f32>, T1: texture_3d<f32>, W1: texture_3d<f32>, S: sampler, p: vec3f, lo0: vec4f, dim0: vec3f, lo1: vec4f, dim1: vec3f, free: vec3f) -> vec3f {
  let e0 = (p - lo0.xyz) / lo0.w; if (all(e0 > vec3f(.5)) && all(e0 < dim0 - .5)) { return gridSide(T0, S, gridAt(W0, p, lo0, dim0), dim0, 6.); }
  let e1 = (p - lo1.xyz) / lo1.w; let m = clamp(min(min(min(e1.x, dim1.x - e1.x), min(e1.y + .5, dim1.y - e1.y)), min(e1.z, dim1.z - e1.z)), 0., 1.); if (m <= 0.) { return free; } return mix(free, gridSide(T1, S, gridAt(W1, p, lo1, dim1), dim1, 6.), m);
}`;
// The sky picture covers the upper half, first row straight up, its sun stands in the middle (u = .5) and is turned here to where ours is. Clouds drift: two copies take turns, each slides with the wind and changes over while it is nearly unseen.
export const skyAt = /* wgsl */`
fn skyAt(T: texture_2d<f32>, S: sampler, d: vec3f, lod: f32) -> vec3f { let e = asin(clamp(d.y, 0., 1.)) * .63661977; return textureSampleLevel(T, S, vec2f(atan2(d.z, d.x) * .15915494 + ${(.5 - Math.atan2(L[2], L[0]) / 2 / Math.PI).toFixed(8)}, clamp(1. - e, .5 / 2048. * exp2(lod), 1. - .5 / 2048. * exp2(lod))), lod).rgb; }`;
export const skyDrift = /* wgsl */`
fn skyDrift(T: texture_2d<f32>, S: sampler, d: vec3f, lod: f32, time: f32) -> vec3f {
  let up = max(d.y, 0.) + .10; let plane = d.xz / up; var sum = vec3f(0.); var all = 0.;
  for (var i = 0; i < 2; i++) {
    let t = fract(time / 90. + f32(i) * .5); let w = smoothstep(0., .08, t) * (1. - smoothstep(.5, .58, t)); if (w <= 0.) { continue; }
    let s = plane + vec2f(.72, .35) * (t - .29) * -.30; sum += skyAt(T, S, normalize(vec3f(s.x * up, max(d.y, 0.), s.y * up)), lod) * w; all += w;
  }
  return sum / max(all, 1e-3);
}`;
export const BLUE = /* wgsl */`fn ign(p: vec2f) -> f32 { return fract(52.9829189 * fract(dot(p, vec2f(.06711056, .00583715)))); }\n`;
export const SHARED = CONST + BLUE + sunTap + leafTap + gridAt + gridSide + pointMean + skyAt;
