import { T, V, r, rand, mesh, cl, mix, cos, sin, tau } from './core.js'
import { white, blue } from './light.js'
export let shardCount = 0
// Clip a rectangle against the perpendicular bisectors of all other sites.
function cell(sites, x, y, aspect) {
  let poly = [
    [0, 0],
    [1, 0],
    [1, 1],
    [0, 1],
  ]
  for (let [a, b] of sites) {
    if (a === x && b === y) continue
    let dist = ([u, v]) => (u - (x + a) / 2) * (a - x) * aspect ** 2 + (v - (y + b) / 2) * (b - y)
    let next = []
    poly.forEach((p, i) => {
      let q = poly[(i + 1) % poly.length],
        d = dist(p),
        e = dist(q)
      if (d <= 0) next.push(p)
      if (d <= 0 != e <= 0) next.push([mix(p[0], q[0], d / (d - e)), mix(p[1], q[1], d / (d - e))])
    })
    poly = next
  }
  return poly
}
export function breakable(
  parent,
  fn,
  num,
  mat = blue,
  depth = 0.023,
  mult = 1,
  texture = (u, v) => [u, v],
) {
  const prop = { position: [], normal: [], uv: [], seed: [], pivot: [], vein: [] },
    sites = Array.from({ length: num }, () => [rand(), rand()])
  let roughness = 0
  const at = ([u, v]) => {
    let shift = roughness * Math.sin(52 * u + 13 * v) * Math.sin(22 * v + 14 * u)
    let bend = roughness * Math.sin(37 * u - 18 * v) * Math.cos(22 * u + 34 * v)
    return V(
      ...fn(
        cl(u + (shift * Math.sin(Math.PI * u)) / Math.max(1, aspect)),
        cl(v + bend * Math.sin(Math.PI * v)),
      ),
    )
  }
  let aspect = 0
  for (let i = 0; i < 8; i++) aspect += at([i / 8, 0.5]).distanceTo(at([(i + 1) / 8, 0.5]))
  aspect = Math.min(13, Math.max(0.4, aspect / at([0.5, 0]).distanceTo(at([0.5, 1]))))
  roughness = 0.0095
  for (let [x, y] of sites) {
    let poly = cell(sites, x, y, aspect),
      ctr = at([x, y]),
      a = r(0, tau),
      str = r(0.68, 2.82) * mult
    let out = V(sin(a), r(-0.88, 1.08), cos(a)).normalize().multiplyScalar(str)
    out.y += 0.17
    out.x *= 1.31
    if (ctr.y > 1.8) out.y += 0.28
    let spin = r(-4.4, 4.4)
    if (mult < 0.55) {
      spin *= 0.018
      out.multiplyScalar(0.048)
    }
    function add(p, d, inset = 0, wall = 0, nrm = null) {
      let [u, v] = p,
        b = at(p),
        n = at([u + 0.0002, v])
          .sub(at([u - 0.0002, v]))
          .cross(at([u, v + 0.0002]).sub(at([u, v - 0.0002])))
          .normalize()
      if (!n.lengthSq()) n.set(0, 0, 1)
      b.addScaledVector(n, -depth * inset)
      prop.position.push(...b.toArray())
      prop.normal.push(...(nrm || n).toArray())
      prop.uv.push(...texture(u, v))
      prop.seed.push(...out.toArray(), spin)
      prop.pivot.push(...ctr.toArray())
      prop.vein.push(d, wall)
    }
    let c = [x, y]
    function blend(p, q, f) {
      return [mix(p[0], q[0], f), mix(p[1], q[1], f)]
    }
    function dist(p, q, h) {
      let v = at(p),
        w = at(q),
        d = w.sub(v),
        l = d.length()
      return at(h).sub(v).cross(d).length() / (l || 1)
    }
    for (let i = 0; i < poly.length; i++) {
      let p = poly[i],
        q = poly[(i + 1) % poly.length],
        height = dist(p, q, c)
      let steps = Math.max(
        3,
        Math.ceil(at(p).distanceTo(at(q)) / 0.036),
        Math.ceil(Math.abs(p[0] - q[0]) * 10),
      )
      for (let j = 0; j < steps; j++) {
        let l = blend(p, q, j / steps),
          h = blend(p, q, (j + 1) / steps)
        let n = at(h)
          .sub(at(l))
          .cross(at(c).sub(at(l)))
          .normalize()
          .cross(at(h).sub(at(l)))
          .normalize()
        add(l, 0, 0, 1, n)
        add(l, 0, 1, 1, n)
        add(h, 0, 0, 1, n)
        add(h, 0, 0, 1, n)
        add(l, 0, 1, 1, n)
        add(h, 0, 1, 1, n)
        let k = 3
        for (let b = 0; b < k; b++) {
          let t = b / k,
            t2 = (b + 1) / k,
            L = blend(l, c, t),
            H = blend(h, c, t),
            K = blend(h, c, t2)
          add(L, height * t)
          add(H, height * t)
          add(K, height * t2)
          if (b < k - 1) {
            add(L, height * t)
            add(K, height * t2)
            add(blend(l, c, t2), height * t2)
          }
        }
      }
    }
    shardCount++
  }
  let g = new T.BufferGeometry()
  for (let k in prop)
    g.setAttribute(
      k,
      new T.Float32BufferAttribute(prop[k], k == 'uv' || k == 'vein' ? 2 : k == 'seed' ? 4 : 3),
    )
  let o = mesh(parent, g, mat)
  o.frustumCulled = false
  return o
}
