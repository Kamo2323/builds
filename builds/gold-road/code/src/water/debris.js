// What a flood picks up in an old street: planks, sticks, boxes, sheets. They ride on some of the floating leaves (their places come from the same picture), so they cost no thinking of their own.
import * as THREE from 'three/webgpu';
import { Fn, vec2, vec3, float, int, ivec2, instanceIndex, positionGeometry, normalGeometry, textureLoad, texture, fract, sin, cos, max, min, mix, select, smoothstep, clamp, length, varying, transformNormalToView, normalize, cross } from 'three/tsl';
import { moves } from '../shared/material.js';
const h1 = n => fract(sin(n).mul(43758.5453));
export function makeDebris(nodes, floaters, o, n = 320) {
  const { U, T } = nodes, st = texture(floaters.tex.three), step = Math.max(1, Math.floor(o.floaters / n)), geo = new THREE.InstancedBufferGeometry().copy(new THREE.BoxGeometry(1, 1, 1, 1, 1, 1)); geo.instanceCount = n;
  const seed = float(instanceIndex), r1 = h1(seed.mul(1.93).add(2)), r2 = h1(seed.mul(4.17).add(7)), r3 = h1(seed.mul(2.71).add(3)), k = int(instanceIndex).mul(step).add(int(step >> 1)), a = textureLoad(st, ivec2(k.mod(64), k.div(64)));
  const size = select(r1.lessThan(.40), vec3(.13, .028, 1.15), select(r1.lessThan(.68), vec3(.045, .045, 1.5), select(r1.lessThan(.84), vec3(.42, .30, .34), vec3(.62, .012, .85)))).mul(r2.mul(.8).add(.55));
  // turned by its yaw, then laid on the slope of the water, rocking where it is torn
  const turn = Fn(([v]) => { const q = nodes.basinUV(a.xy), fb = T.fb.sample(q).level(0), fc = T.fc.sample(q).level(0), wild = min(fc.w.mul(.10), .7).mul(a.w), s = fb.xy.mul(a.w).add(vec2(sin(U.time.mul(3.1).add(seed)), cos(U.time.mul(2.3).add(seed.mul(1.7)))).mul(wild)), up = normalize(vec3(s.x.negate(), 1, s.y.negate())), f0 = vec3(sin(a.z), 0, cos(a.z)), side = normalize(cross(up, f0)), ahead = cross(side, up); return side.mul(v.x).add(up.mul(v.y)).add(ahead.mul(v.z)); });
  const place = Fn(() => { const q = nodes.basinUV(a.xy), fa = T.fa.sample(q).level(0), fc = T.fc.sample(q).level(0), w = nodes.waves(a.xy, float(1)); return turn(positionGeometry.mul(size)).add(vec3(a.x, U.base.add(max(fa.x.add(w.w.mul(a.w)).sub(size.y.mul(.18)), fc.y.add(size.y.mul(.5)))), a.y)); });
  const m = new THREE.MeshStandardNodeMaterial(); moves(m, () => place()); m.normalNode = transformNormalToView(varying(turn(normalGeometry.div(size).normalize()))).normalize(); const grain = varying(positionGeometry), tone = varying(vec3(r1, r2, r3));
  m.colorNode = Fn(() => { const g = nodes.noise(vec2(grain.x.mul(9).add(tone.y.mul(40)), grain.z.mul(2.2).add(tone.z.mul(17)))), wood = mix(vec3(.16, .105, .065), vec3(.34, .27, .19), g.mul(.6).add(tone.z.mul(.4))), other = select(tone.z.lessThan(.35), vec3(.42, .16, .05), select(tone.z.lessThan(.7), vec3(.30, .32, .33), vec3(.12, .22, .26))); return mix(wood, other.mul(g.mul(.5).add(.6)), smoothstep(.67, .69, tone.x)); })(); m.roughnessNode = float(.42);
  const mesh = new THREE.Mesh(geo, m); mesh.name = 'flood debris'; mesh.frustumCulled = false; mesh.castShadow = false; mesh.receiveShadow = true; return mesh;
}
