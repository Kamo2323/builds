import {
  T,
  V,
  r,
  pick,
  pi,
  tau,
  cos,
  sin,
  abs,
  sqrt,
  mix,
  s,
  bell,
  scene,
  group,
  mesh,
  ball,
  box,
  rod,
  tube,
  ring,
  grid,
  batch,
  U,
} from './core.js'
import {
  white,
  blue,
  ivory,
  gold,
  dark,
  lacquer,
  navy,
  silk,
  cord,
  steel,
  molten,
  eyes,
  cloth,
} from './light.js'
import { breakable } from './fracture.js'
import { face, badge } from './head.js'
const seq = (n, fn) => Array.from({ length: n + 1 }, (_, i) => fn(i / n))
const hero = group(scene),
  hips = group(hero, 0, 1.55, 0),
  body = group(hips),
  bust = group(body, 0, 0.89, 0),
  head = face(bust)
export { hero, head }
const legs = [],
  limbs = [],
  flags = []
// Flexible underlayers and ribbed greaves
function link(a, b, parent) {
  let p = group(parent, ...a),
    v = V(...b).sub(V(...a))
  p.quaternion.setFromUnitVectors(V(0, -1, 0), v.normalize())
  return p
}
function band(p, m, y, w, h, d) {
  let o = rod(p, m, [0, y - h * 0.5, 0], [0, y + h * 0.5, 0], w, w * 0.99, 40)
  o.scale.z = d / w
  return o
}
function hem(p, fn, m = gold, v = 0, w = 0.009) {
  return tube(
    p,
    m,
    seq(20, (t) => fn(t, v)),
    w,
  )
}
function studs(p, fn, count, v, d = 0.014) {
  for (let i = 0; i < count; i++) ball(p, gold, ...fn((i + 0.5) / count, v), d)
}
for (let d of [-1, 1]) {
  let a = [d * 0.211, 1.54, 0],
    b = [d * 0.51, 0.84, d * 0.245 + 0.148],
    c = [d * 0.694, 0.14, d * 0.31]
  let thigh = link(a, b, hero),
    shin = link(b, c, hero)
  let l = V(...a).distanceTo(V(...b)),
    k = V(...b).distanceTo(V(...c))
  ball(thigh, cloth, 0, -l * 0.5, 0, 0.217, l * 0.65, 0.222)
  for (let j = 0; j < 13; j++) {
    let t = (j * tau) / 13
    tube(
      thigh,
      cloth,
      seq(8, (u) => [0.201 * sin(t) * sin(u * 2.15 + 0.52), -u * l, 0.204 * cos(t) * sin(u * 2.15 + 0.52)]),
      (u) => 0.019 + 0.026 * sin(pi * u),
    )
  }
  for (let j = 0; j < 5; j++)
    band(thigh, j % 2 ? navy : dark, -l + 0.052 * j, 0.198, 0.048, 0.207).rotation.z = d * 0.11
  ball(shin, dark, 0, -k * 0.43, 0, 0.14, k * 0.68, 0.161)
  for (let j = 0; j < 8; j++)
    band(shin, j % 2 ? cord : lacquer, -k * (0.21 + j * 0.105), 0.158 - j * 0.006, 0.049, 0.166 - j * 0.005)
  let f = (u, v) => {
    let a = (u - 0.5) * 3.54,
      w = 0.116 + 0.059 * v
    return [w * sin(a), -k + 0.031 + v * (k - 0.102) + 0.036 * cos(a), w * 1.1 * cos(a)]
  }
  breakable(shin, f, 13, blue, 0.024)
  for (let t of [0, 1]) hem(shin, f, gold, t)
  for (let t of [0.22, 0.5, 0.78])
    tube(
      shin,
      gold,
      seq(10, (v) => f(t, v)),
      0.008,
    )
  for (let j = 0; j < 3; j++) {
    let fn = (u, v) => {
      let a = (u - 0.5) * 3.43
      return [
        0.181 * sin(a),
        -0.13 + 0.096 * j + 0.12 * v + 0.031 * cos(a),
        0.171 * cos(a) + 0.045 - 0.043 * v,
      ]
    }
    breakable(shin, fn, 4, j == 1 ? blue : white, 0.017, 0.84)
    hem(shin, fn)
    studs(shin, fn, 5, 0.31)
  }
  let foot = group(hero, ...c)
  legs.push({ d, thigh, shin, foot, l, k })
  foot.rotation.y = 0.72 * d
  ball(foot, lacquer, 0, -0.071, 0.083, 0.15, 0.087, 0.295)
  ball(foot, cloth, 0, 0.013, 0.046, 0.136, 0.134, 0.24)
  for (let j = 0; j < 5; j++)
    tube(
      foot,
      j == 4 ? gold : navy,
      [
        [-0.128, -0.053, 0.045 + j * 0.06],
        [0, 0.109 - 0.019 * j, 0.05 + j * 0.06],
        [0.128, -0.053, 0.045 + j * 0.06],
      ],
      0.022,
    )
  for (let o of [thigh, shin, foot]) batch(o)
}
// Cuirass. Each strip has a raised rolled lip, gold fasteners and dark lacing.
ball(body, cloth, 0, 0.492, -0.04, 0.47, 0.63, 0.286)
ball(body, dark, 0, 0.966, 0, 0.211, 0.28, 0.198)
for (let j = 0; j < 6; j++) {
  let fn = (u, v) => {
    let a = (u - 0.5) * tau,
      w = 0.34 + 0.031 * j + 0.015 * (1 - v)
    return [
      w * sin(a),
      0.047 + 0.132 * j + 0.16 * v - 0.056 * cos(a) + 0.042 * abs(sin(a)),
      (0.267 + j * 0.011 + 0.033 * (1 - v)) * cos(a),
    ]
  }
  breakable(body, fn, 13, j % 3 === 2 ? white : blue, 0.023, 0.92, (u, v) => [u * 2, v])
  hem(body, fn, gold, 0, 0.008)
  hem(body, fn, navy, 0.13, 0.009)
  studs(body, fn, 26, 0.29, 0.012)
  for (let d of [-1, 1])
    for (let n = 0; n < 3; n++) {
      let u = 0.5 + d * (0.095 + n * 0.027)
      tube(
        body,
        n == 1 ? cord : lacquer,
        seq(4, (t) => {
          let [x, y, z] = fn(u + d * 0.01 * (t - 0.5), t)
          return [x * 1.024, y, z * 1.053]
        }),
        0.011,
      )
    }
}
let chest = (u, v) => {
  let a = (u - 0.5) * 3.19
  return [
    (0.517 - 0.094 * v) * sin(a),
    0.797 + 0.236 * v - 0.145 * cos(a) + 0.026 * v * sin(5 * a),
    (0.371 - 0.139 * v) * cos(a) + 0.018,
  ]
}
breakable(body, chest, 21, blue, 0.035)
hem(body, chest)
hem(body, chest, gold, 1, 0.014)
studs(body, chest, 17, 0.19)
badge(body, 0, 0.756, 0.379, 0.128)
for (let d of [-1, 1]) {
  let t = seq(15, (u) => [
    d * (0.077 + 0.356 * u),
    0.76 + 0.167 * u + 0.028 * sin(u * pi),
    0.37 - 0.206 * u * u,
  ])
  for (let i = 0; i < 2; i++)
    tube(
      body,
      i ? gold : cord,
      t.map(([x, y, z]) => [x, y - 0.025 * i, z]),
      i ? 0.009 : 0.019,
    )
}
// Silk sash and segmented skirt
for (let j = 0; j < 5; j++)
  band(hips, j % 2 ? silk : cord, 0.018 + j * 0.032, 0.391, 0.05, 0.32).rotation.z = 0.082 * sin(j)
