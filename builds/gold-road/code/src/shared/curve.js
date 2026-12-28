// The agreed colour curve (research/light-air.md G, step 25): hue never shifts, brights pale gently in OKLab. Input linear light, output linear screen colour.
import { Fn, vec3, vec4, float, mat3, max, min, exp, log2, pow, mix, clamp, cbrt } from 'three/tsl';
const toLMS = c => vec3(c.dot(vec3(.4122214708, .5363325363, .0514459929)), c.dot(vec3(.2119034982, .6806995451, .1073969566)), c.dot(vec3(.0883024619, .2817188376, .6299787005)));
export const toLab = Fn(([c]) => { const l = pow(max(toLMS(c), 0), vec3(1 / 3)).toVar(); return vec3(l.dot(vec3(.2104542553, .793617785, -.0040720468)), l.dot(vec3(1.9779984951, -2.428592205, .4505937099)), l.dot(vec3(.0259040371, .7827717662, -.808675766))); });
export const toRGB = Fn(([o]) => { const l = vec3(o.dot(vec3(1, .3963377774, .2158037573)), o.dot(vec3(1, -.1055613458, -.0638541728)), o.dot(vec3(1, -.0894841775, -1.291485548))).toVar(), c = l.mul(l).mul(l).toVar(); return vec3(c.dot(vec3(4.0767416621, -3.3077115913, .2309699292)), c.dot(vec3(-1.2684380046, 2.6097574011, -.3413193965)), c.dot(vec3(-.0041960863, -.7034186147, 1.707614701))); });
export const goldRoadCurve = Fn(([color, exposure]) => {
  const c = max(color.mul(exposure), 0).toVar(), p = max(c.r, max(c.g, max(c.b, 1e-6))).toVar(), t = p.mul(p).div(p.add(.012)).toVar();
  const m = t.lessThan(.6).select(t, float(1).sub(exp(t.sub(.6).div(-.4)).mul(.4))).toVar(), lab = toLab(c.mul(m.div(p))).toVar();
  const w = float(1).sub(exp(pow(max(log2(p), 0), 1.5).mul(-.16))).toVar(), L = mix(lab.x, float(1), w).toVar(), ab = lab.yz.mul(w.oneMinus()).toVar(), grey = L.mul(L).mul(L).toVar(), rgb = toRGB(vec3(L, ab)).toVar();
  const hi = max(rgb.r, max(rgb.g, rgb.b)).toVar(), lo = min(rgb.r, min(rgb.g, rgb.b)).toVar(), k = min(float(1), min(grey.oneMinus().div(max(hi.sub(grey), 1e-5)), grey.div(max(grey.sub(lo), 1e-5)))).toVar();   // shrink towards grey until it fits the screen
  return clamp(mix(vec3(grey), rgb, clamp(k, 0, 1)), 0, 1);
});
