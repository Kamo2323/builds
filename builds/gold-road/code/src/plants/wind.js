// One wind for everything: leaves, petals, hair, cloth, mist, sound. Metres per second at any place and time.
//   shader: windAt(position, time) -> vec3      processor: windCpu(x, y, z, time, out)      wind.strength.value 0 .. 2
// Gusts are wide fronts that travel with the wind, with calm pauses between them.
import * as THREE from 'three/webgpu'; import { Fn, vec2, vec3, float, texture, uniform, smoothstep } from 'three/tsl';
const N = 128, WIND = new THREE.Vector2(.80, .60).normalize(), DIR = WIND; export { DIR }; export const WIND_DIR = WIND, TRAVEL = 8.5, CALM = .7, GUST = 7.5;
const lattice = (seed, c) => { let s = seed; const a = new Float32Array(c * c); for (let i = 0; i < a.length; i++) { s = Math.imul(s ^ s >>> 15, 2246822519) + 0x9e3779b9 | 0; let t = Math.imul(s ^ s >>> 13, 3266489917); a[i] = ((t ^ t >>> 16) >>> 0) / 4294967296; } return a; };
const field = seed => { const o = new Float32Array(N * N); let sum = 0; [[4, 1], [8, .55], [16, .32], [32, .18]].forEach(([c, w], k) => { const g = lattice(seed + k * 77, c); sum += w; for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const x = i / N * c, y = j / N * c, a = Math.floor(x), b = Math.floor(y), f = x - a, h = y - b, u = f * f * (3 - 2 * f), v = h * h * (3 - 2 * h), G = (p, q) => g[(q % c) * c + p % c]; o[j * N + i] += w * ((G(a, b) * (1 - u) + G(a + 1, b) * u) * (1 - v) + (G(a, b + 1) * (1 - u) + G(a + 1, b + 1) * u) * v); } }); for (let i = 0; i < o.length; i++) o[i] = Math.min(1, Math.max(0, (o[i] / sum - .5) * 1.7 + .5)); return o; };
const A = field(9), B = field(31), pix = new Uint8Array(N * N * 4); for (let i = 0; i < N * N; i++) { pix[i * 4] = A[i] * 255; pix[i * 4 + 1] = B[i] * 255; pix[i * 4 + 2] = A[(i * 7 + 911) % (N * N)] * 255; pix[i * 4 + 3] = 255; }
export const noise = new THREE.DataTexture(pix, N, N, THREE.RGBAFormat); noise.wrapS = noise.wrapT = THREE.RepeatWrapping; noise.minFilter = noise.magFilter = THREE.LinearFilter; noise.generateMipmaps = false; noise.needsUpdate = true;
export const wind = { strength: uniform(1), now: uniform(0), before: uniform(0) };
const S = (u, v) => texture(noise, vec2(u, v)).level(0);
export const gustAt = Fn(([p, t]) => { const a = p.x.mul(DIR.x).add(p.z.mul(DIR.y)).sub(t.mul(TRAVEL)).toVar(), c = p.z.mul(DIR.x).sub(p.x.mul(DIR.y)).toVar(); return smoothstep(.40, .80, S(a.div(150), c.div(260)).r.mul(.68).add(S(a.div(47).add(.37), c.div(70)).g.mul(.32))); });
export const windAt = Fn(([p, t]) => {
  const a = p.x.mul(DIR.x).add(p.z.mul(DIR.y)).sub(t.mul(TRAVEL)).toVar(), c = p.z.mul(DIR.x).sub(p.x.mul(DIR.y)).toVar(), g = smoothstep(.40, .80, S(a.div(150), c.div(260)).r.mul(.68).add(S(a.div(47).add(.37), c.div(70)).g.mul(.32))).toVar();
  const e = S(a.div(17).add(p.y.mul(.03)), c.div(15).add(p.y.mul(.05))).rg.sub(.5).toVar(), s = g.mul(GUST).add(CALM).toVar(), f = s.mul(e.x.mul(.9).add(1)).toVar(), l = s.mul(e.y).mul(.9).toVar();
  return vec3(f.mul(DIR.x).sub(l.mul(DIR.y)), e.x.mul(s).mul(.35), f.mul(DIR.y).add(l.mul(DIR.x))).mul(wind.strength);
});
const look = (F, u, v) => { u = (u - Math.floor(u)) * N - .5; v = (v - Math.floor(v)) * N - .5; const a = Math.floor(u), b = Math.floor(v), f = u - a, h = v - b, G = (i, j) => F[((j + N) % N) * N + (i + N) % N]; return (G(a, b) * (1 - f) + G(a + 1, b) * f) * (1 - h) + (G(a, b + 1) * (1 - f) + G(a + 1, b + 1) * f) * h; };
const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export function windCpu(x, y, z, t, o = {}) { const a = x * DIR.x + z * DIR.y - t * TRAVEL, c = z * DIR.x - x * DIR.y, g = ss(.40, .80, look(A, a / 150, c / 260) * .68 + look(B, a / 47 + .37, c / 70) * .32), ex = look(A, a / 17 + y * .03, c / 15 + y * .05) - .5, ey = look(B, a / 17 + y * .03, c / 15 + y * .05) - .5, k = wind.strength.value, s = g * GUST + CALM, f = s * (ex * .9 + 1), l = s * ey * .9; o.x = (f * DIR.x - l * DIR.y) * k; o.y = ex * s * .35 * k; o.z = (f * DIR.y + l * DIR.x) * k; o.gust = g; return o; }
