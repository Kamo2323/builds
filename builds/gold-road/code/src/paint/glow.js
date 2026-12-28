// Where the car's own lights are, in the car's axes (metres), and the light they throw on the paint and the dark parts beside them. No shadows: they only reach a few centimetres.
import { Fn, vec3, float, max, abs, clamp, sign, dot, length, normalize, select } from 'three/tsl';
export const BAR = { x: .797, y0: .150, y1: .364, z: 2.345 }, TAIL = { half: .772, y: [.6705, -.08479, -.06552, -.19234], z: [-1.86097, -.24235, .63614, -.37793] };
const poly = c => x => { const q = x * x; return c[0] + q * (c[1] + q * (c[2] + q * c[3])); }; export const tailY = poly(TAIL.y), tailZ = poly(TAIL.z);
const node = (c, q) => q.mul(q.mul(q.mul(c[3]).add(c[2])).add(c[1])).add(c[0]);
const slopeOf = (c, x, q) => q.mul(q.mul(c[3] * 6).add(c[2] * 4)).add(c[1] * 2).mul(x); export const tailAlong = x => { const q = x.mul(x); return normalize(vec3(1, slopeOf(TAIL.y, x, q), slopeOf(TAIL.z, x, q))); };      // the way the tail line runs at x
// p, n: place and normal in the car's axes. xyz: light that arrives there
export const lampLight = (p, n, red, white) => Fn(() => {
  const x = clamp(p.x, -TAIL.half, TAIL.half).toVar(), q = x.mul(x).toVar(), a = vec3(x, node(TAIL.y, q), node(TAIL.z, q).sub(.012)).sub(p).toVar(), r = length(a).toVar(), e = max(dot(n, a.div(r)).add(.25), 0).mul(.012).div(r.add(.012)).mul(max(float(1).sub(r.div(.75)), 0)).toVar();
  const y = clamp(p.y, BAR.y0, BAR.y1), b = vec3(sign(p.x).mul(BAR.x), y, float(BAR.z)).sub(p).toVar(), s = length(b).toVar(), f = max(dot(n, b.div(s)).add(.15), 0).mul(.0062).div(s.add(.0062)).mul(max(float(1).sub(s.div(.3)), 0));
  return vec3(1, .004, .002).mul(e).mul(red).add(vec3(1, .965, .90).mul(f).mul(white));
})();
