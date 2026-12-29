// Runs everything that moves water: calm waves, rings, the flood, the light nets. One command list per frame, no memory made per frame.
import { Gpu } from './gpu.js'; import { Stir } from './stir.js';
import fftCode from './wgsl/fft.wgsl'; import ambCode from './wgsl/ambient.wgsl'; import ripCode from './wgsl/ripple.wgsl'; import floCode from './wgsl/flood.wgsl'; import carCode from './wgsl/carry.wgsl'; import netCode from './wgsl/nets.wgsl'; import blitCode from './wgsl/blit.wgsl'; import mipCode from './wgsl/mip.wgsl';
import { L as LEVEL } from '../shared/level.js'; const U = GPUBufferUsage, X = GPUTextureUsage, NETS = new Map(); let turns = 0; // the lists of net corners are the same for every water (6 MB each)
function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
// Spectrum of one tile, scaled so the slopes have a mean square of 1. The strength is set later by a number.
function spectrum(N, L, { lo, hi, peak, wind, spread, seed }) {
  const r = rng(seed), g = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r()), H = new Float32Array(N * N * 2), out = new Float32Array(N * N * 4); let sum = 0;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const nx = i < N / 2 ? i : i - N, nz = j < N / 2 ? j : j - N, kx = nx * 2 * Math.PI / L, kz = nz * 2 * Math.PI / L, k = Math.hypot(kx, kz), a = g(), b = g(); if (!k || Math.abs(nx) === N / 2 || Math.abs(nz) === N / 2) continue;
    const lam = 2 * Math.PI / k; if (lam < lo || lam > hi) continue;
    const edge = Math.min(1, (lam - lo) / (lo * .5)) * Math.min(1, (hi - lam) / (hi * .3)), x = Math.log(lam / peak), dir = Math.cos(Math.atan2(kz, kx) - wind), fan = .10 + .90 * Math.pow(Math.max(dir, 0), 2 * spread) + .25 * Math.pow(Math.max(-dir, 0), 2 * spread);
    const slope = Math.exp(-x * x / (2 * (x > 0 ? .35 : .75) ** 2)) * edge * Math.sqrt(fan) / k, amp = slope / k; H[(j * N + i) * 2] = a * amp; H[(j * N + i) * 2 + 1] = b * amp; sum += 2 * k * k * amp * amp * (a * a + b * b);
  }
  const s = 1 / Math.sqrt(sum); for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const p = j * N + i, m = ((N - j) % N) * N + (N - i) % N; out[p * 4] = H[p * 2] * s; out[p * 4 + 1] = H[p * 2 + 1] * s; out[p * 4 + 2] = H[m * 2] * s; out[p * 4 + 3] = -H[m * 2 + 1] * s; }
  return out;
}
export class Sim {
  constructor(renderer, o) {
    const g = this.g = new Gpu(renderer); this.o = o; this.time = 0;
    this.N = o.rippleCells; this.cell = o.rippleCell; this.nx = o.nx; this.nz = o.nz;
    this.amb = [0, 1].map(i => g.texture(256, 256, { mips: 8, repeat: true, aniso: 8, label: 'water calm ' + i }));
    this.rip = g.texture(this.N, this.N, { mips: 5, repeat: true, aniso: 4, label: 'water rings' }); this.bub = g.texture(this.N, this.N, { repeat: true, label: 'water bubbles' });
    this.fa = g.texture(o.nx, o.nz, { label: 'flood level' }); this.fb = g.texture(o.nx, o.nz, { label: 'flood slope' }); this.fc = g.texture(o.nx, o.nz, { label: 'flood wet' });
    this.turn = turns++; this.nets = o.nets.map((n, i) => ({ ...n, tex: g.texture(n.res, n.res, { format: 'r16float', mips: 5, repeat: n.up === 2, usage: X.RENDER_ATTACHMENT | X.TEXTURE_BINDING | X.COPY_SRC, aniso: 4, label: 'light net ' + n.name }), u: g.uniform(16, 'net ' + i), at: [0, 0] }));
    this.splats = new Float32Array(64 * 8); this.nSplats = 0; this.touched = false; this.stir = new Stir(this.N * this.cell / 2); this.floodOn = false; this.gate = { q: 0, jet: 0, silt: 0 }; this.bodies = []; this.back = { busy: 0, data: new Float32Array((o.nx / 4) * (o.nz / 4) * 4), fresh: false }; this.wetTop = new Float32Array((o.nx / 4) * (o.nz / 4)).fill(-99);
  }
  async init(sunlit, moving) {
    const g = this.g, d = g.d, o = this.o, N = this.N, LOG = Math.log2(N), M = 256;
    const seed = o.calm; const h0 = new Float32Array(M * M * 8); h0.set(spectrum(M, seed.l0, seed.big)); h0.set(spectrum(M, seed.l1, seed.small), M * M * 4);
    this.bH0 = g.buffer(h0, U.STORAGE, 'spectrum'); this.bA = g.buffer(M * M * 16, U.STORAGE, 'calm'); this.uA = g.uniform(4, 'calm u'); this.bR = g.buffer(N * N * 16, U.STORAGE, 'rings'); this.uR = g.uniform(12, 'rings u'); this.bFo = g.buffer(N * N * 4, U.STORAGE, 'bubbles'); this.bS = g.buffer(this.splats.byteLength, U.STORAGE, 'splats');
    const n = o.nx * o.nz; this.bG = g.buffer(n * 8, U.STORAGE, 'ground'); this.bF = [0, 1].map(i => g.buffer(n * 16, U.STORAGE, 'flood ' + i)); this.bP = [0, 1].map(i => g.buffer(n * 16, U.STORAGE, 'carried ' + i)); this.bE = g.buffer(n * 8, U.STORAGE, 'drawn'); this.uF = g.uniform(72, 'flood u'); this.bK = g.buffer((o.nx / 4) * (o.nz / 4) * 16, U.STORAGE, 'readback');
    this.maps = [0, 1, 2].map(() => ({ b: d.createBuffer({ size: this.bK.size, usage: U.MAP_READ | U.COPY_DST }), free: true }));
    this.rep = d.createSampler({ addressModeU: 'repeat', addressModeV: 'repeat', magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear' }); this.clp = d.createSampler({ magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear' });
    const c = (code, e, k, l) => g.compute(code, e, k, l), f = (nn, col, sign, scale) => c(fftCode, 'fft', { N: nn, LOG: Math.log2(nn), COL: col, SIGN: sign, SCALE: scale }, `fft ${nn} ${col} ${sign}`);
    const nm = g.module(netCode, 'nets'), bm = g.module(blitCode, 'blit');
    const P = this.p = {}; const jobs = { spectrum: c(ambCode, 'spectrum'), ambWrite: c(ambCode, 'put'), ar: f(M, 0, 1, 1), ac: f(M, 1, 1, 1), inject: c(ripCode, 'inject', { N }), evolve: c(ripCode, 'evolve', { N }), ripWrite: c(ripCode, 'put', { N }), fr: f(N, 0, -1, 1 / N), fc: f(N, 1, -1, 1 / N), ir: f(N, 0, 1, 1), ic: f(N, 1, 1, 1), step: c(floCode, 'advance'), carry: c(carCode, 'carry'), spread: c(carCode, 'spread'), show: c(carCode, 'show'), down: c(mipCode, 'down'),
      net: d.createRenderPipelineAsync({ label: 'nets', layout: 'auto', vertex: { module: nm, entryPoint: 'vs' }, fragment: { module: nm, entryPoint: 'fs', targets: [{ format: 'r16float', blend: { color: { srcFactor: 'one', dstFactor: 'one' }, alpha: { srcFactor: 'one', dstFactor: 'one' } } }] }, primitive: { topology: 'triangle-list' } }),
      blit: d.createRenderPipelineAsync({ label: 'blit', layout: 'auto', vertex: { module: bm, entryPoint: 'vs' }, fragment: { module: bm, entryPoint: 'fs', targets: [{ format: 'r16float' }] } }) };
    await Promise.all(Object.entries(jobs).map(async ([k, v]) => { P[k] = await v; }));
    const G = this.b = {}; G.spectrum = g.group(P.spectrum, [this.uA.b, this.bH0, this.bA]); G.ambWrite = g.group(P.ambWrite, [null, null, this.bA, this.amb[0].mip(0), this.amb[1].mip(0)]); G.ar = g.group(P.ar, [this.bA]); G.ac = g.group(P.ac, [this.bA]);
    G.inject = g.group(P.inject, [this.uR.b, this.bR, this.bS, this.fa.view, this.clp, null, this.bFo]); G.evolve = g.group(P.evolve, [this.uR.b, this.bR]); G.ripWrite = g.group(P.ripWrite, [null, this.bR, null, null, null, this.rip.mip(0), this.bFo, this.bub.view]); for (const k of ['fr', 'fc', 'ir', 'ic']) G[k] = g.group(P[k], [this.bR]);
    G.step = [0, 1].map(i => g.group(P.step, [this.uF.b, this.bG, this.bF[i], this.bF[1 - i]]));
    G.carry = [0, 1].map(s => [0, 1].map(i => g.group(P.carry, [this.uF.b, this.bG, this.bF[s], this.bP[i], this.bP[1 - i]])));
    G.spread = [0, 1].map(s => g.group(P.spread, [this.uF.b, this.bG, this.bF[s], null, null, null, null, null, null, this.bE])); G.show = [0, 1].map(s => [0, 1].map(i => g.group(P.show, [this.uF.b, this.bG, this.bF[s], null, this.bP[i], this.fa.view, this.fb.view, this.fc.view, this.bK, this.bE])));
    this.downs = [...this.amb, this.rip].map(t => Array.from({ length: t.mips - 1 }, (_, i) => ({ g: g.group(P.down, [t.mip(i), t.mip(i + 1)]), n: Math.max(1, Math.ceil((t.w >> (i + 1)) / 8)) })));
    this.uW = g.uniform(16, 'nets world'); G.netWorld = null; this.setSunlit(sunlit, moving);
    for (const n of this.nets) { n.bind = g.group(P.net, [n.u.b]); n.pass = { colorAttachments: [{ view: n.tex.mip(0), clearValue: { r: 0, g: 0, b: 0, a: 0 }, loadOp: 'clear', storeOp: 'store' }], timestampWrites: undefined }; n.down = Array.from({ length: n.tex.mips - 1 }, (_, i) => ({ g: g.group(P.blit, [n.tex.mip(i), n.up === 2 ? this.rep : this.clp]), pass: { colorAttachments: [{ view: n.tex.mip(i + 1), loadOp: 'clear', storeOp: 'store', clearValue: { r: 0, g: 0, b: 0, a: 0 } }] } })); }
    this.index = {}; for (const m of new Set(this.nets.map(n => n.cells))) { if (NETS.has(m)) { this.index[m] = NETS.get(m); continue; } const a = new Uint32Array((m - 1) * (m - 1) * 6); let k = 0; for (let j = 0; j < m - 1; j++) for (let i = 0; i < m - 1; i++) { const q = j * m + i; a[k++] = q; a[k++] = q + 1; a[k++] = q + m; a[k++] = q + 1; a[k++] = q + m + 1; a[k++] = q + m; } NETS.set(m, this.index[m] = { b: g.buffer(a, U.INDEX, 'net index'), n: a.length }); g.made.pop(); }
    this.side = 0; this.carried = 0;
  }
  setSunlit(tex, moving) { this.b.netWorld = this.g.group(this.p.net, [this.uW.b, this.rep, this.clp, this.amb[0].view, this.amb[1].view, this.rip.view, this.fa.view, this.fb.view, tex.createView(), moving.createView()], 1); }
  // ground: Float32Array of nx*nz*2 (height, kind). level: starting water height, or null for dry
  setGround(ground, level, dust = 1) {
    const n = this.nx * this.nz, s = new Float32Array(n * 4), p = new Float32Array(n * 4); this.ground = ground;
    for (let i = 0; i < n; i++) { const z = ground[i * 2], solid = ground[i * 2 + 1] === 1; s[i * 4] = solid || level === null ? z : Math.max(z, level); p[i * 4 + 2] = level === null ? -50 : level; p[i * 4 + 3] = level !== null && level > z ? 0 : dust; }
    const q = this.g.d.queue; q.writeBuffer(this.bG, 0, ground); for (const b of this.bF) q.writeBuffer(b, 0, s); for (const b of this.bP) q.writeBuffer(b, 0, p); this.dirty = 2; this.gate.q = 0; this.wetTop.fill(-99);
    for (let j = 0; j < this.nz / 4; j++) for (let i = 0; i < this.nx / 4; i++) { const a = (j * 4 + 2) * this.nx + i * 4 + 2, k = (j * this.nx / 4 + i) * 4, z = ground[a * 2]; this.back.data[k] = s[a * 4]; this.back.data[k + 1] = this.back.data[k + 2] = 0; this.back.data[k + 3] = Math.max(0, s[a * 4] - z); } this.soak();
  }
  splat(x, z, r, h, px = 0, pz = 0, v = 0, foam = 0) { if (this.nSplats >= 64) return; this.touched = true; const least = this.cell * 1.9; if (r < least) { const k = r / least; h *= k; foam *= k; r = least; } const a = this.splats, i = this.nSplats++ * 8; a[i] = x; a[i + 1] = z; a[i + 2] = r; a[i + 3] = h; a[i + 4] = px; a[i + 5] = pz; a[i + 6] = v; a[i + 7] = foam; }
  run(dt, f) {      // f: focus x z, look x z, sun, depth, level, switches
    const g = this.g, d = g.d, o = this.o, P = this.p, G = this.b, N = this.N; this.time += dt; if (g.timers === null && f.timing) g.startTimers();
    const uA = this.uA; uA.data[0] = this.time; uA.data[1] = f.depth; uA.data[2] = o.calm.l0; uA.data[3] = o.calm.l1; uA.push();
    const enc = d.createCommandEncoder(); let c;
    const go = (p, b, x, y = 1) => { c.setPipeline(p); c.setBindGroup(0, b); c.dispatchWorkgroups(x, y); };
    // Playing: from 30 m on the calm waves are worked out every second picture, the waters in turn. There they move less than a point of the picture in between
    this.beat = (this.beat || 0) + 1; if (o.film || this.time < 1 || (f.far || 0) < 30 || this.floodOn || (this.beat + this.turn) % 2 === 0) { c = enc.beginComputePass({ timestampWrites: g.stamp('calm') }); go(P.spectrum, G.spectrum, 32, 32); go(P.ar, G.ar, 256); go(P.ac, G.ac, 256); go(P.ambWrite, G.ambWrite, 32, 32); for (const t of [0, 1]) for (const m of this.downs[t]) go(P.down, m.g, m.n, m.n); c.end(); }
    // Playing: rings are only made 13 m round the eye, and a net ends size / 2 + lead from it. What cannot reach the water from where the eye is waits (a water seen from the road cost .7 ms this way). While nothing is in the square of the rings it stays all zero and is not worked out (stir.js)
    if (o.film) { if (this.nSplats > 0) this.touched = true; } else this.touched = this.stir.look(this.splats, this.nSplats, f.x, f.z, this.time);
    const far = o.film || this.time < 1 ? 0 : f.far || 0; if (f.on.rings !== false && far < 14 && (this.touched || this.time < 1)) {
      const R = this.uR, ox = Math.round(f.x / this.cell) - N / 2, oz = Math.round(f.z / this.cell) - N / 2, I = new Int32Array(R.data.buffer, 0, 2); I[0] = ox; I[1] = oz; R.u[2] = N; R.u[3] = this.nSplats; R.data[4] = this.cell; R.data[5] = dt; R.data[6] = f.depth; R.data[7] = o.ringLoss; R.data[8] = o.x0; R.data[9] = o.z0; R.data[10] = o.w; R.data[11] = o.h; R.push(); if (this.nSplats) d.queue.writeBuffer(this.bS, 0, this.splats, 0, this.nSplats * 8); this.nSplats = 0;
      c = enc.beginComputePass({ timestampWrites: g.stamp('rings') }); go(P.inject, G.inject, N / 8, N / 8); go(P.fr, G.fr, N); go(P.fc, G.fc, N); go(P.evolve, G.evolve, N / 8, N / 8); go(P.ir, G.ir, N); go(P.ic, G.ic, N); go(P.ripWrite, G.ripWrite, N / 8, N / 8); for (const m of this.downs[2]) go(P.down, m.g, m.n, m.n); c.end();
    } else if (!o.film) this.nSplats = 0;      // their moment is over, they must not all come at once later
    if (this.stir.wipe) { this.stir.wipe = false; enc.clearBuffer(this.bR); enc.clearBuffer(this.bFo); c = enc.beginComputePass(); go(P.ripWrite, G.ripWrite, N / 8, N / 8); for (const m of this.downs[2]) go(P.down, m.g, m.n, m.n); c.end(); }
    // Playing: a water without a gate never floods. When its level stands, the six lists of the flood (70 MB for the hall) are let go
    if (!o.film && !o.gate && !this.floodOn && this.dirty === 0 && this.bF && !this.still) { this.still = true; for (const b of [...this.bF, ...this.bP, this.bE, this.bG]) { b.destroy(); g.made.splice(g.made.indexOf(b), 1); } }
    if (!this.still && (this.floodOn || this.dirty > 0)) {
      const u = this.uF, q = u.data, wx = Math.ceil(this.nx / 8), wz = Math.ceil(this.nz / 8), steps = this.floodOn ? o.floodSteps : 0; u.u[0] = this.nx; u.u[1] = this.nz; q[2] = o.cell; q[3] = dt / Math.max(1, steps); q[4] = o.x0; q[5] = o.z0; q[6] = f.level; q[7] = this.time;
      q[8] = this.gate.q; q[9] = this.gate.jet; q[10] = this.gate.jet ? this.gate.q / this.gate.jet : 0; q[11] = this.gate.silt; q[12] = o.gateDir?.[0] || 0; q[13] = o.gateDir?.[1] || 0; const nb = Math.min(4, this.bodies.length); u.u[14] = nb; q[15] = dt; q[16] = o.foamLife; q[17] = o.siltLife; q[18] = o.dryRate; q[19] = o.foamGain;
      for (let i = 0; i < nb; i++) { const b = this.bodies[i], k = 20 + i * 12; q[k] = b.x; q[k + 1] = b.z; q[k + 2] = Math.cos(b.yaw); q[k + 3] = Math.sin(b.yaw); q[k + 4] = b.hl; q[k + 5] = b.hw; q[k + 6] = b.press; q[k + 7] = b.drag; q[k + 8] = b.vx; q[k + 9] = b.vz; } u.push();
      c = enc.beginComputePass({ timestampWrites: g.stamp('flood') }); for (let i = 0; i < steps; i++) { go(P.step, G.step[this.side], wx, wz); this.side ^= 1; }
      go(P.carry, G.carry[this.side][this.carried], wx, wz); this.carried ^= 1; go(P.spread, G.spread[this.side], wx, wz); go(P.show, G.show[this.side][this.carried], wx, wz); c.end(); this.dirty--;
      const m = this.maps.find(m => m.free); if (m) { m.free = false; enc.copyBufferToBuffer(this.bK, 0, m.b, 0, this.bK.size); this.mapNow = m; }
    }
    if (this.spray) { this.spray.quiet = this.floodOn ? 0 : this.spray.quiet + dt; if (this.spray.quiet < 3 && this.spray.on) this.spray.before(enc, dt, f); this.spray.group.visible = this.spray.quiet < 3 && this.spray.on; }
    if (this.floaters?.on) this.floaters.before(enc, dt);
    if (f.on.nets !== false) {
      const w = this.uW.data; w[0] = o.x0; w[1] = o.z0; w[2] = o.w; w[3] = o.h; w[4] = o.calm.l0; w[5] = o.calm.l1; w[6] = f.calm0; w[7] = f.calm1; w[8] = o.calm.turn[0]; w[9] = o.calm.turn[1]; w[10] = o.film ? 0 : o.netDepth; w[12] = N * this.cell; w[13] = f.movX; w[14] = f.movZ; w[15] = f.movSize; this.uW.push(); this.frame = (this.frame || 0) + 1;
      const slowly = far > 20 ? 3 : far > 3 ? 2 : 1;      // playing, seen from the bank or from a road over it: every second or third picture, the nets of all waters in turn. One net is five passes, there were up to 37 in a picture
      for (const [i, n] of this.nets.entries()) {
        const e = o.film ? n.every : Math.max(n.every * LEVEL.c.nets, slowly); if (e > 1 && this.frame % e !== (o.film ? n.turn : (i + this.turn) % e) && this.frame > 4 || n.up !== 2 && far > n.size / 2 + n.lead + 8) continue; const u = n.u.data, snap = n.size / n.res * 4; n.at[0] = Math.round((f.cx + f.dx * n.lead) / snap) * snap; n.at[1] = Math.round((f.cz + f.dz * n.lead) / snap) * snap;
        u[0] = n.at[0]; u[1] = n.at[1]; u[2] = n.size; u[3] = n.res; u[4] = f.sun[0]; u[5] = f.sun[1]; u[6] = f.sun[2]; u[7] = n.up; u[8] = n.high; u[9] = n.gain; u[10] = n.lod0; u[11] = n.lod1; u[12] = n.ripple; u[13] = n.flood; u[14] = f.depth; u[15] = n.cells; n.u.push();
        n.pass.timestampWrites = g.stamp(n.name); let r = enc.beginRenderPass(n.pass); r.setPipeline(P.net); r.setBindGroup(0, n.bind); r.setBindGroup(1, G.netWorld); r.setIndexBuffer(this.index[n.cells].b, 'uint32'); r.drawIndexed(this.index[n.cells].n); if (i === 0) this.floaters?.shade(r); r.end();
        for (const m of n.down) { r = enc.beginRenderPass(m.pass); r.setPipeline(P.blit); r.setBindGroup(0, m.g); r.draw(3); r.end(); }
      }
    }
    const after = g.resolve(enc); d.queue.submit([enc.finish()]); after?.();
    if (this.mapNow) { const m = this.mapNow; this.mapNow = null; m.b.mapAsync(GPUMapMode.READ).then(() => { this.back.data.set(new Float32Array(m.b.getMappedRange())); m.b.unmap(); m.free = true; this.back.fresh = true; this.soak(); }).catch(() => {}); }
  }
  // How high the water stood lately, half metre cells. Dries slowly
  soak() { const D = this.back.data, W = this.wetTop, d = (this.time - (this.soaked ?? this.time)) * this.o.dryRate; this.soaked = this.time; for (let i = 0; i < W.length; i++) W[i] = Math.max(W[i] - d, D[i * 4 + 3] > .003 ? D[i * 4] : -99); }
  wetness(x, y, z) { const o = this.o, w = this.nx / 4, i = Math.floor((x - o.x0) / o.cell / 4), j = Math.floor((z - o.z0) / o.cell / 4); if (i < 0 || j < 0 || i >= w || j >= this.nz / 4) return 0; return Math.min(1, Math.max(0, (this.wetTop[j * w + i] + .05 - y) / .08)); }
  // Water level, speed and depth from the last pictures sent back (two or three frames old), half metre cells, blended
  probe(x, z, out) {
    const o = this.o, w = this.nx / 4, h = this.nz / 4, c = o.cell * 4, fx = Math.min(w - 1.001, Math.max(0, (x - o.x0) / c - .625)), fz = Math.min(h - 1.001, Math.max(0, (z - o.z0) / c - .625)), i = fx | 0, j = fz | 0, a = fx - i, b = fz - j, D = this.back.data; let W = 0, L = 0, U = 0, V = 0, H = 0;
    for (let q = 0; q < 4; q++) { const k = ((j + (q >> 1)) * w + i + (q & 1)) * 4, t = (q & 1 ? a : 1 - a) * (q >> 1 ? b : 1 - b); H += t * D[k + 3]; if (D[k + 3] > .002) { W += t; L += t * D[k]; U += t * D[k + 1]; V += t * D[k + 2]; } }
    out.level = W > 0 ? L / W : -99; out.vx = W > 0 ? U / W : 0; out.vz = W > 0 ? V / W : 0; out.depth = H; return out;
  }
  dispose() { this.g.dispose(); }
}
