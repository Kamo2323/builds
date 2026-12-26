// Writes the skin of the car to assets/body.bin and assets/bodylow.bin.
import fs from 'fs'; import { skin } from '../src/body.js';
for (const [n, u, v] of [['body', 960, 420], ['bodylow', 220, 100]]) { const s = skin(u, v), b = Buffer.concat([Buffer.from(new Uint32Array([s.P.length, s.idx.length]).buffer), Buffer.from(s.P.buffer), Buffer.from(s.N.buffer), Buffer.from(s.idx.buffer)]); fs.writeFileSync(new URL(`../assets/${n}.bin`, import.meta.url), b); console.log(n, s.idx.length / 3, 'triangles'); }
