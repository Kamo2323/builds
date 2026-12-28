// Recorded movements for the way over the line: 3.1 instead of 5.1 MB. Not a file format: tools/play.mjs folds while it sends, whoever reads calls open() and gets the old bytes back, exactly. Not folded (other servers, other browsers)? Then open() hands back what it got.
// How: numbers of 16 bits in rows of the same kind (a picture of a movement each). Column by column the step of the step from row to row, small numbers without a sign, low halves first, high halves after them. zstd does the rest.
//   fold(bytes, [[columns, 1], ...])     1: worked over, 0: only laid column by column (halves of real numbers). The parts stand one after the other in the file, each with as many rows       open(buffer)
const MARK = 0x7fc0d17a;      // as a real number: not a number. No recording begins with that
export function fold(b, parts) {
  const n = b.length / 2 / parts.reduce((a, p) => a + p[0], 0); if (n % 1) throw new Error('fold: rows do not come out even'); const W = new Uint16Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), N = W.length, head = 12 + 4 * parts.length, o = new Uint8Array(head + 2 * N), H = new DataView(o.buffer); H.setUint32(0, MARK, true); H.setUint32(4, n, true); H.setUint32(8, parts.length, true); parts.forEach(([k, on], i) => { H.setUint16(12 + 4 * i, k, true); H.setUint16(14 + 4 * i, on, true); });
  let at = 0, q = head; for (const [k, on] of parts) { for (let c = 0; c < k; c++) for (let i = 0, a = 0, s = 0; i < n; i++) { let v = W[at + i * k + c]; if (on) { const d = v - a; a = v; v = (d - s) << 16 >> 16; s = d; v = (v << 1 ^ v >> 15) & 65535; } o[q] = v & 255; o[q + N] = v >> 8; q++; } at += k * n; } return o;
}
export function open(buffer) {
  const H = new DataView(buffer); if (buffer.byteLength < 16 || H.getUint32(0, true) !== MARK) return buffer; const n = H.getUint32(4, true), m = H.getUint32(8, true), head = 12 + 4 * m, B = new Uint8Array(buffer), N = (B.length - head) / 2, W = new Uint16Array(N);
  let at = 0, q = head; for (let p = 0; p < m; p++) { const k = H.getUint16(12 + 4 * p, true), on = H.getUint16(14 + 4 * p, true); for (let c = 0; c < k; c++) for (let i = 0, j = at + c, a = 0, s = 0; i < n; i++, j += k, q++) { let v = B[q] | B[q + N] << 8; if (on) { s += v >> 1 ^ -(v & 1); a += s; v = a; } W[j] = v; } at += k * n; } return W.buffer;
}
// what play.mjs folds, and how: src/movement/library.js reads place (3 real numbers), hips (3), 24 turns (96), feet (1) of every picture
export const FOLD = [[/^\/movement\/walk\w*\.bin$/, [[6, 0], [3, 1], [96, 1], [1, 1]]]], folds = u => FOLD.find(f => f[0].test(u))?.[1];
