// The constellation stag: stars and gold lines painted on the ceiling that stand up, gallop ahead of the camera and leap at the door.
import * as THREE from 'three';
import { pmat, tmat, G } from '../core/mats.js';
import { V, mulberry, ss, lerp, clamp, TAU } from '../core/geo.js';
import { flight } from '../path.js';
const D2 = Math.PI / 180, S = .61; // size: metres of world per unit of shoulder height
export const BIRTH = 10.55, STAND = 11.0, RUN = 11.55, GONE = 13.6;
// ---- pose: every limb is a chain of points {x forward, y up, z sideways, r tall radius, w wide radius}, shoulder height 1
const pt = (x, y, z, r, w = r) => [x, y, z, r, w];
/** p: gallop phase, 0 to 1 per stride. k: how much it is running (0 standing proudly, 1 full gallop). */
export function pose(p, k) {
  const L = [], a = p * TAU, pitch = k * 7 * D2 * Math.sin(a + .9), bob = k * .17 * Math.sin(a - .63), arch = k * .06 * Math.sin(a + 2.2);
  const tr = q => { const c = Math.cos(pitch), s = Math.sin(pitch), x = q[0], y = q[1] - .85 + arch * (1 - (q[0] / .7) ** 2); return [x * c - y * s, x * s + y * c + .85 + bob, q[2], q[3], q[4]]; };
  const add = (kind, pts, body = true) => L.push({ kind, pts: body ? pts.map(tr) : pts });
  add('body', [pt(-.80, .97, 0, .03, .03), pt(-.75, .94, 0, .115, .095), pt(-.60, .89, 0, .195, .155), pt(-.38, .87, 0, .185, .155), pt(-.12, .86, 0, .168, .145), pt(.14, .83, 0, .205, .160), pt(.36, .84, 0, .250, .165), pt(.53, .92, 0, .20, .125), pt(.62, .98, 0, .10, .07)]);
  const nk = k * 6 * D2 * Math.sin(a + 2.6), nr = q => { const c = Math.cos(nk - .10 * k), s = Math.sin(nk - .10 * k), x = q[0] - .48, y = q[1] - .92; return [.48 + x * c - y * s, .92 + x * s + y * c, q[2], q[3], q[4]]; };
  add('neck', [pt(.40, .85, 0, .20, .13), pt(.53, 1.01, 0, .180, .105), pt(.65, 1.18, 0, .130, .08), pt(.74, 1.34, 0, .098, .066), pt(.80, 1.47, 0, .088, .064), pt(.81, 1.54, 0, .04, .03)].map(nr));
  add('head', [pt(.72, 1.50, 0, .03, .03), pt(.77, 1.51, 0, .078, .064), pt(.86, 1.50, 0, .084, .068), pt(.97, 1.46, 0, .066, .052), pt(1.08, 1.40, 0, .047, .038), pt(1.17, 1.355, 0, .042, .034), pt(1.215, 1.33, 0, .015, .012)].map(nr));
  for (const z of [-1, 1]) {
    add('ear', [pt(.77, 1.55, z * .045, .012, .012), pt(.71, 1.60, z * .11, .035, .018), pt(.64, 1.64, z * .18, .028, .013), pt(.58, 1.66, z * .235, .004, .004)].map(nr));
    const A = (k2, P) => add('antler', P.map((q, i) => pt(q[0], q[1], z * q[2], lerp(k2, .008, i / (P.length - 1)))).map(nr));
    A(.030, [[.83, 1.56, .035], [.76, 1.68, .10], [.66, 1.83, .19], [.58, 2.02, .28], [.60, 2.22, .34], [.70, 2.40, .34], [.84, 2.53, .28]]);
    A(.022, [[.80, 1.61, .06], [.92, 1.66, .10], [1.04, 1.76, .13], [1.10, 1.90, .13]]); A(.020, [[.71, 1.76, .15], [.84, 1.83, .20], [.94, 1.95, .22], [.98, 2.08, .21]]); A(.020, [[.58, 2.03, .28], [.72, 2.09, .33], [.82, 2.21, .35], [.85, 2.34, .33]]); A(.018, [[.60, 2.20, .34], [.50, 2.32, .38], [.46, 2.48, .39]]); A(.017, [[.66, 2.35, .345], [.64, 2.50, .37], [.67, 2.64, .36]]);
  }
  add('tail', [pt(-.76, .99, 0, .035, .03), pt(-.84, 1.04 + .05 * k, 0, .045, .035), pt(-.93, 1.03 + .08 * k, 0, .035, .025), pt(-1.0, .98 + .10 * k, 0, .006, .006)]);
  const J = tr; const chain = (o, segs) => { let [x, y] = o; const P = [[x, y]]; for (const [len, ang] of segs) { x += Math.sin(ang) * len; y -= Math.cos(ang) * len; P.push([x, y]); } return P; };
  [[-1, 0], [1, .10]].forEach(([z, off]) => { // forelegs: reach, plant, sweep back, fold
    const q = a - off * TAU, s = Math.sin(q), c = Math.max(0, Math.cos(q)); const sh = J(pt(.40, .74, z * .105, 0)); const u = lerp(4, 14 + 54 * s, k) * D2, fo = lerp(z > 0 ? 0 : 0, 98 * c ** 1.25 + 8, k) * D2;
    const P = chain(sh, [[.19, u - .30 * (1 - k * .4)], [.36, u + .06], [.31, u - fo], [.095, u - fo * 1.25 + lerp(.35, .30 - .55 * Math.max(0, s), k)], [.05, u - fo * 1.3 + lerp(.9, .5, k)]]);
    add('leg', P.map((e, i) => pt(e[0], e[1], z * lerp(.10, .085, i / 5), [.110, .078, .042, .026, .029, .027][i], [.075, .056, .036, .024, .027, .026][i])), false); });
  [[-1, .06], [1, 0]].forEach(([z, off]) => { // hind legs, opposite the forelegs
    const q = a - off * TAU + Math.PI * .96, s = Math.sin(q), c = Math.max(0, Math.cos(q)); const hp = J(pt(-.54, .84, z * .10, 0)); const fe = lerp(27, 20 + 42 * s, k) * D2, ti = lerp(-46, -44 + 30 * s - 28 * c, k) * D2, me = lerp(4, 0 + 50 * s + 14 * c, k) * D2;
    const P = chain(hp, [[.29, fe], [.38, ti], [.36, me], [.095, me + .35 - k * .7 * Math.max(0, -s)], [.05, me + .8 - k * 1.2 * Math.max(0, -s)]]);
    add('leg', P.map((e, i) => pt(e[0], e[1], z * lerp(.10, .085, i / 5), [.175, .118, .050, .028, .031, .028][i], [.10, .074, .038, .025, .028, .026][i])), false); });
  return L;
}
// where it runs: x, height of the hooves, z. It crosses the car, wheels away and turns for the door.
const run = flight([{ t: STAND, pos: [-.30, 1.80, -19.95] }, { t: RUN, pos: [-.34, 1.76, -19.75] }, { t: 11.9, pos: [.26, 1.66, -19.85] }, { t: 12.22, pos: [.62, 1.60, -20.35] }, { t: 12.52, pos: [.36, 1.40, -20.80] }, { t: 12.85, pos: [-.26, 1.27, -20.95] }, { t: 13.18, pos: [-.48, 1.20, -21.15] }, { t: GONE, pos: [-.06, 1.12, -21.85], v: [1.2, -.4, -1.6] }].map(k => ({ ...k, look: k.pos })));
const NS = 22, NV = 14;
const M4 = new THREE.Matrix4();
/** World matrix of the stag: flat on the ceiling, then upright, then along its path. */
export function root(t) {
  const up = ss(BIRTH + .42, RUN - .04, t), g = ss(RUN - .1, RUN + .35, t); const P = run(Math.max(t, STAND)).pos, Q = run(Math.max(t, STAND) + .03).pos; const dir = Q.sub(P); const yaw0 = 0, head = Math.atan2(-dir.z, dir.x); const yaw = lerp(yaw0, head, g), tilt = (1 - up) * 90 * D2;
  const flat = V(-.18, 3.285, -21.35), pos = flat.lerp(P, ss(0, 1, up)); pos.y = lerp(3.285, P.y, up ** 1.5); // hooves are the far edge of the drawing
  const bank = g * .22 * Math.sin((t - RUN) * 1.9);
  return { M: new THREE.Matrix4().makeTranslation(pos).multiply(M4.makeRotationY(yaw)).multiply(new THREE.Matrix4().makeRotationX(tilt - bank)).multiply(new THREE.Matrix4().makeScale(S, S, S * lerp(.06, 1, up))), up, g };
}
const strideAt = t => (t - RUN) / 1.02 + .10;
export function stag(scene, pool, { R, cy }) {
  const L0 = pose(0, 0), nL = L0.length, nV = nL * (NS + 1) * (NV + 1); const pos = new Float32Array(nV * 3), nor = new Float32Array(nV * 3), lp = new Float32Array(nV * 3), tint = new Float32Array(nV * 3), seed = new Float32Array(nV), idx = [];
  const lens = L0.map(l => { let d = 0; for (let i = 1; i < l.pts.length; i++) d += Math.hypot(l.pts[i][0] - l.pts[i - 1][0], l.pts[i][1] - l.pts[i - 1][1], l.pts[i][2] - l.pts[i - 1][2]); return d; });
  const KIND = { body: 0, neck: 1, head: 2, ear: 3, antler: 4, tail: 5, leg: 6 };
  for (let l = 0, o = 0; l < nL; l++) for (let i = 0; i <= NS; i++) for (let j = 0; j <= NV; j++, o++) { lp.set([i / NS, j / NV, lens[l]], o * 3); tint.set([KIND[L0[l].kind] / 10, l / nL, 0], o * 3); seed[o] = l; if (i < NS && j < NV) { const a = o, b = o + 1, c = o + NV + 1, d = c + 1; idx.push(a, c, b, b, c, d); } }
  const g = new THREE.BufferGeometry(); const at = (n, a, s) => { const x = new THREE.BufferAttribute(a, s); g.setAttribute(n, x); return x; }; const aP = at('position', pos, 3), aN = at('normal', nor, 3); at('lp', lp, 3); at('tint', tint, 3); at('seed', seed, 1); g.setIndex(idx);
  const U = { uShow: { value: 0, type: 'float' }, uFill: { value: 0, type: 'float' }, uEnd: { value: 0, type: 'float' } };
  const mat = pmat({ name: 'stag', color: 0, rough: .5, env: 0, uniforms: U, S: `float kind=floor(vTint.x*10.+.5); float u=P.x, v=P.y, len=P.z*.56; vec3 nn=normalize(vWn); float fc=clamp(dot(nn,VV),0.,1.); float rim=pow(1.-fc,2.4);
      float thin=step(2.5,kind)*step(kind,5.5); vec3 gold=vec3(1.,.52,.13);
      // the drawing: long lines that follow each limb, and straight star-to-star lines across the body
      float circ=(kind<.5?1.25:kind<1.5?.75:kind<2.5?.42:kind<3.5?.12:kind<4.5?.11:kind<5.5?.2:.32)*.56; float nU=max(1.,floor(len/(kind<.5?.15:kind<1.5?.10:kind<2.5?.09:.085)+.5)), nVv=kind<.5?6.:kind<2.5?5.:3.; vec2 q=vec2(u*nU,v*nVv+.25), met=vec2(len/nU,circ/nVv), fq=fract(q), iq=floor(q);
      float al2=min(fq.y,1.-fq.y)*met.y; float dg=(mod(iq.x+iq.y,2.)<.5?abs(fq.x-fq.y):abs(fq.x+fq.y-1.))*met.x*met.y/length(met); float skip=step(.30,h12(iq+vSeed*5.)); float w=.0011+.0016*(1.-uFill); float ln=max(smoothstep(w,w*.3,al2)*.8,smoothstep(w,w*.3,dg)*skip*.75)*(1.-thin);
      vec2 nd=(fq-floor(fq+.5))*met; float nr=length(nd), hs=h12(floor(q+.5)+vSeed*7.); float st=(exp(-nr*nr/(.0034*.0034))*(.3+2.*hs*hs)+exp(-nr*nr/(.011*.011))*.10*hs)*(.75+.25*sin(uT*7.+hs*40.))*(1.-thin*.8);
      float grow=smoothstep(0.,.25,uShow*1.35-u*.35-.25*h11(vSeed*3.));
      vec3 bp=vec3(u*len*7.-uT*1.3,cos(v*6.283)*circ*2.2,sin(v*6.283)*circ*2.2+vSeed*3.); float neb=fbm(bp*1.6), dust=smoothstep(.50,.78,fbm(bp*3.1+4.));
      col=vec3(.004,.006,.018); rgh=.45; emi=(vec3(.030,.034,.110)*(.35+1.3*neb*neb)+vec3(.62,.25,.050)*dust*1.7)*uFill*(.35+.65*fc);
      emi+=gold*rim*(3.0+1.6*thin)*uFill+gold*thin*(.55+.5*neb)*uFill; emi+=gold*ln*(1.25+7.*(1.-uFill))*grow*(.7+.6*neb)+vec3(1.,.74,.40)*st*7.*smoothstep(0.,.3,uShow);
      vec3 sp=bp*15.; vec3 si=floor(sp); float sh=h13(si); vec3 so=fract(sp)-.5; emi+=vec3(1.,.80,.52)*step(.93,sh)*exp(-dot(so,so)*40.)*(2.+8.*pow(h13(si+4.),4.))*uFill*(1.-thin);
      float al=max(max(ln*grow*1.2,st*2.),uFill*(.80+.4*rim)); float ds=fbm(vec3(vWp*9.))-uEnd*1.25; if(uEnd>0.){ al*=step(-.25,ds); emi+=gold*5.*smoothstep(.12,.0,abs(ds+.22)); } gA=al;`,
    cut: `if(fract(h12(gl_FragCoord.xy)+fract(uT*1977.65))>gA) discard;`, decl: 'float gA=1.;' });
  const me = new THREE.Mesh(g, mat); me.frustumCulled = false; me.castShadow = false; me.receiveShadow = false; scene.add(me);
  // stars: torn off the painted sky, gathered into the animal, then its wake
  const rnd = mulberry(77), NP = 900, sg = new THREE.PlaneGeometry(2, 2), ig = new THREE.InstancedBufferGeometry(); ig.index = sg.index; ig.attributes.position = sg.attributes.position; const SP = new Float32Array(NP * 4), SC = new Float32Array(NP); const aS = new THREE.InstancedBufferAttribute(SP, 4), aC = new THREE.InstancedBufferAttribute(SC, 1); ig.setAttribute('aP', aS); ig.setAttribute('aK', aC); ig.instanceCount = NP;
  const star = tmat({ additive: true, vdecl: 'in vec4 aP; in float aK; out vec2 vU; out float vK;', vert: `vec4 q=modelViewMatrix*vec4(aP.xyz,1.); q.xy+=position.xy*aP.w; vU=position.xy; vK=aK; gl_Position=projectionMatrix*q; if(aK<=0.) gl_Position=vec4(2.,2.,2.,1.);`, decl: 'in vec2 vU; in float vK;', frag: `float r=length(vU); if(r>1.) discard; float c=exp(-r*r*70.)*9.+pow(1.-r,4.)*.35; float sp=(exp(-abs(vU.x)*42.)*exp(-abs(vU.y)*5.)+exp(-abs(vU.y)*42.)*exp(-abs(vU.x)*5.))*1.3*(1.-r); O=vec4((vec3(1.,.66,.26)*(c*.7+sp)+vec3(1.,.9,.7)*exp(-r*r*240.)*9.)*vK*soft(.03),0.);` });
  const sm = new THREE.Mesh(ig, star); sm.frustumCulled = false; sm.layers.set(1); scene.add(sm);
  const Z = [...Array(NP)].map((_, i) => { const x = (rnd() - .5) * 2.9, z = -17.6 - rnd() * 4.2; return { p: V(x, cy + Math.sqrt(R * R - x * x) - .02, z), l: Math.floor(rnd() ** 1.15 * nL), u: rnd(), v: rnd() * TAU, d: rnd(), r: rnd(), e: V(rnd() - .5, rnd() - .5, rnd() - .5) }; });
  const NH = 54, HN = 26, HT = .62, hs = [...Array(NH)].map((_, i) => { const k = i < 12 ? 'antler' : i < 24 ? 'neck' : i < 34 ? 'leg' : i < 42 ? 'tail' : 'body', ls = L0.map((l, j) => [l, j]).filter(([l]) => l.kind === k), [l, j] = ls[i % ls.length]; return { l: j, u: k === 'antler' ? 1 : k === 'leg' ? 1 : k === 'tail' ? .6 + .4 * rnd() : k === 'neck' ? .1 + .8 * rnd() : .05 + .5 * rnd(), a: k === 'leg' || k === 'antler' ? 0 : (rnd() - .5) * 2.2, len: HT * (.45 + .55 * rnd()) * (k === 'leg' ? .8 : 1), k: k === 'antler' ? .8 : k === 'leg' ? .9 : .6, r: rnd(), e: V(rnd() - .5, rnd() - .5, rnd() - .5) }; });
  const hg = new THREE.BufferGeometry(), hP = new Float32Array(NH * HN * 2 * 3), hQ = new Float32Array(NH * HN * 2 * 3), hS = new Float32Array(NH * HN * 2 * 2), hi = []; for (let i = 0; i < NH; i++) for (let j = 0; j < HN; j++) for (let e = 0; e < 2; e++) { const o = (i * HN + j) * 2 + e; hS[o * 2] = e * 2 - 1; hS[o * 2 + 1] = j / (HN - 1); if (j < HN - 1 && !e) hi.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); }
  const bP = new THREE.BufferAttribute(hP, 3), bQ = new THREE.BufferAttribute(hQ, 3); hg.setAttribute('position', bP); hg.setAttribute('aQ', bQ); hg.setAttribute('aS', new THREE.BufferAttribute(hS, 2)); hg.setIndex(hi); const hU = { uHK: { value: 0 } };
  const hair = tmat({ additive: true, double: true, uniforms: hU, vdecl: 'in vec3 aQ; in vec2 aS; out vec2 vS; out float vI;', vert: `vec4 a=viewMatrix*vec4(position,1.), b=viewMatrix*vec4(aQ,1.); vec2 d=b.xy/min(b.z,-.05)-a.xy/min(a.z,-.05); float l=length(d); d=l>1e-7?d/l:vec2(1.,0.); float w=.0042*(1.-aS.y*.75); a.xy+=vec2(-d.y,d.x)*aS.x*w; vS=aS; vI=float(gl_VertexID/${HN * 2}); gl_Position=projectionMatrix*a;`, decl: 'in vec2 vS; in float vI; uniform float uHK;', frag: `float x=abs(vS.x); float c=exp(-x*x*14.)*1.5+(1.-x)*.12; float f=pow(1.-vS.y,1.6)*smoothstep(0.,.04,vS.y); float sp=.55+.9*pow(vn2(vec2(vS.y*16.+uT*5.,vI*7.)),3.); O=vec4(vec3(1.,.50,.13)*c*f*sp*uHK*3.6*soft(.02),0.);` });
  const hm = new THREE.Mesh(hg, hair); hm.frustumCulled = false; hm.layers.set(1); scene.add(hm);
  const past = kb => { let H = hist.get(kb); if (!H) { const q = root(kb / 240); H = { M: q.M, up: q.up, L: pose(strideAt(kb / 240), ss(RUN - .15, RUN + .35, kb / 240)) }; hist.set(kb, H); if (hist.size > 1200) { hist.clear(); hist.set(kb, H); } } return H; };
  const light = pool.add(V(0, 2.4, -20), 0xffb050, 0, .12); const spl = [];
  const cr = (a, b, c, d, u) => .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u * u * u);
  const sample = (P, u, o) => { const n = P.length - 1, f = Math.min(u * n, n - 1e-6), i = Math.floor(f), w = f - i, A = P[Math.max(0, i - 1)], B = P[i], C = P[i + 1], D = P[Math.min(n, i + 2)]; for (let k = 0; k < 5; k++) o[k] = cr(A[k], B[k], C[k], D[k], w); if (o[3] < .004) o[3] = .004; if (o[4] < .004) o[4] = .004; return o; };
  const skin = (Ls, M, up) => { const a = [0, 0, 0, 0, 0], b = [0, 0, 0, 0, 0], c = [0, 0, 0, 0, 0], v = V(), n = V(), N3 = new THREE.Matrix3().getNormalMatrix(M); let o = 0; const bend = (1 - up);
    for (const { pts } of Ls) for (let i = 0; i <= NS; i++) { const u = i / NS; sample(pts, u, a); sample(pts, Math.min(1, u + .01), b); sample(pts, Math.max(0, u - .01), c); let tx = b[0] - c[0], ty = b[1] - c[1], tz = b[2] - c[2]; const tl = Math.hypot(tx, ty, tz) || 1; tx /= tl; ty /= tl; tz /= tl; // side axis: z made square to the limb
      let sx = -tx * tz, sy = -ty * tz, sz = 1 - tz * tz; const sl = Math.hypot(sx, sy, sz) || 1; sx /= sl; sy /= sl; sz /= sl; const nx = ty * sz - tz * sy, ny = tz * sx - tx * sz, nz = tx * sy - ty * sx;
      for (let j = 0; j <= NV; j++, o += 3) { const an = j / NV * TAU, ca = Math.cos(an), sa = Math.sin(an); v.set(a[0] + nx * ca * a[3] + sx * sa * a[4], a[1] + ny * ca * a[3] + sy * sa * a[4], a[2] + nz * ca * a[3] + sz * sa * a[4]).applyMatrix4(M); if (bend > 0) v.y -= v.x * v.x / (2 * R) * bend; pos[o] = v.x; pos[o + 1] = v.y; pos[o + 2] = v.z; n.set(nx * ca / a[3] + sx * sa / a[4], ny * ca / a[3] + sy * sa / a[4], nz * ca / a[3] + sz * sa / a[4]).applyMatrix3(N3).normalize(); nor[o] = n.x; nor[o + 1] = n.y; nor[o + 2] = n.z; } }
    aP.needsUpdate = aN.needsUpdate = true; };
  const tmp = [0, 0, 0, 0, 0], v = V(), v2 = V(), hist = new Map();
  return { update(t) {
    const on = t > BIRTH - .6 && t < GONE + 1.2; me.visible = on && t < GONE + .12 && t > BIRTH; sm.visible = on; light.power = 0; if (!on) return;
    const { M, up, g: gal } = root(t), run_ = ss(RUN - .15, RUN + .35, t), Ls = pose(strideAt(t), run_); const end = ss(GONE - .62, GONE + .10, t); U.uShow.value = ss(BIRTH, BIRTH + .55, t); U.uFill.value = ss(BIRTH + .5, RUN, t) * (1 - end * .5); U.uEnd.value = end; if (me.visible) skin(Ls, M, up);
    v.set(0, .95, 0).applyMatrix4(M); light.pos.copy(v); light.power = 3.4 * U.uFill.value * (1 - end);
    for (let i = 0; i < NP; i++) { const s = Z[i], k = i * 4; const settle = i < 420; // the first stars become the animal, the rest are its wake
      if (settle) { const t0 = BIRTH - .45 + s.d * .75, a = clamp((t - t0) / .75), e = a * a * (3 - 2 * a); sample(Ls[s.l].pts, s.u, tmp); v.set(tmp[0], tmp[1] + Math.cos(s.v) * tmp[3], tmp[2] + Math.sin(s.v) * tmp[4]).applyMatrix4(M); if (up < 1) v.y -= v.x * v.x / (2 * R) * (1 - up); const x = lerp(s.p.x, v.x, e) + Math.sin(e * Math.PI) * s.e.x * .5, y = lerp(s.p.y, v.y, e) - Math.sin(e * Math.PI) * (.12 + .3 * s.r), z = lerp(s.p.z, v.z, e) + Math.sin(e * Math.PI) * s.e.z * .5; const go = clamp((t - (GONE - .45 + s.d * .4)) / .85); SP[k] = lerp(x, s.e.x * .25, go) + s.e.x * go * 1.2 * (1 - go); SP[k + 1] = lerp(y, 1.5, go) + s.e.y * go; SP[k + 2] = lerp(z, -22.5, go * go); SP[k + 3] = .020 + .034 * s.r * s.r; const tw = .55 + .45 * Math.sin(t * (6 + 5 * s.r) + s.d * 50); SC[i] = ss(0, .12, t - t0) * tw * (1 - ss(.75, 1, go)) * (a < 1 ? 1.3 : .85) * (SP[k + 2] > -22.6 ? 1 : 0); }
      else { const life = .9 + .5 * s.r, c = Math.floor((t - RUN) / life + s.d), tb = RUN + (c - s.d) * life, age = (t - tb) / life; if (tb < RUN - .1 || tb > GONE - .1 || age < 0) { SC[i] = 0; continue; } const H = past(Math.round(tb * 240)); sample(H.L[s.l % nL].pts, s.u, tmp); v.set(tmp[0], tmp[1] + s.e.y * .1, tmp[2] + s.e.z * .1).applyMatrix4(H.M); SP[k] = v.x + s.e.x * .22 * age; SP[k + 1] = v.y + s.e.y * .22 * age - .16 * age * age; SP[k + 2] = v.z + s.e.z * .22 * age; SP[k + 3] = .012 + .020 * s.r; SC[i] = (1 - age) ** 1.5 * .8 * (.4 + .6 * Math.sin(t * 15 + s.d * 60) ** 2); } }
    aS.needsUpdate = aC.needsUpdate = true;
    hU.uHK.value = ss(RUN - .1, RUN + .4, t) * (1 - ss(GONE - .1, GONE + .5, t)); hm.visible = hU.uHK.value > .001; if (hm.visible) { for (let i = 0; i < NH; i++) { const h = hs[i], from = Math.max(RUN - .25, Math.min(t, GONE) - h.len); for (let j = 0; j < HN; j++) { const u = j / (HN - 1), tj = lerp(Math.min(t, GONE), from, u), f = tj * 240, k0 = Math.floor(f), w = f - k0; const pt_ = (kb, o) => { const H = past(kb); sample(H.L[h.l].pts, h.u, tmp); return o.set(tmp[0], tmp[1] + Math.cos(h.a) * tmp[3] * .95, tmp[2] + Math.sin(h.a) * tmp[4] * .95).applyMatrix4(H.M); }; pt_(k0, v); pt_(k0 + 1, v2); v.lerp(v2, w); const lag = u * h.len; v.x += h.e.x * .30 * lag; v.y += h.e.y * .26 * lag + .03 * Math.sin(u * 7 + h.r * 20 + t * 2) * u; v.z += h.e.z * .30 * lag; const o = (i * HN + j) * 6; for (let e = 0; e < 2; e++) { hP[o + e * 3] = v.x; hP[o + e * 3 + 1] = v.y; hP[o + e * 3 + 2] = v.z; } if (j) for (let e = 0; e < 2; e++) { hQ[o - 6 + e * 3] = v.x; hQ[o - 5 + e * 3] = v.y; hQ[o - 4 + e * 3] = v.z; } if (j === HN - 1) for (let e = 0; e < 2; e++) { hQ[o + e * 3] = 2 * v.x - hP[o - 6]; hQ[o + 1 + e * 3] = 2 * v.y - hP[o - 5]; hQ[o + 2 + e * 3] = 2 * v.z - hP[o - 4]; } } } bP.needsUpdate = bQ.needsUpdate = true; }
  } };
}
