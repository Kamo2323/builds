// Playing: the graphics card itself picks, for every picture, which copies of a Flock can be seen and how detailed they are. Before, all 260,000 copies round the camera were drawn, also behind it (30 million triangles).
//   const C = new Cull(ctx, flock); C.run(camera, near)      writes the draw lists, the matrices and iA of all herds. The processor does nothing but one small buffer
// Kept: everything inside the picture, and everything nearer than KEEP metres on all sides, because its shadow is seen. A water mirror asks again for its own view (mirror), with simpler levels because it is a third of the size, and gives the picture its lists back (again).
// Every entry of the draw lists costs the card and the browser time even when it draws nothing (3,400 entries in 4 passes were 5 ms), so the processor strikes out what cannot be seen: it looks at groups of copies (56 m), see roll.
import * as THREE from 'three/webgpu';
const KEEP = 26, ROW = 24, CODE = /* wgsl */`
struct U { eye: vec4f, planes: array<vec4f, 4>, L: vec4f, more: vec4f };
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read> src: array<vec4f>;
@group(0) @binding(2) var<storage, read> flocks: array<vec4i>;
@group(0) @binding(3) var<storage, read> slots: array<vec2u>;
@group(0) @binding(4) var<storage, read_write> args: array<atomic<u32>>;
@group(0) @binding(5) var<storage, read_write> M: array<vec4f>;
@group(0) @binding(6) var<storage, read_write> A: array<vec4f>;
fn seen(p: vec3f, r: f32) -> bool { for (var i = 0; i < 4; i++) { if (dot(u.planes[i].xyz, p) + u.planes[i].w < -r) { return false; } } return true; }
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) id: vec3u) {
  let i = id.x + id.y * 65472u; if (i >= u32(u.more.x)) { return; } let P = src[i * 6u + 4u]; let Q = src[i * 6u + 5u]; let d = P.xyz - u.eye.xyz; let e = dot(d, d); let f = u32(Q.z) * 2u;
  if (e > 8100. && flocks[f + 1u].y > 0 && d.x * Q.x + d.z * Q.y > 3.) { return; }
  if (e > u.more.y && !seen(P.xyz, Q.w)) { return; }
  let g = e * P.w * u.eye.w; var k = 0; if (g >= u.L.x) { k = 1; } if (g >= u.L.y) { k = 2; } if (g >= u.L.z) { k = 3; } if (g >= u.L.w) { k = 4; }
  for (; k < 5; k++) { let s = select(flocks[f][k & 3], flocks[f + 1u].x, k == 4); if (s < 0) { return; } let o = slots[s]; let n = atomicAdd(&args[u32(s) * 5u + 1u], 1u); if (n >= o.y) { atomicSub(&args[u32(s) * 5u + 1u], 1u); continue; }
    let w = o.x + n; let a = src[i * 6u]; let b = src[i * 6u + 1u]; let c = src[i * 6u + 2u]; M[w * 4u] = vec4f(a.x, b.x, c.x, 0.); M[w * 4u + 1u] = vec4f(a.y, b.y, c.y, 0.); M[w * 4u + 2u] = vec4f(a.z, b.z, c.z, 0.); M[w * 4u + 3u] = vec4f(a.w, b.w, c.w, 1.); A[w] = src[i * 6u + 3u]; return; }
}`;
const F4 = new Float32Array(32), _m = new THREE.Matrix4(), _f = new THREE.Frustum();
const GROUP = 56, groupsOf = f => { const by = new Map(); for (let i = 0; i < f.n; i++) { const x = f.P[i * 4], y = f.P[i * 4 + 1], z = f.P[i * 4 + 2], k = (Math.floor(x / GROUP) + 512) * 1048576 + (Math.floor(z / GROUP) + 512) * 1024 + Math.floor(y / GROUP) + 64, m = i * 16, s = f.r * Math.sqrt(Math.max(f.M[m] ** 2 + f.M[m + 1] ** 2 + f.M[m + 2] ** 2, f.M[m + 4] ** 2 + f.M[m + 5] ** 2 + f.M[m + 6] ** 2, f.M[m + 8] ** 2 + f.M[m + 9] ** 2 + f.M[m + 10] ** 2)); let b = by.get(k); if (!b) by.set(k, b = [x, y, z, x, y, z, 0]); b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.min(b[2], z); b[3] = Math.max(b[3], x); b[4] = Math.max(b[4], y); b[5] = Math.max(b[5], z); b[6] = Math.max(b[6], s); }
  const out = new Float32Array(by.size * 5); let o = 0; for (const b of by.values()) { out[o++] = (b[0] + b[3]) / 2; out[o++] = (b[1] + b[4]) / 2; out[o++] = (b[2] + b[5]) / 2; out[o++] = Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2; out[o++] = b[6]; } return out; };
