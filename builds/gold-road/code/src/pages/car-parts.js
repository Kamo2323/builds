// Part 9 b: wheels, brakes, arms, lamps, mirrors, grilles, bay, diffuser and the rest of the hard parts of the Riptide. docs/car-parts.md
//   import { create as carParts, partMaterials } from '../pages/car-parts.js';
//   const parts = await ctx.add(carParts, { levels: [0, 1, 2] });   parts.level(1);   parts.wheel('fl', { travel, steer, spin });   parts.lamps({ head: 1, tail: 1, brake: 0, left: 0, right: 0 });
// Opened as ?page=car-parts it shows everything on a stand-in body. Look closer with &level=1, &bare (no body), &turn (wheels turn).
import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { Fn, uniform, attribute, uv, float, vec2, vec3, vec4, mix, smoothstep, clamp, max, min, abs, sign, sin, cos, floor, fract, mod, exp, pow, dot, length, normalize, select, fwidth, positionLocal, positionGeometry, positionView, normalView, normalLocal, normalViewGeometry, modelViewMatrix, transformNormalToView, output, mx_noise_float, mx_worley_noise_float, faceDirection, reflect, cameraPosition, positionWorld } from 'three/tsl';
import { setReactive, moves } from '../shared/material.js';

const DIR = 'car/parts/', TINT = attribute('color', 'vec4'), RM = attribute('_rm', 'vec4'), P = positionGeometry;
// ---------- small helpers: relief from a height field in the part's own metres, faded out before it can flicker
const near = (size, soft = 1) => { const px = length(fwidth(P)); return smoothstep(size * .5 * soft, size * .12 * soft, px); };
const relief = (height, size, depth) => Fn(() => { const e = size * .35, n = normalLocal.normalize().toVar(), k = near(size).toVar(), h0 = height(P).toVar(), g = vec3(height(P.add(vec3(e, 0, 0))).sub(h0), height(P.add(vec3(0, e, 0))).sub(h0), height(P.add(vec3(0, 0, e))).sub(h0)).div(e).mul(depth).toVar(); g.subAssign(n.mul(dot(g, n))); return transformNormalToView(normalize(n.sub(g.mul(k)))); })();
const noise = (p, size) => mx_noise_float(p.div(size));

// ---------- the ground presses the tyre flat. Works out by itself which side of the turning wheel is down
const HUB = .005;                                                        // metres the free tyre is larger than the height of its hub
function squash(m) {
  const down = uniform(new THREE.Vector4(0, -1, 0, .36)).onObjectUpdate(({ object }, self) => { const e = object.matrixWorld.elements, v = self.value; v.set(-e[1], -e[5], -e[9], (object.userData.free ?? .365) - (object.userData.squash ?? HUB)); return v; });
  return moves(m, p => { const d = down.yz.normalize(), r = max(length(p.yz), .001), h = dot(p.yz, d).toVar(), over = max(h.sub(down.w), 0).toVar(), wall = smoothstep(.29, .325, r).mul(smoothstep(down.w.add(.004), .345, r)), near_ = exp(h.div(r).sub(1).mul(26)); return vec3(p.x.add(sign(p.x).mul(wall).mul(near_).mul(.0062)), p.yz.sub(d.mul(over))); });
}

