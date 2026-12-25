import {
  T,
  V,
  group,
  mesh,
  plane,
  shader,
  random,
  sin,
  cos,
  min,
  max,
  smooth,
  pulse,
  hits,
  strokes,
  billboard,
  distance,
  gates,
  PI,
  abs,
  sat,
  pow,
  exp,
  mix,
  state,
} from './common.js'

// Use per-instance seeds so a seek always returns the same drops, wings and petals.
function motes(parent, u, count, type) {
  const rng = random(187 + type)
  const geo = new T.InstancedBufferGeometry()
  geo.index = plane.index
  geo.attributes = Object.assign({}, plane.attributes)
  const attrs = Float32Array.from({ length: count * 4 }, rng)
  geo.setAttribute('seed', new T.InstancedBufferAttribute(attrs, 4))
  geo.instanceCount = count
  const vs = `
 attribute vec4 seed;
 varying vec2 v;
 varying vec4 dye;
 void main(){
   vec4 h=seed;
   v=uv*2.-1.;
   vec3 p;
   vec2 offset=position.xy;
   float z=0.;
   #if KIND==0
    z=mod(h.w*17.-d,17.);
    p=vec3(16.*h.x-8.-.48*fract(h.y-1.6*t),6.*fract(h.y-1.6*t),-z);
    offset*=vec2(.0023+.0037*h.z,.061+.112*h.x);
    offset.x+=.145*offset.y;
    dye=vec4(.76,.92,.99,(.18+.32*h.z)*(1.-smoothstep(3.84,4.87,t))*smoothstep(.2,1.9,z));
   #elif KIND==1
    float r=h.y*6.2832;
    float birth=4.5+5.25*h.w;
    float elapsed=t-birth;
    float y=max(.021,-elapsed*(.62+.54*h.y));
    float size=.024+.046*h.z;
    z=gates.x+24.*h.x-d+min(elapsed,0.)*.29;
    p=vec3(16.*h.y-8.+.54*sin(3.*t+r+h.z*5.)*sat(y*1.6)+elapsed*.29,y+.028*sat(y)*cos(8.*t+r),-z);
    float theta=t*(1.56+4.23*h.x)+r;
    offset=mat2(cos(theta),sin(theta),-sin(theta),cos(theta))*offset;
    offset*=size*vec2(.69+.26*sin(t*4.+r),mix(.2,.76+.34*cos(t*5.+r),sat(y*11.)));
    dye=vec4(mix(vec3(.99,.52,.65),vec3(1.,.958,.967),h.x*.53+h.z*.52),smoothstep(4.36,5.08,t)*(1.-smoothstep(9.,9.67,t))*smoothstep(.14,.37,z));
   #elif KIND==2
    z=mod(h.w*12.-d,12.);
    float k=t*(1.57+h.z);
    p=vec3(11.*h.x-5.5+.32*sin(k),.36+3.46*h.y+.29*cos(k*1.86),-z);
    offset*=vec2(.038,.013+.032*abs(sin(t*37.+h.x*89.)));
    dye=vec4(.96,.75,.32,smoothstep(1.35,2.25,t)*(1.-smoothstep(4.3,4.87,t))*.81);
   #elif KIND==4
    float age=fract(h.x*3.+t*(.86+.44*h.z));
    float lifetime=age*.738;
    float hang=mix(.0,.034,smoothstep(.04,.31,age));
    z=gates.x-10.57+h.w*1.11-d;
    p=vec3(-1.37+h.y*2.35,1.923-.31*h.z-hang-4.9*max(0.,lifetime-.15)*max(0.,lifetime-.15),-z);
    offset*=vec2(.008+.006*h.z,.018+.097*age*age);
    dye=vec4(.74,.87,.96,.59*smoothstep(.02,.18,age)*smoothstep(.42,1.56,z));
   #else
    float side=sign(h.x-.5);
    float life=fract(h.z+t*(1.4+.73*h.y));
    float energy=sat(.09+rapid*.8+.39*abs(hit)+fall*.75+.4*crash);
    float a=sin(life*3.14159);
    float power=pow(h.y,2.);
    z=2.44-life*(2.99+1.6*h.w)+.13*sin(h.z*103.);
    p=vec3(eye.x+side*(.053+.99*life+life*1.88*abs(h.x-.5)),.01+energy*a*(.104+1.38*power),-z);
    p.y+=crash*(1.2*power-.32);
    offset*=vec2(.002+.012*h.w*h.w,.003+.019*h.w*h.w)*(.39+energy*.82);
    offset.x+=side*offset.y*(life-.5)*2.;
    dye=vec4(.865,.96,1.,smoothstep(.008,.58,energy)*a*.83*(1.-air*.75+crash*.71)*smoothstep(.04,.38,z));
   #endif
   vec4 mv=viewMatrix*vec4(p,1.);
   mv.xy+=offset;
   gl_Position=projectionMatrix*mv;
 }`
  const fs = `
 varying vec2 v;
 varying vec4 dye;
 void main(){
   vec2 q=v;
   #if KIND==1
    q.x*=1.+.21*q.y;
    q.y+=.23*exp(-q.x*q.x*15.);
   #endif
   float r=length(q);
   float a=1.-smoothstep(.65,1.,r);
   #if KIND==3
    a*=.42+.26*smoothstep(.5,.91,r)+.53*exp(-dot(q-.31,q-.31)*14.);
   #elif KIND==2
    a*=smoothstep(.11,.41,abs(v.x));
   #endif
   gl_FragColor=vec4(dye.rgb,dye.a*a);
 }`
  const p = mesh(
    parent,
    geo,
    shader(u, vs, fs, {
      defines: { KIND: type },
      transparent: true,
      depthWrite: false,
      forceSinglePass: true,
    }),
  )
  p.frustumCulled = false
  p.renderOrder = 10 + type
  return p
}

