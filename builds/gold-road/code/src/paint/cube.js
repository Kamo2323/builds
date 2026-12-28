// The live cube: six pictures of the surroundings as the car sees them, colour plus distance. A few faces are drawn anew for every picture.
// raw: sharp, with smaller copies. soft: the same blurred like rougher and rougher surfaces, last step = light on a matt surface.
import * as THREE from 'three/webgpu'; import { uniformArray, cubeTexture, sampler, wgslFn, wgsl, mrt, output, vec4, positionWorld, cameraPosition, length } from 'three/tsl';
export class OwnCube extends THREE.CubeTexture { constructor(gpu, size) { const i = { width: size, height: size, depth: 1 }; super([i, i, i, i, i, i]); this.isExternalTexture = true; this.sourceTexture = gpu; this.type = THREE.HalfFloatType; this.generateMipmaps = false; this.minFilter = THREE.LinearMipmapLinearFilter; this.magFilter = THREE.LinearFilter; this.colorSpace = THREE.NoColorSpace; } }
// Directions in the cube have x turned round, so ordinary right handed cameras fit
const X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1], neg = a => a.map(v => -v), FACES = [[neg(X), Y], [X, Y], [Y, neg(Z)], [neg(Y), Z], [Z, Y], [neg(Z), Y]];
export const SOFT = 128, ROUGH = [.16, .28, .42, .6, .8, 9];       // 128, 64, 32, 16, 8 pixels, and 4 for matt light
export const softLevel = r => { let i = 0; while (i < 3 && ROUGH[i + 1] < r) i++; return i + (r - ROUGH[i]) / (ROUGH[i + 1] - ROUGH[i]); };
const CODE = /* wgsl */`
struct S { face: u32, size: f32, rough: f32, n: u32, whole: f32, a: f32, b: f32, c: f32 };
@group(0) @binding(0) var<uniform> U: S; @group(0) @binding(1) var smp: sampler; @group(0) @binding(2) var out_: texture_storage_2d_array<rgba16float, write>;
@group(0) @binding(3) var flat_: texture_2d_array<f32>; @group(0) @binding(4) var cube_: texture_cube<f32>;
var<private> face: u32;      // which side. c: all six in one go, side by side in the third number (playing)
fn way(p: vec2f) -> vec3f { switch (face) { case 0u: { return vec3f(1., -p.y, -p.x); } case 1u: { return vec3f(-1., -p.y, p.x); } case 2u: { return vec3f(p.x, 1., p.y); } case 3u: { return vec3f(p.x, -1., -p.y); } case 4u: { return vec3f(p.x, -p.y, 1.); } default: { return vec3f(-p.x, -p.y, -1.); } } }
@compute @workgroup_size(8, 8) fn shrink(@builtin(global_invocation_id) id: vec3u) { if (f32(id.x) >= U.size || f32(id.y) >= U.size) { return; } let layer = select(U.face, 0u, U.a > .5);
  if (U.a > .5) { let c = textureLoad(flat_, id.xy, 0u, 0); textureStore(out_, id.xy, U.face, vec4f(min(c.rgb, vec3f(400.)), c.a)); return; } if (U.b < .5) { textureStore(out_, id.xy, U.face, textureSampleLevel(flat_, smp, (vec2f(id.xy) + .5) / U.size, layer, 0.)); return; }
  var c = vec3f(0.); var i = 0.; for (var k = 0u; k < 4u; k++) { let t = textureLoad(flat_, id.xy * 2u + vec2u(k & 1u, k >> 1u), layer, 0); c += t.rgb; i += 1. / max(t.a, .01); } textureStore(out_, id.xy, U.face, vec4f(c * .25, 4. / i)); }          // distances as the mean of 1 / d, so a twig before the sky stays near
@compute @workgroup_size(8, 8) fn soften(@builtin(global_invocation_id) id: vec3u) {
  if (f32(id.x) >= U.size || f32(id.y) >= U.size) { return; } face = select(U.face, id.z, U.c > .5); let n = normalize(way((vec2f(id.xy) + .5) / U.size * 2. - 1.)); let a = select(vec3f(0., 1., 0.), vec3f(1., 0., 0.), abs(n.y) > .9); let x = normalize(cross(a, n)); let y = cross(n, x);
  var sum = vec3f(0.); var w = 0.; let r2 = U.rough * U.rough; let a2 = r2 * r2; let texel = 12.566 / (6. * U.whole * U.whole);
  for (var i = 0u; i < U.n; i++) { let u = (f32(i) + .5) / f32(U.n); let f = f32(i) * 2.3999632;
    if (U.rough > 2.) { let s = sqrt(u); let c = sqrt(1. - u); let l = x * (cos(f) * s) + y * (sin(f) * s) + n * c; sum += textureSampleLevel(cube_, smp, l, .5 * log2(3.1416 / (f32(U.n) * max(c, .1) * texel)) + 1.).rgb; w += 1.; continue; }
    let c2 = (1. - u) / (1. + (a2 - 1.) * u); let c = sqrt(c2); let s = sqrt(1. - c2); let h = x * (cos(f) * s) + y * (sin(f) * s) + n * c; let l = 2. * c * h - n; let nl = dot(n, l); if (nl <= 0.) { continue; }
    let q = c2 * (a2 - 1.) + 1.; let pdf = a2 / (3.14159 * q * q) * .25; sum += textureSampleLevel(cube_, smp, l, max(0., .5 * log2(1. / (f32(U.n) * pdf * texel)) + .8)).rgb * nl; w += nl; }
  textureStore(out_, id.xy, face, vec4f(sum / max(w, 1e-4), 1.));
}`;
// Reading the cube so that things sit where they are: the stored distance tells where the way from p along d ends. f0 to f5: where each face was drawn from.
export const LOOK = /* wgsl */`
fn cubeFace(v: vec3f) -> i32 { let a = abs(v); if (a.x >= a.y && a.x >= a.z) { return select(0, 1, v.x > 0.); } if (a.y >= a.z) { return select(3, 2, v.y > 0.); } return select(5, 4, v.z > 0.); }
`;
export const cubeFar = /* wgsl */`
fn cubeFar(C: texture_cube<f32>, S: sampler, G: texture_cube<f32>, f0: vec4f, f1: vec4f, f2: vec4f, f3: vec4f, f4: vec4f, f5: vec4f, p: vec3f, d: vec3f, lod: f32, coarse: f32) -> vec4f {
  var F = array<vec4f, 6>(f0, f1, f2, f3, f4, f5); var v = d; var t = 1e4;
  for (var i = 0; i < 3; i++) {
    let o = p - F[cubeFace(v)].xyz; let r = min(textureSampleLevel(G, S, vec3f(-v.x, v.yz), coarse).a, 2e4); let b = dot(o, d); let q = b * b - dot(o, o) + r * r; t = max(-b + sqrt(max(q, 0.)), .02); v = p + d * t - F[cubeFace(v)].xyz;
  }
  return vec4f(textureSampleLevel(C, S, vec3f(-v.x, v.yz), lod).rgb, t);
}`;
// Film: the cube is drawn from the real world, with its real materials, sun and shadows (Surround.real). The colour target then also carries the distance
class Seen extends THREE.Node { static get type() { return 'GRCubeSeen'; } constructor() { super('vec4'); } setup(b) { const m = b.material; return vec4(output.rgb, m.name === 'Background.material' || m.isSky ? 2e4 : length(positionWorld.sub(cameraPosition))); } }
export class Surround {
  // real: { scene, sky, plants (the Field), hide() } or null
  constructor(ctx, { size = 512, over = 1.5, real = null } = {}) {
    this.real = real; if (real) { over = 1; this.seen = mrt({ output: new Seen() }); this.turns = 0; }
    this.ctx = ctx; this.size = size; this.big = Math.round(size * over); this.levels = Math.log2(size) + 1; this.scene = new THREE.Scene(); this.scene.name = 'surroundings'; this.next = 0; this.home = new THREE.Vector3(); this.age = new Float32Array(6).fill(99); this.share = new Float32Array(6).fill(1 / 6); this.before = null; this.places = uniformArray(Array.from({ length: 6 }, () => new THREE.Vector4(0, .9, 0, 0)), 'vec4'); this.order = [0, 1, 2, 5, 3, 4];
    this.cams = FACES.map(([f, u]) => { const c = new THREE.PerspectiveCamera(90, 1, real ? .5 : .12, 6000), F = new THREE.Vector3(...f), U = new THREE.Vector3(...u); c.matrixAutoUpdate = false; c.turn = new THREE.Matrix4().makeBasis(F.clone().cross(U), U, F.negate()); return c; });
  }
  async init() {
    const r = this.ctx.renderer, d = this.d = r.backend.device, T = GPUTextureUsage; this.rt = new (this.real ? THREE.RenderTarget : THREE.CubeRenderTarget)(...(this.real ? [this.big, this.big] : [this.big]), { type: THREE.HalfFloatType, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, colorSpace: THREE.NoColorSpace }); this.rt.texture.name = 'output'; r.initRenderTarget(this.rt); if (this.real?.plants) this.grow(this.real.plants);
    const make = (label, size, levels) => d.createTexture({ label, size: [size, size, 6], mipLevelCount: levels, format: 'rgba16float', usage: T.TEXTURE_BINDING | T.STORAGE_BINDING | T.COPY_SRC | T.COPY_DST }); this.rawGPU = make('cube', this.size, this.levels); this.softGPU = make('soft cube', SOFT, 6);
    this.raw = new OwnCube(this.rawGPU, this.size); this.soft = new OwnCube(this.softGPU, SOFT); const m = d.createShaderModule({ label: 'cube copies', code: CODE }), pipe = entryPoint => d.createComputePipelineAsync({ label: 'cube ' + entryPoint, layout: 'auto', compute: { module: m, entryPoint } }); [this.shrink, this.soften] = await Promise.all([pipe('shrink'), pipe('soften')]);
    this.smp = d.createSampler({ magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear' }); const step = 256, jobs = [], add = (kind, face, level) => { const k = jobs.length; jobs.push({ kind, face, level }); return k; };
    this.a = FACES.map((_, f) => Array.from({ length: this.levels }, (_, l) => add('shrink', f, l))); this.b = FACES.map((_, f) => ROUGH.map((_, l) => add('soften', f, l))); this.six = this.real ? [] : [4, 5].map(l => { const k = add('soften', 0, l); jobs[k].six = true; return k; }); const buf = new ArrayBuffer(jobs.length * step), F = new Float32Array(buf), U = new Uint32Array(buf);
    jobs.forEach((j, k) => { const o = k * 64; U[o] = j.face; F[o + 1] = (j.kind === 'shrink' ? this.size : SOFT) >> j.level; F[o + 2] = ROUGH[j.level] ?? 0; U[o + 3] = [20, 24, 32, 40, 48, 96][j.level] ?? 1; F[o + 4] = this.size; F[o + 5] = this.real && !j.level && j.kind === 'shrink' ? 1 : 0; F[o + 6] = j.level ? 1 : 0; F[o + 7] = j.six ? 1 : 0; }); this.u = d.createBuffer({ size: buf.byteLength, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST }); d.queue.writeBuffer(this.u, 0, buf);
    const face = r.backend.get(this.rt.texture).texture, one = (t, l) => t.createView({ dimension: '2d-array', baseMipLevel: l, mipLevelCount: 1 }), whole = this.rawGPU.createView({ dimension: 'cube', mipLevelCount: this.real ? this.levels : Math.min(this.levels, 7) });      // playing: the smallest two (2 points and 1) are only made when all sides are drawn
    jobs.forEach((j, k) => { const u = { binding: 0, resource: { buffer: this.u, offset: k * step, size: 32 } }, s = { binding: 1, resource: this.smp }; j.size = Math.max(1, (j.kind === 'shrink' ? this.size : SOFT) >> j.level); j.bind = d.createBindGroup({ layout: this[j.kind].getBindGroupLayout(0), entries: j.kind === 'shrink' ? [u, s, { binding: 2, resource: one(this.rawGPU, j.level) }, { binding: 3, resource: j.level ? one(this.rawGPU, j.level - 1) : one(face, 0) }] : [u, s, { binding: 2, resource: one(this.softGPU, j.level) }, { binding: 4, resource: whole }] }); }); this.jobs = jobs;
    // for materials
    this.T = cubeTexture(this.raw); this.S = cubeTexture(this.soft); this.smpNode = sampler(this.T); const f = wgslFn(cubeFar, [wgsl(LOOK)]), P = Array.from({ length: 6 }, (_, i) => this.places.element(i)); this.far = (p, d, lod) => f(this.T, this.smpNode, this.T, ...P, p, d, lod, 3); this.farSoft = (p, d, level) => f(this.S, this.smpNode, this.T, ...P, p, d, level, 5);
  }
  // flowers and leaves for the cube: a view of their own, every sprig with all its leaves up to 45 m, fewer behind
  grow(field) { const ids = field.used(); this.leaves = [[3, this.real.most || 700000]].map(([level, size]) => { const v = field.view('sun', { variants: ids, level, size }), o = field.mesh(v, [level], field.material(v, false), 'leaves in the car\'s mirror'); o.visible = false; o.userData.cold = true; o.receiveShadow = true; this.real.scene.add(o); return { v, o }; }); }
  // one face of the real world
  world(f, c, eye) {
    const r = this.ctx.renderer, { scene, sky, plants, hide } = this.real, n = this.turns++, S = this.size, jx = ((n * .7548776662) % 1 - .5) * 2 / S, jy = ((n * .5698402910) % 1 - .5) * 2 / S, P = c.projectionMatrix; c.updateProjectionMatrix(); const e = P.elements; e[8] += jx; e[9] += jy; c.projectionMatrixInverse.copy(P).invert();
    if (this.leaves) { plants.aim({ planes: { array: this.pl ||= Array.from({ length: 6 }, () => new THREE.Vector4()) } }, c); const planes = this.pl.slice(0, 4); for (const { v } of this.leaves) planes.forEach((p, i) => v.planes.array[i].copy(p)); plants.choose(this.leaves.map(l => l.v)); }
    const back = hide(), sun = sky.sun.value; sky.sun.value = 0; for (const l of this.leaves || []) l.o.visible = true; r.setMRT(this.seen); r.opaque = true; r.transparent = false; r.setRenderTarget(this.rt); r.render(scene, c); r.setMRT(null); r.transparent = true; for (const l of this.leaves || []) l.o.visible = false; sky.sun.value = sun; back();
  }
  // Playing: the face that waits longest, counted by how much of the visible paint mirrors it (share, src/paint/index.js wants). The one below the road is hardly ever seen, still nothing waits for ever
  best(n) { const l = []; for (let i = 0; i < Math.min(6, n); i++) { let b = 0, most = -1; for (let f = 0; f < 6; f++) { if (l.includes(f)) continue; const v = this.age[f] * (.05 + this.share[f]); if (v > most) { most = v; b = f; } } l.push(b); } return l; }
  // n faces, the ones that are oldest. eye: where the car is now
  draw(eye, n = 2) {
    if (n <= 0) return; const r = this.ctx.renderer, faces = []; this.home.copy(eye); for (let i = 0; i < Math.min(6, Math.ceil(n)); i++) faces.push(this.order[(this.next + i) % 6]); this.next = (this.next + faces.length) % 6; if (!this.real) { faces.splice(0, 6, ...this.best(Math.ceil(n))); this.before?.(eye); }
    this.state = THREE.RendererUtils.resetRendererState(r, this.state); for (const f of faces) { const c = this.cams[f]; c.matrix.copy(c.turn).setPosition(eye); c.matrixWorld.copy(c.matrix); c.matrixWorldInverse.copy(c.matrix).invert(); c.position.copy(eye); this.places.array[f].set(eye.x, eye.y, eye.z, 0); this.age[f] = 0; if (this.real) { this.world(f, c, eye); this.copies([f], true); continue; } r.setRenderTarget(this.rt, f); r.render(this.scene, c); } THREE.RendererUtils.restoreRendererState(r, this.state); if (this.real) this.softer(faces); else this.copies(faces);
  }
  softer(faces) { const e = this.d.createCommandEncoder(), p = this.ctx.view.post.pass(e, 'car cube copies'); p.setPipeline(this.soften); for (const f of faces) for (const l of [0, 1]) this._go(p, this.b[f][l]); for (let f = 0; f < 6; f++) for (let l = 2; l < 6; l++) this._go(p, this.b[f][l]); p.end(); this.d.queue.submit([e.finish()]); }
  _go(p, k) { const j = this.jobs[k], g = Math.ceil(j.size / 8); p.setBindGroup(0, j.bind); p.dispatchWorkgroups(g, g); }
  copies(faces, sharp = false) {
    const e = this.d.createCommandEncoder(), p = this.ctx.view.post.pass(e, 'car cube copies'), go = k => { const j = this.jobs[k], g = Math.ceil(j.size / 8); p.setBindGroup(0, j.bind); p.dispatchWorkgroups(g, g, j.six ? 6 : 1); }, least = sharp || faces.length > 5 ? this.levels : 7;
    p.setPipeline(this.shrink); for (const f of faces) for (const k of this.a[f].slice(0, least)) go(k); if (sharp) { p.end(); this.d.queue.submit([e.finish()]); return; } p.setPipeline(this.soften); for (const f of faces) for (let l = 0; l < 4; l++) go(this.b[f][l]); for (const k of this.six) go(k); /* playing: only what was drawn is blurred anew, the two smallest steps (8 and 4 points wide) of all sides */ p.end(); this.d.queue.submit([e.finish()]);
  }
}
