// UNPACKS THE SHAPES while the game loads. Only in the package: tools/release/small.mjs packed them without any loss, here every byte comes back as it was.
// The parts of the game do not know about it: index.html loads unpack_fetch.js first, which loads the packed files and hands them to this worker.
// File: length of the head (4 bytes), head (JSON {n: bytes when unpacked, seg: [[first byte, records, numbers per record, bytes per number, way], ...]}), then one deflate stream.
// Every segment lies in the stream as: number 1 of all records, number 2 of all records ..., of each first all low bytes, then the next ones. Way: 0 as it is, 1 difference to the record before, 2 the same with the sign in the lowest bit.
export async function restore(buf) {
  const H = new DataView(buf).getUint32(0, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, H)))
  const p = new Uint8Array(await new Response(new Blob([new Uint8Array(buf, 4+H)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()); if (p.length !== j.n) throw new Error('packed file is damaged')
  const out = new ArrayBuffer(j.n), N = [0, Uint8Array, Uint16Array, 0, Uint32Array]; let a = 0
  for (const [o,n,k,w,way] of j.seg) {
    const len = n*k*w; if (!way && (w === 1 && k === 1)) { new Uint8Array(out, o, len).set(p.subarray(a, a+len)); a += len; continue }
    const v = new N[w](out, o, n*k)
    for (let c = 0;c < k;c++) {
      let q = 0, i = c; const e = a+n, b = e+n, d = b+n
      if (w === 1) for (let t = a;t < e;t++, i += k) { const x = p[t]; q = way === 2 ? q+(x >>> 1^-(x&1))&255 : way ? q+x&255 : x; v[i] = q }
      else if (w === 2) for (let t = 0;t < n;t++, i += k) { const x = p[a+t]|p[e+t]<<8; q = way === 2 ? q+(x >>> 1^-(x&1))&65535 : way ? q+x&65535 : x; v[i] = q }
      else for (let t = 0;t < n;t++, i += k) { const x = (p[a+t]|p[e+t]<<8|p[b+t]<<16|p[d+t]<<24)>>>0; q = way === 2 ? q+(x >>> 1^-(x&1))|0 : way ? q+x|0 : x; v[i] = q }
      a += n*w
    }
  }
  return out
}
if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) onmessage = async ({data:[id,b]}) => {
  try { const r = await restore(b); postMessage([id, r], [r]) } catch (e) { postMessage([id, null, String(e)]) }
}
