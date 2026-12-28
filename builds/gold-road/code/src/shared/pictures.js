// One loader for the big pictures while playing: small levels first (the game can begin with them), sharper ones later in the background, a level blends in over .3 s. Film: not used, today's files and readers stay.
//   const [A, B] = await pictures([{ name: 'concrete/a', srgb: true }, { name: 'concrete/b' }]);       three.js textures, already on the card with their small levels. What stands in one call blends in together
//   options per picture: srgb, wrap, aniso, wrapT. Files: public/<part>/web/, made by tools/pack/pictures.mjs. Sizes and order: the table MOST below
// How it works: the picture is made on the card once, in its final size (MOST by L.mem), only the small levels are filled, and the sampler is not allowed below them (lodMinClamp). A sharper level is written in strips, then the limit slides down. So no new texture, no new shader, nothing twice on the card, and nothing stays with the processor.
//   P.whole()     everything is there and sharp (for pictures in tests)      P.list     what stands where      P.size(name)     side of the largest level that will come
import * as THREE from 'three/webgpu'; import { get, files } from './files.js'; import { unpack, drop } from './unpack.js'; import { L } from './level.js';
// largest side for L.mem 0, 1, 2 and when it comes: [up to this side, rank of the file (6 and above: after the start, lower first)]
const MOST = {
  'her/suit-colour': [[2048, 2048, 1024], [1024, 6.12], [2048, 6.95]],
  'her/suit-normal': [[2048, 2048, 1024], [1024, 6.12], [2048, 6.95]],
  'her/suit-data': [[2048, 2048, 1024], [1024, 6.12], [2048, 6.95]],
  'her/head-colour': [[1024, 1024, 1024], [1024, 6.11]],
  'her/head-normal': [[1024, 1024, 1024], [1024, 6.11]],
  'her/head-data': [[512, 512, 512]],
  'her/gear-colour': [[2048, 1024, 1024], [1024, 6.16], [2048, 7.05]],
  'her/gear-normal': [[2048, 1024, 1024], [1024, 6.16], [2048, 7.05]],
  'her/gear-data': [[2048, 1024, 1024], [1024, 6.16], [2048, 7.05]],
  'her/arms-colour': [[1024, 1024, 1024], [1024, 6.17]],
  'her/arms-normal': [[1024, 1024, 1024], [1024, 6.17]],
  'her/arms-data': [[512, 512, 512], [512, 6.17]],
  'concrete/a': [[2048, 1024, 1024], [512, 6], [1024, 6.2], [2048, 7]], 'concrete/b': [[2048, 1024, 1024], [512, 6], [1024, 6.2], [2048, 7]], 'concrete/d': [[1024, 1024, 512], [512, 6.4], [1024, 6.7]], 'concrete/n': [[512, 512, 512], [512, 6.03]],
  'buildings/a': [[1024, 1024, 512], [512, 6.3], [1024, 6.6]], 'buildings/b': [[1024, 1024, 512], [512, 6.3], [1024, 6.6]], 'buildings/n': [[1024, 1024, 512], [1024, 6.6]], 'buildings/sign': [[2048, 1024, 1024], [1024, 6.5], [2048, 6.9]],
  'buildings/far0': [[128, 64, 64], [128, 6.8]], 'buildings/far1': [[128, 64, 64], [128, 6.8]], 'buildings/far2': [[128, 64, 64], [128, 6.8]],
  'effects/c': [[512, 512, 256], [256, 6.5], [512, 6.8]], 'effects/n': [[512, 512, 256], [256, 6.5], [512, 6.8]], 'car/leather': [[2048, 1024, 512], [512, 6.4], [1024, 6.7], [2048, 7.2]], 'car/leather_n': [[2048, 1024, 512], [512, 6.4], [1024, 6.7], [2048, 7.2]], 'car/seat': [[2048, 1024, 512], [512, 6.4], [1024, 6.7], [2048, 7.2]], 'car/grunge': [[1024, 512, 256], [512, 6.4], [1024, 6.7]], 'car/carbon': [[512, 512, 256]],
  'car/light_shut': [[2048, 2048, 1024], [1024, 6.2], [2048, 6.8]], 'car/light_open': [[2048, 2048, 1024], [1024, 6.2], [2048, 6.8]], 'car/cave_shut': [[512, 512, 512]], 'car/cave_open': [[512, 512, 512]],
  'plants/lit': [[10544, 5272, 5272], [2636, 6.02], [5272, 6.1], [10544, 6.9]], 'plants/own': [[10544, 5272, 5272], [2636, 6.02], [5272, 6.1], [10544, 6.9]], 'plants/bark_c': [[1024, 1024, 512], [512, 6.3], [1024, 6.6]], 'plants/bark_n': [[1024, 1024, 512], [512, 6.3], [1024, 6.6]], 'plants/veins': [[512, 512, 512], [512, 6.04]],      // lit and own: the pictures of the far flower walls, 4096 wide
  'light/clouds': [[8192, 4096, 4096], [2048, 6.01], [4096, 6.1], [8192, 7.1]] };
