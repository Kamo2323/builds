// Her meshes in small files: whole numbers with a fixed step, differences along the list, bytes of one kind side by side, zstd. Made by tools/pack/shapes-her.mjs, read here into the same lists loadPack always gave. No DOM and no three.js, so the tool checks itself with this file.
// head.packs[name] = { ...what stood in the .json, arrays: { key: { type, n (numbers per point), step (0: whole numbers), order (0 plain, 1 difference to the point before, 2 to the straight line through the last two), bytes, piece } } }
export const KIND = { float32: Float32Array, float16: Uint16Array, uint32: Uint32Array, uint16: Uint16Array, uint8: Uint8Array, int16: Int16Array, int8: Int8Array };
export function spread(b, a) {
  const B = new Uint8Array(b), N = B.length / a.bytes, out = new KIND[a.type](N), n = a.n, m = N / n, k = a.step || 1, float = a.step > 0; if (a.raw) return new KIND[a.type](join(B, a.bytes).buffer);
  for (let c = 0; c < n; c++) { let x = 0, d = 0, at = c * m; for (let i = 0; i < m; i++, at++) { let z = B[at]; for (let p = 1; p < a.bytes; p++) z |= B[at + p * N] << 8 * p; z = z >>> 1 ^ -(z & 1); if (a.order === 2) { d = d + z | 0; x = x + d | 0; } else if (a.order === 1) x = x + z | 0; else x = z; out[i * n + c] = float ? x * k : x; } } return out;
}
const join = (B, bytes) => { const N = B.length / bytes, o = new Uint8Array(B.length); for (let p = 0; p < bytes; p++) for (let i = 0; i < N; i++) o[i * bytes + p] = B[p * N + i]; return o; };
export const opened = b => { const n = new DataView(b).getUint32(0, true); return [JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), 4 + n]; };
// back: one buffer per piece, unpacked. Two halves of a list (hair: the wisps lie in random order, the first half is a thinner head of hair) are put together by grow()
export const lists = (P, back) => { const o = { ...P }; delete o.arrays; for (const k in P.arrays) { const a = P.arrays[k]; o[k] = spread(back[a.piece], a); } return o; };
export function grow(a, b, keys) { for (const k of keys) { const o = new a[k].constructor(a[k].length + b[k].length); o.set(a[k]); o.set(b[k], a[k].length); a[k] = o; } return a; }
