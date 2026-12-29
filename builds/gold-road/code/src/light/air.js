// Damp air: shafts where the sun falls through holes, and a coloured haze with distance. A march through half size picture points, 24 steps, each asks the sun rings, the leaves and the light points.
// Clear air is thin everywhere. Mist hangs only where it is placed: air.mist(from, to, thickness per metre, soft edge in metres).
import * as THREE from 'three/webgpu'; import { Gpu } from './gpu.js'; import { cam, clock } from '../frame/motion.js'; import { SHARED, AXIS } from './wgsl.js'; import { L as LEVEL } from '../shared/level.js';
const MAX = 96, N = 48, FLOATS = 100 + MAX * 8;
const U = /* wgsl */`
struct Mist { lo: vec4f, hi: vec4f };
struct Air { inv: mat4x4f, spare: mat4x4f, eye: vec4f, size: vec4f, info: vec4f, sun: vec4f, haze: vec4f, open: vec4f, more: vec4f, c1: vec4f, c2: vec4f, c3: vec4f, c4: vec4f, e1: vec4f, e2: vec4f, lo0: vec4f, dim0: vec4f, lo1: vec4f, dim1: vec4f, mist: array<Mist, ${MAX}> };
fn metres(d: f32, n: f32, f: f32) -> f32 { return n * f / (f - d * (f - n)); }
`;
const NOISE = /* wgsl */`
@group(0) @binding(0) var o: texture_storage_3d<rgba8unorm, write>;
fn h3(p: vec3i, m: i32) -> f32 { let q = vec3u(((p % m) + m) % m); var x = q.x * 1664525u + q.y * 214013u * 7u + q.z * 2654435761u + u32(m) * 97u; x = (x ^ (x >> 16u)) * 0x45d9f3bu; x = (x ^ (x >> 15u)) * 0x45d9f3bu; x = x ^ (x >> 16u); return f32(x & 0xffffu) / 65535.; }
fn vn(p: vec3f, m: i32) -> f32 { let i = vec3i(floor(p)); let f = fract(p); let u = f * f * f * (f * (f * 6. - 15.) + 10.); var r = 0.; for (var k = 0; k < 8; k++) { let c = vec3i(k & 1, (k >> 1) & 1, k >> 2); let w = mix(1. - u, u, vec3f(c)); r += h3(i + c, m) * w.x * w.y * w.z; } return r; }
@compute @workgroup_size(4, 4, 4) fn noise(@builtin(global_invocation_id) id: vec3u) { let p = (vec3f(id) + .5) / ${N}.; let a = vn(p * 4., 4) * .5 + vn(p * 8., 8) * .28 + vn(p * 16., 16) * .15 + vn(p * 32., 32) * .07; textureStore(o, id, vec4f(a, vn(p * 6. + 3., 6), 0., 1.)); }`;
const MARCH = U + SHARED + /* wgsl */`
@group(0) @binding(0) var<uniform> A: Air; @group(0) @binding(1) var depth: texture_depth_2d; @group(0) @binding(2) var sunMap: texture_depth_2d_array; @group(0) @binding(3) var tint: texture_2d_array<f32>; @group(0) @binding(4) var ends: texture_2d_array<f32>;
@group(0) @binding(5) var T0: texture_3d<f32>; @group(0) @binding(6) var W0: texture_3d<f32>; @group(0) @binding(7) var T1: texture_3d<f32>; @group(0) @binding(8) var W1: texture_3d<f32>; @group(0) @binding(9) var S: sampler; @group(0) @binding(10) var cloud: texture_3d<f32>; @group(0) @binding(11) var wrap: sampler; @group(0) @binding(12) var out: texture_storage_2d<rgba16float, write>; @group(0) @binding(13) var sky: texture_2d<f32>;
fn puffs(p: vec3f) -> f32 { let q = p * vec3f(.085, .15, .085) - vec3f(A.more.y * .010, A.more.y * .0025, A.more.y * .006); let n = textureSampleLevel(cloud, wrap, q, 0.).x + (textureSampleLevel(cloud, wrap, q * 3.1 + vec3f(.3, A.more.y * .012, .1), 0.).x - .5) * .35; return clamp((n - .30) * 3.4, .16, 1.8); }
fn thick(p: vec3f) -> vec2f {                                                                              // x: mist, y: clear air
  var m = 0.; for (var i = 0; i < i32(A.more.x); i++) { let b = A.mist[i]; if (b.hi.w <= 0.) { continue; } let e = min(p - b.lo.xyz, b.hi.xyz - p); let k = min(min(e.x, e.z), e.y * 2.); if (k > 0.) { m = max(m, b.lo.w * smoothstep(0., b.hi.w, k)); } }
  if (m > 0.) { m *= puffs(p); } return vec2f(m, A.info.w * exp(-max(p.y, 0.) * .012));
}
@compute @workgroup_size(8, 8) fn march(@builtin(global_invocation_id) id: vec3u) {
  let px = vec2i(id.xy); if (any(vec2f(px) >= A.size.zw)) { return; } let full = min(px * 2 + vec2i(i32(A.info.z) & 1, (i32(A.info.z) >> 1) & 1), vec2i(A.size.xy) - 1); let d = textureLoad(depth, full, 0); let uv = (vec2f(full) + .5) / A.size.xy;
  let h = A.inv * vec4f(uv.x * 2. - 1., 1. - uv.y * 2., .5, 1.); let ray = h.xyz / h.w - A.eye.xyz; let dir = normalize(ray); let q = A.inv * vec4f(uv.x * 2. - 1., 1. - uv.y * 2., d, 1.); let end = select(length(q.xyz / q.w - A.eye.xyz), 3000., d >= 1.); let reach = min(end, 130.);
  let steps = i32(A.info.x); let j = fract(ign(vec2f(px)) + A.info.z * .61803399); let mu = dot(dir, sunL); let g = .5; let hg = .0795775 * (1. - g * g) / pow(1. + g * g - 2. * g * mu, 1.5) + .012; var light = vec3f(0.); var trans = 1.; var last = 0.; let pw = 1.9;
  for (var i = 0; i < steps; i++) {
    let t1 = reach * pow((f32(i) + 1.) / f32(steps), pw); let t = mix(last, t1, j); let dt = t1 - last; last = t1; let p = A.eye.xyz + dir * t; let k = thick(p); let s = k.x + k.y; if (s < 1e-6) { continue; }
    let through = exp(-s * dt); let here = pointMean(T0, W0, T1, W1, S, p, A.lo0, A.dim0.xyz, A.lo1, A.dim1.xyz, A.open.xyz) * .318; var sun = vec3f(0.);
    let lit = sunTap(sunMap, p, A.c1, A.c2, A.c3, A.c4); if (lit > 0.) { sun = A.sun.xyz * leafTap(tint, ends, p, A.e1, A.e2) * hg * (A.sun.w * k.x + k.y) / s; }
    light += trans * (1. - through) * (sun + here * A.more.z); trans *= through;
  }
  // rays: eight steps inside each marked thread along the sun, so thin rays stay clean at any distance. No edge anywhere: thickest in the middle, both ends fade, and leaves cut them like the light on the ground
  for (var i = 0; i < i32(A.more.x); i++) {
    let b = A.mist[i]; if (b.hi.w > 0.) { continue; } let o = A.eye.xyz - b.lo.xyz; let oL = dot(o, sunL); let dL = dot(dir, sunL); let u = o - sunL * oL; let v = dir - sunL * dL; let qa = max(dot(v, v), 1e-5); let qb = dot(u, v); let qd = qb * qb - qa * (dot(u, u) - b.hi.x * b.hi.x); if (qd <= 0.) { continue; }
    let root = sqrt(qd); var t0 = max((-qb - root) / qa, 0.); var t1 = min((-qb + root) / qa, end); let z0 = (-b.hi.y - oL) / dL; let z1 = -oL / dL; t0 = max(t0, min(z0, z1)); t1 = min(t1, max(z0, z1)); if (t1 <= t0) { continue; } let dt = (t1 - t0) / 8.; var sum = vec3f(0.);
    for (var n = 0; n < 8; n++) { let p = A.eye.xyz + dir * (t0 + (f32(n) + j) * dt); if (sunTap(sunMap, p, A.c1, A.c2, A.c3, A.c4) <= 0.) { continue; } let e = p - b.lo.xyz; let l = -dot(e, sunL); let r = length(e + sunL * l) / b.hi.x; let k = pow(max(1. - r * r, 0.), 1.6) * smoothstep(0., b.hi.z, l) * (1. - smoothstep(b.hi.y * .45, b.hi.y, l)); if (k > 0.) { sum += leafTap(tint, ends, p, A.e1, A.e2) * k * (.30 + .70 * puffs(p)); } }
    light += sum * dt * b.lo.w * max(hg, .09) * A.sun.xyz;
  }
  if (end > 130.) {                                                                                      // far away: haze that lies low (half of it below 50 m), in the colour of the sky low in that direction, warmer towards the sun
    let far = select(end, 1400., d >= 1.); if (d < 1.) { let g = dir.y / 70.; let way = select(far - 130., (1. - exp(-(far - 130.) * g)) / g, abs(g) > 1e-5); let k = exp(-way * A.info.y * exp(-max(A.eye.y + 130. * dir.y, 0.) / 70.)); let low = skyAt(sky, wrap, normalize(vec3f(dir.x, .06, dir.z)), f32(textureNumLevels(sky)) - 2.5) * A.haze.xyz + A.sun.xyz * hg * .2; light += trans * (1. - k) * low; trans *= k; }
  }
  textureStore(out, px, vec4f(light, trans));
}`;
// During play, keep mist and light shafts in separate ranges. The list holds boxes of mist first and threads of light after them, so the 14 steps look only at boxes (before each step went past every thread too, up to 40 of them). And a step inside a thread asks the maps of sun and leaves only where the thread has any light (docs/speed.md)
const swap = (s, a, b) => { if (!s.includes(a)) throw new Error('air: the text has changed, ' + a.slice(0, 40)); return s.replace(a, b); };
export const SORTED = () => [['i < i32(A.more.x); i++) { let b = A.mist[i]; if (b.hi.w <= 0.) { continue; } let e = min(', 'i < i32(A.spare[0].x); i++) { let b = A.mist[i]; let e = min('], ['for (var i = 0; i < i32(A.more.x); i++) {\n    let b = A.mist[i]; if (b.hi.w > 0.) { continue; } let o =', 'for (var i = i32(A.spare[0].x); i < i32(A.more.x); i++) {\n    let b = A.mist[i]; let o ='],
  ['if (sunTap(sunMap, p, A.c1, A.c2, A.c3, A.c4) <= 0.) { continue; } let e = p - b.lo.xyz;', 'let e = p - b.lo.xyz;'], ['b.hi.y, l)); if (k > 0.) {', 'b.hi.y, l)); if (k > 0. && sunTap(sunMap, p, A.c1, A.c2, A.c3, A.c4) > 0.) {']].reduce((s, [a, b]) => swap(s, a, b), MARCH);
