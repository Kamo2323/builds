import { effects, bindFilaments } from './fx.js'
import { T, V, sun, scene, U, uniform, s, bell, mix, sin, cos, pi, cl } from './core.js'
import { paints, noise } from './light.js'
import { noiseTex } from './ink.js'
import { world, mirror } from './world.js'
import { hero, pose } from './ronin.js'
export const renderer = new T.WebGLRenderer({
  canvas: document.querySelector('#stage'),
  antialias: false,
  preserveDrawingBuffer: true,
  powerPreference: 'high-performance',
})
export const camera = new T.PerspectiveCamera(36, 16 / 9, 0.06, 110)
const shader = (vs, fs, u = {}, opt = {}) =>
  new T.ShaderMaterial({
    vertexShader: vs,
    fragmentShader: fs,
    uniforms: { ...U, noiseMap: { value: noiseTex }, ...u },
    ...opt,
  })
const sky = new T.Mesh(
  new T.SphereGeometry(88, 40, 28),
  shader(
    `varying vec3 ray;
void main(){ray=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);}`,
    uniform +
      noise +
      `
varying vec3 ray;
void main(){
 vec3 rd=normalize(ray);
 float h=max(.001,rd.y),d=length(rd-sun);
 vec3 c=mix(vec3(.83,.376,.27),vec3(.047,.149,.355),1.-exp(-h*4.4));
 c=mix(c,vec3(.038,.128,.26),smoothstep(.38,1.,h));
 vec2 p=rd.xz/(h+.12);
 float cloud=fb(p*2.7+life*.018)*.76+fb(p*12.)*.24;
 c=mix(c,vec3(1.,.616,.562)*(.63+.84*cloud),smoothstep(.47,.68,cloud)*.68);
 c+=vec3(2.,.84,.29)*exp(-d*4.6)+vec3(2.8,1.25,.36)*exp(-d*13.);
 c+=vec3(9.,6.4,3.8)*(1.-smoothstep(.114,.116,d));
 if(mode>0.)c=mode==3.?mix(vec3(.16,.174,.198),vec3(.024,.031,.048),smoothstep(.0,.66,h)):vec3(.002,.005,.012);
 gl_FragColor=vec4(c*(1.-.926*burst),1.);
}`,
    {},
    { side: T.BackSide, depthWrite: false },
  ),
)
sky.renderOrder = -10
scene.add(sky)
const target = (w = 1, h = 1, z = false) =>
  new T.WebGLRenderTarget(w, h, {
    type: T.HalfFloatType,
    depthBuffer: z,
    depthTexture: z ? new T.DepthTexture(w, h, T.UnsignedIntType) : null,
  })
const shadow = target(2048, 2048, true),
  stage = target(1, 1, true),
  glow = target(),
  wide = target(),
  lightCam = new T.OrthographicCamera(-4, 4, 4, -4, 0.1, 30)
const ortho = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1),
  quad = new T.Mesh(new T.PlaneGeometry(2, 2))
