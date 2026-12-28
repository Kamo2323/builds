// One mirror ray for every shiny pixel of the car. First the shiny parts are drawn once more, only their direction and distance (gloss). Then a compute shader follows each ray through the simple copy of the world and through the car itself.
// What it meets takes its colour from the live cube when the cube saw the same spot, else from the simple copy. The result lies in this.out, pixel for pixel, alpha = how far the ray went (0 = no ray here).
import * as THREE from 'three/webgpu'; import { context, vec4, cameraPosition, positionWorld, normalWorld, packNormalToOctahedral, fwidth, reflect, length, max } from 'three/tsl';
import { TRACE, KIND } from './trace.js'; import { LOOK, softLevel } from './cube.js'; import { CONST, RINGS, BACK, SPAN } from '../light/wgsl.js';
const EXACT = context({ invariant: true });
const CODE = /* wgsl */`${TRACE}${LOOK}${CONST}
struct U_ { clipInv: mat4x4f, car: mat4x4f, faces: array<vec4f, 6>, sun: vec4f, cam: vec4f, under: vec4f, rect: vec4i, size: vec2f, places: u32, on: u32, far: f32, texel: f32, share: f32, count: u32, paint: vec4f, rings: array<vec4f, 8>, real: f32, bias: f32, x0: f32, x1: f32 };
@group(1) @binding(0) var<uniform> U: U_; @group(1) @binding(1) var smp: sampler; @group(1) @binding(2) var gloss: texture_2d<f32>; @group(1) @binding(3) var raw: texture_cube<f32>; @group(1) @binding(4) var soft: texture_cube<f32>;
@group(1) @binding(5) var sunMap: texture_depth_2d_array; @group(1) @binding(6) var out_: texture_storage_2d<rgba16float, write>; @group(1) @binding(7) var shade: texture_2d<f32>;
fn inSun(p: vec3f) -> f32 {                                                         // one look into the light part's sun pictures, finest ring that holds the point
  let q = vec3f(dot(p, sunR), dot(p, sunU), dot(p, sunL)); let wide = f32(textureDimensions(sunMap).x);
  let own = U.rings[5]; if (own.w > 0.) { let s = q + U.rings[6].xyz; let o = s.xy - own.xy; if (max(abs(o.x), abs(o.y)) < own.w * .97) { let t = vec2i(floor(vec2f(o.x, -o.y) / (own.w * 2. / wide) + wide * .5)); if (${BACK}. - textureLoad(sunMap, t, 5, 0) * ${SPAN}. + own.z - s.z >= .05) { return 0.; } } }      // playing: the car's own shadow is a picture of its own (src/light/shadows.js)
  for (var k = 1; k < ${RINGS.length}; k++) { let c = U.rings[k]; let o = q.xy - c.xy; if (max(abs(o.x), abs(o.y)) >= c.w * .97) { continue; }
    let t = vec2i(floor(vec2f(o.x, -o.y) / (c.w * 2. / wide) + wide * .5)); return select(0., 1., ${BACK}. - textureLoad(sunMap, t, k, 0) * ${SPAN}. + c.z - q.z < .05); } return 1.;
}
fn cube(d: vec3f, lod: f32) -> vec4f { return textureSampleLevel(raw, smp, vec3f(-d.x, d.yz), lod); }
fn blur(d: vec3f, level: f32) -> vec3f { return textureSampleLevel(soft, smp, vec3f(-d.x, d.yz), level).rgb; }
var<private> at: vec2i;
fn seenAt(q: vec3f) -> vec3f { return q - U.faces[cubeFace(q - U.faces[0].xyz)].xyz; }      // every face was drawn from where the car stood then
fn open(p: vec3f, d: vec3f, lod: f32) -> vec4f {                                    // nothing solid on the way: follow the cube's own distances
  if (U.real > .5) {                                                                // the cube shows the real world: walk along the ray until it goes behind what the cube saw
    // small steps, their start shifted for every sub-picture and pixel: what is left of the step size turns into fine blur instead of rings
    let j = fract(52.9829189 * fract(dot(vec2f(at) + 5.588238 * f32(U.count % 64u), vec2f(.06711056, .00583715)))); var a = .03; var b = .03 + .05 * j; var hit = false; for (var i = 0; i < 96; i++) { let w = seenAt(p + d * b); let r = length(w); let s = cube(w, 1.).a; if (s < r && r - s < .35 + (b - a) * 2.) { hit = true; break; } a = b; if (b > 400.) { break; } b = a * 1.10 + .02 + .012 * j; }
    if (!hit) { let w = seenAt(p + d * 90.); let far = cube(w, lod); if (far.a > 80.) { return vec4f(cube(select(w, d, far.a > 1e4), lod).rgb, 1e4); } return vec4f(far.rgb, 90.); }
    for (var i = 0; i < 8; i++) { let m = (a + b) * .5; let w = seenAt(p + d * m); if (cube(w, 1.).a < length(w)) { b = m; } else { a = m; } } return vec4f(cube(seenAt(p + d * b), lod).rgb, b);
  }
  var v = d; var t = 1e4; for (var i = 0; i < 3; i++) { let o = p - U.faces[cubeFace(v)].xyz; let r = min(cube(v, 3.).a, 2e4); let b = dot(o, d); t = max(-b + sqrt(max(b * b - dot(o, o) + r * r, 0.)), .02); v = p + d * t - U.faces[cubeFace(v)].xyz; }
  return vec4f(cube(v, lod).rgb, t);
}
fn underCar(q: vec3f) -> f32 { let c = (U.car * vec4f(q, 1.)).xyz; let uv = c.xz * U.under.xy + .5; if (any(uv <= vec2f(0.)) || any(uv >= vec2f(1.))) { return 1.; } let e = min(uv, 1. - uv); return mix(1., textureSampleLevel(shade, smp, uv, 0.).r, smoothstep(0., .08, min(e.x, e.y)) * (1. - smoothstep(.1, .5, abs(c.y)))); }
fn met(p: vec3f, d: vec3f, spread: f32) -> vec3f {
  let T = tris[H.tri]; let q = p + d * H.t; let n = hitNormal(); let kind = T.c >> 24u; let own = (places[H.place].own & 0xffu) == 1u; let nl = dot(n, sunL);
  if (!own) {
    var c = U.faces[cubeFace(q - U.cam.xyz)].xyz; c = U.faces[cubeFace(q - c)].xyz; let v = q - c; let r = length(v); let lod = clamp(log2(spread * H.t / r / U.texel), 0., 8.); let s = cube(v, lod);
    let near = s.a - r; let same = smoothstep(-1.6, -1.1, near) * (1. - smoothstep(.12 + .02 * r, .3 + .05 * r, near)); if (same > .99 || ((kind == ${KIND.petal}u || kind == ${KIND.leaf}u) && near > .3)) { return s.rgb; }      // a gap in the flowers: the cube saw past them
    let f = unpackC(T.f) * 8.; let a = unpackC(T.c); var own_ = select(a * blur(n, 5.), f, (T.f >> 24u) > 0u); if (nl > 0.) { own_ += a * U.sun.rgb * (nl / 3.14159265) * inSun(q + n * .03); } if (kind == ${KIND.metal}u) { own_ = a * blur(reflect(d, n), ${softLevel(.3).toFixed(2)}); }
    return mix(own_ * underCar(q), s.rgb, same);
  }
  if (kind == ${KIND.red}u) { return unpackC(T.c) * U.paint.w; } if (kind == ${KIND.white}u) { return unpackC(T.c) * U.sun.w; }
  let a = unpackC(T.c); let free = f32(T.f >> 24u) / 255.; let r = reflect(d, n); let f0 = .045 + .955 * pow(1. - abs(dot(d, n)), 5.); let sun = select(0., inSun(q + n * .02), nl > 0.) * max(nl, 0.);
  if (kind == ${KIND.paint}u) { return a * (blur(r, 2.3) * free + U.sun.rgb * sun * .32) + open(q, r, 2.).rgb * (f0 * .92 + .08) * free; }
  if (kind == ${KIND.glass}u) { return open(q, r, 2.).rgb * f0 + vec3f(.004); } if (kind == ${KIND.chrome}u) { return a * blur(r, 1.) * free; }
  return a * (blur(n, 5.) * free + U.sun.rgb * sun / 3.14159) + blur(r, 2.) * f0 * free * .4;
}
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let p = vec2i(id.xy) + U.rect.xy; at = p; if (any(p >= U.rect.zw)) { return; } let g = textureLoad(gloss, p, 0); if (g.w <= 0.) { textureStore(out_, p, vec4f(0.)); return; }
  if (U.share < .75 && ((p.x + p.y + i32(U.count)) & 1) == 1) { textureStore(out_, p, vec4f(0., 0., 0., -1.)); return; }
  let e = U.clipInv * vec4f((vec2f(p) + .5) / U.size * vec2f(2., -2.) + vec2f(-1., 1.), .5, 1.); let d = normalize(e.xyz / e.w - U.cam.xyz); let q = U.cam.xyz + d * g.w; var n = vec3f(g.xy, 1. - abs(g.x) - abs(g.y)); let k = max(-n.z, 0.); n = normalize(vec3f(n.xy + select(vec2f(k), vec2f(-k), n.xy >= vec2f(0.)), n.z));
  var r = reflect(d, n); let spread = g.z; let lod = clamp(log2(spread / U.texel) + U.bias, 0., 8.); var c: vec4f;
  if (U.on == 1u && trace(q + n * .0015, r, U.far, n, 3u, U.places)) { c = vec4f(met(q, r, spread), H.t); } else { c = open(q, r, lod); }
  textureStore(out_, p, vec4f(min(c.rgb, vec3f(6e3)), max(c.a, .001)));
}
// Half the pixels take turns: the others are filled from their four neighbours
@group(0) @binding(8) var from_: texture_2d<f32>; @group(0) @binding(9) var to_: texture_storage_2d<rgba16float, write>;
`;
const FILL = /* wgsl */`
@group(0) @binding(0) var from_: texture_2d<f32>; @group(0) @binding(1) var to_: texture_storage_2d<rgba16float, write>; @group(0) @binding(2) var<uniform> R: vec4i; @group(0) @binding(3) var gloss: texture_2d<f32>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let p = vec2i(id.xy) + R.xy; if (any(p >= R.zw)) { return; } let c = textureLoad(from_, p, 0); if (c.a >= 0.) { textureStore(to_, p, c); return; } let g = textureLoad(gloss, p, 0); var sum = vec4f(0.); var w = 1e-5;
  var o = array<vec2i, 4>(vec2i(1, 0), vec2i(-1, 0), vec2i(0, 1), vec2i(0, -1)); for (var i = 0; i < 4; i++) { let s = textureLoad(from_, p + o[i], 0); if (s.a <= 0.) { continue; } let h = textureLoad(gloss, p + o[i], 0); let k = exp(-length(h.xy - g.xy) * 30. - abs(h.w - g.w) * 8.); sum += s * k; w += k; } textureStore(to_, p, sum / w);
}`;
const FLOATS = 16 + 16 + 24 + 4 + 4 + 4 + 4 + 2 + 2 + 4 + 4 + 32 + 4;
export class Rays {
  constructor(ctx, shapes, cube, light) { Object.assign(this, { ctx, shapes, cube, light, on: true, share: 1, far: 110, shiny: new Map(), count: 0, box: new THREE.Box3() }); this.data = new ArrayBuffer(FLOATS * 4); this.F = new Float32Array(this.data); this.U = new Uint32Array(this.data); this.I = new Int32Array(this.data); this.R = new Int32Array(4); }
  async init() {
    const r = this.ctx.renderer, d = this.d = r.backend.device, v = this.ctx.view; this.gpu = t => r.backend.get(t).texture; this.gloss = new THREE.RenderTarget(1, 1, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false, depthBuffer: true, depthTexture: v.rt.depthTexture }); this.gloss.texture.name = 'gloss';
    const S = GPUShaderStage.COMPUTE, B = GPUBufferUsage, tex = (viewDimension, sampleType = 'float') => ({ texture: { viewDimension, sampleType } }), store = { storageTexture: { format: 'rgba16float' } }, g0 = d.createBindGroupLayout({ entries: [0, 1, 2].map(binding => ({ binding, visibility: S, buffer: { type: 'read-only-storage' } })) });
    this.g1 = d.createBindGroupLayout({ entries: [{ buffer: {} }, { sampler: {} }, tex('2d', 'unfilterable-float'), tex('cube'), tex('cube'), tex('2d-array', 'depth'), store, tex('2d')].map((x, binding) => ({ binding, visibility: S, ...x })) }); const code = CODE.slice(0, CODE.indexOf('// Half the pixels'));
    this.p = await d.createComputePipelineAsync({ label: 'car rays', layout: d.createPipelineLayout({ bindGroupLayouts: [g0, this.g1] }), compute: { module: d.createShaderModule({ label: 'car rays', code }), entryPoint: 'main' } }); this.q = await d.createComputePipelineAsync({ label: 'car rays, gaps', layout: 'auto', compute: { module: d.createShaderModule({ label: 'gaps', code: FILL }), entryPoint: 'main' } });
    this.u = d.createBuffer({ label: 'rays', size: FLOATS * 4, usage: B.UNIFORM | B.COPY_DST }); this.r = d.createBuffer({ size: 16, usage: B.UNIFORM | B.COPY_DST }); this.b0 = d.createBindGroup({ layout: g0, entries: this.shapes.entries() });
    this.shade = d.createTexture({ label: 'under the car', size: [128, 256], format: 'rgba8unorm', usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST }); d.queue.writeTexture({ texture: this.shade }, new Uint8Array(128 * 256 * 4).fill(255), { bytesPerRow: 512 }, [128, 256]);
    const make = name => { const t = new THREE.StorageTexture(1, 1); t.type = THREE.HalfFloatType; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.NearestFilter; t.name = name; return t; }; this.first = make('car rays'); this.out = make('car mirror'); this.size();
  }
  size() { const v = this.ctx.view, w = this.w = v.rt.width, h = this.h = v.rt.height; this.gloss.setSize(w, h); for (const t of [this.first, this.out]) { t.setSize ? t.setSize(w, h) : Object.assign(t.image, { width: w, height: h }); t.needsUpdate = true; this.ctx.renderer.initTexture(t); } this.ctx.renderer.initRenderTarget(this.gloss); this.b1 = this.b2 = null; }
  // The twin of a shiny material that writes only what the ray needs. normal: the coat's direction in the world
  twin(material) {
    let m = this.shiny.get(material); if (m !== undefined) return m; m = null; const n = material.mirrorNormal; if (n) { m = new THREE.NodeMaterial(); m.name = 'gloss of ' + material.name; m.side = material.side === THREE.DoubleSide ? THREE.DoubleSide : THREE.FrontSide; m.lights = false; m.fog = false; m.depthWrite = false; m.transparent = material.transparent; m.blending = THREE.NoBlending; const v = positionWorld.sub(cameraPosition), w = n.toVar(); m.fragmentNode = vec4(packNormalToOctahedral(w), max(length(fwidth(reflect(v.normalize(), w))), 1e-5), length(v)); m.positionNode = material.positionNode; }
    this.shiny.set(material, m); return m;
  }
  bounds(car, camera) {                                        // the car's box on screen, so the shader looks at no other pixel
    const b = this.box, v = this._v ||= new THREE.Vector3(); let x0 = 1, y0 = 1, x1 = -1, y1 = -1; for (let i = 0; i < 8; i++) { v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(car.matrixWorld).applyMatrix4(camera.matrixWorldInverse); if (v.z > -.15) return [0, 0, this.w, this.h]; v.applyMatrix4(camera.projectionMatrix); x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y); }
    const c = (a, m) => Math.max(0, Math.min(m, a)); return [c(Math.floor((x0 * .5 + .5) * this.w) - 2, this.w), c(Math.floor((.5 - y1 * .5) * this.h) - 2, this.h), c(Math.ceil((x1 * .5 + .5) * this.w) + 2, this.w), c(Math.ceil((.5 - y0 * .5) * this.h) + 2, this.h)];
  }
  // lone: all shiny parts in one mesh that brings its own twin (src/car/web.js)
  draw(view, car, lone = null) {
    const { ctx, F, U, I, d } = this, r = ctx.renderer, cam = view.camera; if (view.rt.width !== this.w || view.rt.height !== this.h ) this.size(); else if (this.deep !== this.gpu(view.depth)) r.backend.get(this.gloss).descriptors = undefined; /* the depth picture is the view's own. Steps without rays may have changed its size and back, then it is another one of the same size and three would go on drawing onto the old one */ this.deep = this.gpu(view.depth); const b = this.bounds(car, cam); this.ran = b[2] > b[0] && b[3] > b[1]; if (!this.ran) return;
    if (view.first === false) { if (this.own !== car) { this.own = car; car.traverse(o => { if (o.isMesh && o.layers.mask & cam.layers.mask) o.layers.enable(30); }); } /* only the car lays its depth, so no inner part of it shines through */ view._timed('depth first', () => view._early(true)); } const cn = r.contextNode; this.state = THREE.RendererUtils.resetRendererState(r, this.state); r.contextNode = EXACT; r.setClearColor(0, 0); r.autoClearDepth = false; r.setRenderTarget(this.gloss);
    if (!lone) r.setRenderObjectFunction(this.fn ||= (o, s, c, g, m, group, lights, clip, pass) => { const t = this.twin(m); if (t) r.renderObject(o, s, c, g, t, group, lights, clip, pass); }); r.render(lone || car, cam); r.autoClearDepth = true; r.contextNode = cn; THREE.RendererUtils.restoreRendererState(r, this.state);
    const L = this.light, inv = this._i ||= new THREE.Matrix4(), ci = this._j ||= new THREE.Matrix4(); inv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).invert().toArray(F, 0); ci.copy(car.matrixWorld).invert().toArray(F, 16); for (let i = 0; i < 6; i++) this.cube.places.array[i].toArray(F, 32 + i * 4); L.shadows.rings.forEach((g, i) => g.value.toArray(F, 84 + i * 4)); const own = L.shadows.movers?.[0]; if (own) { own.box.value.toArray(F, 104); own.shift.toArray(F, 108); } const s = L.sunColour.value; F[56] = s.x; F[57] = s.y; F[58] = s.z; F[59] = this.white ?? 0; cam.matrixWorld.elements.slice(12, 15).forEach((x, i) => { F[60 + i] = x; });
    F[64] = this.under?.[0] ?? 0; F[65] = this.under?.[1] ?? 0; I.set(b, 68); F[72] = this.w; F[73] = this.h; U[74] = this.shapes.count; U[75] = this.on ? 1 : 0; F[76] = this.far; F[77] = 2 / this.cube.size; F[78] = this.share; U[79] = this.count++; F[116] = this.cube.real ? 1 : 0; F[117] = this.cube.real ? -.6 : 0; F[83] = this.red ?? 20; d.queue.writeBuffer(this.u, 0, this.data);
    if (!this.b1 || this.sunGPU !== this.gpu(L.shadows.map)) { this.sunGPU = this.gpu(L.shadows.map); const v = this.cube, e = [{ buffer: this.u }, v.smp, this.gpu(this.gloss.texture).createView(), v.rawGPU.createView({ dimension: 'cube' }), v.softGPU.createView({ dimension: 'cube' }), this.sunGPU.createView({ dimension: '2d-array' }), null, this.shade.createView()], bind = t => d.createBindGroup({ layout: this.g1, entries: e.map((resource, binding) => ({ binding, resource: resource || this.gpu(t).createView() })) }); this.b1 = bind(this.out); this.b1b = bind(this.first); this.b2 = d.createBindGroup({ layout: this.q.getBindGroupLayout(0), entries: [this.gpu(this.first).createView(), this.gpu(this.out).createView(), { buffer: this.r }, this.gpu(this.gloss.texture).createView()].map((resource, binding) => ({ binding, resource })) }); }
    if (this.other?.(view, b, this)) return;                    // film: src/trace follows these rays through the real scene and writes this.out
    const half = this.share < .75, e = d.createCommandEncoder(), p = view.post.pass(e, 'car rays traced'), x = Math.ceil((b[2] - b[0]) / 8), y = Math.ceil((b[3] - b[1]) / 8); p.setPipeline(this.p); p.setBindGroup(0, this.b0); p.setBindGroup(1, half ? this.b1b : this.b1); p.dispatchWorkgroups(x, y); if (half) { this.R.set(b); d.queue.writeBuffer(this.r, 0, this.R); p.setPipeline(this.q); p.setBindGroup(0, this.b2); p.dispatchWorkgroups(x, y); } p.end(); d.queue.submit([e.finish()]);
  }
}
