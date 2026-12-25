import * as T from './node_modules/three/build/three.module.js'
export { T }
export const { sin, cos, abs, pow, sqrt, min, max, PI, exp } = Math
export const V = (...a) => new T.Vector3(...a),
  mix = (a, b, k) => a + (b - a) * k
export const sat = (x) => max(0, min(1, x)),
  smooth = (a, b, x) => {
    let k = sat((x - a) / (b - a))
    return k * k * (3 - 2 * k)
  }
export const pulse = (x, c, w) => exp(-((x - c) ** 2) / (w * w))
export function random(seed) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 4294967296
  }
}
export function curve(t, p) {
  for (let i = 2; i < p.length; i += 2)
    if (t < p[i]) return mix(p[i - 1], p[i + 1], smooth(p[i - 2], p[i], t))
  return p.at(-1)
}
// Integrate a piecewise linear velocity exactly, including the acceleration at the brink.
export function distance(t) {
  const list = [
    0, 10, 1.7, 6.8, 4, 5.7, 5.45, 3.8, 7.8, 3.4, 9.5, 5.2, 12, 5.8, 13.7, 6.4, 15, 8.7, 16, 11, 18, 14,
  ]
  let d = 0
  for (let i = 2; i < list.length; i += 2) {
    let dt = list[i] - list[i - 2],
      v = list[i - 1],
      u = min(dt, t - list[i - 2])
    d += u * (v + (0.5 * u * (list[i + 1] - v)) / dt)
    if (u < dt) break
  }
  return d
}
// Each stroke has a start time, a side and a duration. The cue sheet uses the same clock.
export const strokes = [
  [-0.095, 1, 0.76],
  [0.705, -1, 0.86],
  [1.68, 1, 1.23],
  [3.58, -1, 1.3],
  [5.28, 1, 1.83],
  [7.63, -1, 1.63],
  [10.02, 1, 1.36],
  [11.74, -1, 1.28],
  [13.31, 1, 1.12],
  [14.58, -1, 0.93],
]
export const hits = [
  [-0.203, 1.11],
  [-0.045, 0.64],
  [0.29, 1.1],
  [0.91, 1],
  [1.35, 0.74],
  [1.85, 0.35],
  [3.27, 0.28],
  [4.66, 0.35],
  [14.63, 0.32],
  [15.29, 0.58],
  [15.65, 0.8],
  [16.63, 0.65],
  [17.04, 1],
  [17.39, 1.3],
  [17.55, 1.5],
]
export const gates = [4.8, 9.55, 13.97, 15.72].map(distance)
export function state(t) {
  let d = distance(t),
    rapid = 1 - smooth(1.05, 2.1, t),
    fall = smooth(14.25, 15.75, t),
    air = smooth(15.7, 16.32, t),
    crash = smooth(16.82, 17.78, t)
  const snake = pulse(t, 3.105, 0.122),
    flinch = smooth(3.085, 3.265, t) * (1 - smooth(3.25, 3.74, t))
  let strain = 0,
    rock = 0,
    hit = 0
  for (let [a, s, l] of strokes) {
    let k = (t - a) / l
    strain += pulse(k, 0.17, 0.22)
    rock += s * (pulse(k, 0.27, 0.25) - 0.5 * pulse(k, 0.75, 0.19))
  }
  for (let [a, h] of hits) hit += h * (pulse(t, a, 0.081) - 0.44 * pulse(t, a + 0.135, 0.14))
  let chop = rapid + 0.45 * fall + 0.23 * flinch + 1.5 * crash
  let pitch = curve(
    t,
    [
      0, -0.143, 0.38, -0.04, 0.82, -0.18, 1.36, -0.065, 2.44, -0.012, 2.94, 0.035, 3.33, -0.105, 4.2, -0.01,
      4.84, -0.133, 5.74, 0.043, 7.25, 0.103, 8.2, -0.012, 8.69, 0.048, 9.264, 0.541, 9.57, 0.304, 10.18,
      -0.045, 11.31, -0.077, 11.94, 0.02, 12.67, 0.008, 13.42, 0.156, 13.682, 0.283, 14.15, -0.075, 14.43,
      -0.057, 15.24, -0.117, 15.78, -0.206, 16.36, -0.385, 16.88, -0.63, 17.6, -1.26,
    ],
  )
  let yaw = curve(
    t,
    [
      0, 0.068, 0.51, -0.092, 1.2, 0.073, 1.74, -0.08, 2.28, -0.109, 2.9, 0.127, 3.12, 0.14, 3.27, -0.203,
      3.95, 0.016, 4.85, -0.058, 5.63, 0.036, 6.92, 0.26, 7.42, 0.245, 8.59, -0.009, 9.38, -0.048, 10.32,
      0.066, 11.22, -0.164, 11.52, -0.168, 12.19, 0.136, 12.68, 0.112, 13.35, -0.056, 13.94, -0.127, 14.24,
      0.019, 14.72, 0, 15.84, -0.053, 16.44, 0.085, 17.7, -0.26,
    ],
  )
  const bank =
    (0.079 * sin(7 * t + 1.3) + 0.052 * sin(11 * t + 0.44)) * rapid +
    0.038 * rock -
    0.137 * flinch +
    0.032 * sin(2.23 * t) +
    fall * 0.058 * sin(6.6 * t) +
    crash * 0.92
  const roll =
    bank * 0.79 +
    0.013 * sin(4 * t) +
    0.019 * hit +
    0.011 * chop * sin(32 * t) +
    0.06 * rapid * cos(7 * t) +
    crash * crash * 2.11
  pitch +=
    -0.019 * strain +
    0.028 * hit +
    0.011 * sin(4.4 * t) +
    0.005 * sin(11.9 * t) +
    chop * (0.019 * sin(16.7 * t) + 0.008 * sin(41 * t))
  yaw += 0.016 * sin(3.4 * t) + 0.01 * chop * sin(21 * t)
  const tilt =
    0.018 * sin(5 * t) +
    0.046 * hit +
    0.044 * rapid * sin(10 * t + 0.3) -
    curve(t, [15.21, 0, 15.78, 0.116, 16.45, 0.478, 16.88, 0.59, 17.78, 1.5])
  const bob = 0.012 * sin(6.2 * t) + 0.056 * hit + 0.053 * rapid * sin(14 * t) - 0.026 * strain
  const x = 0.21 * sin(1.45 * t) + 0.12 * sin(0.72 * t) + 0.08 * rapid * sin(7 * t)
  const eye = V(
    x + 0.034 * sin(3 * t) - 0.19 * flinch,
    0.875 + bob + 0.012 * sin(t * 4.6) - 0.073 * flinch + 0.06 * air,
    0.032 * sin(6 * t) + 0.18 * flinch,
  )
  const fov = 56 + 5 * rapid + 3 * flinch - 3 * smooth(5, 7, t) + 4 * smooth(8, 10, t) + 9 * fall + 4 * crash
  return {
    d,
    t,
    rapid,
    fall,
    air,
    crash,
    snake,
    flinch,
    hit,
    chop,
    pitch,
    yaw,
    roll,
    bank,
    tilt,
    bob,
    x,
    eye,
    fov,
    rock,
  }
}
export const group = (parent, ...pos) => {
  let g = new T.Group()
  parent.add(g)
  if (pos.length) g.position.set(...pos)
  return g
}
export function mesh(parent, geo, mat, ...pos) {
  const m = new T.Mesh(geo, mat)
  parent.add(m)
  if (pos.length) m.position.set(...pos)
  return m
}
export function tube(parent, points, r, mat, seg = 24, sides = 8, closed = false) {
  const path = new T.CatmullRomCurve3(
    points.map((p) => (Array.isArray(p) ? V(...p) : p)),
    closed,
  )
  return mesh(parent, new T.TubeGeometry(path, seg, r, sides, closed), mat)
}
export function surface(parent, mat, n, m, point) {
  const geo = new T.PlaneGeometry(1, 1, n, m),
    a = geo.attributes.position
  for (let y = 0; y <= m; y++) for (let x = 0; x <= n; x++) a.setXYZ(x + y * (n + 1), ...point(x / n, y / m))
  geo.computeVertexNormals()
  return mesh(parent, geo, mat)
}
export const plane = new T.PlaneGeometry(1, 1),
  boxGeo = new T.BoxGeometry(),
  sphereGeo = new T.SphereGeometry(1, 20, 14)
