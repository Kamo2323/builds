import {
  T,
  V,
  scene,
  sun,
  U,
  uniform,
  r,
  rand,
  pick,
  pi,
  tau,
  abs,
  cos,
  sin,
  mix,
  s,
  cl,
  group,
  mesh,
  ball,
  box,
  rod,
  tube,
  ring,
  grid,
  batch,
} from './core.js'
import { noiseTex } from './ink.js'
import { mat, rock, dark, navy, cord, gold, lacquer, fire, noise, fog, light } from './light.js'
export const world = group(scene)
function shader(v, f, u = {}, etc = {}) {
  return new T.ShaderMaterial({
    vertexShader: uniform + v,
    fragmentShader: uniform + noise + f,
    uniforms: { ...U, noiseMap: { value: noiseTex }, ...u },
    side: T.DoubleSide,
    ...etc,
  })
}
const vs = `varying vec3 P,N;void main(){P=(modelMatrix*vec4(position,1.)).xyz;N=normal;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}`
const horizon = shader(
  vs,
  `varying vec3 P,N;uniform float layer;
void main(){
 vec3 rd=normalize(P-cameraPosition);float sc=max(0.,dot(rd,sun));
 float cloud=fb(P.xz*.19+vec2(life*.034,0.))+.4*fb(P.xy*.57);
 float h=clamp(.65-P.y*.15+cloud*.74,0.,1.);
 vec3 sky=mix(vec3(.39,.55,.72),vec3(1.37,.64,.38),pow(sc,7.));
 vec3 base=mix(vec3(.022,.061,.127),vec3(.11,.24,.34),max(0.,dot(normalize(N),sun))*.69+cloud*.32);
 vec3 c=mix(base,sky,.1+layer*.145+.32*h);
 c+=vec3(1.,.51,.218)*pow(sc,70.)*.59;
 gl_FragColor=vec4(c*(1.-.85*burst),1.);
}`,
  { layer: { value: 0 } },
)
function hash(i) {
  let z = sin(i * 137.631) * 7527.919
  return z - Math.floor(z)
}
function per(x) {
  let a = Math.floor(x)
  return mix(hash(a), hash(a + 1), s(0, 1, x - a))
}
for (let j = 0; j < 4; j++) {
  let m = horizon.clone()
  m.uniforms.layer.value = j
  m.uniforms.life = U.life
  m.uniforms.burst = U.burst
  let rad = 15 + j * 9
  let g = grid(900, 20, (u, v) => {
    let a = tau * u,
      t = a * 2.15 + 136 * j
    let h =
      0.48 * per(t) + 0.3 * per(t * 2.7) + 0.13 * per(t * 6.79) + 0.054 * per(t * 17) + 0.036 * per(t * 33)
    let w = rad - 5 * (1 - v) + 1.2 * per(t * 9 + v * 0.63) + 0.49 * per(t * 28 - v)
    let high = (h - 0.45) * rad * 0.53 + 0.33 + j * 1.08
    return [w * sin(a), mix(-6, high, v) + sin(v * pi) * per(t * 20), -w * cos(a)]
  })
  mesh(world, g, m)
}
const wood = mat(0x441b24, 8, 0.21),
  tile = mat(0x14243a, 8, 0.37),
  verm = mat(0x91292a, 8, 0.17),
  stone = mat(0x727581, 8, 0.18)
