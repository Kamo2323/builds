// Big arrays go to the graphics card in pieces of 1 MB. Chrome keeps the memory of the largest things ever sent, for as long as the page lives: a buffer of 27 MB sent in one go left 27 MB behind in the page and in the graphics process, 126 MB in all. In pieces it is a few MB that are used again and again.
//   pour(device)   once, straight after the device is there. Only while playing. Everything that writes to the queue goes through it, three.js too
const PIECE = 1 << 20;
export function pour(d) {
  const Q = d.queue, buf = Q.writeBuffer.bind(Q), tex = Q.writeTexture.bind(Q);
  Q.writeBuffer = (b, at, data, from = 0, n) => {
    const view = ArrayBuffer.isView(data), one = view ? data.BYTES_PER_ELEMENT || 1 : 1, size = (n ?? (view ? data.byteLength / one : data.byteLength) - from) * one; if (!(size > PIECE * 1.5)) return n === undefined ? buf(b, at, data, from) : buf(b, at, data, from, n);
    const raw = view ? data.buffer : data, o = (view ? data.byteOffset : 0) + from * one; for (let i = 0; i < size; i += PIECE) buf(b, at + i, raw, o + i, Math.min(PIECE, size - i));
  };
  // pictures: layer by layer, and a layer in strips. Only where the way the bytes lie is written down, strips are whole rows of blocks
  Q.writeTexture = (to, data, how, size) => {
    const [w, h = 1, l = 1] = Array.isArray(size) || size[Symbol.iterator] ? [...size] : [size.width, size.height ?? 1, size.depthOrArrayLayers ?? 1], f = to.texture.format, block = /^(bc|astc|etc|eac)/.test(f) ? +/astc-\d+x(\d+)/.exec(f)?.[1] || 4 : 1, row = how.bytesPerRow, rows = Math.ceil(h / block), high = how.rowsPerImage ?? rows;
    if (!row || row * rows * l <= PIECE * 1.5 || to.texture.dimension === '3d' || f.includes('depth')) return tex(to, data, how, size);
    const O = to.origin, [x, y = 0, z = 0] = !O ? [0, 0, 0] : O[Symbol.iterator] ? [...O] : [O.x ?? 0, O.y ?? 0, O.z ?? 0], n = Math.max(1, Math.floor(PIECE / row)), off = how.offset || 0;
    for (let k = 0; k < l; k++) for (let r = 0; r < rows; r += n) { const m = Math.min(n, rows - r); tex({ texture: to.texture, mipLevel: to.mipLevel ?? 0, aspect: to.aspect ?? 'all', origin: [x, y + r * block, z + k] }, data, { offset: off + (k * high + r) * row, bytesPerRow: row, rowsPerImage: m }, [w, Math.min(m * block, h - r * block), 1]); }
  };
}
