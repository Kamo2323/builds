// Where the game's files come from. Without a list every file is fetched as it is.
// get-assets.mjs writes such a list to public/files.js.
// The hosted build (tools/web.mjs) replaces __FILES__ with a list { name: [file, bytes, gzipped] }: pictures are AVIF there and data is gzipped.
/* global __FILES__ */
import { guard } from './guard.js';
const L = typeof __FILES__ === 'undefined' ? null : __FILES__, got = new Map();
export const WEB = !!L && !globalThis.__FILES__, LATER = /fanback|stilt|leviathan/, HALF = /\/half\//, down = { have: 0, all: L ? Object.entries(L).reduce((s, [u, f]) => s + (LATER.test(u) || HALF.test(u) ? 0 : f[1]), 0) : 0, on: null }; // LATER: what the title does not wait for
const wait = ms => new Promise(q => setTimeout(q, ms));
// Models come in two sizes. The small one leaves out every picture over 2048 pixels, for computers with little memory. pictures.js says which, as soon as it knows the graphics card
const small = u => u.replace('/', '/half/'); let pick, half = false; const picked = new Promise(q => { pick = q; }); export const choose = on => { half = on; if (L && on) for (const u in L) if (/\.glb$/.test(u) && L[small(u)] && !LATER.test(u)) down.all += L[small(u)][1] - L[u][1]; pick(); };
export const drop = b => { try { b?.transfer?.(0); } catch {} }; // gives the memory of a buffer back at once instead of at the browser's next clean-up
// puts the bytes back that web_files.py sorted into planes
function plain(a, s, delta) { const n = Math.floor(a.length / s), o = new Uint8Array(a.length); for (let c = 0; c < s; c++) { let v = 0; for (let i = 0, q = c * n, p = c; i < n; i++, q++, p += s) o[p] = v = delta ? v + a[q] & 255 : a[q]; } o.set(a.subarray(n * s), n * s); return o; }
// builds the original file from the parts that web_files.py made, the kinds are explained there
export function open(a) {
  const dv = new DataView(a), l = dv.getUint32(0, true), u8 = new Uint8Array(a), [size, parts] = JSON.parse(new TextDecoder().decode(u8.subarray(4, 4 + l))), out = new ArrayBuffer(size), o = new Uint8Array(out); let p = 4 + l;
  for (const [k, at, n, c, stride, lo, st] of parts) {
    if (k === 'r') { o.set(u8.subarray(p, p + n), at); p += n; }
    else if (k === 'f') { const f = new Float32Array(out, at & 3 ? 0 : at, at & 3 ? 0 : (n - 1) * (stride >> 2) + c), w = stride >> 2, d = at & 3 ? new DataView(out) : null; for (let j = 0; j < c; j++, p += 2 * n) { const a0 = lo[j], s = st[j]; let v = 0; for (let i = 0; i < n; i++) { const z = u8[p + i] | u8[p + n + i] << 8; v = v + (z >>> 1 ^ -(z & 1)) & 65535; if (d) d.setFloat32(at + i * stride + j * 4, a0 + v * s, true); else f[i * w + j] = a0 + v * s; } } }
    else if (k === 'i') { let v = 0; if (c === 2) { const f = new Uint16Array(out, at, n); for (let i = 0; i < n; i++) { const z = u8[p + i] | u8[p + n + i] << 8; f[i] = v = v + (z >>> 1 ^ -(z & 1)) & 65535; } } else { const f = new Uint32Array(out, at, n); for (let i = 0; i < n; i++) { const z = u8[p + i] | u8[p + n + i] << 8 | u8[p + 2 * n + i] << 16 | u8[p + 3 * n + i] << 24; f[i] = v = v + (z >>> 1 ^ -(z & 1)) | 0; } } p += c * n; }
    else if (k === 'b') for (let j = 0; j < c; j++, p += n) { let v = 0; for (let i = 0, q = at + j; i < n; i++, q += stride) o[q] = v = v + u8[p + i] & 255; }
    else if (k === 'h') { const f = new Uint16Array(out, at, n), w = c; for (let i = 0; i < n; i++) { const z = u8[p + i] | u8[p + n + i] << 8, x = i % w, up = i >= w; f[i] = (z >>> 1 ^ -(z & 1)) + (x ? f[i - 1] : 0) + (up ? f[i - w] : 0) - (x && up ? f[i - w - 1] : 0); } p += 2 * n; }
    else throw new Error('unknown part ' + k);
  }
  return out;
}
async function bring(u) {
  if (/\.glb$/.test(u)) { await picked; if (half && L[small(u)]) u = small(u); } const [f, size, zip, planes, delta] = L[u], late = LATER.test(u); let n = 0;
  for (let go = 0; ; go++) try {
    const r = await guard.ask(f); if (!r.ok) throw new Error(f + ' ' + r.status);
    const parts = [], rd = r.body.getReader(); for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; if (!late) { down.have += value.length; down.on?.(); } }
    if (n !== size) throw new Error(`${f} came with ${n} of ${size} bytes`);
    const b = new Blob(parts, { type: /avif$/.test(f) ? 'image/avif' : 'application/octet-stream' }); for (const v of parts) drop(v.buffer); if (!zip) return b; const d = await new Response(b.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(), o = zip === 2 ? open(d) : new Blob([planes ? plain(new Uint8Array(d), planes, delta) : d]); drop(d); return o;
  } catch (e) { if (!late) down.have -= n; n = 0; if (go > 3) throw e; await wait(500 * 2 ** go); }
}
// Asks for everything as early as possible, what the game needs first comes first. Each file is handed out once and then forgotten.
const FIRST = [/ground_/, /world\//, /flora\/.*\.(bin|json)/, /flora\/bark/, /rifle/, /flora\//, /fanback/, /stilt/], rank = u => { const i = FIRST.findIndex(r => r.test(u)); return i < 0 ? 99 : i; }, SIDE = 5; // files on the way at one time
export const all = () => { if (!L) return; const l = Object.keys(L).filter(u => !got.has(u) && !HALF.test(u)).sort((a, b) => rank(a) - rank(b)).map(u => { let go; const p = new Promise(q => { go = q; }).then(() => bring(u)); p.catch(() => {}); got.set(u, p); return [go, p]; }); let i = 0; const next = () => { const e = l[i++]; if (e) { e[0](); e[1].then(next, next); } }; for (let k = 0; k < SIDE; k++) next(); };
export async function get(u) { if (!L) { const r = await guard.ask(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r; } if (!L[u]) throw new Error('no file ' + u); const p = got.get(u) || bring(u); got.delete(u); return new Response(await p); }
export const blob = async u => (await get(u)).blob(), bytes = async u => (await get(u)).arrayBuffer(), json = async u => (await get(u)).json();