for (let i = 0; i < 9; i++) {
  let a = (i * tau) / 9
  for (let j = 0; j < 4; j++) {
    let fn = (u, v) => {
      let b = a + (u - 0.5) * 0.64,
        w = 0.409 + 0.063 * j + 0.102 * (1 - v)
      return [
        w * sin(b),
        -0.079 - j * 0.143 + 0.192 * v + 0.045 * cos((u - 0.5) * pi) + 0.08 * abs(sin(b)) * j * 0.28,
        w * 0.82 * cos(b),
      ]
    }
    breakable(hips, fn, 4, j % 3 ? blue : white, 0.018, 1.13)
    hem(hips, fn, j == 3 ? gold : lacquer, 0, 0.013)
    studs(hips, fn, 5, 0.218, 0.012)
    for (let u of [0.16, 0.24, 0.76, 0.84])
      tube(
        hips,
        cord,
        seq(4, (v) => {
          let [x, y, z] = fn(u, v)
          return [x * 1.02, y, z * 1.02]
        }),
        0.01,
      )
  }
}
badge(hips, -0.14, 0.043, 0.345, 0.084)
for (let i = 0; i < 6; i++)
  tube(
    hips,
    i % 2 ? gold : cord,
    [
      [-0.14, 0.063, 0.331],
      [-0.23 - 0.015 * i, -0.063, 0.492],
      [-0.155 - 0.023 * i, -0.245, 0.534],
      [-0.12 - 0.031 * i, -0.34, 0.544],
    ],
    (t) => 0.008 + 0.015 * t * t,
  )
