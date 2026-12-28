// Draws every loose thing of the game with ONE object and one material: a list of draws (one for each kind and level that is in sight), places and turns in one buffer that is filled once a picture.
//   herd.begin(eye); herd.put(kind number, x, y, z, qx, qy, qz, qw, size, old place and turn (array, offset) or null, r, g, b, glow); herd.end()
import * as THREE from 'three/webgpu'; import { Fn, If, attribute, uv, vec2, vec3, vec4, float, texture, positionLocal, positionPrevious, normalLocal, normalView, normalWorld, positionView, cross, dot, sin, cos, mix, max, sqrt, step, uniform, cameraViewMatrix, faceDirection, smoothstep, normalize } from 'three/tsl';
import { clock, setReactive } from '../shared/material.js'; import { SUN_DIR } from '../shared/world.js'; import { bump } from '../props/sheet.js';
// dark paint is never darker than .04, dark metal counts as painted, and what stands in the shade gets a little light from the ground: black lumps in the air read as holes in the picture
const FILL = uniform(.5), W = 20, turn = (q, v) => v.add(cross(q.xyz, cross(q.xyz, v).add(v.mul(q.w))).mul(2));
export { FILL };
export class Herd {
  constructor(pack, { max = 1400, film = false, sun = null } = {}) {
    this.names = Object.keys(pack.kinds); this.id = Object.fromEntries(this.names.map((n, i) => [n, i])); this.kinds = this.names.map(n => { const k = pack.kinds[n], s = k.hi.map((v, i) => v - k.lo[i]); return { ...k, name: n, size: s, r: Math.hypot(...s) / 2, mid: k.lo.map((v, i) => (v + k.hi[i]) / 2) }; }); this.max = max; this.film = film;
    const g = this.geometry = pack.geometry, D = this.D = new Float32Array(max * W), B = this.B = new THREE.InstancedInterleavedBuffer(D, W, 1); ['iP', 'iQ', 'iO', 'iR', 'iT'].forEach((n, i) => g.setAttribute(n, new THREE.InterleavedBufferAttribute(B, 4, i * 4))); g.instanceCount = max; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
    const n = this.kinds.length * 3; this.args = new Uint32Array(n * 5); this.kinds.forEach((k, i) => k.lv.forEach(([from, count], l) => this.args.set([count, 0, from, k.from, 0], (i * 3 + l) * 5))); this.I = new THREE.IndirectStorageBufferAttribute(this.args, 5); this.offs = [0]; g.setIndirect(this.I, this.offs);
    this.S = new Float32Array(max * W); this.slot = new Int16Array(max); this.count = new Int32Array(n); this.at = new Int32Array(n); this.n = 0; this.eye = new THREE.Vector3(); this.fw = new THREE.Vector3(); this.far = film ? 2.3 : 1; this.lost = 0;
    const m = this.material = this.skin(pack, sun), o = this.mesh = new THREE.Mesh(g, m); o.name = 'loose things'; o.frustumCulled = false; o.castShadow = o.receiveShadow = true; o.matrixAutoUpdate = false; o.userData.dry = o.userData.noRays = true;
  }
  skin(pack, sun) {
    const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), iP = attribute('iP', 'vec4'), iQ = attribute('iQ', 'vec4'), iO = attribute('iO', 'vec4'), iR = attribute('iR', 'vec4'), iT = attribute('iT', 'vec4'), N4 = attribute('normal', 'vec4'), coat = attribute('coat', 'vec4');
    const flutter = (p, t, s) => { const w = N4.w, a = t.mul(5.2).add(s.mul(1.7)); return p.add(N4.xyz.mul(w.mul(w).mul(.6).add(w.mul(.4))).mul(sin(dot(p, vec3(2.9, 3.7, 2.3)).add(a)).mul(.055).add(sin(dot(p, vec3(-7.1, 4.3, 5.9)).add(a.mul(1.83))).mul(.026)))); };
    m.positionNode = Fn(b => { const p = positionLocal.toVar(); if (b.needsPreviousData()) positionPrevious.assign(turn(iR, flutter(p, clock.last, iP.x.add(iP.z)).mul(iP.w)).add(iO.xyz)); normalLocal.assign(turn(iQ, N4.xyz)); return turn(iQ, flutter(p, clock.now, iP.x.add(iP.z)).mul(iP.w)).add(iP.xyz); })();
    const code = coat.w.mul(255).add(.5).floor().toVarying('coatL').setInterpolation(THREE.InterpolationSamplingType.FLAT), C = coat.xyz.toVarying('coatC'), T = iT.toVarying('coatT').setInterpolation(THREE.InterpolationSamplingType.FLAT), L = vec3(...SUN_DIR);
    const dye = step(127.5, code), l = code.sub(dye.mul(128)).add(.25).floor(), c = texture(pack.C, uv()).depth(l), n = texture(pack.N, uv()).depth(l), paint = c.rgb.mul(C.mul(C).mul(1.4)).mul(mix(vec3(1), T.rgb, dye)).toVar(), P = { col: paint.add(vec3(.040, .040, .042).mul(smoothstep(.055, 0, dot(paint, vec3(.2126, .7152, .0722))))), l, metal: c.w.mul(mix(.25, 1, smoothstep(.04, .30, dot(paint, vec3(.2126, .7152, .0722))))), xy: n.xy.mul(2).sub(1), rough: n.z, shade: n.w };
    m.colorNode = P.col; m.metalnessNode = P.metal; m.roughnessNode = P.rough.clamp(.05, 1); m.aoNode = P.shade; m.normalNode = bump(P.xy.x, P.xy.y, sqrt(max(float(1).sub(P.xy.dot(P.xy)), .05)));
    // cloth lets the sun through (its other side glows), lanterns shine by themselves: glow 0 to 1 = how much sun stands on it, above 1 = lamp
    if (sun) m.emissiveNode = Fn(() => { const cloth = step(3.5, P.l).mul(step(P.l, 4.5)).toVar(), back = dot(normalView, cameraViewMatrix.transformDirection(L)).negate().max(0), leaf = step(7.5, P.l).mul(step(P.l, 8.5)); const shade = P.col.mul(vec3(.62, .70, .80)).mul(normalWorld.y.mul(.35).add(.65)).mul(T.w.oneMinus().max(0)).mul(FILL); return P.col.mul(sun).mul(back.mul(T.w.min(1)).mul(cloth.mul(.17).add(leaf.mul(.12)))).add(P.col.mul(T.w.sub(1).max(0)).mul(cloth)).add(shade); })();
    m.name = 'loose things'; return setReactive(m, .15);
  }
  begin(camera) { this.n = 0; this.count.fill(0); this.eye.setFromMatrixPosition(camera.matrixWorld); camera.getWorldDirection(this.fw); const m = camera.matrixWorld.elements; this.rx = m[0]; this.ry = m[1]; this.rz = m[2]; this.wide = this.film ? 1e3 : 1 / camera.projectionMatrix.elements[0]; }
  // o: array with the old place (3), a gap and the old turn (4) from offset at, or null when it stands still
  put(k, x, y, z, a, b, c, d, size, o, at, r, g, bl, glow) {
    const K = this.kinds[k], e = this.eye, dx = x - e.x, dy = y - e.y, dz = z - e.z, d2 = dx * dx + dy * dy + dz * dz, R = K.r * size, far = (45 + 170 * R) * this.far; if (d2 > far * far) return false; const ahead = dx * this.fw.x + dy * this.fw.y + dz * this.fw.z; if (ahead < -14 - R || Math.abs(dx * this.rx + dy * this.ry + dz * this.rz) > Math.max(0, ahead) * this.wide + 14 + 1.5 * R) return false; /* 14 m of room for shadows and the car's paint */ if (this.n >= this.max) { this.lost++; return false; }
    const near = (5 + 13 * R) * this.far, l = d2 < near * near ? 0 : d2 < near * near * 14 ? 1 : 2, s = k * 3 + l, S = this.S, i = this.n++, w = i * W; this.slot[i] = s; this.count[s]++;
    S[w] = x; S[w + 1] = y; S[w + 2] = z; S[w + 3] = size; S[w + 4] = a; S[w + 5] = b; S[w + 6] = c; S[w + 7] = d; if (o) { S[w + 8] = o[at]; S[w + 9] = o[at + 1]; S[w + 10] = o[at + 2]; S[w + 12] = o[at + 4]; S[w + 13] = o[at + 5]; S[w + 14] = o[at + 6]; S[w + 15] = o[at + 7]; } else { S[w + 8] = x; S[w + 9] = y; S[w + 10] = z; S[w + 12] = a; S[w + 13] = b; S[w + 14] = c; S[w + 15] = d; } S[w + 16] = r; S[w + 17] = g; S[w + 18] = bl; S[w + 19] = glow; return true;
  }
  end() {
    const { count, at, args, offs, S, D, slot, n } = this; let sum = 0, m = 0; for (let s = 0; s < count.length; s++) { at[s] = sum; const c = count[s]; args[s * 5 + 1] = c; args[s * 5 + 4] = sum; sum += c; if (c) offs[m++] = s * 20; } offs.length = m;
    for (let i = 0; i < n; i++) { const to = at[slot[i]]++ * W, from = i * W; for (let c = 0; c < W; c++) D[to + c] = S[from + c]; }
    this.mesh.visible = n > 0; if (!n) return; this.I.needsUpdate = true; this.B.clearUpdateRanges(); this.B.addUpdateRange(0, n * W); this.B.needsUpdate = true;
  }
  dispose() { this.geometry.dispose(); this.material.dispose(); }
}
void vec2; void vec4; void If; void cos; void positionView; void faceDirection; void smoothstep; void normalize;
