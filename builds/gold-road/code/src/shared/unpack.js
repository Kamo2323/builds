// Unpacks zstd in a worker, so the game does not stand still. For every part.
//   import { getPacked, unpack } from '../shared/unpack.js';
//   const a = await getPacked('/plants/web/kit.bin.zst', { rank: 3 });      fetched with src/shared/files.js, unpacked: an ArrayBuffer of your own
//   const [a, b] = await unpack(buffer, [[at, length], [at, length]]);       several packed pieces out of one buffer. The buffer is handed over and empty afterwards
// Pack with zstd -19 or zlib.zstdCompressSync in Node (22.15 and later): the size must stand in the frame, both do that. The reader is the one of three.js, taken out by tools/pack/zstd-wasm.mjs.
import { get } from './files.js';
// Runs in the worker, so nothing from outside may be used in here. The reader's memory never shrinks, so after big pieces it is made new.
function work() {
  let module, heap, X = null;
  const start = () => { let E; const I = new WebAssembly.Instance(module, { env: { emscripten_notify_memory_growth() { if (E) heap = new Uint8Array(E.memory.buffer); } } }); X = E = I.exports; heap = new Uint8Array(E.memory.buffer); };
  // blocks of pictures as tools/pack/bc7.mjs lays them out: the second half of a block is a new one or the n-th last new one
  const join = a => { const D = new DataView(a.buffer), n = D.getUint32(0, true), m = D.getUint32(4, true), L = 8 + 2 * n , S = L & 3 ? new Uint32Array(a.slice(L).buffer) : new Uint32Array(a.buffer, L), e = 2 * m, o = new Uint32Array(n * 4); let c = 0; for (let i = 0; i < n; i++) { const k = a[8 + i] | a[8 + n + i] << 8, s = 2 * (k ? c - k : c++); o[i * 4] = S[e + 2 * i]; o[i * 4 + 1] = S[e + 2 * i + 1]; o[i * 4 + 2] = S[s]; o[i * 4 + 3] = S[s + 1]; } return o; };
  let rest = 0; const idle = () => { clearTimeout(rest); rest = setTimeout(() => { X = heap = null; }, 4000); };      // nothing to do for 4 s: the reader's memory goes back
  self.onmessage = ({ data: m }) => { if (m.module) { module = m.module; return; } idle(); try {
    if (!X) start(); const out = []; for (const [at, n, how] of m.pieces) { const a = X.malloc(n); heap = new Uint8Array(X.memory.buffer); heap.set(new Uint8Array(m.buffer, at, n), a); const raw = Number(X.ZSTD_findDecompressedSize(a, n)); if (!(raw >= 0)) throw new Error('no size in the frame'); const b = X.malloc(raw || 1), r = X.ZSTD_decompress(b, raw, a, n); heap = new Uint8Array(X.memory.buffer); if (r !== raw) throw new Error('broken piece at ' + at); const v = heap.slice(b, b + raw); const w = how ? join(v) : v; out.push(w.buffer); if (w !== v) v.buffer.transfer?.(0); X.free(a); X.free(b); } m.buffer.transfer?.(0);      // given back at once, a worker with little to do cleans up late
    if (heap.length > 4e7) X = heap = null; self.postMessage({ id: m.id, out }, out); } catch (e) { X = null; self.postMessage({ id: m.id, error: String(e?.message || e) }); } };
}
// The players' build (tools/play.mjs) keeps the names of functions with a small helper that a worker does not have: find out what it is called there and give the worker one
const helper = /([\w$]+)\(\(\)\s*=>\s*0\s*,/.exec(String(() => { const q = () => 0; return q; }))?.[1];
let made = null, id = 0; const open = new Map();
const worker = () => made ||= (async () => { const module = await WebAssembly.compile(await get('/shared/web/zstd.wasm', { rank: 0 })), u = URL.createObjectURL(new Blob([(helper ? `const ${helper} = f => f;\n` : '') + `(${work})()`], { type: 'text/javascript' })), w = new Worker(u); w.onmessage = ({ data: m }) => { const o = open.get(m.id); open.delete(m.id); m.error ? o[1](new Error('unpack: ' + m.error)) : o[0](m.out); }; w.onerror = e => { for (const [, no] of open.values()) no(new Error('unpack: ' + e.message)); open.clear(); made = null; }; w.postMessage({ module }); return w; })();
export async function unpack(buffer, pieces = [[0, buffer.byteLength]]) { const w = await worker(); return new Promise((ok, no) => { open.set(++id, [ok, no]); w.postMessage({ id, buffer, pieces }, [buffer]); }); }
// Gives the memory of an ArrayBuffer back at once, for one that nobody needs any more (it is on the graphics card). Every list that looks into it is empty afterwards
export const drop = b => { try { b.transfer?.(0); } catch {} };
export async function getPacked(url, o) { return (await unpack(await get(url, o)))[0]; }
