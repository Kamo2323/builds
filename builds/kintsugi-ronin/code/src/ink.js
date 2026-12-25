import { T, r, rand, pick, pi, tau, cos, sin, canvasTexture } from './core.js'
export const porcelain = canvasTexture(2048, 1024, (c) => {
  c.fillStyle = '#fffcf1'
  c.fillRect(0, 0, 2048, 1024)
  const blue = ['#123272', '#183d85', '#092555', '#577fb2', '#234a91']
  function stroke(col, w, fn) {
    c.beginPath()
    fn()
    c.strokeStyle = col
    c.lineWidth = w
    c.stroke()
  }
  function leaf(x, y, a, l, w, col) {
    c.save()
    c.translate(x, y)
    c.rotate(a)
    c.fillStyle = col
    c.beginPath()
    c.moveTo(0, 0)
    c.bezierCurveTo(l * 0.26, -w, l * 0.63, -w, l, 0)
    c.bezierCurveTo(l * 0.49, -w * 0.1, l * 0.3, w, 0, 0)
    c.fill()
    stroke('#c1d5de', 1.8, () => {
      c.moveTo(0, 0)
      c.quadraticCurveTo(l * 0.32, -w * 0.36, l * 0.81, -w * 0.14)
    })
    c.restore()
  }
  function flower(x, y, k) {
    c.save()
    c.translate(x, y)
    c.scale(k, k)
    c.rotate(r(0, 6))
    for (let i = 0; i < 5; i++) {
      c.rotate(tau / 5)
      c.fillStyle = pick(['#eef3ed', '#c1d3e1', '#dce7ea'])
      c.beginPath()
      c.moveTo(0, 0)
      c.bezierCurveTo(-68, -69, -42, -116, 0, -94)
      c.bezierCurveTo(44, -116, 61, -55, 0, 0)
      c.fill()
      c.lineWidth = 5
      c.strokeStyle = '#143979'
      c.stroke()
      for (let j = -2; j <= 2; j++)
        stroke('#285197', 3, () => {
          c.moveTo(0, 0)
          c.quadraticCurveTo(j * 11, -38, j * 13, r(-80, -37))
        })
    }
    c.fillStyle = '#af722b'
    c.beginPath()
    c.arc(0, 0, 13, 0, tau)
    c.fill()
    c.restore()
  }
  for (let j = 0; j < 3; j++) {
    c.save()
    c.translate(680 * j, 0)
    for (let i = 0; i < 46; i++) {
      let x = r(-170, 640),
        y = r(280, 1050),
        l = r(65, 280)
      leaf(x, y, r(-1.6, -0.2), l, l * r(0.13, 0.35), pick(blue))
    }
    for (let i = 0; i < 8; i++) flower(r(0, 640), r(290, 870), r(0.45, 1.3))
    c.restore()
  }
  for (let j = 0; j < 4; j++)
    for (let i = 0; i < 10; i++) {
      let x = (i - (j % 2) * 0.5) * 256,
        y = 840 + j * 80
      c.fillStyle = '#f9f9ee'
      c.beginPath()
      c.arc(x, y, 126, pi, tau)
      c.fill()
      for (let k = 0; k < 8; k++) stroke(pick(blue), r(5, 13), () => c.arc(x, y, 121 - k * 15, pi, tau))
    }
  for (let [y, h, col] of [
    [0, 18, '#b07529'],
    [25, 10, blue[0]],
    [48, 4, blue[0]],
    [963, 12, blue[0]],
    [994, 30, '#ae782e'],
  ]) {
    c.fillStyle = col
    c.fillRect(0, y, 2048, h)
  }
  for (let i = 0; i < 64; i++) {
    stroke(blue[1], 5, () => {
      c.moveTo(i * 32, 60)
      c.lineTo(i * 32 + 16, 107)
      c.lineTo(i * 32 + 32, 60)
    })
  }
  for (let i = 0; i < 28000; i++) {
    c.fillStyle = pick(['#ffffff24', '#0b1c500d'])
    c.fillRect(r(0, 2048), r(0, 1024), r(1, 7), r(1, 3))
  }
})
export const noiseTex = canvasTexture(512, 512, (c) => {
  let d = c.createImageData(512, 512)
  for (let i = 0; i < d.data.length; i += 4) {
    d.data[i] = r(0, 255)
    d.data[i + 1] = r(0, 255)
    d.data[i + 2] = r(0, 255)
    d.data[i + 3] = 255
  }
  c.putImageData(d, 0, 0)
})
export const craze = canvasTexture(1024, 1024, (c) => {
  c.fillStyle = 'white'
  c.fillRect(0, 0, 1024, 1024)
  c.strokeStyle = '#70635c'
  c.lineWidth = 1.5
  function fork(x, y, a, n) {
    c.beginPath()
    c.moveTo(x, y)
    for (let j = 0; j < n; j++) {
      a += r(-0.6, 0.6)
      x += cos(a) * r(5, 20)
      y += sin(a) * r(5, 20)
      c.lineTo(x, y)
    }
    c.stroke()
    if (n > 4) {
      fork(x, y, a + 0.78, n * 0.6)
      fork(x, y, a - 0.84, n * 0.6)
    }
  }
  for (let i = 0; i < 42; i++) fork(r(0, 1024), r(0, 1024), r(0, tau), r(7, 19))
})
// Branching repairs are hand placed in the rest coordinates of each plate.
// Keep this independent of the scene seed so changing the linework cannot
// rearrange the canopy or alter the timing of the particles.
export const repairs = canvasTexture(1536, 1536, (c) => {
  let seed = 83277
  const rnd = () => (seed = Math.imul(seed, 48271) >>> 0) / 4294967296
  c.fillStyle = '#000'
  c.fillRect(0, 0, 1536, 1536)
  function join(a, b, weight, n) {
    let [x, y] = a,
      [X, Y] = b
    if (n) {
      let t = 0.37 + rnd() * 0.24,
        w = (rnd() - 0.5) * 0.49
      let mid = [mix2(x, X, t) + (Y - y) * w, mix2(y, Y, t) + (x - X) * w]
      join(a, mid, weight * (0.88 + 0.21 * rnd()), n - 1)
      join(mid, b, weight * (0.81 + 0.35 * rnd()), n - 1)
    } else {
      c.lineCap = 'round'
      c.beginPath()
      c.moveTo(x, y)
      c.lineTo(X, Y)
      for (let [color, k] of [
        ['#301100', 3.3],
        ['#a55a0e', 1.28],
        ['#fffbd9', 0.84],
      ]) {
        c.lineWidth = k * weight
        c.strokeStyle = color
        c.stroke()
      }
    }
  }
  function mix2(a, b, t) {
    return a + (b - a) * t
  }
  function branch(pts, w) {
    for (let i = 1; i < pts.length; i++) join(pts[i - 1], pts[i], w * (0.76 + 0.41 * rnd()), 4)
  }
  branch(
    [
      [214, 53],
      [430, 228],
      [480, 357],
      [749, 509],
      [873, 709],
      [1004, 745],
      [1016, 951],
      [1076, 1151],
      [1291, 1244],
      [1494, 1390],
    ],
    7.4,
  )
  branch(
    [
      [749, 509],
      [702, 682],
      [538, 773],
      [566, 912],
      [404, 1112],
      [88, 1222],
    ],
    5.2,
  )
  branch(
    [
      [873, 709],
      [962, 560],
      [1199, 471],
      [1317, 271],
      [1328, 153],
    ],
    3.5,
  )
  branch(
    [
      [538, 773],
      [301, 724],
      [97, 557],
    ],
    2.6,
  )
  branch(
    [
      [1016, 951],
      [1235, 982],
      [1414, 801],
    ],
    4,
  )
  branch(
    [
      [1076, 1151],
      [772, 1197],
      [513, 1418],
    ],
    3.8,
  )
  branch(
    [
      [480, 357],
      [635, 233],
      [813, 142],
    ],
    2.7,
  )
  branch(
    [
      [1199, 471],
      [1401, 503],
    ],
    2.6,
  )
})
