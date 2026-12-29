// The car's own light: two white beams with a sharp upper edge that light the road, pillars and people for real, with shadows from both lamps, a red glow behind the car, and beams that show in damp air.
//   paint.lamps.on(1)  paint.lamps.high(1)  paint.lamps.casts(man)   things that shall throw shadows in the beams. For own materials: paint.lamps.at(place) gives direction and strength
import * as THREE from 'three/webgpu'; import { Fn, If, vec3, vec4, float, uniform, texture, positionWorld, normalWorld, cameraViewMatrix, wgslFn, wgsl, dot, max, normalize, length, screenCoordinate, fract, clamp } from 'three/tsl';
import { cam } from '../frame/motion.js';
export const W = 1024, H = 512, NEAR = .25, FAR = 90, TH = .95, TV = .475;        // picture of what the lamps see: slopes of its edges
const BEAM = /* wgsl */`
fn beamShape(h: f32, v: f32, high: f32) -> f32 {                                  // brightness by angle: a flat wide carpet, a hot middle, nearly nothing above the edge
  let kink = clamp(-h * .22, 0., .035); let edge = smoothstep(.010, -.006, v - kink + .004); let ribs = 1. + .10 * sin(h * 61. + sin(h * 23.) * 2.) + .05 * sin(h * 143.);
  let hot = 1.25 * exp(-h * h / .030 - (v + .022) * (v + .022) / .0011); let mid = .42 * exp(-h * h / .11 - (v + .045) * (v + .045) / .0042); let wide = .11 * exp(-h * h / .36 - (v + .10) * (v + .10) / .020);
  return (hot + mid + wide) * edge * ribs + .0035 * exp(-h * h / .2 - v * v / .05) + high * 1.5 * exp(-h * h / .020 - v * v / .006);
}
fn beamSeen(S: texture_depth_2d_array, k: i32, x: f32, y: f32, z: f32, noise: f32) -> f32 {
  let q = vec2f(x / ${TH}, -y / ${TV}) * .5 + .5; if (any(q <= vec2f(.004)) || any(q >= vec2f(.996))) { return 1.; } let me = ${(FAR / (FAR - NEAR)).toFixed(6)} * (1. - ${NEAR} / (z * .992 - .02)); let at = q * vec2f(${W}., ${H}.); var lit = 0.;
  for (var i = 0; i < 4; i++) { let a = noise * 6.2831853 + f32(i) * 1.5708; let r = .55 + 1.1 * f32(i & 1); lit += select(0., .25, me <= textureLoad(S, vec2i(at + vec2f(cos(a), sin(a)) * r), k, 0)); } return lit;
}
`;
export const carBeams = /* wgsl */`
fn carBeams(S: texture_depth_2d_array, p: vec3f, a: vec4f, b: vec4f, f: vec4f, u: vec4f, noise: f32) -> vec4f {
  let r = cross(f.xyz, u.xyz); var sum = vec3f(0.);
  for (var k = 0; k < 2; k++) { let l = select(a, b, k == 1); let d = p - l.xyz; let z = dot(d, f.xyz); if (z < .15) { continue; } let x = dot(d, r) / z; let y = dot(d, u.xyz) / z; if (abs(x) > 1.6 || abs(y) > .9) { continue; }
    let far = dot(d, d); let e = beamShape(x, y, f.w) * a.w / max(far, .2); if (e < 1e-5) { continue; } sum -= normalize(d) * e * beamSeen(S, k, x, y, z, noise); }
  return vec4f(sum, 0.);
}`;
const MARCH = /* wgsl */`${BEAM}${carBeams}
struct M { inv: mat4x4f, eye: vec4f, size: vec4f, a: vec4f, b: vec4f, f: vec4f, u: vec4f, colour: vec4f, more: vec4f };
@group(0) @binding(0) var<uniform> U: M; @group(0) @binding(1) var depth: texture_depth_2d; @group(0) @binding(2) var S: texture_depth_2d_array; @group(0) @binding(3) var out_: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let p = vec2i(id.xy); if (f32(p.x) >= U.size.z || f32(p.y) >= U.size.w) { return; } let q = min(p * 2, vec2i(U.size.xy) - 1); let uv = (vec2f(q) + .5) / U.size.xy * vec2f(2., -2.) + vec2f(-1., 1.); let w = U.inv * vec4f(uv, .5, 1.); let d = normalize(w.xyz / w.w - U.eye.xyz); let g = U.inv * vec4f(uv, min(textureLoad(depth, q, 0), .99999), 1.); let end = min(length(g.xyz / g.w - U.eye.xyz), 70.);
  let o = U.eye.xyz - (U.a.xyz + U.b.xyz) * .5; var t0 = 0.; var t1 = end; let oz = dot(o, U.f.xyz); let dz = dot(d, U.f.xyz); if (abs(dz) > 1e-4) { let t = -oz / dz; if (dz > 0.) { t0 = max(t0, t); } else { t1 = min(t1, t); } } else if (oz < 0.) { textureStore(out_, p, vec4f(0.)); return; }
  if (t1 <= t0) { textureStore(out_, p, vec4f(0.)); return; } let n = fract(52.9829189 * fract(dot(vec2f(p), vec2f(.06711056, .00583715))) + U.more.x * .61803399); var sum = 0.; let steps = 14; let c = clamp(dot(-o, d), t0, t1); 
  for (var i = 0; i < steps; i++) {                                              // steps crowd around the point nearest to the lamps
    let e = (f32(i) + n) / f32(steps); let a0 = atan((t0 - c) / 1.5); let a1 = atan((t1 - c) / 1.5); let a = mix(a0, a1, e); let t = c + 1.5 * tan(a); let dt = (a1 - a0) / f32(steps) * 1.5 / (cos(a) * cos(a)); let l = carBeams(S, U.eye.xyz + d * t, U.a, U.b, U.f, U.u, n).xyz; let s = length(l); if (s <= 0.) { continue; }
    let mu = dot(l / s, -d) * -1.; let hg = .0796 * (.45 + .55 * .51 / pow(max(1.49 - 1.4 * mu, .02), 1.5)); sum += s * hg * dt; }
  textureStore(out_, p, vec4f(U.colour.rgb * min(sum * U.more.y, 40.), 1.));
}`;
const JOIN = /* wgsl */`
@group(0) @binding(0) var src: texture_2d<f32>; @group(0) @binding(1) var depth: texture_depth_2d; @group(0) @binding(2) var<uniform> N: vec4f;
fn far(d: f32) -> f32 { return N.x * N.y / (N.y - d * (N.y - N.x)); }
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
@fragment fn fs(@builtin(position) at: vec4f) -> @location(0) vec4f { let z = far(textureLoad(depth, vec2i(at.xy), 0)); let c = vec2i(at.xy * .5); let m = vec2i(textureDimensions(src)) - 1; var s = vec3f(0.); var a = 0.;
  for (var y = -2; y <= 2; y++) { for (var x = -2; x <= 2; x++) { let q = clamp(c + vec2i(x, y), vec2i(0), m); let e = (vec2f(q) + .5) * 2. - at.xy; let w = exp(-dot(e, e) * .09) / (.03 + abs(far(textureLoad(depth, min(q * 2, vec2i(textureDimensions(depth)) - 1), 0)) - z) / z); s += textureLoad(src, q, 0).rgb * w; a += w; } } return vec4f(s / a, 0.); }`;