quad.frustumCulled = false
const screen = `varying vec2 uv0;void main(){uv0=uv;gl_Position=vec4(position.xy,0.,1.);}`
const blur = shader(
  screen,
  `varying vec2 uv0;uniform sampler2D img;uniform vec2 delta;uniform float high;
void main(){
 vec3 a=vec3(0.);float w=0.;
 for(int i=-6;i<=6;i++){
 float t=float(i),f=exp(-t*t*.085);
 vec3 c=texture2D(img,uv0+t*delta).rgb;
 if(high>.5)c*=smoothstep(1.05,3.,max(c.r,max(c.b,c.g)));
 a+=c*f;w+=f;
 }gl_FragColor=vec4(a/w,1.);
}`,
  { img: { value: null }, delta: { value: new T.Vector2() }, high: { value: 0 } },
)
const post = shader(
  screen,
  uniform +
    noise +
    `
varying vec2 uv0;
uniform sampler2D img,depthMap,bloom,halo;uniform vec2 pix,sunPos;uniform float focus,seed0,weight;
float z(vec2 uv){return 6.6/(110.-texture2D(depthMap,uv).r*109.94);}
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
vec3 aces(vec3 x){return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){
 vec2 uv=uv0,cc=uv-.5;
 float d=z(uv),rnd=hash(gl_FragCoord.xy+seed0);
 float defocus=min(24.,abs(1.-focus/d)*12.6)*float(mode==0.);
 vec3 col=texture2D(img,uv).rgb;float total=1.,ao=0.;
 vec2 dir=vec2(cos(rnd*6.28),sin(rnd*6.28));
 for(int i=1;i<=18;i++){
 dir=mat2(-.73737,.67549,-.67549,-.73737)*dir;
 float rad=sqrt(float(i)/18.);
 vec2 q=uv+pix*rad*dir*defocus;
 float w=smoothstep(.15,1.6,defocus)*smoothstep(-.24,.0,z(q)-d);
 col+=texture2D(img,q).rgb*w;total+=w;
 float diff=d-z(uv+pix*dir*(2.+rad*24.)*min(1.8,4./d));
 ao+=smoothstep(.009,.058,diff)*(1.-smoothstep(.11,.37,diff));
 }
 col/=total;col*=1.-ao*.039;
 vec2 ca=cc*dot(cc,cc)*.0042;
 col.r+=.29*(texture2D(img,uv+ca).r-texture2D(img,uv).r);
 col.b+=.29*(texture2D(img,uv-ca).b-texture2D(img,uv).b);
 col=max(vec3(0.),col);
 vec3 b=texture2D(bloom,uv).rgb,h=texture2D(halo,uv).rgb;
 col+=b*.225+h*.25;
 if(mode==2.)col+=b*.34+h*.62;
 if(mode==3.)col*=.91-.69*dot(cc,cc);
 if(mode==0.){
 float mist=smoothstep(6.7,14.,d)*(1.-smoothstep(20.,51.,d))*(1.-smoothstep(.15,.83,uv.y));
 float curls=fb(uv*vec2(4.,12.)+life*.047+vec2(sunPos.x*.76,.0));
 col=mix(col,vec3(.44,.55,.88),mist*(.088+.18*curls)*(1.-.81*burst));
 vec2 v=(uv-sunPos);float rays=0.;
 for(int j=0;j<20;j++){
 vec2 q=sunPos+v*(1.-(float(j)+rnd)*.036);
 rays+=smoothstep(.997,1.,texture2D(depthMap,q).r)*exp(-length(q-sunPos)*7.);
 }
 col+=vec3(1.,.61,.3)*rays*.018*(1.-.9*burst);
 float flare=exp(-abs(cc.y-.091)*196.)*exp(-abs(cc.x)*3.);
 col+=vec3(1.75,.93,.29)*flash*(.16+flare*1.41+exp(-length(cc)*7.));
 vec2 axis=sunPos-.5;
 float iris=exp(-abs(length((cc+axis*.91)*vec2(1.78,1.))-.093)*260.);
 float ghost=exp(-length(cc+axis*.56)*22.)+.38*exp(-length(cc+axis*1.3)*21.);
 col+=vec3(.12,.22,.21)*(ghost+.24*iris)*smoothstep(.09,.34,length(axis))*(1.-burst)*(1.-smoothstep(.44,.67,length(axis)));
 col*=1.-1.21*dot(cc,cc);
 col*=1.-.33*exp(-pow(abs(time-1.99)/.219,2.));
 float cool=burst*smoothstep(3.6,12.,d);
 col*=mix(vec3(1.015,.973,1.013),vec3(.42,.644,.978),cool);
 col+=vec3(.0003,.0019,.0062);
 col*=1.-.19*smoothstep(5.,11.,d);
 }
 vec3 rgb=pow(aces(col*.826),vec3(.4545));
 rgb+=(rnd-.5)*.032;
 gl_FragColor=vec4(rgb*weight,1.);
}`,
  {
    img: { value: stage.texture },
    depthMap: { value: stage.depthTexture },
    bloom: { value: glow.texture },
    halo: { value: wide.texture },
    pix: { value: new T.Vector2() },
    sunPos: { value: new T.Vector2() },
    focus: { value: 4 },
    seed0: { value: 0 },
    weight: { value: 1 },
  },
)
let w = 0,
  h = 0
export function size(x, y) {
  if (w === x && h === y) return
  w = x
  h = y
  renderer.setSize(w, h, false)
  camera.aspect = w / h
  camera.updateProjectionMatrix()
  acc.setSize(w, h)
  stage.setSize(w, h)
  glow.setSize(Math.ceil(w / 4), Math.ceil(h / 4))
  wide.setSize(Math.ceil(w / 8), Math.ceil(h / 8))
  post.uniforms.pix.value.set(1 / 1920, 1 / 1080)
}
function pass(m, rt) {
  quad.material = m
  renderer.setRenderTarget(rt)
  renderer.render(quad, ortho)
}
let tmp1 = target(),
  tmp2 = target(),
  acc = target()
