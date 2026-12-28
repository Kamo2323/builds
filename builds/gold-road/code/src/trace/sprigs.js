// The real flowers and leaves for the rays: every sprig of the plants' field as one placed copy of its own small triangle shape (three levels), sorted into cells of 24 m, each with a tree of its own.
import { pack, NODE, TRI } from '../paint/trace.js'; import { boxTree } from './boxes.js'; import { SPECIES } from '../plants/field.js';
export const INST = 12, CELL = 24, LEVELS = [1, 2, 3];
// the shapes: { nodes, tris, table } table: four numbers per sprig kind: root of the three levels, plant. Numbers inside are already absolute (nodeAt, triAt: where the shapes will lie in the big buffers)
export function kitShapes(kit, nodeAt = 0, triAt = 0) {
  const A = kit.attributes, P = A.position.array, M = A.part.array, UV = A.uv.array, ix = kit.index.array, NN = [], TT = [], table = new Uint32Array(kit.sprigs.length * 4); let nn = nodeAt, nt = triAt;
  kit.sprigs.forEach((s, id) => { LEVELS.forEach((l, k) => {
    const L = s.lods[l], n = L.count / 3, pos = new Float32Array(n * 9), at = new Uint32Array(n * 3); for (let i = 0; i < n * 3; i++) { const v = at[i] = ix[L.first + i] + L.base; for (let c = 0; c < 3; c++) pos[i * 3 + c] = P[v * 4 + c] / 32767; }
    const p = pack({ positions: pos, leaf: 2 }), U = p.tris; for (let t = 0; t < n; t++) { const o = t * TRI, q = U[o + 11] * 3, v = [at[q], at[q + 1], at[q + 2]], ao = v.reduce((a, i) => a + P[i * 4 + 3] / 32767, 0) / 3, tip = v.reduce((a, i) => a + UV[i * 2 + 1] / 65535, 0) / 3; U[o + 3] = (M[v[0] * 4] | M[v[0] * 4 + 1] << 8 | Math.round(Math.max(0, Math.min(1, ao)) * 255) << 16 | Math.round(tip * 255) << 24) >>> 0; U[o + 7] = 0; }
    const N = p.nodes; for (let i = 0; i < N.length; i += 8) { if (N[i + 7]) N[i + 3] += nt; else if (new Float32Array(N.buffer, N.byteOffset + i * 4, 1)[0] < 1e8) N[i + 3] += nn; }
    table[id * 4 + k] = nn; NN.push(N); TT.push(U); nn += N.length / NODE; nt += n;
  }); table[id * 4 + 3] = SPECIES[s.plant] ?? 0; });
  const join = L => { const o = new Uint32Array(L.reduce((a, b) => a + b.length, 0)); let k = 0; for (const x of L) { o.set(x, k); k += x.length; } return o; }; return { nodes: join(NN), tris: join(TT), table };
}
// box of one sprig in the world, with pad metres for the wind
const spin = (D, o, b, pad, out, k) => {
  const x = D[o + 4], y = D[o + 5], z = D[o + 6], w = D[o + 7], s = D[o + 3], m = [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2], h = [(b[3] - b[0]) / 2, (b[4] - b[1]) / 2, (b[5] - b[2]) / 2];
  for (let r = 0; r < 3; r++) { const a = m[r * 3], e = m[r * 3 + 1], f = m[r * 3 + 2], q = D[o + r] + s * (a * c[0] + e * c[1] + f * c[2]), g = s * (Math.abs(a) * h[0] + Math.abs(e) * h[1] + Math.abs(f) * h[2]) + pad; out[k + r] = q - g; out[k + 3 + r] = q + g; }
};
const snorm = (a, b) => ((Math.round(a * 32767) & 0xffff) | (Math.round(b * 32767) & 0xffff) << 16) >>> 0;
// cells of the field: [{ nodes, inst, lo, hi, n }]. from: first sprig that does not fly about. wanted(x, y, z): which to take
export function cells(field, { from = field.fly || 0, to = field.n, pad = .02, wanted = null } = {}) {
  const D = field.data.array, B = field.bits, S = field.kit.sprigs, by = new Map(); for (let i = from; i < to; i++) { const o = i * 12; if (D[o + 3] <= 0 || wanted && !wanted(D[o], D[o + 1], D[o + 2])) continue; const k = Math.floor(D[o] / CELL) + '|' + Math.floor(D[o + 2] / CELL); let l = by.get(k); if (!l) by.set(k, l = []); l.push(i); }
  return [...by.values()].map(list => cell(D, B, S, list, pad));
}
function cell(D, B, S, list, pad) {
  const n = list.length, box = new Float32Array(n * 6); list.forEach((i, k) => spin(D, i * 12, S[B[i * 12 + 8] & 255].box, pad, box, k * 6)); const t = boxTree(box, n, 1), inst = new Uint32Array(n * INST), F = new Float32Array(inst.buffer);
  for (let k = 0; k < n; k++) { const i = list[t.order[k]], o = i * 12, q = k * INST; F[q] = D[o]; F[q + 1] = D[o + 1]; F[q + 2] = D[o + 2]; F[q + 3] = D[o + 3]; inst[q + 4] = snorm(D[o + 4], D[o + 5]); inst[q + 5] = snorm(D[o + 6], D[o + 7]); inst[q + 6] = B[o + 8]; inst[q + 7] = B[o + 9]; inst[q + 8] = B[o + 10]; inst[q + 9] = B[o + 11]; inst[q + 10] = i; }
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let k = 0; k < n; k++) for (let c = 0; c < 3; c++) { lo[c] = Math.min(lo[c], box[k * 6 + c]); hi[c] = Math.max(hi[c], box[k * 6 + 3 + c]); } return { nodes: t.nodes, inst, lo, hi, n };
}