function roof(p, x, y, z, w, h, m, n = 4) {
  let g = new T.CylinderGeometry(0.13 * w, w, h, n, 6, false, pi / n)
  let a = g.attributes.position
  for (let i = 0; i < a.count; i++) {
    let f = Math.hypot(a.getX(i), a.getZ(i)) / w
    a.setY(i, a.getY(i) + f * f * h * 0.42 - h * 0.24)
  }
  g.computeVertexNormals()
  mesh(p, g, m, x, y, z)
}
function lantern(x, y, z, k, tilt = 0, broken = false) {
  let p = group(world, x, y, z)
  p.scale.setScalar(k)
  p.rotation.z = tilt
  p.rotation.y = r(-0.6, 0.6)
  for (let [a, w, h] of [
    [0.06, 0.387, 0.12],
    [0.167, 0.307, 0.118],
    [0.249, 0.216, 0.072],
    [0.483, 0.136, 0.45],
    [0.686, 0.223, 0.1],
    [0.774, 0.333, 0.077],
    [0.847, 0.287, 0.084],
  ])
    rod(p, rock, [0, a - h * 0.5, 0], [0, a + h * 0.5, 0], w, w * 0.92, 8)
  if (!broken) {
    box(p, fire, 0, 1.06, 0, 0.304, 0.367, 0.304)
    for (let d of [-1, 1])
      for (let q of [-1, 1]) box(p, rock, 0.179 * d, 1.06, 0.179 * q, 0.077, 0.367, 0.077)
    for (let d of [-1, 1])
      for (let q of [-1, 0, 1]) {
        box(p, tile, 0.09 * q, 1.064, 0.157 * d, 0.01, 0.35, 0.017)
        box(p, tile, 0.157 * d, 1.064, 0.09 * q, 0.017, 0.35, 0.01)
      }
    rod(p, rock, [0, 1.224, 0], [0, 1.302, 0], 0.327, 0.344, 8)
    roof(p, 0, 1.407, 0, 0.549, 0.31, rock, 6)
    ball(p, rock, 0, 1.535, 0, 0.098)
    rod(p, rock, [0, 1.576, 0], [0, 1.737, 0], 0.091, 0.006, 8)
  }
  batch(p)
}
for (let a of [
  [-2.85, 0, -1.62, 1.01, 0.066],
  [2.92, 0, -1.89, 1.28, -0.04],
  [-3.97, 0, 0.52, 1.58, -0.32, true],
  [3.77, 0, 0.87, 1.06, 0.32, true],
  [-2.93, 0, -4.73, 0.93, 0.12],
  [2.7, 0, -5.27, 1.35],
  [-5.34, 0, -3.3, 1.23],
  [-0.65, 0, -6.9, 0.97, 0.56, true],
])
  lantern(...a)