function blurPass(input, out, width, high) {
  let tmp = high ? tmp1 : tmp2
  tmp.setSize(out.width, out.height)
  let p = blur.uniforms
  p.img.value = input.texture
  p.delta.value.set(width / w, 0)
  p.high.value = high
  pass(blur, tmp)
  p.img.value = tmp.texture
  p.delta.value.set(0, width / h)
  p.high.value = 0
  pass(blur, out)
}
import { paths, shot } from './direct.js'
export { shot }
paths()
bindFilaments()
const copy = shader(
  screen,
  `varying vec2 uv0;uniform sampler2D img;void main(){gl_FragColor=texture2D(img,uv0);}`,
  { img: { value: acc.texture } },
)
let lastMode = -1
export function frame(
  t,
  poseCam = shot(t),
  mode = 0,
  jitter = [0, 0],
  custom = null,
  index = 0,
  samples = 1,
) {
  let [theta, dist, y, cy] = poseCam
  let a = bell(2.065, 0.053, t),
    p = bell(7.55, 0.19, t)
  let life = t - 0.945 * Math.max(0, Math.min(t - 2.37, 4.52))
  let burst = (1 - Math.pow(1 - s(2.347, 3.794, t), 2.71)) * (1 - s(6.56, 7.57, t) ** 2.36)
  let heat = 0.13 + 0.115 * sin(life * 5) + 0.46 * s(1.62, 2, t) + p * 1.7 + 0.3 * s(7.39, 7.67, t)
  let wind = 0.15 + 0.82 * s(1.6, 2.23, t) - 0.68 * s(7.18, 7.72, t) + bell(9.14, 0.86, t)
  const values = {
    life,
    time: t,
    burst,
    heat,
    ignite: s(9.57, 9.91, t),
    flash: a * 0.087 + p * 0.312 + 0.145 * bell(2.422, 0.057, t) + bell(9.95, 0.19, t) * 0.34,
    mode,
    gust: wind,
    ...custom,
  }
  for (let k in values) if (U[k]) U[k].value = values[k]
  pose(t, values.life, values.gust)
  effects(t, values.burst, mode)
  if (mode !== lastMode) {
    for (let m of paints) m.wireframe = false
    lastMode = mode
  }
  if (!poseCam.free) {
    camera.position.set(sin(theta) * dist, cy, cos(theta) * dist)
    camera.lookAt(
      0.051 * bell(1.27, 0.45, t) -
        0.248 * bell(2.19, 0.47, t) -
        0.169 * bell(5, 2, t) +
        (0.042 * a + 0.018 * p) * sin(t * 113),
      y + 0.031 * a * cos(t * 139),
      0,
    )
    camera.rotateZ(-0.045 * sin(pi * s(1.55, 2.63, t)) - 0.047 * sin(pi * s(2.63, 7.4, t)))
  }
  camera.setViewOffset(w, h, jitter[0], jitter[1], w, h)
  camera.aspect = custom?.aspect || w / h
  camera.updateProjectionMatrix()
  camera.updateMatrixWorld()
  post.uniforms.focus.value = custom?.focus || camera.position.distanceTo(V(0, y, 0.27))
  post.uniforms.seed0.value = (Math.floor(t * 60) + index * 17) % 97
  let pos = sun.clone().multiplyScalar(44).add(camera.position).project(camera)
  post.uniforms.sunPos.value.set(0.5 + 0.5 * pos.x, 0.5 + 0.5 * pos.y)
  lightCam.position.copy(sun).multiplyScalar(11)
  lightCam.position.y += 1.84
  lightCam.lookAt(0, 1.84, 0)
  lightCam.updateMatrixWorld()
  U.shadowMat.value.multiplyMatrices(lightCam.projectionMatrix, lightCam.matrixWorldInverse)
  U.shadeMap.value = null
  renderer.setRenderTarget(shadow)
  renderer.render(hero, lightCam)
  U.shadeMap.value = shadow.depthTexture
  world.visible = mode === 0
  if (world.visible) mirror(renderer, camera)
  renderer.setRenderTarget(stage)
  renderer.render(scene, camera)
  blurPass(stage, glow, 3, 1)
  blurPass(glow, wide, 10, 0)
  post.uniforms.weight.value = 1 / samples
  if (samples === 1) {
    pass(post, null)
    return
  }
  post.transparent = true
  post.blending = T.AdditiveBlending
  post.depthTest = false
  renderer.autoClear = index === 0
  pass(post, acc)
  renderer.autoClear = true
  if (index === samples - 1) pass(copy, null)
}
