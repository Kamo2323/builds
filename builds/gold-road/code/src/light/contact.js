// Contact shade: how much of the fill light reaches the small corners. Half size on the card, then spread along each surface to full size.
// The baked light already holds the big corners, so there it counts only in part. Things that move (car, people) also darken the ground around them, on and off screen: contact.box(object, half, middle), contact.capsule(from, to, radius).
import * as THREE from 'three/webgpu'; import { textureLoad, ivec2, vec2, screenCoordinate, float, mix, uniform, velocity } from 'three/tsl'; import { Gpu } from './gpu.js'; import { cam } from '../frame/motion.js'; import { share } from '../frame/lean.js'; import { BLUE } from './wgsl.js';
const MAX = 24, FLOATS = 16 * 3 + 12 + MAX * 16;
const HEAD = /* wgsl */`
struct Occ { a: vec4f, b: vec4f, c: vec4f, d: vec4f };
struct Con { proj: mat4x4f, projInv: mat4x4f, world: mat4x4f, size: vec4f, info: vec4f, more: vec4f, occ: array<Occ, ${MAX}> };
${BLUE}
fn metres(d: f32, C: ptr<uniform, Con>) -> f32 { let n = (*C).info.x; let f = (*C).info.y; return n * f / (f - d * (f - n)); }
fn place(uv: vec2f, z: f32, P: mat4x4f) -> vec3f { let n = vec2f(uv.x * 2. - 1., 1. - uv.y * 2.); return vec3f(z * (n.x + P[2].x) / P[0].x, z * (n.y + P[2].y) / P[1].y, -z); }
fn openOct(e: vec2f) -> vec3f { var n = vec3f(e, 1. - abs(e.x) - abs(e.y)); let t = max(-n.z, 0.); n.x += select(t, -t, n.x >= 0.); n.y += select(t, -t, n.y >= 0.); return normalize(n); }
`;
const CODE = HEAD + /* wgsl */`
@group(0) @binding(0) var<uniform> C: Con; @group(0) @binding(1) var depth: texture_depth_2d; @group(0) @binding(2) var normal: texture_2d<f32>; @group(0) @binding(3) var half: texture_2d<f32>; @group(0) @binding(4) var raw: texture_2d<f32>;
@group(0) @binding(5) var outHalf: texture_storage_2d<rgba32float, write>; @group(0) @binding(6) var outRaw: texture_storage_2d<rgba16float, write>; @group(0) @binding(7) var outFull: texture_storage_2d<rgba8unorm, write>;
@compute @workgroup_size(8, 8) fn shrink(@builtin(global_invocation_id) id: vec3u) {
  let p = vec2i(id.xy) * 2; var best = p; var d = 2.; for (var i = 0; i < 4; i++) { let q = min(p + vec2i(i & 1, i >> 1), vec2i(C.size.xy) - 1); let v = textureLoad(depth, q, 0); if (v < d) { d = v; best = q; } }
  textureStore(outHalf, vec2i(id.xy), vec4f(openOct(textureLoad(normal, best, 0).xy), select(metres(d, &C), 1e5, d >= 1.)));
}
fn face(p: vec3f, n: vec3f, q: array<vec3f, 4>) -> f32 { var s = 0.; var v: array<vec3f, 4>; for (var i = 0; i < 4; i++) { v[i] = normalize(q[i] - p); } for (var i = 0; i < 4; i++) { let a = v[i]; let b = v[(i + 1) & 3]; let c = cross(a, b); let l = length(c); if (l > 1e-5) { s += dot(n, c) / l * acos(clamp(dot(a, b), -1., 1.)); } } return abs(s) * .15915494; }
fn boxShade(p: vec3f, n: vec3f, h: vec3f) -> f32 {
  let o = abs(p) - h; let out = max(o.x, max(o.y, o.z)); if (out < .012) { return 0.; } var s = 0.;
  for (var k = 0; k < 3; k++) { if (o[k] <= 0.) { continue; } let u = (k + 1) % 3; let w = (k + 2) % 3; var q: array<vec3f, 4>; for (var i = 0; i < 4; i++) { var c = vec3f(0.); c[k] = sign(p[k]) * h[k]; c[u] = select(-h[u], h[u], i == 1 || i == 2); c[w] = select(-h[w], h[w], i > 1); q[i] = c; } let m = vec3f(0.); var mid = m; mid[k] = sign(p[k]) * h[k]; let up = dot(n, normalize(mid - p)); s += face(p, n, q) * smoothstep(-.35, .15, up + .2); }
  return min(s, 1.) * smoothstep(.012, .05, out);
}
@compute @workgroup_size(8, 8) fn look(@builtin(global_invocation_id) id: vec3u) {
  let px = vec2i(id.xy); if (any(vec2f(px) >= C.size.zw)) { return; } let g = textureLoad(half, px, 0); let z = g.w; if (z > 300.) { textureStore(outRaw, px, vec4f(1., 1., z, 1.)); return; }
  let uv = (vec2f(px) + .5) / C.size.zw; let P = place(uv, z * .9995, C.proj); let N = g.xyz; let V = normalize(-P); let turn = C.info.z * 1.; let n1 = fract(ign(vec2f(px)) + turn * .61803399); let n2 = fract(ign(vec2f(px.yx) + vec2f(31., 97.)) + turn * .75487767);
  let R = C.info.w; let far = min(R * C.proj[0].x * .5 * C.size.z / z, .22 * C.size.z);
  var rad = array<f32, 5>(pow(n2 / 5., 1.8) * far + 1.1, pow((1. + n2) / 5., 1.8) * far + 1.1, pow((2. + n2) / 5., 1.8) * far + 1.1, pow((3. + n2) / 5., 1.8) * far + 1.1, pow((4. + n2) / 5., 1.8) * far + 1.1);
  var seen = 0.;
  for (var s = 0; s < 2; s++) {
    let phi = (f32(s) + n1) * 1.5707963; let dir = vec2f(cos(phi), sin(phi)); let D = vec3f(dir, 0.); let axis = normalize(cross(D, V)); let pn = N - axis * dot(N, axis); let len = max(length(pn), 1e-4); let ortho = D - V * dot(D, V); let cosN = clamp(dot(pn, V) / len, -1., 1.); let ang = sign(dot(ortho, pn)) * acos(cosN); var H = vec2f(-1.);
    for (var side = 0; side < 2; side++) { let sg = select(-1., 1., side == 0); for (var i = 0; i < 5; i++) {
      let t = rad[i]; let q = px + vec2i(round(vec2f(dir.x, -dir.y) * sg * t)); if (any(q < vec2i(0)) || any(vec2f(q) >= C.size.zw)) { continue; } let sz = textureLoad(half, q, 0).w; let S = place((vec2f(q) + .5) / C.size.zw, sz, C.proj) - P; let l = length(S); let w = clamp(1.35 - 1.35 * l / R, 0., 1.); let c = mix(-1., dot(S, V) / max(l, 1e-4), w); if (side == 0) { H.x = max(H.x, c); } else { H.y = max(H.y, c); }
    } }
    let a1 = ang + clamp(acos(clamp(H.x, -1., 1.)) - ang, -1.5707963, 1.5707963); let a0 = ang + clamp(-acos(clamp(H.y, -1., 1.)) - ang, -1.5707963, 1.5707963);
    seen += len * ((cosN + 2. * a0 * sin(ang) - cos(2. * a0 - ang)) + (cosN + 2. * a1 * sin(ang) - cos(2. * a1 - ang))) * .25;
  }
  var free = 1.; let count = i32(C.more.x);
  if (count > 0) { let W = (C.world * vec4f(P, 1.)).xyz; let Nw = (C.world * vec4f(N, 0.)).xyz;
    for (var i = 0; i < count; i++) { let o = C.occ[i]; if (o.d.w < .5) { let p = vec3f(dot(o.a, vec4f(W, 1.)), dot(o.b, vec4f(W, 1.)), dot(o.c, vec4f(W, 1.))); if (dot(p, p) > dot(o.d.xyz, o.d.xyz) * 9. + 6.) { continue; } free *= 1. - .92 * boxShade(p, vec3f(dot(o.a.xyz, Nw), dot(o.b.xyz, Nw), dot(o.c.xyz, Nw)), o.d.xyz); }
      else { let ba = o.b.xyz - o.a.xyz; let pa = W - o.a.xyz; let h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-6), 0., 1.); let d = pa - h * ba; let l = length(d); let r = o.a.w; if (l > r * 14.) { continue; } let k = 1. - max(0., dot(-d, Nw)) * r * r / (l * l * l); free *= mix(1., sqrt(clamp(k * k * k, 0., 1.)), smoothstep(r * 1.15, r * 1.5, l)); } } }
  textureStore(outRaw, px, vec4f(clamp(seen * .5, 0., 1.), free, z, 1.));
}
@compute @workgroup_size(8, 8) fn spread(@builtin(global_invocation_id) id: vec3u) {
  let px = vec2i(id.xy); if (any(vec2f(px) >= C.size.xy)) { return; } let d = textureLoad(depth, px, 0); if (d >= 1.) { textureStore(outFull, px, vec4f(1.)); return; }
  let uv = (vec2f(px) + .5) / C.size.xy; let z = metres(d, &C); let P = place(uv, z, C.proj); let N = openOct(textureLoad(normal, px, 0).xy); let f = uv * C.size.zw - .5; let b = floor(f + .5); var sum = vec2f(0.); var all = 0.; let tight = 1. / (.004 + .006 * z);
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let q = clamp(vec2i(b) + vec2i(x, y), vec2i(0), vec2i(C.size.zw) - 1); let r = textureLoad(raw, q, 0); let S = place((vec2f(q) + .5) / C.size.zw, r.z, C.proj); let e = vec2f(q) - f; let w = exp(-dot(e, e) * .55 - abs(dot(S - P, N)) * tight) + 1e-6; sum += r.xy * w; all += w; } }
  let o = sum / all; textureStore(outFull, px, vec4f(o, 0., 1.));
}`;
// Playing, without the pass for depth and normals (view.first, src/frame/view.js): the shade is worked out from the depth of the picture before, seen with its camera, and every surface looks up where it was then (velocity).
// The boxes of car and people are where they are now. The direction of a surface comes from the depth around the point. C.more.y: 1 in such a picture. Film keeps the text above
const PLAY = CODE.replace('fn face(p: vec3f', `fn spot(p: vec2i, d: f32) -> vec3f { return place((vec2f(p) + .5) / C.size.xy, metres(d, &C), C.proj); }
fn flat_(p: vec2i, d: f32) -> vec3f {
  let m = vec2i(C.size.xy) - 1; let l = textureLoad(depth, max(p - vec2i(1, 0), vec2i(0)), 0); let r = textureLoad(depth, min(p + vec2i(1, 0), m), 0); let u = textureLoad(depth, max(p - vec2i(0, 1), vec2i(0)), 0); let b = textureLoad(depth, min(p + vec2i(0, 1), m), 0); let c = spot(p, d);
  let x = select(spot(p + vec2i(1, 0), r) - c, c - spot(p - vec2i(1, 0), l), abs(l - d) < abs(r - d)); let y = select(spot(p + vec2i(0, 1), b) - c, c - spot(p - vec2i(0, 1), u), abs(u - d) < abs(b - d)); let n = normalize(cross(x, y) + vec3f(0., 0., 1e-9)); return select(n, -n, dot(n, c) > 0.);
}
fn face(p: vec3f`).replace('openOct(textureLoad(normal, best, 0).xy)', 'way(best, d)').replace('@compute @workgroup_size(8, 8) fn shrink', 'fn way(p: vec2i, d: f32) -> vec3f { if (C.more.y > .5) { return flat_(p, d); } return openOct(textureLoad(normal, p, 0).xy); }\n@compute @workgroup_size(8, 8) fn shrink')
  .replace('let N = openOct(textureLoad(normal, px, 0).xy); let f = uv', 'var N = openOct(textureLoad(normal, px, 0).xy); if (C.more.y > .5) { N = textureLoad(half, min(px / 2, vec2i(C.size.zw) - 1), 0).xyz; } let f = uv');
