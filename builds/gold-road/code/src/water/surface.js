// The water surface: one mesh of nested grids round the camera. Seen from above it bends, colours by depth, mirrors, glitters, carries foam. Seen from below it is a round window to the sky and a mirror of the ground.
import * as THREE from 'three/webgpu';
import { Fn, If, vec2, vec3, vec4, float, uniform, mix, smoothstep, clamp, max, min, abs, exp, dot, length, sqrt, pow, normalize, reflect, refract, select, positionGeometry, positionWorld, cameraPosition, cameraViewMatrix, cameraProjectionMatrix, cameraProjectionMatrixInverse, cameraWorldMatrix, cameraNear, screenUV, screenCoordinate, viewportSharedTexture, viewportDepthTexture, Discard, distance, texture, sign, sin, fract, floor, dFdx, dFdy } from 'three/tsl';
import { moves } from '../shared/material.js'; import { cam } from '../frame/motion.js'; import { outputs, tame } from './nodes.js'; import { convex } from './ground.js'; import { L } from '../shared/level.js';
// Rings of square cells, each ring twice as coarse. Outer points sit on the next coarser grid, so there are no cracks.
export function ringGrid(cell, half, levels) {
  const pos = [], idx = [];
  for (let l = 0; l < levels; l++) {
    const c = cell * 2 ** l, n = half * 2, start = pos.length / 3, hole = l ? half / 2 : 0;
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { let x = i - half, z = j - half; if ((Math.abs(x) === half) && (z & 1)) z -= Math.sign(z) || 1; if ((Math.abs(z) === half) && (x & 1)) x -= Math.sign(x) || 1; pos.push(x * c, 0, z * c); }
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = i - half, z = j - half; if (hole && x >= -hole && x < hole && z >= -hole && z < hole) continue; const a = start + j * (n + 1) + i, b = a + 1, d = a + n + 1, e = d + 1; if ((x + z) & 1) idx.push(a, d, b, b, d, e); else idx.push(a, d, e, a, e, b); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(idx), 1)); g.snap = cell * 2 ** levels; return g;
}
// one flat sheet for the endless river
function sheet(p) { const g = new THREE.ShapeGeometry(new THREE.Shape(p.map(q => new THREE.Vector2(q[0], q[1])))), a = g.attributes.position, b = new Float32Array(a.count * 3), I = g.index.array; for (let i = 0; i < a.count; i++) { b[i * 3] = a.getX(i); b[i * 3 + 2] = a.getY(i); } const k = [I[0], I[1], I[2]].map(i => [b[i * 3], b[i * 3 + 2]]), up = (k[1][0] - k[0][0]) * (k[2][1] - k[0][1]) - (k[1][1] - k[0][1]) * (k[2][0] - k[0][0]) < 0; if (!up) for (let i = 0; i < I.length; i += 3) [I[i + 1], I[i + 2]] = [I[i + 2], I[i + 1]]; const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.BufferAttribute(b, 3)); q.setIndex(new THREE.BufferAttribute(new Uint32Array(I), 1)); return q; }
export function makeSurface(nodes, mirror, o, foamTex, view) {
  const { U, T, basinUV, inBasin } = nodes, mid = uniform(new THREE.Vector2()), extent = uniform(new THREE.Vector4(...(o.flat ? [-1e5, -1e5, 1e5, 1e5] : o.extent))), rate = uniform(.7), lineOn = uniform(1), shadeGain = uniform(1.6), foamSize = 2.3;
  // a convex outline is cut in the shader, 15 cm behind the inner face of its walls
  const edges = o.outline && !o.flat && convex(o.outline) ? o.outline.map((a, i) => { const b = o.outline[(i + 1) % o.outline.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]), s = Math.sign(o.outline.reduce((t, p, j) => { const q = o.outline[(j + 1) % o.outline.length]; return t + p[0] * q[1] - q[0] * p[1]; }, 0)), n = [-(b[1] - a[1]) / l * s, (b[0] - a[0]) / l * s]; return vec3(n[0], n[1], .15 - n[0] * a[0] - n[1] * a[1]); }) : null;
  const vp = cameraProjectionMatrix.mul(cameraViewMatrix), toUV = p => { const c = vp.mul(vec4(p, 1)); return vec2(c.x.div(c.w).mul(.5).add(.5), float(.5).sub(c.y.div(c.w).mul(.5))); };
  const depthTex = view ? texture(view.behind.depth) : viewportDepthTexture(), colorTex = view ? texture(view.behind.color) : viewportSharedTexture();
  const worldAt = Fn(([uv]) => { const z = depthTex.sample(uv).r, c = cameraProjectionMatrixInverse.mul(vec4(uv.x.mul(2).sub(1), float(1).sub(uv.y.mul(2)), z, 1)); return cameraWorldMatrix.mul(vec4(c.xyz.div(c.w), 1)).xyz; });
  // Foam rides on the water: two copies of the lace pushed along the flow, each fading out before it is stretched too far
  const ride = (p, v, get) => { const a = U.time.mul(rate), f1 = fract(a), f2 = fract(a.add(.5)), k = abs(f1.mul(2).sub(1)); return mix(get(p.sub(v.mul(f1.sub(.5).div(rate))).div(foamSize)), get(p.sub(v.mul(f2.sub(.5).div(rate))).div(foamSize).add(.37)), k); };
  // torn water: how rough the stream is here, and the lumps that run with it
  const wild = a => smoothstep(.7, 4.2, length(a.yz)).mul(smoothstep(.02, .30, a.w)), lumps = (p, a, l) => ride(p, a.yz, u => foamTex.sample(u.mul(.62)).level(l).b).sub(.45).mul(.72).add(ride(p.mul(2.3), a.yz.mul(2.3), u => foamTex.sample(u.mul(.62)).level(l + 1).b).sub(.45).mul(.20)), high = a => wild(a).mul(min(a.w.mul(.75), .42));
  // --- shape, the same for the view from above and below
  const place = p => { const xz = clamp(p.xz.add(mid), extent.xy, extent.zw).toVar(), q = basinUV(xz).toVar(), a = T.fa.sample(q).level(0).toVar(), b = T.fb.sample(q).level(0), c = T.fc.sample(q).level(0), n = inBasin(q), ripple = T.ring.sample(xz.div(U.ring)).level(2).w, e = abs(xz.sub(U.ringMid)).div(U.ring.mul(.5)), w = U.rings.mul(float(1).sub(smoothstep(.8, .98, max(e.x, e.y))));
    const lump = ride(xz, a.yz, u => foamTex.sample(u).level(3).b).sub(.45).mul(smoothstep(.35, 1.3, b.z)).mul(min(max(a.w, 0).mul(.8), .30)).mul(clamp(c.w.mul(.25).add(.45), 0, 1.4)).mul(o.flat ? 0 : .35).add(o.gate ? lumps(xz, a, 3).mul(high(a)) : 0); return vec3(xz.x, U.base.add(a.x.mul(n)).add(ripple.mul(w).mul(smoothstep(.01, .08, a.w))).add(lump.mul(n)), xz.y); };
  const common = m => { moves(m, p => place(p)); m.transparent = true; m.blending = THREE.NoBlending; m.depthWrite = true; m.fog = false; m.lights = false; return m; };
  // what a long way through this water looks like, by light from the sun (s) and from around (a)
  const jade = (s, a) => U.sunColor.mul(s).mul(.08).add(a.mul(shadeGain));
  const top = common(new THREE.NodeMaterial()); top.name = 'water'; top.side = THREE.FrontSide;
  const motion = vec3(0).toVar('waterMotion');
  top.outputNode = Fn(() => {
    const P = positionWorld.toVar(), toEye = cameraPosition.sub(P), far = length(toEye).toVar(), V = toEye.div(far).toVar(), Q = basinUV(P.xz).toVar(), here = inBasin(Q).toVar();
    const fa = T.fa.sample(Q).level(0).toVar(), fb = T.fb.sample(Q).level(0).toVar(), fc = T.fc.sample(Q).level(0).toVar(); fa.assign(mix(vec4(0, 0, 0, 9), fa, here)); fb.assign(fb.mul(here));
    Discard(fa.w.lessThan(-3.2)); if (edges) { let far = float(1e9); for (const e of edges) far = min(far, dot(P.xz, e.xy).add(e.z)); Discard(far.lessThan(0)); }
    const w = nodes.waves(P.xz, far).toVar();
    const p0 = worldAt(screenUV).toVar(), straight = distance(p0, P).toVar(), above0 = max(P.y.sub(p0.y), 0).toVar();
    const thin = smoothstep(0, .05, max(above0, straight.mul(.3))).toVar();                              // a film a few millimetres thick can not carry waves
    const slope = w.xy.mul(thin.mul(.85).add(.15)).add(fb.xy).toVar();
    const pit = float(1).toVar(); if (o.gate) If(wild(fa).greaterThan(.01), () => { const h = .08, g = high(fa).mul(smoothstep(60, 12, far).mul(.7).add(.3)), c0 = lumps(P.xz, fa, 1).toVar(); pit.assign(smoothstep(-.34, .16, c0).mix(float(.34), float(1))); slope.addAssign(vec2(lumps(P.xz.add(vec2(h, 0)), fa, 1), lumps(P.xz.add(vec2(0, h)), fa, 1)).sub(c0).div(h).mul(g).clamp(-1.4, 1.4)); });
    const rough = w.z.add(float(6e-6)).toVar();
    // Film, the river seen from high above (more than 45 m, all of it at 95 m): the small waves are finer than a picture point there. Long swell and lanes of wind keep it alive, what is mirrored gets softer with distance, the water is deeper and more blue grey
    const high_ = o.film && o.flat ? smoothstep(45, 95, toEye.y).toVar() : null; if (high_) { const r = vec2(P.x.mul(.80).add(P.z.mul(.60)), P.z.mul(.80).sub(P.x.mul(.60))).toVar(), wind = nodes.noise(r.mul(vec2(1 / 310, 1 / 46)).add(vec2(U.time.mul(.004), 3))).mul(.55).add(nodes.noise(r.mul(vec2(1 / 95, 1 / 13)).add(vec2(U.time.mul(.012), 9))).mul(.45)), lane = smoothstep(.34, .70, wind).toVar();
      const a = T.a0.sample(r.div(vec2(74, 41)).add(vec2(U.time.mul(.006), 0))).xy, b = T.a1.sample(r.yx.div(vec2(19, 31)).add(vec2(0, U.time.mul(.011)))).xy; slope.addAssign(a.mul(.030).add(b.mul(.034)).mul(lane.mul(.95).add(.20)).mul(high_)); rough.addAssign(lane.mul(.0060).add(.0006).add(smoothstep(80, 600, far).mul(.0030)).mul(high_)); }
    // --- foam: bubbles of splashes and what the flood carries, torn like lace
    const e = abs(P.xz.sub(U.ringMid)).div(U.ring.mul(.5)), bw = float(1).sub(smoothstep(.8, .98, max(e.x, e.y))), bubbles = T.bub.sample(P.xz.div(U.ring)).level(0).r.mul(bw).mul(U.rings), fo = fb.z.add(bubbles.mul(.8)).mul(U.foamOn).toVar();
    const lace = vec3(0).toVar(), fs = vec2(0).toVar(), fine = vec3(0).toVar(), dx = dFdx(P.xz).toVar(), dy = dFdy(P.xz).toVar();
    If(fo.greaterThan(.012), () => {
      const g = k => u => foamTex.sample(u.mul(k)).grad(dx.mul(k / foamSize), dy.mul(k / foamSize)).rgb; lace.assign(ride(P.xz, fa.yz, g(1.6))); fine.assign(ride(P.xz, fa.yz, g(5.3)));
      const h = .018, a = ride(P.xz.add(vec2(h, 0)), fa.yz, g(1)).b, b = ride(P.xz.add(vec2(0, h)), fa.yz, g(1)).b; fs.assign(vec2(a, b).sub(lace.b).div(h).mul(smoothstep(.2, 1.2, fo)).mul(.10));
    });
    const thr = lace.r.mul(.60).add(fine.r.mul(.40)).mul(o.gate ? 1.75 : 1).add(o.gate ? .06 : 0), cover = smoothstep(thr.sub(.05), thr.add(.34), fo.mul(.95)).mul(smoothstep(.012, .05, fo)).toVar(), air = smoothstep(.02, 1.1, fo).mul(mix(.55, 1.15, lace.b)).clamp(0, 1).toVar(); cover.assign(max(cover, fine.g.mul(smoothstep(.02, .3, fo)).mul(smoothstep(.30, .0, thr.sub(fo))).mul(.45)));
    const N = normalize(vec3(slope.x.negate(), 1, slope.y.negate())).toVar();
    // the last centimetre before anything that sticks out of the water climbs up on it
    const touch = float(1).sub(smoothstep(.002, .022, straight.sub(above0.mul(.25)))).mul(lineOn).mul(smoothstep(.02, .1, above0.add(straight.sub(above0)))).toVar();
    N.assign(normalize(N.add(vec3(V.x, 0, V.z).mul(touch.mul(.9)))));
    // --- below: follow the bent ray to the ground, twice, because the first guess of the depth is the straight one
    const D = refract(V.negate(), N, float(1 / 1.333)).toVar(), down = max(D.y.negate(), .08).toVar();
    // what the bent ray hits near the lower edge lies outside the picture, so the shift fades out towards the edges, slowly enough that nothing folds back
    const ease = (o, r, wide) => min(abs(o).mul(sin(min(r.div(wide), 1).mul(1.5708))), r.mul(.94)).mul(sign(o));
    const step = Fn(([d]) => { const o = toUV(P.add(D.mul(d.div(down)))).sub(screenUV).toVar(), rx = select(o.x.greaterThan(0), screenUV.x.oneMinus(), screenUV.x), ry = select(o.y.greaterThan(0), screenUV.y.oneMinus(), screenUV.y); return clamp(screenUV.add(vec2(ease(o.x, rx, .12), ease(o.y, ry, .36))), .0005, .9995); });
    const u1 = step(above0).toVar(), p1 = worldAt(u1).toVar(), u2 = step(max(P.y.sub(p1.y), 0)).toVar(), p2 = worldAt(u2).toVar();
    const bad = p2.y.greaterThan(P.y.add(.01)); const uvS = select(bad, screenUV, u2).toVar(), pS = select(bad, p0, p2).toVar();
    const deep = max(P.y.sub(pS.y), 0).toVar(), path = max(min(deep.div(down), straight.mul(2)), deep).toVar(), below = colorTex.sample(uvS).rgb.toVar();
    const ink = U.ink.add(vec3(.5, .42, .5).mul(fb.w)).toVar(), milk = U.milk.add(vec3(.150, .158, .108).mul(fb.w)).toVar(); if (high_) { ink.assign(mix(ink, vec3(.94, .28, .31), high_)); milk.assign(mix(milk, vec3(.018, .031, .031), high_)); }
    below.mulAssign(exp(ink.add(milk).mul(path.add(deep.mul(1.1))).negate()));
    // --- above: find how far away the mirrored thing is, then look where the tilted ray really goes
    const Rr = reflect(V.negate(), N).toVar(); Rr.y.assign(max(abs(Rr.y), .012));
    const muv = p => { const c = mirror.vp.mul(vec4(p, 1)); return vec2(c.x.div(c.w).mul(.5).add(.5), float(.5).sub(c.y.div(c.w).mul(.5))); };
    const m0 = muv(P).toVar(), z0 = mirror.depth.sample(clamp(m0, .002, .998)).r, h0 = mirror.ivp.mul(vec4(m0.x.mul(2).sub(1), float(1).sub(m0.y.mul(2)), min(z0, .99999), 1)), reachM = clamp(distance(h0.xyz.div(h0.w), P), .05, 120).toVar();
    const m1 = muv(P.add(Rr.mul(reachM))).toVar(), z1 = mirror.depth.sample(clamp(m1, .002, .998)).r, h1 = mirror.ivp.mul(vec4(m1.x.mul(2).sub(1), float(1).sub(m1.y.mul(2)), min(z1, .99999), 1)), reach2 = clamp(mix(reachM, distance(h1.xyz.div(h1.w), P), .6), .05, 120).toVar();
    const spread = sqrt(rough).mul(1.1).toVar(), Hv = normalize(vec3(V.x, 0, V.z)), side = vec3(Hv.z.negate(), 0, Hv.x);
    const look = nn => { const r = reflect(V.negate(), normalize(nn)).toVar(); r.y.assign(max(abs(r.y), .012)); return muv(P.add(r.mul(reach2))); };
    const c0 = look(N).toVar(), ga = look(N.add(Hv.mul(spread))).sub(c0), gb = look(N.add(side.mul(spread))).sub(c0);
    const ma = clamp(c0, .002, .998), raw = mirror.color.sample(ma).grad(ga.add(vec2(0, .0007)), gb.add(vec2(.0004, 0))).rgb.toVar(), sky = o.film ? raw : tame(raw).toVar(), round = mirror.color.sample(clamp(m0, .1, .9)).level(6).rgb.toVar();
    const cosv = max(dot(N, V), .001).toVar(), F = pow(float(1).sub(cosv), exp(spread.mul(-2.69)).mul(5)).div(spread.mul(sqrt(spread)).mul(22.7).add(1)).mul(.98).add(.02).toVar();
    // light that the water itself throws back, with the shadows of the decks standing in it
    const glow = vec3(0).toVar(), dt = path.div(4); for (let i = 0; i < 4; i++) { const t = path.mul((i + .5) / 4), X = P.add(D.mul(t)), dd = t.mul(down), s = nodes.sunBelow(X, P.y); glow.addAssign(exp(ink.mul(t.add(dd.mul(1.22))).negate()).mul(jade(s, round))); }
    below.addAssign(glow.mul(milk).mul(dt));
    const sunIn = nodes.sunAt(P).toVar(); below.assign(mix(below, U.sunColor.mul(sunIn).mul(.105).add(round.mul(.75)).mul(o.gate ? mix(vec3(.50, .84, .72), vec3(.40, .41, .33), clamp(fb.w.mul(1.4), 0, 1)) : vec3(.50, .84, .72)), air.mul(o.gate ? .55 : .80)));      // a cloud of bubbles under the foam: pale jade
    const col = mix(below, sky, F.mul(air.mul(.55).oneMinus())).toVar();
    // --- the sun itself on the waves
    const hv = normalize(V.add(U.sun)), nh = max(dot(N, hv), 1e-3), a2 = rough.mul(2).add(.00012), tan2 = float(1).sub(nh.mul(nh)).div(nh.mul(nh)), Dn = exp(tan2.div(a2).negate()).div(a2.mul(3.1416).mul(nh).mul(nh).mul(nh).mul(nh)), fsun = pow(float(1).sub(max(dot(V, hv), 0)), 5).mul(.98).add(.02);
    col.addAssign(U.sunColor.mul(min(Dn.mul(fsun).div(max(cosv, .12).mul(4)), 14)).mul(sunIn));
    // --- foam on top, lit like snow: soft lumps, light coming through towards the sun
    const NF = normalize(vec3(slope.x.add(fs.x).negate(), 1, slope.y.add(fs.y).negate())), nl = max(dot(NF, U.sun).mul(.75).add(.25), 0), hollow = mix(.48, 1, smoothstep(.2, .75, lace.b.mul(.45).add(fine.b.mul(.55)))), dirt = mix(vec3(.86, .88, .86), vec3(.60, .60, .53), clamp(fb.w.mul(.8), 0, .8));
    col.assign(mix(col, dirt.mul(o.gate ? hollow.mul(hollow).mul(pit) : hollow).mul(U.sunColor.mul(sunIn).mul(nl).mul(.318).add(round.mul(1.1))), cover.mul(.90)));
    // what the eye follows: the ground below or the mirrored thing, both stand still in the world
    motion.assign(P.sub(V.mul(select(F.greaterThan(.45), reachM, path.mul(.75)))).sub(vec3(0)));
    return vec4(col, 1);
  })();
  outputs(top, .35, motion);
  // ---------------------------------------------------------------- from below
  const horizon = p => { const c = mirror.vp.mul(vec4(p, 1)); return vec3(c.x.div(c.w).mul(.5).add(.5), float(.5).sub(c.y.div(c.w).mul(.5)), c.w); };
  const low = uniform(.42), fogged = (c, t, s, a) => { const k = U.ink.add(U.milk), f = exp(k.mul(t).mul(low).negate()); return c.mul(f).add(U.milk.div(k).mul(f.oneMinus()).mul(jade(s, a))); };
  const under = common(new THREE.NodeMaterial()); under.name = 'water from below'; under.side = THREE.BackSide; const motion2 = vec3(0).toVar('waterMotion2');
  under.outputNode = Fn(() => {
    const P = positionWorld.toVar(), toEye = cameraPosition.sub(P), far = length(toEye).toVar(), I = toEye.div(far).negate().toVar(), Q = basinUV(P.xz).toVar(), fa = T.fa.sample(Q).level(0).toVar(), fb = T.fb.sample(Q).level(0).toVar(); Discard(fa.w.lessThan(-1.2).and(inBasin(Q).greaterThan(.5)));
    const w = nodes.waves(P.xz, far).toVar(), s = w.xy.mul(1.5).add(fb.xy), N = normalize(vec3(s.x.negate(), 1, s.y.negate())).toVar(), c1 = max(dot(I, N), .001).toVar(), k = float(1).sub(float(1.777).mul(c1.mul(c1).oneMinus())).toVar(), c2 = sqrt(max(k, 0)).toVar(), rs = c1.mul(1.333).sub(c2).div(c1.mul(1.333).add(c2)), rp = c2.mul(1.333).sub(c1).div(c2.mul(1.333).add(c1)), F = select(k.lessThan(0), float(1), clamp(rs.mul(rs).add(rp.mul(rp)).mul(.5), 0, 1)).toVar();
    const D = normalize(I.mul(1.333).add(N.mul(c2.sub(c1.mul(1.333))))).toVar(); D.y.assign(max(D.y, .02));
    const a0 = horizon(P.add(D.mul(6))).toVar(), z0 = mirror.depth.sample(clamp(a0.xy, .002, .998)).r, h0 = mirror.ivp.mul(vec4(a0.x.mul(2).sub(1), float(1).sub(a0.y.mul(2)), min(z0, .9999), 1)), reach = clamp(distance(h0.xyz.div(h0.w), P), .3, 200).toVar(), a1 = horizon(P.add(D.mul(reach))).toVar(), round = mirror.color.sample(vec2(.5)).level(7).rgb.toVar();
    const out = min(min(a1.x, a1.x.oneMinus()), min(a1.y, a1.y.oneMinus())), okS = smoothstep(-.02, .06, out).mul(smoothstep(0, .1, a1.z)), window = mix(round.mul(1.4), mirror.color.sample(clamp(a1.xy, .002, .998)).level(sqrt(w.z).mul(60).min(3)).rgb, okS).toVar();
    window.addAssign(U.sunColor.mul(pow(max(dot(D, U.sun), 0), 900).mul(40).add(pow(max(dot(D, U.sun), 0), 60).mul(.8))).mul(nodes.sunAt(P)));
    const R = reflect(I, N.negate()).toVar(); R.y.assign(min(R.y, -.02)); const dep = max(fa.w, .1), t = min(dep.div(R.y.negate()), 14).toVar(), X = P.add(R.mul(t)).toVar(), u = toUV(X).toVar(), eu = min(min(u.x, u.x.oneMinus()), min(u.y, u.y.oneMinus())), sB = nodes.sunBelow(X, P.y).toVar(), okR = smoothstep(0, .08, eu), hit = mix(vec3(.10, .12, .10).mul(U.sunColor.mul(sB).mul(.25).add(round)), colorTex.sample(clamp(u, .002, .998)).rgb, okR), inside = fogged(hit, t, sB, round);
    const foam = smoothstep(.25, .9, fb.z.add(T.bub.sample(P.xz.div(U.ring)).level(0).r.mul(.6))), col = mix(mix(window, inside, F), U.sunColor.mul(nodes.sunAt(P)).mul(.10).add(round.mul(.5)), foam.mul(.8)).toVar();
    motion2.assign(P); return vec4(fogged(col, far, nodes.sunBelow(mix(cameraPosition, P, .5), U.base), round), 1);
  })();
  outputs(under, .5, motion2);
  const geo = o.flat ? sheet(o.outline) : !o.film && L.mem > 1 ? ringGrid(o.meshCell, o.meshHalf / 2, o.meshLevels + 1) : ringGrid(o.meshCell, o.meshHalf, o.meshLevels), mk = (m, name, order) => { const q = new THREE.Mesh(geo, m); q.name = name; q.frustumCulled = false; q.renderOrder = order; q.castShadow = q.receiveShadow = false; return q; }, mesh = mk(top, 'water', 10), below = mk(under, 'water from below', 9);
  // ---------------------------------------------------------------- the lens: fog of the water between the eye and the solid things, shafts of light, and the bent line when it is half under
  const quad = new THREE.BufferGeometry(); quad.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const flat = vec4(positionGeometry.xy, .5, 1), rayTo = uv => { const c = cameraProjectionMatrixInverse.mul(vec4(uv.x.mul(2).sub(1), float(1).sub(uv.y.mul(2)), .5, 1)), d = normalize(c.xyz.div(c.w)); return { d: normalize(cameraWorldMatrix.mul(vec4(d, 0)).xyz), k: d.z.negate() }; };
  const lens = () => { const r = rayTo(screenUV), n = cameraPosition.add(r.d.mul(cameraNear.div(r.k))).toVar(), w = nodes.waves(n.xz, float(.1)).w; return { ...r, n, s: nodes.levelAt(n.xz).add(w).sub(n.y).toVar() }; };
  const full = (name, order) => { const m = new THREE.NodeMaterial(); m.name = name; m.vertexNode = flat; m.transparent = true; m.depthTest = m.depthWrite = false; m.lights = false; m.fog = false; const q = mk(m, name, order); q.geometry = quad; q.visible = false; return [m, q]; };
  const [veil, veilMesh] = full('under water', 8), [line, lineMesh] = full('water line on the lens', 30), shafts = uniform(1);
  veil.outputNode = Fn(() => { const L = lens(), d = L.d.toVar(), a = smoothstep(-.0004, .0004, L.s).toVar(); Discard(a.lessThan(.01)); const X = worldAt(screenUV).toVar(), t = min(distance(X, cameraPosition), 60).toVar(), up = select(d.y.greaterThan(.001), max(U.base.sub(cameraPosition.y), 0).div(max(d.y, .001)), float(99)), len = min(t, up).toVar(), round = mirror.color.sample(vec2(.5)).level(7).rgb;
    const k = U.ink.add(U.milk).mul(low).toVar(), col = colorTex.sample(screenUV).rgb.mul(exp(k.mul(t).negate())).toVar(), N = 14, g = min(len, 16).div(N).toVar(), j = fract(float(52.9829189).mul(fract(dot(screenCoordinate.xy.add(float(cam.count).mod(64).mul(5.588)), vec2(.06711056, .00583715))))).toVar(), sum = vec3(0).toVar(), mu = dot(d, U.sun), hg = float(.51).div(pow(max(float(1.49).sub(mu.mul(1.4)), .02), 1.5)).mul(.10).add(.09);
    for (let i = 0; i < N; i++) { const q = g.mul(j.add(i)), Y = cameraPosition.add(d.mul(q)), lit = nodes.netSoft(Y, U.base), dive = max(U.base.sub(Y.y), 0); sum.addAssign(exp(k.mul(q.add(dive.mul(1.15))).negate()).mul(U.sunColor.mul(lit).mul(hg).mul(shafts).add(round.mul(shadeGain).mul(.8)))); }
    col.addAssign(sum.mul(U.milk).mul(low).mul(g).mul(1.5)); return vec4(col, a); })();
  outputs(veil, .15);
  line.outputNode = Fn(() => { const L = lens(), px = cameraNear.div(cameraProjectionMatrix.element(1).element(1).mul(cam.size.y).mul(.5)), s = L.s.div(px).div(cam.size.y.div(1080)).toVar(), band = smoothstep(-9, -3, s).mul(smoothstep(6, 1, s)).toVar(); Discard(band.lessThan(.01)); const v = s.add(2).div(7), c = colorTex.sample(clamp(screenUV.add(vec2(0, v.mul(-.12).add(.02))), .002, .998)).rgb, round = mirror.color.sample(vec2(.5)).level(6).rgb; return vec4(mix(c.mul(vec3(.55, .75, .68)), round.mul(1.5), smoothstep(-2, -5, s).mul(.6)).mul(mix(.45, 1.1, smoothstep(3.5, -2, s))), band.mul(.92)); })();
  outputs(line, .6);
  // Playing: 400,000 triangles are only needed close to the water. n: 0 in it or beside it, 1 from a road 3 m above it (a quarter), 2 while nothing of it is to be seen: then it is only drawn to be asked whether that is still so (src/water/index.js)
  const grids = o.film || o.flat ? null : [geo, ringGrid(o.meshCell * 2, 48, o.meshLevels), ringGrid(o.meshCell * 8, 24, Math.max(1, o.meshLevels - 1))]; const level = n => { if (grids && mesh.geometry !== grids[n]) mesh.geometry = below.geometry = grids[n]; };
  return { level, mesh, below, veil: veilMesh, line: lineMesh, all: [mesh, below, veilMesh, lineMesh], material: top, lineOn, shadeGain, shafts, low, rate, extent, follow(x, z) { if (o.flat) return; const s = mesh.geometry.snap; mid.value.set(Math.round(x / s) * s, Math.round(z / s) * s); } };
}
