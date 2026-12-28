// Compute and full screen passes on the renderer's own device. Bind groups are made once and kept while their pictures stay the same.
export class Gpu {
  constructor(device) { this.d = device; this.sets = new Map(); this.P = {}; this.desc = {}; this.smp = device.createSampler({ magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear' }); this.wrap = device.createSampler({ magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear', addressModeU: 'repeat', addressModeV: 'repeat', addressModeW: 'repeat' }); this.pass = null; }
  async compute(code, label, entries) { const module = this.d.createShaderModule({ code, label }); await Promise.all(entries.map(async e => { this.P[e] = await this.d.createComputePipelineAsync({ label: label + ' ' + e, layout: 'auto', compute: { module, entryPoint: e } }); })); }
  tex(label, w, h, format = 'rgba16float', depth = 1, dimension = '2d') { return this.d.createTexture({ label, size: [w, h, depth], format, dimension, usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.COPY_SRC }); }
  buffer(label, floats) { return this.d.createBuffer({ label, size: floats * 4, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST }); }
  bind(key, pipe, list) {
    const old = this.sets.get(key); if (old) { let same = true; for (let i = 0; i < list.length; i++) if (old.list[i] !== list[i]) { same = false; break; } if (same) return old.set; }
    const entries = []; list.forEach((x, i) => { if (x) entries.push({ binding: i, resource: x instanceof GPUBuffer ? { buffer: x } : x instanceof GPUTexture ? x.createView() : x }); }); const set = this.d.createBindGroup({ label: key, layout: pipe.getBindGroupLayout(0), entries }); this.sets.set(key, { list: [...list], set }); return set;
  }
  run(pass, name, list, x, y = 1, z = 1, key = name) { const p = this.P[name]; pass.setPipeline(p); pass.setBindGroup(0, this.bind(key, p, list)); pass.dispatchWorkgroups(Math.ceil(x), Math.ceil(y), z); }
  forget() { this.sets.clear(); }
}