// Their first file is smaller still (tools/pack/first-pictures.mjs): 1.9 instead of 6.7 MB before the first drive, the rest is there two seconds later
const FILE = { 'concrete/n': 'n1', 'plants/lit': 'lit1', 'plants/own': 'own1', 'plants/veins': 'veins1', 'light/clouds': 'clouds1' };
// Screens up to about 1300 lines never show the difference to these, not even two metres before a wall (compared 25 December, docs/pictures.md): 78 MB less to fetch, 100 MB less on the card
const ENOUGH = { 'concrete/a': 1024, 'concrete/b': 1024, 'light/clouds': 4096 }, lines = () => Math.max(innerHeight * (globalThis.devicePixelRatio || 1), 0);
const FORMAT = { bc7: [THREE.RGBA_BPTC_Format, THREE.UnsignedByteType], bc6h: [THREE.RGB_BPTC_UNSIGNED_Format, THREE.HalfFloatType], rgba8: [THREE.RGBAFormat, THREE.UnsignedByteType] };
const BUDGET = 4, FADE = 300, STEPS = 5; let r = null, running = false, busy = 0; const jobs = [], fades = [], waiting = new Set();
export const P = { files, list: [], bundles: new Set(), faults: [], stats: { bytes: 0, uploadMs: 0, worst: 0, bindMs: 0, binds: 0 }, size: n => Math.min((MOST[n] ||= [[1e9, 1e9, 1e9]])[0][L.mem], lines() > 1300 ? 1e9 : ENOUGH[n] || 1e9), whole: () => busy ? new Promise(ok => waiting.add(ok)) : Promise.resolve() };
const done = () => { if (--busy === 0) { for (const f of waiting) f(); waiting.clear(); } };
// ctx.js hands over the renderer. The samplers of three.js know no lower limit, so textures with .clampLevel get their own here
export function bind(renderer) {
  r = renderer; const B = r._renderBundle; r._renderBundle = function (b, ...z) { P.bundles.add(b.bundleGroup); return B.call(this, b, ...z); }; const U = r.backend.textureUtils, was = U.updateSampler; (globalThis.G ||= {}).pictures = P;
  U.updateSampler = function (b) { const t = b.texture, c = t.clampLevel; if (!c) return was.call(this, b); const key = `from ${c} ${t.minFilter}-${t.magFilter}-${t.wrapS}-${t.wrapT}-${t.anisotropy}`; let s = this._samplerCache.get(key);
    if (!s) { const m = [this._convertFilterMode(t.minFilter), this._convertFilterMode(t.magFilter), this._convertMipmapFilterMode(t.minFilter)]; s = { sampler: r.backend.device.createSampler({ label: key, addressModeU: this._convertAddressMode(t.wrapS), addressModeV: this._convertAddressMode(t.wrapT), minFilter: m[0], magFilter: m[1], mipmapFilter: m[2], maxAnisotropy: m.every(x => x === 'linear') ? t.anisotropy : 1, lodMinClamp: c }), usedTimes: 0 }; this._samplerCache.set(key, s); }
    const d = r.backend.get(b); if (d.sampler !== s.sampler) { this._releaseSampler(d); d.samplerKey = key; d.sampler = s.sampler; s.usedTimes++; } return key; };
}
const card = t => r.backend.get(t).texture;
// one strip of one layer of one level. bc: blocks of 4 x 4 with 16 bytes
function strip(j) {
  const { s, level, layer, data, at } = j, bc = s.head.format !== 'rgba8', w = Math.max(1, s.head.w >> level), h = Math.max(1, s.head.h >> level), row = bc ? Math.ceil(w / 4) * 16 : w * 4, rows = bc ? Math.ceil(h / 4) : h, n = Math.min(rows - j.y, Math.max(1, Math.floor(524288 / row)));
  r.backend.device.queue.writeTexture({ texture: card(s.t), mipLevel: level - s.shift, origin: { x: 0, y: j.y * (bc ? 4 : 1), z: layer } }, data, { offset: at + j.y * row, bytesPerRow: row, rowsPerImage: n }, { width: bc ? Math.ceil(w / 4) * 4 : w, height: n * (bc ? 4 : 1), depthOrArrayLayers: 1 }); j.y += n; P.stats.bytes += n * row; return j.y >= rows;
}
const layersOf = (s, pieces, out) => pieces.flatMap(([level, first, n], i) => Array.from({ length: n }, (_, k) => ({ s, level, layer: first + k, data: out[i], at: k * out[i].byteLength / n, y: 0 })));
async function open(url, o) { const b = await get(url, o), n = new DataView(b).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); return [head, b, 4 + n]; }
const fill = async (b, from, pieces) => unpack(b, pieces.map(p => [from + p[3], p[4], p[5]]));
export async function pictures(list, { rank = 2 } = {}) {
  const group = await Promise.all(list.map(async o => {
    const [part, own] = o.name.split('/'), base = `/${part}/web/`, [head, b, from] = await open(`${base}${FILE[o.name] || own}.pic`, { rank }), side = Math.max(head.w, head.h), shift = Math.max(0, Math.log2(side / P.size(o.name))), mine = head.pieces.filter(p => p[0] >= shift), out = await fill(b, from, mine), w = head.w >> shift, h = head.h >> shift, n = head.levels - shift;
    // stand-ins instead of the data: three.js only counts them and makes the empty picture, dataReady keeps it from filling it
    const mips = Array.from({ length: n }, (_, i) => ({ data: null, width: Math.max(1, w >> i), height: Math.max(1, h >> i), depth: head.layers })), [format, type] = FORMAT[head.format], t = head.format === 'rgba8' ? new THREE.DataTexture(null, w, h, format, type) : head.array ? new THREE.CompressedArrayTexture(mips, w, h, head.layers, format, type) : new THREE.CompressedTexture(mips, w, h, format, type);
    t.mipmaps = mips; t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = o.wrap ?? THREE.RepeatWrapping; t.wrapT = o.wrapT ?? t.wrapS; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = o.aniso ?? 8; t.generateMipmaps = false; t.flipY = false; t.name = o.name; t.source.dataReady = false; t.needsUpdate = true;
    const s = { name: o.name, t, head, shift, base, have: Math.min(...mine.map(p => p[0])), group: null, gone: false }; t.clampLevel = s.have - shift; t.addEventListener('dispose', () => { s.gone = true; }); r.initTexture(t); for (const j of layersOf(s, mine, out)) while (!strip(j)); out.forEach(drop); P.list.push(s); return s;
  }));
  later(group); return group.map(s => s.t);
}
// The larger levels of one group, one after the other. A level blends in when all of the group have it
async function later(group) {
  const levels = [...new Set(group.flatMap(s => Array.from({ length: s.have - s.shift }, (_, i) => s.have - 1 - i).map(l => Math.max(s.head.w, s.head.h) >> l)))].sort((a, b) => a - b); busy++;
  // Files come in the order of their ranks, several groups at once. Within a group the next level is only asked for when the one before has been written, so no more than a few MB wait in the page
  for (const side of levels) { const now = []; for (const s of group) { const l = Math.log2(Math.max(s.head.w, s.head.h) / side); if (l >= s.shift && l < s.have) now.push([s, l]); }
    let ok = true; for (const [s, l] of now) { const rank = (MOST[s.name].slice(1).find(m => m[0] >= side) || [0, 8])[1]; for (const [f, size] of s.head.files[l] || []) { for (let go = 0; ; go++) try { const [head, b, from] = await open(s.base + f, { rank, size }), out = await fill(b, from, head.pieces); if (s.gone) break; await write(layersOf(s, head.pieces, out)); out.forEach(drop); break; } catch (e) { if (go > 2) { P.faults.push(String(e.message || e)); console.warn('pictures', e); ok = false; break; } await new Promise(k => setTimeout(k, 15000)); } } if (!ok) break; }
    if (!ok) break; const F = now.filter(([s]) => !s.gone); if (F.length) await new Promise(k => { fades.push({ to: F.map(([s, l]) => { const f = { s, from: s.t.clampLevel, to: l - s.shift }; s.have = l; return f; }), i: 0, t0: 0, open: null, k }); run(); }); }
  done();
}
const write = list => list.length ? new Promise(k => { list.at(-1).last = k; jobs.push(...list); run(); }) : null;
const run = () => { if (!running) { running = true; requestAnimationFrame(tick); } };
function tick(now) {
  const t0 = performance.now(), left = () => performance.now() - t0 < BUDGET; let sent = 0;
  if (fades.length) { fade(fades[0], now, left); if (fades[0].i > STEPS) fades.shift().k(); }
  while (jobs.length && left() && sent < 1.5e6) { const j = jobs[0]; if (j.s.gone || strip(j)) { jobs.shift(); j.data = null; j.last?.(); } sent += 524288; }
  const ms = performance.now() - t0; P.stats.uploadMs += ms; P.stats.worst = Math.max(P.stats.worst, ms); if (jobs.length || fades.length) requestAnimationFrame(tick); else running = false;
}
// The limit slides down in steps. Every step gives the bundles of pictures (bind groups) that hold one of the textures a new sampler, some of them per picture when there are many
function fade(f, now, left) {
  if (!f.open) { if (f.i && now - f.t0 < f.i * FADE / STEPS) return; if (!f.i) { f.t0 = now; f.i = 1; } const k = f.i / STEPS; f.open = new Set(); for (const { s, from, to } of f.to) { s.t.clampLevel = k >= 1 ? to : Math.round((from + (to - from) * k) * 100) / 100; for (const g of r._textures.get(s.t).bindGroups || []) f.open.add(g); } f.all = [...f.open]; f.at = 0; }
  const T = new Set(f.to.map(x => x.s.t)), be = r.backend, t0 = performance.now(); let n = 0; while (f.at < f.all.length) { const g = f.all[f.at++], d = be.get(g); if (d.group === undefined) continue; for (const b of g.bindings) if (b.isSampler && T.has(b.texture)) b.samplerKey = be.updateSampler(b); d.groups = d.versions = undefined; be.updateBindings(g, null, '', 0); P.stats.binds++; if (++n >= 60 || !(f.at & 15) && !left()) break; }
  P.stats.bindMs += performance.now() - t0; if (f.at >= f.all.length) { for (const b of P.bundles) b.needsUpdate = true; f.open = null; f.i++; }
}
// For tests: shows the pictures as if their largest level were smaller, P.limit({ 'concrete/a': 512 }), P.limit({}) all of it again. Same moment, nothing else changes
P.limit = o => { const to = P.list.filter(s => !s.gone).map(s => ({ s, from: s.t.clampLevel, to: Math.max(s.have - s.shift, Math.log2(Math.max(s.t.image.width, s.t.image.height) / (o[s.name] || 1e9))) })), f = { to, i: STEPS, t0: 0, open: null }; for (let n = 0; n < 99 && f.i <= STEPS; n++) fade(f, 1e12, () => true); };
