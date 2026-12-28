// Takes a picture of every grown wall piece at the start, from the road side, with the sun already in it. The far skin wears these pictures:
// what stands 30 to 200 m away is the same wall with the same flowers, only as one surface.
import * as THREE from 'three/webgpu'; import { mrt, vec3, vec4, normalWorld } from 'three/tsl'; import { add, sub, mul, dot, unit, clamp } from './grow.js';
export const TEXEL = .03, LEAN = Math.tan(58 * Math.PI / 180), MARGIN = 6, WIDE = 4096, LOOK = Math.tan(70 * Math.PI / 180), lookFrom = p => Math.atan2(p.N[2] - p.T[2] * LOOK, p.N[0] - p.T[0] * LOOK); /* where a wall is seen rightly from: 12 degrees flatter than the picture was taken, because flatter eyes see little wrong and more frontal ones at once blossoms twice as wide */   // the camera looks 58 degrees along the road, as a driver does
// one piece: x along the road, y up, d towards the road, all in metres from its own corner
export function cutPieces(wall, from, to, { long = 12, turn = .10 } = {}) {
  const { path, put } = wall, out = []; let a = from; const N = Math.max(1, Math.round((to - from) / long)), marks = [from]; const ang = s => { const n = path.at(s).n; return Math.atan2(n[2], n[0]); };
  while (a < to - .01) { let b = Math.min(to, a + long); let d = Math.abs(ang(b) - ang(a)); d = Math.min(d, 6.2832 - d); if (d > turn) b = a + (b - a) * turn / d; if (to - b < 2) b = to; marks.push(b); a = b; }
  const sorted = put.slice().sort((p, q) => p.s0 - q.s0); let lo = 0;
  for (let i = 0; i + 1 < marks.length; i++) {
    const s0 = marks[i], s1 = marks[i + 1], A = path.at(s0), B = path.at(s1), M = path.at((s0 + s1) / 2), T = unit([B.p[0] - A.p[0], 0, B.p[2] - A.p[2]]), up = [0, 1, 0]; let Nn = [M.n[0], 0, M.n[2]]; Nn = unit(add(Nn, T, -dot(Nn, T)));
    while (lo < sorted.length && sorted[lo].s0 < s0 - 1.6) lo++; const mine = []; let y0 = 1e9, y1 = -1e9, x1 = -1e9, x0 = 1e9; const O = A.p;
    for (let j = lo; j < sorted.length && sorted[j].s0 < s1 + 1.6; j++) { const e = sorted[j], r = sub(e.mid, O), x = dot(r, T), y = r[1], d = dot(r, Nn); mine.push([x, y, d, .20 * e.s, e.bend ? 1 : 0]); if (e.s0 > s0 - .1 && e.s0 < s1 + .1) { y0 = Math.min(y0, y - .28); y1 = Math.max(y1, y + .28); } }
    if (!mine.length) continue; const L = dot(sub(B.p, A.p), T); x0 = -.4 - .2 * LEAN; x1 = L + .4 + 1.9 * LEAN;
    for (const layer of [0, 1]) { const some = mine.filter(m => m[4] === layer); if (some.length < 3) continue; out.push({ layer, wall, s0, s1, O, T, N: Nn, L, x0, x1, y0, y1, d0: -1.6, d1: 3.2, mine: some, w: Math.ceil((x1 - x0) / TEXEL), h: Math.ceil((y1 - y0) / TEXEL), ends: [i === 0, i + 2 === marks.length], cut: [[A.p, sideways(A.n)], [B.p, sideways(B.n)]] }); }
  }
  for (const p of out) for (const c of p.cut) if (dot(c[1], p.T) < 0) c[1] = mul(c[1], -1); return out;
}
const sideways = n => unit([n[2], 0, -n[0]]);
// lays all pieces into one picture, rows of equal height
export function layPieces(pieces) { let x = 0, y = 0, row = 0; for (const p of pieces.slice().sort((a, b) => b.h - a.h)) { const w = p.w + 2 * MARGIN, h = p.h + 2 * MARGIN; if (x + w > WIDE) { x = 0; y += row; row = 0; } p.px = x + MARGIN; p.py = y + MARGIN; x += w; row = Math.max(row, h); } return [WIDE, Math.ceil((y + row) / 16) * 16 || 16]; }
// the surface: a grid that lies on the foremost leaves
export function pieceGeometry(p, size, cell = .14) { return pieceMesh(p, pieceSurface(p, cell), size); }
// how far the surface stands out at every crossing of the grid, in metres
export function pieceSurface(p, cell = .14) {
  const nx = Math.ceil((p.x1 - p.x0) / cell), ny = Math.ceil((p.y1 - p.y0) / cell), W = nx + 1, H = ny + 1, D = new Float32Array(W * H).fill(-9), at = (i, j) => j * W + i;
  for (const [x, y, d, r] of p.mine) { const gx = (x + d * LEAN - p.x0) / cell, gy = (y - p.y0) / cell, R = r / cell + .6; for (let j = Math.max(0, Math.ceil(gy - R)); j <= Math.min(ny, gy + R); j++) for (let i = Math.max(0, Math.ceil(gx - R)); i <= Math.min(nx, gx + R); i++) { const q = 1 - ((i - gx) ** 2 + (j - gy) ** 2) / (R * R); if (q > 0) { const v = d + r * .55 * Math.sqrt(q); if (v > D[at(i, j)]) D[at(i, j)] = v; } } }
  // the surface climbs and falls gently, so a picture never gets pulled long between a flower in front and a leaf behind it: a tent over the foremost leaves
  const kx = .42 * cell, ky = .75 * cell; for (let n = 0; n < 2; n++) { for (let j = 0; j < H; j++) { for (let i = 1; i < W; i++) D[at(i, j)] = Math.max(D[at(i, j)], D[at(i - 1, j)] - kx); for (let i = W - 2; i >= 0; i--) D[at(i, j)] = Math.max(D[at(i, j)], D[at(i + 1, j)] - kx); } for (let i = 0; i < W; i++) { for (let j = 1; j < H; j++) D[at(i, j)] = Math.max(D[at(i, j)], D[at(i, j - 1)] - ky); for (let j = H - 2; j >= 0; j--) D[at(i, j)] = Math.max(D[at(i, j)], D[at(i, j + 1)] - ky); } }
  const S = D.slice(); for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { let s = 0, k = 0; for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) { const u = i + a, v = j + b; if (u < 0 || v < 0 || u >= W || v >= H) continue; const w = (a ? 1 : 2) * (b ? 1 : 2); s += D[at(u, v)] * w; k += w; } S[at(i, j)] = s / k; } return { nx, ny, S };
}
// skip 2: only every second crossing, for computers with little memory
export function pieceMesh(p, { nx: n0, ny: m0, S: S0 }, size, skip = 1) {
  const nx = Math.ceil(n0 / skip), ny = Math.ceil(m0 / skip), W = nx + 1, H = ny + 1, at = (i, j) => j * W + i, xs = Array.from({ length: W }, (_, i) => Math.min(n0, i * skip)), ys = Array.from({ length: H }, (_, j) => Math.min(m0, j * skip)), S = skip === 1 ? S0 : new Float32Array(W * H), cell = (p.x1 - p.x0) / n0; if (skip > 1) for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) S[at(i, j)] = S0[ys[j] * (n0 + 1) + xs[i]];
  const P = new Float32Array(W * H * 3), N = new Int8Array(W * H * 4), U = new Uint16Array(W * H * 2), C = new Int16Array(W * H * 2), [tw, th] = size, cut = v => Math.max(-32767, Math.min(32767, Math.round(v / 4 * 32767)));      // 24 bytes a point
  // plain numbers instead of small lists: 2.3 s for the whole lap became 0.3 s
  const look = Math.round(lookFrom(p) / Math.PI * 127); const { O, T, N: F } = p, kx = 1 / (2 * cell * skip), wide = p.x1 - p.x0, high = p.y1 - p.y0, [c0, c1] = p.cut, [e0, e1] = p.ends;
  for (let j = 0; j < H; j++) { const y = p.y0 + high * ys[j] / m0, up = j < ny ? W : 0, down = j ? W : 0, V = Math.round((p.py + (p.y1 - y) / TEXEL) / th * 65535); for (let i = 0; i < W; i++) {
    const v = j * W + i, d = S[v], X = p.x0 + wide * xs[i] / n0, x = X - d * LEAN, q0 = O[0] + T[0] * x + F[0] * d, q1 = O[1] + T[1] * x + y + F[1] * d, q2 = O[2] + T[2] * x + F[2] * d; P[v * 3] = q0; P[v * 3 + 1] = q1; P[v * 3 + 2] = q2;
    const gx = (S[i < nx ? v + 1 : v] - S[i ? v - 1 : v]) * kx, gy = (S[v + up] - S[v - down]) * kx, sx = 1 - gx * LEAN, m0 = F[0] * sx - T[0] * gx, m1 = F[1] * sx - T[1] * gx - gy, m2 = F[2] * sx - T[2] * gx, l = 127 / (Math.sqrt(m0 * m0 + m1 * m1 + m2 * m2) || 1); N[v * 4] = Math.round(m0 * l); N[v * 4 + 1] = Math.round(m1 * l); N[v * 4 + 2] = Math.round(m2 * l); N[v * 4 + 3] = look;
    U[v * 2] = Math.round((p.px + (X - p.x0) / TEXEL) / tw * 65535); U[v * 2 + 1] = V; C[v * 2] = e0 ? 32767 : cut((q0 - c0[0][0]) * c0[1][0] + (q1 - c0[0][1]) * c0[1][1] + (q2 - c0[0][2]) * c0[1][2]); C[v * 2 + 1] = e1 ? 32767 : cut(-((q0 - c1[0][0]) * c1[1][0] + (q1 - c1[0][1]) * c1[1][1] + (q2 - c1[0][2]) * c1[1][2]));
  } }
  const front = T[0] * F[2] - T[2] * F[0] > 0, index = step => { const nq = Math.ceil(ny / step) * Math.ceil(nx / step), I = new (W * H > 65535 ? Uint32Array : Uint16Array)(nq * 6); let k = 0; for (let j = 0; j < ny; j += step) for (let i = 0; i < nx; i += step) { const u = Math.min(nx, i + step), t = Math.min(ny, j + step) * W, a = j * W + i, b = j * W + u, c = t + i, d = t + u; if (front) { I[k] = a; I[k + 1] = b; I[k + 3] = b; I[k + 4] = d; } else { I[k] = b; I[k + 1] = a; I[k + 3] = d; I[k + 4] = b; } I[k + 2] = I[k + 5] = c; k += 6; } return new THREE.BufferAttribute(I, 1); };
  const make = step => { const g = new THREE.BufferGeometry(); g.setAttribute('position', aP); g.setAttribute('normal', aN); g.setAttribute('skin', aU); g.setAttribute('cut', aC); g.setIndex(index(step)); g.boundingSphere = ball; return g; }, aP = new THREE.BufferAttribute(P, 3), aN = new THREE.BufferAttribute(N, 4, true), aU = new THREE.BufferAttribute(U, 2, true), aC = new THREE.BufferAttribute(C, 2, true); const ball = roundOf(P); return [make(1), make(3)];
}
const roundOf = P => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.computeBoundingSphere(); return g.boundingSphere; };
// draws all pieces
export async function bakePieces(ctx, field, eye, rays, sun, pieces, size, between) {
  // four samples only for one piece at a time (cut), what comes out is copied into the plain pictures: 2 GB of card memory less than one big target with four samples
  const r = ctx.renderer, [w, h] = size, big = pieces.reduce((a, p) => [Math.max(a[0], p.w), Math.max(a[1], p.h)], [1, 1]).map(v => v + 2 * MARGIN), make = (w, h, o) => { const t = new THREE.RenderTarget(w, h, { count: 2, ...o }); t.textures.forEach((t, i) => { t.name = ['lit', 'own'][i]; t.type = THREE.UnsignedByteType; t.format = THREE.RGBAFormat; t.colorSpace = THREE.SRGBColorSpace; t.minFilter = o.samples ? THREE.LinearFilter : THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.generateMipmaps = !o.samples; }); r.initRenderTarget(t); return t; };
  const rt = make(w, h, { samples: 0, depthBuffer: false, generateMipmaps: true }), cut = make(...big, { samples: 4, depthBuffer: true, generateMipmaps: false }), gpu = t => t.textures.map(x => r.backend.get(x).texture), to = gpu(rt), from = gpu(cut);
  const how = mrt({ lit: vec4(0), own: vec4(0) }); how.setClearColor('lit', new THREE.Color(0, 0, 0), 0); how.setClearColor('own', new THREE.Color(0, 0, 0), 0); const scene = new THREE.Scene(), mesh = field.mesh(eye, [1], field.bakeMaterial(eye, sun), 'leaves, taking their picture'); scene.add(mesh); const cam = new THREE.Camera(); cam.matrixAutoUpdate = false; cam.coordinateSystem = r.coordinateSystem; const u = field.u, was = [u.F.value, u.thin.value, u.far.value, r.autoClear, r.getMRT(), r.getRenderTarget()], S = new THREE.Matrix4();
  u.F.value = 1100; u.thin.value = 1e6; u.far.value = 1e5; eye.forceLevel.value = 1; r.setMRT(how); r.autoClear = true; let last = 1e9; const m = new THREE.Vector3(), q = r.backend.device.queue;
  field.u.only.value = -1;
  let turn = 0; for (const p of pieces) {
    const mid = add(add(p.O, p.T, p.L / 2), [0, 1, 0], (p.y0 + p.y1) / 2); m.set(...mid); u.eye.value.copy(m); sun.aim(m); field.aim(rays, sun.cam);
    // world to (x, y, d), then the slanted view: x + d * LEAN
    const { T, N, O } = p; cam.matrixWorldInverse.set(T[0], T[1], T[2], -dot(T, O), 0, 1, 0, -O[1], N[0], N[1], N[2], -dot(N, O), 0, 0, 0, 1); cam.matrixWorld.copy(cam.matrixWorldInverse).invert(); cam.matrix.copy(cam.matrixWorld);
    const x0 = p.x0 - MARGIN * TEXEL, x1 = x0 + (p.w + 2 * MARGIN) * TEXEL, y1 = p.y1 + MARGIN * TEXEL, y0 = y1 - (p.h + 2 * MARGIN) * TEXEL, a = 2 / (x1 - x0), b = 2 / (y1 - y0), z = 1 / (p.d1 - p.d0); S.set(a, 0, a * LEAN, -a * x0 - 1, 0, b, 0, -b * y0 - 1, 0, 0, -z, p.d1 * z, 0, 0, 0, 1); cam.projectionMatrix.copy(S); cam.projectionMatrixInverse.copy(S).invert(); field.aim(eye, cam); field.bakeTo.value.set(N[0] - T[0] * LEAN, 0, N[2] - T[2] * LEAN).normalize();
    if (p.s0 !== last) { last = p.s0; field.choose(rays); r.setMRT(null); sun.draw(r); } u.only.value = p.layer; field.choose(eye); r.setMRT(how); r.setRenderTarget(cut); cut.viewport.set(0, 0, p.w + 2 * MARGIN, p.h + 2 * MARGIN); r.render(scene, cam); { const e = r.backend.device.createCommandEncoder(); to.forEach((t, i) => e.copyTextureToTexture({ texture: from[i] }, { texture: t, origin: [p.px - MARGIN, p.py - MARGIN] }, [p.w + 2 * MARGIN, p.h + 2 * MARGIN])); q.submit([e.finish()]); } between?.(turn); if (++turn % 4 === 0) await q.onSubmittedWorkDone();      // four pieces are on their way at a time, so the card never waits for the processor. between: what the processor can do meanwhile
  }
  r.setMRT(was[4]); r.setRenderTarget(was[5]); r.autoClear = was[3]; for (const t of rt.textures) r.backend.generateMipmaps(t); await q.onSubmittedWorkDone(); cut.dispose(); for (const t of cut.textures) t.dispose(); [u.F.value, u.thin.value, u.far.value] = was; u.only.value = -1; eye.forceLevel.value = -1; mesh.material.dispose(); return rt;
}
