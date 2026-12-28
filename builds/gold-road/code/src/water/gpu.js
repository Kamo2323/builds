// Small helper for raw WebGPU work on three's own device: the simulations and the light nets run here, three only reads the finished textures.
import * as THREE from 'three/webgpu';
const T = GPUTextureUsage, B = GPUBufferUsage;
export const HALF = 'rgba16float';
export class Gpu {
  constructor(renderer) { this.renderer = renderer; this.d = renderer.backend.device; this.errors = []; this.made = []; this.timers = null; }
  buffer(bytesOrData, usage = B.STORAGE, label = '') {
    const data = typeof bytesOrData === 'number' ? null : bytesOrData, size = Math.max(16, Math.ceil((data ? data.byteLength : bytesOrData) / 16) * 16);
    const b = this.d.createBuffer({ size, usage: usage | B.COPY_DST | B.COPY_SRC, label }); if (data) this.d.queue.writeBuffer(b, 0, data); this.made.push(b); this.bytes = (this.bytes || 0) + size; return b;
  }
  uniform(floats, label) { const data = new Float32Array(floats), b = this.buffer(floats * 4, B.UNIFORM, label); return { b, data, u: new Uint32Array(data.buffer), push: () => this.d.queue.writeBuffer(b, 0, data) }; }
  // A texture made here and seen by three. filter/wrap are for three's sampler.
  texture(w, h, { format = HALF, mips = 1, usage = T.STORAGE_BINDING | T.TEXTURE_BINDING, filter = true, repeat = false, aniso = 1, label = '' } = {}) {
    const tex = this.d.createTexture({ size: [w, h], format, mipLevelCount: mips, usage: usage | T.COPY_SRC | T.COPY_DST, label }), e = new THREE.ExternalTexture(tex); this.bytes = (this.bytes || 0) + w * h * ({ r8unorm: 1, r16float: 2, rg16float: 4, r32float: 4, rgba16float: 8, rgba32float: 16 }[format] || 4) * (mips > 1 ? 1.33 : 1);
    e.name = label; e.image = { width: w, height: h, depth: 1 }; e.type = format.includes('32float') ? THREE.FloatType : THREE.HalfFloatType; e.format = format.startsWith('rgba') ? THREE.RGBAFormat : format.startsWith('rg') ? THREE.RGFormat : THREE.RedFormat;
    e.minFilter = filter ? (mips > 1 ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter) : THREE.NearestFilter; e.magFilter = filter ? THREE.LinearFilter : THREE.NearestFilter; e.wrapS = e.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; e.anisotropy = aniso; e.generateMipmaps = false; e.colorSpace = THREE.NoColorSpace; e.needsUpdate = true;
    this.made.push(tex); return { gpu: tex, view: tex.createView(), three: e, w, h, mips, mip: i => tex.createView({ baseMipLevel: i, mipLevelCount: 1 }) };
  }
  module(code, label) { const m = this.d.createShaderModule({ code, label }); m.getCompilationInfo().then(i => { for (const x of i.messages) if (x.type === 'error') { const l = code.split('\n'); console.error(`WGSL ${label} ${x.lineNum}: ${x.message}\n${l.slice(Math.max(0, x.lineNum - 2), x.lineNum + 1).join('\n')}`); } }); return m; }
  async compute(code, entryPoint, constants = {}, label = entryPoint) { return this.d.createComputePipelineAsync({ label, layout: 'auto', compute: { module: this.module(code, label), entryPoint, constants } }); }
  group(pipeline, entries, index = 0) { return this.d.createBindGroup({ layout: pipeline.getBindGroupLayout(index), entries: entries.map((r, i) => r === null ? null : ({ binding: i, resource: r instanceof GPUBuffer ? { buffer: r } : r })).filter(Boolean) }); }
  // --- timing, only with ?timing ---
  startTimers(n = 32) { if (!this.d.features.has('timestamp-query')) return; this.timers = { set: this.d.createQuerySet({ type: 'timestamp', count: n * 2 }), n, names: [], out: this.d.createBuffer({ size: n * 16, usage: B.QUERY_RESOLVE | B.COPY_SRC }), free: [], sums: {} }; }
  stamp(name) { const t = this.timers; if (!t || t.names.length >= t.n) return undefined; const i = t.names.push(name) - 1; return { querySet: t.set, beginningOfPassWriteIndex: i * 2, endOfPassWriteIndex: i * 2 + 1 }; }
  resolve(enc) {
    const t = this.timers; if (!t || !t.names.length) return null; const names = t.names; t.names = []; const b = t.free.pop() || this.d.createBuffer({ size: t.n * 16, usage: B.MAP_READ | B.COPY_DST });
    enc.resolveQuerySet(t.set, 0, names.length * 2, t.out, 0); enc.copyBufferToBuffer(t.out, 0, b, 0, names.length * 16);
    return () => b.mapAsync(GPUMapMode.READ).then(() => { const q = new BigUint64Array(b.getMappedRange()); names.forEach((k, i) => (t.sums[k] ||= []).push(Number(q[i * 2 + 1] - q[i * 2]) / 1e6)); b.unmap(); t.free.push(b); }).catch(() => {});
  }
  times() { const o = {}; for (const k in this.timers?.sums || {}) { const a = this.timers.sums[k].slice(5).sort((x, y) => x - y); o[k] = +(a[a.length >> 1] || 0).toFixed(3); } return o; }
  dispose() { for (const x of this.made) x.destroy(); }
}
