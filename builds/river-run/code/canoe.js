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
  shader,
  worldVS,
  sqrt,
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
} from './common.js'

function finish(u, color, type = 0, gloss = 0.5) {
  const c = new T.Color().setHex(color, T.LinearSRGBColorSpace)
  const fs = `
 varying vec3 wp,N;
 varying vec2 st;
 uniform vec3 paint;
 uniform float shine;
 uniform sampler2D jungle,canal,spring,valley;
 void main(){
   vec3 norm=normalize(N);
   vec3 V=normalize(eye-wp);
   if(dot(norm,V)<0.)norm=-norm;
   float blossom=smoothstep(4.5,5.,t)*(1.-smoothstep(9.25,9.98,t));
   float city=smoothstep(9.22,9.92,t);
   float dusk=smoothstep(13.71,14.23,t);
   float sunX=.55-1.23*blossom-.16*city-1.11*dusk;
   vec3 L=normalize(vec3(sunX,.56,-.88));
   float lit=1.-.78*max(bell((d-wp.z-gates.y)/2.1),bell((d-wp.z-gates.z)/2.3))-.49*bell((d-wp.z-gates.x)*.53);
   vec3 col=paint;
   float ao=1.,spec=shine;
   vec2 wood=st*vec2(4.3,.44);
   float grain=fb(wood+vec2(fb(wood*.23)*.26,0.));
   float grain2=fb(wood*vec2(7.5,1.8)+grain*.37);
   #if TYPE==1 || TYPE==2 || TYPE==5
    col*=.56+.51*grain+.39*grain2;
    col*=1.-.21*bell((grain2-.39)*22.);
    #if TYPE==1
     float str=st.x*27.;
     col*=.81+.28*hash(vec2(floor(str),1.));
     col*=1.-.59*pow(abs(fract(str)*2.-1.),21.);
     ao=.43+.53*smoothstep(-.12,.21,wp.y);
     ao*=1.-.3*bell((wp.z+1.12)*10.);
    #endif
    #if TYPE==5
     col=mix(col,vec3(.95,.69,.34),1.-smoothstep(.028,.035,abs(st.x-.5)));
     col*=.87+.13*smoothstep(.03,.16,min(st.x,1.-st.x));
    #endif
   #elif TYPE==3
     float f=fb(st*vec2(9.,6.));col*=.67+f*.56;
     col*=.83+.17*sin(st.x*304.)*sin(st.y*196.);
     spec*=.25+f;
   #elif TYPE==4
     col*=.75+.47*fb(st*3.4);
     col*=.82+.18*cos((st.x*75.+st.y*3.)*6.283);
   #endif
   vec2 g=st*vec2(49.,85.);
   vec2 cell=floor(g);
   float h=hash(cell);
   vec2 dr=fract(g)-vec2(.26+.48*h,.25+.5*hash(cell+7.));
   float wet=smoothstep(.176,.119,length(dr)) * step(.67,h);
   norm=normalize(norm+wet*vec3(dr.x,.02,dr.y)*2.8);
   float specular=pow(max(0.,dot(norm,normalize(L+V))),80.);
   vec3 R=reflect(-V,norm);
   vec2 uv=vec2(.5,.4)+.48*R.xy;
   vec3 env=texture2D(jungle,uv,2.).rgb;
   env=mix(env,texture2D(spring,uv,2.).rgb,blossom);
   env=mix(env,texture2D(canal,uv,2.).rgb,city);
   env=mix(env,texture2D(valley,uv,2.).rgb,dusk);
   float ndl=max(0.,dot(L,norm));
   float fres=pow(1.-sat(dot(norm,V)),3.);
   vec3 direct=mix(vec3(1.,.98,.86),vec3(1.,.66,.35),city);
   vec3 ambient=mix(vec3(.48,.62,.7),vec3(.79,.71,.76),blossom);
   vec3 result=col*ao*(ambient*(.53+.25*norm.y)+direct*(ndl*.82+.13));
   result+=spec*(.08+.54*fres)*env*ao+.05*wet;
   result+=direct*(specular*spec*1.35+wet*pow(max(0.,dot(norm,normalize(L+V))),15.));
   result=mix(result*vec3(.3,.4,.52)+vec3(.012,.036,.04),result,lit);
   gl_FragColor=vec4(result,1.);
 }`
  return shader({ ...u, paint: { value: c }, shine: { value: gloss } }, worldVS, fs, {
    defines: { TYPE: type },
  })
}
export function canoe(parent, u) {
  const craft = group(parent),
    body = group(craft),
    paddler = group(craft)
  const hull = finish(u, 0xbf6032, 1, 0.6),
    rim = finish(u, 0x552812, 2, 0.8),
    oak = finish(u, 0xe29b52, 2, 0.55),
    deck = finish(u, 0xc96a32, 5, 0.9)
  const brass = finish(u, 0xe5a44a, 0, 1.3),
    black = finish(u, 0x111f22, 0, 0.7),
    rope = finish(u, 0xc99962, 4, 0.34),
    teal = finish(u, 0x086061, 2, 0.85)
  const zmax = 2.43,
    width = (v) => 0.453 * (1 - v ** 1.77) + 0.013,
    rail = (v) => 0.216 + 0.228 * v ** 3.8
  function shape(f, v) {
    const k = f * PI - PI / 2
    return [sin(k) * width(v), rail(v) - (0.35 - 0.15 * v * v) * cos(k) ** 0.67, -zmax * v]
  }
  surface(body, hull, 120, 56, shape)
  surface(body, hull, 80, 7, (f, v) => {
    let [x, y, z] = shape(f, 0)
    return [x, y, 0.89 * (1 - v)]
  })
  for (let side of [-1, 1])
    tube(
      body,
      [
        [0.466 * side, 0.216, 0.96],
        [0.466 * side, 0.216, 0.05],
        [0.466 * side, 0.216, 0],
      ],
      0.021,
      oak,
    )
  solid(body, boxGeo, rim, [0, 0.1, 0.23], [0.84, 0.045, 0.36])
  for (let i = 1; i < 14; i++) {
    let v = 0.053 + i * 0.06
    surface(body, rim, 48, 3, (f, g) => {
      let [x, y, z] = shape(f, v + 0.012 * g)
      return [x * 0.968, y + 0.012, z]
    })
    if (i % 2 === 1)
      for (let s of [-1, 1])
        solid(
          body,
          sphereGeo,
          brass,
          [s * (width(v) - 0.018), rail(v) + 0.012, -v * zmax],
          [0.007, 0.004, 0.007],
        )
  }
  for (let s of [-1, 1]) {
    const line = (amount, y) =>
      Array.from({ length: 31 }, (_, i) => [s * (width(i / 30) + amount), rail(i / 30) + y, (-zmax * i) / 30])
    tube(body, line(0.003, -0.012), 0.027, teal, 64, 12)
    tube(body, line(-0.015, 0.002), 0.016, oak, 64, 10)
    tube(body, line(0.018, 0.006), 0.008, brass, 64)
    tube(body, line(-0.017, -0.015), 0.013, rim, 64)
  }
  for (let v of [0.45, 0.71]) {
    const length = width(v)
    surface(body, oak, 24, 16, (a, b) => {
      let k = PI * 2 * b,
        w = 0.033 + 0.035 * (2 * a - 1) ** 6
      return [
        (2 * a - 1) * length,
        rail(v) - 0.024 + 0.021 * cos(k) + 0.016 * sin(a * PI),
        -v * zmax + w * sin(k),
      ]
    })
    for (let s of [-1, 1])
      for (let i = 0; i < 5; i++) {
        let x = s * (length - 0.044 - 0.008 * i)
        tube(
          body,
          Array.from({ length: 16 }, (_, j) => [
            x,
            rail(v) - 0.017 + 0.026 * sin((PI * j) / 8),
            -v * zmax + 0.053 * cos((PI * j) / 8),
          ]),
          0.0042,
          rope,
          18,
          6,
          true,
        )
      }
  }
  surface(body, deck, 32, 28, (f, g) => {
    let v = 0.715 + 0.285 * g
    return [(2 * f - 1) * width(v), rail(v) + 0.013 + 0.018 * sin(PI * f), -v * zmax]
  })
  for (let s of [-1, 1])
    tube(
      body,
      [
        [0.025 * s, 0.443, -2.416],
        [0.088 * s, 0.364, -2.182],
        [0.196 * s, 0.291, -1.77],
      ],
      0.007,
      rim,
    )
  tube(
    body,
    [
      [0, 0.346, -1.96],
      [0, 0.406, -2.18],
      [0, 0.439, -2.305],
      [0, 0.457, -2.418],
      [0, 0.398, -2.451],
      [0, 0.235, -2.444],
    ],
    0.013,
    brass,
  )
  for (let i = 0; i < 6; i++) {
    const r = 0.052 + 0.008 * i
    const pts = Array.from({ length: 32 }, (_, j) => {
      let k = (j * PI) / 16
      return [
        r * sin(k) + 0.014,
        0.344 + 0.025 * cos(k) + 0.004 * i + 0.006 * sin(2 * k),
        -1.914 - 0.127 * cos(k),
      ]
    })
    tube(body, pts, 0.0075, rope, 52, 7, true)
  }
  tube(
    body,
    [
      [0.06, 0.354, -1.926],
      [0.01, 0.385, -1.857],
      [-0.045, 0.356, -1.802],
      [-0.119, 0.292, -1.731],
      [-0.09, 0.064, -1.59],
      [0.04, -0.054, -1.37],
      [-0.13, -0.091, -1.19],
    ],
    0.009,
    rope,
    48,
  )
  const jacket = finish(u, 0xe75516, 3, 0.26),
    cuff = finish(u, 0x222f3a, 3, 0.24),
    glove = finish(u, 0x384148, 3, 0.48),
    patch = finish(u, 0x141d23, 3, 0.25),
    gold = finish(u, 0xffb33b, 3, 0.43)
  const oar = group(paddler)
  tube(
    oar,
    [
      [-1.09, 0, 0],
      [0, 0, 0],
      [1.09, 0, 0],
    ],
    0.0185,
    black,
    4,
    24,
  )
  const arms = []
  for (let side of [-1, 1]) {
    const hand = group(oar, 0.355 * side, 0, 0)
    hand.scale.x = side
    const blob = (mat, pos, sc) => solid(hand, sphereGeo, mat, pos, sc)
    blob(glove, [0, 0.004, 0.027], [0.065, 0.052, 0.045])
    blob(patch, [0.001, 0.018, 0.052], [0.051, 0.032, 0.023]).rotation.y = 0.14
    for (let i = 0; i < 4; i++) {
      let x = -0.039 + 0.0255 * i,
        h = 0.041 - i * 0.0024
      tube(
        hand,
        [
          [x, 0.019, 0.042],
          [x, h, 0.024],
          [x + 0.003, h, -0.009],
          [x + 0.004, 0.024, -0.033],
          [x + 0.006, -0.003, -0.032],
          [x + 0.003, -0.018, -0.015],
        ],
        0.0143,
        glove,
        16,
        10,
      )
      blob(patch, [x, h + 0.01, 0.013], [0.012, 0.006, 0.018])
    }
    tube(
      hand,
      [
        [-0.03, -0.014, 0.046],
        [-0.059, -0.029, 0.026],
        [-0.066, -0.03, -0.002],
        [-0.063, -0.011, -0.019],
        [-0.052, 0.008, -0.018],
      ],
      0.019,
      glove,
      18,
      10,
    )
    tube(
      hand,
      [
        [-0.042, 0.043, 0.039],
        [-0.01, 0.047, 0.05],
        [0.033, 0.043, 0.048],
      ],
      0.002,
      gold,
    )
    for (let i = 0; i < 4; i++)
      tube(
        oar,
        [
          [side * (0.455 + i * 0.016), 0, 0],
          [side * (0.46 + i * 0.016), 0, 0],
        ],
        0.0196,
        i === 0 ? gold : brass,
        2,
        20,
      )
    surface(oar, teal, 24, 42, (a, b) => {
      let theta = 2 * PI * a,
        w = 0.016 + 0.104 * smooth(0.0, 0.68, b) * sqrt(1 - 0.99 * b ** 16)
      return [side * (0.82 + 0.475 * b), w * cos(theta), (0.016 - 0.011 * b) * sin(theta) + 0.048 * b * b]
    })
    const arm = group(paddler)
    const part = (material, a, b, r0, r1, fold = 0) => {
      surface(arm, material, 36, 35, (f, v) => {
        let k = 2 * PI * f,
          h = mix(a, b, v)
        let r =
          mix(r0, r1, v) *
          (1 +
            fold *
              (0.051 * sin(54 * v + 3 * cos(k * 2 + v * 5)) +
                0.062 * sin(27 * v + sin(k * 3)) +
                0.028 * cos(13 * k + v * 7)))
        return [r * cos(k), h, r * sin(k)]
      })
    }
    part(cuff, 0.0, 0.222, 0.043, 0.051)
    part(patch, 0.086, 0.167, 0.056, 0.057)
    part(gold, 0.163, 0.181, 0.057, 0.058)
    part(jacket, 0.226, 1.61, 0.068, 0.117, 1)
    part(cuff, 0.18, 0.249, 0.059, 0.083, 0.15)
    part(gold, 0.268, 0.281, 0.084, 0.085, 0.24)
    arms.push({ side, arm, hand })
  }
  return (s) => {
    let { x, bob, bank, tilt, t, air, flinch, crash, rapid } = s
    craft.position.set(x, bob - 0.055 * air - 0.08 * crash, 0.06 * air)
    craft.rotation.set(tilt, 0.029 * sin(2.4 * t) + 0.024 * s.rock, bank - 0.45 * crash, 'YXZ')
    let angle = 0,
      lift = 0,
      reach = 0,
      plunge = 0,
      yaw = 0
    for (let [a, side, l] of strokes) {
      let p = (t - a) / l
      if (p < -0.26 || p > 1) continue
      let drive = smooth(-0.21, 0.13, p) * (1 - smooth(0.34, 0.81, p))
      angle += side * (0.87 * drive - 0.045 * pulse(p, 0.9, 0.13))
      lift += 0.19 * drive + 0.12 * pulse(p, 0.61, 0.2)
      reach += 0.121 * pulse(p, 0.03, 0.22) - 0.148 * pulse(p, 0.47, 0.23)
      yaw += side * (0.45 * pulse(p, 0.015, 0.235) - 0.47 * pulse(p, 0.49, 0.21))
      plunge += drive
    }
    oar.position.set(
      0.033 * sin(6 * t),
      0.34 + lift + 0.043 * rapid + 0.17 * flinch + 0.13 * air - 0.19 * crash,
      -0.486 - reach - 0.055 * rapid,
    )
    oar.rotation.set(
      0.16 * sin(5 * t),
      yaw,
      -angle + 0.08 * sin(4 * t) + 0.23 * flinch + 0.56 * air * sin(5 * t),
      'YZX',
    )
    oar.updateMatrix()
    for (let { side, arm, hand } of arms) {
      const start = V(0.37 * side, -0.012, 0.036).applyMatrix4(oar.matrix)
      const end = V(0.39 * side, 0.206, 0.208)
      arm.position.copy(start)
      arm.quaternion.setFromUnitVectors(V(0, 1, 0), end.clone().sub(start).normalize())
      arm.scale.y = start.distanceTo(end)
    }
    const point = V(angle > 0 ? 1.12 : -1.12, 0, 0).applyMatrix4(oar.matrix)
    u.paddle.value.set(point.x + x, sat(-point.y * 6), point.z)
    // Clip the water in the local space of the rolling hull.
    craft.updateMatrix()
    u.inverseCraft.value.copy(craft.matrix).invert()
    u.boatX.value = x
  }
}