for (let i = 0; i < 5; i++) {
  let a = ring(bust, i % 2 ? silk : cord, 0, 0.071 + i * 0.037, 0, 0.292 - 0.009 * i, 0.067, 'y')
  a.scale.x = 1.21
  a.rotation.y = 0.18 * cos(i * 4)
  a.rotation.x += 0.094 * sin(i * 4)
}
batch(bust)
function glove(p) {
  ball(p, dark, 0, 0, 0, 0.106, 0.129, 0.11)
  for (let j = 0; j < 4; j++) {
    let x = (j - 1.5) * 0.047
    tube(
      p,
      lacquer,
      [
        [x, -0.071, -0.059],
        [x, -0.089, 0.046],
        [x, -0.036, 0.112],
        [x, 0.03, 0.096],
      ],
      0.028,
    )
    tube(
      p,
      j % 2 ? navy : steel,
      [
        [x, -0.094, 0.019],
        [x, -0.081, 0.089],
        [x, -0.039, 0.111],
      ],
      0.022,
    )
  }
  tube(
    p,
    navy,
    [
      [0.079, 0.062, -0.035],
      [0.107, 0.018, 0.081],
      [0.056, -0.042, 0.118],
    ],
    0.039,
  )
}
const hands = []
for (let d of [-1, 1]) {
  let upper = group(body),
    fore = group(body),
    hand = group(body),
    pad = group(body, d * 0.51, 0.888, 0)
  limbs.push({ upper, fore, hand, pad, d })
  hands.push(hand)
  glove(hand)
  ball(upper, cloth, 0, -0.263, 0, 0.173, 0.345, 0.178)
  for (let i = 0; i < 9; i++) band(upper, i % 2 ? dark : navy, -0.234 - 0.032 * i, 0.171, 0.026, 0.173)
  ball(fore, dark, 0, -0.219, 0, 0.139, 0.321, 0.142)
  for (let j = 0; j < 7; j++)
    band(fore, j % 2 ? cord : lacquer, -0.059 * j - 0.072, 0.158 - 0.007 * j, 0.045, 0.165 - 0.007 * j)
  let fn = (u, v) => {
    let a = (u - 0.5) * 4.84,
      w = 0.126 + 0.038 * v
    return [w * sin(a), -0.486 + 0.428 * v + 0.032 * cos(a), w * 1.08 * cos(a)]
  }
  breakable(fore, fn, 10, blue, 0.024, 0.91)
  hem(fore, fn)
  hem(fore, fn, gold, 1, 0.014)
  studs(fore, fn, 9, 0.84)
  for (let j = 0; j < 5; j++) {
    let sh = (u, v) => {
      let a = (u - 0.5) * 3.69,
        w = 0.266 + 0.021 * j + 0.046 * (1 - v)
      return [
        d * (0.022 * j + w * cos(a)),
        0.067 - j * 0.102 + 0.143 * v + 0.064 * cos(a) + 0.058 * Math.pow(abs(u - 0.5) * 2, 4),
        w * 1.16 * sin(a),
      ]
    }
    breakable(pad, sh, 7, j === 0 || j === 3 ? white : blue, 0.032, 1.18)
    hem(pad, sh, gold, 0, 0.012)
    hem(pad, sh, navy, 0.14, 0.012)
    studs(pad, sh, 12, 0.32)
    for (let t of [0.145, 0.2, 0.48, 0.53, 0.755, 0.811])
      tube(
        pad,
        t > 0.5 ? cord : lacquer,
        seq(4, (u) => {
          let [x, y, z] = sh(t, u)
          return [x * 1.039, y, z * 1.046]
        }),
        0.012,
      )
  }
  let top = (u, v) => {
    let a = (u - 0.5) * 3.69
    return [
      d * (0.02 + 0.298 * cos(a)) * (1 - v),
      0.207 + 0.064 * cos(a) + 0.081 * sin(v * pi * 0.56),
      0.321 * sin(a) * (1 - v),
    ]
  }
  breakable(pad, top, 9, blue, 0.026)
  hem(pad, top, gold, 0, 0.017)
  badge(pad, d * 0.094, 0.049, 0.349, 0.067)
  for (let p of [pad, hand, upper, fore]) batch(p)
}
// The prop stays parented to the right glove throughout the take.
const prop = group(hands[0])
rod(prop, lacquer, [-0.29, 0, 0], [0.203, 0, 0], 0.047)
for (let j = 0; j < 14; j++) {
  let x = -0.27 + j * 0.032
  ring(prop, j % 4 ? cord : gold, x, 0, 0, 0.046, 0.008, 'x').rotation.y += 0.36 * (j % 2 ? 1 : -1)
}
rod(prop, gold, [0.177, 0, 0], [0.21, 0, 0], 0.136)
rod(prop, lacquer, [0.21, 0, 0], [0.22, 0, 0], 0.116)
ring(prop, gold, 0.221, 0, 0, 0.106, 0.008, 'x')
const blade = group(prop, 0.22, 0, 0)
function arc(t, v) {
  return [1.86 * t, 0.151 * t * t + v * 0.046 * (1 - s(0.86, 1, t)), 0.011 * (1 - abs(v))]
}
for (let j of [-1, 1]) {
  mesh(
    blade,
    grid(52, 4, (u, v) => arc(u, v * j)),
    j < 0 ? steel : navy,
  )
  tube(
    blade,
    j > 0 ? gold : ivory,
    seq(32, (u) => arc(u, j)),
    0.006,
  )
}
tube(
  blade,
  molten,
  seq(34, (u) => arc(u, 0)),
  0.01,
)
batch(blade)
batch(prop)
export { blade }
let sheath = group(hips, 0.427, 0.094, 0.36)
tube(
  sheath,
  lacquer,
  [
    [0, 0, 0],
    [0.541, -0.171, -0.572],
    [1.023, -0.252, -1.207],
  ],
  0.061,
)
for (let i = 0; i < 5; i++)
  ring(sheath, gold, i * 0.033, -0.011 * i, -0.036 * i, 0.066, 0.009).rotation.y = -0.759