export function particleSystem(parent, u, tex) {
  const rain = motes(parent, u, 8200, 0),
    petals = motes(parent, u, 2870, 1),
    bugs = motes(parent, u, 110, 2),
    spritz = motes(parent, u, 1830, 3)
  const drips = motes(parent, u, 73, 4)
  const rng = random(350),
    bursts = [],
    sheet = []
  function spray() {
    let p = billboard(parent, tex.spray, 1, 1, 0, 0, 0, 1, 0.85, 0.012)
    p.material.forceSinglePass = true
    p.renderOrder = 6
    return p
  }
  for (let [a, m] of hits)
    for (let j = 0; j < 7; j++) {
      let e = state(a)
      bursts.push({
        a: a + rng() * 0.16 - 0.086,
        m,
        side: j % 2 ? 1 : -1,
        r: rng(),
        k: rng(),
        h: rng(),
        j,
        x: e.x,
        z: distance(a),
        object: spray(),
      })
    }
  for (let [a, side, l] of strokes)
    for (let j = 0; j < 3; j++) {
      let at = a + l * (j === 0 ? 0.12 : 0.42) + 0.026 * j
      bursts.push({
        a: at,
        m: 0.42,
        side,
        r: rng(),
        k: rng(),
        h: rng(),
        j: 2,
        x: state(at).x,
        z: distance(at),
        object: spray(),
        oar: true,
      })
    }
  for (let i = 0; i < 53; i++) sheet.push({ i, r: rng(), h: rng(), k: rng(), object: spray() })
  return (s) => {
    const { t, d, air, crash, fall } = s
    drips.visible = t > 1.63 && t < 3.36
    rain.visible = t < 4.88
    petals.visible = t > 4.36 && t < 9.68
    bugs.visible = t > 1.3 && t < 4.9
    for (let { a, m, r, k, h, side, j, x, z, object: p, oar } of bursts) {
      const duration = 0.48 + k * 0.28,
        age = t - a,
        q = age / duration
      p.visible = q > 0 && q < 1
      if (!p.visible) continue
      let size = (0.26 + q * 1.1) * (0.87 + 1.35 * h) * m
      let lift = sin(q * PI)
      p.position.set(
        x + side * (oar ? 0.79 : 0.17 + 0.31 * r + 0.32 * q),
        -0.06 + lift * m * (0.18 + 0.53 * k),
        oar ? -0.92 + age * 2.7 : -2.5 + 0.47 * r + (d - z) * 0.61,
      )
      p.scale.set(side * size, size * (0.38 + 0.48 * r), 1)
      p.rotation.z = side * (0.06 + r * 0.72 - q * 0.65)
      p.material.opacity = lift * (0.52 + 0.46 * r) * (1 - air * 0.77 + crash * 0.66)
    }
    for (let { i, r, h, k, object: p } of sheet) {
      const side = i % 2 ? -1 : 1,
        edge = gates[3] - d
      const age = (r + t * (0.92 + 0.83 * h)) % 1
      p.visible = t > 14.12 && t < 17.93
      if (!p.visible) continue
      const far = i < 27
      let size = far ? 1.86 + 1.92 * h : 1.75 + 2.56 * h
      let x = far ? (k - 0.5) * 19 : side * (2.28 + 1.53 * k - 2.69 * crash)
      let y = far ? -0.36 + age * (0.49 + h * 0.57) : -1.42 + 0.86 * k + 0.69 * age + 1.78 * crash
      let z = far ? -edge - 0.42 + age * 1.5 : -1.36 - h * 3.81
      p.position.set(x, y, z)
      p.scale.set(size * side * (0.61 + age * 0.85), size * (0.35 + 0.42 * age), 1)
      p.rotation.z = (r - 0.5) * 1.58 + age * 0.33
      p.material.opacity = sin(PI * age) * 0.78 * (far ? fall * (1 - air) : air * (0.54 + crash * 0.52))
    }
  }
}
