// The white water of a flood, for the film: drops that jump out of the front, of every edge the stream hits and of every place where it tears. They read the flood grid of this moment, so nothing has to be told to them.
import * as THREE from 'three/webgpu';
import { Fn, If, uniform, vec2, vec3, vec4, mat4, float, uint, mix, max, min, abs, clamp, smoothstep, length, dot, pow, exp } from 'three/tsl';
import { drops, hash, noise } from './spume.js';
export function makeFront(ctx, nodes, mirror, o) {
  const { U, T, basinUV } = nodes, group = new THREE.Group(), now = uniform(0), turn = uniform(0, 'uint'), eye = uniform(new THREE.Vector3()), look = { body: uniform(.20), loose: uniform(1), sun: uniform(.7), env: uniform(1), bow: uniform(1), power: uniform(2.3) }, spot = uniform(new THREE.Vector4(0, 0, 40, 26)); group.name = 'front';
  const where = (sd, age, te, fine) => {
    const r = k => hash(sd.add(uint(k))), r2 = r(23), r3 = r(37), r4 = r(53), r5 = r(71), r6 = r(97), p = vec2(0).toVar(), a = vec4(0).toVar(), c = vec4(0).toVar(), force = float(0).toVar(), sp = float(0).toVar();
    // up to nine tries to find a place where the water is torn, so hardly any drop is wasted on calm water
    for (let t = 0; t < 9; t++) If(force.lessThan(.30), () => { p.assign(spot.xy.add(vec2(r(200 + t * 7), r(203 + t * 7)).sub(.5).mul(spot.zw))); const q = basinUV(p); a.assign(T.fa.sample(q).level(0)); c.assign(T.fc.sample(q).level(0)); const b = T.fb.sample(q).level(0); sp.assign(length(a.yz));
      const wet = smoothstep(.004, .03, a.w), lip = smoothstep(.75, .06, a.w).mul(smoothstep(.8, 3.2, sp)), torn = smoothstep(1.6, 7, c.w), steep = smoothstep(.22, .95, length(b.xy)).mul(smoothstep(.7, 2.5, sp)); force.assign(clamp(max(max(lip, torn), steep), 0, 1).mul(wet).mul(c.z.oneMinus())); });
    const lump = noise(p.mul(.62).sub(a.yz.mul(te.mul(.35)))).mul(.55).add(noise(p.mul(4.1).add(te.mul(1.7))).mul(.45)).toVar(), up = force.mul(sp.mul(.36).add(.5)).mul(lump.mul(lump).mul(3.1).add(.12)).mul(mix(.12, 1.35, pow(r2, 2.0))).mul(look.power);
    const V = vec3(a.y.mul(mix(.92, 1.45, r3)), up, a.z.mul(mix(.92, 1.45, r3))).add(vec3(r4.sub(.5), r5.sub(.5).mul(.5), r6.sub(.5)).mul(sp.mul(.34).add(.3))).toVar(), rad = fine.greaterThan(.5).select(float(.0007), mix(.0009, .0066, pow(r(113), 6))), k = float(.000225).div(rad).mul(.8), v = max(length(V.sub(vec3(a.y, 0, a.z).mul(.5))), .01), run = k.mul(v).mul(age).add(1).log().div(k.mul(v));
    const P = vec3(p.x, U.base.add(a.x).add(.01), p.y).add(V.mul(run)).sub(vec3(a.y, 0, a.z).mul(age)).sub(vec3(0, age.mul(age).mul(mix(4.4, 3.2, fine)), 0)).toVar(), here = T.fa.sample(basinUV(P.xz)).level(0).x.add(U.base), alive = smoothstep(.10, .75, force.mul(lump.mul(1.3).add(.25)).sub(r(131).mul(.35))).mul(smoothstep(-.02, .03, P.y.sub(here)));
    return mat4(vec4(P, rad), vec4(V, alive), vec4(lump.mul(.8).add(.1), r(7).lessThan(.5).select(3, 0), 0, age), vec4(0));
  };
  const kit = { nodes, mirror, look, group, now, turn, eye, name: 'vFront' }, jobs = [drops(kit, o.front[0], true, where), drops(kit, o.front[1], false, where)]; let warm = 3; group.visible = false;
  return { group, look, jobs, on: true, spot, draw(cam, t, awake, dir) { group.visible = this.on && (awake || --warm > 0); if (!group.visible) return; now.value = t; turn.value = (turn.value + 1) % 60000; eye.value.setFromMatrixPosition(cam.matrixWorld); const e = eye.value, w = Math.min(o.w, 56), h = Math.min(o.h, 40); spot.value.set(Math.min(o.x0 + o.w - w / 2, Math.max(o.x0 + w / 2, e.x + dir.x * w * .42)), Math.min(o.z0 + o.h - h / 2, Math.max(o.z0 + h / 2, e.z + dir.z * h * .42)), w, h); ctx.renderer.compute(jobs); } };
}