export class Contact {
  constructor(ctx) { this.ctx = ctx; this.on = uniform(1); this.last = uniform(0); /* 1: this picture reads the shade of the one before */ this.deep = uniform(1.25); this.share = uniform(.55); this.radius = .75; if (!ctx.film) share([this.last]); this.F = new Float32Array(FLOATS); this.list = []; this.w = 0; }
  async init() {
    const d = this.ctx.renderer.backend.device, g = this.g = new Gpu(d); await g.compute(this.ctx.film ? CODE : PLAY, 'contact shade', ['shrink', 'look', 'spread']); this.buf = g.buffer('contact shade', FLOATS); const t = this.tex = new THREE.StorageTexture(8, 8); t.name = 'contact shade'; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.NearestFilter; t.colorSpace = THREE.NoColorSpace; this.size();
    this.node = new (class extends THREE.Node { static get type() { return 'GoldContactNode'; } constructor(c) { super('float'); this.c = c; } setup(b) { const c = this.c, at = c.ctx.film ? ivec2(screenCoordinate.xy) : ivec2(screenCoordinate.xy.sub(velocity.mul(vec2(.5, -.5)).mul(cam.size).mul(c.last)).clamp(vec2(0), cam.size.sub(1))), v = textureLoad(t, at), m = b.material, a = v.r.pow(c.deep); return mix(float(1), (m?.lightMapNode ? mix(float(1), a, c.share) : a).mul(v.g), c.on); } })(this); this.at = textureLoad(t, ivec2(screenCoordinate.xy)); return this;
  }
  size() { const v = this.ctx.view, w = v.rw, h = v.rh; if (w === this.w && h === this.h) return; this.w = w; this.h = h; this.hw = Math.ceil(w / 2); this.hh = Math.ceil(h / 2); this.half?.destroy(); this.raw?.destroy(); this.half = this.g.tex('contact half', this.hw, this.hh, 'rgba32float'); this.raw = this.g.tex('contact raw', this.hw, this.hh); this.g.forget();
    // every lit material reads this picture. Playing, it is as large as the inner picture can get and keeps its size when that shrinks (src/frame/pace.js), so nothing has to be bound again
    const q = Math.max(1, this.ctx.renderer.getPixelRatio()), W = this.ctx.film ? w : Math.max(w, Math.ceil(v.w / q)), H = this.ctx.film ? h : Math.max(h, Math.ceil(v.h / q)); if (this.tex.image.width === W && this.tex.image.height === H) return; this.tex.setSize(W, H); this.ctx.renderer.initTexture(this.tex); }
  box(object, half, middle = [0, 0, 0]) { const o = { object, half, mid: new THREE.Matrix4().makeTranslation(...middle), m: new THREE.Matrix4(), box: true }; this.list.push(o); return o; }
  capsule(a, b, r) { const o = { a, b, r }; this.list.push(o); return o; }                                 // a, b: Vector3 kept up to date by the owner
  remove(o) { const i = this.list.indexOf(o); if (i >= 0) this.list.splice(i, 1); }
  run(enc) {
    const { F, ctx, g } = this, v = ctx.view, c = ctx.camera, old = v.first === false; this.size(); this.last.value = old ? 1 : 0; const W = this.was ||= new Float32Array(48); if (old) F.set(W); /* the camera of the picture before */ cam.proj.value.toArray(old ? W : F, 0); cam.projInv.value.toArray(old ? W : F, 16); cam.world.value.toArray(old ? W : F, 32); if (!old) W.set(F.subarray(0, 48)); F[48] = this.w; F[49] = this.h; F[50] = this.hw; F[51] = this.hh; F[52] = c.near; F[53] = c.far; F[54] = v.count & 63; F[55] = this.radius; let n = 0;
    for (const o of this.list) { if (n >= MAX) break; const i = 60 + n * 16; if (o.off || o.object?.visible === false) continue; if (o.box) { o.object.updateWorldMatrix(true, false); const e = o.m.multiplyMatrices(o.object.matrixWorld, o.mid).invert().elements; for (let r = 0; r < 3; r++) for (let k = 0; k < 4; k++) F[i + r * 4 + k] = e[k * 4 + r]; F[i + 12] = o.half[0]; F[i + 13] = o.half[1]; F[i + 14] = o.half[2]; F[i + 15] = 0; } else { F[i] = o.a.x; F[i + 1] = o.a.y; F[i + 2] = o.a.z; F[i + 3] = o.r; F[i + 4] = o.b.x; F[i + 5] = o.b.y; F[i + 6] = o.b.z; F[i + 15] = 1; } n++; }
    F[56] = n; F[57] = old ? 1 : 0; g.d.queue.writeBuffer(this.buf, 0, F); const D = v.gpu(v.depth), N = v.gpu(v.normal), p = enc.beginComputePass(v.timing ? { label: 'contact shade', timestampWrites: v.timing.next('contact shade') } : DESC); g.run(p, 'shrink', [this.buf, D, N, null, null, this.half], this.hw / 8, this.hh / 8); g.run(p, 'look', [this.buf, null, null, this.half, null, null, this.raw], this.hw / 8, this.hh / 8); g.run(p, 'spread', [this.buf, D, N, ctx.film ? null : this.half, this.raw, null, null, v.gpu(this.tex)], this.w / 8, this.h / 8); p.end();
  }
}
const DESC = { label: 'contact shade' };