const SOFT = U + /* wgsl */`
@group(0) @binding(0) var<uniform> A: Air; @group(0) @binding(1) var depth: texture_depth_2d; @group(0) @binding(2) var src: texture_2d<f32>; @group(0) @binding(3) var out: texture_storage_2d<rgba16float, write>;
fn zAt(p: vec2i) -> f32 { return metres(textureLoad(depth, min(p * 2 + vec2i(i32(A.info.z) & 1, (i32(A.info.z) >> 1) & 1), vec2i(A.size.xy) - 1), 0), A.haze.w, A.open.w); }
@compute @workgroup_size(8, 8) fn soften(@builtin(global_invocation_id) id: vec3u) {
  let px = vec2i(id.xy); if (any(vec2f(px) >= A.size.zw)) { return; } let z = zAt(px); var s = vec4f(0.); var a = 0.;
  for (var y = -2; y <= 2; y++) { for (var x = -2; x <= 2; x++) { let q = clamp(px + vec2i(x, y), vec2i(0), vec2i(A.size.zw) - 1); let w = exp(-f32(x * x + y * y) * .22 - abs(zAt(q) - z) / (.05 * z + .05)); s += textureLoad(src, q, 0) * w; a += w; } } textureStore(out, px, s / a);
}`;
const JOIN = U + /* wgsl */`
@group(0) @binding(0) var<uniform> A: Air; @group(0) @binding(1) var depth: texture_depth_2d; @group(0) @binding(2) var src: texture_2d<f32>;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
@fragment fn fs(@builtin(position) at: vec4f) -> @location(0) vec4f {
  let n = A.haze.w; let f = A.open.w; let z = metres(textureLoad(depth, vec2i(at.xy), 0), n, f); let o = vec2i(i32(A.info.z) & 1, (i32(A.info.z) >> 1) & 1); let g = (at.xy - .5 - vec2f(o)) * .5; let b = vec2i(floor(g)); let r = g - vec2f(b); var s = vec4f(0.); var a = 0.;
  for (var i = 0; i < 4; i++) { let c = vec2i(i & 1, i >> 1); let q = clamp(b + c, vec2i(0), vec2i(A.size.zw) - 1); let u = mix(1. - r, r, vec2f(c)); let w = (u.x * u.y + .001) / (.02 + abs(metres(textureLoad(depth, min(q * 2 + o, vec2i(A.size.xy) - 1), 0), n, f) - z) / z); s += textureLoad(src, q, 0) * w; a += w; } return s / a;
}`;
// At the Mac level: 14 steps instead of 24 and every second point of the 25 that smooth them, the smoothing over time takes the rest (docs/speed.md)
const FEWER = SOFT.replace('let q = clamp(px', 'if (((x + y) & 1) != 0) { continue; } let q = clamp(px');
export class Air {
  constructor(ctx, light) { this.few = !ctx.film && LEVEL.mem > 1; this.ctx = ctx; this.light = light; this.list = []; this.F = new Float32Array(FLOATS); this.on = true; this.clear = .00055; this.far = .00055; this.gain = 1.6; this.fill = 1; this.hazeColour = [.82, .95, 1.10]; this.w = 0; }
  // thickness .003 damp shade, .008 thick mist. The sun in it is drawn a little stronger than real (gain). Corners in metres, soft: width of the edge
  mist(from, to, thickness = .004, soft = 1.5) { const m = { from, to, thickness, soft }; this.list.push(m); return m; }
  // A ray: at = where it starts, radius, length and the length of its soft start in metres. Only what the sun really reaches lights up; strength .12 is a clear beam in a dark hall.
  shaft(at, radius, length, strength = .12, soft = .5) { const m = { at, radius, length, strength, soft }; this.list.push(m); return m; }
  // Light through a gap in the leaves over at: 5 to 9 thin rays with uneven gaps, spread over wide metres across the sun. They start `up` metres up the sun's way, so their beginning stays out of the picture
  rays(at, { wide = 1.8, up = 10, strength = .16, seed = 1, count = 0, soft = 4.5 } = {}) {
    let x = seed * 7919 + 13; const r = () => (x = x * 16807 % 2147483647) / 2147483647, L = AXIS.L, R = AXIS.R, U = AXIS.U; for (let i = 0; i < 5; i++) r(); const n = count || 5 + Math.floor(r() * 4.99), out = [];
    for (let i = 0; i < n; i++) { const a = (r() + r() + r() - 1.5) * wide, b = (r() - .5) * wide * .55, d = up + (r() - .5) * 2, rad = .09 + r() ** 2 * .30; out.push(this.shaft([0, 1, 2].map(k => at[k] + L[k] * d + R[k] * a + U[k] * b), rad, d + 1.5, strength * (.5 + r() * .8) * (.14 / rad) ** .35, soft + r() * 2)); } return out;
  }
  // The sun through one hole of radius r: three to five thin rays of uneven width, never one solid tube. They fade on the way down, the bright patch on the floor is the sun itself
  bundle(at, r, length, strength = .14, seed = 1) {
    let x = seed * 6151 + 29; const q = () => (x = x * 16807 % 2147483647) / 2147483647, R = AXIS.R, U = AXIS.U; for (let i = 0; i < 4; i++) q(); const n = 3 + Math.floor(q() * 2.99);
    for (let i = 0; i < n && this.list.length < MAX; i++) { const a = i * 2.4 + q() * 1.2, w = Math.sqrt((i + .3) / n) * r * .8, rad = r * (.13 + q() ** 2 * .30); this.shaft([0, 1, 2].map(k => at[k] + R[k] * Math.cos(a) * w + U[k] * Math.sin(a) * w), rad, length * (.78 + q() * .3), strength * (.55 + q() * .9) * Math.sqrt(.25 * r / rad), 1.6 + q() * 1.5); } return this;
  }
  // Soft shafts through the round holes of the map's decks (m: public/shared/map.json): a few broad veils of uneven width in each, never the whole hole at once
  holes(m, { strength = .035, near = null, most = 40 } = {}) {
    m = m.map || m;
    const L = AXIS.L, H = []; for (const d of [...m.decks, m.mall?.roofHole && { y: m.mall.foot + m.mall.floors * m.mall.floorHeight, holes: [m.mall.roofHole] }].filter(Boolean)) for (const h of d.holes || []) { let A = 0, x = 0, z = 0; h.forEach(([a, b], i) => { const [c, e] = h[(i + 1) % h.length]; A += a * e - c * b; x += a; z += b; }); A = Math.abs(A / 2); if (A > 12) H.push({ at: [x / h.length, d.y, z / h.length], r: Math.sqrt(A / Math.PI) }); }
    if (near) H.sort((a, b) => Math.hypot(a.at[0] - near[0], a.at[2] - near[2]) - Math.hypot(b.at[0] - near[0], b.at[2] - near[2])); let x = 4711; const r = () => (x = x * 16807 % 2147483647) / 2147483647; r();
    for (const h of H) { const n = Math.min(7, 3 + Math.round(h.r / 2.5)); for (let i = 0; i < n && this.list.length < Math.min(MAX, most); i++) { const a = i * 2.4 + r(), w = Math.sqrt((i + .4) / n) * h.r * .8, rad = Math.min(h.r * .4, .28 + r() ** 2 * 1.1), up = 2 / L[1]; this.shaft([h.at[0] + Math.cos(a) * w + L[0] * up, h.at[1] + 2, h.at[2] + Math.sin(a) * w + L[2] * up], rad, (h.at[1] + 3) / L[1], strength * (.6 + r() * .8) / Math.sqrt(rad), 3); } } return H.length;
  }
  async init() {
    const v = this.ctx.view, d = this.ctx.renderer.backend.device, g = this.g = new Gpu(d); this.buf = g.buffer('air', FLOATS); await Promise.all([g.compute(NOISE, 'air noise', ['noise']), g.compute(this.ctx.film ? MARCH : SORTED(), 'air', ['march']), g.compute(this.few ? FEWER : SOFT, 'air', ['soften'])]); const m = d.createShaderModule({ code: JOIN, label: 'air join' });
    g.P.join = await d.createRenderPipelineAsync({ label: 'air join', layout: 'auto', vertex: { module: m, entryPoint: 'vs' }, fragment: { module: m, entryPoint: 'fs', targets: [{ format: 'rgba16float', writeMask: 7, blend: { color: { srcFactor: 'one', dstFactor: 'src-alpha' }, alpha: { srcFactor: 'zero', dstFactor: 'one' } } }] } });
    this.cloud = g.tex('air noise', N, N, 'rgba8unorm', N, '3d'); const e = d.createCommandEncoder(), p = e.beginComputePass(); g.run(p, 'noise', [this.cloud], N / 4, N / 4, N / 4); p.end(); d.queue.submit([e.finish()]); return this;
  }
  size() { const v = this.ctx.view, w = v.rw, h = v.rh; if (w === this.w && h === this.h) return; this.w = w; this.h = h; this.hw = Math.ceil(w / 2); this.hh = Math.ceil(h / 2); this.raw?.destroy(); this.soft?.destroy(); this.raw = this.g.tex('air raw', this.hw, this.hh); this.soft = this.g.tex('air soft', this.hw, this.hh); this.g.forget(); }
  // playing: only what the camera can see and what is nearer than 220 m, every pixel asks every one of them
  inView() {
    const c = this.ctx.camera, e = c.matrixWorld.elements, L = AXIS.L, l = this.seen ||= []; l.length = 0; _F.setFromProjectionMatrix(_M.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse), c.coordinateSystem);
    for (const m of this.list) { if (m.at) { const h = m.length / 2; _S.center.set(m.at[0] - L[0] * h, m.at[1] - L[1] * h, m.at[2] - L[2] * h); _S.radius = h + m.radius; } else { _S.center.set((m.from[0] + m.to[0]) / 2, (m.from[1] + m.to[1]) / 2, (m.from[2] + m.to[2]) / 2); _S.radius = Math.hypot(m.to[0] - m.from[0], m.to[1] - m.from[1], m.to[2] - m.from[2]) / 2; }
      if (Math.hypot(_S.center.x - e[12], _S.center.y - e[13], _S.center.z - e[14]) - _S.radius > (m.at ? 220 : 130)) continue; let k = 0; for (; k < 4; k++) if (_F.planes[k].distanceToPoint(_S.center) < -_S.radius) break; if (k === 4) l.push(m); } return l;
  }
  run(enc) {
    if (!this.on) return; const { F, light: L, g, ctx } = this, v = ctx.view, c = ctx.camera, V = (a, i, w) => { F[i] = a.x; F[i + 1] = a.y; F[i + 2] = a.z; F[i + 3] = w ?? a.w ?? 0; }; this.size(); cam.clipInv.value.toArray(F, 0); V(cam.pos.value, 32); F[36] = this.w; F[37] = this.h; F[38] = this.hw; F[39] = this.hh; F[40] = Math.round((v.now?.mist || 24) * (this.few ? .58 : 1)); F[41] = this.far; F[42] = v.count & 63; F[43] = this.clear;
    V(L.sunColour.value, 44, this.gain); F[48] = this.hazeColour[0]; F[49] = this.hazeColour[1]; F[50] = this.hazeColour[2]; F[51] = c.near; const o = L.points.open.value, u = L.points.below.value; F[52] = (o.x + u.x) / 2; F[53] = (o.y + u.y) / 2; F[54] = (o.z + u.z) / 2; F[55] = c.far; const visible = ctx.film ? this.list : this.inView(), n = Math.min(MAX, visible.length);
    let list = visible;
    if (!ctx.film) {
      // Keep exactly the original first n entries, even if the visible list exceeds the uniform capacity.
      list = this.sorted ||= [];
      list.length = 0;
      for (let i = 0; i < n; i++) if (!visible[i].at) list.push(visible[i]);
      F[16] = list.length;
      for (let i = 0; i < n; i++) if (visible[i].at) list.push(visible[i]);
    }
    F[56] = n; F[57] = clock.now.value; F[58] = this.fill; F[59] = (o.x * .2126 + o.y * .7152 + o.z * .0722) * .318;
    const R = L.shadows.rings, E = L.leaves.rings, P = L.points; for (let i = 0; i < 4; i++) V(R[i + 1].value, 60 + i * 4); V(E[1].value, 76); V(E[2].value, 80); V(P.lo0.value, 84); V(P.dim0.value, 88, 0); V(P.lo1.value, 92); V(P.dim1.value, 96, 0);
    for (let i = 0; i < n; i++) { const m = list[i], k = 100 + i * 8; if (m.at) { F[k] = m.at[0]; F[k + 1] = m.at[1]; F[k + 2] = m.at[2]; F[k + 3] = m.strength; F[k + 4] = m.radius; F[k + 5] = m.length; F[k + 6] = m.soft; F[k + 7] = -1; continue; } F[k] = m.from[0]; F[k + 1] = m.from[1]; F[k + 2] = m.from[2]; F[k + 3] = m.thickness; F[k + 4] = m.to[0]; F[k + 5] = m.to[1]; F[k + 6] = m.to[2]; F[k + 7] = m.soft; }
    g.d.queue.writeBuffer(this.buf, 0, F); const G = v.gpu, D = G(v.depth), T = P.tex, [a, b] = L.leaves.rt.textures; let p = enc.beginComputePass(v.timing ? { label: 'air', timestampWrites: v.timing.next('air') } : DESC); g.run(p, 'march', [this.buf, D, G(L.shadows.map), G(a), G(b), G(T[0]), G(T[1]), G(T[2]), G(T[3]), g.smp, this.cloud, g.wrap, this.raw, G(L.sky.map)], this.hw / 8, this.hh / 8); g.run(p, 'soften', [this.buf, D, this.raw, this.soft], this.hw / 8, this.hh / 8); p.end();
    const col = G(v.color); if (this.col !== col) { this.col = col; LAST.colorAttachments[0].view = col.createView(); } p = enc.beginRenderPass(v.timing ? { ...LAST, timestampWrites: v.timing.next('air join') } : LAST); p.setPipeline(g.P.join); p.setBindGroup(0, g.bind('join', g.P.join, [this.buf, D, this.soft])); p.draw(3); p.end();
  }
}
const _F = new THREE.Frustum(), _M = new THREE.Matrix4(), _S = new THREE.Sphere();
const DESC = { label: 'air' }, LAST = { label: 'air join', colorAttachments: [{ view: null, loadOp: 'load', storeOp: 'store' }] };