export class Cull {
  constructor(ctx, flock, levels) {
    this.ctx = ctx; this.F = flock; (ctx.culls ||= []).push(this); const d = this.d = ctx.renderer.backend.device, B = GPUBufferUsage, put = (data, usage) => { const b = d.createBuffer({ size: Math.max(16, data.byteLength), usage: usage | B.COPY_DST, mappedAtCreation: true }); new data.constructor(b.getMappedRange()).set(data); b.unmap(); return b; };
    const n = flock.flocks.reduce((a, f) => a + f.n, 0), S = new Float32Array(n * ROW), T = new Int32Array(flock.flocks.length * 8), slots = new Uint32Array(flock.slots.length * 2); let o = 0; this.n = n; flock.slots.forEach((s, i) => { slots[i * 2] = s.seat; slots[i * 2 + 1] = s.room; });
    flock.flocks.forEach((f, fi) => {
      for (let q = 0; q < 5; q++) { let k = f.R[q], s = -1; if (k !== null) for (; k < 5; k++) if (f.slots[k]) { s = f.slots[k].n; break; } if (s < 0 && k !== null) for (k = 4; k >= 0; k--) if (f.slots[k]) { s = f.slots[k].n; break; } T[fi * 8 + (q < 4 ? q : 4)] = s; } T[fi * 8 + 5] = f.N ? 1 : 0; f.groups = groupsOf(f);
      for (let i = 0; i < f.n; i++, o += ROW) { const m = i * 16; for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) S[o + r * 4 + c] = f.M[m + c * 4 + r]; for (let k = 0; k < 4; k++) { S[o + 12 + k] = f.A[i * 4 + k]; S[o + 16 + k] = f.P[i * 4 + k]; } const size = Math.sqrt(Math.max(f.M[m] ** 2 + f.M[m + 1] ** 2 + f.M[m + 2] ** 2, f.M[m + 4] ** 2 + f.M[m + 5] ** 2 + f.M[m + 6] ** 2, f.M[m + 8] ** 2 + f.M[m + 9] ** 2 + f.M[m + 10] ** 2)); if (f.N) { S[o + 20] = f.N[i * 2]; S[o + 21] = f.N[i * 2 + 1]; } S[o + 22] = fi; S[o + 23] = f.r * size; }
    });
    this.groups = new Float32Array(flock.flocks.reduce((a, f) => a + f.groups.length, 0)); { let o = 0; for (const f of flock.flocks) { this.groups.set(f.groups, o); f.from = o; o += f.groups.length; f.to = o; f.groups = null; } } this.T = T; this.used = new Uint8Array(flock.slots.length); this.src = put(S, B.STORAGE); this.flocks = put(T, B.STORAGE); this.slots = put(slots, B.STORAGE); this.u = d.createBuffer({ size: 128, usage: B.UNIFORM | B.COPY_DST }); this.levels = levels; this.zero = new Uint32Array(flock.args.array); for (let i = 1; i < this.zero.length; i += 5) this.zero[i] = 0;
    this.pipe = d.createComputePipeline({ label: 'copies in view', layout: 'auto', compute: { module: d.createShaderModule({ code: CODE }), entryPoint: 'main' } }); this.on = false;
  }
  // the buffers of three.js exist once something was drawn with them
  start() { const be = this.ctx.renderer.backend, F = this.F, L = [F.args, F.M, F.A].map(a => be.get(a)?.buffer); if (L.some(b => !b)) return false; const E = [this.u, this.src, this.flocks, this.slots, ...L].map((buffer, binding) => ({ binding, resource: { buffer } })); this.args = L[0]; this.group = this.d.createBindGroup({ layout: this.pipe.getBindGroupLayout(0), entries: E }); this.on = true; F.owned(); return true; }
  mirror(camera) { return this.on && this.run(camera, this.near * .4, 0, true); }
  again() { if (this.on && this.camera) this.run(this.camera, this.near, undefined, false, this.kept); }
  run(camera, near, keep = KEEP * KEEP, other = false, kept = null) {
    if (!this.on && !this.start()) return false; if (!other) { this.camera = camera; this.near = near; } const q = this.d.queue; _f.setFromProjectionMatrix(_m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem); const e = camera.matrixWorld.elements; F4[0] = e[12]; F4[1] = e[13]; F4[2] = e[14]; F4[3] = 1 / (near * near); for (let i = 0; i < 4; i++) { const p = _f.planes[i]; F4[4 + i * 4] = p.normal.x; F4[5 + i * 4] = p.normal.y; F4[6 + i * 4] = p.normal.z; F4[7 + i * 4] = p.constant; }
    for (let i = 0; i < 4; i++) F4[20 + i] = this.levels[i] ** 2; F4[24] = this.n; F4[25] = keep; q.writeBuffer(this.u, 0, F4); q.writeBuffer(this.args, 0, this.zero);
    if (kept) this.F.herds.forEach((h, i) => { h.m.geometry.indirectOffset = kept[i]; }); else { this.roll(F4[0], F4[1], F4[2], near, keep); if (!other) this.kept = this.F.herds.map(h => h.m.geometry.indirectOffset); }
    const enc = this.d.createCommandEncoder(), p = enc.beginComputePass(); p.setPipeline(this.pipe); p.setBindGroup(0, this.group); const g = Math.ceil(this.n / 64); p.dispatchWorkgroups(Math.min(g, 1023), Math.ceil(g / 1023)); p.end(); q.submit([enc.finish()]); return true;
  }
  // which entries of the draw lists can hold anything for this camera
  roll(x, y, z, near, keep) {
    const U = this.used, T = this.T, L = this.levels, [{ normal: { x: ax, y: ay, z: az }, constant: aw }, { normal: { x: bx, y: by, z: bz }, constant: bw }, { normal: { x: cx, y: cy, z: cz }, constant: cw }, { normal: { x: dx, y: dy, z: dz }, constant: dw }] = _f.planes, K = Math.sqrt(keep), F = this.F.flocks, G = this.groups, n0 = 1 / (1.13 * near), n1 = 1 / (.87 * near), L0 = L[0], L1 = L[1], L2 = L[2], L3 = L[3], lev = v => v < L0 ? 0 : v < L1 ? 1 : v < L2 ? 2 : v < L3 ? 3 : 4; U.fill(0);
    for (let fi = 0; fi < F.length; fi++) { let lo = 9, hi = -1; for (let i = F[fi].from, to = F[fi].to; i < to; i += 5) { const a = G[i], b = G[i + 1], c = G[i + 2], r = G[i + 3], R = r + G[i + 4], p = a - x, q0 = b - y, t = c - z, d = Math.sqrt(p * p + q0 * q0 + t * t); if (d > K + r && (ax * a + ay * b + az * c + aw < -R || bx * a + by * b + bz * c + bw < -R || cx * a + cy * b + cz * c + cw < -R || dx * a + dy * b + dz * c + dw < -R)) continue;
        const l0 = lev((d - r) * n0), l1 = lev((d + r) * n1); if (l0 < lo) lo = l0; if (l1 > hi) hi = l1; if (lo === 0 && hi === 4) break; }
      for (let q = lo; q <= hi + 1 && q < 5; q++) { const s = T[fi * 8 + q]; if (s >= 0) U[s] = 1; } }      // one more: when a list is full the copy goes to the next simpler one
    for (const h of this.F.herds) { const at = []; for (const s of h.own) if (U[s.n]) at.push(s.n * 20); h.m.geometry.indirectOffset = at; } return true;
  }
  async count() { const be = this.ctx.renderer.backend, d = this.d, b = d.createBuffer({ size: this.zero.byteLength, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ }), e = d.createCommandEncoder(); e.copyBufferToBuffer(this.args, 0, b, 0, this.zero.byteLength); d.queue.submit([e.finish()]); await b.mapAsync(GPUMapMode.READ); const a = new Uint32Array(b.getMappedRange()), by = {}, L = {}; this.F.slots.forEach((s, i) => { const t = a[i * 5] / 3 * a[i * 5 + 1] / 1e6, k = s.herd.m.name; by[k] = +((by[k] || 0) + t).toFixed(3); L[s.k] = +((L[s.k] || 0) + t).toFixed(3); }); b.unmap(); b.destroy(); return { by, L, draws: this.used.reduce((a, b) => a + b, 0) }; }
}
