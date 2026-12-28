// One surface for all concrete: walls, parapets, pillars, undersides, broken ends. Runs on the cluster renderer (no property it refuses is used).
//   const mat = concreteMaterial(tex, { lightMap: { colour, direction } })     mat.controls.wet.value = .6
// Kinds (iA.w): 0 smooth cast panel, 1 upright boards, 2 underside with boards along the road, 3 rough kerb or ledge
import * as THREE from 'three/webgpu';
import { Fn, If, vec2, vec3, vec4, float, mat4, uniform, floor, fract, abs, max, min, mix, smoothstep, step, select, dot, normalize, exp, length, positionWorld, normalWorldGeometry, fwidth, attribute, texture, pow, sqrt, dFdx as dFx, dFdy as dFy } from 'three/tsl';
import { LAYER as L, DECAL as D } from './tex.js'; import { smoothFirst } from '../frame/targets.js'; import { places, frame, readers, hash4, sat, unpackN, luma, over, row } from './nodes.js'; import { bakedLight } from './light.js'; import { SUN_DIR } from '../shared/world.js';
export function controls() { return { wet: uniform(0), moss: uniform(1), age: uniform(1), waterY: uniform(-1000), floodY: uniform(-1000), dust: uniform(1), tone: uniform(1.18), algae: uniform(0) }; }      // algae 1: what stays wet is green, not black
export function concreteMaterial(tex, { lightMap = null, ctl = controls() } = {}) {
  const m = new THREE.MeshStandardNodeMaterial({ metalness: 0, roughness: .9 }), R = readers(tex);
  const S = Fn(() => {
    const p = places(), F = frame(p), u = p.U.mul(vec2(1, -1)).toVar(), ux = p.dx.mul(vec2(1, -1)).toVar(), uy = p.dy.mul(vec2(1, -1)).toVar(), wall = p.top.oneMinus().toVar(), up = normalWorldGeometry.y.toVar(), sky = p.top.mul(step(0, up)).toVar();
    const seed = p.seed.toVar(), s0 = floor(seed.mul(977)).toVar(), kind = p.kind.add(.5).floor().toVar(), px = max(length(ux), length(uy)).toVar(), dr = vec2(dFx(p.run), dFy(p.run)).toVar(), dft = vec2(dFx(p.foot), dFy(p.foot)).toVar();   // px: metres per screen pixel
    const N = (sc, ox = 0, oy = 0) => R.noise(u.div(sc).add(vec2(ox, oy)).add(seed.mul(.37)), ux.div(sc), uy.div(sc)), n1 = N(1.9, .3, .1).toVar(), n7 = N(7.3).toVar(), n31 = N(31, .5, .2).toVar();
    const sun = sat(dot(normalWorldGeometry, vec3(...SUN_DIR))).toVar(), shade = sun.mul(2.5).oneMinus().clamp(0, 1).toVar();
    const q = { c: vec3(.3).toVar(), h: float(.5).toVar(), n: vec2(0).toVar(), r: float(.85).toVar(), ao: float(1).toVar() };
    const set = o => { q.c.assign(o.c); q.h.assign(o.h); q.n.assign(o.n); q.r.assign(o.r); q.ao.assign(o.ao); };
    const lay = (l, size, k = n7.x) => { const t = R.untile(float(l), u.div(size), ux.div(size), uy.div(size), k, seed).toVar(), a = row(t, 0), b = row(t, 1); return { c: a.xyz, h: a.w, n: unpackN(b.xy), r: b.z, ao: b.w }; };
    const board = kind.equal(1).or(kind.equal(2)).and(p.top.lessThan(.5).or(kind.equal(2)));
    If(board, () => {                                                     // every board picks its own scanned board, its own height along it and its own tone
      const lie = kind.equal(2), sw = (a) => select(lie, vec2(a.y, a.x), a), b = sw(p.U).toVar(), bx = sw(p.dx).toVar(), by = sw(p.dy).toVar(), i = floor(b.x.div(.125)).toVar(), h = hash4(vec3(i, s0, 11)).toVar();
      const w = vec2(floor(h.x.mul(16)).add(fract(b.x.div(.125))).div(16), b.y.div(-2).add(h.z)).toVar(), g = vec2(.5, -.5), l = select(h.y.greaterThan(.62), float(L.boardOld), float(L.board));
      const a = R.A(l, w, bx.mul(g), by.mul(g)).toVar(), c = R.B(l, w, bx.mul(g), by.mul(g)).toVar(), nn = unpackN(c.xy);
      q.c.assign(mix(a.xyz, vec3(.27, .265, .255), select(lie, float(.72), float(0))).mul(select(lie, h.w.mul(.13).add(.96), h.w.mul(.26).add(.87)))); q.h.assign(a.w); q.n.assign(sw(nn)); q.r.assign(c.z); q.ao.assign(c.w);
      const lift = float(2.4), y = select(lie, b.y.div(1.6), b.y).div(lift).add(h.x.mul(0)).toVar(), k = hash4(vec3(floor(y), s0, 5)).toVar(), d = min(fract(y), fract(y).oneMinus()).mul(lift), line = sat(float(.004).sub(d).div(max(px, .0015)).add(.5)).mul(min(1, float(.008).div(px))).mul(.6).toVar();   // the level where one pour ended
      q.c.mulAssign(k.x.mul(.14).add(.93).mul(line.mul(.7).oneMinus())); q.ao.mulAssign(line.mul(.5).oneMinus());
    }).Else(() => { set(lay(L.cast, 2.1)); q.c.mulAssign(hash4(vec3(s0, 3, 9)).x.mul(.16).add(.92)); });
    q.c.mulAssign(ctl.tone);
    q.c.mulAssign(n7.y.sub(.5).mul(.42).add(1).mul(n31.x.sub(.5).mul(.34).add(1)).mul(n1.w.sub(.5).mul(.10).add(1)));
    // holes of the form ties, some rusted
    const hole = float(0).toVar(), tie = float(0).toVar();
    If(px.lessThan(.03).and(wall.greaterThan(.5)).and(kind.equal(1)), () => {
      const g = vec2(.75, .9), c = p.U.div(g).add(vec2(.5, .2)).toVar(), id = floor(c).toVar(), h = hash4(vec3(id, s0)).toVar(), d = fract(c).sub(.5).mul(g).sub(h.xy.sub(.5).mul(.05)).toVar(), r = length(d).toVar(), on = step(.12, h.z).toVar(), aa = max(px, .0008);
      hole.assign(sat(float(.0125).sub(r).div(aa).add(.5)).mul(on)); const rim = sat(float(.021).sub(r).div(aa.add(.003)).add(.5)).mul(on).mul(hole.oneMinus()); tie.assign(step(.62, h.w).mul(on));
      const rust = tie.mul(sat(exp(r.mul(-42)).add(exp(abs(d.x.add(n1.x.sub(.5).mul(.02))).mul(-110)).mul(smoothstep(h.x.mul(-.5).sub(.12), -.01, d.y)).mul(step(d.y, 0)).mul(.65))));
      q.c.assign(mix(q.c, vec3(.17, .075, .03), rust.mul(.75))); q.c.mulAssign(rim.mul(.22).oneMinus()); q.c.assign(mix(q.c, vec3(.022, .018, .015), hole)); q.n.addAssign(d.div(r.add(.001)).mul(rim).mul(-.5)); q.ao.mulAssign(hole.mul(.8).oneMinus());
    });
    // where rain and frost work, the skin is gone and the stones show
    const agg = sat(sky.mul(.62).add(smoothstep(.09, 0, p.run).mul(wall).mul(.45)).add(smoothstep(.62, .85, n7.z).mul(.55)).add(kind.equal(3).select(.75, 0)).add(n1.x.sub(.5).mul(.9)).sub(.18)).mul(p.age ?? 1).toVar();
    If(agg.greaterThan(.05).and(px.lessThan(.25)), () => { const o = lay(L.aggregate, 1.6, n7.w); o.c = o.c.mul(vec3(1.0, .985, .95)); set(over(q, o, agg.mul(.86), .35)); });
    // cracks
    If(px.lessThan(.03), () => {
      const c = p.U.div(3.1).add(vec2(.3, .7)).toVar(), id = floor(c).toVar(), h = hash4(vec3(id, s0.add(77))).toVar(), sgn = select(h.y.greaterThan(.5), vec2(1, 1), vec2(-1, 1)), z = vec2(.62).toVar();
      If(h.x.lessThan(ctl.age.mul(.36)), () => { const w = fract(c).mul(sgn).mul(1.04), a = R.D(select(h.z.lessThan(.34), float(D.branch), select(h.z.lessThan(.67), float(D.branch2), float(D.branch3))), w, p.dx.div(3.0).mul(sgn), p.dy.div(3.0).mul(sgn)).toVar(); q.c.assign(mix(q.c, a.xyz, a.w.mul(.9))); q.ao.mulAssign(a.w.mul(.5).oneMinus()); });
      If(n31.z.greaterThan(.52), () => { const a = R.D(D.hair, u.div(1.7), ux.div(1.7), uy.div(1.7)).toVar(); q.c.assign(mix(q.c, a.xyz, a.w.mul(smoothstep(.52, .62, n31.z)).mul(.7))); });
    });
    // water that runs down: a soft curtain below every edge, then single tracks from joints and drains
    If(wall.greaterThan(.5).and(p.run.lessThan(7)), () => {
      const s = u.x.toVar(), sx = vec2(ux.x, 0), sy = vec2(uy.x, 0), along = R.noise(vec2(s.div(11).add(seed), .37), sx.div(11), sy.div(11)).toVar(), k = smoothstep(.30, .62, along.x).mul(.92).add(.08).toVar(), len = mix(float(.5), float(3.2), along.y.mul(along.y)).add(n1.x.mul(.2)).toVar(), v = p.run.div(len).toVar();
      If(v.lessThan(.98), () => { const l = floor(along.z.mul(3.99)), a = R.D(l, vec2(s.div(2.3), v), vec2(ux.x.div(2.3), dr.x.div(len)), vec2(uy.x.div(2.3), dr.y.div(len))).toVar(), w = a.w.mul(k).mul(1.05).mul(q.h.mul(.5).add(.72)).toVar(); q.c.assign(mix(q.c, a.xyz.mul(vec3(1.25, 1.2, 1.05)), sat(w))); q.r.assign(mix(q.r, .93, w)); });
      const cell = s.div(1.35).toVar(), id = floor(cell).toVar(), h = hash4(vec3(id, s0, 41)).toVar(), h2 = hash4(vec3(id, s0, 42)).toVar();
      If(h.x.lessThan(.42), () => {
        const wd = mix(float(.16), float(.62), h.y.mul(h.y)), x = fract(cell).sub(.5).mul(1.35).add(h.z.sub(.5).mul(.6)).add(n1.y.sub(.5).mul(.03)).div(wd).add(.5).toVar(), ln = mix(float(.45), float(3.4), h.w.mul(h.w)), y = p.run.div(ln).toVar(), t = h2.x, l = select(t.lessThan(.34), float(D.soft), select(t.lessThan(.62), float(D.wide), select(t.lessThan(.80), float(D.rust), select(t.lessThan(.9), float(D.lime), float(D.thin)))));
        If(x.greaterThan(0).and(x.lessThan(1)).and(y.lessThan(1)), () => { const a = R.D(l, vec2(x, y), vec2(ux.x.div(wd), dr.x.div(ln)), vec2(uy.x.div(wd), dr.y.div(ln))).toVar(), w = a.w.mul(h2.y.mul(.5).add(.4)).toVar(); q.c.assign(mix(q.c, a.xyz.mul(1.15), w)); q.r.assign(mix(q.r, .8, w)); });
      });
    });
    // splashed dirt at the foot
    const wetFoot = exp(p.foot.mul(-5)).mul(wall).toVar();
    If(wall.greaterThan(.5).and(p.foot.lessThan(.9)), () => { const H = n7.x.mul(.5).add(.38).toVar(), v = p.foot.div(H).oneMinus().toVar(), df = dft.div(H).negate().toVar(); If(v.greaterThan(.01), () => { const a = R.D(D.foot + 1, vec2(u.x.div(2.9), v), vec2(ux.x.div(2.9), df.x), vec2(uy.x.div(2.9), df.y)).toVar(), w = a.w.mul(.9).toVar(); q.c.assign(mix(q.c, a.xyz.mul(1.6), w)); }); q.c.mulAssign(exp(p.foot.mul(-28)).mul(.55).oneMinus()); });
    // algae film, then real moss, only where water stays and the sun does not reach
    const damp = sat(wetFoot.mul(.85).add(sky.mul(.5)).add(smoothstep(.16, 0, p.run).mul(wall).mul(.4)).add(smoothstep(.62, .8, n31.w).mul(.4)).mul(n7.w.mul(1.7).add(n1.z.mul(.9)).sub(.35)).sub(.1)).mul(shade.mul(.8).add(.2)).mul(ctl.moss).toVar();
    q.c.assign(mix(q.c, q.c.mul(vec3(.62, .72, .34)), smoothstep(.12, .7, damp).mul(.8)));
    If(damp.greaterThan(.3).and(px.lessThan(.3)), () => { const o = lay(L.moss, .9, n7.z); o.c = o.c.mul(mix(vec3(1.2, 1.2, 1.0), vec3(2.3, 1.9, 1.0), n1.w)); set(over(q, o, smoothstep(.34, .95, damp).mul(.8), .3)); });
    // broken faces
    If(p.brk.greaterThan(.0006), () => { const o = lay(L.broken, 1.15, n1.y); o.n = o.n.mul(1.5); o.c = o.c.mul(mix(vec3(.86, .82, .76), vec3(1.16, 1.12, 1.05), n1.x)); set(over(q, o, smoothstep(.0006, .007, p.brk), .2)); });
    // dust and grit on what looks up
    const dust = sky.mul(sun.mul(.6).add(.25)).mul(smoothstep(.35, .75, n1.x.mul(.5).add(n7.x.mul(.5)))).mul(ctl.dust).toVar();
    If(sky.greaterThan(.5).and(px.lessThan(.12)), () => { const o = lay(L.grit, 1.1, n1.z); o.c = o.c.mul(.8); set(over(q, o, dust.mul(.75), .3)); });
    // water: soaked skin and the line a flood leaves (Lagarde's wet surface)
    const wy = positionWorld.y, line = ctl.floodY.add(n1.x.sub(.5).mul(.12)), soak = sat(max(ctl.wet.mul(sat(sky.mul(.8).add(n7.x.mul(.9)).add(wetFoot.mul(.6)).sub(.25))), max(smoothstep(.03, -.03, wy.sub(line)), smoothstep(.34, -.02, wy.sub(ctl.waterY).sub(n1.y.mul(.18)))))).toVar();
    const por = sat(q.r.sub(.5).div(.4)), f = mix(1, .32, por); q.c.mulAssign(mix(1, f, soak)); q.c.mulAssign(mix(vec3(1), mix(vec3(.80, .98, .50), vec3(1.12, 1.12, .72), n1.w), soak.mul(ctl.algae).mul(shade.mul(.45).add(.55)).mul(sat(n7.w.mul(1.5).sub(.10))))); q.r.assign(mix(q.r, min(q.r, .32), soak.mul(.85)));
    const wn = q.n.mul(mix(1, .55, soak)).toVar(), nz = sqrt(max(dot(wn, wn).oneMinus(), .05)), Nv = normalize(F.T.mul(wn.x).add(F.B.mul(wn.y)).add(F.N.mul(nz)));
    return mat4(vec4(q.c, q.r), vec4(Nv, q.ao), vec4(soak, damp, 0, 0), vec4(0));
  })().toVar('concreteS');
  m.colorNode = S.element(0).xyz; m.roughnessNode = S.element(0).w.clamp(.08, 1); m.normalNode = S.element(1).xyz; m.aoNode = S.element(1).w; if (lightMap) m.lightMapNode = bakedLight(lightMap, S.element(1).xyz); m.controls = ctl; m.name = 'concrete'; return smoothFirst(m);
}