batch(sheath)
batch(body)
batch(hips)
// Wind-driven silk, torn into strips at the trailing edge.
function flag(parent, start, len, width, dy, depth, phase, dir = 1, mat = silk) {
  let p = group(parent, ...start),
    n = 58,
    k = 18,
    g = grid(n, k, (u, v) => [u, v, 0]),
    o = mesh(p, g, mat)
  o.frustumCulled = false
  let tail = seq(k, () => r(0.88, 1.06))
  let lag = new Float32Array(n + 1),
    drop = new Float32Array(n + 1)
  flags.push((t, wind, beat, yaw, lift) => {
    for (let i = 0; i <= n; i++) {
      let u = i / n,
        delay = u * (0.32 + 0.08 * phase)
      let sample = beat - delay
      lag[i] = (yaw - torsoYaw(sample)) * 0.68 * u
      drop[i] = u * (height(sample) - lift) * 0.71 + 0.28 * u * bell(2.19 + delay, 0.173, beat)
    }
    let pos = g.attributes.position
    for (let j = 0; j <= k; j++)
      for (let i = 0; i <= n; i++) {
        let v = j / k - 0.5,
          u = (i / n) * (1 + Math.pow(i / n, 3) * (tail[j] - 1)),
          a = u * 8 - t * 3 + phase
        let w = width * (0.72 + 0.38 * u),
          f = sin(a + v * 2) + 0.32 * sin(a * 2.24)
        let x = dir * (len * u * (0.87 + 0.13 * wind) + 0.16 * f * u + v * 0.15),
          y = dy * u + v * w + u * (0.21 * f + 0.56 * wind + 0.1 * cos(t * 4 + v * 6 - u * 13))
        let z =
          depth * u +
          0.13 * sin(v * 15 + u * 5 - t * 2) * (0.29 + u) +
          0.18 * u * cos(a) +
          0.072 * sin(v * 24 + t - u * 3)
        let q = lag[i]
        pos.setXYZ(j * (n + 1) + i, x * cos(q) - z * sin(q), y + drop[i], z * cos(q) + x * sin(q))
      }
    pos.needsUpdate = true
    g.computeVertexNormals()
  })
}
for (let i = 0; i < 5; i++)
  flag(
    bust,
    [0.09, 0.098 - 0.168 * i, -0.263],
    2.42 - i * 0.17,
    0.46,
    -0.57 - 0.29 * i,
    -1.26 + i * 0.17,
    0.41 * i,
    1,
    i % 2 ? cord : silk,
  )
