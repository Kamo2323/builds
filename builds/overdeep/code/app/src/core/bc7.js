// Shrinks pictures to a quarter on the graphics card while the game loads. No three.js in here.
// Colour and data go to BC7 (modes 6, 1 and 5, the best one per block), normals to BC5 (x and y, the shader works out z).
import { frame } from './turn.js';
const P16 = ['0011001100110011', '0001000100010001', '0111011101110111', '0001001100110111', '0000000100010011', '0011011101111111', '0001001101111111', '0000000100110111', '0000000000010011', '0011011111111111', '0000000101111111', '0000000000010111', '0001011111111111', '0000000011111111', '0000111111111111', '0000000000001111'].map(s => [...s].reduce((a, c, i) => a | (+c << i), 0));
const CODE = /* wgsl */`
@group(0) @binding(0) var src: texture_2d<f32>;
@group(0) @binding(1) var<storage, read_write> dst: array<vec4u>;
@group(0) @binding(2) var<uniform> U: array<vec4u, 2>; // offset, blocks per row, levels wide, levels high
const PART = array<u32, 16>(${P16.map(v => v + 'u').join(', ')});
var<private> px: array<vec4f, 16>;
var<private> ix: array<u32, 16>;
var<private> kx: array<u32, 16>;
var<private> sa: vec4f; var<private> sb: vec4f; var<private> sw: vec3f;
var<private> best: vec4u; var<private> bestE: f32;
var<private> bits: array<u32, 4>; var<private> at: u32;
fn put(v: u32, n: u32) { let w = at >> 5u; let s = at & 31u; bits[w] |= v << s; if (s + n > 32u) { bits[w + 1u] |= v >> (32u - s); } at += n; }
fn begin() { bits = array<u32, 4>(0u, 0u, 0u, 0u); at = 0u; }
fn wt(j: u32, n: u32) -> f32 { return f32((j * 64u + n / 2u) / n); }
struct Line { a: vec4f, b: vec4f, e: f32 }
fn line(mask: u32, k: vec4f) -> Line { // the main direction of a set of colours, its two ends, and what lies beside it
  var m = vec4f(0); var n = 0.0;
  for (var i = 0u; i < 16u; i++) { if (((mask >> i) & 1u) == 1u) { m += px[i]; n += 1.0; } }
  m /= n; var c = mat4x4f();
  for (var i = 0u; i < 16u; i++) { if (((mask >> i) & 1u) == 1u) { let d = (px[i] - m) * k; c[0] += d * d.x; c[1] += d * d.y; c[2] += d * d.z; c[3] += d * d.w; } }
  let tr = c[0].x + c[1].y + c[2].z + c[3].w; var v = c[0]; var t = c[0].x;
  if (c[1].y > t) { v = c[1]; t = c[1].y; } if (c[2].z > t) { v = c[2]; t = c[2].z; } if (c[3].w > t) { v = c[3]; }
  for (var i = 0u; i < 6u; i++) { v = c * v; let l = max(max(abs(v.x), abs(v.y)), max(abs(v.z), abs(v.w))); if (l < 1e-6) { break; } v /= l; }
  let l = length(v); var r: Line; if (l < 1e-6) { r.a = m; r.b = m; r.e = 0.0; return r; }
  v /= l; var lo = 1e9; var hi = -1e9;
  for (var i = 0u; i < 16u; i++) { if (((mask >> i) & 1u) == 1u) { let d = dot((px[i] - m) * k, v); lo = min(lo, d); hi = max(hi, d); } }
  r.a = clamp(m + v * lo, vec4f(0), vec4f(255)); r.b = clamp(m + v * hi, vec4f(0), vec4f(255)); r.e = max(tr - dot(v, c * v), 0.0); return r;
}
fn pick(mask: u32, a: vec4f, b: vec4f, n: u32, k: vec4f) -> f32 { // nearest step for every pixel, plus the sums for a better pair of ends
  let d = (b - a) * k; let dd = dot(d, d); var e = 0.0; sa = vec4f(0); sb = vec4f(0); sw = vec3f(0);
  for (var i = 0u; i < 16u; i++) { if (((mask >> i) & 1u) == 0u) { continue; }
    var j = 0; if (dd > 0.0) { j = i32(round(clamp(dot((px[i] - a) * k, d) / dd, 0.0, 1.0) * f32(n))); }
    var be = 1e9; var bj = 0u; for (var c = max(j - 1, 0); c <= min(j + 1, i32(n)); c++) { let w = wt(u32(c), n); let t = (px[i] - floor((a * (64.0 - w) + b * w + 32.0) / 64.0)) * k; let q = dot(t, t); if (q < be) { be = q; bj = u32(c); } }
    ix[i] = bj; e += be; let w = wt(bj, n) / 64.0; sa += px[i] * (1.0 - w); sb += px[i] * w; sw += vec3f((1.0 - w) * (1.0 - w), w * (1.0 - w), w * w); }
  return e;
}
fn refit(l: Line) -> Line { let det = sw.x * sw.z - sw.y * sw.y; if (det < 1e-3) { return l; } var r = l; r.a = clamp((sw.z * sa - sw.y * sb) / det, vec4f(0), vec4f(255)); r.b = clamp((sw.x * sb - sw.y * sa) / det, vec4f(0), vec4f(255)); return r; }
fn q6(x: vec4f) -> vec4u { // 7 bits and one shared low bit
  let a = clamp(round(x / 2.0), vec4f(0), vec4f(127)); let b = clamp(round((x - 1.0) / 2.0), vec4f(0), vec4f(127)); let ea = x - a * 2.0; let eb = x - b * 2.0 - 1.0;
  if (dot(ea, ea) <= dot(eb, eb)) { return vec4u(a) * 2u; } return vec4u(b) * 2u + 1u;
}
fn mode6() {
  let k = vec4f(1); var l = line(0xffffu, k);
  for (var it = 0u; it < 3u; it++) {
    var a = q6(l.a); var b = q6(l.b); let e = pick(0xffffu, vec4f(a), vec4f(b), 15u, k);
    if (e < bestE) { bestE = e; let f = ix[0] >= 8u; if (f) { let t = a; a = b; b = t; }
      begin(); put(64u, 7u); for (var c = 0u; c < 4u; c++) { put(a[c] >> 1u, 7u); put(b[c] >> 1u, 7u); } put(a.x & 1u, 1u); put(b.x & 1u, 1u);
      for (var i = 0u; i < 16u; i++) { put(select(ix[i], 15u - ix[i], f), select(4u, 3u, i == 0u)); } best = vec4u(bits[0], bits[1], bits[2], bits[3]); }
    l = refit(l);
  }
}
fn x7(v: vec4u) -> vec4f { return vec4f((v << vec4u(1u)) | (v >> vec4u(6u))); }
fn mode1() { // two groups of colours in one block, only where the picture has no transparency
  let k = vec4f(1, 1, 1, 0); var part = 0u; var pe = 1e18;
  for (var p = 0u; p < 16u; p++) { let e = line(PART[p] ^ 0xffffu, k).e + line(PART[p], k).e; if (e < pe) { pe = e; part = p; } }
  if (pe >= bestE) { return; }
  var ea: array<vec4u, 2>; var eb: array<vec4u, 2>; var ep: array<u32, 2>; var tot = 0.0;
  for (var s = 0u; s < 2u; s++) { let m = select(PART[part] ^ 0xffffu, PART[part], s == 1u); var l = line(m, k); var be = 1e18;
    for (var it = 0u; it < 3u; it++) { var nx: Line = l;
      for (var p = 0u; p < 2u; p++) { let f = f32(p); let a = vec4u(clamp(round((l.a * (127.0 / 255.0) - f) / 2.0), vec4f(0), vec4f(63))); let b = vec4u(clamp(round((l.b * (127.0 / 255.0) - f) / 2.0), vec4f(0), vec4f(63)));
        let e = pick(m, x7(a * 2u + p), x7(b * 2u + p), 7u, k); if (e < be) { be = e; ea[s] = a; eb[s] = b; ep[s] = p; for (var i = 0u; i < 16u; i++) { if (((m >> i) & 1u) == 1u) { kx[i] = ix[i]; } } } nx = refit(l); }
      l = nx; }
    tot += be; }
  if (tot >= bestE) { return; } bestE = tot;
  for (var s = 0u; s < 2u; s++) { if (kx[s * 15u] >= 4u) { let t = ea[s]; ea[s] = eb[s]; eb[s] = t; let m = select(PART[part] ^ 0xffffu, PART[part], s == 1u); for (var i = 0u; i < 16u; i++) { if (((m >> i) & 1u) == 1u) { kx[i] = 7u - kx[i]; } } } }
  begin(); put(2u, 2u); put(part, 6u); for (var c = 0u; c < 3u; c++) { put(ea[0][c], 6u); put(eb[0][c], 6u); put(ea[1][c], 6u); put(eb[1][c], 6u); } put(ep[0], 1u); put(ep[1], 1u);
  for (var i = 0u; i < 16u; i++) { put(kx[i], select(3u, 2u, i == 0u || i == 15u)); } best = vec4u(bits[0], bits[1], bits[2], bits[3]);
}
fn turn(v: vec4f, r: u32) -> vec4f { if (r == 1u) { return v.wyzx; } if (r == 2u) { return v.xwzy; } if (r == 3u) { return v.xywz; } return v; }
fn mode5(r: u32) { // one channel gets its own steps: sharp cut-outs over a coloured leaf, or a data channel that goes its own way
  for (var i = 0u; i < 16u; i++) { px[i] = turn(px[i], r); }
  let k = vec4f(1, 1, 1, 0); let h = vec4f(0, 0, 0, 1); var l = line(0xffffu, k); var g = line(0xffffu, h); var ce = 1e18; var ae = 1e18; var ca: vec4u; var cb: vec4u; var aa: u32; var ab: u32; var jx: array<u32, 16>;
  for (var it = 0u; it < 2u; it++) {
    let a = vec4u(round(l.a * (127.0 / 255.0))); let b = vec4u(round(l.b * (127.0 / 255.0))); let e = pick(0xffffu, x7(a), x7(b), 3u, k); if (e < ce) { ce = e; ca = a; cb = b; for (var i = 0u; i < 16u; i++) { kx[i] = ix[i]; } } l = refit(l);
    let u = round(g.a); let v = round(g.b); let f = pick(0xffffu, u, v, 3u, h); if (f < ae) { ae = f; aa = u32(u.w); ab = u32(v.w); for (var i = 0u; i < 16u; i++) { jx[i] = ix[i]; } } g = refit(g);
  }
  if (ce + ae < bestE) { bestE = ce + ae; let f = kx[0] >= 2u; if (f) { let t = ca; ca = cb; cb = t; } let q = jx[0] >= 2u; if (q) { let t = aa; aa = ab; ab = t; }
    begin(); put(32u, 6u); put(r, 2u); for (var c = 0u; c < 3u; c++) { put(ca[c], 7u); put(cb[c], 7u); } put(aa, 8u); put(ab, 8u);
    for (var i = 0u; i < 16u; i++) { put(select(kx[i], 3u - kx[i], f), select(2u, 1u, i == 0u)); } for (var i = 0u; i < 16u; i++) { put(select(jx[i], 3u - jx[i], q), select(2u, 1u, i == 0u)); } best = vec4u(bits[0], bits[1], bits[2], bits[3]); }
  for (var i = 0u; i < 16u; i++) { px[i] = turn(px[i], r); }
}
fn load(g: vec3u) { let o = g.xy * 4u; let hi = max(U[0].zw, vec2u(1u)) - 1u; for (var i = 0u; i < 16u; i++) { px[i] = round(textureLoad(src, min(o + vec2u(i & 3u, i >> 2u), hi), 0) * 255.0); } }
@compute @workgroup_size(8, 8) fn bc7(@builtin(global_invocation_id) at: vec3u) { let g = vec3u(at.x, at.y + U[1].x, 0u);
  if (any(g.xy * 4u >= max(U[0].zw, vec2u(1u)))) { return; } load(g); bestE = 1e18; var lo = 255.0; for (var i = 0u; i < 16u; i++) { lo = min(lo, px[i].w); }
  mode6(); if (bestE > 8.0) { if (lo == 255.0) { mode1(); } else { mode5(0u); } } if (bestE > 24.0) { mode5(1u); mode5(2u); mode5(3u); }
  dst[U[0].x + g.y * U[0].y + g.x] = best;
}
fn bc4(c: u32) -> vec2u {
  var lo = 255.0; var hi = 0.0; for (var i = 0u; i < 16u; i++) { lo = min(lo, px[i][c]); hi = max(hi, px[i][c]); }
  if (lo == hi) { return vec2u(u32(lo) | (u32(lo) << 8u), 0u); }
  var be = 1e18; var r = vec2u(0u); var a = hi; var b = lo;
  for (var it = 0u; it < 3u; it++) { if (a <= b) { break; } var e = 0.0; var s = vec3f(0); var x = 0.0; var y = 0.0; var w = vec2u(u32(a) | (u32(b) << 8u), 0u); var p = 16u;
    for (var i = 0u; i < 16u; i++) { let j = round(clamp((a - px[i][c]) / (a - b), 0.0, 1.0) * 7.0); let t = j / 7.0; let d = px[i][c] - mix(a, b, t); e += d * d; s += vec3f((1.0 - t) * (1.0 - t), t * (1.0 - t), t * t); x += px[i][c] * (1.0 - t); y += px[i][c] * t;
      let q = u32(j); let id = select(select(q + 1u, 1u, q == 7u), 0u, q == 0u); if (p < 32u) { w.x |= id << p; if (p > 29u) { w.y |= id >> (32u - p); } } else { w.y |= id << (p - 32u); } p += 3u; }
    if (e < be) { be = e; r = w; } let det = s.x * s.z - s.y * s.y; if (det < 1e-4) { break; } a = clamp(round((s.z * x - s.y * y) / det), 0.0, 255.0); b = clamp(round((s.x * y - s.y * x) / det), 0.0, 255.0); }
  return r;
}
@compute @workgroup_size(8, 8) fn bc5(@builtin(global_invocation_id) at: vec3u) { let g = vec3u(at.x, at.y + U[1].x, 0u); if (any(g.xy * 4u >= max(U[0].zw, vec2u(1u)))) { return; } load(g); dst[U[0].x + g.y * U[0].y + g.x] = vec4u(bc4(0u), bc4(1u)); }
`;
const MIP = /* wgsl */`
@group(0) @binding(0) var t: texture_2d<f32>; @group(0) @binding(1) var s: sampler;
struct V { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> V { let q = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); var v: V; v.p = vec4f(q * vec2f(2, -2) + vec2f(-1, 1), 0, 1); v.uv = q; return v; }
@fragment fn fs(v: V) -> @location(0) vec4f { return textureSampleLevel(t, s, v.uv, 0); }`;
const blocks = (a, b) => ({ a, b, x: Math.ceil(a / 4), y: Math.ceil(b / 4), row: Math.ceil(a / 64) * 16 });
export class Packer {
  constructor(device, full = false) { this.d = device; this.full = full; this.bc = !full && device.features.has('texture-compression-bc'); this.pipe = {}; this.bytes = 0; this.raw = 0; this.samp = device.createSampler({ minFilter: 'linear', magFilter: 'linear' }); this.gentle = () => false; this.pool = new Map(); this.spare = 2;
    this.piece = 1 << 20; this.most = 1 << 30; this.alone = false; } // piece: pixels that go to the card at one time, 4 MB. Smaller ones save next to nothing and take longer. most: bytes on the way to the card. alone: one picture after the other
  mip(format) { return this.pipe[format] ||= this.d.createRenderPipelineAsync({ layout: 'auto', vertex: { module: this.mm ||= this.d.createShaderModule({ code: MIP }) }, fragment: { module: this.mm, targets: [{ format }] } }); }
  enc(k) { return this.pipe[k] ||= this.d.createComputePipelineAsync({ layout: 'auto', compute: { module: this.cm ||= this.d.createShaderModule({ code: CODE }), entryPoint: k } }); }
  // Card memory for packing is kept until everything is loaded, because asking for it anew each time stopped the screen for up to 60 ms
  lend(key, make) { const x = this.pool.get(key)?.pop() || make(); x.key = key; return x; }
  give(x) { if (!x) return; const l = this.pool.get(x.key) || this.pool.set(x.key, []).get(x.key); if (this.closed || l.length >= this.spare) x.destroy(); else l.push(x); }
  empty() { for (const l of this.pool.values()) for (const x of l) x.destroy(); this.pool.clear(); }
  close() { this.closed = true; this.empty(); }
  work(w, h, n) { const S = GPUTextureUsage; return this.lend([w, h, n].join(), () => this.d.createTexture({ label: 'packing', size: [w, h], mipLevelCount: n, format: 'rgba8unorm', viewFormats: ['rgba8unorm-srgb'], usage: S.TEXTURE_BINDING | S.COPY_DST | S.RENDER_ATTACHMENT })); }
  // A full card says so late and does not stop anything by itself. Every new thing carries the answer in .sure, and pack() reads them all at the end, because waiting for each one made loading slower
  room(make, used) { this.d.pushErrorScope('out-of-memory'); let l = []; try { l = make(); } finally { const e = this.d.popErrorScope().catch(() => null); for (const x of l) if (x) { x.sure ||= e; used.push(x); } } return l; }
  // waits when too much is on the way. All pictures share one count
  sent(n) { if ((this.fly = (this.fly || 0) + n) < this.most) return null; return this.fence ||= this.d.queue.onSubmittedWorkDone().then(() => { this.fly = 0; this.fence = null; }); }
  async pack(image, o) { const used = [], run = () => this.shrink(image, o, used); let p = this.alone ? (this.last || Promise.resolve()).then(run) : run(); if (this.alone) this.last = p.catch(() => {}); const out = await p, bad = await Promise.all(used.map(x => x.sure)), no = bad.find(Boolean); if (!no) return out;
    out.destroy(); used.forEach((x, i) => { if (!bad[i] || x === out) return; const l = this.pool.get(x.key); if (l?.includes(x)) l.splice(l.indexOf(x), 1); x.destroy(); }); throw Object.assign(new Error('card full: ' + no.message), { full: true }); }
  // sent: called when the whole picture is on its way, the caller can close it then
  // image: ImageBitmap, or { data, width, height } with 4 bytes per pixel. kind: 'bc7' | 'bc5' | 'raw'. layers: pictures stacked from top to bottom become an array. drop: how many of the largest levels are left out.
  // Large pictures go to the card in pieces. Sent as a whole, each 4K picture made the browser keep 64 MB in the page, in the card process and on the card, for good
  async shrink(image, { srgb = false, kind = 'bc7', layers = 1, flipY = false, drop = 0, sent = null } = {}, used = []) {
    const d = this.d, S = GPUTextureUsage, w = image.width, h = image.height / layers, base = srgb ? 'rgba8unorm-srgb' : 'rgba8unorm'; while (drop && (w % (4 << drop) || h % (4 << drop))) drop--; const W = w >> drop, H = h >> drop, N = 1 + Math.floor(Math.log2(Math.max(w, h))), n = N - drop;
    const two = kind === 'bc5' && !this.bc && !this.full; if (!this.bc || W % 4 || H % 4) kind = 'raw'; const small = kind !== 'raw', here = !small && !drop && !two; // here: goes straight to its final place
    const cut = w * h > this.piece && !(w % 8) && !(h % 8), R = cut ? Math.min(h, Math.max(8, Math.floor(this.piece / w) & ~7)) : h, o = cut ? 1 : 0; // o: the work picture starts at this level, level 0 only passes through in pieces
    const lv = []; let off = 0; for (let k = Math.max(o, drop); k < N; k++) { const b = blocks(Math.max(1, w >> k), Math.max(1, h >> k)); lv.push({ ...b, k, off }); off += b.row * b.y; } const piece = blocks(w, R), last = blocks(w, h % R || R), size = Math.max(off, cut && !drop ? piece.row * piece.y : 0) * 16;
    const more = [], [out, M, P, buf] = this.room(() => [d.createTexture({ label: 'picture ' + kind, size: [W, H, layers], mipLevelCount: n, format: kind === 'bc5' ? 'bc5-rg-unorm' : small ? srgb ? 'bc7-rgba-unorm-srgb' : 'bc7-rgba-unorm' : two ? 'rg8unorm' : base, usage: S.TEXTURE_BINDING | S.COPY_DST | (small ? 0 : S.RENDER_ATTACHMENT) }), here ? null : this.work(w >> o, h >> o, N - o), here || !cut ? null : this.work(w, R, 1), small ? this.lend('b' + size, () => d.createBuffer({ size, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC })) : null], used);
    const [mip, put, enc] = await Promise.all([this.mip(base), two ? this.mip('rg8unorm') : this.mip(base), small ? this.enc(kind) : null]), view = (t, m, l, format) => t.createView({ dimension: '2d', baseMipLevel: m, mipLevelCount: 1, baseArrayLayer: l, arrayLayerCount: 1, ...format && { format } });
    const send = (t, l, y, n, at, tl) => image.data ? d.queue.writeTexture({ texture: t, origin: [0, at, tl] }, image.data, { offset: (l * h + y) * w * 4, bytesPerRow: w * 4 }, [w, n]) : d.queue.copyExternalImageToTexture({ source: image, origin: [0, l * h + (flipY ? h - y - n : y)], flipY }, { texture: t, origin: [0, at, tl], premultipliedAlpha: false }, [w, n]);
    const draw = (e, pipe, from, to, box) => { const p = e.beginRenderPass({ colorAttachments: [{ view: to, loadOp: box ? 'load' : 'clear', storeOp: 'store' }] }); if (box) p.setViewport(...box, 0, 1); p.setPipeline(pipe); p.setBindGroup(0, d.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: from }, { binding: 1, resource: this.samp }] })); p.draw(3); p.end(); };
    const jobs = [{ ...piece, off: 0, y0: 0, n: piece.y }, { ...last, off: 0, y0: 0, n: last.y }, ...lv.flatMap(j => Array.from({ length: Math.ceil(j.y / 128) }, (_, i) => ({ ...j, y0: i * 128, n: Math.min(128, j.y - i * 128) })))]; let uni = null; if (small) { const un = new Uint32Array(jobs.length * 64); jobs.forEach((j, i) => un.set([j.off, j.row, j.a, j.b, j.y0], i * 64)); uni = d.createBuffer({ size: un.byteLength, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST }); d.queue.writeBuffer(uni, 0, un); }
    const run = (e, l) => { const p = e.beginComputePass(); p.setPipeline(enc); for (const [i, v] of l) { const j = jobs[i]; p.setBindGroup(0, d.createBindGroup({ layout: enc.getBindGroupLayout(0), entries: [{ binding: 0, resource: v }, { binding: 1, resource: { buffer: buf } }, { binding: 2, resource: { buffer: uni, offset: i * 256, size: 32 } }] })); p.dispatchWorkgroups(Math.ceil(j.x / 8), Math.ceil(j.n / 8)); } p.end(); };
    const store = (e, j, m, y, l) => e.copyBufferToTexture({ buffer: buf, offset: j.off * 16, bytesPerRow: j.row * 16, rowsPerImage: j.y }, { texture: out, mipLevel: m, origin: [0, y, l] }, [j.x * 4, j.y * 4]), go = e => d.queue.submit([e.finish()]);
    const rest = () => this.gentle() ? frame() : this.sent(w * R * 4); // somebody is playing: one piece per picture on the screen. Otherwise only so many that the pieces do not pile up
    for (let l = 0; l < layers; l++) {
      for (let y = 0; y < h; y += R) { const n = Math.min(R, h - y); if (cut) await rest(); if (here) { send(out, l, y, n, y, l); continue; } if (!cut) { send(M, l, 0, h, 0, 0); continue; }
        const P1 = n === R ? P : more[0] ||= this.room(() => [this.work(w, n, 1)], used)[0]; send(P1, l, y, n, 0, 0); const e = d.createCommandEncoder(); if (!drop) { if (small) { const i = n === R ? 0 : 1; run(e, [[i, view(P1, 0, 0, 'rgba8unorm')]]); store(e, jobs[i], 0, y, l); } else draw(e, put, view(P1, 0, 0, base), view(out, 0, l), [0, y, w, n]); } draw(e, mip, view(P1, 0, 0, base), view(M, 0, 0, base), [0, y / 2, w / 2, n / 2]); go(e); }
      if (l === layers - 1) sent?.(); let e = d.createCommandEncoder(); if (here) for (let m = 1; m < n; m++) draw(e, mip, view(out, m - 1, l), view(out, m, l)); else for (let m = 1; m < N - o; m++) draw(e, mip, view(M, m - 1, 0, base), view(M, m, 0, base));
      if (small) { const l2 = jobs.slice(2).map((j, i) => [i + 2, view(M, j.k - o, 0, 'rgba8unorm')]), many = i => jobs[i].x * jobs[i].n; while (l2.length) { const now = [l2.shift()]; let sum = many(now[0][0]); while (l2.length && (!this.gentle() || sum + many(l2[0][0]) <= 131072)) { sum += many(l2[0][0]); now.push(l2.shift()); } if (this.gentle()) { go(e); await rest(); e = d.createCommandEncoder(); } run(e, now); } for (const j of lv) store(e, j, j.k - drop, 0, l); } else if (!here) for (const j of lv) draw(e, put, view(M, j.k - o, 0, base), view(out, j.k - drop, l));
      go(e); if (layers > 1 && !here) await rest(); }
    const sum = f => Array.from({ length: n }, (_, m) => f(Math.max(1, W >> m), Math.max(1, H >> m))).reduce((a, b) => a + b) * layers; this.raw += sum((a, b) => a * b * 4) * 4 ** drop; this.bytes += sum((a, b) => small ? blocks(a, b).x * blocks(a, b).y * 16 : a * b * (two ? 2 : 4)); for (const x of [P, M, buf, ...more]) this.give(x); uni?.destroy(); return out;
  }
}