export function partMaterials({ paint = '#0a1fb8' } = {}) {
  const M = {}, u = { head: uniform(1), tail: uniform(1), brake: uniform(0), left: uniform(0), right: uniform(0), dust: uniform(1), roll: uniform(.12) };
  const add = (name, o, react = .2) => { const m = new THREE.MeshPhysicalNodeMaterial(); m.name = name; m.aoNode = TINT.a; for (const k in o) m[k] = o[k]; setReactive(m, react); return M[name] = m; };
  const ao = TINT.a, dirt = Fn(() => { const n = noise(P, .06).mul(.5).add(noise(P, .013).mul(.3)).add(.5); return smoothstep(.95, .25, ao).mul(n.clamp(0, 1)).mul(u.dust); })();
  const DUST = vec3(.115, .098, .080);

  // Rubber: tread worn matt and a little brown, dust in the grooves, side wall smoother with fine rings, letters a touch brighter
  const zone = uv().x, isWall = smoothstep(4.9, 5.1, zone), isText = smoothstep(14.9, 15.1, zone), rr = length(P.yz);
  squash(add('rubber', {
    colorNode: Fn(() => { const n = noise(P, .031).mul(.5).add(.5), f = noise(P, .0045).mul(.5).add(.5), tread = mix(vec3(.022, .0215, .021), vec3(.034, .032, .030), n.mul(.6).add(f.mul(.4))), wall = mix(vec3(.0125, .0125, .013), vec3(.019, .0188, .019), n), c = mix(tread, wall, isWall).toVar(); c.assign(mix(c, vec3(.046, .046, .047), isText)); c.mulAssign(mix(vec3(1), TINT.rgb, .8)); return mix(c, DUST.mul(.55), dirt.mul(float(1).sub(isWall.mul(.5))).mul(.10)); })(),
    roughnessNode: Fn(() => mix(float(.86).sub(noise(P, .02).mul(.06)), mix(float(.60).add(noise(P, .05).mul(.06)), .42, isText), isWall))(), metalnessNode: float(0), specularIntensityNode: mix(float(.45), .85, isWall),
    normalNode: relief(p => { const r = length(p.yz), w = smoothstep(4.9, 5.1, zone); return mix(noise(p, .0022).mul(.5), sin(r.mul(3600)).mul(.18).mul(float(1).sub(isText)), w); }, .0022, .0004)
  }, u.roll));
  // Wheel face: cut on a lathe, warm grey, clear coat. The light runs across the cutting lines
  add('wheel face', { colorNode: Fn(() => mix(vec3(.50, .430, .368), vec3(.42, .365, .325), noise(P, .09).mul(.5).add(.5)).mul(mix(float(.55), 1, ao)))(), metalnessNode: float(1), roughnessNode: Fn(() => float(.235).add(mx_noise_float(vec2(uv().x.mul(900), uv().y.mul(1.5))).mul(.07).mul(near(.0016))))(), anisotropyNode: vec2(.62, 0), clearcoatNode: float(.7), clearcoatRoughnessNode: float(.05) }, u.roll);
  add('wheel dark', { aoNode: ao.mul(ao), colorNode: mix(vec3(.030, .030, .033), DUST.mul(.5), dirt.mul(.22)), metalnessNode: float(.55), roughnessNode: float(.40).add(noise(P, .04).mul(.05)), clearcoatNode: float(.35), clearcoatRoughnessNode: float(.22) }, u.roll);
  // Brake disc: fine rings from the pads, rust breath at the rim and in the holes
  add('disc', { colorNode: Fn(() => { const r = uv().x, ring = mx_noise_float(vec2(r.mul(700), 3)).mul(.5).add(.5), wide = mx_noise_float(vec2(r.mul(110), 7)).mul(.5).add(.5), stain = noise(P, .035).mul(.5).add(.5); return mix(vec3(.31, .300, .295).mul(ring.mul(.28).add(wide.mul(.25)).add(.60)), vec3(.20, .135, .095), smoothstep(.62, .95, stain).mul(.22).add(smoothstep(.8, .3, ao).mul(.35))); })(), metalnessNode: float(1), roughnessNode: Fn(() => float(.40).add(mx_noise_float(vec2(uv().x.mul(1300), 1)).mul(.10).mul(near(.0012))))(), anisotropyNode: vec2(.80, 0) }, u.roll);
  // Plain parts carry colour, roughness and metal in their corners
  const plain = (name, o = {}) => add(name, { colorNode: mix(TINT.rgb, DUST.mul(.6), dirt.mul(o.dirt ?? .25)), metalnessNode: RM.y.mul(float(1).sub(dirt.mul((o.dirt ?? .25) * .8))), roughnessNode: RM.x.add(noise(P, .035).mul(.05)).add(dirt.mul(.2)).clamp(.04, 1), ...o.set });
  plain('steel', { dirt: .10, set: { clearcoatNode: float(.25), clearcoatRoughnessNode: float(.08) } });
  plain('cast', { set: { normalNode: relief(p => noise(p, .0026), .0026, .00042) } }); plain('dark metal', { set: { clearcoatNode: float(.3), clearcoatRoughnessNode: float(.25) } }); plain('gold', { dirt: .15 });
  plain('black', { dirt: .30, set: { normalNode: relief(p => noise(p, .0019), .0019, .00022) } }); plain('spring', { dirt: .12, set: { clearcoatNode: float(.8), clearcoatRoughnessNode: float(.12) } });
  plain('gloss black', { dirt: .05, set: { clearcoatNode: float(1), clearcoatRoughnessNode: float(.03) } });
  add('caliper', { colorNode: mix(vec3(.022, .022, .025), DUST.mul(.5), dirt.mul(.15)), metalnessNode: float(.25), roughnessNode: float(.32), clearcoatNode: float(1), clearcoatRoughnessNode: float(.06), normalNode: relief(p => noise(p, .0034), .0034, .00010) });
  add('titanium', { colorNode: Fn(() => mix(TINT.rgb.mul(noise(P, .024).mul(.18).add(1)), vec3(.03, .026, .022), smoothstep(.55, .2, ao).mul(.6)))(), metalnessNode: RM.y, roughnessNode: RM.x.add(mx_noise_float(vec2(uv().x.mul(6), uv().y.mul(260))).mul(.05)), clearcoatNode: float(0) });
  // Woven carbon under lacquer, two over two under, threads of 3 mm. Each bundle throws its light across its own direction
  const TOW = .0042, tow = Fn(() => { const s = uv().div(TOW).toVar(), i = floor(s), over = mod(i.x.add(i.y).add(4000), 4).lessThan(2), f = fract(s).sub(.5), k = smoothstep(TOW * .95, TOW * .35, length(fwidth(uv()))); return vec4(select(over, f.x, f.y), select(over, float(1), float(0)), k, 0); })();
  add('carbon', { colorNode: Fn(() => { const t = tow.toVar(); return mix(vec3(.0125), vec3(.0075).add(t.y.mul(.0085)).mul(float(1).sub(abs(t.x).mul(.9))), t.z); })(), metalnessNode: float(0), specularIntensityNode: float(1), specularColorNode: Fn(() => { const t = tow.toVar(); return mix(vec3(.55), vec3(select(t.y.greaterThan(.5), .95, .22)).mul(float(1.15).sub(abs(t.x).mul(1.5))), t.z); })(), iorNode: float(1.62), roughnessNode: float(.36), anisotropyNode: Fn(() => { const t = tow.toVar(); return select(t.y.greaterThan(.5), vec2(.85, .02), vec2(.02, .85)).mul(t.z.mul(.95).add(.02)); })(), clearcoatNode: float(.62), clearcoatRoughnessNode: float(.05).add(noise(P, .05).mul(.012)) });
  add('forged', { colorNode: vec3(.012), roughnessNode: float(.34), metalnessNode: float(0), clearcoatNode: float(1), clearcoatRoughnessNode: float(.05) });
  add('mesh', { colorNode: vec3(.012, .012, .013), metalnessNode: float(.2), roughnessNode: float(.42) }, .4);
  add('chrome', { colorNode: vec3(.86, .88, .90), metalnessNode: float(1), roughnessNode: float(.025) });
  add('paint', { colorNode: Fn(() => { const f = clamp(dot(normalView, normalize(positionView.negate())), 0, 1); return mix(vec3(.004, .008, .10), vec3(.012, .035, .58), pow(f, 1.3)); })(), metalnessNode: float(.75), roughnessNode: float(.32), clearcoatNode: float(1), clearcoatRoughnessNode: float(.012), aoNode: null });
  // Clear parts: only what they mirror, plus a little darkness. depthWrite, so they own the motion of their pixel
  const clear = (name, dark, edge, rough = .02) => { const m = add(name, { colorNode: vec3(0), metalnessNode: float(0), roughnessNode: float(rough), iorNode: float(1.52), transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, depthWrite: true, aoNode: null }); const f = pow(float(1).sub(clamp(dot(normalView, normalize(positionView.negate())), 0, 1)), 3); m.outputNode = vec4(output.rgb, mix(float(dark), float(edge), f)); return m; };
  clear('glass', .06, .72); clear('clear', .10, .85, .04); clear('red glass', .10, .70);
  // Lamps. White core that is brighter than the paper white of the picture, so the glow of the frame does the rest
  const sideOf = uniform(1).onObjectUpdate(({ object }) => object.matrixWorld.determinant() < 0 ? -1 : 1);                            // the right half of the car is a mirror picture
  const lamp = (name, f) => { const m = new THREE.MeshBasicNodeMaterial(); m.name = name; m.colorNode = f(); setReactive(m, .2); return M[name] = m; };
  lamp('white lamp', () => { const x = abs(uv().x.sub(.5)).mul(2); return mix(vec3(1, .985, .95), vec3(.80, .88, 1), smoothstep(.5, 1.1, x)).mul(mix(16, 5, smoothstep(.35, 1.05, x))).mul(u.head).add(vec3(.05)); });
  lamp('red lamp', () => { const x = abs(uv().x.sub(.5)).mul(2), core = smoothstep(.46, .12, x), on = u.tail.mul(.6).add(u.brake.mul(1.2)); return mix(vec3(3.4, .010, .012), vec3(11, 4.6, 4.2), core).mul(on).add(vec3(.05, .002, .002)); });
  lamp('amber lamp', () => { const s = select(sideOf.greaterThan(0), u.left, u.right); return vec3(9, 2.6, .12).mul(s).add(vec3(.035, .013, .002)); });
  lamp('turn lamp', () => { const x = abs(uv().x.sub(.5)).mul(2), core = smoothstep(.46, .12, x), s = select(P.x.greaterThan(0), u.left, u.right), on = u.tail.mul(.6).add(u.brake.mul(1.2)); return mix(mix(vec3(3.4, .010, .012), vec3(11, 4.6, 4.2), core).mul(on), mix(vec3(5, 1.25, .03), vec3(12, 6.5, 1.6), core), s).add(vec3(.05, .002, .002)); });
  M['red lamp'].userData.uniforms = u; return Object.assign(M, { uniforms: u });
}