function shrine(parent, x, y, z, k, angle) {
  let p = group(parent, x, y, z)
  p.scale.setScalar(k)
  p.rotation.y = angle
  for (let d of [-1, 1]) {
    let a = [d * 1.78, -0.31, 0],
      b = [d * 1.53, 4.35, 0]
    rod(p, verm, a, b, 0.194, 0.132)
    rod(p, tile, a, [d * 1.739, 0.618, 0], 0.237, 0.205)
    for (let i of [3.87, 4.08, 4.21])
      rod(p, tile, [d * 1.54, i - 0.058, 0], [d * 1.54, i + 0.058, 0], 0.227, 0.233)
  }
  box(p, verm, 0, 3.271, 0, 4.798, 0.178, 0.184)
  box(p, tile, 0, 3.733, 0, 0.411, 0.791, 0.19)
  for (let j = 0; j < 3; j++) {
    let w = 2.84 + j * 0.16
    let f = (u, v) => [
      w * (u * 2 - 1),
      4.217 + j * 0.117 + 0.202 * Math.pow(abs(u * 2 - 1), 3) + 0.135 * v,
      0.24,
    ]
    for (let d of [-1, 1])
      mesh(
        p,
        grid(32, 2, (u, v) => {
          let a = f(u, v)
          a[2] *= d
          return a
        }),
        j == 0 ? verm : tile,
      )
    mesh(
      p,
      grid(32, 2, (u, v) => {
        let a = f(u, 1)
        a[2] *= v * 2 - 1
        return a
      }),
      tile,
    )
  }
  tube(
    p,
    wood,
    [
      [-1.62, 3.22, 0.19],
      [0, 2.77, 0.18],
      [1.62, 3.22, 0.19],
    ],
    0.029,
  )
  for (let j = -3; j <= 3; j++)
    box(p, stone, j * 0.39, 2.63 + j * j * 0.032, 0.21, 0.062, 0.243, 0.027).rotation.z = j * 0.095
  batch(p)
}
shrine(world, -5.64, -0.25, -5.92, 1.05, 0.51)
shrine(world, 3.64, -0.48, -9.41, 0.84, -0.23)
for (let [x, z, k] of [
  [-11.81, -12.52, 1.27],
  [9.27, -16.53, 1.49],
  [-14.2, 2.86, 1.19],
]) {
  let p = group(world, x, -2, z)
  p.scale.setScalar(k)
  for (let i = 0; i < 5; i++) {
    let w = 2.26 - i * 0.253
    box(p, wood, 0, i * 1.13 + 0.48, 0, w, 0.95, w)
    roof(p, 0, i * 1.13 + 1, 0, w * 1.37, 0.91, tile)
    for (let j = -2; j <= 2; j++)
      box(p, fire, j * w * 0.15, i * 1.13 + 0.543, w * 0.507, 0.056, 0.17, 0.036)
  }
  rod(p, tile, [0, 5.34, 0], [0, 7.39, 0], 0.082, 0.011)
  for (let j = 0; j < 7; j++) ring(p, tile, 0, 5.652 + j * 0.16, 0, 0.22 - 0.023 * j, 0.021, 'y')
  batch(p)
}
// Cut stone perimeter, fallen masonry and the old path up to the gate.
let debris = group(world)
for (let j = 0; j < 14; j++)
  for (let i = 0; i < 17; i++) {
    let x = i - 8 + (j % 2) * 0.5,
      z = j * 0.886 - 8.5
    if (x * x + z * z < 8.38 || (z > 2.31 && abs(x) < 4.94)) continue
    box(debris, pick([rock, stone, tile]), x, r(-0.125, -0.069), z, 0.972, 0.226, 0.863).rotation.set(
      r(-0.036, 0.036),
      r(-0.033, 0.033),
      r(-0.036, 0.036),
    )
  }
