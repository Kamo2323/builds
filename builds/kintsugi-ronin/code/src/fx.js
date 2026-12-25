import {
  T,
  V,
  scene,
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
import { gold, blue, ivory, molten, noise, fog } from './light.js'
import { noiseTex } from './ink.js'
import { hero, pose, blade } from './ronin.js'
import { world } from './world.js'
function fx(v, f, opts = {}) {
  return new T.ShaderMaterial({
    vertexShader: uniform + v,
    fragmentShader: uniform + f,
    uniforms: { ...U, noiseMap: { value: noiseTex } },
    side: T.DoubleSide,
    ...opts,
  })
}
const weather = group(world)
function instances(g, m, count, setup, parent = weather) {
  let o = new T.InstancedMesh(g, m, count),
    a = new T.Object3D(),
    seeds = []
  for (let i = 0; i < count; i++) {
    setup(a, i)
    a.updateMatrix()
    o.setMatrixAt(i, a.matrix)
    seeds.push(rand(), rand(), rand(), rand())
  }
  g.setAttribute('varia', new T.InstancedBufferAttribute(new Float32Array(seeds), 4))
  o.frustumCulled = false
  parent.add(o)
  return o
}
const petal = fx(
  `
attribute vec4 varia; varying vec3 P,C;varying vec2 st;
mat2 turn(float a){return mat2(cos(a),-sin(a),sin(a),cos(a));}
void main(){
 vec3 p=instanceMatrix[3].xyz;vec3 q=position;float size=length(instanceMatrix[0].xyz);
 float t=life*(.61+varia.w*.59),ph=varia.x*6.28;
 float gustTime=smoothstep(8.39,10.51,time);
 float wing=life*2.+ph+p.z;
 float split=0.;
 if(p.y<0.){
 p.y=.012+.005*sin(wing);q.xz=turn(ph)*q.xz;
 }else if(p.y>20.){
 p.y-=22.;float d=sign(p.z);
 float dt=clamp(life-1.96,0.,1.4);
 p.z=abs(p.z);p.x-=dt*1.98;
 p.y+=dt*d*1.13-(life-2.)*.54;
 q.x=q.x*.5+d*.29;q.xy=turn(dt*d*4.)*q.xy;
 size*=smoothstep(1.32,1.68,time)*(1.-smoothstep(4.,4.7,time));
 }else{
 float dt=t+gustTime*1.93;
 p.x=mod(p.x+dt*1.28+9.+.47*sin(p.y+wing),18.)-9.;
 p.y=mod(p.y-t*.69+.29*cos(p.x+wing*.6)+gustTime*(1.+varia.z*2.7)+14.,7.);
 p.z+=.51*sin(dt*1.51+ph);
 size*=smoothstep(.0,.21,p.y);
 q.xy=turn(wing*1.67+dt*2.)*q.xy;
 q.yz=turn(wing*.91+ph)*q.yz;
 q.xz=turn(wing*1.26)*q.xz;
 }
 float dst=distance(p,cameraPosition);size*=smoothstep(.71,1.59,dst);
 P=p+q*size;st=uv;
 C=mix(vec3(.74,.023,.102),vec3(1.4,.616,.77),varia.y)*(.63+.87*abs(sin(wing)));
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
}`,
  fog +
    `
 varying vec3 P,C;varying vec2 st;
 void main(){
 vec3 n=normalize(cross(dFdx(P),dFdy(P)));
 vec3 c=C*(.52+.58*abs(dot(n,sun))+.27*st.y);
 c+=vec3(.39,.11,.056)*smoothstep(.7,1.,st.y);
 gl_FragColor=vec4(air(c,P)*(1.-.52*burst),1.);}`,
)
let shape = grid(5, 6, (u, v) => {
  let x = (u - 0.5) * Math.pow(Math.max(0.001, sin(pi * v)), 0.58) * 1.6
  return [x, 0.21 * x * x + 0.34 * v * v, (v - 0.5) * 1.89 - 0.17 * Math.pow(v, 6) * Math.exp(-16 * x * x)]
})
instances(shape, petal, 3100, (o, i) => {
  let w = r(0.018, 0.056)
  o.position.set(r(-9, 9), r(0.09, 7), r(-8, 5.9))
  if (i < 580) o.position.y = -1
  o.scale.setScalar(w)
})
// Pair the two halves in world space so the bright sweep passes between them.
let splitSeeds = Array.from({ length: 34 }, () => [
  r(-1.45, 1.73),
  r(1.52, 2.21),
  r(0.94, 2.16),
  r(0.044, 0.094),
])
instances(shape.clone(), petal, 68, (o, i) => {
  let [x, y, z, k] = splitSeeds[i >> 1]
  o.position.set(x, y + 22, z * (i % 2 ? -1 : 1))
  o.scale.setScalar(k)
})
const glint = fx(
  `
attribute vec4 varia;varying vec3 C;varying vec2 st;
void main(){
 vec3 p=instanceMatrix[3].xyz;float u=varia.y*6.28;float t=life;
 p.y=mod(p.y+t*(.21+varia.z*.63),5.6);p.x+=.52*sin(t*.85+u);p.z+=.53*cos(t*.81+u);
 vec4 mv=viewMatrix*vec4(p,1.);
 float k=varia.w*varia.w;
 float f=pow(.5+.5*sin(u+time*3.*varia.x),3.);
 mv.xy+=position.xy*(.004+k*.023)*(.52+f)*smoothstep(.8,2.,-mv.z);
 st=uv*2.-1.;C=mix(vec3(.81,.44,.185),vec3(5.,1.72,.079),k)*(.27+f);
 gl_Position=projectionMatrix*mv;
}`,
  `varying vec3 C;varying vec2 st;void main(){float a=max(0.,1.-length(st));gl_FragColor=vec4(C*a*a,1.);}`,
  { transparent: true, blending: T.AdditiveBlending, depthWrite: false },
)
instances(new T.PlaneGeometry(2, 2), glint, 1560, (o) => o.position.set(r(-6, 6), r(0, 5.6), r(-5, 5)))
// The path is sampled from the articulated hand, so the trail meets the prop.
let sweep = []
for (let j = 0; j <= 96; j++) {
  let t = 1.778 + (0.316 * j) / 96
  pose(t, t, 0.8)
  hero.updateMatrixWorld(true)
  sweep.push([blade.localToWorld(V(0, 0, 0)), blade.localToWorld(V(1.86, 0.151, 0))])
}
let trail = grid(96, 12, (u, v) => {
  let [a, b] = sweep[Math.round(u * 96)]
  return a.clone().lerp(b, v).toArray()
})
let wake = mesh(
  weather,
  trail,
  fx(
    `varying vec2 st;void main(){st=uv;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
    `
varying vec2 st;void main(){
 float dt=time-(1.778+st.x*.316);
 if(dt<0.||dt>.51)discard;
 float edge=pow(st.y,31.)+pow(st.y,86.)*6.2;
 edge+=exp(-abs(st.y-.908)*279.)*1.82+exp(-abs(st.y-.742)*207.)*.48;
 edge+=.14*pow(st.y,3.)*pow(.5+.5*cos(424.*st.y+st.x*4.),7.);
 float w=exp(-dt*10.4)*(.143*st.y*st.y+edge)*smoothstep(.0,.12,st.x);
 gl_FragColor=vec4(vec3(4.8,1.83,.21)*w,1.);
}`,
    { transparent: true, depthWrite: false, blending: T.AdditiveBlending },
  ),
)
// Liquid threads between the dislocated shell and its joints.
const liquid = group(scene)
const thread = fx(
  `
varying vec3 P,N; varying float bead;
void main(){
 float t=uv.x;
 float u=burst*(.8+.2*sin(t*4.+time*2.));
 vec3 p=position*vec3(burst,burst,burst);
 float d=length(position.xz);
 p.y+=1.87;
 p.xz+=.117*burst*vec2(sin(d*5.+time*1.64),cos(d*3.+time));
 p.y+=burst*.09*sin(position.x*3.+time*2.3);
 N=normal;P=p;bead=sin(uv.x*48.+time*4.);
 gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}`,
  `
varying vec3 P,N;varying float bead;
void main(){
 vec3 v=normalize(cameraPosition-P);float rim=pow(1.-abs(dot(v,normalize(N))),2.);
 vec3 c=vec3(1.,.345,.018)*(.72+2.6*rim+.42*bead);
 c+=vec3(3.,1.96,.79)*pow(max(0.,dot(reflect(-v,normalize(N)),sun)),8.);
 gl_FragColor=vec4(c,1.);
}`,
)
for (let j = 0; j < 37; j++) {
  let d = j % 2 ? 1 : -1,
    z = r(-1.4, 1.2),
    y = r(-1.4, 1.1),
    ang = r(-1.16, 1.2),
    w = r(1.57, 3.28),
    k = r(0.004, 0.018) * (j % 3 === 0 ? 1.32 : 0.19)
  let f = (t) => [
    d * (0.26 + w * t),
    y + t * ang + 0.44 * sin(t * 5.36 + j) * t,
    z * t + 0.19 * cos(t * 6 + j),
  ]
  if (j % 3 === 0)
    tube(
      liquid,
      thread,
      Array.from({ length: 14 }, (_, i) => f(i / 13)),
      (t) => k * (0.09 + 0.68 * (1 - t) + 0.32 * sin(pi * t * 3) ** 2 + Math.pow(t, 27) * 1.57),
      6,
      46,
    )
  if (j % 3 === 0) ball(liquid, thread, ...f(1), k * 2.6, k * 1.6, k * 1.6)
}
batch(liquid)
const drop = fx(
  `
attribute vec4 varia;varying vec3 N,P;
void main(){
 vec3 p=(instanceMatrix*vec4(position,1.)).xyz;
 float t=time*1.3+varia.z*6.28;
 p.y+=.078*sin(t)+.24-.09*(time-2.);
 p.x+=.074*cos(t);
 P=p*burst+vec3(0.,1.95,0.);N=mat3(instanceMatrix)*normal;
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
}`,
  `varying vec3 P,N;
void main(){
 vec3 norm=normalize(N),v=normalize(cameraPosition-P),ref=reflect(-v,norm);
 float k=pow(1.-abs(dot(norm,v)),3.);
 vec3 c=vec3(1.,.334,.022)*(.13+.84*max(0.,norm.y)+k*3.);
 c+=vec3(1.,.71,.23)*pow(1.-abs(ref.y-.16),12.)*1.3;
 c+=vec3(3.,2.2,1.15)*pow(max(0.,dot(ref,normalize(vec3(-.72,.8,.68)))),21.);
 c+=vec3(5.,3.,1.)*pow(max(0.,dot(ref,sun)),12.);
 gl_FragColor=vec4(c,1.);
}`,
)
instances(
  new T.SphereGeometry(1, 8, 6),
  drop,
  1090,
  (o, i) => {
    let k = r(0.004, 0.029) * (i < 90 ? 1.1 : 0.53)
    o.position.set(r(-3.62, 3.62), r(-1.88, 1.86), r(-1.95, 2.84))
    o.scale.set(k, k * r(1, 2.27), k)
    o.rotation.z = r(-2, 2)
  },
  liquid,
)
let last = group(weather)
let g = new T.TetrahedronGeometry(0.12)
mesh(last, g, ivory)
mesh(last, new T.TorusGeometry(0.074, 0.006, 5, 12), gold)
export function effects(t, b, mode) {
  liquid.visible = b > 0.024 && (mode === 0 || mode === 2)
  wake.visible = t >= 1.69 && t < 2.66
  last.visible = t >= 7.48 && t <= 8.38
  splash.visible = mode === 0 && ((t >= 8.32 && t < 9.27) || (t >= 1.914 && t < 2.34))
  sparks.visible = mode === 0 && t > 1.82 && t < 3.12
  last.position.set(0.88 - 0.36 * (8.32 - t), 2.33 - 3.31 * (t - 7.48) ** 2, 1.04)
  last.rotation.set(t * 9, 0, t * 11)
  for (let [leaf, start, x, y, z, w] of closePetals) {
    let u = t - start
    leaf.visible = u > -0.35 && u < 1.46 && t < 11.5
    leaf.position.set(x + u * 1.36, y - 0.54 * u + 0.19 * sin(u * 4 + x), z + 0.12 * sin(5 * u + x))
    leaf.rotation.set(0.85 + u * 3.1 + x, 0.41 + u * 2.7, 0.52 + u * 3 + z)
    leaf.scale.setScalar(w * s(-0.35, 0.03, u) * (1 - s(0.86, 1.46, u)))
  }
}
const spray = fx(
  `
attribute vec4 varia; varying vec3 C;
void main(){
 bool stepHit=time<4.;
 float a=varia.x*6.28,dt=max(0.,time-(stepHit?1.914:8.32)-varia.y*.034);
 vec3 dir=vec3(cos(a),0.,sin(a));
 vec3 p=(stepHit?vec3(-.84,.01,.49):vec3(.88,.02,1.04))+dir*((stepHit?.14:0.)+dt*(.31+varia.z*1.31));
 p.y+=dt*(.7+varia.w*(stepHit?1.19:2.39))-5.9*dt*dt;
 float w=.003+varia.y*.011;
 vec3 q=position*vec3(w,w*1.96,w);
 C=mix(vec3(.58,.93,1.6),vec3(3.43,1.73,.41),varia.z)*(.73+.67*normal.y);
 gl_Position=projectionMatrix*viewMatrix*vec4(p+q*step(.01,p.y),1.);
}`,
  `varying vec3 C;void main(){gl_FragColor=vec4(C,1.);}`,
)
let splash = instances(new T.IcosahedronGeometry(1, 0), spray, 186, () => {})
const streak = fx(
  `
attribute vec4 varia;varying float light0;
void main(){
 float dt=time-(1.876+varia.x*.187);
 vec3 p=instanceMatrix[3].xyz;vec3 dir=vec3(varia.y-1.,varia.z-.54,.81*varia.w-.3);
 float speed=1.6+varia.w*6.;
 p+=dir*max(dt,0.)*speed;p.y-=dt*dt*3.1;
 vec3 q=position.x*normalize(dir)*(.022+varia.y*.12)+vec3(0.,position.y*.008,.0);
 light0=smoothstep(.0,.052,dt)*(1.-smoothstep(.064,.46+varia.z*.45,dt));
 gl_Position=projectionMatrix*viewMatrix*vec4(p+q*light0,1.);
}`,
  `varying float light0;void main(){gl_FragColor=vec4(vec3(5.,2.21,.34)*light0,1.);}`,
  { transparent: true, blending: T.AdditiveBlending, depthWrite: false },
)
let sparks = instances(new T.PlaneGeometry(1, 1), streak, 418, (o, i) =>
  o.position.set(r(-0.62, 1.62), r(1.58, 2.16), r(0.51, 1.75)),
)

const nearPink = fx(
  `varying vec3 N;varying vec2 st;
void main(){N=normalMatrix*normal;st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  `varying vec3 N;varying vec2 st;
void main(){
 vec3 n=normalize(N);
 float h=.37+.59*abs(n.y)+.27*st.y;
 vec3 c=mix(vec3(.69,.018,.114),vec3(1.47,.56,.77),st.y);
 gl_FragColor=vec4(c*h,1.);
}`,
)
const closePetals = [
  [-0.17, -0.94, 1.65, 2.38, 0.074],
  [-0.34, 1.13, 2.51, 2.24, 0.061],
  [0.31, -1.23, 2.66, 1.23, 0.052],
  [1.08, -1.66, 2.96, 1.45, 0.065],
  [7.6, -2.36, 2.73, 3.8, 0.11],
  [8.46, 1.21, 1.72, 3.9, 0.079],
  [8.78, -2.98, 2.43, 3.21, 0.1],
  [9.33, -2.23, 3.42, 2.53, 0.081],
  [9.56, 0.98, 2.49, 2.88, 0.085],
  [9.93, -1.69, 2.14, 1.71, 0.075],
].map((a) => [mesh(weather, shape, nearPink), ...a])

// A filament has one end on a plate socket and the other on a moving shard.
// Its bead follows the same clock as that piece, including on reverse travel.
export function bindFilaments() {
  const mat = fx(
    `
 attribute vec3 pivot;attribute vec4 seed;
 varying vec3 N,P;varying float flow;
 void main(){
 float u=uv.x,k=seed.w,drift=clamp((time-3.)/4.,0.,1.);
 float amt=pow(burst,1.+.26*sin(k*23.));
 vec3 dir=seed.xyz*(.94+.08*drift);dir.y+=.09-.18*drift;
 vec3 side=normalize(cross(dir,vec3(.2,.8,.05)));
 vec3 down=normalize(cross(dir,side));
 float taper=sin(3.14159265*u);
 vec3 path=pivot+amt*(dir*u+.116*taper*(down*sin(u*6.+k*3.+life*1.7)+side*cos(u*8.+life+k)));
 flow=pow(.5+.5*cos(u*12.-life*6.+k*12.),12.);
 float radius=.0045+.006*flow+.008*pow(abs(u*2.-1.),8.);
 vec3 normal0=side*cos(uv.y*6.283185)+down*sin(uv.y*6.283185);
 P=(modelMatrix*vec4(path+normal0*radius*amt,1.)).xyz;
 N=mat3(modelMatrix)*normal0;
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
 }`,
    `
 varying vec3 N,P;varying float flow;
 void main(){
 if(mode==1.||mode==3.||burst<.04)discard;
 vec3 v=normalize(cameraPosition-P);vec3 n=normalize(N);
 float glint=pow(max(0.,dot(reflect(-v,n),sun)),14.);
 gl_FragColor=vec4(vec3(1.,.345,.019)*(.64+1.47*flow+pow(1.-abs(dot(v,n)),2.))+vec3(3.,1.4,.42)*glint,1.);
 }`,
  )
  const filament = grid(40, 5, (u, v) => [u, v, 0])
  let pieces = 0
  const toBind = []
  hero.traverse((o) => {
    if (o.geometry?.attributes.seed) toBind.push(o)
  })
  for (let o of toBind) {
    let { seed, pivot } = o.geometry.attributes
    let pivots = [],
      seeds = []
    for (let i = 0; i < seed.count;) {
      const w = seed.getW(i)
      if (pieces++ % 8 === 1 && Math.hypot(seed.getX(i), seed.getY(i), seed.getZ(i)) > 0.45) {
        seeds.push(seed.getX(i), seed.getY(i), seed.getZ(i), w)
        pivots.push(pivot.getX(i), pivot.getY(i), pivot.getZ(i))
      }
      do {
        i++
      } while (i < seed.count && w === seed.getW(i))
    }
    if (!seeds.length) continue
    let g = filament.clone()
    g.setAttribute('seed', new T.InstancedBufferAttribute(new Float32Array(seeds), 4))
    g.setAttribute('pivot', new T.InstancedBufferAttribute(new Float32Array(pivots), 3))
    let obj = new T.InstancedMesh(g, mat, seeds.length / 4)
    obj.frustumCulled = false
    o.parent.add(obj)
  }
}
