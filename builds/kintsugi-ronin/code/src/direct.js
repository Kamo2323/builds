import { T, V, s, bell, sin, cos, pi, mix, cl } from './core.js'
import { hero, head, pose } from './ronin.js'
// Smooth camera yaw across measured beats, with continuous angular velocity.
const track = [
  [-0.3, 0.17],
  [1.55, -0.226],
  [2.33, -0.105],
  [3, 0.18],
  [3.79, 0.746],
  [4.32, 0.904],
  [4.91, 0.677],
  [5.84, 0.008],
  [6.76, -0.494],
  [7.54, -0.58],
  [8.46, -0.406],
  [10.78, 0.179],
  [11.52, 0.194],
  [12, 0.194],
]
function yaw(t) {
  let i = 1
  while (i < track.length - 1 && t > track[i][0]) i++
  let a = track[i - 1],
    b = track[i],
    p = track[i - 2] || a,
    q = track[i + 1] || b,
    d = b[0] - a[0],
    x = cl((t - a[0]) / d)
  return (
    mix(a[1], b[1], s(0, 1, x)) +
    d * x * (1 - x) * (((1 - x) * (b[1] - p[1])) / (b[0] - p[0]) - (x * (q[1] - a[1])) / (q[0] - a[0]))
  )
}
export function shot(t) {
  let x = s(-0.28, 0.713, t),
    cut = s(0.681, 1.703, t),
    orbit = s(2.23, 7.77, t),
    back = s(8.17, 11.54, t),
    close = bell(5.08, 1.03, t),
    dip = bell(8.27, 0.68, t)
  return [
    yaw(t),
    3.93 -
      0.89 * x +
      3.78 * cut +
      1.27 * s(1.99, 2.59, t) -
      3.18 * sin(orbit * pi) -
      4.96 * back -
      1.75 * close +
      0.39 * dip,
    2.62 + 0.13 * x - 0.95 * cut + 0.79 * sin(orbit * pi) + 1.02 * back + 0.232 * close - 0.35 * dip,
    1.76 + 0.68 * x - 1.4 * cut + 2.29 * sin(orbit * pi) + 1.18 * back + 0.87 * dip,
  ]
}
// Find near-lens passes and fragments masking both eyes. Redirect only
// these pieces, in object space, before sending the motion data to the GPU.
export function paths() {
  let angles = []
  for (let i = 0; i < 38; i++) {
    let t = 3.15 + i * 0.097
    pose(t, 2.5, 0.9)
    hero.updateMatrixWorld(true)
    let eye = head.localToWorld(V(0, 0, 0.224)),
      [a, d, y, h] = shot(t),
      cam = V(sin(a) * d, h, cos(a) * d)
    let toward = cam.clone().sub(eye),
      l = toward.length()
    angles.push([cam, eye, toward.normalize(), l])
  }
  pose(4.95, 2.5, 0.9)
  hero.updateMatrixWorld(true)
  let count = 0
  hero.traverse((o) => {
    let attrs = o.geometry?.attributes
    if (!attrs?.seed) return
    let { seed, pivot } = attrs,
      inv = o.matrixWorld.clone().invert()
    for (let i = 0; i < seed.count;) {
      let j = i + 1
      while (j < seed.count && seed.getW(j) === seed.getW(i)) j++
      let target = V()
        .fromBufferAttribute(pivot, i)
        .add(V().fromBufferAttribute(seed, i))
        .applyMatrix4(o.matrixWorld)
      let start = target.clone()
      for (let [cam, eye, u, l] of angles) {
        let p = target.clone().sub(eye),
          z = p.dot(u),
          r = p.addScaledVector(u, -z).length()
        if (z > 0.21 && z < l + 0.25 && (r < 0.321 || cam.distanceTo(target) < 0.86)) {
          target.y += target.y < eye.y - 0.12 ? -0.87 : 1.04
          break
        }
      }
      if (!target.equals(start)) {
        let change = target.applyMatrix4(inv).sub(start.applyMatrix4(inv))
        count++
        for (let k = i; k < j; k++)
          seed.setXYZ(k, seed.getX(k) + change.x, seed.getY(k) + change.y, seed.getZ(k) + change.z)
      }
      i = j
    }
  })
  console.log('Redirected', count)
}
