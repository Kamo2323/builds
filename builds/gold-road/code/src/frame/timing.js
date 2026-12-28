// Timers of the graphics card, one per pass. Only on when asked for: they cost a little and make garbage.
export class Timing {
  constructor(device, n = 64) { this.d = device; this.n = n; this.set = device.createQuerySet({ type: 'timestamp', count: n }); this.res = device.createBuffer({ size: n * 8, usage: GPUBufferUsage.QUERY_RESOLVE | GPUBufferUsage.COPY_SRC }); this.names = []; this.free = []; this.sum = new Map(); }
  begin() { this.names = []; }
  next(name) { const i = this.names.length * 2; this.names.push(name); return { querySet: this.set, beginningOfPassWriteIndex: i, endOfPassWriteIndex: i + 1 }; }
  end(enc) { const k = this.names.length; if (!k) return null; const b = this.free.pop() || this.d.createBuffer({ size: this.n * 8, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ }); enc.resolveQuerySet(this.set, 0, k * 2, this.res, 0); enc.copyBufferToBuffer(this.res, 0, b, 0, k * 16); return { b, names: this.names }; }
  async read({ b, names }) { await b.mapAsync(GPUMapMode.READ); const t = new BigUint64Array(b.getMappedRange()); const out = {}; names.forEach((n, i) => { out[n] = (out[n] || 0) + Number(t[i * 2 + 1] - t[i * 2]) / 1e6; }); b.unmap(); this.free.push(b); return out; }
}
export const stat = a => { const s = [...a].sort((x, y) => x - y), at = q => s[Math.min(s.length - 1, Math.floor(q * s.length))]; return { mid: at(.5), low: at(.25), slow: at(.95), n: s.length }; };
