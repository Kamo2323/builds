import {
  T,
  V,
  group,
  mesh,
  tube,
  surface,
  solid,
  sphereGeo,
  boxGeo,
  plane,
  shader,
  worldVS,
  sin,
  cos,
  PI,
  strokes,
  mix,
  smooth,
  pulse,
  sat,
  min,
  max,
  abs,
  random,
  billboard,
  distance,
  gates,
} from './common.js'

function arch(parent, u, tex, second) {
  const w = second ? 15.7 : 14.2,
    h = second ? 6.37 : 8.45
  const g = group(parent, 0, 0, -gates[second ? 2 : 1])
  const front = billboard(g, second ? tex.bridge : tex.red, w, h, 0, h * 0.5 - (second ? 0.092 : 1.55), 1.56)
  for (const s of [-1, 1]) {
    if (second) {
      let quay = billboard(g, tex.quay, 10.5, 3.54, 11.44 * s, 1.67, 1.93, 0.84)
      quay.scale.x *= s
      quay.rotation.y = -s * 0.195
    } else {
      let w = s < 0 ? 13.71 : 9.66
      let island = billboard(g, tex.island, w, w * 0.516, s * (6.23 + w * 0.39), w * 0.235, 1.31, 1.15)
      island.scale.x *= s
      island.rotation.y = -s * 0.24
      let rocks = billboard(g, tex.stones, 4.2, 1.33, s * 8, 0.345, 1.97, 0.91)
      rocks.rotation.y = -s * 0.31
    }
  }
  if (second) {
    front.scale.x *= -1
    front.material.color.setRGB(0.74, 0.67, 0.67)
  }
  const mat = shader(
    u,
    worldVS,
    `
 varying vec3 wp,N; varying vec2 st;
 void main(){
   vec2 p=st*vec2(23.,12.);
   p.x+=.5*mod(floor(p.y),2.);
   float corner=length(max(abs(fract(p)-.5)-vec2(.435,.399),0.));
   float grit=fb(p*.47);
   float grout=smoothstep(.04,.087,corner+.044*(grit-.5));
   float light=(.073+.25*pow(abs(st.y-.5)*2.,2.)+.105*st.y)*(1.-.41*abs(st.x-.5));
   vec3 base=mix(vec3(.58,.305,.183),vec3(.39,.256,.197),hash(floor(p)));
   base*=.5+grit*.89+.18*fb(p*2.7);
   base=mix(base,vec3(.136,.114,.09),grout);
   gl_FragColor=vec4(base*light*1.83+vec3(.026,.036,.048),1.);
 }`,
  )
  surface(g, mat, 80, 2, (a, b) => {
    const k = PI * (a - 0.5)
    if (!second) return [w * (a - 0.5) * 0.84, 2.4 - 2.41 * (2 * a - 1) ** 2, 1.555 - 3.1 * b]
    return [0.325 * w * sin(k), (0.14 + 0.327 * cos(k)) * h - 0.11, 1.554 - 3.1 * b]
  })
  if (second) for (let s of [-1, 1]) solid(g, boxGeo, mat, [s * w * 0.41, 0.24, 0], [0.18 * w, 1.35, 3.09])
  return g
}
function birdGroup(parent, city) {
  const rng = random(city ? 42 : 168),
    birds = []
  for (let i = 0; i < (city ? 15 : 6); i++) {
    const dark = new T.MeshBasicMaterial({
      color: new T.Color(...(city ? [0.21, 0.19, 0.207] : [0.025, 0.206, 0.28])),
      side: T.DoubleSide,
    })
    const g = group(parent),
      wings = []
    solid(g, sphereGeo, dark, [0, 0, 0], [0.049, 0.058, 0.164])
    if (!city) {
      g.scale.setScalar(1.43)
      const breast = new T.MeshBasicMaterial({ color: new T.Color(0.94, 0.38, 0.075) })
      solid(g, sphereGeo, breast, [0, -0.031, 0], [0.051, 0.045, 0.147])
      solid(g, sphereGeo, dark, [0, 0.02, 0.168], [0.056, 0.016, 0.092])
    }
    solid(g, sphereGeo, dark, [0, 0.038, -0.121], [0.041, 0.048, 0.045])
    for (let s of [-1, 1]) {
      const w = group(g)
      surface(w, dark, 7, 3, (a, b) => [
        s * 0.372 * a,
        0.076 * sin(a * PI),
        0.135 * (b - 0.48) * (1 - a ** 5) + 0.1 * a * a,
      ])
      wings.push(w)
    }
    const x = (rng() - 0.5) * 5,
      z = city ? distance(13.45) - rng() * 3 : distance(3.83) + rng() * 2
    birds.push({ x, z, g, wings, i, r: rng(), k: rng() })
  }
  return ({ t }) => {
    for (let { x, z, g, wings, i, r, k } of birds) {
      const q = t - (city ? 11.8 : 1.55) - k * 0.52
      g.visible = q > (city ? -0.58 : -0.1) && q < 2.1
      let a = x > 0 ? 1 : -1
      g.position.set(
        x + a * q * (city ? 0.72 + 3 * r : 0.52 + 1.6 * r),
        city ? 0.06 + (2.1 + k * 2) * max(0, q) : 1.14 + k * 0.73 + q * 0.44,
        0.12 - z - q * 1.1,
      )
      g.rotation.y = -a * (0.74 + 0.61 * r)
      wings.forEach(
        (w, j) =>
          (w.rotation.z =
            (j === 0 ? -1 : 1) * mix(-0.36, 0.21 + 0.98 * sin(32 * q + i), smooth(0, 0.086, q))),
      )
    }
  }
}
export function banks(root, u, tex) {
  const rng = random(885),
    land = group(root),
    forest = group(land),
    flowers = group(land),
    city = group(land),
    cliffs = group(land)
  const first = arch(land, u, tex, false),
    last = arch(land, u, tex, true)
  const rainBirds = birdGroup(forest, false),
    pigeons = birdGroup(city, true)
  const rock = (g, w, x, y, z, scale = 1) => {
    const m = billboard(g, tex.stones, w, w / 3, x, y, -z, scale)
    m.rotation.y = (rng() - 0.5) * 0.8
    return m
  }
  for (let s of [-1, 1]) {
    for (let z = 1 + rng() * 2; z < 33; z += 2.2 + rng() * 1.9) {
      let w = 2.49 + rng() * 4.41,
        x = s * (w * 0.41 + 1.83 + rng() * 2.2)
      let leaf = billboard(forest, tex.leaf, w, w * 0.51, x, w * 0.225 - 0.085, -z, 0.55 + 0.44 * rng())
      leaf.scale.x *= rng() < 0.5 ? 1 : -1
      leaf.rotation.y = -s * (0.14 + rng() * 0.82)
      leaf.material.color.multiply(new T.Color(0.77, 0.94, 1.04))
      rock(forest, 2.4 + rng() * 2.9, s * (2.5 + rng() * 2.6), 0.25, z + 0.5, 0.71)
    }
    for (let i = 0; i < 4; i++) {
      let z = distance(4.04) + i * 1.53
      let m = billboard(forest, tex.leaf, 5.7, 3.22, s * (3.28 + rng()), 1.35, -z, 0.51 + i * 0.088)
      m.scale.x *= -s
      m.rotation.y = -s * 0.26
    }
    for (let i = 0; i < 4; i++) {
      let z = gates[0] + 2 + i * 4.06 + rng() * 1.6
      let w = 4.2 + rng() * 3.8
      let b = billboard(
        flowers,
        tex.bloom,
        w,
        w * 0.49,
        s * (0.42 * w + (s === 1 ? 4.7 : 2.4) + rng() * 2),
        2.3 + rng() * 1.52,
        -z,
        0.86 + 0.18 * rng(),
      )
      b.scale.x *= -s
      b.rotation.z = s * (-0.4 + rng() * 0.86)
      b.rotation.y = -s * rng() * 0.66
    }
    for (let i = 0; i < 6; i++) {
      const w = 6 + rng() * 7.8
      let o = rock(
        cliffs,
        w,
        s * (0.44 * w + 2.56 + rng() * 3),
        0.084 + rng() * 0.93,
        gates[2] + 2.7 * i,
        0.84,
      )
      o.rotation.y = -s * 0.46
    }
  }
  for (let [z, x, y, w, k] of [
    [5, 1, 3.09, 12, 0.73],
    [12, -1, 5.6, 15, 0.55],
    [distance(3.24), 1.7, 1.89, 6.65, 0.71],
    [28, -2.9, 3.65, 11, 0.56],
    [32.6, -0.6, 2.73, 9.5, 0.57],
    [34, 0.6, 2.92, 9, 0.68],
  ]) {
    const b = billboard(forest, tex.liana, w, w / 3, x, y, -z, k)
    b.rotation.z = 0.13 * sin(z)
    const more = billboard(forest, tex.tree, w * 1.29, w * 0.58, x - 0.27, y + w * 0.226, -z - 0.29, k)
    more.scale.x *= x < 0 ? 1 : -1
    more.rotation.z = b.rotation.z
    b.scale.x *= z % 2 < 1 ? -1 : 1
  }
  for (let i = 0; i < 4; i++) {
    let b = billboard(
      flowers,
      tex.bloom,
      5.71,
      2.65,
      i % 2 ? 2 : -2,
      2.86 + i * 0.23,
      -gates[0] - 0.81 - i * 0.69,
      0.95,
    )
    b.scale.x *= i % 2 ? -1 : 1
    b.rotation.z = 0.15 * cos(i)
  }
  for (const s of [-1, 1]) {
    for (let i = 0; i < 5; i++) {
      if ((s === 1 && i === 1) || (s === -1 && i === 2)) continue
      const w = 9.4 + ((i * 3.71) % 5.1),
        z = 6 * i + (s < 0 ? 5 : 3.1)
      let tree = billboard(forest, tex.tree, w, w * 0.67, s * (w * 0.498 + 1.91), w * 0.329, -z, 0.87)
      tree.scale.x *= -s
      tree.rotation.y = -s * 0.11
    }
  }
  const vine = new T.MeshBasicMaterial({ color: new T.Color(0.034, 0.128, 0.091) })
  for (let i = 0; i < 48; i++) {
    let x = (rng() < 0.5 ? -1 : 1) * (1.57 + rng() * 3.2),
      z = 2 + rng() * 31,
      h = 1.21 + rng() * 2.2
    tube(
      forest,
      Array.from({ length: 12 }, (_, j) => [
        x + 0.1 * sin(j * 0.64 + i),
        h + j * 0.34,
        -z + 0.14 * cos(j * 0.68),
      ]),
      rng() * 0.024 + 0.005,
      vine,
      14,
      4,
    )
  }
  const neckMat = shader(
    u,
    worldVS,
    `
 varying vec3 wp,N; varying vec2 st;
 void main(){
   vec2 sc=st*vec2(91.,36.);
   sc.x+=.5*mod(floor(sc.y),2.);
   float f=length(fract(sc)-.5);
   vec3 col=mix(vec3(.082,.226,.069),vec3(.29,.49,.147),.19+.44*hash(floor(sc)));
   col*=.604+.64*max(0.,dot(normalize(N),vec3(.7,.74,.15)));
   gl_FragColor=vec4(col*(.65+.54*smoothstep(.51,.32,f)),1.);
 }`,
  )
  const snake = group(root)
  const skull = surface(
    snake,
    new T.MeshBasicMaterial({
      map: tex.snake,
      alphaTest: 0.47,
      side: T.DoubleSide,
      color: new T.Color(0.93, 0.93, 0.91),
    }),
    52,
    28,
    (a, b) => {
      const tip = smooth(0.74, 1, a),
        h = (0.5 - b) * 0.176
      return [
        (a - 0.5) * 0.264 - 0.015 * tip,
        h + 0.005 * tip,
        -0.057 * tip - 0.018 * ((a - 0.5) ** 2 + (b - 0.5) ** 2),
      ]
    },
  )
  const spine = new T.CatmullRomCurve3([V(), V(1, 0, 0), V(2, 0, 0), V(3, 0, 0), V(4, 0, 0)])
  const body = mesh(snake, new T.TubeGeometry(spine, 32, 0.035, 12), neckMat)
  const gondola = billboard(city, tex.boat, 4.42, 2.49, -2.36, 1.11, 0, 1.05)
  const post = shader(
    u,
    worldVS,
    `
 varying vec3 wp,N; varying vec2 st;
 void main(){
   float grain=fb(st*vec2(8.,.61));
   vec3 c=mix(vec3(.175,.137,.116),vec3(.39,.29,.211),grain);
   c*=.43+.75*max(dot(normalize(N),normalize(vec3(.81,.24,-.62))),0.);
   if(st.y>.83&&st.y<.94)c=vec3(.52,.34,.18)*(.68+.28*sin(st.y*463.));
   gl_FragColor=vec4(c*smoothstep(-.22,.37,wp.y)+.034,1.);
 }`,
  )
  for (let s of [-1, 1])
    for (let i = 0; i < 8; i++) {
      let z = gates[1] + 3.51 + i * 2.81 + rng() * 0.7,
        x = s * (4.15 + rng() * 0.91),
        h = 1.69 + rng() * 0.77
      let p = mesh(city, new T.CylinderGeometry(0.13, 0.156, h, 18), post, x, h * 0.5 - 0.34, -z)
      p.rotation.z = (rng() - 0.5) * 0.12
    }
  const rowboat = billboard(city, tex.skiff, 2.55, 1.23, 3.05, 0.296, -distance(12.07), 0.93)
  rowboat.rotation.y = -0.28
  const quay = group(city, 4.31, 0, -distance(12.99))
  solid(quay, boxGeo, post, [0, 0.06, 0], [2.12, 0.46, 2.93])
  for (let x of [-0.99, -0.67, -0.35, -0.03, 0.29, 0.61, 0.93])
    solid(quay, boxGeo, post, [x, 0.293, 0], [0.312, 0.064, 2.98])
  for (let z of [-1.4, 1.4]) mesh(quay, new T.CylinderGeometry(0.098, 0.115, 1.16, 15), post, -1.03, 0.16, z)
  const wave = shader(
    { ...u, person: { value: tex.wave } },
    `
 varying vec2 st;
 void main(){
   st=uv;
   vec2 p=uv-vec2(.195,.793);
   float hand=(1.-smoothstep(.306,.412,uv.x))*smoothstep(.778,.853,uv.y);
   float a=hand*(.19*sin(t*12.56637)-.03);
   vec2 shift=mat2(cos(a),sin(a),-sin(a),cos(a))*p-p;
   gl_Position=projectionMatrix*modelViewMatrix*vec4(position.xy+shift*vec2(1.49,.665),0.,1.);
 }`,
    `
 uniform sampler2D person;
 varying vec2 st;
 void main(){
   vec4 c=texture2D(person,st);
   if(c.a<.45)discard;
   gl_FragColor=vec4(c.rgb*vec3(.91,.855,.8),1.);
 }`,
  )
  const woman = mesh(quay, new T.PlaneGeometry(1, 1, 44, 55), wave, -0.64, 1.23, 0.16)
  woman.scale.set(1.211, 1.817, 1)
  woman.rotation.y = -0.42
  for (let a of [first, last])
    for (let b of a.children)
      if (b.material.map) {
        b.userData.tint = b.material.color.clone()
        b.material.transparent = true
        b.material.alphaTest = 0.07
      }
  return (s) => {
    const { t, d, snake: lunge } = s
    for (let [a, fade] of [
      [first, smooth(3.84, 4.46, t)],
      [last, smooth(9.105, 9.23, t)],
    ]) {
      for (let b of a.children)
        if (b.material.map) {
          b.material.color.copy(b.userData.tint)
          b.material.color.lerp(new T.Color(1, 0.88, 0.9), 1 - fade)
          b.material.opacity = fade
        }
    }
    land.position.z = d
    forest.visible = t < 5.55
    flowers.visible = t > 4.25 && t < 9.91
    city.visible = t > 9.14 && t < 14.15
    first.visible = t > 3.84 && t < 10.15
    last.visible = t > 9.106 && t < 14.6
    // Keep the distant crossing small while the paddler looks at the volcano.
    first.position.z = -gates[1] - min(75, 2.79 * max(0, 9.17 - t) ** 2.53)
    last.position.z = -gates[2] - min(42, 1.12 * max(0, 13.43 - t) ** 2.03)
    cliffs.visible = t > 13.676 && t < 16.45
    rainBirds(s)
    pigeons(s)
    snake.visible = t > 2.18 && t < 3.41
    if (snake.visible) {
      const rootZ = d - distance(3.24)
      let p = smooth(2.68, 3.059, t) * (1 - smooth(3.12, 3.35, t))
      const x = mix(1.09, s.x + 0.084, p) + 0.052 * sin(13 * t)
      const y = mix(1.443, 0.888, p)
      const z = min(-0.28, rootZ + 0.28 + 0.65 * lunge)
      skull.position.set(x, y, z)
      skull.rotation.z = -0.2 + 0.22 * p
      spine.points = [
        V(x + 0.079, y + 0.033, z - 0.047),
        V(x + 0.153, y + 0.052, z - 0.074),
        V(0.57, 1.18, rootZ - 0.048),
        V(0.94, 1.52, rootZ - 0.035),
        V(1.49, 1.76, rootZ),
      ]
      spine.updateArcLengths()
      body.geometry.dispose()
      body.geometry = new T.TubeGeometry(spine, 32, 0.041, 12)
    }
    gondola.position.z = -distance(11.95) + 1.33 * (t - 11.95)
    gondola.position.y = 0.84 + 0.039 * sin(4 * t)
    gondola.position.x = -2.88 - 0.34 * (t - 11.43)
    gondola.rotation.set(0, 0.54, 0.026 * sin(4.54 * t) - 0.154)
    rowboat.rotation.z = 0.027 * sin(4 * t) + 0.122
  }
}
