// The start line: a bright blue line on the road, a thin curtain of light over it, START above. One shape, one drawing. It shines by itself, no light of the game falls on it.
import * as THREE from 'three/webgpu'; import { Fn, attribute, float, vec2, vec3, vec4, uniform, texture, smoothstep, abs, exp, fract, sin, mix, select, frontFacing, max } from 'three/tsl'; import { setReactive } from '../shared/material.js';
const HIGH = 1.25, WORD = [2.6, .62, 1.62];                                          // metres: height of the curtain; START: width, height, how far its foot is over the road
const fall = (from, to, x) => smoothstep(to, from, x).oneMinus();                   // 1 below `to`, 0 above `from`. A smoothstep with its edges the wrong way round is not defined, and his M2 has punished that kind of thing before
function word() { const c = document.createElement('canvas'); c.width = 1024; c.height = 244; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 244); g.fillStyle = '#fff'; g.font = '600 200px Jost, "Segoe UI", system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.letterSpacing = '34px'; g.fillText('START', 529, 130); const t = new THREE.CanvasTexture(c); t.anisotropy = 4; t.name = 'start word'; return t; }
export class Gate {
  // o: the loop at the line, { p, t, r, u, w }
  constructor(o) {
    this.on = uniform(0); this.hit = uniform(9); this.at = uniform(0); this.now = uniform(0); this.shine = uniform(3); const half = o.w / 2 - .12, P = [], Q = [], I = [], { p, r, t } = o, up = o.u || [0, 1, 0];
    const quad = (kind, place, u0, u1, v0, v1) => { const b = P.length / 3; for (const [u, v] of [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]) { P.push(...place(u, v)); Q.push(u, v, kind); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); }, on = (a, h, f) => [0, 1, 2].map(k => p[k] + r[k] * a + up[k] * h + t[k] * f);
    quad(0, (u, v) => on(u, .022, v), -half, half, -1.5, 1.5); quad(1, (u, v) => { const q = on(u, .02, 0); q[1] += v; return q; }, -half, half, 0, HIGH); const [w, h, foot] = WORD; quad(2, (u, v) => { const q = on(u * w / 2, 0, 0); q[1] += foot + v * h; return q; }, -1, 1, 0, 1);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('gate', new THREE.Float32BufferAttribute(Q, 3)); g.setIndex(I); const m = this.material = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor });
    m.toneMapped = false; m.fog = false; m.name = 'start line'; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -4; const q = attribute('gate', 'vec3').toVarying('gateAt'), letters = word(), T = this.now;
    m.colorNode = Fn(() => {
      const u = q.x, v = q.y, k = q.z, floor_ = fall(.6, .4, k), sign_ = smoothstep(1.4, 1.6, k), air = float(1).sub(floor_).sub(sign_), end = fall(half, half - .25, abs(u));
      const age = this.hit, flash = exp(age.mul(-2.6)), ring = exp(abs(abs(u.sub(this.at)).sub(age.mul(9))).mul(-2.2)).mul(exp(age.mul(-2.2)));      // the crossing: all of it bright at once, and a wave that runs to both sides from where the car went through
      // on the road: the line itself, a soft shine beside it
      const line = fall(.075, .045, abs(v)), glow = exp(v.mul(v).mul(-5)).mul(.34).add(exp(abs(v).mul(-3.2)).mul(.12)).mul(fall(1.5, 1.1, abs(v)));
      // the curtain: strong at the foot, thin threads that stand, a slow shimmer upwards, a fine upper edge
      const y = v.div(HIGH), thread = smoothstep(.42, .5, abs(fract(u.mul(5.5)).sub(.5))).mul(.55), wave = sin(v.mul(17).sub(T.mul(3.1)).add(sin(u.mul(1.7).add(T.mul(.8))).mul(1.4))).mul(.5).add(.5), body = y.oneMinus().max(0).pow(1.7).mul(.62).add(.09).mul(thread.add(.62)).mul(wave.mul(.34).add(.76)).add(fall(.035, .01, abs(v.sub(HIGH - .03))).mul(.55)).add(fall(.05, 0, v).mul(1.4));
      const turned = select(frontFacing, u, u.negate()), l = texture(letters, vec2(turned.mul(.5).add(.5), v)).r, halo = exp(max(abs(turned).sub(.78), 0).mul(-9)).mul(exp(abs(v.sub(.5)).mul(-5.5))).mul(.16);
      const light = floor_.mul(line.mul(2.4).add(glow)).mul(end).add(air.mul(body).mul(end)).add(sign_.mul(l.mul(1.9).add(halo.mul(smoothstep(0, .12, v)).mul(fall(1, .88, v)).mul(fall(1, .9, abs(turned)))))).toVar(), white = floor_.mul(line).mul(.45).add(sign_.mul(l).mul(.5)).add(flash.mul(.3)).add(ring.mul(.4)).min(.9);
      const c = mix(vec3(.05, .34, 1), vec3(.62, .85, 1), white), s = light.mul(flash.mul(1.1).add(ring.mul(1.5)).add(1)).mul(this.on), a = floor_.mul(line.mul(.8).add(glow.mul(.55))).mul(end).add(air.mul(body).mul(.42).mul(end)).add(sign_.mul(l).mul(.75)).mul(this.on).min(.92);
      return vec4(c.mul(s).mul(this.shine), a); })(); setReactive(m, float(.7).mul(this.on));
    const o3 = this.mesh = new THREE.Mesh(g, m); o3.name = 'start line'; o3.renderOrder = 30; o3.castShadow = o3.receiveShadow = false; this.group = new THREE.Group(); this.group.name = 'start line'; this.group.add(o3); this.wish = 0;
  }
  cross(side) { this.hit.value = 0; this.at.value = side; }
  update(dt) { const k = 1 - Math.exp(-dt * 3.2); this.on.value += (this.wish - this.on.value) * k; this.hit.value = Math.min(9, this.hit.value + dt); this.now.value = (this.now.value + dt) % 1000; }
}
