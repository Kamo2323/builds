// Samples the picture's opening camera so the sound uses the real distances. Run from the project root: node audio/campath.mjs
import fs from 'fs';
import { windowCam, windowEmber, SPEED, PASS, NOSE, CROSS_AT, WINX } from '../src/windowpath.js';
const P = []; for (let t = 0; t <= 7.5001; t += .025) { const p = windowCam(t).pos, e = windowEmber(t); P.push([+t.toFixed(3), +p.x.toFixed(3), +p.y.toFixed(3), +p.z.toFixed(3), +e.x.toFixed(2), +e.y.toFixed(2), +e.z.toFixed(2)]); }
fs.writeFileSync(new URL('./campath.json', import.meta.url), JSON.stringify({ speed: SPEED, pass: PASS, nose: NOSE, cross: CROSS_AT, wallx: WINX, cam: P }));