export function solid(parent, geo, mat, pos, scale) {
  const o = mesh(parent, geo, mat, ...pos)
  o.scale.set(...scale)
  return o
}
export function billboard(parent, tex, w, h, x, y, z, tint = 1, opacity = 1, cut = 0.29) {
  const mat = new T.MeshBasicMaterial({
    map: tex,
    color: new T.Color(tint, tint, tint),
    transparent: opacity < 1,
    opacity,
    alphaTest: cut,
    side: T.DoubleSide,
    depthWrite: opacity >= 1,
  })
  return solid(parent, plane, mat, [x, y, z], [w, h, 1])
}
export const screenVS = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy*2.,.999999,1.);}'
export const worldVS =
  'varying vec3 wp;varying vec2 st;varying vec3 N;void main(){st=uv;wp=(modelMatrix*vec4(position,1.)).xyz;N=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}'
export const header = `
uniform float t,d,rapid,fall,air,crash,flip,hit;
uniform vec4 gates;
uniform vec3 eye;
uniform vec2 res;
uniform sampler2D noiseMap;
float sat(float v){return clamp(v,0.,1.);}
float sq(float x){return x*x;}
float hash(vec2 p){vec3 a=fract(p.xyx*vec3(.1031,.1030,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float n(vec2 p){return texture2D(noiseMap,p).r;}
float fb(vec2 p){return texture2D(noiseMap,p).g;}
float bell(float x){return exp(-x*x);}
`
export function shader(u, vs, fs, opt = {}) {
  return new T.ShaderMaterial({
    uniforms: u,
    vertexShader: header + vs,
    fragmentShader: header + fs,
    side: T.DoubleSide,
    ...opt,
  })
}
export function noiseTexture() {
  const rng = random(29),
    size = 512,
    b = new Uint8Array(size * size * 4),
    base = Float32Array.from({ length: size * size }, rng)
  function at(x, y, m) {
    return base[(x & (m - 1)) + size * (y & (m - 1))]
  }
  function octave(u, v, m) {
    let x = Math.floor(u * m),
      y = Math.floor(v * m),
      a = smooth(0, 1, u * m - x),
      c = smooth(0, 1, v * m - y)
    return mix(mix(at(x, y, m), at(x + 1, y, m), a), mix(at(x, y + 1, m), at(x + 1, y + 1, m), a), c)
  }
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      let k = (y * size + x) * 4,
        u = x / size,
        v = y / size
      b[k] = octave(u, v, 16) * 255
      b[k + 1] =
        255 *
        (0.42 * octave(u, v, 8) +
          0.24 * octave(u, v, 16) +
          0.14 * octave(u, v, 32) +
          0.1 * octave(u, v, 64) +
          0.06 * octave(u, v, 128) +
          0.04 * octave(u, v, 256))
      b[k + 2] = base[k / 4] * 255
      b[k + 3] = 255
    }
  const a = new T.DataTexture(b, size, size)
  a.wrapS = a.wrapT = T.RepeatWrapping
  a.generateMipmaps = true
  a.minFilter = T.LinearMipMapLinearFilter
  a.magFilter = T.LinearFilter
  a.needsUpdate = true
  return a
}