flag(bust, [0.019, 0.211, -0.127], 2.94, 0.18, 0.042, -0.61, 1.1)
flag(bust, [0.067, 0.139, -0.161], 2.48, 0.085, 0.293, -0.68, 1.68)
flag(hips, [-0.13, 0.061, 0.17], 1.61, 0.122, -0.663, -0.591, 0.27, 1)
flag(hips, [-0.09, 0.07, 0.07], 1.06, 0.104, -0.97, -0.261, 0.97, 1)
function aim(o, a, b, l) {
  o.position.copy(a)
  let v = b.clone().sub(a)
  o.scale.y = v.length() / l
  o.quaternion.setFromUnitVectors(V(0, -1, 0), v.normalize())
}
// Each track evaluates at an absolute time. Phase offsets keep the rise,
// turn and fall independent even when the editor scrubs backwards.
const move = (a, b, t) => {
  let x = Math.max(0, Math.min(1, (t - a) / (b - a)))
  return x * x * x * (10 + x * (6 * x - 15))
}
function yieldAfter(t, start, freq, damping) {
  const d = Math.max(0, t - start)
  return Math.sin(freq * d) * Math.exp(-d * damping) * s(0, 0.045, d)
}
function waist(t) {
  return (
    -0.087 -
    0.314 * move(0.19, 1.27, t) +
    0.745 * move(1.547, 1.958, t) -
    0.156 * move(1.93, 2.55, t) -
    0.268 * move(7.21, 8.94, t) +
    0.043 * move(9.63, 10.98, t)
  )
}
function torsoYaw(t) {
  return (
    -0.132 -
    0.604 * move(0.31, 1.344, t) +
    1.304 * move(1.672, 2.096, t) -
    0.238 * move(2.074, 2.68, t) +
    0.089 * yieldAfter(t, 2.03, 20, 7) -
    0.61 * move(7.27, 8.82, t) +
    0.136 * move(8.52, 9.79, t) +
    0.046 * move(10.03, 11.45, t)
  )
}
function height(t) {
  return (
    1.545 +
    0.041 * bell(0.36, 0.34, t) -
    0.238 * move(0.31, 1.31, t) +
    0.112 * move(1.563, 1.858, t) -
    0.173 * move(1.803, 2.143, t) +
    0.12 * move(2.14, 2.794, t) -
    0.051 * bell(7.54, 0.21, t) +
    0.201 * move(7.53, 9.086, t) -
    0.046 * bell(9.22, 0.39, t)
  )
}
const down = V(0, -1, 0),
  delta = V(),
  hinge = V(),
  target = V(),
  hip = V(),
  knee = V(),
  elbow = V(),
  shoulder = V(),
  wrist = V()
const counter = new T.Quaternion(),
  propAngle = new T.Euler(0, 0, 0, 'YXZ')
