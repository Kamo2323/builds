// Scanned CC0 plants -> compact meshes with two detail levels. Output: app/public/assets/flora/plants.bin + plants.json
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const req = createRequire(path.resolve('app/package.json')); const { MeshoptSimplifier: S } = await import('file://' + req.resolve('meshoptimizer').replaceAll('\\', '/')); await S.ready;
const P = { // id: [lod0 triangles per variant, lod1, scale, only matching nodes]
  anthurium_botany_01: [700, 160, 1.9], calathea_orbifolia_01: [2200, 420, 1.7], fern_02: [1600, 300, 1.7], nettle_plant: [2600, 420, 1.5], shrub_02: [3600, 600, 1.8], shrub_03: [2600, 420, 1.9], shrub_04: [5200, 800, 1.7], weed_plant_02: [1800, 320, 1.7], shrub_sorrel_01: [300, 90, 1.6], pachira_aquatica_01: [7000, 1300, 3.2], periwinkle_plant: [3000, 420, 1.5], crystalline_iceplant: [1800, 360, 2.2], cheiridopsis_succulent: [4200, 700, 2.6],
  boulder_01: [5200, 700, 1], namaqualand_boulder_02: [5200, 700, 1], namaqualand_boulder_05: [4600, 700, 1], rock_moss_set_01: [2600, 420, 1], rock_moss_set_02: [2600, 420, 1], namaqualand_cliff_01: [14000, 1800, 1], namaqualand_cliff_02: [16000, 2000, 1], rock_face_01: [9000, 1400, 1], rock_face_02: [9000, 1400, 1], root_cluster_01: [9000, 1500, 1], root_cluster_02: [9000, 1500, 1], single_root: [5000, 900, 1], dead_tree_trunk_02: [7000, 1200, 1], lambis_shell: [2500, 400, 1] };
