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
  group,
  mesh,
  ball,
  rod,
  tube,
  ring,
  grid,
  batch,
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
const seq = (n, fn) => Array.from({ length: n + 1 }, (_, i) => fn(i / n))
export function badge(p, x, y, z, k) {
  let o = group(p, x, y, z)
  o.scale.setScalar(k)
  ball(o, lacquer, 0, 0, 0, 0.98, 0.98, 0.24)
  for (let w of [0.94, 0.81, 0.38, 0.28]) ring(o, gold, 0, 0, 0.18, w, 0.046)
  for (let j = 0; j < 12; j++) {
    let a = (j * pi) / 6
    let q = ball(o, gold, 0.565 * sin(a), 0.565 * cos(a), 0.18, 0.108, 0.21, 0.068)
    q.rotation.z = -a
    ball(o, navy, 0.56 * sin(a), 0.56 * cos(a), 0.242, 0.039, 0.092, 0.03).rotation.z = -a
  }
  ball(o, molten, 0, 0, 0.23, 0.19, 0.19, 0.135)
  batch(o)
  return o
}
export function face(parent) {
  const head = group(parent, 0, 0.55, 0.055)
  ball(head, cloth, 0, -0.013, -0.012, 0.259, 0.349, 0.26)
  ball(head, lacquer, 0, -0.04, 0.054, 0.251, 0.277, 0.228)
  ball(head, navy, 0, -0.192, 0.209, 0.154, 0.103, 0.101)
  // Surface of the carved face. The nose and cheeks sit forward of the eye sockets.
  function front(x) {
    return 0.298 - 0.167 * pow(abs(x) / 0.255, 2.1)
  }
  const pow = Math.pow
  for (let d of [-1, 1]) {
    let ex = (u) => 0.021 + 0.211 * u,
      low = (u) => -0.034 + 0.075 * u - 0.019 * sin(pi * u),
      high = (u) => low(u) + 0.052 * pow(Math.max(0, sin(pi * u)), 0.68)
    let eye = (u, v) => [
      d * ex(u),
      mix(low(u), high(u), v),
      front(ex(u)) + 0.009 + 0.015 * sin(pi * u) * sin(pi * v),
    ]
    mesh(head, grid(32, 7, eye), eyes)
    let brow = (u, v) => {
      let x = 0.002 + u * 0.247
      return [
        d * x,
        mix(high(u) + 0.003 + 0.008 * sin(pi * u), 0.222 - 0.029 * u, v),
        front(x) + 0.035 * (1 - v) + 0.014 * sin(u * pi),
      ]
    }
    breakable(head, brow, 6, white, 0.014, 0.37)
    tube(
      head,
      gold,
      seq(20, (u) => brow(u, 0)),
      (t) => 0.002 + 0.008 * sin(t * pi),
    )
    tube(
      head,
      navy,
      seq(20, (u) => {
        let [x, y, z] = brow(u, 0.24 + 0.11 * sin(pi * u))
        return [x, y, z + 0.004]
      }),
      (t) => 0.013 * sin(pi * t) + 0.001,
    )
    // Angular cheek plates sweep towards the temples.
    let cheek = (u, v) => {
      let x = mix(0.022 + 0.167 * u, 0.027 + 0.218 * u, v)
      let y = mix(-0.234 + 0.078 * u + 0.045 * pow(u, 4), low(u) - 0.018 - 0.016 * sin(pi * u), v)
      return [d * x, y, front(x) + 0.024 + 0.036 * sin(pi * v) * sin(pi * u) - 0.055 * (1 - v)]
    }
    breakable(head, cheek, 7, white, 0.016, 0.44)
    for (let j = 0; j < 3; j++) {
      tube(
        head,
        j === 0 ? gold : navy,
        seq(13, (t) => {
          let [x, y, z] = cheek(0.12 + t * 0.88, 0.37 + j * 0.13 + 0.29 * t)
          return [x, y, z + 0.004]
        }),
        (t) => (0.002 + 0.007 * sin(pi * t)) * (1 - 0.5 * t),
      )
    }
    tube(
      head,
      lacquer,
      seq(22, (u) => {
        let [x, y, z] = cheek(u, 1)
        return [x, y, z + 0.002]
      }),
      (t) => 0.003 + 0.008 * sin(t * pi),
    )
    tube(
      head,
      gold,
      seq(13, (t) => cheek(0.99, t)),
      0.007,
    )
    // Nose planes and nostrils
    let nose = (u, v) => [
      d * u * (0.032 + 0.046 * pow(1 - v, 3)),
      mix(-0.126 + 0.019 * u, 0.071 - 0.061 * u, v),
      0.316 + 0.078 * (1 - v) * (1 - 0.84 * u) + 0.012 * sin(v * pi) - 0.012 * pow(u, 2),
    ]
    breakable(head, nose, 3, white, 0.012, 0.3)
    tube(
      head,
      gold,
      seq(10, (t) => nose(t, 0)),
      0.005,
    )
    let base = (u, v) => [
      d * (0.004 + u * 0.074),
      -0.153 + 0.027 * v + 0.018 * u,
      0.316 + 0.078 * v * (1 - 0.84 * u) - 0.012 * pow(u, 2),
    ]
    mesh(head, grid(10, 4, base), navy)
    tube(
      head,
      gold,
      seq(9, (t) => base(t, 0.14)),
      0.003,
    )
    // Long cheek ridges, recessed vents, sculpted fang caps
    let jaw = (u, v) => {
      let x = u * (0.076 + 0.124 * v)
      return [
        d * x,
        -0.331 + 0.051 * u * u + v * (0.088 + 0.087 * u),
        front(x) + 0.038 - 0.087 * (1 - v) - 0.02 * u,
      ]
    }
    breakable(head, jaw, 5, white, 0.014, 0.39)
    tube(
      head,
      gold,
      seq(12, (t) => jaw(t, 1)),
      0.007,
    )
    for (let i = 0; i < 2; i++)
      tube(
        head,
        i ? navy : gold,
        seq(11, (t) => {
          let a = jaw(t, 0.26 + i * 0.29)
          a[2] += 0.004
          return a
        }),
        (t) => 0.001 + 0.006 * sin(pi * t),
      )
    ball(head, lacquer, d * 0.063, -0.193, 0.275, 0.093, 0.05, 0.044).rotation.z = d * 0.22
    let grille = (u, v) => {
      let x = 0.102 * u
      return [d * x, -0.235 + 0.021 * u + 0.078 * v, 0.334 - 0.03 * u * u + 0.008 * sin(pi * v)]
    }
    mesh(head, grid(10, 8, grille), lacquer)
    for (let n = 0; n < 4; n++) {
      let u = 0.113 + 0.217 * n
      tube(
        head,
        n == 3 ? gold : steel,
        seq(7, (t) => grille(u + 0.061 * sin(t * pi), 0.09 + 0.79 * t)),
        (t) => 0.001 + 0.005 * sin(pi * t),
      )
    }
    for (let i of [0, 1])
      tube(
        head,
        gold,
        seq(9, (t) => grille(t, i)),
        0.005,
      )
    let ridge = (u, v) => [
      d * (0.012 + u * 0.183),
      -0.161 + 0.06 * u * u + 0.017 * v,
      0.335 + 0.009 * sin(u * pi) - 0.097 * u * u + 0.004 * v,
    ]
    mesh(head, grid(24, 5, ridge), navy)
    for (let i of [0, 1])
      tube(
        head,
        i ? gold : ivory,
        seq(18, (t) => ridge(t, i)),
        (t) => 0.003 + 0.004 * sin(pi * t),
      )
    tube(
      head,
      ivory,
      [
        [d * 0.075, -0.145, 0.334],
        [d * 0.081, -0.174, 0.352],
        [d * 0.081, -0.204, 0.359],
        [d * 0.066, -0.226, 0.355],
      ],
      (t) => 0.019 * (1 - t * t) + 0.0001,
    )
    tube(
      head,
      gold,
      [
        [d * 0.105, -0.206, 0.302],
        [d * 0.137, -0.183, 0.322],
        [d * 0.178, -0.088, 0.295],
      ],
      (t) => 0.024 * (1 - t) + 0.0001,
    )
    tube(
      head,
      navy,
      [
        [d * 0.108, -0.209, 0.289],
        [d * 0.143, -0.198, 0.287],
        [d * 0.193, -0.119, 0.228],
      ],
      (t) => 0.016 * (1 - t) + 0.001,
    )
    // Ear guards
    badge(head, d * 0.27, -0.071, 0.079, 0.086).rotation.y = d * 0.89
    for (let j = 0; j < 3; j++)
      tube(
        head,
        j == 1 ? gold : cord,
        [
          [d * (0.285 + j * 0.013), -0.076, 0.106],
          [d * (0.247 + j * 0.014), -0.233, 0.147],
          [d * (0.133 + j * 0.01), -0.335, 0.18],
          [d * 0.027, -0.365, 0.197],
        ],
        0.011,
      )
  }
  tube(
    head,
    gold,
    [
      [0, 0.106, 0.338],
      [0, 0.008, 0.342],
      [0, -0.075, 0.383],
      [0, -0.126, 0.395],
    ],
    0.005,
  )
  // Lacquered helmet bowl and flared neck lames
  ball(head, lacquer, 0, 0.12, -0.033, 0.344, 0.302, 0.35)
  for (let j = 0; j < 18; j++) {
    let a = (j * tau) / 18
    tube(
      head,
      j % 3 === 0 ? gold : navy,
      seq(13, (t) => [
        0.344 * cos(a) * cos(t * 1.48),
        0.116 + 0.305 * sin(t * 1.48),
        -0.033 + 0.351 * sin(a) * cos(t * 1.48),
      ]),
      (t) => 0.009 * (1 - t * 0.58),
    )
  }
  for (let j = 0; j < 3; j++) ring(head, gold, 0, 0.416 + j * 0.015, -0.033, 0.087 - 0.017 * j, 0.012, 'y')
  for (let j = 0; j < 5; j++) {
    let f = (u, v) => {
      let a = mix(0.99, tau - 0.99, u),
        w = 0.324 + 0.03 * j + 0.043 * (1 - v)
      return [
        w * sin(a),
        0.124 - 0.074 * j - 0.097 * (1 - v) + 0.042 * cos(a) + 0.045 * pow(abs(u - 0.5) * 2, 7),
        w * cos(a) - 0.045,
      ]
    }
    breakable(head, f, 9, j % 2 ? white : blue, 0.023, 0.82, (u, v) => [u * 2, v])
    tube(
      head,
      gold,
      seq(40, (u) => f(u, 0)),
      0.009,
    )
    for (let i = 0; i < 20; i++) {
      let [x, y, z] = f((i + 0.5) / 20, 0.32)
      ball(head, j % 2 ? navy : gold, x, y, z, 0.015)
    }
  }
  // Broad curved peak with double gold piping
  let brim = (u, v) => {
    let a = (u - 0.5) * 3.78,
      w = 0.31 + v * (0.08 + 0.088 * cos(a))
    return [
      sin(a) * w,
      0.173 - 0.071 * v + 0.067 * pow(abs(u - 0.5) * 2, 3) + 0.038 * v * cos(2 * a),
      cos(a) * w - 0.032,
    ]
  }
  mesh(head, grid(64, 7, brim), lacquer)
  for (let t of [0, 0.83, 1])
    tube(
      head,
      gold,
      seq(34, (u) => brim(u, t)),
      t == 1 ? 0.012 : 0.006,
    )
  for (let d of [-1, 1]) {
    let side = (u, v) => [
      d * (0.28 + u * 0.167 + 0.019 * sin(v * pi)),
      0.092 + 0.03 * u + 0.168 * v + 0.042 * u * u,
      0.234 - 0.126 * u - 0.027 * v,
    ]
    breakable(head, side, 4, blue, 0.018, 0.7)
    for (let i of [0, 1])
      tube(
        head,
        gold,
        seq(8, (t) => side(t, i)),
        0.01,
      )
    tube(
      head,
      gold,
      seq(8, (t) => side(1, t)),
      0.01,
    )
    badge(head, ...side(0.48, 0.52), 0.057).rotation.y = d * 0.48
    // Sculpted crescent crest. Three curved facets meet along a raised ridge.
    let horn = (u, v) => {
      let a = u * 1.43,
        w = 0.172 * pow(1 - u, 0.62)
      return [
        d * (0.052 + 0.565 * sin(a) + v * w * 0.33 * sin(a)),
        0.229 + 0.563 * (1 - cos(a)) + v * w,
        0.323 - 0.16 * u + 0.054 * (1 - abs(v * 2 - 1)) * (1 - u),
      ]
    }
    for (let k = 0; k < 2; k++)
      mesh(
        head,
        grid(42, 4, (u, v) => horn(u, (v + k) / 2)),
        gold,
      )
    for (let k of [0, 0.5, 1])
      tube(
        head,
        k == 0.5 ? ivory : gold,
        seq(32, (t) => horn(t, k)),
        (t) => 0.008 * (1 - t) + 0.0003,
      )
    tube(
      head,
      lacquer,
      seq(20, (t) => {
        let a = horn(t * 0.78, 0.24)
        a[2] += 0.003
        return a
      }),
      (t) => 0.008 * (1 - t) + 0.0003,
    )
  }
  badge(head, 0, 0.272, 0.385, 0.106)
  for (let d of [-1, 1])
    tube(
      head,
      gold,
      [
        [0, 0.353, 0.377],
        [d * 0.061, 0.419, 0.348],
        [0, 0.548, 0.316],
      ],
      (t) => 0.014 * (1 - 0.68 * t),
    )
  ball(head, molten, 0, 0.423, 0.361, 0.026, 0.057, 0.015)
  batch(head)
  return head
}
