// The graphics card chooses the sprigs of one view: which blocks of 64 stand in it, which of their sprigs, how detailed, how the wind bends them. Written by hand in WGSL: five small steps in one pass, next to nothing for the processor.
//   near    looks only at blocks (46,000), choose at the sprigs of the blocks found (its number of groups is written by near), sum lays the lists of all kinds and levels end to end, place fills them.
// What a sprig is, 32 bytes (field.card): place xyz as floats | size 16 bits, chance 16 || turn, four signed bytes | kind 8, shade 8, rank 8, keep 1, on a branch 1, sun left over 6 | colour | branch 16, place on it 10, soft 6 (a petal picked up from the ground: the moment)
// What a view keeps of a chosen one: 32 bytes for the eye (with the picture before), 16 for the sun. See field.corner
import { DIR, TRAVEL, CALM, GUST, noise, wind } from './wind.js'; import { HIDDEN, hidden } from '../frame/hidden.js';
export const BLOCK = 64, U_DYN = 60, KINDS = 64, SLOTS = 768;
const CODE = /* wgsl */`
override SUN: bool = false;
struct Set { planes: array<vec4f, 6>, eye: vec3f, F: f32, now: f32, before: f32, thin: f32, cap: f32, far: f32, leaf: f32, force: f32, only: f32, part: f32, strength: f32, small: f32, more: f32, px: vec4f, size: u32, slots: u32, blocks: u32, petals: u32, levels: u32, fly: u32, frame: u32, crisp: f32, share: array<vec4f, 2>, map: array<vec4u, 16>, tab: array<vec4f, ${KINDS * 2}> };
@group(0) @binding(0) var<uniform> U: Set; @group(0) @binding(1) var<uniform> K: array<vec4u, ${SLOTS}>;
@group(0) @binding(2) var<storage, read> card: array<vec4u>; @group(0) @binding(3) var<storage, read> blocks: array<vec4f>; @group(0) @binding(4) var<storage, read_write> found: array<u32>;
@group(0) @binding(5) var<storage, read_write> C: array<atomic<u32>>; @group(0) @binding(6) var<storage, read_write> vis: array<vec4u>; @group(0) @binding(7) var<storage, read_write> slotOf: array<u32>; @group(0) @binding(8) var<storage, read_write> list: array<u32>;
@group(0) @binding(9) var<storage, read_write> args: array<u32>; @group(0) @binding(10) var<storage, read_write> go: array<atomic<u32>>; @group(0) @binding(11) var<storage, read_write> go2: array<u32>;
@group(0) @binding(12) var<storage, read> bend: array<vec4f>; @group(0) @binding(13) var<storage, read> rest: array<vec4f>; @group(0) @binding(14) var<storage, read> flyWas: array<vec4f>; @group(0) @binding(15) var noise: texture_2d<f32>; @group(0) @binding(16) var smp: sampler;
fn turn(q: vec4f, v: vec3f) -> vec3f { let t = cross(q.xyz, v) * 2.; return v + t * q.w + cross(q.xyz, t); }
fn times(a: vec4f, b: vec4f) -> vec4f { return vec4f(a.w * b.xyz + b.w * a.xyz + cross(a.xyz, b.xyz), a.w * b.w - dot(a.xyz, b.xyz)); }
fn little(r: vec3f) -> vec4f { let h = r * .5; return normalize(vec4f(h, 1. - dot(h, h) * .5)); }
fn S(u: f32, v: f32) -> vec4f { return textureSampleLevel(noise, smp, vec2f(u, v), 0.); }
fn windAt(p: vec3f, t: f32) -> vec3f { let D = vec2f(${DIR.x}, ${DIR.y}); let a = p.x * D.x + p.z * D.y - t * ${TRAVEL}; let c = p.z * D.x - p.x * D.y; let g = smoothstep(.40, .80, S(a / 150., c / 260.).r * .68 + S(a / 47. + .37, c / 70.).g * .32);
  let e = S(a / 17. + p.y * .03, c / 15. + p.y * .05).rg - .5; let s = g * ${GUST} + ${CALM}; let f = s * (e.x * .9 + 1.); let l = s * e.y * .9; return vec3f(f * D.x - l * D.y, e.x * s * .35, f * D.y + l * D.x) * U.strength; }
fn swing(b: u32, k: u32) -> vec3f { return bend[b * 4u + k].xyz; }
fn offset(b: u32, t: f32, k: u32) -> vec3f { if (b == 0u) { return vec3f(0.); } let r = rest[b * 2u + 1u]; let p = u32(r.x); let q = rest[p * 2u + 1u]; return swing(b, k) * (t * t * .55 + t * .45) + swing(p, k) * r.y + swing(u32(q.x), k) * q.y; }
fn lean(y: vec3f, w: vec3f, soft: f32, g: f32, hz: f32, ph: f32, t: f32) -> vec3f { return cross(y, w * (soft * .020) + vec3f(sin(t * hz * 6.2832 + ph), sin(t * hz * 5.1 + ph * 1.7), cos(t * hz * 5.7 + ph * 2.3)) * (g * soft * .0125)); }
// a turn in 30 bits: the largest of the four numbers is left out
fn small4(p: vec4f) -> u32 { let a = abs(p); var k = 0u; if (a.y > a[k]) { k = 1u; } if (a.z > a[k]) { k = 2u; } if (a.w > a[k]) { k = 3u; } let q = p * select(-1., 1., p[k] >= 0.); var v = q.xyz; if (k == 0u) { v = q.yzw; } else if (k == 1u) { v = q.xzw; } else if (k == 2u) { v = q.xyw; }
  let u = vec3u(clamp(round((v * .7071 + .5) * 1023.), vec3f(0.), vec3f(1023.))); return u.x | (u.y << 10u) | (u.z << 20u) | (k << 30u); }
@compute @workgroup_size(64) fn near(@builtin(global_invocation_id) id: vec3u) {
  let b = id.x; if (b >= U.blocks) { return; } let s = blocks[b * 2u]; let k = blocks[b * 2u + 1u]; if (s.w < 0.) { return; } let flags = bitcast<u32>(k.w);
  if (SUN) { if (((flags & 1u) != 0u && U.petals == 0u) || k.x * .98 > U.part) { return; } }
  let d = distance(s.xyz, U.eye) - s.w; if (d > U.far) { return; }
  for (var p = 0u; p < select(6u, 4u, SUN); p++) { if (dot(U.planes[p].xyz, s.xyz) + U.planes[p].w < -s.w) { return; } }
  // a flower wall seen from elsewhere than its far picture was taken from (bake.js) keeps its sprigs longer
  var more = 1.; if (!SUN && (flags & 4u) != 0u) { let a = f32((flags >> 16u) & 255u) * .0245437; let v = normalize(U.eye.xz - s.xz); more = mix(bitcast<f32>(U.frame), 1., smoothstep(.86, .97, dot(v, vec2f(cos(a), sin(a))))); }
  if (!SUN) { let P = k.y * U.F * max(max(U.crisp, U.more * more), 1.) / max(d, .3) / U.small; let l = min(1., P * P * U.thin); if (l < k.z) { return; } let c = max(U.cap, f32((flags >> 8u) & 255u)); if (min(1., l * c * c * select(1., 3.2, (flags & 2u) != 0u)) + .001 - k.x * .96 < .0095) { return; } } //hid near
  found[atomicAdd(&go[0], 1u)] = b | (u32((more - 1.) * 256.) << 20u);
}
// petals: blocks beside the car, and a sixty-fourth of all others, so that what was picked up comes back
@compute @workgroup_size(64) fn lift(@builtin(global_invocation_id) id: vec3u) {
  let b = id.x; if (b >= U.blocks || b * 64u < U.fly) { return; } let s = blocks[b * 2u]; if (s.w < 0. || (bitcast<u32>(blocks[b * 2u + 1u].w) & 1u) == 0u) { return; }
  if (distance(s.xyz, U.eye) - s.w < U.far || (b & 63u) == (U.frame & 63u)) { found[atomicAdd(&go[0], 1u)] = b; }
}
@compute @workgroup_size(64) fn choose(@builtin(workgroup_id) g3: vec3u, @builtin(local_invocation_index) j: u32) {
  let fd = found[g3.x]; let more = U.more * (1. + f32(fd >> 20u) / 256.); let i = (fd & 0xfffffu) * 64u + j; let a = card[i * 2u]; let size = f32(a.w & 0xffffu) / 16384.; if (size <= 0.) { return; } let m = card[i * 2u + 1u]; let id = m.y & 255u; let tab = U.tab[id * 2u]; if (tab.w < 0. && m.w != 0u) { return; }
  let p = bitcast<vec3f>(a.xyz); let r = tab.y * size + .25; let d = distance(p, U.eye); if (d > U.far) { return; }
  for (var k = 0u; k < select(6u, 4u, SUN); k++) { if (dot(U.planes[k].xyz, p) + U.planes[k].w < -r) { return; } } //hid choose
  let seed = f32(a.w >> 16u) / 65535.; let soft = f32(m.w >> 26u) / 31.5; let rank = f32((m.y >> 16u) & 255u) / 255.; let kind = U.map[id >> 2u][id & 3u]; if (kind > 254u) { return; } var slot = kind; var lam = 1.; var show = 1.;
  if (SUN) { if (rank * .98 > U.part || (tab.w < 0. && U.petals == 0u)) { return; } }
  else {
    if (U.only >= 0. && f32((m.y >> 25u) & 1u) != U.only) { return; }
    let px = tab.x * size * U.F * select(select(U.crisp, more, tab.w < 4.8), 1. / U.leaf, tab.w <= 0.) / max(d, .3) * (seed * .16 + .92); lam = min(1., px / U.small * (px / U.small) * U.thin); if (lam < U.tab[id * 2u + 1u].x) { return; } let c = max(tab.w, U.cap);
    // whole sprigs go once the leaves have grown as far as they may: the skin behind takes over. Sprigs on the outline (keep) stay longer
    show = smoothstep(0., .12, min(1., lam * c * c * select(1., 3.2, ((m.y >> 24u) & 1u) != 0u)) + .001 - rank * .96); if (show < .02) { return; }
    var l = 0u; if (px <= U.px.x) { l = 1u; } if (px <= U.px.y) { l = 2u; } if (px <= U.px.z) { l = 3u; for (var k = 4u; k < U.levels; k++) { if (lam < U.share[(k - 4u) >> 2u][(k - 4u) & 3u]) { l = k; } } } if (U.force >= 0.) { l = u32(U.force); } slot = kind * U.levels + l;
  }
  let n = atomicAdd(&C[0], 1u); if (n >= U.size) { return; } atomicAdd(&C[2u + slot], 1u); slotOf[n] = slot;
  // bend: the sprig rides on its branch, leans with the wind and trembles
  let q = normalize(unpack4x8snorm(m.x)); let b = m.w & 0xffffu; let t = f32((m.w >> 16u) & 1023u) / 1023.; let still = soft == 0.; let on = !still || b > 0u; var off = vec3f(0.); var now = q; var g = 0.; let y = turn(q, vec3f(0., 1., 0.)); let hz = seed * 1.6 + 1.7; let ph = seed * 40.; var w = vec3f(0.);
  if (on && tab.w >= 0.) { off = offset(b, t, 0u); w = windAt(p, U.now); g = length(w); now = times(little(lean(y, w, soft, g, hz, ph, U.now)), q); }
  var s = size * show; if (!SUN && i < U.fly) { s *= smoothstep(.45, 1.15, d); } let shake = u32(clamp(g * soft * 12.75, 0., 255.)); let o2 = off * .5; let zs = pack2x16snorm(vec2f(o2.z, 0.)) | (u32(clamp(s * 16384., 0., 65535.)) << 16u);
  if (SUN) { vis[n] = vec4u(i | (shake << 24u), pack2x16snorm(o2.xy), zs, small4(now)); return; }
  var was = off; var old = now; if (i < U.fly) { was = flyWas[i].xyz - p; } else if (on) { was = offset(b, t, 2u); old = times(little(lean(y, w, soft, g, hz, ph, U.before)), q); }
  let dp = was - off; let dq = times(old, vec4f(-now.xyz, now.w)); let dr = vec3u(clamp(round(dq.xyz * sign(dq.w + 1e-9) * 1022. * 2.) + 511., vec3f(0.), vec3f(1022.)));
  vis[n * 2u] = vec4u(i | (shake << 24u), pack2x16snorm(o2.xy), zs, pack2x16snorm(now.xy)); vis[n * 2u + 1u] = vec4u(pack2x16snorm(now.zw), pack2x16snorm(dp.xy), pack2x16snorm(vec2f(dp.z, 0.)) | (u32(round(lam * 65535.)) << 16u), dr.x | (dr.y << 10u) | (dr.z << 20u));
}
@compute @workgroup_size(1) fn sum() {
  var at = 0u; for (var s = 0u; s < U.slots; s++) { let n = atomicExchange(&C[2u + s], 0u); let k = K[s]; args[s * 5u] = k.x; args[s * 5u + 1u] = n; args[s * 5u + 2u] = k.y; args[s * 5u + 3u] = k.z; args[s * 5u + 4u] = at; atomicStore(&C[2u + U.slots + s], at); at += n; }
  let n = min(atomicExchange(&C[0], 0u), U.size); atomicStore(&C[1], n); go2[0] = (n + 63u) / 64u; go2[1] = 1u; go2[2] = 1u; atomicStore(&go[0], 0u);
}
@compute @workgroup_size(64) fn place(@builtin(global_invocation_id) id: vec3u) { let n = id.x; if (n >= atomicLoad(&C[1])) { return; } list[atomicAdd(&C[2u + U.slots + slotOf[n]], 1u)] = n; }
`;
// playing: the same sum by 128 hands at once instead of one that walks through up to 768 kinds one after the other. Same numbers in the same places
const SUM = /* wgsl */`
var<workgroup> W0: array<u32, 128>; var<workgroup> W1: array<u32, 128>;
@compute @workgroup_size(128) fn sum(@builtin(local_invocation_index) i: u32) {
  var c: array<u32, ${SLOTS / 128}>; var own = 0u; for (var k = 0u; k < ${SLOTS / 128}u; k++) { let s = i * ${SLOTS / 128}u + k; if (s < U.slots) { c[k] = atomicExchange(&C[2u + s], 0u); own += c[k]; } }
  var x = own; W0[i] = x; workgroupBarrier();
  for (var j = 0u; j < 7u; j++) { let d = 1u << j; if ((j & 1u) == 0u) { if (i >= d) { x += W0[i - d]; } W1[i] = x; } else { if (i >= d) { x += W1[i - d]; } W0[i] = x; } workgroupBarrier(); }
  var at = x - own; for (var k = 0u; k < ${SLOTS / 128}u; k++) { let s = i * ${SLOTS / 128}u + k; if (s < U.slots) { let q = K[s]; args[s * 5u] = q.x; args[s * 5u + 1u] = c[k]; args[s * 5u + 2u] = q.y; args[s * 5u + 3u] = q.z; args[s * 5u + 4u] = at; atomicStore(&C[2u + U.slots + s], at); at += c[k]; } }
  if (i == 0u) { let n = min(atomicExchange(&C[0], 0u), U.size); atomicStore(&C[1], n); go2[0] = (n + 63u) / 64u; go2[1] = 1u; go2[2] = 1u; atomicStore(&go[0], 0u); }
}
`, ONEBYONE = CODE.slice(CODE.indexOf('@compute @workgroup_size(1) fn sum()'), CODE.indexOf('@compute @workgroup_size(64) fn place('));
export class Choose {
  constructor(field, renderer) { this.f = field; this.r = renderer; const d = this.d = renderer.backend.device; const H = this.hidden = field.ctx ? hidden(field.ctx) : null; /* playing: leaves behind something else stay out of the eye's list */ const m = d.createShaderModule({ label: 'choose the leaves', code: H ? HIDDEN(1) + CODE.replace(ONEBYONE, SUM).replace('//hid near', 'if (!SUN && hid(s.xyz, s.w)) { return; }').replace('//hid choose', 'if (!SUN && hid(p, r)) { return; }') : CODE }), pipe = (entryPoint, constants) => d.createComputePipeline({ label: 'leaves, ' + entryPoint, layout: 'auto', compute: { module: m, entryPoint, constants } });
    this.P = { eye: [pipe('near', { SUN: 0 }), pipe('choose', { SUN: 0 })], sun: [pipe('near', { SUN: 1 }), pipe('choose', { SUN: 1 })], sum: pipe('sum'), place: pipe('place'), lift: null }; this.pipe = pipe; this.smp = d.createSampler({ magFilter: 'linear', minFilter: 'linear', addressModeU: 'repeat', addressModeV: 'repeat' }); renderer.initTexture(noise); this.noise = renderer.backend.get(noise).texture.createView();
    this.fix = this.raw(1600, 'leaves, nothing'); }
  raw(size, label, usage = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC) { return this.d.createBuffer({ label, size, usage }); }
  // the buffer behind one of three's lists. indirect: numbers of groups or draws
  gpu(a, indirect) { const b = this.r.backend; if (!b.get(a).buffer) indirect ? b.createIndirectStorageAttribute(a) : b.createStorageAttribute(a); return b.get(a).buffer; }
  bind(pipe, map, use) { return this.d.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: use.map(k => ({ binding: k, resource: k === 15 ? this.noise : k === 16 ? this.smp : { buffer: map[k] } })) }); }
  // U: numbers of a view. The first 60 are sent for every picture
  set(kinds, map, table) { const F = new Float32Array(U_DYN + KINDS + KINDS * 8), I = new Uint32Array(F.buffer); I.fill(255, U_DYN, U_DYN + KINDS); map.forEach((k, id) => { if (k >= 0) I[U_DYN + id] = k; }); F.set(table, U_DYN + KINDS); const buf = this.d.createBuffer({ label: 'leaves, numbers', size: F.byteLength, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST }); this.d.queue.writeBuffer(buf, 0, F); return { F, I, buf }; }
  prepare(v) {
    const f = this.f, sun = v.kind === 'sun', B = { 2: this.gpu(f.card), 3: f.blockBuf, 12: this.gpu(f.bend), 13: this.gpu(f.rest), 14: f.flyPrev ? this.gpu(f.flyPrev) : this.fix }; v.U = this.set(v.ids, v.map, f.tableArray); v.kinds = this.d.createBuffer({ label: 'leaves, shapes', size: SLOTS * 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const go = this.raw(12, 'leaves, groups', GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST), go2 = this.raw(12, 'leaves, groups 2', GPUBufferUsage.STORAGE | GPUBufferUsage.INDIRECT | GPUBufferUsage.COPY_DST); this.d.queue.writeBuffer(go, 0, new Uint32Array([0, 1, 1])); this.d.queue.writeBuffer(go2, 0, new Uint32Array([0, 1, 1]));
    Object.assign(B, { 0: v.U.buf, 1: v.kinds, 4: this.raw(Math.ceil(f.MAXI / BLOCK) * 4, 'leaves, blocks found'), 5: this.raw((2 + v.slots * 2) * 4, 'leaves, counts'), 6: this.gpu(v.vis), 7: this.raw(v.size * 4, 'leaves, kinds'), 8: this.gpu(v.list), 9: this.gpu(v.args, true), 10: go, 11: go2 }); v.B = B; v.own = [v.U.buf, v.kinds, B[4], B[5], B[7], go, go2];
    const [near, choose] = this.P[v.kind]; v.bound = [[near, this.bind(near, B, [0, 3, 4, 10]), 0], [choose, this.bind(choose, B, [0, 2, 4, 5, 6, 7, 12, 13, 14, 15, 16]), go], [this.P.sum, this.bind(this.P.sum, B, [0, 1, 5, 9, 10, 11]), 1], [this.P.place, this.bind(this.P.place, B, [0, 5, 7, 8]), go2]]; void sun; return v;
  }
  // which petals the car may lift. found and go belong to petals.js
  lifter(found, go) { const f = this.f, U = this.set([], new Int32Array(0), f.tableArray), p = this.P.lift ||= this.pipe('lift'), g = this.bind(p, { 0: U.buf, 3: f.blockBuf, 4: this.gpu(found), 10: this.gpu(go, true) }, [0, 3, 4, 10]); return { U, p, g, go: this.gpu(go, true) }; }
  liftNow(l, pos, reach, frame) { const { F, I, buf } = l.U; F[24] = pos.x; F[25] = pos.y; F[26] = pos.z; F[32] = reach; I[46] = this.f.blocks; I[49] = this.f.fly || 0; I[50] = frame; const q = this.d.queue; q.writeBuffer(buf, 0, F, 0, U_DYN); q.writeBuffer(l.go, 0, ONE); const e = this.d.createCommandEncoder(), c = this.pass(e, 'petals beside the car'); c.setPipeline(l.p); c.setBindGroup(0, l.g); c.dispatchWorkgroups(Math.ceil(this.f.blocks / 64)); c.end(); q.submit([e.finish()]); }
  pass(e, label) { const p = this.f.ctx.view?.post; return p ? p.pass(e, label) : e.beginComputePass({ label }); }
  numbers(v) { const f = this.f, u = f.u, { F, I } = v.U, lod = f.lod; for (let p = 0; p < 6; p++) { const q = v.planes.array[p]; F[p * 4] = q.x; F[p * 4 + 1] = q.y; F[p * 4 + 2] = q.z; F[p * 4 + 3] = q.w; } const e = u.eye.value; F[24] = e.x; F[25] = e.y; F[26] = e.z; F[27] = u.F.value; F[28] = u.now.value; F[29] = u.before.value; F[30] = u.thin.value; F[31] = u.cap.value; F[32] = u.far.value; F[33] = v.forceLevel.value >= 0 ? 1 : u.leaf.value; F[34] = v.forceLevel.value; F[51] = F[34] >= 0 ? 1 : u.crisp.value; F[35] = u.only.value; F[50] = F[34] >= 0 ? 1 : u.turned.value; F[36] = v.part; F[37] = wind.strength.value; F[38] = lod.small; F[39] = F[34] >= 0 ? 1 : u.wall.value; F.set(lod.px, 40);
    I[44] = v.size; I[45] = v.slots; I[46] = f.blocks; I[47] = v.petals ? 1 : 0; I[48] = v.levels; I[49] = f.fly || 0; F.set(f.share.slice(4), 52); this.d.queue.writeBuffer(v.U.buf, 0, F, 0, U_DYN); }
  run(views, label = 'choosing the leaves') { if (!views.length) return; const H = this.hidden; if (H && views.some(v => v.main)) H.aim(this.f.ctx.camera); const e = this.d.createCommandEncoder(), c = this.pass(e, label); for (const v of views) { this.numbers(v); for (const [p, g, n] of v.bound) { c.setPipeline(p); c.setBindGroup(0, g); if (H && p !== this.P.sum && p !== this.P.place) c.setBindGroup(1, H.group(p, 1, !!v.main)); if (typeof n === 'number') c.dispatchWorkgroups(n || Math.ceil(this.f.blocks / 64)); else c.dispatchWorkgroupsIndirect(n, 0); } } if (H && views.some(v => v.main)) H.strike(c); c.end(); this.d.queue.submit([e.finish()]); }
}
const ONE = new Uint32Array([0, 1, 1]);
