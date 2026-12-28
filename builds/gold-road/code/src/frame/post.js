// Runs the shaders of wgsl.js on the renderer's own device, in one go per picture. No three.js objects in here, nothing is made per picture except the command list itself.
import * as W from './wgsl.js';
const C = GPUShaderStage.COMPUTE, FR = GPUShaderStage.FRAGMENT, T = GPUTextureUsage, B = GPUBufferUsage, LEVELS = 6;
export class Post {
  constructor(device, canvasFormat) {
    this.d = device; this.format = canvasFormat; this.F = new Float32Array(W.FRAME_FLOATS); this.w = this.h = 0; this.sets = new Map(); this.timing = null; this.passes = 0;
    this.frame = device.createBuffer({ label: 'frame', size: W.FRAME_FLOATS * 4, usage: B.UNIFORM | B.COPY_DST });
    this.hist = device.createBuffer({ label: 'light steps', size: 256, usage: B.STORAGE | B.COPY_DST }); this.expo = device.createBuffer({ label: 'exposure', size: 32, usage: B.STORAGE | B.COPY_SRC | B.COPY_DST });
    this.smp = device.createSampler({ magFilter: 'linear', minFilter: 'linear' });
    const tex = (label, size, fmt = 'rgba16float', dimension = '2d') => device.createTexture({ label, size, dimension, format: fmt, usage: T.TEXTURE_BINDING | T.STORAGE_BINDING | T.COPY_SRC });
    this.tex = tex; this.cellA = tex('light grid a', W.GRID, undefined, '3d'); this.cellB = tex('light grid b', W.GRID, undefined, '3d'); this.flatA = tex('light flat a', W.GRID.slice(0, 2)); this.flatB = tex('light flat b', W.GRID.slice(0, 2)); this.flatC = tex('light flat c', W.GRID.slice(0, 2));
  }
  async build() {
    const d = this.d, mod = (code, label) => d.createShaderModule({ code, label }), jobs = [], P = this.P = {};
    const comp = (name, code, entry, constants) => jobs.push(d.createComputePipelineAsync({ label: name, layout: 'auto', compute: { module: code, entryPoint: entry, constants } }).then(p => { P[name] = p; }));
    const m = mod(W.meter, 'meter'), b = mod(W.blur, 'blur'), g = mod(W.glow, 'glow'), l = mod(W.grid, 'local light'), f = mod(W.final, 'final');
    for (const e of ['gather', 'settle']) comp(e, m, e); for (const e of ['tiles', 'spread', 'smear']) comp(e, b, e); for (const e of ['first', 'down', 'up']) comp(e, g, e); for (const e of ['splat', 'soften', 'across', 'along']) comp(e, l, e);
    this.finalLayout = d.createBindGroupLayout({ entries: [{ binding: 0, visibility: FR, buffer: {} }, ...[1, 2, 4].map(i => ({ binding: i, visibility: FR, texture: {} })), ...[3, 5].map(i => ({ binding: i, visibility: FR, texture: { viewDimension: '3d' } })), { binding: 6, visibility: FR, sampler: {} }, { binding: 7, visibility: FR, buffer: { type: 'read-only-storage' } }] });
    const layout = d.createPipelineLayout({ bindGroupLayouts: [this.finalLayout] }), draw = (name, format, entryPoint) => jobs.push(d.createRenderPipelineAsync({ label: name, layout, vertex: { module: f, entryPoint: 'vs' }, fragment: { module: f, entryPoint, targets: [{ format }] } }).then(p => { P[name] = p; }));
    draw('final', this.format, 'fs'); draw('final8', 'rgba8unorm', 'plain'); draw('film8', 'rgba8unorm', 'fs'); draw('final16', 'rgba16float', 'plain'); await Promise.all(jobs);
  }
  // full: the smoothed picture. scene, depth, motion: what the main pass drew. one: 1x1 exposure for the smoothing
  size(w, h) {
    if (w === this.w && h === this.h) return; this.w = w; this.h = h; for (const t of this.own || []) t.destroy(); this.sets.clear(); const own = this.own = [], add = t => (own.push(t), t), tw = Math.ceil(w / W.TILE), th = Math.ceil(h / W.TILE);
    this.tileA = add(this.tex('motion tiles a', [tw, th])); this.tileB = add(this.tex('motion tiles b', [tw, th])); this.smeared = add(this.tex('after motion blur', [w, h]));
    this.D = []; this.U = []; for (let i = 0, a = w, b = h; i < LEVELS; i++) { a = Math.max(1, a >> 1); b = Math.max(1, b >> 1); this.D.push(add(this.tex('glow down ' + i, [a, b]))); if (i < LEVELS - 1) this.U.push(add(this.tex('glow up ' + i, [a, b]))); }
  }
  bind(key, pipe, list, group = 0) {                          // a bind group is made once and kept while its pictures stay the same
    const old = this.sets.get(key); if (old) { let same = true; for (let i = 0; i < list.length; i++) if (old.list[i] !== list[i]) { same = false; break; } if (same) return old.set; }
    const set = this.d.createBindGroup({ label: key, layout: pipe.isLayout ? pipe.layout : pipe.getBindGroupLayout(group), entries: list.flatMap((x, i) => x ? [{ binding: i, resource: x instanceof GPUBuffer ? { buffer: x } : x instanceof GPUTexture ? x.createView() : x }] : []) });
    this.sets.set(key, { list: [...list], set }); return set;
  }
  run(pass, key, name, list, x, y = 1, z = 1) { const p = this.P[name]; pass.setPipeline(p); pass.setBindGroup(0, this.bind(key, p, list)); pass.dispatchWorkgroups(x, y, z); }
  pass(enc, name) { return enc.beginComputePass(this.timing ? { label: name, timestampWrites: this.timing.next(name) } : (DESC[name] ||= { label: name })); }
  upload() { this.d.queue.writeBuffer(this.frame, 0, this.F); }
  meter(enc, scene, depth, one) { const p = this.pass(enc, 'meter'); this.run(p, 'gather', 'gather', [this.frame, scene, depth, this.hist], Math.ceil(this.sw / 64), Math.ceil(this.sh / 64)); this.run(p, 'settle', 'settle', [this.frame, null, null, this.hist, this.expo, one], 1); p.end(); }
  // moved: only with the enlarger of the game (grow.js), way and distance of each point in one picture. Its two pictures take turns, so every list of bindings is there twice (two)
  blur(enc, full, depth, motion, moved = null) {
    const two = second(full), p = this.pass(enc, 'motion blur'), tw = this.tileA.width, th = this.tileA.height, { frame: f } = this;
    this.run(p, 'tiles' + two, 'tiles', [f, full, null, motion, null, this.tileA], Math.ceil(tw / 4), Math.ceil(th / 4)); this.run(p, 'spread', 'spread', [null, null, null, null, this.tileA, this.tileB], Math.ceil(tw / 4), Math.ceil(th / 4));
    this.run(p, 'smear' + two, 'smear', moved ? [f, full, null, null, this.tileB, this.smeared, this.smp, moved] : [f, full, depth, motion, this.tileB, this.smeared, this.smp], Math.ceil(this.w / 8), Math.ceil(this.h / 8)); p.end(); return this.smeared;
  }
  glow(enc, full) {
    const p = this.pass(enc, 'glow'), { D, U, smp, expo } = this, g = t => [Math.ceil(t.width / 8), Math.ceil(t.height / 8)];
    this.run(p, 'g0' + (full === this.smeared) + second(full), 'first', [null, full, null, D[0], smp, expo], ...g(D[0])); for (let i = 1; i < LEVELS; i++) this.run(p, KEYS[i], 'down', [null, D[i - 1], null, D[i], smp], ...g(D[i]));
    for (let i = LEVELS - 2; i >= 0; i--) this.run(p, KEYS[10 + i], 'up', [null, D[i], i === LEVELS - 2 ? D[i + 1] : U[i + 1], U[i], smp], ...g(U[i])); p.end();
  }
  local(enc) {
    const p = this.pass(enc, 'local light'), [x, y, z] = W.GRID; this.run(p, 'splat', 'splat', [null, this.D[1], null, this.cellA, null, this.flatA, this.expo], Math.ceil(x / 8), Math.ceil(y / 4)); this.run(p, 'soften', 'soften', [null, null, this.cellA, this.cellB], x / 4, y / 4, z / 4);
    this.run(p, 'across', 'across', [null, null, null, null, this.flatA, this.flatB], x / 8, y / 4); this.run(p, 'along', 'along', [null, null, null, null, this.flatB, this.flatC], x / 8, y / 4); p.end();
  }
  final(enc, view, full, lut, kind = 'final') {
    const desc = this.timing ? { label: 'final', colorAttachments: [{ view, loadOp: 'clear', storeOp: 'store' }], timestampWrites: this.timing.next('final') } : (LAST.colorAttachments[0].view = view, LAST), p = enc.beginRenderPass(desc);
    p.setPipeline(this.P[kind]); p.setBindGroup(0, this.bind('final' + (full === this.smeared) + second(full), { isLayout: true, layout: this.finalLayout }, [this.frame, full, this.U[0], this.cellB, this.flatC, lut, this.smp, this.expo])); p.draw(3); p.end();
  }
}
const second = t => t.label === 'gathered 1' ? 'b' : '', DESC = {}, KEYS = Array.from({ length: 20 }, (_, i) => 'glow' + i), LAST = { label: 'final', colorAttachments: [{ view: null, loadOp: 'clear', storeOp: 'store' }] };
