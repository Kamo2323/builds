// Building blocks in three's shader language that every water material shares: waves, depth, sun on the water, light nets, wetness.
import * as THREE from 'three/webgpu';
import { Fn, If, vec2, vec3, vec4, float, texture, uniform, mix, smoothstep, clamp, max, min, abs, exp, dot, length, select, positionWorld, cameraPosition, cameraViewMatrix, normalWorld, fract, floor, sin } from 'three/tsl';
import { setReactive } from '../shared/material.js'; import { mrt } from 'three/tsl'; import { cam } from '../frame/motion.js';
class Own extends THREE.Node { static get type() { return 'WaterMotion'; } constructor(n) { super('vec4'); this.n = n; } setup() { return this.n; } convert() { return this; } }
// what a see-through water thing tells the smoothing: how much to trust the new picture, and (at: a point standing still in the world) how the pixel moved
export function outputs(m, reactive, at = null) { if (!at) return setReactive(m, reactive); const a = cam.steady.mul(vec4(at, 1)), b = cam.last.mul(vec4(at, 1)); m.mrtNode = mrt({ reactive: float(reactive), velocity: new Own(vec4(a.xy.div(a.w).sub(b.xy.div(b.w)), 0, 1)) }); return m; }
// Light for drops and spray out of the mirror picture. The car's own paint stands in it with glints far over 1, and a cloud of drops in that blue turned violet: no channel may go far over the grey of the place, nothing over the sky
export const mild = c => { const grey = dot(c, vec3(.2126, .7152, .0722)).toVar(); return min(mix(vec3(grey), c, .6), vec3(grey.mul(1.4).add(.03))).mul(min(float(1), float(1.1).div(grey.max(.001)))); };
// The same fault in the water's own mirror: sunlit paint is a blue far over 1 there and stood in the water as a violet lamp. What blue has more than 1 over the other two counts a quarter, sky and leaves stay below that
export const tame = c => { const over = max(c.z.sub(max(c.x, c.y)).sub(1), 0).toVar(); return vec3(c.x.add(over.mul(.06)), c.y.add(over.mul(.10)), c.z.sub(over.mul(.75))); };
export const INK = [.95, .20, .33];       // what one metre of our water swallows of red, green, blue
export function makeNodes(sim, sunlit, o, sunDir) {
  const v2 = (x, y) => uniform(new THREE.Vector2(x, y)), S = sunDir;
  const U = { base: uniform(o.level), sun: uniform(new THREE.Vector3(S.x, S.y, S.z)), sunColor: uniform(new THREE.Color(10, 9.4, 8.6)), corner: v2(o.x0, o.z0), span: v2(o.w, o.h), l0: uniform(o.calm.l0), l1: uniform(o.calm.l1), k0: uniform(o.calm.k0), k1: uniform(o.calm.k1), turn: v2(...o.calm.turn), ring: uniform(sim.N * sim.cell), ringMid: v2(0, 0), rings: uniform(1), nets: uniform(1), netUp: uniform(o.netUp), time: uniform(0), ink: uniform(new THREE.Vector3(...(o.ink || INK))), milk: uniform(new THREE.Vector3(...(o.milk || [.0045, .0170, .0110]))), sunPlane: uniform(o.level), foamOn: uniform(1), wetOn: uniform(1), flood: uniform(0) };
  const T = { a0: texture(sim.amb[0].three), a1: texture(sim.amb[1].three), ring: texture(sim.rip.three), bub: texture(sim.bub.three), fa: texture(sim.fa.three), fb: texture(sim.fb.three), fc: texture(sim.fc.three), sun: texture(sunlit.out.texture) }, nets = sim.nets.map(n => ({ ...n, node: texture(n.tex.three), mid: v2(0, 0), size: uniform(n.size) }));
  const basinUV = p => p.sub(U.corner).div(U.span), hash = p => fract(sin(dot(p, vec2(12.9898, 78.233))).mul(43758.5453));
  const noise = Fn(([p]) => { const i = floor(p).mod(409), f = fract(p), w = f.mul(f).mul(f.mul(-2).add(3)); return mix(mix(hash(i), hash(i.add(vec2(1, 0))), w.x), mix(hash(i.add(vec2(0, 1))), hash(i.add(vec2(1, 1))), w.x), w.y); });
  const inBasin = q => { const e = min(q, q.oneMinus()); return smoothstep(0, .012, min(e.x, e.y)); };
  // how much sun reaches a point that lies below the lowest deck
  const sunAt = Fn(([P]) => { const q = basinUV(P.xz.add(U.sun.xz.div(U.sun.y).mul(U.sunPlane.sub(P.y)))); return mix(float(1), T.sun.sample(q).level(0).r, inBasin(q)); });
  // the same for a point under water, where the light arrives bent
  const s2 = Math.hypot(S.x, S.z) / 1.333, bend = 1 / 1.333 / Math.sqrt(1 - s2 * s2);
  const entry = (P, level) => P.xz.add(vec2(S.x, S.z).mul(bend).mul(max(level.sub(P.y), 0)));       // where the bent ray came in
  const sunBelow = Fn(([P, level]) => { const q = entry(P, level).add(U.sun.xz.div(U.sun.y).mul(U.sunPlane.sub(level))); const b = basinUV(q); return mix(float(1), T.sun.sample(b).level(0).r, inBasin(b)); });
  const levelAt = xz => U.base.add(T.fa.sample(basinUV(xz)).level(0).x.mul(inBasin(basinUV(xz))));
  const net = (n, Q) => { const uv = Q.sub(n.mid).div(n.size).add(.5), e = min(uv, uv.oneMinus()), w = smoothstep(.0, .06, min(e.x, e.y)); return { uv, w, v: n.node.sample(uv).r }; };
  const by = k => nets.find(n => n.name === k);
  // the repeating piece, for the distance. Fades where the water is deep, there the long waves draw the net
  const small = (Q, depth) => { const t = U.turn, r = vec2(Q.x.mul(t.x).sub(Q.y.mul(t.y)), Q.x.mul(t.y).add(Q.y.mul(t.x))); return mix(float(1), by('tile').node.sample(r.div(U.l1).add(.5)).r, float(1).sub(smoothstep(.8, 2.2, depth)).mul(smoothstep(.02, .3, depth)).mul(.9)); };
  const netBelow = Fn(([P, level]) => { const Q = entry(P, level).toVar(), a = net(by('floor near'), Q), b = net(by('floor far'), Q), flat = sunBelow(P, level); const t = small(Q, level.sub(P.y)); return o.film ? mix(mix(flat.mul(t), b.v, b.w), a.v, a.w) : mix(mix(flat, b.v, b.w).mul(t), a.v, a.w); });
  const netFar = Fn(([P, level]) => { const Q = entry(P, level).toVar(), b = net(by('floor far'), Q); return mix(sunBelow(P, level), b.v, b.w).mul(small(Q, level.sub(P.y))); });
  const netSoft = Fn(([P, level]) => { const n = by('floor far'), Q = entry(P, level).sub(n.mid).div(n.size).add(.5); return mix(sunBelow(P, level), n.node.sample(Q).level(.6).r, smoothstep(0, .06, min(min(Q.x, Q.x.oneMinus()), min(Q.y, Q.y.oneMinus())))); });
  const netAbove = Fn(([P, level]) => { const h = max(P.y.sub(level), 0).toVar(), Q = P.xz.add(U.sun.xz.div(U.sun.y).mul(h)).toVar(), a = net(by('low'), Q), b = net(by('high'), Q), q = basinUV(Q.add(U.sun.xz.div(U.sun.y).mul(U.sunPlane.sub(level)))), flat = T.sun.sample(q).level(1).r.mul(inBasin(q)); const c = mix(a.v, b.v, smoothstep(by('low').high * 1.1, by('high').high, h)); return mix(flat, c, smoothstep(.2, by('low').high * .8, h).mul(mix(a.w, b.w, .5))).mul(inBasin(basinUV(Q))); });
  // calm waves and rings at a spot on the water. xy slope, z slope variance the picture can not show any more, w ring height
  const waves = Fn(([p, far]) => {
    const t = U.turn, r = vec2(p.x.mul(t.x).sub(p.y.mul(t.y)), p.x.mul(t.y).add(p.y.mul(t.x))), a = T.a0.sample(p.div(U.l0)).toVar(), b = T.a1.sample(r.div(U.l1)).toVar(), c = T.ring.sample(p.div(U.ring)).toVar();
    const patch = smoothstep(.18, .75, noise(p.mul(.11).add(U.time.mul(.02)))).mul(.75).add(.35).toVar(), k0 = U.k0.mul(patch.mul(.4).add(.6)), k1 = U.k1.mul(patch), e = abs(p.sub(U.ringMid)).div(U.ring.mul(.5)), w = U.rings.mul(float(1).sub(smoothstep(.8, .98, max(e.x, e.y)))).toVar();
    const s1 = vec2(b.x.mul(t.x).add(b.y.mul(t.y)), b.y.mul(t.x).sub(b.x.mul(t.y)));
    const s = a.xy.mul(k0).add(s1.mul(k1)).add(c.xy.mul(w)), lost = max(a.z.sub(dot(a.xy, a.xy)), 0).mul(k0).mul(k0).add(max(b.z.sub(dot(b.xy, b.xy)), 0).mul(k1).mul(k1)).add(max(c.z.sub(dot(c.xy, c.xy)), 0).mul(w).mul(w));
    return vec4(s, lost, c.w.mul(w));
  });
  // 0 dry, 1 soaked. Everything a flood reached stays dark for a while, and water creeps up a little above the line
  const wetAt = Fn(([P]) => { const q = basinUV(P.xz), c = T.fc.sample(q).level(0), rough = noise(P.xz.mul(7).add(P.y.mul(3))).mul(.05).add(noise(P.xz.mul(1.7).add(P.y.mul(5))).mul(.09)); return smoothstep(-.05, .02, U.base.add(c.x).add(rough).sub(P.y)).mul(inBasin(q)).mul(U.wetOn); });
  return { film: !!o.film, U, T, nets, basinUV, inBasin, noise, hash, sunAt, sunBelow, entry, levelAt, netBelow, netFar, netSoft, netAbove, waves, wetAt, bend, sync(t, x, z) { U.time.value = t; U.ringMid.value.set(x, z); sim.nets.forEach((n, i) => nets[i].mid.value.set(n.at[0], n.at[1])); } };
}
// Is a spot inside the outline of the river? Land beside it that lies lower than its level is dry and gets no nets (the path behind the flood wall, the end of the jade street)
const within = (p, line) => { let n = float(0); (line[0][0].length ? line : line.map((a, i) => [a, line[(i + 1) % line.length]])).forEach(([a, b]) => { if (a[1] === b[1]) return; const lo = Math.min(a[1], b[1]), hi = Math.max(a[1], b[1]), k = (b[0] - a[0]) / (b[1] - a[1]); n = n.add(select(p.y.greaterThanEqual(lo).and(p.y.lessThan(hi)).and(p.x.lessThan(p.y.sub(a[1]).mul(k).add(a[0]))), float(1), float(0))); }); return n.mod(2).greaterThan(.5); };
// Playing: only the edges that can count within the reach of the light (m box lengths round the box of the flood grid)
const close = (line, o, m) => { const out = [], lo = o.z0 - m * o.h, hi = o.z0 + (1 + m) * o.h; line.forEach((a, i) => { const b = line[(i + 1) % line.length]; if (Math.max(a[1], b[1]) > lo && Math.min(a[1], b[1]) < hi && a[1] !== b[1]) out.push([a, b]); }); return out; };
// A light that every lit material of the game obeys without knowing about water: below the water it turns the plain sun into nets, above it throws nets on ceilings and walls.
export class WaterLight extends THREE.Light { constructor(nodes, o) { super(0xffffff, 1); this.nodes = nodes; this.o = o; this.type = 'WaterLight'; } }
// Playing: what never stands at a water or is too far or too small to show its nets goes without. Every lit shader carried both waters, 18 of its 45 to 120 KB of text (M, 25 December), and asked for them at every point
const FAR = /^(cabin .*|far towers|building bays|building glass|world hills|far crowns|flower wall.*|pigeons|tyre marks)$/, SMALL = /^(black|mouth|seal|lamp dark|mesh|spring|caliper|gloss black|steel|titanium|chrome|cast|disc|dark metal|wheel dark|leather|cloth|gold|(red|turn|white|amber) lamp)$/, without = m => m.userData.noWater || FAR.test(m.name) || m.kind !== undefined && SMALL.test(m.name);
// a basin behind a gate is dry until she opens it: its nets are only for the stone round it and for her. Every other shader carries no word of it
const POOL = /^(concrete|building|her-(skin|suit|gear))$/;
class WaterLightNode extends THREE.AnalyticLightNode {
  static get type() { return 'WaterLightNode'; }
  setupDirect(builder) {
    if (!this.light.o.film && (without(builder.material) || this.light.o.dry && !POOL.test(builder.material.name))) return null; const how = builder.material.userData.waterSun, own = !!how, n = this.light.nodes, U = n.U, S = U.sun, reach = this.light.o.reach;
    const both = Fn(() => {
      const P = positionWorld, out = vec4(0).toVar(), Q = n.basinUV(P.xz).toVar(), m = .4;
      If(P.y.lessThan(U.base.add(reach)).and(Q.x.greaterThan(-m)).and(Q.x.lessThan(1 + m)).and(Q.y.greaterThan(-m)).and(Q.y.lessThan(1 + m)), () => {
        const fa = n.T.fa.sample(Q).level(0).toVar(), level = U.base.add(fa.x.mul(n.inBasin(Q))).toVar(), out0 = n.inBasin(Q).lessThan(.5), wet = this.light.o.box ? fa.w.greaterThan(-1.5).or(this.light.o.film && this.light.o.outline ? out0.and(within(P.xz, this.light.o.outline)) : this.light.o.outline ? out0.and(P.y.lessThan(level)).and(within(P.xz, close(this.light.o.outline, this.light.o, m))) : out0) : fa.w.greaterThan(-1.5).and(out0.not());      // beyond its box goes on only the river (box), beside a hall lies dry street
        If(P.y.lessThan(level.sub(own ? 0 : .004)).and(wet), () => { if (how !== 'mover') out.assign(vec4(vec3(own ? n.netBelow(P, level).mul(.97) : n.netBelow(P, level).mul(.97).sub(n.sunAt(P)).mul(smoothstep(.004, .06, level.sub(P.y)))), 1)); })
          .Else(() => { const f = n.netAbove(P, level); out.assign(vec4(vec3(f.mul(U.netUp).mul(float(1).sub(smoothstep(reach * .6, reach, P.y.sub(level))))), 0)); });
      });
      return out;
    })().toVar();
    const dir = select(both.w.greaterThan(.5), S, S.mul(vec3(1, -1, 1)));
    return { lightDirection: cameraViewMatrix.transformDirection(dir), lightColor: both.rgb.mul(U.sunColor).mul(U.nets) };
  }
}
WaterLight.registerNode(WaterLightNode);
// The same for playing, with the same result. Every wall, road and leaf asked this for both waters at every point, 32 sines and 4 pictures, also 100 m away from any water where the answer is always no. Now it asks only inside the box of a water and only below its line
function wettenPlaying(material, nodes, base, rough, porosity, extra, mover) {
  const { U, T } = nodes, A = Fn(() => {      // how wet, under water or not, how deep in the silt, which silt
    const P = positionWorld, out = vec4(0).toVar(), q = nodes.basinUV(P.xz).toVar(), e = min(q, q.oneMinus()).toVar();
    If(min(e.x, e.y).greaterThan(0), () => {
      If(P.y.lessThan(U.base.add(T.fc.sample(q).level(0).x).add(.2)), () => { out.x.assign(nodes.wetAt(P)); });      // the ragged edge reaches 19 cm over the line at most
      const a = T.fa.sample(q).level(0).toVar(), deep = U.base.add(a.x).sub(P.y).toVar();
      If(deep.greaterThan(0).and(a.w.greaterThan(-1.5)).and(nodes.inBasin(q).greaterThan(.5)), () => { out.y.assign(1); if (!mover) { out.z.assign(smoothstep(.02, .55, deep)); out.w.assign(smoothstep(.30, .72, nodes.noise(P.xz.mul(.8).add(P.y)).mul(.55).add(nodes.noise(P.xz.mul(4.3).add(P.y.mul(2))).mul(.45)))); } });
    }); return out;
  })().toVar(), w = extra ? max(A.x, extra).toVar() : A.x, P = porosity ?? clamp(rough.mul(2.5).sub(1.25), 0, 1), dive = A.y.greaterThan(.5), was = material.receivedShadowNode;
  material.receivedShadowNode = s0 => { const s = was ? was(s0) : s0; return select(dive, mover ? s.mul(nodes.netFar(positionWorld, U.base.add(T.fa.sample(nodes.basinUV(positionWorld.xz)).level(0).x))) : float(0), s); }; material.userData.waterSun = mover ? 'mover' : true;
  const silt = mover ? vec3(1) : mix(vec3(1), mix(vec3(.50, .54, .43), vec3(.22, .28, .16), A.w), A.z.mul(.9));
  material.colorNode = vec4(vec3(base).mul(mix(float(1), mix(float(1), float(.2), P.mul(.72)), w)).mul(silt), 1); material.roughnessNode = select(dive, float(1), mix(rough, mix(rough, float(.16), .82), w)); material.userData.wet = w; return material;
}
// Lagarde's wet surface, for any node material: darker by how much the stuff drinks, and smoother
// mover: true for her, the men and the car. Their shadow comes from the game's own sun, the nets only play on top
export function wetten(material, nodes, { porosity = null, extra = null, mover = false } = {}) {
  const base = material.colorNode || (material.map ? texture(material.map).rgb.mul(uniform(material.color)) : uniform(material.color)), rough = material.roughnessNode || (material.roughnessMap ? texture(material.roughnessMap).g.mul(material.roughness) : float(material.roughness));
  if (!nodes.film) return wettenPlaying(material, nodes, base, rough, porosity, extra, mover);
  const W = extra ? max(nodes.wetAt(positionWorld), extra) : nodes.wetAt(positionWorld), w = W.toVar(), P = porosity ?? clamp(rough.mul(2.5).sub(1.25), 0, 1), f = mix(float(1), float(.2), P.mul(.72));
  // below the surface the plain sun is switched off, the nets are the sun there. And stone under water does not shine
  const Q = nodes.basinUV(positionWorld.xz), fa = nodes.T.fa.sample(Q).level(0), dive = positionWorld.y.lessThan(nodes.U.base.add(fa.x)).and(fa.w.greaterThan(-1.5)).and(nodes.inBasin(Q).greaterThan(.5)).toVar();
  const was = material.receivedShadowNode; material.receivedShadowNode = s0 => { const s = was ? was(s0) : s0; return select(dive, mover ? s.mul(nodes.netFar(positionWorld, nodes.U.base.add(fa.x))) : float(0), s); }; material.userData.waterSun = mover ? 'mover' : true;
  const moss = nodes.noise(positionWorld.xz.mul(.8).add(positionWorld.y)).mul(.55).add(nodes.noise(positionWorld.xz.mul(4.3).add(positionWorld.y.mul(2))).mul(.45)), sunk = smoothstep(.02, .55, nodes.U.base.add(fa.x).sub(positionWorld.y)).mul(select(dive, float(1), float(0))), silt = mix(vec3(1), mix(vec3(.50, .54, .43), vec3(.22, .28, .16), smoothstep(.30, .72, moss)), sunk.mul(mover ? 0 : .9));      // what lies under water for years carries silt and algae
  material.colorNode = vec4(vec3(base).mul(mix(float(1), f, w)).mul(silt), 1); material.roughnessNode = select(dive, float(1), mix(rough, mix(rough, float(.16), .82), w)); material.userData.wet = w; return material;
}
