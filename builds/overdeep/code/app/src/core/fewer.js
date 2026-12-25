// Fewer triangles for the same picture. tools/simpler.mjs made shorter triangle lists for every shape, each with the largest distance its surface is off.
// Whoever draws a shape asks how far off it may be, and gets the shortest list that stays under half a drawn pixel.
import * as THREE from 'three/webgpu';
import { bytes } from './net.js';
import { L } from './level.js';
// name -> [[corner numbers, error in metres] ...]. Most triangles hang on an edge of one of the last three, so the file only says on which (P to Q, the newest first) and the third corner. save() in tools/simpler.mjs explains the rest
export function open(b) {
  const u = new Uint8Array(b), h = new DataView(b).getUint32(0, true), { n, m, l } = JSON.parse(new TextDecoder().decode(u.subarray(4, 4 + h))), P = new Uint16Array(9), Q = new Uint16Array(9), a = new Uint16Array(n); let v = 0, at = 4 + h, lo = at + n / 3; const next = () => { const z = u[lo] | u[lo++ + m] << 8; return v = v + (z >>> 1 ^ -(z & 1)) & 65535; };
  for (let i = 0; i < n; i += 3) { const c = u[at++], old = c < 9, x = old ? Q[c] : next(), y = old ? P[c] : next(), z = next(); a[i] = x; a[i + 1] = y; a[i + 2] = z; for (let k = 8; k > 2; k--) { const s = k - 3 < c ? k - 3 : k - 2; P[k] = P[s]; Q[k] = Q[s]; } P[0] = y; Q[0] = z; P[1] = z; Q[1] = x; P[2] = x; Q[2] = y; }
  return Object.fromEntries(Object.entries(l).map(([k, r]) => [k, r.map(([at, c, e]) => [a.subarray(at, at + c), e])]));
}
export const lists = name => bytes(`assets/${name}_simple.bin`).then(open).catch(e => (console.warn('no short lists for ' + name, e), {})); // without them everything is drawn in full
// how much coarser each step of the graphics card may be. The steps draw fewer pixels too, and that already counts by itself
const EASY = [1, 1, 1, 1.2, 1.5, 1.8, 2.2, 2.6];
export const fine = { on: true, tall: () => 1080, pix: .5, // tall: how many pixel lines are drawn, pix: how many of them a surface may be off
  get easy() { return EASY[L.card]; },
  per(fov) { return this.on ? this.pix * EASY[L.card] * 2 * Math.tan(fov * Math.PI / 360) / this.tall() : 0; }, // allowed metres for every metre of distance
  ring(w) { return this.on ? (w === 1 ? .01 : w === 2 ? .04 : .06) * EASY[L.card] ** 1.5 : 0; } }; // the same for the sun shadows: about half a dot of the shadow picture
// a shape that can switch between its lists. Corners and lists are shared with every other user of the same shape, only the choice is its own
const known = new WeakMap();
export function choose(geo, all) {
  let k = known.get(geo); if (!k) { const I = geo.index.array, short = all[geo.attributes.position.count + '_' + I.length] || [], looks = [{ e: 0, at: 0, n: I.length }]; let n = I.length; for (const [a, e] of short) { looks.push({ e, at: n, n: a.length }); n += a.length; } const a = new Uint16Array(n + (n & 1)); a.set(I); short.forEach(([s], i) => a.set(s, looks[i + 1].at)); known.set(geo, k = { index: new THREE.BufferAttribute(a, 1), looks }); }
  const g = new THREE.BufferGeometry(); for (const n in geo.attributes) g.setAttribute(n, geo.attributes[n]); g.setIndex(k.index); g.boundingSphere = geo.boundingSphere; g.boundingBox = geo.boundingBox; g.looks = k.looks; g.setDrawRange(0, k.looks[0].n); return g;
}
// a model that always stays about `near` metres from the eye, seen with the angle fov: the rifle
export const held = async (gltf, name, near, fov) => { const [g, l] = await Promise.all([gltf, lists(name)]); g.scene.traverse(o => { if (o.isMesh) { const s = o.geometry = choose(o.geometry, l); o.onBeforeRender = () => off(s, fine.per(fov) * near); } }); return g; };
export function off(g, e) { const l = g.looks; let u = l.length - 1; while (u && l[u].e > e) u--; g.drawRange.start = l[u].at; g.drawRange.count = l[u].n; } // e: metres the surface may be off, in the size of the model
