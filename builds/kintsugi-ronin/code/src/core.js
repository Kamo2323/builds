import * as T from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
export { T }
export const scene = new T.Scene(),
  V = (...a) => new T.Vector3(...a),
  pi = Math.PI,
  tau = 2 * pi,
  { sin, cos, pow, abs, sqrt } = Math
let state = 7741
export const rand = () => (state = (Math.imul(1664525, state) + 1013904223) >>> 0) / 4294967296,
  r = (a = 0, b = 1) => a + rand() * (b - a),
  pick = (a) => a[Math.floor(r(0, a.length))],
  mix = (a, b, t) => a + (b - a) * t,
  cl = (x) => Math.min(1, Math.max(0, x)),
  s = (a, b, x) => {
    x = cl((x - a) / (b - a))
    return x * x * (3 - 2 * x)
  },
  bell = (a, b, x) => Math.exp(-(((x - a) / b) ** 2))
export const group = (parent, x = 0, y = 0, z = 0) => {
  let o = new T.Group()
  parent.add(o)
  o.position.set(x, y, z)
  return o
}
export function mesh(parent, g, m, x = 0, y = 0, z = 0) {
  let a = new T.Mesh(g, m)
  parent.add(a)
  a.position.set(x, y, z)
  return a
}
const sphere = new T.SphereGeometry(1, 24, 16),
  cube = new T.BoxGeometry()
export function ball(p, m, x, y, z, w, h = w, d = w, g = sphere) {
  let o = mesh(p, g, m, x, y, z)
  o.scale.set(w, h, d)
  return o
}
export const box = (...a) => ball(...a, cube)
export function tube(p, m, points, rad, n = 8, count = 0) {
  let pts = points.map((a) => (a.isVector3 ? a : V(...a))),
    path = new T.CatmullRomCurve3(pts),
    N = count || Math.max(5, pts.length * 3)
  let g = new T.TubeGeometry(path, N, typeof rad == 'number' ? rad : 1, n)
  if (typeof rad == 'function') {
    let pos = g.attributes.position
    for (let i = 0; i <= N; i++) {
      let c = path.getPointAt(i / N),
        w = rad(i / N)
      for (let j = 0; j <= n; j++) {
        let k = i * (n + 1) + j,
          q = V().fromBufferAttribute(pos, k).sub(c).multiplyScalar(w).add(c)
        pos.setXYZ(k, q.x, q.y, q.z)
      }
    }
    g.computeVertexNormals()
  }
  return mesh(p, g, m)
}
export function rod(p, m, a, b, w, w2 = w, n = 16) {
  let v = V(...a),
    u = V(...b),
    dir = u.clone().sub(v),
    o = mesh(p, new T.CylinderGeometry(w2, w, v.distanceTo(u), n), m, ...v.lerp(u, 0.5).toArray())
  o.quaternion.setFromUnitVectors(V(0, 1, 0), dir.normalize())
  return o
}
export function ring(p, m, x, y, z, w, t, axis = 'z', a = tau) {
  let o = mesh(p, new T.TorusGeometry(w, t, 8, 48, a), m, x, y, z)
  if (axis == 'y') o.rotation.x = pi / 2
  if (axis == 'x') o.rotation.y = pi / 2
  return o
}
export function grid(n, k, fn) {
  let g = new T.PlaneGeometry(1, 1, n, k),
    pos = g.attributes.position
  for (let j = 0; j <= k; j++)
    for (let i = 0; i <= n; i++) {
      let v = fn(i / n, 1 - j / k)
      pos.setXYZ(j * (n + 1) + i, ...v)
    }
  g.computeVertexNormals()
  return g
}
export function batch(parent) {
  let list = new Map()
  for (let o of [...parent.children]) {
    if (!o.isMesh || o.isInstancedMesh || o.userData.dynamic || o.geometry.attributes.seed) continue
    o.updateMatrix()
    let g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone()
    g.applyMatrix4(o.matrix)
    if (!list.has(o.material)) list.set(o.material, [])
    list.get(o.material).push(g)
    parent.remove(o)
  }
  for (let [m, gs] of list) mesh(parent, mergeGeometries(gs), m)
}
export const sun = V(-0.355, 0.246, -1).normalize()
export let U = {
  time: { value: 0 },
  life: { value: 0 },
  burst: { value: 0 },
  heat: { value: 0 },
  ignite: { value: 0 },
  mode: { value: 0 },
  sun: { value: sun },
  shadeMap: { value: null },
  shadowMat: { value: new T.Matrix4() },
  flash: { value: 0 },
  gust: { value: 0 },
}
export const uniform = `uniform float time,life,burst,heat,ignite,mode,flash,gust;uniform vec3 sun;`
export function canvasTexture(w, h, draw) {
  let c = document.createElement('canvas')
  c.width = w
  c.height = h
  draw(c.getContext('2d'))
  let tex = new T.CanvasTexture(c)
  tex.wrapS = tex.wrapT = T.RepeatWrapping
  tex.anisotropy = 4
  return tex
}