class LampLight extends THREE.Light { constructor(lamps) { super(0xffffff, 1); this.type = 'CarLampLight'; this.isCarLampLight = true; this.lamps = lamps; } }
class LampLightNode extends THREE.AnalyticLightNode {
  static get type() { return 'CarLampLightNode'; }
  setup(b) {
    const L = this.light.lamps, m = b.material, { lightingModel, reflectedLight } = b.context; if (m.noLamps || m.isCarSkin) return;
    If(L.level.greaterThan(0), () => { const v = L.at(positionWorld).xyz.toVar(), s = length(v).toVar(), dir = v.div(max(s, 1e-6)); lightingModel.direct({ lightDirection: cameraViewMatrix.mul(vec4(dir, 0)).xyz, lightColor: L.colour.mul(s), lightNode: this, reflectedLight }, b); });
    If(L.redLevel.greaterThan(0), () => { const v = L.redAt(positionWorld).toVar(), s = length(v).toVar(); lightingModel.direct({ lightDirection: cameraViewMatrix.mul(vec4(v.div(max(s, 1e-6)), 0)).xyz, lightColor: vec3(1, .018, .008).mul(s), lightNode: this, reflectedLight }, b); });
  }
}
LampLight.registerNode(LampLightNode);
export class Lamps {
  // used: nobody switches the lamps on in the game, it is always day. Without this no light of them stands in the scene (a light of strength 0 is in every shader all the same), no depth picture, no pipeline. Film as always, a test page with ?lamps. docs/speed.md
  constructor(paint) {
    this.used = !!(paint.ctx.film || paint.ctx.query?.has('lamps'));
    const V4 = () => new THREE.Vector4(); this.P = paint; this.ctx = paint.ctx; this.a = uniform(V4()); this.b = uniform(V4()); this.f = uniform(V4()); this.up = uniform(V4()); this.level = uniform(0); this.redLevel = uniform(0); this.redA = uniform(new THREE.Vector3()); this.redB = uniform(new THREE.Vector3()); this.redBack = uniform(new THREE.Vector3(0, 0, -1)); this.colour = uniform(new THREE.Vector3(1, .985, .96)); this.power = 16; this.redPower = .5; this.goal = 0; this.highGoal = 0; this.now = 0; this.highNow = 0; this.air = .010; this.things = []; this.left = new THREE.Vector3(.78, .62, 2.1); this.right = new THREE.Vector3(-.78, .62, 2.1); this.tail = [new THREE.Vector3(.8, .85, -1.95), new THREE.Vector3(-.8, .85, -1.95)]; this.dip = .012; this.beams = true;
    const d = this.map = new THREE.DepthTexture(W, H, THREE.FloatType, undefined, undefined, undefined, undefined, undefined, undefined, undefined, 2); d.name = 'lamp depth'; d.compareFunction = null; d.minFilter = d.magFilter = THREE.NearestFilter; this.rt = new THREE.RenderTarget(W, H, { count: 0, depth: 2, useArrayDepthTexture: true, depthTexture: d }); d.isArrayTexture = true;
    this.cams = [0, 1].map(() => { const c = new THREE.PerspectiveCamera(Math.atan(TV) * 360 / Math.PI, W / H, NEAR, FAR); c.matrixAutoUpdate = false; return c; }); const T = texture(d), fn = wgslFn(carBeams, [wgsl(BEAM)]), noise = () => fract(float(52.9829189).mul(fract(dot(screenCoordinate.xy, vec3(.06711056, .00583715, 0).xy))).add(float(cam.count.bitAnd(63)).mul(.61803399)));
    this.at = p => fn(T, p, this.a, this.b, this.f, this.up, noise()); this.redAt = p => { const s = this.redB.sub(this.redA), t = clamp(dot(p.sub(this.redA), s).div(dot(s, s)), 0, 1), d = this.redA.add(s.mul(t)).sub(p).toVar(), l = length(d).toVar(); return d.div(l).mul(this.redLevel).mul(max(dot(d.div(l).negate(), this.redBack), 0).add(.08)).div(l.mul(l.add(.8)).add(.02)); };
    this.light = new LampLight(this); this.depthMaterial = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); this.depthMaterial.lights = false; this.depthMaterial.name = 'lamp depth';
  }
  async init() {
    if (!this.used) return this;
    const v = this.ctx.view, d = this.d = this.ctx.renderer.backend.device, r = this.ctx.renderer; r.initRenderTarget(this.rt); this.u = d.createBuffer({ size: 192, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST }); this.n = d.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST }); this.F = new Float32Array(48); this.p = await d.createComputePipelineAsync({ label: 'beams', layout: 'auto', compute: { module: d.createShaderModule({ label: 'beams', code: MARCH }), entryPoint: 'main' } });
    const m = d.createShaderModule({ label: 'beams join', code: JOIN }); this.j = await d.createRenderPipelineAsync({ label: 'beams join', layout: 'auto', vertex: { module: m, entryPoint: 'vs' }, fragment: { module: m, entryPoint: 'fs', targets: [{ format: 'rgba16float', writeMask: 7, blend: { color: { srcFactor: 'one', dstFactor: 'one' }, alpha: { srcFactor: 'zero', dstFactor: 'one' } } }] } }); v.air.push(view => this.draw(view)); this.ctx.scene.add(this.light); return this;
  }
  on(x = 1) { if (x && !this.used) return console.warn('lamps: open the page with ?lamps'); this.goal = x; } high(x = 1) { this.highGoal = x; } casts(object) { this.things.push(object); return () => { this.things = this.things.filter(o => o !== object); }; }
  // Finds the lamps on a dressed car: the middle of what is called white lamp left and right, the red one end to end
  find(car, meshes, M) {
    const inv = car.matrixWorld.clone().invert(), p = new THREE.Vector3(), box = { l: new THREE.Box3(), r: new THREE.Box3(), t: new THREE.Box3() }; for (const o of meshes) { const w = o.material === M['white lamp'], t = o.material === M['red lamp']; if (!w && !t) continue; const P = o.geometry.attributes.position; for (let i = 0; i < P.count; i++) { p.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld).applyMatrix4(inv); (t ? box.t : p.x > 0 ? box.l : box.r).expandByPoint(p); } }
    if (!box.l.isEmpty()) { box.l.getCenter(this.left); this.left.z = box.l.max.z + .03; } if (!box.r.isEmpty()) { box.r.getCenter(this.right); this.right.z = box.r.max.z + .03; } if (!box.t.isEmpty()) { const y = (box.t.min.y + box.t.max.y) / 2, z = box.t.min.z - .02; this.tail[0].set(box.t.max.x * .9, y, z); this.tail[1].set(box.t.min.x * .9, y, z); }
  }
  update(dt, car) {
    const k = Math.min(1, dt * 14); this.now += (this.goal - this.now) * k; this.highNow += (this.highGoal - this.highNow) * k; if (this.now < .003 && !this.goal) this.now = 0; const m = car.matrixWorld, f = this._f ||= new THREE.Vector3(), u = this._u ||= new THREE.Vector3(), p = this._p ||= new THREE.Vector3(), r = this._r ||= new THREE.Vector3(); f.set(0, -Math.sin(this.dip), Math.cos(this.dip)).transformDirection(m); u.set(0, Math.cos(this.dip), Math.sin(this.dip)).transformDirection(m); r.crossVectors(f, u); this.level.value = this.now; this.redLevel.value = this.redPower * this.P.u.red.value / 26 * (this.now > 0 || this.redAlways ? 1 : 0);
    this.f.value.set(f.x, f.y, f.z, this.highNow); this.up.value.set(u.x, u.y, u.z, 0); [[this.left, this.a, 0], [this.right, this.b, 1]].forEach(([at, un, i]) => { p.copy(at).applyMatrix4(m); un.value.set(p.x, p.y, p.z, this.power * this.now); const c = this.cams[i]; c.matrix.makeBasis(r, u, p.copy(f).negate()).setPosition(un.value.x, un.value.y, un.value.z); c.matrixWorld.copy(c.matrix); c.matrixWorldInverse.copy(c.matrix).invert(); });
    this.redA.value.copy(this.tail[0]).applyMatrix4(m); this.redB.value.copy(this.tail[1]).applyMatrix4(m); this.redBack.value.set(0, -.12, -1).transformDirection(m);
  }
  shadows() {
    if (this.now <= 0) return; const r = this.ctx.renderer, P = this.P; this.state = THREE.RendererUtils.resetRendererState(r, this.state); r.setRenderObjectFunction(this.fn ||= (o, s, c, g, m, group, lights, clip, pass) => { if (m === P.simple || this.busy) r.renderObject(o, s, c, g, this.depthMaterial, group, lights, clip, pass); });
    for (let i = 0; i < 2; i++) { r.setRenderTarget(this.rt, i); r.render(P.cube.scene, this.cams[i]); if (this.things.length) { this.busy = true; r.autoClear = false; for (const o of this.things) if (o.visible) r.render(o, this.cams[i]); r.autoClear = true; this.busy = false; } } THREE.RendererUtils.restoreRendererState(r, this.state);
  }
  thickness() { const p = this.a.value; let t = this.air; for (const m of this.P.light.air?.list || []) if (p.x > m.from[0] && p.x < m.to[0] && p.y > m.from[1] && p.y < m.to[1] && p.z > m.from[2] && p.z < m.to[2]) t = Math.max(t, m.thickness * 3); return t; }
  draw(view) {                                                 // the beams in the air, half size, then softly onto the picture
    if (this.now <= 0 || !this.beams) return; const { d, F } = this, G = view.gpu, w = view.rw, h = view.rh; if (this.w !== w || this.h !== h) { this.w = w; this.h = h; this.tex?.destroy(); this.tex = d.createTexture({ label: 'beams', size: [Math.ceil(w / 2), Math.ceil(h / 2)], format: 'rgba16float', usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.STORAGE_BINDING }); const D = G(view.depth).createView(), T = this.tex.createView(); this.b0 = d.createBindGroup({ layout: this.p.getBindGroupLayout(0), entries: [{ buffer: this.u }, D, G(this.map).createView({ dimension: '2d-array' }), T].map((resource, binding) => ({ binding, resource })) }); this.b1 = d.createBindGroup({ layout: this.j.getBindGroupLayout(0), entries: [T, D, { buffer: this.n }].map((resource, binding) => ({ binding, resource })) }); this.to = G(view.color).createView(); }
    cam.clipInv.value.toArray(F, 0); cam.pos.value.toArray(F, 16); F[20] = w; F[21] = h; F[22] = Math.ceil(w / 2); F[23] = Math.ceil(h / 2); this.a.value.toArray(F, 24); this.b.value.toArray(F, 28); this.f.value.toArray(F, 32); this.up.value.toArray(F, 36); this.colour.value.toArray(F, 40); F[44] = view.count & 63; F[45] = this.thickness(); d.queue.writeBuffer(this.u, 0, F); const N = this.N ||= new Float32Array(4); N[0] = view.camera.near; N[1] = view.camera.far; d.queue.writeBuffer(this.n, 0, N);
    const e = d.createCommandEncoder(); let p = view.post.pass(e, 'car beams'); p.setPipeline(this.p); p.setBindGroup(0, this.b0); p.dispatchWorkgroups(Math.ceil(w / 16), Math.ceil(h / 16)); p.end(); p = e.beginRenderPass({ label: 'beams join', colorAttachments: [{ view: this.to, loadOp: 'load', storeOp: 'store' }] }); p.setPipeline(this.j); p.setBindGroup(0, this.b1); p.draw(3); p.end(); d.queue.submit([e.finish()]);
  }
}