function joint(origin, end, pole, len, result) {
  delta.subVectors(end, origin)
  pole.addScaledVector(delta, -pole.dot(delta) / delta.lengthSq()).normalize()
  result
    .lerpVectors(origin, end, 0.5)
    .addScaledVector(pole, sqrt(Math.max(0.004, len * len - 0.25 * delta.lengthSq())))
}
export function pose(t, life, wind) {
  const inhale = sin(life * 2.293 + 0.227 * sin(life * 1.8)),
    breathe = inhale * (1 - 0.79 * bell(1.47, 0.36, t))
  const anticipation = move(0.31, 1.344, t),
    settle = move(7.37, 9.18, t),
    release = move(1.678, 2.09, t)
  const impact = bell(2.096, 0.126, t),
    sway = sin(life * 1.36 - 0.37),
    shake = yieldAfter(t, 2.051, 24, 8)
  const yaw = torsoYaw(t) + 0.024 * sway,
    turn = waist(t) + 0.016 * sin(life * 1.41),
    lift = height(t)
  const side =
    0.151 * move(0.16, 1.195, t) -
    0.422 * move(1.562, 2.057, t) +
    0.141 * move(2.037, 2.697, t) +
    0.207 * move(7.41, 8.799, t) -
    0.095 * move(8.84, 10.411, t) +
    0.027 * sway
  hips.position.set(
    side,
    lift + 0.018 * breathe,
    -0.093 * anticipation + 0.272 * release - 0.116 * settle + 0.017 * cos(1.67 * life),
  )
  hips.rotation.set(
    0.019 + 0.022 * breathe,
    turn,
    0.04 * anticipation - 0.084 * release + 0.04 * settle + 0.008 * sway,
    'YXZ',
  )
  body.rotation.set(
    0.053 + 0.182 * anticipation - 0.142 * release + 0.072 * impact - 0.114 * settle - 0.029 * breathe,
    yaw - turn,
    0.018 + 0.071 * anticipation - 0.155 * release + 0.079 * settle + 0.019 * sway - 0.027 * shake,
    'YXZ',
  )
  body.scale.y = 1 + 0.016 * breathe
  bust.position.y = 0.89 + 0.016 * sin(life * 2.29 - 0.49)
  // Gaze anticipates the change of balance. The chin settles after the chest.
  head.rotation.order = 'YXZ'
  head.rotation.y =
    0.108 -
    0.332 * move(0.047, 0.666, t) +
    0.21 * move(0.827, 1.363, t) -
    0.274 * move(1.46, 1.955, t) +
    0.191 * move(2.019, 2.72, t) +
    0.51 * bell(4.17, 1.01, t) -
    0.23 * bell(6.72, 0.91, t) +
    0.344 * bell(8.17, 0.71, t) +
    0.127 * settle -
    yaw +
    0.031 * sin(2.04 * life)
  head.rotation.x =
    0.063 +
    0.142 * move(0.225, 1.171, t) -
    0.232 * move(1.452, 1.825, t) +
    0.088 * bell(2.133, 0.148, t) +
    0.173 * bell(7.726, 0.53, t) -
    0.11 * move(8.67, 9.95, t) +
    0.076 * move(9.89, 10.91, t) -
    0.022 * breathe -
    0.12 * bell(4.96, 1.08, t)
  head.rotation.z = -(hips.rotation.z + body.rotation.z) * 0.76 + 0.045 * sin(life * 1.89) - 0.039 * impact
  for (let { d, thigh, shin, foot, l, k } of legs) {
    let lead = d < 0,
      step = move(1.482, 1.919, t),
      land = bell(1.921, 0.078, t),
      rock = bell(2.091, 0.262, t)
    let rise = lead ? 0.116 * Math.sin(pi * step) : 0.017 * rock
    foot.position.set(
      lead ? -0.534 - 0.281 * step : 0.663,
      0.141 + rise,
      lead ? -0.026 + 0.451 * step : -0.327,
    )
    foot.rotation.y = lead ? -0.75 + 0.38 * step : 0.632 + 0.082 * anticipation
    foot.rotation.x = lead ? -0.148 * sin(2 * pi * step) + 0.03 * land : 0.171 * rock
    hip
      .set(d * 0.208, 0, 0)
      .applyQuaternion(hips.quaternion)
      .add(hips.position)
    hinge.set(d * (lead ? 0.664 : 0.843), 0.02, lead ? 0.97 : 0.613)
    joint(hip, foot.position, hinge, 0.822, knee)
    aim(thigh, hip, knee, l)
    aim(shin, knee, foot.position, k)
  }
  const reach = move(1.62, 1.939, t),
    arcTime = move(1.823, 2.089, t),
    recovery = move(2.073, 2.694, t)
  const lower = move(7.694, 9.062, t),
    counterSwing = yieldAfter(t, 2.062, 24, 8)
  sheath.position.set(
    0.428 + 0.107 * reach,
    0.108 + 0.047 * anticipation - 0.074 * reach,
    0.364 - 0.344 * reach + 0.134 * settle,
  )
  sheath.rotation.set(
    0.041 * anticipation,
    -0.052 - 0.184 * reach,
    -0.035 + 0.078 * anticipation - 0.19 * reach,
  )
  counter.copy(body.quaternion).invert()
  for (let { d, upper, fore, hand, pad } of limbs) {
    let active = d < 0
    let drag = move(1.74, 2.122, t)
    shoulder.set(
      0.45 * d,
      0.876 + 0.026 * breathe + (active ? 0.086 : -0.066) * impact,
      0.022 + (active ? 0.076 : -0.034) * sin(arcTime * pi),
    )
    wrist
      .copy(sheath.position)
      .add(active ? target.set(-0.186, 0.042, 0.131) : target.set(0.066, -0.013, -0.092))
      .applyQuaternion(counter)
    if (active) {
      target.set(
        -0.188 - 0.987 * arcTime + 0.26 * recovery + 0.268 * lower,
        0.348 +
          0.259 * arcTime +
          0.051 * sin(arcTime * pi) -
          0.047 * recovery -
          0.491 * lower -
          0.073 * bell(9.09, 0.254, t) +
          0.019 * breathe +
          0.054 * counterSwing,
        0.759 + 0.283 * sin(arcTime * pi) - 0.368 * arcTime - 0.097 * recovery - 0.096 * lower,
      )
      wrist.lerp(target, reach)
      propAngle.set(
        0.28 * sin(arcTime * pi) - 0.188 * lower,
        0.724 +
          turn -
          0.72 * reach -
          3.233 * arcTime +
          0.233 * recovery -
          0.161 * counterSwing -
          0.397 * lower,
        -0.199 +
          0.081 * anticipation +
          0.182 * reach +
          0.063 * arcTime -
          0.128 * recovery -
          0.113 * sin(pi * arcTime) +
          0.087 * counterSwing -
          0.538 * lower +
          0.086 * bell(8.474, 0.234, t),
      )
      hand.quaternion
        .setFromEuler(propAngle)
        .premultiply(hingeQ.copy(hips.quaternion).invert())
        .premultiply(counter)
    } else {
      wrist.lerp(
        target.set(
          0.747 + 0.084 * impact,
          0.081 + 0.157 * impact - 0.118 * settle,
          -0.296 + 0.432 * settle,
        ),
        release,
      )
      hand.rotation.set(
        0.026 + 0.293 * release,
        0.49 - 0.638 * release,
        1.24 - 0.35 * release + 0.183 * settle,
      )
    }
    hinge.set(d * 0.744, -0.89 - 0.152 * anticipation, -0.41 + 0.207 * drag)
    joint(shoulder, wrist, hinge, 0.542, elbow)
    aim(upper, shoulder, elbow, 0.53)
    aim(fore, elbow, wrist, 0.509)
    hand.position.copy(wrist)
    pad.position.copy(shoulder)
    pad.position.x += d * 0.06
    pad.rotation.z =
      d *
      (0.191 +
        0.296 * anticipation +
        (active ? 0.302 : -0.122) * drag -
        0.34 * lower +
        0.111 * impact +
        0.042 * shake)
    pad.rotation.y = -d * 0.098 + 0.19 * sin(arcTime * pi)
    pad.rotation.x = 0.094 * sin(1.83 * life) - 0.201 * impact
  }
  blade.scale.x = 0.0001 + 0.9999 * move(1.694, 1.892, t)
  for (let fn of flags) fn(life, wind, t, yaw, lift)
}
const hingeQ = new T.Quaternion()