const WHEELS = ['fl', 'fr', 'rl', 'rr'], X = new THREE.Vector3(1, 0, 0), Z = new THREE.Vector3(0, 0, 1);
export async function loadLevel(level, M) {
  const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${DIR}parts-${level}.glb`)).scene; const by = {};
  g.traverse(o => { by[o.name] ??= o; if (!o.isMesh) return; const n = o.material.name; o.userData.surface = n; if (M) { o.material = M[n] ?? M.black; } const clear = /glass|clear/.test(n); o.castShadow = !clear && !/lamp/.test(n); o.receiveShadow = !clear; if (clear) o.renderOrder = 3; if (n === 'rubber') { let q = o; while (q && !/^Wheel_/.test(q.name)) q = q.parent; o.userData.free = (q?.userData.radius ?? .36) + HUB; } if (/^(mesh|spring|gold|clear|red glass)$/.test(n)) o.userData.noRays = true; });
  return { group: g, by };
}
// Moves everything that belongs to one corner. travel = metres the wheel is pushed up, steer = radians to the left, spin = radians forward
export function poser(by) {
  const q = new THREE.Quaternion(), a = new THREE.Vector3(), b = new THREE.Vector3(), m = new THREE.Matrix4(), y = new THREE.Vector3(), z = new THREE.Vector3(), rest = {}, keep = o => rest[o.name] ??= { p: o.position.clone(), r: o.userData.reaches && new THREE.Vector3(...o.userData.reaches), d: o.userData.points_to && new THREE.Vector3(...o.userData.points_to) };
  const reach = (o, dx, dy, dz, spin) => { if (!o) return; const r = keep(o).r, x = r.x + dx, h = r.y + dy; o.rotation.order = 'ZYX'; o.rotation.z = Math.atan2(h, x) - Math.atan2(r.y, r.x); o.rotation.y = -Math.atan2(r.z + dz, Math.hypot(x, h)) + Math.atan2(r.z, Math.hypot(r.x, r.y)); if (spin !== undefined) o.rotation.x = spin; };
  const point = (o, dy) => { if (!o) return; const k = keep(o); a.copy(k.d); a.y += dy; o.scale.x = a.length() / k.d.length(); b.copy(a).normalize(); z.crossVectors(b, Z).normalize(); y.crossVectors(z, b); m.makeBasis(b, y, z); o.quaternion.setFromRotationMatrix(m); };
  return (w, { travel = 0, steer = 0, spin = 0 }) => {
    const front = w[0] === 'f', s = w[1], h = by['hub_' + w], W = by['Wheel_' + w]; if (!h) return; h.position.y = keep(h).p.y + travel; const st = s === 'l' ? steer : -steer; h.rotation.y = front ? st : 0; W.rotation.x = spin;
    if (front) { reach(by['arm_front_up_' + s], 0, travel, 0); reach(by['arm_front_low_' + s], 0, travel, 0); const o = .195, f = .115; reach(by['tie_front_' + s], -o * (Math.cos(st) - 1) + f * Math.sin(st), travel, o * Math.sin(st) + f * (Math.cos(st) - 1)); point(by['strut_front_' + s], travel * .85); }
    else { for (const k of ['up', 'mid', 'low']) reach(by[`arm_rear_${k}_${s}`], 0, travel, 0); reach(by['shaft_rear_' + s], 0, travel, 0, spin); point(by['strut_rear_' + s], travel * .96); }
  };
}
export async function create(ctx, { levels = [0, 1, 2], level = levels[0], materials = null } = {}) {
  const M = materials ?? partMaterials(), group = new THREE.Group(); group.name = 'car-parts'; const L = {}; await Promise.all(levels.map(async i => { L[i] = await loadLevel(i, M); L[i].pose = poser(L[i].by); group.add(L[i].group); }));
  const state = { wheels: Object.fromEntries(WHEELS.map(w => [w, { travel: 0, steer: 0, spin: 0 }])), wing: 0, wiper: 0, handles: { l: 0, r: 0 } }, u = M.uniforms;
  const each = f => { for (const i in L) f(L[i]); }, home = new Map(); each(({ by }) => { for (const k of ['wing', 'wiper', 'handle_l', 'handle_r']) if (by[k]) home.set(by[k], { p: by[k].position.clone(), q: by[k].quaternion.clone(), axis: new THREE.Vector3(...(by[k].userData.turns ?? [1, 0, 0])) }); });
  const q = new THREE.Quaternion(), turned = (o, a) => { const h = home.get(o); o.quaternion.copy(h.q).multiply(q.setFromAxisAngle(h.axis, a)); };
  let last = 0, fast = 0; const api = { name: 'car-parts', group, update(dt) { if (!dt) return; const s = state.wheels.rl.spin, w = Math.min(1, Math.abs(s - last) / dt / 25); last = s; fast += (w - fast) * Math.min(1, dt * 8); if (u) u.roll.value = .12 + .78 * fast; }, levels: L, materials: M, state, current: level,
    level(i) { api.current = i; for (const k in L) L[k].group.visible = +k === +i; },
    wheel(w, s) { Object.assign(state.wheels[w], s); each(l => l.pose(w, state.wheels[w])); },
    lamps(s) { for (const k in s) if (u?.[k]) u[k].value = s[k]; },
    wing(t) { state.wing = t; each(({ by }) => { const o = by.wing; if (!o) return; const h = home.get(o), e = t * t * (3 - 2 * t); o.visible = t > .002; o.position.y = h.p.y + .115 * e; o.rotation.x = .24 * e; }); },
    wiper(a) { state.wiper = a; each(({ by }) => by.wiper && turned(by.wiper, a)); },
    handle(s, t) { state.handles[s] = t; each(({ by }) => { const o = by['handle_' + s]; if (o) turned(o, -t * .42); }); },
    switches: { row(on) { group.visible = on; } }, dispose() { group.traverse(o => o.geometry?.dispose()); } };
  api.level(level); api.wing(0); return api;
}

// ---------- the page
if (new URLSearchParams(location.search).get('page') === 'car-parts') (async () => {
  const { makeCtx } = await import('../shared/ctx.js'), ctx = await makeCtx({ shadow: 4 }), { scene, renderer } = ctx, Q = ctx.query; ctx.hemi.intensity = 0; scene.background = null;
  // Surroundings for the mirrors: sky, a pink wall on one side, a grey rail and towers on the other, a road
  const sky = new THREE.Scene(), S = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide }); const env = Fn(() => {
    const d = normalize(positionWorld.sub(cameraPosition)).toVar(), y = d.y, c = mix(vec3(.80, .90, 1.05), vec3(.18, .38, .86), smoothstep(0, .65, y)).mul(2.0).toVar(), az = d.x.div(max(length(d.xz), .001)), n = mx_noise_float(d.mul(26)).mul(.6).add(mx_noise_float(d.mul(61)).mul(.4)), leaf = mix(vec3(.015, .028, .008), vec3(.05, .08, .02), n.add(.5)), wall = mix(leaf, vec3(2.3, .10, .72), smoothstep(-.05, .18, n.add(sin(d.z.mul(9)).mul(.12)))), top = float(.42).add(mx_noise_float(d.mul(9)).mul(.10));
    c.assign(select(az.greaterThan(.35).and(y.lessThan(top)), wall, c)); c.assign(select(az.lessThan(-.55).and(y.lessThan(.09)), mix(vec3(.10, .13, .05), vec3(1.6, .1, .5), smoothstep(.05, .2, n)), c)); const tree = mx_noise_float(d.mul(14)).mul(.6).add(mx_noise_float(d.mul(37)).mul(.4)); c.assign(select(y.greaterThan(.45).and(tree.greaterThan(.06)).and(az.greaterThan(-.35)), vec3(.03, .045, .012), c)); c.assign(select(y.lessThan(0), mix(vec3(.42, .39, .36), vec3(.10, .10, .11), smoothstep(-.12, .22, mx_noise_float(d.xz.div(abs(y).add(.12)).mul(1.4)))), c));
    return vec4(c, 1); }); S.colorNode = env(); const dome = new THREE.Mesh(new THREE.SphereGeometry(500, 64, 32), S); sky.add(dome); const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(sky, 0, .1, 1000).texture; const back = new THREE.Mesh(dome.geometry, S.clone()); back.material.isSky = true; back.material.depthWrite = false; back.renderOrder = -10; back.frustumCulled = false; scene.add(back);
  const road = new THREE.MeshStandardNodeMaterial(); road.colorNode = Fn(() => { const p = positionWorld.xz, n = mx_noise_float(p.mul(140)).mul(.5).add(.5), b = mx_noise_float(p.mul(1.3)).mul(.5).add(.5); return mix(vec3(.050), vec3(.115, .110, .105), n.mul(.6).add(b.mul(.4))); })(); road.roughnessNode = float(.88); const under = Fn(() => { const p = positionWorld, b = vec2(.95, 2.25), q = abs(p.xz).sub(b), d = length(max(q, 0)).add(min(max(q.x, q.y), 0)); return smoothstep(-.42, .28, d).mul(.93).add(.07); })(); road.aoNode = under; const ground = new THREE.Mesh(new THREE.PlaneGeometry(60, 60).rotateX(-Math.PI / 2), road); ground.receiveShadow = true; scene.add(ground);
  const parts = await ctx.add(create, { levels: Q.has('level') ? [+Q.get('level')] : [0, 1, 2], level: +(Q.get('level') ?? 0) });
  if (!Q.has('bare')) { const b = (await new GLTFLoader().loadAsync(DIR + 'stand-in.glb')).scene; const g = new THREE.MeshPhysicalNodeMaterial({ color: '#05070a', roughness: .03, metalness: 0, clearcoat: 1 }); b.traverse(o => { if (o.isMesh) { o.material = o.material.name === 'paint' ? parts.materials.paint : g; o.castShadow = o.receiveShadow = true; o.material.side = THREE.DoubleSide; } }); b.name = 'stand-in'; scene.add(b); }
  let t = 0; const turn = Q.has('turn'); ctx.parts.demo = { name: 'demo', update(dt) { if (!turn) return; t += dt; for (const w of WHEELS) parts.wheel(w, { spin: t * 6, steer: w[0] === 'f' ? Math.sin(t) * .5 : 0, travel: Math.sin(t * 2 + w.charCodeAt(1)) * .04 }); parts.lamps({ left: +(t % .7 < .35), brake: +(t % 3 < 1.2) }); parts.wing(Math.min(1, Math.max(0, Math.sin(t) * 1.5))); } };
  window.PARTS = parts; ctx.look(-1.6, .95, -5.2, 0, .42, -1.2, 32); await ctx.start(); ctx.look(-1.6, .95, -5.2, 0, .42, -1.2, 32);
})().catch(e => { console.error(e); window.G = Object.assign(window.G || {}, { failed: e.stack || String(e) }); });
