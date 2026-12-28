// The moving parts of the playing car. All its shapes lie in a few big meshes, every point knows its part (attribute "tag"), and this list says where each part stands in the car. One small buffer for all passes.
//   const J = new Joints(list)    list as src/car/bake.js writes it. J.by.Door_l etc. are plain Object3D that anybody may move (position, quaternion, scale, visible), J.refresh() works them into the buffer
//   material.positionNode = J.place     J.turn(v): a direction in the part's axes -> the world, in the pixel shader
import * as THREE from 'three/webgpu'; import { Fn, attribute, storage, positionLocal, positionPrevious, normalLocal, modelWorldMatrix, vec3, vec4, dot, normalize, float } from 'three/tsl';
const _m = new THREE.Matrix4(), NONE = new THREE.Matrix4().makeScale(0, 0, 0);
export class Joints {
  constructor(list) {
    this.n = list.length; this.data = new Float32Array(this.n * 12); this.was = new Float32Array(this.n * 12); this.attr = new THREE.StorageBufferAttribute(this.data, 4); this.attr.name = 'parts of the car'; const rows = this.rows = storage(this.attr, 'vec4', this.n * 3).toReadOnly(); this.by = {};
    this.list = list.map((p, i) => { const o = new THREE.Object3D(), name = p.name.replace(/_1$/, ''); o.name = name; o.rotation.order = p.order || 'XYZ'; if (p.p) { o.position.fromArray(p.p); o.quaternion.fromArray(p.q); } if (p.reaches) o.userData.reaches = p.reaches; if (p.points_to) o.userData.points_to = p.points_to; o.userData.at = new THREE.Vector3().fromArray(p.at || p.p || [0, 0, 0]); this.by[name] ??= o; return { o, host: p.host, pre: p.pre ? new THREE.Matrix4().fromArray(p.pre) : new THREE.Matrix4(), post: p.post ?? 1, frame: new THREE.Matrix4(), m: new THREE.Matrix4() }; });
    // in the vertex shader
    const tag = attribute('tag', 'uvec4'); this.tag = tag; this.place = Fn(b => { const i = tag.x.mul(3).toVar(), x = rows.element(i).toVar(), y = rows.element(i.add(1)).toVar(), z = rows.element(i.add(2)).toVar(), p = vec4(positionLocal, 1).toVar(), q = vec3(dot(x, p), dot(y, p), dot(z, p)).toVar(), n = normalLocal.toVar(); normalLocal.assign(vec3(dot(x.xyz, n), dot(y.xyz, n), dot(z.xyz, n))); if (b.needsPreviousData()) positionPrevious.assign(q); return q; })();      // as before: a turning wheel moves on screen like the car it sits on (its spin is drawn, not smeared)
    // in the pixel shader. flat: the same number over the whole triangle
    const flat = (x, name) => x.toVarying(name).setInterpolation(THREE.InterpolationSamplingType.FLAT), part = flat(float(tag.x), 'carPart').add(.5).toUint(); this.surface = flat(float(tag.y), 'carSurface'); this.shade = float(tag.z).div(255).toVarying('carShade'); this.flag = flat(float(tag.w), 'carFlag');
    this.turn = v => { const i = part.mul(3), q = vec3(v); return normalize(modelWorldMatrix.mul(vec4(dot(rows.element(i).xyz, q), dot(rows.element(i.add(1)).xyz, q), dot(rows.element(i.add(2)).xyz, q), 0)).xyz); }; this.carry = v => { const i = part.mul(3), q = vec3(v); return modelWorldMatrix.mul(vec4(dot(rows.element(i).xyz, q), dot(rows.element(i.add(1)).xyz, q), dot(rows.element(i.add(2)).xyz, q), 0)).xyz; };
    this.is = name => { const k = list.findIndex(p => p.name === name); return float(part.equal(k)); };
    this.refresh();
  }
  // place in the car = host x pre x its own place and turn, points of mirrored parts turned round (post)
  refresh() {
    const { list: L, data: D, was: W } = this; let same = true; for (let i = 0; i < L.length; i++) { const p = L[i], o = p.o; p.frame.compose(o.position, o.quaternion, o.scale).premultiply(p.pre); if (p.host >= 0) p.frame.premultiply(L[p.host].frame); const e = (o.visible ? p.frame : NONE).elements, a = i * 12, s = p.post; D[a] = e[0] * s; D[a + 1] = e[4]; D[a + 2] = e[8]; D[a + 3] = e[12]; D[a + 4] = e[1] * s; D[a + 5] = e[5]; D[a + 6] = e[9]; D[a + 7] = e[13]; D[a + 8] = e[2] * s; D[a + 9] = e[6]; D[a + 10] = e[10]; D[a + 11] = e[14]; }
    for (let i = 0; i < D.length; i++) if (D[i] !== W[i]) { same = false; W[i] = D[i]; } if (!same) this.attr.needsUpdate = true; return !same;
  }
  // where a part stands in the car now, without the mirror flip of its points: for the shapes that rays hit
  matrix(i, out = new THREE.Matrix4()) { const p = this.list[i]; out.copy(p.frame); return p.post < 0 ? out.multiply(_m.makeScale(-1, 1, 1)) : out; }
}
