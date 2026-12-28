// Playing: what grows wild beside the lap (bushes, trees in gold and red, gardens on roofs and pillar heads, ragged ends of the flower walls, old cars), out of a small file made by tools/plants/wild.mjs from the film's plan (wild.js). The largest in the picture come first, so a computer with little room takes only the first part.
//   const list = await wildList(share)      share of the file, 0 to 1. A list for crowd.add()
import { getPacked } from '../shared/unpack.js';
export const TONED = 320;      // iA.w from here on: a spray with a colour of its own (houseMaterial, tones: 1 gold, 2 red, 3 olive, 4 pale, 5 pink)
export async function wildList(share = 1) {
  const buf = await getPacked('/world/web/wild.bin.zst', { rank: 2 }), len = new Uint32Array(buf, 0, 1)[0], { names, n } = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len))), I = new Int16Array(buf.slice(4 + len, 4 + len + n * 16)), B = new Uint8Array(buf, 4 + len + n * 16, n * 4), use = Math.min(n, Math.round(n * share)), many = new Uint32Array(names.length);
  for (let i = 0; i < use; i++) many[B[i]]++; const out = names.map((piece, k) => ({ piece, mat: /^car/.test(piece) ? 'house' : 'leaf', wide: 16, at: new Float32Array(many[k] * 16) })), to = new Uint32Array(names.length), v = k => I[k];
  for (let i = 0; i < use; i++) { const k = B[i], a = out[k].at, o = to[k]++ * 16, f = c => v(c * n + i); a[o] = f(3) / 2048; a[o + 2] = f(4) / 2048; a[o + 3] = f(0) / 16; a[o + 5] = f(7) / 2048; a[o + 7] = f(1) / 64; a[o + 8] = f(5) / 2048; a[o + 10] = f(6) / 2048; a[o + 11] = f(2) / 16; const seed = B[n * 2 + i] / 255; a[o + 12] = seed * 61; a[o + 13] = seed * 23; a[o + 14] = seed; a[o + 15] = /^g_/.test(names[k]) ? TONED + B[n + i] : 0; }
  return out.filter(l => l.at.length);
}
