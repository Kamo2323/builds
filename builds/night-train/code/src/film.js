// The director: which world the camera is in at time t, and what shows through the next doorway.
import * as THREE from 'three';
import { T, PITCH, FLOOR, shift, EARLY } from './path.js';
import { CROSS_AT } from './windowpath.js';
import { V, mulberry, clamp, ss, lerp } from './core/geo.js';
export const ORDER = ['opening', 'dining', 'greenhouse', 'sea', 'library', 'observatory', 'reveal'];
const FILES = { opening: () => import('./worlds/opening.js'), dining: () => import('./worlds/dining.js'), greenhouse: () => import('./worlds/greenhouse.js'), sea: () => import('./worlds/sea.js'), library: () => import('./worlds/library.js'), observatory: () => import('./worlds/observatory.js'), reveal: () => import('./worlds/reveal.js') };
// when the camera enters each world, a touch before the doorway plane so the lens never clips it
export const CROSS = { dining: CROSS_AT, greenhouse: T.green - EARLY, sea: T.sea - EARLY, library: T.lib - EARLY, observatory: T.obs - EARLY, reveal: T.out - EARLY };
const hash = s => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) | 0, 7);
export class Director {
  constructor(film) { this.film = film; this.w = {}; }
  /** Loads the worlds needed between two times. Random numbers are seeded per world so separate render runs match. */
  async load(t0, t1, solo = false) {
    const real = Math.random; const pad = .1; const a = this.index(t0 - pad), b = this.index(t1 + pad); const need = new Set(); for (let i = a; i <= b; i++) { need.add(ORDER[i]); if (solo) continue; if (i < 5 && !(i === 0 && t1 < 4)) need.add(ORDER[i + 1]); if (i === 6 && t0 < 49) need.add('observatory'); }
    for (const n of need) if (!this.w[n]) { Math.random = mulberry(hash(n)); const mod = await FILES[n](); this.w[n] = await mod.default(this.film, ''); this.w[n].name = n; Math.random = real; await this.film.warm(this.w[n], clamp(this.w[n].t ?? t0, 0, 57)); } return [...need]; }
  index(t) { let i = 0; ORDER.forEach((n, k) => { if (k && t >= CROSS[n]) i = k; }); return i; }
  at(t) {
    const i = this.index(t), n = ORDER[i], main = this.w[n], cam = main.camera(t); let next = null, nextCam = null, rect = null;
    if (i === 0) { if (t > 4.2 && this.w.dining) { next = this.w.dining; nextCam = shift(cam, -FLOOR, 0); } }
    else if (i < 5 && this.w[ORDER[i + 1]]) { next = this.w[ORDER[i + 1]]; nextCam = shift(cam, 0, PITCH); }
    else if (i === 6 && t < (main.portalUntil ?? 48.5) && main.toObservatory && this.w.observatory) { next = this.w.observatory; nextCam = main.toObservatory(cam, t); }
    if (next && !next.camera) next = null; if (next) { nextCam.near = .03; nextCam.far = next.far ?? 400; const mesh = main.portalMesh; if (mesh) { rect = (w, h) => bounds(mesh, cam, w, h); if (i > 0) nextCam.near = Math.max(.03, depthTo(mesh, cam) - .03); } }
    return { main, cam, next, nextCam, rect };
  }
  grade(t) { const i = this.index(t), L = this.w[ORDER[i]].look; const mix = (A, B, k) => { const o = {}; for (const key of new Set([...Object.keys(A), ...Object.keys(B)])) { const a = A[key], b = B[key]; o[key] = a == null ? b : b == null ? a : Array.isArray(a) ? a.map((x, j) => lerp(x, b[j], k)) : typeof a === 'number' ? lerp(a, b, k) : a; } return o; };
    const D = { bloom: .12, sat: 1.06, con: 1.06, vig: .6, grain: .03, ca: .008, shad: [1, 1, 1], high: [1, 1, 1], lift: [0, 0, 0], bloomSpread: .9 }; const f = x => ({ ...D, ...x }); const R = .4;
    for (const s of [0, 1]) { const k = i + s; if (k > 0 && k < 7) { const tc = CROSS[ORDER[k]], A = this.w[ORDER[k - 1]], B = this.w[ORDER[k]]; if (A && B && Math.abs(t - tc) < R) return mix(f(A.look), f(B.look), ss(tc - R, tc + R, t)); } } return f(L); }
  shutter(t) { return this.w[ORDER[this.index(t)]].filmShutter ?? .3; }
  fade(t) { return 1 - ss(T.fade, T.end - .1, t); }
}
/** Nearest depth of a doorway surface, used to cut away anything the next world has in front of it. */
function depthTo(mesh, c) { const f = c.target.clone().sub(c.pos).normalize(), g = mesh.geometry; g.boundingBox || g.computeBoundingBox(); const b = g.boundingBox, p = V(); mesh.updateWorldMatrix(true, false); let m = 1e9; for (let i = 0; i < 8; i++) { p.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(mesh.matrixWorld).sub(c.pos); m = Math.min(m, p.dot(f)); } return m; }
/** Pixel rectangle covering a doorway, so the world behind it is only drawn where it shows. */
function bounds(mesh, c, w, h) { const cam = new THREE.PerspectiveCamera(c.fov, w / h, .03, 400); cam.position.copy(c.pos); cam.lookAt(c.target); if (c.roll) cam.rotateZ(c.roll); cam.updateMatrixWorld(true); const g = mesh.geometry; g.boundingBox || g.computeBoundingBox(); const b = g.boundingBox, p = V(); let x0 = 1, x1 = -1, y0 = 1, y1 = -1;
  for (let i = 0; i < 8; i++) { p.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(mesh.matrixWorld).applyMatrix4(cam.matrixWorldInverse); if (p.z > -.08) return null; p.applyMatrix4(cam.projectionMatrix); x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y); }
  const m = 40, a = Math.max(0, Math.floor((x0 * .5 + .5) * w) - m), d = Math.max(0, Math.floor((y0 * .5 + .5) * h) - m), e = Math.min(w, Math.ceil((x1 * .5 + .5) * w) + m), f = Math.min(h, Math.ceil((y1 * .5 + .5) * h) + m); if (e <= a || f <= d) return [0, 0, 2, 2]; return [a, d, e - a, f - d]; }
