// A real photographed sky with drifting clouds, a real sun disc and the milky glow of a humid day around it. Also the source for reflections (sky.at).
import * as THREE from 'three/webgpu'; import { Fn, vec3, vec4, float, uniform, texture, sampler, normalWorldGeometry, dot, exp, pow, max, mix, smoothstep, fwidth, clamp, log2, cameraPosition } from 'three/tsl';
import { loadKTX } from './ktx.js'; import { L as LEVEL } from '../shared/level.js'; import { get } from '../shared/files.js'; import { pictures } from '../shared/pictures.js'; import { AXIS } from './wgsl.js'; import { skyAt, skyDrift } from './nodes.js'; import { clock } from '../frame/motion.js';
export async function makeSky(ctx, base) {
  const [map, info] = await Promise.all([!LEVEL.film && base === '/light/' ? pictures([{ name: 'light/clouds', wrapT: THREE.ClampToEdgeWrapping, aniso: 1 }], { rank: 1 }).then(l => l[0]) : loadKTX(base + 'clouds.ktx2', { repeat: true }), get(base + 'clouds.json', { as: 'json', rank: 1 })]), less = Math.log2(8192 / map.image.width), S = { map, info, bright: uniform(1), sun: uniform(1), veil: uniform(.55), glow: uniform(1), free: uniform(.4), haze: uniform(new THREE.Vector3(...info.horizon)) };
  const T = texture(map), smp = sampler(T), L = vec3(...AXIS.L);
  S.cover = null;                                                                                                        // index.js: tree crowns before the sky, for mirrors around the car (the camera of the mirror stands in the car)
  S.at = (dir, lod, own = false) => { const c = skyAt(T, smp, dir, less ? float(lod).sub(less).max(0) : lod); if (own || !S.cover) return c; return mix(vec3(.05, .085, .03), c, S.cover(cameraPosition, dir)); };
  // the light the damp air itself sends around the sun, seen against the open sky
  S.halo = c => { const x = c.oneMinus().max(0); return exp(x.mul(-9)).mul(.55).add(exp(x.mul(-90)).mul(.9)).add(exp(x.mul(-1400)).mul(3.2)); };
  S.node = Fn(() => {
    const d = normalWorldGeometry.normalize().toVar(), lod = clamp(log2(max(fwidth(d.x), max(fwidth(d.y), fwidth(d.z))).mul(map.image.width / 6.2832)), 0, 7), c = dot(d, L).toVar();
    const sky = skyDrift(T, smp, d, lod, clock.now).toVar(), low = exp(d.y.max(0).mul(-7.5)).mul(S.veil); sky.mulAssign(S.bright); sky.assign(mix(sky, S.haze.mul(1.12), low));
    sky.addAssign(vec3(1, .955, .86).mul(S.halo(c)).mul(S.glow));
    const disc = smoothstep(Math.cos(.0053), Math.cos(.0043), c); sky.addAssign(vec3(1.03, .97, .86).mul(2200).mul(disc).mul(S.sun));
    return vec4(mix(sky, S.haze.mul(.86), smoothstep(0, -.02, d.y)), 1);
  })();
  S.dispose = () => map.dispose(); return S;
}