for (let j = 0; j < 233; j++) {
  let a = r(0, tau),
    w = r(2.94, 8.85),
    k = r(0.057, 0.48)
  let o = ball(
    debris,
    pick([tile, rock, stone]),
    w * sin(a),
    -0.023,
    w * cos(a),
    k,
    k * r(0.38, 1.11),
    k * r(0.86, 1.8),
    new T.DodecahedronGeometry(1, 0),
  )
  o.rotation.set(r(0, 2), a, r(0, 1))
  if (o.position.z > 0) o.position.y -= k * 1.66
  if (o.position.z > 0 && abs(o.position.x) < 3.15) o.position.y -= 2
}
batch(debris)
const bark = mat(0x36212b, 8, 0.05)
const blossoms = shader(
  `
attribute vec3 tone;varying vec3 color,P;
void main(){
 vec4 wp=modelMatrix*instanceMatrix*vec4(position,1.);
 wp.x+=sin(wp.z*1.8+life*1.55+wp.y*.75)*.093;
 P=wp.xyz;
 vec3 n=normalize(mat3(instanceMatrix)*normal);
 color=tone*(.38+.52*max(0.,n.y)+.54*max(0.,dot(sun,n))+.31*max(0.,sin(wp.y*4.+wp.x*1.7+wp.z)));
 gl_Position=projectionMatrix*viewMatrix*wp;}
`,
  fog +
    `varying vec3 color,P;
void main(){gl_FragColor=vec4(air(color,P)*(.78-.655*burst),1.);}`,
)
function cherry(x, z, k, rot, budget) {
  let p = group(world, x, -0.18, z)
  p.rotation.y = rot
  p.scale.setScalar(k)
  let tips = []
  function branch(base, vel, w, n) {
    let dir = vel.clone().normalize(),
      len = vel.length(),
      pts = [base]
    for (let i = 0; i < 4; i++) {
      dir.add(V(r(-0.53, 0.53), r(-0.31, 0.41), r(-0.38, 0.38))).normalize()
      pts.push(
        pts
          .at(-1)
          .clone()
          .addScaledVector(dir, len / 4),
      )
    }
    tube(p, bark, pts, (t) => w * (1 - 0.59 * t), n > 2 ? 10 : 5, n > 2 ? 10 : 5)
    if (n > 0) {
      for (let j = 0; j < (n > 2 ? 3 : 2); j++) {
        let a = 2.366 * j + r(-0.55, 0.55) + dir.x * 2
        let u = V(cos(a), r(-0.34, 0.83), sin(a)).addScaledVector(dir, 0.87).normalize()
        if (n === 4) u.y = Math.max(u.y, 0.28)
        branch(
          pts[j == 0 ? 4 : j == 1 ? 3 : 2],
          u.multiplyScalar(len * r(0.56, 0.81)),
          w * r(0.45, 0.64),
          n - 1,
        )
      }
    } else tips.push(pts[4], pts[2])
  }
  let spine = [
    [0, 0, 0],
    [0.22, 0.76, 0.1],
    [0.05, 1.44, 0.15],
    [-0.68, 2.23, -0.02],
    [-0.51, 3.32, 0],
    [-1.31, 4.11, 0.1],
  ]
  tube(p, bark, spine, (t) => 0.153 + 0.57 * (1 - t) ** 2, 14, 30)
  for (let i = 0; i < 12; i++) {
    let a = (i * tau) / 12
    tube(
      p,
      bark,
      [
        [0, 1.36, 0],
        [0.62 * cos(a), 0.33, 0.63 * sin(a)],
        [1.81 * cos(a), 0.13, 1.85 * sin(a)],
      ],
      (t) => 0.236 * (1 - t) + 0.041,
    )
  }
  for (let i = 0; i < 7; i++) {
    let a = i * 2.38
    branch(V(...spine[3 + (i % 3)]), V(1.91 * cos(a), r(0.51, 1.81), 1.72 * sin(a)), 0.154 + r(0, 0.097), 4)
  }
  branch(V(...spine[4]), V(-2.87, 0.81, 0.41), 0.244, 4)
  batch(p)
  let leaf = new T.BufferGeometry(),
    pts = []
  for (let i = 0; i < 5; i++) {
    let a = (i * tau) / 5,
      x = cos(a),
      z = sin(a)
    let v = [x * 0.72 - z * 0.41, 0.24, z * 0.72 + x * 0.41],
      w = [x * 0.72 + z * 0.41, 0.24, z * 0.72 - x * 0.41]
    let l = [x - z * 0.21, 0.38, z + x * 0.21],
      h = [x + z * 0.21, 0.38, z - x * 0.21]
    pts.push(0, 0, 0, ...v, ...w, ...v, ...l, ...w, ...l, ...h, ...w)
  }
  leaf.setAttribute('position', new T.Float32BufferAttribute(pts, 3))
  leaf.computeVertexNormals()
  let petals = new T.InstancedMesh(leaf, blossoms, budget),
    inst = new T.Object3D(),
    colors = []
  let pal = ['#e97c96', '#ffb9ca', '#ff879e', '#a83456', '#ffcad2', '#e94877', '#ff94bb', '#ffe5de']
  for (let j = 0; j < budget; j++) {
    let a = pick(tips),
      w = r(0.034, 0.105)
    inst.position.copy(a).add(V(r(-0.32, 0.32), r(-0.24, 0.24), r(-0.34, 0.34)))
    inst.rotation.set(r(-1.43, 1.43), r(0, 6), r(-1.32, 1.32))
    inst.scale.set(w * 1.14, w * 0.87, w)
    inst.updateMatrix()
    petals.setMatrixAt(j, inst.matrix)
    colors.push(...new T.Color(pick(pal)).multiplyScalar(r(0.56, 1.69)).toArray())
  }
  leaf.setAttribute('tone', new T.InstancedBufferAttribute(new Float32Array(colors), 3))
  p.add(petals)
}
cherry(4.56, -4.12, 1.07, 0.074, 33000)
cherry(-8.99, -5.42, 0.97, 2.82, 17600)
cherry(-6.51, -11.51, 0.72, 2.71, 9200)
const mirrorCam = new T.PerspectiveCamera(),
  rt = new T.WebGLRenderTarget(960, 540, { type: T.HalfFloatType })