const chunks = [], meta = {}; let off = 0; const put = a => { const b = Buffer.from(a.buffer, a.byteOffset, a.byteLength), o = off; chunks.push(b); off += b.length; const pad = (4 - off % 4) % 4; if (pad) { chunks.push(Buffer.alloc(pad)); off += pad; } return o; };
for (const [id, [t0, t1, sc]] of Object.entries(P)) {
  const d = path.join('dl/ph', id), g = JSON.parse(fs.readFileSync(path.join(d, id + '.gltf'))), bin = fs.readFileSync(path.join(d, g.buffers[0].uri));
  const acc = i => { const a = g.accessors[i], v = g.bufferViews[a.bufferView], n = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type], C = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array }[a.componentType], o = (v.byteOffset || 0) + (a.byteOffset || 0), out = new C(a.count * n); const bpe = C.BYTES_PER_ELEMENT, st = v.byteStride || n * bpe; for (let k = 0; k < a.count; k++) for (let j = 0; j < n; j++) { const q = o + k * st + j * bpe; out[k * n + j] = bpe === 4 ? (C === Float32Array ? bin.readFloatLE(q) : bin.readUInt32LE(q)) : bin.readUInt16LE(q); } return out; };
  // group nodes by variant letter so bark and leaves of one plant stay together
  const vs = {}; for (const n of g.nodes) { if (n.mesh === undefined) continue; const k = (n.name || 'a').match(/_([a-z])$/)?.[1] || n.name; (vs[k] ||= []).push(n); }
  meta[id] = { v: [] };
  for (const [k, ns] of Object.entries(vs).slice(0, id === 'moss_01' ? 6 : 8)) {
    const parts = []; let base = null;
    for (const n of ns) for (const p of g.meshes[n.mesh].primitives) {
      const pos = acc(p.attributes.POSITION), nor = acc(p.attributes.NORMAL), uv = acc(p.attributes.TEXCOORD_0), idx = Uint32Array.from(acc(p.indices)); const q = n.rotation || [0, 0, 0, 1], s = n.scale || [1, 1, 1];
      const rot = (a, i) => { const [x, y, z, w] = q, vx = a[i], vy = a[i + 1], vz = a[i + 2], tx = 2 * (y * vz - z * vy), ty = 2 * (z * vx - x * vz), tz = 2 * (x * vy - y * vx); a[i] = vx + w * tx + y * tz - z * ty; a[i + 1] = vy + w * ty + z * tx - x * tz; a[i + 2] = vz + w * tz + x * ty - y * tx; };
      for (let i = 0; i < pos.length; i += 3) { pos[i] *= s[0]; pos[i + 1] *= s[1]; pos[i + 2] *= s[2]; rot(pos, i); rot(nor, i); } parts.push({ pos, nor, uv, idx, m: g.materials[p.material].name });
    }
    // centre on the ground point
    let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9]; for (const p of parts) for (let i = 0; i < p.pos.length; i++) { mn[i % 3] = Math.min(mn[i % 3], p.pos[i]); mx[i % 3] = Math.max(mx[i % 3], p.pos[i]); }
    const cx = (mn[0] + mx[0]) / 2, cz = (mn[2] + mx[2]) / 2, y0 = mn[1]; const total = parts.reduce((a, p) => a + p.idx.length / 3, 0); const out = { size: [(mx[0] - mn[0]) * sc, (mx[1] - mn[1]) * sc, (mx[2] - mn[2]) * sc], parts: [] };
    for (const p of parts) {
      for (let i = 0; i < p.pos.length; i += 3) { p.pos[i] = (p.pos[i] - cx) * sc; p.pos[i + 1] = (p.pos[i + 1] - y0) * sc; p.pos[i + 2] = (p.pos[i + 2] - cz) * sc; }
      const share = p.idx.length / 3 / total, lods = [], n = p.pos.length / 3; const at = new Float32Array(n * 5); for (let i = 0; i < n; i++) { at.set(p.nor.subarray(i * 3, i * 3 + 3), i * 5); at.set(p.uv.subarray(i * 2, i * 2 + 2), i * 5 + 3); }
      for (const t of [t0, t1]) { const want = Math.max(24, Math.round(t * share)) * 3; let idx = p.idx; if (idx.length > want) { [idx] = S.simplifyWithAttributes(p.idx, p.pos, 3, at, 5, [.4, .4, .4, .6, .6], null, want, .4, ['LockBorder'].slice(1)); if (idx.length > want * 1.35) { const r = S.simplifySloppy ? S.simplifySloppy(p.idx, p.pos, 3, null, want, .5) : [idx]; if (/(rock|cliff|boulder|root|trunk|shell)/.test(id)) idx = r[0]; else { // foliage made of many small sheets: drop whole leaves and widen the rest
              const [i2] = S.simplifyPrune ? [S.simplifyPrune(p.idx, p.pos, 3, .02)] : [idx]; if (i2?.length) idx = i2.length < idx.length ? i2 : idx; } } }
        const map = new Map(), P2 = [], I2 = new Uint32Array(idx.length); for (let i = 0; i < idx.length; i++) { let q = map.get(idx[i]); if (q === undefined) { q = map.size; map.set(idx[i], q); P2.push(idx[i]); } I2[i] = q; }
        const v = new Float32Array(P2.length * 8); P2.forEach((o, i) => { v.set(p.pos.subarray(o * 3, o * 3 + 3), i * 8); v.set(p.nor.subarray(o * 3, o * 3 + 3), i * 8 + 3); v.set(p.uv.subarray(o * 2, o * 2 + 2), i * 8 + 6); });
        lods.push({ v: put(v), nv: P2.length, i: put(I2), ni: I2.length }); }
      out.parts.push({ m: p.m, lods });
    }
    meta[id].v.push(out);
  }
  console.log(id, meta[id].v.length, 'variants', meta[id].v.map(v => v.parts.map(p => p.lods.map(l => l.ni / 3).join('/')).join('+')).join(' '), 'size', meta[id].v[0].size.map(x => x.toFixed(1)).join('x'));
}
fs.writeFileSync('app/public/assets/flora/plants.bin', Buffer.concat(chunks)); fs.writeFileSync('app/public/assets/flora/plants.json', JSON.stringify(meta)); console.log((off / 1e6).toFixed(1), 'MB');