const water = shader(
  vs,
  light +
    `
varying vec3 P,N;uniform sampler2D reflection;uniform mat4 mirrorVP;
float ringWave(vec2 p,float t){
 float d=length(p)-t*1.54;
 return sin(51.*d)*exp(-abs(d)*3.75)*smoothstep(0.,.053,t)*exp(-t*.92);
}
float wave(vec2 p){
 return fb(p*vec2(4.,12.)+life*.35)*.48+.38*ns(p*vec2(18.,52.)-life*.21)+
 ringWave(p-vec2(-.84,.49),time-1.914)*1.92+ringWave(p-vec2(.88,1.04),time-8.32)*2.27+ringWave(p-vec2(-.81,.69),mod(life,2.4))*.24+ringWave(p-vec2(1.7,-.61),mod(life+1.4,2.8))*.16;
}
void main(){
 vec2 uv=P.xz;
 float k=wave(uv);
 vec2 grad=vec2(wave(uv+vec2(.009,0.)),wave(uv+vec2(0.,.009)))-k;
 vec3 n=normalize(vec3(grad.x*.55,1.,grad.y*.55)),v=normalize(cameraPosition-P);
 vec4 mp=mirrorVP*vec4(P,1.);
 vec2 q=mp.xy/mp.w*.5+.5+grad*.047;
 vec3 img=texture2D(reflection,clamp(q,.001,.999)).rgb;
 float fres=.41+.48*pow(1.-max(0.,dot(n,v)),3.);
 float ao=smoothstep(.03,.46,min(length(uv-vec2(-.84,.49)),length(uv-vec2(.66,-.32))));
 float shade=shadow(P+vec3(0.,.028,0.));
 vec3 c=mix(vec3(.023,.055,.081)*(.55+shade*.48)+vec3(.044)*fb(uv*6.),img,fres);
 c+=vec3(6.,3.1,.92)*pow(max(0.,dot(reflect(-v,n),sun)),216.)*shade;
 c*=.24+.76*ao;
 float d = length(uv-vec2(.88,1.04))-(time-8.32)*1.54;
 c+=vec3(1.,.693,.37)*exp(-abs(d)*112.)*.81*smoothstep(8.32,8.36,time)*(1.-smoothstep(8.45,8.97,time));
 gl_FragColor=vec4(c,1.);
}`,
  { reflection: { value: rt.texture }, mirrorVP: { value: new T.Matrix4() } },
)
const pool = mesh(world, new T.PlaneGeometry(19, 19), water, 0, 0.002, 0)
pool.rotation.x = -pi / 2
export function mirror(renderer, cam) {
  pool.visible = false
  mirrorCam.copy(cam)
  let dir = cam.getWorldDirection(V())
  dir.y *= -1
  mirrorCam.position.y *= -1
  mirrorCam.up.copy(V(0, 1, 0).applyQuaternion(cam.quaternion))
  mirrorCam.up.y *= -1
  mirrorCam.lookAt(mirrorCam.position.clone().add(dir))
  mirrorCam.updateMatrixWorld()
  water.uniforms.mirrorVP.value.multiplyMatrices(mirrorCam.projectionMatrix, mirrorCam.matrixWorldInverse)
  renderer.setRenderTarget(rt)
  renderer.render(scene, mirrorCam)
  pool.visible = true
}
